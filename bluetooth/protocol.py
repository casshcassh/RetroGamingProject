"""
Bluetooth communication protocol definitions
"""
import json
import hashlib
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime

class MessageType(Enum):
    """Types of messages in the protocol"""
    TEXT = "text"
    FILE_TRANSFER_START = "file_transfer_start"
    FILE_CHUNK = "file_chunk"
    FILE_TRANSFER_COMPLETE = "file_transfer_complete"
    FILE_TRANSFER_CANCEL = "file_transfer_cancel"
    GAME_INVITE = "game_invite"
    GAME_STATE_SYNC = "game_state_sync"
    SCORE_SHARE = "score_share"
    SAVE_SHARE = "save_share"
    SYSTEM_COMMAND = "system_command"
    ACKNOWLEDGE = "acknowledge"
    ERROR = "error"

class ProtocolVersion(Enum):
    """Protocol versions"""
    V1_0 = "1.0"
    V1_1 = "1.1"
    V2_0 = "2.0"

@dataclass
class MessageHeader:
    """Message header with metadata"""
    version: str = ProtocolVersion.V1_0.value
    message_id: str = ""
    timestamp: float = 0.0
    sender: str = ""
    recipient: str = ""
    requires_ack: bool = True
    is_response: bool = False
    response_to: str = ""
    priority: int = 1  # 1=low, 2=normal, 3=high, 4=critical

@dataclass
class Message:
    """Base message structure"""
    header: MessageHeader
    type: str
    data: Dict[str, Any]
    signature: Optional[str] = None
    
    def to_json(self) -> str:
        """Convert message to JSON string"""
        message_dict = {
            'header': asdict(self.header),
            'type': self.type,
            'data': self.data,
            'signature': self.signature
        }
        return json.dumps(message_dict)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Message':
        """Create message from JSON string"""
        data = json.loads(json_str)
        
        header_data = data.get('header', {})
        header = MessageHeader(**header_data)
        
        return cls(
            header=header,
            type=data.get('type', ''),
            data=data.get('data', {}),
            signature=data.get('signature')
        )

