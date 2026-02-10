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
    
    # Analog inputs (if using ADC)
    ANALOG_PINS = {
        'JOY_X': 0,    # MCP3008 channel 0
        'JOY_Y': 1,    # MCP3008 channel 1
        'BATTERY': 2,  # MCP3008 channel 2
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
    
    # Audio pins (PWM or I2S)
    AUDIO = {
        'PWM_PIN': 13,  # For simple PWM audio
        'I2S_BCLK': 18,  # For I2S DAC
        'I2S_LRCLK': 19,
        'I2S_DATA': 21,
    }