"""
UI components for building menus and interfaces
"""
import pygame
from typing import Optional, Callable, List, Tuple, Any
from dataclasses import dataclass
from enum import Enum

class Alignment(Enum):
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"

@dataclass
class ColorScheme:
    background: Tuple[int, int, int]
    foreground: Tuple[int, int, int]
    accent: Tuple[int, int, int]
    text: Tuple[int, int, int]
    disabled: Tuple[int, int, int]
    success: Tuple[int, int, int]
    warning: Tuple[int, int, int]
    error: Tuple[int, int, int]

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
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle Pygame event, return True if consumed"""
        if not self.visible or not self.enabled:
            return False
        
        # Let children handle first
        for child in self.children:
            if child.handle_event(event):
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
    
    def remove_child(self, child: 'UIComponent'):
        """Remove child component"""
        if child in self.children:
            child.parent = None
            self.children.remove(child)
    
    def set_position(self, x: int, y: int):
        """Set component position"""
        self.rect.x = x
        self.rect.y = y
    
    def set_size(self, width: int, height: int):
        """Set component size"""
        self.rect.width = width
        self.rect.height = height

class Button(UIComponent):
    """Clickable button"""
    
    def __init__(self, x: int, y: int, width: int, height: int, 
                 text: str = "", on_click: Optional[Callable] = None):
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
    
    def draw(self, surface: pygame.Surface):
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
        
        # Draw icon if present
        if self.icon:
            icon_rect = self.icon.get_rect()
            icon_rect.center = (self.rect.left + 30, self.rect.center[1])
            surface.blit(self.icon, icon_rect)
        
        # Draw children
        super().draw(surface)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        if not super().handle_event(event):
            return False
        
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return self.hovered
        
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos) and self.enabled:
                self.pressed = True
                return True
        
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.pressed and self.rect.collidepoint(event.pos):
                self.pressed = False
                if self.on_click:
                    self.on_click()
                return True
            self.pressed = False
        
        return False
    
    def _lerp_color(self, color1: Tuple[int, int, int], 
                   color2: Tuple[int, int, int], 
                   t: float) -> Tuple[int, int, int]:
        """Linear interpolation between two colors"""
        r = int(color1[0] + (color2[0] - color1[0]) * t)
        g = int(color1[1] + (color2[1] - color1[1]) * t)
        b = int(color1[2] + (color2[2] - color1[2]) * t)
        return (r, g, b)
    
    def set_text(self, text: str):
        """Set button text"""
        self.text = text
    
    def set_colors(self, normal: Tuple[int, int, int],
                   hover: Tuple[int, int, int],
                   pressed: Tuple[int, int, int]):
        """Set button colors"""
        self.colors['normal'] = normal
        self.colors['hover'] = hover
        self.colors['pressed'] = pressed

class Slider(UIComponent):
    """Value slider component"""
    
    def __init__(self, x: int, y: int, width: int, height: int,
                 min_value: float = 0.0, max_value: float = 1.0,
                 value: float = 0.5, on_change: Optional[Callable] = None):
        super().__init__(x, y, width, height)
        
        self.min_value = min_value
        self.max_value = max_value
        self.value = max(min_value, min(max_value, value))
        self.on_change = on_change
        
        # Visual properties
        self.colors = {
            'track': (60, 60, 60),
            'fill': (0, 150, 255),
            'thumb': (255, 255, 255),
            'border': (100, 100, 100)
        }
        
        self.thumb_size = 20
        self.border_radius = 4
        
        # State
        self.dragging = False
    
    def draw(self, surface: pygame.Surface):
        if not self.visible:
            return
        
        # Calculate fill width
        fill_width = int((self.value - self.min_value) / 
                        (self.max_value - self.min_value) * self.rect.width)
        
        # Draw track
        track_rect = pygame.Rect(
            self.rect.x, 
            self.rect.centery - 2,
            self.rect.width, 
            4
        )
        pygame.draw.rect(surface, self.colors['track'], track_rect, 
                        border_radius=self.border_radius)
        
        # Draw fill
        if fill_width > 0:
            fill_rect = pygame.Rect(
                self.rect.x,
                self.rect.centery - 2,
                fill_width,
                4
            )
            pygame.draw.rect(surface, self.colors['fill'], fill_rect,
                           border_radius=self.border_radius)
        
        # Draw thumb
        thumb_x = self.rect.x + fill_width - self.thumb_size // 2
        thumb_rect = pygame.Rect(
            thumb_x,
            self.rect.centery - self.thumb_size // 2,
            self.thumb_size,
            self.thumb_size
        )
        pygame.draw.circle(surface, self.colors['thumb'], thumb_rect.center, 
                          self.thumb_size // 2)
        pygame.draw.circle(surface, self.colors['border'], thumb_rect.center,
                          self.thumb_size // 2, 1)
        
        # Draw value text
        font = pygame.font.Font(None, 20)
        value_text = f"{self.value:.1f}"
        text_surf = font.render(value_text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(midleft=(self.rect.right + 10, 
                                               self.rect.centery))
        surface.blit(text_surf, text_rect)
        
        super().draw(surface)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        if not super().handle_event(event):
            return False
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._get_thumb_rect().collidepoint(event.pos):
                self.dragging = True
                return True
        
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self.dragging = False
                return True
        
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._update_value_from_mouse(event.pos[0])
            return True
        
        return False
    
    def _get_thumb_rect(self) -> pygame.Rect:
        """Get current thumb rectangle"""
        fill_width = int((self.value - self.min_value) / 
                        (self.max_value - self.min_value) * self.rect.width)
        thumb_x = self.rect.x + fill_width - self.thumb_size // 2
        
        return pygame.Rect(
            thumb_x,
            self.rect.centery - self.thumb_size // 2,
            self.thumb_size,
            self.thumb_size
        )
    
    def _update_value_from_mouse(self, mouse_x: int):
        """Update value based on mouse position"""
        # Clamp mouse position to slider bounds
        clamped_x = max(self.rect.left, min(self.rect.right, mouse_x))
        
        # Calculate new value
        relative_x = clamped_x - self.rect.left
        percentage = relative_x / self.rect.width
        new_value = self.min_value + percentage * (self.max_value - self.min_value)
        
        # Round to nearest 0.1
        new_value = round(new_value * 10) / 10
        
        if new_value != self.value:
            self.value = new_value
            if self.on_change:
                self.on_change(self.value)
    
    def set_value(self, value: float):
        """Set slider value"""
        self.value = max(self.min_value, min(self.max_value, value))
        if self.on_change:
            self.on_change(self.value)

class Label(UIComponent):
    """Text label component"""
    
    def __init__(self, x: int, y: int, text: str = "", 
                 font_size: int = 24, color: Tuple[int, int, int] = (255, 255, 255),
                 alignment: Alignment = Alignment.LEFT):
        super().__init__(x, y, 0, 0)  # Size will be determined by text
        
        self.text = text
        self.font_size = font_size
        self.color = color
        self.alignment = alignment
        self.background_color = None
        self.padding = 5
    
    def draw(self, surface: pygame.Surface):
        if not self.visible or not self.text:
            return
        
        # Create font
        font = pygame.font.Font(None, self.font_size)
        text_surf = font.render(self.text, True, self.color)
        
        # Calculate position based on alignment
        if self.alignment == Alignment.LEFT:
            text_rect = text_surf.get_rect(midleft=(self.rect.x, self.rect.centery))
        elif self.alignment == Alignment.CENTER:
            text_rect = text_surf.get_rect(center=self.rect.center)
        else:  # RIGHT
            text_rect = text_surf.get_rect(midright=(self.rect.right, self.rect.centery))
        
        # Draw background if specified
        if self.background_color:
            bg_rect = text_rect.inflate(self.padding * 2, self.padding * 2)
            pygame.draw.rect(surface, self.background_color, bg_rect, border_radius=4)
        
        # Draw text
        surface.blit(text_surf, text_rect)
        
        super().draw(surface)
    
    def set_text(self, text: str):
        """Set label text"""
        self.text = text
    
    def set_color(self, color: Tuple[int, int, int]):
        """Set text color"""
        self.color = color

class Panel(UIComponent):
    """Container panel for other components"""
    
    def __init__(self, x: int, y: int, width: int, height: int,
                 color: Tuple[int, int, int] = (40, 40, 60),
                 border_color: Optional[Tuple[int, int, int]] = None,
                 border_width: int = 2,
                 corner_radius: int = 8):
        super().__init__(x, y, width, height)
        
        self.color = color
        self.border_color = border_color
        self.border_width = border_width
        self.corner_radius = corner_radius
        self.transparent = False
    
    def draw(self, surface: pygame.Surface):
        if not self.visible:
            return
        
        # Draw panel background
        if not self.transparent:
            pygame.draw.rect(
                surface, self.color, self.rect,
                border_radius=self.corner_radius
            )
        
        # Draw border
        if self.border_color:
            pygame.draw.rect(
                surface, self.border_color, self.rect,
                width=self.border_width, border_radius=self.corner_radius
            )
        
        # Draw children
        super().draw(surface)

class ListBox(UIComponent):
    """List box for displaying selectable items"""
    
    def __init__(self, x: int, y: int, width: int, height: int,
                 items: List[str] = None, on_select: Optional[Callable] = None):
        super().__init__(x, y, width, height)
        
        self.items = items or []
        self.selected_index = -1
        self.on_select = on_select
        self.scroll_offset = 0
        self.item_height = 30
        
        # Visual properties
        self.colors = {
            'background': (30, 30, 50),
            'item': (50, 50, 70),
            'selected': (0, 100, 200),
            'text': (255, 255, 255),
            'border': (80, 80, 100)
        }
        
        self.font_size = 20
    
    def draw(self, surface: pygame.Surface):
        if not self.visible:
            return
        
        # Draw background
        pygame.draw.rect(surface, self.colors['background'], self.rect)
        pygame.draw.rect(surface, self.colors['border'], self.rect, 1)
        
        # Calculate visible items
        visible_items = len(self.items)
        max_visible = self.rect.height // self.item_height
        
        # Draw items
        for i in range(max_visible):
            item_index = self.scroll_offset + i
            if item_index >= len(self.items):
                break
            
            item_rect = pygame.Rect(
                self.rect.x,
                self.rect.y + i * self.item_height,
                self.rect.width,
                self.item_height
            )
            
            # Draw item background
            color = self.colors['selected'] if item_index == self.selected_index else self.colors['item']
            pygame.draw.rect(surface, color, item_rect)
            
            # Draw item text
            font = pygame.font.Font(None, self.font_size)
            text_surf = font.render(self.items[item_index], True, self.colors['text'])
            text_rect = text_surf.get_rect(midleft=(item_rect.x + 10, item_rect.centery))
            surface.blit(text_surf, text_rect)
        
        super().draw(surface)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        if not super().handle_event(event):
            return False
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                # Calculate which item was clicked
                rel_y = event.pos[1] - self.rect.y
                item_index = self.scroll_offset + rel_y // self.item_height
                
                if 0 <= item_index < len(self.items):
                    self.selected_index = item_index
                    if self.on_select:
                        self.on_select(item_index, self.items[item_index])
                    return True
        
        elif event.type == pygame.MOUSEWHEEL:
            if self.rect.collidepoint(pygame.mouse.get_pos()):
                self.scroll_offset = max(0, min(len(self.items) - 1, 
                                              self.scroll_offset - event.y))
                return True
        
        return False
    
    def add_item(self, item: str):
        """Add item to list"""
        self.items.append(item)
    
    def remove_item(self, index: int):
        """Remove item from list"""
        if 0 <= index < len(self.items):
            self.items.pop(index)
            if self.selected_index >= len(self.items):
                self.selected_index = len(self.items) - 1
    
    def clear(self):
        """Clear all items"""
        self.items.clear()
        self.selected_index = -1
        self.scroll_offset = 0
    
    def get_selected(self) -> Optional[str]:
        """Get selected item"""
        if 0 <= self.selected_index < len(self.items):
            return self.items[self.selected_index]
        return None