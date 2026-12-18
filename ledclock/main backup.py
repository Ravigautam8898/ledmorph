"""Main LED Clock application."""

import logging
import time
import random
from datetime import datetime

from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

from .config import ClockSettings, SettingsStore
from .web import run_web_server

# Debug flags - set to False to disable debug logs
DEBUG_MAIN = False      # Main clock loop debug logs
DEBUG_BUZZER = False    # Buzzer-related debug logs

# Core utilities
from .core import FontLoader, TextRenderer
from .core.layout import DATE_AREA, TIME_AREA, TIME_CLEAN_AREA, clear_rect
from .core.layout import HEADER_AREA
from .core.network import NetworkMonitor, NetworkStatus

# Feature modules
from .features.time_display import MorphingClock, format_time
from .features.date_display import format_date
from .features.display_manager import TempHumidityDisplayManager
from .features.header_rotation_manager import HeaderRotationManager
from .features.notifications import NotificationManager, NotificationType
from .features.weather_display import WeatherDisplay
from .features.weather import WeatherManager
from .features.smart_weather_display import SmartWeatherDisplay
# Sensor imports
from .features.sensors import BH1750Sensor
# Buzzer import
from .features.buzzer import Buzzer


def get_greeting(hour):
    """Get time-based greeting."""
    if 6 <= hour < 12:
        return "Good Morning"
    elif 12 <= hour < 17:
        return "Good Afternoon"
    elif 17 <= hour < 21:
        return "Good Evening"
    else:
        return "Good Night"


def parse_event(event_value):
    """Parse event value to determine type and generate personalized messages.
    
    Args:
        event_value: String value from festivals dict (e.g., "Christmas", "BIRTHDAY:Rahul", "ANNIVERSARY:Ravi and Jyoti")
    
    Returns:
        tuple: (announcement_message, greeting_message, is_special)
        - announcement_message: The "Today is..." message
        - greeting_message: The "Happy..." message (None for regular events)
        - is_special: True for birthdays/anniversaries, False for regular events
        
    Examples:
        "Christmas" -> ("Today is Christmas", None, False)
        "BIRTHDAY:Rahul" -> ("Today is Rahul's Birthday", "Happy Birthday Rahul", True)
        "ANNIVERSARY:Ravi and Jyoti" -> ("Today is Ravi and Jyoti's Anniversary", "Happy Anniversary Ravi and Jyoti", True)
    """
    # Check if it's a special event with type prefix
    if event_value.startswith('BIRTHDAY:'):
        name = event_value[9:].strip()  # Remove 'BIRTHDAY:' prefix
        return (
            f"Today is {name}'s Birthday",
            f"Happy Birthday {name}",
            True
        )
    elif event_value.startswith('ANNIVERSARY:'):
        names = event_value[12:].strip()  # Remove 'ANNIVERSARY:' prefix
        return (
            f"Today is {names}'s Anniversary",
            f"Happy Anniversary {names}",
            True
        )
    else:
        # Regular event (holiday/festival) - no greeting
        return (
            f"Today is {event_value}",
            None,
            False
        )


