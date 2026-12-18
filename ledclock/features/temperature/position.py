"""Temperature display position configuration.

Positions are computed relative to the TEMP_HUMID_AREA header band so that
all temperature text stays inside the top-right header half.
"""

from ...core.layout import TEMP_HUMID_AREA

# Font-specific position adjustments (X, Y)
# X: Negative values move LEFT from default right alignment, positive moves RIGHT
# Y: Negative values move UP from baseline, positive moves DOWN
# Adjust these values to fine-tune visual alignment per font.
# Only header fonts used for temp/humidity: 6x10, 5x8, 4x6
TEMPERATURE_POSITION_ADJUSTMENTS = {
    "4x6": (0, 0),
    "5x8": (0, 0),
    "6x10": (0, 0),
}


def get_temperature_position(font_name: str, temp_width: int) -> tuple[int, int]:
    """Calculate temperature display position within TEMP_HUMID_AREA.
    
    Args:
        font_name: Name of the temperature font
        temp_width: Width of temperature text in pixels
        
    Returns:
        Tuple of (x, y) coordinates inside TEMP_HUMID_AREA
    """
    # Get adjustments for current font (default to 0, 0 if not found)
    x_adjustment, y_adjustment = TEMPERATURE_POSITION_ADJUSTMENTS.get(font_name, (0, 0))
    
    # Right-align text inside TEMP_HUMID_AREA
    temp_x = TEMP_HUMID_AREA.x1 - temp_width + 1 + x_adjustment
    
    # Baseline moved up by 1px from the bottom of TEMP_HUMID_AREA so glyphs
    # (including descenders like 'p') stay fully inside the band and are
    # completely cleared.
    temp_y = TEMP_HUMID_AREA.y1 - 1 + y_adjustment
    
    return temp_x, temp_y
