
import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys
from datetime import datetime

class MinimalDisgraphiaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Disgraphia Detection Suite - Minimal Version")
        self.root.geometry("600x400")
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        ttk.Label(main_frame, text="Disgraphia Detection Suite", 
                 font=("Arial", 16, "bold")).grid(row=0, column=0, pady=(0,20))
        
        # User ID section
        user_frame = ttk.LabelFrame(main_frame, text="User Session", padding="10")
        user_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0,20))
        
        ttk.Label(user_frame, text="User ID:").grid(row=0, column=0, sticky=tk.W)
        self.user_id_var = tk.StringVar()
        ttk.Entry(user_frame, textvariable=self.user_id_var, width=30).grid(row=0, column=1, padx=(10,10))
        ttk.Button(user_frame, text="Generate ID", command=self.generate_user_id).grid(row=0, column=2)
        
        # Games section
        games_frame = ttk.LabelFrame(main_frame, text="Games", padding="10")
        games_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0,20))
        
        ttk.Label(games_frame, text="Games require full installation with Python dependencies.").grid(row=0, column=0)
        ttk.Label(games_frame, text="This is a minimal launcher version.").grid(row=1, column=0)
        
        # Status
        self.status_var = tk.StringVar()
        self.status_var.set("Minimal version - Use full Python installation for games")
        ttk.Label(main_frame, textvariable=self.status_var).grid(row=3, column=0)
        
    def generate_user_id(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        user_id = f"user_{timestamp}"
        self.user_id_var.set(user_id)
        self.status_var.set(f"Generated User ID: {user_id}")

def main():
    root = tk.Tk()
    app = MinimalDisgraphiaApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
