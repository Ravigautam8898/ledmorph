"""Smart weather display with intelligent filtering and full-width layout."""

import logging
import datetime
import re
from typing import List, Tuple, Optional
from rgbmatrix import graphics

from ledclock.features.temperature.formatters import to_display_temperature
from ledclock.features.weather.colors import (
    get_temperature_color,
    get_humidity_color,
    get_uvi_color,
    get_wind_color,
    get_weather_condition_color,
    get_sunrise_sunset_color
)

class SmartWeatherDisplay:
    """Smart weather display with independent colors for each metric."""
    
    def __init__(self, matrix, text_renderer, font, font_metrics, weather_manager=None):
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.font = font
        self.font_metrics = font_metrics
        self.weather_manager = weather_manager
        self.logger = logging.getLogger(__name__)
        
        self._current_cycle = 0
        self._cached_display_items = []
        self._last_settings_hash = None
        self._last_draw_hash: Optional[tuple] = None

    def get_display_items(self, settings) -> List[Tuple[str, str]]:
        """Build smart display items, converting units for display."""
        items = []
        unit = settings.temperature_unit
        unit_symbol = "°" + unit

        def to_display_temp(celsius_val):
            return to_display_temperature(celsius_val, unit)

        # Indoor sensor data (SHT3X)
        indoor_temp = to_display_temp(settings.indoor_temperature)
        indoor_humidity = settings.indoor_humidity
        
        # Outdoor weather data (API)
        temp = to_display_temp(settings.temperature_value)
        feels = to_display_temp(settings.feels_like)
        tmr_max = to_display_temp(settings.tomorrow_temp_max)
        tmr_min = to_display_temp(settings.tomorrow_temp_min)

        weather = settings.weather_text
        weather_desc = settings.weather_description
        humidity = settings.humidity_value
        wind = settings.wind_speed or 0.0
        wind_gust = settings.wind_gust or 0.0
        pressure = settings.pressure
        uvi = settings.uvi or 0.0
        visibility = settings.visibility or 10000
        tmr_weather = settings.tomorrow_weather
        is_daytime = 6 <= datetime.datetime.now().hour < 18

        # Add indoor data first if available and enabled
        if settings.show_indoor_data and indoor_temp is not None and indoor_humidity is not None:
            items.append((f"IN:{indoor_temp:.1f}{unit_symbol}", f"Hum {indoor_humidity:.0f}%"))
        
        # Add outdoor current weather - show temp and humidity instead of weather condition
        if weather and temp is not None:
            if humidity is not None:
                items.append((f"OUT:{temp:.1f}{unit_symbol}", f"Hum {humidity:.0f}%"))
            else:
                items.append((f"OUT:{temp:.1f}{unit_symbol}", weather))
        
        # Show detailed weather description instead of short condition
        if weather_desc:
            items.append((weather_desc.title(), ""))
        
        # Add feels like without humidity to avoid duplication
        if feels is not None:
            items.append((f"Feels {feels:.1f}{unit_symbol}", ""))

        if wind >= 0.5:
            wind_text = f"Gust {wind_gust:.1f}" if wind_gust > wind * 1.5 and wind_gust > 3.0 else f"{wind:.1f}m/s"
            if is_daytime and uvi >= 3.0:
                items.append((f"Wind {wind_text}", f"UV {uvi:.1f}"))
            elif pressure:
                items.append((f"Wind {wind_text}", f"{pressure}hPa"))
        else:
            if is_daytime and uvi >= 3.0:
                items.append(("Calm", f"UV {uvi:.1f}"))
            elif pressure:
                items.append(("Calm", f"{pressure}hPa"))

        if visibility < 5000 and pressure:
            items.append((f"{pressure}hPa", f"Vis {visibility / 1000.0:.1f}km"))

        if tmr_weather and tmr_max and tmr_min:
            items.append((f"Tmrw {tmr_weather}", f"{tmr_max:.0f}°/{tmr_min:.0f}°{unit}"))

        # Add smart solar event display (single line showing next relevant event)
        if settings.sunrise_time and settings.sunset_time:
            try:
                sunrise_dt = datetime.datetime.fromtimestamp(settings.sunrise_time)
                sunset_dt = datetime.datetime.fromtimestamp(settings.sunset_time)
                current_dt = datetime.datetime.now()
                
                # Determine next solar event
                next_event_text = ""
                
                # Check if today's sunrise has already occurred
                if current_dt >= sunrise_dt:
                    # Sunrise has passed, check if sunset has passed
                    if current_dt >= sunset_dt:
                        # Both sunrise and sunset passed, show tomorrow's sunrise
                        # Use tomorrow's actual sunrise time if available, otherwise estimate
                        if settings.tomorrow_sunrise_time:
                            tomorrow_sunrise_dt = datetime.datetime.fromtimestamp(settings.tomorrow_sunrise_time)
                            next_event_text = f"Sunrise {tomorrow_sunrise_dt.strftime('%H:%M')}"
                        else:
                            # Fallback: add 24 hours to today's sunrise
                            tomorrow_sunrise = sunrise_dt + datetime.timedelta(days=1)
                            next_event_text = f"Sunrise {tomorrow_sunrise.strftime('%H:%M')}"
                    else:
                        # Sunrise passed, sunset hasn't - show today's sunset
                        next_event_text = f"Sunset {sunset_dt.strftime('%H:%M')}"
                else:
                    # Sunrise hasn't occurred yet, show today's sunrise
                    next_event_text = f"Sunrise {sunrise_dt.strftime('%H:%M')}"
                
                # Add the next solar event on its own line
                items.append((next_event_text, ""))
            except (ValueError, TypeError):
                pass
        
        return items

    def get_current_display_item(self, settings) -> Optional[Tuple[str, str]]:
        """Get the current display item, rebuilding cache if settings changed."""
        items_to_hash = []
        for k, v in vars(settings).items():
            if isinstance(v, dict): items_to_hash.append((k, frozenset(v.items())))
            elif isinstance(v, list): items_to_hash.append((k, tuple(v)))
            else: items_to_hash.append((k, v))
        
        settings_hash = hash(tuple(items_to_hash))

        if settings_hash != self._last_settings_hash:
            self._last_settings_hash = settings_hash
            self._cached_display_items = self.get_display_items(settings)
            self.logger.debug(f"Rebuilt {len(self._cached_display_items)} smart display items.")

        if not self._cached_display_items: return None
        
        index = self._current_cycle % len(self._cached_display_items)
        return self._cached_display_items[index]

    def _get_target_color(self, text: str, settings) -> graphics.Color:
        """Determine the target color for a given piece of text.

        Uses regex to robustly extract numerical values from display text,
        avoiding fragile manual string manipulation.
        """
        text_lower = text.lower()

        # Temperature: extract a number followed by ° (e.g. "25.3°C", "25°", "OUT:22.0°C")
        m = re.search(r'([\d.]+)\s*°', text_lower)
        if m:
            temp_val = float(m.group(1))
            return get_temperature_color(temp_val, settings.temperature_unit)

        # Humidity: extract a number followed by % (e.g. "Hum 65%", "60%")
        m = re.search(r'([\d.]+)\s*%', text_lower)
        if m:
            humidity_val = float(m.group(1))
            return get_humidity_color(humidity_val)

        # UV index: extract a number after "uv"
        if "uv" in text_lower:
            m = re.search(r'uv\s*([\d.]+)', text_lower)
            if m:
                return get_uvi_color(float(m.group(1)))
            return get_uvi_color(settings.uvi)

        # Wind
        if "m/s" in text_lower or "gust" in text_lower:
            return get_wind_color(settings.wind_speed)

        # Pressure
        if "hpa" in text_lower:
            return graphics.Color(200, 200, 200)

        # Visibility
        if "vis" in text_lower:
            return graphics.Color(180, 180, 180)

        # Sunrise/sunset
        if "sunrise" in text_lower or "sunset" in text_lower:
            current_hour = datetime.datetime.now().hour
            is_sunrise = "sunrise" in text_lower
            return get_sunrise_sunset_color(current_hour, is_sunrise)

        # Humidity (no % in text — e.g. just "Hum" as a label)
        if "hum" in text_lower:
            return get_humidity_color(settings.humidity_value if settings.humidity_value else 50)

        # Fallback to weather condition color for text like "Clouds", "Sunny"
        return get_weather_condition_color(text)

    def advance_cycle(self):
        self._current_cycle += 1

    def reset_cycle(self):
        self._current_cycle = 0
        self._last_draw_hash = None

    def invalidate_draw_cache(self):
        """Force the next draw() call to redraw the header."""
        self._last_draw_hash = None

    def _get_weather_status_message(self, settings) -> Optional[str]:
        if not settings.weather_enabled: return None
        if not settings.weather_service or settings.weather_service == 'none': return "Select Weather API"
        if not settings.weather_api_key: return "Weather API Key Needed"
        if settings.weather_api_key and not settings.weather_text: return "Loading weather..."
        if self.weather_manager and self.weather_manager.is_data_stale(): return "Stale weather data"
        return None

    def draw(self, settings, header_area, color_tuple):
        """Draw the smart weather display with independent, instant colors."""
        status_message = self._get_weather_status_message(settings)
        item = None if status_message else self.get_current_display_item(settings)

        current_brightness = getattr(self.matrix, "brightness", 100)

        if status_message:
            left_text, right_text = status_message, ""
            left_color = right_color = graphics.Color(255, 255, 0)
            draw_hash = ("status", status_message, current_brightness)
        elif item:
            left_text, right_text = item
            left_color = self._get_target_color(left_text, settings)
            right_color = self._get_target_color(right_text, settings) if right_text else left_color
            current_index = self._current_cycle % len(self._cached_display_items) if self._cached_display_items else 0
            draw_hash = (current_index, left_text, right_text, left_color.red, left_color.green, left_color.blue, right_color.red, right_color.green, right_color.blue, current_brightness)
        else:
            draw_hash = ("empty", current_brightness)

        if self._last_draw_hash == draw_hash: return
        self._last_draw_hash = draw_hash

        from ..core.layout import clear_rect
        clear_rect(self.matrix, header_area)

        if not status_message and not item: return

        y = header_area.y0 + (header_area.height + self.font_metrics.char_height) // 2 - 2

        if not right_text:
            text_width = self.text_renderer.measure_text_width(left_text, self.font)
            x = header_area.x0 + (header_area.width - text_width) // 2
            self.text_renderer.draw_text_compact(left_text, x, y, left_color, self.font)
        elif left_text.startswith("Tmrw") and "/" in right_text:
            self.text_renderer.draw_text_compact(left_text, header_area.x0 + 2, y, left_color, self.font)
            
            max_temp_text, min_temp_text_part = right_text.split('/')
            min_temp_text = '/' + min_temp_text_part

            max_temp_color = self._get_target_color(max_temp_text, settings)
            min_temp_color = self._get_target_color(min_temp_text_part, settings)

            min_width = self.text_renderer.measure_text_width(min_temp_text, self.font)
            max_width = self.text_renderer.measure_text_width(max_temp_text, self.font)

            right_x_start = header_area.x1 - min_width - max_width - 2
            self.text_renderer.draw_text_compact(max_temp_text, right_x_start, y, max_temp_color, self.font)
            self.text_renderer.draw_text_compact(min_temp_text, right_x_start + max_width, y, min_temp_color, self.font)
        else:
            right_width = self.text_renderer.measure_text_width(right_text, self.font)
            left_x = header_area.x0 + 2
            right_x = header_area.x1 - right_width - 2
            self.text_renderer.draw_text_compact(left_text, left_x, y, left_color, self.font)
            self.text_renderer.draw_text_compact(right_text, right_x, y, right_color, self.font)
        
        self.logger.debug(f"Drew smart weather: '{left_text}' | '{right_text}'")
