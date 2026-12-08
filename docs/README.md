# Disgraphia Detection Suite

A comprehensive computer vision-based assessment tool for detecting potential disgraphia (writing difficulties) in toddlers through interactive games that analyze fine motor skills, coordination, and motor planning abilities.

## 📁 Project Structure

```
Disgraphia_Detection_Suite/
├── 📁 games/                    # Assessment games
│   ├── Game1_Refined.py         # Character Drawing Game
│   ├── Game2_Refined.py         # Action Mirroring Game
│   ├── Game3_Refined.py         # Posture Alphabet Game
│   ├── Game4_LetterBlaster.py   # Point-and-shoot letter discrimination
│   └── __init__.py              # Package initialization
│
├── 📁 utils/                    # Utility modules
│   ├── data_collector.py        # Data collection system
│   ├── data_analyzer.py         # Analysis and reporting
│   └── __init__.py              # Package initialization
│
├── 📁 scripts/                  # Helper scripts
│   └── run_app.bat              # Windows launcher
│
├── 📁 docs/                     # Documentation
│   └── README.md                # This file
│
├── 📁 test/                     # Original code (for reference)
│   ├── Game1.py                 # Original Game 1
│   ├── Game2.py                 # Original Game 2
│   └── Game3.py                 # Original Game 3
│
├── 📁 data_collection/          # Generated during runtime
│   └── user_data/               # User session data
│
├── main_app.py                  # Main GUI application
├── setup.py                     # Installation script
├── requirements.txt             # Python dependencies
└── config.json                  # Configuration settings
```

## 🎯 Overview

This suite consists of four interactive games that collect data on motor control, writing readiness, and visual letter discrimination:

1. **Game 1: Character Drawing** - Traces letters with finger tracking to analyze drawing patterns
2. **Game 2: Action Mirroring** - Records and mirrors movements to assess coordination
3. **Game 3: Posture Alphabet** - Uses body postures for letters to evaluate motor planning
4. **Game 4: Letter Blaster** - Uses fingertip aiming and a pinch trigger to test visual discrimination of b/d/p/q

## 🚀 Quick Start

### Installation

1. **Install dependencies:**
   ```bash
   python setup.py
   ```

2. **Launch the modern native React interface (recommended):**
   ```bash
   npm --prefix frontend install
   npm --prefix frontend run build
   python main_app.py
   ```

   On Windows, double-click `Launch_DisgraphiaDetectionSuite.bat`. React is
   displayed inside the desktop application window; no browser is opened.

3. **Or launch the legacy Tkinter application:**
   ```bash
   python main_app.py --legacy
   ```

   Or on Windows, double-click: `scripts/run_app.bat`

### Usage

1. **Generate or enter a User ID** for data tracking
2. **Select a game** to begin assessment
3. **Follow on-screen instructions** for each game
4. **View results** using the "View Data Reports" button

## 🎮 Game Details

### Game 1: Character Drawing (`games/Game1_Refined.py`)
**Purpose:** Analyze fine motor control and drawing patterns

- Letters appear on screen for user to trace with finger
- Records drawing strokes, timing, and smoothness
- 10 seconds per letter, cycles through A-Z
- **Controls:** Extend index finger to draw, 'C' to clear, ESC to quit

### Game 2: Action Mirroring (`games/Game2_Refined.py`)
**Purpose:** Assess motor coordination and timing

- First records 15-second tutor demonstration
- Then plays back recording for user to mirror
- Tracks pose matching accuracy and timing lag
- **Controls:** Follow instructions during recording, mirror during playback

### Game 3: Posture Alphabet (`games/Game3_Refined.py`)
**Purpose:** Evaluate motor planning and execution

- Shows letters with corresponding posture instructions
- User performs jump/stand/crouch based on letter height
- 8 seconds per letter with real-time feedback
- **Posture Rules:**
  - **Tall letters** (T, L, H, B, N, D) → Jump
  - **Medium letters** (A, C, O, E, R, M) → Stand  
  - **Low letters** (G, Y, U, I, S, P) → Crouch

### Game 4: Letter Blaster (`games/Game4_LetterBlaster.py`)
**Purpose:** Measure visual letter discrimination and response patterns

- Shows moving `b`, `d`, `p`, and `q` targets
- Uses the index fingertip as a crosshair
- Thumb-to-index pinch fires a shot
- Automatically falls back to mouse aiming and clicking
- Records first-attempt accuracy, response time, missed shots, self-corrections, and letter confusions
- **Controls:** SPACE to begin, pinch or left-click to shoot, ESC to quit

## 📊 Data Collection & Analysis

### Data Collection (`utils/data_collector.py`)
- Comprehensive tracking of all user interactions
- Real-time performance metrics
- Automated analysis of motor patterns
- Stores data locally in `data_collection/` folder

### Data Analysis (`utils/data_analyzer.py`)
- Generates detailed assessment reports
- Creates visualizations and charts
- Calculates risk indicators for disgraphia
- Exports professional reports with recommendations

### Run Analysis
```bash
python utils/data_analyzer.py
```

## ⚙️ Configuration

Customize game parameters in `config.json`:
- Game durations and thresholds
- Display settings and colors
- Analysis parameters
- Camera settings

## 📋 Requirements

### System Requirements
- Python 3.8 or higher
- Webcam for motion tracking
- Windows 10/11, macOS 10.14+, or Linux Ubuntu 18.04+
- Minimum 4GB RAM, 8GB recommended

### Python Dependencies
- `opencv-python>=4.8.0` - Computer vision
- `mediapipe>=0.10.0` - Hand and pose tracking
- `numpy>=1.24.0` - Numerical computations
- `pygame>=2.5.0` - Game 2 interface
- `pandas>=2.0.0` - Data analysis
- `matplotlib>=3.7.0` - Visualization

## 🛠️ Development

### Adding New Games
1. Create new game file in `games/` folder
2. Inherit from appropriate base class
3. Implement required data collection hooks
4. Update `games/__init__.py`
5. Add launcher button in `main_app.py`

### Adding New Analysis
1. Extend `DisgraphiaDataAnalyzer` in `utils/data_analyzer.py`
2. Add new metrics to data collection
3. Update report generation
4. Add visualization components

## 🔒 Privacy & Ethics

- **Local Storage:** All data stored locally
- **No Cloud Upload:** No external data transmission
- **User Control:** Complete control over data
- **Professional Use:** Supplement professional assessment

## 📈 Generated Reports

The analysis tool creates:
1. **JSON Report** - Raw data and metrics
2. **Visual Analysis** - Charts and graphs
3. **Text Summary** - Human-readable assessment
4. **Recommendations** - Based on risk indicators

## 🛠️ Troubleshooting

### Common Issues

**Camera not detected:**
- Check camera connections and permissions
- Try different camera index in config.json

**Import errors:**
- Reinstall requirements: `pip install -r requirements.txt --force-reinstall`
- Check Python version compatibility

**Game performance issues:**
- Ensure good lighting conditions
- Close other applications
- Check system requirements

## 📞 Support

For technical issues:
1. Check troubleshooting section
2. Review game-specific controls
3. Verify dependencies and requirements
4. Check camera and system setup

## ⚠️ Disclaimer

This tool is for research and educational purposes. It is not a substitute for professional medical or educational assessment. Results should be interpreted by qualified professionals and used as supplementary information only.

## 📜 License

Educational and research use. Ensure appropriate ethical approval and consent when used with human subjects.

---

**Version:** 1.0.0  
**Last Updated:** December 2024 
