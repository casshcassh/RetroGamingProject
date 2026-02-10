"""
LED controller for status indicators
"""
import RPi.GPIO as GPIO
import threading
import time
from typing import Dict, Optional
from enum import Enum

class LEDMode(Enum):
    OFF = "off"
    ON = "on"
    BLINK = "blink"
    PULSE = "pulse"
    BREATHE = "breathe"

class LEDController:
    def __init__(self, config_path: str = "config/hardware_config.py"):
        """
        Initialize LED controller
        
        Args:
            config_path: Path to hardware configuration
        """
        # Load configuration
        self.led_map = self._load_config(config_path)
        
        # LED state tracking
        self.led_states: Dict[str, Dict] = {}
        self.led_threads: Dict[str, threading.Thread] = {}
        
        # Initialize all LEDs
        self._setup_leds()
    
    def _load_config(self, config_path: str) -> Dict[str, int]:
        """Load LED configuration"""
        # Default configuration
        default_config = {
            'POWER': 18,      # Green - System power
            'BLUETOOTH': 4,   # Blue - Bluetooth status
            'BATTERY': 9,     # Red - Battery warning
            'ACTIVITY': 11,   # Yellow - System activity
        }
        
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("hardware_config", config_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            if hasattr(module, 'LEDS'):
                return module.LEDS
            else:
                print(f"Warning: No LEDS config in {config_path}, using defaults")
                return default_config
        except Exception as e:
            print(f"Could not load config {config_path}: {e}, using defaults")
            return default_config
    
    def _setup_leds(self):
        """Setup all LED pins as outputs"""
        GPIO.setmode(GPIO.BCM)
        
        for led_name, pin in self.led_map.items():
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.LOW)  # Start with LED off
            
            # Initialize state
            self.led_states[led_name] = {
                'mode': LEDMode.OFF,
                'brightness': 0.0,
                'frequency': 1.0,  # Hz
                'duty_cycle': 0.5,  # 0.0 to 1.0
                'running': False
            }
    
    def set_led(self, led_name: str, mode: LEDMode, **kwargs):
        """Set LED mode and parameters"""
        if led_name not in self.led_map:
            print(f"LED '{led_name}' not found")
            return
        
        # Stop existing thread for this LED
        if led_name in self.led_threads:
            self.led_states[led_name]['running'] = False
            thread = self.led_threads.pop(led_name)
            thread.join(timeout=1.0)
        
        # Update state
        state = self.led_states[led_name]
        state['mode'] = mode
        
        # Update parameters
        for key, value in kwargs.items():
            if key in state:
                state[key] = value
        
        # Start new thread based on mode
        if mode == LEDMode.OFF:
            self._led_off(led_name)
        elif mode == LEDMode.ON:
            self._led_on(led_name, state.get('brightness', 1.0))
        elif mode == LEDMode.BLINK:
            self._start_blink_thread(led_name)
        elif mode == LEDMode.PULSE:
            self._start_pulse_thread(led_name)
        elif mode == LEDMode.BREATHE:
            self._start_breathe_thread(led_name)
    
    def _led_off(self, led_name: str):
        """Turn LED off"""
        pin = self.led_map[led_name]
        GPIO.output(pin, GPIO.LOW)
        self.led_states[led_name]['brightness'] = 0.0
    
    def _led_on(self, led_name: str, brightness: float = 1.0):
        """Turn LED on with specified brightness"""
        pin = self.led_map[led_name]
        
        # Simple on/off for now (PWM would be needed for variable brightness)
        if brightness > 0.5:
            GPIO.output(pin, GPIO.HIGH)
        else:
            GPIO.output(pin, GPIO.LOW)
        
        self.led_states[led_name]['brightness'] = brightness
    
    def _start_blink_thread(self, led_name: str):
        """Start blinking thread for LED"""
        state = self.led_states[led_name]
        state['running'] = True
        
        def blink_loop():
            pin = self.led_map[led_name]
            period = 1.0 / state['frequency']  # Convert Hz to seconds
            on_time = period * state['duty_cycle']
            off_time = period - on_time
            
            while state['running']:
                GPIO.output(pin, GPIO.HIGH)
                time.sleep(on_time)
                
                if not state['running']:
                    break
                    
                GPIO.output(pin, GPIO.LOW)
                time.sleep(off_time)
        
        thread = threading.Thread(target=blink_loop, daemon=True)
        self.led_threads[led_name] = thread
        thread.start()
    
    def _start_pulse_thread(self, led_name: str):
        """Start pulsing thread (single pulse)"""
        state = self.led_states[led_name]
        state['running'] = True
        
        def pulse_loop():
            pin = self.led_map[led_name]
            period = 1.0 / state['frequency']
            
            while state['running']:
                # Quick pulse
                GPIO.output(pin, GPIO.HIGH)
                time.sleep(0.05)  # 50ms pulse
                GPIO.output(pin, GPIO.LOW)
                time.sleep(period - 0.05)
        
        thread = threading.Thread(target=pulse_loop, daemon=True)
        self.led_threads[led_name] = thread
        thread.start()
    
    def _start_breathe_thread(self, led_name: str):
        """Start breathing effect thread (requires PWM)"""
        # This is a simplified version - real PWM would be better
        state = self.led_states[led_name]
        state['running'] = True
        
        def breathe_loop():
            pin = self.led_map[led_name]
            period = 1.0 / state['frequency']
            
            while state['running']:
                # Simulate breathing with on/off (PWM would be better)
                steps = 10
                for i in range(steps):
                    if not state['running']:
                        break
                    
                    # Simple approximation
                    if i < steps // 2:
                        GPIO.output(pin, GPIO.HIGH)
                    else:
                        GPIO.output(pin, GPIO.LOW)
                    
                    time.sleep(period / steps)
        
        thread = threading.Thread(target=breathe_loop, daemon=True)
        self.led_threads[led_name] = thread
        thread.start()
    
    def set_power_led(self, state: bool):
        """Set power LED (green)"""
        mode = LEDMode.ON if state else LEDMode.OFF
        self.set_led('POWER', mode)
    
    def set_bluetooth_led(self, connected: bool, scanning: bool = False):
        """Set Bluetooth LED (blue)"""
        if scanning:
            self.set_led('BLUETOOTH', LEDMode.BLINK, frequency=2.0)
        elif connected:
            self.set_led('BLUETOOTH', LEDMode.ON)
        else:
            self.set_led('BLUETOOTH', LEDMode.PULSE, frequency=0.5)
    
    def set_battery_led(self, level: float, charging: bool = False):
        """Set battery LED (red) based on battery level"""
        if charging:
            self.set_led('BATTERY', LEDMode.BREATHE, frequency=0.5)
        elif level < 10:
            self.set_led('BATTERY', LEDMode.BLINK, frequency=2.0)  # Fast blink
        elif level < 20:
            self.set_led('BATTERY', LEDMode.BLINK, frequency=1.0)  # Slow blink
        else:
            self.set_led('BATTERY', LEDMode.OFF)
    
    def set_activity_led(self, active: bool):
        """Set activity LED (yellow)"""
        if active:
            self.set_led('ACTIVITY', LEDMode.PULSE, frequency=5.0)
        else:
            self.set_led('ACTIVITY', LEDMode.OFF)
    
    def get_led_state(self, led_name: str) -> Optional[Dict]:
        """Get current state of an LED"""
        return self.led_states.get(led_name)
    
    def get_all_states(self) -> Dict[str, Dict]:
        """Get states of all LEDs"""
        return self.led_states.copy()
    
    def test_all(self, duration: float = 1.0):
        """Test all LEDs in sequence"""
        print("Testing all LEDs...")
        
        for led_name in self.led_map.keys():
            print(f"  Testing {led_name}...")
            self.set_led(led_name, LEDMode.ON)
            time.sleep(duration)
            self.set_led(led_name, LEDMode.OFF)
            time.sleep(0.2)
        
        print("LED test complete")
    
    def cleanup(self):
        """Cleanup LED resources"""
        # Stop all threads
        for led_name in list(self.led_threads.keys()):
            self.set_led(led_name, LEDMode.OFF)
        
        # Turn off all LEDs
        for pin in self.led_map.values():
            GPIO.output(pin, GPIO.LOW)
        
        print("LED cleanup complete")