"""Temperature icon renderer - visual thermometer that fills based on temperature."""

from rgbmatrix import graphics


# Configuration for thermometer appearance
THERMOMETER_CONFIG = {
    # Outline color (fixed, doesn't change with temperature)
    "outline_color": (0, 0, 255),  # Light gray (R, G, B)
    
    # Size adjustments per font (width_adjust, height_adjust)
    # Positive = larger, Negative = smaller
    # Only header fonts used for temp/humidity: 6x10, 5x8, 4x6
    "size_adjustments": {
        "6x10": (0, 0),    # Standard - default size
        "5x8": (0, 0),     # Tiny - default size
        "4x6": (0, 0),     # Micro - default size
    },
    
    # Position adjustments removed from icon; positioning is handled in
    # features/temperature/position.py and features/humidity/position.py
    "position_adjustments": {},
    
    # Gap between icon and text (in pixels)
    "icon_text_gap": 2,
}


class TemperatureIcon:
    """
    Draws a thermometer icon that fills up/down based on temperature.
    
    The icon shows:
    - Fixed outline (light gray) that doesn't change
    - Inner fill that changes color based on temperature
    - Bulb at bottom (always filled with temperature color)
    - Tube that fills based on temperature level
    """
    
    def __init__(self):
        """Initialize the temperature icon renderer."""
        self.config = THERMOMETER_CONFIG
    
    def get_icon_dimensions(self, font_name: str) -> tuple[int, int]:
        """
        Get icon dimensions based on font size.
        
        Args:
            font_name: Name of the temperature font
            
        Returns:
            Tuple of (width, height) for the icon
        """
        # Base dimensions based on font height
        # Only header fonts used for temp/humidity: 6x10, 5x8, 4x6
        base_dimensions = {
            "6x10": (5, 8),    # Standard - 5px wide
            "5x8": (5, 7),     # Tiny - 5px wide
            "4x6": (5, 6),     # Micro - 5px wide
        }
        
        base_width, base_height = base_dimensions.get(font_name, (5, 8))
        
        # Apply size adjustments
        width_adj, height_adj = self.config["size_adjustments"].get(font_name, (0, 0))
        
        return (base_width + width_adj, base_height + height_adj)
    
    def get_position_adjustment(self, font_name: str) -> tuple[int, int]:
        """
        Get position adjustment for the icon.
        
        Args:
            font_name: Name of the temperature font
            
        Returns:
            Tuple of (x_offset, y_offset)
        """
        return self.config["position_adjustments"].get(font_name, (0, 0))
    
    def get_icon_text_gap(self) -> int:
        """Get the gap between icon and text."""
        return self.config["icon_text_gap"]
    
    def draw_icon(self, matrix, x: int, y: int, font_name: str, 
                  temp_value: float, temp_unit: str, fill_color: graphics.Color) -> None:
        """
        Draw the temperature icon with fixed outline and colored fill.
        
        Args:
            matrix: RGB matrix to draw on
            x: X coordinate (top-left corner - exact pixel position)
            y: Y coordinate (top-left corner - exact pixel position)
            font_name: Font name to match size
            temp_value: Current temperature value
            temp_unit: Temperature unit ("C" or "F")
            fill_color: Color to use for the inner fill (changes with temperature)
        """
        width, height = self.get_icon_dimensions(font_name)
        
        # Apply position adjustments (1 pixel = 1 pixel movement)
        x_adj, y_adj = self.get_position_adjustment(font_name)
        x += x_adj
        y += y_adj
        
        # Convert temperature to Celsius for consistent fill calculation
        if temp_unit == "F":
            temp_celsius = (temp_value - 32) * 5 / 9
        else:
            temp_celsius = temp_value
        
        # Calculate fill percentage (0-100%)
        # Range: 0°C (0%) to 45°C (100%)
        fill_percent = max(0, min(100, (temp_celsius / 45) * 100))
        
        # Create outline color
        outline_r, outline_g, outline_b = self.config["outline_color"]
        outline_color = graphics.Color(outline_r, outline_g, outline_b)
        
        # Draw the thermometer based on font size
        if font_name == "6x10":
            self._draw_standard_thermometer(matrix, x, y, width, height, fill_percent, fill_color, outline_color)
        elif font_name == "5x8":
            self._draw_tiny_thermometer(matrix, x, y, width, height, fill_percent, fill_color, outline_color)
        elif font_name == "4x6":
            self._draw_micro_thermometer(matrix, x, y, width, height, fill_percent, fill_color, outline_color)
        else:  # Default fallback
            self._draw_standard_thermometer(matrix, x, y, width, height, fill_percent, fill_color, outline_color)

    def _draw_standard_thermometer(self, matrix, x: int, y: int, width: int, height: int,
                                   fill_percent: float, fill_color: graphics.Color,
                                   outline_color: graphics.Color) -> None:
        """
        Draw standard thermometer (5x8 pixels) with a proper bulb.
        """
        top_y = y
        bulb_height = 4
        bulb_y = top_y + height - bulb_height
        tube_height = height - bulb_height
        tube_y = top_y
        fill_pixels = int((fill_percent / 100) * tube_height)

        # Bulb outline (5px wide, rounded)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y + 3, outline_color.red, outline_color.green, outline_color.blue)
        for px in [0, 4]: matrix.SetPixel(x + px, bulb_y + 2, outline_color.red, outline_color.green, outline_color.blue)
        for px in [0, 4]: matrix.SetPixel(x + px, bulb_y + 1, outline_color.red, outline_color.green, outline_color.blue)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y, outline_color.red, outline_color.green, outline_color.blue)

        # Fill bulb (3px wide)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y + 2, fill_color.red, fill_color.green, fill_color.blue)
        matrix.SetPixel(x + 2, bulb_y + 1, fill_color.red, fill_color.green, fill_color.blue)

        # Tube top cap (3px wide)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, tube_y, outline_color.red, outline_color.green, outline_color.blue)

        # Tube outline (3px wide outer)
        for py in range(1, tube_height):
            matrix.SetPixel(x + 1, tube_y + py, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, tube_y + py, outline_color.red, outline_color.green, outline_color.blue)

        # Fill tube (1px wide)
        for py in range(fill_pixels):
            fill_y = tube_y + tube_height - 1 - py
            if fill_y > tube_y:
                matrix.SetPixel(x + 2, fill_y, fill_color.red, fill_color.green, fill_color.blue)

    def _draw_tiny_thermometer(self, matrix, x: int, y: int, width: int, height: int,
                               fill_percent: float, fill_color: graphics.Color,
                               outline_color: graphics.Color) -> None:
        """
        Draw tiny thermometer (5x7 pixels) with a proper bulb.
        """
        top_y = y
        bulb_height = 3
        bulb_y = top_y + height - bulb_height
        tube_height = height - bulb_height
        tube_y = top_y
        fill_pixels = int((fill_percent / 100) * tube_height)

        # Bulb outline (5px wide, rounded)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y + 2, outline_color.red, outline_color.green, outline_color.blue)
        for px in [0, 4]: matrix.SetPixel(x + px, bulb_y + 1, outline_color.red, outline_color.green, outline_color.blue)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y, outline_color.red, outline_color.green, outline_color.blue)

        # Fill bulb (3px wide)
        matrix.SetPixel(x + 2, bulb_y + 1, fill_color.red, fill_color.green, fill_color.blue)

        # Tube top cap (3px wide)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, tube_y, outline_color.red, outline_color.green, outline_color.blue)

        # Tube outline (3px wide outer)
        for py in range(1, tube_height):
            matrix.SetPixel(x + 1, tube_y + py, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, tube_y + py, outline_color.red, outline_color.green, outline_color.blue)

        # Fill tube (1px wide)
        for py in range(fill_pixels):
            fill_y = tube_y + tube_height - 1 - py
            if fill_y > tube_y:
                matrix.SetPixel(x + 2, fill_y, fill_color.red, fill_color.green, fill_color.blue)

    def _draw_micro_thermometer(self, matrix, x: int, y: int, width: int, height: int,
                                fill_percent: float, fill_color: graphics.Color,
                                outline_color: graphics.Color) -> None:
        """
        Draw micro thermometer (5x6 pixels) with a proper bulb.
        """
        top_y = y
        bulb_height = 3
        bulb_y = top_y + height - bulb_height
        tube_height = height - bulb_height
        tube_y = top_y
        fill_pixels = int((fill_percent / 100) * tube_height)

        # Bulb outline (5px wide, rounded)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y + 2, outline_color.red, outline_color.green, outline_color.blue)
        for px in [0, 4]: matrix.SetPixel(x + px, bulb_y + 1, outline_color.red, outline_color.green, outline_color.blue)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, bulb_y, outline_color.red, outline_color.green, outline_color.blue)

        # Fill bulb (1px wide)
        matrix.SetPixel(x + 2, bulb_y + 1, fill_color.red, fill_color.green, fill_color.blue)

        # Tube top cap (3px wide)
        for px in [1, 2, 3]: matrix.SetPixel(x + px, tube_y, outline_color.red, outline_color.green, outline_color.blue)

        # Tube outline (3px wide outer)
        for py in range(1, tube_height):
            matrix.SetPixel(x + 1, tube_y + py, outline_color.red, outline_color.green, outline_color.blue)
            matrix.SetPixel(x + 3, tube_y + py, outline_color.red, outline_color.green, outline_color.blue)

        # Fill tube (1px wide)
        for py in range(fill_pixels):
            fill_y = tube_y + tube_height - 1 - py
            if fill_y > tube_y:
                matrix.SetPixel(x + 2, fill_y, fill_color.red, fill_color.green, fill_color.blue)
