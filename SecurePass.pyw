"""Double-click this file on Windows to launch SecurePass without a console window.

Requires Python with Tkinter; for a standalone executable, download the
Windows artifact built by the repository's GitHub Actions workflow.
"""
from app import SecurePassApp

if __name__ == "__main__":
    SecurePassApp().mainloop()
