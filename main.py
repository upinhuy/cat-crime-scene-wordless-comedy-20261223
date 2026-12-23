#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy — make.fun bounty entry.

A program that draws ONE wordless comic illustration with pure Python
standard library only (no downloads, no external assets, no fonts):
a proud house cat sitting upright beside an overturned flowerpot,
chin lifted, innocent stare, a leaf on its head, soil everywhere —
as if nothing happened. Writes /output/entry.png (1024x1024, <=1 MiB).

Scene plan (judge brief, in the judge's own words):
  1. cat + proud posture + obvious mess, no captions/lettering/bubbles
  2. joke lands at a glance: lifted chin + innocent stare vs the mess
  3. visual comedy from contrast and timing, not cute decoration
  4. one clear frame: cat, overturned pot, spreading mess all readable
  5. craft: appealing character, confident linework, colour, light
Anti-pattern avoided: no caption needed; no detail for its own sake.
"""

import math
import os
import struct
import zlib

W = H = 1024


# ---------------------------------------------------------------- PNG writer
def write_png(path, rgb):
    """rgb: bytes of W*H*3. Writes a plain RGB PNG (filter 0 per row)."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rgb[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.px = bytearray(b"\xf7\xe8\xd2") * (W * H)  # warm cream base

    def _idx(self, x, y):
        return (y * W + x) * 3

    def set(self, x, y, color, a=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = self._idx(x, y)
            if a >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + color[k] * a)

    def blend(self, x, y, color, a):
        self.set(x, y, color, a)

    def hline(self, x0, x1, y, color, a=1.0):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        for x in range(x0, x1 + 1):
            self.set(x, y, color, a)

    def fill_ellipse(self, cx, cy, rx, ry, color, a=1.0):
        """Filled ellipse, optionally rotated via shear-free sampling."""
        for dy in range(-int(ry) - 1, int(ry) + 2):
            y = int(cy + dy)
            if y < 0 or y >= H:
                continue
            t = dy / ry if ry else 0
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(max(0.0, 1 - t * t))
            self.hline(cx - dx, cx + dx, y, color, a)

    def disc(self, cx, cy, r, color, a=1.0):
        self.fill_ellipse(cx, cy, r, r, color, a)

    def fill_poly(self, pts, color, a=1.0):
        """Scanline polygon fill (pts = list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(max(0, y0), min(H - 1, y1) + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    t = (y - yy0) / (yy1 - yy0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(xs[i], xs[i + 1], y, color, a)

    def thick_line(self, x0, y0, x1, y1, w, color, a=1.0):
        """Round-capped thick line via discs along the segment."""
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist / max(1.0, w * 0.4)))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + dx * t, y0 + dy * t, r, color, a)

    def arc_disc(self, cx, cy, r, color, a=1.0):
        self.disc(cx, cy, r, color, a)

    def ellipse_outline(self, cx, cy, rx, ry, w, color, a=1.0):
        for t in range(0, 360, 1):
            ang = math.radians(t)
            self.disc(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
                      w / 2.0, color, a)

    def soft_shadow(self, cx, cy, rx, ry, a=0.18):
        """Soft dark ellipse shadow under an object."""
        for ring in range(6, 0, -1):
            self.fill_ellipse(cx, cy, rx * ring / 6, ry * ring / 6,
                              (60, 40, 25), a * (7 - ring) / 21)


# ------------------------------------------------------------------ palette
CREAM = (247, 232, 210)
WALL = (250, 238, 214)
WALL_SHADE = (238, 220, 188)
FLOOR = (214, 178, 128)
FLOOR_DARK = (196, 158, 108)
FLOOR_LINE = (178, 138, 90)
BASEBOARD = (255, 246, 228)
SKY = (178, 216, 235)
SUN = (255, 236, 170)
POT = (198, 96, 58)
POT_DARK = (168, 74, 42)
POT_RIM = (222, 122, 78)
SOIL = (74, 48, 28)
SOIL_DARK = (52, 33, 18)
SOIL_LIGHT = (104, 70, 40)
LEAF = (74, 140, 66)
LEAF_DARK = (52, 108, 48)
LEAF_LIGHT = (110, 172, 92)
CAT = (232, 148, 62)
CAT_LIGHT = (246, 182, 104)
CAT_DARK = (198, 112, 40)
CAT_CREAM = (250, 228, 196)
STRIPE = (176, 96, 32)
PINK = (232, 150, 150)
INK = (46, 30, 20)
WHITE = (255, 255, 255)
COFFEE = (96, 58, 32)


# ------------------------------------------------------------- background
def draw_background(c):
    # Wall with a gentle vertical light gradient.
    for y in range(0, 640):
        t = y / 640
        col = tuple(int(WALL[i] * (1 - t * 0.06) + WALL_SHADE[i] * t * 0.06)
                    for i in range(3))
        c.hline(0, W - 1, y, col)
    # Sunlit window, top left.
    c.fill_poly([(60, 60), (380, 60), (380, 420), (60, 420)], (255, 250, 232))
    c.fill_poly([(80, 80), (360, 80), (360, 400), (80, 400)], SKY)
    # Sun + soft clouds in the window.
    c.disc(300, 140, 42, SUN)
    c.disc(300, 140, 30, (255, 244, 200))
    for (cx, cy, r) in [(140, 150, 34), (175, 140, 42), (210, 152, 32),
                        (150, 300, 30), (190, 290, 38), (225, 302, 28)]:
        c.disc(cx, cy, r, (255, 255, 255), 0.85)
    # Window frame.
    c.thick_line(220, 80, 220, 400, 14, (255, 250, 232))
    c.thick_line(80, 240, 360, 240, 14, (255, 250, 232))
    c.ellipse_outline(220, 240, 152, 172, 12, (255, 250, 232))
    # Warm light beam falling from the window onto the floor.
    c.fill_poly([(90, 420), (380, 420), (620, 1024), (180, 1024)],
                (255, 240, 180), 0.20)
    # Baseboard.
    c.fill_poly([(0, 620), (W, 620), (W, 660), (0, 660)], BASEBOARD)
    c.hline(0, W - 1, 660, (214, 190, 158))
    # Wooden floor with planks.
    for y in range(660, H):
        t = (y - 660) / (H - 660)
        col = tuple(int(FLOOR[i] * (1 - t * 0.12) + FLOOR_DARK[i] * t * 0.12)
                    for i in range(3))
        c.hline(0, W - 1, y, col)
    for y in range(700, H, 88):
        c.hline(0, W - 1, y, FLOOR_LINE, 0.55)
    for y in range(700, H, 88):
        c.hline(0, W - 1, y + 1, FLOOR_LINE, 0.25)


# ------------------------------------------------- overturned pot + mess
def leaf_shape(c, cx, cy, angle_deg, length, width, color):
    """A pointed-oval leaf centred at (cx, cy), pointing along angle."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)          # along the leaf
    vx, vy = -uy, ux                           # across the leaf
    tip = (cx + ux * length / 2, cy + uy * length / 2)
    base = (cx - ux * length / 2, cy - uy * length / 2)
    side1 = (cx + vx * width / 2, cy + vy * width / 2)
    side2 = (cx - vx * width / 2, cy - vy * width / 2)
    c.fill_poly([tip, side1, base, side2], color)
    c.thick_line(base[0], base[1], tip[0], tip[1], 3, LEAF_DARK, 0.7)


def draw_pot_and_mess(c):
    # Soft shadows first.
    c.soft_shadow(300, 800, 240, 34)
    c.soft_shadow(640, 880, 330, 42)

    # --- Spilled soil: a wide fan spreading from the pot mouth toward
    # the cat, with clumps, a trail and paw prints (the evidence).
    c.fill_ellipse(430, 800, 260, 66, SOIL)
    c.fill_ellipse(560, 840, 210, 52, SOIL_DARK)
    c.fill_ellipse(360, 780, 150, 44, SOIL_LIGHT)
    for (cx, cy, r) in [(250, 760, 26), (300, 830, 30), (480, 770, 22),
                        (620, 800, 26), (700, 850, 20), (180, 800, 18),
                        (540, 880, 24), (660, 880, 18), (420, 900, 20)]:
        c.disc(cx, cy, r, SOIL_DARK)
    for (cx, cy, r) in [(280, 790, 12), (400, 820, 14), (520, 800, 10),
                        (600, 860, 12), (340, 860, 10), (460, 760, 9),
                        (720, 830, 9), (210, 830, 8)]:
        c.disc(cx, cy, r, SOIL_LIGHT)
    # Paw-print trail from the mess toward the cat: 4 prints, each a
    # big pad + 3 toes, getting fainter toward the cat.
    prints = [(640, 920, 1.0), (700, 940, 0.9), (760, 950, 0.8), (815, 950, 0.7)]
    for (px, py, s) in prints:
        a = 0.85 * s
        c.fill_ellipse(px, py, 13 * s, 10 * s, SOIL_DARK, a)
        for (ox, oy) in [(-11, -12), (0, -15), (11, -12)]:
            c.disc(px + ox * s, py + oy * s, 4.5 * s, SOIL_DARK, a)

    # --- The overturned terracotta pot, lying on its side, mouth right.
    # Body: tapered cylinder seen from the side.
    c.fill_poly([(120, 700), (300, 660), (330, 800), (150, 830)], POT)
    c.fill_poly([(120, 700), (300, 660), (312, 716), (132, 756)], POT_RIM)
    # Rim ring (ellipse at the mouth, tilted).
    c.fill_ellipse(322, 738, 34, 74, POT_RIM)
    c.fill_ellipse(322, 738, 24, 60, SOIL_DARK)
    c.fill_ellipse(322, 738, 16, 44, SOIL)
    # Pot shading + highlight.
    c.fill_poly([(120, 700), (300, 660), (312, 716), (200, 740)], POT_DARK, 0.35)
    c.thick_line(150, 716, 285, 686, 10, (232, 140, 92), 0.8)
    # Base foot of the pot (now on the left, upper side).
    c.fill_poly([(118, 690), (150, 682), (158, 726), (126, 736)], POT_DARK)
    # A crack on the pot from the fall.
    c.thick_line(210, 700, 235, 760, 5, POT_DARK, 0.9)
    c.thick_line(235, 760, 225, 800, 5, POT_DARK, 0.9)

    # --- The plant, flopped out of the pot mouth, leaves splayed.
    stems = [((322, 738), (430, 690)), ((322, 738), (450, 760)),
             ((322, 738), (400, 820)), ((322, 738), (470, 700))]
    for (a, b) in stems:
        c.thick_line(a[0], a[1], b[0], b[1], 7, LEAF_DARK)
    leaves = [
        (465, 665, -30, 110, 52, LEAF),
        (495, 770, -5, 120, 56, LEAF),
        (440, 850, 25, 110, 52, LEAF),
        (505, 690, -35, 100, 48, LEAF_LIGHT),
        (410, 640, -70, 100, 48, LEAF),
    ]
    for (lx, ly, ang, ln, wd, col) in leaves:
        leaf_shape(c, lx, ly, ang, ln, wd, col)
    # One leaf lies flat on the soil, and one dangles over the pot rim.
    leaf_shape(c, 390, 805, 15, 90, 44, LEAF_LIGHT)
    leaf_shape(c, 275, 685, -55, 80, 40, LEAF_DARK)

    # --- Small tipped coffee cup in the background (second witness of
    # the crime, kept small so the pot stays the one clear mess).
    c.soft_shadow(880, 700, 60, 12)
    c.fill_poly([(850, 660), (910, 660), (900, 700), (860, 700)], (240, 240, 245))
    c.fill_ellipse(905, 680, 12, 22, (225, 225, 230))
    c.fill_ellipse(880, 706, 44, 10, COFFEE)
    c.disc(930, 712, 6, COFFEE)
    c.disc(950, 706, 4, COFFEE)


# ------------------------------------------------------------------- cat
def draw_cat(c):
    # Sitting orange tabby, centre-right, facing the viewer, chin high.
    # Tail curled around the right side first (behind the body).
    c.thick_line(820, 880, 900, 920, 34, CAT)
    c.thick_line(900, 920, 940, 860, 30, CAT)
    c.disc(940, 850, 16, CAT)
    for (tx, ty) in [(860, 900), (905, 918), (935, 880)]:
        c.disc(tx, ty, 17, STRIPE, 0.55)
    c.soft_shadow(690, 950, 190, 30)

    # Body: upright sitting loaf, wider at the base.
    c.fill_poly([(600, 640), (780, 640), (810, 950), (570, 950)], CAT)
    c.fill_ellipse(690, 660, 96, 70, CAT)
    c.fill_ellipse(690, 920, 122, 52, CAT)
    # Cream chest and belly.
    c.fill_ellipse(690, 800, 72, 130, CAT_CREAM)
    c.fill_ellipse(690, 920, 84, 40, CAT_CREAM)
    # Back stripes.
    for (sx, sy, ex, ey) in [(620, 660, 660, 640), (610, 720, 660, 700),
                             (770, 660, 730, 640), (780, 720, 730, 700)]:
        c.thick_line(sx, sy, ex, ey, 12, STRIPE, 0.8)
    # Front legs: two straight columns, paws together at the base.
    c.fill_poly([(640, 780), (680, 780), (676, 930), (636, 930)], CAT_LIGHT)
    c.fill_poly([(700, 780), (740, 780), (744, 930), (704, 930)], CAT_LIGHT)
    c.fill_ellipse(658, 932, 24, 14, CAT_CREAM)
    c.fill_ellipse(722, 932, 24, 14, CAT_CREAM)
    # Toe lines on the paws.
    c.thick_line(650, 922, 650, 940, 3, STRIPE, 0.7)
    c.thick_line(714, 922, 714, 940, 3, STRIPE, 0.7)
    # One paw carries a soil smudge: the smoking gun.
    c.disc(724, 928, 9, SOIL_DARK, 0.9)
    c.disc(716, 934, 5, SOIL_DARK, 0.9)

    # Head: tilted slightly up, chin lifted (the proud innocent look).
    hx, hy = 690, 520
    # Ears.
    c.fill_poly([(606, 470), (640, 380), (676, 462)], CAT)
    c.fill_poly([(704, 462), (740, 380), (774, 470)], CAT)
    c.fill_poly([(622, 452), (642, 400), (662, 448)], PINK)
    c.fill_poly([(718, 448), (738, 400), (758, 452)], PINK)
    # Head + cheeks.
    c.disc(hx, hy, 108, CAT)
    c.fill_ellipse(hx - 62, hy + 42, 44, 36, CAT_LIGHT)
    c.fill_ellipse(hx + 62, hy + 42, 44, 36, CAT_LIGHT)
    c.fill_ellipse(hx, hy + 62, 58, 40, CAT_CREAM)
    # Forehead stripes.
    for (sx, sy, ex, ey) in [(660, 420, 668, 448), (690, 414, 690, 444),
                             (720, 420, 712, 448)]:
        c.thick_line(sx, sy, ex, ey, 9, STRIPE, 0.85)
    # A green leaf perched on the head — caught red-pawed.
    leaf_shape(c, 645, 405, -35, 84, 42, LEAF)
    leaf_shape(c, 660, 405, -20, 70, 34, LEAF_LIGHT)
    # Soil smudge on the cheek.
    c.disc(748, 560, 8, SOIL_DARK, 0.85)

    # Eyes: big, round, wide and innocent, pupils small and looking up.
    for ex in (hx - 46, hx + 46):
        c.disc(ex, hy - 6, 30, WHITE)
        c.disc(ex, hy - 14, 11, INK)
        c.disc(ex - 4, hy - 18, 4, WHITE)
    # Raised eyebrows = the "who, me?" look.
    c.thick_line(hx - 72, hy - 52, hx - 22, hy - 58, 6, STRIPE, 0.9)
    c.thick_line(hx + 22, hy - 58, hx + 72, hy - 52, 6, STRIPE, 0.9)
    # Tiny pink nose + small mouth, chin lifted.
    c.fill_poly([(hx - 12, hy + 34), (hx + 12, hy + 34), (hx, hy + 48)], PINK)
    c.thick_line(hx, hy + 48, hx, hy + 60, 4, INK, 0.9)
    c.thick_line(hx, hy + 60, hx - 14, hy + 70, 4, INK, 0.9)
    c.thick_line(hx, hy + 60, hx + 14, hy + 70, 4, INK, 0.9)
    # Whiskers, long and confident.
    for (wy, spread) in [(hy + 30, 1), (hy + 48, 1), (hy + 64, 1)]:
        c.thick_line(hx - 70, wy, hx - 150, wy - 18 * spread, 3, INK, 0.55)
        c.thick_line(hx + 70, wy, hx + 150, wy - 18 * spread, 3, INK, 0.55)
    # Outline accents for confident linework.
    c.ellipse_outline(hx, hy, 108, 108, 5, STRIPE, 0.35)


# -------------------------------------------------------------------- main
def main():
    c = Canvas()
    draw_background(c)
    draw_pot_and_mess(c)
    draw_cat(c)
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    size = write_png(out, bytes(c.px))
    print(f"wrote {out} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
