"""
Flappy Bird Game Implementation
Using the improved BaseGame class with hardware integration
"""

import pygame
import random
import os
import sys

# Add parent directory to path to import base_game
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from base_game import BaseGame

# Game constants (will be scaled based on screen size)
GRAVITY = 1000  # Pixels per second squared (adjusted for delta time)
FLAP_STRENGTH = -400  # Pixels per second (negative for up)
PIPE_WIDTH_RATIO = 0.175  # Pipe width as ratio of screen width (70/400 = 0.175)
PIPE_GAP_RATIO = 0.5  # Pipe gap as ratio of screen height (200/400 = 0.5)
PIPE_SPEED = 200  # Pixels per second
PIPE_SPAWN_INTERVAL = 2.0  # Seconds
GROUND_HEIGHT_RATIO = 0.1667  # Ground height as ratio of screen height (100/600 = 0.1667)
BIRD_SIZE_RATIO = (0.085, 0.04)  # Bird size as ratio of screen (width, height)

class Bird:
    """Bird class with physics based on delta time"""
    
    def __init__(self, x, y, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # Scale bird size based on screen
        self.width = int(screen_width * BIRD_SIZE_RATIO[0])
        self.height = int(screen_height * BIRD_SIZE_RATIO[1])
        
        self.x = x
        self.y = y
        self.velocity = 0
        self.animation_frames = []
        self.current_frame = 0
        self.animation_timer = 0
        self.animation_speed = 0.1  # Seconds per frame
        
        # Create bird shapes
        self.create_bird_frames()
        
        # Collision properties
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.alive = True
        
    def create_bird_frames(self):
        """Create bird shapes for animation"""
        colors = [(255, 255, 0), (255, 200, 0), (255, 255, 50)]
        
        for color in colors:
            surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            
            # Draw bird body
            pygame.draw.ellipse(surface, color, (0, 0, self.width, self.height))
            
            # Draw beak
            beak_size = int(self.width * 0.15)
            pygame.draw.polygon(surface, (255, 140, 0), 
                               [(self.width - beak_size, self.height // 2), 
                                (self.width, self.height // 2 - beak_size),
                                (self.width, self.height // 2 + beak_size)])
            
            # Draw eye
            eye_x = self.width - int(self.width * 0.25)
            eye_y = self.height // 3
            eye_radius = max(2, int(self.width * 0.1))
            pygame.draw.circle(surface, (0, 0, 0), (eye_x, eye_y), eye_radius)
            pygame.draw.circle(surface, (255, 255, 255), (eye_x - 1, eye_y - 1), eye_radius // 2)
            
            self.animation_frames.append(surface)
    
    def flap(self):
        """Apply upward velocity when bird flaps"""
        self.velocity = FLAP_STRENGTH
    
    def update(self, dt):
        """Update bird position and animation with delta time
        
        Args:
            dt: Delta time in seconds
        """
        if not self.alive:
            return
            
        # Apply gravity (velocity change per second)
        self.velocity += GRAVITY * dt
        self.y += self.velocity * dt
        
        # Update animation based on time
        self.animation_timer += dt
        if self.animation_timer >= self.animation_speed:
            self.animation_timer = 0
            self.current_frame = (self.current_frame + 1) % len(self.animation_frames)
        
        # Update collision rectangle
        self.rect.x = self.x
        self.rect.y = self.y
    
    def draw(self, screen):
        """Draw the bird"""
        if self.alive:
            screen.blit(self.animation_frames[self.current_frame], (self.x, self.y))
    
    def get_rect(self):
        """Get collision rectangle"""
        return self.rect
    
    def reset(self, x, y):
        """Reset bird position"""
        self.x = x
        self.y = y
        self.velocity = 0
        self.alive = True


class Pipe:
    """Pipe class with time-based movement"""
    
    def __init__(self, x, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        self.x = x
        self.width = int(screen_width * PIPE_WIDTH_RATIO)
        self.gap = int(screen_height * PIPE_GAP_RATIO)
        self.gap_y = random.randint(
            int(screen_height * 0.2), 
            int(screen_height - screen_height * GROUND_HEIGHT_RATIO - self.gap - 50)
        )
        self.passed = False
        
        # Create pipe surfaces
        self.top_pipe = pygame.Surface((self.width, self.gap_y))
        self.bottom_pipe = pygame.Surface(
            (self.width, screen_height - self.gap_y - self.gap - int(screen_height * GROUND_HEIGHT_RATIO))
        )
        
        # Color pipes
        self.top_pipe.fill((0, 255, 0))
        self.bottom_pipe.fill((0, 255, 0))
        
        # Add pipe details
        for pipe_surface in [self.top_pipe, self.bottom_pipe]:
            # Pipe rim
            rim_height = max(5, int(self.width * 0.15))
            pygame.draw.rect(pipe_surface, (0, 200, 0), 
                           (0, 0, self.width, rim_height))
            pygame.draw.rect(pipe_surface, (0, 200, 0), 
                           (0, pipe_surface.get_height() - rim_height, self.width, rim_height))
            
            # Pipe texture
            for i in range(0, pipe_surface.get_height(), 20):
                pygame.draw.line(pipe_surface, (0, 200, 0), 
                               (5, i), (self.width - 5, i), 2)
        
        # Create collision rectangles
        self.top_rect = pygame.Rect(self.x, 0, self.width, self.gap_y)
        self.bottom_rect = pygame.Rect(
            self.x, 
            self.gap_y + self.gap, 
            self.width, 
            screen_height - self.gap_y - self.gap - int(screen_height * GROUND_HEIGHT_RATIO)
        )
    
    def update(self, dt):
        """Move pipe left based on delta time"""
        self.x -= PIPE_SPEED * dt
        self.top_rect.x = self.x
        self.bottom_rect.x = self.x
    
    def is_offscreen(self):
        """Check if pipe has moved off screen"""
        return self.x + self.width < 0
    
    def check_pass(self, bird_x):
        """Check if bird has passed this pipe"""
        if not self.passed and bird_x > self.x + self.width:
            self.passed = True
            return True
        return False
    
    def draw(self, screen):
        """Draw pipes"""
        screen.blit(self.top_pipe, (self.x, 0))
        screen.blit(self.bottom_pipe, (self.x, self.gap_y + self.gap))
    
    def get_collision_rects(self):
        """Get collision rectangles"""
        return [self.top_rect, self.bottom_rect]


class Background:
    """Background class with parallax scrolling"""
    
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.ground_height = int(screen_height * GROUND_HEIGHT_RATIO)
        
        # Create sky gradient
        self.sky = pygame.Surface((screen_width, screen_height))
        for y in range(screen_height):
            color_value = int(135 + (120 * y / screen_height))
            color = (color_value, 206, 235)
            pygame.draw.line(self.sky, color, (0, y), (screen_width, y))
        
        # Create ground
        self.ground = pygame.Surface((screen_width * 2, self.ground_height))
        self.ground.fill((139, 69, 19))
        
        # Add ground texture
        for i in range(0, screen_width * 2, 40):
            # Grass patches
            patch_height = self.ground_height
            pygame.draw.rect(self.ground, (101, 67, 33), 
                           (i, 0, 20, patch_height))
            pygame.draw.rect(self.ground, (160, 82, 45), 
                           (i + 20, 5, 15, patch_height - 10))
        
        self.ground_x = 0
        self.ground_speed = PIPE_SPEED
    
    def update(self, dt):
        """Update ground position with delta time"""
        self.ground_x -= self.ground_speed * dt
        if self.ground_x <= -self.screen_width:
            self.ground_x = 0
    
    def draw(self, screen):
        """Draw background and ground"""
        screen.blit(self.sky, (0, 0))
        
        # Draw ground with parallax
        screen.blit(self.ground, (self.ground_x, self.screen_height - self.ground_height))
        screen.blit(self.ground, (self.ground_x + self.screen_width, 
                                 self.screen_height - self.ground_height))
        
        # Draw ground line
        pygame.draw.line(screen, (255, 255, 255), 
                        (0, self.screen_height - self.ground_height),
                        (self.screen_width, self.screen_height - self.ground_height), 2)


class FlappyBirdGame(BaseGame):
    """Main Flappy Bird Game Class"""
    
    def __init__(self, screen, gpio_controller=None, audio_manager=None, on_exit=None):
        # Initialize with hardware controllers
        super().__init__(screen, gpio_controller, audio_manager, on_exit)
        
        # Get screen dimensions
        self.screen_width = screen.get_width()
        self.screen_height = screen.get_height()
        
        # Calculate scaled values
        self.ground_height = int(self.screen_height * GROUND_HEIGHT_RATIO)
        self.bird_start_x = int(self.screen_width * 0.25)  # 25% from left
        self.bird_start_y = self.screen_height // 2
        
        # Game objects
        self.background = None
        self.bird = None
        self.pipes = []
        self.fonts = {}
        
        # Timers
        self.pipe_spawn_timer = 0
        
        # Colors
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        self.RED = (255, 0, 0)
        self.GOLD = (255, 215, 0)
        
        # Game states
        self.menu_options = ["Start Game", "High Scores", "Exit"]
        self.selected_option = 0
        
        # High score
        self.high_score = 0
        
        # Load high score
        self.load_high_score()
        
        # Game state tracking
        self.game_state = "MENU"  # MENU, PLAYING, GAMEOVER, PAUSED
    
    def setup(self):
        """Initialize or reset game resources"""
        # Create game objects with scaled dimensions
        self.background = Background(self.screen_width, self.screen_height)
        self.bird = Bird(self.bird_start_x, self.bird_start_y, 
                        self.screen_width, self.screen_height)
        self.pipes = []
        
        # Reset timers
        self.pipe_spawn_timer = 0
        
        # Reset game state
        self.score = 0
        self.lives = 1  # Flappy Bird typically has 1 life
        self.game_over = False
        self.paused = False
        self.game_state = "MENU"
        
        # Load high score
        self.load_high_score()
        
        # Initialize fonts
        pygame.font.init()
        font_size_small = max(24, int(self.screen_height * 0.06))
        font_size_medium = max(36, int(self.screen_height * 0.08))
        font_size_large = max(48, int(self.screen_height * 0.12))
        
        self.fonts['small'] = pygame.font.Font(None, font_size_small)
        self.fonts['medium'] = pygame.font.Font(None, font_size_medium)
        self.fonts['large'] = pygame.font.Font(None, font_size_large)
        
        # Play start sound if audio available
        if self.audio:
            self.audio.play_sound('game_start')
    
    def handle_events(self):
        """Handle input events from keyboard and GPIO"""
        # Handle pygame events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.exit()
            
            elif event.type == pygame.KEYDOWN:
                self.handle_keyboard(event)
        
        # Handle GPIO input if available
        if self.gpio:
            self.handle_gpio()
    
    def handle_keyboard(self, event):
        """Handle keyboard input"""
        if event.key == pygame.K_ESCAPE:
            if self.game_over:
                self.exit()
            elif self.paused:
                self.resume()
            else:
                self.pause()
        
        elif event.key == pygame.K_SPACE:
            self.handle_action_button()
        
        elif event.key == pygame.K_RETURN:
            if self.game_over:
                self.restart()
            elif self.paused:
                self.resume()
            elif self.game_state == "MENU":
                self.game_state = "PLAYING"
                if self.audio:
                    self.audio.play_sound('game_start')
        
        elif event.key == pygame.K_UP:
            if self.game_state == "MENU":
                self.selected_option = (self.selected_option - 1) % len(self.menu_options)
        
        elif event.key == pygame.K_DOWN:
            if self.game_state == "MENU":
                self.selected_option = (self.selected_option + 1) % len(self.menu_options)
    
    def handle_gpio(self):
        """Handle GPIO button input"""
        # Check for button presses
        if self.gpio.is_pressed('A'):  # Action button
            self.handle_action_button()
        
        if self.gpio.is_pressed('UP'):
            if self.game_state == "MENU":
                self.selected_option = (self.selected_option - 1) % len(self.menu_options)
        
        if self.gpio.is_pressed('DOWN'):
            if self.game_state == "MENU":
                self.selected_option = (self.selected_option + 1) % len(self.menu_options)
        
        if self.gpio.is_pressed('START'):
            if self.game_over:
                self.restart()
            elif self.paused:
                self.resume()
            elif self.game_state == "MENU":
                self.game_state = "PLAYING"
                if self.audio:
                    self.audio.play_sound('game_start')
    
    def handle_action_button(self):
        """Handle action button press (flap/select)"""
        if self.game_over:
            self.restart()
        elif self.paused:
            self.resume()
        elif self.game_state == "PLAYING":
            self.bird.flap()
            if self.audio:
                self.audio.play_sound('flap')
        elif self.game_state == "MENU":
            if self.selected_option == 0:  # Start Game
                self.game_state = "PLAYING"
                if self.audio:
                    self.audio.play_sound('game_start')
            elif self.selected_option == 1:  # High Scores
                # Show high scores
                pass
            elif self.selected_option == 2:  # Exit
                self.exit()
    
    def update(self, dt):
        """Update game logic with delta time"""
        if self.paused or self.game_over or self.game_state != "PLAYING":
            return
        
        # Update game objects
        self.bird.update(dt)
        self.background.update(dt)
        
        # Check collisions
        self.check_collisions()
        
        # Spawn pipes
        self.pipe_spawn_timer += dt
        if self.pipe_spawn_timer >= PIPE_SPAWN_INTERVAL:
            self.spawn_pipe()
            self.pipe_spawn_timer = 0
        
        # Update pipes
        for pipe in self.pipes[:]:
            pipe.update(dt)
            
            # Remove off-screen pipes
            if pipe.is_offscreen():
                self.pipes.remove(pipe)
                continue
            
            # Check scoring
            if pipe.check_pass(self.bird.x):
                self.score += 1
                if self.audio:
                    self.audio.play_sound('score')
                
                # Check for high score
                if self.score > self.high_score:
                    self.high_score = self.score
    
    def check_collisions(self):
        """Check for collisions with pipes and boundaries"""
        if not self.bird.alive:
            return
        
        # Check ceiling collision
        if self.bird.y < 0:
            self.bird.y = 0
            self.bird.velocity = 0
        
        # Check ground collision
        if self.bird.y + self.bird.height > self.screen_height - self.ground_height:
            self.bird.alive = False
            self.game_over = True
            self.game_state = "GAMEOVER"
            if self.audio:
                self.audio.play_sound('crash')
            self.save_high_score()
            return
        
        # Check pipe collisions
        bird_rect = self.bird.get_rect()
        for pipe in self.pipes:
            for pipe_rect in pipe.get_collision_rects():
                if bird_rect.colliderect(pipe_rect):
                    self.bird.alive = False
                    self.game_over = True
                    self.game_state = "GAMEOVER"
                    if self.audio:
                        self.audio.play_sound('crash')
                    self.save_high_score()
                    return
    
    def spawn_pipe(self):
        """Spawn a new pipe"""
        self.pipes.append(Pipe(self.screen_width, self.screen_width, self.screen_height))
    
    def draw(self):
        """Draw everything to the screen"""
        # Clear screen
        self.screen.fill(self.BLACK)
        
        # Draw background
        if self.background:
            self.background.draw(self.screen)
        
        # Draw pipes
        for pipe in self.pipes:
            pipe.draw(self.screen)
        
        # Draw bird
        if self.bird:
            self.bird.draw(self.screen)
        
        # Draw UI elements based on state
        if self.game_state == "GAMEOVER":
            self.draw_game_over()
        elif self.game_state == "PAUSED":
            self.draw_pause_screen()
        elif self.game_state == "MENU":
            self.draw_menu()
        else:  # PLAYING
            self.draw_game_ui()
        
        # Draw FPS for debugging
        if self.current_fps > 0:
            fps_text = self.fonts['small'].render(
                f"FPS: {int(self.current_fps)}", True, self.WHITE)
            self.screen.blit(fps_text, (10, 10))
    
    def draw_menu(self):
        """Draw menu screen"""
        # Dim the background
        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.set_alpha(128)
        overlay.fill(self.BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Title
        title = self.fonts['large'].render("FLAPPY BIRD", True, self.GOLD)
        title_rect = title.get_rect(center=(self.screen_width // 2, self.screen_height // 4))
        self.screen.blit(title, title_rect)
        
        # Menu options
        for i, option in enumerate(self.menu_options):
            color = self.GOLD if i == self.selected_option else self.WHITE
            text = self.fonts['medium'].render(option, True, color)
            text_rect = text.get_rect(center=(self.screen_width // 2, 
                                             self.screen_height // 2 + i * 60))
            self.screen.blit(text, text_rect)
            
            # Draw indicator for selected option
            if i == self.selected_option:
                indicator = self.fonts['medium'].render(">", True, self.GOLD)
                indicator_rect = indicator.get_rect(
                    right=text_rect.left - 20, 
                    centery=text_rect.centery
                )
                self.screen.blit(indicator, indicator_rect)
        
        # High score
        high_score_text = self.fonts['small'].render(
            f"High Score: {self.high_score}", True, self.WHITE)
        high_score_rect = high_score_text.get_rect(
            center=(self.screen_width // 2, self.screen_height - 50))
        self.screen.blit(high_score_text, high_score_rect)
    
    def draw_game_ui(self):
        """Draw in-game UI"""
        # Draw score
        score_text = self.fonts['large'].render(
            f"{self.score}", True, self.WHITE)
        score_rect = score_text.get_rect(center=(self.screen_width // 2, 80))
        
        # Add shadow effect
        shadow_text = self.fonts['large'].render(
            f"{self.score}", True, self.BLACK)
        shadow_rect = shadow_text.get_rect(center=(self.screen_width // 2 + 2, 82))
        self.screen.blit(shadow_text, shadow_rect)
        self.screen.blit(score_text, score_rect)
        
        # Draw high score
        if self.high_score > 0:
            high_text = self.fonts['small'].render(
                f"Best: {self.high_score}", True, self.GOLD)
            self.screen.blit(high_text, (10, self.screen_height - 40))
    
    def draw_game_over(self):
        """Draw game over screen"""
        # Dim the background
        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.set_alpha(180)
        overlay.fill(self.BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Game Over text
        game_over = self.fonts['large'].render("GAME OVER", True, self.RED)
        game_over_rect = game_over.get_rect(center=(self.screen_width // 2, 
                                                   self.screen_height // 3))
        self.screen.blit(game_over, game_over_rect)
        
        # Score
        score_text = self.fonts['medium'].render(
            f"Score: {self.score}", True, self.WHITE)
        score_rect = score_text.get_rect(center=(self.screen_width // 2, 
                                                self.screen_height // 2))
        self.screen.blit(score_text, score_rect)
        
        # High score
        if self.score >= self.high_score and self.score > 0:
            high_text = self.fonts['small'].render(
                "NEW HIGH SCORE!", True, self.GOLD)
        else:
            high_text = self.fonts['small'].render(
                f"High Score: {self.high_score}", True, self.WHITE)
        
        high_rect = high_text.get_rect(center=(self.screen_width // 2, 
                                              self.screen_height // 2 + 50))
        self.screen.blit(high_text, high_rect)
        
        # Instructions
        restart_text = self.fonts['small'].render(
            "Press SPACE to restart", True, self.WHITE)
        restart_rect = restart_text.get_rect(center=(self.screen_width // 2, 
                                                    self.screen_height * 3 // 4))
        self.screen.blit(restart_text, restart_rect)
        
        menu_text = self.fonts['small'].render(
            "Press ESC for menu", True, self.WHITE)
        menu_rect = menu_text.get_rect(center=(self.screen_width // 2, 
                                              self.screen_height * 3 // 4 + 40))
        self.screen.blit(menu_text, menu_rect)
    
    def draw_pause_screen(self):
        """Draw pause screen"""
        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.set_alpha(128)
        overlay.fill(self.BLACK)
        self.screen.blit(overlay, (0, 0))
        
        pause_text = self.fonts['large'].render("PAUSED", True, self.WHITE)
        pause_rect = pause_text.get_rect(center=(self.screen_width // 2, 
                                                self.screen_height // 2))
        self.screen.blit(pause_text, pause_rect)
        
        resume_text = self.fonts['small'].render(
            "Press SPACE to resume", True, self.WHITE)
        resume_rect = resume_text.get_rect(center=(self.screen_width // 2, 
                                                  self.screen_height // 2 + 60))
        self.screen.blit(resume_text, resume_rect)
    
    def load_high_score(self):
        """Load high score from file"""
        try:
            save_path = os.path.join(self.resource_path, "high_score.txt")
            if os.path.exists(save_path):
                with open(save_path, "r") as f:
                    self.high_score = int(f.read().strip())
        except:
            self.high_score = 0
    
    def save_high_score(self):
        """Save high score to file"""
        if self.score > self.high_score:
            self.high_score = self.score
            try:
                save_path = os.path.join(self.resource_path, "high_score.txt")
                with open(save_path, "w") as f:
                    f.write(str(self.high_score))
                
                # Trigger Bluetooth broadcast if available
                if hasattr(self, 'bluetooth') and self.bluetooth:
                    self.bluetooth.broadcast_score(self.score)
            except:
                pass
    
    def restart(self):
        """Restart the game"""
        self.bird.reset(self.bird_start_x, self.bird_start_y)
        self.pipes = []
        self.score = 0
        self.lives = 1
        self.game_over = False
        self.game_state = "PLAYING"
        self.pipe_spawn_timer = 0
        
        if self.audio:
            self.audio.play_sound('game_start')
    
    def get_game_state(self) -> dict:
        """Get current game state for saving"""
        return {
            'score': self.score,
            'high_score': self.high_score,
            'lives': self.lives,
            'game_over': self.game_over,
            'game_state': self.game_state
        }
    
    def load_game_state(self, state: dict):
        """Load game state from save"""
        self.score = state.get('score', 0)
        self.high_score = state.get('high_score', 0)
        self.lives = state.get('lives', 1)
        self.game_over = state.get('game_over', False)
        self.game_state = state.get('game_state', "MENU")


# For testing directly
if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((400, 600))
    pygame.display.set_caption("Flappy Bird - Testing")
    
    game = FlappyBirdGame(screen)
    game.run()
    
    pygame.quit()
    sys.exit()