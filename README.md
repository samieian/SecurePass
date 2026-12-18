# SecurePass 🔐

**A private, offline password generator for Windows.**  
Developed by **Samieian** · Latest release: **2.6.6**

SecurePass generates cryptographically random passwords without storing or transmitting them. Its animated dark-purple desktop interface features rounded islands, smooth scrolling, a custom title bar, a password-strength estimate, and a branded lock icon.

## Features
- Scroll stability fix: single mouse-wheel handler with immediate movement, no competing animations
- Performance improvements: less UI redraw overhead, responsive scrolling, lower CPU usage while animations are enabled
- Genuinely rounded outer Windows window corners, not only rounded internal cards
- Dedicated sidebar credit: **Developed By Samieian**
- Secure randomness using Python's `secrets` module
- Configurable length: **10–15 characters**
- Lowercase, uppercase, numbers and special symbols, with at least one of each selected group
- Instant generation, show/hide, copy to clipboard
- Clipboard clearing after 30 seconds if still unchanged and the app remains open
- Inertial scroll, animated strength bar, animated password reveal, colorful interactive controls
- **Motion** switch for reducing decorative animations
- Windows installer with Start Menu and desktop shortcut

> **Security:** Passwords are generated locally. Clipboard contents may still be accessible to other applications until cleared. Entropy is an estimate, not a guarantee of account security.

## Download

Download the latest **SecurePass-Setup.exe** from [Releases](https://github.com/samieian/SecurePass/releases) when the Windows build finishes. The build workflow is visible in [Actions](https://github.com/samieian/SecurePass/actions/workflows/securepass-windows.yml).

The downloadable installer is not necessarily digitally signed; Windows SmartScreen may show a warning for unrecognized publishers. Don't disable system protections. Code signing requires a trusted Authenticode certificate.

## Run from source

Requires Python 3.12+ on Windows.

```powershell
py -m pip install -r requirements.txt
py app.py
```

To run the tests:

```powershell
py -m unittest discover -s tests -v
```

To build the installer locally, generate an icon with `py make_icon.py`, use PyInstaller for the EXE, and compile `installer.iss` with Inno Setup 6. The GitHub Actions workflow does this automatically.

## Project structure

```text
SecurePass/
├── app.py                       # Animated desktop interface
├── password_generator.py        # Cryptographically secure generation
├── make_icon.py                 # Purple padlock icon
├── SecurePass.pyw               # Windowed Python launcher
├── installer.iss                # Inno Setup configuration
├── build_windows.bat            # Local build helper
├── requirements.txt
├── tests/test_password_generator.py
└── .github/workflows/securepass-windows.yml
```

## Privacy and transparency

This project has no account requirement, analytics or password storage. The project is distributed as source code and built through a public GitHub Actions workflow. Users should check the source, dependencies and build provenance before installing.

**Author:** [Samieian](https://github.com/samieian)
