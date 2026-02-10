"""
Performance optimization utilities
"""
import time
import psutil
import os
import pygame
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum

class OptimizationLevel(Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"

@dataclass
class PerformanceStats:
    fps: float
    frame_time: float
    cpu_usage: float
    memory_usage: float
    gpu_memory: float
    draw_calls: int
    sprite_count: int
    buffer_swaps: int

class PerformanceOptimizer:
    """Optimizes game performance for Raspberry Pi"""
    
    def __init__(self, target_fps: int = 60):
        """
        Initialize performance optimizer
        
        Args:
            target_fps: Target frames per second
        """
        self.target_fps = target_fps
        self.optimization_level = OptimizationLevel.NONE
        
        # Performance tracking
        self.frame_times: List[float] = []
        self.max_history = 60
        
        # Optimization settings
        self.optimizations = {
            'reduce_sprite_count': False,
            'simplify_collision': False,
            'lower_resolution': False,
            'reduce_particles': False,
            'disable_shadows': True,
            'limit_ai_complexity': False,
            'reduce_sound_channels': False
        }
        
        # Adaptive settings
        self.adaptive_enabled = True
        self.fps_threshold_low = 45
        self.fps_threshold_high = 55
        
        # Performance warnings
        self.warnings_enabled = True
        self.warning_fps = 30
        
        # Initialize Pygame optimizations
        self._init_pygame_optimizations()
    
    def _init_pygame_optimizations(self):
        """Initialize Pygame-specific optimizations"""
        # Use hardware acceleration if available
        pygame.display.init()
        
        # Set some global Pygame flags
        os.environ['PYGAME_BLEND_ALPHA_SDL2'] = '1'
        
        # Disable mouse cursor for better performance
        pygame.mouse.set_visible(False)
    
    def update_frame_time(self, frame_time: float):
        """Update frame time statistics"""
        self.frame_times.append(frame_time)
        if len(self.frame_times) > self.max_history:
            self.frame_times.pop(0)
    
    def get_current_fps(self) -> float:
        """Calculate current FPS"""
        if not self.frame_times:
            return 0.0
        
        avg_frame_time = sum(self.frame_times) / len(self.frame_times)
        return 1.0 / avg_frame_time if avg_frame_time > 0 else 0.0
    
    def get_average_fps(self, frames: int = 10) -> float:
        """Get average FPS over specified number of frames"""
        if not self.frame_times or frames <= 0:
            return 0.0
        
        frames = min(frames, len(self.frame_times))
        recent_times = self.frame_times[-frames:]
        avg_time = sum(recent_times) / len(recent_times)
        return 1.0 / avg_time if avg_time > 0 else 0.0
    
    def is_performance_good(self) -> bool:
        """Check if performance is acceptable"""
        current_fps = self.get_current_fps()
        return current_fps >= self.fps_threshold_low
    
    def is_performance_critical(self) -> bool:
        """Check if performance is critically low"""
        current_fps = self.get_current_fps()
        return current_fps < self.warning_fps
    
    def adapt_optimization_level(self):
        """Adaptively adjust optimization level based on performance"""
        if not self.adaptive_enabled:
            return
        
        current_fps = self.get_current_fps()
        
        if current_fps < self.fps_threshold_low:
            # Performance is low, increase optimization
            self._increase_optimization()
        elif current_fps > self.fps_threshold_high:
            # Performance is good, decrease optimization
            self._decrease_optimization()
    
    def _increase_optimization(self):
        """Increase optimization level"""
        if self.optimization_level == OptimizationLevel.NONE:
            self.optimization_level = OptimizationLevel.LOW
            self._apply_low_optimizations()
        elif self.optimization_level == OptimizationLevel.LOW:
            self.optimization_level = OptimizationLevel.MEDIUM
            self._apply_medium_optimizations()
        elif self.optimization_level == OptimizationLevel.MEDIUM:
            self.optimization_level = OptimizationLevel.HIGH
            self._apply_high_optimizations()
        elif self.optimization_level == OptimizationLevel.HIGH:
            self.optimization_level = OptimizationLevel.EXTREME
            self._apply_extreme_optimizations()
        
        print(f"Optimization increased to: {self.optimization_level.value}")
    
    def _decrease_optimization(self):
        """Decrease optimization level"""
        if self.optimization_level == OptimizationLevel.EXTREME:
            self.optimization_level = OptimizationLevel.HIGH
            self._apply_high_optimizations()
        elif self.optimization_level == OptimizationLevel.HIGH:
            self.optimization_level = OptimizationLevel.MEDIUM
            self._apply_medium_optimizations()
        elif self.optimization_level == OptimizationLevel.MEDIUM:
            self.optimization_level = OptimizationLevel.LOW
            self._apply_low_optimizations()
        elif self.optimization_level == OptimizationLevel.LOW:
            self.optimization_level = OptimizationLevel.NONE
            self._apply_no_optimizations()
        
        print(f"Optimization decreased to: {self.optimization_level.value}")
    
    def _apply_no_optimizations(self):
        """Apply no optimizations (best quality)"""
        self.optimizations.update({
            'reduce_sprite_count': False,
            'simplify_collision': False,
            'lower_resolution': False,
            'reduce_particles': False,
            'disable_shadows': False,
            'limit_ai_complexity': False,
            'reduce_sound_channels': False
        })
    
    def _apply_low_optimizations(self):
        """Apply low-level optimizations"""
        self.optimizations.update({
            'reduce_sprite_count': False,
            'simplify_collision': False,
            'lower_resolution': False,
            'reduce_particles': True,
            'disable_shadows': True,
            'limit_ai_complexity': False,
            'reduce_sound_channels': True
        })
    
    def _apply_medium_optimizations(self):
        """Apply medium-level optimizations"""
        self.optimizations.update({
            'reduce_sprite_count': True,
            'simplify_collision': True,
            'lower_resolution': False,
            'reduce_particles': True,
            'disable_shadows': True,
            'limit_ai_complexity': True,
            'reduce_sound_channels': True
        })
    
    def _apply_high_optimizations(self):
        """Apply high-level optimizations"""
        self.optimizations.update({
            'reduce_sprite_count': True,
            'simplify_collision': True,
            'lower_resolution': True,
            'reduce_particles': True,
            'disable_shadows': True,
            'limit_ai_complexity': True,
            'reduce_sound_channels': True
        })
    
    def _apply_extreme_optimizations(self):
        """Apply extreme optimizations"""
        self.optimizations.update({
            'reduce_sprite_count': True,
            'simplify_collision': True,
            'lower_resolution': True,
            'reduce_particles': True,
            'disable_shadows': True,
            'limit_ai_complexity': True,
            'reduce_sound_channels': True
        })
    
    def optimize_sprite_rendering(self, sprite_group) -> int:
        """Optimize sprite rendering, return number of sprites culled"""
        if not self.optimizations['reduce_sprite_count']:
            return 0
        
        # Simple optimization: don't draw sprites that are far off-screen
        # In a real implementation, you'd implement viewport culling
        
        return 0
    
    def optimize_collision_detection(self, objects: List) -> List:
        """Optimize collision detection"""
        if not self.optimizations['simplify_collision']:
            return objects
        
        # Simple optimization: use bounding boxes instead of pixel-perfect
        # or reduce collision checks
        
        return objects
    
    def get_resolution_scale(self) -> float:
        """Get resolution scale factor based on optimization level"""
        if self.optimizations['lower_resolution']:
            if self.optimization_level == OptimizationLevel.HIGH:
                return 0.75
            elif self.optimization_level == OptimizationLevel.EXTREME:
                return 0.5
        return 1.0
    
    def get_max_particles(self) -> int:
        """Get maximum number of particles based on optimization"""
        if not self.optimizations['reduce_particles']:
            return 1000
        
        if self.optimization_level == OptimizationLevel.LOW:
            return 500
        elif self.optimization_level == OptimizationLevel.MEDIUM:
            return 250
        elif self.optimization_level == OptimizationLevel.HIGH:
            return 100
        else:  # EXTREME
            return 50
    
    def get_ai_complexity_limit(self) -> int:
        """Get AI complexity limit"""
        if not self.optimizations['limit_ai_complexity']:
            return 100  # No limit effectively
        
        if self.optimization_level == OptimizationLevel.MEDIUM:
            return 50
        elif self.optimization_level == OptimizationLevel.HIGH:
            return 25
        else:  # EXTREME
            return 10
    
    def get_sound_channel_limit(self) -> int:
        """Get maximum number of simultaneous sound channels"""
        if not self.optimizations['reduce_sound_channels']:
            return 16
        
        return 8
    
    def get_system_load(self) -> Dict[str, float]:
        """Get current system load"""
        return {
            'cpu_percent': psutil.cpu_percent(),
            'memory_percent': psutil.virtual_memory().percent,
            'cpu_freq': psutil.cpu_freq().current if psutil.cpu_freq() else 0,
            'cpu_temp': self._get_cpu_temp()
        }
    
    def _get_cpu_temp(self) -> Optional[float]:
        """Get CPU temperature in Celsius"""
        try:
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                return int(f.read()) / 1000.0
        except:
            return None
    
    def optimize_memory(self):
        """Optimize memory usage"""
        import gc
        
        # Run garbage collection
        collected = gc.collect()
        
        # Clear unused Pygame surfaces
        pygame.display.flip()  # This can help free some resources
        
        return collected
    
    def create_performance_profile(self, duration: float = 5.0) -> Dict[str, any]:
        """Create performance profile over specified duration"""
        import threading
        
        profile_data = {
            'start_time': time.time(),
            'fps_samples': [],
            'cpu_samples': [],
            'memory_samples': [],
            'frame_time_samples': []
        }
        
        stop_event = threading.Event()
        
        def sampling_thread():
            while not stop_event.is_set():
                # Sample performance metrics
                profile_data['fps_samples'].append(self.get_current_fps())
                profile_data['cpu_samples'].append(psutil.cpu_percent())
                profile_data['memory_samples'].append(psutil.virtual_memory().percent)
                
                if self.frame_times:
                    profile_data['frame_time_samples'].append(self.frame_times[-1])
                
                time.sleep(0.1)  # Sample every 100ms
        
        # Start sampling thread
        sampler = threading.Thread(target=sampling_thread, daemon=True)
        sampler.start()
        
        # Wait for duration
        time.sleep(duration)
        stop_event.set()
        sampler.join(timeout=1.0)
        
        # Calculate statistics
        profile_data['end_time'] = time.time()
        profile_data['duration'] = profile_data['end_time'] - profile_data['start_time']
        
        if profile_data['fps_samples']:
            profile_data['avg_fps'] = sum(profile_data['fps_samples']) / len(profile_data['fps_samples'])
            profile_data['min_fps'] = min(profile_data['fps_samples'])
            profile_data['max_fps'] = max(profile_data['fps_samples'])
        else:
            profile_data['avg_fps'] = 0
            profile_data['min_fps'] = 0
            profile_data['max_fps'] = 0
        
        return profile_data
    
    def get_optimization_summary(self) -> Dict[str, any]:
        """Get summary of current optimization settings"""
        return {
            'level': self.optimization_level.value,
            'current_fps': self.get_current_fps(),
            'target_fps': self.target_fps,
            'adaptive_enabled': self.adaptive_enabled,
            'optimizations': self.optimizations.copy(),
            'system_load': self.get_system_load()
        }
    
    def set_target_fps(self, fps: int):
        """Set target FPS"""
        self.target_fps = fps
    
    def set_optimization_level(self, level: OptimizationLevel):
        """Manually set optimization level"""
        self.optimization_level = level
        
        if level == OptimizationLevel.NONE:
            self._apply_no_optimizations()
        elif level == OptimizationLevel.LOW:
            self._apply_low_optimizations()
        elif level == OptimizationLevel.MEDIUM:
            self._apply_medium_optimizations()
        elif level == OptimizationLevel.HIGH:
            self._apply_high_optimizations()
        elif level == OptimizationLevel.EXTREME:
            self._apply_extreme_optimizations()
    
    def enable_adaptive_optimization(self, enabled: bool = True):
        """Enable or disable adaptive optimization"""
        self.adaptive_enabled = enabled
    
    def set_fps_thresholds(self, low: int, high: int):
        """Set FPS thresholds for adaptive optimization"""
        self.fps_threshold_low = low
        self.fps_threshold_high = high
    
    def cleanup(self):
        """Cleanup optimizer resources"""
        self.frame_times.clear()
        print("Performance optimizer cleanup complete")

# Global optimizer instance
_default_optimizer = None

def get_optimizer(target_fps: int = 60) -> PerformanceOptimizer:
    """Get or create global optimizer instance"""
    global _default_optimizer
    if _default_optimizer is None:
        _default_optimizer = PerformanceOptimizer(target_fps)
    return _default_optimizer