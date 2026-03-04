# core/menu_system.py

import json
import pygame
import os
from enum import Enum
from typing import List, Dict, Any, Optional
from ui.components import Button, ListView, Notification
from ui.animations import FadeTransition, SlideAnimation
from utils.save_manager import SaveManager

class MenuState(Enum):
    MAIN = "main"
    GAMES = "games"
    BLUETOOTH = "bluetooth"
    SETTINGS = "settings"
    MESSAGES = "messages"
    FILES = "files"

class MainMenu:
    def __init__(self, screen, gpio_controller, battery_monitor):
        self.screen = screen
        self.gpio = gpio_controller
        self.battery = battery_monitor
        self.state = MenuState.MAIN
        self.running = True
        
        # UI Components
        self.components = []
        self.notifications = []
        self.current_game = None
        
        # Animations
        self.transition = FadeTransition(screen)
        self.animations = []
        
        # Game list
        self.games = self.load_games()
        self.selected_game_index = 0
        
        # Bluetooth
        self.unread_messages = 0
        self.available_devices = []
        
        # Initialize UI
        self.setup_main_menu()
        
    def load_games(self) -> List[Dict[str, Any]]:
        """Scan games directory and load available games"""
        games = []
        games_dir = "games/"
        
        for item in os.listdir(games_dir):
            game_path = os.path.join(games_dir, item)
            if os.path.isdir(game_path) and item not in ['__pycache__', '__init__.py']:
                # Check for game metadata
                metadata_path = os.path.join(game_path, "metadata.json")
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                        games.append({
                            'name': metadata.get('name', item),
                            'path': game_path,
                            'module': f"games.{item}.game",
                            'author': metadata.get('author', 'Unknown'),
                            'description': metadata.get('description', ''),
                            'thumbnail': metadata.get('thumbnail', 'default.png'),
                            'high_score': SaveManager.get_high_score(item)
                        })
                else:
                    games.append({
                        'name': item.replace('_', ' ').title(),
                        'path': game_path,
                        'module': f"games.{item}.game",
                        'author': 'Unknown',
                        'description': f'A {item} game',
                        'thumbnail': 'default.png',
                        'high_score': 0
                    })
        
        return games
    
    def setup_main_menu(self):
        """Create main menu UI components"""
        width, height = self.screen.get_size()
        
        # Title
        title_font = pygame.font.Font("assets/fonts/retro.ttf", 72)
        self.title_text = title_font.render("RETRO SYSTEM", True, (255, 215, 0))
        self.title_rect = self.title_text.get_rect(center=(width//2, 80))
        
        # Menu buttons
        button_width, button_height = 300, 60
        button_x = width//2 - button_width//2
        
        self.menu_buttons = [
            Button(
                rect=pygame.Rect(button_x, 180, button_width, button_height),
                text="PLAY GAME",
                callback=lambda: self.change_state(MenuState.GAMES),
                icon="gamepad"
            ),
            Button(
                rect=pygame.Rect(button_x, 250, button_width, button_height),
                text="MESSAGES",
                callback=lambda: self.change_state(MenuState.MESSAGES),
                icon="message",
                badge=self.unread_messages if self.unread_messages > 0 else None
            ),
            Button(
                rect=pygame.Rect(button_x, 320, button_width, button_height),
                text="SHARE FILES",
                callback=lambda: self.change_state(MenuState.FILES),
                icon="share"
            ),
            Button(
                rect=pygame.Rect(button_x, 390, button_width, button_height),
                text="SETTINGS",
                callback=lambda: self.change_state(MenuState.SETTINGS),
                icon="settings"
            ),
            Button(
                rect=pygame.Rect(button_x, 460, button_width, button_height),
                text="SHUTDOWN",
                callback=self.shutdown_system,
                icon="power",
                color=(200, 50, 50)
            )
        ]
        
        # System info display
        self.battery_icon = self.load_battery_icon()
        
    def change_state(self, new_state: MenuState):
        """Transition to different menu state"""
        self.transition.start()
        self.state = new_state
        self.setup_state_ui()
        
    def setup_state_ui(self):
        """Setup UI for current state"""
        self.components.clear()
        
        if self.state == MenuState.MAIN:
            self.components.extend(self.menu_buttons)
            
        elif self.state == MenuState.GAMES:
            self.setup_games_menu()
            
        elif self.state == MenuState.MESSAGES:
            self.setup_messages_menu()
            
        elif self.state == MenuState.FILES:
            self.setup_files_menu()
            
        elif self.state == MenuState.SETTINGS:
            self.setup_settings_menu()
    
    def setup_games_menu(self):
        """Create game selection menu"""
        width, height = self.screen.get_size()
        
        # Back button
        back_btn = Button(
            rect=pygame.Rect(20, 20, 100, 40),
            text="BACK",
            callback=lambda: self.change_state(MenuState.MAIN),
            icon="arrow_left"
        )
        self.components.append(back_btn)
        
        # Game list
        list_items = []
        for i, game in enumerate(self.games):
            item = {
                'text': game['name'],
                'subtext': f"High Score: {game['high_score']}",
                'icon': game['thumbnail'],
                'selected': i == self.selected_game_index,
                'callback': lambda idx=i: self.select_game(idx)
            }
            list_items.append(item)
        
        game_list = ListView(
            rect=pygame.Rect(50, 100, width-100, height-200),
            items=list_items,
            items_per_page=5
        )
        self.components.append(game_list)
        
        # Launch button
        launch_btn = Button(
            rect=pygame.Rect(width-220, height-80, 200, 50),
            text="LAUNCH GAME",
            callback=self.launch_selected_game,
            icon="play"
        )
        self.components.append(launch_btn)
    
    def setup_messages_menu(self):
        """Create Bluetooth messaging interface"""
        from bluetooth.messenger import BluetoothMessenger
        
        width, height = self.screen.get_size()
        messenger = BluetoothMessenger()
        
        # Back button
        back_btn = Button(
            rect=pygame.Rect(20, 20, 100, 40),
            text="BACK",
            callback=lambda: self.change_state(MenuState.MAIN),
            icon="arrow_left"
        )
        self.components.append(back_btn)
        
        # Message list
        messages = messenger.get_messages()
        list_items = []
        
        for msg in messages[-10:]:  # Show last 10 messages
            item = {
                'text': msg['sender'][:8] + "...",
                'subtext': msg['content'][:30] + ("..." if len(msg['content']) > 30 else ""),
                'timestamp': msg['timestamp'],
                'unread': not msg.get('read', False)
            }
            list_items.append(item)
        
        message_list = ListView(
            rect=pygame.Rect(50, 100, width-100, height-200),
            items=list_items,
            items_per_page=8
        )
        self.components.append(message_list)
        
        # New message button
        new_msg_btn = Button(
            rect=pygame.Rect(width-170, height-80, 150, 50),
            text="NEW MESSAGE",
            callback=self.compose_message,
            icon="edit"
        )
        self.components.append(new_msg_btn)
    
    def compose_message(self):
        """Open message composition interface"""
        # This would open a virtual keyboard for text input
        # and device selection for sending
        pass
    
    def launch_selected_game(self):
        """Launch the selected game"""
        selected_game = self.games[self.selected_game_index]
        
        try:
            # Import game module dynamically
            import importlib
            module = importlib.import_module(selected_game['module'])
            
            # Assuming each game has a Game class
            game_class = getattr(module, 'Game')
            
            # Create game instance
            self.current_game = game_class(
                screen=self.screen,
                gpio=self.gpio,
                on_exit=self.return_to_menu
            )
            
            # Hide menu, show game
            self.running = False
            
        except Exception as e:
            self.show_notification(f"Error loading game: {str(e)}", "error")
    
    def return_to_menu(self):
        """Return to menu from game"""
        self.current_game = None
        self.running = True
        self.change_state(MenuState.GAMES)
    
    def process(self, events):
        """Process input events"""
        if not self.running:
            return
            
        mouse_pos = pygame.mouse.get_pos()
        
        # Update animations
        self.animations = [a for a in self.animations if not a.update()]
        
        # Process events for each component
        for component in self.components:
            component.process(events, mouse_pos)
        
        # Process button events from GPIO
        button_state = self.gpio.get_state()
        if button_state['MENU']:
            if self.state != MenuState.MAIN:
                self.change_state(MenuState.MAIN)
        
        # Check for new Bluetooth messages
        if self.bluetooth.has_new_messages():
            self.unread_messages += 1
            self.show_notification("New message received!")
    
    def draw(self, screen):
        """Draw menu to screen"""
        if not self.running:
            return
            
        # Draw background
        screen.fill((20, 20, 40))
        
        # Draw starfield background effect
        self.draw_starfield(screen)
        
        # Draw title (if in main menu)
        if self.state == MenuState.MAIN:
            screen.blit(self.title_text, self.title_rect)
            
            # Draw battery indicator
            battery_level = self.battery.get_level()
            self.draw_battery_indicator(screen, battery_level)
        
        # Draw components
        for component in self.components:
            component.draw(screen)
        
        # Draw notifications
        for notification in self.notifications[:]:
            if notification.draw(screen):
                self.notifications.remove(notification)
        
        # Draw transition effect
        self.transition.draw(screen)
    
    def draw_starfield(self, screen):
        """Draw animated starfield background"""
        # Simple starfield implementation
        for i in range(100):
            x = (pygame.time.get_ticks() // 10 + i * 100) % screen.get_width()
            y = (i * 7) % screen.get_height()
            brightness = (i % 3) * 85 + 85
            pygame.draw.circle(screen, (brightness, brightness, brightness), (x, y), 1)
    
    def draw_battery_indicator(self, screen, level):
        """Draw battery level indicator"""
        color = (0, 255, 0) if level > 50 else (255, 255, 0) if level > 20 else (255, 0, 0)
        
        # Draw battery outline
        pygame.draw.rect(screen, (200, 200, 200), (10, 10, 60, 30), 2)
        pygame.draw.rect(screen, (200, 200, 200), (70, 17, 5, 16))
        
        # Draw battery level
        fill_width = int(56 * (level / 100))
        pygame.draw.rect(screen, color, (12, 12, fill_width, 26))
        
        # Draw percentage text
        font = pygame.font.Font(None, 24)
        text = font.render(f"{level}%", True, (255, 255, 255))
        screen.blit(text, (80, 12))
    
    def show_notification(self, message, type="info"):
        """Show a notification message"""
        notification = Notification(message, type)
        self.notifications.append(notification)
    
    def reduce_effects(self):
        """Reduce graphical effects to improve performance"""
        # Reduce starfield density
        pass
    
    def shutdown_system(self):
        """Graceful system shutdown"""
        import subprocess
        self.show_notification("Shutting down...", "warning")
        pygame.time.delay(1000)
        subprocess.run(["sudo", "shutdown", "-h", "now"])