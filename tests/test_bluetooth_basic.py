#!/usr/bin/env python3
"""
Basic Bluetooth test - with Windows/Linux compatibility
"""
import sys

# Detect OS and use appropriate module
if sys.platform == "win32":
    print("=== WINDOWS: Using mock Bluetooth module ===")
    
    # Create mock module in sys.path
    import os
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    
    try:
        import mock_bluetooth as bluetooth
        IS_MOCK = True
    except ImportError:
        print("ERROR: Create mock_bluetooth.py for Windows testing")
        print("Create the mock module shown in the instructions")
        sys.exit(1)
else:
    # Linux/Raspberry Pi - use real module
    print("=== LINUX: Using real PyBluez module ===")
    try:
        import bluetooth
        IS_MOCK = False
    except ImportError:
        print("ERROR: Install PyBluez on Linux: sudo apt-get install python3-bluez")
        print("Or: pip3 install pybluez")
        sys.exit(1)

print("=== Basic Bluetooth Test ===")
print(f"Platform: {sys.platform}")
print(f"Using {'MOCK' if IS_MOCK else 'REAL'} Bluetooth module")
print("\nTesting Bluetooth hardware...")

try:
    print("Discovering nearby devices...")
    devices = bluetooth.discover_devices(lookup_names=True, duration=5)
    
    print(f"\nFound {len(devices)} device(s):")
    for addr, name in devices:
        print(f"  - {name} ({addr})")
    
    if devices:
        if IS_MOCK:
            print("\n✅ SUCCESS: Mock Bluetooth test passed!")
            print("   Code logic is working (on Windows with mock data)")
        else:
            print("\n✅ SUCCESS: Real Bluetooth is working!")
    else:
        print("\n⚠ WARNING: No devices found")
        
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    if not IS_MOCK:
        print("\nPossible fixes on Linux/Raspberry Pi:")
        print("  1. Install: sudo apt install pi-bluetooth bluez bluez-utils")
        print("  2. Start service: sudo systemctl start bluetooth")
        print("  3. Check: sudo bluetoothctl")
        print("  4. Enable: [bluetoothctl] power on -> discoverable on")
    else:
        print("\nMock testing error - check mock_bluetooth.py")

print("\nTest complete!")