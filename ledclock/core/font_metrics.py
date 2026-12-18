"""Font metrics container for LED display."""


class FontMetrics:
    """Simple container for character dimensions of the current font."""

    def __init__(self, char_width: int, char_height: int) -> None:
        self.char_width = char_width
        self.char_height = char_height
