#!/usr/bin/env python3
"""
Setup script for NFL Analytics Platform
"""

import os
import sys
import subprocess

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("Error: Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version.split()[0]} detected")

def create_virtual_environment():
    """Create a virtual environment for the project"""
    print("Creating virtual environment...")
    try:
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ Virtual environment created")
    except subprocess.CalledProcessError:
        print("❌ Failed to create virtual environment")
        return False
    return True

def install_requirements():
    """Install project requirements"""
    print("Installing requirements...")
    venv_python = os.path.join("venv", "Scripts", "python.exe") if os.name == 'nt' else os.path.join("venv", "bin", "python")
    
    try:
        subprocess.run([venv_python, "-m", "pip", "install", "--upgrade", "pip"], check=True)
        subprocess.run([venv_python, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        print("✅ Requirements installed")
    except subprocess.CalledProcessError:
        print("❌ Failed to install requirements")
        return False
    except FileNotFoundError:
        print("❌ Virtual environment not found. Please run setup again.")
        return False
    return True

def create_env_file():
    """Create sample .env file"""
    env_content = """# NFL Analytics Platform Environment Variables
# Twitter API Configuration (optional for bot functionality)
TWITTER_API_KEY=your_twitter_api_key_here
TWITTER_API_SECRET=your_twitter_api_secret_here
TWITTER_ACCESS_TOKEN=your_access_token_here
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret_here

# Database Configuration (optional)
DATABASE_URL=sqlite:///nfl_analytics.db

# API Configuration
API_HOST=localhost
API_PORT=5000
DEBUG=True
"""
    
    if not os.path.exists(".env"):
        with open(".env", "w") as f:
            f.write(env_content)
        print("✅ .env file created with sample configuration")
    else:
        print("⚠️  .env file already exists, skipping creation")

def main():
    """Main setup function"""
    print("=" * 60)
    print("NFL ANALYTICS PLATFORM SETUP")
    print("=" * 60)
    print()
    
    # Check Python version
    check_python_version()
    print()
    
    # Create virtual environment
    if create_virtual_environment():
        print()
        
        # Install requirements
        if install_requirements():
            print()
            
            # Create environment file
            create_env_file()
            print()
            
            print("=" * 60)
            print("SETUP COMPLETE! 🎉")
            print("=" * 60)
            print()
            print("Next steps:")
            print("1. Activate the virtual environment:")
            if os.name == 'nt':
                print("   .\\venv\\Scripts\\activate")
            else:
                print("   source venv/bin/activate")
            print()
            print("2. Run the demo:")
            print("   python demo_showcase.py")
            print()
            print("3. Configure .env file with your API keys (optional)")
            print()
            print("4. Start the dashboard:")
            print("   python backend/nfl_dashboard_api.py")
            print("   Open frontend/dashboard.html in your browser")
            print()
            print("For more information, see README.md")
            print("=" * 60)
        else:
            print("❌ Setup failed during requirements installation")
    else:
        print("❌ Setup failed during virtual environment creation")

if __name__ == "__main__":
    main()