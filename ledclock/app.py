"""Main LED Clock application."""

import logging
import time
from datetime import datetime

from .config import ClockSettings
from .core.font_loader import FontLoader, FontSet
from .core.text_renderer import TextRenderer
from .features.time_display import MorphingClock, format_time
from .features.date_display import format_date
from .features.display_manager import TempHumidityDisplayManager
from .features.header_rotation_manager import HeaderRotationManager
from .features.notifications import NotificationManager
from .features.weather_display import WeatherDisplay
from .features.smart_weather_display import SmartWeatherDisplay

from .components.display import Display, create_matrix
from .components.animations import Animations
from .components.events import Events
from .components.brightness import BrightnessManager
from .components.sound import SoundManager
from .components.network import NetworkManager
from .features.sensors.sht3x_sensor import SHT3XSensor
from .features.notifications import NotificationType
from .core.layout import HEADER_AREA, DATE_AREA, NOTIF_AREA, TIME_CLEAN_AREA, Area, fill_rect, clear_rect
from .core.network import NetworkStatus
from .core.ambient_colors import get_ambient_time_color_now, get_ambient_date_color_from_time, get_animating_time_colors, hsv_to_rgb
from rgbmatrix import graphics


class LEDClock:
    """Core LED clock engine."""

    def __init__(self, settings: ClockSettings, rtc_manager=None) -> None:
        self.settings = settings
        self.rtc_manager = rtc_manager
        self.matrix = create_matrix(settings)
        self.text_renderer = TextRenderer(self.matrix, self.settings)

        # Consolidated font storage — replaces 10+ individual font/metrics vars
        self.fonts = FontSet()
        # Tracks the last-loaded font name per slot to avoid redundant reloads
        self._font_tracker = {
            "time": "", "date": "", "temperature": "", "humidity": "", "notification": "",
        }

        self.time_color = None
        self.date_color = None
        self._current_time_color = None
        self._current_date_color = None

        flash_color = graphics.Color(
            self.settings.morph_flash_r,
            self.settings.morph_flash_g,
            self.settings.morph_flash_b
        )
        self.morphing_clock = MorphingClock(
            self.matrix.width,
            self.matrix.height,
            stroke_width=self.settings.morph_stroke_width,
            anim_speed=self.settings.morph_speed,
            flash_enabled=self.settings.morph_flash_enabled,
        )
        self.morphing_clock.flash_color = flash_color

        self.header_rotation_manager = HeaderRotationManager()
        self.display_manager = TempHumidityDisplayManager(self.matrix, self.text_renderer)
        self.weather_display = WeatherDisplay(self.matrix, self.text_renderer, None, None)
        self.smart_weather_display = None
        self._last_header_display_type = None
        self._last_smart_weather_index = None

        self.notification_manager = NotificationManager(
            self.matrix,
            self.text_renderer,
            self.fonts.notification.font,
            self.fonts.notification.metrics,
        )
        self.notification_manager.settings = self.settings

        self.sound_manager = SoundManager(self.settings)
        self.animations = Animations(self.matrix, self.text_renderer,
                                     self.settings, self.sound_manager.buzzer,
                                     self.morphing_clock)
        self.display = Display(self.matrix, self.settings, self.text_renderer)
        self.events = Events(self.settings, self.notification_manager,
                             self.text_renderer, self.fonts.notification.font)
        self.brightness_manager = BrightnessManager(self.matrix, self.settings,
                                                    self.notification_manager)
        self.network_manager = NetworkManager(self.notification_manager,
                                              self.sound_manager.buzzer)

        # Initialize SHT3X indoor sensor
        self.sht3x_sensor = SHT3XSensor(use_dummy=False)
        self._last_sht3x_error = None
        logging.info("SHT3X indoor sensor initialized")

        self._load_fonts_and_colors()

        if self.fonts.temperature.font and self.fonts.temperature.metrics:
            self.smart_weather_display = SmartWeatherDisplay(
                self.matrix,
                self.text_renderer,
                self.fonts.temperature.font,
                self.fonts.temperature.metrics,
            )
            self.header_rotation_manager.smart_weather_display = self.smart_weather_display
            logging.info("Smart weather display initialized")

    def _is_sleep_mode_active(self, now) -> bool:
        """Check if sleep mode should be active based on settings and conditions."""
        if self.settings.sleep_mode_enabled:
            if 0 <= now.hour < 5:
                return True

        if self.settings.sleep_mode_auto_lux:
            current_lux = self.brightness_manager.bh1750_sensor.get_light_level()
            if current_lux <= self.settings.sleep_mode_lux_threshold:
                return True

        return False

    def _resolve_time_font(self) -> str:
        """Resolve (family, size) into the actual font name to load.

        When the family is 'morphing' we return 'morphing' directly;
        otherwise we look up the font name in FONT_FAMILIES and store
        it in time_font so all existing comparisons keep working.
        """
        family = self.settings.time_font_family
        if family == "morphing":
            return "morphing"
        resolved = FontLoader.resolve_font_name(
            family, self.settings.time_font_size,
        )
        # Keep time_font in sync with the resolved name
        self.settings.time_font = resolved
        return resolved

    def _load_fonts_and_colors(self):
        """Load fonts and colors based on current settings."""
        current_time_font = self._resolve_time_font()

        if current_time_font == "morphing":
            if self._font_tracker["time"] != "morphing":
                clear_rect(self.matrix, TIME_CLEAN_AREA)
            self._font_tracker["time"] = "morphing"
            if hasattr(self, 'morphing_clock'):
                if self.morphing_clock.stroke_width != self.settings.morph_stroke_width:
                    clear_rect(self.matrix, TIME_CLEAN_AREA)
                    self.morphing_clock.set_stroke_width(self.settings.morph_stroke_width)
                if self.morphing_clock.anim_speed != self.settings.morph_speed:
                    self.morphing_clock.set_anim_speed(self.settings.morph_speed)
                if self.morphing_clock.flash_enabled != self.settings.morph_flash_enabled:
                    self.morphing_clock.set_flash_enabled(self.settings.morph_flash_enabled)
                self.morphing_clock.set_flash_color(graphics.Color(
                    self.settings.morph_flash_r,
                    self.settings.morph_flash_g,
                    self.settings.morph_flash_b,
                ))
        else:
            if self._font_tracker["time"] != current_time_font:
                # When switching from morphing clock (which can draw 1px above
                # TIME_CLEAN_AREA due to stroke expansion), clear an extra row
                # at the top to catch any leftover stroke-expanded pixels.
                fill_rect(self.matrix,
                    Area(TIME_CLEAN_AREA.x0, TIME_CLEAN_AREA.y0 - 1,
                         TIME_CLEAN_AREA.width, TIME_CLEAN_AREA.height + 1),
                    0, 0, 0)
                self.fonts.time.font = FontLoader.load_font(current_time_font)
                self.fonts.time.metrics = FontLoader.get_font_metrics(current_time_font)
                self._font_tracker["time"] = current_time_font

        if self._font_tracker["date"] != self.settings.date_font:
            clear_rect(self.matrix, DATE_AREA)
            self.fonts.date.font = FontLoader.load_font(self.settings.date_font)
            self.fonts.date.metrics = FontLoader.get_font_metrics(self.settings.date_font)
            self._font_tracker["date"] = self.settings.date_font

        if self._font_tracker["temperature"] != self.settings.temp_humidity_font:
            self.display_manager.clear_temperature_area()
            self.display_manager.clear_humidity_area()
            self.fonts.temperature.font = FontLoader.load_font(self.settings.temp_humidity_font)
            self.fonts.temperature.metrics = FontLoader.get_font_metrics(self.settings.temp_humidity_font)
            # Humidity shares the same font as temperature
            self.fonts.humidity.font = self.fonts.temperature.font
            self.fonts.humidity.metrics = self.fonts.temperature.metrics
            self._font_tracker["temperature"] = self.settings.temp_humidity_font
            self._font_tracker["humidity"] = self.settings.temp_humidity_font
            if self.smart_weather_display:
                self.smart_weather_display.font = self.fonts.temperature.font
                self.smart_weather_display.font_metrics = self.fonts.temperature.metrics
                self.smart_weather_display.reset_cycle()

        if self.settings.time_ambient_mode:
            time_color_tuple = get_ambient_time_color_now()
        else:
            time_color_tuple = (self.settings.time_color_r,
                                self.settings.time_color_g,
                                self.settings.time_color_b)

        date_color_mode = getattr(self.settings, "date_color_mode", "")
        # Backward compat: if date_color_mode is empty, infer from legacy fields
        if not date_color_mode:
            if self.settings.date_color_animating:
                date_color_mode = "rainbow"
            elif self.settings.date_ambient_mode:
                date_color_mode = "ambient"
            else:
                date_color_mode = "solid"

        if date_color_mode == "rainbow":
            date_color_tuple = (255, 255, 255)
        elif date_color_mode == "ambient":
            date_color_tuple = get_ambient_date_color_from_time(time_color_tuple)
        elif date_color_mode == "match_time":
            date_color_tuple = time_color_tuple
        else:  # solid
            date_color_tuple = (self.settings.date_color_r,
                                self.settings.date_color_g,
                                self.settings.date_color_b)

        if self._current_time_color != time_color_tuple:
            self.time_color = graphics.Color(*time_color_tuple)
            self._current_time_color = time_color_tuple

        if self._current_date_color != date_color_tuple:
            self.date_color = graphics.Color(*date_color_tuple)
            self._current_date_color = date_color_tuple

        if self.weather_display is not None:
            if self.fonts.temperature.font and self.fonts.temperature.metrics:
                self.weather_display.set_font(
                    self.fonts.temperature.font, self.fonts.temperature.metrics
                )
            self.weather_display.set_color(
                getattr(self.settings, "weather_color_r", 200),
                getattr(self.settings, "weather_color_g", 200),
                getattr(self.settings, "weather_color_b", 200),
            )

        if self._font_tracker["notification"] != self.settings.notification_font:
            self.fonts.notification.font = FontLoader.load_font(self.settings.notification_font)
            self.fonts.notification.metrics = FontLoader.get_font_metrics(self.settings.notification_font)
            self._font_tracker["notification"] = self.settings.notification_font
            if hasattr(self, 'notification_manager'):
                self.notification_manager.status_font = self.fonts.notification.font
                self.notification_manager.status_font_metrics = self.fonts.notification.metrics
                if hasattr(self.notification_manager, 'display'):
                    self.notification_manager.display.status_font = self.fonts.notification.font
                    self.notification_manager.display.status_font_metrics = self.fonts.notification.metrics
            if hasattr(self, 'events'):
                self.events.notification_font = self.fonts.notification.font

    def _compute_date_offset(self, date_str, date_offset, direction,
                             date_scroll_start_time, date_scroll_base_speed,
                             refresh_seconds):
        """Calculate scroll offset for date text.

        For "left" scroll: text enters smoothly from the right edge, scrolls
        fully across, exits left, then wraps back to the right edge — no jumps.

        For "bounce" scroll: text bounces back and forth within the display.

        Returns updated (date_offset, direction) tuple.
        """
        date_width = self.text_renderer.measure_text_width(date_str, self.fonts.date.font)
        display_width = DATE_AREA.width
        overflow = max(0, date_width - display_width)

        if overflow > 0 and self.settings.global_scroll_speed > 0:
            scroll_speed = date_scroll_base_speed * self.settings.global_scroll_speed
            if self.settings.date_scroll_direction == "left":
                elapsed = time.time() - date_scroll_start_time
                # Total travel: enter from right (display_width) + scroll across
                # full text width (date_width) until text exits completely left
                total_travel = display_width + date_width
                scroll_pos = (elapsed * scroll_speed) % total_travel
                # Start at display_width (right edge, text about to enter),
                # move to -date_width (text fully exited left)
                date_offset = display_width - scroll_pos
            else:
                step = scroll_speed * refresh_seconds
                date_offset += direction * step
                if date_offset <= -overflow or date_offset >= 0:
                    direction *= -1
                    date_offset = max(-overflow, min(0, date_offset))
        else:
            date_offset = 0

        return date_offset, direction

    def _update_sleep_brightness(self, sleep_mode_active):
        """Apply sleep mode brightness with smooth transition."""
        self.brightness_manager.set_sleep_mode(
            sleep_mode_active,
            self.settings.sleep_mode_brightness,
            self.settings.sleep_mode_transition_speed,
        )
        self.brightness_manager.update(self.settings.sleep_mode_transition_speed)

    def _update_indoor_sensor(self):
        """Read SHT3X indoor sensor and queue notifications on error/recovery."""
        if not self.sht3x_sensor or not self.settings.show_indoor_data:
            return

        indoor_temp, indoor_humidity = self.sht3x_sensor.get_temperature_humidity()
        self.settings.indoor_temperature = indoor_temp + self.settings.indoor_temp_offset
        self.settings.indoor_humidity = indoor_humidity + self.settings.indoor_humidity_offset

        if self.sht3x_sensor.error_message:
            if self.sht3x_sensor.error_message != self._last_sht3x_error:
                self.notification_manager.queue_notification(
                    f"Indoor Sensor: {self.sht3x_sensor.error_message}",
                    NotificationType.WARNING, duration=5.0, priority=6,
                )
                self._last_sht3x_error = self.sht3x_sensor.error_message
        else:
            if self._last_sht3x_error is not None:
                self.notification_manager.queue_notification(
                    "Indoor Sensor: Recovered",
                    NotificationType.SUCCESS, duration=3.0, priority=6,
                )
                self._last_sht3x_error = None

    def _update_rtc(self):
        """Synchronize RTC if available and network is connected."""
        if not self.rtc_manager:
            return
        network_status = self.network_manager.get_current_status()
        has_internet = (network_status == NetworkStatus.CONNECTED)
        self.rtc_manager.update(has_internet)

    def _get_per_digit_colors(self):
        """Return per-digit colours for animated/rainbow mode, or None."""
        if (self.settings.time_color_animating
                and not self.settings.time_ambient_mode
                and self.settings.time_font == "morphing"):
            rgb_list = get_animating_time_colors(6)
            return [graphics.Color(*rgb) for rgb in rgb_list]
        return None

    def _update_date_rainbow(self, now):
        """Update date rainbow colour synced to the hour (changes at hh:00:00)."""
        date_color_mode = getattr(self.settings, "date_color_mode", "")
        if not date_color_mode:
            date_color_mode = "rainbow" if self.settings.date_color_animating else "solid"
        if date_color_mode != "rainbow":
            return
        hue = (now.hour % 12) / 12.0
        rgb = hsv_to_rgb(hue, 0.85, 0.85)
        new_color = graphics.Color(*rgb)
        if not self.date_color or (
            self.date_color.red != new_color.red or
            self.date_color.green != new_color.green or
            self.date_color.blue != new_color.blue
        ):
            self.date_color = new_color
            self.display._last_drawn_date_str = ""

    def _update_notification_color(self):
        """Set notification colour based on selected colour mode."""
        mode = getattr(self.settings, "notif_color_mode", "match_time_dimmed")

        if mode == "match_time_dimmed":
            if self.time_color is None:
                return
            dim_percent = getattr(self.settings, "notif_dim_percent", 10)
            dim_percent = max(0, min(50, dim_percent))
            scale = (100 - dim_percent) / 100.0
            dim_r = int(self.time_color.red * scale)
            dim_g = int(self.time_color.green * scale)
            dim_b = int(self.time_color.blue * scale)
            self.notification_manager.persistent_status_color = (dim_r, dim_g, dim_b)

        elif mode == "ambient":
            if self.time_color is None:
                return
            self.notification_manager.persistent_status_color = (
                self.time_color.red, self.time_color.green, self.time_color.blue
            )

        elif mode == "solid":
            self.notification_manager.persistent_status_color = (
                self.settings.notif_color_r,
                self.settings.notif_color_g,
                self.settings.notif_color_b,
            )

        elif mode == "rainbow":
            display_text = ""
            nm = self.notification_manager
            display_text = getattr(nm, 'notification_message', '') or getattr(nm, 'persistent_status', '') or ''
            if display_text:
                text_hash = hash(display_text)
                hue = ((text_hash % 10000) / 10000.0)
                rgb = hsv_to_rgb(hue, 0.85, 0.75)
                self.notification_manager.persistent_status_color = rgb

    def _render_frame(self, now, time_str, date_str, date_offset, sleep_mode_active):
        """Draw the current frame — sleep mode shows only time."""
        per_digit_colors = self._get_per_digit_colors()
        if sleep_mode_active:
            clear_rect(self.matrix, HEADER_AREA)
            clear_rect(self.matrix, DATE_AREA)
            clear_rect(self.matrix, NOTIF_AREA)
            if self.smart_weather_display:
                self.smart_weather_display.invalidate_draw_cache()
            self.display.draw_time_only(now, time_str, self.fonts.time.font,
                                        self.fonts.time.metrics, self.time_color,
                                        self.morphing_clock,
                                        per_digit_colors=per_digit_colors)
        else:
            self._draw_header(now)
            self.display.draw_time_and_date(
                now, time_str, date_str, date_offset,
                self.fonts.time.font, self.fonts.time.metrics, self.time_color,
                self.fonts.date.font, self.fonts.date.metrics, self.date_color,
                self.morphing_clock,
                per_digit_colors=per_digit_colors,
            )
            self.notification_manager.draw(
                settings_updated_at=getattr(self.settings, "last_updated_at", 0.0),
            )

    def run(self, refresh_seconds: float = 0.067) -> None:
        """Main render loop."""
        try:
            self.animations.run_startup_animation(
                self.fonts.time.font, self.fonts.time.metrics, self.time_color,
                self.fonts.date.font, self.fonts.date.metrics,
            )
            self.notification_manager.show_welcome_message()
            self.network_manager.start()

            print("Press CTRL-C to stop.")
            date_offset = 0
            direction = -1
            date_scroll_start_time = time.time()
            date_scroll_base_speed = 30.0
            last_settings_update = 0.0
            last_events_update = 0.0

            while True:
                try:
                    now = datetime.now()
                    time_str = format_time(now, self.settings.show_seconds, self.settings.use_24h)
                    date_str = format_date(now, self.settings.date_format)

                    date_offset, direction = self._compute_date_offset(
                        date_str, date_offset, direction,
                        date_scroll_start_time, date_scroll_base_speed, refresh_seconds,
                    )

                    sleep_mode_active = self._is_sleep_mode_active(now)
                    self._update_sleep_brightness(sleep_mode_active)
                    self._update_indoor_sensor()
                    self._update_rtc()

                    current_settings_update = getattr(self.settings, "last_updated_at", 0.0)
                    if current_settings_update != last_settings_update:
                        self._load_fonts_and_colors()
                        last_settings_update = current_settings_update

                    self._update_date_rainbow(now)
                    self.sound_manager.update_buzzer_state()
                    self._update_notification_color()
                    frame_time = time.time()
                    if frame_time - last_events_update >= 1.0:
                        self.events.update()
                        last_events_update = frame_time
                    self.sound_manager.update(now)

                    self._render_frame(now, time_str, date_str, date_offset, sleep_mode_active)
                except Exception as e:
                    logging.error(f"Frame render error: {e}", exc_info=True)

                time.sleep(refresh_seconds)
        except KeyboardInterrupt:
            self.cleanup()

    def _draw_header(self, now):
        """Draw the header content (weather, temp, etc.)."""
        settings_updated_at = getattr(self.settings, "last_updated_at", 0.0)
        display_type, transition_progress = self.header_rotation_manager.update(self.settings)

        header_changed = False
        current_smart_index = None
        if (display_type == 'smart_weather'
                and self.smart_weather_display
                and self.smart_weather_display._cached_display_items):
            current_smart_index = (
                self.smart_weather_display._current_cycle
                % len(self.smart_weather_display._cached_display_items)
            )

        if display_type != self._last_header_display_type:
            header_changed = True
        elif display_type == 'smart_weather' and current_smart_index != self._last_smart_weather_index:
            header_changed = True

        if display_type:
            if transition_progress >= 0:
                clear_rect(self.matrix, HEADER_AREA)
                if display_type == 'weather':
                    status_text = getattr(self.settings, "weather_text", "Sunny")
                    self.weather_display.draw(status_text, settings_updated_at=settings_updated_at)
                elif display_type == 'temperature':
                    self.display_manager.draw_temperature(
                        self.settings,
                        self.fonts.temperature.font,
                        self.fonts.temperature.metrics,
                    )
                elif display_type == 'humidity':
                    self.display_manager.draw_humidity(
                        self.settings,
                        self.fonts.humidity.font,
                        self.fonts.humidity.metrics,
                    )
                elif display_type == 'smart_weather':
                    if self.smart_weather_display:
                        weather_color_tuple = (
                            getattr(self.settings, "weather_color_r", 200),
                            getattr(self.settings, "weather_color_g", 200),
                            getattr(self.settings, "weather_color_b", 200),
                        )
                        self.smart_weather_display.draw(self.settings, HEADER_AREA, weather_color_tuple)
            else:
                if display_type == 'smart_weather':
                    if self.smart_weather_display:
                        weather_color_tuple = (
                            getattr(self.settings, "weather_color_r", 200),
                            getattr(self.settings, "weather_color_g", 200),
                            getattr(self.settings, "weather_color_b", 200),
                        )
                        self.smart_weather_display.draw(self.settings, HEADER_AREA, weather_color_tuple)
                elif header_changed:
                    clear_rect(self.matrix, HEADER_AREA)
                    if display_type == 'weather':
                        status_text = getattr(self.settings, "weather_text", "Sunny")
                        self.weather_display.draw(status_text, settings_updated_at=settings_updated_at)
                    elif display_type == 'temperature':
                        self.display_manager.draw_temperature(
                            self.settings,
                            self.fonts.temperature.font,
                            self.fonts.temperature.metrics,
                        )
                    elif display_type == 'humidity':
                        self.display_manager.draw_humidity(
                            self.settings,
                            self.fonts.humidity.font,
                            self.fonts.humidity.metrics,
                        )
        else:
            if self._last_header_display_type is not None:
                clear_rect(self.matrix, HEADER_AREA)

        self._last_header_display_type = display_type
        self._last_smart_weather_index = current_smart_index

    def cleanup(self) -> None:
        """Clear the matrix and perform any future cleanup actions."""
        self.matrix.Clear()
        self.network_manager.stop()
        self.brightness_manager.bh1750_sensor.cleanup()
        self.sound_manager.cleanup()
        if self.sht3x_sensor:
            self.sht3x_sensor.cleanup()
            logging.info("SHT3X sensor cleaned up")
