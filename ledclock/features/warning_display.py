"""Simple warning display for the header warning band.

This component renders a single-line warning message (e.g., temperature or
weather alerts) inside WARNING_AREA. For now it uses dummy content; later
it can be driven by real sensor/API data.
"""

from rgbmatrix import graphics

from ..core import TextRenderer
from ..core.layout import WARNING_AREA, clear_rect


class WarningDisplay:
    """Handles rendering warning messages in the WARNING_AREA band."""

    def __init__(self, matrix, text_renderer: TextRenderer, font, font_metrics) -> None:
        self.matrix = matrix
        self.text_renderer = text_renderer
        # We allow an explicit small font override for warnings; if not provided,
        # callers can set it later via set_font().
        self.font = font
        self.font_metrics = font_metrics
        # Use a distinct color for warnings (amber)
        self.color = graphics.Color(255, 180, 0)
        self._previous_message = None

    def set_font(self, font, font_metrics) -> None:
        """Update font and metrics used for warnings."""
        self.font = font
        self.font_metrics = font_metrics

    def set_color(self, r: int, g: int, b: int) -> None:
        """Update the color used for warnings."""
        self.color = graphics.Color(r, g, b)

    def draw(self, message: str) -> None:
        """Draw the given warning message inside WARNING_AREA.

        Args:
            message: Short warning text, e.g. "Heat Alert", "Rain Coming".
        """
        if not message or not self.font or not self.font_metrics:
            return

        if message != self._previous_message:
            clear_rect(self.matrix, WARNING_AREA)
            self._previous_message = message

            width = self.text_renderer.measure_text_width(message, self.font)
            available_width = WARNING_AREA.width

            # Center horizontally within WARNING_AREA
            x = WARNING_AREA.x0 + max(0, (available_width - width) // 2)

            # Baseline placed at y=19 so that with a 5x8-ish font the glyphs
            # occupy roughly rows 13..19, giving a clear row (y=12) between
            # header bottom (y=11) and warning top, and a clear row (y=20)
            # between warning bottom and TIME_AREA start (y=21).
            y = 19

            self.text_renderer.draw_text_compact(message, x, y, self.color, self.font)
