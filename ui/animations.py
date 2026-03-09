"""
Animation classes for UI transitions and effects
"""

import pygame
import math
from typing import Callable, Optional

class Animation:
    """Base class for all animations"""
    
    def __init__(self, duration: float = 0.5, callback: Optional[Callable] = None):
        self.duration = duration
        self.callback = callback
        self.elapsed = 0
        self.running = False
        self.completed = False
        
    def start(self):
        """Start the animation"""
        self.running = True
        self.completed = False
        self.elapsed = 0
        
    def stop(self):
        """Stop the animation"""
        self.running = False
        
    def update(self, dt: float) -> bool:
        """
        Update animation state
        Returns True if animation is still running
        """
        if not self.running or self.completed:
            return False
            
        self.elapsed += dt
        
        if self.elapsed >= self.duration:
            self.completed = True
            self.running = False
            if self.callback:
                self.callback()
            return False
            
        return True
    
    def get_progress(self) -> float:
        """Get animation progress (0.0 to 1.0)"""
        if self.duration == 0:
            return 1.0
        return min(1.0, self.elapsed / self.duration)


class FadeTransition(Animation):
    """
    Fade transition effect between screens
    Can fade to black and back
    """
    
    def __init__(self, screen: pygame.Surface, fade_color: tuple = (0, 0, 0), 
                 duration: float = 0.3, callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.screen = screen
        self.fade_color = fade_color
        self.fade_surface = pygame.Surface(screen.get_size())
        self.fade_surface.fill(fade_color)
        self.mode = "fade_out"  # fade_out or fade_in
        
    def start_fade_out(self):
        """Start fading out (screen to black)"""
        self.mode = "fade_out"
        self.start()
        
    def start_fade_in(self):
        """Start fading in (black to screen)"""
        self.mode = "fade_in"
        self.start()
        
    def draw(self, screen: pygame.Surface):
        """Draw the fade overlay"""
        if not self.running and not self.completed:
            return
            
        progress = self.get_progress()
        
        if self.mode == "fade_out":
            alpha = int(255 * progress)
        else:  # fade_in
            alpha = int(255 * (1 - progress))
            
        self.fade_surface.set_alpha(alpha)
        screen.blit(self.fade_surface, (0, 0))


class SlideAnimation(Animation):
    """
    Slide animation for moving elements on/off screen
    """
    
    def __init__(self, rect: pygame.Rect, start_pos: tuple, end_pos: tuple,
                 duration: float = 0.5, callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.rect = rect
        self.start_pos = start_pos
        self.end_pos = end_pos
        
    def update(self, dt: float) -> bool:
        """Update animation and return True if still running"""
        if not super().update(dt):
            return False
            
        progress = self.get_progress()
        
        # Ease out cubic for smooth movement
        progress = 1 - pow(1 - progress, 3)
        
        # Calculate current position
        x = self.start_pos[0] + (self.end_pos[0] - self.start_pos[0]) * progress
        y = self.start_pos[1] + (self.end_pos[1] - self.start_pos[1]) * progress
        
        self.rect.x = int(x)
        self.rect.y = int(y)
        
        return True


class PulseAnimation(Animation):
    """
    Pulsing scale animation for buttons or highlights
    """
    
    def __init__(self, surface: pygame.Surface, scale_range: tuple = (1.0, 1.1),
                 duration: float = 0.5, callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.original_surface = surface
        self.scale_range = scale_range
        self.current_scale = 1.0
        
    def update(self, dt: float) -> bool:
        """Update animation and return True if still running"""
        if not super().update(dt):
            return False
            
        progress = self.get_progress()
        
        # Oscillate between min and max scale using sine wave
        t = progress * 2 * math.pi
        scale_range = self.scale_range[1] - self.scale_range[0]
        self.current_scale = self.scale_range[0] + (math.sin(t) + 1) / 2 * scale_range
        
        return True
    
    def get_surface(self) -> pygame.Surface:
        """Get the scaled surface"""
        if self.current_scale == 1.0:
            return self.original_surface
            
        new_size = (int(self.original_surface.get_width() * self.current_scale),
                   int(self.original_surface.get_height() * self.current_scale))
        return pygame.transform.scale(self.original_surface, new_size)


class BlinkAnimation(Animation):
    """
    Blinking animation for visibility
    """
    
    def __init__(self, duration: float = 1.0, blinks_per_second: int = 2,
                 callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.blinks_per_second = blinks_per_second
        self.visible = True
        
    def update(self, dt: float) -> bool:
        """Update animation and return True if still running"""
        if not super().update(dt):
            self.visible = True  # Ensure visible when done
            return False
            
        # Calculate blink state
        blink_cycle = 1.0 / self.blinks_per_second
        current_cycle = self.elapsed % blink_cycle
        self.visible = current_cycle < (blink_cycle / 2)
        
        return True


class ColorTransition(Animation):
    """
    Smooth color transition animation
    """
    
    def __init__(self, start_color: tuple, end_color: tuple, 
                 duration: float = 0.5, callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.start_color = start_color
        self.end_color = end_color
        self.current_color = start_color
        
    def update(self, dt: float) -> bool:
        """Update animation and return True if still running"""
        if not super().update(dt):
            self.current_color = self.end_color
            return False
            
        progress = self.get_progress()
        
        # Ease in-out
        progress = progress * progress * (3 - 2 * progress)
        
        # Interpolate colors
        r = int(self.start_color[0] + (self.end_color[0] - self.start_color[0]) * progress)
        g = int(self.start_color[1] + (self.end_color[1] - self.start_color[1]) * progress)
        b = int(self.start_color[2] + (self.end_color[2] - self.start_color[2]) * progress)
        
        self.current_color = (r, g, b)
        
        return True
    
    def get_color(self) -> tuple:
        """Get current color"""
        return self.current_color


class SlideTransition(Animation):
    """
    Slide transition between two surfaces
    """
    
    def __init__(self, screen: pygame.Surface, direction: str = "left",
                 duration: float = 0.3, callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.screen = screen
        self.direction = direction
        self.old_surface = None
        self.new_surface = None
        self.offset = 0
        
    def start_transition(self, old_surface: pygame.Surface, new_surface: pygame.Surface):
        """Start the slide transition"""
        self.old_surface = old_surface.copy()
        self.new_surface = new_surface.copy()
        self.start()
        
    def update(self, dt: float) -> bool:
        """Update animation and return True if still running"""
        if not super().update(dt):
            return False
            
        progress = self.get_progress()
        
        # Calculate offset based on direction
        screen_width = self.screen.get_width()
        
        if self.direction == "left":
            self.offset = int(screen_width * (1 - progress))
        elif self.direction == "right":
            self.offset = int(-screen_width * (1 - progress))
        elif self.direction == "up":
            self.offset = int(self.screen.get_height() * (1 - progress))
        elif self.direction == "down":
            self.offset = int(-self.screen.get_height() * (1 - progress))
            
        return True
    
    def draw(self, screen: pygame.Surface):
        """Draw the transition"""
        if not self.old_surface or not self.new_surface:
            return
            
        if self.direction in ["left", "right"]:
            # Horizontal slide
            screen.blit(self.old_surface, (self.offset, 0))
            
            if self.direction == "left":
                screen.blit(self.new_surface, (self.offset - screen.get_width(), 0))
            else:
                screen.blit(self.new_surface, (self.offset + screen.get_width(), 0))
        else:
            # Vertical slide
            screen.blit(self.old_surface, (0, self.offset))
            
            if self.direction == "up":
                screen.blit(self.new_surface, (0, self.offset - screen.get_height()))
            else:
                screen.blit(self.new_surface, (0, self.offset + screen.get_height()))


class ZoomTransition(Animation):
    """
    Zoom transition effect
    """
    
    def __init__(self, screen: pygame.Surface, zoom_in: bool = True,
                 duration: float = 0.3, callback: Optional[Callable] = None):
        super().__init__(duration, callback)
        self.screen = screen
        self.zoom_in = zoom_in
        self.surface = None
        self.scale = 1.0
        
    def start_transition(self, surface: pygame.Surface):
        """Start the zoom transition"""
        self.surface = surface.copy()
        self.start()
        
    def update(self, dt: float) -> bool:
        """Update animation and return True if still running"""
        if not super().update(dt):
            return False
            
        progress = self.get_progress()
        
        if self.zoom_in:
            self.scale = 0.5 + 0.5 * progress
        else:
            self.scale = 1.5 - 0.5 * progress
            
        return True
    
    def draw(self, screen: pygame.Surface):
        """Draw the transition"""
        if not self.surface:
            return
            
        # Scale surface
        new_size = (int(self.surface.get_width() * self.scale),
                   int(self.surface.get_height() * self.scale))
        scaled = pygame.transform.scale(self.surface, new_size)
        
        # Center on screen
        x = (screen.get_width() - new_size[0]) // 2
        y = (screen.get_height() - new_size[1]) // 2
        
        screen.blit(scaled, (x, y))