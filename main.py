#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art.

Pure-stdlib deterministic raster illustration. Draws at 2x supersampling
with scanline span fills, downsamples, and encodes a PNG by hand.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2
CW = W * SS
CH = H * SS
canvas = bytearray(CW * CH * 3)


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette
CREAM = C("#f6dfba")
CREAM2 = C("#efd3a4")
PEACH = C("#ffd9a8")
SKY = C("#ffe9c4")
SUN = C("#ffb84d")
WOOD = C("#9a6238")
WOOD_D = C("#7c4a28")
WOOD_L = C("#b57e4c")
BROWN = C("#8a5a38")
BROWN_D = C("#6e4226")
BROWN_L = C("#a9764b")
FACE = C("#f3dfc0")
BELLY = C("#f8ecd4")
TEAL = C("#2e7f7a")
TEAL_D = C("#22655f")
TEAL_L = C("#43a198")
CORAL = C("#d95f4b")
CORAL_D = C("#b94736")
COFFEE = C("#5a3620")
COFFEE_L = C("#7a4a2a")
FOAM = C("#fff6e6")
MILK = C("#fffdf6")
STEEL = C("#c9d4d8")
STEEL_D = C("#93a7ae")
STEEL_L = C("#e8f0f2")
INK = C("#3a2a20")
PINK = C("#f2a18e")
ORANGE = C("#f08c2e")
WHITE = C("#ffffff")
CHALK = C("#33524e")
LEAF = C("#6fae6a")
RED = C("#c94f42")


def span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0))
    x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS, col)


def rrect(x, y, w, h, r, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        oy = yy / SS
        dy = 0.0
        if oy < y + r:
            dy = (y + r) - oy
        elif oy > y + h - r:
            dy = oy - (y + h - r)
        inset = 0.0
        if dy > 0:
            inset = r - math.sqrt(max(0.0, r * r - dy * dy))
        span(yy, (x + inset) * SS, (x + w - inset) * SS, col)


def ellipse(cx, cy, rx, ry, col):
    y0 = int((cy - ry) * SS)
    y1 = int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def polygon(points, col):
    ys = [p[1] for p in points]
    y0 = int(min(ys) * SS)
    y1 = int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        oy = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= oy < yy2) or (yy2 <= oy < yy1):
                xs.append(x1 + (oy - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * SS, xs[i + 1] * SS, col)


def capsule(x1, y1, x2, y2, w, col):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / 3))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)


def polyline(points, w, col):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0],
                points[i + 1][1], w, col)


def bezier(p0, p1, p2, p3, w, col, steps=60):
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        capsule(prev[0], prev[1], x, y, w, col)
        prev = (x, y)


def arc(cx, cy, rx, ry, a0, a1, w, col, steps=48):
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            capsule(prev[0], prev[1], p[0], p[1], w, col)
        prev = p


def heart(cx, cy, scale, col, tilt_deg=0.0, lopsided=0.0, squash=1.0):
    pts = []
    tilt = math.radians(tilt_deg)
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        # lopsided: stretch the left lobe, shrink the right one
        if x < 0:
            x *= 1.0 + lopsided
            y *= 1.0 + lopsided * 0.35
        else:
            x *= 1.0 - lopsided * 0.75
            y *= 1.0 - lopsided * 0.55
        x *= scale
        y *= -scale * squash
        xr = x * math.cos(tilt) - y * math.sin(tilt)
        yr = x * math.sin(tilt) + y * math.cos(tilt)
        pts.append((cx + xr, cy + yr))
    polygon(pts, col)
    return pts


FONT = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def text(s, x, y, px, col):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            for col_i in range(5):
                if glyph[row][col_i] == "1":
                    rrect(cx + col_i * px, y + row * px, px * 0.92,
                          px * 0.92, px * 0.3, col)
        cx += px * 6.2


