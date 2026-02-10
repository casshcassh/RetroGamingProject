"""
Save game and system state management
"""
import json
import pickle
import os
import shutil
from typing import Dict, Any, Optional, List
from datetime import datetime
import hashlib

class SaveManager:
    """Manages game saves and system state"""
    
    def __init__(self, save_dir: str = "saves", backup_dir: str = "saves/backups"):
        """
        Initialize save manager
        
        Args:
            save_dir: Directory for save files
            backup_dir: Directory for backup files
        """
        self.save_dir = save_dir
        self.backup_dir = backup_dir
        
        # Create directories if they don't exist
        os.makedirs(save_dir, exist_ok=True)
        os.makedirs(backup_dir, exist_ok=True)
        
        # Save metadata
        self.metadata_file = os.path.join(save_dir, "metadata.json")
        self.metadata = self._load_metadata()
    
    def _load_metadata(self) -> Dict[str, Any]:
        """Load save metadata"""
        try:
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                'saves': {},
                'system_state': {},
                'last_updated': None
            }
    
    def _save_metadata(self):
        """Save metadata to file"""
        self.metadata['last_updated'] = datetime.now().isoformat()
        
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)
    
    def save_game(self, game_id: str, save_data: Dict[str, Any], 
                 slot: int = 0, description: str = "") -> bool:
        """
        Save game state
        
        Args:
            game_id: Unique game identifier
            save_data: Game state data
            slot: Save slot number (0-9)
            description: Optional save description
            
        Returns:
            True if save successful
        """
        try:
            # Create save filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{game_id}_slot{slot}_{timestamp}.json"
            filepath = os.path.join(self.save_dir, filename)
            
            # Prepare save data
            save_info = {
                'game_id': game_id,
                'slot': slot,
                'timestamp': timestamp,
                'description': description,
                'data': save_data,
                'checksum': self._calculate_checksum(save_data)
            }
            
            # Save to file
            with open(filepath, 'w') as f:
                json.dump(save_info, f, indent=2)
            
            # Update metadata
            if game_id not in self.metadata['saves']:
                self.metadata['saves'][game_id] = {}
            
            self.metadata['saves'][game_id][slot] = {
                'filename': filename,
                'timestamp': timestamp,
                'description': description
            }
            
            self._save_metadata()
            
            # Create backup
            self._create_backup(filepath)
            
            print(f"Game saved: {game_id} (slot {slot})")
            return True
            
        except Exception as e:
            print(f"Error saving game: {e}")
            return False
    
    def load_game(self, game_id: str, slot: int = 0) -> Optional[Dict[str, Any]]:
        """
        Load game state
        
        Args:
            game_id: Game identifier
            slot: Save slot number
            
        Returns:
            Save data or None if not found
        """
        try:
            # Get save info from metadata
            if (game_id not in self.metadata['saves'] or 
                str(slot) not in self.metadata['saves'][game_id]):
                print(f"No save found for {game_id} slot {slot}")
                return None
            
            save_info = self.metadata['saves'][game_id][str(slot)]
            filename = save_info['filename']
            filepath = os.path.join(self.save_dir, filename)
            
            # Load save file
            with open(filepath, 'r') as f:
                save_data = json.load(f)
            
            # Verify checksum
            if save_data.get('checksum') != self._calculate_checksum(save_data.get('data', {})):
                print(f"Warning: Save file checksum mismatch for {filename}")
                # Try to load backup
                backup_data = self._load_backup(filename)
                if backup_data:
                    save_data = backup_data
                    print(f"Loaded from backup: {filename}")
            
            print(f"Game loaded: {game_id} (slot {slot})")
            return save_data.get('data', {})
            
        except Exception as e:
            print(f"Error loading game: {e}")
            # Try to load from backup
            return self._load_backup_by_game(game_id, slot)
    
    def delete_save(self, game_id: str, slot: int = 0) -> bool:
        """Delete game save"""
        try:
            if (game_id not in self.metadata['saves'] or 
                str(slot) not in self.metadata['saves'][game_id]):
                return False
            
            save_info = self.metadata['saves'][game_id][str(slot)]
            filename = save_info['filename']
            filepath = os.path.join(self.save_dir, filename)
            
            # Delete file
            if os.path.exists(filepath):
                os.remove(filepath)
            
            # Update metadata
            del self.metadata['saves'][game_id][str(slot)]
            if not self.metadata['saves'][game_id]:
                del self.metadata['saves'][game_id]
            
            self._save_metadata()
            print(f"Save deleted: {game_id} (slot {slot})")
            return True
            
        except Exception as e:
            print(f"Error deleting save: {e}")
            return False
    
    def get_save_slots(self, game_id: str) -> List[Dict[str, Any]]:
        """Get list of save slots for a game"""
        if game_id not in self.metadata['saves']:
            return []
        
        saves = []
        for slot, info in self.metadata['saves'][game_id].items():
            saves.append({
                'slot': int(slot),
                'timestamp': info['timestamp'],
                'description': info['description']
            })
        
        # Sort by slot number
        saves.sort(key=lambda x: x['slot'])
        return saves
    
    def save_system_state(self, state: Dict[str, Any]):
        """Save system-wide state (settings, etc.)"""
        try:
            self.metadata['system_state'] = state
            self._save_metadata()
            print("System state saved")
        except Exception as e:
            print(f"Error saving system state: {e}")
    
    def load_system_state(self) -> Dict[str, Any]:
        """Load system-wide state"""
        return self.metadata.get('system_state', {})
    
    def export_save(self, game_id: str, slot: int = 0, 
                   export_path: str = None) -> Optional[str]:
        """Export save file to external location"""
        try:
            if (game_id not in self.metadata['saves'] or 
                str(slot) not in self.metadata['saves'][game_id]):
                return None
            
            save_info = self.metadata['saves'][game_id][str(slot)]
            filename = save_info['filename']
            source_path = os.path.join(self.save_dir, filename)
            
            if not export_path:
                export_path = filename
            
            # Copy file
            shutil.copy2(source_path, export_path)
            print(f"Save exported to: {export_path}")
            return export_path
            
        except Exception as e:
            print(f"Error exporting save: {e}")
            return None
    
    def import_save(self, import_path: str, game_id: str, 
                   slot: int = 0) -> bool:
        """Import save file from external location"""
        try:
            if not os.path.exists(import_path):
                return False
            
            # Generate new filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{game_id}_slot{slot}_{timestamp}.json"
            dest_path = os.path.join(self.save_dir, filename)
            
            # Copy file
            shutil.copy2(import_path, dest_path)
            
            # Load to verify
            with open(dest_path, 'r') as f:
                save_data = json.load(f)
            
            # Update metadata
            if game_id not in self.metadata['saves']:
                self.metadata['saves'][game_id] = {}
            
            self.metadata['saves'][game_id][slot] = {
                'filename': filename,
                'timestamp': timestamp,
                'description': f"Imported from {os.path.basename(import_path)}"
            }
            
            self._save_metadata()
            print(f"Save imported: {game_id} (slot {slot})")
            return True
            
        except Exception as e:
            print(f"Error importing save: {e}")
            return False
    
    def _calculate_checksum(self, data: Dict[str, Any]) -> str:
        """Calculate checksum for save data"""
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.md5(data_str.encode()).hexdigest()
    
    def _create_backup(self, filepath: str):
        """Create backup of save file"""
        try:
            if not os.path.exists(filepath):
                return
            
            filename = os.path.basename(filepath)
            backup_path = os.path.join(self.backup_dir, filename)
            
            # Keep only 3 backups per file
            backups = [f for f in os.listdir(self.backup_dir) 
                      if f.startswith(filename.replace('.json', ''))]
            backups.sort()
            
            if len(backups) >= 3:
                # Remove oldest backup
                os.remove(os.path.join(self.backup_dir, backups[0]))
            
            # Create new backup
            shutil.copy2(filepath, backup_path)
            
        except Exception as e:
            print(f"Error creating backup: {e}")
    
    def _load_backup(self, filename: str) -> Optional[Dict[str, Any]]:
        """Load save from backup"""
        try:
            backup_path = os.path.join(self.backup_dir, filename)
            
            if os.path.exists(backup_path):
                with open(backup_path, 'r') as f:
                    return json.load(f)
            
            return None
            
        except:
            return None
    
    def _load_backup_by_game(self, game_id: str, slot: int) -> Optional[Dict[str, Any]]:
        """Find and load backup for specific game slot"""
        try:
            # Look for backup files
            pattern = f"{game_id}_slot{slot}_"
            backups = [f for f in os.listdir(self.backup_dir) 
                      if f.startswith(pattern)]
            
            if not backups:
                return None
            
            # Use most recent backup
            backups.sort(reverse=True)
            backup_path = os.path.join(self.backup_dir, backups[0])
            
            with open(backup_path, 'r') as f:
                save_data = json.load(f)
            
            return save_data.get('data', {})
            
        except:
            return None
    
    def get_storage_info(self) -> Dict[str, Any]:
        """Get storage usage information"""
        total_size = 0
        save_count = 0
        
        # Calculate size of save files
        for filename in os.listdir(self.save_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.save_dir, filename)
                total_size += os.path.getsize(filepath)
                save_count += 1
        
        # Calculate size of backup files
        backup_size = 0
        backup_count = 0
        for filename in os.listdir(self.backup_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.backup_dir, filename)
                backup_size += os.path.getsize(filepath)
                backup_count += 1
        
        return {
            'save_count': save_count,
            'backup_count': backup_count,
            'total_saves': save_count + backup_count,
            'save_size_mb': total_size / (1024 * 1024),
            'backup_size_mb': backup_size / (1024 * 1024),
            'total_size_mb': (total_size + backup_size) / (1024 * 1024)
        }
    
    def cleanup_old_saves(self, max_age_days: int = 30):
        """Clean up old save files"""
        try:
            cutoff_time = datetime.now().timestamp() - (max_age_days * 24 * 3600)
            deleted_count = 0
            
            # Check save files
            for filename in os.listdir(self.save_dir):
                if filename.endswith('.json') and filename != "metadata.json":
                    filepath = os.path.join(self.save_dir, filename)
                    file_time = os.path.getmtime(filepath)
                    
                    if file_time < cutoff_time:
                        os.remove(filepath)
                        deleted_count += 1
            
            # Check backup files
            for filename in os.listdir(self.backup_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(self.backup_dir, filename)
                    file_time = os.path.getmtime(filepath)
                    
                    if file_time < cutoff_time:
                        os.remove(filepath)
                        deleted_count += 1
            
            if deleted_count > 0:
                print(f"Cleaned up {deleted_count} old save files")
                
        except Exception as e:
            print(f"Error cleaning up old saves: {e}")
    
    def get_save_summary(self) -> Dict[str, Any]:
        """Get summary of all saves"""
        games = {}
        
        for game_id, slots in self.metadata['saves'].items():
            games[game_id] = {
                'slot_count': len(slots),
                'slots': list(slots.keys()),
                'last_save': max(info['timestamp'] for info in slots.values())
            }
        
        return {
            'total_games': len(games),
            'total_slots': sum(info['slot_count'] for info in games.values()),
            'games': games,
            'last_updated': self.metadata.get('last_updated'),
            'storage': self.get_storage_info()
        }