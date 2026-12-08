# Building Executable for Disgraphia Detection Suite

This guide will help you create a standalone executable (.exe) file for the Disgraphia Detection Suite that can run on Windows computers without requiring Python to be installed.

## Quick Start (Recommended)

1. **Double-click `build_exe.bat`** - This will automatically build the executable for you
2. Wait for the process to complete (5-15 minutes depending on your system)
3. Find your executable in the `DisgraphiaDetectionSuite_Distribution` folder

## Manual Method

If the batch file doesn't work, follow these steps:

### Prerequisites

- Windows 10 or newer
- Python 3.8+ installed (with pip)
- At least 2GB free disk space
- Internet connection (for downloading dependencies)

### Step 1: Install PyInstaller

Open Command Prompt or PowerShell and run:
```bash
pip install pyinstaller
```

### Step 2: Install Dependencies

Make sure all project dependencies are installed:
```bash
pip install -r requirements.txt
```

### Step 3: Build the Executable

Run the build script:
```bash
python build_executable.py
```

Or use PyInstaller directly:
```bash
pyinstaller build_exe.spec --clean
```

## What You'll Get

After successful build, you'll have:

```
DisgraphiaDetectionSuite_Distribution/
├── DisgraphiaDetectionSuite.exe    # Main executable
└── README.txt                      # User instructions
```

## Distribution

The `DisgraphiaDetectionSuite_Distribution` folder contains everything needed to run the application. You can:

1. **Zip the folder** and share it with users
2. **Copy to USB drives** for distribution
3. **Upload to file sharing services** for download

## Executable Details

- **Size**: ~150-300 MB (includes all dependencies)
- **Startup time**: 5-10 seconds on first run
- **Requirements**: Windows 10+, webcam for games
- **No Python needed** on target computers

## Troubleshooting

### Common Issues

**"Python not found"**
- Install Python from https://python.org
- Make sure "Add Python to PATH" is checked during installation
- Restart Command Prompt after installation

**"Module not found" errors**
- Run: `pip install -r requirements.txt`
- Make sure you're in the project directory

**Build fails with dependency errors**
- Update pip: `python -m pip install --upgrade pip`
- Try: `pip install --upgrade pyinstaller`

**Executable is very large**
- This is normal - it includes OpenCV, MediaPipe, and other large libraries
- Single-file executables are larger but more portable

**Antivirus flags the executable**
- This is common with PyInstaller executables
- Add exception in antivirus software
- Build on the same type of system where you'll distribute

### Build Environment Tips

- **Use virtual environment** for cleaner builds:
  ```bash
  python -m venv build_env
  build_env\Scripts\activate
  pip install -r requirements.txt
  python build_executable.py
  ```

- **Clear previous builds**:
  ```bash
  rmdir /s build dist __pycache__
  ```

## Advanced Configuration

### Custom Icon

To add a custom icon to your executable:

1. Get an `.ico` file (16x16 to 256x256 pixels)
2. Edit `build_exe.spec`
3. Change `icon=None` to `icon='your_icon.ico'`

### Reducing Size

To make a smaller executable:

1. Edit `build_exe.spec`
2. Add more modules to the `excludes` list
3. Remove unused hiddenimports

### Debug Version

For debugging, create a console version:

1. Edit `build_exe.spec`
2. Change `console=False` to `console=True`
3. This will show error messages in a console window

## Testing the Executable

Before distribution:

1. **Test on a clean system** without Python installed
2. **Check all games work** with webcam
3. **Verify data collection** creates files properly
4. **Test with antivirus software** enabled

## File Structure After Build

```
project/
├── build/                          # Temporary build files
├── dist/                          # PyInstaller output
│   └── DisgraphiaDetectionSuite.exe
├── DisgraphiaDetectionSuite_Distribution/  # Ready for distribution
│   ├── DisgraphiaDetectionSuite.exe
│   └── README.txt
├── build_exe.spec                 # PyInstaller configuration
├── build_executable.py            # Build automation script
└── build_exe.bat                  # Windows batch file
```

## Performance Notes

- **First run**: May take 10-15 seconds to start (extracting libraries)
- **Subsequent runs**: 3-5 seconds startup time
- **Memory usage**: 200-500 MB during games (due to OpenCV/MediaPipe)
- **Storage**: Executable + data can use 1-2 GB

## Support

If you encounter issues:

1. Check the error messages in the build log
2. Verify all source files are present
3. Try building in a fresh virtual environment
4. Check PyInstaller documentation: https://pyinstaller.readthedocs.io/

---

**Note**: The executable is portable and can run on any Windows 10+ system without requiring Python installation. The first run may be slower as Windows extracts embedded libraries. 