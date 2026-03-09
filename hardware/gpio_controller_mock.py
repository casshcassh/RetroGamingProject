"""
Mock GPIO Controller for development on non-Raspberry Pi systems
This allows testing on Windows/Mac computers
"""

import pygame
import random
from enum import Enum
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass
import time

class ButtonState(Enum):
    """Button state enumeration"""
    RELEASED = "released"
    PRESSED = "pressed"
    HELD = "held"

@dataclass
class ButtonEvent:
    """Button event data"""
    button: str
    state: ButtonState
    timestamp: float
    duration: float = 0.0

class GPIOController:
    """
    Mock GPIO Controller for development
    Simulates button inputs using keyboard keys
    """
    
    # Button mapping for keyboard simulation
    KEYBOARD_MAPPING = {
        'UP': pygame.K_UP,
        'DOWN': pygame.K_DOWN,
        'LEFT': pygame.K_LEFT,
        'RIGHT': pygame.K_RIGHT,
        'A': pygame.K_SPACE,      # Action button (Flap)
        'B': pygame.K_LCTRL,       # Secondary action
        'START': pygame.K_RETURN,  # Start button
        'SELECT': pygame.K_RSHIFT, # Select button
        'MENU': pygame.K_ESCAPE    # Menu button
    }
    
    def __init__(self, simulate_keyboard: bool = True):
        """
        Initialize GPIO controller
        
        Args:
            simulate_keyboard: If True, use keyboard for input simulation
        """
        self.simulate_keyboard = simulate_keyboard
        self.buttons = {}
        self.callbacks = {}
        self.running = True
        
        # Button state tracking
        self.button_states = {
            'UP': ButtonState.RELEASED,
            'DOWN': ButtonState.RELEASED,
            'LEFT': ButtonState.RELEASED,
            'RIGHT': ButtonState.RELEASED,
            'A': ButtonState.RELEASED,
            'B': ButtonState.RELEASED,
            'START': ButtonState.RELEASED,
            'SELECT': ButtonState.RELEASED,
            'MENU': ButtonState.RELEASED
        }
        
        # Button press timers for held detection
        self.press_times = {}
        self.hold_threshold = 0.5  # Seconds to consider as held
        
        # Event queue
        self.event_queue = []
        
        print("GPIO Controller initialized in MOCK mode (using keyboard)")
        print("Controls: UP/DOWN/LEFT/RIGHT arrows, SPACE=A, ENTER=START, ESC=MENU")
        
    def setup(self):
        """Setup GPIO pins (mock)"""
        print("GPIO setup complete (mock)")
        
    def cleanup(self):
        """Cleanup GPIO resources"""
        self.running = False
        print("GPIO cleanup complete (mock)")
        
    def process_keyboard_event(self, event: pygame.event.Event):
        """
        Process pygame keyboard events to simulate button presses
        
        Args:
            event: Pygame keyboard event
        """
        if not self.simulate_keyboard:
            return
            
        if event.type == pygame.KEYDOWN:
            self._handle_key_down(event.key)
        elif event.type == pygame.KEYUP:
            self._handle_key_up(event.key)
    
    def _handle_key_down(self, key: int):
        """Handle key press"""
        for button_name, button_key in self.KEYBOARD_MAPPING.items():
            if key == button_key:
                current_time = time.time()
                
                # Update state
                self.button_states[button_name] = ButtonState.PRESSED
                self.press_times[button_name] = current_time
                
                # Create event
                event = ButtonEvent(
                    button=button_name,
                    state=ButtonState.PRESSED,
                    timestamp=current_time,
                    duration=0.0
                )
                self.event_queue.append(event)
                
                # Trigger callback if exists
                if button_name in self.callbacks:
                    self.callbacks[button_name](event)
                
                print(f"Button {button_name} pressed (mock)")
                break
    
    def _handle_key_up(self, key: int):
        """Handle key release"""
        for button_name, button_key in self.KEYBOARD_MAPPING.items():
            if key == button_key:
                current_time = time.time()
                
                # Calculate press duration
                duration = 0.0
                if button_name in self.press_times:
                    duration = current_time - self.press_times[button_name]
                
                # Update state
                self.button_states[button_name] = ButtonState.RELEASED
                
                # Create event
                event = ButtonEvent(
                    button=button_name,
                    state=ButtonState.RELEASED,
                    timestamp=current_time,
                    duration=duration
                )
                self.event_queue.append(event)
                
                # Trigger callback if exists
                if button_name in self.callbacks:
                    self.callbacks[button_name](event)
                
                # Clean up
                if button_name in self.press_times:
                    del self.press_times[button_name]
                
                print(f"Button {button_name} released (duration: {duration:.2f}s)")
                break
    
    def update(self, dt: float):
        """
        Update button states (check for held buttons)
        
        Args:
            dt: Delta time in seconds
        """
        current_time = time.time()
        
        for button_name, state in self.button_states.items():
            if state == ButtonState.PRESSED:
                # Check if button has been held long enough
                if button_name in self.press_times:
                    hold_time = current_time - self.press_times[button_name]
                    if hold_time >= self.hold_threshold:
                        self.button_states[button_name] = ButtonState.HELD
                        
                        # Create held event
                        event = ButtonEvent(
                            button=button_name,
                            state=ButtonState.HELD,
                            timestamp=current_time,
                            duration=hold_time
                        )
                        self.event_queue.append(event)
                        
                        # Trigger callback if exists
                        if button_name in self.callbacks:
                            self.callbacks[button_name](event)
    
    def get_button_state(self, button: str) -> ButtonState:
        """
        Get current state of a button
        
        Args:
            button: Button name ('UP', 'DOWN', 'A', 'B', etc.)
            
        Returns:
            Current button state
        """
        return self.button_states.get(button, ButtonState.RELEASED)
    
    def is_pressed(self, button: str) -> bool:
        """
        Check if button is currently pressed
        
        Args:
            button: Button name
            
        Returns:
            True if button is pressed or held
        """
        state = self.get_button_state(button)
        return state in [ButtonState.PRESSED, ButtonState.HELD]
    
    def get_events(self) -> List[ButtonEvent]:
        """
        Get all pending button events
        
        Returns:
            List of button events
        """
        events = self.event_queue.copy()
        self.event_queue.clear()
        return events
    
    def register_callback(self, button: str, callback: Callable[[ButtonEvent], None]):
        """
        Register a callback for button events
        
        Args:
            button: Button name
            callback: Function to call when button event occurs
        """
        self.callbacks[button] = callback
        print(f"Callback registered for button {button}")
    
    def unregister_callback(self, button: str):
        """Unregister callback for a button"""
        if button in self.callbacks:
            del self.callbacks[button]
    
    def get_all_states(self) -> Dict[str, ButtonState]:
        """Get states of all buttons"""
        return self.button_states.copy()
    
    def simulate_button_press(self, button: str, duration: float = 0.1):
        """
        Simulate a button press (for testing)
        
        Args:
            button: Button name
            duration: Press duration in seconds
        """
        # Simulate press
        self._handle_key_down(self.KEYBOARD_MAPPING.get(button, pygame.K_UNKNOWN))
        
        # Schedule release after duration
        def release():
            self._handle_key_up(self.KEYBOARD_MAPPING.get(button, pygame.K_UNKNOWN))
        
        # Use pygame timer for release (if pygame is initialized)
        try:
            pygame.time.set_timer(pygame.USEREVENT + 1, int(duration * 1000), loops=1)
        except:
            pass


# For testing the mock controller directly
if __name__ == "__main__":
    # Test the GPIO controller
    import time
    
    gpio = GPIOController(simulate_keyboard=True)
    gpio.setup()
    
    print("GPIO Controller Test")
    print("Press buttons to see events (Ctrl+C to exit)")
    
    try:
        while True:
            # Simulate update loop
            events = gpio.get_events()
            for event in events:
                print(f"Event: {event.button} - {event.state} ({event.duration:.2f}s)")
            
            time.sleep(0.01)
            
    except KeyboardInterrupt:
        print("\nTest complete")
        gpio.cleanup()