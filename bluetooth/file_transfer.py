"""
File transfer system for Bluetooth file sharing
"""
import os
import json
import time
import hashlib
import threading
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass
from enum import Enum
import bluetooth

class TransferStatus(Enum):
    PENDING = "pending"
    TRANSFERRING = "transferring"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class FileTransfer:
    """Represents a file transfer operation"""
    id: str
    filename: str
    filesize: int
    source: str
    destination: str
    status: TransferStatus
    progress: float  # 0.0 to 1.0
    transferred_bytes: int
    checksum: Optional[str]
    timestamp: float
    error: Optional[str] = None

class FileTransferManager:
    """Manages Bluetooth file transfers between devices"""
    
    def __init__(self, messenger):
        """
        Initialize file transfer manager
        
        Args:
            messenger: BluetoothMessenger instance for communication
        """
        self.messenger = messenger
        self.transfers: Dict[str, FileTransfer] = {}
        self.active_transfers: List[str] = []
        
        # Transfer settings
        self.chunk_size = 4096  # 4KB chunks
        self.max_retries = 3
        self.timeout = 30.0  # seconds
        
        # Callbacks
        self.progress_callbacks: List[Callable] = []
        self.completion_callbacks: List[Callable] = []
        
        # Thread safety
        self.transfer_lock = threading.Lock()
        
        # Statistics
        self.stats = {
            'total_transfers': 0,
            'successful': 0,
            'failed': 0,
            'total_bytes': 0
        }
    
    def send_file(self, filepath: str, target_address: str, 
                 description: str = "") -> Optional[str]:
        """
        Send a file to another device
        
        Args:
            filepath: Path to file to send
            target_address: Bluetooth address of target device
            description: Optional file description
            
        Returns:
            Transfer ID if started successfully, None otherwise
        """
        try:
            # Verify file exists
            if not os.path.exists(filepath):
                print(f"File not found: {filepath}")
                return None
            
            # Get file info
            filename = os.path.basename(filepath)
            filesize = os.path.getsize(filepath)
            
            # Generate transfer ID
            transfer_id = self._generate_transfer_id(filename, target_address)
            
            # Create transfer record
            transfer = FileTransfer(
                id=transfer_id,
                filename=filename,
                filesize=filesize,
                source=self.messenger.device_name,
                destination=target_address,
                status=TransferStatus.PENDING,
                progress=0.0,
                transferred_bytes=0,
                checksum=self._calculate_file_checksum(filepath),
                timestamp=time.time()
            )
            
            with self.transfer_lock:
                self.transfers[transfer_id] = transfer
                self.stats['total_transfers'] += 1
            
            # Start transfer in background thread
            thread = threading.Thread(
                target=self._send_file_thread,
                args=(transfer_id, filepath, target_address, description),
                daemon=True
            )
            thread.start()
            
            print(f"Started file transfer: {filename} to {target_address}")
            return transfer_id
            
        except Exception as e:
            print(f"Error starting file transfer: {e}")
            return None
    
    def _send_file_thread(self, transfer_id: str, filepath: str, 
                         target_address: str, description: str):
        """Background thread for sending a file"""
        try:
            with self.transfer_lock:
                transfer = self.transfers[transfer_id]
                transfer.status = TransferStatus.TRANSFERRING
                self.active_transfers.append(transfer_id)
            
            # Send metadata first
            metadata = {
                'type': 'file_transfer_start',
                'transfer_id': transfer_id,
                'filename': transfer.filename,
                'filesize': transfer.filesize,
                'checksum': transfer.checksum,
                'description': description,
                'timestamp': time.time(),
                'chunk_size': self.chunk_size
            }
            
            # Send metadata via messenger
            if not self.messenger.send_message(target_address, json.dumps(metadata)):
                raise Exception("Failed to send file metadata")
            
            # Wait for ready signal
            ready = self._wait_for_ready(target_address, transfer_id)
            if not ready:
                raise Exception("Target device not ready")
            
            # Send file in chunks
            with open(filepath, 'rb') as f:
                chunk_number = 0
                
                while True:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                    
                    # Prepare chunk data
                    chunk_data = {
                        'type': 'file_chunk',
                        'transfer_id': transfer_id,
                        'chunk_number': chunk_number,
                        'chunk_size': len(chunk),
                        'data': chunk.hex()  # Convert binary to hex for JSON
                    }
                    
                    # Send chunk with retry logic
                    success = False
                    for attempt in range(self.max_retries):
                        if self.messenger.send_message(target_address, json.dumps(chunk_data)):
                            success = True
                            break
                        time.sleep(0.1 * (attempt + 1))
                    
                    if not success:
                        raise Exception(f"Failed to send chunk {chunk_number}")
                    
                    # Update progress
                    chunk_number += 1
                    transferred = chunk_number * self.chunk_size
                    progress = min(transferred / transfer.filesize, 1.0)
                    
                    with self.transfer_lock:
                        transfer = self.transfers[transfer_id]
                        transfer.transferred_bytes = min(transferred, transfer.filesize)
                        transfer.progress = progress
                    
                    # Notify progress
                    self._notify_progress(transfer_id, progress)
            
            # Send completion signal
            completion = {
                'type': 'file_transfer_complete',
                'transfer_id': transfer_id,
                'success': True
            }
            
            self.messenger.send_message(target_address, json.dumps(completion))
            
            # Update transfer status
            with self.transfer_lock:
                transfer = self.transfers[transfer_id]
                transfer.status = TransferStatus.COMPLETED
                transfer.progress = 1.0
                transfer.transferred_bytes = transfer.filesize
                self.active_transfers.remove(transfer_id)
                self.stats['successful'] += 1
                self.stats['total_bytes'] += transfer.filesize
            
            print(f"File transfer completed: {transfer.filename}")
            self._notify_completion(transfer_id, True)
            
        except Exception as e:
            # Handle failure
            with self.transfer_lock:
                if transfer_id in self.transfers:
                    transfer = self.transfers[transfer_id]
                    transfer.status = TransferStatus.FAILED
                    transfer.error = str(e)
                    if transfer_id in self.active_transfers:
                        self.active_transfers.remove(transfer_id)
                    self.stats['failed'] += 1
            
            print(f"File transfer failed: {e}")
            self._notify_completion(transfer_id, False, str(e))
    
    def _wait_for_ready(self, target_address: str, transfer_id: str, 
                       timeout: float = 10.0) -> bool:
        """Wait for target device to signal ready"""
        start_time = time.time()
        
        # This would normally listen for a ready message
        # For now, we'll simulate by waiting a bit
        time.sleep(0.5)
        
        # Check if timeout expired
        if time.time() - start_time > timeout:
            return False
        
        return True
    
    def receive_file(self, save_directory: str = "received_files"):
        """
        Start listening for incoming file transfers
        
        Args:
            save_directory: Where to save received files
            
        Returns:
            Thread that handles receiving
        """
        os.makedirs(save_directory, exist_ok=True)
        
        def receive_thread():
            print(f"File receiver started, saving to: {save_directory}")
            
            while True:
                # This would normally listen for file transfer messages
                # For now, we'll just sleep and check periodically
                time.sleep(1.0)
                
                # In a real implementation, you would:
                # 1. Listen for metadata messages
                # 2. Create file and prepare to receive
                # 3. Receive chunks and write to file
                # 4. Verify checksum and complete transfer
        
        thread = threading.Thread(target=receive_thread, daemon=True)
        thread.start()
        return thread
    
    def handle_incoming_transfer(self, message: dict, sender_address: str):
        """Handle incoming file transfer message"""
        msg_type = message.get('type')
        
        if msg_type == 'file_transfer_start':
            self._handle_transfer_start(message, sender_address)
        elif msg_type == 'file_chunk':
            self._handle_file_chunk(message, sender_address)
        elif msg_type == 'file_transfer_complete':
            self._handle_transfer_complete(message, sender_address)
    
    def _handle_transfer_start(self, message: dict, sender_address: str):
        """Handle transfer start message"""
        transfer_id = message.get('transfer_id')
        filename = message.get('filename')
        filesize = message.get('filesize')
        
        print(f"Incoming file transfer: {filename} ({filesize} bytes)")
        
        # For now, just acknowledge
        # In real implementation, you'd create file and send ready signal
    
    def cancel_transfer(self, transfer_id: str) -> bool:
        """Cancel an ongoing transfer"""
        with self.transfer_lock:
            if transfer_id not in self.transfers:
                return False
            
            transfer = self.transfers[transfer_id]
            if transfer.status not in [TransferStatus.PENDING, TransferStatus.TRANSFERRING]:
                return False
            
            transfer.status = TransferStatus.CANCELLED
            if transfer_id in self.active_transfers:
                self.active_transfers.remove(transfer_id)
            
            # Send cancellation to other device if possible
            # (This would require sending a cancellation message)
        
        print(f"Cancelled transfer: {transfer_id}")
        return True
    
    def get_transfer(self, transfer_id: str) -> Optional[FileTransfer]:
        """Get transfer by ID"""
        with self.transfer_lock:
            return self.transfers.get(transfer_id)
    
    def get_active_transfers(self) -> List[FileTransfer]:
        """Get list of active transfers"""
        with self.transfer_lock:
            return [self.transfers[tid] for tid in self.active_transfers 
                   if tid in self.transfers]
    
    def get_transfer_history(self, limit: int = 10) -> List[FileTransfer]:
        """Get recent transfer history"""
        with self.transfer_lock:
            all_transfers = list(self.transfers.values())
            all_transfers.sort(key=lambda x: x.timestamp, reverse=True)
            return all_transfers[:limit]
    
    def add_progress_callback(self, callback: Callable):
        """Add callback for transfer progress updates"""
        if callback not in self.progress_callbacks:
            self.progress_callbacks.append(callback)
    
    def add_completion_callback(self, callback: Callable):
        """Add callback for transfer completion"""
        if callback not in self.completion_callbacks:
            self.completion_callbacks.append(callback)
    
    def _notify_progress(self, transfer_id: str, progress: float):
        """Notify progress callbacks"""
        transfer = self.get_transfer(transfer_id)
        if not transfer:
            return
        
        for callback in self.progress_callbacks:
            try:
                callback(transfer, progress)
            except Exception as e:
                print(f"Error in progress callback: {e}")
    
    def _notify_completion(self, transfer_id: str, success: bool, error: str = None):
        """Notify completion callbacks"""
        transfer = self.get_transfer(transfer_id)
        if not transfer:
            return
        
        for callback in self.completion_callbacks:
            try:
                callback(transfer, success, error)
            except Exception as e:
                print(f"Error in completion callback: {e}")
    
    def _generate_transfer_id(self, filename: str, target: str) -> str:
        """Generate unique transfer ID"""
        timestamp = int(time.time() * 1000)
        unique_str = f"{filename}_{target}_{timestamp}"
        return hashlib.md5(unique_str.encode()).hexdigest()[:16]
    
    def _calculate_file_checksum(self, filepath: str) -> str:
        """Calculate MD5 checksum of file"""
        hash_md5 = hashlib.md5()
        
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        
        return hash_md5.hexdigest()
    
    def get_statistics(self) -> Dict[str, any]:
        """Get transfer statistics"""
        with self.transfer_lock:
            return self.stats.copy()
    
    def clear_completed_transfers(self, older_than_days: int = 7):
        """Clear old completed transfers"""
        cutoff_time = time.time() - (older_than_days * 24 * 3600)
        
        with self.transfer_lock:
            to_remove = []
            
            for transfer_id, transfer in self.transfers.items():
                if (transfer.status in [TransferStatus.COMPLETED, TransferStatus.FAILED, TransferStatus.CANCELLED] and
                    transfer.timestamp < cutoff_time):
                    to_remove.append(transfer_id)
            
            for transfer_id in to_remove:
                del self.transfers[transfer_id]
            
            if to_remove:
                print(f"Cleared {len(to_remove)} old transfers")