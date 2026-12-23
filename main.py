#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Pure-stdlib procedural illustration: a wide-eyed orange tabby sits in
perfect, unbothered innocence beside a toppled red coffee mug, its
spill (and one tell-tale paw print) telling the real story.
Renders at 2x and box-downsamples for clean anti-aliased edges.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersample factor
OUT = 1024
W = OUT * SS
H = OUT * SS
px = bytearray(W * H * 3)


def blend(x, y, color, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        elif a > 0:
            px[i] = int(px[i] + (color[0] - px[i]) * a)
            px[i + 1] = int(px[i + 1] + (color[1] - px[i + 1]) * a)
            px[i + 2] = int(px[i + 2] + (color[2] - px[i + 2]) * a)


def span(y, x0, x1, color, a=1.0):
    # one scanline in output space covers SS supersampled rows
    y0 = int(round(y * SS))
    xa = max(0, int(round(x0 * SS)))
    xb = min(W - 1, int(round(x1 * SS)))
    if xb < xa:
        return
    for y in range(y0, y0 + SS):
        if not (0 <= y < H):
            continue
        if a >= 1.0:
            row = bytes(color) * (xb - xa + 1)
            i = (y * W + xa) * 3
            px[i:i + len(row)] = row
        else:
            for x in range(xa, xb + 1):
                blend(x, y, color, a)


def ellipse(cx, cy, rx, ry, color, a=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    y0, y1 = int(cy - ext), int(cy + ext)
    for yy in range(y0, y1 + 1):
        dy = yy - cy
        # solve for x extent of rotated ellipse on this scanline
        # quadratic in dx: (dx*cr+dy*sr)^2/rx^2 + (-dx*sr+dy*cr)^2/ry^2 = 1
        A = (cr / rx) ** 2 + (sr / ry) ** 2
        B = 2 * dy * (cr * sr / rx ** 2 - sr * cr / ry ** 2)
        C = (dy * sr / rx) ** 2 + (dy * cr / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        span(yy, cx + (-B - sq) / (2 * A), cx + (-B + sq) / (2 * A), color, a)


def polygon(points, color, a=1.0):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i], nodes[i + 1], color, a)


def blob(cx, cy, rx, ry, wobble, color, a=1.0, phase=0.0):
    pts = []
    for i in range(72):
        t = i / 72 * 2 * math.pi
        r = 1 + wobble * math.sin(3 * t + phase) + wobble * 0.6 * math.sin(5 * t + phase * 2)
        pts.append((cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)))
    polygon(pts, color, a)


def line(x1, y1, x2, y2, width, color, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color, a)


def curve(points, width, color, a=1.0):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, color, a)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = 60
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


def rrect(x, y, w, h, r, color, a=1.0):
    polygon([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
             (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)],
            color, a)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        ellipse(cx, cy, r, r, color, a)


def lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


# palette
WALL_T, WALL_B = (252, 231, 199), (243, 205, 163)
WOOD_T, WOOD_B = (176, 116, 72), (133, 82, 48)
ORANGE, ORANGE_D, ORANGE_L = (240, 150, 66), (206, 108, 40), (252, 183, 106)
CREAM = (255, 243, 222)
PINK = (244, 150, 150)
INK = (58, 38, 28)
RED, RED_D, RED_L = (206, 52, 48), (160, 34, 34), (238, 104, 92)
COFFEE, COFFEE_L = (74, 42, 26), (122, 78, 46)
TEAL = (64, 138, 140)


