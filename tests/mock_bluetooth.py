# mock_bluetooth.py - For testing on Windows
"""Mock bluetooth module for Windows testing"""

def discover_devices(lookup_names=False, duration=8, flush_cache=True, 
                     lookup_class=False, device_id=-1):
    """Mock device discovery - returns simulated data for testing"""
    print("[MOCK] Simulating Bluetooth device discovery...")
    
    # Simulate finding some devices
    if lookup_names:
        return [
            ("00:11:22:33:44:55", "Gamepad-1"),
            ("AA:BB:CC:DD:EE:FF", "Player-2-Controller"),
            ("11:22:33:44:55:66", "Retro-Speaker"),
        ]
    else:
        return ["00:11:22:33:44:55", "AA:BB:CC:DD:EE:FF", "11:22:33:44:55:66"]

# Add other functions your code might need
def lookup_name(address, timeout=10):
    """Mock name lookup"""
    names = {
        "00:11:22:33:44:55": "Gamepad-1",
        "AA:BB:CC:DD:EE:FF": "Player-2-Controller",
        "11:22:33:44:55:66": "Retro-Speaker",
    }
    return names.get(address, "Unknown Device")

class BluetoothSocket:
    """Mock Bluetooth socket"""
    def __init__(self, proto=None, _sock=None):
        self.proto = proto
        print(f"[MOCK] Creating Bluetooth socket with protocol {proto}")
    
    def bind(self, address):
        print(f"[MOCK] Binding to {address}")
        return True
    
    def listen(self, backlog):
        print(f"[MOCK] Listening with backlog {backlog}")
        return True
    
    def settimeout(self, timeout):
        print(f"[MOCK] Setting timeout to {timeout}")
        pass
    
    def accept(self):
        """Mock accept - returns a new socket and address"""
        print("[MOCK] Accepting connection...")
        # Simulate a client connection
        return (BluetoothSocket(), ("00:11:22:33:44:55", 1))
    
    def connect(self, address):
        print(f"[MOCK] Connecting to {address}")
        return True
    
    def send(self, data):
        print(f"[MOCK] Sending data: {data[:50]}...")
        return len(data)
    
    def recv(self, bufsize):
        print(f"[MOCK] Receiving up to {bufsize} bytes")
        return b"Mock response from device"
    
    def close(self):
        print("[MOCK] Closing socket")