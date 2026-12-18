"""Startup animations."""

import time
from rgbmatrix import graphics


class Animations:
    """Manages startup animations."""

    def __init__(self, matrix, text_renderer, settings, buzzer, morphing_clock):
        self.matrix = matrix
        self.text_renderer = text_renderer
        self.settings = settings
        self.buzzer = buzzer
        self.morphing_clock = morphing_clock

    def run_startup_animation(self, time_font, time_font_metrics, time_color, date_font, date_font_metrics):
        """Show startup animation based on the selected font."""
        if self.settings.time_font == "morphing":
            self._startup_morphing(date_font, date_font_metrics, time_color)
        else:
            self._startup_text_font(time_font, time_font_metrics, time_color)

    def _startup_morphing(self, date_font, date_font_metrics, time_color):
        """Show startup animation for morphing font."""
        message = "Starting up"
        dots = ["", ".", "..", "..."]

        font = date_font
        color = time_color

        start_time = time.time()
        dot_index = 0
        startup_sound_played = False

        while time.time() - start_time < 3.0:
            self.matrix.Clear()
            text = message + dots[dot_index % len(dots)]
            x, y = self.text_renderer.compute_centered_position(
                text, font, date_font_metrics, vertical_offset=0
            )
            graphics.DrawText(self.matrix, font, x, y, color, text)

            if not startup_sound_played and time.time() - start_time > 0.4:
                if self.buzzer:
                    self.buzzer.play_startup_sound()
                startup_sound_played = True

            dot_index += 1
            time.sleep(0.4)

        self.matrix.Clear()

        # Generate per-digit colours for rainbow mode so the opening "00:00:00"
        # morphs through rainbow colours instead of the base solid colour.
        per_digit = None
        if (self.settings.time_color_animating
                and not self.settings.time_ambient_mode):
            from ..core.ambient_colors import get_animating_time_colors
            rgb_list = get_animating_time_colors(6)
            per_digit = [graphics.Color(*rgb) for rgb in rgb_list]

        self.morphing_clock.opening_animation(self.matrix, time_color,
                                              per_digit_colors=per_digit)

    def _startup_text_font(self, time_font, time_font_metrics, time_color):
        """Show startup animation for normal fonts."""
        message = "Starting up"
        dots = ["", ".", "..", "..."]

        font = time_font
        color = time_color

        start_time = time.time()
        dot_index = 0
        startup_sound_played = False

        while time.time() - start_time < 3.0:
            self.matrix.Clear()
            text = message + dots[dot_index % len(dots)]
            x, y = self.text_renderer.compute_centered_position(
                text, font, time_font_metrics, vertical_offset=0
            )
            graphics.DrawText(self.matrix, font, x, y, color, text)

            if not startup_sound_played and time.time() - start_time > 0.4:
                if self.buzzer:
                    self.buzzer.play_startup_sound()
                startup_sound_played = True

            dot_index += 1
            time.sleep(0.4)

        from datetime import datetime
        from ..features.time_display import format_time
        now = datetime.now()
        time_str = format_time(now, self.settings.show_seconds, self.settings.use_24h)
        time_x, time_y = self.text_renderer.compute_centered_position(
            time_str, font, time_font_metrics, vertical_offset=-6
        )

        original_brightness = self.settings.brightness
        for b in range(1, original_brightness + 1):
            self.matrix.brightness = b
            self.matrix.Clear()
            graphics.DrawText(self.matrix, font, time_x, time_y, color, time_str)
            time.sleep(0.02)

        self.matrix.brightness = original_brightness
