# games/pong/pong.py - CLEAN, ERROR-FREE VERSION
import pygame
import sys

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH = 800
HEIGHT = 600

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 100, 100)
BLUE = (100, 100, 255)

# Paddle class
class Paddle:
    def __init__(self, x, y, color=WHITE):
        self.rect = pygame.Rect(x, y, 20, 100)
        self.speed = 7
        self.score = 0
        self.color = color
    
    def move_up(self):
        if self.rect.top > 0:
            self.rect.y -= self.speed
    
    def move_down(self):
        if self.rect.bottom < HEIGHT:
            self.rect.y += self.speed
    
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, WHITE, self.rect, 2)  # White border

# Ball class
class Ball:
    def __init__(self):
        self.rect = pygame.Rect(WIDTH//2 - 10, HEIGHT//2 - 10, 20, 20)
        self.speed_x = 5
        self.speed_y = 3
    
    def update(self):
        # Move ball
        self.rect.x += self.speed_x
        self.rect.y += self.speed_y
        
        # Bounce off top and bottom
        if self.rect.top <= 0 or self.rect.bottom >= HEIGHT:
            self.speed_y = -self.speed_y
        
        # Check if scored
        if self.rect.left <= 0:
            return "right_scored"
        if self.rect.right >= WIDTH:
            return "left_scored"
        
        return None
    
    def bounce(self):
        self.speed_x = -self.speed_x
        # Add random angle
        self.speed_y += (pygame.time.get_ticks() % 5) - 2
    
    def reset(self):
        self.rect.x = WIDTH // 2 - 10
        self.rect.y = HEIGHT // 2 - 10
        self.speed_x = -self.speed_x  # Reverse direction
        self.speed_y = 3
    
    def draw(self, screen):
        pygame.draw.ellipse(screen, WHITE, self.rect)

# Main game function
def main():
    # Setup screen
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pong - Retro Gaming")
    clock = pygame.time.Clock()
    
    # Create fonts
    big_font = pygame.font.Font(None, 74)
    small_font = pygame.font.Font(None, 36)
    
    # Create game objects
    paddle_left = Paddle(50, HEIGHT//2 - 50, RED)
    paddle_right = Paddle(WIDTH - 70, HEIGHT//2 - 50, BLUE)
    ball = Ball()
    
    # Game loop
    running = True
    while running:
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
        
        # Get pressed keys
        keys = pygame.key.get_pressed()
        
        # Move left paddle (W and S keys)
        if keys[pygame.K_w]:
            paddle_left.move_up()
        if keys[pygame.K_s]:
            paddle_left.move_down()
        
        # Move right paddle (Arrow keys)
        if keys[pygame.K_UP]:
            paddle_right.move_up()
        if keys[pygame.K_DOWN]:
            paddle_right.move_down()
        
        # Update ball
        result = ball.update()
        if result == "right_scored":
            paddle_right.score += 1
            ball.reset()
        elif result == "left_scored":
            paddle_left.score += 1
            ball.reset()
        
        # Check collisions with paddles
        if ball.rect.colliderect(paddle_left.rect) or ball.rect.colliderect(paddle_right.rect):
            ball.bounce()
        
        # Draw everything
        screen.fill(BLACK)
        
        # Draw center line
        for y in range(0, HEIGHT, 40):
            pygame.draw.rect(screen, WHITE, (WIDTH//2 - 2, y, 4, 20))
        
        # Draw paddles and ball
        paddle_left.draw(screen)
        paddle_right.draw(screen)
        ball.draw(screen)
        
        # Draw scores
        left_score = big_font.render(str(paddle_left.score), True, WHITE)
        right_score = big_font.render(str(paddle_right.score), True, WHITE)
        screen.blit(left_score, (WIDTH//4, 20))
        screen.blit(right_score, (3*WIDTH//4 - right_score.get_width(), 20))
        
        # Draw controls
        controls = small_font.render("W/S = Left Paddle | Arrow Keys = Right Paddle | ESC = Quit", True, WHITE)
        screen.blit(controls, (WIDTH//2 - controls.get_width()//2, HEIGHT - 40))
        
        # Debug: Show which keys are pressed
        debug_text = f"W:{keys[pygame.K_w]} S:{keys[pygame.K_s]} UP:{keys[pygame.K_UP]} DOWN:{keys[pygame.K_DOWN]}"
        debug_surface = small_font.render(debug_text, True, (255, 255, 0))
        screen.blit(debug_surface, (10, HEIGHT - 80))
        
        # Update display
        pygame.display.flip()
        
        # Control game speed
        clock.tick(60)
    
    # Clean up
    pygame.quit()
    sys.exit()

# Start the game
if __name__ == "__main__":
    print("=" * 50)
    print("PONG - Retro Gaming System")
    print("=" * 50)
    print("Controls:")
    print("  LEFT PADDLE: W = Up, S = Down")
    print("  RIGHT PADDLE: ↑ Arrow = Up, ↓ Arrow = Down")
    print("  ESC = Quit Game")
    print("=" * 50)
    print("Yellow debug text shows 1=Pressed, 0=Not Pressed")
    print("=" * 50)
    main()