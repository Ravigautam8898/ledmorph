"""Unified color calculations for weather, temperature, humidity, and more."""

from rgbmatrix import graphics

def get_temperature_color(temp_value: float, unit: str) -> graphics.Color:
    """Get intelligent color based on temperature, optimized for Indian climate."""
    temp_celsius = (temp_value - 32) * 5 / 9 if unit == "F" else temp_value
    
    if temp_celsius < 10:
        return graphics.Color(0, 100, 255)  # Blue
    if temp_celsius < 15:
        ratio = (temp_celsius - 10) / 5
        return graphics.Color(int(0 + 100 * ratio), int(100 + 155 * ratio), 255)
    if temp_celsius < 20:
        ratio = (temp_celsius - 15) / 5
        return graphics.Color(int(100 - 50 * ratio), int(255 - 30 * ratio), int(255 - 155 * ratio))
    if temp_celsius < 25:
        ratio = (temp_celsius - 20) / 5
        return graphics.Color(int(50 - 50 * ratio), int(225 + 30 * ratio), int(100 - 100 * ratio))
    if temp_celsius < 30:
        ratio = (temp_celsius - 25) / 5
        return graphics.Color(int(0 + 180 * ratio), 255, 0)
    if temp_celsius < 35:
        ratio = (temp_celsius - 30) / 5
        return graphics.Color(int(180 + 75 * ratio), 255, 0)
    if temp_celsius < 40:
        ratio = (temp_celsius - 35) / 5
        return graphics.Color(255, int(255 - 80 * ratio), 0)
    if temp_celsius < 45:
        ratio = (temp_celsius - 40) / 5
        return graphics.Color(255, int(175 - 100 * ratio), int(0 + 30 * ratio))
    return graphics.Color(255, 0, 50)  # Deep Red

def get_humidity_color(humidity: float) -> graphics.Color:
    """Get intelligent color based on humidity with smooth transitions.

    Ranges:
        < 30%:  Red (too dry)
        30-40%: Orange (dry)
        40-60%: Green (comfortable)
        60-70%: Cyan (humid)
        > 70%:  Blue (too humid)
    """
    h = max(0, min(100, humidity))

    if h < 30:
        ratio = h / 30
        return graphics.Color(255, int(0 + 100 * ratio), 0)
    if h < 40:
        ratio = (h - 30) / 10
        return graphics.Color(255, int(100 + 65 * ratio), 0)
    if h < 50:
        ratio = (h - 40) / 10
        return graphics.Color(int(255 - 105 * ratio), int(165 + 90 * ratio), 0)
    if h < 60:
        ratio = (h - 50) / 10
        return graphics.Color(int(150 - 150 * ratio), 255, 0)
    if h < 70:
        ratio = (h - 60) / 10
        return graphics.Color(0, 255, int(0 + 200 * ratio))
    # Above 70%: cyan to deep blue
    ratio = min(1.0, (h - 70) / 30)
    return graphics.Color(0, int(255 - 155 * ratio), int(200 + 55 * ratio))

def get_uvi_color(uvi: float) -> graphics.Color:
    """Get color based on UV index."""
    if uvi < 3:
        return graphics.Color(0, 255, 0)  # Green
    if uvi < 6:
        return graphics.Color(255, 255, 0)  # Yellow
    if uvi < 8:
        return graphics.Color(255, 127, 0)  # Orange
    if uvi < 11:
        return graphics.Color(255, 0, 0)  # Red
    return graphics.Color(128, 0, 128)  # Purple

def get_wind_color(wind_speed: float) -> graphics.Color:
    """Get color based on wind speed (m/s)."""
    if wind_speed < 2:
        return graphics.Color(200, 200, 200)  # Light Gray
    if wind_speed < 5:
        return graphics.Color(173, 216, 230)  # Light Blue
    if wind_speed < 10:
        return graphics.Color(100, 149, 237)  # Cornflower Blue
    return graphics.Color(255, 255, 0) # Yellow for high wind

def get_weather_condition_color(condition: str) -> graphics.Color:
    """Get color based on weather condition string from OpenWeatherMap."""
    condition = condition.lower()
    if "thunderstorm" in condition:
        return graphics.Color(128, 0, 128)  # Purple
    if "drizzle" in condition:
        return graphics.Color(70, 130, 180)  # SteelBlue
    if "rain" in condition:
        if "freezing" in condition or "shower" in condition:
            return graphics.Color(135, 206, 250)  # LightSkyBlue
        return graphics.Color(0, 0, 255)  # Blue
    if "snow" in condition or "sleet" in condition:
        return graphics.Color(255, 250, 250)  # Snow
    if "clear" in condition:
        return graphics.Color(255, 255, 0)  # Yellow
    if "clouds" in condition:
        if "few" in condition or "scattered" in condition:
            return graphics.Color(211, 211, 211)  # LightGray
        return graphics.Color(192, 192, 192)  # Silver
    if any(x in condition for x in ["mist", "smoke", "haze", "dust", "fog", "sand", "ash"]):
        return graphics.Color(169, 169, 169)  # DarkGray
    if "squall" in condition:
        return graphics.Color(47, 79, 79)  # DarkSlateGray
    if "tornado" in condition:
        return graphics.Color(0, 0, 0)  # Black
    return graphics.Color(255, 255, 255)  # Default to white


