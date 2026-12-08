#!/usr/bin/env python3
"""
Dysgraphia Detection Suite - Main Application
A comprehensive tool for assessing fine motor skills and potential disgraphia indicators in toddlers
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import subprocess
import sys
import os
from datetime import datetime
import threading

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

# Import theme system
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from utils.ui_theme import TkinterThemeHelper, DisgraphiaTheme

class DisgraphiaAssessmentApp:
    def __init__(self, root):
        self.root = root
         
        # Apply theme configuration
        TkinterThemeHelper.configure_window(self.root, "Dysgraphia Detection Suite")
        # Keep the launcher inside the usable desktop area, including on 768px-high screens.
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = min(1500, max(1000, screen_width - 80))
        window_height = min(720, max(620, screen_height - 120))
        self.root.geometry(f"{window_width}x{window_height}")
        self.root.minsize(1000, 620)
        
        # Configure style with theme system
        self.style = TkinterThemeHelper.setup_styles()
        
        # Create main interface
        self.create_widgets()
        
        # Current user session
        self.current_user_id = None
        
    def setup_additional_styles(self):
        """Configure additional custom styles beyond the theme defaults"""
        # Add any app-specific style customizations here
        self.style.configure('GameIcon.TLabel', 
                           font=('Segoe UI Emoji', 24, 'normal'),
                           foreground=DisgraphiaTheme.COLORS['primary_blue']['hex'],
                           background=DisgraphiaTheme.COLORS['light_gray']['hex'])
        
        self.style.configure('GameTitle.TLabel',
                           font=('Segoe UI', 12, 'bold'),
                           foreground=DisgraphiaTheme.COLORS['primary_dark']['hex'],
                           background=DisgraphiaTheme.COLORS['light_gray']['hex'])

        self.style.configure('Compact.TButton',
                           font=('Segoe UI', 10, 'bold'),
                           padding=(12, 5))
    
    def create_widgets(self):
        """Create the main interface widgets"""
        from tkinter import filedialog
        self.setup_additional_styles()

        padding = 12
        main_frame = ttk.Frame(self.root, padding=padding)
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)

        title_label = ttk.Label(main_frame, text="Dysgraphia Detection Suite", style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 3))

        subtitle_label = ttk.Label(main_frame, 
                                  text="Assessment Tools for Fine Motor Skills & Writing Difficulties",
                                  style='Subtitle.TLabel')
        subtitle_label.grid(row=1, column=0, columnspan=3, pady=(0, 10))

        user_frame = ttk.LabelFrame(main_frame, text="User Session", 
                                   padding=8)
        user_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), 
                       pady=(0, 8))
        user_frame.columnconfigure(1, weight=1)

        ttk.Label(user_frame, text="User ID:", style='Heading.TLabel').grid(
            row=0, column=0, sticky=tk.W, padx=(0, DisgraphiaTheme.LAYOUT['margin_small']))
        self.user_id_var = tk.StringVar()
        self.user_id_var = tk.StringVar()

        self.user_id_var.trace('w', self.on_user_id_change)  # Track changes to user ID field
        self.user_entry = ttk.Entry(user_frame, textvariable=self.user_id_var, width=30)
        self.user_entry = ttk.Entry(user_frame, textvariable=self.user_id_var, width=30)
        self.user_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), 
                           padx=(0, DisgraphiaTheme.LAYOUT['margin_small']))

        ttk.Button(user_frame, text="Generate ID", style='Primary.TButton',
                  command=self.generate_user_id).grid(row=0, column=2)

        # ESP32 Configuration Section
        esp32_frame = ttk.LabelFrame(main_frame, text="ESP32-S3 Configuration (Optional)", 
                                   padding=8)
        esp32_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), 
                       pady=(0, 8))
        esp32_frame.columnconfigure(1, weight=1)

        ttk.Label(esp32_frame, text="ESP32 IP Address:", style='Heading.TLabel').grid(
            row=0, column=0, sticky=tk.W, padx=(0, DisgraphiaTheme.LAYOUT['margin_small']))
        
        self.esp32_ip_var = tk.StringVar(value="")  # Leave blank unless ESP32 is being used
        self.esp32_entry = ttk.Entry(esp32_frame, textvariable=self.esp32_ip_var, width=20)
        self.esp32_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), 
                            padx=(0, DisgraphiaTheme.LAYOUT['margin_small']))
        
        ttk.Label(esp32_frame, text="Port:", style='Heading.TLabel').grid(
            row=0, column=2, sticky=tk.W, padx=(DisgraphiaTheme.LAYOUT['margin_small'], 0))
        
        self.esp32_port_var = tk.StringVar(value="8080")  # Default port
        self.esp32_port_entry = ttk.Entry(esp32_frame, textvariable=self.esp32_port_var, width=10)
        self.esp32_port_entry.grid(row=0, column=3, sticky=(tk.W, tk.E), 
                                 padx=(DisgraphiaTheme.LAYOUT['margin_small'], 0))
        
        # Keep connection status and action on the same compact row.
        self.esp32_status_var = tk.StringVar(value="ESP32: Not connected")
        ttk.Label(esp32_frame, textvariable=self.esp32_status_var, style='Info.TLabel').grid(
            row=0, column=4, padx=(12, 8), sticky=tk.W)

        ttk.Button(esp32_frame, text="Test Connection", style='Compact.TButton',
                  command=self.test_esp32_connection).grid(row=0, column=5, sticky=tk.E)

        games_frame = ttk.LabelFrame(main_frame, text="Assessment Games", 
                                   padding=8)
        games_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), 
                        pady=(0, 8))
        games_frame.columnconfigure(0, weight=1)
        games_frame.columnconfigure(1, weight=1)
        games_frame.columnconfigure(2, weight=1)
        games_frame.columnconfigure(3, weight=1)
        games_frame.rowconfigure(0, weight=1)

        # Game 1: Character Drawing
        self.create_game_section(games_frame, 0, 0,
                               "Game 1: Character Drawing",
                               "Draw letters shown on screen\nTracks drawing patterns and motor control\nESP32: Enhanced tracking",
                               "🖊️", self.launch_game1)

        # Game 2: Action Mirroring (with video file option)
        game2_frame = ttk.Frame(games_frame, padding=8)
        game2_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=6, pady=3)

        title_frame2 = ttk.Frame(game2_frame)
        title_frame2.pack(fill=tk.X, pady=(0, DisgraphiaTheme.LAYOUT['margin_small']))
        ttk.Label(title_frame2, text="🤾", style='GameIcon.TLabel').pack()
        ttk.Label(title_frame2, text="Game 2: Action Mirroring", style='GameTitle.TLabel').pack()
        ttk.Label(game2_frame, text="Record movements, then mirror them\nAssesses coordination and timing", style='Info.TLabel',
                 justify=tk.CENTER, wraplength=240).pack(pady=(0, 4))

        # Video file selection for Game 2
        self.tutor_video_path_var = tk.StringVar()
        video_frame = ttk.Frame(game2_frame)
        video_frame.pack(pady=(0, 4))
        ttk.Label(video_frame, text="Tutor Video (optional):", style='Info.TLabel').pack(side=tk.LEFT)
        video_entry = ttk.Entry(video_frame, textvariable=self.tutor_video_path_var, width=18)
        video_entry.pack(side=tk.LEFT, padx=(5, 0))
        def browse_video():
            path = filedialog.askopenfilename(filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")])
            if path:
                self.tutor_video_path_var.set(path)
        ttk.Button(video_frame, text="Browse", command=browse_video, style='Compact.TButton').pack(side=tk.LEFT, padx=(5, 0))

        ttk.Button(game2_frame, text="Launch Game", style='Compact.TButton',
                  command=self.launch_game2).pack()

        # Game 3: Posture Recognition
        self.create_game_section(games_frame, 0, 2,
                               "Game 3: Posture Alphabet",
                               "Perform postures for different letters\nTests motor planning and execution", 
                               "🧘", self.launch_game3)

        # Game 4: Letter Blaster
        self.create_game_section(games_frame, 0, 3,
                               "Game 4: Letter Blaster",
                               "Point and shoot b/d/p/q targets\nTests visual letter discrimination",
                               "🎯", self.launch_game4)

        # Data analysis section
        analysis_frame = ttk.LabelFrame(main_frame, text="Data Analysis", 
                                      padding=8)
        analysis_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), 
                          pady=(0, 6))

        ttk.Button(analysis_frame, text="View Data Reports", style='Compact.TButton',
                  command=self.open_data_reports).pack(side=tk.LEFT, 
                  padx=(0, DisgraphiaTheme.LAYOUT['margin_small']))
        ttk.Button(analysis_frame, text="Export Data", style='Compact.TButton',
                  command=self.export_data).pack(side=tk.LEFT, 
                  padx=(0, DisgraphiaTheme.LAYOUT['margin_small']))

        self.status_var = tk.StringVar()
        self.status_var.set("Ready - Select a user ID and choose a game to begin assessment")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, style='Info.TLabel')
        status_bar.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), 
                       pady=(3, 0))
    
    def create_game_section(self, parent, row, column, title, description, icon, command):
        """Create a game section with button and description"""
        game_frame = ttk.Frame(parent, padding=8)
        game_frame.grid(row=row, column=column, sticky=(tk.W, tk.E, tk.N, tk.S),
                       padx=6, pady=3)
        
        # Icon and title
        title_frame = ttk.Frame(game_frame)
        title_frame.pack(fill=tk.X, pady=(0, 2))
        
        ttk.Label(title_frame, text=icon, style='GameIcon.TLabel').pack()
        ttk.Label(title_frame, text=title, style='GameTitle.TLabel').pack()
        
        # Description
        ttk.Label(game_frame, text=description, style='Info.TLabel',
                 justify=tk.CENTER, wraplength=240).pack(pady=(0, 4))
        
        # Launch button
        ttk.Button(game_frame, text="Launch Game", style='Compact.TButton',
                  command=command).pack()
    
    def generate_user_id(self):
        """Generate a unique user ID only if field is empty or contains auto-generated ID"""
        current_text = self.user_id_var.get().strip()
    
    # Only generate if field is empty or contains an auto-generated "user_" ID
        if not current_text or current_text.startswith("user_"):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            user_id = f"user_{timestamp}"
            self.user_id_var.set(user_id)
            self.status_var.set(f"Generated User ID: {user_id}")
        else:
            # User has manually entered a name like "harshit"
            messagebox.showinfo("Manual Entry Detected", 
                          f"You've manually entered: '{current_text}'\n\n"
                          f"To generate a new ID, please clear the field first.")

    def on_user_id_change(self, *args):
        """Prevent generate ID from overwriting manual entries"""
        current_text = self.user_id_var.get()
        if current_text and not current_text.startswith("user_"):
        # User has manually entered an ID like "harshit", show warning if they try to generate
            self.status_var.set(f"Using manual ID: {current_text}. Clear field to generate new ID.")    
    
    def get_user_id(self):
        """Get the current user ID or prompt for one"""
        user_id = self.user_id_var.get().strip()
        if not user_id:
            messagebox.showwarning("User ID Required", 
                                 "Please enter a User ID or generate one before starting a game.")
            return None
        return user_id
    
    def get_esp32_config(self):
        """Get ESP32 configuration if provided"""
        esp32_ip = self.esp32_ip_var.get().strip()
        esp32_port = self.esp32_port_var.get().strip()
        
        if not esp32_ip:
            return None, None
            
        # Validate IP format (basic validation)
        if not self.is_valid_ip(esp32_ip):
            messagebox.showwarning("Invalid IP", 
                                 "Please enter a valid IP address for ESP32 or leave blank to disable.")
            return None, None
            
        # Validate port
        try:
            port = int(esp32_port)
            if port < 1 or port > 65535:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid Port", 
                                 "Please enter a valid port number (1-65535).")
            return None, None
            
        return esp32_ip, port
    
    def is_valid_ip(self, ip):
        """Basic IP address validation"""
        parts = ip.split('.')
        if len(parts) != 4:
            return False
        for part in parts:
            try:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            except ValueError:
                return False
        return True
    
    def test_esp32_connection(self):
        """Test connection to ESP32"""
        esp32_ip, esp32_port = self.get_esp32_config()
        
        if not esp32_ip:
            self.esp32_status_var.set("ESP32: No IP configured")
            return
            
        def test_connection():
            import socket
            try:
                self.root.after(0, lambda: self.esp32_status_var.set(f"ESP32: Testing connection to {esp32_ip}..."))
                
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5)
                result = sock.connect_ex((esp32_ip, esp32_port))
                sock.close()
                
                if result == 0:
                    self.root.after(0, lambda: self.esp32_status_var.set(f"ESP32: Connected to {esp32_ip}"))
                    self.root.after(0, lambda: self.status_var.set(f"ESP32 connection successful to {esp32_ip}"))
                else:
                    self.root.after(0, lambda: self.esp32_status_var.set(f"ESP32: Connection failed to {esp32_ip}"))
                    self.root.after(0, lambda: messagebox.showwarning("Connection Failed", 
                                                                     f"Could not connect to ESP32 at {esp32_ip}:{esp32_port}"))
            except Exception as e:
                self.root.after(0, lambda: self.esp32_status_var.set(f"ESP32: Connection error"))
                self.root.after(0, lambda: messagebox.showerror("Connection Error", 
                                                              f"Error testing ESP32 connection:\n{str(e)}"))
        
        # Run connection test in separate thread
        thread = threading.Thread(target=test_connection, daemon=True)
        thread.start()
    
    def launch_game1(self):
        """Launch Game 1: Character Drawing with ESP32 support"""
        user_id = self.get_user_id()
        if not user_id:
            return
            
        esp32_ip, esp32_port = self.get_esp32_config()
        
        self.status_var.set("Launching Character Drawing Game...")
        self.run_game_subprocess("games/Game1_Refined.py", user_id, 
                               esp32_ip=esp32_ip, esp32_port=esp32_port)
    
    def launch_game2(self):
        """Launch Game 2: Action Mirroring (with optional tutor video)"""
        user_id = self.get_user_id()
        if not user_id:
            return

        tutor_video = self.tutor_video_path_var.get().strip()
        esp32_ip, esp32_port = self.get_esp32_config()
        
        self.status_var.set("Launching Action Mirroring Game...")
        self.run_game_subprocess("games/Game2_Refined.py", user_id, 
                               tutor_video=tutor_video,
                               esp32_ip=esp32_ip, esp32_port=esp32_port)
    
    def launch_game3(self):
        """Launch Game 3: Posture Recognition"""
        user_id = self.get_user_id()
        if not user_id:
            return
        
        esp32_ip, esp32_port = self.get_esp32_config()
            
        self.status_var.set("Launching Posture Alphabet Game...")
        self.run_game_subprocess("games/Game3_Refined.py", user_id,
                               esp32_ip=esp32_ip, esp32_port=esp32_port)

    def launch_game4(self):
        """Launch Game 4: Letter Blaster."""
        user_id = self.get_user_id()
        if not user_id:
            return
        self.status_var.set("Launching Letter Blaster...")
        self.run_game_subprocess("games/Game4_LetterBlaster.py", user_id)
    
    def run_game_subprocess(self, game_file, user_id, tutor_video=None, esp32_ip=None, esp32_port=None):
        """Run a game in a subprocess with ESP32 support"""
        def run_game():
            try:
                # Always resolve game_file relative to this script's directory
                base_dir = os.path.dirname(os.path.abspath(__file__))
                rel_game_file = os.path.join(base_dir, game_file)
                # Check if file exists
                if not os.path.exists(rel_game_file):
                    self.root.after(0, lambda: messagebox.showerror(
                        "File Not Found", f"Game file '{rel_game_file}' not found."))
                    return

                # Build command
                cmd = [sys.executable, rel_game_file, "--user_id", user_id]
                
                # Add ESP32 parameters if provided
                if esp32_ip:
                    cmd += ["--esp32_host", esp32_ip]
                    if esp32_port:
                        cmd += ["--esp32_port", str(esp32_port)]
                
                # Add tutor video for Game 2
                if tutor_video and game_file.endswith("Game2_Refined.py"):
                    cmd += ["--tutor_video", tutor_video]

                process = subprocess.Popen(cmd)
                process.wait()

                if process.returncode == 0:
                    self.root.after(0, lambda: self.status_var.set(
                        f"Game completed successfully for user {user_id}"))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Game Error", f"Game exited with code {process.returncode}"))

            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Launch Error", f"Failed to launch game:\n{str(e)}"))

        # Run in separate thread to avoid blocking UI
        thread = threading.Thread(target=run_game, daemon=True)
        thread.start()
    
    def open_data_reports(self):
        """Open the data collection folder (relative to script location)"""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        data_folder = os.path.join(base_dir, "data_collection")
        if os.path.exists(data_folder):
            if sys.platform == "win32":
                os.startfile(data_folder)
            elif sys.platform == "darwin":  # macOS
                subprocess.Popen(["open", data_folder])
            else:  # Linux
                subprocess.Popen(["xdg-open", data_folder])
        else:
            messagebox.showinfo("No Data", "No data collection folder found. Run some games first!")
    
    def export_data(self):
        """Export data in various formats"""
        try:
            # This would launch a data analysis script
            subprocess.Popen([sys.executable, "utils/data_analyzer.py"])
            self.status_var.set("Data analysis tool launched")
        except FileNotFoundError:
            messagebox.showinfo("Export Tool", 
                               "Data analysis tool not found. Check data_collection folder manually.")
    
    def on_closing(self):
        """Handle application closing"""
        if messagebox.askokcancel("Quit", "Do you want to quit the Dysgraphia Assessment Suite?"):
            self.root.destroy()

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = ['cv2', 'mediapipe', 'numpy', 'pygame']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        error_msg = f"Missing required packages: {', '.join(missing_packages)}\n"
        error_msg += "Please install them using: pip install -r requirements.txt"
        messagebox.showerror("Missing Dependencies", error_msg)
        return False
    
    return True

def run_legacy_app():
    """Run the original Tkinter launcher when explicitly requested."""
    # Check dependencies first
    if not check_dependencies():
        return
    
    # Create and run the application
    root = tk.Tk()
    app = DisgraphiaAssessmentApp(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Center the window
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
    y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
    root.geometry(f"+{x}+{y}")
    
    # Start the application
    root.mainloop()

def main():
    """Launch the React interface in a native desktop window by default."""
    if "--legacy" in sys.argv:
        run_legacy_app()
        return

    try:
        import webview
        from desktop_bridge import DesktopBridge
    except ImportError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Dashboard dependency missing",
            "The modern interface requires pywebview.\n\n"
            "Install project dependencies with:\n"
            "python -m pip install -r requirements.txt",
        )
        root.destroy()
        return

    frontend_index = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "dist", "index.html")
    if not os.path.exists(frontend_index):
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Dashboard build missing",
            "Build the React dashboard first:\n\n"
            "cd frontend\n"
            "npm install\n"
            "npm run build",
        )
        root.destroy()
        return

    bridge = DesktopBridge()
    window = webview.create_window(
        "Dysgraphia Detection Suite",
        frontend_index,
        js_api=bridge,
        width=1440,
        height=820,
        min_size=(1000, 650),
        background_color="#F4F6FB",
    )
    bridge.bind_window(window)
    try:
        webview.start(debug=False)
    finally:
        bridge.close()

if __name__ == "__main__":
    main()
