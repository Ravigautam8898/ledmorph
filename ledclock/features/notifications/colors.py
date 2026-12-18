"""Time-based greeting color gradients."""

from datetime import datetime
from typing import Tuple


def get_time_based_greeting_color() -> Tuple[int, int, int]:
    """
    Get greeting color based on current hour with smooth gradient transitions.
    
    Color transitions throughout the day:
    - 6-11 AM: Morning (sunrise orange to bright yellow)
    - 12-16 PM: Afternoon (bright yellow to warm yellow)
    - 17-20 PM: Evening (warm yellow to purple/lavender)
    - 21-5 AM: Night (purple to deep blue to dark blue)
    
    Returns:
        RGB color tuple for the current hour
    """
    now = datetime.now()
    hour = now.hour
    
    # Morning: 6 AM - 11 AM (6 hours)
    # Gradient from sunrise orange to bright yellow
    if 6 <= hour < 12:
        progress = (hour - 6) / 6.0  # 0.0 to 1.0
        r = int(200 + (55 * progress))
        g = int(100 + (120 * progress))
        b = int(50 + (70 * progress))
        return (r, g, b)
    
    # Afternoon: 12 PM - 4 PM (5 hours)
    # Gradient from bright yellow to warm afternoon yellow
    elif 12 <= hour < 17:
        progress = (hour - 12) / 5.0  # 0.0 to 1.0
        r = int(255 - (10 * progress))
        g = int(230 - (20 * progress))
        b = int(130 + (30 * progress))
        return (r, g, b)
    
    # Evening: 5 PM - 8 PM (4 hours)
    # Gradient from warm gold to purple/lavender (sunset)
    elif 17 <= hour < 21:
        progress = (hour - 17) / 4.0  # 0.0 to 1.0
        r = int(240 - (40 * progress))
        g = int(200 - (50 * progress))
        b = int(160 + (95 * progress))
        return (r, g, b)
    
    # Night: 9 PM - 5 AM (9 hours)
    # Gradient from purple to deep blue to dark blue
    else:
        # Normalize hour to 0-8 range for night period
        if hour >= 21:
            night_hour = hour - 21  # 21-23 becomes 0-2
        else:
            night_hour = hour + 3  # 0-5 becomes 3-8
        
        progress = night_hour / 9.0  # 0.0 to 1.0
        
        # Start from purple, transition through blues
        r = int(180 - (90 * progress))
        g = int(140 - (45 * progress))
        b = int(255 - (135 * progress))
        
        return (r, g, b)
