# Raspberry Pi And Arduino Uno Implementation Guide

## Goal

This guide explains how to deploy the current modular project on an RC car using:

- Raspberry Pi as the vision and decision-making computer
- Raspberry Pi camera as the image source
- Arduino Uno as the steering and throttle bridge

## Hardware Split

### Raspberry Pi responsibilities

- open the camera
- preprocess images
- run the neural network
- estimate lane position
- optionally detect traffic lights / stop signs
- optionally perform experimental online RL
- apply safety rules
- send final steering and speed commands to the Arduino

### Arduino Uno responsibilities

- receive the 5-byte command packet
- validate framing and checksum
- output PWM for steering servo and ESC
- stop the car if the Pi stops sending commands

## Firmware Location

Arduino firmware:

[arduino/driver_motor_bridge/driver_motor_bridge.ino](../arduino/driver_motor_bridge/driver_motor_bridge.ino)

## Configuration Files

The runtime now uses the YAML files in `configs/`.

### `configs/default.yaml`

Controls:

- safe vs experimental runtime profile
- traffic-light feature on/off
- stop-sign feature on/off
- collision heuristic on/off
- online RL on/off
- strict vs simulation-friendly hardware mode
- dry-run on/off
- camera preview preference during calibration
- lane / signal / collision tuning values
- behavioural-cloning tuning values
- PPO-style online RL tuning values
- failure-frame capture settings

### `configs/pi_camera.yaml`

Controls:

- camera source
- frame width
- frame height
- FPS target

### `configs/vehicle_calibration.yaml`

Controls:

- steering trim
- steering output limit
- speed scaling
- reference PWM values used by the Arduino notes

## Recommended RC-Car Workflow

For most RC cars, use this path:

1. Manually collect training data
2. Train behavioural cloning offline
3. Run autonomous mode with safe defaults

Recommended defaults:

- `runtime_profile: safe`
- `hardware_mode: strict`
- `enable_online_rl: false`
- `enable_traffic_signals: false` unless your track needs them

## Commands

### Collect manual training data

```bash
python3 driver_agent.py --mode collect --source 0
```

This records:

- what the camera saw
- what the human driver did

Output file:

- `data/samples/bc_data.pth`

### Train behavioural cloning offline

```bash
python3 driver_agent.py --mode train_bc
```

This creates:

- `checkpoints/driver_bc.pth`

### Run autonomous mode

```bash
python3 driver_agent.py --mode run --source 0
```

### Run autonomous mode with traffic-light logic forced on

```bash
python3 driver_agent.py --mode run --source 0 --traffic_signals on
```

### Run in experimental mode with online RL

```bash
python3 driver_agent.py --mode run --source 0 --runtime_profile experimental --online_rl
```

### Open calibration mode

```bash
python3 driver_agent.py --mode calibrate
```

Calibration mode lets you:

- test steering and speed commands manually
- tune steering trim
- tune steering limit
- tune speed scaling
- save those settings back into `configs/vehicle_calibration.yaml`

### Open calibration mode with camera preview

```bash
python3 driver_agent.py --mode calibrate --camera_preview
```

### Allow startup without Arduino

```bash
python3 driver_agent.py --mode run --source 0 --hardware_mode sim_ok
```

Use this only for development. For real RC-car driving, keep strict mode.

### Run without moving the car

```bash
python3 driver_agent.py --mode run --source 0 --dry_run
```

This keeps the software active but suppresses live hardware commands.

## Safe Vs Experimental Profiles

### Safe profile

Best for normal RC-car use.

- online RL blocked
- stable behaviour preferred
- intended for collect -> train_bc -> run workflow

### Experimental profile

Best for research and testing.

- online RL allowed
- can be used to try live adaptation
- now uses a safer PPO-style fine-tuning path instead of the earlier rough reward-only update
- can freeze the low-level visual backbone during RL for safer fine-tuning
- can automatically roll back when the recent reward window falls below a configured floor
- should be treated carefully because it is less predictable

## Traffic-Light Logic

Traffic-light and stop-sign detection are optional across the codebase now.

Why this matters:

- many RC tracks do not use traffic signals
- disabling unused perception reduces false positives
- simpler tracks usually benefit from simpler logic

Suggested default:

- leave it off unless your track includes signal tasks

## Hardware Modes

### Strict mode

- startup fails if the Arduino is missing
- recommended for real RC-car runs

### sim_ok mode

- missing Arduino falls back to software-only mode
- useful for local development or video-only testing

## Bring-Up Checklist

Before a real RC-car run:

- camera connected
- Arduino connected
- correct serial port in config
- steering trim checked
- speed scaling kept conservative
- safe profile selected
- traffic-light logic enabled only if needed
- online RL disabled unless intentionally experimenting
- dry-run disabled for actual driving

## Runtime Outputs

The project now writes to:

- `data/samples/bc_data.pth`
- `checkpoints/driver_bc.pth`
- `checkpoints/driver_latest.pth`
- `logs/runs/runtime.log`
- optional failure images in `logs/diagnostics/failure_frames/`

At the end of a run, the software also prints a compact summary with:

- total frames
- average reward
- average lane confidence
- safety-intervention count
- collision count
- red / stop event count

## Best-Practice Recommendation

For a first good RC-car deployment:

- collect your own track data
- train BC offline
- run with safe profile
- keep hardware strict
- keep online RL off
- keep traffic-light logic off unless the track requires it
