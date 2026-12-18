"""Date formatting utilities."""

from datetime import datetime


def format_date(now: datetime, date_format: str) -> str:
    """
    Format date string using the configured format.
    
    Args:
        now: Current datetime
        date_format: strftime format string
        
    Returns:
        Formatted date string
    """
    return now.strftime(date_format)
