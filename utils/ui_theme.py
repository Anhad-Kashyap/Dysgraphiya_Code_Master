"""
UI Theme System for Dysgraphia Detection Suite
Provides consistent styling across all games and the main application
"""

import cv2
import tkinter as tk
from tkinter import ttk
import pygame
from typing import Tuple, Dict, Any

class DisgraphiaTheme:
    """Unified theme system for consistent UI across all components"""
    
    # Color Palette (Professional Medical/Educational Theme)
    COLORS = {
        # Primary Colors (BGR for OpenCV, RGB for tkinter/pygame)
        'primary_blue': {'bgr': (139, 69, 19), 'rgb': (19, 69, 139), 'hex': '#134589'},
        'primary_light': {'bgr': (255, 248, 240), 'rgb': (240, 248, 255), 'hex': '#F0F8FF'},
        'primary_dark': {'bgr': (85, 43, 12), 'rgb': (12, 43, 85), 'hex': '#0C2B55'},
        
        # Accent Colors
        'accent_green': {'bgr': (0, 150, 0), 'rgb': (0, 150, 0), 'hex': '#009600'},
        'accent_orange': {'bgr': (0, 140, 255), 'rgb': (255, 140, 0), 'hex': '#FF8C00'},
        'accent_red': {'bgr': (0, 0, 200), 'rgb': (200, 0, 0), 'hex': '#C80000'},
        
        # Feedback Colors
        'success': {'bgr': (0, 200, 0), 'rgb': (0, 200, 0), 'hex': '#00C800'},
        'warning': {'bgr': (0, 165, 255), 'rgb': (255, 165, 0), 'hex': '#FFA500'},
        'error': {'bgr': (0, 0, 220), 'rgb': (220, 0, 0), 'hex': '#DC0000'},
        'info': {'bgr': (255, 193, 7), 'rgb': (7, 193, 255), 'hex': '#07C1FF'},
        
        # Neutral Colors
        'white': {'bgr': (255, 255, 255), 'rgb': (255, 255, 255), 'hex': '#FFFFFF'},
        'light_gray': {'bgr': (240, 240, 240), 'rgb': (240, 240, 240), 'hex': '#F0F0F0'},
        'gray': {'bgr': (128, 128, 128), 'rgb': (128, 128, 128), 'hex': '#808080'},
        'dark_gray': {'bgr': (64, 64, 64), 'rgb': (64, 64, 64), 'hex': '#404040'},
        'black': {'bgr': (0, 0, 0), 'rgb': (0, 0, 0), 'hex': '#000000'},
        
        # Game-specific Colors
        'drawing': {'bgr': (0, 0, 0), 'rgb': (0, 0, 0), 'hex': '#000000'},
        'canvas': {'bgr': (255, 255, 255), 'rgb': (255, 255, 255), 'hex': '#FFFFFF'},
        'pose_good': {'bgr': (0, 180, 0), 'rgb': (0, 180, 0), 'hex': '#00B400'},
        'pose_fair': {'bgr': (0, 200, 255), 'rgb': (255, 200, 0), 'hex': '#FFC800'},
        'pose_poor': {'bgr': (0, 100, 255), 'rgb': (255, 100, 0), 'hex': '#FF6400'},
    }
    
    # Typography
    FONTS = {
        # OpenCV Fonts
        'cv2_font': cv2.FONT_HERSHEY_SIMPLEX,
        'cv2_font_bold': cv2.FONT_HERSHEY_DUPLEX,
        
        # Font Scales for OpenCV
        'cv2_title': {'scale': 3.0, 'thickness': 6},
        'cv2_large': {'scale': 2.0, 'thickness': 4},
        'cv2_medium': {'scale': 1.5, 'thickness': 3},
        'cv2_normal': {'scale': 1.0, 'thickness': 2},
        'cv2_small': {'scale': 0.8, 'thickness': 2},
        'cv2_letter': {'scale': 10.0, 'thickness': 20},
        'cv2_timer': {'scale': 2.0, 'thickness': 4},
        'cv2_feedback': {'scale': 1.5, 'thickness': 3},
        'cv2_instruction': {'scale': 1.0, 'thickness': 2},
        
        # Tkinter Fonts
        'tk_title': ('Segoe UI', 24, 'bold'),
        'tk_subtitle': ('Segoe UI', 16, 'normal'),
        'tk_heading': ('Segoe UI', 14, 'bold'),
        'tk_normal': ('Segoe UI', 11, 'normal'),
        'tk_small': ('Segoe UI', 9, 'normal'),
        'tk_button': ('Segoe UI', 12, 'bold'),
        
        # Pygame Fonts
        'pygame_title': {'name': 'Segoe UI', 'size': 32, 'bold': True},
        'pygame_large': {'name': 'Segoe UI', 'size': 24, 'bold': False},
        'pygame_medium': {'name': 'Segoe UI', 'size': 18, 'bold': False},
        'pygame_normal': {'name': 'Segoe UI', 'size': 14, 'bold': False},
        'pygame_small': {'name': 'Segoe UI', 'size': 12, 'bold': False},
    }
    
    # Layout and Spacing
    LAYOUT = {
        'padding_large': 30,
        'padding_medium': 20,
        'padding_small': 10,
        'margin_large': 25,
        'margin_medium': 15,
        'margin_small': 8,
        'border_radius': 8,
        'button_height': 40,
        'input_height': 35,
    }
    
    # Game-specific Settings
    GAME_SETTINGS = {
        'drawing_thickness': 5,
        'pose_circle_radius': 10,
        'feedback_display_time': 2.0,
        'animation_duration': 0.3,
    }

