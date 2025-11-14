# Contributing to HyperOne Retail Intelligence

Thank you for your interest in contributing to this project! Here are some guidelines to help you get started.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/Hyper_one.git
   cd Hyper_one
   ```
3. **Create a new branch** for your feature or bugfix:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

1. **Install Python 3.8+** if not already installed

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/Mac:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up your data file** in the `data/` directory as described in `data/README.md`

## Code Style

- Follow PEP 8 style guidelines for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Comment complex logic
- Keep functions focused and modular

## Testing

Before submitting your changes:

1. **Test your code** thoroughly
2. **Run the dashboard** to ensure it works:
   ```bash
   streamlit run src/dashboard_app.py
   ```
3. **Check for errors** in the console output

## Submitting Changes

1. **Commit your changes** with clear, descriptive messages:
   ```bash
   git add .
   git commit -m "Add feature: description of your changes"
   ```

2. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

3. **Open a Pull Request** on GitHub with:
   - Clear title describing the change
   - Detailed description of what was changed and why
   - Any relevant issue numbers (e.g., "Fixes #123")

## Reporting Issues

When reporting bugs or requesting features:

- **Use a clear, descriptive title**
- **Describe the expected behavior** vs actual behavior
- **Include steps to reproduce** the issue
- **Provide error messages** or screenshots if applicable
- **Mention your environment** (OS, Python version, etc.)

## Code of Conduct

- Be respectful and inclusive
- Accept constructive criticism gracefully
- Focus on what's best for the project
- Show empathy towards other contributors

## Questions?

Feel free to open an issue for any questions about contributing!

