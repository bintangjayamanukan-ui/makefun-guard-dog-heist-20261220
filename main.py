#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A wordless flat-colour cartoon drawn with a tiny pure-stdlib rasterizer
(zlib + struct only, no PIL/numpy): a beaming guard dog proudly boosts a
smug raccoon that is hugging a cookie jar on the kitchen counter, while
holding the loot sack open with its other paw.  No letters anywhere.

Writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png when that variable
is set (local testing), otherwise to /output/entry.png.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for anti-aliased edges


def C(hexcode):
    return (int(hexcode[1:3], 16), int(hexcode[3:5], 16), int(hexcode[5:7], 16))


INK = C("#3e2723")
WALL = C("#ffe7bd")
WALL_SH = C("#f7d9a4")
FLOOR = C("#b47448")
FLOOR_D = C("#96582f")
TEAL = C("#2f8080")
TEAL_D = C("#1f5c5e")
TEAL_L = C("#57a8a4")
TILE = C("#cfe8dd")
TILE_L = C("#a9cfc0")
WOOD = C("#dea466")
WOOD_D = C("#b57a3e")
NIGHT = C("#263460")
MOON = C("#ffe9a3")
DOG = C("#f0b054")
DOG_D = C("#cd843a")
CREAM = C("#ffeecc")
EAR = C("#92542d")
PINK = C("#f4728c")
PINK_D = C("#d94f70")
RED = C("#d63c3c")
NAVY = C("#2c4a8a")
NAVY_D = C("#1e3566")
GOLD = C("#ffc93c")
RAC = C("#8b94a0")
RAC_D = C("#4a5260")
RAC_L = C("#e2e7ee")
COOKIE = C("#c47c3e")
COOKIE_D = C("#8a4f22")
JAR = C("#b2e0e8")
JAR_D = C("#7fb8c4")
WHITE = C("#ffffff")
SACK = C("#a9713f")
SACK_D = C("#7d4f27")
GREEN = C("#5da85d")
PURPLE = C("#8a5fb0")


class Canvas:
    """Supersampled RGB canvas with scanline fills (fast slice writes)."""

    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.rows = [bytearray(self.w * 3) for _ in range(self.h)]

    def span(self, y, x1, x2, color):
        if y < 0 or y >= self.h:
            return
        x1 = max(0, int(round(x1)))
        x2 = min(self.w, int(round(x2)))
        if x2 <= x1:
            return
        self.rows[y][x1 * 3:x2 * 3] = bytes(color) * (x2 - x1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cy_s, ry_s = cy * SS, ry * SS
        for yy in range(int(cy_s - ry_s), int(cy_s + ry_s) + 1):
            t = (yy - cy_s) / ry_s
            if abs(t) >= 1:
                continue
            dx = rx * SS * math.sqrt(1 - t * t)
            self.span(yy, cx * SS - dx, cx * SS + dx, color)

    def poly(self, pts, color):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(p)
            for i in range(n):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color)

    def line(self, x1, y1, x2, y2, width, color):
        """Thick line with round caps."""
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.ellipse(x1, y1, width / 2, width / 2, color)
        self.ellipse(x2, y2, width / 2, width / 2, color)

    def path(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a1, a2, width, color, steps=28):
        pts = []
        for i in range(steps + 1):
            a = math.radians(a1 + (a2 - a1) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.path(pts, width, color)


def ellipse_pts(cx, cy, rx, ry, rot=0, steps=40):
    r = math.radians(rot)
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * math.cos(r) - y * math.sin(r),
                    cy + x * math.sin(r) + y * math.cos(r)))
    return pts


def rrect_pts(x, y, w, h, rad):
    pts = []
    for cx, cy, a1 in ((x + w - rad, y + rad, -90), (x + w - rad, y + h - rad, 0),
                       (x + rad, y + h - rad, 90), (x + rad, y + rad, 180)):
        for i in range(7):
            a = math.radians(a1 + 90 * i / 6)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


# --- outlined shape helpers (dark cartoon outline, then fill) ---

def ell(cv, cx, cy, rx, ry, color, ow=5):
    if ow:
        cv.ellipse(cx, cy, rx + ow, ry + ow, INK)
    cv.ellipse(cx, cy, rx, ry, color)


