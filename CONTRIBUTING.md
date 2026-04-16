# Contributing to MTC Club Recruitment Project

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/yourusername/MTC_Club_Recruitment_Project.git
   cd MTC_Club_Recruitment_Project
   ```
3. Create a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install pytest pytest-cov  # for testing
   ```

## Making Changes

### Code Style

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) conventions
- Use 4 spaces for indentation
- Aim for descriptive variable and function names
- Keep lines under 100 characters where reasonable

### Type Hints

Add type hints to function signatures:
```python
def estimate_lane(frame: np.ndarray) -> tuple:
    """Returns (lane_center_x, confidence)."""
    ...
```

### Documentation

- Add docstrings to all public functions
- Use triple quotes for docstrings
- Follow the existing docstring format in the codebase

### Commits

- Write clear, concise commit messages
- Use imperative mood: "Add feature" not "Added feature"
- Reference issues when relevant: "Fix #123"
- Keep commits focused and atomic

**Good commit messages:**
```
Add traffic signal detection for yellow lights
Fix: handle missing lane edges gracefully
Improve: speed up preprocessing by 20%
```

**Bad commit messages:**
```
update
fix stuff
asdf
```

## Testing

### Running Tests

```bash
# Run all tests
python3 -m pytest tests/ -v

# Run specific test file
python3 -m pytest tests/test_safety.py -v

# Run with coverage report
python3 -m pytest --cov=src tests/
```

### Writing Tests

When adding new features, include tests:
- Create test files in `tests/` directory
- Use descriptive test names: `test_safety_applies_brake_on_collision()`
- Test both normal and edge cases

Example:
```python
def test_safe_control_stops_on_red_light():
    """Verify safety layer stops car at red light."""
    steering, speed = safe_control(
        steering=0.5, speed=0.7,
        lane_conf=0.9, collision=False,
        signal=TrafficSignal.RED
    )
    assert steering == 0.0
    assert speed == 0.0
```

## Submitting Changes

1. Create a feature branch:
   ```bash
   git checkout -b feature/my-feature
   ```

2. Make your changes and commit:
   ```bash
   git add .
   git commit -m "Add: detailed description of changes"
   ```

3. Push to your fork:
   ```bash
   git push origin feature/my-feature
   ```

4. Open a Pull Request on GitHub:
   - Provide a clear title and description
   - Reference related issues
   - Explain why the change is needed
   - Include any relevant test results

## Pull Request Guidelines

- **One feature per PR**: Keep PRs focused and reviewable
- **Test your changes**: Run tests locally before submitting
- **Update documentation**: If your change affects user-facing behavior, update docs
- **Be responsive**: Address review comments promptly
- **Keep it clean**: Rebase and squash commits if requested

## Reporting Bugs

Found a bug? Please report it by:

1. Checking if it's already reported in [Issues](../../issues)
2. Creating a new issue with:
   - **Title**: Clear, concise description
   - **Environment**: Python version, OS, hardware (Pi/dev machine)
   - **Steps to reproduce**: Exact steps to trigger the bug
   - **Expected behavior**: What should happen
   - **Actual behavior**: What actually happened
   - **Logs**: Any error messages or relevant logs from `logs/runs/`

## Proposing Enhancements

Have an idea for improvement? Please:

1. Check [Issues](../../issues) to see if it's already proposed
2. Create a new issue with `[ENHANCEMENT]` prefix
3. Describe the feature and why it would be useful
4. Provide examples if applicable

## Areas for Contribution

- **Perception**: Improve lane detection, traffic signal detection
- **Safety**: Enhance safety override logic
- **Performance**: Optimize inference speed, reduce memory usage
- **Documentation**: Clarify docs, add tutorials
- **Testing**: Expand test coverage, add integration tests
- **Features**: Add new capabilities (e.g., IMU support, multi-model ensembles)

## Project Maintainers

Core maintainers will:
- Review PRs within 1 week
- Provide constructive feedback
- Merge approved PRs
- Release periodic updates

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Help others learn and improve
- Focus on the code, not the person

## Questions?

- Check existing documentation in `docs/`
- Review similar code in the codebase
- Ask in your PR or open an issue

Thank you for contributing!
