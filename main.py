#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The Penguin on the Night Shift at the Tiny Lighthouse.

Pure-Python/STDLIB procedural raster art. Renders at 2x supersample and
box-downscales to a 1024x1024 PNG written to $OUTPUT_DIR/entry.png.
No embedded images, no text or letters anywhere in the picture.
"""
import math
import os
import random
import struct
import sys
import time
import zlib

OUT = 1024
S = 2
W = OUT * S
H = OUT * S
buf = bytearray(W * H * 3)

# palette
INK = (7, 11, 24)
BODY = (19, 26, 44)
BODY_HI = (68, 94, 132)
CREAM = (243, 238, 226)
WARM = (255, 228, 163)
RED = (214, 66, 62)
RED_DK = (156, 38, 44)
ORANGE = (244, 158, 56)
ORANGE_DK = (222, 130, 40)
GOLD = (236, 176, 84)


def pset(X, Y, c, a=1.0):
    if X < 0 or X >= W or Y < 0 or Y >= H:
        return
    i = (Y * W + X) * 3
    if a >= 1.0:
        buf[i] = int(c[0])
        buf[i + 1] = int(c[1])
        buf[i + 2] = int(c[2])
    else:
        ia = 1.0 - a
        buf[i] = int(buf[i] * ia + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * ia + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * ia + c[2] * a)


def span(Y, x0, x1, c, a=1.0):
    if Y < 0 or Y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 > W:
        x1 = W
    if x1 <= x0:
        return
    i = (Y * W + x0) * 3
    n = x1 - x0
    if a >= 1.0:
        buf[i:i + n * 3] = bytes((int(c[0]), int(c[1]), int(c[2]))) * n
    else:
        r = c[0] * a
        g = c[1] * a
        b = c[2] * a
        ia = 1.0 - a
        for _ in range(n):
            buf[i] = int(buf[i] * ia + r)
            buf[i + 1] = int(buf[i + 1] * ia + g)
            buf[i + 2] = int(buf[i + 2] * ia + b)
            i += 3


def rect(x0, y0, x1, y1, c, a=1.0):
    X0 = int(round(x0 * S))
    X1 = int(round(x1 * S))
    Y0 = int(round(y0 * S))
    Y1 = int(round(y1 * S))
    for Y in range(max(0, Y0), min(H, Y1)):
        span(Y, X0, X1, c, a)


def rrect(x0, y0, x1, y1, r, c, a=1.0):
    X0, Y0, X1, Y1, R = x0 * S, y0 * S, x1 * S, y1 * S, r * S
    if Y1 - Y0 < 2 * R:
        R = (Y1 - Y0) * 0.5
    if X1 - X0 < 2 * R:
        R = (X1 - X0) * 0.5
    for Y in range(max(0, int(Y0)), min(H, int(Y1))):
        yc = Y + 0.5
        if yc < Y0 + R:
            d = Y0 + R - yc
            inset = R - math.sqrt(max(0.0, R * R - d * d))
        elif yc > Y1 - R:
            d = yc - (Y1 - R)
            inset = R - math.sqrt(max(0.0, R * R - d * d))
        else:
            inset = 0.0
        xa = int(round(X0 + inset))
        xb = int(round(X1 - inset))
        if xb > xa:
            span(Y, xa, xb, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    CX, CY, RX, RY = cx * S, cy * S, rx * S, ry * S
    if RX <= 0 or RY <= 0:
        return
    for Y in range(max(0, int(CY - RY)), min(H - 1, int(CY + RY)) + 1):
        dy = (Y + 0.5 - CY) / RY
        if dy <= -1.0 or dy >= 1.0:
            continue
        dx = RX * math.sqrt(1.0 - dy * dy)
        xa = int(round(CX - dx))
        xb = int(round(CX + dx))
        if xb > xa:
            span(Y, xa, xb, c, a)


def polygon(pts, c, a=1.0):
    P = [(x * S, y * S) for (x, y) in pts]
    ymin = int(math.floor(min(y for _, y in P)))
    ymax = int(math.ceil(max(y for _, y in P)))
    n = len(P)
    for Y in range(max(0, ymin), min(H - 1, ymax) + 1):
        yc = Y + 0.5
        xs = []
        for i in range(n):
            x1, y1 = P[i]
            x2, y2 = P[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            xa = int(round(xs[j]))
            xb = int(round(xs[j + 1]))
            if xb > xa:
                span(Y, xa, xb, c, a)


def thick_line(x0, y0, x1, y1, w, c, a=1.0):
    X0, Y0, X1, Y1 = x0 * S, y0 * S, x1 * S, y1 * S
    R = w * S * 0.5
    dx = X1 - X0
    dy = Y1 - Y0
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        ellipse(x0, y0, w * 0.5, w * 0.5, c, a)
        return
    xa = max(0, int(math.floor(min(X0, X1) - R - 1)))
    xb = min(W - 1, int(math.ceil(max(X0, X1) + R + 1)))
    ya = max(0, int(math.floor(min(Y0, Y1) - R - 1)))
    yb = min(H - 1, int(math.ceil(max(Y0, Y1) + R + 1)))
    R2 = R * R
    cr, cg, cb = int(c[0]), int(c[1]), int(c[2])
    solid = a >= 1.0
    ra, ga, ba = c[0] * a, c[1] * a, c[2] * a
    ia = 1.0 - a
    inv = 1.0 / L2
    for Y in range(ya, yb + 1):
        yc = Y + 0.5
        row = Y * W
        for X in range(xa, xb + 1):
            xc = X + 0.5
            t = ((xc - X0) * dx + (yc - Y0) * dy) * inv
            if t < 0.0:
                t = 0.0
            elif t > 1.0:
                t = 1.0
            ex = xc - (X0 + t * dx)
            ey = yc - (Y0 + t * dy)
            if ex * ex + ey * ey <= R2:
                i = (row + X) * 3
                if solid:
                    buf[i] = cr
                    buf[i + 1] = cg
                    buf[i + 2] = cb
                else:
                    buf[i] = int(buf[i] * ia + ra)
                    buf[i + 1] = int(buf[i + 1] * ia + ga)
                    buf[i + 2] = int(buf[i + 2] * ia + ba)


def polyline(pts, w, c, a=1.0):
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        thick_line(x0, y0, x1, y1, w, c, a)


def close_poly(pts, w, c, a=1.0):
    polyline(list(pts) + [pts[0]], w, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, a=1.0, step=7.0):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    pts = []
    for i in range(n + 1):
        ang = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    polyline(pts, w, c, a)


def grad_color(y, stops):
    if y <= stops[0][0]:
        return stops[0][1]
    for i in range(len(stops) - 1):
        y0, c0 = stops[i]
        y1, c1 = stops[i + 1]
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return (
                c0[0] + (c1[0] - c0[0]) * t,
                c0[1] + (c1[1] - c0[1]) * t,
                c0[2] + (c1[2] - c0[2]) * t,
            )
    return stops[-1][1]


# ---------------------------------------------------------------- sky & sea
def draw_sky():
    stops = [
        (0, (3, 7, 23)),
        (140, (5, 11, 35)),
        (320, (9, 20, 55)),
        (490, (14, 31, 75)),
        (660, (24, 52, 98)),
    ]
    for Y in range(H):
        y = Y / S
        c = grad_color(y, stops)
        span(Y, 0, W, c)
    # subtle horizontal gradient bands for a painted-night feel
    for i, y in enumerate(range(40, 640, 56)):
        rect(0, y, 1024, y + 26, (30, 52, 116) if i % 2 == 0 else (4, 8, 28), 0.05)
    # soft horizon mist
    ellipse(512, 662, 640, 26, (46, 88, 128), 0.28)
    ellipse(512, 664, 520, 12, (96, 140, 160), 0.16)


def draw_sea():
    stops = [
        (658, (14, 54, 74)),
        (740, (10, 42, 61)),
        (860, (6, 30, 47)),
        (960, (4, 21, 34)),
        (1024, (3, 15, 27)),
    ]
    for Y in range(int(658 * S), H):
        y = Y / S
        c = grad_color(y, stops)
        span(Y, 0, W, c)
    # horizon line
    rect(0, 657, 1024, 661, (38, 86, 108), 0.55)
    # broad sea tonal bands
    for i, y in enumerate(range(690, 1000, 54)):
        rect(0, y, 1024, y + 22, (24, 74, 92) if i % 2 == 0 else (2, 14, 24), 0.07)
    # wave arcs: darker troughs and pale crests
    rng = random.Random(21)
    for _ in range(26):
        x = rng.uniform(-20, 1030)
        y = rng.uniform(684, 1004)
        rx = rng.uniform(22, 68)
        ry = rng.uniform(4, 11)
        a = rng.uniform(0.16, 0.34)
        if rng.random() < 0.45:
            arc(x, y, rx, ry, 196, 344, 3.0, (120, 176, 186), a * 1.5)
        else:
            arc(x, y, rx, ry, 196, 344, 3.2, (4, 26, 40), a * 1.5)
            arc(x + rng.uniform(-12, 12), y - 3, rx * 0.7, ry * 0.7, 205, 335, 2.2,
                (104, 164, 178), a * 1.2)
    # brighter wave crests
    crests = [
        (82, 720, 34, 6), (312, 704, 40, 6), (470, 688, 30, 5),
        (856, 712, 46, 7), (982, 748, 32, 6), (530, 742, 28, 5),
        (920, 806, 44, 8), (508, 846, 30, 6), (60, 792, 30, 7),
        (984, 884, 36, 7), (470, 934, 32, 7), (36, 978, 40, 8),
        (986, 976, 42, 8), (560, 1000, 28, 6),
    ]
    for (x, y, rx, ry) in crests:
        arc(x, y, rx, ry, 200, 340, 3.4, (110, 172, 184), 0.55)
        arc(x - rx * 0.35, y + 2, rx * 0.45, ry * 0.45, 210, 330, 2.6,
            (176, 214, 214), 0.42)


def draw_stars():
    rng = random.Random(7)
    stars = []
    tries = 0
    while len(stars) < 120 and tries < 3000:
        tries += 1
        x = rng.uniform(14, 1010)
        y = rng.uniform(12, 622)
        dxm = x - 162
        dym = y - 132
        if dxm * dxm + dym * dym < 78 * 78:
            continue
        if 290 < x < 760 and 330 < y < 640 and rng.random() < 0.5:
            continue
        r = rng.choice([0.8, 0.9, 1.0, 1.2, 1.4, 1.7, 2.0, 2.4])
        a = rng.uniform(0.35, 0.95)
        col = rng.choice([(232, 238, 255), (198, 220, 255), (255, 240, 204),
                          (176, 206, 250)])
        stars.append((x, y, r, a, col))
    for (x, y, r, a, col) in stars:
        ellipse(x, y, r, r, col, a)
        if r >= 1.7:
            thick_line(x - r * 2.6, y, x + r * 2.6, y, 1.0, col, a * 0.55)
            thick_line(x, y - r * 2.6, x, y + r * 2.6, 1.0, col, a * 0.55)
    # a little star dust cluster upper right
    for _ in range(18):
        x = rng.uniform(760, 960)
        y = rng.uniform(60, 250)
        ellipse(x, y, rng.uniform(0.6, 1.1), rng.uniform(0.6, 1.1),
                (220, 232, 255), rng.uniform(0.25, 0.6))


def draw_moon():
    cx, cy, r = 162, 132, 44
    # layered glow
    for rr, a in ((150, 0.03), (112, 0.045), (82, 0.06), (58, 0.09)):
        ellipse(cx, cy, rr, rr, (255, 238, 180), a)
    CX, CY, R = cx * S, cy * S, r * S
    IX = (cx + 17) * S
    IY = (cy - 11) * S
    IR = 41 * S
    for Y in range(max(0, int(CY - R)), min(H, int(CY + R)) + 1):
        yc = Y + 0.5
        for X in range(max(0, int(CX - R)), min(W, int(CX + R)) + 1):
            xc = X + 0.5
            if (xc - CX) ** 2 + (yc - CY) ** 2 <= R * R:
                if (xc - IX) ** 2 + (yc - IY) ** 2 >= IR * IR:
                    pset(X, Y, (247, 239, 205), 1.0)
    # gentle halo rim around the lit edge
    arc(cx, cy, r, r, 70, 245, 2.2, (255, 250, 225), 0.5)
    # moon reflection on the water: pale short dashes
    dashes = [(160, 676, 20, 3.2, .50), (166, 688, 30, 3.6, .46),
              (158, 701, 18, 3.4, .42), (168, 714, 36, 3.8, .38),
              (160, 728, 22, 3.4, .34), (170, 742, 28, 3.6, .30),
              (163, 757, 16, 3.2, .25), (166, 772, 30, 3.4, .22),
              (160, 789, 20, 3.0, .18), (164, 807, 12, 2.8, .14)]
    for (x, y, w, h, a) in dashes:
        rrect(x - w * 0.5, y, x + w * 0.5, y + h, h * 0.5, (244, 234, 190), a)


# ---------------------------------------------------------------- boats
def xf_boat(cx, cy, sc, deg, px, py):
    ca = math.cos(math.radians(deg))
    sa = math.sin(math.radians(deg))
    x = px * sc
    y = py * sc
    return (cx + x * ca - y * sa, cy + x * sa + y * ca)


def draw_boat(cx, cy, sc, tilt):
    def T(pts):
        return [xf_boat(cx, cy, sc, tilt, px, py) for (px, py) in pts]

    # warm reflection dashes below the boat
    for (lx, ly, lw, la) in ((6, 34, 28, .34), (4, 46, 20, .24), (10, 58, 14, .16)):
        p = xf_boat(cx, cy, sc, tilt * 0.4, lx, ly)
        rrect(p[0] - lw * sc * 0.5, p[1], p[0] + lw * sc * 0.5, p[1] + 3.2 * sc,
              1.6 * sc, (255, 214, 140), la)
    # dark water shadow under hull
    ellipse(cx + 2 * sc, cy + 22 * sc, 58 * sc, 8 * sc, (2, 14, 26), 0.45)

    # mast
    mp = T([(-12, -8), (-15, -74)])
    thick_line(mp[0][0], mp[0][1], mp[1][0], mp[1][1], 4.0 * sc, INK)
    thick_line(mp[0][0], mp[0][1], mp[1][0], mp[1][1], 1.8 * sc, (92, 76, 66))

    # droopy limp sail hanging from the mast (sleepy, furled)
    sail = T([(-14, -74), (-3, -66), (14, -58), (28, -46), (36, -28),
              (34, -12), (22, -8), (10, -16), (2, -30), (-8, -50)])
    polygon(sail, (214, 204, 182))
    # fold shadow on sail
    fold = T([(-6, -62), (10, -50), (20, -32), (22, -16)])
    polyline(fold, 2.6 * sc, (150, 138, 118), 0.9)
    fold2 = T([(2, -56), (18, -44), (28, -26)])
    polyline(fold2, 2.2 * sc, (164, 152, 130), 0.8)
    # tie band on sail
    tb = T([(-13, -62), (4, -54), (16, -48)])
    polyline(tb, 3.0 * sc, (104, 86, 74), 0.9)
    close_poly(sail, 3.4 * sc, INK)

    # sleeping closed-eye curve on the drooping sail
    eye = T([(10, -32), (15, -28), (21, -28), (26, -32)])
    polyline(eye, 2.6 * sc, (72, 60, 58), 0.95)
    lash1 = T([(10, -32), (7, -35)])
    lash2 = T([(26, -32), (29, -35)])
    polyline(lash1, 2.0 * sc, (72, 60, 58), 0.9)
    polyline(lash2, 2.0 * sc, (72, 60, 58), 0.9)

    # hull
    hull = T([(-64, -12), (-24, -6), (24, -7), (64, -15), (57, 10),
              (43, 21), (-40, 22), (-56, 12)])
    polygon(hull, (52, 72, 100))
    # hull underside darker
    under = T([(-56, 8), (58, 6), (43, 21), (-40, 22)])
    polygon(under, (28, 42, 64), 0.85)
    # warm gunwale trim
    trim = T([(-62, -11), (-24, -5), (24, -6), (63, -14)])
    polyline(trim, 3.6 * sc, (188, 150, 102))
    polyline(trim, 1.6 * sc, (236, 206, 154), 0.8)
    # hull outline
    close_poly(hull, 4.2 * sc, INK)

    # sleepy closed-eye curve carved on the hull
    he = T([(14, 3), (20, 7), (28, 7), (34, 3)])
    polyline(he, 2.8 * sc, (242, 232, 210), 0.92)
    hl1 = T([(14, 3), (11, 0)])
    hl2 = T([(34, 3), (37, 0)])
    polyline(hl1, 2.0 * sc, (242, 232, 210), 0.8)
    polyline(hl2, 2.0 * sc, (242, 232, 210), 0.8)
    # tiny sleepy mouth
    hm = T([(24, 13), (19, 12), (18, 9)])
    polyline(hm, 1.8 * sc, (242, 232, 210), 0.65)

    # little cabin
    cab = T([(-58, -10), (-56, -32), (-24, -35), (-19, -11)])
    polygon(cab, (35, 48, 70))
    close_poly(cab, 3.4 * sc, INK)
    roof = T([(-61, -32), (-22, -36), (-20, -31), (-59, -27)])
    polygon(roof, (88, 64, 58))
    close_poly(roof, 2.6 * sc, INK)
    # warm cabin window + soft glow
    wc = xf_boat(cx, cy, sc, tilt, -38, -19)
    ellipse(wc[0], wc[1], 13 * sc, 13 * sc, (255, 194, 96), 0.20)
    ellipse(wc[0], wc[1], 7.4 * sc, 7.4 * sc, INK)
    ellipse(wc[0], wc[1], 5.2 * sc, 5.2 * sc, (255, 220, 128))
    ellipse(wc[0] - 1.4 * sc, wc[1] - 1.6 * sc, 2.0 * sc, 2.0 * sc, (255, 246, 208), 0.9)
    # warm streaks on the water right below the window
    for i, (dyy, ww, aa) in enumerate(((26, 16, .30), (36, 12, .22), (45, 8, .15))):
        px = wc[0] - 1
        rrect(px - ww * sc * 0.5, wc[1] + dyy * sc, px + ww * sc * 0.5,
              wc[1] + dyy * sc + 2.8 * sc, 1.4 * sc, (255, 214, 136), aa)


# ---------------------------------------------------------------- beam
def draw_beam():
    layers = [
        ([(686, 452), (706, 468), (-60, 1270), (-60, 590)], 0.050),
        ([(689, 456), (702, 466), (-40, 1215), (-40, 690)], 0.060),
        ([(691, 459), (698, 465), (25, 1140), (25, 815)], 0.062),
    ]
    for pts, a in layers:
        polygon(pts, (255, 227, 158), a)
    # soft inner rays
    rays = [
        [(692, 461), (698, 464), (0, 940), (0, 884)],
        [(692, 461), (697, 464), (60, 1004), (60, 958)],
        [(692, 461), (696, 463), (0, 792), (0, 760)],
    ]
    for pts in rays:
        polygon(pts, (255, 240, 196), 0.055)
    # glow halo around the lamp
    for rr, a in ((170, 0.035), (124, 0.05), (88, 0.07), (58, 0.10), (36, 0.14)):
        ellipse(692, 462, rr, rr, (255, 216, 124), a)


# ---------------------------------------------------------------- islet & lighthouse
def draw_islet():
    dark = (8, 13, 27)
    # bold outline silhouette
    ellipse(650, 902, 313, 141, dark)
    ellipse(470, 885, 173, 105, dark)
    ellipse(600, 868, 183, 108, dark)
    # rock masses
    ellipse(650, 902, 303, 131, (52, 68, 92))
    ellipse(470, 885, 163, 95, (58, 75, 100))
    ellipse(600, 868, 173, 98, (63, 82, 108))
    # facets / highlights
    ellipse(600, 840, 104, 38, (88, 109, 138), 0.55)
    ellipse(430, 862, 74, 30, (82, 103, 132), 0.55)
    ellipse(742, 860, 86, 30, (76, 96, 124), 0.5)
    ellipse(700, 930, 120, 44, (36, 50, 72), 0.55)
    ellipse(455, 918, 90, 30, (40, 55, 78), 0.5)
    # cool highlights along upper edges
    arc(470, 885, 136, 74, 198, 326, 4.6, (134, 156, 184), 0.6)
    arc(600, 868, 146, 78, 210, 318, 4.2, (136, 158, 186), 0.5)
    arc(650, 902, 268, 100, 222, 300, 4.0, (96, 118, 148), 0.45)
    # cracks and strata
    for pts, w, a in (
        ([(520, 828), (536, 858), (524, 884), (540, 912)], 3.6, 0.65),
        ([(452, 862), (470, 884), (462, 902)], 3.2, 0.55),
        ([(700, 822), (686, 850), (704, 874)], 3.4, 0.6),
        ([(806, 846), (784, 872), (800, 900), (780, 930)], 3.8, 0.6),
        ([(382, 884), (398, 900), (392, 916)], 3.0, 0.55),
    ):
        polyline(pts, w, (18, 26, 42), a)
    # waterline foam at the left foot of the rock
    for (x, y, rx, ry, a) in ((318, 946, 26, 6, .45), (340, 958, 20, 5, .35),
                              (368, 972, 26, 6, .3), (300, 962, 14, 4, .3)):
        arc(x, y, rx, ry, 196, 344, 3.2, (156, 198, 202), a)


def tower_hw(y):
    return 26.0 + (y - 488.0) * 16.0 / 306.0


def draw_lighthouse():
    dark = INK
    # ---- tower body
    body = [(650, 794), (734, 794), (718, 488), (666, 488)]
    polygon(body, (242, 234, 220))
    # cool side shading (right side away from?) keep warm left, cool right
    polygon([(698, 794), (734, 794), (718, 488), (700, 488)], (44, 58, 92), 0.20)
    polygon([(650, 794), (668, 794), (676, 488), (666, 488)], (255, 244, 214), 0.35)
    # red stripes
    for (ya, yb) in ((502, 538), (568, 602), (664, 708)):
        polygon([(692 - tower_hw(ya), ya), (692 + tower_hw(ya), ya),
                 (692 + tower_hw(yb), yb), (692 - tower_hw(yb), yb)],
                (204, 62, 60))
        # stripe shading
        polygon([(692 + tower_hw(ya) * 0.45, ya), (692 + tower_hw(ya), ya),
                 (692 + tower_hw(yb), yb), (692 + tower_hw(yb) * 0.45, yb)],
                (96, 24, 40), 0.24)
    # outline tower
    polyline([(650, 794), (666, 488), (718, 488), (734, 794)], 4.8, dark)

    # ---- warm round window (sits on the cream band for contrast)
    ellipse(692, 628, 32, 32, (255, 214, 120), 0.22)
    ellipse(692, 628, 22, 22, (255, 214, 120), 0.16)
    ellipse(692, 628, 17, 17, dark)
    ellipse(692, 628, 12.2, 12.2, (255, 216, 122))
    ellipse(692, 626, 8.4, 8.4, (255, 240, 178))
    rect(690.6, 617, 693.4, 639, dark)
    rect(681, 626.6, 703, 629.4, dark)
    ellipse(688, 623, 2.2, 2.2, (255, 252, 228), 0.9)
    # warm spill on the tower around/below the window
    ellipse(692, 652, 24, 30, (255, 206, 118), 0.10)
    ellipse(692, 696, 26, 16, (255, 198, 108), 0.07)

    # ---- little door
    rrect(674, 738, 710, 800, 15, dark)
    rrect(677.5, 741.5, 706.5, 800, 12, (112, 70, 48))
    rrect(681, 746, 703, 800, 9, (128, 80, 54), 0.75)
    # door planks
    for x in (687, 697):
        thick_line(x, 754, x, 800, 2.0, (64, 38, 30), 0.6)
    # tiny warm door window
    ellipse(692, 758, 8.0, 8.0, dark)
    ellipse(692, 758, 5.4, 5.4, (255, 218, 128))
    ellipse(692, 757, 3.0, 3.0, (255, 244, 198))
    # knob
    ellipse(701, 778, 3.2, 3.2, dark)
    ellipse(701, 778, 1.8, 1.8, (244, 198, 96))

    # ---- stone plinth
    rrect(640, 784, 744, 802, 7, dark)
    rrect(643, 787, 741, 799, 5, (48, 60, 84))
    rect(647, 787, 737, 790, (96, 114, 142), 0.55)
    # warm door spill on plinth & rock
    ellipse(692, 801, 38, 10, (255, 200, 108), 0.28)
    ellipse(692, 806, 62, 10, (255, 190, 100), 0.12)

    # ---- gallery
    rrect(652, 480, 732, 496, 5, dark)
    rrect(655, 483, 729, 493, 3.5, (36, 46, 66))
    rect(659, 483, 725, 485.6, (114, 130, 156), 0.7)

    # ---- lamp room glass (bright warm)
    rrect(665, 429, 719, 484, 7, dark)
    rrect(668, 432, 716, 481, 5, (255, 213, 124))
    ellipse(692, 464, 27, 25, (255, 230, 152), 0.95)
    ellipse(692, 465, 17, 17, (255, 246, 202), 0.95)
    # soft halo bloom over glass rim
    ellipse(692, 462, 43, 43, (255, 218, 128), 0.16)
    # lamp flame
    ellipse(692, 466, 8.5, 11.5, (255, 252, 235))
    ellipse(692, 468, 4.6, 6.4, (255, 255, 250))
    # window mullions
    rect(678, 432, 681, 481, dark)
    rect(703, 432, 706, 481, dark)
    rect(668, 450, 716, 453, dark)
    # sparkle cross
    thick_line(680, 462, 704, 462, 1.8, (255, 248, 214), 0.8)
    thick_line(692, 448, 692, 478, 1.8, (255, 248, 214), 0.8)
    # lamp room base lip
    rrect(663, 478, 721, 487, 3, dark)

    # ---- roof cap
    roof_dark = [(648, 434), (736, 434), (692, 348)]
    polygon(roof_dark, dark)
    roof = [(655, 431.5), (729, 431.5), (692, 357)]
    polygon(roof, (204, 62, 60))
    # roof highlight
    polygon([(662, 429), (679, 429), (692, 374)], (244, 112, 92), 0.62)
    polygon([(705, 429), (722, 429), (692, 378)], (110, 28, 42), 0.35)
    # eave trim
    rrect(650, 428, 734, 436, 3, dark)
    rect(655, 430, 729, 432.4, (246, 138, 104), 0.75)
    # finial rod + ball
    thick_line(692, 357, 692, 344, 4.6, dark)
    thick_line(692, 353, 692, 344, 2.0, (236, 186, 96))
    ellipse(692, 338, 9.6, 9.6, dark)
    ellipse(692, 338, 6.4, 6.4, (244, 198, 94))
    ellipse(690, 336, 2.4, 2.4, (255, 240, 196), 0.9)


# ---------------------------------------------------------------- penguin
def bez(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (
        u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
        u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
    )


CAP_P = ((412, 394), (432, 296), (356, 268), (298, 336))


def cap_frame(t):
    e = 0.004
    x, y = bez(*CAP_P, t)
    x0, y0 = bez(*CAP_P, max(0.0, t - e))
    x1, y1 = bez(*CAP_P, min(1.0, t + e))
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    w = 10.0 + 75.0 * (1.0 - t) ** 1.08
    return (x, y, w, nx, ny)


def draw_nightcap():
    dark = INK
    left = []
    right = []
    N = 44
    for i in range(N + 1):
        t = i / N
        x, y, w, nx, ny = cap_frame(t)
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    cap_poly = left + right[::-1]
    polygon(cap_poly, (242, 231, 211))

    def stripe(ta, tb, col, a=1.0):
        xa, ya, wa, nxa, nya = cap_frame(ta)
        xb, yb, wb, nxb, nyb = cap_frame(tb)
        La = (xa + nxa * wa, ya + nya * wa)
        Ra = (xa - nxa * wa, ya - nya * wa)
        Lb = (xb + nxb * wb, yb + nyb * wb)
        Rb = (xb - nxb * wb, yb - nyb * wb)
        polygon([La, Lb, Rb, Ra], col, a)

    # folded cream brim at the base
    stripe(0.0, 0.115, (255, 246, 228))
    # red stripes
    stripe(0.165, 0.285, (212, 68, 64))
    stripe(0.41, 0.525, (212, 68, 64))
    stripe(0.645, 0.755, (212, 68, 64))
    # soft shading along underside
    for i in range(10, N + 1, 3):
        t = i / N
        x, y, w, nx, ny = cap_frame(t)
        p0 = (x - nx * w * 0.98, y - ny * w * 0.98)
        p1 = (x - nx * w * 0.55, y - ny * w * 0.55)
        thick_line(p0[0], p0[1], p1[0], p1[1], 3.0, (120, 96, 96), 0.16)
    # brim fold line
    stripe(0.115, 0.13, (180, 150, 128), 0.75)
    # outline
    close_poly(cap_poly, 4.6, dark)

    # pompom
    ex, ey = bez(*CAP_P, 1.0)
    px, py = ex - 3, ey + 6
    ellipse(px, py, 25, 25, dark)
    ellipse(px, py, 21, 21, (250, 243, 228))
    ellipse(px - 6, py - 7, 10, 10, (255, 252, 240), 0.9)
    ellipse(px + 7, py + 8, 9, 8, (206, 194, 176), 0.55)
    arc(px, py, 16, 16, 20, 110, 2.6, (180, 168, 150), 0.6)
    arc(px, py, 16, 16, 140, 230, 2.4, (180, 168, 150), 0.5)


def draw_penguin():
    dark = INK
    # ---- feet
    for (fx, fy) in ((384, 792), (447, 792)):
        ellipse(fx, fy, 33, 16, dark)
        ellipse(fx, fy, 28.5, 11.5, ORANGE)
        ellipse(fx - 6, fy - 3, 14, 5, (255, 196, 104), 0.55)
        # toes
        thick_line(fx + 4, fy + 2, fx + 12, fy + 8, 2.6, (150, 82, 30), 0.85)
        thick_line(fx + 13, fy, fx + 22, fy + 4, 2.6, (150, 82, 30), 0.85)
        ellipse(fx + 2, fy - 2, 8, 3.2, (255, 214, 134), 0.55)

    # ---- body + head (bold outline then fills)
    ellipse(395, 610, 124, 174, dark)
    ellipse(405, 430, 92, 88, dark)
    ellipse(395, 610, 118, 168, BODY)
    ellipse(405, 430, 86, 82, BODY)
    # subtle cool sheen on body
    ellipse(350, 560, 40, 80, (40, 54, 84), 0.35)
    # rim lights: cool from moonlit left, warm from lamp on right
    arc(395, 610, 111, 160, 152, 232, 5.0, BODY_HI, 0.72)
    arc(405, 430, 80, 76, 158, 246, 4.6, BODY_HI, 0.62)
    arc(405, 430, 83, 78, -34, 42, 4.2, (255, 188, 108), 0.55)
    arc(395, 610, 112, 162, -32, 34, 4.6, (255, 176, 96), 0.42)

    # ---- white belly
    ellipse(428, 652, 78, 118, (243, 238, 228))
    ellipse(430, 654, 66, 104, (250, 246, 236), 0.75)
    ellipse(442, 744, 46, 22, (200, 196, 190), 0.40)
    ellipse(410, 690, 34, 58, (224, 220, 212), 0.40)

    # ---- white face patch
    ellipse(436, 443, 52, 46, (246, 242, 232))
    ellipse(446, 438, 36, 34, (252, 249, 240), 0.8)

    # ---- pink cheeks (before beak)
    ellipse(381, 462, 11.5, 9.5, (240, 126, 146), 0.82)
    ellipse(468, 464, 8.5, 7.5, (240, 126, 146), 0.70)

    # ---- eyes
    # open eye (on the right, watching the lamp)
    ellipse(456, 429, 13.5, 15.5, dark)
    ellipse(456, 430, 10.2, 12.0, (252, 250, 244))
    ellipse(461, 431, 6.6, 7.6, (18, 24, 40))
    ellipse(463.2, 428, 2.3, 2.3, (255, 255, 250), 0.95)
    arc(456, 411, 13, 4.5, 200, 340, 2.8, dark, 0.9)
    # half-closed sleepy eye (on the left)
    ellipse(403, 431, 14.5, 14.5, dark)
    ellipse(403, 433, 11.0, 10.6, (252, 249, 242))
    ellipse(406.5, 437, 5.2, 5.8, (18, 24, 40))
    ellipse(408.2, 435, 1.7, 1.7, (255, 255, 250), 0.9)
    # heavy upper lid
    ellipse(403, 423.5, 15.5, 9.0, BODY)
    thick_line(388.5, 430.5, 418, 431.5, 3.4, dark)
    thick_line(389, 427, 383, 424, 2.4, dark, 0.9)
    arc(403, 418, 15, 5, 205, 335, 2.6, (70, 92, 126), 0.55)

    # ---- beak (small open yawn)
    mouth = [(468, 446), (511, 454), (466, 464)]
    polygon(mouth, (78, 26, 34))
    ellipse(484, 457, 7, 3.6, (214, 92, 104), 0.8)
    upper = [(465, 427), (523, 444), (468, 452)]
    polygon(upper, ORANGE)
    polyline([(465, 427), (523, 444), (468, 452)], 3.4, dark)
    lower = [(468, 456), (514, 464), (462, 470)]
    polygon(lower, ORANGE_DK)
    polyline([(468, 456), (514, 464), (462, 470)], 3.4, dark)
    thick_line(478, 437, 506, 444.5, 2.4, (255, 208, 126), 0.8)

    # ---- nightcap
    draw_nightcap()

    # ---- scarf tail blowing left
    tail = [(338, 484), (300, 472), (262, 452), (218, 436), (206, 456),
            (246, 476), (290, 496), (336, 510)]
    polygon(tail, (216, 68, 62))
    # tail stripes
    polyline([(272, 460), (264, 488)], 4.6, RED_DK, 0.85)
    polyline([(244, 447), (236, 472)], 4.6, RED_DK, 0.85)
    # fringe
    for (fx, fy, dx, dy) in ((213, 443, -12, -5), (210, 449, -11, 2),
                             (210, 455, -10, 6)):
        thick_line(fx, fy, fx + dx, fy + dy, 3.0, (214, 66, 62))
    close_poly(tail, 4.2, dark)

    # ---- scarf wrapped band
    rrect(323, 480, 500, 526, 20, dark)
    rrect(326.5, 483.5, 496.5, 522.5, 17, RED)
    # scarf folds & highlights
    arc(378, 510, 30, 12, 200, 338, 3.2, RED_DK, 0.85)
    arc(446, 509, 28, 11, 200, 338, 3.2, RED_DK, 0.85)
    arc(408, 490, 54, 8, 202, 338, 3.0, (250, 126, 104), 0.75)
    ellipse(354, 494, 16, 5, (250, 128, 106), 0.5)
    # knot
    ellipse(336, 503, 15.5, 14.0, dark)
    ellipse(336, 503, 11.8, 10.4, (224, 78, 68))

    # ---- warm glow of the mug
    ellipse(322, 626, 64, 58, (255, 170, 96), 0.055)

    # ---- left flipper (behind mug) reaching down to hold cocoa
    arm_l = [(330, 572), (300, 600), (288, 630), (296, 646)]
    polyline(arm_l, 42, dark)
    polyline(arm_l, 33, BODY)
    arc(330, 578, 15, 8, 180, 280, 3.2, BODY_HI, 0.55)

    # ---- mug handle, mug, cocoa
    handle = [(298, 606), (278, 612), (272, 626), (279, 642), (298, 648)]
    polyline(handle, 12, dark)
    polyline(handle, 6.5, (198, 56, 54))
    polyline(handle, 2.4, (250, 124, 104), 0.65)
    # mug body
    rrect(289, 589, 355, 663, 13, dark)
    rrect(293, 593, 351, 659, 10, (214, 70, 62))
    rrect(322, 595, 351, 657, 8, (168, 44, 46), 0.55)
    # cream band on mug
    rect(293.5, 616, 350.5, 630, (247, 236, 214))
    rect(293.5, 616, 350.5, 619, (255, 250, 236), 0.6)
    rect(322, 626, 350.5, 630, (196, 180, 158), 0.55)
    # mug rim outline
    ellipse(322, 594, 33, 10, dark)
    ellipse(322, 595, 28.5, 7.8, (96, 56, 34))
    arc(322, 596, 20, 4.6, 200, 338, 2.4, (164, 108, 72), 0.85)
    ellipse(312, 594, 10, 2.6, (255, 222, 176), 0.45)
    # little warm highlight down the mug's left side
    thick_line(300, 604, 300, 648, 3.6, (255, 146, 118), 0.55)
    # hand tip gripping the mug
    ellipse(301, 642, 21, 14, dark)
    ellipse(301, 642, 17, 10.2, BODY)
    arc(301, 644, 14, 8, 170, 250, 2.8, BODY_HI, 0.55)

    # ---- steam curls
    steam1 = [(312, 582), (300, 566), (315, 550), (303, 535), (310, 523)]
    steam2 = [(332, 582), (342, 566), (328, 551), (338, 538), (332, 527)]
    steam3 = [(322, 580), (319, 568), (325, 558), (320, 548)]
    polyline(steam3, 2.6, (238, 234, 222), 0.42)
    polyline(steam2, 3.0, (238, 234, 222), 0.50)
    polyline(steam1, 3.4, (246, 242, 230), 0.68)
    ellipse(309, 521, 3.2, 2.6, (246, 242, 230), 0.55)
    ellipse(332, 525, 2.8, 2.4, (238, 234, 222), 0.45)

    # ---- right flipper raised toward the lamp
    arm_r = [(476, 582), (506, 560), (534, 538), (551, 518), (557, 507)]
    polyline(arm_r, 43, dark)
    polyline(arm_r, 34, BODY)
    arc(480, 580, 16, 9, 250, 350, 3.2, BODY_HI, 0.5)
    arc(524, 544, 18, 10, 250, 10, 3.0, (255, 184, 104), 0.35)

    # ---- spout of the oil can (pointing at the lamp)
    thick_line(582, 487, 624, 468, 11, dark)
    thick_line(582, 487, 624, 468, 6.0, GOLD)
    thick_line(584, 485, 620, 468, 2.0, (255, 228, 160), 0.75)
    # oil drop about to fall
    ellipse(630, 464, 5.2, 6.4, dark)
    ellipse(630, 464, 3.6, 4.8, (255, 220, 116))
    ellipse(629, 462, 1.4, 1.8, (255, 248, 214), 0.9)
    # can body
    ellipse(573, 495, 23, 28, dark)
    ellipse(573, 495, 18.5, 23.5, (226, 164, 78))
    ellipse(567, 488, 8.5, 12, (255, 214, 136), 0.6)
    ellipse(580, 506, 10, 11, (164, 104, 48), 0.45)
    # can top + handle loop
    ellipse(573, 472, 15.5, 7.5, dark)
    ellipse(573, 472, 11.5, 4.8, (246, 196, 108))
    arc(569, 466, 11, 11, 190, 330, 4.0, dark)
    # hand tip wrapping the can
    ellipse(557, 506, 19.5, 14.5, dark)
    ellipse(557, 506, 15.5, 10.2, BODY)
    arc(557, 508, 13, 8, 170, 260, 2.6, BODY_HI, 0.5)


# ---------------------------------------------------------------- assemble
def render():
    t0 = time.time()
    draw_sky()
    draw_stars()
    draw_moon()
    draw_sea()
    # sleepy boats in the light path
    draw_boat(158, 836, 1.0, -6.0)
    draw_boat(252, 904, 0.66, 7.0)
    draw_beam()
    draw_islet()
    # soft cool moon-backlight so the black penguin pops from the night
    ellipse(400, 566, 190, 268, (72, 112, 168), 0.055)
    ellipse(398, 560, 142, 212, (96, 140, 190), 0.055)
    draw_lighthouse()
    draw_penguin()
    # tiny warm sparkle on the sea where the beam lands
    for (x, y, w, a) in ((96, 872, 22, .28), (126, 888, 16, .22),
                         (74, 904, 26, .20), (220, 952, 18, .20),
                         (282, 972, 14, .16)):
        rrect(x - w * 0.5, y, x + w * 0.5, y + 3.2, 1.6, (255, 226, 160), a)
    print("render %.2fs" % (time.time() - t0), file=sys.stderr)


def downscale():
    out = bytearray(OUT * OUT * 3)
    row_out = OUT * 3
    row_in = W * 3
    for y in range(OUT):
        r0 = (2 * y) * row_in
        r1 = r0 + row_in
        ob = y * row_out
        for x in range(OUT):
            i = r0 + x * 6
            j = r1 + x * 6
            o = ob + x * 3
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3] + 2) >> 2
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4] + 2) >> 2
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5] + 2) >> 2
    return out


def png_bytes(px):
    raw = bytearray()
    for y in range(OUT):
        raw.append(0)
        raw += px[y * OUT * 3:(y + 1) * OUT * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    t0 = time.time()
    render()
    px = downscale()
    data = png_bytes(px)
    outdir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes) in %.2fs" % (path, len(data), time.time() - t0),
          file=sys.stderr)


if __name__ == "__main__":
    main()
