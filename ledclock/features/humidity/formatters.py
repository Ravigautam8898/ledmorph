"""Humidity formatting utilities."""


def format_humidity(humidity_value: float) -> str:
    """
    Format humidity with percentage symbol.
    
    Args:
        humidity_value: Humidity percentage (0-100)
        
    Returns:
        Formatted humidity string
    """
    return f"{humidity_value:.0f}%"
