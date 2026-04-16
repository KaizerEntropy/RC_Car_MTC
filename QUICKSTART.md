# Quick Start Guide

Get your RC car driving in 5 minutes!

## 1. Installation (5 minutes)

```bash
# Clone and setup
git clone https://github.com/yourusername/MTC_Club_Recruitment_Project.git
cd MTC_Club_Recruitment_Project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

See [INSTALLATION.md](INSTALLATION.md) for detailed setup.

## 2. Collect Training Data (5-10 minutes)

```bash
python3 driver_agent.py --mode collect --source 0
```

**Controls:**
- **W** = Speed up
- **S** = Speed down
- **A** = Turn left
- **D** = Turn right
- **Q** = Quit and save

Drive around your track, making various turns and speeds. Collect at least 500-1000 frames.

## 3. Train Model Offline (5 minutes)

```bash
python3 driver_agent.py --mode train_bc
```

The model learns to imitate your driving. Watch the training loss decrease.

## 4. Run Autonomously! 🚗

```bash
python3 driver_agent.py --mode run --source 0
```

Your car should now drive itself!

**Press Q in the window to stop.**

## Common First Runs

### Without Arduino (Development Machine)

```bash
python3 driver_agent.py --mode collect --source 0 --hardware_mode sim_ok
python3 driver_agent.py --mode train_bc
python3 driver_agent.py --mode run --source 0 --hardware_mode sim_ok --dry_run
```

### Without Camera (Using Video File)

```bash
python3 driver_agent.py --mode run --source myvideo.mp4 --dry_run
```

### With Traffic Signals Enabled

```bash
python3 driver_agent.py --mode run --source 0 --traffic_signals on
```

### Experimental: Online Learning

```bash
python3 driver_agent.py --mode run --source 0 --runtime_profile experimental --online_rl
```

## Calibration

If steering doesn't feel right:

```bash
python3 driver_agent.py --mode calibrate --camera_preview
```

Then edit `configs/vehicle_calibration.yaml` to adjust:
- `steering_trim`: nudge steering left/right
- `steering_limit`: max turn angle  
- `speed_limit_scale`: max forward speed

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Low FPS | Add `--hardware_mode sim_ok` |
| Arduino not found | Add `--hardware_mode sim_ok` (for testing) |
| Camera not detected | Try `--source 1` or `--source 2` |
| Out of memory | Reduce `batch_size` in `configs/default.yaml` |
| Lane detection failing | Check lighting, adjust `lane_canny_lo`/`lane_canny_hi` |

## Next Steps

- 📖 Read full [README.md](README.md)
- 🏗️ Explore [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md)
- 🔧 Setup details in [INSTALLATION.md](INSTALLATION.md)
- 💻 Contribute via [CONTRIBUTING.md](CONTRIBUTING.md)

## Testing Everything Works

```bash
# Run unit tests
python3 -m pytest tests/ -v

# Test with dry_run (no movement)
python3 driver_agent.py --mode run --source 0 --dry_run --hardware_mode sim_ok
```

**You're ready to drive!** 🎉
