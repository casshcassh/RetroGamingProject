"""
Battery monitoring for power management
"""
import os
import time
import threading
from typing import Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class BatteryStatus(Enum):
    CHARGING = "charging"
    DISCHARGING = "discharging"
    FULL = "full"
    UNKNOWN = "unknown"

@dataclass
class BatteryInfo:
    level: float  # 0.0 to 100.0
    status: BatteryStatus
    voltage: Optional[float]  # Volts
    current: Optional[float]  # Amps
    temperature: Optional[float]  #°C
    time_remaining: Optional[float]  # Minutes
    power_source: str  # "battery" or "ac"

class BatteryMonitor:
    def __init__(self, update_interval: float = 5.0):
        """
        Initialize battery monitor
        
        Args:
            update_interval: How often to check battery status (seconds)
        """
        self.update_interval = update_interval
        self.battery_info = BatteryInfo(
            level=100.0,
            status=BatteryStatus.UNKNOWN,
            voltage=None,
            current=None,
            temperature=None,
            time_remaining=None,
            power_source="ac"
        )
        
        # Warning thresholds
        self.warning_level = 20.0  # Warn at 20%
        self.critical_level = 10.0  # Critical at 10%
        self.shutdown_level = 5.0  # Shutdown at 5% (if enabled)
        
        # History for trend analysis
        self.level_history = []
        self.max_history = 60
        
        # Monitoring thread
        self.running = False
        self.monitor_thread: Optional[threading.Thread] = None
        
        # Event callbacks
        self.warning_callbacks = []
        self.critical_callbacks = []
        
        # Initialize
        self._find_battery_path()
        self.update()
    
    def _find_battery_path(self):
        """Find battery sysfs path"""
        # Common battery paths on Raspberry Pi/Linux
        possible_paths = [
            '/sys/class/power_supply/BAT0',
            '/sys/class/power_supply/battery',
            '/sys/class/power_supply/axp20x-battery',  # Common on Pi
            '/proc/acpi/battery/BAT0'
        ]
        
        self.battery_path = None
        self.ac_path = None
        
        for path in possible_paths:
            if os.path.exists(path):
                self.battery_path = path
                print(f"Found battery at: {path}")
                break
        
        # Find AC power path
        ac_paths = [
            '/sys/class/power_supply/AC',
            '/sys/class/power_supply/ac',
            '/sys/class/power_supply/axp20x-ac'
        ]
        
        for path in ac_paths:
            if os.path.exists(path):
                self.ac_path = path
                print(f"Found AC power at: {path}")
                break
        
        if not self.battery_path:
            print("Warning: No battery found, assuming AC power")
    
    def update(self):
        """Update battery information"""
        if not self.battery_path:
            # No battery, assume AC power
            self.battery_info.level = 100.0
            self.battery_info.status = BatteryStatus.FULL
            self.battery_info.power_source = "ac"
            return
        
        try:
            # Read capacity
            capacity_file = os.path.join(self.battery_path, 'capacity')
            if os.path.exists(capacity_file):
                with open(capacity_file, 'r') as f:
                    self.battery_info.level = float(f.read().strip())
            
            # Read status
            status_file = os.path.join(self.battery_path, 'status')
            if os.path.exists(status_file):
                with open(status_file, 'r') as f:
                    status_str = f.read().strip().lower()
                    
                    if 'charging' in status_str:
                        self.battery_info.status = BatteryStatus.CHARGING
                    elif 'discharging' in status_str:
                        self.battery_info.status = BatteryStatus.DISCHARGING
                    elif 'full' in status_str:
                        self.battery_info.status = BatteryStatus.FULL
                    else:
                        self.battery_info.status = BatteryStatus.UNKNOWN
            
            # Read voltage
            voltage_file = os.path.join(self.battery_path, 'voltage_now')
            if os.path.exists(voltage_file):
                with open(voltage_file, 'r') as f:
                    # Convert from µV to V
                    self.battery_info.voltage = float(f.read().strip()) / 1000000.0
            
            # Read current
            current_file = os.path.join(self.battery_path, 'current_now')
            if os.path.exists(current_file):
                with open(current_file, 'r') as f:
                    # Convert from µA to A
                    self.battery_info.current = float(f.read().strip()) / 1000000.0
            
            # Determine power source
            if self.ac_path:
                online_file = os.path.join(self.ac_path, 'online')
                if os.path.exists(online_file):
                    with open(online_file, 'r') as f:
                        is_online = int(f.read().strip())
                        self.battery_info.power_source = "ac" if is_online else "battery"
                else:
                    # Guess from status
                    self.battery_info.power_source = "ac" if self.battery_info.status == BatteryStatus.CHARGING else "battery"
            
            # Estimate time remaining
            self._estimate_time_remaining()
            
            # Update history
            self.level_history.append(self.battery_info.level)
            if len(self.level_history) > self.max_history:
                self.level_history.pop(0)
            
            # Check warnings
            self._check_warnings()
            
        except Exception as e:
            print(f"Error reading battery info: {e}")
    
    def _estimate_time_remaining(self):
        """Estimate battery time remaining"""
        if (self.battery_info.status != BatteryStatus.DISCHARGING or
            not self.battery_info.current or
            not self.battery_info.voltage):
            self.battery_info.time_remaining = None
            return
        
        # Calculate power (Watts)
        power = self.battery_info.voltage * abs(self.battery_info.current)
        
        if power <= 0:
            self.battery_info.time_remaining = None
            return
        
        # Very rough estimate - assumes linear discharge
        # This would need battery capacity info for accuracy
        remaining_energy = (self.battery_info.level / 100.0) * 10.0  # Assume 10Wh battery
        
        # Time in hours = energy / power
        hours_remaining = remaining_energy / power
        self.battery_info.time_remaining = hours_remaining * 60  # Convert to minutes
    
    def _check_warnings(self):
        """Check for battery warnings and trigger callbacks"""
        if self.battery_info.power_source == "ac":
            return
        
        level = self.battery_info.level
        
        if level <= self.critical_level:
            for callback in self.critical_callbacks:
                try:
                    callback(level, "critical")
                except Exception as e:
                    print(f"Error in critical callback: {e}")
        
        elif level <= self.warning_level:
            for callback in self.warning_callbacks:
                try:
                    callback(level, "warning")
                except Exception as e:
                    print(f"Error in warning callback: {e}")
    
    def start_monitoring(self):
        """Start background monitoring thread"""
        if self.running:
            return
        
        self.running = True
        self.monitor_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitor_thread.start()
        print("Battery monitoring started")
    
    def stop_monitoring(self):
        """Stop monitoring thread"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        print("Battery monitoring stopped")
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.running:
            self.update()
            time.sleep(self.update_interval)
    
    def get_info(self) -> BatteryInfo:
        """Get current battery information"""
        return self.battery_info
    
    def get_level(self) -> float:
        """Get battery level (0-100)"""
        return self.battery_info.level
    
    def get_status(self) -> BatteryStatus:
        """Get battery status"""
        return self.battery_info.status
    
    def is_charging(self) -> bool:
        """Check if battery is charging"""
        return self.battery_info.status == BatteryStatus.CHARGING
    
    def is_on_battery(self) -> bool:
        """Check if running on battery power"""
        return self.battery_info.power_source == "battery"
    
    def get_time_remaining(self) -> Optional[float]:
        """Get estimated time remaining in minutes"""
        return self.battery_info.time_remaining
    
    def get_discharge_rate(self) -> Optional[float]:
        """Get discharge rate in % per hour"""
        if len(self.level_history) < 2:
            return None
        
        # Calculate average discharge over history
        total_change = self.level_history[0] - self.level_history[-1]
        time_hours = (len(self.level_history) * self.update_interval) / 3600
        
        if time_hours <= 0:
            return None
        
        return abs(total_change) / time_hours
    
    def add_warning_callback(self, callback):
        """Add callback for battery warnings"""
        if callback not in self.warning_callbacks:
            self.warning_callbacks.append(callback)
    
    def add_critical_callback(self, callback):
        """Add callback for critical battery level"""
        if callback not in self.critical_callbacks:
            self.critical_callbacks.append(callback)
    
    def set_warning_level(self, level: float):
        """Set warning level threshold"""
        self.warning_level = max(0.0, min(100.0, level))
    
    def set_critical_level(self, level: float):
        """Set critical level threshold"""
        self.critical_level = max(0.0, min(100.0, level))
    
    def should_shutdown(self) -> bool:
        """Check if system should shutdown due to low battery"""
        return (self.is_on_battery() and 
                self.battery_info.level <= self.shutdown_level)
    
    def get_summary(self) -> dict:
        """Get battery summary for display"""
        status_map = {
            BatteryStatus.CHARGING: "Charging",
            BatteryStatus.DISCHARGING: "Discharging",
            BatteryStatus.FULL: "Full",
            BatteryStatus.UNKNOWN: "Unknown"
        }
        
        return {
            'level': f"{self.battery_info.level:.1f}%",
            'status': status_map[self.battery_info.status],
            'source': self.battery_info.power_source.upper(),
            'voltage': f"{self.battery_info.voltage:.2f}V" if self.battery_info.voltage else "N/A",
            'time_remaining': f"{self.battery_info.time_remaining:.0f} min" if self.battery_info.time_remaining else "N/A",
            'warning': self.battery_info.level <= self.warning_level,
            'critical': self.battery_info.level <= self.critical_level
        }
    
    def cleanup(self):
        """Cleanup resources"""
        self.stop_monitoring()