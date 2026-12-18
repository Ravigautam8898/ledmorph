"""Ambient color system for time-based dynamic colors.

Provides vibrant, eye-catching colors that change throughout the day,
creating a living clock experience that reflects the natural progression
of time.
"""

import time as _time
from datetime import datetime
from typing import Tuple


def get_ambient_time_color(hour: int = None) -> Tuple[int, int, int]:
    """
    Get vibrant ambient color for clock time based on current hour.
    
    These colors are more saturated and vibrant than greeting colors,
    designed to make the clock time "pop" and be easily readable while
    still reflecting the time of day.
    
    Color transitions throughout the day:
    - Early Morning (5-7 AM): Soft sunrise colors
    - Morning (8-11 AM): Bright, energetic colors
    - Midday (12-2 PM): Peak brightness, warm tones
    - Afternoon (3-5 PM): Golden, warm colors
    - Evening (6-8 PM): Sunset vibrant colors
    - Night (9 PM-4 AM): Cool, calming colors
    
    Args:
        hour: Hour of day (0-23). If None, uses current hour.
    
    Returns:
        RGB color tuple (r, g, b) with values 0-255
    """
    if hour is None:
        now = datetime.now()
        hour = now.hour
    
    # Early Morning: 5-7 AM (3 hours)
    # Soft sunrise - gentle awakening colors
    if 5 <= hour < 8:
        # 5 AM: Soft pink-orange (255, 150, 120)
        # 6 AM: Peachy orange (255, 180, 130)
        # 7 AM: Warm coral (255, 200, 140)
        progress = (hour - 5) / 3.0
        r = 255
        g = int(150 + (50 * progress))
        b = int(120 + (20 * progress))
        return (r, g, b)
    
    # Morning: 8-11 AM (4 hours)
    # Bright, energetic colors - peak productivity
    elif 8 <= hour < 12:
        # 8 AM: Bright yellow-orange (255, 220, 100)
        # 9 AM: Golden yellow (255, 240, 80)
        # 10 AM: Sunny yellow (255, 255, 60)
        # 11 AM: Lemon yellow (255, 255, 100)
        progress = (hour - 8) / 4.0
        r = 255
        g = int(220 + (35 * progress))
        b = int(100 - (40 * progress) if progress < 0.5 else 60 + (40 * progress))
        return (r, g, b)
    
    # Midday: 12-2 PM (3 hours)
    # Peak brightness - maximum energy
    elif 12 <= hour < 15:
        # 12 PM: Bright white-yellow (255, 255, 150)
        # 1 PM: Warm white (255, 250, 200)
        # 2 PM: Soft white-gold (255, 245, 180)
        progress = (hour - 12) / 3.0
        r = 255
        g = int(255 - (10 * progress))
        b = int(150 + (50 * progress) if progress < 0.67 else 200 - (20 * progress))
        return (r, g, b)
    
    # Afternoon: 3-5 PM (3 hours)
    # Golden, warm colors - winding down
    elif 15 <= hour < 18:
        # 3 PM: Golden (255, 215, 100)
        # 4 PM: Amber (255, 190, 80)
        # 5 PM: Orange-gold (255, 165, 60)
        progress = (hour - 15) / 3.0
        r = 255
        g = int(215 - (50 * progress))
        b = int(100 - (40 * progress))
        return (r, g, b)
    
    # Evening: 6-8 PM (3 hours)
    # Sunset vibrant colors - beautiful transition
    elif 18 <= hour < 21:
        # 6 PM: Deep orange (255, 140, 50)
        # 7 PM: Red-orange (255, 100, 80)
        # 8 PM: Magenta-pink (255, 80, 150)
        progress = (hour - 18) / 3.0
        r = 255
        g = int(140 - (60 * progress))
        b = int(50 + (100 * progress))
        return (r, g, b)
    
    # Night: 9 PM-4 AM (8 hours)
    # Cool, calming colors with progressive dimming for better sleep
    # Colors gradually become dimmer and cooler as night deepens
    else:
        # 9 PM:  Purple-magenta (220, 80, 200)     → bright
        # 10 PM: Purple (160, 70, 200)               → slightly dimmer
        # 11 PM: Indigo (100, 60, 180)               → medium
        # 12 AM: Deep blue (60, 80, 160)             → medium-dim
        # 1 AM:  Muted blue (40, 100, 140)           → dim
        # 2 AM:  Dark teal (30, 110, 120)            → very dim
        # 3 AM:  Deep cyan (25, 90, 100)             → very dim
        # 4 AM:  Soft pre-dawn (50, 130, 150)        → slightly brighter
        
        # Normalize hour to 0-7 range for night period
        if hour >= 21:
            night_hour = hour - 21  # 21-23 becomes 0-2
        else:
            night_hour = hour + 3  # 0-4 becomes 3-7
        
        progress = night_hour / 8.0
        
        # Overall dimming curve: brightest at start (9 PM), dimmest at 2-3 AM, then pre-dawn brightening
        if progress < 0.25:  # 9 PM - 10:30 PM (purple → indigo, moderate dimming)
            phase_progress = progress / 0.25
            r = int(220 - (120 * phase_progress))
            g = int(80 - (20 * phase_progress))
            b = int(200 - (20 * phase_progress))
        elif progress < 0.50:  # 10:30 PM - 12:30 AM (indigo → deep blue, deeper dimming)
            phase_progress = (progress - 0.25) / 0.25
            r = int(100 - (40 * phase_progress))
            g = int(60 + (20 * phase_progress))
            b = int(180 - (20 * phase_progress))
        elif progress < 0.75:  # 12:30 AM - 2:30 AM (deep blue → dark teal, very dim)
            phase_progress = (progress - 0.50) / 0.25
            r = int(60 - (30 * phase_progress))
            g = int(80 + (30 * phase_progress))
            b = int(160 - (40 * phase_progress))
        else:  # 2:30 AM - 4:30 AM (dark teal → soft pre-dawn, gentle brightening)
            phase_progress = (progress - 0.75) / 0.25
            r = int(30 + (20 * phase_progress))
            g = int(110 + (20 * phase_progress))
            b = int(120 + (30 * phase_progress))
        
        return (r, g, b)


