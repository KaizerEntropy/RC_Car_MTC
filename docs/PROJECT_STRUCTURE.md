# Project Structure

## Present Structure

The project is now implemented in the modular layout that the earlier design document proposed.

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
│   │   ├── __init__.py
│   │   ├── preprocess.py
│   │   ├── lane_detection.py
│   │   ├── traffic_signal.py
│   │   └── collision.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── drivernet.py
│   ├── control/
│   │   ├── __init__.py
│   │   ├── safety.py
│   │   ├── reward.py
│   │   └── controller.py
│   ├── hardware/
│   │   ├── __init__.py
│   │   ├── arduino_serial.py
│   │   ├── motor_controller.py
│   │   └── camera.py
│   ├── training/
│   │   ├── __init__.py
│   │   ├── behavioural_cloning.py
│   │   ├── online_rl.py
│   │   └── replay_buffer.py
│   └── utils/
│       ├── __init__.py
│       ├── logging.py
│       └── signals.py
├── scripts/
│   ├── run_pi.sh
│   ├── collect_bc.sh
│   ├── train_bc.sh
│   └── calibrate.sh
├── arduino/
│   └── driver_motor_bridge/
│       └── driver_motor_bridge.ino
├── data/
│   ├── raw/
│   ├── processed/
│   └── samples/
├── checkpoints/
├── logs/
│   ├── runs/
│   └── diagnostics/
├── tests/
│   ├── test_serial_protocol.py
│   ├── test_reward.py
│   ├── test_safety.py
│   └── test_preprocess.py
└── docs/
    ├── PROJECT_STRUCTURE.md
    └── RASPBERRY_PI_ARDUINO_IMPLEMENTATION.md
```

## What Each Part Does

### `driver_agent.py`

Thin launcher script. It exists so the project can still be started with a simple root-level command.

### `configs/`

Stores YAML configuration used by the runtime.

- `default.yaml`: feature flags, safe defaults, and runtime behavior
- `pi_camera.yaml`: camera settings
- `vehicle_calibration.yaml`: software calibration and hardware reference values

### `src/main.py`

Command-line interface. Parses mode selection and runtime options, then starts the project.

### `src/config.py`

Loads built-in defaults and overlays them with YAML settings from `configs/`.

### `src/constants.py`

Holds shared enums such as `TrafficSignal`.

### `src/runtime.py`

Contains the top-level application flow:

- open camera
- connect Arduino
- choose safe vs experimental runtime behavior
- support dry-run behavior
- validate config on startup
- run autonomous loop
- collect data
- train offline
- calibrate steering and speed settings
- capture optional failure frames
- print run summaries

### `src/perception/`

Vision and scene understanding:

- `preprocess.py`: image preparation for the network
- `lane_detection.py`: classical lane detection
- `traffic_signal.py`: optional traffic-light and stop-sign detection
- `collision.py`: optional collision heuristic

### `src/models/`

Neural-network definitions.

- `drivernet.py`: lightweight CNN used for steering and speed prediction

### `src/control/`

Driving policy and safety behavior:

- `reward.py`: reward computation for experimental RL
- `safety.py`: final safety overrides
- `controller.py`: final hardware command dispatch

### `src/hardware/`

Hardware-facing code:

- `arduino_serial.py`: packet encoding and serial communication
- `motor_controller.py`: high-level motor interface
- `camera.py`: camera opening and camera-property setup

### `src/training/`

Learning-related code:

- `behavioural_cloning.py`: data collection and offline BC training
- `online_rl.py`: optional live learning path
- `replay_buffer.py`: short-term memory used by online RL

### `src/utils/`

Shared helper code:

- `logging.py`: runtime log writing
- `runtime_options.py`: merges CLI flags with YAML-backed runtime settings
- `signals.py`: OS signal handling for clean shutdown

### `scripts/`

Convenience launch scripts for Raspberry Pi use.

### `data/`

Stores datasets and captured data. `data/samples/` is where behavioural-cloning data is saved.

### `checkpoints/`

Stores trained model weights.

### `logs/`

Stores runtime logs and future diagnostics.

### `tests/`

Contains lightweight verification tests for:

- serial framing
- reward logic
- safety logic
- preprocessing shape assumptions

## Safe Vs Experimental Design

The current architecture intentionally separates two styles of use:

### Safe path

- collect data
- train behavioural cloning offline
- run autonomous mode without online RL

### Experimental path

- optionally enable online RL
- optionally enable more research-oriented features during testing

This distinction exists because live learning is much less predictable than offline behavioural cloning and should not be the default RC-car workflow.
