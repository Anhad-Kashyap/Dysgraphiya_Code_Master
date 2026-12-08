"""
Games Package for Disgraphia Detection Suite

This package contains all the refined assessment games:
- Game1_Refined: Character Drawing Game
- Game2_Refined: Action Mirroring Game  
- Game3_Refined: Posture Alphabet Game
- Game4_LetterBlaster: Letter discrimination game
"""

__version__ = "1.0.0"
__author__ = "Disgraphia Detection Suite"

# Import all games for easy access
try:
    from .Game1_Refined import CharacterDrawingGame
    from .Game2_Refined import ActionMirroringGame
    from .Game3_Refined import PostureAlphabetGame
    from .Game4_LetterBlaster import LetterBlasterGame
    
    __all__ = [
        'CharacterDrawingGame',
        'ActionMirroringGame', 
        'PostureAlphabetGame',
        'LetterBlasterGame'
    ]
except ImportError:
    # In case of import issues during development
    __all__ = [] 
