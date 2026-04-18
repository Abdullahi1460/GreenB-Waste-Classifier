# install_requirements.py
import subprocess
import sys

def install_packages():
    """Install required packages for waste detection"""
    
    packages = [
        'ultralytics',
        'opencv-python',
        'pyyaml',
        'pillow',
        'numpy',
        'customtkinter',
        'pyserial'
    ]
    
    print("="*60)
    print("Installing Required Packages")
    print("="*60)
    
    for package in packages:
        print(f"\nInstalling {package}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        except Exception as e:
            print(f"Failed to install {package}: {e}")
    
    print("\nAll packages processed!")

if __name__ == "__main__":
    install_packages()