def get_sunrise_sunset_color(hour: int, is_sunrise: bool) -> graphics.Color:
    """Get smooth color transition for sunrise and sunset based on time of day.
    
    Args:
        hour: Current hour (0-23, normalized automatically)
        is_sunrise: True for sunrise colors, False for sunset colors
        
    Returns:
        Color that transitions smoothly throughout the day/night cycle
    """
    # Normalize hour to 0-23 range (handle 24:00 edge case)
    hour = hour % 24
    
    # Seasonal bias calculation (optional enhancement)
    # Winter: December-February (12, 1, 2), Summer: June-August (6, 7, 8)
    import datetime
    current_month = datetime.datetime.now().month
    seasonal_bias = 0
    
    if current_month in [12, 1, 2]:  # Winter months
        seasonal_bias = -10  # Slightly cooler (less red, more blue)
    elif current_month in [6, 7, 8]:  # Summer months
        seasonal_bias = 10   # Slightly warmer (more red, less blue)
    
    if is_sunrise:
        # Sunrise colors: transition from dark blue to orange
        if hour < 4:
            # Pre-dawn: deep blue to indigo
            ratio = hour / 4
            base_r = int(0 + 0 * ratio)
            base_g = int(0 + 50 * ratio)
            base_b = int(139 - 39 * ratio)
            
            # Apply seasonal bias
            r = max(0, min(255, base_r + seasonal_bias))
            g = max(0, min(255, base_g + seasonal_bias))
            b = max(0, min(255, base_b + seasonal_bias))
            
            return graphics.Color(r, g, b)
        elif hour < 6:
            # Dawn: indigo to orange
            ratio = (hour - 4) / 2
            base_r = int(0 + 255 * ratio)
            base_g = int(50 + 155 * ratio)
            base_b = int(100 - 100 * ratio)
            
            # Apply seasonal bias
            r = max(0, min(255, base_r + seasonal_bias))
            g = max(0, min(255, base_g + seasonal_bias))
            b = max(0, min(255, base_b + seasonal_bias))
            
            return graphics.Color(r, g, b)
        elif hour < 8:
            # Morning: orange to yellow
            ratio = (hour - 6) / 2
            base_r = 255
            base_g = int(205 + 50 * ratio)
            base_b = int(0 + 0 * ratio)
            
            # Apply seasonal bias
            r = max(0, min(255, base_r + seasonal_bias))
            g = max(0, min(255, base_g + seasonal_bias))
            b = max(0, min(255, base_b + seasonal_bias))
            
            return graphics.Color(r, g, b)
        else:
            # Daytime: bright yellow
            return graphics.Color(255, 255, 0)
    else:
        # Sunset colors: transition from orange to dark blue
        if hour < 16:
            # Daytime: bright yellow
            return graphics.Color(255, 255, 0)
        elif hour < 18:
            # Evening: yellow to orange
            ratio = (hour - 16) / 2
            base_r = 255
            base_g = int(255 - 50 * ratio)
            base_b = int(0 + 0 * ratio)
            
            # Apply seasonal bias
            r = max(0, min(255, base_r + seasonal_bias))
            g = max(0, min(255, base_g + seasonal_bias))
            b = max(0, min(255, base_b + seasonal_bias))
            
            return graphics.Color(r, g, b)
        elif hour < 20:
            # Dusk: orange to indigo
            ratio = (hour - 18) / 2
            base_r = int(255 - 255 * ratio)
            base_g = int(205 - 155 * ratio)
            base_b = int(0 + 100 * ratio)
            
            # Apply seasonal bias
            r = max(0, min(255, base_r + seasonal_bias))
            g = max(0, min(255, base_g + seasonal_bias))
            b = max(0, min(255, base_b + seasonal_bias))
            
            return graphics.Color(r, g, b)
        else:
            # Night: indigo to dark blue
            ratio = (hour - 20) / 4
            base_r = int(0 + 0 * ratio)
            base_g = int(50 + 50 * ratio)
            base_b = int(100 + 39 * ratio)
            
            # Apply seasonal bias
            r = max(0, min(255, base_r + seasonal_bias))
            g = max(0, min(255, base_g + seasonal_bias))
            b = max(0, min(255, base_b + seasonal_bias))
            
            return graphics.Color(r, g, b)
