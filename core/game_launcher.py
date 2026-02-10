"""
Game launcher system - loads and switches between games
"""
import importlib
import sys
import pygame
from typing import Dict, Any, Optional

class GameLauncher:
    def __init__(self, screen, gpio_controller, audio_manager):
        self.screen = screen
        self.gpio = gpio_controller
        self.audio = audio_manager
        self.current_game = None
        self.game_instances = {}
        
        # Available games (auto-discovered)
        self.available_games = self.discover_games()
    
    def discover_games(self) -> Dict[str, Dict[str, Any]]:
        """Scan games directory and find available games"""
        import os
        
        games = {}
        games_dir = "games"
        
        if not os.path.exists(games_dir):
            print(f"Warning: {games_dir} directory not found")
            return games
        
        for item in os.listdir(games_dir):
            game_path = os.path.join(games_dir, item)
            if os.path.isdir(game_path) and not item.startswith('__'):
                # Look for metadata
                metadata_path = os.path.join(game_path, "metadata.json")
                metadata = {}
                
                if os.path.exists(metadata_path):
                    import json
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                
                games[item] = {
                    'name': metadata.get('name', item.title()),
                    'path': game_path,
                    'module': f"games.{item}.game",
                    'author': metadata.get('author', 'Unknown'),
                    'description': metadata.get('description', ''),
                    'thumbnail': metadata.get('thumbnail', 'default.png'),
                    'version': metadata.get('version', '1.0.0')
                }
        
        return games
    
    def launch_game(self, game_name: str) -> bool:
        """Launch a specific game"""
        if game_name not in self.available_games:
            print(f"Game '{game_name}' not found")
            return False
        
        try:
            # Stop any background audio
            self.audio.stop_music()
            
            # Import game module
            module_path = self.available_games[game_name]['module']
            game_module = importlib.import_module(module_path)
            
            # Get Game class (assumes class named 'Game')
            GameClass = getattr(game_module, 'Game')
            
            # Create game instance
            self.current_game = GameClass(
                screen=self.screen,
                gpio_controller=self.gpio,
                audio_manager=self.audio,
                on_exit=self.return_to_menu
            )
            
            # Run game
            self.current_game.run()
            
            return True
            
        except Exception as e:
            print(f"Error launching game '{game_name}': {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def return_to_menu(self):
        """Return control to menu system"""
        if self.current_game:
            self.current_game.cleanup()
            self.current_game = None
        
        # Restore menu audio
        self.audio.play_music("menu", loop=True)
    
    def get_game_list(self) -> list:
        """Get list of available games"""
        return [
            {
                'id': game_id,
                'name': info['name'],
                'author': info['author'],
                'description': info['description']
            }
            for game_id, info in self.available_games.items()
        ]
    
    def get_game_info(self, game_name: str) -> Optional[Dict]:
        """Get detailed info about a specific game"""
        return self.available_games.get(game_name)
    
    def cleanup(self):
        """Cleanup resources"""
        if self.current_game:
            self.current_game.cleanup()