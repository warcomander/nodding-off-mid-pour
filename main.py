#!/usr/bin/env python3
"""Nodding Off Mid-Pour: The Heart Leans Too.

A tiny sleepy owl barista, head nodding sideways mid-pour, sends a wavy
stream of steamed milk into a huge foreground mug. The foam heart leans
crookedly in the same direction as the nodding head, one lobe drooping.
Flat-vector storybook illustration drawn with the Python standard library
only (supersampled span rasterizer + zlib PNG writer). Deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor for antialiasing
SW, SH = W * SS, H * SS
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")

# warm cafe palette
INK      = (74, 44, 32)     # thick outline brown
WALL_TOP = (252, 226, 188)
WALL_BOT = (244, 196, 150)
FLOOR    = (196, 128, 84)
WOOD     = (150, 92, 58)
WOOD_DK  = (116, 66, 40)
CREAM    = (255, 244, 220)
APRON    = (255, 238, 205)
APRON_SH = (240, 214, 170)
OWL      = (158, 104, 66)
OWL_DK   = (122, 76, 46)
OWL_LT   = (214, 164, 112)
FACE     = (255, 236, 204)
BEAK     = (240, 140, 52)
BLUSH    = (244, 150, 130)
STEEL    = (196, 204, 212)
STEEL_DK = (138, 150, 162)
MILK     = (255, 252, 244)
COFFEE   = (122, 72, 40)
COFFEE_LT= (164, 104, 60)
MUG      = (214, 84, 70)    # coral-red ceramic
MUG_DK   = (176, 60, 52)
MUG_LT   = (238, 128, 108)
SUN      = (255, 196, 92)
SKY_TOP  = (255, 214, 160)
SKY_BOT  = (255, 170, 120)
LAMP     = (255, 214, 130)
TEAL     = (74, 140, 140)

canvas = bytearray(SW * SH * 3)


def put_span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def poly(points, col):
    """Scanline polygon fill. points in final-image coordinates."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys))); y1 = min(SH - 1, int(max(ys)) + 1)
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]; x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            put_span(y, int(round(xs[i])), int(round(xs[i + 1])), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    steps = 72
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def rect(x0, y0, x1, y1, col):
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)


def rrect(x0, y0, x1, y1, r, col):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(9):
            a = math.radians(a0 + i * 11.25)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, col)


