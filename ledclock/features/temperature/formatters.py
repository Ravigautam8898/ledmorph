"""Temperature formatting utilities."""


def to_display_temperature(temp_celsius: float, unit: str) -> float:
    """Convert a stored Celsius value to the display unit."""
    if temp_celsius is None:
        return None
    return temp_celsius * 9 / 5 + 32 if unit == "F" else temp_celsius


def format_temperature(temp_value: float, unit: str) -> str:
    """
    Format temperature with unit symbol.
    
    Args:
        temp_value: Temperature value
        unit: Temperature unit ("C" or "F")
        
    Returns:
        Formatted temperature string
    """
    unit_symbol = "°C" if unit == "C" else "°F"
    return f"{temp_value:.1f}{unit_symbol}"
