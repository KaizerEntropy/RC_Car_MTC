"""Optional live-learning update used only in experimental mode.

The original project used a very rough reward-weighted output update. This file
now implements a more principled PPO-style fine-tuning path while still keeping
the feature optional and isolated from the normal BC workflow.
"""

import copy

import torch
import torch.nn.functional as F
from torch.distributions import Normal

from src.config import CFG, device
from src.training.replay_buffer import memory


_reward_baseline = 0.0
_rl_backup_state = None


def set_rl_trainable_layers(model, enabled: bool):
    """Freeze or unfreeze the low-level visual backbone for optional RL.

    Freezing the backbone keeps online RL focused on adapting the light-weight
    decision heads instead of rewriting the whole visual representation.
    """
    freeze_backbone = bool(CFG["rl_freeze_backbone"])
    modules = [model.stem, model.body] if freeze_backbone else []
    for module in modules:
        for param in module.parameters():
            param.requires_grad = not enabled


def begin_rl_session(model):
    """Take a safety snapshot before online RL starts touching the model."""
    global _rl_backup_state
    _rl_backup_state = copy.deepcopy(model.state_dict())
    set_rl_trainable_layers(model, enabled=True)


def restore_rl_backup(model):
    """Restore the pre-RL snapshot if live training becomes unstable."""
    global _rl_backup_state
    if _rl_backup_state is not None:
        model.load_state_dict(_rl_backup_state)
    set_rl_trainable_layers(model, enabled=False)


def _build_action_distributions(model, steer_mean, speed_mean):
    """Build Normal action distributions around the model's current means."""
    batch_size = steer_mean.shape[0]
    steer_std, speed_std = model.action_stds(batch_size, device_override=steer_mean.device)
    steer_dist = Normal(steer_mean, steer_std)
    speed_dist = Normal(speed_mean, speed_std)
    return steer_dist, speed_dist


def sample_actions(model, steer_mean: float, speed_mean: float):
    """Sample exploratory actions from the policy for optional RL runs.

    Steering is clamped to [-1, 1] and speed is clamped to [0, 1] because the
    downstream safety/controller code expects those physical ranges.
    """
    steer_tensor = torch.tensor([steer_mean], dtype=torch.float32, device=device)
    speed_tensor = torch.tensor([speed_mean], dtype=torch.float32, device=device)
    steer_dist, speed_dist = _build_action_distributions(model, steer_tensor, speed_tensor)

    sampled_steer = torch.clamp(steer_dist.sample(), -1.0, 1.0)
    sampled_speed = torch.clamp(speed_dist.sample(), 0.0, 1.0)

    old_log_prob = (
        steer_dist.log_prob(sampled_steer)
        + speed_dist.log_prob(sampled_speed)
    ).squeeze(0)

    return (
        sampled_steer.item(),
        sampled_speed.item(),
        old_log_prob.item(),
    )


