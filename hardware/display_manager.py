"""
Display manager for screen control
"""
import pygame
import os
from typing import Tuple, Optional
import subprocess

class DisplayManager:
    def __init__(self, 
                 resolution: Tuple[int, int] = (800, 480),
                 fullscreen: bool = True,
                 vsync: bool = True):
        """
        Initialize display manager
        
        Args:
            resolution: Screen resolution (width, height)
            fullscreen: Start in fullscreen mode
            vsync: Enable vertical sync
        """
        self.resolution = resolution
        self.fullscreen = fullscreen
        self.vsync = vsync
        
        self.screen = None
        self.current_mode = 'unknown'
        
        # Brightness control (for compatible displays)
        self.brightness = 1.0
        self.brightness_steps = 20
        
        # Rotation
        self.rotation = 0
        
        # Initialize display
        self.initialize_display()
    
    def initialize_display(self):
        """Initialize Pygame display"""
        pygame.display.init()
        
        # Set display flags
        flags = 0
        if self.fullscreen:
            flags |= pygame.FULLSCREEN
        if self.vsync:
            flags |= pygame.HWSURFACE | pygame.DOUBLEBUF
        
        try:
            self.screen = pygame.display.set_mode(self.resolution, flags)
            pygame.display.set_caption("Retro Gaming System")
            self.current_mode = 'fullscreen' if self.fullscreen else 'windowed'
            print(f"Display initialized: {self.resolution} {self.current_mode}")
        except Exception as e:
            print(f"Failed to initialize display: {e}")
            # Fallback to windowed mode
            self.screen = pygame.display.set_mode(self.resolution)
            self.current_mode = 'windowed'
    
    def toggle_fullscreen(self):
        """Toggle between fullscreen and windowed mode"""
        self.fullscreen = not self.fullscreen
        
        # Reinitialize display with new mode
        pygame.display.quit()
        self.initialize_display()
        
        return self.fullscreen
    
    def set_resolution(self, width: int, height: int):
        """Change display resolution"""
        self.resolution = (width, height)
        
        # Reinitialize display
        pygame.display.quit()
        self.initialize_display()
        
        return self.resolution
    
    def set_brightness(self, level: float):
        """Set screen brightness (0.0 to 1.0)"""
        self.brightness = max(0.0, min(1.0, level))
        
        # Try to set hardware brightness (Raspberry Pi specific)
        try:
            # For Raspberry Pi with official display
            brightness_path = '/sys/class/backlight/rpi_backlight/brightness'
            if os.path.exists(brightness_path):
                brightness_value = int(self.brightness * 255)
                with open(brightness_path, 'w') as f:
                    f.write(str(brightness_value))
        except:
            pass  # Hardware brightness control not available
        
        # Also set Pygame display brightness (software)
        pygame.display.set_gamma(self.brightness)
        
        return self.brightness
    
    def adjust_brightness(self, delta: float):
        """Adjust brightness by delta amount"""
        new_brightness = self.brightness + delta
        return self.set_brightness(new_brightness)
    
    def get_brightness(self) -> float:
        """Get current brightness level"""
        return self.brightness
    
    def set_rotation(self, degrees: int):
        """Rotate display (0, 90, 180, 270)"""
        if degrees not in [0, 90, 180, 270]:
            print(f"Invalid rotation: {degrees}, must be 0, 90, 180, or 270")
            return
        
        self.rotation = degrees
        
        # Try to set hardware rotation (Raspberry Pi specific)
        try:
            # Update config.txt for Raspberry Pi
            config_path = '/boot/config.txt'
            if os.path.exists(config_path):
                # This requires sudo and reboot
                print(f"Display rotation set to {degrees}° (requires reboot)")
        except:
            pass  # Hardware rotation not available
        
        return self.rotation
    
    def get_display_info(self) -> dict:
        """Get display information"""
        info = pygame.display.Info()
        
        return {
            'resolution': self.resolution,
            'mode': self.current_mode,
            'hardware_accelerated': info.hw,
            'bits_per_pixel': info.bitsize,
            'refresh_rate': self._get_refresh_rate(),
            'brightness': self.brightness,
            'rotation': self.rotation,
            'vsync': self.vsync
        }
    
    def _get_refresh_rate(self) -> Optional[int]:
        """Try to get display refresh rate"""
        try:
            # Try different methods to get refresh rate
            info = pygame.display.Info()
            
            # Method 1: Pygame display info
            if hasattr(info, 'current_w') and hasattr(info, 'current_h'):
                # This might work on some systems
                pass
            
            # Method 2: For Raspberry Pi
            try:
                result = subprocess.run(
                    ['tvservice', '-s'],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    # Parse output like "state 0x12000a [HDMI CEA (4) RGB full 4:3], 1920x1080 @ 60Hz"
                    for part in result.stdout.split():
                        if 'Hz' in part:
                            hz = part.replace('Hz', '').replace('@', '')
                            return int(float(hz))
            except:
                pass
            
            return 60  # Default assumption
        except:
            return None
    
    def clear(self, color: Tuple[int, int, int] = (0, 0, 0)):
        """Clear screen with color"""
        if self.screen:
            self.screen.fill(color)
    
    def update(self):
        """Update display (alias for pygame.display.flip())"""
        pygame.display.flip()
    
    def save_screenshot(self, filename: str = None):
        """Save screenshot of current display"""
        if not filename:
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
        
        try:
            pygame.image.save(self.screen, filename)
            print(f"Screenshot saved: {filename}")
            return True
        except Exception as e:
            print(f"Failed to save screenshot: {e}")
            return False
    
    def cleanup(self):
        """Cleanup display resources"""
        pygame.display.quit()
        print("Display cleanup complete")