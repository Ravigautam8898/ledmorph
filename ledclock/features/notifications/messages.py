"""Notification message generators for settings changes."""

from typing import Optional


def get_brightness_change_message(old_brightness: int, new_brightness: int,
                                 light_level: float, is_auto: bool = False) -> str:
    """Generate brightness change notification message."""
    arrow = "▲" if new_brightness > old_brightness else "▼"
    if is_auto:
        return f"Auto Bri {arrow} {new_brightness}%"
    else:
        return f"Bri {arrow} {new_brightness}%"


def get_setting_notification(setting_name: str, old_value, new_value) -> Optional[str]:
    """Generate notification message for a setting change."""
    
    # Auto brightness settings
    if setting_name == "auto_brightness":
        return "Auto Brightness ON" if new_value else "Auto Brightness OFF"
    if setting_name == "auto_brightness_min":
        return f"Auto Bri Min: {new_value}%"
    if setting_name == "auto_brightness_max":
        return f"Auto Bri Max: {new_value}%"
    if setting_name == "auto_brightness_comfort_gain":
        return f"Comfort Gain: {new_value:.2f}"
    if setting_name == "auto_brightness_lux_sensitivity":
        return f"Lux Sens: {new_value:.3f}"
    if setting_name == "auto_brightness_min_lux_step":
        return f"Min Lux Step: {new_value:.1f}"
    if setting_name == "auto_brightness_brightness_sensitivity":
        # 0.5=gentle, 1.0=normal, 2.0=steep
        return f"Curve: {new_value:.2f}"
    
    # Time settings
    if setting_name == "use_24h":
        return "24-Hour Format" if new_value else "12-Hour Format"
    if setting_name == "show_seconds":
        return "Seconds ON" if new_value else "Seconds OFF"
    if setting_name == "time_font":
        return f"Time Font: {str(new_value).title()}"
    if setting_name == "time_font_family":
        return f"Font: {str(new_value).title()}"
    if setting_name == "time_font_size":
        return f"Size: {str(new_value).title()}"
    if setting_name == "morph_stroke_width":
        return f"Stroke Width: {new_value}"
    if setting_name == "morph_speed":
        # Map float value (0.001-0.01) to human-readable label
        if new_value <= 0.002:
            speed_label = "Very Fast"
        elif new_value <= 0.0035:
            speed_label = "Fast"
        elif new_value <= 0.006:
            speed_label = "Medium"
        elif new_value <= 0.008:
            speed_label = "Slow"
        else:
            speed_label = "Very Slow"
        return f"Morph Speed: {speed_label}"
    if setting_name == "morph_flash_enabled":
        return "Flash Effect ON" if new_value else "Flash Effect OFF"
    if setting_name in ["morph_flash_r", "morph_flash_g", "morph_flash_b"]:
        return "Flash Color Updated"
    if setting_name == "time_ambient_mode":
        return "Ambient Mode ON" if new_value else "Ambient Mode OFF"
    if setting_name in ["time_color_r", "time_color_g", "time_color_b"]:
        return "Time Color Updated"
    
    # Date settings
    if setting_name == "show_date":
        return "Date Display ON" if new_value else "Date Display OFF"
    if setting_name == "date_font":
        return f"Date Font: {new_value}"
    if setting_name == "date_format":
        return "Date Format Updated"
    if setting_name == "date_ambient_mode":
        return "Date Ambient ON" if new_value else "Date Ambient OFF"
    if setting_name == "date_scroll_direction":
        return f"Scroll: {new_value.title()}"
    if setting_name in ["date_color_r", "date_color_g", "date_color_b"]:
        return "Date Color Updated"
    
    # Temperature settings
    if setting_name == "show_temperature":
        return "Temperature ON" if new_value else "Temperature OFF"
    if setting_name == "temperature_unit":
        return f"Temp Unit: °{new_value}"
    if setting_name == "show_temp_icon":
        return "Temp Icon ON" if new_value else "Temp Icon OFF"
    if setting_name in ["temperature_color_r", "temperature_color_g", "temperature_color_b"]:
        return "Temp Color Updated"
    
    # Humidity settings
    if setting_name == "show_humidity":
        return "Humidity ON" if new_value else "Humidity OFF"
    if setting_name == "show_humidity_icon":
        return "Humidity Icon ON" if new_value else "Humidity Icon OFF"
    
    # Temperature & Humidity common
    if setting_name == "temp_humidity_font":
        return f"Header Font: {new_value}"
    if setting_name == "temp_humidity_rotation":
        return "Rotation ON" if new_value else "Rotation OFF"
    if setting_name == "temp_humidity_duration":
        return f"Display Time: {new_value:.1f}s"
    if setting_name == "temp_humidity_animation":
        return f"Animation: {new_value.title()}"
    
    # Weather settings
    if setting_name == "weather_enabled":
        return "Weather ON" if new_value else "Weather OFF"
    if setting_name == "weather_service":
        if new_value == "openweathermap":
            return "Weather: OpenWeatherMap"
        elif new_value == "local_sensor":
            return "Weather: Local Sensor"
        else:
            return "Weather: Manual"
    if setting_name == "weather_api_key":
        return "API Key Updated"
    if setting_name == "weather_latitude":
        return f"Latitude: {new_value:.4f}"
    if setting_name == "weather_longitude":
        return f"Longitude: {new_value:.4f}"
    if setting_name == "weather_units":
        return "Units: Metric" if new_value == "metric" else "Units: Imperial"
    if setting_name == "weather_update_interval":
        return f"Update: {new_value}min"
    if setting_name == "smart_weather_duration":
        return f"Weather Time: {new_value:.0f}s"
    if setting_name == "weather_font":
        return f"Weather Font: {new_value}"
    if setting_name in ["weather_color_r", "weather_color_g", "weather_color_b"]:
        return "Weather Color Updated"
    
    # Display settings
    if setting_name == "global_scroll_speed":
        return "Scroll: OFF" if new_value == 0 else f"Scroll Speed: {new_value:.1f}"
    if setting_name == "space_width_adjust":
        return f"Space Width: {new_value:+d}"
    if setting_name == "notif_dim_percent":
        return f"Notif Dim: {new_value}%"
    if setting_name == "notification_font":
        return f"Notif Font: {new_value}"
    
    # Sleep Mode
    if setting_name == "sleep_mode_enabled":
        return "Sleep Mode ON" if new_value else "Sleep Mode OFF"
    if setting_name == "sleep_mode_auto_lux":
        return "Auto Sleep ON" if new_value else "Auto Sleep OFF"
    if setting_name == "sleep_mode_lux_threshold":
        return f"Sleep Lux: {new_value:.1f}"
    if setting_name == "sleep_mode_brightness":
        return f"Sleep Bri: {new_value}%"
    if setting_name == "sleep_mode_transition_speed":
        if new_value <= 2:
            label = "Smooth"
        elif new_value <= 4:
            label = "Normal"
        else:
            label = "Fast"
        return f"Transition: {label}"
    
    # Beep settings
    if setting_name == "beep_enabled":
        return "Beeps ON" if new_value else "Beeps OFF"
    if setting_name == "beep_hourly":
        return "Hourly Beep ON" if new_value else "Hourly Beep OFF"
    if setting_name == "beep_minute":
        return "Minute Beep ON" if new_value else "Minute Beep OFF"
    if setting_name == "beep_second":
        return "Second Beep ON" if new_value else "Second Beep OFF"
    
    # Event settings
    if setting_name == "show_regular_events":
        return "Regular Events ON" if new_value else "Regular Events OFF"
    if setting_name == "show_special_events":
        return "Special Events ON" if new_value else "Special Events OFF"
    if setting_name == "festivals_csv":
        return "Events Updated"
    
    return None
