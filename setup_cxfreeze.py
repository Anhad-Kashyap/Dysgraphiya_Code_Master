#!/usr/bin/env python3
"""
cx_Freeze setup script for Disgraphia Detection Suite
Alternative to PyInstaller that often works better with complex dependencies
"""

import sys
import os
from pathlib import Path

# Try to import cx_Freeze
try:
    from cx_Freeze import setup, Executable
except ImportError:
    print("❌ cx_Freeze not installed!")
    print("Installing cx_Freeze...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "cx_Freeze"])
    from cx_Freeze import setup, Executable

# Build options
build_options = {
    'packages': [
        'tkinter',
        'tkinter.ttk', 
        'tkinter.messagebox',
        'tkinter.simpledialog',
        'subprocess',
        'threading',
        'datetime',
        'os',
        'sys',
    ],
    'excludes': [
        'test',
        'unittest',
        'distutils',
    ],
    'include_files': [
        ('utils', 'utils'),
        ('games', 'games'),
        ('config.json', 'config.json'),
    ],
    'zip_include_packages': ['encodings', 'importlib'],
}

# Base for GUI applications (no console)
base = 'Win32GUI' if sys.platform == 'win32' else None

# Executable definition
executables = [
    Executable(
        'main_app.py',
        base=base,
        target_name='DisgraphiaDetectionSuite.exe',
        icon=None,  # Add icon path here if you have one
    )
]

# Setup
setup(
    name='DisgraphiaDetectionSuite',
    version='1.0',
    description='Disgraphia Detection Suite - Assessment Tools',
    options={'build_exe': build_options},
    executables=executables,
)

print("\n" + "="*60)
print("🎉 cx_Freeze setup completed!")
print("📁 Check the 'build' folder for your executable")
print("="*60) 