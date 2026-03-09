# hardware/__init__.py

"""
Hardware abstraction layer
Auto-selects between real and mock implementations
"""

import platform
import sys

# Define common enums and classes
from enum import Enum

class ButtonState(Enum):
    RELEASED = "released"
    PRESSED = "pressed"
    HELD = "held"

class ButtonEvent:
    def __init__(self, button, state, timestamp, duration=0.0):
        self.button = button
        self.state = state
        self.timestamp = timestamp
        self.duration = duration

# Detect if running on Raspberry Pi
IS_RASPBERRY_PI = False
if platform.system() == 'Linux':
    try:
        with open('/proc/cpuinfo', 'r') as f:
            if 'Raspberry Pi' in f.read():
                IS_RASPBERRY_PI = True
    except:
        pass

# Import appropriate implementation
if IS_RASPBERRY_PI:
    try:
        from .gpio_controller_rpi import GPIOController
        print("✓ Using hardware GPIO controller (Raspberry Pi)")
    except ImportError as e:
        print(f"⚠ Could not load RPi.GPIO: {e}")
        print("  Falling back to mock GPIO controller")
        from .gpio_controller_mock import GPIOController
else:
    print("ℹ Running on non-Raspberry Pi platform")
    print("  Using mock GPIO controller for development")
    try:
        from .gpio_controller_mock import GPIOController
    except ImportError:
        # Create a simple mock if the mock file doesn't exist
        class GPIOController:
            def __init__(self, *args, **kwargs):
                print("  Using simple built-in mock")
                self.simulate_keyboard = True
            def setup(self): pass
            def cleanup(self): pass
            def get_events(self): return []
            def is_pressed(self, button): return False
            def process_keyboard_event(self, event): pass
        print("  Using built-in fallback mock")

__all__ = ['GPIOController', 'ButtonState', 'ButtonEvent']