# config/hardware_config.py

class HardwareConfig:
    """GPIO pin configuration for Raspberry Pi"""
    
    # Button mappings (BCM numbering)
    BUTTONS = {
        'UP': 5,
        'DOWN': 6,
        'LEFT': 13,
        'RIGHT': 19,
        'A': 26,
        'B': 16,
        'X': 20,
        'Y': 21,
        'START': 12,
        'SELECT': 25,
        'MENU': 24,
        'L1': 17,
        'R1': 27,
        'L2': 22,
        'R2': 23,
    }
    

    # Display pins (SPI interface)
    DISPLAY_PINS = {
        'DC': 24,
        'RST': 25,
        'CS': 8,
        'BUSY': 7,
    }
    
    # LED indicators
    LEDS = {
        'POWER': 18,
        'BLUETOOTH': 4,
        'BATTERY_LOW': 9,
    }
    
    # Audio pins
    AUDIO_CONFIG = {
    'ENABLED': True,
    'METHOD': 'pwm',
    'OUTPUT_PIN': 18,        # GPIO 18 → Amplifier IN+
    'GROUND_PIN': 'any',     # Any GND pin → Amplifier GND
    'VOLUME': 75,            # Initial volume (0-100)
    }