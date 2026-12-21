"""
Shutdown Manager Module
Handles graceful shutdown signaling across all running graph windows.
Allows LabVIEW to trigger a shutdown command that closes all open graph windows.
"""

import os
import tempfile
from pathlib import Path
from datetime import datetime

class ShutdownManager:
    """Manages shutdown signals for all running graph windows"""
    
    # Use a signal file in the temp directory
    SIGNAL_FILE = Path(tempfile.gettempdir()) / "labview_graphs_shutdown.signal"
    
    @staticmethod
    def create_shutdown_signal():
        """
        Create a shutdown signal file.
        Call this from LabVIEW when it's closing to signal all graph windows to shut down.
        """
        try:
            with open(ShutdownManager.SIGNAL_FILE, 'w') as f:
                f.write(f"Shutdown signal created at {datetime.now().isoformat()}\n")
            print(f"[SHUTDOWN] Signal file created: {ShutdownManager.SIGNAL_FILE}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to create shutdown signal: {e}")
            return False
    
    @staticmethod
    def clear_shutdown_signal():
        """
        Clear the shutdown signal file.
        Call this after all windows have closed, or before starting new sessions.
        """
        try:
            if ShutdownManager.SIGNAL_FILE.exists():
                ShutdownManager.SIGNAL_FILE.unlink()
                print(f"[SHUTDOWN] Signal file cleared: {ShutdownManager.SIGNAL_FILE}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to clear shutdown signal: {e}")
            return False
    
    @staticmethod
    def is_shutdown_signal_active():
        """
        Check if a shutdown signal is currently active.
        Each graph window should call this periodically.
        """
        return ShutdownManager.SIGNAL_FILE.exists()
    
    @staticmethod
    def get_signal_file_path():
        """Get the full path to the shutdown signal file"""
        return str(ShutdownManager.SIGNAL_FILE)
    
    @staticmethod
    def wait_for_shutdown_signal(callback, interval_ms=500):
        """
        Start monitoring for shutdown signals.
        
        Args:
            callback: Function to call when shutdown signal is detected
            interval_ms: How often to check for the signal (in milliseconds)
        
        Returns:
            The after() timer ID (can be used to cancel monitoring)
        """
        def check_signal(root):
            if ShutdownManager.is_shutdown_signal_active():
                print("[SHUTDOWN] Shutdown signal detected, initiating graceful close...")
                callback()
            else:
                # Schedule next check
                root.after(interval_ms, check_signal, root)
        
        # Return the check function for the root.after() call
        return check_signal
