#!/usr/bin/env python3
"""
Eye Tracker Module
Handles real-time eye tracking and blink detection using OpenCV and dlib
"""

import cv2
import numpy as np
import dlib
import time
import json
import os
from collections import deque

class EyeTracker:
    """Eye tracking class for detecting blinks and eye movements"""
    
    def __init__(self, blink_callback=None):
        """
        Initialize the eye tracker
        
        Args:
            blink_callback: Function to call when a blink is detected
        """
        self.blink_callback = blink_callback
        
        # Initialize dlib components
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = None
        
        # Camera components
        self.cap = None
        self.camera_width = 640
        self.camera_height = 480
        self.fps = 30
        
        # Blink detection parameters
        self.calibration_data = {
            'ear_threshold': 0.25,
            'ear_consec_frames': 2,
            'blink_min_duration': 0.1,
            'blink_max_duration': 2.0,
            'calibration_samples': 30
        }
        
        # Blink detection state
        self.ear_values = deque(maxlen=10)
        self.blink_counter = 0
        self.is_blinking = False
        self.blink_start_time = 0
        self.last_blink_end_time = 0
        
        # Eye landmark indices (dlib 68-point model)
        self.LEFT_EYE_INDICES = list(range(42, 48))
        self.RIGHT_EYE_INDICES = list(range(36, 42))
        
        # Load configuration and model
        self.load_calibration()
        self.load_shape_predictor()
        
        # Debug/visualization
        self.show_video = False
        self.debug_mode = False
    
    def load_shape_predictor(self):
        """Load the dlib shape predictor model"""
        predictor_path = "shape_predictor_68_face_landmarks.dat"
        
        if not os.path.exists(predictor_path):
            raise FileNotFoundError(
                f"Shape predictor model not found: {predictor_path}\n"
                "Download from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2"
            )
        
        try:
            self.predictor = dlib.shape_predictor(predictor_path)
            print("✓ Shape predictor loaded successfully")
        except Exception as e:
            raise RuntimeError(f"Failed to load shape predictor: {str(e)}")
    
    def load_calibration(self):
        """Load calibration settings from file"""
        config_file = "eye_tracker_config.json"
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    loaded_config = json.load(f)
                    self.calibration_data.update(loaded_config)
                print("✓ Calibration settings loaded")
        except Exception as e:
            print(f"Warning: Could not load calibration: {e}")
    
    def save_calibration(self):
        """Save current calibration settings to file"""
        config_file = "eye_tracker_config.json"
        
        try:
            with open(config_file, 'w') as f:
                json.dump(self.calibration_data, f, indent=2)
            print("✓ Calibration settings saved")
        except Exception as e:
            print(f"Warning: Could not save calibration: {e}")
    
    def calculate_eye_aspect_ratio(self, eye_landmarks):
        """
        Calculate Eye Aspect Ratio (EAR) for blink detection
        
        Args:
            eye_landmarks: Array of (x, y) coordinates for eye landmarks
            
        Returns:
            float: Eye aspect ratio
        """
        # Calculate vertical distances
        A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
        B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
        
        # Calculate horizontal distance
        C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
        
        # Calculate EAR
        ear = (A + B) / (2.0 * C)
        return ear
    
    def extract_eye_landmarks(self, landmarks):
        """
        Extract eye landmarks from facial landmarks
        
        Args:
            landmarks: dlib landmarks object
            
        Returns:
            tuple: (left_eye_landmarks, right_eye_landmarks)
        """
        # Convert landmarks to numpy array
        points = np.array([[p.x, p.y] for p in landmarks.parts()])
        
        # Extract eye regions
        left_eye = points[self.LEFT_EYE_INDICES]
        right_eye = points[self.RIGHT_EYE_INDICES]
        
        return left_eye, right_eye
    
    def detect_blink(self, landmarks):
        """
        Detect blinks using Eye Aspect Ratio
        
        Args:
            landmarks: dlib landmarks object
            
        Returns:
            tuple: (is_blinking, ear_value)
        """
        left_eye, right_eye = self.extract_eye_landmarks(landmarks)
        
        # Calculate EAR for both eyes
        left_ear = self.calculate_eye_aspect_ratio(left_eye)
        right_ear = self.calculate_eye_aspect_ratio(right_eye)
        
        # Average EAR
        ear = (left_ear + right_ear) / 2.0
        
        # Store EAR values for smoothing
        self.ear_values.append(ear)
        
        # Use smoothed EAR
        smoothed_ear = np.mean(list(self.ear_values))
        
        # Detect blink
        is_eye_closed = smoothed_ear < self.calibration_data['ear_threshold']
        
        return is_eye_closed, smoothed_ear
    
    def process_blink_detection(self, is_eye_closed, current_time):
        """
        Process blink detection logic and trigger callbacks
        
        Args:
            is_eye_closed: Boolean indicating if eyes are closed
            current_time: Current timestamp
        """
        if is_eye_closed:
            if not self.is_blinking:
                # Start of blink
                self.is_blinking = True
                self.blink_start_time = current_time
                self.blink_counter += 1
                
                if self.debug_mode:
                    print(f"Blink start detected at {current_time:.3f}")
        
        else:
            if self.is_blinking:
                # End of blink
                self.is_blinking = False
                blink_duration = current_time - self.blink_start_time
                self.last_blink_end_time = current_time
                
                # Validate blink duration
                min_duration = self.calibration_data['blink_min_duration']
                max_duration = self.calibration_data['blink_max_duration']
                
                if min_duration <= blink_duration <= max_duration:
                    if self.blink_callback:
                        self.blink_callback(blink_duration)
                    
                    if self.debug_mode:
                        print(f"Valid blink: {blink_duration:.3f}s")
                else:
                    if self.debug_mode:
                        print(f"Invalid blink duration: {blink_duration:.3f}s")
    
    def initialize_camera(self):
        """Initialize the camera for video capture"""
        try:
            self.cap = cv2.VideoCapture(0)
            
            if not self.cap.isOpened():
                raise RuntimeError("Could not open camera")
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.camera_width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.camera_height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Test camera
            ret, frame = self.cap.read()
            if not ret:
                raise RuntimeError("Could not read from camera")
            
            print("✓ Camera initialized successfully")
            return True
            
        except Exception as e:
            print(f"✗ Camera initialization failed: {e}")
            if self.cap:
                self.cap.release()
                self.cap = None
            return False
    
    def start(self):
        """Start the eye tracking system"""
        if not self.is_initialized():
            raise RuntimeError("Eye tracker not properly initialized")
        
        if not self.initialize_camera():
            raise RuntimeError("Failed to initialize camera")
        
        print("Eye tracking started")
    
    def stop(self):
        """Stop the eye tracking system"""
        if self.cap:
            self.cap.release()
            self.cap = None
        
        cv2.destroyAllWindows()
        print("Eye tracking stopped")
    
    def process_frame(self):
        """
        Process a single frame for eye tracking
        
        Returns:
            bool: True if faces were detected, False otherwise
        """
        if not self.cap or not self.cap.isOpened():
            return False
        
        # Capture frame
        ret, frame = self.cap.read()
        if not ret:
            return False
        
        # Convert to grayscale for processing
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.detector(gray)
        faces_detected = len(faces) > 0
        
        current_time = time.time()
        
        # Process each face
        for face in faces:
            # Get facial landmarks
            landmarks = self.predictor(gray, face)
            
            # Detect blinks
            is_eye_closed, ear_value = self.detect_blink(landmarks)
            
            # Process blink detection
            self.process_blink_detection(is_eye_closed, current_time)
            
            # Draw visualization if enabled
            if self.show_video:
                self.draw_eye_landmarks(frame, landmarks)
                self.draw_face_rectangle(frame, face)
                self.draw_ear_value(frame, ear_value)
        
        # Show video feed if enabled
        if self.show_video:
            cv2.imshow('Eye Tracking', frame)
            
            # Check for quit key
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                return False
            elif key == ord('d'):
                self.debug_mode = not self.debug_mode
                print(f"Debug mode: {'ON' if self.debug_mode else 'OFF'}")
        
        return faces_detected
    
    def draw_eye_landmarks(self, frame, landmarks):
        """Draw eye landmarks on the frame"""
        points = np.array([[p.x, p.y] for p in landmarks.parts()])
        
        # Draw left eye
        for i in self.LEFT_EYE_INDICES:
            cv2.circle(frame, tuple(points[i]), 2, (0, 255, 0), -1)
        
        # Draw right eye
        for i in self.RIGHT_EYE_INDICES:
            cv2.circle(frame, tuple(points[i]), 2, (0, 255, 0), -1)
        
        # Draw eye contours
        left_eye_hull = cv2.convexHull(points[self.LEFT_EYE_INDICES])
        right_eye_hull = cv2.convexHull(points[self.RIGHT_EYE_INDICES])
        
        cv2.drawContours(frame, [left_eye_hull], -1, (0, 255, 0), 1)
        cv2.drawContours(frame, [right_eye_hull], -1, (0, 255, 0), 1)
    
    def draw_face_rectangle(self, frame, face):
        """Draw rectangle around detected face"""
        cv2.rectangle(frame, (face.left(), face.top()), 
                     (face.right(), face.bottom()), (255, 0, 0), 2)
    
    def draw_ear_value(self, frame, ear_value):
        """Draw EAR value on frame"""
        text = f"EAR: {ear_value:.3f}"
        cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, (0, 0, 255), 2)
        
        # Draw threshold line
        threshold_text = f"Threshold: {self.calibration_data['ear_threshold']:.3f}"
        cv2.putText(frame, threshold_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, (0, 0, 255), 2)
        
        # Draw blink status
        status = "BLINKING" if self.is_blinking else "OPEN"
        color = (0, 0, 255) if self.is_blinking else (0, 255, 0)
        cv2.putText(frame, status, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, color, 2)
    
    def calibrate_ear_threshold(self, samples=None):
        """
        Calibrate the EAR threshold based on user's normal blinking
        
        Args:
            samples: Number of samples to take (uses config default if None)
        """
        if samples is None:
            samples = self.calibration_data['calibration_samples']
        
        print(f"Calibrating EAR threshold with {samples} samples...")
        print("Please look at the camera normally, blink naturally...")
        
        ear_samples = []
        
        if not self.cap or not self.cap.isOpened():
            if not self.initialize_camera():
                raise RuntimeError("Cannot calibrate without camera")
        
        sample_count = 0
        
        while sample_count < samples:
            ret, frame = self.cap.read()
            if not ret:
                continue
            
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.detector(gray)
            
            for face in faces:
                landmarks = self.predictor(gray, face)
                _, ear_value = self.detect_blink(landmarks)
                ear_samples.append(ear_value)
                sample_count += 1
                
                # Show progress
                if sample_count % 5 == 0:
                    print(f"Samples collected: {sample_count}/{samples}")
                
                break  # Only process first face
        
        if ear_samples:
            # Calculate new threshold (mean - 2 standard deviations)
            mean_ear = np.mean(ear_samples)
            std_ear = np.std(ear_samples)
            new_threshold = mean_ear - (2 * std_ear)
            
            # Ensure reasonable bounds
            new_threshold = max(0.15, min(0.35, new_threshold))
            
            self.calibration_data['ear_threshold'] = new_threshold
            self.save_calibration()
            
            print(f"Calibration complete!")
            print(f"Mean EAR: {mean_ear:.3f}")
            print(f"Std EAR: {std_ear:.3f}")
            print(f"New threshold: {new_threshold:.3f}")
        else:
            print("Calibration failed: No samples collected")
    
    def is_initialized(self):
        """Check if the eye tracker is properly initialized"""
        return self.predictor is not None
    
    def set_show_video(self, show):
        """Enable/disable video display"""
        self.show_video = show
    
    def set_debug_mode(self, debug):
        """Enable/disable debug mode"""
        self.debug_mode = debug
    
    def get_calibration_data(self):
        """Get current calibration settings"""
        return self.calibration_data.copy()
    
    def set_calibration_data(self, data):
        """Update calibration settings"""
        self.calibration_data.update(data)
        self.save_calibration()
    
    def cleanup(self):
        """Clean up resources"""
        self.stop()
        print("Eye tracker cleanup complete")