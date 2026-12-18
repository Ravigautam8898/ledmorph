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


# All available BDF font files from the rpi-rgb-led-matrix library
# (keys are the canonical short names used throughout the codebase)
FONT_FILES = {
    "10x20": "rpi-rgb-led-matrix/fonts/10x20.bdf",
    "9x18": "rpi-rgb-led-matrix/fonts/9x18.bdf",
    "9x18B": "rpi-rgb-led-matrix/fonts/9x18B.bdf",
    "9x15": "rpi-rgb-led-matrix/fonts/9x15.bdf",
    "9x15B": "rpi-rgb-led-matrix/fonts/9x15B.bdf",
    "8x13": "rpi-rgb-led-matrix/fonts/8x13.bdf",
    "8x13B": "rpi-rgb-led-matrix/fonts/8x13B.bdf",
    "8x13O": "rpi-rgb-led-matrix/fonts/8x13O.bdf",
    "7x14": "rpi-rgb-led-matrix/fonts/7x14.bdf",
    "7x14B": "rpi-rgb-led-matrix/fonts/7x14B.bdf",
    "7x13": "rpi-rgb-led-matrix/fonts/7x13.bdf",
    "7x13B": "rpi-rgb-led-matrix/fonts/7x13B.bdf",
    "7x13O": "rpi-rgb-led-matrix/fonts/7x13O.bdf",
    "6x13": "rpi-rgb-led-matrix/fonts/6x13.bdf",
    "6x13B": "rpi-rgb-led-matrix/fonts/6x13B.bdf",
    "6x13O": "rpi-rgb-led-matrix/fonts/6x13O.bdf",
    "6x12": "rpi-rgb-led-matrix/fonts/6x12.bdf",
    "6x10": "rpi-rgb-led-matrix/fonts/6x10.bdf",
    "6x9": "rpi-rgb-led-matrix/fonts/6x9.bdf",
    "5x8": "rpi-rgb-led-matrix/fonts/5x8.bdf",
    "5x7": "rpi-rgb-led-matrix/fonts/5x7.bdf",
    "4x6": "rpi-rgb-led-matrix/fonts/4x6.bdf",
}

# Font metrics (char_width, char_height) — nominal pixel dimensions
FONT_METRICS = {
    "10x20": (10, 20),
    "9x18": (9, 18),
    "9x18B": (9, 18),
    "9x15": (9, 15),
    "9x15B": (9, 15),
    "8x13": (8, 13),
    "8x13B": (8, 13),
    "8x13O": (8, 13),
    "7x14": (7, 14),
    "7x14B": (7, 14),
    "7x13": (7, 13),
    "7x13B": (7, 13),
    "7x13O": (7, 13),
    "6x13": (6, 13),
    "6x13B": (6, 13),
    "6x13O": (6, 13),
    "6x12": (6, 12),
    "6x10": (6, 10),
    "6x9": (6, 9),
    "5x8": (5, 8),
    "5x7": (5, 7),
    "4x6": (4, 6),
}

# ---------------------------------------------------------------------------
# Font families + size tiers  (new in v2 UI)
# ---------------------------------------------------------------------------
# Each family maps {size_tier: canonical_font_name}.
# Used for the two-part UI selector (family + size) and for resolving the
# actual BDF font to load.
FONT_FAMILIES: dict[str, dict[str, str]] = {
    "standard": {
        "large": "10x20",
        "medium": "8x13",
    },
    "compact": {
        "large": "9x18",
        "medium": "7x13",
    },
    "bold": {
        "large": "9x18B",
        "medium": "7x13B",
    },
    "italic": {
        "large": "8x13O",
        "medium": "7x13O",
    },
}

# Reverse lookup: font_name → (family, size)
_FONT_NAME_TO_TIER: dict[str, tuple[str, str]] = {}
for _family, _sizes in FONT_FAMILIES.items():
    for _size, _font_name in _sizes.items():
        _FONT_NAME_TO_TIER[_font_name] = (_family, _size)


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
    # Font family / size helpers (v2 UI)
    # ------------------------------------------------------------------

    @staticmethod
    def resolve_font_name(family: str, size: str) -> str:
        """Resolve (family, size) into a concrete BDF font name.

        Args:
            family: Font family, e.g. "standard", "bold", "compact", "italic"
            size:    Size tier, e.g. "large" or "medium"

        Returns:
            Canonical font name (e.g. "10x20"), or "morphing" if the
            family is "morphing".
        """
        if family == "morphing":
            return "morphing"
        sizes = FONT_FAMILIES.get(family)
        if sizes is None:
            logging.warning("Unknown font family '%s', falling back to standard/large", family)
            return "10x20"
        return sizes.get(size, "10x20")

    @staticmethod
    def infer_family_size(font_name: str) -> tuple[str, str]:
        """Reverse-lookup: font_name → (family, size).

        If the font_name is not part of any registered family, returns
        ("standard", "large") as a safe fallback.
        """
        if font_name == "morphing":
            return ("morphing", "large")
        result = _FONT_NAME_TO_TIER.get(font_name)
        if result is not None:
            return result
        # Try to find the closest match by size
        metrics = FONT_METRICS.get(font_name)
        if metrics:
            _, h = metrics
            for family, sizes in FONT_FAMILIES.items():
                for size_tier, fn in sizes.items():
                    if fn == font_name:
                        return (family, size_tier)
            # If not found, guess by height
            if h >= 15:
                return ("standard", "large")
            else:
                return ("standard", "medium")
        return ("standard", "large")

    # ------------------------------------------------------------------
    # Logical tier helpers (LARGE / MEDIUM / SMALL) — legacy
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
