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
from utils.arcade_ui import game_frame
from utils.session_style import with_music, session_color
from utils.ui_theme import OpenCVThemeHelper, DisgraphiaTheme, get_color, put_text_themed
from typing import List, Tuple, Dict, Any, Optional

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

class PostureAlphabetGame:
    """
    Refined Game 3: Posture-based Alphabet Game with comprehensive data collection
    Tracks postural responses to alphabetic stimuli and motor coordination
    """
    
    def __init__(self, user_id: str = None, esp32_host: str = None, esp32_port: int = 8080):
        # Configuration
        self.LETTER_SEQUENCE = [
            ("T", "jump"), ("A", "stand"), ("G", "crouch"),
            ("L", "jump"), ("C", "stand"), ("Y", "crouch"),
            ("H", "jump"), ("O", "stand"), ("U", "crouch"),
            ("B", "jump"), ("E", "stand"), ("I", "crouch"),
            ("N", "jump"), ("R", "stand"), ("S", "crouch"),
            ("D", "jump"), ("M", "stand"), ("P", "crouch")
        ]
        
        self.LETTER_DURATION = 8  # seconds per letter
        self.RESPONSE_WINDOW = 2.0  # Time window to register correct response
        
        # Theme-based settings - colors and fonts now come from theme system
        
        # Posture detection thresholds (fractions of image height)
        self.JUMP_THRESHOLD = 0.40    # Hip above this = jump
        self.CROUCH_THRESHOLD = 0.60  # Hip below this = crouch
        self.STABILITY_THRESHOLD = 0.02  # Movement threshold for stability
        
        # Performance tracking
        self.REACTION_TIME_EXCELLENT = 1.0  # seconds
        self.REACTION_TIME_GOOD = 2.0       # seconds
        
        # ESP32 Configuration
        self.esp32_receiver = None
        self.esp32_connected = False
        self.esp32_host = esp32_host
        self.esp32_port = esp32_port
        self.user_id = user_id  # Store user_id for saving data
        
        # Initialize data collector
        self.data_collector = DisgraphiaDataCollector(user_id=user_id)
        
        # Initialize MediaPipe Pose
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Initialize camera
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Error: Could not open webcam.")
        
        # Get frame dimensions and increase window size
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Error: Could not read from webcam.")
        
        frame = cv2.flip(frame, 1)
        # Increase window dimensions for better visibility
        original_h, original_w = frame.shape[:2]
        self.img_h, self.img_w = int(original_h * 1.3), int(original_w * 1.3)
        
        # Game state initialization
        self.reset_game_state()
        
        # Performance tracking
        self.session_stats = {
            "correct_responses": 0,
            "total_responses": 0,
            "reaction_times": [],
            "posture_stability_scores": [],
            "letters_completed": 0
        }
        
        # Initialize ESP32 if host provided
        if self.esp32_host:
            self.initialize_esp32()
        
        print("Posture Alphabet Game initialized with data collection")
    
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
        """Reset game state for new session or letter"""
        self.current_index = 0
        self.current_letter, self.target_posture = self.LETTER_SEQUENCE[self.current_index]
        self.letter_img = self.make_letter_image(self.current_letter)
        self.last_change_time = time.time()
        self.letter_start_time = time.time()
        
        # Response tracking
        self.correct_response_given = False
        self.response_start_time = None
        self.current_posture_history = []  # For stability analysis
        self.posture_change_times = []
        
        # Feedback state
        self.feedback_canvas = np.ones((self.img_h, self.img_w, 3), dtype=np.uint8) * 255
        self.last_feedback_update = time.time()
    
    def make_letter_image(self, letter: str) -> np.ndarray:
        """Create centered letter image with posture instruction using theme styling"""
        img = np.full((self.img_h, self.img_w, 3), get_color('canvas', 'bgr'), dtype=np.uint8)
        
        # Draw main letter with theme styling
        font_info = DisgraphiaTheme.FONTS['cv2_letter']
        (text_w, text_h), baseline = cv2.getTextSize(
            letter, DisgraphiaTheme.FONTS['cv2_font'], 
            font_info['scale'], font_info['thickness']
        )
        text_x = (self.img_w - text_w) // 2
        text_y = (self.img_h + text_h) // 2 - 80  # Move letter down more for larger window
        
        put_text_themed(img, letter, (text_x, text_y), 'letter', 'primary_dark')
        
        # Add posture instruction with theme styling
        posture_text = f"Do: {self.target_posture.upper()}"
        inst_font_info = DisgraphiaTheme.FONTS['cv2_instruction']
        (inst_w, inst_h), _ = cv2.getTextSize(
            posture_text, DisgraphiaTheme.FONTS['cv2_font'], 
            inst_font_info['scale'], inst_font_info['thickness']
        )
        inst_x = (self.img_w - inst_w) // 2
        inst_y = text_y + text_h + 80  # Increase spacing for larger window
        
        put_text_themed(img, posture_text, (inst_x, inst_y), 'instruction', 'primary_blue')
        
        return img
    
    def process_pose_landmarks(self, results) -> Optional[Dict[str, Any]]:
        """Process pose landmarks and extract relevant data"""
        if not results.pose_landmarks:
            return None
        
        # Get hip landmarks for posture classification
        left_hip = results.pose_landmarks.landmark[self.mp_pose.PoseLandmark.LEFT_HIP]
        right_hip = results.pose_landmarks.landmark[self.mp_pose.PoseLandmark.RIGHT_HIP]
        
        # Calculate mid-hip position
        mid_hip_y = (left_hip.y + right_hip.y) / 2.0
        mid_hip_x = (left_hip.x + right_hip.x) / 2.0
        
        # Convert to pixel coordinates
        mid_hip_y_px = int(mid_hip_y * self.img_h)
        mid_hip_x_px = int(mid_hip_x * self.img_w)
        
        # Classify posture
        posture = self.classify_posture(mid_hip_y)
        
        # Calculate posture stability (based on recent hip positions)
        stability_score = self.calculate_posture_stability(mid_hip_y)
        
        return {
            "mid_hip_y": mid_hip_y,
            "mid_hip_y_px": mid_hip_y_px,
            "mid_hip_x_px": mid_hip_x_px,
            "posture": posture,
            "stability_score": stability_score,
            "landmarks": results.pose_landmarks
        }
    
    def classify_posture(self, mid_hip_y: float) -> str:
        """Classify posture based on hip position"""
        if mid_hip_y < self.JUMP_THRESHOLD:
            return "jump"
        elif mid_hip_y > self.CROUCH_THRESHOLD:
            return "crouch"
        else:
            return "stand"
    
    def calculate_posture_stability(self, current_hip_y: float) -> float:
        """Calculate posture stability based on recent hip positions"""
        self.current_posture_history.append(current_hip_y)
        
        # Keep only recent history (last 30 frames ≈ 1 second at 30fps)
        if len(self.current_posture_history) > 30:
            self.current_posture_history = self.current_posture_history[-30:]
        
        if len(self.current_posture_history) < 5:
            return 0.0
        
        # Calculate stability as inverse of variance
        variance = np.var(self.current_posture_history)
        stability = 1.0 / (1.0 + variance * 100)  # Scale factor for better range
        
        return stability
    
    def update_response_tracking(self, detected_posture: str, current_time: float):
        """Update response tracking and performance metrics"""
        time_in_letter = current_time - self.letter_start_time
        
        # Check if correct response
        is_correct = detected_posture == self.target_posture
        
        if is_correct and not self.correct_response_given:
            # First correct response for this letter
            self.correct_response_given = True
            reaction_time = time_in_letter
            
            # Categorize reaction time
            if reaction_time <= self.REACTION_TIME_EXCELLENT:
                performance_level = "excellent"
            elif reaction_time <= self.REACTION_TIME_GOOD:
                performance_level = "good"
            else:
                performance_level = "slow"
            
            # Update session stats
            self.session_stats["correct_responses"] += 1
            self.session_stats["reaction_times"].append(reaction_time)
            
            # Log the response
            self.data_collector.log_game3_event("correct_response", {
                "letter": self.current_letter,
                "target_posture": self.target_posture,
                "reaction_time": reaction_time,
                "performance_level": performance_level,
                "time_in_letter": time_in_letter
            })
        
        # Log posture detection periodically
        if int(current_time * 10) % 5 == 0:  # Every 0.5 seconds
            self.data_collector.log_game3_event("posture_detected", {
                "letter": self.current_letter,
                "target_posture": self.target_posture,
                "detected_posture": detected_posture,
                "correct": is_correct,
                "time_in_letter": time_in_letter
            })
    
    def generate_feedback(self, pose_data: Optional[Dict], current_time: float) -> Tuple[str, str]:
        """Generate real-time performance feedback"""
        if not pose_data:
            return "Move into view of camera", 'error'
        
        detected_posture = pose_data["posture"]
        stability_score = pose_data["stability_score"]
        time_in_letter = current_time - self.letter_start_time
        
        # Primary feedback based on correctness
        if detected_posture == self.target_posture:
            if self.correct_response_given:
                if stability_score > 0.7:
                    return "Perfect! Hold steady", 'success'
                else:
                    return "Good! Try to be more stable", 'warning'
            else:
                reaction_time = time_in_letter
                if reaction_time <= self.REACTION_TIME_EXCELLENT:
                    return "Excellent reaction!", 'success'
                elif reaction_time <= self.REACTION_TIME_GOOD:
                    return "Good job!", 'success'
                else:
                    return "Correct, but try faster!", 'warning'
        else:
            # Incorrect posture
            time_left = self.LETTER_DURATION - time_in_letter
            if time_left > self.RESPONSE_WINDOW:
                return f"Try: {self.target_posture}", 'warning'
            else:
                return f"Time almost up! {self.target_posture}!", 'error'
    
    def advance_letter(self):
        """Advance to next letter and log completion data"""
        completion_time = time.time() - self.letter_start_time
        
        # Calculate performance metrics for this letter
        stability_scores = [h for h in self.current_posture_history if h is not None]
        avg_stability = np.mean(stability_scores) if stability_scores else 0.0
        
        # Log letter completion
        self.data_collector.log_game3_event("letter_completed", {
            "letter": self.current_letter,
            "target_posture": self.target_posture,
            "completion_time": completion_time,
            "correct_response_given": self.correct_response_given,
            "average_stability": avg_stability,
            "posture_changes": len(self.posture_change_times)
        })
        
        # Update session stats
        self.session_stats["total_responses"] += 1
        self.session_stats["letters_completed"] += 1
        if avg_stability > 0:
            self.session_stats["posture_stability_scores"].append(avg_stability)
        
        # Advance to next letter
        self.current_index = (self.current_index + 1) % len(self.LETTER_SEQUENCE)
        self.current_letter, self.target_posture = self.LETTER_SEQUENCE[self.current_index]
        self.letter_img = self.make_letter_image(self.current_letter)
        
        # Reset state
        self.last_change_time = time.time()
        self.letter_start_time = time.time()
        self.correct_response_given = False
        self.current_posture_history = []
        self.posture_change_times = []
        self.feedback_canvas[:] = 255
    
    def create_feedback_display(self, feedback_text: str, feedback_color: str) -> np.ndarray:
        """Create feedback display canvas with theme styling"""
        canvas = np.full((self.img_h, self.img_w, 3), get_color('canvas', 'bgr'), dtype=np.uint8)
        
        # Main feedback text with theme styling
        font_info = DisgraphiaTheme.FONTS['cv2_feedback']
        (text_w, text_h), _ = cv2.getTextSize(
            feedback_text, DisgraphiaTheme.FONTS['cv2_font'], 
            font_info['scale'], font_info['thickness']
        )
        text_x = (self.img_w - text_w) // 2
        text_y = (self.img_h + text_h) // 2
        
        put_text_themed(canvas, feedback_text, (text_x, text_y), 'feedback', feedback_color)
        
        # Performance statistics with theme styling - adjusted position for larger window
        if self.session_stats["letters_completed"] > 0:
            accuracy = (self.session_stats["correct_responses"] / 
                       self.session_stats["letters_completed"] * 100)
            stats_text = f"Accuracy: {accuracy:.1f}%"
            
            if self.session_stats["reaction_times"]:
                avg_reaction = np.mean(self.session_stats["reaction_times"])
                stats_text += f" | Avg Time: {avg_reaction:.1f}s"
            
            put_text_themed(canvas, stats_text, (60, self.img_h - 80), 'instruction', 'gray')
        
        return canvas
    
    @with_music(3)
    def run(self):
        """Main game loop"""
        print("Starting Posture Alphabet Game. Press ESC to quit.")
        print("Follow the posture instructions for each letter!")
        
        try:
            while True:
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
                # Resize frame to match our increased window dimensions
                frame = cv2.resize(frame, (self.img_w, self.img_h))
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.pose.process(frame_rgb)
                
                # Process pose data
                pose_data = self.process_pose_landmarks(results)
                
                # Draw pose landmarks if detected
                if pose_data and pose_data["landmarks"]:
                    self.mp_draw.draw_landmarks(
                        frame, pose_data["landmarks"], self.mp_pose.POSE_CONNECTIONS
                    )
                    
                    # Draw hip position indicator with theme color
                    cv2.circle(frame, (pose_data["mid_hip_x_px"], pose_data["mid_hip_y_px"]), 
                              DisgraphiaTheme.GAME_SETTINGS['pose_circle_radius'], 
                              get_color('primary_blue', 'bgr'), cv2.FILLED)
                
                # Update response tracking
                if pose_data:
                    self.update_response_tracking(pose_data["posture"], now)
                
                # Generate feedback
                feedback_text, feedback_color = self.generate_feedback(pose_data, now)
                feedback_canvas = self.create_feedback_display(feedback_text, feedback_color)
                
                # Create combined display
                # Top row: letter image and camera feed
                # Bottom row: feedback and instructions
                
                # Calculate panel sizes for better proportions with larger window
                panel_w = self.img_w // 2
                panel_h = self.img_h // 2
                
                # Resize frames for better layout
                letter_resized = cv2.resize(self.letter_img, (panel_w, panel_h))
                frame_resized = cv2.resize(frame, (panel_w, panel_h))
                feedback_resized = cv2.resize(feedback_canvas, (panel_w, panel_h))
                
                # Create instruction panel with theme styling
                instruction_panel = np.full((panel_h, panel_w, 3), 
                                           get_color('canvas', 'bgr'), dtype=np.uint8)
                
                # Add timer with theme styling - adjusted positions for larger panels
                timer_text = f"Time: {time_left}s"
                put_text_themed(instruction_panel, timer_text, (30, 60), 'timer', 'error')
                
                # Add progress with theme styling
                progress_text = f"Letter {self.current_index + 1}/{len(self.LETTER_SEQUENCE)}"
                put_text_themed(instruction_panel, progress_text, (30, 110), 'instruction', 'black')
                
                # Add current posture if detected with theme styling
                if pose_data:
                    posture_text = f"Current: {pose_data['posture']}"
                    color_name = 'success' if pose_data['posture'] == self.target_posture else 'error'
                    put_text_themed(instruction_panel, posture_text, (30, 160), 'instruction', color_name)
                
                # Combine all panels
                top_row = np.hstack((letter_resized, frame_resized))
                bottom_row = np.hstack((feedback_resized, instruction_panel))
                combined = np.vstack((top_row, bottom_row))
                
                # Display
                cv2.imshow("Posture Alphabet Game", game_frame(combined, 3, "Posture Alphabet", "Follow the posture instructions for each letter.", f"{self.music.label}  |  ESC  Save and return"))
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('m'):
                    self.music.toggle()
                if key == 27:  # ESC key
                    break
        
        except KeyboardInterrupt:
            print("\nGame interrupted by user")
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources and save comprehensive session data"""
        # Calculate final session metrics
        final_metrics = self.calculate_final_metrics()
        
        # Log session completion
        self.data_collector.log_game3_event("session_complete", {
            "session_metrics": final_metrics,
            "letters_completed": self.session_stats["letters_completed"]
        })
        
        print("Saving session data...")
        self.data_collector.save_session_data()
        
        # Save ESP32 data to CSV
        if self.esp32_receiver and self.user_id:
            print("Saving ESP32 data to CSV...")
            self.esp32_receiver.save_csv_data(self.user_id)
        elif self.esp32_receiver:
            print("No user_id available, saving ESP32 data with default name...")
            self.esp32_receiver.save_csv_data("unknown_user")
        
        # Cleanup resources
        self.cap.release()
        cv2.destroyAllWindows()
        
        # Cleanup ESP32 connection
        if self.esp32_receiver:
            self.esp32_receiver.disconnect()
        
        # Print session summary
        print("\n=== Session Summary ===")
        print(f"Letters completed: {self.session_stats['letters_completed']}")
        print(f"Correct responses: {self.session_stats['correct_responses']}")
        if self.session_stats['letters_completed'] > 0:
            accuracy = (self.session_stats['correct_responses'] / 
                       self.session_stats['letters_completed'] * 100)
            print(f"Accuracy: {accuracy:.1f}%")
        
        if self.session_stats['reaction_times']:
            avg_reaction = np.mean(self.session_stats['reaction_times'])
            print(f"Average reaction time: {avg_reaction:.2f}s")
        
        if self.session_stats['posture_stability_scores']:
            avg_stability = np.mean(self.session_stats['posture_stability_scores'])
            print(f"Average posture stability: {avg_stability:.2f}")
        
        print("Posture Alphabet Game session completed!")
    
    def calculate_final_metrics(self) -> Dict[str, Any]:
        """Calculate comprehensive final session metrics"""
        metrics = {}
        
        # Basic performance metrics
        metrics["letters_completed"] = self.session_stats["letters_completed"]
        metrics["correct_responses"] = self.session_stats["correct_responses"]
        
        if self.session_stats["letters_completed"] > 0:
            metrics["accuracy_percentage"] = (
                self.session_stats["correct_responses"] / 
                self.session_stats["letters_completed"] * 100
            )
        
        # Reaction time analysis
        if self.session_stats["reaction_times"]:
            reaction_times = self.session_stats["reaction_times"]
            metrics["avg_reaction_time"] = float(np.mean(reaction_times))
            metrics["median_reaction_time"] = float(np.median(reaction_times))
            metrics["reaction_time_std"] = float(np.std(reaction_times))
            
            # Performance categorization
            excellent_count = len([t for t in reaction_times if t <= self.REACTION_TIME_EXCELLENT])
            good_count = len([t for t in reaction_times if self.REACTION_TIME_EXCELLENT < t <= self.REACTION_TIME_GOOD])
            
            metrics["excellent_responses"] = excellent_count
            metrics["good_responses"] = good_count
            metrics["slow_responses"] = len(reaction_times) - excellent_count - good_count
        
        # Stability analysis
        if self.session_stats["posture_stability_scores"]:
            stability_scores = self.session_stats["posture_stability_scores"]
            metrics["avg_posture_stability"] = float(np.mean(stability_scores))
            metrics["posture_stability_std"] = float(np.std(stability_scores))
        
        return metrics

def main():
    parser = argparse.ArgumentParser(description="Posture Alphabet Game for Motor Coordination Assessment")
    parser.add_argument("--user_id", type=str, help="User ID for data collection")
    parser.add_argument("--esp32_host", type=str, help="ESP32 IP address")
    parser.add_argument("--esp32_port", type=int, default=8080, help="ESP32 port")
    args = parser.parse_args()
    
    try:
        game = PostureAlphabetGame(user_id=args.user_id, 
                                 esp32_host=args.esp32_host,
                                 esp32_port=args.esp32_port)
        game.run()
    except Exception as e:
        print(f"Error running game: {e}")

if __name__ == "__main__":
    main()