def draw_background():
    rect(0, 0, W, H, CREAM)
    # soft wall stripes
    for x in range(0, W, 128):
        rect(x, 0, 54, 780, CREAM2)
    # arched morning window, left
    rrect(58, 78, 272, 392, 120, WOOD)
    rrect(76, 96, 236, 356, 104, SKY)
    circle(238, 196, 52, SUN)
    circle(238, 196, 70, C("#ffd27a"))
    circle(238, 196, 52, SUN)
    ellipse(140, 452, 62, 34, C("#f4b183"))
    ellipse(252, 458, 58, 30, C("#e99a6b"))
    ellipse(128, 330, 44, 17, WHITE)
    ellipse(158, 318, 34, 15, WHITE)
    rect(184, 96, 12, 356, WOOD)
    rect(76, 268, 236, 12, WOOD)
    # sleepy birds outside
    polyline([(112, 176), (128, 164), (144, 176)], 6, BROWN_D)
    polyline([(150, 142), (162, 133), (174, 142)], 5, BROWN_D)
    # chalkboard menu, right
    rrect(676, 92, 292, 238, 18, WOOD)
    rrect(692, 108, 260, 206, 12, CHALK)
    text("FIRST", 722, 132, 7, FOAM)
    text("LATTE!", 700, 196, 7, FOAM)
    heart(822, 282, 1.7, PINK, tilt_deg=16, lopsided=0.45)
    # hanging lamps
    for lx in (430, 610):
        rect(lx - 3, 0, 6, 92, INK)
        polygon([(lx - 58, 150), (lx + 58, 150), (lx + 26, 92),
                 (lx - 26, 92)], TEAL)
        ellipse(lx, 152, 58, 13, TEAL_D)
        circle(lx, 166, 20, SUN)
    # shelf with cups and jars
    rect(664, 392, 306, 16, WOOD)
    rect(664, 408, 306, 8, WOOD_D)
    for i, col in enumerate((CORAL, TEAL_L, SUN, PINK)):
        x = 692 + i * 66
        rrect(x, 344, 44, 48, 8, col)
        arc(x + 48, 368, 13, 15, -80, 80, 7, col)
    # plant on the windowsill
    polygon([(96, 486), (158, 486), (148, 540), (106, 540)], CORAL)
    for dx, dy in ((-26, -34), (0, -48), (26, -34), (-12, -22), (14, -24)):
        ellipse(127 + dx, 486 + dy, 15, 26, LEAF)


def draw_counter():
    rect(0, 782, W, 242, WOOD)
    rect(0, 782, W, 26, WOOD_L)
    rect(0, 806, W, 8, WOOD_D)
    for x in range(70, W, 190):
        rrect(x, 848, 140, 132, 14, WOOD_D)
        rrect(x + 12, 860, 116, 108, 10, WOOD)
    ellipse(430, 800, 250, 30, C("#8a552e"))
    ellipse(768, 936, 216, 34, C("#8a552e"))


def draw_owl():
    # tail feathers peeking out
    polygon([(300, 770), (356, 770), (330, 856)], BROWN_D)
    polygon([(470, 770), (526, 770), (500, 856)], BROWN_D)
    # ruffled ear tufts
    polygon([(252, 330), (206, 196), (300, 252), (286, 176),
             (356, 262), (330, 330)], BROWN_D)
    polygon([(574, 330), (620, 196), (526, 252), (540, 176),
             (470, 262), (496, 330)], BROWN_D)
    polygon([(262, 318), (232, 226), (302, 268), (300, 216),
             (344, 282)], BROWN_L)
    polygon([(564, 318), (594, 226), (524, 268), (526, 216),
             (482, 282)], BROWN_L)
    # round body
    ellipse(413, 556, 228, 268, BROWN)
    ellipse(413, 556, 228, 268, BROWN)
    # speckled feather scallops on the body sides
    for row in range(4):
        for col_i in range(3):
            x = 232 + col_i * 34
            y = 520 + row * 62
            arc(x, y, 20, 15, 15, 165, 7, BROWN_L)
            arc(594 - col_i * 34, y, 20, 15, 15, 165, 7, BROWN_L)
    # belly
    ellipse(413, 664, 152, 176, BELLY)
    # face disc
    ellipse(413, 438, 182, 158, FACE)
    ellipse(332, 452, 96, 104, FACE)
    ellipse(494, 452, 96, 104, FACE)
    # brow feathers, one drooping lower (sleepy)
    arc(332, 372, 74, 40, 190, 330, 15, BROWN_L)
    arc(494, 388, 74, 40, 210, 350, 15, BROWN_L)
    # wide eye (left), glancing toward the mug
    circle(332, 452, 56, WHITE)
    circle(348, 464, 30, INK)
    circle(358, 452, 11, WHITE)
    circle(338, 478, 6, WHITE)
    # half-shut eye (right): lid pulled most of the way down
    circle(494, 452, 56, WHITE)
    circle(506, 470, 28, INK)
    circle(515, 460, 10, WHITE)
    polygon([(432, 398), (556, 398), (556, 468), (520, 488),
             (470, 488), (432, 466)], FACE)
    arc(494, 446, 58, 44, 18, 162, 10, BROWN_D)
    for dx in (-38, 0, 38):
        capsule(494 + dx, 486, 494 + dx - 6, 504, 7, BROWN_D)
    # blush and beak
    ellipse(272, 528, 34, 19, PINK)
    ellipse(554, 528, 34, 19, PINK)
    polygon([(382, 502), (444, 502), (413, 544)], ORANGE)
    polygon([(382, 502), (444, 502), (413, 522)], C("#f7a94b"))
    # droopy striped nightcap on one tuft
    polygon([(300, 250), (392, 196), (452, 262), (360, 306)], TEAL)
    polygon([(330, 230), (392, 196), (420, 232), (356, 264)], TEAL_L)
    bezier((452, 262), (516, 300), (528, 356), (500, 398), 34, TEAL)
    circle(498, 408, 26, FOAM)
    rrect(292, 272, 176, 34, 16, FOAM)
    # sleepy Zzz drifting up
    for (zx, zy, s, wdt) in ((578, 372, 24, 9), (612, 322, 32, 11),
                             (622, 258, 40, 12)):
        polyline([(zx, zy), (zx + s, zy), (zx, zy + s), (zx + s, zy + s)],
                 wdt, TEAL_D)


