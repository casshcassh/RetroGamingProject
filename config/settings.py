# config/settings.py

import json
import os
from dataclasses import dataclass
from typing import Tuple

@dataclass
class Settings:
    """Global system settings"""
    
    # Display settings
    RESOLUTION: Tuple[int, int] = (800, 480)  # Common handheld display
    FULLSCREEN: bool = True
    TARGET_FPS: int = 60
    
    # Audio settings
    MASTER_VOLUME: float = 0.7
    MUSIC_VOLUME: float = 0.5
    SFX_VOLUME: float = 0.8
    
    # Game settings
    DIFFICULTY: str = "normal"
    LANGUAGE: str = "en"
    AUTOSAVE: bool = True
    AUTOSAVE_INTERVAL: int = 300  # seconds
    
    # Bluetooth settings
    DEVICE_NAME: str = "RetroGame"
    BLUETOOTH_TIMEOUT: int = 30  # seconds
    MAX_MESSAGE_SIZE: int = 1024  # bytes
    MAX_FILE_SIZE: int = 10485760  # 10MB
    
    # Performance settings
    ENABLE_VSYNC: bool = True
    REDUCE_EFFECTS_ON_LOW_FPS: bool = True
    FPS_WARNING_THRESHOLD: int = 45
    
    # Paths
    SAVE_PATH: str = "saves/"
    ASSET_PATH: str = "assets/"
    LOG_PATH: str = "logs/"
    
    @classmethod
    def load_from_file(cls, filename="config.json"):
        """Load settings from JSON file"""
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                data = json.load(f)
                return cls(**data)
        return cls()
    
    def save_to_file(self, filename="config.json"):
        """Save settings to JSON file"""
        data = {k: v for k, v in self.__dict__.items() if not k.startswith('_')}
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

# Create global instance
settings = Settings.load_from_file()