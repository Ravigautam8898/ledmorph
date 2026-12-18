"""Humidity color calculation for intelligent display."""

from rgbmatrix import graphics


def get_humidity_color(humidity_value: float) -> graphics.Color:
    """
    Get intelligent color based on humidity value with smooth transitions.
    
    Humidity ranges:
    < 30%: Red (too dry)
    30-40%: Orange (dry)
    40-60%: Green (comfortable)
    60-70%: Cyan (humid)
    > 70%: Blue (too humid)
    
    Args:
        humidity_value: Humidity percentage (0-100)
    
    Returns:
        graphics.Color object with RGB values
    """
    # Clamp humidity to 0-100 range
    humidity = max(0, min(100, humidity_value))
    
    # Very smooth color transitions
    if humidity < 30:
        # Red (too dry)
        # Transition from deep red to orange-red
        ratio = humidity / 30
        r = 255
        g = int(0 + 100 * ratio)
        b = 0
        return graphics.Color(r, g, b)
    elif humidity < 40:
        # Orange (dry)
        # Transition from orange-red to orange
        ratio = (humidity - 30) / 10
        r = 255
        g = int(100 + 65 * ratio)
        b = 0
        return graphics.Color(r, g, b)
    elif humidity < 50:
        # Yellow-Green (slightly dry to comfortable)
        # Transition from orange to yellow-green
        ratio = (humidity - 40) / 10
        r = int(255 - 105 * ratio)
        g = int(165 + 90 * ratio)
        b = 0
        return graphics.Color(r, g, b)
    elif humidity < 60:
        # Green (comfortable)
        ratio = (humidity - 50) / 10
        r = int(150 - 150 * ratio)
        g = 255
        b = 0
        return graphics.Color(r, g, b)
    elif humidity < 70:
        # Cyan (humid)
        # Transition from green to cyan
        ratio = (humidity - 60) / 10
        r = 0
        g = 255
        b = int(0 + 200 * ratio)
        return graphics.Color(r, g, b)
    else:
        # Blue (too humid)
        # Transition from cyan to blue
        ratio = min(1.0, (humidity - 70) / 30)
        r = 0
        g = int(255 - 155 * ratio)
        b = int(200 + 55 * ratio)
        return graphics.Color(r, g, b)
