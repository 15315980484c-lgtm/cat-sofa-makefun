#!/usr/bin/env python3
"""One Image: The Cat Who Definitely Didn't Touch the Sofa.

Pure-stdlib flat illustration rendered pixel-by-pixel into a 1024x1024 PNG.
The joke, readable at thumbnail size: a haloed orange cat with huge innocent
eyes sits beside a teal sofa whose cushion is shredded open -- stuffing
bursting out, claw marks, a sprung spring, a toppled cushion, fur everywhere,
and a tell-tale tuft of stuffing still stuck to the cat's raised paw.
No text, no external assets.
"""
import math
import struct
import zlib

W = H = 1024

# palette
WALL = (246, 231, 201)
WALL_D = (238, 217, 178)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 66)
RUG = (196, 84, 76)
RUG_D = (168, 64, 60)
SOFA = (35, 128, 124)
SOFA_D = (24, 98, 96)
SOFA_L = (62, 158, 150)
CUSH = (46, 143, 136)
WOOD = (96, 62, 40)
STUFF = (255, 252, 242)
STUFF_S = (214, 205, 188)
CAT = (240, 140, 52)
CAT_D = (205, 104, 34)
CAT_L = (252, 196, 130)
CREAM = (255, 240, 214)
PINK = (244, 140, 150)
DARK = (42, 34, 30)
WHITE = (255, 255, 255)
GOLD = (250, 196, 64)
LAMP = (250, 214, 120)
PLANT = (74, 150, 84)
PLANT_D = (52, 118, 64)
SHADOW = (90, 60, 45)


