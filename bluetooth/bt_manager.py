"""
Bluetooth Manager for messaging and communication
"""

import time
import threading
import json
from typing import List, Dict, Optional, Callable

class BluetoothManager:
    """Manages Bluetooth messaging between devices"""
    
    def __init__(self, device_name="RetroGame"):
        self.device_name = device_name
        self.messages = []
        self.connected_devices = []
        self.running = False
        self.callbacks = []
        
        # Message types
        self.MSG_TYPE_TEXT = "TEXT"
        self.MSG_TYPE_SCORE = "SCORE"
        self.MSG_TYPE_FILE = "FILE"
        
        print(f"BluetoothManager initialized for '{device_name}' (mock mode)")
    
    def start_server(self):
        """Start Bluetooth server (mock)"""
        self.running = True
        print(f"Bluetooth server started as '{self.device_name}' (mock)")
        
        # Simulate receiving a message after a few seconds (for testing)
        def simulate_message():
            time.sleep(10)
            if self.running:
                self.messages.append({
                    'type': self.MSG_TYPE_TEXT,
                    'content': 'Hello from another device!',
                    'sender': '00:11:22:33:44:55',
                    'timestamp': time.time(),
                    'read': False
                })
                print("Mock: Received test message")
        
        thread = threading.Thread(target=simulate_message, daemon=True)
        thread.start()
    
    def stop_server(self):
        """Stop Bluetooth server"""
        self.running = False
        print("Bluetooth server stopped (mock)")
    
    def send_message(self, message: str, msg_type: str = "TEXT", target=None) -> bool:
        """Send a message (mock)"""
        print(f"Mock: Sending {msg_type} message: {message[:50]}...")
        
        # Add to own messages as sent
        self.messages.append({
            'type': msg_type,
            'content': message,
            'sender': self.device_name,
            'timestamp': time.time(),
            'read': True,
            'outgoing': True
        })
        
        return True
    
    def broadcast_score(self, score: int):
        """Broadcast high score (mock)"""
        print(f"Mock: Broadcasting score: {score}")
        self.send_message(str(score), self.MSG_TYPE_SCORE)
    
    def get_messages(self, unread_only=False) -> List[Dict]:
        """Get all messages"""
        if unread_only:
            return [m for m in self.messages if not m.get('read', False)]
        return self.messages
    
    def has_new_messages(self) -> bool:
        """Check if there are unread messages"""
        return any(not m.get('read', False) for m in self.messages)
    
    def mark_as_read(self, index: int):
        """Mark a message as read"""
        if 0 <= index < len(self.messages):
            self.messages[index]['read'] = True
    
    def register_callback(self, callback: Callable):
        """Register callback for new messages"""
        if callback not in self.callbacks:
            self.callbacks.append(callback)
    
    def get_connected_devices(self) -> List[str]:
        """Get list of connected devices (mock)"""
        return self.connected_devices