def background():
    for y in range(0, 1024, 2):
        if y < 700:
            c = lerp(WALL_T, WALL_B, y / 700)
        else:
            c = lerp(WOOD_T, WOOD_B, (y - 700) / 324)
        span(y, 0, 1024, c)
        span(y + 1, 0, 1024, c)
    # sunlit window, upper left
    rrect(56, 56, 252, 330, 14, (255, 250, 238))
    rrect(72, 72, 220, 298, 8, (190, 226, 238))
    ellipse(238, 138, 44, 44, (255, 224, 130))
    ellipse(238, 138, 60, 60, (255, 232, 160), 0.35)
    blob(150, 312, 66, 30, 0.10, (168, 205, 150))
    blob(238, 338, 54, 28, 0.10, (150, 196, 140))
    span(214, 72, 292, (255, 250, 238))
    span(215, 72, 292, (255, 250, 238))
    for yy in range(72, 370):
        span(yy, 178, 186, (255, 250, 238))
    # light shaft across the room
    polygon([(90, 386), (300, 386), (640, 760), (330, 760)],
            (255, 240, 200), 0.08)
    # crooked picture frame (something happened here)
    cx, cy, ang = 812, 196, 0.10
    def rotp(x, y):
        return (cx + x * math.cos(ang) - y * math.sin(ang),
                cy + x * math.sin(ang) + y * math.cos(ang))
    polygon([rotp(-118, -92), rotp(118, -92), rotp(118, 92), rotp(-118, 92)],
            (120, 78, 48))
    polygon([rotp(-100, -74), rotp(100, -74), rotp(100, 74), rotp(-100, 74)],
            (250, 240, 220))
    ellipse(*rotp(-30, 6), 52, 40, (240, 150, 66), rot=ang)   # painted cat
    polygon([rotp(-72, -22), rotp(-58, -58), rotp(-38, -30)], (240, 150, 66))
    polygon([rotp(2, -30), rotp(20, -58), rotp(30, -20)], (240, 150, 66))
    ellipse(*rotp(48, 34), 26, 18, RED, rot=ang + 0.5)        # painted mug
    # shelf with jars, upper middle-right
    rrect(520, 402, 430, 16, 6, (146, 96, 58))
    for jx, jc, jh in [(556, TEAL, 74), (636, (226, 176, 84), 92),
                       (724, (196, 110, 96), 66)]:
        rrect(jx, 402 - jh, 62, jh, 10, jc)
        rrect(jx + 6, 402 - jh - 14, 50, 16, 6, (110, 72, 44))
        rrect(jx + 10, 402 - jh + 12, 12, jh - 30, 6, (255, 255, 255), 0.28)
    # hanging plant
    line(452, 0, 452, 96, 5, (120, 96, 70))
    polygon([(414, 96), (490, 96), (472, 158), (432, 158)], (196, 110, 80))
    for dx, dy, r in [(-38, 92, 30), (0, 74, 36), (40, 94, 30),
                      (-20, 118, 26), (24, 120, 26)]:
        blob(452 + dx, dy, r, r * 0.8, 0.18, (96, 156, 96))
    # table edge + wood grain
    for yy in range(694, 706):
        span(yy, 0, 1024, (196, 138, 88))
    for gy, ga in [(760, 0.16), (828, 0.13), (902, 0.15), (966, 0.12)]:
        curve([(0, gy), (260, gy + 8), (540, gy - 6), (800, gy + 6),
               (1024, gy - 4)], 5, (96, 58, 32), ga)
    # soft vignette corners
    for cx, cy in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        ellipse(cx, cy, 430, 430, (90, 50, 30), 0.07)


