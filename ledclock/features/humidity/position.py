"""Humidity display position configuration - aligned with TEMP_HUMID_AREA."""

from ..temperature.position import TEMPERATURE_POSITION_ADJUSTMENTS
from ...core.layout import TEMP_HUMID_AREA


def get_humidity_position(font_name: str, humidity_width: int) -> tuple[int, int]:
    """Calculate humidity display position within TEMP_HUMID_AREA.
    
    Args:
        font_name: Name of the humidity font
        humidity_width: Width of humidity text in pixels
        
    Returns:
        Tuple of (x, y) coordinates inside TEMP_HUMID_AREA
    """
    # Use the same adjustment mapping as temperature
    x_adjustment, y_adjustment = TEMPERATURE_POSITION_ADJUSTMENTS.get(font_name, (0, 0))
    
    # Right-align text inside TEMP_HUMID_AREA, typically next to temperature
    humidity_x = TEMP_HUMID_AREA.x1 - humidity_width + 1 + x_adjustment
    
    # Baseline moved up by 1px from the bottom of TEMP_HUMID_AREA so glyphs
    # (including descenders like 'p') stay fully inside the band and are
    # completely cleared.
    humidity_y = TEMP_HUMID_AREA.y1 - 1 + y_adjustment
    
    return humidity_x, humidity_y