def draw_apron_and_wings():
    # apron straps
    capsule(348, 572, 376, 638, 24, TEAL_D)
    capsule(478, 572, 450, 638, 24, TEAL_D)
    # apron body over the belly
    polygon([(300, 626), (526, 626), (560, 838), (266, 838)], TEAL)
    rrect(292, 610, 242, 44, 20, TEAL)
    polygon([(300, 626), (526, 626), (536, 700), (290, 700)], TEAL_L)
    # waist ties and pocket
    capsule(272, 712, 206, 752, 18, TEAL_D)
    capsule(554, 712, 614, 748, 18, TEAL_D)
    rrect(356, 726, 116, 84, 14, TEAL_D)
    rrect(366, 736, 96, 64, 10, TEAL)
    heart(414, 764, 1.15, FOAM, tilt_deg=12, lopsided=0.4)
    # left wing resting on the counter, a little limp
    bezier((238, 590), (176, 680), (182, 770), (262, 806), 86, BROWN)
    for i in range(3):
        arc(226 + i * 8, 716 + i * 26, 34, 22, 30, 150, 7, BROWN_D)
    # right wing reaching out to hold the pitcher
    bezier((566, 606), (636, 580), (664, 548), (676, 512), 84, BROWN)
    arc(612, 566, 40, 26, 200, 330, 7, BROWN_D)
    arc(640, 540, 34, 22, 200, 330, 7, BROWN_D)
    # feet on the counter
    for fx in (330, 496):
        for toe in (-26, 0, 26):
            capsule(fx, 838, fx + toe, 868, 17, ORANGE)