def cat():
    """Orange tabby, sitting very properly, looking anywhere but at the mug."""
    # ground shadow
    ellipse(408, 896, 262, 52, (80, 44, 26), 0.30)
    ellipse(408, 890, 220, 42, (80, 44, 26), 0.22)

    # tail curled around the front, striped, tip flicking up at the right
    tail = [(560, 852), (640, 876), (668, 838), (640, 800), (596, 792)]
    curve(tail, 56, ORANGE)
    curve(tail, 56, ORANGE_L, 0.25)
    for tx, ty in [(622, 862), (656, 832), (632, 802)]:
        ellipse(tx, ty, 17, 26, ORANGE_D, 0.85, rot=0.5)
    ellipse(596, 792, 26, 24, CREAM)          # cream tail tip

    # haunches + pear-shaped sitting body
    ellipse(268, 812, 104, 96, ORANGE)
    ellipse(540, 812, 104, 96, ORANGE)
    ellipse(404, 700, 196, 232, ORANGE)
    ellipse(404, 716, 196, 232, ORANGE_L, 0.35)   # warm light wash
    ellipse(404, 752, 118, 158, CREAM)            # cream chest/belly
    # body side stripes
    for sx, sy, rot in [(238, 660, 0.5), (232, 724, 0.35),
                        (572, 660, -0.5), (578, 724, -0.35)]:
        ellipse(sx, sy, 44, 13, ORANGE_D, 0.8, rot=rot)
    # haunch paws peeking out
    ellipse(252, 892, 66, 30, ORANGE_L)
    ellipse(556, 892, 66, 30, ORANGE_L)
    for px_ in (232, 258, 536, 562):
        line(px_, 878, px_, 896, 5, ORANGE_D, 0.7)

    # tail wrapped neatly across the front of the haunches
    curve([(606, 838), (600, 898), (520, 930), (420, 936), (330, 928)],
          44, ORANGE)
    for tx, ty in [(566, 914), (486, 932), (404, 934)]:
        ellipse(tx, ty, 13, 21, ORANGE_D, 0.85, rot=0.25)
    ellipse(336, 930, 22, 18, CREAM)

    # front legs: dead straight, paws together — the picture of innocence
    for lx in (352, 436):
        rrect(lx - 4, 696, 66, 204, 28, ORANGE_D, 0.55)
        rrect(lx, 700, 58, 196, 26, ORANGE)
        rrect(lx + 8, 700, 16, 180, 8, ORANGE_L, 0.6)
        ellipse(lx + 29, 898, 40, 24, CREAM)
        for tx in (lx + 16, lx + 42):
            line(tx, 886, tx, 904, 5, (196, 150, 120), 0.8)

    # ---- head ----
    # ears (one very slightly folded — she heard nothing)
    polygon([(240, 408), (256, 210), (404, 322)], ORANGE)
    polygon([(568, 408), (556, 224), (412, 322)], ORANGE)
    polygon([(274, 376), (284, 262), (364, 330)], PINK)
    polygon([(536, 376), (530, 274), (452, 330)], PINK)
    ellipse(404, 452, 196, 168, ORANGE)
    ellipse(404, 452, 196, 168, ORANGE_L, 0.30)
    # forehead tabby stripes
    for sx in (356, 404, 452):
        ellipse(sx, 330, 11, 34, ORANGE_D, 0.85)
    for sx, rot in [(268, 0.7), (540, -0.7)]:
        ellipse(sx, 430, 34, 10, ORANGE_D, 0.7, rot=rot)
    # cream muzzle
    ellipse(404, 540, 104, 72, CREAM)
    ellipse(330, 522, 52, 42, CREAM, 0.9)
    ellipse(478, 522, 52, 42, CREAM, 0.9)

    # huge wide eyes, pupils slid hard LEFT, away from the mug
    for ex in (322, 486):
        ellipse(ex, 448, 56, 66, (255, 255, 255))
        ellipse(ex, 448, 56, 66, INK, 0.12)
        ellipse(ex - 22, 452, 34, 44, (84, 160, 92))       # iris
        ellipse(ex - 26, 452, 17, 34, (30, 26, 24))        # pupil
        ellipse(ex - 34, 428, 11, 11, (255, 255, 255))      # catchlight
        ellipse(ex - 14, 472, 6, 6, (255, 255, 255), 0.9)
        arc(ex, 448, 58, 68, math.pi * 1.08, math.pi * 1.92, 7, INK)
    # raised innocent brows
    arc(322, 372, 46, 26, math.pi * 1.15, math.pi * 1.85, 8, ORANGE_D)
    arc(486, 372, 46, 26, math.pi * 1.15, math.pi * 1.85, 8, ORANGE_D)

    # tiny nose + flat, unbothered mouth
    polygon([(388, 522), (420, 522), (404, 540)], (232, 110, 118))
    line(404, 540, 404, 552, 5, INK, 0.75)
    arc(386, 548, 20, 13, math.pi * 0.08, math.pi * 0.92, 5, INK, 0.8)
    arc(422, 548, 20, 13, math.pi * 0.08, math.pi * 0.92, 5, INK, 0.8)
    # blush of pure innocence
    ellipse(282, 528, 34, 18, PINK, 0.45)
    ellipse(526, 528, 34, 18, PINK, 0.45)
    # whiskers
    for wy, tilt in [(516, -16), (538, 0), (560, 16)]:
        curve([(316, wy), (228, wy + tilt), (168, wy + tilt * 1.7)],
              4, (255, 250, 240), 0.9)
        curve([(492, wy), (580, wy + tilt), (640, wy + tilt * 1.7)],
              4, (255, 250, 240), 0.9)


