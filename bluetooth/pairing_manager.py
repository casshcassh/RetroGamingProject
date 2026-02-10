"""
Bluetooth device pairing and management
"""
import bluetooth
import json
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class DeviceStatus(Enum):
    UNPAIRED = "unpaired"
    PAIRED = "paired"
    CONNECTED = "connected"
    BLOCKED = "blocked"

@dataclass
class BluetoothDevice:
    """Represents a Bluetooth device"""
    address: str
    name: str
    status: DeviceStatus
    last_seen: float
    trusted: bool
    services: List[str]
    rssi: Optional[int] = None  # Signal strength

class PairingManager:
    """Manages Bluetooth device pairing and connections"""
    
    def __init__(self, device_name: str = "RetroGame"):
        """
        Initialize pairing manager
        
        Args:
            device_name: Name to advertise as
        """
        self.device_name = device_name
        self.devices: Dict[str, BluetoothDevice] = {}
        self.trusted_devices: List[str] = []
        
        # Discovery settings
        self.discovery_timeout = 8  # seconds
        self.scan_interval = 30  # seconds
        
        # Pairing settings
        self.pairing_timeout = 30  # seconds
        self.auto_pair = False
        
        # Load saved devices
        self._load_devices()
    
    def discover_devices(self, timeout: Optional[int] = None) -> List[BluetoothDevice]:
        """
        Discover nearby Bluetooth devices
        
        Args:
            timeout: Discovery timeout in seconds
            
        Returns:
            List of discovered devices
        """
        if timeout is None:
            timeout = self.discovery_timeout
        
        print(f"Discovering devices (timeout: {timeout}s)...")
        
        try:
            # Perform discovery
            discovered = bluetooth.discover_devices(
                duration=timeout,
                lookup_names=True,
                flush_cache=True
            )
            
            current_time = time.time()
            new_devices = []
            
            for address, name in discovered:
                # Update existing device or create new
                if address in self.devices:
                    device = self.devices[address]
                    device.name = name or device.name
                    device.last_seen = current_time
                else:
                    device = BluetoothDevice(
                        address=address,
                        name=name or "Unknown",
                        status=DeviceStatus.UNPAIRED,
                        last_seen=current_time,
                        trusted=False,
                        services=[]
                    )
                    self.devices[address] = device
                    new_devices.append(device)
                
                # Get signal strength if available
                try:
                    # This might require additional tools on some systems
                    pass
                except:
                    pass
            
            # Save updated device list
            self._save_devices()
            
            if new_devices:
                print(f"Found {len(new_devices)} new devices")
            else:
                print("No new devices found")
            
            return list(self.devices.values())
            
        except Exception as e:
            print(f"Error discovering devices: {e}")
            return []
    
    def pair_device(self, address: str) -> bool:
        """
        Pair with a device
        
        Args:
            address: Bluetooth address of device to pair with
            
        Returns:
            True if pairing successful
        """
        if address not in self.devices:
            print(f"Device {address} not found")
            return False
        
        device = self.devices[address]
        
        print(f"Attempting to pair with {device.name} ({address})...")
        
        try:
            # Note: Actual pairing process varies by platform
            # On Raspberry Pi, you might use bluez/bluetoothctl
            
            # For this example, we'll simulate pairing
            time.sleep(2)  # Simulate pairing process
            
            # Check if device is already paired
            paired_devices = self._get_paired_devices_system()
            if address in paired_devices:
                print(f"Already paired with {device.name}")
                device.status = DeviceStatus.PAIRED
                self._save_devices()
                return True
            
            # In a real implementation, you would:
            # 1. Start pairing process
            # 2. Handle PIN code exchange
            # 3. Verify pairing success
            
            # Simulate successful pairing
            device.status = DeviceStatus.PAIRED
            device.trusted = True
            
            # Add to trusted devices
            if address not in self.trusted_devices:
                self.trusted_devices.append(address)
            
            self._save_devices()
            print(f"Successfully paired with {device.name}")
            return True
            
        except Exception as e:
            print(f"Error pairing with device: {e}")
            return False
    
    def unpair_device(self, address: str) -> bool:
        """
        Unpair from a device
        
        Args:
            address: Bluetooth address of device to unpair
            
        Returns:
            True if unpairing successful
        """
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        
        print(f"Unpairing from {device.name}...")
        
        try:
            # Remove from system paired devices
            # This would use system commands like bluetoothctl
            
            # Update device status
            device.status = DeviceStatus.UNPAIRED
            device.trusted = False
            
            # Remove from trusted list
            if address in self.trusted_devices:
                self.trusted_devices.remove(address)
            
            self._save_devices()
            print(f"Unpaired from {device.name}")
            return True
            
        except Exception as e:
            print(f"Error unpairing device: {e}")
            return False
    
    def connect_device(self, address: str) -> bool:
        """
        Connect to a paired device
        
        Args:
            address: Bluetooth address of device to connect to
            
        Returns:
            True if connection successful
        """
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        
        if device.status != DeviceStatus.PAIRED:
            print(f"Cannot connect: device {device.name} is not paired")
            return False
        
        print(f"Connecting to {device.name}...")
        
        try:
            # In a real implementation, you would:
            # 1. Create Bluetooth socket
            # 2. Connect to device
            # 3. Establish RFCOMM connection
            
            # For this example, simulate connection
            time.sleep(1)
            
            device.status = DeviceStatus.CONNECTED
            self._save_devices()
            print(f"Connected to {device.name}")
            return True
            
        except Exception as e:
            print(f"Error connecting to device: {e}")
            return False
    
    def disconnect_device(self, address: str) -> bool:
        """Disconnect from a device"""
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        
        if device.status != DeviceStatus.CONNECTED:
            return True  # Already disconnected
        
        print(f"Disconnecting from {device.name}...")
        
        try:
            # Close connection
            # socket.close() in real implementation
            
            device.status = DeviceStatus.PAIRED
            self._save_devices()
            print(f"Disconnected from {device.name}")
            return True
            
        except Exception as e:
            print(f"Error disconnecting from device: {e}")
            return False
    
    def block_device(self, address: str) -> bool:
        """Block a device from connecting"""
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        device.status = DeviceStatus.BLOCKED
        
        # Disconnect if connected
        if device.status == DeviceStatus.CONNECTED:
            self.disconnect_device(address)
        
        self._save_devices()
        print(f"Blocked device: {device.name}")
        return True
    
    def unblock_device(self, address: str) -> bool:
        """Unblock a device"""
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        
        if device.status != DeviceStatus.BLOCKED:
            return True  # Not blocked
        
        device.status = DeviceStatus.UNPAIRED
        self._save_devices()
        print(f"Unblocked device: {device.name}")
        return True
    
    def get_device(self, address: str) -> Optional[BluetoothDevice]:
        """Get device by address"""
        return self.devices.get(address)
    
    def get_paired_devices(self) -> List[BluetoothDevice]:
        """Get list of paired devices"""
        return [device for device in self.devices.values() 
                if device.status == DeviceStatus.PAIRED or 
                device.status == DeviceStatus.CONNECTED]
    
    def get_connected_devices(self) -> List[BluetoothDevice]:
        """Get list of connected devices"""
        return [device for device in self.devices.values() 
                if device.status == DeviceStatus.CONNECTED]
    
    def get_trusted_devices(self) -> List[BluetoothDevice]:
        """Get list of trusted devices"""
        trusted = []
        for address in self.trusted_devices:
            if address in self.devices:
                trusted.append(self.devices[address])
        return trusted
    
    def is_device_trusted(self, address: str) -> bool:
        """Check if device is trusted"""
        return address in self.trusted_devices
    
    def set_device_trusted(self, address: str, trusted: bool = True):
        """Set device trusted status"""
        if address not in self.devices:
            return
        
        device = self.devices[address]
        device.trusted = trusted
        
        if trusted and address not in self.trusted_devices:
            self.trusted_devices.append(address)
        elif not trusted and address in self.trusted_devices:
            self.trusted_devices.remove(address)
        
        self._save_devices()
    
    def rename_device(self, address: str, new_name: str) -> bool:
        """Rename a device (locally)"""
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        old_name = device.name
        device.name = new_name
        
        self._save_devices()
        print(f"Renamed device {old_name} to {new_name}")
        return True
    
    def remove_device(self, address: str) -> bool:
        """Remove device from managed list"""
        if address in self.devices:
            # Unpair first
            self.unpair_device(address)
            
            # Remove from lists
            if address in self.trusted_devices:
                self.trusted_devices.remove(address)
            
            # Delete device
            del self.devices[address]
            
            self._save_devices()
            print(f"Removed device: {address}")
            return True
        
        return False
    
    def cleanup_old_devices(self, older_than_days: int = 30):
        """Remove devices not seen in specified days"""
        cutoff_time = time.time() - (older_than_days * 24 * 3600)
        to_remove = []
        
        for address, device in self.devices.items():
            if (device.status == DeviceStatus.UNPAIRED and 
                device.last_seen < cutoff_time and 
                not device.trusted):
                to_remove.append(address)
        
        for address in to_remove:
            self.remove_device(address)
        
        if to_remove:
            print(f"Cleaned up {len(to_remove)} old devices")
    
    def _load_devices(self):
        """Load saved devices from file"""
        try:
            with open('bluetooth_devices.json', 'r') as f:
                data = json.load(f)
                
                self.trusted_devices = data.get('trusted_devices', [])
                
                for device_data in data.get('devices', []):
                    device = BluetoothDevice(
                        address=device_data['address'],
                        name=device_data['name'],
                        status=DeviceStatus(device_data['status']),
                        last_seen=device_data['last_seen'],
                        trusted=device_data['trusted'],
                        services=device_data.get('services', [])
                    )
                    self.devices[device.address] = device
                
                print(f"Loaded {len(self.devices)} saved devices")
                
        except (FileNotFoundError, json.JSONDecodeError):
            print("No saved devices found, starting fresh")
        except Exception as e:
            print(f"Error loading devices: {e}")
    
    def _save_devices(self):
        """Save devices to file"""
        try:
            devices_data = []
            
            for device in self.devices.values():
                devices_data.append({
                    'address': device.address,
                    'name': device.name,
                    'status': device.status.value,
                    'last_seen': device.last_seen,
                    'trusted': device.trusted,
                    'services': device.services
                })
            
            data = {
                'trusted_devices': self.trusted_devices,
                'devices': devices_data,
                'saved_at': time.time()
            }
            
            with open('bluetooth_devices.json', 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            print(f"Error saving devices: {e}")
    
    def _get_paired_devices_system(self) -> List[str]:
        """Get list of paired devices from system"""
        # This would use system commands to get actual paired devices
        # For now, return our managed paired devices
        return [addr for addr, device in self.devices.items() 
                if device.status in [DeviceStatus.PAIRED, DeviceStatus.CONNECTED]]
    
    def get_statistics(self) -> Dict[str, any]:
        """Get pairing statistics"""
        total = len(self.devices)
        paired = len(self.get_paired_devices())
        connected = len(self.get_connected_devices())
        trusted = len(self.trusted_devices)
        
        return {
            'total_devices': total,
            'paired_devices': paired,
            'connected_devices': connected,
            'trusted_devices': trusted,
            'auto_pair_enabled': self.auto_pair
        }