def ell_rot(cv, cx, cy, rx, ry, rot, color, ow=5):
    if ow:
        cv.poly(ellipse_pts(cx, cy, rx + ow, ry + ow, rot), INK)
    cv.poly(ellipse_pts(cx, cy, rx, ry, rot), color)


def poly_o(cv, pts, color, ow=5):
    if ow:
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            cv.line(a[0], a[1], b[0], b[1], ow * 2, INK)
    cv.poly(pts, color)


def rrect(cv, x, y, w, h, rad, color, ow=5):
    poly_o(cv, rrect_pts(x, y, w, h, rad), color, ow)


def capsule(cv, x1, y1, x2, y2, width, color, ow=5):
    if ow:
        cv.line(x1, y1, x2, y2, width + ow * 2, INK)
    cv.line(x1, y1, x2, y2, width, color)


def cookie(cv, cx, cy, r, rot=0):
    ell(cv, cx, cy, r, r * 0.92, COOKIE, ow=4)
    for dx, dy in ((-0.4, -0.25), (0.35, -0.4), (0.05, 0.15),
                   (-0.3, 0.42), (0.48, 0.35)):
        a = math.radians(rot)
        x = cx + (dx * math.cos(a) - dy * math.sin(a)) * r
        y = cy + (dx * math.sin(a) + dy * math.cos(a)) * r
        cv.ellipse(x, y, r * 0.16, r * 0.16, COOKIE_D)


def heart(cv, cx, cy, s, color):
    pts = []
    for i in range(36):
        t = 2 * math.pi * i / 36
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly_o(cv, pts, color, ow=3)


