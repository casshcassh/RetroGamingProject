"""
Logging system for debugging and monitoring
"""
import logging
import os
import sys
import time
from datetime import datetime
from typing import Optional, Dict, Any
from logging.handlers import RotatingFileHandler

class Logger:
    """Custom logger for Retro Gaming System"""
    
    # Log levels
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL
    
    # Color codes for console output
    COLORS = {
        'DEBUG': '\033[94m',     # Blue
        'INFO': '\033[92m',      # Green
        'WARNING': '\033[93m',   # Yellow
        'ERROR': '\033[91m',     # Red
        'CRITICAL': '\033[95m',  # Magenta
        'RESET': '\033[0m'       # Reset
    }
    
    def __init__(self, name: str = "retro_gaming", 
                 log_dir: str = "logs",
                 max_file_size: int = 10 * 1024 * 1024,  # 10MB
                 backup_count: int = 5):
        """
        Initialize logger
        
        Args:
            name: Logger name
            log_dir: Directory for log files
            max_file_size: Maximum log file size in bytes
            backup_count: Number of backup files to keep
        """
        self.name = name
        self.log_dir = log_dir
        
        # Create log directory if it doesn't exist
        os.makedirs(log_dir, exist_ok=True)
        
        # Configure logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()  # Remove any existing handlers
        
        # File handler (rotating files)
        log_file = os.path.join(log_dir, f"{name}.log")
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_file_size,
            backupCount=backup_count
        )
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler (colored output)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Formatters
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_formatter = ColoredFormatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        
        file_handler.setFormatter(file_formatter)
        console_handler.setFormatter(console_formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # Performance tracking
        self.timers: Dict[str, float] = {}
        self.counters: Dict[str, int] = {}
        
        self.info(f"Logger initialized: {name}")
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        extra = self._format_extra(kwargs)
        self.logger.debug(f"{message}{extra}")
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        extra = self._format_extra(kwargs)
        self.logger.info(f"{message}{extra}")
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        extra = self._format_extra(kwargs)
        self.logger.warning(f"{message}{extra}")
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        extra = self._format_extra(kwargs)
        self.logger.error(f"{message}{extra}")
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        extra = self._format_extra(kwargs)
        self.logger.critical(f"{message}{extra}")
    
    def _format_extra(self, kwargs: Dict[str, Any]) -> str:
        """Format extra keyword arguments for logging"""
        if not kwargs:
            return ""
        
        formatted = []
        for key, value in kwargs.items():
            if isinstance(value, (int, float)):
                formatted.append(f"{key}={value}")
            else:
                formatted.append(f"{key}='{value}'")
        
        return f" [{', '.join(formatted)}]"
    
    def start_timer(self, name: str):
        """Start a performance timer"""
        self.timers[name] = time.time()
        self.debug(f"Timer started: {name}")
    
    def stop_timer(self, name: str) -> Optional[float]:
        """Stop timer and return elapsed time in seconds"""
        if name not in self.timers:
            self.warning(f"Timer not found: {name}")
            return None
        
        elapsed = time.time() - self.timers[name]
        del self.timers[name]
        
        self.debug(f"Timer stopped: {name}", elapsed=f"{elapsed:.3f}s")
        return elapsed
    
    def increment_counter(self, name: str, amount: int = 1):
        """Increment a counter"""
        if name not in self.counters:
            self.counters[name] = 0
        
        self.counters[name] += amount
    
    def get_counter(self, name: str) -> int:
        """Get counter value"""
        return self.counters.get(name, 0)
    
    def reset_counter(self, name: str):
        """Reset counter to zero"""
        if name in self.counters:
            self.counters[name] = 0
    
    def log_performance(self, fps: float, frame_time: float):
        """Log performance metrics"""
        if fps < 30:
            self.warning(f"Low FPS: {fps:.1f}", frame_time=f"{frame_time:.3f}s")
        elif fps < 50:
            self.info(f"Moderate FPS: {fps:.1f}", frame_time=f"{frame_time:.3f}s")
        else:
            self.debug(f"Good FPS: {fps:.1f}", frame_time=f"{frame_time:.3f}s")
    
    def log_system_info(self, system_monitor):
        """Log system information"""
        stats = system_monitor.get_stats()
        
        self.info("System status",
                  cpu_temp=f"{stats.cpu_temp:.1f}°C",
                  cpu_usage=f"{stats.cpu_usage:.1f}%",
                  memory=f"{stats.memory_usage:.1f}%",
                  battery=f"{stats.battery_level}%" if stats.battery_level else "AC")
    
    def log_game_event(self, game_name: str, event: str, **kwargs):
        """Log game-specific event"""
        self.info(f"Game event: {game_name} - {event}", **kwargs)
    
    def get_log_file_path(self) -> str:
        """Get path to current log file"""
        return os.path.join(self.log_dir, f"{self.name}.log")
    
    def get_log_contents(self, lines: int = 100) -> str:
        """Get recent log contents"""
        try:
            with open(self.get_log_file_path(), 'r') as f:
                all_lines = f.readlines()
                recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
                return ''.join(recent_lines)
        except Exception as e:
            return f"Error reading log file: {e}"
    
    def cleanup(self):
        """Cleanup logger resources"""
        for handler in self.logger.handlers:
            handler.close()
        
        self.info("Logger cleanup complete")

class ColoredFormatter(logging.Formatter):
    """Custom formatter with colored output"""
    
    def format(self, record):
        # Get color for log level
        color = Logger.COLORS.get(record.levelname, Logger.COLORS['RESET'])
        reset = Logger.COLORS['RESET']
        
        # Format message with color
        message = super().format(record)
        return f"{color}{message}{reset}"

# Global logger instance
_default_logger = None

def get_logger(name: str = "retro_gaming") -> Logger:
    """Get or create global logger instance"""
    global _default_logger
    if _default_logger is None:
        _default_logger = Logger(name)
    return _default_logger