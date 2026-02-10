"""
Color themes for the UI
"""
from dataclasses import dataclass
from typing import Tuple

@dataclass
class Theme:
    """UI theme with color scheme"""
    name: str
    background: Tuple[int, int, int]
    surface: Tuple[int, int, int]
    primary: Tuple[int, int, int]
    secondary: Tuple[int, int, int]
    accent: Tuple[int, int, int]
    text: Tuple[int, int, int]
    text_secondary: Tuple[int, int, int]
    success: Tuple[int, int, int]
    warning: Tuple[int, int, int]
    error: Tuple[int, int, int]
    border_radius: int
    font_name: str

class ThemeManager:
    """Manages UI themes"""
    
    # Predefined themes
    RETRO_PURPLE = Theme(
        name="Retro Purple",
        background=(20, 20, 40),     # Dark blue-purple
        surface=(40, 40, 60),        # Slightly lighter
        primary=(138, 43, 226),      # Purple
        secondary=(255, 215, 0),     # Gold
        accent=(0, 255, 255),        # Cyan
        text=(255, 255, 255),        # White
        text_secondary=(200, 200, 200),  # Light gray
        success=(0, 255, 128),       # Green
        warning=(255, 215, 0),       # Yellow
        error=(255, 50, 50),         # Red
        border_radius=8,
        font_name=None  # Use default
    )
    
    DARK_MODE = Theme(
        name="Dark Mode",
        background=(18, 18, 18),
        surface=(30, 30, 30),
        primary=(0, 122, 255),
        secondary=(255, 149, 0),
        accent=(88, 86, 214),
        text=(255, 255, 255),
        text_secondary=(142, 142, 147),
        success=(52, 199, 89),
        warning=(255, 204, 0),
        error=(255, 59, 48),
        border_radius=12,
        font_name=None
    )
    
    GAMEBOY = Theme(
        name="GameBoy",
        background=(15, 56, 15),     # Dark green
        surface=(48, 98, 48),        # Medium green
        primary=(139, 172, 15),      # Light green
        secondary=(155, 188, 15),    # Yellow-green
        accent=(255, 255, 255),      # White
        text=(155, 188, 15),
        text_secondary=(48, 98, 48),
        success=(15, 56, 15),
        warning=(155, 188, 15),
        error=(139, 172, 15),
        border_radius=0,             # Square corners for retro look
        font_name=None
    )
    
    CYBERPUNK = Theme(
        name="Cyberpunk",
        background=(0, 0, 20),
        surface=(20, 0, 40),
        primary=(255, 0, 255),       # Magenta
        secondary=(0, 255, 255),     # Cyan
        accent=(255, 255, 0),        # Yellow
        text=(255, 255, 255),
        text_secondary=(180, 180, 255),
        success=(0, 255, 0),
        warning=(255, 165, 0),
        error=(255, 0, 0),
        border_radius=4,
        font_name=None
    )
    
    def __init__(self):
        self.current_theme = self.RETRO_PURPLE
        self.available_themes = {
            'retro': self.RETRO_PURPLE,
            'dark': self.DARK_MODE,
            'gameboy': self.GAMEBOY,
            'cyberpunk': self.CYBERPUNK
        }
    
    def set_theme(self, theme_name: str):
        """Set current theme by name"""
        if theme_name in self.available_themes:
            self.current_theme = self.available_themes[theme_name]
            return True
        return False
    
    def get_theme(self, theme_name: str = None) -> Theme:
        """Get theme by name or current theme"""
        if theme_name and theme_name in self.available_themes:
            return self.available_themes[theme_name]
        return self.current_theme
    
    def get_theme_names(self) -> list:
        """Get list of available theme names"""
        return list(self.available_themes.keys())
    
    def create_custom_theme(self, name: str, **kwargs) -> Theme:
        """Create a custom theme"""
        # Start with current theme as base
        base_theme = self.current_theme
        
        # Update with provided values
        theme_dict = base_theme.__dict__.copy()
        theme_dict.update(kwargs)
        theme_dict['name'] = name
        
        return Theme(**theme_dict)
    
    def add_theme(self, theme: Theme):
        """Add a custom theme"""
        self.available_themes[theme.name.lower()] = theme
    
    def apply_to_component(self, component, theme: Theme = None):
        """Apply theme colors to a UI component"""
        if theme is None:
            theme = self.current_theme
        
        # This would need to be implemented based on your component structure
        # For example, if you have a Button class:
        if hasattr(component, 'set_colors'):
            component.set_colors(
                normal=theme.surface,
                hover=theme.primary,
                pressed=theme.accent
            )
        
        return component