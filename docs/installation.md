# TemporalGuard — Installation & Setup Guide

## 1. System Requirements
- **Operating System**: Windows 11 / 10 (AMD64) or Linux (Ubuntu 22.04+).
- **Python**: Python 3.11, 3.12, 3.13, or 3.14.
- **Git**: Installed and available in PATH.

---

## 2. Quickstart Installation (Isolated Virtual Environment)
1. Clone the repository and enter the workspace:
   ```bash
   cd c:\Users\Ram\Desktop\TemporalGuard
   ```
2. Create and activate a dedicated virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Upgrade pip and install dependencies:
   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -e .[test]
   ```
4. Verify the test suite:
   ```powershell
   pytest -v tests/
   ```
