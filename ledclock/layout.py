"""Centralized layout definitions for the 128x64 LED display.

This module defines:
- Display dimensions and global margins
- Logical content areas (time, date, notifications, temperature/humidity)
- A simple Area dataclass for pixel rectangles
- A shared clear_rect() helper for precise clearing

All coordinates are defined in absolute pixel coordinates with (0,0) at the
physical top-left of the matrix. x increases to the right, y increases downward.
"""

from dataclasses import dataclass
from typing import Protocol


DISPLAY_WIDTH = 128
DISPLAY_HEIGHT = 64

# Global margins (in pixels)
# Remove all margins - bands use full physical display dimensions
MARGIN_LEFT = 0
MARGIN_RIGHT = 0
MARGIN_TOP = 0
MARGIN_BOTTOM = 0


@dataclass(frozen=True)
class Area:
    """Rectangle on the matrix in absolute pixel coordinates.

    x0, y0 are inclusive top-left coordinates.
    width, height are positive integer sizes in pixels.
    x1, y1 are computed inclusive bottom-right coordinates.
    """

    x0: int
    y0: int
    width: int
    height: int

    @property
    def x1(self) -> int:
        return self.x0 + self.width - 1

    @property
    def y1(self) -> int:
        return self.y0 + self.height - 1


# Inner usable content frame (accounts for global margins)
INNER_X0 = MARGIN_LEFT
INNER_X1 = DISPLAY_WIDTH - 1 - MARGIN_RIGHT
INNER_Y0 = MARGIN_TOP
INNER_Y1 = DISPLAY_HEIGHT - 1 - MARGIN_BOTTOM

INNER_WIDTH = INNER_X1 - INNER_X0 + 1
INNER_HEIGHT = INNER_Y1 - INNER_Y0 + 1

INNER_AREA = Area(
    x0=INNER_X0,
    y0=INNER_Y0,
    width=INNER_WIDTH,
    height=INNER_HEIGHT,
)


# Top header band height - now includes former top margin
# We want header to cover rows 0..12 (13px high)
HEADER_HEIGHT = 13  # rows 0..12

# Unified header area (full width for weather, temperature, humidity rotation)
HEADER_AREA = Area(
    x0=INNER_X0,               # 0
    y0=INNER_Y0,               # 0
    width=INNER_WIDTH,         # 128 → x 0..127
    height=HEADER_HEIGHT,      # 13 → y 0..12
)

# Legacy aliases for backward compatibility
WEATHER_AREA = HEADER_AREA
TEMP_HUMID_AREA = HEADER_AREA

"""Vertical layout with explicit bands and gaps (rows 0..63).

Requested layout:
  - Header (weather + temp/hum): rows 0..12  (13px)
  - Gap:                          row 13     (1px)
  - Spacer:                       row 14     (1px, unused/minor bleed)
  - Time band:                    rows 15..31 (17px)
  - Gap:                          row 32     (1px)
  - Date band:                    rows 33..48 (16px)
  - Gap:                          row 49     (1px)
  - Notification band:            rows 50..63 (14px)
"""

# Time band (main clock) → rows 15..31
TIME_AREA = Area(
    x0=INNER_X0,              # 0
    y0=15,
    width=INNER_WIDTH,        # 128 → x 0..127
    height=17,                # y 15..31
)

# Time cleaning band (includes 1px buffer below TIME_AREA for stroke bleed)
TIME_CLEAN_AREA = Area(
    x0=INNER_X0,
    y0=TIME_AREA.y0,
    width=INNER_WIDTH,
    height=TIME_AREA.height + 1,  # y 15..32
)

# Date band → rows 34..49 (includes gap row to prevent descender ghosting)
DATE_AREA = Area(
    x0=INNER_X0,              # 0
    y0=34,
    width=INNER_WIDTH,        # 128 → x 0..127
    height=16,                # y 34..49 (includes row 49 to clear descenders)
)

# Notification band (bottom inner band) → rows 50..63
NOTIF_AREA = Area(
    x0=INNER_X0,              # 0
    y0=50,
    width=INNER_WIDTH,        # 128 → x 0..127
    height=14,                # y 50..63
)


class MatrixLike(Protocol):
    """Protocol for the subset of the RGB matrix API we need here.

    This allows clear_rect to be type-checked without importing rgbmatrix.
    """

    def SetPixel(self, x: int, y: int, r: int, g: int, b: int) -> None:  # pragma: no cover - external API
        ...


def clear_rect(matrix: MatrixLike, area: Area) -> None:
    """Clear exactly the given rectangle on the matrix to black.

    This function intentionally does **not** apply any padding beyond the
    defined Area. If padding is needed, the caller should create a slightly
    larger Area explicitly.

    Optimisation: if the area covers the full display width we fill entire
    rows at once with a tight inner loop for better cache locality.
    """

    # Clamp to physical display bounds for safety
    x0 = max(0, area.x0)
    y0 = max(0, area.y0)
    x1 = min(DISPLAY_WIDTH - 1, area.x1)
    y1 = min(DISPLAY_HEIGHT - 1, area.y1)

    full_width = x0 == 0 and x1 == DISPLAY_WIDTH - 1

    if full_width:
        # Fast path: full-width rows
        for y in range(y0, y1 + 1):
            for x in range(DISPLAY_WIDTH):
                matrix.SetPixel(x, y, 0, 0, 0)
    else:
        # Partial-width region
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                matrix.SetPixel(x, y, 0, 0, 0)
