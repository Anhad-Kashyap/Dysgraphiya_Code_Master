#!/usr/bin/env python3
"""
Setup script for Disgraphia Detection Suite
Helps users install dependencies and verify system compatibility
"""

import sys
import subprocess
import os
import platform
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"❌ Python {version.major}.{version.minor} detected. Python 3.8+ required.")
        return False
    else:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} - Compatible")
        return True

def check_camera():
    """Check if camera is available"""
    print("\nChecking camera availability...")
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret:
                print("✅ Camera detected and working")
                return True
            else:
                print("⚠️  Camera detected but cannot read frames")
                return False
        else:
            print("❌ No camera detected")
            return False
    except ImportError:
        print("⚠️  OpenCV not installed - will be installed with dependencies")
        return True  # Assume camera is available

def install_dependencies():
    """Install required Python packages"""
    print("\nInstalling dependencies...")
    
    requirements_file = Path("requirements.txt")
    if not requirements_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def verify_installation():
    """Verify that all required packages are installed"""
    print("\nVerifying installation...")
    
    required_packages = [
        ("cv2", "opencv-python"),
        ("mediapipe", "mediapipe"),
        ("numpy", "numpy"),
        ("pygame", "pygame"),
        ("pandas", "pandas"),
        ("matplotlib", "matplotlib"),
        ("seaborn", "seaborn")
    ]
    
    missing_packages = []
    
    for package_name, pip_name in required_packages:
        try:
            __import__(package_name)
            print(f"✅ {package_name} - OK")
        except ImportError:
            print(f"❌ {package_name} - Missing")
            missing_packages.append(pip_name)
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        return False
    else:
        print("\n✅ All packages installed correctly")
        return True

def create_directories():
    """Create necessary directories"""
    print("\nCreating directories...")
    
    directories = [
        "data_collection",
        "reports"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")

def check_system_requirements():
    """Check system requirements"""
    print("\nChecking system requirements...")
    
    # Check OS
    os_name = platform.system()
    print(f"Operating System: {os_name} {platform.release()}")
    
    # Check available memory (rough estimate)
    try:
        import psutil
        memory_gb = psutil.virtual_memory().total / (1024**3)
        print(f"Available RAM: {memory_gb:.1f} GB")
        if memory_gb < 4:
            print("⚠️  Warning: Less than 4GB RAM detected. Performance may be affected.")
        else:
            print("✅ Sufficient RAM available")
    except ImportError:
        print("ℹ️  Cannot check RAM (psutil not available)")
    
    return True

def test_basic_functionality():
    """Test basic functionality of the suite"""
    print("\nTesting basic functionality...")
    
    try:
        # Test MediaPipe
        import mediapipe as mp
        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(max_num_hands=1)
        print("✅ MediaPipe hands module - OK")
        
        # Test OpenCV
        import cv2
        print("✅ OpenCV - OK")
        
        # Test data collector
        from data_collector import DisgraphiaDataCollector
        collector = DisgraphiaDataCollector("test_user")
        print("✅ Data collector - OK")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic functionality test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("=" * 60)
    print("Disgraphia Detection Suite - Setup & Installation")
    print("=" * 60)
    
    success = True
    
    # Check Python version
    if not check_python_version():
        success = False
    
    # Check system requirements
    if not check_system_requirements():
        success = False
    
    # Install dependencies
    if success and not install_dependencies():
        success = False
    
    # Verify installation
    if success and not verify_installation():
        success = False
    
    # Create directories
    if success:
        create_directories()
    
    # Check camera
    camera_ok = check_camera()
    if not camera_ok:
        print("\n⚠️  Camera issues detected. Some games may not work properly.")
    
    # Test basic functionality
    if success and not test_basic_functionality():
        success = False
    
    # Final status
    print("\n" + "=" * 60)
    if success:
        print("🎉 Setup completed successfully!")
        print("\nYou can now run the application:")
        print("  python main_app.py")
        print("\nOr run individual games:")
        print("  python Game1_Refined.py --user_id test_user")
        print("  python refined_game2.py --user_id test_user")
        print("  python Game3_Refined.py --user_id test_user")
        
        if not camera_ok:
            print("\n⚠️  Note: Please ensure your camera is working before running games.")
        
    else:
        print("❌ Setup failed. Please check the errors above and try again.")
        print("\nCommon solutions:")
        print("- Update Python to 3.8 or higher")
        print("- Run: pip install --upgrade pip")
        print("- Try: pip install -r requirements.txt --force-reinstall")
        print("- Ensure camera is connected and permissions are granted")
    
    print("=" * 60)

if __name__ == "__main__":
    main() 