def thick_line(points, width, col, closed=False):
    """Polyline as swept circles (round joins/caps)."""
    pts = list(points) + ([points[0]] if closed else [])
    r = width / 2.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.0, r * 0.5)))
        for i in range(steps + 1):
            t = i / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col)


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def outlined_ellipse(cx, cy, rx, ry, fill, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def outlined_poly(points, fill, ow=7):
    poly(points, fill)
    thick_line(points, ow * 1.6, INK, closed=True)


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        for yy in range(y * SS, (y + 1) * SS):
            put_span(yy, 0, SW - 1, col)
    # floor
    rect(0, 900, W, H, FLOOR)
    thick_line([(0, 900), (W, 900)], 6, INK)
    for x in range(60, W, 170):
        thick_line([(x, 1024), (x + 70, 902)], 4, WOOD_DK)
    # dawn window, arched, top right
    win = [(668, 452), (668, 210)] + \
          [(668 + 150 + 150 * math.cos(math.radians(180 - i * 9)),
            210 - 132 * math.sin(math.radians(i * 9))) for i in range(21)] + \
          [(968, 452)]
    poly(win, INK)
    win2 = [(684, 452), (684, 214)] + \
           [(818 + 134 * math.cos(math.radians(180 - i * 9)),
             214 - 116 * math.sin(math.radians(i * 9))) for i in range(21)] + \
           [(952, 452)]
    poly(win2, SKY_BOT)
    # sky bands + sun + rooftops inside window
    poly([(684, 452), (684, 300), (952, 300), (952, 452)], (255, 186, 128))
    circle(818, 330, 62, SUN)
    circle(818, 330, 62, SUN)
    thick_line([(818, 268), (818, 452)], 10, INK)
    thick_line([(684, 330), (952, 330)], 10, INK)
    poly([(684, 452), (684, 408), (770, 408), (770, 452)], (190, 110, 84))
    poly([(866, 452), (866, 420), (952, 420), (952, 452)], (176, 98, 76))
    rect(652, 452, 984, 472, WOOD)
    thick_line([(652, 452), (984, 452)], 6, INK)
    # hanging lamp top left
    thick_line([(565, 0), (565, 92)], 7, INK)
    poly([(499, 170), (631, 170), (593, 90), (537, 90)], INK)
    poly([(511, 162), (619, 162), (587, 98), (543, 98)], TEAL)
    ellipse(565, 174, 44, 16, LAMP)
    circle(565, 180, 17, (255, 240, 190))
    for dx, dy in ((-86, 30), (86, 30), (-64, 76), (64, 76)):
        thick_line([(565 + dx * 0.72, 170 + dy * 0.72),
                    (565 + dx, 170 + dy)], 6, SUN)


def counter():
    # cafe counter front, right of the owl; mug sits in front of it
    rect(452, 548, W, 1024, WOOD)
    rect(452, 548, W, 596, WOOD_DK)
    thick_line([(452, 548), (W, 548)], 8, INK)
    thick_line([(452, 596), (W, 596)], 6, INK)
    for x in range(540, W, 150):
        thick_line([(x, 620), (x, 1010)], 5, WOOD_DK)


def stool():
    # tall stool the tiny owl stands on, fully visible left of counter
    ellipse(318, 724, 128, 30, INK)
    ellipse(318, 718, 128, 30, WOOD)
    ellipse(318, 714, 104, 22, (176, 116, 76))
    for x0, x1 in ((238, 214), (398, 422)):
        thick_line([(x0, 730), (x1, 968)], 20, INK)
        thick_line([(x0, 730), (x1, 968)], 12, WOOD_DK)
    thick_line([(226, 876), (412, 876)], 14, INK)
    thick_line([(226, 876), (412, 876)], 8, WOOD_DK)


def owl():
    # tail feathers peeking left
    poly([(232, 560), (150, 640), (176, 676), (258, 612)], OWL_DK)
    thick_line([(232, 560), (150, 640), (176, 676), (258, 612)], 9, INK, True)
    # body: small round body, head merged, leaning/nodding to the right
    outlined_ellipse(318, 520, 128, 158, OWL, rot=0.10)
    # belly
    ellipse(330, 566, 84, 104, OWL_LT, rot=0.10)
    # feet on the stool seat
    for fx in (272, 366):
        ellipse(fx, 706, 34, 15, INK)
        ellipse(fx, 703, 32, 13, BEAK)
        for dx in (-16, 0, 16):
            thick_line([(fx + dx, 696), (fx + dx, 712)], 4, INK)
    # ---- oversized apron pooling at the feet ----
    # neck strap
    thick_line([(272, 420), (318, 452), (368, 424)], 12, APRON_SH)
    apron = [(262, 446), (382, 438), (424, 628), (466, 700), (424, 738),
             (368, 722), (322, 744), (268, 724), (212, 740), (172, 708),
             (216, 640)]
    outlined_poly(apron, APRON, ow=6)
    # pooling folds spilling over the stool seat
    for pts in ([(258, 690), (236, 724), (268, 732)],
                [(330, 700), (322, 732), (356, 728)],
                [(402, 686), (428, 716), (398, 730)]):
        thick_line(pts, 6, APRON_SH)
    ellipse(322, 730, 150, 22, APRON)
    thick_line(bez((176, 724), (260, 752), (386, 752), (466, 716)), 7, INK)
    for dx in (206, 322, 438):  # pooled cloth draping over the seat edge
        ellipse(dx, 738, 44, 26, APRON)
        thick_line(bez((dx - 44, 730), (dx - 20, 760), (dx + 20, 760),
                       (dx + 44, 728)), 6, INK)
        thick_line([(dx - 14, 716), (dx - 10, 748)], 5, APRON_SH)
        thick_line([(dx + 16, 714), (dx + 12, 746)], 5, APRON_SH)
    for fx in (266, 380):  # toes peeking out from the pooled apron
        ellipse(fx, 756, 26, 11, INK); ellipse(fx, 753, 24, 9, BEAK)
    # apron pocket + waist ties
    rrect(292, 586, 362, 648, 12, APRON_SH)
    thick_line([(292, 598), (362, 598)], 6, INK)
    thick_line([(240, 540), (196, 572), (214, 600)], 10, APRON_SH)
    # ---- head, nodding sideways (tilted right, toward the mug) ----
    hx, hy = 348, 322
    # ruffled tufts: three spikes, the right ones flopping with the nod
    tufts = [([(258, 250), (214, 196), (252, 182), (240, 140), (292, 186),
               (300, 150), (322, 208)], OWL),
             ([(330, 212), (330, 138), (362, 176), (380, 128), (404, 196),
               (430, 158), (438, 228)], OWL_DK),
             ([(420, 240), (478, 196), (466, 238), (512, 228), (472, 282)], OWL)]
    for pts, col in tufts:
        outlined_poly(pts, col, ow=6)
    outlined_ellipse(hx, hy, 142, 126, OWL, rot=0.30)
    # cream face disc, shifted with the nod
    ellipse(hx + 20, hy + 22, 108, 92, FACE, rot=0.30)
    # brow feather scallops
    for bx, by in ((280, 256), (348, 248), (416, 282)):
        thick_line(bez((bx - 30, by), (bx - 8, by - 18),
                       (bx + 14, by - 16), (bx + 32, by + 2)), 7, OWL_DK)
    # left eye: fully shut, a happy sleepy curve
    thick_line(bez((266, 314), (290, 336), (324, 338), (346, 314)), 13, INK)
    # right eye: half-shut -- heavy lid over a crescent pupil
    ellipse(426, 354, 34, 36, INK)
    ellipse(426, 354, 30, 32, (255, 255, 255))
    circle(430, 366, 15, INK)
    circle(435, 360, 5, (255, 255, 255))
    # drooping lid covering the top half
    lid = bez((390, 346), (406, 316), (450, 314), (464, 344)) + \
          bez((464, 344), (442, 360), (410, 360), (390, 346))
    poly(lid, OWL_DK)
    thick_line(bez((390, 346), (412, 362), (444, 360), (464, 344)), 11, INK)
    # tiny beak, slightly open in a sleepy yawn-ish point
    outlined_poly([(360, 376), (396, 378), (376, 410)], BEAK, ow=5)
    # blush
    ellipse(290, 370, 26, 14, BLUSH, rot=0.2)
    ellipse(454, 396, 24, 13, BLUSH, rot=0.2)
    # ---- wings: left drooping, right stretched out holding pitcher ----
    wing_l = bez((226, 470), (168, 540), (182, 626), (238, 656)) + \
             bez((238, 656), (252, 580), (252, 516), (226, 470))
    outlined_poly(wing_l, OWL_DK, ow=6)
    for i in range(3):
        thick_line(bez((206 + i * 14, 560 + i * 8), (200 + i * 14, 606),
                       (214 + i * 12, 632), (232 + i * 8, 640)), 5, OWL)
    wing_r = bez((420, 452), (500, 404), (562, 420), (576, 478)) + \
             bez((576, 478), (512, 522), (448, 524), (420, 498))
    outlined_poly(wing_r, OWL_DK, ow=6)
    for i in range(3):
        thick_line(bez((452 + i * 26, 462 + i * 6), (492 + i * 24, 452),
                       (528 + i * 16, 462), (548 + i * 8, 484)), 5, OWL_LT)


def pitcher():
    # steel pitcher tilted hard, spout low toward the mug, both wings on it
    body = [(548, 398), (648, 430), (624, 548), (536, 522)]
    outlined_poly(body, STEEL, ow=6)
    # milk surface inside the tilted mouth
    ellipse(598, 414, 54, 17, MILK, rot=0.30)
    thick_line(bez((548, 398), (592, 382), (632, 404), (648, 430)), 8, INK)
    # spout lip pointing down-right
    poly([(648, 430), (688, 466), (640, 478)], STEEL_DK)
    thick_line([(648, 430), (688, 466), (640, 478)], 8, INK, True)
    # handle on the left, gripped by the wing
    thick_line(bez((548, 420), (500, 436), (502, 500), (540, 514)), 15, INK)
    thick_line(bez((548, 420), (500, 436), (502, 500), (540, 514)), 8, STEEL_DK)
    # shine
    thick_line(bez((574, 438), (566, 478), (564, 506), (570, 528)), 10,
               (232, 240, 246))
    # wing tips wrapping the pitcher (second wing over the handle)
    ellipse(548, 512, 34, 20, OWL_DK, rot=0.5)
    thick_line(bez((520, 500), (548, 524), (578, 522), (592, 502)), 6, INK)


def mug_and_heart():
    cx = 688
    # saucer
    ellipse(cx, 972, 330, 44, INK)
    ellipse(cx, 966, 330, 44, CREAM)
    ellipse(cx, 962, 240, 30, APRON_SH)
    # handle, big, on the right
    thick_line(bez((952, 700), (1030, 730), (1030, 856), (946, 892)), 46, INK)
    thick_line(bez((952, 700), (1030, 730), (1030, 856), (946, 892)), 30, MUG)
    # mug body: huge foreground trapezoid with rounded belly
    body = bez((408, 646), (420, 830), (470, 946), (560, 962)) + \
           bez((560, 962), (660, 976), (760, 976), (828, 958)) + \
           bez((828, 958), (930, 936), (962, 820), (968, 646))
    poly(body, MUG)
    thick_line(body, 13, INK)
    # belly highlight + stripe
    thick_line(bez((486, 700), (496, 820), (530, 906), (584, 934)), 26, MUG_LT)
    # foam surface: wide ellipse, coffee with cream rim
    outlined_ellipse(cx, 646, 282, 104, CREAM, ow=7)
    ellipse(cx, 646, 258, 90, COFFEE)
    ellipse(cx - 30, 640, 210, 70, COFFEE_LT)
    # ---- the crooked heart: leaning right, same way as the nod ----
    heart = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t) -
             2 * math.cos(3 * t) - math.cos(4 * t))
        if x > 0:            # right lobe tiny, squished, drooping low
            x *= 0.64
            y -= 3.4
        else:                # left lobe big and round
            x *= 1.06
        heart.append((x, -y))
    # scale, squash to foam perspective, rotate clockwise (lean right)
    ang = math.radians(20)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for x, y in heart:
        x *= 9.6; y *= 5.5
        x += y * 0.16  # point bends sideways, heart slumping right
        pts.append((cx + 18 + x * ca - y * sa, 640 + x * sa + y * ca))
    poly(pts, MILK)
    thick_line(pts, 7, (196, 132, 84), closed=True)
    # a dribble escaping the drooping lobe
    ellipse(cx + 178, 692, 15, 9, MILK, rot=0.5)
    circle(cx + 204, 704, 7, MILK)


