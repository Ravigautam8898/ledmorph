"""Display and rendering logic for notifications."""

import time
from typing import Tuple
from rgbmatrix import graphics
from ...core.layout import NOTIF_AREA, clear_rect
from .types import NotificationType
from .colors import get_time_based_greeting_color


class NotificationDisplay:
    """Handles rendering of notifications on the LED matrix."""
    
    def __init__(self, matrix, text_renderer, status_font, status_font_metrics):
        """Initialize the display handler."""
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.status_font = status_font
        self.status_font_metrics = status_font_metrics
        
        # Display tracking
        self._previous_display_text = ""
        self._previous_scroll_offset = 0
        self._previous_brightness = -1
        self._last_settings_updated_at = 0.0
        
        # Scrolling state
        self.scroll_offset = 0
        self.scroll_start_time = 0
        self.base_scroll_speed = 30  # pixels per second
    
    def get_scroll_speed(self, settings) -> float:
        """Calculate scroll speed from global_scroll_speed setting."""
        if settings and hasattr(settings, 'global_scroll_speed'):
            return self.base_scroll_speed * settings.global_scroll_speed
        return self.base_scroll_speed
    
    def draw(self, display_text: str, color_tuple: Tuple[int, int, int], 
             settings_updated_at: float, settings) -> None:
        """
        Draw notification text on the display.
        
        Args:
            display_text: Text to display
            color_tuple: RGB color tuple
            settings_updated_at: Settings update timestamp
            settings: Settings object for scroll speed
        """
        import logging
        if display_text:
            # Safety check for font
            if not self.status_font:
                logging.warning(f"NotificationDisplay.draw() called with None font! Text: '{display_text}'")
                return
            
            # Calculate scroll offset
            text_width = self.text_renderer.measure_text_width(display_text, self.status_font)
            area_width = NOTIF_AREA.width
            scroll_speed = self.get_scroll_speed(settings)
            
            if text_width > area_width and scroll_speed > 0:
                current_time = time.time()
                if self.scroll_start_time == 0:
                    self.scroll_start_time = current_time
                elapsed = current_time - self.scroll_start_time
                scroll_offset = int(elapsed * scroll_speed)
            else:
                scroll_offset = 0
                self.scroll_start_time = 0
                self.scroll_offset = 0
            
            current_brightness = getattr(self.matrix, "brightness", -1)
            
            # Always redraw for scrolling text to ensure smooth animation
            needs_redraw = (
                display_text != self._previous_display_text or
                settings_updated_at != self._last_settings_updated_at or
                current_brightness != self._previous_brightness or
                (text_width > area_width and scroll_speed > 0)  # Always redraw when scrolling
            )
            
            if needs_redraw:
                # Reset scroll start when the text changes so each message
                # starts scrolling from the right edge (not mid-scroll).
                if display_text != self._previous_display_text:
                    self.scroll_start_time = time.time()
                    scroll_offset = 0
                clear_rect(self.matrix, NOTIF_AREA)
                self._previous_display_text = display_text
                self._previous_scroll_offset = scroll_offset
                self._last_settings_updated_at = settings_updated_at
                self._previous_brightness = current_brightness
                
                self._draw_text(display_text, color_tuple, scroll_offset)
        
        elif self._previous_display_text:
            # Text was cleared - clear band once
            clear_rect(self.matrix, NOTIF_AREA)
            self._previous_display_text = ""
            self._previous_scroll_offset = 0
            self.scroll_start_time = 0
    
    def _draw_text(self, text: str, color_tuple: Tuple[int, int, int], 
                   scroll_offset: int) -> None:
        """Draw text at the bottom center of the display."""
        # Safety check for font
        if not self.status_font:
            return
        
        color = graphics.Color(*color_tuple)
        text_width = self.text_renderer.measure_text_width(text, self.status_font)
        
        # Calculate baseline position
        centered_baseline = NOTIF_AREA.y0 + (NOTIF_AREA.height + self.status_font_metrics.char_height) // 2
        baseline = min(centered_baseline, NOTIF_AREA.y1) - 2
        text_y = baseline
        
        area_width = NOTIF_AREA.width
        
        if text_width > area_width:
            # Scrolling text
            text_x = NOTIF_AREA.x0 + area_width - scroll_offset
        else:
            # Centered text
            text_x = NOTIF_AREA.x0 + (area_width - text_width) // 2
        
        graphics.DrawText(self.matrix, self.status_font, text_x, text_y, color, text)
    
    def get_color_for_message(self, display_text: str, notification_type: NotificationType,
                             persistent_status_color: Tuple[int, int, int]) -> Tuple[int, int, int]:
        """Determine the color for a message based on its content."""
        if isinstance(display_text, str):
            display_lower = display_text.lower()
            
            # Network status messages
            if "no wifi" in display_lower or "no internet" in display_lower:
                return NotificationType.WARNING.value
            elif "connected" in display_lower and "wifi" not in display_lower:
                return NotificationType.SUCCESS.value
            elif display_text.startswith("WiFi:"):
                return NotificationType.SUCCESS.value
            elif display_text.startswith("http://") or (":5000" in display_text and "." in display_text):
                return NotificationType.INFO.value
            
            # Time-based greeting colors
            elif any(greeting in display_lower for greeting in 
                    ["good morning", "good afternoon", "good evening", "good night"]):
                return get_time_based_greeting_color()
            
            # Error messages
            elif "error" in display_lower or "err" in display_lower:
                return NotificationType.ERROR.value
        
        return persistent_status_color
    
    def reset_scroll(self) -> None:
        """Reset scroll state for new message."""
        self.scroll_start_time = 0
        self.scroll_offset = 0
