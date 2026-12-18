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

Current layout (optimised for 40% taller morph digits):
  - Header (weather + temp/hum): rows 0..12  (13px)
  - Gap:                          row 13     (1px)
  - Time band:                    rows 14..34 (21px, segH=9)
  - Gap:                          row 35     (1px)
  - Date band:                    rows 36..51 (16px)
  - Notification band:            rows 52..63 (12px)

Note on descender safety:
  - Header   (6x10, descent=2): baseline=9, bottom=11, fits 0..12 ✓
  - Time     (segH=9, custom):  segment A at row 14, segment D at row 34 ✓
  - Date     (7x13, descent=2): baseline=50, bottom=52 — reaches row 51 edge;
    no clipping for "%d-%m-%Y" (numbers only). Text with g/j/p/q/y clips 1px.
  - Notif    (6x10, descent=2): baseline=61, bottom=63, fits 52..63 ✓
"""

# Time band (main clock) → rows 14..34 (3px taller for segH=9 digits)
TIME_AREA = Area(
    x0=INNER_X0,              # 0
    y0=14,
    width=INNER_WIDTH,        # 128 → x 0..127
    height=21,                # y 14..34
)

# Time cleaning band (includes 1px buffer below TIME_AREA for stroke bleed)
TIME_CLEAN_AREA = Area(
    x0=INNER_X0,
    y0=TIME_AREA.y0,
    width=INNER_WIDTH,
    height=TIME_AREA.height + 1,  # y 14..35
)

# Date band → rows 36..51 (shifted down 2px to make room for taller time)
DATE_AREA = Area(
    x0=INNER_X0,              # 0
    y0=36,
    width=INNER_WIDTH,        # 128 → x 0..127
    height=16,                # y 36..51
)

# Notification band (bottom inner band) → rows 52..63 (12px, removed gap row)
# With 6x10 font (descent=2): baseline=61, bottom=63 — 1px breathing room at top.
NOTIF_AREA = Area(
    x0=INNER_X0,              # 0
    y0=52,
    width=INNER_WIDTH,        # 128 → x 0..127
    height=12,                # y 52..63
)


class MatrixLike(Protocol):
    """Protocol for the subset of the RGB matrix API we need here.

    This allows clear_rect to be type-checked without importing rgbmatrix.
    """

    def SetPixel(self, x: int, y: int, r: int, g: int, b: int) -> None:  # pragma: no cover - external API
        ...


def fill_rect(matrix: MatrixLike, area: Area, r: int = 0, g: int = 0, b: int = 0) -> None:
    """Fill the given rectangle on the matrix with a solid RGB color.

    Args:
        matrix: The LED matrix instance.
        area: Rectangle area to fill.
        r: Red component (0-255). Default 0.
        g: Green component (0-255). Default 0.
        b: Blue component (0-255). Default 0.

    The area is clamped to physical display bounds (0,0 to 127,63).

    Optimisation: when the area spans the full display width, a tighter
    inner loop is used for slightly better performance.
    """
    x0 = max(0, area.x0)
    y0 = max(0, area.y0)
    x1 = min(DISPLAY_WIDTH - 1, area.x1)
    y1 = min(DISPLAY_HEIGHT - 1, area.y1)

    full_width = x0 == 0 and x1 == DISPLAY_WIDTH - 1

    if full_width:
        for y in range(y0, y1 + 1):
            for x in range(DISPLAY_WIDTH):
                matrix.SetPixel(x, y, r, g, b)
    else:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                matrix.SetPixel(x, y, r, g, b)


def clear_rect(matrix: MatrixLike, area: Area) -> None:
    """Clear exactly the given rectangle on the matrix to black.

    This is a convenience wrapper around ``fill_rect(matrix, area)``.

    This function intentionally does **not** apply any padding beyond the
    defined Area. If padding is needed, the caller should create a slightly
    larger Area explicitly.
    """
    fill_rect(matrix, area, 0, 0, 0)
