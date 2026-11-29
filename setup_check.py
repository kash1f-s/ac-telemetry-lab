"""
setup_check.py - run this once to check your Python setup is ready.

    python setup_check.py
"""

import importlib
import platform
import sys

PACKAGES = ["pandas", "numpy", "matplotlib", "plotly", "streamlit", "ipykernel"]


def main():
    problems = 0
    print(f"Python {platform.python_version()}")
    print(f"Running from: {sys.executable}\n")

    if sys.platform != "win32":
        print("NOTE: capture.py only works on Windows. Analysis works anywhere.")

    # The Microsoft Store version of Python is sandboxed, which can stop
    # programs reading AC's shared memory. The python.org version is fine.
    paths = f"{sys.executable} {getattr(sys, '_base_executable', '')}".lower()
    if "windowsapps" in paths or "pythonsoftwarefoundation" in paths:
        print("WARNING: this looks like the Microsoft Store Python.")
        print("         Install Python from python.org instead (tick 'Add python.exe to PATH').")
        problems += 1

    if sys.prefix == sys.base_prefix:
        print("WARNING: no virtual environment is active (see README, step 3).")
        problems += 1

    for name in PACKAGES:
        try:
            importlib.import_module(name)
            print(f"  ok       {name}")
        except ImportError:
            print(f"  MISSING  {name}   (run: pip install -r requirements.txt)")
            problems += 1

    print()
    if problems:
        print(f"{problems} thing(s) to fix before continuing.")
    else:
        print("All good - you're ready to record laps.")
    return problems


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
