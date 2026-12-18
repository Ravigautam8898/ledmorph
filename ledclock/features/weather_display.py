"""Simple dummy weather display for the top-left header band.

This module is intentionally minimal: it renders a short weather status
string (e.g., "Sunny") inside WEATHER_AREA. Later this can be replaced
or extended to pull real data from a weather API.
"""

from rgbmatrix import graphics

from ..core import TextRenderer
from ..core.layout import WEATHER_AREA, clear_rect


class WeatherDisplay:
    """Handles rendering a simple weather status in the header band."""

    def __init__(self, matrix, text_renderer: TextRenderer, font, font_metrics) -> None:
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.font = font
        self.font_metrics = font_metrics
        # Default color is light gray; effective brightness will track matrix.brightness
        self.color = graphics.Color(200, 200, 200)
        self._previous_status = None
        self._last_drawn_brightness = getattr(matrix, "brightness", 100)
        self._last_settings_updated_at = 0.0

    def set_font(self, font, font_metrics) -> None:
        """Update font and metrics used for weather text."""
        self.font = font
        self.font_metrics = font_metrics

    def set_color(self, r: int, g: int, b: int) -> None:
        """Update the color used for weather text."""
        self.color = graphics.Color(r, g, b)

    def draw(self, status: str, settings_updated_at: float = 0.0) -> None:
        """Draw the given weather status inside WEATHER_AREA.

        Args:
            status: Short weather description, e.g. "Sunny", "Cloudy".
            settings_updated_at: Global settings update timestamp; if this
            changes, we force a redraw to reflect new configuration.
        """
        if not status or not self.font or not self.font_metrics:
            return

        # Only clear and redraw if status, brightness, or settings changed
        current_brightness = getattr(self.matrix, "brightness", self._last_drawn_brightness)
        if (status != self._previous_status or
                current_brightness != self._last_drawn_brightness or
                settings_updated_at != self._last_settings_updated_at):
            clear_rect(self.matrix, WEATHER_AREA)
            self._previous_status = status
            self._last_drawn_brightness = current_brightness
            self._last_settings_updated_at = settings_updated_at

            text_width = self.text_renderer.measure_text_width(status, self.font)

            # Center horizontally within WEATHER_AREA
            available_width = WEATHER_AREA.width
            x = WEATHER_AREA.x0 + max(0, (available_width - text_width) // 2)

            # Baseline centered vertically inside WEATHER_AREA using font height,
            # then nudged up by 2px for consistent header alignment.
            centered_baseline = WEATHER_AREA.y0 + (WEATHER_AREA.height + self.font_metrics.char_height) // 2
            y = centered_baseline - 2

            self.text_renderer.draw_text_compact(status, x, y, self.color, self.font)
