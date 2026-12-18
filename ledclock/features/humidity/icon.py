"""Humidity icon (water droplet) for LED display."""

from rgbmatrix import graphics


# Icon configuration for different font sizes
HUMIDITY_ICON_CONFIG = {
    "outline_color": (0, 0, 255),  # Fixed gray outline
    "size_adjustments": {
        # Only header fonts used for temp/humidity: 6x10, 5x8, 4x6
        "6x10": (0, 0),
        "5x8": (0, 0),
        "4x6": (0, 0),
    },
    # Position adjustments removed from icon; positioning is handled in
    # features/temperature/position.py and features/humidity/position.py
    "position_adjustments": {},
    "icon_text_gap": 2,  # Gap between icon and text
}


class HumidityIcon:
    """
    Draws a water droplet icon for humidity display.
    
    The droplet has a fixed gray outline and colored fill based on humidity level.
    """
    
    def __init__(self):
        """Initialize the humidity icon."""
        self.config = HUMIDITY_ICON_CONFIG
    
    def get_icon_dimensions(self, font_name: str) -> tuple[int, int]:
        """
        Get the dimensions of the humidity icon for a given font.
        
        Args:
            font_name: Name of the font (e.g., "7x13", "9x18", "10x20")
            
        Returns:
            Tuple of (width, height) in pixels
        """
        # Match temperature icon sizes EXACTLY
        dimensions = {
            "7x13": (5, 9),    # Small droplet - matches temp exactly
            "9x18": (6, 10),   # Medium droplet - matches temp exactly
            "10x20": (7, 13),  # Large droplet - matches temp exactly
            "6x10": (4, 8),    # Standard droplet - matches temp exactly
            "5x8": (4, 7),     # Tiny droplet - matches temp exactly
            "4x6": (3, 6),     # Micro droplet - matches temp exactly
        }
        return dimensions.get(font_name, (5, 9))
    
    def get_icon_text_gap(self) -> int:
        """Get the gap between icon and text."""
        return self.config["icon_text_gap"]
    
    def draw_icon(self, matrix, x: int, y: int, font_name: str, humidity_value: float, fill_color: tuple):
        """
        Draw the humidity droplet icon.
        
        Args:
            matrix: RGB matrix instance
            x: X position (top-left)
            y: Y position (top-left)
            font_name: Font name for size selection
            humidity_value: Humidity percentage (0-100)
            fill_color: RGB tuple for the fill color
        """
        # Get icon dimensions
        width, height = self.get_icon_dimensions(font_name)
        
        # Apply position adjustments
        x_adj, y_adj = self.config["position_adjustments"].get(font_name, (0, 0))
        x += x_adj
        y += y_adj
        
        # Get colors
        outline_r, outline_g, outline_b = self.config["outline_color"]
        outline_color = graphics.Color(outline_r, outline_g, outline_b)
        
        # fill_color is already a tuple (r, g, b)
        fill_r, fill_g, fill_b = fill_color
        fill_color_obj = graphics.Color(fill_r, fill_g, fill_b)
        
        # Calculate fill height based on humidity (0% = empty, 100% = full)
        fill_percentage = max(0, min(100, humidity_value)) / 100.0
        
        # Draw based on size - pass width and height to drawing functions
        if font_name == "10x20":
            self._draw_large_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
        elif font_name == "9x18":
            self._draw_medium_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
        elif font_name == "7x13":
            self._draw_small_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
        elif font_name == "6x10":
            self._draw_standard_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
        elif font_name == "5x8":
            self._draw_tiny_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
        elif font_name == "4x6":
            self._draw_micro_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
        else:  # Default fallback
            self._draw_small_droplet(matrix, x, y, width, height, outline_color, fill_color_obj, fill_percentage)
    
    def _draw_small_droplet(self, matrix, x: int, y: int, width: int, height: int, outline_color, fill_color, fill_percentage: float):
        """Draw small droplet - pointed top, rounded bottom. Size is dynamic based on height parameter."""
        # Outline - Water droplet shape
        # Row 0: Top point
        matrix.SetPixel(x + 2, y, outline_color.red, outline_color.green, outline_color.blue)
        
        # Row 1: Widen
        matrix.SetPixel(x + 1, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 3, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        
        # Main body (widest part) - dynamic based on height
        body_end = height - 3  # Leave 3 rows for bottom rounding
        for row in range(2, body_end):
            matrix.SetPixel(x, y + row, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 4, y + row, outline_color.red, outline_color.green, outline_color.blue)
        
        # Bottom rounding (last 3 rows)
        if height >= 8:  # Only draw full rounding if height allows
            # Start rounding
            matrix.SetPixel(x, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 4, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            
            # Round more
            matrix.SetPixel(x + 1, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            
            # Bottom rounded (not pointed!)
            matrix.SetPixel(x + 2, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
        
        # Fill based on humidity percentage (bottom to top)
        fillable_rows = height - 2  # Exclude top point and bottom point
        fill_height = int(fillable_rows * fill_percentage)
        
        for row in range(fillable_rows - fill_height, fillable_rows):
            actual_row = row + 2
            if actual_row >= 2 and actual_row < height - 2:
                # Wide middle section
                for col in range(1, 4):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
            elif actual_row == height - 2:
                # Narrowing at bottom
                matrix.SetPixel(x + 2, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
    
    def _draw_medium_droplet(self, matrix, x: int, y: int, width: int, height: int, outline_color, fill_color, fill_percentage: float):
        """Draw medium droplet (6 pixels wide) - size is dynamic based on height parameter."""
        # For 6-pixel wide droplet, use similar structure to small but wider
        # Row 0: Top point (center)
        matrix.SetPixel(x + 3, y, outline_color.red, outline_color.green, outline_color.blue)
        
        # Row 1: Widen
        matrix.SetPixel(x + 2, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 4, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        
        # Main body (widest part) - dynamic based on height
        body_end = height - 3  # Leave 3 rows for bottom rounding
        for row in range(2, body_end):
            matrix.SetPixel(x, y + row, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 5, y + row, outline_color.red, outline_color.green, outline_color.blue)
        
        # Bottom rounding (last 3 rows) - only if height allows
        if height >= 8:
            # Start rounding
            matrix.SetPixel(x, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 5, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            
            # Round more
            matrix.SetPixel(x + 1, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 4, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            
            # Bottom rounded
            matrix.SetPixel(x + 2, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
        
        # Fill based on humidity percentage (bottom to top)
        fillable_rows = height - 2  # Exclude top point and bottom point
        fill_height = int(fillable_rows * fill_percentage)
        
        for row in range(fillable_rows - fill_height, fillable_rows):
            actual_row = row + 2
            if actual_row >= 2 and actual_row < height - 2:
                # Wide middle section (4 pixels wide)
                for col in range(1, 5):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
            elif actual_row == height - 2:
                # Narrowing at bottom (2-3 pixels)
                for col in range(2, 4):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
    
    def _draw_large_droplet(self, matrix, x: int, y: int, width: int, height: int, outline_color, fill_color, fill_percentage: float):
        """Draw large droplet (7 pixels wide) - size is dynamic based on height parameter."""
        # Row 0: Top point (center)
        matrix.SetPixel(x + 3, y, outline_color.red, outline_color.green, outline_color.blue)
        
        # Row 1: Widen
        matrix.SetPixel(x + 2, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 4, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        
        # Row 2: Widen more
        matrix.SetPixel(x + 1, y + 2, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 5, y + 2, outline_color.red, outline_color.green, outline_color.blue)
        
        # Main body (widest part) - dynamic based on height
        body_end = height - 3  # Leave 3 rows for bottom rounding
        for row in range(3, body_end):
            matrix.SetPixel(x, y + row, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 6, y + row, outline_color.red, outline_color.green, outline_color.blue)
        
        # Bottom rounding (last 3 rows) - only if height allows
        if height >= 10:
            # Start rounding
            matrix.SetPixel(x, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 6, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            
            # Round more
            matrix.SetPixel(x + 1, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 5, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            
            # Bottom rounded (2-3 pixels)
            matrix.SetPixel(x + 2, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 4, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
        
        # Fill based on humidity percentage (bottom to top)
        fillable_rows = height - 3  # Exclude top point and bottom rows
        fill_height = int(fillable_rows * fill_percentage)
        
        for row in range(fillable_rows - fill_height, fillable_rows):
            actual_row = row + 3
            if actual_row >= 3 and actual_row < height - 2:
                # Wide middle section (5 pixels wide)
                for col in range(1, 6):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
            elif actual_row == height - 2:
                # Narrowing at bottom (3-4 pixels)
                for col in range(2, 5):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)

    def _draw_standard_droplet(self, matrix, x: int, y: int, width: int, height: int, outline_color, fill_color, fill_percentage: float):
        """Draw standard droplet (4 pixels wide) - size is dynamic based on height parameter."""
        # Row 0: Top point (center)
        matrix.SetPixel(x + 2, y, outline_color.red, outline_color.green, outline_color.blue)

        # Row 1: Widen
        matrix.SetPixel(x + 1, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 3, y + 1, outline_color.red, outline_color.green, outline_color.blue)

        # Main body (widest part) - dynamic based on height
        body_end = height - 3  # Leave 3 rows for bottom rounding
        for row in range(2, body_end):
            matrix.SetPixel(x, y + row, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + row, outline_color.red, outline_color.green, outline_color.blue)

        # Bottom rounding (last 3 rows) - only if height allows
        if height >= 7:
            # Start rounding
            matrix.SetPixel(x, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + (height - 3), outline_color.red, outline_color.green, outline_color.blue)

            # Round more
            matrix.SetPixel(x + 1, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 2, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)

            # Bottom rounded
            matrix.SetPixel(x + 1, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 2, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)

        # Fill based on humidity percentage (bottom to top)
        fillable_rows = height - 2  # Exclude top point and bottom point
        fill_height = int(fillable_rows * fill_percentage)

        for row in range(fillable_rows - fill_height, fillable_rows):
            actual_row = row + 2
            if actual_row >= 2 and actual_row < height - 2:
                # Wide middle section (2 pixels wide)
                for col in range(1, 3):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
            elif actual_row == height - 2:
                # Narrowing at bottom (1-2 pixels)
                matrix.SetPixel(x + 1, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
                matrix.SetPixel(x + 2, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)

    def _draw_tiny_droplet(self, matrix, x: int, y: int, width: int, height: int, outline_color, fill_color, fill_percentage: float):
        """Draw tiny droplet (4 pixels wide) - size is dynamic based on height parameter."""
        # Row 0: Top point (center)
        matrix.SetPixel(x + 2, y, outline_color.red, outline_color.green, outline_color.blue)

        # Row 1: Widen
        matrix.SetPixel(x + 1, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 3, y + 1, outline_color.red, outline_color.green, outline_color.blue)

        # Main body (widest part) - dynamic based on height
        body_end = height - 2  # Leave 2 rows for bottom
        for row in range(2, body_end):
            matrix.SetPixel(x, y + row, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + row, outline_color.red, outline_color.green, outline_color.blue)

        # Bottom rounding (last 2 rows)
        if height >= 6:
            # Start rounding
            matrix.SetPixel(x, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)

            # Bottom rounded
            matrix.SetPixel(x + 1, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 2, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)

        # Fill based on humidity percentage (bottom to top)
        fillable_rows = height - 2  # Exclude top point and bottom point
        fill_height = int(fillable_rows * fill_percentage)

        for row in range(fillable_rows - fill_height, fillable_rows):
            actual_row = row + 2
            if actual_row >= 2 and actual_row < height - 1:
                # Wide middle section (2 pixels wide)
                for col in range(1, 3):
                    matrix.SetPixel(x + col, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
            elif actual_row == height - 1:
                # Narrowing at bottom (1-2 pixels)
                matrix.SetPixel(x + 1, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
                matrix.SetPixel(x + 2, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)

    def _draw_micro_droplet(self, matrix, x: int, y: int, width: int, height: int, outline_color, fill_color, fill_percentage: float):
        """Draw micro droplet (3 pixels wide) - size is dynamic based on height parameter."""
        # Row 0: Top point (center)
        matrix.SetPixel(x + 1, y, outline_color.red, outline_color.green, outline_color.blue)

        # Row 1: Widen
        matrix.SetPixel(x, y + 1, outline_color.red, outline_color.green, outline_color.blue)
        matrix.SetPixel(x + 2, y + 1, outline_color.red, outline_color.green, outline_color.blue)

        # Main body (widest part) - dynamic based on height
        body_end = height - 2  # Leave 2 rows for bottom
        for row in range(2, body_end):
            matrix.SetPixel(x, y + row, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 2, y + row, outline_color.red, outline_color.green, outline_color.blue)

        # Bottom rounding (last 2 rows)
        if height >= 5:
            # Start rounding
            matrix.SetPixel(x, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 2, y + (height - 2), outline_color.red, outline_color.green, outline_color.blue)

            # Bottom rounded
            matrix.SetPixel(x + 1, y + (height - 1), outline_color.red, outline_color.green, outline_color.blue)

        # Fill based on humidity percentage (bottom to top)
        fillable_rows = height - 2  # Exclude top point and bottom point
        fill_height = int(fillable_rows * fill_percentage)

        for row in range(fillable_rows - fill_height, fillable_rows):
            actual_row = row + 2
            if actual_row >= 2 and actual_row < height - 1:
                # Wide middle section (1 pixel wide)
                matrix.SetPixel(x + 1, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
            elif actual_row == height - 1:
                # Narrowing at bottom (1 pixel)
                matrix.SetPixel(x + 1, y + actual_row, fill_color.red, fill_color.green, fill_color.blue)
