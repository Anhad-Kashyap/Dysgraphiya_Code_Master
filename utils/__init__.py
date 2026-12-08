"""
Utilities Package for Disgraphia Detection Suite

This package contains utility modules:
- data_collector: Comprehensive data collection system
- data_analyzer: Analysis and reporting tools
"""

__version__ = "1.0.0"
__author__ = "Disgraphia Detection Suite"

# Import utilities for easy access
try:
    from .data_collector import DisgraphiaDataCollector
    from .data_analyzer import DisgraphiaDataAnalyzer
    from .ui_theme import (
        DisgraphiaTheme, 
        OpenCVThemeHelper, 
        TkinterThemeHelper, 
        PygameThemeHelper,
        get_color,
        put_text_themed
    )
    
    __all__ = [
        'DisgraphiaDataCollector',
        'DisgraphiaDataAnalyzer',
        'DisgraphiaTheme',
        'OpenCVThemeHelper',
        'TkinterThemeHelper', 
        'PygameThemeHelper',
        'get_color',
        'put_text_themed'
    ]
except ImportError:
    # In case of import issues during development
    __all__ = [] 