def pour_stream():
    # wavy, wavering stream from spout to foam -- never a straight line
    pts = []
    for i in range(41):
        t = i / 40
        x = 682 + (726 - 682) * t + 24 * math.sin(t * 9.0) * (1 - t * 0.4)
        y = 472 + (618 - 472) * t
        pts.append((x, y))
    thick_line(pts, 17, INK)
    thick_line(pts, 11, MILK)
    # splash where it lands, just above the heart's high lobe
    ellipse(726, 622, 30, 11, MILK)
    for dx, dy in ((-38, -14), (40, -18), (6, -30)):
        circle(726 + dx, 622 + dy, 7, MILK)


def zzz():
    # three Z letters drifting up from the nodding head
    for (x, y, s, wdt) in ((238, 176, 34, 13), (186, 104, 46, 16),
                           (116, 22, 58, 19)):
        pts = [(x, y), (x + s, y), (x, y + s), (x + s, y + s)]
        thick_line(pts, wdt + 7, INK)
        thick_line(pts, wdt, (255, 250, 238))
    # nodding motion arcs beside the head
    for r in (52, 84):
        pts = [(500 + r * math.cos(math.radians(a)),
                300 + r * math.sin(math.radians(a)))
               for a in range(-38, 42, 8)]
        thick_line(pts, 9, (214, 164, 112))


def render():
    background()
    counter()
    stool()
    owl()
    mug_and_heart()
    pitcher()
    pour_stream()
    zzz()
    # downsample 2x2 -> 1024x1024 RGB rows
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            raw.append((canvas[i0] + canvas[i0 + 3] +
                        canvas[i1] + canvas[i1 + 3]) >> 2)
            raw.append((canvas[i0 + 1] + canvas[i0 + 4] +
                        canvas[i1 + 1] + canvas[i1 + 4]) >> 2)
            raw.append((canvas[i0 + 2] + canvas[i0 + 5] +
                        canvas[i1 + 2] + canvas[i1 + 5]) >> 2)
    return bytes(raw)


def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    write_png(OUT, render())
