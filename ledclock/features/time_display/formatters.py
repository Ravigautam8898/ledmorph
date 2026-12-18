"""Time formatting utilities."""

from datetime import datetime


def format_time(now: datetime, show_seconds: bool, use_24h: bool) -> str:
    """
    Format time string based on settings.
    
    Args:
        now: Current datetime
        show_seconds: Whether to show seconds
        use_24h: Whether to use 24-hour format
        
    Returns:
        Formatted time string
    """
    if show_seconds:
        if use_24h:
            return now.strftime("%H:%M:%S")
        return now.strftime("%I:%M:%S")  # 12h, zero-padded hour
    else:
        if use_24h:
            return now.strftime("%H:%M")
        return now.strftime("%I:%M")  # 12h without seconds
