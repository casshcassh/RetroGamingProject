# bluetooth/__init__.py
from typing import Optional
from .bt_manager import BluetoothManager
from .pairing_manager import PairingManager, BluetoothDevice, DeviceStatus
from .file_transfer import FileTransferManager
from .protocol import BluetoothProtocol, Message, MessageType, ProtocolVersion

class BluetoothService:
    """Main Bluetooth service combining messaging, pairing, file transfer, and protocol"""
    
    def __init__(self, device_name="RetroGame", private_key=""):
        self.device_name = device_name
        self.protocol = BluetoothProtocol(device_name, private_key)
        self.messenger = BluetoothManager(device_name)
        self.pairing = PairingManager(device_name)
        self.file_transfer = FileTransferManager(self.messenger)
        self._running = False
        
        # Register protocol handlers
        self._setup_handlers()
        
    def _setup_handlers(self):
        """Setup message handlers for different message types"""
        
        def handle_text(message: Message):
            print(f"Text message from {message.header.sender}: {message.data.get('text')}")
            # Store message in messenger
            self.messenger.messages.append({
                'type': 'TEXT',
                'content': message.data.get('text'),
                'sender': message.header.sender,
                'timestamp': message.header.timestamp,
                'read': False
            })
            # Send acknowledgement
            return self.protocol.create_acknowledge(message.header.message_id, recipient=message.header.sender)
        
        def handle_score(message: Message):
            print(f"Score share from {message.header.sender}: {message.data.get('score')}")
            self.messenger.messages.append({
                'type': 'SCORE',
                'content': f"Score: {message.data.get('score')} in {message.data.get('game_id')}",
                'sender': message.header.sender,
                'timestamp': message.header.timestamp,
                'read': False
            })
            return self.protocol.create_acknowledge(message.header.message_id, recipient=message.header.sender)
        
        def handle_file_start(message: Message):
            print(f"File transfer start: {message.data.get('filename')}")
            # Let file_transfer manager handle it
            self.file_transfer.handle_incoming_transfer(message.data, message.header.sender)
            return self.protocol.create_acknowledge(message.header.message_id, recipient=message.header.sender)
        
        def handle_file_chunk(message: Message):
            # Let file_transfer manager handle it
            self.file_transfer.handle_incoming_transfer(message.data, message.header.sender)
            return None  # No ack for chunks to avoid flooding
        
        def handle_game_invite(message: Message):
            print(f"Game invite: {message.data.get('game_name')} from {message.header.sender}")
            self.messenger.messages.append({
                'type': 'GAME_INVITE',
                'content': f"Invite to play {message.data.get('game_name')}",
                'sender': message.header.sender,
                'timestamp': message.header.timestamp,
                'read': False,
                'invite_code': message.data.get('invite_code')
            })
            return self.protocol.create_acknowledge(message.header.message_id, recipient=message.header.sender)
        
        # Register handlers
        self.protocol.register_handler(MessageType.TEXT, handle_text)
        self.protocol.register_handler(MessageType.SCORE_SHARE, handle_score)
        self.protocol.register_handler(MessageType.FILE_TRANSFER_START, handle_file_start)
        self.protocol.register_handler(MessageType.FILE_CHUNK, handle_file_chunk)
        self.protocol.register_handler(MessageType.GAME_INVITE, handle_game_invite)
        
    def start(self):
        """Start all Bluetooth services"""
        if self._running:
            return
            
        print(f"Starting Bluetooth service as '{self.device_name}'")
        self.messenger.start_server()
        self.pairing.discover_devices()
        self.file_transfer.receive_file()
        self._running = True
        
    def stop(self):
        """Stop all Bluetooth services"""
        if not self._running:
            return
            
        print("Stopping Bluetooth service")
        self.messenger.stop_server()
        self._running = False
        
    def get_all_devices(self):
        """Get all known devices with status"""
        return list(self.pairing.devices.values())
    
    def get_connected_devices(self):
        """Get currently connected devices"""
        return self.pairing.get_connected_devices()
    
    def send_message(self, message: str, message_type: str = "TEXT", target=None) -> bool:
        """Send a text message using the protocol"""
        if message_type == "TEXT":
            msg = self.protocol.create_text_message(message, target or "")
        elif message_type == "SCORE":
            # Parse score from message
            try:
                score = int(message)
                msg = self.protocol.create_score_share("flappy_bird", score, 1, self.device_name, target or "")
            except:
                msg = self.protocol.create_text_message(message, target or "")
        else:
            msg = self.protocol.create_text_message(message, target or "")
        
        return self.messenger.send_message(msg.to_json(), message_type, target)
    
    def send_message_to_trusted(self, message: str, message_type: str = "TEXT") -> int:
        """Send message to all trusted connected devices"""
        sent_count = 0
        for device in self.pairing.get_connected_devices():
            if device.trusted or self.pairing.is_device_trusted(device.address):
                success = self.send_message(message, message_type, device.address)
                if success:
                    sent_count += 1
        return sent_count
    
    def broadcast_score(self, score: int, game_id: str = "flappy_bird"):
        """Broadcast high score to all connected devices"""
        msg = self.protocol.create_score_share(game_id, score, 1, self.device_name)
        self.messenger.broadcast_score(score)  # Simple broadcast
        self.messenger.send_message(msg.to_json(), "SCORE")  # Protocol broadcast
        
    def pair_with_device(self, address: str) -> bool:
        """Pair with a device"""
        return self.pairing.pair_device(address)
    
    def connect_to_device(self, address: str) -> bool:
        """Connect to a paired device"""
        return self.pairing.connect_device(address)
    
    def send_file(self, filepath: str, target=None, description="") -> Optional[str]:
        """Send a file to connected device"""
        return self.file_transfer.send_file(filepath, target or "", description)
    
    def get_messages(self, unread_only=False):
        """Get messages from messenger"""
        return self.messenger.get_messages(unread_only)
    
    def has_new_messages(self) -> bool:
        """Check if there are unread messages"""
        return self.messenger.has_new_messages()
    
    def get_transfers(self) -> list:
        """Get active file transfers"""
        return self.file_transfer.get_active_transfers()
    
    def get_protocol_info(self) -> dict:
        """Get protocol information"""
        return self.protocol.get_protocol_info()

# Export all classes
__all__ = [
    'BluetoothService',
    'BluetoothManager',
    'PairingManager', 
    'FileTransferManager',
    'BluetoothProtocol',
    'Message',
    'MessageType',
    'ProtocolVersion',
    'BluetoothDevice',
    'DeviceStatus'
]