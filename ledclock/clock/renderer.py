"""Drawing logic for LED clock display."""

from datetime import datetime
from rgbmatrix import graphics

from ..config import ClockSettings
from .animations import Digit


class FontMetrics:
    def __init__(self, char_width: int, char_height: int) -> None:
        self.char_width = char_width
        self.char_height = char_height


class ClockRenderer:
    """Handles all drawing operations for the clock."""

    FONT_FILES = {
        "9x18": "rpi-rgb-led-matrix/fonts/9x18.bdf",
        "10x20": "rpi-rgb-led-matrix/fonts/10x20.bdf",
        "7x13": "rpi-rgb-led-matrix/fonts/7x13.bdf",
        "6x10": "rpi-rgb-led-matrix/fonts/6x10.bdf",
        "5x8": "rpi-rgb-led-matrix/fonts/5x7.bdf",
        "4x6": "rpi-rgb-led-matrix/fonts/4x6.bdf",
    }

    FONT_METRICS = {
        "9x18": (9, 18),
        "10x20": (10, 20),
        "7x13": (7, 13),
        "6x10": (6, 10),
        "5x8": (5, 7),
        "4x6": (4, 6),
    }

    def __init__(self, matrix, settings: ClockSettings):
        self.matrix = matrix
        self.settings = settings

        self.time_font = None
        self.date_font = None
        self.time_font_metrics = None
        self.date_font_metrics = None
        self.time_color = None
        self.date_color = None

        self._current_time_font = None
        self._current_date_font = None
        self._current_time_color = None
        self._current_date_color = None

        self.digits = []

        self.load_fonts_and_colors()
        self._create_morph_digits()

    # ------------------------------------------------------------------
    # Morphing digits (EXACT MorphingClockQ layout)
    # ------------------------------------------------------------------

    def _create_morph_digits(self):
        y = 20  # Arduino baseline

        self.digits = [
            Digit(self.matrix, 0, 56 - 7 * 1, y, self.time_color),     # sec ones
            Digit(self.matrix, 0, 56 - 7 * 2, y, self.time_color),     # sec tens
            Digit(self.matrix, 0, 62 - 4 - 9 * 3, 8, self.time_color), # min ones
            Digit(self.matrix, 0, 62 - 4 - 9 * 4, 8, self.time_color), # min tens
            Digit(self.matrix, 0, 62 - 7 - 9 * 5, 8, self.time_color), # hour ones
            Digit(self.matrix, 0, 62 - 7 - 9 * 6, 8, self.time_color), # hour tens
        ]

    # ------------------------------------------------------------------
    # Loaders
    # ------------------------------------------------------------------

    def load_fonts_and_colors(self):
        if self.settings.time_font != "morphing":
            if self._current_time_font != self.settings.time_font:
                self._load_font("time")
        else:
            self._current_time_font = "morphing"

        if self._current_date_font != self.settings.date_font:
            self._load_font("date")

        self._load_colors()

        for d in self.digits:
            d.SetColor(self.time_color)

    def _load_font(self, font_type: str):
        if font_type == "time":
            name = self.settings.time_font
            font_file = self.FONT_FILES.get(name, self.FONT_FILES["9x18"])
            self.time_font = graphics.Font()
            self.time_font.LoadFont(font_file)
            self._current_time_font = name
            w, h = self.FONT_METRICS.get(name, (9, 18))
            self.time_font_metrics = FontMetrics(w, h)
        else:
            name = self.settings.date_font
            font_file = self.FONT_FILES.get(name, self.FONT_FILES["7x13"])
            self.date_font = graphics.Font()
            self.date_font.LoadFont(font_file)
            self._current_date_font = name
            w, h = self.FONT_METRICS.get(name, (7, 13))
            self.date_font_metrics = FontMetrics(w, h)

    def _load_colors(self):
        # Get time color - use ambient mode if enabled
        if self.settings.time_ambient_mode:
            from ..core.ambient_colors import get_ambient_time_color_now
            time_color_tuple = get_ambient_time_color_now()
        else:
            time_color_tuple = (self.settings.time_color_r, self.settings.time_color_g, self.settings.time_color_b)
        
        # Get date color - use ambient mode if enabled (derived from time color)
        if self.settings.date_ambient_mode and self.settings.time_ambient_mode:
            from ..core.ambient_colors import get_ambient_date_color_from_time
            date_color_tuple = get_ambient_date_color_from_time(time_color_tuple)
        elif self.settings.date_ambient_mode:
            # If date ambient mode is enabled but time ambient mode is not,
            # derive from the static time color
            from ..core.ambient_colors import get_ambient_date_color_from_time
            date_color_tuple = get_ambient_date_color_from_time(time_color_tuple)
        else:
            date_color_tuple = (self.settings.date_color_r, self.settings.date_color_g, self.settings.date_color_b)

        if self._current_time_color != time_color_tuple:
            self.time_color = graphics.Color(*time_color_tuple)
            self._current_time_color = time_color_tuple

        if self._current_date_color != date_color_tuple:
            self.date_color = graphics.Color(*date_color_tuple)
            self._current_date_color = date_color_tuple

    # ------------------------------------------------------------------
    # Formatting
    # ------------------------------------------------------------------

    def format_time(self, now: datetime) -> str:
        if self.settings.show_seconds:
            return now.strftime("%H:%M:%S" if self.settings.use_24h else "%I:%M:%S")
        return now.strftime("%H:%M" if self.settings.use_24h else "%I:%M")

    def format_date(self, now: datetime) -> str:
        return now.strftime(self.settings.date_format)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self, now: datetime, date_offset_x: int = 0):
        self.matrix.Clear()

        time_str = self.format_time(now)
        date_str = self.format_date(now)

        if self.settings.time_font == "morphing":
            digits = [c for c in time_str if c.isdigit()]
            if len(digits) == 6:
                h10, h1, m10, m1, s10, s1 = digits
                mapped = [s1, s10, m1, m10, h1, h10]

                for digit, char in zip(self.digits, mapped, strict=False):
                    val = int(char)
                    if val != digit.Value():
                        digit.Morph(val)
        else:
            x, y = self.compute_centered_position(
                time_str, self.time_font, self.time_font_metrics, -6
            )
            graphics.DrawText(self.matrix, self.time_font, x, y, self.time_color, time_str)

        dx, dy = self.compute_centered_position(
            date_str, self.date_font, self.date_font_metrics, 10
        )
        dx += date_offset_x
        self.draw_text_compact(date_str, dx, dy, self.date_color, self.date_font)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def measure_text_width(self, text, font):
        return sum(font.CharacterWidth(ord(c)) for c in text)

    def compute_centered_position(self, text, font, metrics, voffset=0):
        w = self.measure_text_width(text, font)
        x = (self.matrix.width - w) // 2
        y = (self.matrix.height + metrics.char_height) // 2 + voffset
        return x, y

    def draw_text_compact(self, text, x, y, color, font):
        cx = x
        for c in text:
            graphics.DrawText(self.matrix, font, cx, y, color, c)
            cx += font.CharacterWidth(ord(c))