class BluetoothProtocol:
    """Handles Bluetooth protocol encoding/decoding"""
    
    def __init__(self, device_name: str, private_key: str = ""):
        """
        Initialize protocol handler
        
        Args:
            device_name: Name of this device
            private_key: Private key for message signing (optional)
        """
        self.device_name = device_name
        self.private_key = private_key
        self.message_counter = 0
        
        # Message handlers
        self.handlers = {}
        
        # Message history (for deduplication)
        self.received_messages = set()
        self.max_history = 1000
    
    def create_message(self, msg_type: MessageType, data: Dict[str, Any], 
                      recipient: str = "", requires_ack: bool = True,
                      priority: int = 1) -> Message:
        """
        Create a new message
        
        Args:
            msg_type: Type of message
            data: Message payload data
            recipient: Recipient device name/address
            requires_ack: Whether message requires acknowledgement
            priority: Message priority (1-4)
            
        Returns:
            Message object
        """
        self.message_counter += 1
        
        header = MessageHeader(
            version=ProtocolVersion.V2_0.value,
            message_id=f"{self.device_name}_{self.message_counter}_{int(time.time())}",
            timestamp=time.time(),
            sender=self.device_name,
            recipient=recipient,
            requires_ack=requires_ack,
            priority=priority
        )
        
        message = Message(
            header=header,
            type=msg_type.value,
            data=data
        )
        
        # Sign message if private key is available
        if self.private_key:
            message.signature = self._sign_message(message)
        
        return message
    
    def parse_message(self, json_str: str) -> Optional[Message]:
        """
        Parse JSON string into Message object
        
        Args:
            json_str: JSON string to parse
            
        Returns:
            Message object or None if invalid
        """
        try:
            message = Message.from_json(json_str)
            
            # Check for duplicate
            if message.header.message_id in self.received_messages:
                return None
            
            # Validate message
            if not self._validate_message(message):
                return None
            
            # Add to received messages
            self.received_messages.add(message.header.message_id)
            if len(self.received_messages) > self.max_history:
                # Remove oldest message
                self.received_messages.pop()
            
            return message
            
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            print(f"Error parsing message: {e}")
            return None
    
    def create_text_message(self, text: str, recipient: str = "") -> Message:
        """Create a text message"""
        data = {
            'text': text,
            'length': len(text)
        }
        return self.create_message(MessageType.TEXT, data, recipient)
    
    def create_file_transfer_start(self, filename: str, filesize: int, 
                                  checksum: str, description: str = "",
                                  recipient: str = "") -> Message:
        """Create file transfer start message"""
        data = {
            'filename': filename,
            'filesize': filesize,
            'checksum': checksum,
            'description': description,
            'chunk_size': 4096  # Default chunk size
        }
        return self.create_message(MessageType.FILE_TRANSFER_START, data, recipient)
    
    def create_file_chunk(self, transfer_id: str, chunk_number: int,
                         chunk_data: bytes, recipient: str = "") -> Message:
        """Create file chunk message"""
        data = {
            'transfer_id': transfer_id,
            'chunk_number': chunk_number,
            'chunk_size': len(chunk_data),
            'data': chunk_data.hex()  # Convert to hex for JSON
        }
        return self.create_message(MessageType.FILE_CHUNK, data, recipient, priority=3)
    
    def create_game_invite(self, game_id: str, game_name: str,
                          max_players: int = 2, recipient: str = "") -> Message:
        """Create game invite message"""
        data = {
            'game_id': game_id,
            'game_name': game_name,
            'max_players': max_players,
            'invite_code': self._generate_invite_code()
        }
        return self.create_message(MessageType.GAME_INVITE, data, recipient)
    
    def create_score_share(self, game_id: str, score: int, level: int = 1,
                          player_name: str = "", recipient: str = "") -> Message:
        """Create score sharing message"""
        data = {
            'game_id': game_id,
            'score': score,
            'level': level,
            'player_name': player_name or self.device_name,
            'timestamp': time.time()
        }
        return self.create_message(MessageType.SCORE_SHARE, data, recipient)
    
    def create_save_share(self, game_id: str, save_data: Dict[str, Any],
                         description: str = "", recipient: str = "") -> Message:
        """Create game save sharing message"""
        data = {
            'game_id': game_id,
            'save_data': save_data,
            'description': description,
            'timestamp': time.time(),
            'checksum': self._calculate_data_checksum(save_data)
        }
        return self.create_message(MessageType.SAVE_SHARE, data, recipient)
    
    def create_acknowledge(self, original_message_id: str, 
                          success: bool = True, error: str = "",
                          recipient: str = "") -> Message:
        """Create acknowledgement message"""
        data = {
            'original_message_id': original_message_id,
            'success': success,
            'error': error,
            'ack_time': time.time()
        }
        
        header = MessageHeader(
            version=ProtocolVersion.V2_0.value,
            message_id=f"ack_{original_message_id}",
            timestamp=time.time(),
            sender=self.device_name,
            recipient=recipient,
            requires_ack=False,
            is_response=True,
            response_to=original_message_id
        )
        
        message = Message(
            header=header,
            type=MessageType.ACKNOWLEDGE.value,
            data=data
        )
        
        if self.private_key:
            message.signature = self._sign_message(message)
        
        return message
    
    def create_error_message(self, error_code: str, error_message: str,
                            original_message_id: str = "", 
                            recipient: str = "") -> Message:
        """Create error message"""
        data = {
            'error_code': error_code,
            'error_message': error_message,
            'original_message_id': original_message_id,
            'timestamp': time.time()
        }
        
        header = MessageHeader(
            version=ProtocolVersion.V2_0.value,
            message_id=f"err_{int(time.time())}",
            timestamp=time.time(),
            sender=self.device_name,
            recipient=recipient,
            requires_ack=False,
            is_response=bool(original_message_id),
            response_to=original_message_id or ""
        )
        
        message = Message(
            header=header,
            type=MessageType.ERROR.value,
            data=data
        )
        
        if self.private_key:
            message.signature = self._sign_message(message)
        
        return message
    
    def _validate_message(self, message: Message) -> bool:
        """Validate message integrity"""
        # Check required fields
        if not message.header.message_id:
            return False
        
        if not message.type:
            return False
        
        # Check timestamp (reject very old or future messages)
        current_time = time.time()
        if (message.header.timestamp < current_time - 3600 or  # Older than 1 hour
            message.header.timestamp > current_time + 60):     # More than 1 minute in future
            return False
        
        # Verify signature if present
        if message.signature:
            if not self._verify_signature(message):
                return False
        
        return True
    
    def _sign_message(self, message: Message) -> str:
        """Sign message with private key"""
        if not self.private_key:
            return ""
        
        # Create string to sign
        sign_string = f"{message.header.message_id}:{message.header.timestamp}:{message.type}"
        
        # Simple signing for demonstration
        # In production, use proper cryptographic signing
        return hashlib.sha256((sign_string + self.private_key).encode()).hexdigest()
    
    def _verify_signature(self, message: Message) -> bool:
        """Verify message signature"""
        if not message.signature:
            return False
        
        # Without knowing the sender's public key, we can't properly verify
        # This is a placeholder for proper signature verification
        return True
    
    def _generate_invite_code(self) -> str:
        """Generate unique game invite code"""
        import random
        import string
        
        chars = string.ascii_uppercase + string.digits
        return ''.join(random.choice(chars) for _ in range(6))
    
    def _calculate_data_checksum(self, data: Dict[str, Any]) -> str:
        """Calculate checksum for data"""
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.md5(data_str.encode()).hexdigest()
    
    def register_handler(self, msg_type: MessageType, handler):
        """Register message handler"""
        self.handlers[msg_type] = handler
    
    def handle_message(self, message: Message) -> Optional[Message]:
        """Handle incoming message with registered handler"""
        try:
            msg_type = MessageType(message.type)
            
            if msg_type in self.handlers:
                return self.handlers[msg_type](message)
            else:
                # Default handling for unhandled message types
                print(f"No handler for message type: {msg_type}")
                return None
                
        except ValueError:
            print(f"Unknown message type: {message.type}")
            return None
    
    def get_protocol_info(self) -> Dict[str, Any]:
        """Get protocol information"""
        return {
            'version': ProtocolVersion.V2_0.value,
            'device_name': self.device_name,
            'supported_message_types': [t.value for t in MessageType],
            'message_counter': self.message_counter,
            'received_messages': len(self.received_messages)
        }