def sparkle(cv, cx, cy, s, color=GOLD):
    pts = [(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
           (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
           (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
           (cx - s * 0.28, cy - s * 0.28)]
    poly_o(cv, pts, color, ow=3)


def paw_print(cv, cx, cy, s, rot, color):
    ell_rot(cv, cx, cy, s * 0.62, s * 0.5, rot, color, ow=0)
    for dx, dy in ((-0.85, -0.55), (-0.3, -0.95), (0.35, -0.95), (0.9, -0.5)):
        a = math.radians(rot)
        x = cx + (dx * math.cos(a) - dy * math.sin(a)) * s
        y = cy + (dx * math.sin(a) + dy * math.cos(a)) * s
        cv.ellipse(x, y, s * 0.26, s * 0.34, color)


def draw_kitchen(cv):
    cv.rect(0, 0, W, H, WALL)
    # soft wall stripes
    for x in range(0, W, 128):
        cv.rect(x, 0, 40, 838, WALL_SH)
    # floor
    cv.rect(0, 838, W, H - 838, FLOOR)
    cv.line(0, 838, W, 838, 7, INK)
    for y in (884, 932, 980):
        cv.line(0, y, W, y, 4, FLOOR_D)
    for x, y in ((140, 838), (430, 884), (760, 838), (250, 932),
                 (610, 932), (905, 884), (90, 980), (520, 980)):
        cv.line(x, y, x, y + 46, 4, FLOOR_D)

    # night window, top left
    rrect(cv, 52, 54, 232, 252, 16, NIGHT, ow=7)
    cv.ellipse(222, 122, 34, 34, MOON)
    cv.ellipse(206, 112, 30, 30, NIGHT)
    for x, y, s in ((96, 96, 7), (150, 150, 6), (110, 210, 6),
                    (196, 196, 7), (246, 236, 6), (86, 262, 5)):
        sparkle(cv, x, y, s, MOON)
    cv.line(168, 58, 168, 302, 9, WOOD_D)
    cv.line(56, 180, 280, 180, 9, WOOD_D)
    poly_o(cv, [(40, 306), (296, 306), (282, 330), (54, 330)], WOOD, ow=5)
    # little plant on the sill
    poly_o(cv, [(86, 306), (130, 306), (122, 272), (94, 272)], RED, ow=4)
    for dx, dy, rot in ((-16, -34, -35), (0, -44, 0), (16, -34, 35)):
        ell_rot(cv, 108 + dx, 272 + dy, 11, 24, rot, GREEN, ow=3)

    # backsplash tiles behind the counter
    cv.rect(516, 296, 508, 256, TILE)
    for x in range(516, 1025, 64):
        cv.line(x, 296, x, 552, 3, TILE_L)
    for y in range(296, 553, 64):
        cv.line(516, y, 1024, y, 3, TILE_L)

    # upper cabinets, right; one door swung open showing jars
    rrect(cv, 596, 62, 392, 196, 12, TEAL, ow=6)
    cv.line(728, 68, 728, 252, 6, TEAL_D)
    cv.line(860, 68, 860, 252, 6, TEAL_D)
    rrect(cv, 616, 84, 92, 152, 8, TEAL_L, ow=0)
    rrect(cv, 748, 84, 92, 152, 8, TEAL_L, ow=0)
    cv.ellipse(700, 160, 8, 8, GOLD)
    cv.ellipse(832, 160, 8, 8, GOLD)
    # open compartment with snack jars (the raided shelf)
    cv.rect(866, 74, 110, 172, C("#173f40"))
    cv.line(866, 162, 976, 162, 7, WOOD)
    for x, col in ((884, RED), (922, PURPLE), (952, GOLD)):
        rrect(cv, x - 14, 108, 28, 50, 7, col, ow=3)
        cv.rect(x - 14, 100, 28, 12, WOOD_D)
    cookie(cv, 896, 208, 24, rot=20)
    rrect(cv, 932, 182, 34, 58, 7, GREEN, ow=3)
    # swung-open door
    poly_o(cv, [(976, 74), (1018, 104), (1018, 276), (976, 246)], TEAL_L, ow=5)
    cv.ellipse(1002, 190, 7, 7, GOLD)

    # counter: slab + cabinet body
    rrect(cv, 540, 592, 448, 252, 10, TEAL, ow=6)
    cv.line(688, 600, 688, 838, 6, TEAL_D)
    cv.line(838, 600, 838, 838, 6, TEAL_D)
    rrect(cv, 566, 624, 96, 188, 8, TEAL_L, ow=0)
    rrect(cv, 864, 624, 96, 188, 8, TEAL_L, ow=0)
    cv.ellipse(650, 716, 8, 8, GOLD)
    cv.ellipse(876, 716, 8, 8, GOLD)
    # middle cabinet door hanging open, snack bags inside
    cv.rect(694, 606, 138, 226, C("#173f40"))
    for x, col, tilt in ((728, RED, -8), (772, GOLD, 6), (806, PURPLE, -4)):
        pts = [(x - 24, 800), (x - 20, 712), (x + 20, 712), (x + 24, 800)]
        poly_o(cv, pts, col, ow=4)
        cv.path([(x - 19, 724), (x - 10, 714), (x, 724), (x + 10, 714),
                 (x + 19, 724)], 5, WHITE)  # crimped bag top
        cv.line(x - 20, 738, x + 20, 738, 6, WHITE)
        cookie(cv, x, 768, 15)
    poly_o(cv, [(694, 606), (636, 648), (636, 874), (694, 832)], TEAL_L, ow=5)
    cv.ellipse(656, 760, 8, 8, GOLD)
    # countertop slab
    rrect(cv, 512, 546, 512, 52, 14, WOOD, ow=6)
    cv.line(528, 572, 1008, 572, 4, WOOD_D)
    # jar lid left behind on the counter + a stray cookie
    ell(cv, 580, 540, 40, 13, RED, ow=4)
    cv.ellipse(580, 530, 12, 9, WOOD_D)
    cookie(cv, 946, 536, 22, rot=-15)


def draw_raccoon(cv):
    # big bushy ringed tail curling up behind, on the counter (right side):
    # one outline pass for the whole curve, then colour + ring bands
    tail = [(848, 528), (908, 512), (944, 464), (946, 408), (916, 364),
            (872, 348)]
    cv.path(tail, 74, INK)
    cv.path(tail, 62, RAC)
    for x, y, ang in ((916, 500, 55), (944, 438, 82), (932, 384, 108),
                      (892, 354, 132)):
        a = math.radians(ang)
        cv.line(x - 30 * math.cos(a), y - 30 * math.sin(a),
                x + 30 * math.cos(a), y + 30 * math.sin(a), 17, RAC_D)
    cv.ellipse(872, 348, 27, 27, RAC_D)

    # body sitting on the countertop, leaning into the jar
    ell_rot(cv, 782, 478, 92, 86, -8, RAC, ow=6)
    ell_rot(cv, 762, 500, 56, 58, -8, RAC_L, ow=0)
    # foot dangling over the counter edge, resting on the dog's paw
    capsule(cv, 706, 532, 648, 596, 40, RAC, ow=5)
    ell_rot(cv, 640, 608, 36, 21, 14, RAC_D, ow=5)
    for dx in (-17, 0, 17):
        cv.line(626 + dx, 596, 622 + dx, 616, 4, RAC_L)
    # other foot planted on the counter
    ell_rot(cv, 838, 552, 40, 20, -6, RAC_D, ow=5)

    # head: smug, cheeks stuffed
    ell(cv, 716, 338, 88, 78, RAC, ow=6)
    # ears with pale rims and small pink insides
    ell_rot(cv, 652, 270, 30, 37, -18, RAC_L, ow=5)
    ell_rot(cv, 782, 270, 30, 37, 18, RAC_L, ow=5)
    ell_rot(cv, 652, 274, 19, 26, -18, RAC, ow=0)
    ell_rot(cv, 782, 274, 19, 26, 18, RAC, ow=0)
    ell_rot(cv, 654, 280, 9, 14, -18, PINK, ow=0)
    ell_rot(cv, 780, 280, 9, 14, 18, PINK, ow=0)
    # cheek fluff
    poly_o(cv, [(640, 356), (606, 386), (646, 398)], RAC_L, ow=4)
    poly_o(cv, [(792, 356), (826, 386), (786, 398)], RAC_L, ow=4)
    # bandit mask
    poly_o(cv, [(636, 318), (676, 296), (716, 310), (756, 296), (796, 318),
                (788, 362), (748, 350), (716, 362), (684, 350), (644, 362)],
           RAC_D, ow=4)
    # blissfully shut happy eyes (upward arcs) on the bandit mask
    cv.arc(682, 340, 18, 15, 185, 355, 9, WHITE)
    cv.arc(750, 340, 18, 15, 185, 355, 9, WHITE)
    # stuffed cheeks + muzzle
    ell(cv, 664, 392, 34, 28, RAC_L, ow=0)
    ell(cv, 768, 392, 34, 28, RAC_L, ow=0)
    ell(cv, 716, 392, 44, 32, WHITE, ow=4)
    ell(cv, 716, 372, 15, 11, INK, ow=0)
    # smug grin with a cookie clamped in it
    cv.arc(716, 396, 30, 20, 20, 160, 7, INK)
    cookie(cv, 756, 404, 26, rot=30)
    cv.line(734, 392, 756, 404, 6, INK)

    # the cookie jar, hugged tight in front of the belly
    rrect(cv, 648, 442, 150, 116, 26, JAR, ow=6)
    cv.rect(656, 482, 134, 68, JAR_D)
    for x, y, r in ((692, 508, 26), (742, 518, 29), (712, 540, 22),
                    (764, 484, 19)):
        cookie(cv, x, y, r, rot=x % 40)
    rrect(cv, 642, 430, 162, 22, 10, RED, ow=5)  # rim where the lid was
    cv.line(668, 464, 668, 532, 9, WHITE)        # glass shine
    # arms wrapped around the jar sides, paws gripping
    capsule(cv, 706, 458, 650, 488, 38, RAC, ow=5)
    capsule(cv, 802, 452, 800, 498, 38, RAC, ow=5)
    ell(cv, 648, 492, 24, 20, RAC_D, ow=5)
    ell(cv, 800, 502, 24, 20, RAC_D, ow=5)
    for dx in (-10, 2, 14):
        cv.line(640 + dx, 482, 638 + dx, 500, 4, RAC_L)
        cv.line(792 + dx, 492, 790 + dx, 510, 4, RAC_L)


def draw_dog(cv):
    # wagging tail sweeping out to the left, with motion arcs
    tail = [(226, 724), (150, 700), (98, 648), (86, 586)]
    cv.path(tail, 64, INK)
    cv.path(tail, 52, DOG)
    ell(cv, 86, 580, 30, 34, CREAM, ow=5)
    cv.arc(170, 652, 104, 104, 148, 208, 8, DOG_D)
    cv.arc(170, 652, 140, 140, 154, 202, 8, DOG_D)

    # hind legs + big feet planted proudly
    capsule(cv, 286, 760, 262, 868, 74, DOG, ow=6)
    capsule(cv, 428, 760, 456, 868, 74, DOG, ow=6)
    ell_rot(cv, 248, 892, 62, 30, -6, DOG, ow=6)
    ell_rot(cv, 472, 892, 62, 30, 6, DOG, ow=6)
    for fx in (248, 472):
        for dx in (-30, 0, 30):
            cv.line(fx + dx, 872, fx + dx, 896, 5, DOG_D)

    # body: chest puffed out with pride
    ell_rot(cv, 356, 652, 158, 198, -4, DOG, ow=7)
    ell_rot(cv, 372, 690, 96, 142, -4, CREAM, ow=0)

    # right arm stretched out, open paw boosting the raccoon's dangling foot
    capsule(cv, 478, 600, 594, 644, 62, DOG, ow=6)
    ell_rot(cv, 640, 644, 46, 25, 8, DOG, ow=6)
    for dx in (-26, 0, 26):
        cv.line(632 + dx, 628, 630 + dx, 652, 5, DOG_D)
    # left arm holding the loot sack open
    capsule(cv, 228, 596, 138, 700, 62, DOG, ow=6)
    ell(cv, 132, 712, 36, 30, DOG, ow=6)

    # head
    # floppy ears behind the skull
    ell_rot(cv, 216, 372, 52, 118, 14, EAR, ow=6)
    ell_rot(cv, 502, 360, 50, 110, -16, EAR, ow=6)
    ell(cv, 360, 342, 162, 146, DOG, ow=7)
    # forehead tuft
    poly_o(cv, [(322, 212), (348, 164), (372, 206), (398, 168), (408, 216)],
           DOG_D, ow=4)
    # guard cap, tilted jauntily, gold badge (no lettering)
    poly_o(cv, [(252, 262), (268, 196), (360, 168), (452, 196), (468, 262),
                (360, 238)], NAVY, ow=6)
    ell_rot(cv, 452, 262, 76, 20, 8, NAVY_D, ow=5)
    ell(cv, 360, 208, 26, 26, GOLD, ow=4)
    sparkle(cv, 360, 208, 15, C("#fff3b0"))
    # raised delighted brows
    cv.arc(298, 300, 34, 20, 195, 340, 9, EAR)
    cv.arc(428, 292, 34, 20, 200, 345, 9, EAR)
    # huge sparkly eyes, gazing up at the raccoon in admiration
    ell(cv, 300, 342, 40, 46, WHITE, ow=5)
    ell(cv, 430, 334, 40, 46, WHITE, ow=5)
    cv.ellipse(316, 326, 17, 21, INK)
    cv.ellipse(446, 318, 17, 21, INK)
    cv.ellipse(322, 318, 7, 9, WHITE)
    cv.ellipse(452, 310, 7, 9, WHITE)
    cv.ellipse(308, 340, 4, 5, WHITE)
    cv.ellipse(438, 332, 4, 5, WHITE)
    # rosy cheeks
    ell(cv, 238, 420, 30, 20, PINK, ow=0)
    ell(cv, 492, 408, 28, 19, PINK, ow=0)
    # muzzle, big nose, enormous grin, tongue lolling
    ell(cv, 376, 436, 96, 66, CREAM, ow=5)
    ell(cv, 404, 402, 38, 27, INK, ow=0)
    cv.ellipse(392, 392, 12, 8, C("#7a5a52"))
    cv.arc(376, 440, 72, 48, 15, 168, 10, INK)
    # teeth
    poly_o(cv, [(322, 472), (352, 486), (350, 508), (326, 496)], WHITE, ow=3)
    poly_o(cv, [(424, 486), (452, 472), (450, 496), (428, 508)], WHITE, ow=3)
    # tongue hanging out, dripping with enthusiasm
    ell_rot(cv, 388, 530, 28, 52, -4, PINK, ow=5)
    cv.line(388, 498, 390, 556, 6, PINK_D)
    cv.arc(376, 440, 72, 48, 55, 128, 10, INK)  # grin line over tongue top

    # collar + tag
    cv.arc(360, 478, 118, 52, 25, 155, 30, RED)
    cv.arc(360, 478, 118, 52, 25, 155, 6, INK)
    ell(cv, 288, 540, 24, 24, GOLD, ow=4)
    sparkle(cv, 288, 540, 13, C("#fff3b0"))


def draw_loot(cv):
    # loot sack held open at the dog's feet, already full of cookies
    poly_o(cv, [(58, 760), (208, 760), (232, 900), (196, 958), (70, 958),
                (34, 900)], SACK, ow=6)
    ell(cv, 133, 758, 82, 26, SACK_D, ow=5)
    ell(cv, 133, 754, 66, 18, C("#4a2f16"), ow=0)
    cookie(cv, 96, 742, 30, rot=15)
    cookie(cv, 158, 736, 34, rot=-20)
    cookie(cv, 128, 716, 28, rot=40)
    # a snack bag poking out of the sack
    poly_o(cv, [(168, 742), (182, 668), (226, 676), (214, 748)], PURPLE, ow=4)
    cv.line(180, 700, 222, 706, 7, WHITE)
    cookie(cv, 200, 726, 15)
    # the dog's paw gripping the sack rim, holding it open for the loot
    capsule(cv, 172, 686, 202, 726, 52, DOG, ow=5)
    ell_rot(cv, 208, 736, 34, 26, 24, DOG, ow=5)
    for dx in (-16, 2, 20):
        cv.line(198 + dx, 718, 194 + dx, 742, 5, DOG_D)
    # patch + stitching on the sack (no lettering)
    rrect(cv, 92, 838, 66, 52, 8, C("#c08b52"), ow=3)
    for x in range(100, 152, 13):
        cv.line(x, 846, x + 6, 846, 4, SACK_D)
        cv.line(x, 882, x + 6, 882, 4, SACK_D)

    # one cookie just tossed from the jar toward the sack
    for x, y, r, rot in ((588, 452, 24, 10),):
        cookie(cv, x, y, r, rot=rot)
        cv.line(x + 36, y - 26, x + 56, y - 42, 6, WOOD_D)
        cv.line(x + 44, y + 2, x + 68, y - 8, 6, WOOD_D)
    # crumbs everywhere
    for x, y, r in ((560, 920, 9), (620, 956, 7), (700, 918, 10),
                    (790, 952, 8), (872, 916, 9), (300, 956, 7),
                    (920, 640, 8), (540, 700, 6)):
        cv.ellipse(x, y, r, r * 0.8, COOKIE_D)
    # muddy little paw prints trailing across the floor to the counter
    paw_print(cv, 952, 972, 30, -18, FLOOR_D)
    paw_print(cv, 856, 938, 28, 14, FLOOR_D)
    paw_print(cv, 756, 972, 30, -14, FLOOR_D)
    paw_print(cv, 664, 934, 26, 12, FLOOR_D)

    # pride sparkles + hearts around the dog's head
    heart(cv, 150, 452, 30, PINK)
    heart(cv, 566, 300, 24, PINK)
    sparkle(cv, 540, 420, 26)
    sparkle(cv, 120, 540, 22)
    sparkle(cv, 588, 170, 24)


def render():
    cv = Canvas()
    draw_kitchen(cv)
    draw_raccoon(cv)
    draw_dog(cv)
    draw_loot(cv)
    # downsample SS x SS blocks into the final 1024x1024 RGB rows
    out_rows = []
    for y in range(H):
        top = cv.rows[y * SS]
        bot = cv.rows[y * SS + 1]
        row = bytearray(W * 3)
        for x in range(W):
            i = x * SS * 3
            o = x * 3
            row[o] = (top[i] + top[i + 3] + bot[i] + bot[i + 3]) // 4
            row[o + 1] = (top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4]) // 4
            row[o + 2] = (top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5]) // 4
        out_rows.append(bytes(row))
    return out_rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), render())


if __name__ == "__main__":
    main()
