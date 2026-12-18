"""
Exact MorphingClockQ Digit port
Faithful to Digit.h / Digit.cpp with per-digit-target morph functions
STEP-BASED animation (non-blocking — one step per frame)
Optional stroke width: 1, 2, 3
"""

import time
from rgbmatrix import graphics
from ...core.layout import TIME_AREA

# ----------------------------
# Segment IDs (Arduino exact)
# ----------------------------
sA, sB, sC, sD, sE, sF, sG = range(7)

segH = 9    # height (segments) — fills TIME_AREA rows 14-34 (21px)
segW = 8    # width (segments) — 1px less than height, fits 128px width

digitBits = [
    0b11111100,  # 0
    0b01100000,  # 1
    0b11011010,  # 2
    0b11110010,  # 3
    0b01100110,  # 4
    0b10110110,  # 5
    0b10111110,  # 6
    0b11100000,  # 7
    0b11111110,  # 8
    0b11110110,  # 9
]

# Segment map for cleanup
DIGIT_SEGMENTS = {
    0: [sA, sB, sC, sD, sE, sF],
    1: [sB, sC],
    2: [sA, sB, sG, sE, sD],
    3: [sA, sB, sC, sD, sG],
    4: [sF, sG, sB, sC],
    5: [sA, sF, sG, sC, sD],
    6: [sA, sF, sG, sC, sD, sE],
    7: [sA, sB, sC],
    8: [sA, sB, sC, sD, sE, sF, sG],
    9: [sA, sB, sC, sD, sF, sG],
}

# Maximum stroke padding for clearing (1px covers stroke=3 expansion)
# _px stroke=3: range(-1,2) = [-1,0,1] → 1px on each side
# So 1px padding is sufficient; larger values would clear into adjacent bands.
MAX_STROKE = 1


