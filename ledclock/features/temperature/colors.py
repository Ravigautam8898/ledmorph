"""Temperature color calculation for intelligent display."""

from rgbmatrix import graphics


def get_temperature_color(temp_value: float, unit: str) -> graphics.Color:
    """
    Get intelligent color based on temperature value with very smooth transitions.
    Optimized for both Celsius and Fahrenheit temperature ranges.
    Works seamlessly with Indian climate (10°C to 45°C / 50°F to 113°F).
    
    Temperature ranges (Celsius / Fahrenheit):
    < 10°C / 50°F: Blue (cold)
    10-15°C / 50-59°F: Cyan (cool)
    15-20°C / 59-68°F: Light Green (pleasant)
    20-25°C / 68-77°F: Green (comfortable)
    25-30°C / 77-86°F: Yellow-Green (warm)
    30-35°C / 86-95°F: Yellow (hot)
    35-40°C / 95-104°F: Orange (very hot)
    40-45°C / 104-113°F: Red-Orange (extreme heat)
    > 45°C / 113°F: Deep Red (dangerous heat)
    
    Args:
        temp_value: Temperature value
        unit: Temperature unit ("C" for Celsius, "F" for Fahrenheit)
    
    Returns:
        graphics.Color object with RGB values
    """
    # Convert Fahrenheit to Celsius for color calculation
    if unit == "F":
        temp_celsius = (temp_value - 32) * 5 / 9
    else:
        temp_celsius = temp_value
    
    # Very smooth color transitions optimized for Indian climate
    if temp_celsius < 10:
        # Blue (cold) - rare in most of India
        return graphics.Color(0, 100, 255)
    elif temp_celsius < 15:
        # Smooth transition from Blue to Cyan
        ratio = (temp_celsius - 10) / 5
        r = int(0 + 100 * ratio)
        g = int(100 + 155 * ratio)
        b = 255
        return graphics.Color(r, g, b)
    elif temp_celsius < 20:
        # Smooth transition from Cyan to Light Green
        ratio = (temp_celsius - 15) / 5
        r = int(100 - 50 * ratio)
        g = int(255 - 30 * ratio)
        b = int(255 - 155 * ratio)
        return graphics.Color(r, g, b)
    elif temp_celsius < 25:
        # Smooth transition to Green (comfortable)
        ratio = (temp_celsius - 20) / 5
        r = int(50 - 50 * ratio)
        g = int(225 + 30 * ratio)
        b = int(100 - 100 * ratio)
        return graphics.Color(r, g, b)
    elif temp_celsius < 30:
        # Smooth transition from Green to Yellow-Green
        ratio = (temp_celsius - 25) / 5
        r = int(0 + 180 * ratio)
        g = 255
        b = 0
        return graphics.Color(r, g, b)
    elif temp_celsius < 35:
        # Smooth transition from Yellow-Green to Yellow
        ratio = (temp_celsius - 30) / 5
        r = int(180 + 75 * ratio)
        g = 255
        b = 0
        return graphics.Color(r, g, b)
    elif temp_celsius < 40:
        # Smooth transition from Yellow to Orange
        ratio = (temp_celsius - 35) / 5
        r = 255
        g = int(255 - 80 * ratio)
        b = 0
        return graphics.Color(r, g, b)
    elif temp_celsius < 45:
        # Smooth transition from Orange to Red-Orange
        ratio = (temp_celsius - 40) / 5
        r = 255
        g = int(175 - 100 * ratio)
        b = int(0 + 30 * ratio)
        return graphics.Color(r, g, b)
    else:
        # Deep Red (dangerous heat - above 45°C / 113°F)
        return graphics.Color(255, 0, 50)