class OpenCVThemeHelper:
    """Helper class for applying theme to OpenCV windows"""
    
    @staticmethod
    def get_color(color_name: str, format: str = 'bgr') -> Tuple[int, int, int]:
        """Get color in specified format"""
        if color_name not in DisgraphiaTheme.COLORS:
            return DisgraphiaTheme.COLORS['black'][format]
        return DisgraphiaTheme.COLORS[color_name][format]
    
    @staticmethod
    def put_text_styled(img, text: str, position: Tuple[int, int], 
                       style: str = 'normal', color: str = 'black') -> None:
        """Put text with consistent styling"""
        font_info = DisgraphiaTheme.FONTS[f'cv2_{style}']
        color_bgr = OpenCVThemeHelper.get_color(color, 'bgr')
        
        cv2.putText(
            img, text, position, 
            DisgraphiaTheme.FONTS['cv2_font'],
            font_info['scale'], color_bgr, font_info['thickness'],
            lineType=cv2.LINE_AA
        )
    
    @staticmethod
    def create_header_panel(width: int, height: int = 100, 
                           title: str = "", subtitle: str = "") -> Any:
        """Create a consistent header panel"""
        panel = DisgraphiaTheme.COLORS['primary_light']['bgr']
        header = np.full((height, width, 3), panel, dtype=np.uint8)
        
        if title:
            title_pos = (20, 40)
            OpenCVThemeHelper.put_text_styled(
                header, title, title_pos, 'large', 'primary_dark'
            )
        
        if subtitle:
            subtitle_pos = (20, 70)
            OpenCVThemeHelper.put_text_styled(
                header, subtitle, subtitle_pos, 'normal', 'gray'
            )
        
        return header
    
    @staticmethod
    def create_feedback_panel(width: int, height: int, 
                             text: str, feedback_type: str = 'info') -> Any:
        """Create a consistent feedback panel"""
        import numpy as np
        
        # Map feedback types to colors
        color_map = {
            'success': 'success',
            'warning': 'warning', 
            'error': 'error',
            'info': 'info',
            'good': 'success',
            'fair': 'warning',
            'poor': 'error'
        }
        
        color_name = color_map.get(feedback_type, 'info')
        bg_color = DisgraphiaTheme.COLORS['white']['bgr']
        panel = np.full((height, width, 3), bg_color, dtype=np.uint8)
        
        # Add colored border
        border_color = OpenCVThemeHelper.get_color(color_name, 'bgr')
        cv2.rectangle(panel, (0, 0), (width-1, height-1), border_color, 3)
        
        # Add text
        text_pos = (20, height // 2 + 10)
        OpenCVThemeHelper.put_text_styled(
            panel, text, text_pos, 'feedback', color_name
        )
        
        return panel

class TkinterThemeHelper:
    """Helper class for applying theme to Tkinter windows"""
    
    @staticmethod
    def setup_styles() -> ttk.Style:
        """Setup consistent ttk styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure custom styles
        style.configure('Title.TLabel', 
                       font=DisgraphiaTheme.FONTS['tk_title'],
                       foreground=DisgraphiaTheme.COLORS['primary_dark']['hex'],
                       background=DisgraphiaTheme.COLORS['light_gray']['hex'])
        
        style.configure('Subtitle.TLabel',
                       font=DisgraphiaTheme.FONTS['tk_subtitle'],
                       foreground=DisgraphiaTheme.COLORS['gray']['hex'],
                       background=DisgraphiaTheme.COLORS['light_gray']['hex'])
        
        style.configure('Heading.TLabel',
                       font=DisgraphiaTheme.FONTS['tk_heading'],
                       foreground=DisgraphiaTheme.COLORS['primary_blue']['hex'],
                       background=DisgraphiaTheme.COLORS['light_gray']['hex'])
        
        style.configure('Game.TButton',
                       font=DisgraphiaTheme.FONTS['tk_button'],
                       padding=(DisgraphiaTheme.LAYOUT['padding_medium'],
                               DisgraphiaTheme.LAYOUT['padding_small']))
        
        style.configure('Primary.TButton',
                       font=DisgraphiaTheme.FONTS['tk_button'],
                       foreground=DisgraphiaTheme.COLORS['white']['hex'])
        
        style.map('Primary.TButton',
                 background=[('active', DisgraphiaTheme.COLORS['primary_blue']['hex']),
                           ('!active', DisgraphiaTheme.COLORS['primary_dark']['hex'])])
        
        style.configure('Info.TLabel',
                       font=DisgraphiaTheme.FONTS['tk_small'],
                       foreground=DisgraphiaTheme.COLORS['gray']['hex'],
                       background=DisgraphiaTheme.COLORS['light_gray']['hex'])
        
        return style
    
    @staticmethod
    def configure_window(window, title: str = "Dysgraphia Detection Suite"):
        """Configure window with consistent theme"""
        window.title(title)
        window.configure(bg=DisgraphiaTheme.COLORS['light_gray']['hex'])
        
        # Set window icon if available
        try:
            # You can add an icon file here
            pass
        except:
            pass

class PygameThemeHelper:
    """Helper class for applying theme to Pygame surfaces"""
    
    @staticmethod
    def get_color(color_name: str) -> Tuple[int, int, int]:
        """Get color in RGB format for pygame"""
        if color_name not in DisgraphiaTheme.COLORS:
            return DisgraphiaTheme.COLORS['black']['rgb']
        return DisgraphiaTheme.COLORS[color_name]['rgb']
    
    @staticmethod
    def get_font(style: str = 'normal'):
        """Get pygame font with consistent styling"""
        font_info = DisgraphiaTheme.FONTS[f'pygame_{style}']
        return pygame.font.SysFont(font_info['name'], font_info['size'], 
                                  bold=font_info['bold'])
    
    @staticmethod
    def create_text_surface(text: str, style: str = 'normal', 
                           color: str = 'black'):
        """Create text surface with consistent styling"""
        font = PygameThemeHelper.get_font(style)
        color_rgb = PygameThemeHelper.get_color(color)
        return font.render(text, True, color_rgb)

# Convenience functions for easy access
def get_color(color_name: str, format: str = 'bgr') -> Tuple[int, int, int]:
    """Get color in specified format"""
    return OpenCVThemeHelper.get_color(color_name, format)

def put_text_themed(img, text: str, position: Tuple[int, int], 
                   style: str = 'normal', color: str = 'black') -> None:
    """Put text with theme styling"""
    OpenCVThemeHelper.put_text_styled(img, text, position, style, color)

# Import numpy for OpenCV operations
import numpy as np 