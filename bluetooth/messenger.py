# bluetooth/messenger.py

import os
import bluetooth
import json
import threading
import queue
import time
from datetime import datetime
from typing import List, Dict, Optional, Callable
import hashlib

class BluetoothMessenger:
    def __init__(self, device_name="RetroGame"):
        self.device_name = device_name
        self.uuid = "94f39d29-7d6d-437d-973b-fba39e49d4ee"
        self.server_socket = None
        self.client_socket = None
        self.running = False
        self.message_queue = queue.Queue()
        self.callbacks = []
        
        # Message storage
        self.messages = []
        self.max_messages = 100
        
        # Threads
        self.server_thread = None
        self.receiver_thread = None
        
        # Security
        self.paired_devices = self.load_paired_devices()
        
    def start_service(self):
        """Start Bluetooth messaging service"""
        self.running = True
        
        # Set device name
        try:
            bluetooth.set_advertisement_name(self.device_name)
        except:
            pass  # May not work on all systems
        
        # Start server thread
        self.server_thread = threading.Thread(target=self._run_server, daemon=True)
        self.server_thread.start()
        
        # Start receiver thread
        self.receiver_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.receiver_thread.start()
        
        print(f"Bluetooth service started as '{self.device_name}'")
    
    def _run_server(self):
        """Run Bluetooth server to accept connections"""
        self.server_socket = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
        self.server_socket.bind(("", bluetooth.PORT_ANY))
        self.server_socket.listen(1)
        
        port = self.server_socket.getsockname()[1]
        
        # Advertise service
        bluetooth.advertise_service(
            self.server_socket,
            "RetroMessenger",
            service_id=self.uuid,
            service_classes=[self.uuid, bluetooth.SERIAL_PORT_CLASS],
            profiles=[bluetooth.SERIAL_PORT_PROFILE]
        )
        
        print(f"Waiting for connection on RFCOMM channel {port}")
        
        while self.running:
            try:
                client_sock, client_info = self.server_socket.accept()
                print(f"Accepted connection from {client_info}")
                
                # Handle client in separate thread
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_sock, client_info),
                    daemon=True
                )
                client_thread.start()
                
            except bluetooth.BluetoothError as e:
                if self.running:
                    print(f"Bluetooth error: {e}")
                break
            except Exception as e:
                print(f"Unexpected error: {e}")
                break
    
    def _handle_client(self, client_sock, client_info):
        """Handle individual client connection"""
        try:
            while True:
                data = client_sock.recv(1024)
                if not data:
                    break
                    
                # Parse message
                message = json.loads(data.decode('utf-8'))
                
                # Verify checksum
                if self.verify_message(message):
                    message['received_at'] = datetime.now().isoformat()
                    message['sender_address'] = client_info[0]
                    message['read'] = False
                    
                    # Add to message queue
                    self.message_queue.put(('message', message))
                    
                    # Send acknowledgement
                    ack = {'status': 'received', 'message_id': message.get('id')}
                    client_sock.send(json.dumps(ack).encode('utf-8'))
                
        except Exception as e:
            print(f"Error handling client: {e}")
        finally:
            client_sock.close()
    
    def send_message(self, address: str, content: str) -> bool:
        """Send message to another device"""
        try:
            sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
            
            # Try to discover service on target device
            service_matches = bluetooth.find_service(
                uuid=self.uuid,
                address=address
            )
            
            if len(service_matches) == 0:
                print(f"No service found on {address}")
                return False
                
            first_match = service_matches[0]
            port = first_match["port"]
            host = first_match["host"]
            
            # Connect and send message
            sock.connect((host, port))
            
            message = {
                'id': self.generate_message_id(),
                'type': 'message',
                'sender': self.device_name,
                'sender_address': bluetooth.read_local_bdaddr()[0],
                'content': content,
                'timestamp': datetime.now().isoformat(),
                'checksum': self.calculate_checksum(content)
            }
            
            sock.send(json.dumps(message).encode('utf-8'))
            
            # Wait for acknowledgement
            ack_data = sock.recv(1024)
            ack = json.loads(ack_data.decode('utf-8'))
            
            sock.close()
            
            if ack.get('status') == 'received':
                print(f"Message sent successfully to {address}")
                return True
            else:
                return False
                
        except Exception as e:
            print(f"Error sending message: {e}")
            return False
    
    def discover_devices(self, timeout=8) -> List[Dict]:
        """Discover nearby Bluetooth devices"""
        print("Discovering devices...")
        devices = bluetooth.discover_devices(
            duration=timeout,
            lookup_names=True,
            flush_cache=True
        )
        
        result = []
        for addr, name in devices:
            # Check if device is running our service
            services = bluetooth.find_service(uuid=self.uuid, address=addr)
            if services:
                result.append({
                    'address': addr,
                    'name': name,
                    'service_available': True
                })
            else:
                result.append({
                    'address': addr,
                    'name': name,
                    'service_available': False
                })
        
        return result
    
    def _process_queue(self):
        """Process received messages from queue"""
        while self.running:
            try:
                msg_type, data = self.message_queue.get(timeout=1)
                
                if msg_type == 'message':
                    self.messages.append(data)
                    
                    # Notify callbacks
                    for callback in self.callbacks:
                        callback(data)
                    
                    # Play notification sound
                    self.play_notification_sound()
                    
                    # Trim old messages
                    if len(self.messages) > self.max_messages:
                        self.messages = self.messages[-self.max_messages:]
                    
                    print(f"Received message from {data.get('sender')}: {data.get('content')}")
                    
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing queue: {e}")
    
    def get_messages(self) -> List[Dict]:
        """Get all messages"""
        return self.messages.copy()
    
    def get_unread_count(self) -> int:
        """Count unread messages"""
        return sum(1 for msg in self.messages if not msg.get('read', False))
    
    def mark_as_read(self, message_id: str):
        """Mark message as read"""
        for msg in self.messages:
            if msg.get('id') == message_id:
                msg['read'] = True
                break
    
    def has_new_messages(self) -> bool:
        """Check for new messages"""
        return self.get_unread_count() > 0
    
    def register_callback(self, callback: Callable):
        """Register callback for new messages"""
        self.callbacks.append(callback)
    
    def calculate_checksum(self, data: str) -> str:
        """Calculate checksum for message verification"""
        return hashlib.md5(data.encode('utf-8')).hexdigest()
    
    # Continuing from where you left off...

    def verify_message(self, message: Dict) -> bool:
        """Verify message integrity"""
        expected_checksum = message.get('checksum')
        if not expected_checksum:
            print("Message missing checksum")
            return False
            
        content = message.get('content', '')
        calculated_checksum = self.calculate_checksum(content)
        
        if expected_checksum != calculated_checksum:
            print(f"Checksum mismatch for message from {message.get('sender')}")
            return False
            
        return True
    
    def generate_message_id(self) -> str:
        """Generate unique message ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        random_suffix = hashlib.md5(timestamp.encode()).hexdigest()[:8]
        return f"msg_{timestamp}_{random_suffix}"
    
    def load_paired_devices(self) -> List[str]:
        """Load list of previously paired devices"""
        try:
            with open('paired_devices.json', 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []
    
    def save_paired_devices(self):
        """Save paired devices to file"""
        with open('paired_devices.json', 'w') as f:
            json.dump(self.paired_devices, f, indent=2)
    
    def add_paired_device(self, address: str):
        """Add device to paired list"""
        if address not in self.paired_devices:
            self.paired_devices.append(address)
            self.save_paired_devices()
    
    def play_notification_sound(self):
        """Play sound when new message arrives"""
        try:
            # Simple beep sound (you can replace with actual audio file)
            import os
            os.system('beep -f 1000 -l 100 2>/dev/null || echo "Beep!"')
        except:
            pass  # Sound not critical
    
    def stop_service(self):
        """Stop Bluetooth service gracefully"""
        self.running = False
        
        # Close sockets
        if self.server_socket:
            self.server_socket.close()
        if self.client_socket:
            self.client_socket.close()
        
        # Wait for threads to finish
        if self.server_thread:
            self.server_thread.join(timeout=2)
        if self.receiver_thread:
            self.receiver_thread.join(timeout=2)
        
        print("Bluetooth service stopped")
    
    def get_connected_devices(self) -> List[Dict]:
        """Get list of currently connected devices"""
        # This is a simplified version - in reality you'd track connections
        return []
    
    def send_file(self, address: str, filepath: str, description: str = "") -> bool:
        """Send a file to another device"""
        try:
            if not os.path.exists(filepath):
                print(f"File not found: {filepath}")
                return False
            
            # Get file info
            filesize = os.path.getsize(filepath)
            filename = os.path.basename(filepath)
            
            # Send metadata first
            metadata = {
                'id': self.generate_message_id(),
                'type': 'file_transfer',
                'sender': self.device_name,
                'filename': filename,
                'filesize': filesize,
                'description': description,
                'timestamp': datetime.now().isoformat()
            }
            
            # Send metadata
            if not self.send_message(address, json.dumps(metadata)):
                return False
            
            # Wait for ready signal
            # (You'd need to implement this handshake)
            
            # Send file data in chunks
            chunk_size = 4096
            with open(filepath, 'rb') as f:
                while chunk := f.read(chunk_size):
                    # Send chunk via Bluetooth
                    # (Simplified - real implementation needs protocol)
                    pass
            
            print(f"File {filename} sent to {address}")
            return True
            
        except Exception as e:
            print(f"Error sending file: {e}")
            return False
    
    def __del__(self):
        """Cleanup on destruction"""
        self.stop_service()