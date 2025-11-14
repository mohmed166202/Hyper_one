# Security Policy

## Supported Versions

We release patches for security vulnerabilities. Currently supported versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please follow these steps:

1. **Do NOT** open a public issue
2. Email the details to [your-security-email@example.com] with:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will:
- Acknowledge receipt within 48 hours
- Provide an estimated timeline for a fix
- Keep you informed of the progress
- Credit you in the fix announcement (unless you prefer to remain anonymous)

## Security Best Practices

When using this project:

### Data Security
- **Never commit sensitive data** to Git repositories
- Keep Excel data files with business information private
- Use `.gitignore` to exclude data files
- Consider encrypting sensitive data at rest

### Dependencies
- Regularly update dependencies: `pip install -r requirements.txt --upgrade`
- Review security advisories for packages
- Use virtual environments to isolate dependencies

### API Keys & Credentials
- Never hardcode credentials in source code
- Use environment variables for sensitive configuration
- Keep `.env` files out of version control
- Use `.env.example` as a template

### Dashboard Security
- Don't expose the Streamlit dashboard to public internet without authentication
- Use HTTPS in production
- Implement proper access controls
- Monitor for unusual activity

### Code Security
- Validate all user inputs
- Sanitize data before processing
- Use parameterized queries if connecting to databases
- Keep error messages generic (don't expose system details)

## Known Security Considerations

1. **Data Privacy**: This application processes potentially sensitive retail data
2. **File Upload**: Ensure only trusted Excel files are processed
3. **Network Access**: Dashboard should be run in trusted networks
4. **Authentication**: Consider adding authentication for production deployments

## Security Updates

We regularly monitor dependencies for security issues and will:
- Update vulnerable packages promptly
- Notify users of critical security updates
- Provide migration guides when necessary

## Compliance

Users are responsible for ensuring their use of this software complies with:
- Data protection regulations (GDPR, etc.)
- Local privacy laws
- Industry-specific requirements
- Internal security policies

For questions about security, contact: [your-email@example.com]

