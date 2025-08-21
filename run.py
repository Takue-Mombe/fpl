"""
Run script for FPL Manager Assistant.
"""
import subprocess
import sys
import os
from pathlib import Path

def setup_environment():
    """Set up the Python environment."""
    # Create virtual environment if it doesn't exist
    if not os.path.exists('venv'):
        print("Creating virtual environment...")
        subprocess.run([sys.executable, '-m', 'venv', 'venv'])
    
    # Activate virtual environment
    if sys.platform == 'win32':
        activate_script = 'venv\\Scripts\\activate'
    else:
        activate_script = 'venv/bin/activate'
    
    # Install requirements
    print("Installing requirements...")
    if sys.platform == 'win32':
        subprocess.run(['venv\\Scripts\\pip', 'install', '-r', 'requirements.txt'])
    else:
        subprocess.run(['venv/bin/pip', 'install', '-r', 'requirements.txt'])

def run_app():
    """Run the Streamlit application."""
    print("Starting FPL Manager Assistant...")
    if sys.platform == 'win32':
        subprocess.run(['venv\\Scripts\\streamlit', 'run', 'app/main.py'])
    else:
        subprocess.run(['venv/bin/streamlit', 'run', 'app/main.py'])

if __name__ == "__main__":
    # Ensure we're in the project root
    project_root = Path(__file__).resolve().parent
    os.chdir(project_root)
    
    # Setup environment
    setup_environment()
    
    # Run the app
    run_app()
