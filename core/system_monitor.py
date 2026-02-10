"""
System monitoring for performance, temperature, and battery
"""
import os
import time
import threading
import psutil
from typing import Dict, List, Optional
from dataclasses import dataclass

@dataclass
class SystemStats:
    cpu_temp: float
    cpu_usage: float
    memory_usage: float
    gpu_memory: float
    disk_usage: float
    fps: float
    battery_level: Optional[float]
    battery_status: str
    uptime: float

class SystemMonitor:
    def __init__(self, update_interval: float = 2.0):
        self.update_interval = update_interval
        self.stats = SystemStats(
            cpu_temp=0.0,
            cpu_usage=0.0,
            memory_usage=0.0,
            gpu_memory=0.0,
            disk_usage=0.0,
            fps=0.0,
            battery_level=None,
            battery_status="unknown",
            uptime=0.0
        )
        
        self.fps_history: List[float] = []
        self.max_history = 60
        self.running = False
        self.monitor_thread: Optional[threading.Thread] = None
        
        # Performance warnings
        self.warnings = []
        self.warning_thresholds = {
            'cpu_temp': 75.0,  # °C
            'cpu_usage': 90.0,  # %
            'memory_usage': 85.0,  # %
            'battery_level': 15.0  # %
        }
    
    def start_monitoring(self):
        """Start background monitoring thread"""
        if self.running:
            return
        
        self.running = True
        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self.monitor_thread.start()
        print("System monitoring started")
    
    def stop_monitoring(self):
        """Stop monitoring thread"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        print("System monitoring stopped")
    
    def _monitor_loop(self):
        """Background monitoring loop"""
        while self.running:
            self._update_stats()
            self._check_warnings()
            time.sleep(self.update_interval)
    
    def _update_stats(self):
        """Update all system statistics"""
        # CPU Temperature
        try:
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                self.stats.cpu_temp = int(f.read()) / 1000.0
        except:
            self.stats.cpu_temp = 0.0
        
        # CPU Usage
        self.stats.cpu_usage = psutil.cpu_percent(interval=0.1)
        
        # Memory Usage
        mem = psutil.virtual_memory()
        self.stats.memory_usage = mem.percent
        
        # GPU Memory (Raspberry Pi specific)
        try:
            with open('/sys/module/vc_mem/parameters/allocated', 'r') as f:
                allocated = int(f.read())
            with open('/sys/module/vc_mem/parameters/total', 'r') as f:
                total = int(f.read())
            self.stats.gpu_memory = (allocated / total) * 100 if total > 0 else 0
        except:
            self.stats.gpu_memory = 0.0
        
        # Disk Usage
        disk = psutil.disk_usage('/')
        self.stats.disk_usage = disk.percent
        
        # Battery
        self._update_battery_stats()
        
        # Uptime
        self.stats.uptime = time.time() - psutil.boot_time()
    
    def _update_battery_stats(self):
        """Update battery statistics"""
        # Try different battery paths (common on Pi)
        battery_paths = [
            '/sys/class/power_supply/BAT0/',
            '/sys/class/power_supply/battery/',
            '/proc/acpi/battery/BAT0/'
        ]
        
        for path in battery_paths:
            if os.path.exists(path):
                try:
                    # Get capacity
                    with open(os.path.join(path, 'capacity'), 'r') as f:
                        self.stats.battery_level = float(f.read().strip())
                    
                    # Get status
                    with open(os.path.join(path, 'status'), 'r') as f:
                        self.stats.battery_status = f.read().strip().lower()
                    
                    return
                except:
                    pass
        
        # If no battery found
        self.stats.battery_level = None
        self.stats.battery_status = "ac_power"
    
    def _check_warnings(self):
        """Check for system warnings"""
        self.warnings.clear()
        
        if self.stats.cpu_temp > self.warning_thresholds['cpu_temp']:
            self.warnings.append(f"High CPU temperature: {self.stats.cpu_temp:.1f}°C")
        
        if self.stats.cpu_usage > self.warning_thresholds['cpu_usage']:
            self.warnings.append(f"High CPU usage: {self.stats.cpu_usage:.1f}%")
        
        if self.stats.memory_usage > self.warning_thresholds['memory_usage']:
            self.warnings.append(f"High memory usage: {self.stats.memory_usage:.1f}%")
        
        if (self.stats.battery_level is not None and 
            self.stats.battery_level < self.warning_thresholds['battery_level']):
            self.warnings.append(f"Low battery: {self.stats.battery_level:.1f}%")
    
    def update_fps(self, fps: float):
        """Update current FPS measurement"""
        self.stats.fps = fps
        self.fps_history.append(fps)
        if len(self.fps_history) > self.max_history:
            self.fps_history.pop(0)
    
    def get_average_fps(self, samples: int = 10) -> float:
        """Get average FPS over recent samples"""
        if not self.fps_history:
            return 0.0
        
        samples = min(samples, len(self.fps_history))
        recent = self.fps_history[-samples:]
        return sum(recent) / len(recent)
    
    def get_stats(self) -> SystemStats:
        """Get current system statistics"""
        return self.stats
    
    def get_warnings(self) -> List[str]:
        """Get current system warnings"""
        return self.warnings.copy()
    
    def get_performance_summary(self) -> Dict[str, any]:
        """Get performance summary for display"""
        return {
            'fps': self.stats.fps,
            'avg_fps': self.get_average_fps(),
            'cpu_temp': f"{self.stats.cpu_temp:.1f}°C",
            'cpu_usage': f"{self.stats.cpu_usage:.1f}%",
            'memory': f"{self.stats.memory_usage:.1f}%",
            'battery': f"{self.stats.battery_level:.1f}%" if self.stats.battery_level else "AC",
            'uptime': self._format_uptime(self.stats.uptime),
            'warnings': len(self.warnings)
        }
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime as human-readable string"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
    
    def is_overheating(self) -> bool:
        """Check if system is overheating"""
        return self.stats.cpu_temp > 80.0
    
    def is_battery_low(self) -> bool:
        """Check if battery is critically low"""
        return (self.stats.battery_level is not None and 
                self.stats.battery_level < 10.0)
    
    def cleanup(self):
        """Cleanup resources"""
        self.stop_monitoring()