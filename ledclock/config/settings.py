"""Clock settings dataclass."""

from dataclasses import dataclass, field
import time
from typing import Optional


@dataclass
class ClockSettings:
    """Shared clock settings used by both the LED renderer and the web UI.

    This is the single source of truth; the clock engine reads from this
    object, and the web/API writes to it.

    The `last_updated_at` field is a reusable flag (Unix timestamp) that
    is bumped whenever settings are updated via the SettingsStore. Render
    logic (date band, weather, etc.) can use it to detect that *some*
    setting changed and trigger a smart refresh.
    """

    # Global settings metadata
    last_updated_at: float = field(default_factory=lambda: time.time())

    # Basic settings
    use_24h: bool = True
    brightness: int = 50
    auto_brightness: bool = True  # Enable automatic brightness adjustment via BH1750 sensor
    auto_brightness_min: int = 5  # Minimum brightness when using auto-brightness (10%)
    auto_brightness_max: int = 100  # Maximum brightness when using auto-brightness (100%)
    auto_brightness_comfort_gain: float = 1.25     # Overall sensitivity (1.0 = normal, >1.0 = brighter)
    auto_brightness_lux_sensitivity: float = 0.03 # Fractional lux change needed to update brightness (hysteresis)
    auto_brightness_min_lux_step: float = 1.0     # Minimum absolute lux change for hysteresis
    auto_brightness_brightness_sensitivity: float = 1.0  # Brightness curve steepness (1.0 = normal, >1.0 = more responsive)
    # Global scroll speed used for date band, notifications, and header/info text
    global_scroll_speed: float = 0.5  # pixels per frame (0.1 = very slow, 5.0 = very fast)
    space_width_adjust: int = -3  # negative = tighter spaces

    # Date / time formats
    show_date: bool = True  # Show/hide date display
    date_format: str = "%d-%m-%Y"
    
    # Visual customization
    time_color_r: int = 255  # Red component (0-255)
    time_color_g: int = 255  # Green component (0-255)
    time_color_b: int = 255  # Blue component (0-255)
    time_ambient_mode: bool = False  # Enable ambient color mode (time-based colors)
    date_color_mode: str = "match_time"  # "match_time" | "ambient" | "rainbow" | "solid"
    date_color_animating: bool = False  # (legacy, use date_color_mode) Enable animated rainbow for date
    time_color_animating: bool = False  # Enable animated rainbow cycling through hue wheel
    date_ambient_mode: bool = False  # (legacy, use date_color_mode) Enable ambient color mode for date
    date_color_r: int = 255  # Red component (0-255) - used when ambient mode is disabled
    date_color_g: int = 255  # Green component (0-255) - used when ambient mode is disabled
    date_color_b: int = 255  # Blue component (0-255) - used when ambient mode is disabled
    
    # Notification colour mode
    notif_color_mode: str = "match_time_dimmed"  # "match_time_dimmed" | "ambient" | "rainbow" | "solid"
    notif_color_r: int = 255
    notif_color_g: int = 255
    notif_color_b: int = 255
    
    show_seconds: bool = True  # Show/hide seconds in time display

    # Font settings
    time_font: str = "morphing"  # Resolved font name (e.g. "10x20", "morphing")
    time_font_family: str = "morphing"  # Font family ("morphing", "standard", "compact", "bold", "italic")
    time_font_size: str = "large"  # Size tier: "large" or "medium"
    date_font: str = "7x13"  # Date font: 7x13
    
    # Date scroll settings
    date_scroll_direction: str = "left"  # Scroll direction: "bounce" or "left"
    
    # Morphing settings
    morph_stroke_width: int = 2  # Stroke width for morphing digits: 1=exact, 2=clearer, 3=bold
    morph_speed: float = 0.008   # Animation frame delay: 0.008=fast, 0.04=medium, 0.08=very slow (~0.6s/digit)
    morph_flash_enabled: bool = True  # Brief white flash at morph start for visual pop
    morph_flash_r: int = 255     # Flash color red component
    morph_flash_g: int = 255     # Flash color green component
    morph_flash_b: int = 255     # Flash color blue component
    
    # Temperature settings
    show_temperature: bool = True  # Show temperature display
    temperature_unit: str = "C"  # Temperature unit: "C" for Celsius, "F" for Fahrenheit
    temperature_value: Optional[float] = None  # API-driven temperature value
    temperature_color_r: int = 255
    temperature_color_g: int = 100
    temperature_color_b: int = 0
    
    # Humidity settings
    show_humidity: bool = True
    humidity_value: Optional[float] = None  # API-driven humidity value
    
    # Temperature & Humidity common settings
    # Only fonts that fit the 10px header band are allowed: 6x10, 5x8, 4x6
    temp_humidity_font: str = "6x10"  # Common font for both temperature and humidity
    temp_humidity_rotation: bool = True  # Rotate between temperature and humidity
    temp_humidity_duration: float = 5.0  # Seconds to show each (temperature/humidity)
    temp_humidity_animation: str = "fade"  # Animation type: "slide" or "fade"
    show_temp_icon: bool = False  # Show temperature icon (False = show "Temp" text label)
    show_humidity_icon: bool = False  # Show humidity icon (False = show "Hum" text label)
    notification_font: str = "6x10"  # Font for notification text

    # Weather settings (shared header band with temp/humidity)
    # Duration for each smart weather line in the header rotation (seconds)
    smart_weather_duration: float = 5.0
    weather_enabled: bool = True                 # Show/hide weather status text (enabled by default; safe to keep on since weather manager gracefully handles missing API keys with no output)
    weather_text: str = ""                       # Weather text from API (e.g., "Clouds")
    weather_description: str = ""                # Detailed weather description (e.g., "scattered clouds")
    feels_like: Optional[float] = None           # Feels like temperature
    wind_speed: Optional[float] = None           # Wind speed
    wind_gust: Optional[float] = None            # Wind gust speed
    pressure: Optional[int] = None               # Atmospheric pressure
    uvi: Optional[float] = None                  # UV index
    visibility: Optional[int] = None             # Visibility in meters
    tomorrow_temp_max: Optional[float] = None    # Tomorrow's high temperature
    tomorrow_temp_min: Optional[float] = None    # Tomorrow's low temperature
    tomorrow_weather: str = ""                   # Tomorrow's weather condition
    tomorrow_uvi: Optional[float] = None         # Tomorrow's UV index
    sunrise_time: Optional[int] = None           # Sunrise timestamp (Unix time)
    sunset_time: Optional[int] = None            # Sunset timestamp (Unix time)
    tomorrow_sunrise_time: Optional[int] = None  # Tomorrow's sunrise timestamp (Unix time)
    tomorrow_sunset_time: Optional[int] = None   # Tomorrow's sunset timestamp (Unix time)
    weather_font: str = "6x10"                 # Font for weather text (header tier)
    weather_color_r: int = 200                  # Red component for weather text color
    weather_color_g: int = 200                  # Green component for weather text color
    weather_color_b: int = 200                  # Blue component for weather text color

    # Notification dimming settings
    notif_dim_percent: int = 10                  # Notifications dimmer than time (%)

    # Festivals (Events)
    festivals: dict[str, str] = field(default_factory=dict)  # MM-DD: Event Name
    show_regular_events: bool = True         # Show regular events (holidays, festivals)
    show_special_events: bool = True         # Show special events (birthdays, anniversaries)
    
    # Weather Service Settings
    weather_service: str = ""               # Service provider: "openweathermap", "local_sensor" (empty = not configured)
    weather_api_key: str = ""                # API key for weather service
    weather_latitude: float = 19.039583      # Location latitude
    weather_longitude: float = 73.185222     # Location longitude
    weather_update_interval: int = 10        # Update interval in minutes (1-60)
    weather_units: str = "metric"            # Units: "metric" (Celsius), "imperial" (Fahrenheit)
    weather_last_update: float = 0.0         # Timestamp of last successful update
    
    # Buzzer Settings
    beep_enabled: bool = True               # Master switch for buzzer
    beep_hourly: bool = True                 # Beep every hour
    beep_minute: bool = False                # Beep every minute
    beep_second: bool = False                # Beep every second
    
    # Sleep Mode Settings
    sleep_mode_enabled: bool = False         # Enable time-based sleep mode (midnight to 5 AM)
    sleep_mode_auto_lux: bool = False        # Enable automatic sleep mode when lux = 0
    sleep_mode_lux_threshold: float = 0.5    # Lux threshold for auto sleep mode (default 0.5)
    sleep_mode_brightness: int = 5           # Dim brightness when sleep mode is active (1-100)
    sleep_mode_transition_speed: int = 3     # Steps per frame for brightness transition (1=slow, 5=fast)
    
    # Indoor Sensor Settings (SHT3X)
    show_indoor_data: bool = True            # Show indoor temperature and humidity
    indoor_temperature: Optional[float] = None  # Indoor temperature from SHT3X sensor (Celsius)
    indoor_humidity: Optional[float] = None     # Indoor humidity from SHT3X sensor (%)
    indoor_temp_offset: float = 0.0          # Temperature calibration offset (°C)
    indoor_humidity_offset: float = 0.0      # Humidity calibration offset (%)
