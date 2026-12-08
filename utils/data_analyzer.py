#!/usr/bin/env python3
"""
Disgraphia Data Analyzer
Comprehensive analysis tool for data collected from the disgraphia assessment games
"""

import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from typing import Dict, List, Any, Optional
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

class DisgraphiaDataAnalyzer:
    """
    Comprehensive data analysis tool for disgraphia assessment data
    """
    
    def __init__(self):
        self.data_dir = "data_collection"
        self.analysis_results = {}
        
        # Configure matplotlib style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
    
    def load_user_data(self, user_id: str) -> Dict[str, Any]:
        """Load all data for a specific user"""
        user_path = os.path.join(self.data_dir, user_id)
        if not os.path.exists(user_path):
            raise FileNotFoundError(f"User data not found: {user_id}")
        
        user_data = {
            "user_id": user_id,
            "sessions": []
        }
        
        # Load all sessions for this user
        for session_dir in os.listdir(user_path):
            session_path = os.path.join(user_path, session_dir)
            if os.path.isdir(session_path):
                session_data = self.load_session_data(session_path)
                if session_data:
                    user_data["sessions"].append(session_data)
        
        return user_data
    
    def load_session_data(self, session_path: str) -> Optional[Dict[str, Any]]:
        """Load data for a specific session"""
        try:
            session_data = {"path": session_path}
            
            # Load session summary
            summary_file = os.path.join(session_path, "session_summary.json")
            if os.path.exists(summary_file):
                with open(summary_file, 'r') as f:
                    session_data["summary"] = json.load(f)
            
            # Load game-specific data
            game_files = [
                ("game1_drawing_data.json", "game1"),
                ("game2_mirroring_data.json", "game2"), 
                ("game3_posture_data.json", "game3"),
                ("game4_letter_blaster_data.json", "game4")
            ]
            
            for filename, game_key in game_files:
                file_path = os.path.join(session_path, filename)
                if os.path.exists(file_path):
                    with open(file_path, 'r') as f:
                        session_data[game_key] = json.load(f)
            
            # Load stroke data if available
            stroke_file = os.path.join(session_path, "strokes.jsonl")
            if os.path.exists(stroke_file):
                strokes = []
                with open(stroke_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            strokes.append(json.loads(line))
                session_data["strokes"] = strokes
            
            return session_data
            
        except Exception as e:
            print(f"Error loading session data from {session_path}: {e}")
            return None
    
    def analyze_drawing_patterns(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze drawing patterns from Game 1 data"""
        analysis = {
            "total_letters": 0,
            "completion_times": [],
            "stroke_counts": [],
            "smoothness_scores": [],
            "drawing_speeds": [],
            "letter_accuracy": {}
        }
        
        for session in user_data["sessions"]:
            if "game1" in session:
                game1_data = session["game1"]
                
                # Extract letter completion data
                letter_events = [e for e in game1_data if e["event_type"] == "letter_completed"]
                
                for event in letter_events:
                    data = event["data"]
                    letter = data["letter"]
                    
                    analysis["total_letters"] += 1
                    analysis["completion_times"].append(data.get("completion_time", 0))
                    analysis["stroke_counts"].append(data.get("stroke_count", 0))
                    
                    # Extract drawing metrics
                    metrics = data.get("drawing_metrics", {})
                    if "avg_smoothness" in metrics:
                        analysis["smoothness_scores"].append(metrics["avg_smoothness"])
                    if "avg_drawing_speed" in metrics:
                        analysis["drawing_speeds"].append(metrics["avg_drawing_speed"])
                    
                    # Track per-letter performance
                    if letter not in analysis["letter_accuracy"]:
                        analysis["letter_accuracy"][letter] = []
                    analysis["letter_accuracy"][letter].append(data.get("completion_percentage", 0))
        
        # Calculate summary statistics
        if analysis["completion_times"]:
            analysis["avg_completion_time"] = np.mean(analysis["completion_times"])
            analysis["completion_time_std"] = np.std(analysis["completion_times"])
        
        if analysis["smoothness_scores"]:
            analysis["avg_smoothness"] = np.mean(analysis["smoothness_scores"])
            analysis["smoothness_std"] = np.std(analysis["smoothness_scores"])
        
        return analysis
    
    def analyze_motor_coordination(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze motor coordination from Game 2 data"""
        analysis = {
            "sessions_played": 0,
            "accuracy_scores": [],
            "lag_measurements": [],
            "session_durations": [],
            "good_performance_percentages": []
        }
        
        for session in user_data["sessions"]:
            if "game2" in session:
                game2_data = session["game2"]
                analysis["sessions_played"] += 1
                
                # Extract accuracy measurements
                accuracy_events = [e for e in game2_data if e["event_type"] == "accuracy_update"]
                session_accuracies = [e["data"]["accuracy"] for e in accuracy_events if "accuracy" in e["data"]]
                analysis["accuracy_scores"].extend(session_accuracies)
                
                # Extract lag measurements
                lag_events = [e for e in game2_data if e["event_type"] == "lag_update"]
                session_lags = [e["data"]["lag"] for e in lag_events if "lag" in e["data"]]
                analysis["lag_measurements"].extend(session_lags)
                
                # Extract session completion data
                completion_events = [e for e in game2_data if e["event_type"] == "session_complete"]
                for event in completion_events:
                    session_metrics = event["data"].get("session_metrics", {})
                    if "session_duration" in session_metrics:
                        analysis["session_durations"].append(session_metrics["session_duration"])
                    if "good_performance_percentage" in session_metrics:
                        analysis["good_performance_percentages"].append(session_metrics["good_performance_percentage"])
        
        # Calculate summary statistics
        if analysis["accuracy_scores"]:
            analysis["avg_accuracy"] = np.mean(analysis["accuracy_scores"])
            analysis["accuracy_improvement"] = self.calculate_improvement_trend(analysis["accuracy_scores"])
        
        if analysis["lag_measurements"]:
            analysis["avg_lag"] = np.mean(analysis["lag_measurements"])
            analysis["lag_consistency"] = 1.0 / (np.std(analysis["lag_measurements"]) + 1e-6)
        
        return analysis
    
    def analyze_postural_control(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze postural control from Game 3 data"""
        analysis = {
            "total_letters": 0,
            "correct_responses": 0,
            "reaction_times": [],
            "posture_accuracy": {},
            "stability_scores": [],
            "performance_levels": {"excellent": 0, "good": 0, "slow": 0}
        }
        
        for session in user_data["sessions"]:
            if "game3" in session:
                game3_data = session["game3"]
                
                # Extract correct responses
                correct_events = [e for e in game3_data if e["event_type"] == "correct_response"]
                for event in correct_events:
                    data = event["data"]
                    analysis["correct_responses"] += 1
                    analysis["reaction_times"].append(data.get("reaction_time", 0))
                    
                    # Track performance level
                    perf_level = data.get("performance_level", "slow")
                    if perf_level in analysis["performance_levels"]:
                        analysis["performance_levels"][perf_level] += 1
                
                # Extract letter completion data
                letter_events = [e for e in game3_data if e["event_type"] == "letter_completed"]
                for event in letter_events:
                    data = event["data"]
                    letter = data["letter"]
                    target_posture = data["target_posture"]
                    
                    analysis["total_letters"] += 1
                    
                    # Track posture-specific accuracy
                    if target_posture not in analysis["posture_accuracy"]:
                        analysis["posture_accuracy"][target_posture] = {"correct": 0, "total": 0}
                    
                    analysis["posture_accuracy"][target_posture]["total"] += 1
                    if data.get("correct_response_given", False):
                        analysis["posture_accuracy"][target_posture]["correct"] += 1
                    
                    # Track stability
                    if "average_stability" in data:
                        analysis["stability_scores"].append(data["average_stability"])
        
        # Calculate summary statistics
        if analysis["total_letters"] > 0:
            analysis["overall_accuracy"] = (analysis["correct_responses"] / analysis["total_letters"]) * 100
        
        if analysis["reaction_times"]:
            analysis["avg_reaction_time"] = np.mean(analysis["reaction_times"])
            analysis["reaction_time_consistency"] = 1.0 / (np.std(analysis["reaction_times"]) + 1e-6)
        
        # Calculate posture-specific accuracy percentages
        for posture in analysis["posture_accuracy"]:
            data = analysis["posture_accuracy"][posture]
            if data["total"] > 0:
                data["accuracy_percentage"] = (data["correct"] / data["total"]) * 100
        
        return analysis
    
    def calculate_improvement_trend(self, scores: List[float]) -> float:
        """Calculate improvement trend using linear regression"""
        if len(scores) < 2:
            return 0.0
        
        x = np.arange(len(scores))
        y = np.array(scores)
        
        # Simple linear regression
        slope = np.polyfit(x, y, 1)[0]
        return slope

    def analyze_letter_blaster(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze visual letter-discrimination performance from Game 4."""
        analysis = {
            "rounds_completed": 0,
            "rounds_solved": 0,
            "first_attempt_correct": 0,
            "total_shots": 0,
            "missed_shots": 0,
            "reaction_times": [],
            "self_corrections": 0,
            "confusions": {}
        }

        for session in user_data["sessions"]:
            game_data = session.get("game4", [])
            shots = [event for event in game_data if event["event_type"] == "shot"]
            rounds = [event for event in game_data if event["event_type"] == "round_completed"]

            analysis["total_shots"] += len(shots)
            analysis["missed_shots"] += sum(1 for event in shots if event["data"].get("selected") is None)

            for event in shots:
                data = event["data"]
                selected = data.get("selected")
                target = data.get("target")
                if selected and target and selected != target:
                    key = f"{target}/{selected}"
                    analysis["confusions"][key] = analysis["confusions"].get(key, 0) + 1

            for event in rounds:
                data = event["data"]
                analysis["rounds_completed"] += 1
                if data.get("solved", False):
                    analysis["rounds_solved"] += 1
                if data.get("first_attempt_correct", False):
                    analysis["first_attempt_correct"] += 1
                if data.get("solved", False) and data.get("attempts", 0) > 1:
                    analysis["self_corrections"] += 1
                if "completion_time_seconds" in data:
                    analysis["reaction_times"].append(data["completion_time_seconds"])

        rounds_completed = analysis["rounds_completed"]
        if rounds_completed:
            analysis["overall_accuracy"] = analysis["rounds_solved"] / rounds_completed * 100
            analysis["first_attempt_accuracy"] = analysis["first_attempt_correct"] / rounds_completed * 100
        if analysis["reaction_times"]:
            analysis["avg_reaction_time"] = float(np.mean(analysis["reaction_times"]))
            analysis["median_reaction_time"] = float(np.median(analysis["reaction_times"]))
        return analysis
    
    def generate_comprehensive_report(self, user_id: str) -> Dict[str, Any]:
        """Generate a comprehensive assessment report for a user"""
        try:
            user_data = self.load_user_data(user_id)
            
            report = {
                "user_id": user_id,
                "analysis_date": datetime.now().isoformat(),
                "sessions_analyzed": len(user_data["sessions"]),
                "drawing_analysis": self.analyze_drawing_patterns(user_data),
                "coordination_analysis": self.analyze_motor_coordination(user_data),
                "postural_analysis": self.analyze_postural_control(user_data),
                "letter_blaster_analysis": self.analyze_letter_blaster(user_data)
            }
            
            # Calculate overall risk indicators
            report["risk_assessment"] = self.calculate_risk_indicators(report)
            
            return report
            
        except Exception as e:
            print(f"Error generating report for {user_id}: {e}")
            return None
    
    def calculate_risk_indicators(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate potential disgraphia risk indicators"""
        risk_indicators = {
            "drawing_concerns": [],
            "coordination_concerns": [],
            "postural_concerns": [],
            "overall_risk_level": "low"
        }
        
        # Drawing pattern analysis
        drawing = report["drawing_analysis"]
        if drawing.get("avg_smoothness", 1.0) < 0.3:
            risk_indicators["drawing_concerns"].append("Low drawing smoothness")
        if drawing.get("avg_completion_time", 0) > 8.0:
            risk_indicators["drawing_concerns"].append("Slow letter completion")
        if drawing.get("completion_time_std", 0) > 5.0:
            risk_indicators["drawing_concerns"].append("Inconsistent completion times")
        
        # Motor coordination analysis
        coordination = report["coordination_analysis"]
        if coordination.get("avg_accuracy", 0) > 0.8:  # Higher is worse for accuracy
            risk_indicators["coordination_concerns"].append("Poor movement accuracy")
        if coordination.get("avg_lag", 0) > 2.0:
            risk_indicators["coordination_concerns"].append("High response lag")
        
        # Postural control analysis
        postural = report["postural_analysis"]
        if postural.get("overall_accuracy", 100) < 60:
            risk_indicators["postural_concerns"].append("Low postural accuracy")
        if postural.get("avg_reaction_time", 0) > 3.0:
            risk_indicators["postural_concerns"].append("Slow postural responses")
        
        # Calculate overall risk level
        total_concerns = (len(risk_indicators["drawing_concerns"]) + 
                         len(risk_indicators["coordination_concerns"]) + 
                         len(risk_indicators["postural_concerns"]))
        
        if total_concerns >= 4:
            risk_indicators["overall_risk_level"] = "high"
        elif total_concerns >= 2:
            risk_indicators["overall_risk_level"] = "medium"
        else:
            risk_indicators["overall_risk_level"] = "low"
        
        return risk_indicators
    
    def create_visualizations(self, report: Dict[str, Any], output_dir: str):
        """Create visualization plots for the assessment report"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Drawing patterns visualization
        if report["drawing_analysis"]["completion_times"]:
            plt.figure(figsize=(12, 8))
            
            # Completion times over sessions
            plt.subplot(2, 2, 1)
            plt.plot(report["drawing_analysis"]["completion_times"])
            plt.title("Letter Completion Times")
            plt.xlabel("Letter Number")
            plt.ylabel("Time (seconds)")
            plt.grid(True, alpha=0.3)
            
            # Smoothness scores distribution
            if report["drawing_analysis"]["smoothness_scores"]:
                plt.subplot(2, 2, 2)
                plt.hist(report["drawing_analysis"]["smoothness_scores"], bins=20, alpha=0.7)
                plt.title("Drawing Smoothness Distribution")
                plt.xlabel("Smoothness Score")
                plt.ylabel("Frequency")
                plt.grid(True, alpha=0.3)
            
            # Letter-specific accuracy
            if report["drawing_analysis"]["letter_accuracy"]:
                plt.subplot(2, 2, 3)
                letters = list(report["drawing_analysis"]["letter_accuracy"].keys())
                accuracies = [np.mean(report["drawing_analysis"]["letter_accuracy"][letter]) 
                             for letter in letters]
                plt.bar(letters, accuracies)
                plt.title("Per-Letter Accuracy")
                plt.xlabel("Letter")
                plt.ylabel("Completion Percentage")
                plt.xticks(rotation=45)
                plt.grid(True, alpha=0.3)
            
            # Stroke count distribution
            if report["drawing_analysis"]["stroke_counts"]:
                plt.subplot(2, 2, 4)
                plt.hist(report["drawing_analysis"]["stroke_counts"], bins=15, alpha=0.7)
                plt.title("Stroke Count Distribution")
                plt.xlabel("Number of Strokes")
                plt.ylabel("Frequency")
                plt.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, "drawing_analysis.png"), dpi=300, bbox_inches='tight')
            plt.close()
        
        # Motor coordination visualization
        if report["coordination_analysis"]["accuracy_scores"]:
            plt.figure(figsize=(10, 6))
            
            plt.subplot(1, 2, 1)
            plt.plot(report["coordination_analysis"]["accuracy_scores"])
            plt.title("Movement Accuracy Over Time")
            plt.xlabel("Measurement Number")
            plt.ylabel("Accuracy Score")
            plt.grid(True, alpha=0.3)
            
            if report["coordination_analysis"]["lag_measurements"]:
                plt.subplot(1, 2, 2)
                plt.hist(report["coordination_analysis"]["lag_measurements"], bins=20, alpha=0.7)
                plt.title("Response Lag Distribution")
                plt.xlabel("Lag (seconds)")
                plt.ylabel("Frequency")
                plt.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, "coordination_analysis.png"), dpi=300, bbox_inches='tight')
            plt.close()
        
        # Postural control visualization
        if report["postural_analysis"]["reaction_times"]:
            plt.figure(figsize=(12, 8))
            
            # Reaction times
            plt.subplot(2, 2, 1)
            plt.plot(report["postural_analysis"]["reaction_times"])
            plt.title("Postural Response Times")
            plt.xlabel("Response Number")
            plt.ylabel("Reaction Time (seconds)")
            plt.grid(True, alpha=0.3)
            
            # Performance levels
            plt.subplot(2, 2, 2)
            levels = list(report["postural_analysis"]["performance_levels"].keys())
            counts = list(report["postural_analysis"]["performance_levels"].values())
            plt.pie(counts, labels=levels, autopct='%1.1f%%')
            plt.title("Performance Level Distribution")
            
            # Posture-specific accuracy
            if report["postural_analysis"]["posture_accuracy"]:
                plt.subplot(2, 2, 3)
                postures = list(report["postural_analysis"]["posture_accuracy"].keys())
                accuracies = [report["postural_analysis"]["posture_accuracy"][p]["accuracy_percentage"] 
                             for p in postures]
                plt.bar(postures, accuracies)
                plt.title("Posture-Specific Accuracy")
                plt.xlabel("Posture Type")
                plt.ylabel("Accuracy (%)")
                plt.grid(True, alpha=0.3)
            
            # Stability scores
            if report["postural_analysis"]["stability_scores"]:
                plt.subplot(2, 2, 4)
                plt.hist(report["postural_analysis"]["stability_scores"], bins=15, alpha=0.7)
                plt.title("Postural Stability Scores")
                plt.xlabel("Stability Score")
                plt.ylabel("Frequency")
                plt.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, "postural_analysis.png"), dpi=300, bbox_inches='tight')
            plt.close()
    
    def export_report(self, user_id: str, output_dir: str = None):
        """Export a comprehensive report for a user"""
        if output_dir is None:
            output_dir = f"reports_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate comprehensive report
        report = self.generate_comprehensive_report(user_id)
        if not report:
            print(f"Failed to generate report for user {user_id}")
            return False
        
        # Save JSON report
        with open(os.path.join(output_dir, "assessment_report.json"), 'w') as f:
            json.dump(report, f, indent=2)
        
        # Create visualizations
        self.create_visualizations(report, output_dir)
        
        # Create summary text report
        self.create_text_summary(report, os.path.join(output_dir, "summary_report.txt"))
        
        print(f"Report exported to: {output_dir}")
        return True
    
    def create_text_summary(self, report: Dict[str, Any], filename: str):
        """Create a human-readable text summary of the assessment"""
        with open(filename, 'w') as f:
            f.write("DISGRAPHIA ASSESSMENT REPORT\n")
            f.write("=" * 50 + "\n\n")
            
            f.write(f"User ID: {report['user_id']}\n")
            f.write(f"Analysis Date: {report['analysis_date']}\n")
            f.write(f"Sessions Analyzed: {report['sessions_analyzed']}\n\n")
            
            # Drawing Analysis
            f.write("DRAWING PATTERN ANALYSIS\n")
            f.write("-" * 30 + "\n")
            drawing = report["drawing_analysis"]
            f.write(f"Total Letters Attempted: {drawing['total_letters']}\n")
            if drawing.get("avg_completion_time"):
                f.write(f"Average Completion Time: {drawing['avg_completion_time']:.2f} seconds\n")
            if drawing.get("avg_smoothness"):
                f.write(f"Average Drawing Smoothness: {drawing['avg_smoothness']:.3f}\n")
            f.write("\n")

            # Letter Blaster Analysis
            f.write("LETTER BLASTER - VISUAL DISCRIMINATION\n")
            f.write("-" * 30 + "\n")
            blaster = report["letter_blaster_analysis"]
            f.write(f"Rounds Completed: {blaster['rounds_completed']}\n")
            f.write(f"Rounds Solved: {blaster['rounds_solved']}\n")
            if blaster.get("first_attempt_accuracy") is not None:
                f.write(f"First-attempt Accuracy: {blaster.get('first_attempt_accuracy', 0):.1f}%\n")
            if blaster.get("avg_reaction_time") is not None:
                f.write(f"Average Response Time: {blaster.get('avg_reaction_time', 0):.2f} seconds\n")
            f.write(f"Self-corrections: {blaster['self_corrections']}\n")
            if blaster["confusions"]:
                confusion_text = ", ".join(
                    f"{pair}: {count}" for pair, count in sorted(blaster["confusions"].items())
                )
                f.write(f"Letter Confusions (target/selected): {confusion_text}\n")
            f.write("\n")
            
            # Coordination Analysis
            f.write("MOTOR COORDINATION ANALYSIS\n")
            f.write("-" * 30 + "\n")
            coordination = report["coordination_analysis"]
            f.write(f"Sessions Played: {coordination['sessions_played']}\n")
            if coordination.get("avg_accuracy"):
                f.write(f"Average Movement Accuracy: {coordination['avg_accuracy']:.3f}\n")
            if coordination.get("avg_lag"):
                f.write(f"Average Response Lag: {coordination['avg_lag']:.2f} seconds\n")
            f.write("\n")
            
            # Postural Analysis
            f.write("POSTURAL CONTROL ANALYSIS\n")
            f.write("-" * 30 + "\n")
            postural = report["postural_analysis"]
            f.write(f"Total Letters Attempted: {postural['total_letters']}\n")
            f.write(f"Correct Responses: {postural['correct_responses']}\n")
            if postural.get("overall_accuracy"):
                f.write(f"Overall Accuracy: {postural['overall_accuracy']:.1f}%\n")
            if postural.get("avg_reaction_time"):
                f.write(f"Average Reaction Time: {postural['avg_reaction_time']:.2f} seconds\n")
            f.write("\n")
            
            # Risk Assessment
            f.write("RISK ASSESSMENT\n")
            f.write("-" * 30 + "\n")
            risk = report["risk_assessment"]
            f.write(f"Overall Risk Level: {risk['overall_risk_level'].upper()}\n\n")
            
            if risk["drawing_concerns"]:
                f.write("Drawing Concerns:\n")
                for concern in risk["drawing_concerns"]:
                    f.write(f"  • {concern}\n")
                f.write("\n")
            
            if risk["coordination_concerns"]:
                f.write("Coordination Concerns:\n")
                for concern in risk["coordination_concerns"]:
                    f.write(f"  • {concern}\n")
                f.write("\n")
            
            if risk["postural_concerns"]:
                f.write("Postural Concerns:\n")
                for concern in risk["postural_concerns"]:
                    f.write(f"  • {concern}\n")
                f.write("\n")
            
            f.write("RECOMMENDATIONS\n")
            f.write("-" * 30 + "\n")
            if risk['overall_risk_level'] == 'high':
                f.write("• Consider professional assessment by occupational therapist\n")
                f.write("• Implement targeted motor skill interventions\n")
                f.write("• Monitor progress with regular re-assessments\n")
            elif risk['overall_risk_level'] == 'medium':
                f.write("• Continue monitoring with regular assessments\n")
                f.write("• Consider additional practice activities\n")
                f.write("• Consult with educator about classroom accommodations\n")
            else:
                f.write("• Continue normal development monitoring\n")
                f.write("• Encourage continued practice and play-based learning\n")

def main():
    """Main function for command-line usage"""
    analyzer = DisgraphiaDataAnalyzer()
    
    # Simple command-line interface
    if not os.path.exists(analyzer.data_dir):
        print(f"Data directory '{analyzer.data_dir}' not found!")
        return
    
    # List available users
    users = [d for d in os.listdir(analyzer.data_dir) 
             if os.path.isdir(os.path.join(analyzer.data_dir, d))]
    
    if not users:
        print("No user data found!")
        return
    
    print("Available users:")
    for i, user in enumerate(users, 1):
        print(f"{i}. {user}")
    
    try:
        choice = int(input("\nSelect user number to analyze: ")) - 1
        if 0 <= choice < len(users):
            user_id = users[choice]
            print(f"\nAnalyzing data for user: {user_id}")
            
            success = analyzer.export_report(user_id)
            if success:
                print("Analysis complete! Check the generated report directory.")
            else:
                print("Analysis failed!")
        else:
            print("Invalid selection!")
            
    except ValueError:
        print("Invalid input!")
    except KeyboardInterrupt:
        print("\nAnalysis cancelled.")

if __name__ == "__main__":
    main() 
