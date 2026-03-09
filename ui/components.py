"""
UI components for building menus and interfaces
"""
import pygame
from typing import Optional, Callable, List, Tuple, Any, Dict
from enum import Enum

# ============================================================================
# Base UI Component
# ============================================================================

class UIComponent:
    """Base class for all UI components"""
    
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        self.visible = True
        self.enabled = True
        self.focused = False
        self.parent = None
        self.children = []
    
    def draw(self, surface: pygame.Surface):
        """Draw component to surface"""
        if not self.visible:
            return
        
        # Draw children
        for child in self.children:
            child.draw(surface)
    
    def handle_event(self, event: pygame.event.Event, mouse_pos: tuple = None) -> bool:
        """Handle a single event"""
        if not self.visible or not self.enabled:
            return False
    
        if mouse_pos is None:
            mouse_pos = pygame.mouse.get_pos()
    
        # Let children handle first
        for child in self.children:
            if child.handle_event(event, mouse_pos):
                return True
    
        return False
    
    def update(self, dt: float):
        """Update component state"""
        for child in self.children:
            child.update(dt)
    
    def add_child(self, child: 'UIComponent'):
        """Add child component"""
        child.parent = self
        self.children.append(child)
    
    def set_position(self, x: int, y: int):
        """Set component position"""
        self.rect.x = x
        self.rect.y = y


# ============================================================================
# Button Component
# ============================================================================

class Button(UIComponent):
    """Clickable button component"""
    
    def __init__(self, x: int, y: int, width: int, height: int, 
                 text: str = "", on_click: Optional[Callable] = None,
                 color: tuple = None):
        super().__init__(x, y, width, height)
        
        self.text = text
        self.on_click = on_click
        
        # Visual properties
        self.colors = {
            'normal': (80, 80, 80),
            'hover': (100, 100, 100),
            'pressed': (120, 120, 120),
            'disabled': (50, 50, 50),
            'text': (255, 255, 255),
            'border': (200, 200, 200)
        }
        
        # Override normal color if color parameter is provided
        if color is not None:
            self.colors['normal'] = color
            self.colors['hover'] = (
                min(color[0] + 20, 255),
                min(color[1] + 20, 255),
                min(color[2] + 20, 255)
            )
            self.colors['pressed'] = (
                min(color[0] + 40, 255),
                min(color[1] + 40, 255),
                min(color[2] + 40, 255)
            )
        
        self.border_radius = 8
        self.border_width = 2
        self.font_size = 24
        
        # State
        self.hovered = False
        self.pressed = False
        self.icon = None
        
        # Animation
        self.animation_speed = 0.2
        self.current_color = self.colors['normal']
    
    def _lerp_color(self, color1: Tuple[int, int, int], 
                   color2: Tuple[int, int, int], 
                   t: float) -> Tuple[int, int, int]:
        """Linear interpolation between two colors"""
        r = int(color1[0] + (color2[0] - color1[0]) * t)
        g = int(color1[1] + (color2[1] - color1[1]) * t)
        b = int(color1[2] + (color2[2] - color1[2]) * t)
        return (r, g, b)
    
    def draw(self, surface: pygame.Surface):
        """Draw the button"""
        if not self.visible:
            return
        
        # Determine color based on state
        if not self.enabled:
            color = self.colors['disabled']
        elif self.pressed:
            color = self.colors['pressed']
        elif self.hovered:
            color = self.colors['hover']
        else:
            color = self.colors['normal']
        
        # Animate color change
        self.current_color = self._lerp_color(self.current_color, color, self.animation_speed)
        
        # Draw button background
        pygame.draw.rect(
            surface, self.current_color, self.rect,
            border_radius=self.border_radius
        )
        
        # Draw border
        pygame.draw.rect(
            surface, self.colors['border'], self.rect,
            width=self.border_width, border_radius=self.border_radius
        )
        
        # Draw text
        if self.text:
            font = pygame.font.Font(None, self.font_size)
            text_surf = font.render(self.text, True, self.colors['text'])
            text_rect = text_surf.get_rect(center=self.rect.center)
            surface.blit(text_surf, text_rect)
        
        super().draw(surface)
    
    def handle_event(self, event: pygame.event.Event, mouse_pos: tuple = None) -> bool:
        """Handle a single event for the button"""
        if not self.visible or not self.enabled:
            return False
        
        if mouse_pos is None:
            mouse_pos = pygame.mouse.get_pos()
        
        # Update hover state on mouse motion
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(mouse_pos)
            return self.hovered
        
        # Check for mouse button down
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(mouse_pos):
                self.pressed = True
                print(f"Button '{self.text}' pressed!")
                return True
        
        # Check for mouse button up
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.pressed:
                self.pressed = False
                if self.rect.collidepoint(mouse_pos):
                    print(f"Button '{self.text}' clicked! Calling on_click")
                    if self.on_click:
                        self.on_click()
                    return True
            self.pressed = False
        
        return False


