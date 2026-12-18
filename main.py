#!/usr/bin/env python3
"""A tiny flour-dusted robot, one arm swallowed by a giant oven mitt,
proudly holding up a hilariously lopsided sourdough loaf.
Procedural 1024x1024 PNG, Python stdlib only, deterministic."""
import math
import os
import struct
import zlib

S = 2                      # supersample factor for clean edges
W = H = 1024
SW, SH = W * S, H * S
px = bytearray(SW * SH * 3)

# palette
INK    = (38, 34, 48)
WALL_T = (24, 74, 84)
WALL_B = (16, 52, 66)
GLOW   = (255, 214, 150)
WOOD   = (146, 92, 54)
WOOD_D = (116, 70, 40)
RED    = (214, 58, 54)
RED_L  = (232, 96, 82)
RED_D  = (168, 38, 42)
CREAM  = (252, 240, 214)
WHITE  = (250, 248, 242)
METAL  = (214, 228, 226)
METAL_D = (150, 178, 180)
MINT   = (94, 196, 178)
FACE   = (26, 42, 58)
GOLD   = (222, 152, 72)
GOLD_L = (240, 184, 102)
GOLD_D = (178, 106, 44)
CRUMB  = (250, 226, 178)
PINK   = (250, 150, 150)
FLOUR  = (255, 252, 244)


