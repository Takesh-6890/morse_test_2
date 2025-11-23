#!/usr/bin/env python3
"""
Morse Code Decoder Module
Handles conversion of blink patterns to Morse code and text translation
"""

import time
import json
import os
import pygame
import numpy as np
from collections import deque

class MorseDecoder:
    """Morse code decoder for converting blink patterns to text"""
    
    def __init__(self):
        """Initialize the Morse decoder"""
        
        # Initialize pygame for audio feedback
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        # Morse code dictionary (International Morse Code)
        self.morse_dict = {
            # Letters
            '.-': 'A', '-...': 'B', '-.-.': 'C', '-..': 'D', '.': 'E',
            '..-.': 'F', '--.': 'G', '....': 'H', '..': 'I', '.---': 'J',
            '-.-': 'K', '.-..': 'L', '--': 'M', '-.': 'N', '---': 'O',
            '.--.': 'P', '--.-': 'Q', '.-.': 'R', '...': 'S', '-': 'T',
            '..-': 'U', '...-': 'V', '.--': 'W', '-..-': 'X', '-.--': 'Y',
            '--..': 'Z',
            
            # Numbers
            '.----': '1', '..---': '2', '...--': '3', '....-': '4',
            '.....': '5', '-....': '6', '--...': '7', '---..': '8',
            '----.': '9', '-----': '0',
            
            # Punctuation
            '--..--': ',', '.-.-.-': '.', '..--..': '?', '-..-.': '/',
            '-....-': '-', '-.--.': '(', '-.--.-': ')', '.--.-.': '@',
            '---...': ':', '-.-.-.': ';', '-...-': '=', '.-.-.': '+',
            '..--.-': '_', '...-..-': '$', '-.-.--': '!', '.-..-': '"',
            '.-..-.': "'", '.-----.': "'",
            
            # Special sequences
            '...---...': 'SOS',
            '.-.-': 'END_MESSAGE',
            '-.-.-': 'START_MESSAGE'
        }
        
        # Reverse dictionary for encoding
        self.char_to_morse = {v: k for k, v in self.morse_dict.items()}
        
        # Timing configuration
        self.timing_config = {
            'dot_max_duration': 0.4,      # Maximum duration for a dot
            'dash_min_duration': 0.4,     # Minimum duration for a dash
            'dash_max_duration': 1.5,     # Maximum duration for a dash
            'symbol_gap': 1.0,            # Gap between dots/dashes
            'letter_gap': 2.5,            # Gap between letters
            'word_gap': 5.0,              # Gap between words
            'timeout_duration': 8.0       # Timeout for incomplete sequences
        }
        
        # State variables
        self.current_morse = ""
        self.morse_buffer = deque(maxlen=50)
        self.last_input_time = 0
        self.is_receiving_morse = False
        self.decoded_text = ""
        
        # Statistics
        self.stats = {
            'total_blinks': 0,
            'dots_count': 0,
            'dashes_count': 0,
            'valid_letters': 0,
            'invalid_sequences': 0,
            'words_completed': 0
        }
        
        # Callback functions
        self.output_callback = None
        self.morse_callback = None
        self.status_callback = None
        
        # Load configuration
        self.load_config()
    
    def load_config(self):
        """Load timing configuration from file"""
        config_file = "morse_config.json"
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    loaded_config = json.load(f)
                    self.timing_config.update(loaded_config)
                print("✓ Morse decoder configuration loaded")
        except Exception as e:
            print(f"Warning: Could not load morse config: {e}")
    
    def save_config(self):
        """Save current configuration to file"""
        config_file = "morse_config.json"
        
        try:
            with open(config_file, 'w') as f:
                json.dump(self.timing_config, f, indent=2)
            print("✓ Morse decoder configuration saved")
        except Exception as e:
            print(f"Warning: Could not save morse config: {e}")
    
    def set_output_callback(self, callback):
        """Set callback for text output"""
        self.output_callback = callback
    
    def set_morse_callback(self, callback):
        """Set callback for morse code display updates"""
        self.morse_callback = callback
    
    def set_status_callback(self, callback):
        """Set callback for status updates"""
        self.status_callback = callback
    
    def classify_blink(self, duration):
        """
        Classify a blink as dot, dash, or invalid
        
        Args:
            duration: Blink duration in seconds
            
        Returns:
            str: 'dot', 'dash', or 'invalid'
        """
        if duration <= self.timing_config['dot_max_duration']:
            return 'dot'
        elif (self.timing_config['dash_min_duration'] <= duration <= 
              self.timing_config['dash_max_duration']):
            return 'dash'
        else:
            return 'invalid'
    
    def generate_tone(self, frequency, duration, volume=0.3):
        """
        Generate a tone for audio feedback
        
        Args:
            frequency: Tone frequency in Hz
            duration: Duration in milliseconds
            volume: Volume (0.0 to 1.0)
        """
        try:
            sample_rate = 22050
            frames = int(duration * sample_rate / 1000)
            
            # Generate sine wave
            arr = np.sin(2 * np.pi * frequency * np.linspace(0, duration / 1000, frames))
            arr = (arr * volume * 32767).astype(np.int16)
            
            # Convert to stereo
            arr = np.repeat(arr.reshape(frames, 1), 2, axis=1)
            
            # Play sound
            sound = pygame.sndarray.make_sound(arr)
            sound.play()
            
        except Exception as e:
            print(f"Audio feedback error: {e}")
    
    def play_feedback(self, feedback_type):
        """
        Play audio feedback for different events
        
        Args:
            feedback_type: 'dot', 'dash', 'letter', 'word', 'error'
        """
        feedback_config = {
            'dot': {'frequency': 800, 'duration': 100},
            'dash': {'frequency': 600, 'duration': 300},
            'letter': {'frequency': 1000, 'duration': 150},
            'word': {'frequency': 1200, 'duration': 200},
            'error': {'frequency': 300, 'duration': 400}
        }
        
        if feedback_type in feedback_config:
            config = feedback_config[feedback_type]
            self.generate_tone(config['frequency'], config['duration'])
    
    def process_blink(self, duration):
        """
        Process a detected blink and update morse code
        
        Args:
            duration: Blink duration in seconds
        """
        current_time = time.time()
        self.last_input_time = current_time
        self.stats['total_blinks'] += 1
        
        # Classify the blink
        blink_type = self.classify_blink(duration)
        
        if blink_type == 'dot':
            self.current_morse += '.'
            self.stats['dots_count'] += 1
            self.play_feedback('dot')
            self.is_receiving_morse = True
            
        elif blink_type == 'dash':
            self.current_morse += '-'
            self.stats['dashes_count'] += 1
            self.play_feedback('dash')
            self.is_receiving_morse = True
            
        else:
            # Invalid blink duration
            self.play_feedback('error')
            if self.status_callback:
                self.status_callback(f"Invalid blink duration: {duration:.2f}s")
            return
        
        # Update morse display
        if self.morse_callback:
            self.morse_callback(self.current_morse)
        
        # Update status
        if self.status_callback:
            symbol = 'DOT' if blink_type == 'dot' else 'DASH'
            self.status_callback(f"Added {symbol} - Current: {self.current_morse}")
    
    def check_completion(self):
        """Check if current morse sequence should be completed"""
        if not self.is_receiving_morse or not self.current_morse:
            return
        
        current_time = time.time()
        time_since_last = current_time - self.last_input_time
        
        # Check for letter completion
        if time_since_last >= self.timing_config['letter_gap']:
            self.complete_letter()
        
        # Check for word completion  
        elif time_since_last >= self.timing_config['word_gap']:
            self.complete_word()
        
        # Check for timeout
        elif time_since_last >= self.timing_config['timeout_duration']:
            self.timeout_sequence()
    
    def complete_letter(self):
        """Complete the current morse letter and translate it"""
        if not self.current_morse:
            return
        
        # Look up the morse code in dictionary
        if self.current_morse in self.morse_dict:
            letter = self.morse_dict[self.current_morse]
            self.decoded_text += letter
            self.stats['valid_letters'] += 1
            
            # Output the letter
            if self.output_callback:
                self.output_callback(letter)
            
            # Play feedback
            self.play_feedback('letter')
            
            # Update status
            if self.status_callback:
                self.status_callback(f"Letter decoded: {self.current_morse} → {letter}")
        
        else:
            # Invalid morse sequence
            self.stats['invalid_sequences'] += 1
            self.decoded_text += '?'
            
            if self.output_callback:
                self.output_callback('?')
            
            self.play_feedback('error')
            
            if self.status_callback:
                self.status_callback(f"Invalid morse sequence: {self.current_morse}")
        
        # Add to buffer for history
        self.morse_buffer.append({
            'morse': self.current_morse,
            'letter': self.morse_dict.get(self.current_morse, '?'),
            'timestamp': time.time()
        })
        
        # Reset current morse
        self.current_morse = ""
        self.is_receiving_morse = False
        
        # Update morse display
        if self.morse_callback:
            self.morse_callback("")
    
    def complete_word(self):
        """Complete the current word by adding a space"""
        if self.decoded_text and not self.decoded_text.endswith(' '):
            self.decoded_text += ' '
            self.stats['words_completed'] += 1
            
            if self.output_callback:
                self.output_callback(' ')
            
            self.play_feedback('word')
            
            if self.status_callback:
                self.status_callback("Word completed - space added")
    
    def timeout_sequence(self):
        """Handle timeout of incomplete morse sequence"""
        if self.current_morse:
            if self.status_callback:
                self.status_callback(f"Sequence timeout: {self.current_morse} - clearing")
            
            self.play_feedback('error')
            self.current_morse = ""
            self.is_receiving_morse = False
            
            if self.morse_callback:
                self.morse_callback("")
    
    def update(self):
        """Update the decoder state (call regularly from main loop)"""
        self.check_completion()
    
    def reset(self):
        """Reset the decoder state"""
        self.current_morse = ""
        self.is_receiving_morse = False
        self.last_input_time = 0
        self.decoded_text = ""
        
        # Reset statistics
        self.stats = {
            'total_blinks': 0,
            'dots_count': 0,
            'dashes_count': 0,
            'valid_letters': 0,
            'invalid_sequences': 0,
            'words_completed': 0
        }
        
        # Clear displays
        if self.morse_callback:
            self.morse_callback("")
        
        if self.status_callback:
            self.status_callback("Decoder reset")
    
    def get_morse_table(self):
        """
        Get formatted morse code table for reference
        
        Returns:
            str: Formatted morse code table
        """
        table = "MORSE CODE REFERENCE\n"
        table += "=" * 40 + "\n\n"
        
        # Letters
        table += "LETTERS:\n"
        letters = {k: v for k, v in self.morse_dict.items() if v.isalpha() and len(v) == 1}
        for morse, char in sorted(letters.items(), key=lambda x: x[1]):
            table += f"{char}: {morse}\n"
        
        table += "\nNUMBERS:\n"
        numbers = {k: v for k, v in self.morse_dict.items() if v.isdigit()}
        for morse, char in sorted(numbers.items(), key=lambda x: x[1]):
            table += f"{char}: {morse}\n"
        
        table += "\nPUNCTUATION:\n"
        punct = {k: v for k, v in self.morse_dict.items() 
                if not v.isalnum() and len(v) == 1}
        for morse, char in sorted(punct.items()):
            table += f"{char}: {morse}\n"
        
        return table
    
    def encode_text(self, text):
        """
        Encode text to morse code
        
        Args:
            text: Text to encode
            
        Returns:
            str: Morse code representation
        """
        morse_text = []
        
        for char in text.upper():
            if char == ' ':
                morse_text.append('  ')  # Double space for word separation
            elif char in self.char_to_morse:
                morse_text.append(self.char_to_morse[char])
            else:
                morse_text.append('?')  # Unknown character
        
        return ' '.join(morse_text)
    
    def get_statistics(self):
        """
        Get current decoding statistics
        
        Returns:
            dict: Statistics dictionary
        """
        stats = self.stats.copy()
        
        # Calculate accuracy
        total_attempts = stats['valid_letters'] + stats['invalid_sequences']
        if total_attempts > 0:
            stats['accuracy'] = (stats['valid_letters'] / total_attempts) * 100
        else:
            stats['accuracy'] = 0
        
        # Calculate typing speed (WPM approximation)
        if self.morse_buffer:
            time_span = time.time() - self.morse_buffer[0]['timestamp']
            if time_span > 0:
                chars_per_minute = (len(self.decoded_text) * 60) / time_span
                stats['cpm'] = chars_per_minute
                stats['wpm'] = chars_per_minute / 5  # Standard WPM calculation
            else:
                stats['cpm'] = 0
                stats['wpm'] = 0
        else:
            stats['cpm'] = 0
            stats['wpm'] = 0
        
        return stats
    
    def get_recent_history(self, count=10):
        """
        Get recent morse code history
        
        Args:
            count: Number of recent entries to return
            
        Returns:
            list: Recent morse code entries
        """
        return list(self.morse_buffer)[-count:]
    
    def set_timing_config(self, config):
        """
        Update timing configuration
        
        Args:
            config: Dictionary with timing parameters
        """
        self.timing_config.update(config)
        self.save_config()
    
    def get_timing_config(self):
        """Get current timing configuration"""
        return self.timing_config.copy()
    
    def validate_morse_sequence(self, morse):
        """
        Validate if a morse sequence is valid
        
        Args:
            morse: Morse code string
            
        Returns:
            tuple: (is_valid, character)
        """
        if morse in self.morse_dict:
            return True, self.morse_dict[morse]
        else:
            return False, None
    
    def get_suggested_completions(self, partial_morse):
        """
        Get suggested completions for partial morse code
        
        Args:
            partial_morse: Partial morse code string
            
        Returns:
            list: List of (completion, character) tuples
        """
        suggestions = []
        
        for morse_code, character in self.morse_dict.items():
            if morse_code.startswith(partial_morse) and morse_code != partial_morse:
                remaining = morse_code[len(partial_morse):]
                suggestions.append((remaining, character))
        
        return sorted(suggestions, key=lambda x: len(x[0]))
    
    def cleanup(self):
        """Clean up resources"""
        pygame.mixer.quit()
        print("Morse decoder cleanup complete")