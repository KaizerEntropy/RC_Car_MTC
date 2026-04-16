# Installation Guide

## Requirements

### Hardware (for running on RC car)
- **Raspberry Pi 4** (recommended 4GB RAM minimum)
- **Arduino Uno**
- **Raspberry Pi Camera V2** or USB webcam
- **RC car chassis** with servo and ESC

### Software
- **Python 3.8 or higher**
- **pip** (Python package manager)
- **git** (for cloning the repository)

### Development Machine (Linux/macOS/Windows)
- Python 3.8+
- No special hardware required (can run in simulation mode)

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/MTC_Club_Recruitment_Project.git
cd MTC_Club_Recruitment_Project
```

### 2. Create Virtual Environment

**On Linux/macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**On Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Test Installation

```bash
# Try collecting help (no hardware needed)
python3 driver_agent.py --help

# Test basic import
python3 -c "import torch; import cv2; import numpy as np; print('All imports OK')"
```

## Raspberry Pi Setup

### 1. Fresh Raspberry Pi OS Installation

1. Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
2. Prepare microSD card (32GB+ recommended)
3. Select: Raspberry Pi OS (64-bit)
4. Enable SSH and set default password during setup
5. Boot and connect to network

### 2. Update System

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv git
```

### 3. Clone and Setup

```bash
cd ~
git clone https://github.com/yourusername/MTC_Club_Recruitment_Project.git
cd MTC_Club_Recruitment_Project
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Enable Camera Interface

```bash
# Open Raspberry Pi configuration
sudo raspi-config
```
- Navigate to: **3. Interface Options**
- Select: **I1 Camera**
- Enable it
- Reboot: `sudo reboot`

### 5. Enable Serial (for Arduino)

```bash
sudo raspi-config
```
- Navigate to: **3. Interface Options**
- Select: **I6 Serial Port**
- No login shell: **Yes**
- Enable serial device: **Yes**
- Reboot: `sudo reboot`

### 6. Upload Arduino Firmware

1. Connect Arduino Uno to Raspberry Pi via USB
2. On Pi, install Arduino CLI:
   ```bash
   sudo apt install -y arduino-cli
   ```
3. Find Arduino port:
   ```bash
   ls /dev/ttyUSB* /dev/ttyACM*
   # Usually /dev/ttyACM0 or /dev/ttyUSB0
   ```
4. Upload firmware:
   ```bash
   arduino-cli compile --fqbn arduino:avr:uno arduino/driver_motor_bridge/
   arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno arduino/driver_motor_bridge/
   ```

## Development Machine Setup

### For Testing/Development Without Hardware

```bash
git clone https://github.com/yourusername/MTC_Club_Recruitment_Project.git
cd MTC_Club_Recruitment_Project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run in Simulation Mode

```bash
# No hardware needed, uses default camera or video file
python3 driver_agent.py --mode run --source 0 --hardware_mode sim_ok --dry_run
```

## GPU Acceleration (Optional)

### PyTorch with CUDA (NVIDIA GPU)

```bash
pip uninstall torch -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### PyTorch with ROCm (AMD GPU)

```bash
pip uninstall torch -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm5.7
```

### PyTorch on Raspberry Pi CPU

CPU version is installed by default. For Pi 4, inference speed is ~5-10 FPS.

## Troubleshooting

### ModuleNotFoundError: No module named 'torch'

```bash
# Ensure virtual environment is activated
source .venv/bin/activate

# Reinstall torch
pip install torch torchvision torchaudio
```

### Camera Not Detected

```bash
# Check if camera is enabled
raspi-config  # On Pi only

# Test camera
python3 -c "import cv2; cap = cv2.VideoCapture(0); ret = cap.read(); print('Camera OK' if ret[0] else 'Camera failed')"
```

### Arduino Not Found

```bash
# Check available serial ports
ls /dev/ttyUSB* /dev/ttyACM*

# If empty, Arduino may not be connected or drivers missing
# Try: sudo apt install arduino

# Specify port explicitly
python3 driver_agent.py --mode run --source 0
# Edit configs/default.yaml if port is non-standard
```

### Import Errors with OpenCV

```bash
# On Raspberry Pi, OpenCV might have system library dependencies
sudo apt install -y libatlas-base-dev libjasper-dev libqtgui4 libqt4-test
pip install --upgrade opencv-python
```

### Out of Memory During Training

```bash
# Reduce batch size in configs/default.yaml
batch_size: 4  # Was 8, reduce to fit in memory
```

### Slow Performance on Raspberry Pi

To profile and optimize:
```bash
# Check what's slow with dry_run
python3 driver_agent.py --mode run --dry_run

# Monitor resource usage
watch -n 1 'free -m && top -bn1 | head -n 10'
```

## Verification

After installation, verify everything works:

```bash
# 1. Run tests
python3 -m pytest tests/ -v

# 2. Check imports
python3 -c "from src.models.drivernet import DriverNet; from src.hardware.camera import open_camera; print('Imports OK')"

# 3. Test CLI
python3 driver_agent.py --help

# 4. Dry run (if hardware available)
python3 driver_agent.py --mode run --dry_run
```

## Next Steps

1. Read [README.md](README.md) for usage examples
2. Check [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) for architecture overview
3. For Raspberry Pi specifics, see [docs/RASPBERRY_PI_ARDUINO_IMPLEMENTATION.md](docs/RASPBERRY_PI_ARDUINO_IMPLEMENTATION.md)
4. Run `--help` to see all available options:
   ```bash
   python3 driver_agent.py --help
   ```

## Support

For issues:
1. Check existing [GitHub Issues](../../issues)
2. Search the [documentation](docs/)
3. Create a new issue with logs and error messages

For questions:
1. Review the code comments
2. Check docstrings: `python3 -c "from src.main import main; help(main)"`
3. Open a discussion on GitHub
