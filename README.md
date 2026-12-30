# SecurePass 3.1

**Offline password generator for Windows x64** · Developed By [Samieian](https://github.com/samieian)

[Download the Windows installer](https://github.com/samieian/SecurePass/releases/latest/download/SecurePass-Setup.exe) · [Releases](https://github.com/samieian/SecurePass/releases) · [Builds](https://github.com/samieian/SecurePass/actions)

![SecurePass desktop showing a sample password](preview.png)

## What's new

- VexPlayer-inspired sidebar, ribbon banner and fixed generation bar.
- Open Appearance to choose Midnight, Purple, Arctic or Black. Open Shortcuts for the keyboard guide.

- A single resizable workspace with native Windows controls and no scrolling.
- Optional motion and a one-click visibility toggle.
- Choose Standard, Letters + digits, or Digits only. Adjust the length from 10 to 15 and toggle individual character groups. Each change generates a fresh password.
- A visible 30-second clipboard countdown. Generating another password leaves the previous copy on its original timer.
- Session-only preferences. No password history or analytics.

| Key | Action |
| --- | --- |
| Ctrl+G | Generate |
| Ctrl+C | Copy |
| Ctrl+H | Show or hide |
| Esc | Hide |
| Tab / Shift+Tab | Move focus |
| Enter / Space | Activate focused control |

## Privacy

The generator uses Python's `secrets` module and includes at least one character from each enabled group. The bit estimate uses length and alphabet size, so it can overstate actual entropy. The digits-only preset has a smaller character pool.

SecurePass attempts to clear an unchanged copy after 30 seconds or on normal exit. Other apps and Windows clipboard history may keep copies. The installer may be unsigned. Keep Windows protections enabled.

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

