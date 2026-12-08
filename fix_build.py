#!/usr/bin/env python3
"""
Fix build issues for Disgraphia Detection Suite
Handles common PyInstaller problems with complex dependencies
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(cmd, description):
    """Run a command and return success status"""
    print(f"\n🔧 {description}...")
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True, shell=True)
        print(f"✅ {description} - Success")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed: {e.stderr}")
        return False

def fix_pyinstaller_version():
    """Try different PyInstaller versions to find a working one"""
    print("🔄 Trying different PyInstaller versions...")
    
    versions_to_try = [
        "5.13.2",  # Known stable version
        "5.10.1",  # Alternative stable version
        "6.0.0",   # Latest stable
    ]
    
    for version in versions_to_try:
        print(f"\n📦 Trying PyInstaller {version}...")
        if run_command(f"pip install pyinstaller=={version}", f"Installing PyInstaller {version}"):
            if test_basic_build():
                print(f"✅ PyInstaller {version} works!")
                return True
        
    return False

def test_basic_build():
    """Test if PyInstaller can build a simple version"""
    print("🧪 Testing basic build...")
    
    # Create a minimal test script
    test_script = """
import tkinter as tk
from tkinter import ttk

root = tk.Tk()
root.title("Test")
label = ttk.Label(root, text="Test Application")
label.pack()
root.mainloop()
"""
    
    with open("test_build.py", "w") as f:
        f.write(test_script)
    
    # Try to build it
    cmd = "pyinstaller --onefile --windowed test_build.py"
    success = run_command(cmd, "Testing basic build")
    
    # Cleanup
    if Path("test_build.py").exists():
        os.remove("test_build.py")
    for folder in ["build", "dist", "__pycache__"]:
        if Path(folder).exists():
            shutil.rmtree(folder, ignore_errors=True)
    if Path("test_build.spec").exists():
        os.remove("test_build.spec")
    
    return success

def create_minimal_build():
    """Create a build that only includes the main app, not the games"""
    print("\n🎯 Creating minimal build (main app only)...")
    
    # Create a minimal version of main_app.py
    minimal_script = '''
import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys
from datetime import datetime

class MinimalDisgraphiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Disgraphia Detection Suite - Minimal Version")
        self.root.geometry("600x400")
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        ttk.Label(main_frame, text="Disgraphia Detection Suite", 
                 font=("Arial", 16, "bold")).grid(row=0, column=0, pady=(0,20))
        
        # User ID section
        user_frame = ttk.LabelFrame(main_frame, text="User Session", padding="10")
        user_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0,20))
        
        ttk.Label(user_frame, text="User ID:").grid(row=0, column=0, sticky=tk.W)
        self.user_id_var = tk.StringVar()
        ttk.Entry(user_frame, textvariable=self.user_id_var, width=30).grid(row=0, column=1, padx=(10,10))
        ttk.Button(user_frame, text="Generate ID", command=self.generate_user_id).grid(row=0, column=2)
        
        # Games section
        games_frame = ttk.LabelFrame(main_frame, text="Games", padding="10")
        games_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0,20))
        
        ttk.Label(games_frame, text="Games require full installation with Python dependencies.").grid(row=0, column=0)
        ttk.Label(games_frame, text="This is a minimal launcher version.").grid(row=1, column=0)
        
        # Status
        self.status_var = tk.StringVar()
        self.status_var.set("Minimal version - Use full Python installation for games")
        ttk.Label(main_frame, textvariable=self.status_var).grid(row=3, column=0)
        
    def generate_user_id(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        user_id = f"user_{timestamp}"
        self.user_id_var.set(user_id)
        self.status_var.set(f"Generated User ID: {user_id}")

def main():
    root = tk.Tk()
    app = MinimalDisgraphiaApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
'''
    
    with open("minimal_main.py", "w") as f:
        f.write(minimal_script)
    
    # Build the minimal version
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed", 
        "--name=DisgraphiaDetectionSuite_Minimal",
        "minimal_main.py"
    ]
    
    if run_command(" ".join(cmd), "Building minimal version"):
        print("✅ Minimal build successful!")
        print("📁 Executable: dist/DisgraphiaDetectionSuite_Minimal.exe")
        return True
    
    return False

def create_batch_launcher():
    """Create a batch file that can launch the Python application"""
    print("\n📄 Creating batch launcher...")
    
    batch_content = '''@echo off
echo Starting Disgraphia Detection Suite...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    echo.
    pause
    exit /b 1
)

REM Check if required packages are installed
python -c "import tkinter, subprocess, threading" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    python -m pip install -r requirements.txt
)

REM Launch the application
echo Launching application...
python main_app.py

REM Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo Application ended with an error.
    pause
)
'''
    
    with open("Launch_DisgraphiaDetectionSuite.bat", "w") as f:
        f.write(batch_content)
    
    print("✅ Batch launcher created: Launch_DisgraphiaDetectionSuite.bat")
    print("   Users can double-click this to run your application")
    return True

def main():
    print("🔧 Disgraphia Detection Suite - Build Fixer")
    print("="*60)
    
    solutions_tried = []
    
    # Solution 1: Fix PyInstaller version
    print("\n🎯 Solution 1: Fix PyInstaller Version")
    if fix_pyinstaller_version():
        print("✅ PyInstaller version fixed! Try building again.")
        solutions_tried.append("PyInstaller version fix")
    else:
        print("❌ PyInstaller version fix didn't work")
    
    # Solution 2: Create minimal build
    print("\n🎯 Solution 2: Minimal Build")
    if create_minimal_build():
        print("✅ Minimal build created!")
        solutions_tried.append("Minimal build")
    else:
        print("❌ Minimal build failed")
    
    # Solution 3: Batch launcher (always works)
    print("\n🎯 Solution 3: Batch Launcher")
    create_batch_launcher()
    solutions_tried.append("Batch launcher")
    
    # Summary
    print(f"\n{'='*60}")
    print("🎉 SOLUTIONS AVAILABLE:")
    for i, solution in enumerate(solutions_tried, 1):
        print(f"{i}. {solution}")
    
    print(f"\n💡 RECOMMENDATIONS:")
    print("1. Try the batch launcher for immediate use")
    print("2. Use the minimal build for basic distribution") 
    print("3. For full functionality, distribute the Python source code")
    
    print(f"\n📁 FILES CREATED:")
    if Path("Launch_DisgraphiaDetectionSuite.bat").exists():
        print("• Launch_DisgraphiaDetectionSuite.bat - Double-click to run")
    if Path("dist/DisgraphiaDetectionSuite_Minimal.exe").exists():
        print("• dist/DisgraphiaDetectionSuite_Minimal.exe - Minimal executable")

if __name__ == "__main__":
    main()
    
    # Keep window open
    if os.name == 'nt':
        input("\nPress Enter to exit...") 