def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def _blend_span(y, x0, x1, col, a):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    for x in range(x0, x1 + 1):
        i = (y * SW + x) * 3
        px[i]     = int(px[i]     * (1 - a) + col[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + col[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + col[2] * a)


def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, int(x * S), int((x + w) * S) - 1, col)


def ellipse(cx, cy, rx, ry, col, alpha=1.0, gingham=0):
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
    for yy in range(y0, y1 + 1):
        t = ((yy / S) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = int((cx - dx) * S), int((cx + dx) * S)
        if gingham:
            step = gingham * S
            x = x0
            while x <= x1:
                seg_end = min(x1, ((x // step) + 1) * step - 1)
                check = ((x // step) + (yy // step)) % 2
                _span(yy, x, seg_end, RED_L if check else RED)
                x = seg_end + 1
        elif alpha < 1.0:
            _blend_span(yy, x0, x1, col, alpha)
        else:
            _span(yy, x0, x1, col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col)


def poly(points, col):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, int(nodes[i]), int(nodes[i + 1]), col)


def capsule(x1, y1, x2, y2, r, col):
    pad = r + 2
    xa, xb = int((min(x1, x2) - pad) * S), int((max(x1, x2) + pad) * S)
    ya, yb = int((min(y1, y2) - pad) * S), int((max(y1, y2) + pad) * S)
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for yy in range(ya, yb + 1):
        fy = yy / S
        run = None
        for xx in range(xa, xb + 1):
            fx = xx / S
            t = max(0.0, min(1.0, ((fx - x1) * dx + (fy - y1) * dy) / length2))
            d2 = (fx - (x1 + t * dx)) ** 2 + (fy - (y1 + t * dy)) ** 2
            if d2 <= r * r:
                if run is None:
                    run = xx
            elif run is not None:
                _span(yy, run, xx - 1, col)
                run = None
        if run is not None:
            _span(yy, run, xb, col)


def arc(cx, cy, r, a0, a1, thick, col):
    steps = 60
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], thick, col)
        prev = p


def star(cx, cy, r, col):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    poly(pts, col)


def heart(cx, cy, r, col):
    ellipse(cx - r * 0.52, cy - r * 0.3, r * 0.58, r * 0.58, col)
    ellipse(cx + r * 0.52, cy - r * 0.3, r * 0.58, r * 0.58, col)
    poly([(cx - r * 1.05, cy - r * 0.05), (cx + r * 1.05, cy - r * 0.05),
          (cx, cy + r * 1.15)], col)


# ---------- scene ----------
# wall gradient + warm spotlight
for yy in range(SH):
    t = yy / SH
    col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
    _span(yy, 0, SW - 1, col)
for _r in range(480, 240, -16):
    ellipse(540, 430, _r, _r * 0.86, GLOW, alpha=0.022)

# quiet shelf silhouettes, top corners only
for sx in (70, 150, 830, 915):
    rrect(sx, 96, 52, 78, 12, (20, 62, 72))
    rect(sx + 8, 82, 36, 16, (20, 62, 72))
rect(48, 176, 210, 12, (20, 62, 72))
rect(806, 176, 190, 12, (20, 62, 72))

# counter
rect(0, 800, 1024, 224, WOOD)
rect(0, 800, 1024, 16, (172, 114, 68))
for gy in (862, 922, 982):
    rect(0, gy, 1024, 5, WOOD_D)
ellipse(270, 858, 230, 34, INK, alpha=0.28)     # mitt shadow
ellipse(565, 848, 165, 28, INK, alpha=0.28)     # robot shadow

# flour footprints wandering in from the left
for i, (fx, fy) in enumerate([(96, 952), (168, 918), (238, 950),
                              (312, 916), (388, 946), (458, 914)]):
    ellipse(fx, fy, 24, 9, FLOUR, alpha=0.5)
    ellipse(fx + 28, fy - 13, 15, 7, FLOUR, alpha=0.38)

# ---------- the giant oven mitt (left arm swallowed whole) ----------
ellipse(238, 648, 166, 226, INK)                       # outline
ellipse(386, 706, 74, 98, INK)                         # thumb outline
ellipse(238, 648, 154, 214, RED, gingham=34)           # gingham body
ellipse(386, 706, 62, 86, RED, gingham=34)             # thumb
ellipse(186, 556, 66, 104, WHITE, alpha=0.08)          # sheen
# stitched seam, dashed cream line inside the edge
for i in range(34):
    a = 2 * math.pi * i / 34
    if i % 2 == 0:
        x1 = 238 + 128 * math.cos(a); y1 = 648 + 188 * math.sin(a)
        a2 = a + 0.09
        capsule(x1, y1, 238 + 128 * math.cos(a2), 648 + 188 * math.sin(a2),
                4, CREAM)
# cuff where the little arm disappears
capsule(486, 548, 392, 496, 21, INK)
capsule(486, 548, 392, 496, 15, METAL_D)
rrect(322, 428, 168, 92, 26, INK)
rrect(330, 436, 152, 76, 20, CREAM)
for cx in (362, 398, 434):
    rect(cx, 436, 13, 76, RED)
ellipse(404, 452, 60, 18, FLOUR, alpha=0.8)            # flour on cuff

# ---------- robot ----------
# legs and feet
capsule(522, 664, 516, 792, 20, INK); capsule(522, 664, 516, 792, 14, METAL_D)
capsule(606, 664, 616, 792, 20, INK); capsule(606, 664, 616, 792, 14, METAL_D)
ellipse(508, 812, 52, 24, INK); ellipse(508, 806, 46, 20, RED)
ellipse(626, 812, 52, 24, INK); ellipse(626, 806, 46, 20, RED)
# raised right arm (drawn before loaf, hand after)
capsule(638, 548, 728, 430, 21, INK)
capsule(638, 548, 728, 430, 15, METAL_D)
# body + apron
rrect(468, 472, 196, 216, 54, INK)
rrect(476, 480, 180, 200, 48, MINT)
poly([(512, 512), (622, 512), (646, 676), (488, 676)], CREAM)
capsule(512, 512, 488, 676, 5, (226, 204, 168))
capsule(622, 512, 646, 676, 5, (226, 204, 168))
rrect(536, 606, 62, 48, 10, (240, 222, 188))
heart(567, 570, 17, RED)
ellipse(516, 500, 34, 16, FLOUR, alpha=0.85)           # flour dust
ellipse(626, 648, 26, 13, FLOUR, alpha=0.7)
# head
capsule(566, 250, 566, 196, 9, INK)
heart(566, 172, 26, RED)
ellipse(424, 366, 30, 44, INK); ellipse(424, 366, 22, 36, GOLD)
ellipse(708, 366, 30, 44, INK); ellipse(708, 366, 22, 36, GOLD)
rrect(424, 242, 284, 244, 72, INK)
rrect(432, 250, 268, 228, 66, WHITE)
ellipse(500, 272, 88, 26, FLOUR, alpha=0.9)            # flour cap dust
ellipse(618, 264, 52, 18, FLOUR, alpha=0.75)
rrect(462, 292, 208, 158, 56, FACE)
# eyes glancing up at the loaf, delighted
for ex in (522, 612):
    ellipse(ex, 362, 27, 36, WHITE)
    ellipse(ex + 9, 350, 15, 21, INK)
    ellipse(ex + 14, 341, 6, 8, WHITE)
arc(522, 316, 30, 200, 320, 6, WHITE)                  # raised brows
arc(612, 316, 30, 220, 340, 6, WHITE)
ellipse(494, 414, 24, 14, PINK, alpha=0.85)
ellipse(642, 414, 24, 14, PINK, alpha=0.85)
ellipse(567, 416, 30, 24, (120, 40, 48))               # open proud grin
ellipse(567, 428, 19, 11, PINK)
rect(540, 394, 54, 12, WHITE)
# sweat-of-effort drop by the mitt side
ellipse(446, 300, 13, 20, (140, 216, 240))
poly([(433, 296), (459, 296), (446, 262)], (140, 216, 240))

# ---------- the hilariously lopsided loaf, held high ----------
for cx, cy, rx, ry in [(812, 292, 162, 112), (902, 244, 92, 82),
                       (724, 330, 80, 66), (828, 208, 86, 58)]:
    ellipse(cx, cy, rx + 9, ry + 9, INK)
for cx, cy, rx, ry in [(812, 292, 162, 112), (902, 244, 92, 82),
                       (724, 330, 80, 66), (828, 208, 86, 58)]:
    ellipse(cx, cy, rx, ry, GOLD)
ellipse(826, 242, 134, 72, GOLD_L, alpha=0.75)         # baked sheen
ellipse(750, 362, 98, 44, GOLD_D, alpha=0.55)          # toasted underside
# scoring slashes, sliding downhill with the lopsided shape
for sx, sy, ln in [(732, 250, 52), (820, 222, 62), (902, 212, 46)]:
    capsule(sx - ln // 2, sy + 13, sx + ln // 2, sy - 13, 14, GOLD_D)
    capsule(sx - ln // 2, sy + 9, sx + ln // 2, sy - 17, 10, CRUMB)
ellipse(902, 244, 27, 20, FLOUR, alpha=0.65)           # flour patch
# little hand gripping underneath
ellipse(730, 434, 34, 28, INK)
ellipse(730, 430, 28, 23, METAL)
for fx in (708, 730, 752):
    capsule(fx, 438, fx - 4, 408, 9, INK)
    capsule(fx, 438, fx - 4, 408, 6, METAL)

# flour puffs + sparkles of pride
for cx, cy, r in [(120, 830, 34), (168, 848, 26), (452, 838, 28),
                  (668, 852, 24), (700, 486, 20), (962, 402, 24)]:
    ellipse(cx, cy, r, r * 0.45, FLOUR, alpha=0.55)
for cx, cy, r in [(636, 168, 26), (962, 150, 32), (1006, 300, 22),
                  (612, 452, 18), (96, 300, 20)]:
    star(cx, cy, r, (255, 220, 120))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw += bytes((
                (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2,
                (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2,
                (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2,
            ))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    write_png(out)
