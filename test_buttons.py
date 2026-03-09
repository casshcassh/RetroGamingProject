import pygame
import sys

# Initialize pygame
pygame.init()
screen = pygame.display.set_mode((800, 480))
pygame.display.set_caption("Button Test - Debug Mode")
clock = pygame.time.Clock()

# Try to import Button
try:
    from ui.components import Button
    print("✓ Button imported successfully")
except Exception as e:
    print(f"✗ Failed to import Button: {e}")
    sys.exit(1)

# Create a variable to track clicks
click_count = 0

def on_button_click():
    global click_count
    click_count += 1
    print(f"✅ Button clicked! Count: {click_count}")

# Create a test button
test_button = Button(
    x=350, y=200, width=100, height=50,
    text="CLICK ME",
    on_click=on_button_click,
    color=(100, 150, 200)
)

print(f"Button created at position ({test_button.rect.x}, {test_button.rect.y})")
print(f"Button size: {test_button.rect.width}x{test_button.rect.height}")
print(f"Button colors: {test_button.colors}")
print("Click the button and watch for debug messages!")

# For tracking mouse position
font = pygame.font.Font(None, 24)

running = True
while running:
    mouse_pos = pygame.mouse.get_pos()
    mouse_pressed = pygame.mouse.get_pressed()
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        # Print ALL mouse events for debugging
        if event.type == pygame.MOUSEBUTTONDOWN:
            print(f"\n🔽 MOUSEBUTTONDOWN - Button: {event.button}, Pos: {event.pos}")
            print(f"  Button rect: {test_button.rect}")
            print(f"  Collides? {test_button.rect.collidepoint(event.pos)}")
        
        elif event.type == pygame.MOUSEBUTTONUP:
            print(f"\n🔼 MOUSEBUTTONUP - Button: {event.button}, Pos: {event.pos}")
            print(f"  Button rect: {test_button.rect}")
            print(f"  Collides? {test_button.rect.collidepoint(event.pos)}")
            print(f"  Pressed state: {test_button.pressed}")
        
        elif event.type == pygame.MOUSEMOTION:
            # Only print occasionally to avoid spam
            if pygame.time.get_ticks() % 100 < 16:  # ~6 times per second
                print(f"🖱️ MOUSEMOTION - Pos: {event.pos}, Hovered: {test_button.hovered}")
        
        # Pass the event to the button
        test_button.handle_event(event, mouse_pos)
    
    # Clear screen
    screen.fill((30, 30, 30))
    
    # Draw button
    test_button.draw(screen)
    
    # Draw debug info
    y_offset = 300
    debug_info = [
        f"Mouse: {mouse_pos}",
        f"Button rect: {test_button.rect}",
        f"Hovered: {test_button.hovered}",
        f"Pressed: {test_button.pressed}",
        f"Clicks: {click_count}",
        f"Current color: {test_button.current_color}"
    ]
    
    for i, text in enumerate(debug_info):
        color = (255, 255, 0) if i < 2 else (200, 200, 200)
        text_surf = font.render(text, True, color)
        screen.blit(text_surf, (50, y_offset + i * 25))
    
    # Draw instructions
    text1 = font.render("Click the blue button - watch console", True, (200, 200, 200))
    screen.blit(text1, (200, 450))
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()