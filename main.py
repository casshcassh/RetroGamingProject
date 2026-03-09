#!/usr/bin/env python3
# main.py

import pygame
import sys
import os
import signal
from config.settings import Settings
from core.menu_system import MainMenu

# Import hardware modules (__init__.py will handle mock vs real)
try:
    from hardware import GPIOController, ButtonState, ButtonEvent
    print("✓ GPIO Controller loaded")
except ImportError as e:
    print(f"⚠ Could not import GPIO controller: {e}")
    # Define a minimal mock as fallback
    class GPIOController:
        def __init__(self, *args, **kwargs):
            self.simulate_keyboard = True
        def setup(self): pass
        def cleanup(self): pass
        def get_events(self): return []
        def is_pressed(self, button): return False
        def process_keyboard_event(self, event): pass
    print("  Using fallback GPIO controller")

try:
    from hardware.battery_monitor import BatteryMonitor
    print("✓ Battery Monitor loaded")
except ImportError:
    print("⚠ Battery Monitor not available, using mock")
    
    class BatteryMonitor:
        def get_level(self): return 100
        def get_voltage(self): return 4.2
        def is_charging(self): return False

try:
    from bluetooth.messenger import BluetoothMessenger
    print("✓ Bluetooth Messenger loaded")
except ImportError:
    print("⚠ Bluetooth not available, using mock")
    
    class BluetoothMessenger:
        def start_service(self): pass
        def stop_service(self): pass
        def get_messages(self): return []
        def has_new_messages(self): return False
        def broadcast_score(self, score): print(f"Would broadcast score: {score}")

try:
    from utils.logger import setup_logger
except ImportError:
    # Simple logger fallback
    def setup_logger(name):
        import logging
        logging.basicConfig(level=logging.INFO)
        return logging.getLogger(name)
    print("✓ Using fallback logger")

class RetroGamingSystem:
    def __init__(self):
        # Setup logging
        self.logger = setup_logger(__name__)
        self.logger.info("Starting Retro Gaming System...")
        
        # Initialize settings
        self.settings = Settings()
        
        # Setup signal handlers for clean shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Initialize Pygame
        pygame.init()
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        except:
            print("⚠ Could not initialize mixer, continuing without sound")
        
        # Set screen mode
        try:
            if hasattr(self.settings, 'FULLSCREEN') and self.settings.FULLSCREEN:
                self.screen = pygame.display.set_mode(
                    self.settings.RESOLUTION, 
                    pygame.FULLSCREEN
                )
            else:
                self.screen = pygame.display.set_mode((400, 600))
        except:
            self.screen = pygame.display.set_mode((400, 600))
        
        pygame.display.set_caption("Retro Gaming System")
        pygame.mouse.set_visible(True)  # Show cursor for testing
        
        # Initialize hardware components
        self.gpio = GPIOController()
        self.battery = BatteryMonitor()
        
        # Initialize core systems
        self.menu = MainMenu(self.screen, self.gpio, self.battery)
        print(f"Menu created. Initial state: {self.menu.state}")
        print(f"Menu buttons: {len(self.menu.menu_buttons)}")
        self.bluetooth = BluetoothMessenger()
        
        # Start Bluetooth service in background thread
        self.start_bluetooth_service()
        
        # Performance monitoring
        self.clock = pygame.time.Clock()
        self.fps_history = []
        
        print("\n" + "="*50)
        print("RETRO GAMING SYSTEM")
        print("="*50)
        print("Controls:")
        print("  UP/DOWN/LEFT/RIGHT - Navigate menus")
        print("  SPACE - Action (Flap/Select)")
        print("  ENTER - Start/Confirm")
        print("  ESC - Menu/Back")
        print("="*50 + "\n")
        
    def start_bluetooth_service(self):
        """Start Bluetooth services in background thread"""
        import threading
        self.bluetooth_thread = threading.Thread(
            target=self.bluetooth.start_service,
            daemon=True
        )
        self.bluetooth_thread.start()
        self.logger.info("Bluetooth service started")
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.cleanup()
        sys.exit(0)
    
    def cleanup(self):
        """Clean shutdown of all components"""
        self.logger.info("Cleaning up resources...")
        if hasattr(self, 'gpio'):
            self.gpio.cleanup()
        if hasattr(self, 'bluetooth'):
            self.bluetooth.stop_service()
        pygame.quit()
    
    def run(self):
        """Main game loop"""
        self.logger.info("Entering main loop")
        
        try:
            running = True
            while running:
                # Get all pygame events
                events = pygame.event.get()
                
                # Process GPIO events from keyboard simulation
                for event in events:
                    if hasattr(self.gpio, 'process_keyboard_event'):
                        self.gpio.process_keyboard_event(event)
                    
                    if event.type == pygame.QUIT:
                        running = False
                
                # Check battery level (every 60 frames)
                if pygame.time.get_ticks() % 1000 < 16:  # ~1 second
                    battery_level = self.battery.get_level()
                    if battery_level < 10:
                        self.show_low_battery_warning()
                
                # Process menu
                self.menu.process(events)
                self.menu.draw(self.screen)
                
                # Update display
                pygame.display.flip()
                
                # Maintain FPS
                fps = self.clock.tick(60)
                self.fps_history.append(fps)
                if len(self.fps_history) > 60:
                    self.fps_history.pop(0)
                
                # Adaptive performance
                avg_fps = sum(self.fps_history) / len(self.fps_history)
                if avg_fps < 50 and hasattr(self.menu, 'reduce_effects'):
                    self.menu.reduce_effects()
                
        except Exception as e:
            self.logger.error(f"Error in main loop: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()
    
    def show_low_battery_warning(self):
        """Display low battery warning"""
        warning_surface = pygame.Surface((400, 100), pygame.SRCALPHA)
        warning_surface.fill((200, 0, 0, 180))
        
        font = pygame.font.Font(None, 36)
        text = font.render("LOW BATTERY! Connect charger", True, (255, 255, 255))
        text_rect = text.get_rect(center=(200, 50))
        warning_surface.blit(text, text_rect)
        
        self.screen.blit(warning_surface, (
            self.screen.get_width() // 2 - 200,
            self.screen.get_height() // 2 - 50
        ))

# THIS MUST BE AT THE VERY END, NO INDENTATION
if __name__ == "__main__":
    # Create and run system
    system = RetroGamingSystem()
    system.run()