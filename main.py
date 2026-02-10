#!/usr/bin/env python3
# main.py

import pygame
import sys
import os
import signal
from config.settings import Settings
from core.menu_system import MainMenu
from hardware.gpio_controller import GPIOController
from hardware.battery_monitor import BatteryMonitor
from bluetooth.messenger import BluetoothMessenger
from utils.logger import setup_logger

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
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        # Set screen mode based on hardware
        if self.settings.FULLSCREEN:
            self.screen = pygame.display.set_mode(
                self.settings.RESOLUTION, 
                pygame.FULLSCREEN
            )
        else:
            self.screen = pygame.display.set_mode(self.settings.RESOLUTION)
        
        pygame.display.set_caption("Retro Gaming System")
        pygame.mouse.set_visible(False)  # Hide cursor for handheld
        
        # Initialize hardware components
        self.gpio = GPIOController()
        self.battery = BatteryMonitor()
        
        # Initialize core systems
        self.menu = MainMenu(self.screen, self.gpio, self.battery)
        self.bluetooth = BluetoothMessenger()
        
        # Start Bluetooth service in background thread
        self.start_bluetooth_service()
        
        # Performance monitoring
        self.clock = pygame.time.Clock()
        self.fps_history = []
        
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
        self.gpio.cleanup()
        self.bluetooth.stop_service()
        pygame.quit()
    
    def run(self):
        """Main game loop"""
        self.logger.info("Entering main loop")
        
        try:
            while True:
                # Check battery level (every 60 frames)
                if pygame.time.get_ticks() % 1000 < 16:  # ~1 second
                    battery_level = self.battery.get_level()
                    if battery_level < 10:
                        self.show_low_battery_warning()
                
                # Handle events
                events = pygame.event.get()
                gpio_events = self.gpio.get_events()
                
                # Process menu
                self.menu.process(events + gpio_events)
                self.menu.draw(self.screen)
                
                # Update display
                pygame.display.flip()
                
                # Maintain FPS and track performance
                fps = self.clock.tick(self.settings.TARGET_FPS)
                self.fps_history.append(fps)
                if len(self.fps_history) > 60:
                    self.fps_history.pop(0)
                
                # Adaptive performance (reduce effects if FPS drops)
                avg_fps = sum(self.fps_history) / len(self.fps_history)
                if avg_fps < 50:
                    self.menu.reduce_effects()
                
        except Exception as e:
            self.logger.error(f"Error in main loop: {e}")
            self.cleanup()
            raise
    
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

if __name__ == "__main__":
    # Set process priority for better performance
    os.nice(-10)
    
    # Create and run system
    system = RetroGamingSystem()
    system.run()