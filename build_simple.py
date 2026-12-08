#!/usr/bin/env python3
"""
Simple build script for Disgraphia Detection Suite
Uses direct PyInstaller commands for better compatibility
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def main():
    print("🚀 Simple Executable Builder for Disgraphia Detection Suite")
    print("=" * 60)
    
    # Check if main_app.py exists
    if not Path("main_app.py").exists():
        print("❌ main_app.py not found! Please run from project directory.")
        return False
    
    # Clean previous builds
    print("🧹 Cleaning previous builds...")
    for folder in ['build', 'dist']:
        if Path(folder).exists():
            shutil.rmtree(folder)
            print(f"✅ Cleaned {folder}")
    
    # Build command - using onedir mode for better compatibility
    print("\n🔨 Building executable...")
    cmd = [
        'pyinstaller',
        '--onedir',              # Create a directory containing the executable
        '--windowed',            # Don't show console window
        '--name=DisgraphiaDetectionSuite',
        '--add-data=utils;utils',      # Include utils folder
        '--add-data=games;games',      # Include games folder  
        '--add-data=config.json;.',    # Include config file
        '--clean',               # Clean cache
        'main_app.py'
    ]
    
    print(f"Command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Build completed successfully!")
        
        # Check if executable was created
        exe_path = Path("dist/DisgraphiaDetectionSuite/DisgraphiaDetectionSuite.exe")
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"📁 Executable location: {exe_path}")
            print(f"📊 Size: {size_mb:.1f} MB")
            
            # Create a simple distribution folder
            dist_folder = Path("DisgraphiaDetectionSuite_Portable")
            if dist_folder.exists():
                shutil.rmtree(dist_folder)
            
            # Copy the entire dist folder contents
            shutil.copytree("dist/DisgraphiaDetectionSuite", dist_folder)
            
            # Create a simple README
            readme_content = """
# Disgraphia Detection Suite - Portable Version

## How to Run
1. Double-click on 'DisgraphiaDetectionSuite.exe' to start
2. Make sure you have a webcam connected
3. Generate a User ID or enter your own
4. Select and launch the assessment games

## System Requirements
- Windows 10 or newer
- Webcam for motion tracking games
- At least 4GB RAM recommended

## Games Included
- Game 1: Character Drawing - Drawing assessment
- Game 2: Action Mirroring - Movement coordination  
- Game 3: Posture Alphabet - Body position assessment

## Data Storage
All assessment data is saved in the 'data_collection' folder.
Data is stored locally and never transmitted.

## Troubleshooting
- If antivirus blocks the app, add an exception
- Make sure no other programs are using your webcam
- Try running as administrator if needed

For research and educational use only.
            """.strip()
            
            with open(dist_folder / "README.txt", "w") as f:
                f.write(readme_content)
            
            print(f"🎉 Portable distribution created: {dist_folder}")
            print("\n📋 Distribution Contents:")
            for item in dist_folder.iterdir():
                if item.is_file():
                    size = item.stat().st_size / (1024*1024)
                    print(f"   📄 {item.name} ({size:.1f} MB)")
                else:
                    print(f"   📁 {item.name}/")
            
            return True
        else:
            print("❌ Executable not found after build!")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Build failed!")
        print(f"Error: {e.stderr}")
        print("\n💡 Try these solutions:")
        print("1. Install missing dependencies: pip install -r requirements.txt")
        print("2. Update PyInstaller: pip install --upgrade pyinstaller")
        print("3. Use a virtual environment for cleaner builds")
        return False

if __name__ == "__main__":
    success = main()
    
    print(f"\n{'='*60}")
    if success:
        print("🎉 BUILD SUCCESSFUL!")
        print("Your portable application is ready to distribute!")
    else:
        print("❌ BUILD FAILED!")
        print("Please check the error messages above.")
    
    # Keep window open on Windows
    if os.name == 'nt':
        input("\nPress Enter to exit...")
    
    sys.exit(0 if success else 1) 