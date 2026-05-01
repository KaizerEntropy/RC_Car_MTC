# MTC Club Recruitment Project

Modular autonomous RC-car software for a Raspberry Pi and Arduino Uno. The Raspberry Pi handles camera input, perception, model inference, safety logic, and logging. The Arduino Uno acts as the low-level steering and throttle bridge.

## What This Project Does

This project is designed for toy / RC-car style autonomous driving, not real cars.

The software supports three main workflows:

- `collect`: a human drives the car and records camera frames plus actions
- `train_bc`: the model learns offline through behavioural cloning
- `run`: the trained model drives autonomously with safety rules around it
- `calibrate`: an operator tunes steering trim, steering limits, and speed scaling safely

There is also one optional experimental feature:

- online RL during `run`, enabled only when you intentionally use the experimental profile

The RL path is kept as a novelty feature in this project, but it is still not
the recommended default driving path. It now uses a safer PPO-style fine-tuning
approach with a value estimate, action distributions, conservative update
controls, optional backbone freezing, and rollback if the recent reward window
degrades too far during live learning.

Traffic-light and stop-sign logic are also optional and can be turned on only for tracks that actually need them.

## Recommended Workflow

For an RC car, the recommended path is:

1. `collect` data by manually driving the car
2. `train_bc` offline on that recorded data
3. `run` the trained model autonomously

Recommended defaults:

- use the `safe` runtime profile
- keep online RL disabled
- keep traffic-light logic disabled unless your track needs it
- use strict Arduino mode for real hardware runs

## Current Architecture

```text
MTC_Club_Recruitment_Project/
├── README.md
├── requirements.txt
├── driver_agent.py
├── configs/
│   ├── default.yaml
│   ├── pi_camera.yaml
│   └── vehicle_calibration.yaml
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── constants.py
│   ├── runtime.py
│   ├── perception/
│   │   ├── preprocess.py
│   │   ├── lane_detection.py
│   │   ├── traffic_signal.py
│   │   └── collision.py
│   ├── models/
│   │   └── drivernet.py
│   ├── control/
│   │   ├── controller.py
│   │   ├── reward.py
│   │   └── safety.py
│   ├── hardware/
│   │   ├── arduino_serial.py
│   │   ├── motor_controller.py
│   │   └── camera.py
│   ├── training/
│   │   ├── behavioural_cloning.py
│   │   ├── online_rl.py
│   │   └── replay_buffer.py
│   └── utils/
│       ├── logging.py
│       └── signals.py
├── scripts/
│   ├── run_pi.sh
│   ├── collect_bc.sh
│   └── train_bc.sh
├── arduino/
│   └── driver_motor_bridge/
│       └── driver_motor_bridge.ino
├── data/
├── checkpoints/
├── logs/
├── tests/
└── docs/
```

## Main Components

### `src/perception/`

Contains the camera-image processing logic:

- preprocessing for the neural network
- lane detection
- optional traffic light / stop sign detection
- optional collision heuristic

### `src/models/`

Contains `DriverNet`, a lightweight neural network that predicts:

- steering
- speed
- obstacle probability proxy

### `src/control/`

Contains the logic that turns raw model predictions into safer drive commands:

- reward calculation
- safety overrides
- final control dispatch

### `src/hardware/`

Contains the low-level hardware access:

- camera opening
- serial packet encoding
- motor-controller abstraction

### `src/training/`

Contains the learning logic:

- manual data collection
- offline behavioural cloning
- optional experimental online RL with PPO-style fine-tuning

## YAML Configuration

The project now reads the YAML files in `configs/`:

- [configs/default.yaml](./configs/default.yaml): runtime defaults, feature flags, and safe-vs-experimental settings
- [configs/pi_camera.yaml](./configs/pi_camera.yaml): camera size and FPS preferences
- [configs/vehicle_calibration.yaml](./configs/vehicle_calibration.yaml): steering trim, steering limits, speed scaling, and reference pulse values

