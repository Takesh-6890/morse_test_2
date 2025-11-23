#!/usr/bin/env python3
"""
GUI Module for Eye-Tracking Morse Code System
Provides the graphical user interface using tkinter
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, font
import threading
import time
from datetime import datetime

class MorseCodeGUI:
    """Main GUI class for the Morse Code application"""
    
    def __init__(self, start_callback, stop_callback, calibrate_callback, 
                 clear_callback, morse_decoder):
        """
        Initialize the GUI
        
        Args:
            start_callback: Function to start eye tracking
            stop_callback: Function to stop eye tracking
            calibrate_callback: Function to show calibration
            clear_callback: Function to clear output
            morse_decoder: MorseDecoder instance for reference
        """
        self.start_callback = start_callback
        self.stop_callback = stop_callback
        self.calibrate_callback = calibrate_callback
        self.clear_callback = clear_callback
        self.morse_decoder = morse_decoder
        
        # Initialize root window
        self.root = tk.Tk()
        self.setup_window()
        
        # State variables
        self.is_tracking = False
        self.status_text = tk.StringVar(value="Ready")
        self.morse_display = tk.StringVar(value="")
        self.blink_indicator_state = False
        
        # Create GUI components
        self.create_menu()
        self.create_toolbar()
        self.create_main_panels()
        self.create_status_bar()
        
        # Start periodic updates
        self.start_periodic_updates()
    
    def setup_window(self):
        """Configure the main window"""
        self.root.title("Eye-Tracking Morse Code System v1.0")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Configure style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Configure colors
        self.root.configure(bg='#f0f0f0')
        
        # Configure fonts
        self.default_font = font.nametofont("TkDefaultFont")
        self.mono_font = font.Font(family="Courier New", size=12)
        self.large_font = font.Font(family="Arial", size=14, weight="bold")
        
        # Center window on screen
        self.center_window()
    
    def center_window(self):
        """Center the window on the screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_menu(self):
        """Create the application menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Session", command=self.new_session)
        file_menu.add_command(label="Save Output", command=self.save_output)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Calibration", command=self.calibrate_callback)
        tools_menu.add_command(label="Statistics", command=self.show_statistics)
        tools_menu.add_command(label="Morse Code Reference", command=self.show_morse_reference)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Instructions", command=self.show_instructions)
        help_menu.add_command(label="About", command=self.show_about)
    
    def create_toolbar(self):
        """Create the toolbar with main controls"""
        toolbar_frame = ttk.Frame(self.root)
        toolbar_frame.pack(fill='x', padx=5, pady=5)
        
        # Control buttons
        self.start_btn = ttk.Button(toolbar_frame, text="▶ Start Tracking", 
                                   command=self.start_tracking, style='Accent.TButton')
        self.start_btn.pack(side='left', padx=2)
        
        self.stop_btn = ttk.Button(toolbar_frame, text="⏹ Stop", 
                                  command=self.stop_tracking, state='disabled')
        self.stop_btn.pack(side='left', padx=2)
        
        ttk.Separator(toolbar_frame, orient='vertical').pack(side='left', fill='y', padx=5)
        
        self.calibrate_btn = ttk.Button(toolbar_frame, text="🔧 Calibrate", 
                                       command=self.calibrate_callback)
        self.calibrate_btn.pack(side='left', padx=2)
        
        self.clear_btn = ttk.Button(toolbar_frame, text="🗑 Clear", 
                                   command=self.clear_output)
        self.clear_btn.pack(side='left', padx=2)
        
        ttk.Separator(toolbar_frame, orient='vertical').pack(side='left', fill='y', padx=5)
        
        self.stats_btn = ttk.Button(toolbar_frame, text="📊 Statistics", 
                                   command=self.show_statistics)
        self.stats_btn.pack(side='left', padx=2)
        
        self.help_btn = ttk.Button(toolbar_frame, text="❓ Help", 
                                  command=self.show_instructions)
        self.help_btn.pack(side='left', padx=2)
        
        # Status indicator on the right
        self.create_status_indicator(toolbar_frame)
    
    def create_status_indicator(self, parent):
        """Create visual status indicator"""
        status_frame = ttk.Frame(parent)
        status_frame.pack(side='right', padx=10)
        
        ttk.Label(status_frame, text="Status:").pack(side='left')
        
        self.status_canvas = tk.Canvas(status_frame, width=20, height=20, bg='white')
        self.status_canvas.pack(side='left', padx=5)
        
        # Create status indicator circle
        self.status_circle = self.status_canvas.create_oval(2, 2, 18, 18, 
                                                           fill='red', outline='darkred')
        
        self.status_label = ttk.Label(status_frame, textvariable=self.status_text, 
                                     font=('Arial', 10, 'bold'))
        self.status_label.pack(side='left', padx=5)
    
    def create_main_panels(self):
        """Create the main content panels"""
        # Main container with paned window
        main_paned = ttk.PanedWindow(self.root, orient='horizontal')
        main_paned.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Left panel
        left_frame = ttk.Frame(main_paned)
        main_paned.add(left_frame, weight=2)
        
        # Right panel
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=1)
        
        self.create_left_panel(left_frame)
        self.create_right_panel(right_frame)
    
    def create_left_panel(self, parent):
        """Create the left panel with output and morse display"""
        # Morse code display
        morse_frame = ttk.LabelFrame(parent, text="Current Morse Code", padding=10)
        morse_frame.pack(fill='x', pady=(0, 5))
        
        self.morse_label = ttk.Label(morse_frame, textvariable=self.morse_display, 
                                    font=('Courier New', 18, 'bold'), 
                                    foreground='blue', background='white',
                                    relief='sunken', padding=10)
        self.morse_label.pack(fill='x')
        
        # Visual feedback
        feedback_frame = ttk.Frame(morse_frame)
        feedback_frame.pack(fill='x', pady=(10, 0))
        
        ttk.Label(feedback_frame, text="Blink Indicator:").pack(side='left')
        
        self.blink_canvas = tk.Canvas(feedback_frame, width=40, height=40, bg='white')
        self.blink_canvas.pack(side='left', padx=10)
        
        self.blink_indicator = self.blink_canvas.create_oval(5, 5, 35, 35, 
                                                            fill='gray', outline='black')
        
        # Output text area
        output_frame = ttk.LabelFrame(parent, text="Decoded Text", padding=10)
        output_frame.pack(fill='both', expand=True)
        
        # Text widget with scrollbar
        text_frame = ttk.Frame(output_frame)
        text_frame.pack(fill='both', expand=True)
        
        self.output_text = tk.Text(text_frame, font=('Arial', 12), wrap='word',
                                  undo=True, maxundo=50)
        scrollbar = ttk.Scrollbar(text_frame, orient='vertical', 
                                 command=self.output_text.yview)
        
        self.output_text.configure(yscrollcommand=scrollbar.set)
        
        self.output_text.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Text controls
        text_controls = ttk.Frame(output_frame)
        text_controls.pack(fill='x', pady=(5, 0))
        
        ttk.Button(text_controls, text="Copy", 
                  command=self.copy_output).pack(side='left', padx=2)
        ttk.Button(text_controls, text="Save", 
                  command=self.save_output).pack(side='left', padx=2)
        ttk.Button(text_controls, text="Clear", 
                  command=self.clear_output).pack(side='left', padx=2)
    
    def create_right_panel(self, parent):
        """Create the right panel with controls and info"""
        # Instructions
        instructions_frame = ttk.LabelFrame(parent, text="Quick Instructions", padding=10)
        instructions_frame.pack(fill='x', pady=(0, 5))
        
        instructions_text = (
            "• Short blinks (< 0.4s) = DOT (.)\n"
            "• Long blinks (> 0.4s) = DASH (-)\n"
            "• Pause 2.5s to complete letter\n"
            "• Pause 5s to add word space\n"
            "• Use Calibrate to adjust timing"
        )
        
        ttk.Label(instructions_frame, text=instructions_text, 
                 justify='left', font=('Arial', 9)).pack(anchor='w')
        
        # Statistics display
        stats_frame = ttk.LabelFrame(parent, text="Session Statistics", padding=10)
        stats_frame.pack(fill='x', pady=(0, 5))
        
        self.stats_text = tk.Text(stats_frame, height=8, font=('Courier New', 9),
                                 state='disabled', bg='#f8f8f8')
        self.stats_text.pack(fill='x')
        
        # Recent history
        history_frame = ttk.LabelFrame(parent, text="Recent Letters", padding=10)
        history_frame.pack(fill='both', expand=True)
        
        # History listbox
        history_list_frame = ttk.Frame(history_frame)
        history_list_frame.pack(fill='both', expand=True)
        
        self.history_listbox = tk.Listbox(history_list_frame, font=('Courier New', 10))
        history_scrollbar = ttk.Scrollbar(history_list_frame, orient='vertical',
                                         command=self.history_listbox.yview)
        
        self.history_listbox.configure(yscrollcommand=history_scrollbar.set)
        
        self.history_listbox.pack(side='left', fill='both', expand=True)
        history_scrollbar.pack(side='right', fill='y')
    
    def create_status_bar(self):
        """Create the bottom status bar"""
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill='x', side='bottom')
        
        ttk.Separator(status_frame, orient='horizontal').pack(fill='x')
        
        status_content = ttk.Frame(status_frame)
        status_content.pack(fill='x', padx=5, pady=2)
        
        # Time display
        self.time_label = ttk.Label(status_content, text="")
        self.time_label.pack(side='right')
        
        # Main status
        self.main_status = ttk.Label(status_content, text="Ready")
        self.main_status.pack(side='left')
    
    def start_tracking(self):
        """Start eye tracking"""
        self.is_tracking = True
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.update_status_indicator('active')
        
        # Call the callback
        if self.start_callback:
            self.start_callback()
    
    def stop_tracking(self):
        """Stop eye tracking"""
        self.is_tracking = False
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.update_status_indicator('inactive')
        
        # Call the callback
        if self.stop_callback:
            self.stop_callback()
    
    def set_tracking_state(self, is_tracking):
        """Set the tracking state from external source"""
        self.is_tracking = is_tracking
        if is_tracking:
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.update_status_indicator('active')
        else:
            self.start_btn.config(state='normal')
            self.stop_btn.config(state='disabled')
            self.update_status_indicator('inactive')
    
    def update_status_indicator(self, state):
        """Update the visual status indicator"""
        colors = {
            'active': 'green',
            'inactive': 'red',
            'warning': 'orange',
            'error': 'darkred'
        }
        
        color = colors.get(state, 'gray')
        self.status_canvas.itemconfig(self.status_circle, fill=color)
    
    def update_morse_display(self, morse_code):
        """Update the morse code display"""
        self.morse_display.set(morse_code)
        
        # Update blink indicator
        self.blink_indicator_state = not self.blink_indicator_state
        color = 'lightgreen' if self.blink_indicator_state else 'gray'
        self.blink_canvas.itemconfig(self.blink_indicator, fill=color)
        
        # Reset indicator after short delay
        self.root.after(200, lambda: self.blink_canvas.itemconfig(
            self.blink_indicator, fill='gray'))
    
    def add_text(self, text):
        """Add text to the output area"""
        self.output_text.insert(tk.END, text)
        self.output_text.see(tk.END)
        
        # Update history if it's a single character
        if len(text) == 1 and text.isalnum():
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.history_listbox.insert(tk.END, f"{timestamp}: {text}")
            self.history_listbox.see(tk.END)
            
            # Limit history size
            if self.history_listbox.size() > 50:
                self.history_listbox.delete(0)
    
    def update_status(self, status):
        """Update the status display"""
        self.status_text.set(status)
        self.main_status.config(text=status)
    
    def clear_output(self):
        """Clear all output"""
        self.output_text.delete(1.0, tk.END)
        self.morse_display.set("")
        self.history_listbox.delete(0, tk.END)
        
        if self.clear_callback:
            self.clear_callback()
    
    def copy_output(self):
        """Copy output text to clipboard"""
        try:
            text = self.output_text.get(1.0, tk.END).strip()
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.update_status("Text copied to clipboard")
        except Exception as e:
            messagebox.showerror("Error", f"Could not copy text: {str(e)}")
    
    def save_output(self):
        """Save output text to file"""
        from tkinter import filedialog
        
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                title="Save Morse Code Output"
            )
            
            if filename:
                text = self.output_text.get(1.0, tk.END).strip()
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(text)
                self.update_status(f"Output saved to {filename}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {str(e)}")
    
    def new_session(self):
        """Start a new session"""
        if messagebox.askyesno("New Session", "Clear all data and start fresh?"):
            self.clear_output()
            if self.morse_decoder:
                self.morse_decoder.reset()
            self.update_status("New session started")
    
    def show_statistics(self):
        """Show detailed statistics window"""
        if not self.morse_decoder:
            return
        
        stats_window = tk.Toplevel(self.root)
        stats_window.title("Session Statistics")
        stats_window.geometry("400x500")
        stats_window.resizable(False, False)
        
        # Get statistics
        stats = self.morse_decoder.get_statistics()
        
        # Create statistics display
        stats_frame = ttk.Frame(stats_window, padding=20)
        stats_frame.pack(fill='both', expand=True)
        
        ttk.Label(stats_frame, text="Session Statistics", 
                 font=('Arial', 14, 'bold')).pack(pady=(0, 20))
        
        # Statistics data
        stats_data = [
            ("Total Blinks", stats['total_blinks']),
            ("Dots Entered", stats['dots_count']),
            ("Dashes Entered", stats['dashes_count']),
            ("Valid Letters", stats['valid_letters']),
            ("Invalid Sequences", stats['invalid_sequences']),
            ("Words Completed", stats['words_completed']),
            ("Accuracy", f"{stats['accuracy']:.1f}%"),
            ("Characters/Minute", f"{stats['cpm']:.1f}"),
            ("Words/Minute", f"{stats['wpm']:.1f}")
        ]
        
        for label, value in stats_data:
            row_frame = ttk.Frame(stats_frame)
            row_frame.pack(fill='x', pady=2)
            
            ttk.Label(row_frame, text=f"{label}:", 
                     font=('Arial', 10)).pack(side='left')
            ttk.Label(row_frame, text=str(value), 
                     font=('Arial', 10, 'bold')).pack(side='right')
        
        # Close button
        ttk.Button(stats_frame, text="Close", 
                  command=stats_window.destroy).pack(pady=(20, 0))
    
    def show_morse_reference(self):
        """Show Morse code reference window"""
        if not self.morse_decoder:
            return
        
        ref_window = tk.Toplevel(self.root)
        ref_window.title("Morse Code Reference")
        ref_window.geometry("500x600")
        
        # Create text widget with scrollbar
        text_frame = ttk.Frame(ref_window)
        text_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        ref_text = scrolledtext.ScrolledText(text_frame, font=('Courier New', 10))
        ref_text.pack(fill='both', expand=True)
        
        # Insert morse code table
        morse_table = self.morse_decoder.get_morse_table()
        ref_text.insert(1.0, morse_table)
        ref_text.config(state='disabled')
        
        # Close button
        ttk.Button(ref_window, text="Close", 
                  command=ref_window.destroy).pack(pady=10)
    
    def show_instructions(self):
        """Show detailed instructions window"""
        instructions_window = tk.Toplevel(self.root)
        instructions_window.title("Instructions")
        instructions_window.geometry("600x500")
        
        text_frame = ttk.Frame(instructions_window)
        text_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        instructions_text = scrolledtext.ScrolledText(text_frame, font=('Arial', 10))
        instructions_text.pack(fill='both', expand=True)
        
        instructions_content = """
