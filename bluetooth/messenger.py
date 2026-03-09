"""
Bluetooth messenger for device-to-device communication
Auto-selects between real and mock implementation
"""

import threading
import time
import platform
from typing import List, Dict, Any, Optional

# Detect if running on Windows (where real bluetooth isn't available)
IS_WINDOWS = platform.system() == 'Windows'

if IS_WINDOWS:
    # Use mock bluetooth on Windows
    import sys
    import os
    # Add the project root to path if needed
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from tests.mock_bluetooth import discover_devices, lookup_name, BluetoothSocket
    import tests.mock_bluetooth as bluetooth
    print("ℹ Using mock Bluetooth for Windows development")
else:
    # Use real bluetooth on Raspberry Pi
    import bluetooth
    print("✓ Using real Bluetooth on Raspberry Pi")

class BluetoothMessenger:
    """Bluetooth messenger for device communication"""
    
    def __init__(self, device_name: str = "RetroGame"):
        self.device_name = device_name
        self.messages: List[Dict] = []
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.server_socket = None
        self.client_sockets = []
        
    def start_service(self):
        """Start Bluetooth service as a server"""
        self.running = True
        self.thread = threading.Thread(target=self._run_server, daemon=True)
        self.thread.start()
        print(f"Bluetooth service started as '{self.device_name}'")
    
    def _run_server(self):
        """Run Bluetooth server (runs in background thread)"""
        try:
            # Create server socket
            self.server_socket = BluetoothSocket(bluetooth.RFCOMM)
            self.server_socket.bind(("", 1))  # Bind to any address, port 1
            self.server_socket.listen(1)
            
            print(f"Bluetooth server listening on RFCOMM channel 1")
            
            while self.running:
                try:
                    # Accept connection (non-blocking with timeout)
                    self.server_socket.settimeout(1.0)
                    client_socket, client_info = self.server_socket.accept()
                    print(f"Connection from {client_info}")
                    
                    # Handle client in a new thread
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket,),
                        daemon=True
                    )
                    client_thread.start()
                    self.client_sockets.append(client_socket)
                    
                except Exception as e:
                    # Timeout or other error - just continue
                    pass
                    
        except Exception as e:
            if self.running:  # Only print if we're still supposed to be running
                print(f"Bluetooth server error: {e}")
    
    def _handle_client(self, client_socket):
        """Handle a connected client"""
        try:
            while self.running:
                try:
                    client_socket.settimeout(1.0)
                    data = client_socket.recv(1024)
                    if data:
                        message = data.decode('utf-8')
                        print(f"Received: {message}")
                        
                        # Parse message (format: "sender:content")
                        if ':' in message:
                            sender, content = message.split(':', 1)
                        else:
                            sender = "Unknown"
                            content = message
                        
                        self.messages.append({
                            'sender': sender,
                            'content': content,
                            'timestamp': time.time(),
                            'read': False
                        })
                except:
                    # Timeout - just continue
                    pass
        finally:
            client_socket.close()
    
    def stop_service(self):
        """Stop Bluetooth service"""
        self.running = False
        
        # Close all client sockets
        for sock in self.client_sockets:
            try:
                sock.close()
            except:
                pass
        
        # Close server socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        print("Bluetooth service stopped")
    
    def discover_devices(self, duration: int = 8) -> List[str]:
        """Discover nearby Bluetooth devices"""
        try:
            devices = discover_devices(duration=duration, lookup_names=True)
            return devices
        except Exception as e:
            print(f"Error discovering devices: {e}")
            return []
    
    def send_message(self, target_address: str, message: str) -> bool:
        """Send a message to another device"""
        try:
            sock = BluetoothSocket(bluetooth.RFCOMM)
            sock.connect((target_address, 1))
            data = f"{self.device_name}:{message}".encode('utf-8')
            sock.send(data)
            sock.close()
            return True
        except Exception as e:
            print(f"Error sending message: {e}")
            return False
    
    def get_messages(self) -> List[Dict]:
        """Get all received messages"""
        return self.messages
    
    def has_new_messages(self) -> bool:
        """Check if there are unread messages"""
        return any(not msg.get('read', False) for msg in self.messages)
    
    def mark_as_read(self, index: int):
        """Mark a message as read"""
        if 0 <= index < len(self.messages):
            self.messages[index]['read'] = True
    
    def broadcast_score(self, score: int):
        """Broadcast a high score to nearby devices"""
        message = f"HIGH_SCORE:{score}"
        # In a real implementation, this would broadcast to all nearby devices
        print(f"Broadcasting score: {score}")
        
        # For now, just add to own messages as a demo
        self.messages.append({
            'sender': 'SELF',
            'content': f"Your score {score} was broadcast",
            'timestamp': time.time(),
            'read': False
        })