Important configurable features:

- `enable_traffic_signals`
- `enable_stop_sign_detection`
- `enable_collision_heuristic`
- `enable_online_rl`
- `runtime_profile`
- `hardware_mode`
- `dry_run`
- `camera_preview_in_calibration`

Many of the values that used to be hardcoded in Python are now tunable from
YAML, including:

- lane-detection thresholds
- traffic-signal morphology thresholds
- collision-heuristic thresholds
- behavioural-cloning training settings
- PPO-style online RL settings
- manual data-collection step sizes
- calibration adjustment step sizes
- optional failure-frame capture settings

At startup, the code now validates the YAML-backed config so obviously invalid
values fail early instead of failing later during a run.

## Runtime Profiles

### Safe profile

Intended for normal RC-car use.

- online RL disabled
- hardware should usually be `strict`
- predictable behaviour preferred over experimentation

### Experimental profile

Intended for research and testing.

- can enable online RL
- may use more aggressive experimentation
- can freeze the visual backbone so RL mostly adapts the smaller decision heads
- can roll back to the pre-RL checkpoint when recent rewards fall below a configured floor
- should be tested carefully before real driving

## Hardware Modes

### `strict`

If the Arduino is missing, startup fails immediately. This is the recommended mode for real RC-car runs.

### `sim_ok`

If the Arduino is missing, the project falls back to software-only simulation behavior. This is only meant for development.

## Dry Run

`dry_run` keeps the full software stack running while preventing live steering
and throttle commands from being sent to hardware.

This is useful when you want to:

- test the full perception and decision pipeline
- inspect logs and HUD output
- avoid moving the RC car during development

## Commands

Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Collect behavioural-cloning data:

```bash
python3 driver_agent.py --mode collect --source 0
```

Train offline with behavioural cloning:

```bash
python3 driver_agent.py --mode train_bc
```

Open interactive calibration mode:

```bash
python3 driver_agent.py --mode calibrate
```

Open calibration mode with live camera preview:

```bash
python3 driver_agent.py --mode calibrate --camera_preview
```

Run in safe autonomous mode:

```bash
python3 driver_agent.py --mode run --source 0
```

Run with traffic-light logic enabled:

```bash
python3 driver_agent.py --mode run --source 0 --traffic_signals on
```

Run with experimental online RL:

```bash
python3 driver_agent.py --mode run --source 0 --runtime_profile experimental --online_rl
```

Allow startup without an Arduino during development:

```bash
python3 driver_agent.py --mode run --source 0 --hardware_mode sim_ok
```

Run the full autonomy stack without moving hardware:

```bash
python3 driver_agent.py --mode run --source 0 --dry_run
```

## Output Files

- `data/samples/bc_data.pth`: collected behavioural-cloning dataset
- `checkpoints/driver_bc.pth`: offline BC checkpoint
- `checkpoints/driver_latest.pth`: last saved model after a run
- `logs/runs/runtime.log`: runtime logs
- `logs/diagnostics/failure_frames/`: optional saved diagnostic images when enabled

## Arduino Side

The Arduino firmware lives at:

[arduino/driver_motor_bridge/driver_motor_bridge.ino](./arduino/driver_motor_bridge/driver_motor_bridge.ino)

It:

- receives 5-byte packets from the Pi
- validates framing and checksum
- converts commands into PWM for steering and throttle
- stops the car if commands stop arriving

## Notes

- The safe profile plus behavioural cloning is the recommended RC-car setup.
- Online RL is intentionally treated as experimental.
- Traffic-light support is optional because many RC tracks do not need it.
- Calibration mode can save updated vehicle settings back into `configs/vehicle_calibration.yaml`.
- Calibration saves now create timestamped backup files before overwriting the main YAML.
- Dry run is useful for software validation without physically moving the car.
- Run mode now prints a shutdown summary with average reward, lane confidence, and key event counts.
- The code is modular now, so the README and docs should be read from the `src/` architecture, not from the old single-file design.