EYE-TRACKING MORSE CODE SYSTEM - INSTRUCTIONS

GETTING STARTED:
1. Ensure your camera is connected and working
2. Position yourself about 2 feet from the camera
3. Make sure your face is well-lit and clearly visible
4. Click 'Start Tracking' to begin

MORSE CODE INPUT:
• Short blinks (less than 0.4 seconds) = DOT (.)
• Long blinks (more than 0.4 seconds) = DASH (-)
• Pause 2.5 seconds between dots/dashes to complete a letter
• Pause 5 seconds to add a space between words

CALIBRATION:
- Use the Calibrate button to adjust timing settings
- Adjust blink threshold if detection is too sensitive/insensitive
- Modify dot/dash duration thresholds as needed
- Test with known morse sequences

TIPS FOR BEST RESULTS:
• Keep your head steady and face the camera directly
• Blink deliberately - avoid natural rapid blinks
• Practice with simple letters first (E=dot, T=dash)
• Use consistent timing for your blinks
• Take breaks to avoid eye strain

TROUBLESHOOTING:
- If no face is detected: Check lighting and camera position
- If blinks aren't detected: Try the calibration feature
- If wrong characters appear: Adjust timing in calibration
- For better accuracy: Practice consistent blink timing

KEYBOARD SHORTCUTS:
- Ctrl+S: Save output
- Ctrl+C: Copy output
- Ctrl+N: New session
- F1: Show this help

