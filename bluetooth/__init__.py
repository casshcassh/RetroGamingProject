"""
Bluetooth module for Retro Gaming System
Provides messaging and file sharing capabilities
"""

__version__ = "1.0.0"
__author__ = "Retro Gaming Team"

from .messenger import BluetoothMessenger
from .file_transfer import FileTransferManager
from .pairing_manager import PairingManager
from .protocol import BluetoothProtocol

__all__ = [
    'BluetoothMessenger',
    'FileTransferManager',
    'PairingManager',
    'BluetoothProtocol'
]