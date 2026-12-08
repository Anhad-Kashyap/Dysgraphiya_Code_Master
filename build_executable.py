#!/usr/bin/env python3
"""
Build script for creating Disgraphia Detection Suite executable
Automates the process of installing dependencies and building the exe
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
import time

def print_step(step_name):
    """Print a formatted step header"""
    print(f"\n{'='*60}")
    print(f"Step: {step_name}")
    print('='*60)

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{description}...")
    print(f"Command: {' '.join(command)}")
    
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr}")
        return False

def install_pyinstaller():
    """Install PyInstaller if not already installed"""
    print_step("Installing PyInstaller")
    
    try:
        import PyInstaller
        print("✅ PyInstaller is already installed")
        return True
    except ImportError:
        print("PyInstaller not found, installing...")
        return run_command([sys.executable, "-m", "pip", "install", "pyinstaller"], 
                          "PyInstaller installation")

def install_dependencies():
    """Install all required dependencies"""
    print_step("Installing Dependencies")
    
    if not Path("requirements.txt").exists():
        print("❌ requirements.txt not found!")
        return False
    
    return run_command([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      "Dependencies installation")

def clean_build_directories():
    """Clean previous build artifacts"""
    print_step("Cleaning Build Directories")
    
    directories_to_clean = ['build', 'dist', '__pycache__']
    
    for directory in directories_to_clean:
        if Path(directory).exists():
            try:
                shutil.rmtree(directory)
                print(f"✅ Cleaned {directory}")
            except Exception as e:
                print(f"⚠️  Could not clean {directory}: {e}")
        else:
            print(f"ℹ️  {directory} does not exist (skipped)")

def build_executable():
    """Build the executable using PyInstaller"""
    print_step("Building Executable")
    
    if not Path("build_exe.spec").exists():
        print("❌ build_exe.spec not found!")
        print("Make sure the spec file is in the current directory")
        return False
    
    # Build using the spec file
    return run_command(["pyinstaller", "build_exe.spec", "--clean"], 
                      "Executable build")

def verify_build():
    """Verify that the executable was created successfully"""
    print_step("Verifying Build")
    
    exe_path = Path("dist/DisgraphiaDetectionSuite.exe")
    
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print(f"✅ Executable created successfully!")
        print(f"   Location: {exe_path.absolute()}")
        print(f"   Size: {size_mb:.1f} MB")
        return True
    else:
        print("❌ Executable not found in dist/ directory")
        return False

def create_distribution_folder():
    """Create a clean distribution folder with all necessary files"""
    print_step("Creating Distribution Package")
    
    dist_folder = Path("DisgraphiaDetectionSuite_Distribution")
    
    # Clean and create distribution folder
    if dist_folder.exists():
        shutil.rmtree(dist_folder)
    
    dist_folder.mkdir()
    
    # Copy executable
    exe_source = Path("dist/DisgraphiaDetectionSuite.exe")
    if exe_source.exists():
        shutil.copy2(exe_source, dist_folder / "DisgraphiaDetectionSuite.exe")
        print("✅ Copied executable")
    
    # Create README for distribution
    readme_content = """
# Disgraphia Detection Suite - Executable Distribution

## How to Run
1. Double-click on 'DisgraphiaDetectionSuite.exe' to start the application
2. The first run may take a few seconds to initialize
3. Make sure you have a webcam connected for the games to work properly

## System Requirements
- Windows 10 or newer
- Webcam (for motion detection games)
- At least 4GB RAM recommended
- 1GB free disk space

## Features
- Game 1: Character Drawing - Assess drawing patterns and motor control
- Game 2: Action Mirroring - Test coordination and timing
- Game 3: Posture Alphabet - Evaluate motor planning and execution

## Data Collection
- All assessment data is saved in the 'data_collection' folder
- Data is saved locally and never transmitted anywhere
- Each user session creates a separate data folder

## Support
If you encounter any issues:
1. Make sure your webcam is working and not used by other applications
2. Try running as administrator if needed
3. Check that Windows Defender or antivirus isn't blocking the application

## License
This software is for research and educational purposes.
"""
    
    with open(dist_folder / "README.txt", "w") as f:
        f.write(readme_content.strip())
    
    print("✅ Created distribution package")
    print(f"   Location: {dist_folder.absolute()}")
    
    return True

def main():
    """Main build process"""
    start_time = time.time()
    
    print("🚀 Disgraphia Detection Suite - Executable Builder")
    print("This script will create a standalone executable for Windows")
    
    # Check current directory
    if not Path("main_app.py").exists():
        print("❌ main_app.py not found!")
        print("Please run this script from the project root directory")
        return False
    
    success = True
    
    # Step 1: Install PyInstaller
    if success:
        success = install_pyinstaller()
    
    # Step 2: Install dependencies
    if success:
        success = install_dependencies()
    
    # Step 3: Clean build directories
    if success:
        clean_build_directories()
    
    # Step 4: Build executable
    if success:
        success = build_executable()
    
    # Step 5: Verify build
    if success:
        success = verify_build()
    
    # Step 6: Create distribution package
    if success:
        success = create_distribution_folder()
    
    # Final summary
    elapsed_time = time.time() - start_time
    print(f"\n{'='*60}")
    
    if success:
        print("🎉 BUILD COMPLETED SUCCESSFULLY!")
        print(f"⏱️  Total time: {elapsed_time:.1f} seconds")
        print("\nYour executable is ready:")
        print("  📁 DisgraphiaDetectionSuite_Distribution/")
        print("  📄 DisgraphiaDetectionSuite.exe")
        print("\nYou can now distribute this folder to users!")
    else:
        print("❌ BUILD FAILED!")
        print("Please check the error messages above and try again.")
    
    print('='*60)
    return success

if __name__ == "__main__":
    success = main()
    
    # Keep window open on Windows
    if os.name == 'nt':
        input("\nPress Enter to exit...")
    
    sys.exit(0 if success else 1) 