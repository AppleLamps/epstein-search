#!/usr/bin/env python3
"""
Verification script to check if the OCR Search Tool is properly configured.
"""

import os
import sys

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} - Compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} - Requires Python 3.8+")
        return False

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = ['requests', 'dotenv', 'tkinter']
    optional_packages = ['PIL', 'pdf2image', 'pytesseract']
    
    print("\n📦 Checking dependencies:")
    
    all_good = True
    for package in required_packages:
        try:
            if package == 'dotenv':
                import dotenv
                name = 'python-dotenv'
            else:
                __import__(package)
                name = package
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {package} - Run: pip install {package}")
            all_good = False
    
    print("\n📦 Optional packages (for PDF/OCR processing):")
    for package in optional_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"⚠️  {package} - Not installed (optional)")
    
    return all_good

def check_environment():
    """Check environment configuration"""
    print("\n🔧 Checking configuration:")
    
    if os.path.exists('.env'):
        print("✅ .env file exists")
        # Don't actually load the .env file to avoid showing sensitive info
        with open('.env', 'r') as f:
            content = f.read()
            if 'OPENROUTER_API_KEY=' in content and 'your_api_key_here' not in content:
                print("✅ API key configured in .env")
                return True
            else:
                print("⚠️  API key not configured in .env")
                return False
    else:
        print("⚠️  .env file not found - copy from .env.example")
        return False

def check_app_import():
    """Check if the main app can be imported"""
    print("\n🔍 Testing app import:")
    try:
        import app
        print("✅ app.py imports successfully")
        return True
    except Exception as e:
        print(f"❌ Failed to import app.py: {e}")
        return False

def main():
    """Run all checks"""
    print("🔍 OCR Search Tool - Configuration Check\n")
    
    checks = [
        check_python_version(),
        check_dependencies(),
        check_environment(),
        check_app_import()
    ]
    
    if all(checks):
        print("\n🎉 All checks passed! You can run: python app.py")
    else:
        print("\n⚠️  Some issues found. Please fix the above problems before running the app.")
        print("   For help, see README.md or INSTALL.md")

if __name__ == "__main__":
    main()
