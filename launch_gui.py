"""
GUI Launcher for Bookstore Multi-Agent System
Quick launch script for the simulation GUI
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

# Import and run GUI
from gui.simulation_gui import main

if __name__ == "__main__":
    print("🏪 Launching Bookstore Simulation GUI...")
    print("=" * 60)
    print("Welcome to the Bookstore Multi-Agent System!")
    print("Interactive Simulation Control Panel")
    print("=" * 60)
    print("")
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 GUI closed by user")
    except Exception as e:
        print(f"\n❌ Error launching GUI: {e}")
        import traceback
        traceback.print_exc()
