# -*- mode: python ; coding: utf-8 -*-

"""
PyInstaller spec file for Disgraphia Detection Suite
This file configures how the executable is built
"""

import sys
from pathlib import Path

# Define paths
project_root = Path('.')
utils_path = project_root / 'utils'
games_path = project_root / 'games'

block_cipher = None

# Main analysis
a = Analysis(
    ['main_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        # Include the utils directory
        ('utils', 'utils'),
        # Include the games directory  
        ('games', 'games'),
        # Include config file
        ('config.json', '.'),
        # Include any data files if they exist
        ('data_collection', 'data_collection'),
    ],
    hiddenimports=[
        # Core dependencies
        'cv2',
        'mediapipe',
        'numpy',
        'pygame', 
        'pandas',
        'matplotlib',
        'seaborn',
        'scipy',
        'scikit-learn',
        'plotly',
        
        # MediaPipe dependencies
        'mediapipe.solutions',
        'mediapipe.solutions.hands',
        'mediapipe.solutions.pose',
        'mediapipe.solutions.drawing_utils',
        'mediapipe.solutions.drawing_styles',
        
        # OpenCV dependencies
        'cv2.data',
        
        # Tkinter and GUI dependencies
        'tkinter',
        'tkinter.ttk',
        'tkinter.messagebox',
        'tkinter.simpledialog',
        'tkinter.filedialog',
        
        # Threading and subprocess
        'threading',
        'subprocess',
        
        # Utils modules
        'utils.ui_theme',
        'utils.data_analyzer', 
        'utils.data_collector',
        
        # Games modules
        'games.Game1_Refined',
        'games.Game2_Refined', 
        'games.Game3_Refined',
        'games.Game4_LetterBlaster',
        'games.letter_blaster_core',
        'utils.hand_pointer',
        
        # Data analysis
        'matplotlib.backends.backend_tkagg',
        'pandas._libs.tslibs.timedeltas',
        'pandas._libs.tslibs.nattype',
        'pandas._libs.tslibs.np_datetime',
        'pandas._libs.tslibs.offsets',
        'pandas._libs.tslibs.resolution',
        
        # Plotting backends
        'matplotlib.backends.backend_pdf',
        'matplotlib.backends.backend_svg',
        'seaborn.distributions',
        'seaborn.regression',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude unnecessary modules to reduce size
        'test',
        'unittest',
        'doctest',
        'pdb',
        'pydoc',
        'difflib',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Remove duplicate entries
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Create executable
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='DisgraphiaDetectionSuite',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to False for GUI application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon file path here if you have one: 'icon.ico'
) 
