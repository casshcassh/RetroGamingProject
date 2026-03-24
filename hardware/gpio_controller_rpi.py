"""
Raspberry Pi GPIO controller for physical button input
This file should be renamed from gpio_controller.py to gpio_controller_rpi.py
"""

import RPi.GPIO as GPIO
import threading
import time
from typing import Dict, List, Callable, Optional
from dataclasses import dataclass
from enum import Enum

class ButtonState(Enum):
    RELEASED = 0
    PRESSED = 1

@dataclass
class ButtonEvent:
    button: str
    state: ButtonState
    timestamp: float

class GPIOController:
    def __init__(self, config_path: str = "config/hardware_config.py"):
        """
        Initialize GPIO controller
        
        Args:
            config_path: Path to hardware configuration
        """
        # Load configuration
        self.button_map = self._load_config(config_path)
        
        # Button state tracking
        self.button_states: Dict[str, bool] = {}
        self.last_states: Dict[str, bool] = {}
        self.debounce_timers: Dict[str, float] = {}
        
        # Event system
        self.event_queue = []
        self.event_callbacks: Dict[str, List[Callable]] = {}
        self.global_callbacks: List[Callable] = []
        
        # Threading
        self.running = False
        self.polling_thread: Optional[threading.Thread] = None
        
        # Debounce settings
        self.debounce_delay = 0.05  # 50ms
        
        # Initialize GPIO
        self._setup_gpio()
    
    def _load_config(self, config_path: str) -> Dict[str, int]:
        """Load button configuration"""
        # Default configuration if file doesn't exist
        default_config = {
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
        
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("hardware_config", config_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            if hasattr(module, 'BUTTONS'):
                return module.BUTTONS
            else:
                print(f"Warning: No BUTTONS config in {config_path}, using defaults")
                return default_config
        except Exception as e:
            print(f"Could not load config {config_path}: {e}, using defaults")
            return default_config
    
    def _setup_gpio(self):
        """Setup GPIO pins"""
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        
        # Setup all buttons as inputs with pull-up resistors
        for button_name, pin in self.button_map.items():
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            self.button_states[button_name] = False
            self.last_states[button_name] = False
    
    def start_polling(self, interval: float = 0.01):
        """Start background polling thread"""
        if self.running:
            return
        
        self.running = True
        self.polling_thread = threading.Thread(
            target=self._polling_loop,
            args=(interval,),
            daemon=True
        )
        self.polling_thread.start()
        print(f"GPIO polling started (interval: {interval}s)")
    
    def stop_polling(self):
        """Stop polling thread"""
        self.running = False
        if self.polling_thread:
            self.polling_thread.join(timeout=2.0)
        print("GPIO polling stopped")
    
    def _polling_loop(self, interval: float):
        """Background polling loop"""
        while self.running:
            self._update_button_states()
            self._process_events()
            time.sleep(interval)
    
    def _update_button_states(self):
        """Read and update all button states"""
        current_time = time.time()
        
        for button_name, pin in self.button_map.items():
            # Read raw state (active low: pressed = LOW)
            raw_state = GPIO.input(pin) == GPIO.LOW
            
            # Debounce logic
            if raw_state != self.last_states[button_name]:
                # State changed, start/update debounce timer
                self.debounce_timers[button_name] = current_time
                self.last_states[button_name] = raw_state
            
            # Check if debounce period has passed
            if button_name in self.debounce_timers:
                if current_time - self.debounce_timers[button_name] >= self.debounce_delay:
                    # Debounce complete, update state if different
                    if raw_state != self.button_states[button_name]:
                        self.button_states[button_name] = raw_state
                        
                        # Create event
                        event = ButtonEvent(
                            button=button_name,
                            state=ButtonState.PRESSED if raw_state else ButtonState.RELEASED,
                            timestamp=current_time
                        )
                        self.event_queue.append(event)
                    
                    # Clear debounce timer
                    del self.debounce_timers[button_name]
    
    def _process_events(self):
        """Process queued button events"""
        while self.event_queue:
            event = self.event_queue.pop(0)
            
            # Call specific button callbacks
            if event.button in self.event_callbacks:
                for callback in self.event_callbacks[event.button]:
                    try:
                        callback(event)
                    except Exception as e:
                        print(f"Error in button callback: {e}")
            
            # Call global callbacks
            for callback in self.global_callbacks:
                try:
                    callback(event)
                except Exception as e:
                    print(f"Error in global callback: {e}")
    
    def is_pressed(self, button_name: str) -> bool:
        """Check if a button is currently pressed"""
        return self.button_states.get(button_name, False)
    
    def get_pressed_buttons(self) -> List[str]:
        """Get list of currently pressed buttons"""
        return [btn for btn, pressed in self.button_states.items() if pressed]
    
    def wait_for_press(self, button_name: str, timeout: float = None) -> bool:
        """Wait for a specific button press
        
        Args:
            button_name: Name of button to wait for
            timeout: Maximum time to wait in seconds
            
        Returns:
            True if button was pressed, False if timeout
        """
        start_time = time.time()
        
        while self.running:
            if self.is_pressed(button_name):
                return True
            
            if timeout and (time.time() - start_time) >= timeout:
                return False
            
            time.sleep(0.01)
        
        return False
    
    def register_callback(self, button_name: str, callback: Callable):
        """Register callback for specific button events"""
        if button_name not in self.event_callbacks:
            self.event_callbacks[button_name] = []
        
        if callback not in self.event_callbacks[button_name]:
            self.event_callbacks[button_name].append(callback)
    
    def unregister_callback(self, button_name: str, callback: Callable):
        """Unregister callback for specific button"""
        if button_name in self.event_callbacks:
            if callback in self.event_callbacks[button_name]:
                self.event_callbacks[button_name].remove(callback)
    
    def register_global_callback(self, callback: Callable):
        """Register callback for all button events"""
        if callback not in self.global_callbacks:
            self.global_callbacks.append(callback)
    
    def unregister_global_callback(self, callback: Callable):
        """Unregister global callback"""
        if callback in self.global_callbacks:
            self.global_callbacks.remove(callback)
    
    def get_button_config(self) -> Dict[str, int]:
        """Get current button configuration"""
        return self.button_map.copy()
    
    def cleanup(self):
        """Cleanup GPIO resources"""
        self.stop_polling()
        GPIO.cleanup()
        print("GPIO cleanup complete")