class MorphingClock:
    """Manages a set of morphing digits for displaying time."""

    def __init__(self, width, height, stroke_width=1, anim_speed=0.003, flash_enabled=True):
        self.width = width
        self.height = height
        self.stroke_width = stroke_width
        self.anim_speed = anim_speed      # Seconds per frame (lower = faster)
        self.flash_enabled = flash_enabled  # Brief white flash at morph start
        self.flash_color = graphics.Color(255, 255, 255)  # Flash color (bright white)
        self.digits = []
        self._create_digits()
        self._last_morph_time = 0.0  # Timestamp of the last morph step advance
        # Colour for colons when per-digit colours are active (rainbow mode);
        # falls back to the base ``color`` passed to ``draw()`` when not set.
        self._colon_color = None

    def _create_digits(self):
        """Create the morphing digits in the correct positions.

        The digits are horizontally centered within TIME_AREA and vertically
        anchored so they always live inside the TIME band (y 14..34).
        """
        stroke = self.stroke_width

        # Keep the overall time width similar for all stroke widths by
        # only modestly increasing the digit width and keeping gaps fixed.
        # Base geometry: DIGIT_W = segW + 2 (horizontal span from x=0 to x=segW+1)
        NORMAL_GAP = 7  # fixed gap between digit groups
        UNIT_GAP = 4    # fixed gap within HH, MM, SS

        # For thicker strokes, increase logical width to account for _px
        # stroke expansion: stroke=1 -> +0, stroke=2 -> +1, stroke=3 -> +2
        extra_w = max(0, stroke - 1)
        DIGIT_W = (segW + 2) + extra_w

        # Vertically, anchor the baseline inside TIME_AREA. The MorphingClock
        # segments are defined relative to "y" as a baseline, so we choose the
        # bottom of the TIME band for maximum room.
        # For stroke=3, shift baseline up 1px to prevent bottom segment (D)
        # from extending below TIME_AREA due to _px stroke expansion.
        baseline_shift = stroke // 3  # stroke=3→1, others→0
        y = TIME_AREA.y1 - baseline_shift

        # Calculate total width with conditional gaps
        # Gaps between digits: S1-S10, S10-M1, M1-M10, M10-H1, H1-H10
        # S1-S10: UNIT_GAP, S10-M1: NORMAL_GAP, M1-M10: UNIT_GAP, M10-H1: NORMAL_GAP, H1-H10: UNIT_GAP
        gaps = [UNIT_GAP, NORMAL_GAP, UNIT_GAP, NORMAL_GAP, UNIT_GAP]
        total_width = 6 * DIGIT_W + sum(gaps)
        # Center horizontally within TIME_AREA instead of full display width
        start_x = TIME_AREA.x0 + (TIME_AREA.width - total_width) // 2

        # Start from the rightmost digit (seconds ones)
        x = start_x + total_width - DIGIT_W

        self.digits = []
        for i in range(6):
            self.digits.append(
                Digit(None, 0, x, y, None, stroke=stroke)
            )
            if i < 5:
                x -= DIGIT_W + gaps[i]

        # === Colon placement (EXACT) ===
        y_center = y - (segH + 1)

        # HH:MM
        h1_right = self.digits[4].x + DIGIT_W
        self.colon1 = Colon(
            None,
            x=h1_right + (NORMAL_GAP - stroke) // 2,
            y_center=y_center,
            color=None,
            stroke=stroke,
        )

        # MM:SS
        m1_right = self.digits[2].x + DIGIT_W
        self.colon2 = Colon(
            None,
            x=m1_right + (NORMAL_GAP - stroke) // 2,
            y_center=y_center,
            color=None,
            stroke=stroke,
        )

    def set_time(self, time_str, matrix, color):
        """Set the time for the morphing digits (non-blocking)."""
        digits = [c for c in time_str if c.isdigit()]
        if len(digits) == 6:
            h10, h1, m10, m1, s10, s1 = digits
            mapped = [s1, s10, m1, m10, h1, h10]

            for digit, char in zip(self.digits, mapped, strict=False):
                digit.m = matrix
                digit.color = color
                digit.flash_enabled = self.flash_enabled
                digit.flash_color = self.flash_color
                val = int(char)
                if val != digit.Value() and not digit.is_morphing():
                    # Start the morph animation (step-based, no sleep)
                    # Flash is handled by morph_tick() step=-1 — one frame only
                    digit.Morph(val)

    def update(self):
        """Advance all active morphs by one step (called each frame).

        Respects ``anim_speed``: waits at least ``anim_speed`` seconds
        between morph steps so the speed slider actually controls how fast
        the animation plays.
        """
        now = time.time()
        if now - self._last_morph_time < self.anim_speed:
            return  # Not enough time has passed since the last step
        self._last_morph_time = now

        for digit in self.digits:
            digit.morph_tick()

    def draw(self, matrix, color):
        """Draw the morphing digits and colons.

        Non-morphing digits are drawn via ``digit.Draw()``.
        Morphing digits are NOT drawn here — the step-based morph
        functions handle all their pixel drawing one frame at a time.
        Calling ``digit.Draw()`` on a morphing digit would overwrite
        the morph progress with the old digit value.
        """
        for digit in self.digits:
            if not digit.is_morphing():
                digit.Draw()

        # Draw colons — use rainbow colour when per-digit colours are active
        colon_color = self._colon_color or color
        self.colon1.matrix = matrix
        self.colon1.color = colon_color
        self.colon2.matrix = matrix
        self.colon2.color = colon_color
        self.colon1.draw()
        self.colon2.draw()

    def set_stroke_width(self, width):
        """Update the stroke width and recompute digit layout.

        Clears old digit/colon pixels from the matrix before recreating,
        because DIGIT_W changes with stroke width, shifting all digit
        positions. Without cleanup the old pixels remain as artifacts.
        """
        self.stroke_width = max(1, min(3, width))

        # Clear old digit pixels before recreating at new positions
        for d in self.digits:
            if d.m is not None:
                d.clear_digit_area()

        # Clear old colon pixels
        black = graphics.Color(0, 0, 0)
        for c in (self.colon1, self.colon2):
            if c.matrix is not None:
                saved_color = c.color
                c.color = black
                c.draw()
                c.color = saved_color

        self._create_digits()

    def set_per_digit_colors(self, colors: list):
        """Set a different colour for each digit (animated / rainbow mode).

        Also sets the colon colour from the middle digit so the colons
        participate in the rainbow cycle rather than staying at the base
        solid colour.

        Args:
            colors: List of 6 ``graphics.Color`` objects, one per digit,
                    in right-to-left order (S1, S10, M1, M10, H1, H10).
        """
        for i, digit in enumerate(self.digits):
            if i < len(colors):
                digit.color = colors[i]
        if colors:
            # Use the middle digit's colour (index 2 = M10, near centre)
            self._colon_color = colors[len(colors) // 2]

    def set_anim_speed(self, speed: float):
        """Update the animation frame delay for morphing."""
        self.anim_speed = max(0.001, min(0.1, speed))
        for digit in self.digits:
            digit.anim = self.anim_speed

    def set_flash_enabled(self, enabled: bool):
        """Enable or disable the brief white flash at morph start."""
        self.flash_enabled = enabled

    def set_flash_color(self, color):
        """Set the flash color used at morph start."""
        self.flash_color = color

    def opening_animation(self, matrix, color, per_digit_colors=None):
        """Startup animation: morph all digits from 00:00:00 to current time.

        Args:
            matrix: RGB matrix to draw on.
            color: Base colour for digits (used when ``per_digit_colors`` is
                   not provided).
            per_digit_colors: Optional list of 6 ``graphics.Color`` objects
                              for rainbow / animated mode.
        """
        from datetime import datetime
        from .formatters import format_time

        # Attach matrix/color and reset all digits to 0
        for i, digit in enumerate(self.digits):
            digit.m = matrix
            digit.color = per_digit_colors[i] if (per_digit_colors and i < len(per_digit_colors)) else color
            digit.flash_enabled = False  # No flash during opening sweep
            digit.clear_digit_area()
            digit.draw_static_digit(0)

        # Also draw colons during opening animation
        colon_color = per_digit_colors[len(per_digit_colors) // 2] if per_digit_colors else color
        self.colon1.matrix = matrix
        self.colon1.color = colon_color
        self.colon2.matrix = matrix
        self.colon2.color = colon_color
        self.colon1.draw()
        self.colon2.draw()

        # Get current time as HHMMSS digits
        now = datetime.now()
        time_str = format_time(now, show_seconds=True, use_24h=True)
        digits = [c for c in time_str if c.isdigit()]
        if len(digits) != 6:
            return

        h10, h1, m10, m1, s10, s1 = digits
        target_values = [int(h10), int(h1), int(m10), int(m1), int(s10), int(s1)]

        # self.digits is ordered from rightmost (S1) to leftmost (H10).
        digit_indices = [5, 4, 3, 2, 1, 0]  # H10, H1, M10, M1, S10, S1

        currents = [0] * 6

        # Save flash_enabled state, disable it for opening sweep
        saved_flash = self.flash_enabled
        self.flash_enabled = False

        # Step all digits up together until each reaches its target
        while True:
            any_step = False
            for i in range(6):
                target = target_values[i]
                if currents[i] < target:
                    currents[i] += 1
                    d = self.digits[digit_indices[i]]
                    d.Morph(currents[i])
                    any_step = True
            if not any_step:
                break
            # In opening animation, run full morphs (blocking is OK here)
            # since nothing else needs updating during startup
            while any(d.is_morphing() for d in self.digits):
                for d in self.digits:
                    d.morph_tick()
                time.sleep(self.anim_speed)

        # Restore flash setting
        self.flash_enabled = saved_flash

        # Final cleanup to ensure exact target masks
        for i in range(6):
            target = target_values[i]
            d = self.digits[digit_indices[i]]
            d.draw_static_digit(target)

        # Small pause before handing over to normal rendering
        time.sleep(0.15)


class Colon:
    """Draws two dots for colons between HH:MM:SS."""

    def __init__(self, matrix, x, y_center, color, stroke=1):
        self.matrix = matrix
        self.x = x
        self.yc = y_center
        self.color = color
        self.stroke = max(1, stroke)

    def draw_dot(self, x, y):
        """Draw a single dot with stroke width support."""
        start = -((self.stroke - 1) // 2)
        for dx in range(start, self.stroke + start):
            for dy in range(start, self.stroke + start):
                self.matrix.SetPixel(
                    x + dx,
                    y + dy,
                    self.color.red,
                    self.color.green,
                    self.color.blue,
                )

    def draw(self):
        """Draw the two dots for the colon."""
        # EXACT MorphingClockQ vertical alignment
        top = self.yc + (segH // 2)
        bottom = self.yc - (segH // 2)

        self.draw_dot(self.x, top)
        self.draw_dot(self.x, bottom)


# ----------------------------
# Digit (EXACT behavior)
# ----------------------------
class Digit:
    def __init__(self, matrix, value, x, y, color, stroke=1, anim_speed=0.005):
        self.m = matrix
        self.v = value
        self.x = x
        self.y = y
        self.color = color
        self.stroke_width = max(1, stroke)
        self.anim = anim_speed
        self.black = graphics.Color(0, 0, 0)
        # Flash state (set by MorphingClock.set_time before Morph is called)
        self.flash_enabled = True
        self.flash_color = graphics.Color(255, 255, 255)
        # Per-digit morph state
        self._morph = None  # {'target': int, 'old_value': int, 'step': int}

    def is_morphing(self):
        """Return True if this digit is currently animating a morph."""
        return self._morph is not None

    # ------------------------------------------------------------------ #

    def clear_digit_area(self):
        """
        Clear the entire digit area using stroke-expanded _px.

        Must use _px (not single-pixel clear) because morph step
        functions draw with stroke expansion (e.g. _px(-1, y, color)
        with stroke=3 draws at x = self.x-2, self.x-1, self.x).
        A single-pixel clear would only erase the center pixel,
        leaving stroke-expanded pixels at the boundary as leftovers.
        """
        min_x = -MAX_STROKE
        max_x = segW + 2 + MAX_STROKE
        min_y = -MAX_STROKE
        max_y = segH * 2 + 2 + MAX_STROKE

        for px in range(min_x, max_x + 1):
            for py in range(min_y, max_y + 1):
                self._px(px, py, self.black)

    # ----------------------------
    # Low-level drawing
    # ----------------------------
    def _px(self, x, y, c):
        """Draw a pixel with stroke width support.

        Stroke expansion is centered on the coordinate:
        - stroke=1: range(0,1) = [0]              → exact center
        - stroke=2: range(0,2) = [0,1]            → right-of-center
        - stroke=3: range(-1,2) = [-1,0,1]        → exact center

        The formula for the expansion start is: start = -(stroke-1)//2
        This ensures symmetric expansion for odd strokes and right-leaning
        expansion for even strokes (which inherently cannot be perfectly
        centered on integer pixels).
        """
        start = -((self.stroke_width - 1) // 2)
        for dx in range(start, self.stroke_width + start):
            for dy in range(start, self.stroke_width + start):
                self.m.SetPixel(
                    self.x + x + dx,
                    self.y - y + dy,
                    c.red, c.green, c.blue
                )

    def _line(self, x0, y0, x1, y1, c):
        """Draw a line with stroke width support."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self._px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    # ----------------------------
    # Segment geometry (EXACT)
    # ----------------------------
    def _seg(self, s, c):
        if s == sA:
            self._line(1, segH*2+2, segW, segH*2+2, c)
        elif s == sB:
            # For stroke>1, clip bottom pixel (y=11) to prevent expansion
            # bleeding into G area (y=10).  Expansion of y=12 fills the gap.
            if self.stroke_width > 1:
                self._line(segW+1, segH*2+1, segW+1, segH+3, c)
            else:
                self._line(segW+1, segH*2+1, segW+1, segH+2, c)
        elif s == sC:
            # For stroke>1, clip bottom pixel (y=1) to prevent expansion
            # bleeding into D area (y=0).  Expansion of y=2 fills the gap.
            if self.stroke_width > 1:
                self._line(segW+1, 2, segW+1, segH, c)
            else:
                self._line(segW+1, 1, segW+1, segH, c)
        elif s == sD:
            self._line(1, 0, segW, 0, c)
        elif s == sE:
            # For stroke>1, clip bottom pixel (y=1) to prevent expansion
            # bleeding into D area (y=0).  Expansion of y=2 fills the gap.
            if self.stroke_width > 1:
                self._line(0, 2, 0, segH, c)
            else:
                self._line(0, 1, 0, segH, c)
        elif s == sF:
            # For stroke>1, clip bottom pixel (y=11) to prevent expansion
            # bleeding into G area (y=10).  Expansion of y=12 fills the gap.
            if self.stroke_width > 1:
                self._line(0, segH*2+1, 0, segH+3, c)
            else:
                self._line(0, segH*2+1, 0, segH+2, c)
        elif s == sG:
            self._line(1, segH+1, segW, segH+1, c)

    # ----------------------------
    # Public API (Arduino-like)
    # ----------------------------
    def Value(self):
        return self.v

    def SetColor(self, c):
        self.color = c

    def Draw(self, value=None):
        if value is None:
            value = self.v
        mask = digitBits[value]
        for i, s in enumerate([sA, sB, sC, sD, sE, sF, sG]):
            if mask & (1 << (7 - i)):
                self._seg(s, self.color)
        self.v = value

    def draw_static_digit(self, value):
        """Draw the final digit mask to clear any leftover pixels."""
        self.clear_digit_area()
        for s in DIGIT_SEGMENTS[value]:
            self._seg(s, self.color)
        self.v = value

    # ------------------------------------------------------------------
    # Per-digit-target morph functions (EXACT MorphingClockQ)
    # ------------------------------------------------------------------
    # Each _step_morph_to_X(step) executes ONE iteration of the original
    # C++ loop — drawing and erasing pixels incrementally.  This is called
    # once per frame, so the animation is non-blocking.
    #
    # Coordinate system:
    #   x=0.left .. segW+1.right
    #   y=0.bottom, y=(segH*2+2).top, y=(segH+1).middle
    #
    # GHOST SEGMENTS:
    # With stroke=2 or stroke=3, segments from the old digit that are
    # neither in the target digit nor animated by the morph function
    # remain visible throughout the animation ("ghost segments").
    # These only disappear when draw_static_digit() fires at morph end,
    # causing a "pending pixel pop."
    #
    # The _TOUCHED dict below lists which segments each morph function
    # actively touches (sweeps, draws pixels on, or erases).
    # In Morph(), we pre-erase: old_segments - touched - target_segments
    # ------------------------------------------------------------------

    # Segments each morph function actively animates (sweeps, draws, or erases)
    _TOUCHED = {
        0: {sA, sB, sC, sD, sE, sF, sG},  # all — B→F, E→C sweeps, draws A/D, erases G
        1: {sA, sB, sC, sD, sE, sF, sG},  # all — E→C, F→B sweeps, erases A/G/D
        2: {sA, sC, sD, sE, sG},          # C→E sweep, A/G/D pixels
        3: {sC, sE},                       # E→C sweep
        4: {sA, sD, sF},                   # erase A/D, draw F
        5: {sA, sB, sD},                   # erase B, draw A/D
        6: {sB, sC, sE, sF},      # C→E sweep, B/F progressive
        7: {sB, sC, sD, sE, sF, sG},      # E→C, F→B sweeps, erase D/G
        8: {sB, sC, sD, sE, sF, sG},      # B→F, C→E sweeps, draw D/G
        9: {sC, sE},                       # E→C sweep
    }

    # Segments that each morph function builds progressively (growing/erasing
    # over multiple steps).  These must be excluded from _redraw_common_segments
    # so the partial build isn't overwritten by a full-segment redraw.
    _BUILDING = {
        2: {sA, sG, sD},           # morph2: progressively builds A, G, D
        4: {sB},                     # morph4: progressively builds B (for 5→4)
        5: {sA, sD, sE},            # morph5: builds A, D, erases E
        6: {sF, sB},                 # morph6: F build + B erase via _px; C→E sweep handles E/C
        8: {sD, sG},                # morph8: progressively builds D, G
    }

    @staticmethod
    def _max_steps(target):
        """Return the number of steps in the morph animation for a target digit."""
        if target in (1, 7, 9):
            return segW + 2      # 10 steps
        if target in (4, 5):
            return segW           # 8 steps
        return segW + 1           # 9 steps (0, 2, 3, 6, 8)

    def Morph(self, new_value):
        """Start a per-digit morph toward new_value (EXACT MorphingClockQ).

        Before starting the morph, pre-erase any "ghost" segments — segments
        from the old digit that are NOT in the target digit AND NOT animated
        by the morph function.  These would otherwise remain visible throughout
        the morph for stroke=2/3 and only pop away at draw_static_digit().

        The flash is drawn by morph_tick() step=-1 so it lasts exactly one
        frame (instead of persisting across the entire morph).  Step=0 erases
        the flash and restores the old digit before the first morph sweep.
        """
        if new_value == self.v:
            return

        # Pre-erase ghost segments for stroke > 1
        if self.stroke_width > 1:
            old = set(DIGIT_SEGMENTS[self.v])
            target = set(DIGIT_SEGMENTS[new_value])
            touched = self._TOUCHED.get(new_value, set())
            for s in old - touched - target:
                self._seg(s, self.black)

        self._morph = {
            'target': new_value,
            'old_value': self.v,
            'step': -1 if self.flash_enabled else 0,
        }

    def _redraw_common_segments(self, old_val, target, exclude=None):
        """Redraw segments that are present in BOTH the old and target digit.

        With stroke width > 1, morph sweep lines extend 1px beyond their
        endpoints due to stroke expansion. This causes the vertical sweep
        at y=1..segH to overlap with horizontal segments at y=0 (segment D)
        and y=segH+1 (segment G). The erase part of each sweep step can
        eat into these anchor segments, causing them to lose pixels.

        By redrawing common segments after every morph step, we restore
        any pixels that were incorrectly erased by stroke expansion overlap
        while leaving the transitioning segments (E→C, etc.) untouched.

        ``exclude``: an optional set of segment IDs to skip (used for
        progressively-built segments so the partial build isn't overwritten).

        POST-RESTORE CLEANUP:
        After restoring common segments via _seg(), stroke expansion of
        vertical segments (C, E at y=1; B, F at y=11) can bleed into
        horizontal segment areas (y=0 for D, y=10 for G) even though
        those horizontal segments are NOT in the target digit.

        This is most visible in morphs TO digits that lack D and/or G
        (e.g. target=1 or target=7).  The vertical common segment C
        has _px(segW+1, 1, color) with stroke=2 → SetPixel at y=self.y
        (digit y=0, D's area).  If D is not in the target, this pixel
        persists as a visible "bottom line" throughout the morph.

        We clean up these diffusion pixels here so no stroke expansion
        bleeds into segments absent from the target digit.
        """
        if self.stroke_width <= 1:
            return  # No stroke expansion overlap for 1px
        common = set(DIGIT_SEGMENTS[old_val]) & set(DIGIT_SEGMENTS[target])
        if exclude:
            common -= exclude

        # ---- Clipped segment drawing: prevent expansion at the source ----
        # When a vertical segment's stroke expansion would bleed into a
        # horizontal segment area that is NOT in the target digit, we draw
        # the segment one pixel shorter at that boundary.  The boundary
        # pixel at y=1 (for C/E adjacent to D) or y=segH+2 (for B/F adjacent
        # to G) is already on the display from the old digit or the sweep,
        # so skipping it avoids creating expansion artifacts at y=0 or y=10.
        target_set = set(DIGIT_SEGMENTS[target])
        has_D = sD in target_set
        has_G = sG in target_set

        for s in common:
            if s == sC and not has_D:
                # C at x=segW+1, y=1..segH.  Skip y=1 — its stroke expansion
                # would create y=0 pixels.  The pixel at y=1 is already on
                # the display from the old digit or the sweep.
                self._line(segW + 1, 2, segW + 1, segH, self.color)
            elif s == sE and not has_D:
                # E at x=0, y=1..segH.  Skip y=1.
                self._line(0, 2, 0, segH, self.color)
            elif s == sB and not has_G:
                # B at x=segW+1, y=segH+2..segH*2+1.  Skip y=segH+2 (=11).
                self._line(segW + 1, segH + 3, segW + 1, segH * 2 + 1, self.color)
            elif s == sF and not has_G:
                # F at x=0, y=segH+2..segH*2+1.  Skip y=segH+2 (=11).
                self._line(0, segH + 3, 0, segH * 2 + 1, self.color)
            else:
                self._seg(s, self.color)

    def morph_tick(self):
        """Advance the active morph by one step.

        Returns True while the morph is still active, False when done.
        """
        if self._morph is None:
            return False

        m = self._morph
        target = m['target']
        step = m['step']
        old_val = m['old_value']

        # --- Flash frame: draw target digit in flash color for ONE frame ---
        if step == -1:
            if self.flash_enabled:
                for s in DIGIT_SEGMENTS[target]:
                    self._seg(s, self.flash_color)
            m['step'] = 0
            return True

        # --- Erase flash before first morph step ---
        # Clear any remaining flash pixels and restore the old digit so the
        # morph doesn't look white/grey throughout the animation.
        if step == 0 and self.flash_enabled:
            self.clear_digit_area()
            for s in DIGIT_SEGMENTS[old_val]:
                self._seg(s, self.color)

        # Dispatch one iteration of the per-digit morph function
        if target == 0:
            self._step_morph_to_0(step, old_val)
        elif target == 1:
            self._step_morph_to_1(step)
        elif target == 2:
            self._step_morph_to_2(step)
        elif target == 3:
            self._step_morph_to_3(step)
        elif target == 4:
            self._step_morph_to_4(step)
        elif target == 5:
            self._step_morph_to_5(step)
        elif target == 6:
            self._step_morph_to_6(step)
        elif target == 7:
            self._step_morph_to_7(step)
        elif target == 8:
            self._step_morph_to_8(step)
        elif target == 9:
            self._step_morph_to_9(step)

        # Redraw common segments to fix stroke expansion artifacts
        # (where the vertical sweep overlaps horizontal segments at y=0 / y=segH+1)
        # Exclude progressively-built segments so they aren't overwritten.
        self._redraw_common_segments(old_val, target,
                                     exclude=self._BUILDING.get(target))

        m['step'] += 1
        if m['step'] >= self._max_steps(target):
            self.draw_static_digit(target)
            self._morph = None
            return False
        return True

    # ================================================================
    # STEP-BASED MORPH: TICK FUNCTIONS (one iteration per frame)
    # ================================================================
    # Each function executes the body of the original for-loop for ONE
    # iteration i = step.  Multiple independent conditions in Morph0
    # are preserved as separate if-blocks (not elif) matching the C++.

    def _step_morph_to_2(self, step):
        """One step of morphing TO digit 2 (sweep C→E, build A/G/D)."""
        i = step
        # segW=8, step 0..8 inclusive
        if i < segW:
            # Progressively build horizontal segments A, G, D right→left
            self._line(segW - i, segH * 2 + 2, segW, segH * 2 + 2, self.color)  # A
            self._line(segW - i, segH + 1, segW, segH + 1, self.color)          # G
            self._line(segW - i, 0, segW, 0, self.color)                         # D
        self._line(segW - i + self.stroke_width, 1,
                   segW - i + self.stroke_width, segH, self.black)  # erase B/C
        self._line(segW - i, 1, segW - i, segH, self.color)         # draw C→E

    def _step_morph_to_3(self, step):
        """One step of morphing TO digit 3 (sweep E→C)."""
        i = step
        self._line(i - (self.stroke_width - 1), 1,
                   i - (self.stroke_width - 1), segH, self.black)  # erase E
        self._line(1 + i, 1, 1 + i, segH, self.color)              # draw C

    def _step_morph_to_4(self, step):
        """One step of morphing TO digit 4 (erase A/D, draw F/B)."""
        i = step
        # Only runs segW steps: i=0..segW-1
        self._px(segW - i, segH * 2 + 2, self.black)         # erase A (right→left)
        self._px(0, segH * 2 + 1 - i, self.color)             # draw F (top→bottom)
        self._px(1 + i, 0, self.black)                        # erase D (left→right)
        # Build B (top-right vertical) top→bottom
        # B is target-only for transitions like 5→4
        self._px(segW + 1, segH * 2 + 1 - i, self.color)

    def _step_morph_to_5(self, step):
        """One step of morphing TO digit 5 (build A/D, erase B/E)."""
        i = step
        # Only runs segW steps: i=0..segW-1
        self._px(segW + 1, segH + 2 + i, self.black)          # erase B (top-down)
        # Progressively build horizontal segments A, D right→left
        self._line(segW - i, segH * 2 + 2, segW, segH * 2 + 2, self.color)  # A
        self._line(segW - i, 0, segW, 0, self.color)                         # D
        # Progressively erase E (bottom-left vertical) top→bottom
        # E = x=0, y=1..segH — erase from y=segH down to y=1
        self._px(0, segH - i, self.black)

    def _step_morph_to_6(self, step):
        """One step of morphing TO digit 6 (sweep C→E, build F, erase B).

        The C→E sweep (bottom verticals sliding left) IS the characteristic
        MorphingClockQ animation the user wants.  _redraw_common_segments
        restores common segments so C (when common) stays visible throughout.

        NOTE: The erase position is ``segW - i + stroke_width`` instead of
        the original ``segW - i + 1`` because with stroke=2 the right-leaning
        expansion [0,1] causes the erase at x+1 to overlap the current draw
        by 1px, eating the right pixel of the sweep block.  The +stroke_width
        shift pushes the erase far enough right to avoid clipping the block.
        """
        i = step
        # Original C→E sweep: right vertical slides left → becomes E
        self._line(segW - i, 1, segW - i, segH, self.color)
        if i > 0:
            # Erase at stroke_width positions right of draw to avoid clipping
            # the current step's block (stroke=2: [0,1] expansion overlaps)
            self._line(segW - i + self.stroke_width, 1,
                       segW - i + self.stroke_width, segH, self.black)
        # Build F (top-left vertical) top→bottom — prevents pop for transitions
        # where F is target-only (e.g. 2→6, 3→6).
        self._px(0, segH * 2 + 1 - i, self.color)
        # Erase B (top-right vertical) top→bottom — prevents pop for transitions
        # where B is source-only (e.g. 0→6, 2→6, 3→6, 7→6, 8→6, 9→6).
        self._px(segW + 1, segH * 2 + 1 - i, self.black)

    def _step_morph_to_7(self, step):
        """One step of morphing TO digit 7 (sweep E/F, erase A/G/D)."""
        i = step
        # Move E left → right
        self._line(i - self.stroke_width, 1,
                   i - self.stroke_width, segH, self.black)
        self._line(i, 1, i, segH, self.color)
        # Move F left → right
        self._line(i - self.stroke_width, segH * 2 + 1,
                   i - self.stroke_width, segH + 2, self.black)
        self._line(i, segH * 2 + 1, i, segH + 2, self.color)
        # Erase D and G — matches original C++ Morph7 which only erases
        # D (y=0) and G (y=10), NOT A.  A is in the target digit (7 has
        # {A,B,C}) so it stays visible via _redraw_common_segments.
        # The cleanup at [1+i] is extended to [stroke_width+i] to cover
        # x-expansion (D at x=8→9), and the dy loop covers y-expansion
        # (D at y=0→row 35) which SetPixel at y alone could not reach.
        hs = -((self.stroke_width - 1) // 2)
        for dy in range(hs, self.stroke_width + hs):
            for hdx in range(hs, self.stroke_width + hs):
                self.m.SetPixel(self.x + i + hdx, self.y - 0 + dy, 0, 0, 0)              # D
                self.m.SetPixel(self.x + i + hdx, self.y - (segH + 1) + dy, 0, 0, 0)     # G
                self.m.SetPixel(self.x + self.stroke_width + i + hdx, self.y - 0 + dy, 0, 0, 0)              # D
                self.m.SetPixel(self.x + self.stroke_width + i + hdx, self.y - (segH + 1) + dy, 0, 0, 0)     # G

    def _step_morph_to_8(self, step):
        """One step of morphing TO digit 8 (sweep B→F, C→E, build D/G)."""
        i = step
        # Move B right → left (sweep to F)
        self._line(segW - i, segH * 2 + 1, segW - i, segH + 2, self.color)
        if i > 0:
            self._line(segW - i + self.stroke_width, segH * 2 + 1,
                       segW - i + self.stroke_width, segH + 2, self.black)
        # Move C right → left (sweep to E)
        self._line(segW - i, 1, segW - i, segH, self.color)
        if i > 0:
            self._line(segW - i + self.stroke_width, 1,
                       segW - i + self.stroke_width, segH, self.black)
        # Gradually build D and G as growing horizontal lines
        if i < segW:
            self._line(segW - i, 0, segW, 0, self.color)                # D grows
            self._line(segW - i, segH + 1, segW, segH + 1, self.color)  # G grows

    def _step_morph_to_9(self, step):
        """One step of morphing TO digit 9 (sweep E→C)."""
        i = step
        # Move E left → right
        self._line(i - self.stroke_width, 1,
                   i - self.stroke_width, segH, self.black)
        self._line(i, 1, i, segH, self.color)

    def _step_morph_to_1(self, step):
        """One step of morphing TO digit 1 (sweep E/F, erase A/G/D)."""
        i = step
        # Move E left → right
        self._line(i - self.stroke_width, 1,
                   i - self.stroke_width, segH, self.black)
        self._line(i, 1, i, segH, self.color)
        # Move F left → right
        self._line(i - self.stroke_width, segH * 2 + 1,
                   i - self.stroke_width, segH + 2, self.black)
        self._line(i, segH * 2 + 1, i, segH + 2, self.color)
        # Erase A/G/D — the E→C sweep at y=1..9 and F→B sweep at y=11..19
        # create ghost pixels at y=10 (G), y=20 (A), y=0 (D) due to stroke
        # expansion for stroke>1.  The original _px(1+i) dot only cleans
        # [1+i]; we also need to clean the sweep ghost at [i].
        # Use horizontal-only SetPixel to avoid y-expansion damaging F/E.
        #
        # The cleanup at [1+i] is extended to [stroke_width+i] to account
        # for the x-direction stroke expansion (D at x=8→x=9 for stroke=2).
        # The dy loop covers y-direction stroke expansion (D at y=0→row 35
        # for stroke=2) which the original SetPixel at y only missed.
        hs = -((self.stroke_width - 1) // 2)
        for dy in range(hs, self.stroke_width + hs):
            for hdx in range(hs, self.stroke_width + hs):
                # Ghost cleanup at sweep position [i]
                self.m.SetPixel(self.x + i + hdx, self.y - (segH * 2 + 2) + dy, 0, 0, 0)  # A
                self.m.SetPixel(self.x + i + hdx, self.y - 0 + dy, 0, 0, 0)              # D
                self.m.SetPixel(self.x + i + hdx, self.y - (segH + 1) + dy, 0, 0, 0)     # G
                # Extended cleanup at [stroke_width+i]
                self.m.SetPixel(self.x + self.stroke_width + i + hdx, self.y - (segH * 2 + 2) + dy, 0, 0, 0)  # A
                self.m.SetPixel(self.x + self.stroke_width + i + hdx, self.y - 0 + dy, 0, 0, 0)              # D
                self.m.SetPixel(self.x + self.stroke_width + i + hdx, self.y - (segH + 1) + dy, 0, 0, 0)     # G

    def _step_morph_to_0(self, step, old_val):
        """One step of morphing TO digit 0 — handles transitions from any old digit.

        Multiple independent sub-transitions (from 1, 2, 3, 5, 9) are checked
        with separate if-blocks, exactly matching the original C++ Morph0().
        """
        i = step

        # --- From 1 to 0: slide B → F, E → C, draw A/D ---
        if old_val == 1:
            self._line(segW - i, segH * 2 + 1, segW - i, segH + 2, self.color)   # B→F
            if i > 0:
                self._line(segW - i + self.stroke_width, segH * 2 + 1,
                           segW - i + self.stroke_width, segH + 2, self.black)
            self._line(segW - i, 1, segW - i, segH, self.color)                   # E→C
            if i > 0:
                self._line(segW - i + self.stroke_width, 1,
                           segW - i + self.stroke_width, segH, self.black)
            if i < segW:
                self._px(segW - i, segH * 2 + 2, self.color)  # draw A
            if i < segW:
                self._px(segW - i, 0, self.color)              # draw D

        # --- From 2 to 0: slide B → F, G → C ---
        if old_val == 2:
            self._line(segW - i, segH * 2 + 1, segW - i, segH + 2, self.color)   # B→F
            if i > 0:
                self._line(segW - i + self.stroke_width, segH * 2 + 1,
                           segW - i + self.stroke_width, segH + 2, self.black)
            self._px(1 + i, segH + 1, self.black)                                 # erase G
            if i < segW:
                self._px(segW + 1, segH + 1 - i, self.color)                      # draw C

        # --- From 3 to 0: slide B → F, C → E, erase G ---
        if old_val == 3:
            self._line(segW - i, segH * 2 + 1, segW - i, segH + 2, self.color)   # B→F
            if i > 0:
                self._line(segW - i + self.stroke_width, segH * 2 + 1,
                           segW - i + self.stroke_width, segH + 2, self.black)
            self._line(segW - i, 1, segW - i, segH, self.color)                   # C→E
            if i > 0:
                self._line(segW - i + self.stroke_width, 1,
                           segW - i + self.stroke_width, segH, self.black)
            self._px(segW - i, segH + 1, self.black)                              # erase G

        # --- From 5 to 0: slide F → B ---
        if old_val == 5:
            if i < segW:
                if i > 0:
                    self._line(1 + i - (self.stroke_width - 1),
                               segH * 2 + 1,
                               1 + i - (self.stroke_width - 1),
                               segH + 2, self.black)
                self._line(2 + i, segH * 2 + 1, 2 + i, segH + 2, self.color)

        # --- From 5 or 9 to 0: G → E flow ---
        if old_val in (5, 9):
            if i < segW:
                self._px(segW - i, segH + 1, self.black)   # erase G
                self._px(0, segH - i, self.color)           # draw E
