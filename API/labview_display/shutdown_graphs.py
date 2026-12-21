#!/usr/bin/env python
"""
Shutdown Script for LabVIEW Graph Windows
Signals all running graph windows to close gracefully.

Usage:
  python shutdown_graphs.py
  
  Or from LabVIEW:
  System Exec Node: shutdown_graphs.bat
"""

import sys
import time
from shutdown_manager import ShutdownManager

def main():
    """Trigger shutdown signal for all running graph windows"""
    print("=" * 60)
    print("LabVIEW Graph Windows - Shutdown Script")
    print("=" * 60)
    
    # Create the shutdown signal
    if ShutdownManager.create_shutdown_signal():
        print("\n✓ Shutdown signal created successfully")
        print(f"✓ Signal file: {ShutdownManager.get_signal_file_path()}")
        print("\nAll running graph windows will detect this signal and close gracefully.")
        print("Please wait a moment for windows to close...")
        
        # Wait a bit to let windows close
        time.sleep(1)
        
        # Optionally clear the signal (windows will have closed by then)
        # ShutdownManager.clear_shutdown_signal()
        
        print("\n" + "=" * 60)
        print("Shutdown command sent!")
        print("=" * 60)
        return 0
    else:
        print("\n✗ Failed to create shutdown signal!")
        return 1

if __name__ == '__main__':
    sys.exit(main())
