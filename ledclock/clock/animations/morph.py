"""
Exact MorphingClockQ Digit port
Faithful to Digit.h / Digit.cpp
BLOCKING animation (Arduino-style)
Optional stroke width: 1, 2, 3
"""

import time
from rgbmatrix import graphics

# ----------------------------
# Segment IDs (Arduino exact)
# ----------------------------
sA, sB, sC, sD, sE, sF, sG = range(7)

segH = 6
segW = segH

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

# Maximum stroke width for clearing
MAX_STROKE = 3


class MorphingClock:
    """Manages a set of morphing digits for displaying time."""

    def __init__(self, width, height, stroke_width=1):
        self.width = width
        self.height = height
        self.stroke_width = stroke_width
        self.digits = []
        self._create_digits()

    def _create_digits(self):
        """Create the morphing digits in the correct positions."""
        stroke = self.stroke_width

        DIGIT_W = 8 + (stroke - 1) * 2
        NORMAL_GAP = 7 + (stroke - 1) * 2
        UNIT_GAP = 4 + (stroke - 1) * 2  # Gap within units (H10-H1, M10-M1, S10-S1)

        y = 35  # baseline (same visual height as Arduino)

        # Calculate total width with conditional gaps
        # Gaps between digits: S1-S10, S10-M1, M1-M10, M10-H1, H1-H10
        # S1-S10: UNIT_GAP, S10-M1: NORMAL_GAP, M1-M10: UNIT_GAP, M10-H1: NORMAL_GAP, H1-H10: UNIT_GAP
        gaps = [UNIT_GAP, NORMAL_GAP, UNIT_GAP, NORMAL_GAP, UNIT_GAP]
        total_width = 6 * DIGIT_W + sum(gaps)
        start_x = (self.width - total_width) // 2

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
        """Set the time for the morphing digits."""
        digits = [c for c in time_str if c.isdigit()]
        if len(digits) == 6:
            h10, h1, m10, m1, s10, s1 = digits
            mapped = [s1, s10, m1, m10, h1, h10]
            
            for digit, char in zip(self.digits, mapped, strict=False):
                digit.m = matrix
                digit.color = color
                val = int(char)
                if val != digit.Value():
                    digit.Morph(val)

    def update(self):
        """Update the morphing digits."""
        pass  # No additional update logic needed

    def draw(self, matrix, color):
        """Draw the morphing digits and colons."""
        for digit in self.digits:
            digit.Draw()
        
        # Draw colons
        self.colon1.matrix = matrix
        self.colon1.color = color
        self.colon2.matrix = matrix
        self.colon2.color = color
        self.colon1.draw()
        self.colon2.draw()

    def set_stroke_width(self, width):
        """Update the stroke width for all digits."""
        self.stroke_width = max(1, min(3, width))
        
        for digit in self.digits:
            digit.stroke_width = self.stroke_width
            digit.draw_static_digit(digit.Value())
        
        # Update colon stroke width if colons exist
        if hasattr(self, 'colon1') and hasattr(self, 'colon2'):
            self.colon1.stroke = self.stroke_width
            self.colon2.stroke = self.stroke_width
    
    def opening_animation(self, matrix, color):
        """
        Cool opening animation:
        - Bloom segments
        - Show 888888
        - Morph to current time
        """
        # Clear all digits
        for digit in self.digits:
            digit.m = matrix
            digit.color = color
            digit.clear_digit_area()

        segments = [sA, sB, sC, sD, sE, sF, sG]

        # Bloom all segments
        for s in segments:
            for digit in self.digits:
                digit._seg(s, color)
            time.sleep(0.08)

        # Hold full 888888
        time.sleep(0.4)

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
        half = self.stroke // 2
        for dx in range(-half, self.stroke - half):
            for dy in range(-half, self.stroke - half):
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
    def __init__(self, matrix, value, x, y, color, stroke=1, anim_speed=0.03):
        self.m = matrix
        self.v = value
        self.x = x
        self.y = y
        self.color = color
        self.stroke_width = max(1, stroke)
        self.anim = anim_speed
        self.black = graphics.Color(0, 0, 0)

    def _stroke_offsets(self):
        """Generate stroke offsets for segment drawing."""
        w = self.stroke_width
        half = w // 2
        if w % 2 == 1:
            return range(-half, half + 1)
        else:
            return range(-half, half)
    
    def _sweep_step(self):
        """Return sweep step size based on stroke width."""
        return self.stroke_width
    
    def _raw_px(self, x, y, c):
        """Draw a single raw pixel (NO stroke expansion).
        Wrapped in try/except to avoid SetPixel errors at the display edges.
        """
        try:
            self.m.SetPixel(
                self.x + x,
                self.y - y,
                c.red,
                c.green,
                c.blue,
            )
        except Exception:
            # swallow out-of-bounds / other SetPixel errors so clearing never crashes
            pass
    
    def clear_digit_area(self):
        """
        Clear the entire digit area using RAW pixels,
        sized to cover the maximum stroke footprint on both sides.
        """
        # ensure we clear enough area to cover MAX_STROKE on both left/right/top/bottom
        min_x = -MAX_STROKE
        max_x = segW + 2 + MAX_STROKE   # inclusive
        min_y = -MAX_STROKE
        max_y = segH * 2 + 2 + MAX_STROKE  # inclusive

        for px in range(min_x, max_x + 1):
            for py in range(min_y, max_y + 1):
                self._raw_px(px, py, self.black)

    # ----------------------------
    # Low-level drawing
    # ----------------------------
    def _px(self, x, y, c):
        """Draw a pixel with stroke width support."""
        h = self.stroke_width // 2
        for dx in range(-h, self.stroke_width - h):
            for dy in range(-h, self.stroke_width - h):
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
            self._line(segW+1, segH*2+1, segW+1, segH+2, c)
        elif s == sC:
            self._line(segW+1, 1, segW+1, segH, c)
        elif s == sD:
            self._line(1, 0, segW, 0, c)
        elif s == sE:
            self._line(0, 1, 0, segH, c)
        elif s == sF:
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
        # Clear the entire digit area using the maximum stroke footprint
        self.clear_digit_area()
        
        # Draw the segments for the final digit
        for s in DIGIT_SEGMENTS[value]:
            self._seg(s, self.color)
        
        self.v = value

    # ----------------------------
    # Morph dispatcher (EXACT)
    # ----------------------------
    def Morph(self, new_value):
        if new_value == self.v:
            return

        if new_value == 0:
            self.morph_to_0()
        elif new_value == 1:
            self.morph_to_1()
        elif new_value == 2:
            self.morph_to_2()
        elif new_value == 3:
            self.morph_to_3()
        elif new_value == 4:
            self.morph_to_4()
        elif new_value == 5:
            self.morph_to_5()
        elif new_value == 6:
            self.morph_to_6()
        elif new_value == 7:
            self.morph_to_7()
        elif new_value == 8:
            self.morph_to_8()
        elif new_value == 9:
            self.morph_to_9()

        self.v = new_value

    # ----------------------------
    # Generic fallback (rarely used)
    # ----------------------------
    def _generic_morph(self, nv):
        old = digitBits[self.v]
        new = digitBits[nv]
        for i, s in enumerate([sA, sB, sC, sD, sE, sF, sG]):
            bit = 1 << (7 - i)
            if old & bit and not new & bit:
                self._seg(s, self.black)
        time.sleep(self.anim)
        for i, s in enumerate([sA, sB, sC, sD, sE, sF, sG]):
            bit = 1 << (7 - i)
            if new & bit:
                self._seg(s, self.color)

    # ----------------------------
    # HARD-CODED MORPHS (EXACT)
    # These are what make MorphingClockQ special
    # ----------------------------
    def morph_to_1(self):
        half = self.stroke_width // 2
        for i in range(segW + 2):
            for b in range(-half, half + 1):
                self._line(i-1+b, 1, i-1+b, segH, self.black)
                self._line(i+b,   1, i+b,   segH, self.color)
                self._line(i-1+b, segH*2+1, i-1+b, segH+2, self.black)
                self._line(i+b,   segH*2+1, i+b,   segH+2, self.color)
                self._px(i+b, segH*2+2, self.black)
                self._px(i+b, 0, self.black)
                self._px(i+b, segH+1, self.black)
            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(1)

    def morph_to_2(self):
        half = self.stroke_width // 2
        for i in range(segW + 1):
            for b in range(-half, half + 1):
                self._px(segW - i + b, segH*2+2, self.color)
                self._px(segW - i + b, segH+1, self.color)
                self._px(segW - i + b, 0, self.color)
                
                self._line(
                    segW+1-i+b,
                    1,
                    segW+1-i+b,
                    segH,
                    self.black
                )
                self._line(
                    segW-i+b,
                    1,
                    segW-i+b,
                    segH,
                    self.color
                )
            
            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(2)

    def morph_to_3(self):
        half = self.stroke_width // 2
        for i in range(segW + 1):
            for b in range(-half, half + 1):
                self._line(i+b,   1, i+b,   segH, self.black)
                self._line(i+1+b, 1, i+1+b, segH, self.color)
            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(3)

    def morph_to_4(self):
        half = self.stroke_width // 2
        for i in range(segW):
            for b in range(-half, half + 1):
                self._px(segW - i + b, segH * 2 + 2, self.black)  # erase A
                self._px(0, segH * 2 + 1 - i + b, self.color)  # draw F
                self._px(1 + i + b, 0, self.black)  # erase D
            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(4)

    def morph_to_5(self):
        half = self.stroke_width // 2
        for i in range(segW):
            for b in range(-half, half + 1):
                self._px(segW + 1, segH + 2 + i + b, self.black)  # erase B
                self._px(segW - i + b, segH * 2 + 2, self.color)  # draw A
                self._px(segW - i + b, 0, self.color)  # draw D
            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(5)

    def morph_to_6(self):
        half = self.stroke_width // 2
        for i in range(segW + 1):
            # Move C right → left
            for b in range(-half, half + 1):
                self._line(
                    segW - i + b,
                    1,
                    segW - i + b,
                    segH,
                    self.color
                )
                if i > 0:
                    self._line(
                        segW - i + 1 + b,
                        1,
                        segW - i + 1 + b,
                        segH,
                        self.black
                    )

            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(6)

    def morph_to_7(self):
        half = self.stroke_width // 2
        for i in range(segW + 2):

            # Move E left → right
            for b in range(-half, half + 1):
                self._line(
                    i - 1 + b,
                    1,
                    i - 1 + b,
                    segH,
                    self.black
                )
                self._line(
                    i + b,
                    1,
                    i + b,
                    segH,
                    self.color
                )

                # Move F left → right
                self._line(
                    i - 1 + b,
                    segH * 2 + 1,
                    i - 1 + b,
                    segH + 2,
                    self.black
                )
                self._line(
                    i + b,
                    segH * 2 + 1,
                    i + b,
                    segH + 2,
                    self.color
                )

                # Gradually erase D and G
                self._px(1 + i + b, 0, self.black)              # D
                self._px(1 + i + b, segH + 1, self.black) # G

            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(7)

    def morph_to_8(self):
        half = self.stroke_width // 2
        for i in range(segW + 1):

            # Move B right → left
            for b in range(-half, half + 1):
                self._line(
                    segW - i + b,
                    segH * 2 + 1,
                    segW - i + b,
                    segH + 2,
                    self.color
                )
                if i > 0:
                    self._line(
                        segW - i + 1 + b,
                        segH * 2 + 1,
                        segW - i + 1 + b,
                        segH + 2,
                        self.black
                    )

                # Move C right → left
                self._line(
                    segW - i + b,
                    1,
                    segW - i + b,
                    segH,
                    self.color
                )
                if i > 0:
                    self._line(
                        segW - i + 1 + b,
                        1,
                        segW - i + 1 + b,
                        segH,
                        self.black
                    )

                # Gradually draw D and G
                if i < segW:
                    self._px(segW - i + b, 0, self.color)               # D
                    self._px(segW - i + b, segH + 1, self.color)  # G

            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(8)

    def morph_to_9(self):
        half = self.stroke_width // 2
        for i in range(segW + 2):

            # Move E left → right
            for b in range(-half, half + 1):
                self._line(
                    i - 1 + b,
                    1,
                    i - 1 + b,
                    segH,
                    self.black
                )
                self._line(
                    i + b,
                    1,
                    i + b,
                    segH,
                    self.color
                )

            time.sleep(self.anim)
        
        # Cleanup: draw the final digit mask
        self.draw_static_digit(9)
    def morph_to_0(self):
        half = self.stroke_width // 2
        for i in range(segW + 1):

            # 1 → 0
            if self.v == 1:
                # slide B → F
                for b in range(-half, half + 1):
                    self._line(
                        segW - i + b,
                        segH * 2 + 1,
                        segW - i + b,
                        segH + 2,
                        self.color,
                    )
                    if i > 0:
                        self._line(
                            segW - i + 1 + b,
                            segH * 2 + 1,
                            segW - i + 1 + b,
                            segH + 2,
                            self.black,
                        )

                    # slide E → C
                    self._line(segW - i + b, 1, segW - i + b, segH, self.color)
                    if i > 0:
                        self._line(segW - i + 1 + b, 1, segW - i + 1 + b, segH, self.black)

                    if i < segW:
                        self._px(segW - i + b, segH * 2 + 2, self.color)  # A
                        self._px(segW - i + b, 0, self.color)  # D

            # 2 → 0
            if self.v == 2:
                # slide B → F
                for b in range(-half, half + 1):
                    self._line(
                        segW - i + b,
                        segH * 2 + 1,
                        segW - i + b,
                        segH + 2,
                        self.color,
                    )
                    if i > 0:
                        self._line(
                            segW - i + 1 + b,
                            segH * 2 + 1,
                            segW - i + 1 + b,
                            segH + 2,
                            self.black,
                        )

                    self._px(1 + i + b, segH + 1, self.black)  # erase G
                    if i < segW:
                        self._px(segW + 1, segH + 1 - i + b, self.color)  # draw C

            # 3 → 0
            if self.v == 3:
                # slide B → F
                for b in range(-half, half + 1):
                    self._line(
                        segW - i + b,
                        segH * 2 + 1,
                        segW - i + b,
                        segH + 2,
                        self.color,
                    )
                    if i > 0:
                        self._line(
                            segW - i + 1 + b,
                            segH * 2 + 1,
                            segW - i + 1 + b,
                            segH + 2,
                            self.black,
                        )

                    # C → E
                    self._line(segW - i + b, 1, segW - i + b, segH, self.color)
                    if i > 0:
                        self._line(segW - i + 1 + b, 1, segW - i + 1 + b, segH, self.black)

                    self._px(segW - i + b, segH + 1, self.black)  # erase G

            # 5 → 0
            if self.v == 5:
                if i < segW:
                    for b in range(-half, half + 1):
                        if i > 0:
                            self._line(
                                1 + i + b,
                                segH * 2 + 1,
                                1 + i + b,
                                segH + 2,
                                self.black,
                            )
                        self._line(
                            2 + i + b,
                            segH * 2 + 1,
                            2 + i + b,
                            segH + 2,
                            self.color,
                        )

            # 5 or 9 → 0
            if self.v in (5, 9):
                if i < segW:
                    for b in range(-half, half + 1):
                        self._px(segW - i + b, segH + 1, self.black)
                        self._px(0, segH - i + b, self.color)

            time.sleep(self.anim)

        # Cleanup: draw the final digit mask
        self.draw_static_digit(0)
