# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability, please **do not** open a public issue. Instead:

1. Email the maintainers privately
2. Include:
   - Description of the vulnerability
   - Steps to reproduce it
   - Potential impact
   - Suggested fix (if you have one)

We will:
- Acknowledge receipt within 48 hours
- Investigate and determine severity
- Provide a timeline for fixes
- Notify you when the fix is released

## Security Best Practices

When using this project:

1. **Update regularly**: Keep dependencies up to date
   ```bash
   pip install --upgrade -r requirements.txt
   ```

2. **Review YAML configs**: Sensitive settings in `configs/`:
   - Don't commit API keys or passwords
   - Use `.gitignore` to exclude sensitive files

3. **Hardware security**:
   - Physically secure the RC car and Pi
   - Don't expose Pi to untrusted networks
   - Use strong passwords for SSH access

4. **Model safety**:
   - Only use models trained on data you trust
   - Verify model checksums before loading
   - Test models offline before deployment

5. **Serial communication**:
   - Arduino operates locally, no network exposure
   - Ensure USB cable is physically secure
   - Validate serial packet checksums

## Supported Versions

| Version | Status | Support Until |
|---------|--------|---------------|
| Latest | Supported | Current |
| Previous | Limited | 6 months |
| Older | Unsupported | N/A |

## Dependencies

Security updates for key dependencies:
- **PyTorch**: Follow security advisories at https://pytorch.org
- **OpenCV**: Check https://github.com/opencv/opencv/security
- **Python**: Follow PEP 619 for version support timelines

## Responsible Disclosure

We appreciate your help improving security. Please be responsible:
- Give us time to fix before public disclosure
- Don't access data or resources beyond scope
- Avoid disruption to service or data
- Follow applicable laws and regulations

Thank you for helping keep this project secure!