def get_ambient_time_color_now() -> Tuple[int, int, int]:
    """
    Get ambient color for current time.
    
    Convenience function that uses the current hour.
    
    Returns:
        RGB color tuple (r, g, b) with values 0-255
    """
    return get_ambient_time_color()


def get_ambient_date_color_from_time(time_color: Tuple[int, int, int]) -> Tuple[int, int, int]:
    """
    Get ambient date color derived from time color.
    
    This creates a harmonized but visually distinct color for the date
    by desaturating and slightly dimming the time color.
    
    Transformation logic:
    - Hue: unchanged (same color family)
    - Saturation: reduced by 15-25%
    - Brightness: reduced by 10-20%
    
    Args:
        time_color: RGB color tuple (r, g, b) with values 0-255
        
    Returns:
        RGB color tuple (r, g, b) with values 0-255
    """
    r, g, b = time_color
    
    # Convert RGB to HSV
    # Normalize RGB values to 0-1 range
    r_norm = r / 255.0
    g_norm = g / 255.0
    b_norm = b / 255.0
    
    # Find max and min values
    max_val = max(r_norm, g_norm, b_norm)
    min_val = min(r_norm, g_norm, b_norm)
    delta = max_val - min_val
    
    # Calculate hue
    if delta == 0:
        h = 0
    elif max_val == r_norm:
        h = 60 * (((g_norm - b_norm) / delta) % 6)
    elif max_val == g_norm:
        h = 60 * (((b_norm - r_norm) / delta) + 2)
    else:  # max_val == b_norm
        h = 60 * (((r_norm - g_norm) / delta) + 4)
    
    # Calculate saturation
    if max_val == 0:
        s = 0
    else:
        s = delta / max_val
    
    # Calculate value (brightness)
    v = max_val
    
    # Apply transformations for date color
    # Reduce saturation by 20% (keeping some vibrancy)
    s_date = s * 0.8
    
    # Reduce brightness by 15% (making it softer)
    v_date = v * 0.85
    
    # Convert back to RGB
    c = v_date * s_date
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v_date - c
    
    if 0 <= h < 60:
        r_temp, g_temp, b_temp = c, x, 0
    elif 60 <= h < 120:
        r_temp, g_temp, b_temp = x, c, 0
    elif 120 <= h < 180:
        r_temp, g_temp, b_temp = 0, c, x
    elif 180 <= h < 240:
        r_temp, g_temp, b_temp = 0, x, c
    elif 240 <= h < 300:
        r_temp, g_temp, b_temp = x, 0, c
    else:  # 300 <= h < 360
        r_temp, g_temp, b_temp = c, 0, x
    
    # Convert back to 0-255 range
    r_final = int((r_temp + m) * 255)
    g_final = int((g_temp + m) * 255)
    b_final = int((b_temp + m) * 255)
    
    # Ensure values are within valid range
    r_final = max(0, min(255, r_final))
    g_final = max(0, min(255, g_final))
    b_final = max(0, min(255, b_final))
    
    return (r_final, g_final, b_final)


