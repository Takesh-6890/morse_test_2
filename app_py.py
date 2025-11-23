#!/usr/bin/env python3
"""
Eye-Tracking Morse Code System - Main Application
Author: AI Assistant
Description: Main entry point for the eye-tracking Morse code application
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox
import threading
import time

# Import custom modules
from eye_tracker import EyeTracker
from morse_decoder import MorseDecoder
from gui import MorseCodeGUI

class EyeTrackingMorseApp:
    """Main application class that coordinates all components"""
    
    def __init__(self):
        """Initialize the main application"""
        self.running = False
        self.eye_tracker = None
        self.morse_decoder = None
        self.gui = None
        self.tracking_thread = None
        
        # Initialize components
        self.init_components()
    
    def init_components(self):
        """Initialize all application components"""
        try:
            # Initialize Morse decoder
            self.morse_decoder = MorseDecoder()
            
            # Initialize eye tracker
            self.eye_tracker = EyeTracker(self.on_blink_detected)
            
            # Initialize GUI
            self.gui = MorseCodeGUI(
                start_callback=self.start_tracking,
                stop_callback=self.stop_tracking,
                calibrate_callback=self.show_calibration,
                clear_callback=self.clear_output,
                morse_decoder=self.morse_decoder
            )
            
            # Connect morse decoder to GUI
            self.morse_decoder.set_output_callback(self.gui.add_text)
            self.morse_decoder.set_morse_callback(self.gui.update_morse_display)
            self.morse_decoder.set_status_callback(self.gui.update_status)
            
        except Exception as e:
            messagebox.showerror("Initialization Error", f"Failed to initialize components: {str(e)}")
            sys.exit(1)
    
    def on_blink_detected(self, blink_duration):
        """Callback for when a blink is detected"""
        if self.morse_decoder:
            self.morse_decoder.process_blink(blink_duration)
    
    def start_tracking(self):
        """Start the eye tracking process"""
        if not self.eye_tracker.is_initialized():
            messagebox.showerror("Error", "Eye tracker not properly initialized!")
            return
        
        self.running = True
        self.gui.set_tracking_state(True)
        
        # Start the tracking thread
        self.tracking_thread = threading.Thread(target=self.tracking_loop, daemon=True)
        self.tracking_thread.start()
        
        self.gui.update_status("Starting eye tracking...")
    
    def stop_tracking(self):
        """Stop the eye tracking process"""
        self.running = False
        self.gui.set_tracking_state(False)
        
        if self.eye_tracker:
            self.eye_tracker.stop()
        
        # Wait for thread to finish
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.tracking_thread.join(timeout=2.0)
        
        self.gui.update_status("Eye tracking stopped")
    
    def tracking_loop(self):
        """Main tracking loop running in separate thread"""
        try:
            self.eye_tracker.start()
            
            while self.running:
                # Process eye tracking
                faces_detected = self.eye_tracker.process_frame()
                
                # Update GUI status
                if faces_detected:
                    self.gui.update_status("Tracking active - Face detected")
                else:
                    self.gui.update_status("Tracking active - No face detected")
                
                # Small delay to prevent excessive CPU usage
                time.sleep(0.001)
                
        except Exception as e:
            self.gui.update_status(f"Tracking error: {str(e)}")
            messagebox.showerror("Tracking Error", f"An error occurred during tracking: {str(e)}")
        finally:
            if self.eye_tracker:
                self.eye_tracker.stop()
    
    def show_calibration(self):
        """Show calibration dialog"""
        self.gui.show_calibration_dialog(self.eye_tracker, self.morse_decoder)
    
    def clear_output(self):
        """Clear all output and reset"""
        self.gui.clear_output()
        if self.morse_decoder:
            self.morse_decoder.reset()
    
    def run(self):
        """Start the application main loop"""
        try:
            # Set up cleanup on window close
            self.gui.root.protocol("WM_DELETE_WINDOW", self.on_closing)
            
            # Start the GUI main loop
            self.gui.run()
            
        except KeyboardInterrupt:
            print("\nApplication interrupted by user")
            self.cleanup()
        except Exception as e:
            messagebox.showerror("Application Error", f"An unexpected error occurred: {str(e)}")
            self.cleanup()
    
    def on_closing(self):
        """Handle application closing"""
        self.cleanup()
        self.gui.root.destroy()
    
    def cleanup(self):
        """Clean up resources before exit"""
        print("Cleaning up...")
        
        # Stop tracking
        if self.running:
            self.stop_tracking()
        
        # Clean up eye tracker
        if self.eye_tracker:
            self.eye_tracker.cleanup()
        
        print("Cleanup complete")

def check_dependencies():
    """Check if all required dependencies are installed"""
    required_packages = {
        'cv2': 'opencv-python',
        'dlib': 'dlib',
        'numpy': 'numpy',
        'pygame': 'pygame'
    }
    
    missing_packages = []
    
    for package, pip_name in required_packages.items():
        try:
            __import__(package)
            print(f"✓ {package} found")
        except ImportError:
            missing_packages.append(pip_name)
            print(f"✗ {package} missing")
    
    if missing_packages:
        print("\n" + "="*50)
        print("MISSING DEPENDENCIES")
        print("="*50)
        print("The following packages are required but not installed:")
        for package in missing_packages:
            print(f"  - {package}")
        print(f"\nInstall with: pip install {' '.join(missing_packages)}")
        print("="*50)
        return False
    
    return True

def check_model_file():
    """Check if the dlib shape predictor model file exists"""
    model_file = "shape_predictor_68_face_landmarks.dat"
    
    if not os.path.exists(model_file):
        print("\n" + "="*50)
        print("MISSING MODEL FILE")
        print("="*50)
        print(f"Required file: {model_file}")
        print("This file is needed for facial landmark detection.")
        print("\nDownload from:")
        print("http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
        print("\nExtract the .dat file to the same directory as this script.")
        print("="*50)
        return False
    
    print(f"✓ {model_file} found")
    return True

def main():
    """Main entry point"""
    print("Eye-Tracking Morse Code System")
    print("="*40)
    
    # Check dependencies
    print("Checking dependencies...")
    if not check_dependencies():
        input("\nPress Enter to exit...")
        return 1
    
    # Check model file
    print("Checking model files...")
    if not check_model_file():
        input("\nPress Enter to exit...")
        return 1
    
    print("All dependencies satisfied!")
    print("Starting application...\n")
    
    try:
        # Create and run the application
        app = EyeTrackingMorseApp()
        app.run()
        return 0
        
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        input("\nPress Enter to exit...")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)