class LEDClock:
    """Core LED clock engine.

    Reads from a shared ClockSettings instance for all configurable
    behavior (time format, spacing, scroll speed, etc.).
    """

    def __init__(self, settings: ClockSettings) -> None:
        self.settings = settings
        self.matrix = self._create_matrix(settings)
        
        # Font objects
        self.time_font = None
        self.date_font = None
        self.temperature_font = None
        self.humidity_font = None
        self.notification_font = None
        self.warning_font = None
        
        # Font metrics
        self.time_font_metrics = None
        self.date_font_metrics = None
        self.temperature_font_metrics = None
        self.humidity_font_metrics = None
        self.notification_font_metrics = None
        self.warning_font_metrics = None
        
        # Colors
        self.time_color = None
        self.date_color = None
        
        # Current state tracking
        self._current_time_font = None
        self._current_date_font = None
        self._current_temperature_font = None
        self._current_humidity_font = None
        self._current_notification_font = None
        self._current_warning_font_name = None
        self._current_time_color = None
        self._current_date_color = None
        
        # Text renderer
        self.text_renderer = TextRenderer(self.matrix, self.settings)
        
        # Morphing clock
        self.morphing_clock = MorphingClock(
            self.matrix.width,
            self.matrix.height,
            stroke_width=self.settings.morph_stroke_width
        )
        
        # Header rotation manager (weather, temperature, humidity)
        self.header_rotation_manager = HeaderRotationManager()
        
        # Display manager for rendering temperature/humidity
        self.display_manager = TempHumidityDisplayManager(self.matrix, self.text_renderer)
        
        # Weather display (dummy for now, real API to be integrated later)
        self.weather_display = WeatherDisplay(
            self.matrix,
            self.text_renderer,
            None,
            None,
        )
        
                
        # BH1750 Light Sensor for auto-brightness
        self.bh1750_sensor = BH1750Sensor(use_dummy=False)
        
        # Brightness transition tracking
        self._brightness_transitioning = False
        self._previous_manual_brightness = self.settings.brightness

        # Display state tracking for optimization
        self._previous_time_str = ""
        self._previous_date_str = ""
        self._previous_date = ""
        self._previous_hour = -1
        self._previous_events_hash = 0

        # Calendar tracking
        self._previous_date = ""
        self._previous_hour = -1

        # Date drawing optimization
        self._last_drawn_date_str = ""
        self._last_drawn_date_offset = 0
        self._last_drawn_brightness = settings.brightness
        self._last_settings_updated_at = getattr(settings, "last_updated_at", 0.0)
        
        # Temperature and humidity will use dummy values until GY-SHT31-D arrives
        logging.info("Running with dummy temperature/humidity values (awaiting GY-SHT31-D sensor)")
        
        # Notification manager for status messages
        self.notification_manager = NotificationManager(
            self.matrix, 
            self.text_renderer, 
            self.notification_font, 
            self.notification_font_metrics
        )
        # Set settings reference so notification manager can access global_scroll_speed
        self.notification_manager.settings = self.settings

        # Track last-known sensor error states for rotation updates
        self._previous_bh1750_error = None
        
        # Header info scrolling state
        self._header_info_scroll_offset = 0
        self._header_info_scroll_start_time = time.time()
        self._header_info_scroll_speed = 30.0  # pixels per second
        
        # Smart weather display (will be initialized after fonts are loaded)
        self.smart_weather_display = None

        # Track last header display type and last smart weather index to avoid
        # redundant clears/draws that can cause flicker.
        self._last_header_display_type = None
        self._last_smart_weather_index = None
        
        # Network monitor for connectivity detection
        self.network_monitor = NetworkMonitor(check_interval=15.0)  # Check every 15 seconds
        self.network_monitor.set_status_callback(self._on_network_status_change)
        self._current_network_status = NetworkStatus.UNKNOWN
        self._network_initial_check_done = False  # Track if initial check is done
        
        # Buzzer for time beeps
        self.buzzer = None
        self._previous_second = -1
        self._previous_minute = -1
        self._previous_beep_hour = -1
        
        if DEBUG_MAIN:
            logging.info(f"[MAIN] Buzzer settings: beep_enabled={settings.beep_enabled}, beep_hourly={settings.beep_hourly}, beep_minute={settings.beep_minute}, beep_second={settings.beep_second}")
        
        if settings.beep_enabled:
            try:
                if DEBUG_MAIN:
                    logging.info("[MAIN] Attempting to initialize buzzer on GPIO 16...")
                self.buzzer = Buzzer(pin=16, use_dummy=False)
                # Set buzzer debug flag from main debug flag
                if hasattr(self.buzzer, 'DEBUG'):
                    self.buzzer.DEBUG = DEBUG_BUZZER
                if DEBUG_MAIN:
                    logging.info(f"[MAIN] Buzzer initialized successfully: {self.buzzer}")
            except Exception as e:
                logging.error(f"[MAIN] Failed to initialize buzzer: {e}", exc_info=True)
                self.buzzer = None
        else:
            if DEBUG_MAIN:
                logging.info("[MAIN] Buzzer disabled in settings, not initializing")

        # Load initial fonts and colors
        self._load_fonts_and_colors()
        
        # Initialize smart weather display after fonts are loaded
        if self.temperature_font and self.temperature_font_metrics:
            self.smart_weather_display = SmartWeatherDisplay(
                self.matrix,
                self.text_renderer,
                self.temperature_font,
                self.temperature_font_metrics
            )
            # Wire it to the header rotation manager
            self.header_rotation_manager.smart_weather_display = self.smart_weather_display
            logging.info("Smart weather display initialized")
        
        # Network monitoring will be started after welcome message in run()
        logging.info("Network monitor initialized (will start after welcome message)")

    @staticmethod
    def _create_matrix(settings: ClockSettings) -> RGBMatrix:
        """Create and configure the RGB matrix."""
        options = RGBMatrixOptions()
        options.rows = 64
        options.cols = 128
        options.chain_length = 1
        options.parallel = 1
        options.hardware_mapping = "regular"
        options.gpio_slowdown = 2
        options.brightness = settings.brightness
        options.disable_hardware_pulsing = True
        return RGBMatrix(options=options)

    def _load_fonts_and_colors(self):
        """Load fonts and colors based on current settings. Only reload if changed."""
        # Load time font (skip if morphing)
        if self.settings.time_font != "morphing":
            if self._current_time_font != self.settings.time_font:
                self.matrix.Clear()
                self.time_font = FontLoader.load_font(self.settings.time_font)
                self.time_font_metrics = FontLoader.get_font_metrics(self.settings.time_font)
                self._current_time_font = self.settings.time_font
        else:
            # Using morphing font for time
            if self._current_time_font != "morphing":
                # Switching from normal font to morphing: clear full matrix once
                self.matrix.Clear()
            self._current_time_font = "morphing"

            # If stroke width changed, clear the extended time-clean band to
            # avoid leftover pixels (including 1px buffer), then rebuild the
            # morphing digits with the new stroke.
            if hasattr(self, 'morphing_clock') and self.morphing_clock.stroke_width != self.settings.morph_stroke_width:
                clear_rect(self.matrix, TIME_CLEAN_AREA)
                self.morphing_clock.set_stroke_width(self.settings.morph_stroke_width)
        
        # Load date font
        if self._current_date_font != self.settings.date_font:
            self.matrix.Clear()
            self.date_font = FontLoader.load_font(self.settings.date_font)
            self.date_font_metrics = FontLoader.get_font_metrics(self.settings.date_font)
            self._current_date_font = self.settings.date_font
        
        # Load temperature/humidity font (common font for both)
        if self._current_temperature_font != self.settings.temp_humidity_font:
            self.display_manager.clear_temperature_area()
            self.display_manager.clear_humidity_area()
            self.temperature_font = FontLoader.load_font(self.settings.temp_humidity_font)
            self.temperature_font_metrics = FontLoader.get_font_metrics(self.settings.temp_humidity_font)
            self.humidity_font = self.temperature_font  # Use same font
            self.humidity_font_metrics = self.temperature_font_metrics  # Use same metrics
            self._current_temperature_font = self.settings.temp_humidity_font
            self._current_humidity_font = self.settings.temp_humidity_font
            
            # Update smart weather display with new font
            if self.smart_weather_display:
                self.smart_weather_display.font = self.temperature_font
                self.smart_weather_display.font_metrics = self.temperature_font_metrics
                self.smart_weather_display.reset_cycle()  # Reset to refresh display
        
        # Load colors
        time_color_tuple = (self.settings.time_color_r, self.settings.time_color_g, self.settings.time_color_b)
        date_color_tuple = (self.settings.date_color_r, self.settings.date_color_g, self.settings.date_color_b)
        
        if self._current_time_color != time_color_tuple:
            self.time_color = graphics.Color(*time_color_tuple)
            self._current_time_color = time_color_tuple
        
        if self._current_date_color != date_color_tuple:
            self.date_color = graphics.Color(*date_color_tuple)
            self._current_date_color = date_color_tuple

        # Ensure weather display uses the configured weather font/metrics.
        # For now we reuse the temperature/humidity font tier but honor a
        # separate weather_font setting if desired in the future.
        if self.weather_display is not None:
            # Prefer the shared temp/humidity font as it is already loaded
            if self.temperature_font and self.temperature_font_metrics:
                self.weather_display.set_font(self.temperature_font, self.temperature_font_metrics)
            # Apply weather color from settings
            self.weather_display.set_color(
                getattr(self.settings, "weather_color_r", 200),
                getattr(self.settings, "weather_color_g", 200),
                getattr(self.settings, "weather_color_b", 200),
            )

        # Load notification font
        if self._current_notification_font != self.settings.notification_font:
            self.notification_font = FontLoader.load_font(self.settings.notification_font)
            self.notification_font_metrics = FontLoader.get_font_metrics(self.settings.notification_font)
            self._current_notification_font = self.settings.notification_font
            if hasattr(self, 'notification_manager'):
                self.notification_manager.status_font = self.notification_font
                self.notification_manager.status_font_metrics = self.notification_font_metrics

    def _draw_time_and_date(self, date_offset_x: int = 0) -> None:
        """Draw the current time, temperature, and date."""
        now = datetime.now()
        time_str = format_time(now, self.settings.show_seconds, self.settings.use_24h)
        date_str = format_date(now, self.settings.date_format)

        # Draw time (morphing or regular font)
        if self.settings.time_font == "morphing":
            self.morphing_clock.set_time(time_str, self.matrix, self.time_color)
            self.morphing_clock.update()
            self.morphing_clock.draw(self.matrix, self.time_color)
        else:
            # Selective clearing for efficiency: clear the extended time band
            # (including 1px buffer below) before drawing
            clear_rect(self.matrix, TIME_CLEAN_AREA)

            # Vertically center the time inside TIME_AREA instead of the full matrix
            # so 9x18 (and similar) can use the full 17px height.
            time_text_width = self.text_renderer.measure_text_width(time_str, self.time_font)
            # Horizontal centering within TIME_AREA
            time_x = TIME_AREA.x0 + (TIME_AREA.width - time_text_width) // 2
            time_x = max(TIME_AREA.x0, min(time_x, TIME_AREA.x1 - time_text_width + 1))

            # Baseline centered inside TIME_AREA using the actual font height
            baseline = TIME_AREA.y0 + (TIME_AREA.height + self.time_font_metrics.char_height) // 2
            time_y = baseline

            graphics.DrawText(self.matrix, self.time_font, time_x, time_y, self.time_color, time_str)

        # Intelligent header rotation (weather, temperature, humidity)
        settings_updated_at = getattr(self.settings, "last_updated_at", 0.0)
        display_type, transition_progress = self.header_rotation_manager.update(self.settings)
        
        # Determine if header content actually changed (type or smart-weather index)
        header_changed = False
        current_smart_index = None
        if display_type == 'smart_weather' and self.smart_weather_display and self.smart_weather_display._cached_display_items:
            current_smart_index = self.smart_weather_display._current_cycle % len(self.smart_weather_display._cached_display_items)

        if display_type != self._last_header_display_type:
            header_changed = True
        elif display_type == 'smart_weather' and current_smart_index != self._last_smart_weather_index:
            header_changed = True

        if display_type:
            if transition_progress >= 0:
                # Transitioning - use fade effect. We still clear the header band once
                # per frame during transition to avoid ghosts, since content is
                # expected to change visually.
                clear_rect(self.matrix, HEADER_AREA)

                # Show current display based on display_type
                if display_type == 'weather':
                    status_text = getattr(self.settings, "weather_text", "Sunny")
                    self.weather_display.draw(status_text, settings_updated_at=settings_updated_at)
                elif display_type == 'temperature':
                    self.display_manager.draw_temperature(
                        self.settings,
                        self.temperature_font,
                        self.temperature_font_metrics
                    )
                elif display_type == 'humidity':
                    self.display_manager.draw_humidity(
                        self.settings,
                        self.humidity_font,
                        self.humidity_font_metrics
                    )
                elif display_type == 'smart_weather':
                    # Smart weather display with intelligent filtering
                    if self.smart_weather_display:
                        weather_color_tuple = (
                            getattr(self.settings, "weather_color_r", 200),
                            getattr(self.settings, "weather_color_g", 200),
                            getattr(self.settings, "weather_color_b", 200)
                        )
                        self.smart_weather_display.draw(self.settings, HEADER_AREA, weather_color_tuple)
            else:
                # Stable display
                if display_type == 'smart_weather':
                    # The smart_weather_display has its own internal cache, so we
                    # call it on every frame and let it decide whether to redraw.
                    if self.smart_weather_display:
                        weather_color_tuple = (
                            getattr(self.settings, "weather_color_r", 200),
                            getattr(self.settings, "weather_color_g", 200),
                            getattr(self.settings, "weather_color_b", 200)
                        )
                        self.smart_weather_display.draw(self.settings, HEADER_AREA, weather_color_tuple)
                elif header_changed:
                    # For other display types, we only redraw when the type changes.
                    clear_rect(self.matrix, HEADER_AREA)
                    
                    if display_type == 'weather':
                        status_text = getattr(self.settings, "weather_text", "Sunny")
                        self.weather_display.draw(status_text, settings_updated_at=settings_updated_at)
                    elif display_type == 'temperature':
                        self.display_manager.draw_temperature(
                            self.settings,
                            self.temperature_font,
                            self.temperature_font_metrics
                        )
                    elif display_type == 'humidity':
                        self.display_manager.draw_humidity(
                            self.settings,
                            self.humidity_font,
                            self.humidity_font_metrics
                        )
        else:
            # Nothing enabled - clear the header area once when we switch to None
            if self._last_header_display_type is not None:
                clear_rect(self.matrix, HEADER_AREA)

        # Update header tracking state
        self._last_header_display_type = display_type
        self._last_smart_weather_index = current_smart_index

        # Only redraw the date band when the text, scroll offset, effective brightness,
        # or settings update flag changes.
        current_brightness = getattr(self.matrix, "brightness", self._last_drawn_brightness)
        current_settings_updated_at = getattr(self.settings, "last_updated_at", 0.0)
        if (date_str != self._last_drawn_date_str or
                int(date_offset_x) != int(self._last_drawn_date_offset) or
                current_brightness != self._last_drawn_brightness or
                current_settings_updated_at != self._last_settings_updated_at):
            # Clear only the DATE_AREA band before drawing the date
            clear_rect(self.matrix, DATE_AREA)

            # Draw date inside DATE_AREA with band-relative scroll or centered if no scroll
            date_text_width = self.text_renderer.measure_text_width(date_str, self.date_font)

            # Use full DATE_AREA width (no inner margins)
            display_width = DATE_AREA.width

            # Determine if text needs scrolling or should be centered
            overflow = max(0, date_text_width - display_width)

            if overflow > 0:
                # Text overflows - use scrolling offset
                # date_offset_x is in band-relative coordinates (0 .. -overflow)
                date_x = DATE_AREA.x0 + int(date_offset_x)
            else:
                # Text fits - center it horizontally within the full area
                date_x = DATE_AREA.x0 + (DATE_AREA.width - date_text_width) // 2

            # Baseline centered vertically inside DATE_AREA using the actual font height
            date_baseline = DATE_AREA.y0 + (DATE_AREA.height + self.date_font_metrics.char_height) // 2
            date_y = date_baseline

            # Draw the date text
            self.text_renderer.draw_text_compact(date_str, date_x, date_y, self.date_color, self.date_font)

            # Remember what we drew to avoid unnecessary refreshes
            self._last_drawn_date_str = date_str
            self._last_drawn_date_offset = date_offset_x
            self._last_drawn_brightness = current_brightness
            self._last_settings_updated_at = current_settings_updated_at

        # Draw notifications/status at bottom
        self.notification_manager.draw(settings_updated_at=settings_updated_at)

    def run(self, refresh_seconds: float = 0.1) -> None:
        """Main render loop."""
        try:
            # Show startup animation
            self._startup_animation()
            
            # Show welcome message after startup animation
            self.notification_manager.show_welcome_message()
            
            # Start network monitoring after welcome message (with a small delay)
            # This ensures welcome message shows first
            if hasattr(self, 'network_monitor') and not self._network_initial_check_done:
                import threading
                def delayed_network_start():
                    time.sleep(3.0)  # Wait 3 seconds for welcome message to show
                    self.network_monitor.start()
                    logging.info("Network monitoring started")
                
                network_thread = threading.Thread(target=delayed_network_start, daemon=True)
                network_thread.start()
                self._network_initial_check_done = True
            
            print("Press CTRL-C to stop.")
            date_offset = 0
            direction = -1
            
            # Date scrolling timing (time-based instead of frame-based)
            date_scroll_start_time = time.time()
            date_scroll_base_speed = 30.0  # pixels per second (same as notifications)

            while True:
                now = datetime.now()
                date_str = format_date(now, self.settings.date_format)
                date_width = self.text_renderer.measure_text_width(date_str, self.date_font)
                # Use full DATE_AREA width for scrolling calculations (no margins)
                display_width = DATE_AREA.width

                overflow = max(0, date_width - display_width)

                if overflow > 0 and self.settings.global_scroll_speed > 0:
                    # Calculate scroll speed from global_scroll_speed (pixels per second)
                    scroll_speed = date_scroll_base_speed * self.settings.global_scroll_speed
                    
                    if self.settings.date_scroll_direction == "left":
                        # Continuous scrolling from right to left (time-based)
                        elapsed = time.time() - date_scroll_start_time
                        # Total scroll distance: just the overflow (no extra blank space)
                        total_distance = overflow
                        # Calculate current position in the scroll cycle
                        scroll_position = (elapsed * scroll_speed) % (total_distance + display_width)
                        
                        if scroll_position < display_width:
                            # Text is entering from the right
                            date_offset = display_width - scroll_position
                        else:
                            # Text is scrolling left
                            date_offset = -(scroll_position - display_width)
                    else:
                        # Bounce effect (frame-based for smooth direction changes)
                        step = scroll_speed * refresh_seconds
                        date_offset += direction * step
                        if date_offset <= -overflow or date_offset >= 0:
                            direction *= -1
                            date_offset = max(-overflow, min(0, date_offset))
                else:
                    date_offset = 0

                # Auto-adjust brightness if enabled
                if self.settings.auto_brightness:
                    auto_brightness = self.bh1750_sensor.get_auto_brightness(
                        min_brightness=self.settings.auto_brightness_min,
                        max_brightness=self.settings.auto_brightness_max,
                        comfort_gain=getattr(self.settings, "auto_brightness_comfort_gain", 1.0),
                        lux_sensitivity=getattr(self.settings, "auto_brightness_lux_sensitivity", 0.03),
                        min_lux_step=getattr(self.settings, "auto_brightness_min_lux_step", 1.0),
                    )
                    # Apply min/max constraints from settings
                    target_brightness = max(
                        self.settings.auto_brightness_min,
                        min(self.settings.auto_brightness_max, auto_brightness)
                    )
                    
                    # Smooth brightness transition
                    current_brightness = self.matrix.brightness
                    if current_brightness != target_brightness:
                        # Calculate step size for smooth transition
                        diff = target_brightness - current_brightness
                        step = 1 if diff > 0 else -1
                        
                        # Gradually adjust brightness
                        if abs(diff) > 1:
                            # Move one step closer to target
                            new_brightness = current_brightness + step
                            self.matrix.brightness = new_brightness
                            
                            # Show notification only when starting transition and not suppressed
                            if not hasattr(self, '_brightness_transitioning') or not self._brightness_transitioning:
                                # Check if auto brightness notifications are suppressed (e.g., during settings change)
                                if not self.notification_manager.is_auto_brightness_suppressed():
                                    light_level = self.bh1750_sensor.get_light_level()
                                    message = self.notification_manager.get_brightness_change_message(
                                    current_brightness,
                                    target_brightness,
                                    light_level,
                                    is_auto=True
                                    )
                                    self.notification_manager.show_notification(
                                        message,
                                        NotificationType.BRIGHTNESS,
                                        duration=3.0
                                    )
                                self._brightness_transitioning = True
                                # Clear persistent status while notification is showing
                                self.notification_manager.clear_persistent_status()
                        else:
                            # Reached target
                            self.matrix.brightness = target_brightness
                            self._brightness_transitioning = False
                            # Set persistent status after transition completes
                            if not self.notification_manager.is_notification_active():
                                self.notification_manager.clear_persistent_status()
                    else:
                        # No change needed
                        self._brightness_transitioning = False
                        
                        # Update persistent status only when not showing notification
                        if not self.notification_manager.is_notification_active():
                            self.notification_manager.clear_persistent_status()
                else:
                    self.matrix.brightness = self.settings.brightness
                    # Clear persistent status when auto-brightness is off
                    self.notification_manager.clear_persistent_status()
                
                self._load_fonts_and_colors()
                
                # Handle dynamic buzzer initialization/cleanup based on settings
                self._update_buzzer_state()

                # Recompute notification dimming color each loop so changes to
                # notif_dim_percent take effect immediately.
                if self.time_color is not None:
                    dim_percent = getattr(self.settings, "notif_dim_percent", 10)
                    dim_percent = max(0, min(50, dim_percent))
                    scale = (100 - dim_percent) / 100.0
                    dim_r = int(self.time_color.red * scale)
                    dim_g = int(self.time_color.green * scale)
                    dim_b = int(self.time_color.blue * scale)
                    self.notification_manager.persistent_status_color = (dim_r, dim_g, dim_b)

                # Check for manual brightness changes
                if not self.settings.auto_brightness and self._previous_manual_brightness != self.settings.brightness:
                    message = self.notification_manager.get_brightness_change_message(
                        self._previous_manual_brightness,
                        self.settings.brightness,
                        0,  # light_level not used
                        is_auto=False
                    )
                    self.notification_manager.show_notification(message, NotificationType.BRIGHTNESS, duration=3.0)
                    self._previous_manual_brightness = self.settings.brightness

                # Update rotating messages for calendar/greetings and errors
                current_date = now.strftime("%m-%d")
                full_date = now.strftime("%Y-%m-%d")
                current_hour = now.hour
                events_hash = hash(tuple(sorted(self.settings.festivals.items())))
                if (current_date != self._previous_date or
                    (current_hour // 6) != (self._previous_hour // 6) or
                    events_hash != self._previous_events_hash):
                    greeting = get_greeting(current_hour)
                    event_messages = []
                    
                    # Get event display toggles
                    show_regular = getattr(self.settings, 'show_regular_events', True)
                    show_special = getattr(self.settings, 'show_special_events', True)
                    
                    # Check for both MM-DD (annual) and YYYY-MM-DD (year-specific) events
                    # Parse each event to generate personalized announcement and greeting
                    # Multiple events per date are separated by semicolons
                    if current_date in self.settings.festivals:
                        events_str = self.settings.festivals[current_date]
                        # Split by semicolon to handle multiple events on same date
                        for event_value in events_str.split(';'):
                            event_value = event_value.strip()
                            if event_value:
                                # Parse event to get announcement, greeting, and type
                                announcement, greeting_msg, is_special = parse_event(event_value)
                                
                                # Only process if the event type is enabled
                                if (is_special and show_special) or (not is_special and show_regular):
                                    event_messages.append((announcement, greeting_msg, is_special))
                    
                    if full_date in self.settings.festivals:
                        events_str = self.settings.festivals[full_date]
                        # Split by semicolon to handle multiple events on same date
                        for event_value in events_str.split(';'):
                            event_value = event_value.strip()
                            if event_value:
                                # Parse event to get announcement, greeting, and type
                                announcement, greeting_msg, is_special = parse_event(event_value)
                                
                                # Only process if the event type is enabled
                                if (is_special and show_special) or (not is_special and show_regular):
                                    event_messages.append((announcement, greeting_msg, is_special))

                    # Build intelligent rotating message schedule with random delays
                    messages = []
                    durations = []
                    
                    # Start with greeting after random delay (5-10 seconds)
                    initial_delay = random.uniform(5.0, 10.0)
                    messages.append(greeting)
                    durations.append(3.0)

                    # Debug: log the events and planned schedule for inspection
                    try:
                        logging.debug("Event messages for %s: %s", current_date, event_messages)
                    except Exception:
                        pass
                    
                    # Add random delay before events (5-10 seconds)
                    if event_messages:
                        messages.append("")  # Empty message = pause/delay
                        durations.append(random.uniform(5.0, 10.0))
                        
                        # Add each event with announcement followed by greeting (only for special events)
                        for idx, (announcement, event_greeting, is_special) in enumerate(event_messages):
                            # For long event text we want the same precise scroll
                            # behavior as notifications: compute how long a full
                            # one-way scroll will take based on pixel width and
                            # global scroll speed, then use that as the display
                            # duration so the full text is guaranteed to finish.
                            base_speed = getattr(self.notification_manager, "scroll_speed", 30.0)
                            area_width = getattr(self.text_renderer, "matrix", self.matrix).width

                            def _scroll_duration(text: str, min_duration: float = 5.0,
                                                 base_speed=base_speed, area_width=area_width) -> float:
                                try:
                                    text_width = self.text_renderer.measure_text_width(text, self.notification_font)
                                except Exception:
                                    # Fallback if metrics are not ready
                                    return min_duration

                                if base_speed <= 0 or text_width <= area_width:
                                    return min_duration

                                total_distance = text_width + area_width
                                scroll_time = total_distance / base_speed
                                # Ensure at least the minimum visible time
                                return max(min_duration, scroll_time)

                            # Show announcement (e.g., "Today is Rahul's Birthday" or "Today is Christmas")
                            messages.append(announcement)
                            durations.append(_scroll_duration(announcement, min_duration=5.0))
                            
                            # Show greeting only for special events (birthdays/anniversaries)
                            if is_special and event_greeting:
                                messages.append(event_greeting)
                                durations.append(_scroll_duration(event_greeting, min_duration=5.0))
                            
                            # Add delay between multiple events
                            if len(event_messages) > 1 and idx < len(event_messages) - 1:
                                messages.append("")  # Pause between events
                                durations.append(random.uniform(3.0, 5.0))
                    
                    # Add sensor error messages with delay
                    bh1750_error = getattr(self.bh1750_sensor, "error_message", None)
                    if bh1750_error:
                        messages.append("")  # Pause before error
                        durations.append(random.uniform(5.0, 10.0))
                        messages.append("Lux sensor error")
                        durations.append(5.0)

                    # End with greeting after random delay
                    messages.append("")  # Pause before final greeting
                    durations.append(random.uniform(5.0, 10.0))
                    messages.append(greeting)
                    durations.append(3.0)

                    # Use a persistent status color slightly dimmer than the main time color.
                    # Dim amount is configurable via notif_dim_percent (0-50%).
                    if self.time_color is not None:
                        dim_percent = getattr(self.settings, "notif_dim_percent", 10)
                        # Clamp between 0 and 50% for safety
                        dim_percent = max(0, min(50, dim_percent))
                        scale = (100 - dim_percent) / 100.0
                        dim_r = int(self.time_color.red * scale)
                        dim_g = int(self.time_color.green * scale)
                        dim_b = int(self.time_color.blue * scale)
                        self.notification_manager.persistent_status_color = (dim_r, dim_g, dim_b)

                    self.notification_manager.set_rotating_messages(messages, durations, initial_delay=initial_delay)
                    self._previous_date = current_date
                    self._previous_hour = current_hour
                    self._previous_events_hash = events_hash

                # Temperature and humidity use dummy values from settings
                # TODO: Integrate GY-SHT31-D sensor when it arrives
                # temperature, humidity = self.sht31_sensor.get_temperature_humidity()
                # self.settings.temperature_value = temperature
                # self.settings.humidity_value = humidity

                # Handle buzzer beeps based on time changes
                if self.buzzer and self.settings.beep_enabled:
                    # Check for second change
                    if self.settings.beep_second and now.second != self._previous_second:
                        if DEBUG_MAIN:
                            logging.debug(f"[MAIN] Second changed: {self._previous_second} -> {now.second}, triggering second beep")
                        self.buzzer.play_second_beep()
                    
                    # Check for minute change
                    if self.settings.beep_minute and now.minute != self._previous_minute:
                        if DEBUG_MAIN:
                            logging.debug(f"[MAIN] Minute changed: {self._previous_minute} -> {now.minute}, triggering minute beep")
                        self.buzzer.play_minute_beep()
                    
                    # Check for hour change
                    if self.settings.beep_hourly and now.hour != self._previous_beep_hour:
                        if DEBUG_MAIN:
                            logging.debug(f"[MAIN] Hour changed: {self._previous_beep_hour} -> {now.hour}, triggering hour beep")
                        self.buzzer.play_hour_beep()
                    
                    # Update tracking variables
                    self._previous_second = now.second
                    self._previous_minute = now.minute
                    self._previous_beep_hour = now.hour
                elif self.settings.beep_enabled and not self.buzzer:
                    # Beep is enabled but buzzer object doesn't exist
                    if now.second == 0 and now.second != self._previous_second:
                        if DEBUG_MAIN:
                            logging.warning("[MAIN] Beep enabled but buzzer object is None - initialization may have failed")
                        self._previous_second = now.second

                self._draw_time_and_date(date_offset_x=date_offset)
                time.sleep(refresh_seconds)
        except KeyboardInterrupt:
            self.cleanup()

    def _startup_animation(self):
        """Show startup animation based on the selected font."""
        if self.settings.time_font == "morphing":
            self._startup_morphing()
        else:
            self._startup_text_font()
    
    def _startup_morphing(self):
        """Show startup animation for morphing font."""
        message = "Starting up"
        dots = ["", ".", "..", "..."]
        
        font = self.date_font
        color = self.time_color

        start_time = time.time()
        dot_index = 0
        startup_sound_played = False

        while time.time() - start_time < 3.0:
            self.matrix.Clear()
            text = message + dots[dot_index % len(dots)]
            x, y = self.text_renderer.compute_centered_position(
                text, font, self.date_font_metrics, vertical_offset=0
            )
            graphics.DrawText(self.matrix, font, x, y, color, text)
            
            # Play startup sound after first dot appears (around 0.4s)
            if not startup_sound_played and time.time() - start_time > 0.4:
                if self.buzzer:
                    self.buzzer.play_startup_sound()
                startup_sound_played = True
            
            dot_index += 1
            time.sleep(0.4)
        
        self.matrix.Clear()
        self.morphing_clock.opening_animation(self.matrix, self.time_color)
        
        now = datetime.now()
        time_str = format_time(now, self.settings.show_seconds, self.settings.use_24h)
        self.morphing_clock.set_time(time_str, self.matrix, self.time_color)
    
    def _startup_text_font(self):
        """Show startup animation for normal fonts."""
        message = "Starting up"
        dots = ["", ".", "..", "..."]
        
        font = self.time_font
        color = self.time_color

        start_time = time.time()
        dot_index = 0
        startup_sound_played = False

        while time.time() - start_time < 3.0:
            self.matrix.Clear()
            text = message + dots[dot_index % len(dots)]
            x, y = self.text_renderer.compute_centered_position(
                text, font, self.time_font_metrics, vertical_offset=0
            )
            graphics.DrawText(self.matrix, font, x, y, color, text)
            
            # Play startup sound after first dot appears (around 0.4s)
            if not startup_sound_played and time.time() - start_time > 0.4:
                if self.buzzer:
                    self.buzzer.play_startup_sound()
                startup_sound_played = True
            
            dot_index += 1
            time.sleep(0.4)
        
        # Fade in time
        now = datetime.now()
        time_str = format_time(now, self.settings.show_seconds, self.settings.use_24h)
        time_x, time_y = self.text_renderer.compute_centered_position(
            time_str, font, self.time_font_metrics, vertical_offset=-6
        )

        original_brightness = self.settings.brightness
        for b in range(1, original_brightness + 1):
            self.matrix.brightness = b
            self.matrix.Clear()
            graphics.DrawText(self.matrix, font, time_x, time_y, color, time_str)
            time.sleep(0.02)

        self.matrix.brightness = original_brightness

        
    def _update_buzzer_state(self) -> None:
        """Update buzzer state based on current settings.
        
        Initializes buzzer if beep_enabled is True and buzzer doesn't exist.
        Cleans up buzzer if beep_enabled is False and buzzer exists.
        """
        if self.settings.beep_enabled and not self.buzzer:
            # Beep enabled but buzzer not initialized - initialize it
            try:
                if DEBUG_MAIN:
                    logging.info("[MAIN] Beep enabled in settings, initializing buzzer...")
                self.buzzer = Buzzer(pin=16, use_dummy=False)
                # Set buzzer debug flag from main debug flag
                if hasattr(self.buzzer, 'DEBUG'):
                    self.buzzer.DEBUG = DEBUG_BUZZER
                if DEBUG_MAIN:
                    logging.info(f"[MAIN] Buzzer initialized successfully: {self.buzzer}")
                # Reset tracking variables
                self._previous_second = -1
                self._previous_minute = -1
                self._previous_beep_hour = -1
            except Exception as e:
                logging.error(f"[MAIN] Failed to initialize buzzer: {e}", exc_info=True)
                self.buzzer = None
        elif not self.settings.beep_enabled and self.buzzer:
            # Beep disabled but buzzer exists - clean it up
            if DEBUG_MAIN:
                logging.info("[MAIN] Beep disabled in settings, cleaning up buzzer...")
            try:
                self.buzzer.cleanup()
            except Exception as e:
                logging.error(f"[MAIN] Error cleaning up buzzer: {e}")
            self.buzzer = None
            if DEBUG_MAIN:
                logging.info("[MAIN] Buzzer cleaned up and disabled")
    
    def _on_network_status_change(self, old_status: NetworkStatus, new_status: NetworkStatus) -> None:
        """Callback when network status changes.
        
        Args:
            old_status: Previous network status
            new_status: New network status
        """
        if DEBUG_MAIN:
            logging.info(f"[MAIN] Network status changed: {old_status.value} -> {new_status.value}")
        
        # Update current status
        self._current_network_status = new_status
        
        # Import network utilities
        from .core.network import get_wifi_ssid, get_ip_address
        
        # Queue appropriate notification based on new status
        if new_status == NetworkStatus.NO_WIFI:
            self.notification_manager.queue_notification(
                "No WiFi",
                NotificationType.WARNING,
                duration=5.0
            )
        elif new_status == NetworkStatus.WIFI_NO_INTERNET:
            # Get SSID to show which network we're connected to
            ssid = get_wifi_ssid()
            if ssid:
                self.notification_manager.queue_notification(
                    f"WiFi: {ssid}",
                    NotificationType.INFO,
                    duration=4.0
                )
            
            self.notification_manager.queue_notification(
                "No Internet",
                NotificationType.WARNING,
                duration=5.0
            )
        elif new_status == NetworkStatus.CONNECTED:
            # Only show reconnection message if we were previously disconnected
            # Skip showing initial connection info (when old_status is UNKNOWN) to avoid
            # interfering with welcome message
            if old_status in (NetworkStatus.NO_WIFI, NetworkStatus.WIFI_NO_INTERNET):
                # Get WiFi SSID
                ssid = get_wifi_ssid()
                if ssid:
                    self.notification_manager.queue_notification(
                        f"WiFi: {ssid}",
                        NotificationType.INFO,
                        duration=4.0
                    )
                
                # Get IP address and show with port
                ip_address = get_ip_address()
                if ip_address:
                    # Assume web server is running on port 5000 (default Flask port)
                    self.notification_manager.queue_notification(
                        f"http://{ip_address}:5000",
                        NotificationType.INFO,
                        duration=5.0
                    )
                
                # Show connected message
                self.notification_manager.queue_notification(
                    "Connected",
                    NotificationType.INFO,
                    duration=3.0
                )
    
    def cleanup(self) -> None:
        """Clear the matrix and perform any future cleanup actions."""
        self.matrix.Clear()
        # Stop network monitoring
        if hasattr(self, 'network_monitor'):
            self.network_monitor.stop()
        # Cleanup BH1750 sensor
        if hasattr(self, 'bh1750_sensor'):
            self.bh1750_sensor.cleanup()
        # Cleanup buzzer
        if hasattr(self, 'buzzer') and self.buzzer:
            self.buzzer.cleanup()


def main() -> None:
    """Main entry point for the LED clock application."""
    # Configure logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Print welcome message
    print("=" * 50)
    print("MORPH PIXEL CLOCK")
    print("=" * 50)
    print("Starting up the clock...")
    
    # Shared settings store used by both the clock and the web interface
    store = SettingsStore()

    # Start the clock engine in the main thread
    clock = LEDClock(store.settings)
    
    # Connect notification manager to settings store for setting change notifications
    store.set_notification_manager(clock.notification_manager)
    
    # Initialize weather manager
    weather_manager = WeatherManager(store.settings, clock.notification_manager)
    weather_manager.start()
    logging.info("Weather manager initialized and started")
    
    # Wire weather manager to notification manager so settings store can refresh it
    clock.notification_manager.weather_manager = weather_manager
    
    # Start the web server in a background thread with weather manager
    run_web_server(store, weather_manager=weather_manager)

    try:
        clock.run(refresh_seconds=0.1)
    finally:
        # Cleanup weather manager
        weather_manager.stop()
        logging.info("Weather manager stopped")


if __name__ == "__main__":
    main()
