"""Text rendering utilities for LED matrix."""

from rgbmatrix import graphics


class TextRenderer:
    """Handles text rendering on LED matrix."""
    
    def __init__(self, matrix, settings):
        """
        Initialize text renderer.
        
        Args:
            matrix: RGB matrix instance
            settings: Clock settings instance
        """
        self.matrix = matrix
        self.settings = settings
    
    def measure_text_width(self, text: str, font) -> int:
        """
        Return the actual pixel width of text using the specified font.
        
        Args:
            text: Text to measure
            font: Font object
            
        Returns:
            Width in pixels
        """
        width = 0
        for ch in text:
            char_width = font.CharacterWidth(ord(ch))
            if ch == " ":
                char_width = max(1, char_width + self.settings.space_width_adjust)
            width += char_width
        return width
    
    def compute_centered_position(self, text: str, font, font_metrics, vertical_offset: int = 0) -> tuple[int, int]:
        """
        Compute x, y to center text with an optional vertical offset.
        
        Args:
            text: Text to center
            font: Font object
            font_metrics: FontMetrics instance
            vertical_offset: Vertical offset from center
            
        Returns:
            Tuple of (x, y) coordinates
        """
        text_width = self.measure_text_width(text, font)
        display_width = self.matrix.width

        margin = 1
        effective_width = max(0, display_width - 2 * margin)

        # Start with ideal centered position inside the effective area
        x = margin + (effective_width - text_width) // 2
        x = max(margin, x)

        # Ensure the right edge stays inside the visible area
        max_x = display_width - margin - text_width
        if max_x < margin:
            x = margin
        else:
            x = min(x, max_x)

        # Baseline for vertically centered text
        baseline = (self.matrix.height + font_metrics.char_height) // 2
        y = baseline + vertical_offset

        return x, y
    
    def draw_text_compact(self, text: str, x: int, y: int, color: graphics.Color, font, clip_x0: int = None, clip_x1: int = None) -> None:
        """
        Draw text character-by-character with compact word spacing.
        
        Args:
            text: Text to draw
            x: X coordinate
            y: Y coordinate
            color: Text color
            font: Font object
            clip_x0: Optional left clipping boundary (inclusive)
            clip_x1: Optional right clipping boundary (inclusive)
        """
        cursor_x = x
        for ch in text:
            char_width = font.CharacterWidth(ord(ch))
            if ch == " ":
                char_width = max(1, char_width + self.settings.space_width_adjust)
            
            # Check if this character would be visible within clipping bounds
            char_right = cursor_x + char_width - 1
            
            if clip_x0 is not None and clip_x1 is not None:
                # Only draw if character overlaps with visible area
                if char_right >= clip_x0 and cursor_x <= clip_x1:
                    graphics.DrawText(self.matrix, font, cursor_x, y, color, ch)
            else:
                # No clipping, draw normally
                graphics.DrawText(self.matrix, font, cursor_x, y, color, ch)
            
            cursor_x += char_width
    
    def clear_area(self, x: int, y: int, width: int, height: int, padding: int = 5) -> None:
        """
        Clear a specific area of the display.

        Args:
            x: X coordinate
            y: Y coordinate
            width: Width of area
            height: Height of area
            padding: Extra padding around the area
        """
        black = graphics.Color(0, 0, 0)
        for py in range(max(0, y - padding), min(self.matrix.height, y + height + padding)):
            for px in range(max(0, x - padding), min(self.matrix.width, x + width + padding)):
                self.matrix.SetPixel(px, py, black.red, black.green, black.blue)
