"""LED matrix display management."""

from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

from ..config import ClockSettings
from ..core.layout import TIME_CLEAN_AREA, DATE_AREA, clear_rect
from ..core.text_renderer import TextRenderer


def create_matrix(settings: ClockSettings) -> RGBMatrix:
    """Create and configure the RGB matrix."""
    options = RGBMatrixOptions()
    options.rows = 64
    options.cols = 128
    options.chain_length = 1
    options.parallel = 1
    options.hardware_mapping = "regular"
    
    # Optimized settings to reduce flickering at low brightness
    options.gpio_slowdown = 3  # Slowdown for Pi Zero 2W
    options.pwm_lsb_nanoseconds = 200  # Increased from default 130 for smoother PWM
    options.pwm_bits = 8  # Reduced from 11 for less flickering at low brightness
    options.pwm_dither_bits = 0  # Disable dithering to eliminate random spikes
    
    options.brightness = settings.brightness
    options.disable_hardware_pulsing = True
    # Keep root: the app needs it for RTC time set, WiFi/hotspot commands,
    # and atomic config writes. The matrix library drops to 'daemon' by default.
    options.drop_privileges = False
    
    return RGBMatrix(options=options)


class Display:
    """Manages the LED matrix display."""

    def __init__(self, matrix: RGBMatrix, settings: ClockSettings, text_renderer: TextRenderer):
        self.matrix = matrix
        self.settings = settings
        self.text_renderer = text_renderer

        self._last_drawn_date_str = ""
        self._last_drawn_date_offset = 0
        self._last_drawn_brightness = settings.brightness
        self._last_settings_updated_at = getattr(settings, "last_updated_at", 0.0)

    def _draw_text_plain(self, text, font, x, y, color):
        """Draw text without any effects - clean, sharp rendering."""
        graphics.DrawText(self.matrix, font, x, y, color, text)

    def draw_time_and_date(self, now, time_str, date_str, date_offset_x, time_font, time_font_metrics, time_color, date_font, date_font_metrics, date_color, morphing_clock, per_digit_colors=None):
        """Draw the current time and date.

        Args:
            per_digit_colors: Optional list of 6 ``graphics.Color`` objects for
                              animated / rainbow colour mode.
        """
        if self.settings.time_font == "morphing":
            morphing_clock.set_time(time_str, self.matrix, time_color)
            morphing_clock.update()
            if per_digit_colors:
                morphing_clock.set_per_digit_colors(per_digit_colors)
            morphing_clock.draw(self.matrix, time_color)
        else:
            clear_rect(self.matrix, TIME_CLEAN_AREA)
            time_text_width = self.text_renderer.measure_text_width(time_str, time_font)
            time_x = TIME_CLEAN_AREA.x0 + (TIME_CLEAN_AREA.width - time_text_width) // 2
            time_y = TIME_CLEAN_AREA.y0 + (TIME_CLEAN_AREA.height + time_font_metrics.char_height) // 2
            self._draw_text_plain(time_str, time_font, time_x, time_y, time_color)

        current_brightness = getattr(self.matrix, "brightness", self._last_drawn_brightness)
        current_settings_updated_at = getattr(self.settings, "last_updated_at", 0.0)

        if (date_str != self._last_drawn_date_str or
                int(date_offset_x) != int(self._last_drawn_date_offset) or
                current_brightness != self._last_drawn_brightness or
                current_settings_updated_at != self._last_settings_updated_at):
            clear_rect(self.matrix, DATE_AREA)
            date_text_width = self.text_renderer.measure_text_width(date_str, date_font)
            display_width = DATE_AREA.width
            overflow = max(0, date_text_width - display_width)

            if overflow > 0:
                date_x = DATE_AREA.x0 + int(date_offset_x)
            else:
                date_x = DATE_AREA.x0 + (DATE_AREA.width - date_text_width) // 2

            date_baseline = DATE_AREA.y0 + (DATE_AREA.height + date_font_metrics.char_height) // 2
            date_y = date_baseline

            self.text_renderer.draw_text_compact(date_str, date_x, date_y, date_color, date_font)

            self._last_drawn_date_str = date_str
            self._last_drawn_date_offset = date_offset_x
            self._last_drawn_brightness = current_brightness
            self._last_settings_updated_at = current_settings_updated_at
    
    def draw_time_only(self, now, time_str, time_font, time_font_metrics, time_color, morphing_clock, per_digit_colors=None):
        """Draw only the time (for sleep mode)."""
        if self.settings.time_font == "morphing":
            morphing_clock.set_time(time_str, self.matrix, time_color)
            morphing_clock.update()
            if per_digit_colors:
                morphing_clock.set_per_digit_colors(per_digit_colors)
            morphing_clock.draw(self.matrix, time_color)
        else:
            clear_rect(self.matrix, TIME_CLEAN_AREA)
            time_text_width = self.text_renderer.measure_text_width(time_str, time_font)
            time_x = TIME_CLEAN_AREA.x0 + (TIME_CLEAN_AREA.width - time_text_width) // 2
            time_y = TIME_CLEAN_AREA.y0 + (TIME_CLEAN_AREA.height + time_font_metrics.char_height) // 2
            self._draw_text_plain(time_str, time_font, time_x, time_y, time_color)
