"""
Bluetooth device pairing and management
"""
import bluetooth
import json
import time
import subprocess  # Add this import at the top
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
    
    # ========================================================================
    # BLUETOOTHCTL HELPER METHODS (ADD THESE)
    # ========================================================================
    
    def _run_bluetoothctl(self, command: str) -> str:
        """
        Run bluetoothctl command and return output
        
        Args:
            command: Command to send to bluetoothctl
            
        Returns:
            Command output as string
        """
        try:
            # On Windows/mock, this will fail gracefully
            result = subprocess.run(
                ['bluetoothctl', command],
                capture_output=True,
                text=True,
                timeout=10,
                check=False
            )
            return result.stdout
        except FileNotFoundError:
            # bluetoothctl not found (Windows or not installed)
            return "BLUETOOTHCTL_NOT_FOUND"
        except subprocess.TimeoutExpired:
            print(f"bluetoothctl command '{command}' timed out")
            return ""
        except Exception as e:
            print(f"bluetoothctl error: {e}")
            return ""
    
    def _is_bluetooth_available(self) -> bool:
        """Check if Bluetooth is available on this system"""
        output = self._run_bluetoothctl("version")
        return "BLUETOOTHCTL_NOT_FOUND" not in output and "Version" in output
    
    # ========================================================================
    # DISCOVERY METHODS
    # ========================================================================
    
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
        
        # Check if we're on a real Bluetooth system
        if not self._is_bluetooth_available():
            print("Bluetooth not available, using mock discovery")
            return self._mock_discover_devices(timeout)
        
        try:
            # Use bluetoothctl for discovery on real hardware
            self._run_bluetoothctl("scan on")
            time.sleep(2)  # Let scan warm up
            
            # Use PyBluez for actual discovery
            discovered = bluetooth.discover_devices(
                duration=timeout,
                lookup_names=True,
                flush_cache=True
            )
            
            self._run_bluetoothctl("scan off")
            
            current_time = time.time()
            new_devices = []
            
            for address, name in discovered:
                # Get RSSI if possible (requires additional tools)
                rssi = self._get_device_rssi(address)
                
                # Update existing device or create new
                if address in self.devices:
                    device = self.devices[address]
                    device.name = name or device.name
                    device.last_seen = current_time
                    device.rssi = rssi
                else:
                    device = BluetoothDevice(
                        address=address,
                        name=name or "Unknown",
                        status=DeviceStatus.UNPAIRED,
                        last_seen=current_time,
                        trusted=False,
                        services=[],
                        rssi=rssi
                    )
                    self.devices[address] = device
                    new_devices.append(device)
            
            # Save updated device list
            self._save_devices()
            
            if new_devices:
                print(f"Found {len(new_devices)} new devices")
            else:
                print("No new devices found")
            
            return list(self.devices.values())
            
        except Exception as e:
            print(f"Error discovering devices: {e}")
            return self._mock_discover_devices(timeout)
    
    def _mock_discover_devices(self, timeout: int) -> List[BluetoothDevice]:
        """Mock device discovery for Windows development"""
        print("Using mock device discovery")
        
        # Simulate finding some devices
        mock_addresses = [
            ("00:11:22:33:44:55", "Gamepad-1", -45),
            ("AA:BB:CC:DD:EE:FF", "Player-2-Controller", -60),
            ("11:22:33:44:55:66", "Retro-Speaker", -75),
            ("12:34:56:78:90:AB", "Phone-1", -50),
            ("CD:EF:12:34:56:78", "Tablet-2", -65),
        ]
        
        current_time = time.time()
        new_devices = []
        
        for address, name, rssi in mock_addresses:
            if address in self.devices:
                device = self.devices[address]
                device.last_seen = current_time
            else:
                device = BluetoothDevice(
                    address=address,
                    name=name,
                    status=DeviceStatus.UNPAIRED,
                    last_seen=current_time,
                    trusted=False,
                    services=[],
                    rssi=rssi
                )
                self.devices[address] = device
                new_devices.append(device)
        
        self._save_devices()
        print(f"Mock discovery: found {len(new_devices)} devices")
        return list(self.devices.values())
    
    def _get_device_rssi(self, address: str) -> Optional[int]:
        """Get RSSI for a device (requires hcitool)"""
        try:
            result = subprocess.run(
                ['hcitool', 'rssi', address],
                capture_output=True,
                text=True,
                timeout=5
            )
            if "RSSI return value:" in result.stdout:
                return int(result.stdout.split(":")[-1].strip())
        except:
            pass
        return None
    
    # ========================================================================
    # PAIRING METHODS (UPDATED WITH REAL IMPLEMENTATION)
    # ========================================================================
    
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
        
        # Check if we're on a real Bluetooth system
        if self._is_bluetooth_available():
            return self._real_pair_device(address)
        else:
            return self._mock_pair_device(address)
    
    def _real_pair_device(self, address: str) -> bool:
        """Real pairing implementation using bluetoothctl"""
        device = self.devices[address]
        
        try:
            # Make sure scanning is on
            self._run_bluetoothctl("scan on")
            time.sleep(1)
            
            # Try to pair
            print(f"Running: bluetoothctl pair {address}")
            output = self._run_bluetoothctl(f"pair {address}")
            
            if "Pairing successful" in output:
                # Trust the device for auto-connect
                self._run_bluetoothctl(f"trust {address}")
                
                # Update device status
                device.status = DeviceStatus.PAIRED
                device.trusted = True
                
                if address not in self.trusted_devices:
                    self.trusted_devices.append(address)
                
                self._save_devices()
                print(f"Successfully paired with {device.name}")
                return True
            else:
                print(f"Pairing failed: {output[:200]}")
                return False
                
        except Exception as e:
            print(f"Error pairing with device: {e}")
            return False
        finally:
            self._run_bluetoothctl("scan off")
    
    def _mock_pair_device(self, address: str) -> bool:
        """Mock pairing for Windows development"""
        device = self.devices[address]
        
        print(f"Mock: Attempting to pair with {device.name} ({address})...")
        time.sleep(2)  # Simulate pairing process
        
        # Simulate successful pairing
        device.status = DeviceStatus.PAIRED
        device.trusted = True
        
        if address not in self.trusted_devices:
            self.trusted_devices.append(address)
        
        self._save_devices()
        print(f"Mock: Successfully paired with {device.name}")
        return True
    
    # ========================================================================
    # CONNECTION METHODS (UPDATED)
    # ========================================================================
    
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
        
        if self._is_bluetooth_available():
            return self._real_connect_device(address)
        else:
            return self._mock_connect_device(address)
    
    def _real_connect_device(self, address: str) -> bool:
        """Real connection implementation"""
        device = self.devices[address]
        
        try:
            output = self._run_bluetoothctl(f"connect {address}")
            
            if "Connection successful" in output:
                device.status = DeviceStatus.CONNECTED
                self._save_devices()
                print(f"Connected to {device.name}")
                return True
            else:
                print(f"Connection failed: {output[:200]}")
                return False
                
        except Exception as e:
            print(f"Error connecting to device: {e}")
            return False
    
    def _mock_connect_device(self, address: str) -> bool:
        """Mock connection for Windows development"""
        device = self.devices[address]
        time.sleep(1)
        device.status = DeviceStatus.CONNECTED
        self._save_devices()
        print(f"Mock: Connected to {device.name}")
        return True
    
    def disconnect_device(self, address: str) -> bool:
        """Disconnect from a device"""
        if address not in self.devices:
            return False
        
        device = self.devices[address]
        
        if device.status != DeviceStatus.CONNECTED:
            return True  # Already disconnected
        
        print(f"Disconnecting from {device.name}...")
        
        if self._is_bluetooth_available():
            self._run_bluetoothctl(f"disconnect {address}")
        
        device.status = DeviceStatus.PAIRED
        self._save_devices()
        print(f"Disconnected from {device.name}")
        return True
    
    # ========================================================================
    # EXISTING METHODS (keep all your other methods as they are)
    # ========================================================================
    
    def unpair_device(self, address: str) -> bool:
        # ... (keep your existing implementation)
        pass
    
    def block_device(self, address: str) -> bool:
        # ... (keep your existing implementation)
        pass
    
    def unblock_device(self, address: str) -> bool:
        # ... (keep your existing implementation)
        pass
    
    def get_device(self, address: str) -> Optional[BluetoothDevice]:
        # ... (keep your existing implementation)
        pass
    
    def get_paired_devices(self) -> List[BluetoothDevice]:
        # ... (keep your existing implementation)
        pass
    
    def get_connected_devices(self) -> List[BluetoothDevice]:
        # ... (keep your existing implementation)
        pass
    
    def get_trusted_devices(self) -> List[BluetoothDevice]:
        # ... (keep your existing implementation)
        pass
    
    def is_device_trusted(self, address: str) -> bool:
        # ... (keep your existing implementation)
        pass
    
    def set_device_trusted(self, address: str, trusted: bool = True):
        # ... (keep your existing implementation)
        pass
    
    def rename_device(self, address: str, new_name: str) -> bool:
        # ... (keep your existing implementation)
        pass
    
    def remove_device(self, address: str) -> bool:
        # ... (keep your existing implementation)
        pass
    
    def cleanup_old_devices(self, older_than_days: int = 30):
        # ... (keep your existing implementation)
        pass
    
    def _load_devices(self):
        # ... (keep your existing implementation)
        pass
    
    def _save_devices(self):
        # ... (keep your existing implementation)
        pass
    
    def _get_paired_devices_system(self) -> List[str]:
        # ... (keep your existing implementation)
        pass
    
    def get_statistics(self) -> Dict[str, any]:
        # ... (keep your existing implementation)
        pass