def _prepare_batch(model):
    """Turn the recent replay buffer into tensors needed for PPO-style updates."""
    n = int(CFG["batch_size"])
    if len(memory) < n:
        return None

    batch = list(memory)[-n:]
    valid_batch = [b for b in batch if b.get("rl_valid", True)]
    valid_fraction = len(valid_batch) / max(len(batch), 1)
    if valid_fraction < float(CFG["rl_valid_min_fraction"]):
        return None
    if not valid_batch:
        return None

    states = torch.cat([b["state"] for b in valid_batch]).to(device)
    actions = torch.tensor(
        [[b["policy_steer"], b["policy_speed"]] for b in valid_batch],
        dtype=torch.float32,
        device=device,
    )
    executed_actions = torch.tensor(
        [[b["steering"], b["speed"]] for b in valid_batch],
        dtype=torch.float32,
        device=device,
    )
    rewards = torch.tensor(
        [float(b["reward"]) * float(CFG["rl_reward_scale"]) for b in valid_batch],
        dtype=torch.float32,
        device=device,
    )
    dones = torch.tensor(
        [1.0 if b.get("terminal", False) else 0.0 for b in valid_batch],
        dtype=torch.float32,
        device=device,
    )
    old_log_probs = torch.tensor(
        [float(b["old_log_prob"]) for b in valid_batch],
        dtype=torch.float32,
        device=device,
    )
    obs_labels = torch.tensor(
        [float(b["collision"]) for b in valid_batch],
        dtype=torch.float32,
        device=device,
    )

    with torch.no_grad():
        _, _, _, values = model(states)

    gamma = float(CFG["rl_gamma"])
    gae_lambda = float(CFG["rl_gae_lambda"])
    advantages = torch.zeros_like(rewards)
    returns = torch.zeros_like(rewards)
    running_advantage = 0.0
    next_value = 0.0

    # Generalized Advantage Estimation provides a smoother RL signal than raw
    # rewards alone.
    for idx in reversed(range(len(valid_batch))):
        mask = 1.0 - dones[idx].item()
        delta = rewards[idx].item() + gamma * next_value * mask - values[idx].item()
        running_advantage = delta + gamma * gae_lambda * mask * running_advantage
        advantages[idx] = running_advantage
        returns[idx] = advantages[idx] + values[idx]
        next_value = values[idx].item()

    # Normalize advantages so one noisy reward spike does not dominate updates.
    advantages = (advantages - advantages.mean()) / (advantages.std(unbiased=False) + 1e-6)
    advantages = torch.clamp(
        advantages,
        -float(CFG["rl_advantage_clip"]),
        float(CFG["rl_advantage_clip"]),
    )

    return {
        "states": states,
        "actions": actions,
        "executed_actions": executed_actions,
        "returns": returns,
        "advantages": advantages,
        "old_log_probs": old_log_probs,
        "obs_labels": obs_labels,
    }


def maybe_train(model, optimizer):
    """Run one safer PPO-style experimental online-RL update.

    The update is still intentionally small and conservative because this is a
    novelty feature on top of the BC-first RC-car workflow.
    """
    global _reward_baseline

    prepared = _prepare_batch(model)
    if prepared is None:
        return None

    states = prepared["states"]
    actions = prepared["actions"]
    executed_actions = prepared["executed_actions"]
    returns = prepared["returns"]
    advantages = prepared["advantages"]
    old_log_probs = prepared["old_log_probs"]
    obs_labels = prepared["obs_labels"]

    # Keep an EMA of reward around for logging/inspection if needed later.
    batch_rewards = returns.detach()
    baseline_alpha = float(CFG["reward_baseline_alpha"])
    _reward_baseline = (
        (1 - baseline_alpha) * _reward_baseline
        + baseline_alpha * batch_rewards.mean().item()
    )

    last_loss = None
    for _ in range(int(CFG["rl_update_epochs"])):
        steer_mean, speed_mean, obs_logit, values = model(states)
        steer_dist, speed_dist = _build_action_distributions(model, steer_mean, speed_mean)

        new_log_probs = (
            steer_dist.log_prob(actions[:, 0])
            + speed_dist.log_prob(actions[:, 1])
        )
        entropy = (steer_dist.entropy() + speed_dist.entropy()).mean()

        ratios = torch.exp(new_log_probs - old_log_probs)
        clip_eps = float(CFG["rl_clip_eps"])
        unclipped = ratios * advantages
        clipped = torch.clamp(ratios, 1.0 - clip_eps, 1.0 + clip_eps) * advantages
        policy_loss = -torch.min(unclipped, clipped).mean()

        value_loss = F.mse_loss(values, returns)
        obs_loss = F.binary_cross_entropy_with_logits(obs_logit, obs_labels)

        # A light BC-style anchor keeps online RL from drifting too far from the
        # actually executed safe controls.
        bc_loss = (
            F.mse_loss(steer_mean, executed_actions[:, 0])
            + F.mse_loss(speed_mean, executed_actions[:, 1])
        )

        loss = (
            policy_loss
            + float(CFG["rl_value_coef"]) * value_loss
            - float(CFG["rl_entropy_coef"]) * entropy
            + 0.5 * obs_loss
            + float(CFG["rl_bc_coef"]) * bc_loss
        )

        if not torch.isfinite(loss):
            restore_rl_backup(model)
            return None

        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), float(CFG["rl_max_grad_norm"]))
        optimizer.step()
        last_loss = loss.item()

    return last_loss