MORSE CODE BASICS:
A: .-    B: -...  C: -.-.  D: -..   E: .
F: ..-.  G: --.   H: ....  I: ..    J: .---
K: -.-   L: .-..  M: --    N: -.    O: ---
P: .--.  Q: --.-  R: .-.   S: ...   T: -
U: ..-   V: ...-  W: .--   X: -..-  Y: -.--
Z: --..

Numbers 1-9, 0: .----, ..---, ...--, ...-, ....., -...., --..., ---.., ----., -----

Remember: Practice makes perfect! Start with simple words and gradually work up to more complex text.
"""
        
        instructions_text.insert(1.0, instructions_content)
        instructions_text.config(state='disabled')
        
        # Close button
        ttk.Button(instructions_window, text="Close", 
                  command=instructions_window.destroy).pack(pady=10)
    
    def show_about(self):
        """Show about dialog"""
        about_text = """
Eye-Tracking Morse Code System v1.0

A real-time eye-tracking application that converts
blink patterns into Morse code and translates them
to readable text.

Features:
• Real-time eye tracking and blink detection
• Morse code translation with audio feedback
• Customizable timing and sensitivity settings
• Session statistics and performance monitoring
• Complete Morse code reference guide

Technology:
• OpenCV for computer vision
• dlib for facial landmark detection
• Python tkinter for GUI
• Pygame for audio feedback