# ============================================================================
# ListView Component
# ============================================================================

class ListView(UIComponent):
    """Scrollable list view component"""
    
    def __init__(self, x: int, y: int, width: int, height: int,
                 items: List[Dict] = None, items_per_page: int = 5):
        super().__init__(x, y, width, height)
        
        self.items = items or []
        self.items_per_page = items_per_page
        self.selected_index = 0
        self.scroll_offset = 0
        self.item_height = 60
        
        # Visual properties
        self.colors = {
            'background': (30, 30, 50),
            'item': (50, 50, 70),
            'selected': (80, 80, 120),
            'selected_border': (200, 200, 255),
            'text': (255, 255, 255),
            'subtext': (180, 180, 180),
            'border': (100, 100, 100)
        }
        
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 20)
        
        # Calculate max visible items
        self.max_visible_items = min(items_per_page, height // self.item_height)
    
    def draw(self, surface: pygame.Surface):
        """Draw the list view"""
        if not self.visible:
            return
        
        # Draw background
        pygame.draw.rect(surface, self.colors['background'], self.rect)
        pygame.draw.rect(surface, self.colors['border'], self.rect, 2)
        
        # Draw items
        start_idx = self.scroll_offset
        end_idx = min(start_idx + self.max_visible_items, len(self.items))
        
        for i, idx in enumerate(range(start_idx, end_idx)):
            if idx >= len(self.items):
                break
            
            item = self.items[idx]
            item_rect = pygame.Rect(
                self.rect.x + 5,
                self.rect.y + i * self.item_height + 5,
                self.rect.width - 10,
                self.item_height - 10
            )
            
            # Highlight selected item
            if idx == self.selected_index:
                pygame.draw.rect(surface, self.colors['selected'], item_rect, border_radius=5)
                pygame.draw.rect(surface, self.colors['selected_border'], item_rect, 2, border_radius=5)
            
            # Draw item text
            text = item.get('text', 'Unknown')
            subtext = item.get('subtext', '')
            
            text_surf = self.font.render(text, True, self.colors['text'])
            surface.blit(text_surf, (item_rect.x + 10, item_rect.y + 5))
            
            if subtext:
                sub_surf = self.small_font.render(subtext, True, self.colors['subtext'])
                surface.blit(sub_surf, (item_rect.x + 10, item_rect.y + 30))
        
        # Draw scroll indicators
        if self.scroll_offset > 0:
            # Up arrow
            pygame.draw.polygon(surface, (200, 200, 200), [
                (self.rect.centerx - 10, self.rect.y + 10),
                (self.rect.centerx + 10, self.rect.y + 10),
                (self.rect.centerx, self.rect.y)
            ])
        
        if self.scroll_offset + self.max_visible_items < len(self.items):
            # Down arrow
            pygame.draw.polygon(surface, (200, 200, 200), [
                (self.rect.centerx - 10, self.rect.bottom - 10),
                (self.rect.centerx + 10, self.rect.bottom - 10),
                (self.rect.centerx, self.rect.bottom)
            ])
        
        super().draw(surface)
    
    def handle_event(self, event: pygame.event.Event, mouse_pos: tuple = None) -> bool:
        """Handle a single event for the list view"""
        if not self.visible or not self.enabled:
            return False
        
        if mouse_pos is None:
            mouse_pos = pygame.mouse.get_pos()
        
        # Handle keyboard navigation
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected_index = max(0, self.selected_index - 1)
                self.adjust_scroll()
                return True
            elif event.key == pygame.K_DOWN:
                self.selected_index = min(len(self.items) - 1, self.selected_index + 1)
                self.adjust_scroll()
                return True
            elif event.key == pygame.K_RETURN:
                if self.items and 0 <= self.selected_index < len(self.items):
                    item = self.items[self.selected_index]
                    if 'callback' in item and item['callback']:
                        item['callback']()
                    return True
        
        # Handle mouse wheel
        elif event.type == pygame.MOUSEWHEEL:
            if self.rect.collidepoint(mouse_pos):
                self.scroll_offset = max(0, min(
                    len(self.items) - self.max_visible_items,
                    self.scroll_offset - event.y
                ))
                return True
        
        # Handle mouse click
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(mouse_pos):
                # Calculate which item was clicked
                rel_y = mouse_pos[1] - self.rect.y
                clicked_index = self.scroll_offset + (rel_y // self.item_height)
                
                if 0 <= clicked_index < len(self.items):
                    self.selected_index = clicked_index
                    item = self.items[clicked_index]
                    if 'callback' in item and item['callback']:
                        item['callback']()
                    return True
        
        return False
    
    def adjust_scroll(self):
        """Adjust scroll offset to keep selected item visible"""
        if self.selected_index < self.scroll_offset:
            self.scroll_offset = self.selected_index
        elif self.selected_index >= self.scroll_offset + self.max_visible_items:
            self.scroll_offset = self.selected_index - self.max_visible_items + 1


# ============================================================================
# Notification Component
# ============================================================================

class Notification:
    """Floating notification component"""
    
    def __init__(self, message: str, type: str = "info"):
        self.message = message
        self.type = type
        self.lifetime = 3.0  # seconds
        self.age = 0
        self.font = pygame.font.Font(None, 24)
        
        # Set color based on type
        self.colors = {
            "info": (100, 100, 255),
            "success": (100, 255, 100),
            "warning": (255, 255, 100),
            "error": (255, 100, 100)
        }
        self.color = self.colors.get(type, self.colors["info"])
    
    def update(self, dt: float) -> bool:
        """Update notification and return True if expired"""
        self.age += dt
        return self.age >= self.lifetime
    
    def draw(self, screen: pygame.Surface) -> bool:
        """Draw notification and return True if expired"""
        if self.age >= self.lifetime:
            return True
        
        # Calculate alpha based on age
        alpha = 255
        if self.age > self.lifetime - 0.5:
            alpha = int(255 * (self.lifetime - self.age) * 2)
        
        # Create surface with alpha
        width, height = 300, 50
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        
        # Draw background
        bg_color = (*self.color, alpha)
        pygame.draw.rect(surf, bg_color, (0, 0, width, height), border_radius=10)
        pygame.draw.rect(surf, (255, 255, 255, alpha), (0, 0, width, height), 2, border_radius=10)
        
        # Draw text
        text_surf = self.font.render(self.message, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=(width//2, height//2))
        surf.blit(text_surf, text_rect)
        
        # Position at top center of screen
        screen_rect = screen.get_rect()
        screen.blit(surf, (screen_rect.centerx - width//2, 50))
        
        return False


# Export all components
__all__ = ['UIComponent', 'Button', 'ListView', 'Notification']