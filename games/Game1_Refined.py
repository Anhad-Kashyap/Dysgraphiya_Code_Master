import cv2
import mediapipe as mp
import numpy as np
import time
import argparse
import sys
import os
import socket
import json
import threading
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.data_collector import DisgraphiaDataCollector
from utils.session_style import with_music, session_color
from utils.arcade_ui import game_frame
from utils.ui_theme import OpenCVThemeHelper, DisgraphiaTheme, get_color, put_text_themed
from typing import List, Tuple, Optional, Dict

class ESP32DataReceiver:
    """ESP32-S3 Data Receiver for real-time IMU data"""
    
    def __init__(self, host='192.168.1.100', port=8080):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.connected = False
        
        # Data storage for CSV
        self.csv_data = []
        
    def connect(self):
        """Connect to ESP32 TCP server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5)
            print(f"Connecting to ESP32 at {self.host}:{self.port}...")
            self.socket.connect((self.host, self.port))
            self.connected = True
            print("ESP32 connected successfully!")
            return True
        except socket.error as e:
            print(f"ESP32 connection failed: {e}")
            self.connected = False
            return False

    def disconnect(self):
        """Disconnect from ESP32"""
        self.running = False
        self.connected = False
        if self.socket:
            self.socket.close()
        print("Disconnected from ESP32")

    def parse_data(self, data_string):
        """Parse JSON data from ESP32"""
        try:
            data = json.loads(data_string.strip())
            return data
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return None

    def process_data(self, data):
        """Process and store received data for CSV"""
        if data is None:
            return
            
        try:
            timestamp = data.get('timestamp', 0)
            accel = data.get('accel', {})
            gyro = data.get('gyro', {})
            
            # Calculate pitch, roll, yaw (placeholder calculations)
            accel_x = accel.get('x', 0)
            accel_y = accel.get('y', 0)
            accel_z = accel.get('z', 0)
            
            # Convert to float and scale if needed
            accel_x = float(accel_x)
            accel_y = float(accel_y)
            accel_z = float(accel_z)
            gyro_x = float(gyro.get('x', 0))
            gyro_y = float(gyro.get('y', 0))
            gyro_z = float(gyro.get('z', 0))
            
            # Simple orientation calculations
            pitch = np.arctan2(-accel_x, np.sqrt(accel_y**2 + accel_z**2)) * 180/np.pi
            roll = np.arctan2(accel_y, accel_z) * 180/np.pi
            yaw = 0  # Yaw requires magnetometer or sensor fusion
            
            # Store data for CSV
            current_time = time.time()
            csv_row = f"{current_time},{timestamp},{accel_x},{accel_y},{accel_z},{gyro_x},{gyro_y},{gyro_z},{pitch},{roll},{yaw}"
            
            self.csv_data.append(csv_row)
            
        except Exception as e:
            print(f"Data processing error: {e}")

    def receive_data(self):
        """Main data receiving loop"""
        buffer = ""
        while self.running:
            try:
                data = self.socket.recv(1024).decode('utf-8')
                if not data:
                    print("No data received from ESP32, connection lost")
                    self.connected = False
                    break
                    
                buffer += data
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line and line.strip():
                        parsed_data = self.parse_data(line)
                        self.process_data(parsed_data)
                        
            except socket.timeout:
                continue
            except socket.error as e:
                print(f"ESP32 socket error: {e}")
                self.connected = False
                break
            except Exception as e:
                print(f"Unexpected ESP32 error: {e}")
                break

    def start_receiving(self):
        """Start data reception in background thread"""
        if not self.connect():
            return False
            
        self.running = True
        self.receive_thread = threading.Thread(target=self.receive_data, daemon=True)
        self.receive_thread.start()
        return True

    def save_csv_data(self, user_id):
        """Save ESP32 data to CSV file"""
        if not self.csv_data:
            print("No ESP32 data to save")
            return
            
        try:
            # Create data_collection directory if it doesn't exist
            data_dir = f"data_collection/{user_id}" 
            if not os.path.exists(data_dir):
                os.makedirs(data_dir)
            
            # Create filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{data_dir}/esp32_data_{user_id}_{timestamp}.csv"
            
            with open(filename, 'w') as f:
                # Write header
                f.write("time,timestamp,accel_x,accel_y,accel_z,gyro_x,gyro_y,gyro_z,pitch,roll,yaw\n")
                
                # Write all data rows
                for row in self.csv_data:
                    f.write(row + '\n')
            
            print(f"ESP32 data saved to: {filename}")
            print(f"Total data points saved: {len(self.csv_data)}")
            
        except Exception as e:
            print(f"Error saving ESP32 data: {e}")

class CharacterDrawingGame:
    """
    Refined Game 1: Character Drawing with comprehensive data collection
    Tracks drawing patterns, completion times, and motor control indicators
    """
    
    def __init__(self, user_id: str = None, esp32_host: str = None, esp32_port: int = 8080):
        # Configuration
        self.LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        self.LETTER_DURATION = 10  # Increased for better data collection
        
        # Theme-based styling
        self.DRAW_COLOR = get_color('drawing', 'bgr')
        self.DRAW_THICKNESS = DisgraphiaTheme.GAME_SETTINGS['drawing_thickness']
        self.CANVAS_COLOR = session_color(3, bgr=True)
        self.POINTER_COLOR = (0, 0, 255)  # Red color for pointer
        self.POINTER_RADIUS = 10
        self.POINTER_THICKNESS = 2
        
        # Drawing area bounds (smaller canvas within the full canvas)
        self.DRAWING_MARGIN = 80  # Margin from edges
        self.BOUNDING_BOX_COLOR = session_color(1, bgr=True)
        self.BOUNDING_BOX_THICKNESS = 3
        
        # Debug settings
        self.debug_mode = False  # Toggle for debug view
        
        # Detection settings
        self.FINGER_EXTENDED_CONDITION = lambda tip_y, pip_y: tip_y < pip_y
        self.SMOOTHNESS_THRESHOLD = 0.5
        self.COMPLETION_THRESHOLD = 0.3  # Minimum drawing activity required
        self.FINGER_EXTENSION_MARGIN = 0.015
        self.SMOOTHING_ALPHA_SLOW = 0.35
        self.SMOOTHING_ALPHA_FAST = 0.75
        self.FAST_MOVEMENT_THRESHOLD = 55
        self.MAX_DRAWING_JUMP_RATIO = 0.18
        self.MAX_MISSED_HAND_FRAMES = 4
        self.MAX_OUTSIDE_AREA_FRAMES = 2
        self.MAX_FINGER_UP_FRAMES = 5
        self.TARGET_FRAME_TIME = 1.0 / 24.0
        self.FEEDBACK_UPDATE_INTERVAL = 0.75
        
        # ESP32 Configuration
        self.esp32_receiver = None
        self.esp32_connected = False
        self.esp32_host = esp32_host
        self.esp32_port = esp32_port
        self.user_id = user_id  # Store user_id for saving data
        self.last_esp32_reconnect_attempt = 0.0
        self.ESP32_RECONNECT_COOLDOWN = 10.0
        
        # Initialize data collector
        self.data_collector = DisgraphiaDataCollector(user_id=user_id)
        
        # Initialize MediaPipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        )
        
        # Initialize camera
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Error: Could not open webcam.")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Get frame dimensions
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Error: Could not read from webcam.")
        
        frame = cv2.flip(frame, 1)
        self.img_h, self.img_w = frame.shape[:2]
        
        # Define drawing area bounds
        self.drawing_x1 = self.DRAWING_MARGIN
        self.drawing_y1 = self.DRAWING_MARGIN + 60  # Extra space for labels
        self.drawing_x2 = self.img_w - self.DRAWING_MARGIN
        self.drawing_y2 = self.img_h - self.DRAWING_MARGIN
        self.separator_width = 10
        self.separator = np.full(
            (self.img_h, self.separator_width, 3),
            get_color('primary_dark', 'bgr'),
            dtype=np.uint8
        )
        self.combined_display = np.empty(
            (self.img_h, (self.img_w * 2) + self.separator_width, 3),
            dtype=np.uint8
        )
        
        # Game state
        self.reset_game_state()
        
        # Initialize ESP32 if host provided
        if self.esp32_host:
            self.initialize_esp32()
        
        print("Character Drawing Game initialized with data collection")
    
    def initialize_esp32(self):
        """Initialize ESP32 connection"""
        print("Initializing ESP32-S3 connection...")
        self.esp32_receiver = ESP32DataReceiver(host=self.esp32_host, port=self.esp32_port)
        self.esp32_connected = self.esp32_receiver.start_receiving()
        if self.esp32_connected:
            print("ESP32-S3 IMU data stream activated")
        else:
            print("ESP32-S3 not available, using camera-only mode")
    
    def reset_game_state(self):
        """Reset game state for new letter"""
        self.letter_index = 0
        self.current_letter = self.LETTERS[self.letter_index]
        self.letter_img = self.make_letter_image(self.current_letter)
        self.last_change_time = time.time()
        self.letter_start_time = time.time()
        
        # Drawing state
        self.canvas = np.full((self.img_h, self.img_w, 3), self.CANVAS_COLOR, dtype=np.uint8)
        # Add "Your Drawing" label to canvas
        put_text_themed(self.canvas, "Your Drawing", (20, 50), 'small', 'gray')
        # Draw red bounding box for drawing area
        cv2.rectangle(self.canvas, (self.drawing_x1, self.drawing_y1), 
                     (self.drawing_x2, self.drawing_y2), 
                     self.BOUNDING_BOX_COLOR, self.BOUNDING_BOX_THICKNESS)
        self.prev_x, self.prev_y = None, None
        self.current_stroke = []
        self.all_strokes = []
        self.drawing_active = False
        self.last_smoothed_point = None
        self.last_raw_point = None
        self.was_finger_extended = False
        self.missed_hand_frames = 0
        self.outside_area_frames = 0
        self.finger_up_frames = 0
        self.feedback_cache = ("Start drawing the letter", 'warning')
        self.last_feedback_update = 0.0
        
        # Performance tracking
        self.stroke_count = 0
        self.total_drawing_time = 0.0
        self.drawing_start_time = None
    
    def make_letter_image(self, letter: str) -> np.ndarray:
        """Create centered letter image with theme styling and clear background"""
        # Use a slightly different background color to distinguish from canvas
        letter_bg_color = session_color(2, bgr=True)
        img = np.full((self.img_h, self.img_w, 3), letter_bg_color, dtype=np.uint8)
        
        # Add a border to clearly separate the reference area
        border_color = session_color(1, bgr=True)
        cv2.rectangle(img, (5, 5), (self.img_w-6, self.img_h-6), border_color, 2)
        
        # Get font info from theme
        font_info = DisgraphiaTheme.FONTS['cv2_letter']
        (text_w, text_h), baseline = cv2.getTextSize(
            letter, DisgraphiaTheme.FONTS['cv2_font'], 
            font_info['scale'], font_info['thickness']
        )
        text_x = (self.img_w - text_w) // 2
        # Move the character down by adding offset to center position
        text_y = (self.img_h + text_h) // 2 + 80  # Move character down by 80 pixels
        
        # Add "Reference" label at the top
        put_text_themed(img, "Reference", (20, 50), 'small', 'white')
        
        put_text_themed(img, letter, (text_x, text_y), 'letter', 'white')
        return img
    
    def draw_esp32_status(self, frame):
        """Draw ESP32 connection status indicator in top right corner"""
        status_x = self.img_w - 50
        status_y = 30
        
        if self.esp32_connected and self.esp32_receiver and self.esp32_receiver.connected:
            # Green circle for connected
            cv2.circle(frame, (status_x, status_y), 10, (0, 255, 0), -1)
            status_text = "ESP32 Connected"
            text_color = (0, 255, 0)
        else:
            # Red circle for disconnected
            cv2.circle(frame, (status_x, status_y), 10, (0, 0, 255), -1)
            status_text = "ESP32 Disconnected"
            text_color = (0, 0, 255)
            
            # Try to reconnect if previously connected but now disconnected
            now = time.time()
            can_retry = now - self.last_esp32_reconnect_attempt >= self.ESP32_RECONNECT_COOLDOWN
            if self.esp32_receiver and not self.esp32_receiver.connected and self.esp32_host and can_retry:
                print("Attempting to reconnect to ESP32...")
                self.last_esp32_reconnect_attempt = now
                self.esp32_connected = self.esp32_receiver.start_receiving()
                if self.esp32_connected:
                    print("ESP32 reconnected successfully")
        
        # Add status text
        cv2.putText(frame, status_text, (status_x - 120, status_y + 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, text_color, 1)
    
    def smooth_finger_position(self, raw_x: int, raw_y: int) -> Tuple[int, int]:
        """Smooth fingertip tracking while still following quick intentional motion."""
        raw_point = np.array([raw_x, raw_y], dtype=np.float32)
        
        if self.last_smoothed_point is None:
            self.last_smoothed_point = raw_point
            self.last_raw_point = raw_point
            return raw_x, raw_y
        
        raw_delta = float(np.linalg.norm(raw_point - self.last_raw_point))
        alpha = self.SMOOTHING_ALPHA_FAST if raw_delta > self.FAST_MOVEMENT_THRESHOLD else self.SMOOTHING_ALPHA_SLOW
        
        smoothed = (alpha * raw_point) + ((1.0 - alpha) * self.last_smoothed_point)
        
        if self.drawing_active and self.prev_x is not None and self.prev_y is not None:
            previous_draw_point = np.array([self.prev_x, self.prev_y], dtype=np.float32)
            jump = float(np.linalg.norm(smoothed - previous_draw_point))
            max_jump = self.MAX_DRAWING_JUMP_RATIO * float(np.hypot(self.img_w, self.img_h))
            if jump > max_jump:
                direction = (smoothed - previous_draw_point) / max(jump, 1.0)
                smoothed = previous_draw_point + direction * max_jump
        
        self.last_raw_point = raw_point
        self.last_smoothed_point = smoothed
        return int(smoothed[0]), int(smoothed[1])
    
    def is_index_finger_extended(self, hand_landmarks) -> bool:
        """Use hysteresis so drawing does not flicker when the finger is near the threshold."""
        lm_tip = hand_landmarks.landmark[8]
        lm_pip = hand_landmarks.landmark[6]
        lm_wrist = hand_landmarks.landmark[0]
        
        vertical_extension = lm_pip.y - lm_tip.y
        tip_distance = np.hypot(lm_tip.x - lm_wrist.x, lm_tip.y - lm_wrist.y)
        pip_distance = np.hypot(lm_pip.x - lm_wrist.x, lm_pip.y - lm_wrist.y)
        length_extension = tip_distance > pip_distance * 1.12
        
        if self.was_finger_extended:
            is_extended = vertical_extension > -self.FINGER_EXTENSION_MARGIN or length_extension
        else:
            is_extended = vertical_extension > self.FINGER_EXTENSION_MARGIN or length_extension
        
        self.was_finger_extended = is_extended
        return is_extended
    
    def process_hand_landmarks(self, results) -> Optional[Tuple[int, int, bool, Dict[str, int]]]:
        """Process hand landmarks and return finger position and drawing state"""
        if not results.multi_hand_landmarks:
            return None
        
        hand_landmarks = results.multi_hand_landmarks[0]
        lm_tip = hand_landmarks.landmark[8]  # Index finger tip
        lm_pip = hand_landmarks.landmark[6]  # Index finger PIP joint
        
        raw_x = int(lm_tip.x * self.img_w)
        raw_y = int(lm_tip.y * self.img_h)
        tip_x, tip_y = self.smooth_finger_position(raw_x, raw_y)
        
        is_drawing = self.is_index_finger_extended(hand_landmarks)
        
        return tip_x, tip_y, is_drawing, {"raw_x": raw_x, "raw_y": raw_y}
    
    def is_within_drawing_area(self, x: int, y: int) -> bool:
        """Check if point is within the defined drawing area"""
        return (self.drawing_x1 <= x <= self.drawing_x2 and 
                self.drawing_y1 <= y <= self.drawing_y2)
    
    def end_current_stroke(self):
        """Finish and log the active stroke, if one exists."""
        if not self.drawing_active:
            self.prev_x, self.prev_y = None, None
            return
        
        self.drawing_active = False
        stroke_duration = time.time() - self.drawing_start_time
        self.total_drawing_time += stroke_duration
        
        stroke_metrics = self.analyze_stroke(self.current_stroke, stroke_duration)
        self.data_collector.log_game1_event("stroke_end", {
            "letter": self.current_letter,
            "stroke_number": self.stroke_count,
            "duration": stroke_duration,
            "points": len(self.current_stroke),
            "metrics": stroke_metrics
        })
        
        self.all_strokes.append(self.current_stroke.copy())
        self.current_stroke = []
        self.prev_x, self.prev_y = None, None
    
    def handle_missing_hand(self):
        """Avoid breaking a stroke because of one or two dropped hand-tracking frames."""
        self.missed_hand_frames += 1
        if self.missed_hand_frames > self.MAX_MISSED_HAND_FRAMES:
            self.end_current_stroke()
            self.last_smoothed_point = None
            self.last_raw_point = None
            self.was_finger_extended = False
    
    def update_drawing(self, tip_x: int, tip_y: int, is_drawing: bool):
        """Update drawing state and collect stroke data"""
        self.missed_hand_frames = 0
        
        # Only draw if within the defined drawing area
        if not self.is_within_drawing_area(tip_x, tip_y):
            self.outside_area_frames += 1
            if self.outside_area_frames > self.MAX_OUTSIDE_AREA_FRAMES:
                self.end_current_stroke()
            return
        self.outside_area_frames = 0
        
        if is_drawing:
            self.finger_up_frames = 0
            if not self.drawing_active:
                # Start new stroke
                self.drawing_active = True
                self.drawing_start_time = time.time()
                self.current_stroke = [(tip_x, tip_y)]
                self.stroke_count += 1
                
                # Log stroke start
                self.data_collector.log_game1_event("stroke_start", {
                    "letter": self.current_letter,
                    "stroke_number": self.stroke_count,
                    "position": (tip_x, tip_y),
                    "time_in_letter": time.time() - self.letter_start_time
                })
            
            # Continue stroke
            if self.prev_x is not None and self.prev_y is not None:
                cv2.line(self.canvas, (self.prev_x, self.prev_y), (tip_x, tip_y), 
                        self.DRAW_COLOR, self.DRAW_THICKNESS)
            
            self.current_stroke.append((tip_x, tip_y))
            self.prev_x, self.prev_y = tip_x, tip_y
        
        else:
            if self.drawing_active:
                self.finger_up_frames += 1
                if self.finger_up_frames <= self.MAX_FINGER_UP_FRAMES:
                    if self.prev_x is not None and self.prev_y is not None:
                        cv2.line(self.canvas, (self.prev_x, self.prev_y), (tip_x, tip_y),
                                self.DRAW_COLOR, self.DRAW_THICKNESS)
                    self.current_stroke.append((tip_x, tip_y))
                    self.prev_x, self.prev_y = tip_x, tip_y
                    return
            self.finger_up_frames = 0
            self.end_current_stroke()
    
    def analyze_stroke(self, stroke: List[Tuple[int, int]], duration: float) -> dict:
        """Analyze individual stroke for motor control indicators"""
        if len(stroke) < 2:
            return {}
        
        points = np.array(stroke)
        
        # Calculate stroke metrics
        metrics = {}
        
        # Length and speed
        distances = np.sqrt(np.sum(np.diff(points, axis=0)**2, axis=1))
        total_length = np.sum(distances)
        metrics["length"] = float(total_length)
        metrics["speed"] = float(total_length / duration) if duration > 0 else 0.0
        
        # Smoothness (using jerk - third derivative)
        if len(points) >= 4:
            velocities = np.diff(points, axis=0)
            accelerations = np.diff(velocities, axis=0)
            jerks = np.diff(accelerations, axis=0)
            jerk_magnitude = np.sqrt(np.sum(jerks**2, axis=1))
            metrics["smoothness"] = float(1.0 / (np.mean(jerk_magnitude) + 1e-6))
        else:
            metrics["smoothness"] = 0.0
        
        # Direction changes (indicating tremor or control issues)
        if len(points) >= 3:
            direction_changes = 0
            for i in range(1, len(points) - 1):
                v1 = points[i] - points[i-1]
                v2 = points[i+1] - points[i]
                if np.dot(v1, v2) < 0:  # Significant direction change
                    direction_changes += 1
            metrics["direction_changes"] = direction_changes
        
        return metrics
    
    def advance_letter(self):
        """Advance to next letter and log completion data"""
        completion_time = time.time() - self.letter_start_time
        
        # Analyze overall drawing performance for this letter
        drawing_metrics = self.data_collector.analyze_drawing_patterns(self.all_strokes)
        
        # Calculate completion percentage based on drawing activity
        total_pixels_drawn = sum(len(stroke) for stroke in self.all_strokes)
        completion_percentage = min(1.0, total_pixels_drawn / (self.img_w * self.img_h * self.COMPLETION_THRESHOLD))
        
        # Log letter completion
        self.data_collector.log_game1_event("letter_completed", {
            "letter": self.current_letter,
            "completion_time": completion_time,
            "stroke_count": self.stroke_count,
            "total_drawing_time": self.total_drawing_time,
            "completion_percentage": completion_percentage,
            "drawing_metrics": drawing_metrics
        })
        
        # Advance to next letter
        self.letter_index = (self.letter_index + 1) % len(self.LETTERS)
        self.current_letter = self.LETTERS[self.letter_index]
        self.letter_img = self.make_letter_image(self.current_letter)
        
        # Reset state
        self.canvas[:] = self.CANVAS_COLOR
        put_text_themed(self.canvas, "Your Drawing", (20, 50), 'small', 'gray')
        # Redraw red bounding box for drawing area
        cv2.rectangle(self.canvas, (self.drawing_x1, self.drawing_y1), 
                     (self.drawing_x2, self.drawing_y2), 
                     self.BOUNDING_BOX_COLOR, self.BOUNDING_BOX_THICKNESS)
        self.prev_x, self.prev_y = None, None
        self.current_stroke = []
        self.all_strokes = []
        self.drawing_active = False
        self.stroke_count = 0
        self.total_drawing_time = 0.0
        self.drawing_start_time = None
        self.last_smoothed_point = None
        self.last_raw_point = None
        self.was_finger_extended = False
        self.missed_hand_frames = 0
        self.outside_area_frames = 0
        self.finger_up_frames = 0
        self.feedback_cache = ("Start drawing the letter", 'warning')
        self.last_feedback_update = 0.0
        self.last_change_time = time.time()
        self.letter_start_time = time.time()
    
    def get_performance_feedback(self) -> Tuple[str, str]:
        """Generate real-time performance feedback"""
        now = time.time()
        if now - self.last_feedback_update < self.FEEDBACK_UPDATE_INTERVAL:
            return self.feedback_cache
        
        self.last_feedback_update = now
        if not self.all_strokes:
            self.feedback_cache = ("Start drawing the letter", 'warning')
            return self.feedback_cache
        
        # Analyze current performance
        drawing_metrics = self.data_collector.analyze_drawing_patterns(self.all_strokes)
        
        if drawing_metrics.get("avg_smoothness", 0) > self.SMOOTHNESS_THRESHOLD:
            self.feedback_cache = ("Good smooth strokes!", 'success')
        else:
            self.feedback_cache = ("Try smoother strokes", 'warning')
        return self.feedback_cache
    
    @with_music(1)
    def run(self):
        """Main game loop"""
        print("Starting Character Drawing Game. Press ESC to quit, 'c' to clear canvas, 'd' to toggle debug mode.")
        
        try:
            cv2.namedWindow("Character Drawing Game - Letter | Your Drawing", cv2.WINDOW_NORMAL)
            
            while True:
                frame_started_at = time.time()
                now = time.time()
                
                # Check if time to advance letter
                if now - self.last_change_time >= self.LETTER_DURATION:
                    self.advance_letter()
                
                # Calculate remaining time
                time_left = int(np.ceil(self.LETTER_DURATION - (now - self.last_change_time)))
                time_left = max(0, time_left)
                
                # Read frame
                ret, frame = self.cap.read()
                if not ret:
                    break
                
                frame = cv2.flip(frame, 1)
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame_rgb.flags.writeable = False
                results = self.hands.process(frame_rgb)
                
                # Draw MediaPipe landmarks on frame for debug mode
                if self.debug_mode:
                    self.draw_esp32_status(frame)
                    if results.multi_hand_landmarks:
                        for hand_landmarks in results.multi_hand_landmarks:
                            self.mp_drawing.draw_landmarks(
                                frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                                self.mp_drawing_styles.get_default_hand_landmarks_style(),
                                self.mp_drawing_styles.get_default_hand_connections_style()
                            )
                
                # Process hand landmarks
                hand_data = self.process_hand_landmarks(results)
                current_pointer_pos = None
                raw_pointer_pos = None
                if hand_data:
                    tip_x, tip_y, is_drawing, debug_info = hand_data
                    self.update_drawing(tip_x, tip_y, is_drawing)
                    current_pointer_pos = (tip_x, tip_y)
                    raw_pointer_pos = (debug_info["raw_x"], debug_info["raw_y"])
                else:
                    # No hand detected - tolerate brief tracking drops before ending a stroke
                    self.handle_missing_hand()
                
                if self.debug_mode:
                    # Debug mode: Show camera feed with landmarks
                    debug_frame = frame.copy()
                    
                    # Add debug info text
                    put_text_themed(debug_frame, "DEBUG MODE - Camera Feed", (20, 50), 'normal', 'error')
                    put_text_themed(debug_frame, f"Letter: {self.current_letter}", (20, 90), 'normal', 'primary_dark')
                    put_text_themed(debug_frame, f"Time left: {time_left}s", (20, 130), 'normal', 'primary_dark')
                    
                    if current_pointer_pos:
                        pointer_x, pointer_y = current_pointer_pos
                        # Show pointer position and drawing state
                        cv2.circle(debug_frame, (pointer_x, pointer_y), 
                                 self.POINTER_RADIUS, self.POINTER_COLOR, self.POINTER_THICKNESS)
                        if raw_pointer_pos:
                            cv2.circle(debug_frame, raw_pointer_pos, 4, get_color('warning', 'bgr'), -1)
                        
                        # Show if within drawing area
                        within_area = self.is_within_drawing_area(pointer_x, pointer_y)
                        status_text = f"In drawing area: {within_area}"
                        put_text_themed(debug_frame, status_text, (20, 170), 'small', 'success' if within_area else 'warning')
                        
                        # Show drawing state
                        drawing_text = f"Drawing: {hand_data[2] if hand_data else False}"
                        put_text_themed(debug_frame, drawing_text, (20, 210), 'small', 'success' if hand_data and hand_data[2] else 'gray')
                    
                    # Draw drawing area bounds on debug frame
                    cv2.rectangle(debug_frame, (self.drawing_x1, self.drawing_y1), 
                                 (self.drawing_x2, self.drawing_y2), 
                                 self.BOUNDING_BOX_COLOR, self.BOUNDING_BOX_THICKNESS)
                    
                    cv2.imshow("Character Drawing Game - DEBUG MODE", game_frame(debug_frame, 1, "Character Drawing / Camera", "Tracking view", f"D  Drawing view  |  C  Clear  |  {self.music.label}  |  ESC  Save and return"))
                else:
                    # Normal mode: Show game interface
                    # Create combined display with clear separation
                    # Add a separator line between letter and canvas
                    combined = self.combined_display
                    combined[:, :self.img_w] = self.letter_img
                    combined[:, self.img_w:self.img_w + self.separator_width] = self.separator
                    combined[:, self.img_w + self.separator_width:] = self.canvas
                    
                    # Draw pointer on the canvas area if hand is detected
                    if current_pointer_pos:
                        pointer_x, pointer_y = current_pointer_pos
                        # Adjust pointer position for the combined display (canvas is on the right side)
                        canvas_offset_x = self.img_w + self.separator_width
                        cv2.circle(combined, (canvas_offset_x + pointer_x, pointer_y), 
                                 self.POINTER_RADIUS, self.POINTER_COLOR, self.POINTER_THICKNESS)
                    
                    # Keep status text in the drawing panel header so it never covers the reference letter.
                    status_x = self.img_w + self.separator_width + 20
                    timer_text = f"Time: {time_left}s"
                    put_text_themed(combined, timer_text, (status_x, 84), 'small', 'error')
                    
                    progress_text = f"Letter {self.letter_index + 1}/{len(self.LETTERS)}: {self.current_letter}"
                    put_text_themed(combined, progress_text, (status_x + 170, 84), 'small', 'gray')
                    
                    feedback_text, feedback_type = self.get_performance_feedback()
                    put_text_themed(combined, feedback_text, (status_x, 118), 'small', feedback_type)
                    
                    cv2.imshow("Character Drawing Game - Letter | Your Drawing", game_frame(combined, 1, "Character Drawing", "Look at the reference, then draw with your index finger.", f"C  Clear canvas  |  D  Camera view  |  {self.music.label}  |  ESC  Save and return", f"LETTER {self.letter_index + 1:02} / {len(self.LETTERS)}    -    {time_left}s remaining"))
                
                # Handle key presses
                elapsed = time.time() - frame_started_at
                wait_ms = max(1, int((self.TARGET_FRAME_TIME - elapsed) * 1000))
                key = cv2.waitKey(wait_ms) & 0xFF
                if key == ord('m'):
                    self.music.toggle()
                if key == 27:  # ESC key
                    break
                elif key == ord('c'):  # Clear canvas
                    self.canvas[:] = self.CANVAS_COLOR
                    put_text_themed(self.canvas, "Your Drawing", (20, 50), 'small', 'gray')
                    # Redraw red bounding box for drawing area
                    cv2.rectangle(self.canvas, (self.drawing_x1, self.drawing_y1), 
                                 (self.drawing_x2, self.drawing_y2), 
                                 self.BOUNDING_BOX_COLOR, self.BOUNDING_BOX_THICKNESS)
                    self.all_strokes = []
                    self.current_stroke = []
                    self.stroke_count = 0
                    self.total_drawing_time = 0.0
                    self.data_collector.log_game1_event("canvas_cleared", {
                        "letter": self.current_letter,
                        "time_in_letter": time.time() - self.letter_start_time
                    })
                elif key == ord('d'):  # Toggle debug mode
                    self.debug_mode = not self.debug_mode
                    cv2.destroyAllWindows()  # Close current windows
                    window_name = "Character Drawing Game - DEBUG MODE" if self.debug_mode else "Character Drawing Game - Letter | Your Drawing"
                    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
                    print(f"Debug mode {'enabled' if self.debug_mode else 'disabled'}")
        
        except KeyboardInterrupt:
            print("\nGame interrupted by user")
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources and save data"""
        print("Saving session data...")
        self.data_collector.save_session_data()
        
        # Save ESP32 data to CSV
        if self.esp32_receiver and self.user_id:
            print("Saving ESP32 data to CSV...")
            self.esp32_receiver.save_csv_data(self.user_id)
        elif self.esp32_receiver:
            print("No user_id available, saving ESP32 data with default name...")
            self.esp32_receiver.save_csv_data("unknown_user")
        
        if self.esp32_receiver:
            self.esp32_receiver.disconnect()
        
        self.cap.release()
        cv2.destroyAllWindows()
        print("Character Drawing Game session completed!")

def main():
    parser = argparse.ArgumentParser(description="Character Drawing Game for Disgraphia Detection")
    parser.add_argument("--user_id", type=str, help="User ID for data collection")
    parser.add_argument("--esp32_host", type=str, help="ESP32 IP address")
    parser.add_argument("--esp32_port", type=int, default=8080, help="ESP32 port")
    args = parser.parse_args()
    
    try:
        game = CharacterDrawingGame(user_id=args.user_id, 
                                  esp32_host=args.esp32_host,
                                  esp32_port=args.esp32_port)
        game.run()
    except Exception as e:
        print(f"Error running game: {e}")

if __name__ == "__main__":
    main()

