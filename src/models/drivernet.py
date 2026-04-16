"""Neural-network definition used for RC-car driving decisions."""

import torch
import torch.nn as nn
import torch.optim as optim

from src.config import CHECKPOINT, CFG, checkpoint_exists, device


class DepthwiseSep(nn.Module):
    """Small convolution block that keeps the model light enough for a Pi CPU."""

    def __init__(self, cin, cout, stride=1):
        super().__init__()
        # The depthwise part extracts features cheaply per channel.
        self.dw = nn.Conv2d(cin, cin, 3, stride=stride, padding=1, groups=cin, bias=False)
        # The pointwise part mixes channels back together.
        self.pw = nn.Conv2d(cin, cout, 1, bias=False)
        self.bn = nn.BatchNorm2d(cout)
        self.act = nn.ReLU6()

    def forward(self, x):
        return self.act(self.bn(self.pw(self.dw(x))))


class DriverNet(nn.Module):
    """
    Lightweight autonomous driving network.
    Architecture - ~180k params.

    In plain language:
      The network looks at one processed camera image and predicts four things:
      steering, speed, whether an obstacle may be present, and a value estimate
      used by the optional RL path.
    """

    def __init__(self):
        super().__init__()
        # The stem shrinks the image early so later layers are cheaper.
        self.stem = nn.Sequential(
            nn.Conv2d(3, 16, 3, stride=2, padding=1, bias=False),  # 56x56
            nn.BatchNorm2d(16), nn.ReLU6(),
        )
        # The body extracts progressively richer spatial features.
        self.body = nn.Sequential(
            DepthwiseSep(16, 32, stride=2),   # 28x28
            DepthwiseSep(32, 48, stride=2),   # 14x14
            DepthwiseSep(48, 64, stride=2),   #  7x7
            DepthwiseSep(64, 96, stride=2),   #  4x4
        )
        # Global pooling turns the final feature map into one compact vector.
        self.pool = nn.AdaptiveAvgPool2d(1)   # (B, 96, 1, 1)

        # The shared block learns features useful for all three prediction heads.
        self.shared = nn.Sequential(
            nn.Linear(96, 64), nn.ReLU(),
            nn.Dropout(0.2),
        )
        # Steering head predicts left/right turn amount.
        self.steer_head = nn.Sequential(
            nn.Linear(64, 32), nn.ReLU(),
            nn.Linear(32, 1), nn.Tanh(),       # (-1, 1)
        )
        # Speed head predicts a forward speed fraction.
        self.speed_head = nn.Sequential(
            nn.Linear(64, 32), nn.ReLU(),
            nn.Linear(32, 1), nn.Sigmoid(),    # (0, 1)
        )
        # Obstacle head predicts a logit that becomes a probability later.
        self.obs_head = nn.Sequential(
            nn.Linear(64, 16), nn.ReLU(),
            nn.Linear(16, 1),                  # raw logit -> sigmoid externally
        )
        # Value head estimates how good the current state is for PPO-style RL.
        self.value_head = nn.Sequential(
            nn.Linear(64, 32), nn.ReLU(),
            nn.Linear(32, 1),
        )
        # Log standard deviations define the action distributions used only
        # during optional RL exploration and policy updates.
        self.steer_log_std = nn.Parameter(torch.log(torch.tensor(float(CFG["rl_steer_std_init"]))))
        self.speed_log_std = nn.Parameter(torch.log(torch.tensor(float(CFG["rl_speed_std_init"]))))

    def forward(self, x):
        x = self.stem(x)
        x = self.body(x)
        x = self.pool(x).flatten(1)
        feat = self.shared(x)
        steer = self.steer_head(feat).squeeze(-1)
        speed = self.speed_head(feat).squeeze(-1)
        obs_logit = self.obs_head(feat).squeeze(-1)
        value = self.value_head(feat).squeeze(-1)
        return steer, speed, obs_logit, value

    def action_stds(self, batch_size: int, device_override=None):
        """Return broadcasted action standard deviations for steering and speed."""
        min_std = float(CFG["rl_min_std"])
        tgt_device = device_override or self.steer_log_std.device
        steer_std = torch.clamp(self.steer_log_std.exp(), min=min_std).to(tgt_device).expand(batch_size)
        speed_std = torch.clamp(self.speed_log_std.exp(), min=min_std).to(tgt_device).expand(batch_size)
        return steer_std, speed_std


def build_model():
    """Create the model, create its optimizer, and load a saved BC checkpoint if available."""
    model = DriverNet().to(device)
    # The runtime optimizer is used by optional RL, so it gets its own smaller LR.
    optimizer = optim.Adam(model.parameters(), lr=float(CFG["rl_lr"]))

    # If behavioural-cloning training has already happened, start from that
    # saved checkpoint instead of from random weights.
    if checkpoint_exists():
        model.load_state_dict(torch.load(CHECKPOINT, map_location=device))
        print(f"[INFO] Loaded checkpoint: {CHECKPOINT}")

    return model, optimizer