class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _blend_row(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            ia = 1.0 - alpha
            for i in range(base, base + n * 3, 3):
                self.px[i] = int(self.px[i] * ia + r * alpha)
                self.px[i + 1] = int(self.px[i + 1] * ia + g * alpha)
                self.px[i + 2] = int(self.px[i + 2] * ia + b * alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0), int(y1) + 1):
            self._blend_row(y, int(x0), int(x1), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._blend_row(y, int(cx - dx), int(cx + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if y1 == y2:
                    continue
                if min(y1, y2) <= y < max(y1, y2):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._blend_row(y, int(xs[i]), int(xs[i + 1]), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        dist = max(1.0, math.hypot(x2 - x1, y2 - y1))
        steps = int(dist)
        r = width / 2
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def outline_rrect(self, x0, y0, x1, y1, r, width, color):
        self.arc(x0 + r, y0 + r, r, r, 180, 270, width, color)
        self.arc(x1 - r, y0 + r, r, r, 270, 360, width, color)
        self.arc(x1 - r, y1 - r, r, r, 0, 90, width, color)
        self.arc(x0 + r, y1 - r, r, r, 90, 180, width, color)
        self.line(x0 + r, y0, x1 - r, y0, width, color)
        self.line(x0 + r, y1, x1 - r, y1, width, color)
        self.line(x0, y0 + r, x0, y1 - r, width, color)
        self.line(x1, y0 + r, x1, y1 - r, width, color)


def stuffing(cv, cx, cy, scale=1.0, seed=0):
    """A fluffy burst of cushion stuffing: shaded puffs with bright tops."""
    puffs = [(-38, 6, 30), (-14, -16, 36), (16, -12, 34), (40, 8, 28),
             (0, 14, 34), (-26, 22, 24), (28, 24, 24), (2, -30, 26)]
    for i, (dx, dy, r) in enumerate(puffs):
        jx = ((seed * 37 + i * 53) % 13) - 6
        cv.circle(cx + (dx + jx) * scale, cy + dy * scale, r * scale, STUFF_S)
    for i, (dx, dy, r) in enumerate(puffs):
        jx = ((seed * 37 + i * 53) % 13) - 6
        cv.circle(cx + (dx + jx) * scale, cy + (dy - 5) * scale,
                  (r - 5) * scale, STUFF)


def claw_marks(cv, x, y, length=150, gap=34, angle=62, width=9):
    """Four tapered parallel slashes: pale fibres over a dark tear slit."""
    rad = math.radians(angle)
    dx, dy = math.cos(rad), math.sin(rad)
    px_, py_ = -dy, dx
    for i in range(4):
        ox, oy = px_ * gap * i, py_ * gap * i
        shrink = 1.0 - 0.14 * abs(i - 1.5)
        x2 = x + ox + dx * length * shrink
        y2 = y + oy + dy * length * shrink
        # dark tear, then pale fibre core, both tapering toward the tip
        steps = max(24, int(length / 2.5))
        for t in range(steps + 1):
            f = t / steps
            wdt = (width + 6) * (1 - 0.55 * f)
            cv.circle(x + ox + (x2 - x - ox) * f, y + oy + (y2 - y - oy) * f,
                      wdt / 2, SOFA_D)
        for t in range(steps + 1):
            f = t / steps
            wdt = width * (1 - 0.6 * f)
            cv.circle(x + ox + (x2 - x - ox) * f, y + oy + (y2 - y - oy) * f,
                      wdt / 2, (238, 242, 216))


def fur_tuft(cv, x, y, color=CAT_D, s=1.0):
    for dx, dy in ((-13, 3), (-3, -6), (9, -3), (14, 6)):
        cv.line(x - dx * s * 0.4, y - dy * s * 0.4,
                x + dx * s, y + dy * s, 3 * s, color)


def room(cv):
    cv.rect(0, 0, W - 1, 700, WALL)
    cv.rect(0, 700, W - 1, H - 1, FLOOR)
    for i in range(6):  # floorboards
        y = 712 + i * 54
        cv.line(0, y, W, y, 4, FLOOR_D, 0.55)
    for x in (140, 420, 700, 930):
        cv.line(x, 700, x - 90, H, 4, FLOOR_D, 0.35)
    cv.rect(0, 684, W - 1, 702, WALL_D)  # skirting
    # crooked picture frame, knocked askew (no text, just a fish silhouette)
    cv.polygon([(118, 96), (348, 66), (372, 262), (142, 292)], WOOD)
    cv.polygon([(140, 116), (330, 90), (350, 242), (160, 268)], (214, 236, 238))
    cv.ellipse(240, 182, 62, 30, (96, 160, 190))
    cv.polygon([(292, 182), (332, 152), (332, 214)], (96, 160, 190))
    cv.circle(208, 174, 7, DARK)
    # window light patch
    cv.polygon([(760, 0), (1024, 0), (1024, 330), (880, 470), (760, 300)],
               (255, 244, 205), 0.5)
    # rug
    cv.ellipse(500, 905, 470, 108, RUG_D)
    cv.ellipse(500, 898, 452, 98, RUG)
    cv.ellipse(500, 898, 372, 74, (208, 104, 92))
    cv.ellipse(500, 898, 372, 74, RUG, 0.35)


def lamp(cv):
    # floor lamp on the left, shade knocked crooked
    cv.ellipse(88, 852, 58, 14, SHADOW, 0.35)
    cv.line(88, 852, 88, 430, 12, WOOD)
    cv.ellipse(88, 856, 46, 11, WOOD)
    cv.polygon([(28, 440), (52, 322), (150, 300), (168, 416)], LAMP)
    cv.polygon([(28, 440), (168, 416), (160, 446), (40, 468)], (232, 188, 96))
    cv.circle(98, 392, 120, (255, 226, 150), 0.16)



def sofa(cv):
    cv.ellipse(400, 862, 360, 42, SHADOW, 0.32)
    # legs
    for x in (150, 640):
        cv.rect(x, 800, x + 26, 856, WOOD)
    # back
    cv.rrect(120, 330, 700, 640, 56, SOFA)
    cv.rrect(148, 344, 672, 402, 28, SOFA_L, 0.45)
    # back cushions
    cv.rrect(168, 372, 398, 596, 38, CUSH)
    cv.rrect(414, 372, 648, 596, 38, CUSH)
    cv.outline_rrect(168, 372, 398, 596, 38, 6, SOFA_D)
    cv.outline_rrect(414, 372, 648, 596, 38, 6, SOFA_D)
    # cat-shaped dent pressed into the left back cushion
    cv.ellipse(282, 520, 74, 62, SOFA_D, 0.5)
    cv.circle(282, 446, 42, SOFA_D, 0.5)
    cv.polygon([(250, 420), (258, 378), (284, 410)], SOFA_D)
    cv.polygon([(314, 420), (306, 378), (280, 410)], SOFA_D)
    for x, y in ((238, 500), (326, 492), (282, 566), (252, 448), (318, 540)):
        fur_tuft(cv, x, y, CAT, 1.1)
    # seat base + cushions
    cv.rrect(120, 610, 700, 812, 40, SOFA)
    cv.rrect(160, 600, 402, 716, 34, CUSH)
    cv.outline_rrect(160, 600, 402, 716, 34, 6, SOFA_D)
    cv.rrect(416, 600, 656, 716, 34, CUSH)
    cv.outline_rrect(416, 600, 656, 716, 34, 6, SOFA_D)
    # arms
    cv.rrect(92, 478, 196, 806, 46, SOFA)
    cv.rrect(108, 492, 180, 548, 26, SOFA_L, 0.55)
    cv.rrect(632, 478, 736, 806, 46, SOFA)
    cv.rrect(648, 492, 720, 548, 26, SOFA_L, 0.55)
    # --- the crime scene: right seat cushion ripped open ---
    cv.polygon([(452, 646), (560, 612), (648, 652), (620, 712),
                (512, 724), (448, 692)], SOFA_D)
    stuffing(cv, 548, 652, 0.95, seed=3)
    stuffing(cv, 472, 692, 0.68, seed=7)
    stuffing(cv, 624, 696, 0.64, seed=11)
    # sprung spring zig-zagging out of the tear, drawn over the stuffing
    pts = [(508, 676), (538, 606), (568, 670), (598, 600), (628, 664)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], 13, (104, 112, 120))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], 6, (196, 204, 210))
    claw_marks(cv, 452, 428, length=138, gap=33, angle=64)
    claw_marks(cv, 168, 584, length=104, gap=24, angle=74, width=8)
    claw_marks(cv, 246, 622, length=76, gap=24, angle=58, width=8)
    # loose threads dangling from the tear
    for x, y, x2, y2 in ((470, 700, 458, 742), (560, 716, 564, 756),
                         (632, 700, 648, 738)):
        cv.line(x, y, x2, y2, 4, STUFF_S)
    # toppled cushion on the floor, also clawed
    cv.ellipse(300, 884, 150, 26, SHADOW, 0.3)
    cv.polygon([(188, 806), (392, 772), (446, 856), (238, 894)], CUSH)
    cv.polygon([(188, 806), (392, 772), (410, 800), (208, 834)], SOFA_L)
    claw_marks(cv, 258, 806, length=78, gap=24, angle=34, width=8)
    stuffing(cv, 420, 848, 0.62, seed=5)
    # stuffing + fur scattered across rug and floor
    for x, y, s, sd in ((520, 826, 0.55, 2), (660, 872, 0.5, 4),
                        (392, 922, 0.45, 6), (730, 800, 0.42, 8),
                        (210, 930, 0.4, 9)):
        stuffing(cv, x, y, s, seed=sd)
    for x, y in ((470, 880), (596, 916), (330, 852), (700, 918), (150, 884)):
        fur_tuft(cv, x, y, CAT, 1.0)


def cat(cv):
    cx = 812
    cv.ellipse(cx, 918, 150, 30, SHADOW, 0.35)
    # tail curled round the side, tip twitching, stuffing stuck to it
    cv.arc(cx + 118, 838, 92, 66, -40, 200, 44, CAT)
    cv.arc(cx + 118, 838, 92, 66, -40, 200, 44, CAT_D, 0.0)
    for a in (10, 60, 120, 175):
        rad = math.radians(a)
        x = cx + 118 + 92 * math.cos(rad); y = 838 + 66 * math.sin(rad)
        cv.line(x - 12, y - 14, x + 12, y + 14, 13, CAT_D)
    stuffing(cv, cx + 196, 792, 0.42, seed=13)
    # sitting body: haunches + chest
    cv.ellipse(cx, 790, 128, 132, CAT)
    cv.ellipse(cx - 96, 856, 62, 66, CAT)
    cv.ellipse(cx + 96, 856, 62, 66, CAT)
    cv.ellipse(cx, 806, 74, 104, CREAM)
    for i, y in enumerate((700, 748, 796)):  # side stripes
        cv.line(cx - 122, y, cx - 84, y + 16, 14, CAT_D)
        cv.line(cx + 122, y, cx + 84, y + 16, 14, CAT_D)
    # front legs planted neatly together -- the picture of innocence
    cv.rrect(cx - 62, 806, cx - 8, 922, 26, CAT)
    cv.rrect(cx + 8, 806, cx + 62, 922, 26, CAT)
    cv.ellipse(cx - 36, 922, 40, 20, CAT_L)
    cv.ellipse(cx + 36, 922, 40, 20, CAT_L)
    for dx in (-52, -36, -20, 20, 36, 52):
        cv.line(cx + dx, 912, cx + dx, 930, 5, CAT_D)
    # one paw raised in a "who, me?" gesture -- with stuffing on it
    cv.line(cx - 104, 742, cx - 168, 646, 52, CAT)
    cv.circle(cx - 176, 632, 42, CAT)
    cv.ellipse(cx - 176, 640, 30, 26, CAT_L)
    for dx, dy in ((-18, -8), (0, -16), (18, -8)):
        cv.circle(cx - 176 + dx, 612 + dy, 11, PINK)
    cv.ellipse(cx - 176, 640, 15, 12, PINK)
    stuffing(cv, cx - 214, 596, 0.46, seed=17)
    stuffing(cv, cx - 222, 652, 0.34, seed=19)
    # ears
    cv.polygon([(cx - 118, 452), (cx - 132, 318), (cx - 38, 386)], CAT)
    cv.polygon([(cx + 118, 452), (cx + 132, 318), (cx + 38, 386)], CAT)
    cv.polygon([(cx - 104, 428), (cx - 112, 352), (cx - 56, 392)], PINK)
    cv.polygon([(cx + 104, 428), (cx + 112, 352), (cx + 56, 392)], PINK)
    # head
    cv.circle(cx, 512, 142, CAT)
    cv.ellipse(cx - 96, 566, 52, 44, CAT)
    cv.ellipse(cx + 96, 566, 52, 44, CAT)
    for dx in (-46, 0, 46):  # forehead stripes
        cv.line(cx + dx, 386, cx + dx, 434, 15, CAT_D)
    cv.line(cx - 140, 500, cx - 104, 512, 13, CAT_D)
    cv.line(cx + 140, 500, cx + 104, 512, 13, CAT_D)
    # muzzle
    cv.ellipse(cx, 596, 76, 52, CREAM)
    cv.polygon([(cx - 20, 566), (cx + 20, 566), (cx, 590)], PINK)
    cv.arc(cx - 22, 592, 22, 16, 15, 165, 7, DARK)
    cv.arc(cx + 22, 592, 22, 16, 15, 165, 7, DARK)
    # huge innocent eyes, pupils slid sideways toward the sofa
    for ex in (cx - 62, cx + 62):
        cv.ellipse(ex, 500, 44, 52, WHITE)
        cv.ellipse(ex, 500, 44, 52, DARK, 0.0)
        cv.circle(ex - 16, 492, 25, (64, 140, 84))
        cv.circle(ex - 16, 492, 13, DARK)
        cv.circle(ex - 24, 480, 8, WHITE)
        cv.circle(ex - 6, 504, 4, WHITE)
    # raised brows: maximum innocence
    cv.arc(cx - 62, 436, 46, 26, 195, 345, 11, CAT_D)
    cv.arc(cx + 62, 436, 46, 26, 195, 345, 11, CAT_D)
    # blush + whiskers
    cv.ellipse(cx - 104, 572, 26, 15, PINK, 0.55)
    cv.ellipse(cx + 104, 572, 26, 15, PINK, 0.55)
    for s in (-1, 1):
        for dy, tilt in ((-16, -26), (0, -4), (16, 18)):
            cv.line(cx + s * 58, 584 + dy, cx + s * 168, 584 + dy + tilt,
                    5, (120, 96, 80))
    # halo, tilted just slightly -- butter wouldn't melt
    cv.ellipse(cx + 6, 322, 86, 24, GOLD, 0.35)
    cv.arc(cx + 6, 318, 84, 23, 0, 360, 15, GOLD)
    cv.arc(cx + 6, 314, 84, 23, 180, 360, 7, (255, 226, 140))
    for x, y in ((cx - 128, 300), (cx + 140, 286), (cx + 118, 352)):
        cv.line(x - 14, y, x + 14, y, 6, GOLD)
        cv.line(x, y - 14, x, y + 14, 6, GOLD)


def render():
    cv = Canvas()
    room(cv)
    lamp(cv)
    sofa(cv)
    cat(cv)
    return cv


def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def render_png_bytes():
    return encode_png(render())


def main():
    data = render_png_bytes()
    try:
        with open("/output/entry.png", "wb") as fh:
            fh.write(data)
    except OSError:
        pass
    try:
        with open("entry.png", "wb") as fh:
            fh.write(data)
    except OSError:
        pass
    print(f"entry.png: {len(data)} bytes, {W}x{H}")
    return data


if __name__ == "__main__":
    main()
