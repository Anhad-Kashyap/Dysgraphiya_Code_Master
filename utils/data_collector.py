import json
import csv
import os
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
import numpy as np

class DisgraphiaDataCollector:
    """
    Comprehensive data collection system for disgraphia detection games.
    Logs user performance, interactions, and behavioral patterns.
    """
    
    def __init__(self, user_id: str = None, session_id: str = None):
        self.user_id = user_id or f"user_{int(time.time())}"
        self.session_id = session_id or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create data directory structure
        self.data_dir = "data_collection"
        self.user_dir = os.path.join(self.data_dir, self.user_id)
        self.session_dir = os.path.join(self.user_dir, self.session_id)
        
        for dir_path in [self.data_dir, self.user_dir, self.session_dir]:
            os.makedirs(dir_path, exist_ok=True)
        
        # Initialize data structures
        self.session_data = {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "start_time": datetime.now().isoformat(),
            "games_played": [],
            "overall_metrics": {}
        }
        
        # Game-specific data collectors
        self.game1_data = []  # Drawing/tracing data
        self.game2_data = []  # Action mirroring data
        self.game3_data = []  # Posture/gesture data
        self.game4_data = []  # Letter Blaster reading-skill data
        
        print(f"Data collection initialized for User: {self.user_id}, Session: {self.session_id}")
    
    def log_game1_event(self, event_type: str, data: Dict[str, Any]):
        """Log Game 1 (Character Drawing) events"""
        timestamp = time.time()
        event = {
            "timestamp": timestamp,
            "datetime": datetime.fromtimestamp(timestamp).isoformat(),
            "event_type": event_type,
            "data": data
        }
        self.game1_data.append(event)
        
        # Save drawing stroke data immediately for real-time analysis
        if event_type == "stroke_data":
            self._save_stroke_data(data)
    
    def log_game2_event(self, event_type: str, data: Dict[str, Any]):
        """Log Game 2 (Action Mirroring) events"""
        timestamp = time.time()
        event = {
            "timestamp": timestamp,
            "datetime": datetime.fromtimestamp(timestamp).isoformat(),
            "event_type": event_type,
            "data": data
        }
        self.game2_data.append(event)
    
    def log_game3_event(self, event_type: str, data: Dict[str, Any]):
        """Log Game 3 (Posture Recognition) events"""
        timestamp = time.time()
        event = {
            "timestamp": timestamp,
            "datetime": datetime.fromtimestamp(timestamp).isoformat(),
            "event_type": event_type,
            "data": data
        }
        self.game3_data.append(event)

    def log_game4_event(self, event_type: str, data: Dict[str, Any]):
        """Log Game 4 (Letter Blaster) events."""
        timestamp = time.time()
        event = {
            "timestamp": timestamp,
            "datetime": datetime.fromtimestamp(timestamp).isoformat(),
            "event_type": event_type,
            "data": data
        }
        self.game4_data.append(event)
        if "game4_letter_blaster" not in self.session_data["games_played"]:
            self.session_data["games_played"].append("game4_letter_blaster")
    
    def analyze_drawing_patterns(self, strokes: List[List[tuple]]) -> Dict[str, float]:
        """Analyze drawing patterns for disgraphia indicators"""
        if not strokes:
            return {}
        
        metrics = {}
        
        # Stroke smoothness analysis
        smoothness_scores = []
        for stroke in strokes:
            if len(stroke) < 3:
                continue
                
            # Calculate smoothness using second derivative
            points = np.array(stroke)
            if len(points) >= 3:
                dx = np.diff(points[:, 0])
                dy = np.diff(points[:, 1])
                d2x = np.diff(dx)
                d2y = np.diff(dy)
                curvature = np.abs(d2x) + np.abs(d2y)
                smoothness = 1.0 / (np.mean(curvature) + 1e-6)
                smoothness_scores.append(smoothness)
        
        metrics["avg_smoothness"] = np.mean(smoothness_scores) if smoothness_scores else 0.0
        
        # Pressure consistency (based on stroke thickness variations)
        total_length = sum(self._calculate_stroke_length(stroke) for stroke in strokes)
        metrics["total_drawing_length"] = total_length
        
        # Speed analysis
        drawing_times = []
        for stroke in strokes:
            if len(stroke) >= 2:
                # Estimate drawing time based on stroke complexity
                length = self._calculate_stroke_length(stroke)
                estimated_time = length / 50.0  # pixels per second estimate
                drawing_times.append(estimated_time)
        
        metrics["avg_drawing_speed"] = np.mean(drawing_times) if drawing_times else 0.0
        
        return metrics
    
    def _calculate_stroke_length(self, stroke: List[tuple]) -> float:
        """Calculate total length of a stroke"""
        if len(stroke) < 2:
            return 0.0
        
        total_length = 0.0
        for i in range(1, len(stroke)):
            dx = stroke[i][0] - stroke[i-1][0]
            dy = stroke[i][1] - stroke[i-1][1]
            total_length += np.sqrt(dx*dx + dy*dy)
        
        return total_length
    
    def _save_stroke_data(self, stroke_data: Dict):
        """Save individual stroke data for detailed analysis"""
        stroke_file = os.path.join(self.session_dir, "strokes.jsonl")
        with open(stroke_file, "a") as f:
            json.dump(stroke_data, f)
            f.write("\n")
    
    def calculate_session_metrics(self):
        """Calculate comprehensive session metrics"""
        metrics = {}
        
        # Game 1 metrics
        if self.game1_data:
            drawing_events = [e for e in self.game1_data if e["event_type"] == "letter_completed"]
            metrics["game1_letters_attempted"] = len(drawing_events)
            
            completion_times = [e["data"]["completion_time"] for e in drawing_events if "completion_time" in e["data"]]
            metrics["game1_avg_completion_time"] = np.mean(completion_times) if completion_times else 0.0
        
        # Game 2 metrics
        if self.game2_data:
            accuracy_scores = [e["data"]["accuracy"] for e in self.game2_data if e["event_type"] == "accuracy_update" and "accuracy" in e["data"]]
            metrics["game2_avg_accuracy"] = np.mean(accuracy_scores) if accuracy_scores else 0.0
            
            lag_measurements = [e["data"]["lag"] for e in self.game2_data if e["event_type"] == "lag_update" and "lag" in e["data"]]
            metrics["game2_avg_lag"] = np.mean(lag_measurements) if lag_measurements else 0.0
        
        # Game 3 metrics
        if self.game3_data:
            posture_events = [e for e in self.game3_data if e["event_type"] == "posture_detected"]
            correct_postures = [e for e in posture_events if e["data"].get("correct", False)]
            metrics["game3_posture_accuracy"] = len(correct_postures) / len(posture_events) if posture_events else 0.0

        # Game 4 metrics
        if self.game4_data:
            shot_events = [e for e in self.game4_data if e["event_type"] == "shot"]
            correct_shots = [e for e in shot_events if e["data"].get("correct", False)]
            round_events = [e for e in self.game4_data if e["event_type"] == "round_completed"]
            first_try = [e for e in round_events if e["data"].get("first_attempt_correct", False)]
            metrics["game4_total_shots"] = len(shot_events)
            metrics["game4_shot_accuracy"] = len(correct_shots) / len(shot_events) if shot_events else 0.0
            metrics["game4_first_attempt_accuracy"] = len(first_try) / len(round_events) if round_events else 0.0
        
        self.session_data["overall_metrics"] = metrics
        return metrics
    
    def save_session_data(self):
        """Save all collected data to files"""
        self.session_data["end_time"] = datetime.now().isoformat()
        self.calculate_session_metrics()
        
        # Save session summary
        session_file = os.path.join(self.session_dir, "session_summary.json")
        with open(session_file, "w") as f:
            json.dump(self.session_data, f, indent=2)
        
        # Save game-specific data
        games_data = {
            "game1_drawing": self.game1_data,
            "game2_mirroring": self.game2_data,
            "game3_posture": self.game3_data,
            "game4_letter_blaster": self.game4_data
        }
        
        for game_name, game_data in games_data.items():
            if game_data:
                game_file = os.path.join(self.session_dir, f"{game_name}_data.json")
                with open(game_file, "w") as f:
                    json.dump(game_data, f, indent=2)
        
        # Create CSV summary for easy analysis
        self._create_csv_summary()
        
        print(f"Session data saved to: {self.session_dir}")
    
    def _create_csv_summary(self):
        """Create CSV files for statistical analysis"""
        csv_file = os.path.join(self.session_dir, "session_metrics.csv")
        
        fieldnames = ["user_id", "session_id", "start_time", "end_time"]
        fieldnames.extend(self.session_data["overall_metrics"].keys())
        
        with open(csv_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            row = {
                "user_id": self.user_id,
                "session_id": self.session_id,
                "start_time": self.session_data["start_time"],
                "end_time": self.session_data.get("end_time", "")
            }
            row.update(self.session_data["overall_metrics"])
            writer.writerow(row)
    
    def get_realtime_metrics(self) -> Dict[str, Any]:
        """Get current session metrics for real-time feedback"""
        return {
            "session_duration": time.time() - time.mktime(datetime.fromisoformat(self.session_data["start_time"]).timetuple()),
            "events_logged": len(self.game1_data) + len(self.game2_data) + len(self.game3_data) + len(self.game4_data),
            "current_metrics": self.calculate_session_metrics()
        } 
