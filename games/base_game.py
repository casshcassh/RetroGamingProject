"""
Base game class that all games must inherit from
"""
import pygame
from abc import ABC, abstractmethod
from typing import Optional, Callable, Any

class BaseGame(ABC):
    def __init__(self, 
                 screen: pygame.Surface,
                 gpio_controller: Any,
                 audio_manager: Any,
                 on_exit: Optional[Callable] = None):
        """
        Initialize game
        
        Args:
            screen: Pygame display surface
            gpio_controller: Hardware button controller
            audio_manager: Audio system
            on_exit: Callback when game exits
        """
        self.screen = screen
        self.gpio = gpio_controller
        self.audio = audio_manager
        self.on_exit = on_exit
        
        self.running = False
        self.paused = False
        self.clock = pygame.time.Clock()
        
        # Game state
        self.score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False
        
        # Performance
        self.target_fps = 60
        self.current_fps = 0
    
    @abstractmethod
    def setup(self):
        """Initialize game resources"""
        pass
    
    @abstractmethod
    def handle_events(self):
        """Handle input events"""
        pass
    
    @abstractmethod
    def update(self, dt: float):
        """Update game logic
        
        Args:
            dt: Delta time in seconds
        """
        pass
    
    @abstractmethod
    def draw(self):
        """Draw game graphics"""
        pass
    
    def run(self):
        """Main game loop"""
        self.running = True
        self.setup()
        
        while self.running:
            # Calculate delta time
            dt = self.clock.tick(self.target_fps) / 1000.0
            self.current_fps = self.clock.get_fps()
            
            # Handle events
            self.handle_events()
            
            if not self.paused and not self.game_over:
                # Update game state
                self.update(dt)
            
            # Draw everything
            self.draw()
            
            # Update display
            pygame.display.flip()
        
        self.cleanup()
        
        # Notify parent if callback exists
        if self.on_exit:
            self.on_exit()
    
    def pause(self):
        """Pause the game"""
        self.paused = True
        if self.audio:
            self.audio.pause_music()
    
    def resume(self):
        """Resume the game"""
        self.paused = False
        if self.audio:
            self.audio.resume_music()
    
    def exit(self):
        """Exit the game"""
        self.running = False
    
    def game_over_screen(self):
        """Display game over screen"""
        # Default game over screen - games can override
        font = pygame.font.Font(None, 72)
        game_over_text = font.render("GAME OVER", True, (255, 50, 50))
        score_text = font.render(f"Score: {self.score}", True, (255, 255, 255))
        
        text_rect = game_over_text.get_rect(center=(self.screen.get_width()//2, 
                                                    self.screen.get_height()//2 - 50))
        score_rect = score_text.get_rect(center=(self.screen.get_width()//2, 
                                                 self.screen.get_height()//2 + 50))
        
        self.screen.blit(game_over_text, text_rect)
        self.screen.blit(score_text, score_rect)
        
        pygame.display.flip()
        
        # Wait for input
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting = False
                    self.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        waiting = False
                        self.exit()
                    elif event.key == pygame.K_RETURN:
                        waiting = False
                        self.restart()
    
    def restart(self):
        """Restart the game"""
        self.score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False
        self.setup()
    
    def add_score(self, points: int):
        """Add points to score"""
        self.score += points
    
    def lose_life(self):
        """Player loses a life"""
        self.lives -= 1
        if self.lives <= 0:
            self.game_over = True
            self.game_over_screen()
    
    def cleanup(self):
        """Cleanup game resources"""
        pass
    
    def get_game_state(self) -> dict:
        """Get current game state for saving"""
        return {
            'score': self.score,
            'lives': self.lives,
            'level': self.level,
            'game_over': self.game_over
        }
    
    def load_game_state(self, state: dict):
        """Load game state from save"""
        self.score = state.get('score', 0)
        self.lives = state.get('lives', 3)
        self.level = state.get('level', 1)
        self.game_over = state.get('game_over', False)