def get_ambient_date_color_now() -> Tuple[int, int, int]:
    """
    Get ambient date color for current time.
    
    Convenience function that derives the date color from the current time color.
    
    Returns:
        RGB color tuple (r, g, b) with values 0-255
    """
    time_color = get_ambient_time_color_now()
    return get_ambient_date_color_from_time(time_color)


def hsv_to_rgb(h: float, s: float, v: float) -> Tuple[int, int, int]:
    """Convert HSV (0-1 range) to RGB (0-255).

    Args:
        h: Hue 0-1 (wraps around: red→yellow→green→cyan→blue→magenta→red)
        s: Saturation 0-1
        v: Value (brightness) 0-1

    Returns:
        RGB tuple (r, g, b) with values 0-255
    """
    h = h % 1.0
    hi = int(h * 6)
    f = h * 6 - hi
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)

    if hi == 0:
        r, g, b = v, t, p
    elif hi == 1:
        r, g, b = q, v, p
    elif hi == 2:
        r, g, b = p, v, t
    elif hi == 3:
        r, g, b = p, q, v
    elif hi == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q

    return (int(r * 255), int(g * 255), int(b * 255))


def get_animating_time_colors(num_colors: int = 6) -> list[Tuple[int, int, int]]:
    """Generate per-digit animating colors cycling through the hue wheel.

    Each subsequent digit gets a hue offset so the colours spread across
    the spectrum like a rainbow wave.  The entire wave rotates slowly
    over time so the colours appear to move continuously.

    Args:
        num_colors: How many colours to generate (default 6 = one per digit)

    Returns:
        List of (r, g, b) tuples, one per digit
    """
    # One full hue rotation every 25 seconds — smooth but noticeable
    base_hue = (_time.time() * 0.04) % 1.0
    colors = []
    for i in range(num_colors):
        hue = (base_hue + i / num_colors) % 1.0
        colors.append(hsv_to_rgb(hue, 0.85, 1.0))
    return colors


# Color palette reference for documentation
AMBIENT_COLOR_PALETTE = {
    "5 AM": (255, 150, 120),   # Soft pink-orange
    "6 AM": (255, 180, 130),   # Peachy orange
    "7 AM": (255, 200, 140),   # Warm coral
    "8 AM": (255, 220, 100),   # Bright yellow-orange
    "9 AM": (255, 240, 80),    # Golden yellow
    "10 AM": (255, 255, 60),   # Sunny yellow
    "11 AM": (255, 255, 100),  # Lemon yellow
    "12 PM": (255, 255, 150),  # Bright white-yellow
    "1 PM": (255, 250, 200),   # Warm white
    "2 PM": (255, 245, 180),   # Soft white-gold
    "3 PM": (255, 215, 100),   # Golden
    "4 PM": (255, 190, 80),    # Amber
    "5 PM": (255, 165, 60),    # Orange-gold
    "6 PM": (255, 140, 50),    # Deep orange
    "7 PM": (255, 100, 80),    # Red-orange
    "8 PM": (255, 80, 150),    # Magenta-pink
    "9 PM": (220, 80, 200),    # Purple-magenta
    "10 PM": (180, 80, 220),   # Purple
    "11 PM": (140, 100, 240),  # Blue-purple
    "12 AM": (100, 120, 255),  # Deep blue
    "1 AM": (80, 150, 255),    # Cyan-blue
    "2 AM": (60, 180, 255),    # Cyan
    "3 AM": (60, 200, 240),    # Teal-cyan
    "4 AM": (80, 210, 220),    # Soft cyan
}
