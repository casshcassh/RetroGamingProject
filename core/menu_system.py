import json
import pygame
import os
from enum import Enum
from typing import List, Dict, Any, Optional
from ui.components import Button, ListView, Notification
from ui.animations import FadeTransition
from bluetooth import BluetoothService

# Import games
from games.game1.game import FlappyBirdGame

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
        self.bluetooth = BluetoothService("RetroGame")
        self.bluetooth.start()
        
        # Bluetooth
        self.unread_messages = 0
        self.available_devices = []
        
        # Placeholder text for menus
        self.placeholder_text = ""
        self.placeholder_color = (200, 200, 200)
        
        # Initialize UI
        self.setup_main_menu()

    def load_games(self) -> List[Dict[str, Any]]:
        """Scan games directory and load available games"""
        games = []
        
        # Manually add Flappy Bird
        games.append({
            'name': 'Flappy Bird',
            'path': 'games/game1',
            'module': 'games.game1.game',
            'game_class': FlappyBirdGame,
            'author': 'Cassidy Tacuba-Roblero',
            'description': 'Navigate through pipes by flapping',
            'thumbnail': 'flappy_bird.png',
            'high_score': self.load_high_score('flappy_bird')
        })
        
        # Scan for other games dynamically
        games_dir = "games/"
        if os.path.exists(games_dir):
            for item in os.listdir(games_dir):
                game_path = os.path.join(games_dir, item)
                if (os.path.isdir(game_path) and 
                    item not in ['__pycache__', '__init__.py'] and 
                    item != 'game1'):
                    
                    metadata_path = os.path.join(game_path, "metadata.json")
                    if os.path.exists(metadata_path):
                        with open(metadata_path, 'r') as f:
                            metadata = json.load(f)
                            games.append({
                                'name': metadata.get('name', item),
                                'path': game_path,
                                'module': f"games.{item}.game",
                                'game_class': None,
                                'author': metadata.get('author', 'Unknown'),
                                'description': metadata.get('description', ''),
                                'thumbnail': metadata.get('thumbnail', 'default.png'),
                                'high_score': self.load_high_score(item)
                            })
        
        return games
    
    def load_high_score(self, game_name: str) -> int:
        """Load high score for a game"""
        try:
            save_path = f"saves/{game_name}_highscore.txt"
            if os.path.exists(save_path):
                with open(save_path, 'r') as f:
                    return int(f.read().strip())
        except:
            pass
        return 0
    
    def setup_main_menu(self):
        """Create main menu UI components"""
        width, height = self.screen.get_size()
        print(f"Setting up main menu - Screen size: {width}x{height}")
        
        # Title
        title_font = pygame.font.Font(None, 72)
        try:
            title_font = pygame.font.Font("assets/fonts/retro.ttf", 72)
        except:
            pass
        
        self.title_text = title_font.render("RETRO SYSTEM", True, (255, 215, 0))
        self.title_rect = self.title_text.get_rect(center=(width//2, 80))
        
        # Menu buttons
        button_width, button_height = 300, 60
        button_x = width//2 - button_width//2
        
        self.menu_buttons = [
            Button(
                x=button_x, y=180, width=button_width, height=button_height,
                text="PLAY GAME",
                on_click=lambda: self.change_state(MenuState.GAMES)
            ),
            Button(
                x=button_x, y=250, width=button_width, height=button_height,
                text="MESSAGES",
                on_click=lambda: self.change_state(MenuState.MESSAGES)
            ),
            Button(
                x=button_x, y=320, width=button_width, height=button_height,
                text="SHARE FILES",
                on_click=lambda: self.change_state(MenuState.FILES)
            ),
            Button(
                x=button_x, y=390, width=button_width, height=button_height,
                text="SETTINGS",
                on_click=lambda: self.change_state(MenuState.SETTINGS)
            ),
            Button(
                x=button_x, y=460, width=button_width, height=button_height,
                text="SHUTDOWN",
                on_click=self.shutdown_system,
                color=(200, 50, 50)
            )
        ]
        
        print(f"Created {len(self.menu_buttons)} buttons")
        
        # Add buttons to components
        self.components.extend(self.menu_buttons)
        print(f"Components now has {len(self.components)} items")
    
    def setup_games_menu(self):
        """Create game selection menu"""
        width, height = self.screen.get_size()
        self.components.clear()
        
        # Back button
        back_btn = Button(
            x=20, y=20, width=100, height=40,
            text="BACK",
            on_click=lambda: self.change_state(MenuState.MAIN)
        )
        self.components.append(back_btn)
        
        # Game list items
        list_items = []
        for i, game in enumerate(self.games):
            item = {
                'text': game['name'],
                'subtext': f"High Score: {game['high_score']} | By: {game['author']}",
                'selected': i == self.selected_game_index,
                'callback': lambda idx=i: self.select_game(idx)
            }
            list_items.append(item)
        
        # Create list view
        game_list = ListView(
            x=50, y=100, width=width-100, height=height-200,
            items=list_items,
            items_per_page=5
        )
        self.components.append(game_list)
        
        # Launch button
        launch_btn = Button(
            x=width-220, y=height-80, width=200, height=50,
            text="LAUNCH GAME",
            on_click=self.launch_selected_game
        )
        self.components.append(launch_btn)
    
    def setup_messages_menu(self):
        """Create Bluetooth messaging interface"""
        width, height = self.screen.get_size()
        self.components.clear()
        self.placeholder_text = ""
        
        # Back button
        back_btn = Button(
            x=20, y=20, width=100, height=40,
            text="BACK",
            on_click=lambda: self.change_state(MenuState.MAIN)
        )
        self.components.append(back_btn)
        
        # Title
        title_font = pygame.font.Font(None, 36)
        title = title_font.render("Bluetooth Messages", True, (255, 255, 255))
        self.screen.blit(title, (width//2 - 100, 70))
        
        # Get Bluetooth status
        try:
            connected_devices = self.bluetooth.get_connected_devices()
            messages = self.bluetooth.get_messages()
            
            # Show connected devices
            if connected_devices:
                device_names = [d.name for d in connected_devices if hasattr(d, 'name')]
                device_text = f"Connected: {', '.join(device_names)}"
                text_surf = title_font.render(device_text, True, (100, 255, 100))
                self.screen.blit(text_surf, (50, 120))
            else:
                text_surf = title_font.render("No devices connected", True, (200, 200, 200))
                self.screen.blit(text_surf, (50, 120))
            
            # Show messages
            if messages:
                y_offset = 180
                msg_font = pygame.font.Font(None, 28)
                for i, msg in enumerate(messages[-8:]):  # Show last 8 messages
                    sender = msg.get('sender', 'Unknown')[:8] + "..." if len(msg.get('sender', '')) > 8 else msg.get('sender', 'Unknown')
                    content = msg.get('content', '')[:30] + "..." if len(msg.get('content', '')) > 30 else msg.get('content', '')
                    color = (255, 255, 255) if not msg.get('read', False) else (150, 150, 150)
                    text = f"{sender}: {content}"
                    msg_surf = msg_font.render(text, True, color)
                    self.screen.blit(msg_surf, (50, y_offset + i * 30))
            else:
                self.placeholder_text = "No messages yet"
                self.placeholder_color = (200, 200, 200)
                
        except Exception as e:
            print(f"Bluetooth error: {e}")
            self.placeholder_text = "Bluetooth not available"
            self.placeholder_color = (200, 200, 200)
        
        # Scan button
        scan_btn = Button(
            x=width//2 - 150, y=height-100, width=140, height=50,
            text="SCAN",
            on_click=self.scan_bluetooth
        )
        self.components.append(scan_btn)
        
        # Send button
        send_btn = Button(
            x=width//2 + 10, y=height-100, width=140, height=50,
            text="SEND TEST",
            on_click=self.send_test_message
        )
        self.components.append(send_btn)
    
    def scan_bluetooth(self):
        """Scan for Bluetooth devices"""
        self.show_notification("Scanning for devices...", "info")
        try:
            devices = self.bluetooth.pairing.discover_devices(timeout=5)
            self.show_notification(f"Found {len(devices)} devices", "success")
        except Exception as e:
            print(f"Scan error: {e}")
            self.show_notification("Scan failed", "error")
    
    def send_test_message(self):
        """Send a test Bluetooth message"""
        try:
            self.bluetooth.send_message_to_trusted("Hello from RetroGame!")
            self.show_notification("Message sent!", "success")
        except Exception as e:
            print(f"Send error: {e}")
            self.show_notification("Failed to send message", "error")
    
    def setup_files_menu(self):
        """Create file sharing menu"""
        width, height = self.screen.get_size()
        self.components.clear()
        
        back_btn = Button(
            x=20, y=20, width=100, height=40,
            text="BACK",
            on_click=lambda: self.change_state(MenuState.MAIN)
        )
        self.components.append(back_btn)
        
        # Placeholder text
        self.placeholder_text = "File sharing coming soon!"
        self.placeholder_color = (200, 200, 200)
    
    def setup_settings_menu(self):
        """Create settings menu"""
        width, height = self.screen.get_size()
        self.components.clear()
        
        back_btn = Button(
            x=20, y=20, width=100, height=40,
            text="BACK",
            on_click=lambda: self.change_state(MenuState.MAIN)
        )
        self.components.append(back_btn)
        
        # Placeholder text
        self.placeholder_text = "Settings coming soon!"
        self.placeholder_color = (200, 200, 200)
    
    def select_game(self, index: int):
        """Select a game from the list"""
        self.selected_game_index = index
        print(f"Selected game {index}: {self.games[index]['name']}")
    
    def launch_selected_game(self):
        """Launch the currently selected game"""
        self.launch_game(self.selected_game_index)
    
    def launch_game(self, game_index: int):
        """Launch a selected game"""
        if game_index >= len(self.games):
            return
            
        game_info = self.games[game_index]
        print(f"Launching game: {game_info['name']}")
        
        try:
            # Get the game class
            game_class = game_info.get('game_class')
            
            if game_class is None and game_info.get('module'):
                # Import dynamically if not stored directly
                import importlib
                module = importlib.import_module(game_info['module'])
                # Try to get the game class (might be named FlappyBirdGame or Game)
                if hasattr(module, 'FlappyBirdGame'):
                    game_class = getattr(module, 'FlappyBirdGame')
                elif hasattr(module, 'Game'):
                    game_class = getattr(module, 'Game')
            
            if game_class:
                # Create game instance
                self.current_game = game_class(
                    screen=self.screen,
                    gpio_controller=self.gpio,
                    audio_manager=None,
                    on_exit=self.return_to_menu
                )
                
                # Hide menu and run game
                self.running = False
                self.current_game.run()
            else:
                self.show_notification(f"Game '{game_info['name']}' not available", "error")
                
        except Exception as e:
            self.show_notification(f"Error launching game: {str(e)}", "error")
            print(f"Game launch error: {e}")
            import traceback
            traceback.print_exc()
    
    def return_to_menu(self):
        """Callback when game exits"""
        print("Returning to menu from game")
        self.current_game = None
        self.running = True
        
        # Refresh game list (update high scores)
        for game in self.games:
            game['high_score'] = self.load_high_score(game['name'].lower().replace(' ', '_'))
        
        # Return to games menu
        self.change_state(MenuState.GAMES)
    
    def change_state(self, new_state: MenuState):
        """Transition to different menu state"""
        print(f"Changing state from {self.state} to {new_state}")
        self.transition.start()
        self.state = new_state
        self.setup_state_ui()
    
    def setup_state_ui(self):
        """Setup UI for current state"""
        print(f"Setting up UI for state: {self.state}")
        self.components.clear()
        self.placeholder_text = ""
        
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
    
    def process(self, events):
        """Process input events"""
        if not self.running:
            return
            
        mouse_pos = pygame.mouse.get_pos()
        
        # Update animations
        self.animations = [a for a in self.animations if not a.update(1/60)]
        
        # Process each event individually
        for event in events:
            # Process the event for each component
            for component in self.components:
                component.handle_event(event, mouse_pos)
            
            # Handle keyboard/GPIO navigation
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    self.selected_game_index = max(0, self.selected_game_index - 1)
                    print(f"Selected game index: {self.selected_game_index}")
                elif event.key == pygame.K_DOWN:
                    self.selected_game_index = min(len(self.games)-1, self.selected_game_index + 1)
                    print(f"Selected game index: {self.selected_game_index}")
                elif event.key == pygame.K_RETURN:
                    if self.state == MenuState.GAMES:
                        print("Launching selected game...")
                        self.launch_selected_game()
                elif event.key == pygame.K_ESCAPE:
                    if self.state != MenuState.MAIN:
                        print("Returning to main menu...")
                        self.change_state(MenuState.MAIN)
                # ADD SELECT BUTTON HANDLING HERE
                elif event.key == pygame.K_SPACE or event.key == pygame.K_s:
                    # K_SPACE or K_s as keyboard fallback for SELECT
                    self.handle_select_button()
    
        # ALSO ADD GPIO SELECT BUTTON HANDLING
        if hasattr(self.gpio, 'is_pressed'):
            if self.gpio.is_pressed('SELECT'):  # Assuming your gpio controller has this method
                self.handle_select_button()
    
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
            if self.battery:
                battery_level = self.battery.get_level()
                self.draw_battery_indicator(screen, battery_level)
        
        # Draw components
        for component in self.components:
            component.draw(screen)
        
        # Draw placeholder text for files/settings menus
        if self.placeholder_text:
            font = pygame.font.Font(None, 36)
            text_surf = font.render(self.placeholder_text, True, self.placeholder_color)
            text_rect = text_surf.get_rect(center=(screen.get_width()//2, screen.get_height()//2))
            screen.blit(text_surf, text_rect)
        
        # Draw notifications
        for notification in self.notifications[:]:
            if notification.draw(screen):
                self.notifications.remove(notification)
        
        # Draw transition effect
        self.transition.draw(screen)
    
    def draw_starfield(self, screen):
        """Draw animated starfield background"""
        width, height = screen.get_size()
        for i in range(100):
            x = (pygame.time.get_ticks() // 10 + i * 100) % width
            y = (i * 7) % height
            brightness = (i % 3) * 85 + 85
            pygame.draw.circle(screen, (brightness, brightness, brightness), (int(x), int(y)), 1)
    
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
        from ui.components import Notification
        notification = Notification(message, type)
        self.notifications.append(notification)

    def reduce_effects(self):
        """Reduce graphical effects to improve performance"""
        pass

    def shutdown_system(self):
        """Shutdown the system"""
        self.show_notification("Shutting down...", "warning")
        pygame.time.wait(1000)
    
        # Try to shutdown gracefully
        try:
            import sys
            sys.exit(0)
        except:
            import os
            os._exit(0)