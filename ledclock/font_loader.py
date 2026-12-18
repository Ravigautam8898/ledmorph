"""Font loading and management for LED display."""

import logging
from dataclasses import dataclass, field
from typing import Any, Optional
from rgbmatrix import graphics
from .font_metrics import FontMetrics
from enum import Enum


@dataclass
class FontEntry:
    """A single cached font with its metrics."""
    font: Optional[Any] = None
    metrics: Optional[FontMetrics] = None


@dataclass
class FontSet:
    """Consolidated font storage for the clock engine.

    Replaces 10+ individual self.*_font / self.*_font_metrics variables
    with a single structured object. Each slot is a FontEntry with a
    loaded BDF font and its corresponding FontMetrics.
    """
    time: FontEntry = field(default_factory=FontEntry)
    date: FontEntry = field(default_factory=FontEntry)
    temperature: FontEntry = field(default_factory=FontEntry)
    humidity: FontEntry = field(default_factory=FontEntry)
    notification: FontEntry = field(default_factory=FontEntry)


# Font file mappings
FONT_FILES = {
    "9x18": "rpi-rgb-led-matrix/fonts/9x18.bdf",
    "7x13": "rpi-rgb-led-matrix/fonts/7x13.bdf",
    "6x10": "rpi-rgb-led-matrix/fonts/6x10.bdf",
    "5x8": "rpi-rgb-led-matrix/fonts/5x7.bdf",
    "4x6": "rpi-rgb-led-matrix/fonts/4x6.bdf",
}

# Font metrics (char_width, char_height)
FONT_METRICS = {
    "9x18": (9, 18),
    "7x13": (7, 13),
    "6x10": (6, 10),
    "5x8": (5, 7),
    "4x6": (4, 6),
}


class FontSize(Enum):
    """Logical font tiers used across the layout.

    These map to concrete BDF font names via FONT_TIER_MAPPING.
    """

    LARGE = "LARGE"
    MEDIUM = "MEDIUM"
    SMALL = "SMALL"


# Mapping from logical font tiers to concrete font names
# These can be tuned based on readability and available space.
FONT_TIER_MAPPING = {
    FontSize.LARGE: "9x18",   # fits TIME band (17px height) with large digits
    FontSize.MEDIUM: "7x13",   # suitable for DATE band
    FontSize.SMALL: "5x8",     # suitable for notifications and sensors
}


class FontLoader:
    """Handles font loading and caching."""
    
    @staticmethod
    def load_font(font_name: str, fallback: str = "9x18") -> graphics.Font:
        """
        Load a font by name.
        
        Args:
            font_name: Name of the font to load
            fallback: Fallback font name if loading fails
            
        Returns:
            Loaded Font object
        """
        font_file = FONT_FILES.get(font_name, FONT_FILES[fallback])
        font = graphics.Font()
        
        try:
            font.LoadFont(font_file)
            logging.info(f"Loaded font: {font_file}")
            return font
        except Exception as e:
            logging.error(f"Failed to load font {font_file}: {e}, falling back to {fallback}")
            fallback_file = FONT_FILES[fallback]
            font.LoadFont(fallback_file)
            return font
    
    @staticmethod
    def get_font_metrics(font_name: str) -> FontMetrics:
        """Get metrics for a concrete font name."""
        char_width, char_height = FONT_METRICS.get(font_name, (9, 18))
        return FontMetrics(char_width=char_width, char_height=char_height)

    # ------------------------------------------------------------------
    # Logical tier helpers (LARGE / MEDIUM / SMALL)
    # ------------------------------------------------------------------

    @staticmethod
    def get_tier_font(size: FontSize) -> graphics.Font:
        """Return a loaded font for the given logical tier.

        This is a thin wrapper around ``load_font`` that uses
        ``FONT_TIER_MAPPING``. Existing code that calls ``load_font``
        directly continues to work unchanged.
        """

        font_name = FONT_TIER_MAPPING.get(size, "9x18")
        return FontLoader.load_font(font_name)

    @staticmethod
    def get_tier_metrics(size: FontSize) -> FontMetrics:
        """Return FontMetrics for the given logical tier."""
        font_name = FONT_TIER_MAPPING.get(size, "9x18")
        return FontLoader.get_font_metrics(font_name)