Developed with accessibility and communication
assistance in mind.

© 2024 - Open Source Project
"""
        
        messagebox.showinfo("About", about_text)
    
    def show_calibration_dialog(self, eye_tracker, morse_decoder):
        """Show calibration dialog window"""
        calib_window = tk.Toplevel(self.root)
        calib_window.title("System Calibration")
        calib_window.geometry("500x600")
        calib_window.resizable(False, False)
        
        # Make window modal
        calib_window.transient(self.root)
        calib_window.grab_set()
        
        notebook = ttk.Notebook(calib_window)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Eye tracking calibration tab
        self.create_eye_calibration_tab(notebook, eye_tracker)
        
        # Morse timing calibration tab
        self.create_morse_calibration_tab(notebook, morse_decoder)
        
        # Buttons frame
        button_frame = ttk.Frame(calib_window)
        button_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(button_frame, text="Apply All", 
                  command=lambda: self.apply_calibration(calib_window, eye_tracker, morse_decoder)).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Reset to Defaults", 
                  command=lambda: self.reset_calibration(eye_tracker, morse_decoder)).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=calib_window.destroy).pack(side='right', padx=5)
    
    def create_eye_calibration_tab(self, notebook, eye_tracker):
        """Create eye tracking calibration tab"""
        eye_frame = ttk.Frame(notebook)
        notebook.add(eye_frame, text="Eye Tracking")
        
        # Get current settings
        if eye_tracker:
            calib_data = eye_tracker.get_calibration_data()
        else:
            calib_data = {'ear_threshold': 0.25}
        
        # EAR Threshold
        ttk.Label(eye_frame, text="Eye Aspect Ratio Threshold:", 
                 font=('Arial', 10, 'bold')).pack(anchor='w', padx=10, pady=(10, 5))
        ttk.Label(eye_frame, text="Lower values = more sensitive to blinks", 
                 font=('Arial', 8)).pack(anchor='w', padx=10)
        
        self.ear_threshold_var = tk.DoubleVar(value=calib_data.get('ear_threshold', 0.25))
        ear_scale = ttk.Scale(eye_frame, from_=0.15, to=0.35, 
                             variable=self.ear_threshold_var, orient='horizontal')
        ear_scale.pack(fill='x', padx=10, pady=5)
        
        ear_value_label = ttk.Label(eye_frame, text="")
        ear_value_label.pack(anchor='w', padx=10)
        
        def update_ear_label(*args):
            ear_value_label.config(text=f"Current value: {self.ear_threshold_var.get():.3f}")
        
        self.ear_threshold_var.trace('w', update_ear_label)
        update_ear_label()
        
        # Auto-calibration button
        ttk.Button(eye_frame, text="Auto-Calibrate EAR Threshold", 
                  command=lambda: self.auto_calibrate_ear(eye_tracker)).pack(pady=20)
        
        # Instructions
        instructions = """
