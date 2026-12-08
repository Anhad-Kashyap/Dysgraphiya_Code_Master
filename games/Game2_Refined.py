import cv2
import mediapipe as mp
import numpy as np
import pygame
import time
import argparse
from collections import deque
import sys
import os
import socket
import json
import threading
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.data_collector import DisgraphiaDataCollector
from utils.session_style import with_music, session_color
from utils.arcade_ui import game_frame, mirror_content
from utils.ui_theme import OpenCVThemeHelper, DisgraphiaTheme, PygameThemeHelper, get_color, put_text_themed
from typing import Optional, Tuple, List, Dict, Any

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

class ActionMirroringGame:
    """
    Refined Game 2: Action Mirroring with comprehensive data collection
    Records tutor movements and tracks user's ability to mirror them accurately
    """
    
    def __init__(self, user_id: str = None, esp32_host: str = None, esp32_port: int = 8080):
        # Configuration
        self.RECORD_DURATION = 15
        self.OUTPUT_FILENAME = "tutor_movements.mp4"
        self.LAG_BUFFER_SECONDS = 5.0
        self.LAG_UPDATE_INTERVAL = 1.0
        self.MIN_LAG_BUFFER_FRAMES = 150
        self.ACCURACY_THRESHOLD_GOOD = 0.3  # Lower is better
        self.ACCURACY_THRESHOLD_POOR = 0.8
        
        # MediaPipe settings
        self.POSE_MIN_DETECT_CONF = 0.7
        self.POSE_MIN_TRACK_CONF = 0.7
        
        # Display settings
        self.FONT = cv2.FONT_HERSHEY_SIMPLEX
        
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
            min_detection_confidence=self.POSE_MIN_DETECT_CONF,
            min_tracking_confidence=self.POSE_MIN_TRACK_CONF
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Performance tracking
        self.session_accuracy_scores = []
        self.session_lag_measurements = []
        
        # Initialize ESP32 if host provided
        if self.esp32_host:
            self.initialize_esp32()
        
        print("Action Mirroring Game initialized with data collection")
    
    def initialize_esp32(self):
        """Initialize ESP32 connection"""
        print("Initializing ESP32-S3 connection...")
        self.esp32_receiver = ESP32DataReceiver(host=self.esp32_host, port=self.esp32_port)
        self.esp32_connected = self.esp32_receiver.start_receiving()
        if self.esp32_connected:
            print("ESP32-S3 IMU data stream activated")
        else:
            print("ESP32-S3 not available, using camera-only mode")
    
    def record_tutor_movements(self) -> bool:
        """Record tutor demonstration with enhanced data collection"""
        print(f"Recording {self.RECORD_DURATION}-second tutor demonstration...")
        
        # Open webcam for recording
        record_cap = cv2.VideoCapture(0)
        if not record_cap.isOpened():
            print("Error: Could not open webcam for recording.")
            return False
        
        # Get recording parameters
        record_fps = record_cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_width = int(record_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(record_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Setup video writer
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(self.OUTPUT_FILENAME, fourcc, record_fps, (frame_width, frame_height))
        
        start_time = time.time()
        recorded_poses = []
        
        # Log recording start
        self.data_collector.log_game2_event("recording_start", {
            "duration": self.RECORD_DURATION,
            "fps": record_fps,
            "resolution": (frame_width, frame_height)
        })
        
        while True:
            elapsed = time.time() - start_time
            if elapsed >= self.RECORD_DURATION:
                break
            
            ret, frame = record_cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)
            
            # Process pose for data collection
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.pose.process(frame_rgb)
            
            if results.pose_landmarks:
                pose_data = self.extract_pose_features(results.pose_landmarks, frame_width, frame_height)
                recorded_poses.append({
                    "timestamp": elapsed,
                    "pose_data": pose_data
                })
                
                self.mp_draw.draw_landmarks(
                    frame, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS
                )
            
            # Add countdown overlay with theme styling
            seconds_left = int(self.RECORD_DURATION - elapsed) + 1
            put_text_themed(frame, f"Recording... {seconds_left}s", (50, 50), 'large', 'error')
            
            cv2.imshow("Recording Tutor Movements", game_frame(frame, 2, "Action Mirroring / Record Tutor", "Keep your whole upper body visible and move slowly.", f"{self.music.label}  |  ESC  Finish recording", f"RECORDING    -    {seconds_left}s remaining"))
            out.write(frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('m'):
                self.music.toggle()
            if key == 27:  # ESC to abort
                break
        
        # Cleanup recording
        out.release()
        record_cap.release()
        cv2.destroyWindow("Recording Tutor Movements")
        
        # Log recording completion
        movement_analysis = self.analyze_recorded_movements(recorded_poses)
        self.data_collector.log_game2_event("recording_complete", {
            "poses_recorded": len(recorded_poses),
            "movement_analysis": movement_analysis
        })
        
        print(f"Recording complete. Saved to '{self.OUTPUT_FILENAME}'")
        return True
    
    def extract_pose_features(self, landmarks, img_w: int, img_h: int) -> Dict[str, Any]:
        """Extract key pose features for analysis"""
        features = {}
        
        key_landmarks = {
            "left_shoulder": self.mp_pose.PoseLandmark.LEFT_SHOULDER,
            "right_shoulder": self.mp_pose.PoseLandmark.RIGHT_SHOULDER,
            "left_elbow": self.mp_pose.PoseLandmark.LEFT_ELBOW,
            "right_elbow": self.mp_pose.PoseLandmark.RIGHT_ELBOW,
            "left_wrist": self.mp_pose.PoseLandmark.LEFT_WRIST,
            "right_wrist": self.mp_pose.PoseLandmark.RIGHT_WRIST,
            "left_hip": self.mp_pose.PoseLandmark.LEFT_HIP,
            "right_hip": self.mp_pose.PoseLandmark.RIGHT_HIP
        }
        
        for name, landmark_id in key_landmarks.items():
            lm = landmarks.landmark[landmark_id]
            features[name] = {
                "x": float(lm.x),
                "y": float(lm.y),
                "z": float(lm.z),
                "visibility": float(lm.visibility)
            }
        
        return features
    
    def analyze_recorded_movements(self, recorded_poses: List[Dict]) -> Dict[str, Any]:
        """Analyze the complexity and characteristics of recorded movements"""
        if not recorded_poses:
            return {}
        
        analysis = {}
        
        # Extract wrist movement patterns
        left_wrist_positions = []
        right_wrist_positions = []
        
        for pose in recorded_poses:
            if "left_wrist" in pose["pose_data"]:
                left_wrist_positions.append([
                    pose["pose_data"]["left_wrist"]["x"],
                    pose["pose_data"]["left_wrist"]["y"]
                ])
            if "right_wrist" in pose["pose_data"]:
                right_wrist_positions.append([
                    pose["pose_data"]["right_wrist"]["x"],
                    pose["pose_data"]["right_wrist"]["y"]
                ])
        
        # Calculate movement complexity
        if left_wrist_positions:
            left_wrist_np = np.array(left_wrist_positions)
            left_movement_distance = np.sum(np.linalg.norm(np.diff(left_wrist_np, axis=0), axis=1))
            analysis["left_wrist_movement_distance"] = float(left_movement_distance)
        
        if right_wrist_positions:
            right_wrist_np = np.array(right_wrist_positions)
            right_movement_distance = np.sum(np.linalg.norm(np.diff(right_wrist_np, axis=0), axis=1))
            analysis["right_wrist_movement_distance"] = float(right_movement_distance)
        
        analysis["total_poses"] = len(recorded_poses)
        return analysis
    
    def normalize_landmarks(self, landmarks, img_w: int, img_h: int) -> np.ndarray:
        """Convert normalized landmarks to pixel coordinates"""
        pts = []
        for lm in landmarks.landmark:
            x_px = min(int(lm.x * img_w), img_w - 1)
            y_px = min(int(lm.y * img_h), img_h - 1)
            pts.append((x_px, y_px))
        return np.array(pts, dtype=np.int32)
    
    def compute_accuracy(self, tutor_pts: np.ndarray, user_pts: np.ndarray) -> float:
        """Compute normalized accuracy between tutor and user poses"""
        # Use shoulder distance as reference for normalization
        t_sh_l = tutor_pts[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value]
        t_sh_r = tutor_pts[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        torso_len = np.linalg.norm(t_sh_l - t_sh_r) + 1e-6
        
        # Calculate normalized distances
        dists = np.linalg.norm((tutor_pts - user_pts).astype(np.float32), axis=1) / torso_len
        return float(dists.mean())
    
    def estimate_time_lag(self, tutor_buffer: List[float], user_buffer: List[float], fps: float) -> float:
        """Estimate synchronization lag using cross-correlation"""
        if len(tutor_buffer) < 10 or len(user_buffer) < 10:
            return 0.0
        
        # Filter out NaN values
        t_vals = np.array([v for v in tutor_buffer if not np.isnan(v)])
        u_vals = np.array([v for v in user_buffer if not np.isnan(v)])
        
        if len(t_vals) < 10 or len(u_vals) < 10:
            return 0.0
        
        # Normalize to zero mean
        t_arr = t_vals - np.nanmean(t_vals)
        u_arr = u_vals - np.nanmean(u_vals)
        
        # Cross-correlation
        corr = np.correlate(u_arr, t_arr, mode='full')
        lag_index = corr.argmax() - (len(t_arr) - 1)
        return lag_index / float(fps)
    
    def run_mirroring_game(self, tutor_video_path: str = None) -> bool:
        """Main mirroring game loop with comprehensive data collection. If tutor_video_path is given, use it instead of recording."""
        import os
        if tutor_video_path is None:
            if not self.record_tutor_movements():
                return False
            video_path = self.OUTPUT_FILENAME
        else:
            video_path = tutor_video_path
            print(f"Using tutor video: {video_path}")
            if not os.path.exists(video_path):
                print(f"[ERROR] Tutor video file does not exist: {video_path}")
                return False

        print("Starting mirroring game...")

        # Open recorded tutor video
        tutor_cap = cv2.VideoCapture(video_path)
        if not tutor_cap.isOpened():
            print(f"[ERROR] Could not open tutor video '{video_path}'. Check file path and format.")
            return False

        # Open webcam for user
        user_cap = cv2.VideoCapture(0)
        if not user_cap.isOpened():
            print("[ERROR] Could not open webcam.")
            tutor_cap.release()
            return False

        # Get video parameters
        ret_t, tutor_frame = tutor_cap.read()
        if not ret_t:
            print(f"[ERROR] Could not read first frame from tutor video '{video_path}'. The file may be corrupted or in an unsupported format.")
            tutor_cap.release()
            user_cap.release()
            return False
        ret_u, user_frame = user_cap.read()
        if not ret_u:
            print("[ERROR] Could not read initial frame from webcam.")
            tutor_cap.release()
            user_cap.release()
            return False

        user_frame = cv2.flip(user_frame, 1)
        h, w = tutor_frame.shape[:2]
        tutor_fps = tutor_cap.get(cv2.CAP_PROP_FPS) or 30.0

        # Resize frames if too large for display (e.g., >1280x720)
        max_w, max_h = 640, 480
        resize_needed = False
        if w > max_w or h > max_h:
            scale = min(max_w / w, max_h / h)
            new_w, new_h = int(w * scale), int(h * scale)
            print(f"[INFO] Resizing video frames from ({w}, {h}) to ({new_w}, {new_h}) for display.")
            w, h = new_w, new_h
            resize_needed = True

        # Initialize PyGame
        pygame.init()
        window_width = 1176
        window_height = 666  # Shared arcade frame and metrics
        screen = pygame.display.set_mode((window_width, window_height))
        pygame.display.set_caption("Action Mirroring Game")

        # Data collection buffers
        tutor_wrist_buffer = deque(maxlen=int(tutor_fps * self.LAG_BUFFER_SECONDS))
        user_wrist_buffer = deque(maxlen=int(tutor_fps * self.LAG_BUFFER_SECONDS))
        last_lag_calc_time = time.time()
        current_lag = 0.0

        clock = pygame.time.Clock()
        running = True
        game_start_time = time.time()
        frame_count = 0

        # Log game start
        self.data_collector.log_game2_event("mirroring_start", {
            "tutor_fps": tutor_fps,
            "resolution": (w, h)
        })

        try:
            while running:
                frame_count += 1
                current_time = time.time() - game_start_time

                # Read tutor frame
                ret_t, tutor_frame = tutor_cap.read()
                if not ret_t:
                    # Loop the video
                    tutor_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret_t, tutor_frame = tutor_cap.read()
                    if not ret_t:
                        break

                # Read user frame
                ret_u, user_frame = user_cap.read()
                if not ret_u:
                    break
                user_frame = cv2.flip(user_frame, 1)

                # Resize frames if needed
                tutor_frame = cv2.resize(tutor_frame, (w, h))
                user_frame = cv2.resize(user_frame, (w, h))

                # Process poses
                tutor_rgb = cv2.cvtColor(tutor_frame, cv2.COLOR_BGR2RGB)
                user_rgb = cv2.cvtColor(user_frame, cv2.COLOR_BGR2RGB)
                tutor_result = self.pose.process(tutor_rgb)
                user_result = self.pose.process(user_rgb)

                # Draw pose landmarks
                if tutor_result.pose_landmarks:
                    self.mp_draw.draw_landmarks(
                        tutor_frame, tutor_result.pose_landmarks,
                        self.mp_pose.POSE_CONNECTIONS
                    )
                if user_result.pose_landmarks:
                    self.mp_draw.draw_landmarks(
                        user_frame, user_result.pose_landmarks,
                        self.mp_pose.POSE_CONNECTIONS
                    )

                # Compute accuracy
                accuracy = None
                if tutor_result.pose_landmarks and user_result.pose_landmarks:
                    tutor_pts = self.normalize_landmarks(tutor_result.pose_landmarks, w, h)
                    user_pts = self.normalize_landmarks(user_result.pose_landmarks, w, h)
                    accuracy = self.compute_accuracy(tutor_pts, user_pts)
                    self.session_accuracy_scores.append(accuracy)

                    # Log accuracy periodically
                    if frame_count % 30 == 0:  # Every second at 30fps
                        self.data_collector.log_game2_event("accuracy_update", {
                            "accuracy": accuracy,
                            "timestamp": current_time,
                            "frame_count": frame_count
                        })

                # Update wrist tracking buffers
                if tutor_result.pose_landmarks:
                    t_wrist = tutor_result.pose_landmarks.landmark[self.mp_pose.PoseLandmark.RIGHT_WRIST]
                    tutor_wrist_buffer.append(t_wrist.y * h)
                else:
                    tutor_wrist_buffer.append(np.nan)

                if user_result.pose_landmarks:
                    u_wrist = user_result.pose_landmarks.landmark[self.mp_pose.PoseLandmark.RIGHT_WRIST]
                    user_wrist_buffer.append(u_wrist.y * h)
                else:
                    user_wrist_buffer.append(np.nan)

                # Calculate lag periodically
                now = time.time()
                if ((now - last_lag_calc_time) >= self.LAG_UPDATE_INTERVAL and
                    len(tutor_wrist_buffer) >= self.MIN_LAG_BUFFER_FRAMES and
                    len(user_wrist_buffer) >= self.MIN_LAG_BUFFER_FRAMES):

                    current_lag = self.estimate_time_lag(
                        list(tutor_wrist_buffer), list(user_wrist_buffer), tutor_fps
                    )
                    self.session_lag_measurements.append(current_lag)
                    last_lag_calc_time = now

                    # Log lag measurement
                    self.data_collector.log_game2_event("lag_update", {
                        "lag": current_lag,
                        "timestamp": current_time
                    })

                # Presentation is separate from the raw pose and recording data.
                content = mirror_content(tutor_frame, user_frame, accuracy, current_lag, current_time)
                display = game_frame(content, 2, "Action Mirroring", "Watch the tutor on the left and mirror the movement on the right.",
                                     f"{self.music.label}  |  ESC  Save and return to dashboard", "Lower pose difference means a closer match" if accuracy is not None else "Move into view so both poses can be tracked")
                surface = pygame.image.frombuffer(cv2.cvtColor(display, cv2.COLOR_BGR2RGB).tobytes(),
                                                  (display.shape[1], display.shape[0]), "RGB")
                screen.blit(surface, (0, 0))
                # Handle events
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                        self.music.toggle()
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        running = False

                pygame.display.flip()
                clock.tick(tutor_fps)

        except KeyboardInterrupt:
            print("\nGame interrupted by user")

        finally:
            # Cleanup and save data
            self.cleanup_mirroring_game(tutor_cap, user_cap, game_start_time)
            pygame.quit()

        return True
    
    def cleanup_mirroring_game(self, tutor_cap, user_cap, game_start_time):
        """Clean up resources and save comprehensive session data"""
        session_duration = time.time() - game_start_time
        
        # Calculate session metrics
        session_metrics = {}
        if self.session_accuracy_scores:
            session_metrics["avg_accuracy"] = float(np.mean(self.session_accuracy_scores))
            session_metrics["best_accuracy"] = float(np.min(self.session_accuracy_scores))
            session_metrics["accuracy_std"] = float(np.std(self.session_accuracy_scores))
            
            # Performance categorization
            good_performances = [a for a in self.session_accuracy_scores if a < self.ACCURACY_THRESHOLD_GOOD]
            session_metrics["good_performance_percentage"] = len(good_performances) / len(self.session_accuracy_scores) * 100
        
        if self.session_lag_measurements:
            session_metrics["avg_lag"] = float(np.mean(self.session_lag_measurements))
            session_metrics["lag_std"] = float(np.std(self.session_lag_measurements))
        
        session_metrics["session_duration"] = session_duration
        session_metrics["total_accuracy_measurements"] = len(self.session_accuracy_scores)
        
        # Log session completion
        self.data_collector.log_game2_event("session_complete", {
            "session_metrics": session_metrics,
            "duration": session_duration
        })
        
        # Cleanup
        self.pose.close()
        tutor_cap.release()
        user_cap.release()
        
        print(f"Session completed. Duration: {session_duration:.1f}s")
        if session_metrics.get("avg_accuracy"):
            print(f"Average accuracy: {session_metrics['avg_accuracy']:.3f}")
        if session_metrics.get("good_performance_percentage"):
            print(f"Good performance: {session_metrics['good_performance_percentage']:.1f}%")
    
    @with_music(2)
    def run(self, tutor_video_path: str = None):
        """Main entry point for the game. If tutor_video_path is given, use it instead of recording."""
        try:
            success = self.run_mirroring_game(tutor_video_path=tutor_video_path)
            if success:
                print("Saving session data...")
                self.data_collector.save_session_data()
                
                # Save ESP32 data to CSV
                if self.esp32_receiver and self.user_id:
                    print("Saving ESP32 data to CSV...")
                    self.esp32_receiver.save_csv_data(self.user_id)
                elif self.esp32_receiver:
                    print("No user_id available, saving ESP32 data with default name...")
                    self.esp32_receiver.save_csv_data("unknown_user")
                
                print("Action Mirroring Game session completed!")
            else:
                print("Game session failed to complete properly.")
        except Exception as e:
            print(f"Error during game execution: {e}")
        finally:
            # Cleanup ESP32 connection
            if self.esp32_receiver:
                self.esp32_receiver.disconnect()

def main():
    parser = argparse.ArgumentParser(description="Action Mirroring Game for Motor Coordination Assessment")
    parser.add_argument("--user_id", type=str, help="User ID for data collection")
    parser.add_argument("--tutor_video", type=str, default=None, help="Path to pre-recorded tutor video (optional)")
    parser.add_argument("--esp32_host", type=str, help="ESP32 IP address")
    parser.add_argument("--esp32_port", type=int, default=8080, help="ESP32 port")
    args = parser.parse_args()

    try:
        game = ActionMirroringGame(user_id=args.user_id, 
                                 esp32_host=args.esp32_host,
                                 esp32_port=args.esp32_port)
        game.run(tutor_video_path=args.tutor_video)
    except Exception as e:
        print(f"Error running game: {e}")

if __name__ == "__main__":
    main()