def mug_and_spill():
    """Toppled red mug on the right; coffee everywhere; evidence included."""
    # big glossy spill spreading toward the viewer
    blob(790, 902, 236, 76, 0.10, COFFEE, phase=1.2)
    blob(790, 896, 220, 68, 0.10, COFFEE_L, 0.55, phase=1.2)
    blob(700, 928, 130, 44, 0.14, COFFEE, 0.9, phase=3.0)
    # glossy highlights on the puddle
    ellipse(716, 880, 74, 13, (255, 226, 190), 0.35, rot=-0.08)
    ellipse(876, 916, 52, 10, (255, 226, 190), 0.28, rot=0.1)
    ellipse(640, 918, 34, 8, (255, 226, 190), 0.30)
    # splashes + droplets
    for dx, dy, r in [(566, 856, 13), (596, 896, 9), (972, 842, 12),
                      (1000, 900, 8), (930, 790, 9), (660, 806, 8),
                      (1010, 962, 10), (540, 940, 8)]:
        blob(dx, dy, r, r * 0.62, 0.25, COFFEE)
    for dx, dy in [(620, 838), (958, 806), (700, 782)]:
        ellipse(dx, dy, 5, 8, COFFEE_L)
    # the tell-tale paw print in the spill, walking away from the scene
    ellipse(690, 946, 22, 16, (46, 26, 16), 0.9, rot=0.4)
    for tx, ty in [(662, 920), (686, 910), (712, 914), (730, 928)]:
        ellipse(tx, ty, 8, 11, (46, 26, 16), 0.9)

    # shadow under mug
    ellipse(828, 852, 176, 40, (80, 44, 26), 0.32)
    # handle flipped up over the top of the fallen mug, ends on the body
    arc(792, 752, 56, 50, math.pi * 1.02, math.pi * 1.98, 26, RED_D)
    arc(792, 752, 56, 50, math.pi * 1.02, math.pi * 1.98, 15, RED)
    # mug body lying on its side, mouth facing right toward the spill
    polygon([(700, 716), (884, 748), (884, 848), (700, 856)], RED)
    ellipse(700, 786, 40, 72, RED_D)                    # base end
    ellipse(700, 786, 26, 54, RED)
    ellipse(700, 786, 15, 34, RED_D, 0.8)
    # body shading + highlight stripe
    polygon([(700, 716), (884, 748), (884, 782), (700, 756)], RED_L, 0.55)
    polygon([(700, 824), (884, 820), (884, 848), (700, 856)], RED_D, 0.65)
    # white band + coffee-bean logo on the mug
    polygon([(762, 730), (806, 738), (806, 852), (762, 852)],
            (255, 246, 232), 0.92)
    ellipse(784, 792, 17, 24, COFFEE, rot=0.35)
    arc(784, 792, 8, 22, -1.2, 1.2, 4, CREAM)
    # mouth rim + dark coffee still inside
    ellipse(884, 798, 42, 56, (255, 246, 232))
    ellipse(884, 798, 34, 47, COFFEE)
    ellipse(876, 776, 15, 20, COFFEE_L, 0.8)
    # last drips crawling out of the mouth into the puddle
    curve([(906, 826), (928, 856), (934, 884)], 13, COFFEE)
    ellipse(934, 892, 11, 9, COFFEE)
    curve([(894, 842), (884, 868)], 9, COFFEE)
    # a few escaped coffee beans
    for bx, by, rot in [(958, 872, -0.5), (612, 820, 0.9)]:
        ellipse(bx, by, 13, 18, COFFEE, rot=rot)
        line(bx - 6, by - 12, bx + 6, by + 12, 3, CREAM, 0.7)
    # faint steam curls from the spill — it JUST happened
    for sx in (760, 846):
        curve([(sx, 820), (sx - 13, 784), (sx + 11, 750), (sx - 4, 716)],
              12, (255, 252, 246), 0.07)


def write_png(path):
    # box downsample SSxSS -> OUTxOUT
    raw = bytearray()
    for y in range(OUT):
        raw.append(0)
        for x in range(OUT):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    mug_and_spill()      # spill first so the cat sits clean in front of it
    cat()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print(f"wrote {path} ({OUT}x{OUT}, {size} bytes)")


if __name__ == "__main__":
    main()