def draw_pitcher_and_mug():
    # saucer
    ellipse(768, 928, 208, 40, C("#e8d9bd"))
    ellipse(768, 920, 208, 40, FOAM)
    ellipse(768, 918, 150, 27, C("#e8d9bd"))
    # mug handle behind the body
    arc(916, 792, 62, 82, -78, 78, 34, CORAL_D)
    arc(916, 792, 62, 82, -78, 78, 22, CORAL)
    # mug body
    polygon([(602, 692), (934, 692), (906, 902), (630, 902)], CORAL)
    polygon([(602, 692), (700, 692), (682, 902), (630, 902)], CORAL_D)
    ellipse(768, 900, 138, 26, CORAL_D)
    # a sleepy face printed on the mug
    arc(716, 806, 26, 18, 15, 165, 8, FOAM)
    arc(820, 806, 26, 18, 15, 165, 8, FOAM)
    arc(768, 838, 20, 14, 20, 160, 8, FOAM)
    # coffee surface
    ellipse(768, 692, 168, 64, FOAM)
    ellipse(768, 692, 156, 57, COFFEE)
    ellipse(768, 688, 156, 54, COFFEE_L)
    ellipse(768, 692, 146, 50, COFFEE)
    # THE crooked heart: one fat lobe, one shrivelled lobe, tilted,
    # with a dribble escaping toward the rim
    heart(772, 690, 5.3, FOAM, tilt_deg=15, lopsided=0.4, squash=0.52)
    circle(664, 716, 13, FOAM)
    circle(638, 726, 8, FOAM)
    circle(862, 664, 9, FOAM)
    # milk stream arcing from the spout into the heart
    bezier((694, 562), (716, 608), (732, 640), (740, 680), 21, MILK)
    bezier((694, 562), (716, 608), (732, 640), (740, 680), 11, WHITE)
    circle(716, 604, 7, MILK)
    circle(756, 640, 6, MILK)
    # tilted steel pitcher, gripped by the wing
    polygon([(646, 470), (792, 420), (826, 540), (700, 596),
             (648, 556)], STEEL)
    polygon([(646, 470), (700, 452), (724, 596), (700, 596),
             (648, 556)], STEEL_L)
    polygon([(646, 470), (792, 420), (806, 472), (668, 522)], STEEL_D)
    ellipse(719, 446, 76, 22, MILK)
    # spout lip pointing down at the mug
    polygon([(648, 520), (700, 556), (706, 540), (664, 500)], STEEL_D)
    # pitcher handle
    arc(812, 486, 44, 58, -70, 80, 20, STEEL_D)
    # wing tips wrapped over the pitcher
    for i in range(3):
        capsule(664 + i * 26, 520 - i * 6, 690 + i * 26, 562 - i * 4,
                24, BROWN)
    # steam curls
    bezier((668, 640), (636, 584), (688, 548), (660, 492), 13,
           C("#ffffff"))
    bezier((856, 636), (888, 580), (838, 544), (864, 490), 13,
           C("#ffffff"))
    bezier((668, 640), (636, 584), (688, 548), (660, 492), 6,
           C("#f3e2c2"))
    bezier((856, 636), (888, 580), (838, 544), (864, 490), 6,
           C("#f3e2c2"))


def draw_props():
    # croissant on a plate, left of the mug
    ellipse(150, 902, 104, 26, FOAM)
    ellipse(150, 896, 104, 26, C("#e8d9bd"))
    bezier((66, 884), (110, 838), (196, 838), (236, 884), 52,
           C("#d99a4e"))
    for x in (104, 150, 196):
        arc(x, 862, 20, 26, 200, 340, 8, C("#b57a34"))
    # scattered coffee beans
    for (bx, by, ang) in ((556, 922, 24), (596, 948, -18), (516, 952, 40),
                          (956, 956, 12), (120, 962, -30)):
        ellipse(bx, by, 17, 12, COFFEE)
        a = math.radians(ang)
        capsule(bx - 12 * math.cos(a), by - 12 * math.sin(a),
                bx + 12 * math.cos(a), by + 12 * math.sin(a), 5, COFFEE_L)
    # spoon resting on the saucer
    capsule(880, 946, 962, 982, 13, STEEL)
    ellipse(972, 986, 24, 15, STEEL_L)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (canvas[i0] + canvas[i0 + 3] + canvas[i1]
                      + canvas[i1 + 3] + 2) >> 2
            out[j + 1] = (canvas[i0 + 1] + canvas[i0 + 4] + canvas[i1 + 1]
                          + canvas[i1 + 4] + 2) >> 2
            out[j + 2] = (canvas[i0 + 2] + canvas[i0 + 5] + canvas[i1 + 2]
                          + canvas[i1 + 5] + 2) >> 2
    return out


def encode_png(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_background()
    draw_counter()
    draw_owl()
    draw_apron_and_wings()
    draw_pitcher_and_mug()
    draw_props()
    png = encode_png(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    with open(path, "rb") as f:
        back = f.read()
    assert back == png, "read-back mismatch"
    assert back[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(back) <= 1048576, "over 1 MiB"
    print(f"wrote {path}: {W}x{H}, {len(back)} bytes")


if __name__ == "__main__":
    main()
