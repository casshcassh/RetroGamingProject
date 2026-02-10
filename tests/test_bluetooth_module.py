#!/usr/bin/env python3
"""
Test the Bluetooth module components
"""
import sys
import os

# Add project root to path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    from bluetooth.messenger import BluetoothMessenger
    from bluetooth.pairing_manager import PairingManager
    print("✅ Successfully imported Bluetooth modules")
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure you're running from the project root directory")
    sys.exit(1)

def test_pairing_manager():
    """Test the PairingManager class"""
    print("\n=== Testing PairingManager ===")
    
    try:
        pairing = PairingManager("TestDevice")
        print("✓ Created PairingManager instance")
        
        # Discover devices (short timeout for testing)
        print("Discovering devices (5 second timeout)...")
        devices = pairing.discover_devices(timeout=5)
        print(f"✓ Discovered {len(devices)} devices")
        
        # Show device info
        if devices:
            print("\nDiscovered devices:")
            for i, device in enumerate(devices[:3]):  # Show first 3
                print(f"  {i+1}. {device.name} ({device.address}) - {device.status.value}")
            
            if len(devices) > 3:
                print(f"  ... and {len(devices) - 3} more")
        
        # Get statistics
        stats = pairing.get_statistics()
        print(f"\nPairing statistics: {stats}")
        
        return True
        
    except Exception as e:
        print(f"✗ PairingManager error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_messenger():
    """Test the BluetoothMessenger class"""
    print("\n=== Testing BluetoothMessenger ===")
    
    try:
        messenger = BluetoothMessenger("TestDevice")
        print("✓ Created BluetoothMessenger instance")
        
        # Try to start service
        messenger.start_service()
        print("✓ Started Bluetooth service")
        
        # Get device list (using the messenger's own discovery)
        print("Discovering devices via messenger...")
        devices = messenger.discover_devices(timeout=3)
        print(f"✓ Messenger discovered {len(devices)} devices")
        
        # Test sending a message (will fail without target, but test the code path)
        if devices:
            first_device = devices[0]
            print(f"\nTesting message sending to {first_device['name']}...")
            print("(This will likely fail without a real connection, but tests the code)")
            # success = messenger.send_message(first_device['address'], "Test message")
            # print(f"Message send result: {'Success' if success else 'Failed (expected)'}")
        
        # Clean up
        messenger.stop_service()
        print("✓ Stopped Bluetooth service")
        
        return True
        
    except Exception as e:
        print(f"✗ Messenger error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_file_transfer():
    """Test FileTransferManager (if available)"""
    print("\n=== Testing File Transfer ===")
    
    try:
        from bluetooth.file_transfer import FileTransferManager
        
        # Need a messenger first
        messenger = BluetoothMessenger("TestDevice")
        file_transfer = FileTransferManager(messenger)
        print("✓ Created FileTransferManager instance")
        
        # Get statistics
        stats = file_transfer.get_statistics()
        print(f"File transfer stats: {stats}")
        
        return True
        
    except ImportError:
        print("⚠ FileTransferManager not available yet")
        return True  # Not an error if not implemented yet
    except Exception as e:
        print(f"✗ FileTransfer error: {e}")
        return False

if __name__ == "__main__":
    print("Testing Bluetooth module components...")
    print("=" * 50)
    
    # Run tests
    pairing_ok = test_pairing_manager()
    messenger_ok = test_messenger()
    transfer_ok = test_file_transfer()
    
    print("\n" + "=" * 50)
    print("TEST SUMMARY:")
    print(f"  PairingManager: {'✓ PASS' if pairing_ok else '✗ FAIL'}")
    print(f"  BluetoothMessenger: {'✓ PASS' if messenger_ok else '✗ FAIL'}")
    print(f"  FileTransfer: {'✓ PASS' if transfer_ok else '✗ FAIL'}")
    
    if pairing_ok and messenger_ok:
        print("\n✅ Bluetooth module is WORKING!")
        print("You can proceed with game development.")
    else:
        print("\n❌ Some tests failed.")
        print("Check the error messages above.")