AUTO-CALIBRATION INSTRUCTIONS:
1. Click 'Auto-Calibrate EAR Threshold'
2. Look directly at the camera
3. Blink naturally for 10-15 seconds
4. The system will automatically set the optimal threshold

MANUAL ADJUSTMENT:
• If blinks are not detected: Lower the threshold
• If false blinks are detected: Raise the threshold
• Test with deliberate blinks after adjustment
"""
        
        ttk.Label(eye_frame, text=instructions, justify='left', 
                 font=('Arial', 9)).pack(anchor='w', padx=10, pady=10)
    
    def create_morse_calibration_tab(self, notebook, morse_decoder):
        """Create Morse timing calibration tab"""
        morse_frame = ttk.Frame(notebook)
        notebook.add(morse_frame, text="Morse Timing")
        
        # Get current settings
        if morse_decoder:
            timing_config = morse_decoder.get_timing_config()
        else:
            timing_config = {
                'dot_max_duration': 0.4,
                'dash_min_duration': 0.4,
                'letter_gap': 2.5,
                'word_gap': 5.0
            }
        
        # Create timing controls
        self.timing_vars = {}
        
        timing_settings = [
            ('dot_max_duration', 'Dot Maximum Duration (s)', 0.2, 1.0),
            ('dash_min_duration', 'Dash Minimum Duration (s)', 0.3, 1.5),
            ('letter_gap', 'Letter Completion Gap (s)', 1.0, 5.0),
            ('word_gap', 'Word Space Gap (s)', 3.0, 10.0)
        ]
        
        for key, label, min_val, max_val in timing_settings:
            ttk.Label(morse_frame, text=f"{label}:", 
                     font=('Arial', 10, 'bold')).pack(anchor='w', padx=10, pady=(10, 2))
            
            self.timing_vars[key] = tk.DoubleVar(value=timing_config.get(key, min_val))
            
            scale = ttk.Scale(morse_frame, from_=min_val, to=max_val, 
                             variable=self.timing_vars[key], orient='horizontal')
            scale.pack(fill='x', padx=10, pady=2)
            
            value_label = ttk.Label(morse_frame, text="")
            value_label.pack(anchor='w', padx=10, pady=(0, 5))
            
            # Update label function
            def make_update_func(var, label_widget, unit='s'):
                def update_label(*args):
                    label_widget.config(text=f"Current: {var.get():.2f}{unit}")
                return update_label
            
            update_func = make_update_func(self.timing_vars[key], value_label)
            self.timing_vars[key].trace('w', update_func)
            update_func()
        
        # Test area
        test_frame = ttk.LabelFrame(morse_frame, text="Test Area", padding=10)
        test_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(test_frame, text="Practice morse code timing with these settings:").pack(anchor='w')
        ttk.Button(test_frame, text="Test Dot Pattern", 
                  command=lambda: self.test_morse_pattern('dot')).pack(side='left', padx=5, pady=5)
        ttk.Button(test_frame, text="Test Dash Pattern", 
                  command=lambda: self.test_morse_pattern('dash')).pack(side='left', padx=5, pady=5)
    
    def auto_calibrate_ear(self, eye_tracker):
        """Perform automatic EAR threshold calibration"""
        if not eye_tracker:
            messagebox.showerror("Error", "Eye tracker not available")
            return
        
        if messagebox.askyesno("Auto-Calibration", 
                              "This will analyze your natural blinking pattern.\n"
                              "Look at the camera and blink normally for 15 seconds.\n"
                              "Continue?"):
            try:
                # Perform calibration in separate thread
                def calibrate():
                    eye_tracker.calibrate_ear_threshold(30)
                    # Update the GUI with new value
                    new_threshold = eye_tracker.get_calibration_data()['ear_threshold']
                    self.root.after(0, lambda: self.ear_threshold_var.set(new_threshold))
                    self.root.after(0, lambda: messagebox.showinfo("Calibration Complete", 
                                    f"New threshold set to: {new_threshold:.3f}"))
                
                threading.Thread(target=calibrate, daemon=True).start()
                
            except Exception as e:
                messagebox.showerror("Calibration Error", f"Calibration failed: {str(e)}")
    
    def test_morse_pattern(self, pattern_type):
        """Test morse code pattern timing"""
        if pattern_type == 'dot':
            messagebox.showinfo("Dot Test", 
                               f"Blink for LESS than {self.timing_vars['dot_max_duration'].get():.2f} seconds")
        else:
            messagebox.showinfo("Dash Test", 
                               f"Blink for MORE than {self.timing_vars['dash_min_duration'].get():.2f} seconds")
    
    def apply_calibration(self, window, eye_tracker, morse_decoder):
        """Apply calibration settings"""
        try:
            # Apply eye tracking settings
            if eye_tracker:
                eye_data = {'ear_threshold': self.ear_threshold_var.get()}
                eye_tracker.set_calibration_data(eye_data)
            
            # Apply morse timing settings
            if morse_decoder:
                timing_data = {k: v.get() for k, v in self.timing_vars.items()}
                morse_decoder.set_timing_config(timing_data)
            
            messagebox.showinfo("Calibration", "Settings applied successfully!")
            window.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply settings: {str(e)}")
    
    def reset_calibration(self, eye_tracker, morse_decoder):
        """Reset calibration to defaults"""
        if messagebox.askyesno("Reset Calibration", "Reset all settings to defaults?"):
            # Reset eye tracking
            if eye_tracker:
                default_eye = {'ear_threshold': 0.25}
                eye_tracker.set_calibration_data(default_eye)
                self.ear_threshold_var.set(0.25)
            
            # Reset morse timing
            if morse_decoder:
                default_timing = {
                    'dot_max_duration': 0.4,
                    'dash_min_duration': 0.4,
                    'letter_gap': 2.5,
                    'word_gap': 5.0
                }
                morse_decoder.set_timing_config(default_timing)
                
                for key, value in default_timing.items():
                    if key in self.timing_vars:
                        self.timing_vars[key].set(value)
            
            messagebox.showinfo("Reset", "All settings reset to defaults!")
    
    def start_periodic_updates(self):
        """Start periodic GUI updates"""
        self.update_time_display()
        self.update_statistics_display()
        self.update_morse_decoder()
    
    def update_time_display(self):
        """Update the time display"""
        current_time = datetime.now().strftime("%H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time_display)
    
    def update_statistics_display(self):
        """Update the statistics display"""
        if self.morse_decoder:
            stats = self.morse_decoder.get_statistics()
            
            stats_text = f"""Blinks: {stats['total_blinks']}
Dots: {stats['dots_count']}
Dashes: {stats['dashes_count']}
Letters: {stats['valid_letters']}
Accuracy: {stats['accuracy']:.1f}%
WPM: {stats['wpm']:.1f}"""
            
            self.stats_text.config(state='normal')
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(1.0, stats_text)
            self.stats_text.config(state='disabled')
        
        self.root.after(2000, self.update_statistics_display)
    
    def update_morse_decoder(self):
        """Update morse decoder state"""
        if self.morse_decoder:
            self.morse_decoder.update()
        self.root.after(100, self.update_morse_decoder)
    
    def run(self):
        """Start the GUI main loop"""
        self.root.mainloop()
    
    def cleanup(self):
        """Clean up resources"""
        print("GUI cleanup complete")