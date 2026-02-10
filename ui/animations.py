"""
Animation system for UI effects
"""
import pygame
import math
from typing import Callable, Optional, Any
from dataclasses import dataclass
from enum import Enum

class EasingFunction(Enum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    BOUNCE = "bounce"
    ELASTIC = "elastic"

@dataclass
class Animation:
    """Base animation class"""
    duration: float  # seconds
    easing: EasingFunction
    on_complete: Optional[Callable]
    start_time: float = 0
    running: bool = False

class ValueAnimation(Animation):
    """Animate a numeric value"""
    
    def __init__(self, start_value: float, end_value: float, duration: float,
                 easing: EasingFunction = EasingFunction.LINEAR,
                 on_update: Optional[Callable] = None,
                 on_complete: Optional[Callable] = None):
        super().__init__(duration, easing, on_complete)
        
        self.start_value = start_value
        self.end_value = end_value
        self.on_update = on_update
        self.current_value = start_value
    
    def update(self, current_time: float) -> bool:
        """Update animation, return True if complete"""
        if not self.running:
            return False
        
        elapsed = current_time - self.start_time
        progress = min(elapsed / self.duration, 1.0)
        
        # Apply easing
        eased_progress = self._apply_easing(progress)
        
        # Calculate current value
        self.current_value = (self.start_value + 
                            (self.end_value - self.start_value) * eased_progress)
        
        # Call update callback
        if self.on_update:
            self.on_update(self.current_value)
        
        # Check if complete
        if progress >= 1.0:
            self.running = False
            if self.on_complete:
                self.on_complete()
            return True
        
        return False
    
    def _apply_easing(self, t: float) -> float:
        """Apply easing function to progress"""
        if self.easing == EasingFunction.LINEAR:
            return t
        
        elif self.easing == EasingFunction.EASE_IN:
            return t * t
        
        elif self.easing == EasingFunction.EASE_OUT:
            return 1 - (1 - t) * (1 - t)
        
        elif self.easing == EasingFunction.EASE_IN_OUT:
            if t < 0.5:
                return 2 * t * t
            else:
                return 1 - (-2 * t + 2) ** 2 / 2
        
        elif self.easing == EasingFunction.BOUNCE:
            if t < 1 / 2.75:
                return 7.5625 * t * t
            elif t < 2 / 2.75:
                t -= 1.5 / 2.75
                return 7.5625 * t * t + 0.75
            elif t < 2.5 / 2.75:
                t -= 2.25 / 2.75
                return 7.5625 * t * t + 0.9375
            else:
                t -= 2.625 / 2.75
                return 7.5625 * t * t + 0.984375
        
        elif self.easing == EasingFunction.ELASTIC:
            if t == 0 or t == 1:
                return t
            return -math.pow(2, 10 * t - 10) * math.sin((t * 10 - 10.75) * (2 * math.pi) / 3)
        
        return t
    
    def start(self, start_time: float):
        """Start animation"""
        self.start_time = start_time
        self.running = True
        self.current_value = self.start_value
    
    def stop(self):
        """Stop animation"""
        self.running = False

class FadeAnimation(ValueAnimation):
    """Fade in/out animation"""
    
    def __init__(self, target, duration: float = 0.5,
                 start_alpha: float = 0.0, end_alpha: float = 1.0,
                 easing: EasingFunction = EasingFunction.EASE_IN_OUT):
        super().__init__(start_alpha, end_alpha, duration, easing)
        
        self.target = target
    
    def update(self, current_time: float) -> bool:
        complete = super().update(current_time)
        
        # Apply alpha to target if it has set_alpha method
        if hasattr(self.target, 'set_alpha'):
            self.target.set_alpha(int(self.current_value * 255))
        
        return complete

class SlideAnimation(ValueAnimation):
    """Slide animation for UI elements"""
    
    def __init__(self, target, duration: float = 0.3,
                 start_pos: tuple = None, end_pos: tuple = None,
                 easing: EasingFunction = EasingFunction.EASE_OUT):
        
        # Default to sliding in from left
        if start_pos is None:
            start_pos = (-target.rect.width, target.rect.y)
        if end_pos is None:
            end_pos = (target.rect.x, target.rect.y)
        
        # Create animations for x and y separately
        self.x_animation = ValueAnimation(
            start_pos[0], end_pos[0], duration, easing
        )
        self.y_animation = ValueAnimation(
            start_pos[1], end_pos[1], duration, easing
        )
        
        self.target = target
        self.duration = duration
        self.easing = easing
        self.on_complete = None
        self.start_time = 0
        self.running = False
    
    def update(self, current_time: float) -> bool:
        if not self.running:
            return False
        
        # Update both animations
        x_complete = self.x_animation.update(current_time)
        y_complete = self.y_animation.update(current_time)
        
        # Update target position
        if hasattr(self.target, 'set_position'):
            self.target.set_position(
                int(self.x_animation.current_value),
                int(self.y_animation.current_value)
            )
        
        # Check if complete
        if x_complete and y_complete:
            self.running = False
            if self.on_complete:
                self.on_complete()
            return True
        
        return False
    
    def start(self, start_time: float):
        """Start animation"""
        self.start_time = start_time
        self.running = True
        self.x_animation.start(start_time)
        self.y_animation.start(start_time)

class AnimationManager:
    """Manages multiple animations"""
    
    def __init__(self):
        self.animations = []
        self.current_time = 0
    
    def add(self, animation: Animation) -> Animation:
        """Add animation to manager"""
        animation.start(self.current_time)
        self.animations.append(animation)
        return animation
    
    def remove(self, animation: Animation):
        """Remove animation from manager"""
        if animation in self.animations:
            self.animations.remove(animation)
    
    def update(self, dt: float):
        """Update all animations"""
        self.current_time += dt
        
        # Update animations and remove completed ones
        completed = []
        for animation in self.animations:
            if animation.update(self.current_time):
                completed.append(animation)
        
        for animation in completed:
            self.animations.remove(animation)
    
    def clear(self):
        """Clear all animations"""
        self.animations.clear()
    
    def create_fade_in(self, target, duration: float = 0.5) -> FadeAnimation:
        """Create fade in animation"""
        return FadeAnimation(target, duration, 0.0, 1.0)
    
    def create_fade_out(self, target, duration: float = 0.5) -> FadeAnimation:
        """Create fade out animation"""
        return FadeAnimation(target, duration, 1.0, 0.0)
    
    def create_slide_in(self, target, direction: str = 'left', 
                       duration: float = 0.3) -> SlideAnimation:
        """Create slide in animation from specified direction"""
        screen_width = pygame.display.get_surface().get_width()
        screen_height = pygame.display.get_surface().get_height()
        
        if direction == 'left':
            start_pos = (-target.rect.width, target.rect.y)
        elif direction == 'right':
            start_pos = (screen_width, target.rect.y)
        elif direction == 'top':
            start_pos = (target.rect.x, -target.rect.height)
        elif direction == 'bottom':
            start_pos = (target.rect.x, screen_height)
        else:
            start_pos = (target.rect.x, target.rect.y)
        
        end_pos = (target.rect.x, target.rect.y)
        
        return SlideAnimation(target, duration, start_pos, end_pos)
    
    def is_animating(self, target: Any) -> bool:
        """Check if target is currently being animated"""
        for animation in self.animations:
            if hasattr(animation, 'target') and animation.target == target:
                return True
        return False