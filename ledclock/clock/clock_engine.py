"""Main clock engine with render loop."""

import logging
import time
from datetime import datetime

from rgbmatrix import RGBMatrix, RGBMatrixOptions

from ..config import ClockSettings
from .renderer import ClockRenderer


class LEDClock:
    """Core LED clock engine with render loop."""

    def __init__(self, settings: ClockSettings) -> None:
        self.settings = settings
        self.matrix = self._create_matrix(settings)
        self.renderer = ClockRenderer(self.matrix, settings)

    @staticmethod
    def _create_matrix(settings: ClockSettings) -> RGBMatrix:
        """Create and configure the LED matrix."""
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

    def run(self, refresh_seconds: float = 0.1) -> None:
        """Main render loop."""
        try:
            print("LED Clock running. Press CTRL-C to stop.")
            date_offset = 0
            direction = -1

            while True:
                now = datetime.now()
                date_str = self.renderer.format_date(now)
                date_width = self.renderer.measure_text_width(date_str, self.renderer.date_font)
                display_width = self.matrix.width

                # Handle date scrolling if it's too wide
                overflow = max(0, date_width - display_width)
                if overflow > 0 and self.settings.date_scroll_speed > 0:
                    step = self.settings.date_scroll_speed
                    date_offset += direction * step
                    if date_offset <= -overflow or date_offset >= 0:
                        direction *= -1
                        date_offset = max(-overflow, min(0, date_offset))
                else:
                    date_offset = 0

                # Apply runtime changes
                self.matrix.brightness = self.settings.brightness
                self.renderer.load_fonts_and_colors()

                # Draw everything
                self.renderer.draw(now, date_offset_x=date_offset)
                
                time.sleep(refresh_seconds)
                
        except KeyboardInterrupt:
            self.cleanup()

    def cleanup(self) -> None:
        """Clean up and clear the matrix."""
        self.matrix.Clear()
        logging.info("Clock stopped and matrix cleared")
