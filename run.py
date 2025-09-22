#!/usr/bin/env python3
"""
Cognify Startup Script
File: run.py
Company: Cognify
Support: cognifyhq@gmail.com

This script starts the Cognify AI Legal Analysis Platform
Usage: python run.py
"""

import os
import sys
from datetime import datetime

def print_banner():
    """Print Cognify startup banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║   ██████╗  ██████╗  ██████╗ ███╗   ███╗██╗███████╗██╗   ██╗ ║
    ║  ██╔════╝ ██╔═══██╗██╔════╝ ████╗ ████║██║██╔════╝╚██╗ ██╔╝ ║
    ║  ██║  ███╗██║   ██║██║  ███╗██╔████╔██║██║█████╗   ╚████╔╝  ║
    ║  ██║   ██║██║   ██║██║   ██║██║╚██╔╝██║██║██╔══╝    ╚██╔╝   ║
    ║  ╚██████╔╝╚██████╔╝╚██████╔╝██║ ╚═╝ ██║██║██║        ██║    ║
    ║   ╚═════╝  ╚═════╝  ╚═════╝ ╚═╝     ╚═╝╚═╝╚═╝        ╚═╝    ║
    ║                                                              ║
    ║              AI-Powered Legal Contract Analysis              ║
    ║                        FREE BETA                             ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)
    print(f"🎯 Starting Cognify Platform - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("📧 Support: cognifyhq@gmail.com")
    print("🌐 GitHub: https://github.com/your-username/cognify-ai-platform")
    print("=" * 60)

def check_dependencies():
    """Check if all required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    required_packages = [
        'flask',
        'flask_cors', 
        'jwt',
        'bcrypt',
        'PyPDF2',
        'docx',
        'transformers',
        'torch',
        'numpy'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'flask_cors':
                import flask_cors
            elif package == 'jwt':
                import jwt
            elif package == 'PyPDF2':
                import PyPDF2
            elif package == 'docx':
                import docx
            else:
                __import__(package)
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("📦 Install with: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies installed!")
    return True

def check_files():
    """Check if all required files exist"""
    print("\n📁 Checking project files...")
    
    required_files = [
        'app.py',
        'index.html', 
        'requirements.txt'
    ]
    
    missing_files = []
    
    for file in required_files:
        if os.path.exists(file):
            size = os.path.getsize(file)
            print(f"   ✅ {file} ({size:,} bytes)")
        else:
            print(f"   ❌ {file} - MISSING")
            missing_files.append(file)
    
    if missing_files:
        print(f"\n⚠️  Missing files: {', '.join(missing_files)}")
        print("📋 Make sure all 4 Cognify files are in this folder")
        return False
    
    print("✅ All project files found!")
    return True

def setup_environment():
    """Setup environment variables and configurations"""
    print("\n⚙️  Setting up environment...")
    
    # Set default environment variables
    os.environ.setdefault('FLASK_APP', 'app.py')
    os.environ.setdefault('FLASK_ENV', 'development')
    os.environ.setdefault('COGNIFY_VERSION', '1.0.0')
    
    # Create uploads directory if it doesn't exist
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
        print("   ✅ Created uploads directory")
    
    print("✅ Environment configured!")

def start_cognify():
    """Start the Cognify application"""
    try:
        print("\n🚀 Starting Cognify Server...")
        print("🔗 Frontend: http://localhost:5000")
        print("🔗 API: http://localhost:5000/api/")
        print("🔗 Health Check: http://localhost:5000/api/health")
        print("\n" + "=" * 60)
        print("🎉 COGNIFY IS READY!")
        print("📄 Open index.html in your browser to access the platform")
        print("👨‍💻 Developer login: developer@cognify.com / CognifyDev2025!")
        print("💰 Ready to save your users $10K-$50K per month!")
        print("=" * 60 + "\n")
        
        # Import and run the Flask app
        from app import app
        app.run(
            host='0.0.0.0',  # Allow external connections
            port=5000,       # Standard port
            debug=True,      # Enable debug mode
            threaded=True    # Handle multiple requests
        )
        
    except ImportError as e:
        print(f"❌ Failed to import app.py: {e}")
        print("🔧 Make sure app.py is in the current directory")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        sys.exit(1)

def main():
    """Main function to start Cognify"""
    try:
        # Print startup banner
        print_banner()
        
        # Check if we're in the right directory
        if not os.path.exists('app.py'):
            print("❌ app.py not found in current directory")
            print("📁 Make sure you're running this script from the Cognify project folder")
            input("Press Enter to exit...")
            sys.exit(1)
        
        # Run all checks
        if not check_files():
            input("Press Enter to exit...")
            sys.exit(1)
        
        if not check_dependencies():
            input("Press Enter to exit...")
            sys.exit(1)
        
        # Setup environment
        setup_environment()
        
        # Start the application
        start_cognify()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Cognify server stopped by user")
        print("👋 Thank you for using Cognify!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        print("📧 Contact support: cognifyhq@gmail.com")
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()