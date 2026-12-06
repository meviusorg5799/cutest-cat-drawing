#!/usr/bin/env python3
"""Cutest Cat - an ORIGINAL illustration drawn entirely with code.

Draws one cute kitten curled on a pink cushion in a sunny spot, with a
yarn ball, using only the Python 3 standard library (zlib/struct for PNG
encoding). No network, no copied image, no randomness, no timestamps:
the output is fully deterministic.

Writes entry.png (1024x1024) to $MAKEFUN_OUTPUT_DIR or /output.
"""

import os
import struct
import zlib

SS = 2                      # supersample factor (smooth edges)
W, H = 1024 * SS, 1024 * SS
OW, OH = 1024, 1024

# ---------------------------------------------------------------- palette
WALL_TOP = (253, 236, 214)
WALL_BOT = (249, 213, 175)
FLOOR = (233, 184, 138)
FLOOR_LINE = (214, 158, 108)
BEAM = (255, 246, 218)
CUSHION_RIM = (238, 168, 188)
CUSHION = (247, 198, 210)
CUSHION_FOLD = (232, 154, 175)
FUR = (246, 165, 92)        # warm orange tabby
FUR_DARK = (224, 138, 60)   # stripes / outline
CREAM = (253, 235, 207)     # belly, muzzle, paws
EAR_INNER = (244, 155, 176)
IRIS = (217, 142, 50)
PUPIL = (43, 29, 22)
NOSE = (232, 106, 122)
BLUSH = (244, 154, 168)
MOUTH = (166, 106, 79)
WHISKER = (185, 138, 106)
YARN = (228, 87, 90)
YARN_DARK = (194, 62, 70)
YARN_LIGHT = (240, 128, 128)
HEART = (242, 125, 141)
SPARKLE = (255, 214, 120)

buf = bytearray(W * H * 3)


def S(v):
    """Scale a 1024-space coordinate to supersampled space."""
    return int(round(v * SS))


def hspan(y, x0, x1, rgb):
    """Opaque horizontal span (supersampled coords)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(rgb) * (x1 - x0)


def blend_px(x, y, rgb, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + rgb[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + rgb[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + rgb[2] * a)


def ellipse(cx, cy, rx, ry, rgb, a=1.0):
    """Filled ellipse; coords in 1024-space. a<1 blends per pixel."""
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    if rx <= 0 or ry <= 0:
        return
    for yy in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (yy - cy) / ry
        dx = rx * (1 - dy * dy) ** 0.5
        x0, x1 = int(cx - dx), int(cx + dx) + 1
        if a >= 1.0:
            hspan(yy, x0, x1, rgb)
        else:
            for xx in range(max(0, x0), min(W, x1)):
                blend_px(xx, yy, rgb, a)


def circle(cx, cy, r, rgb, a=1.0):
    ellipse(cx, cy, r, r, rgb, a)


def poly(points, rgb):
    """Filled polygon; points in 1024-space."""
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, min(ys)), min(H - 1, max(ys))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yy < y2p) or (y2p <= yy < y1p):
                xs.append(x1 + (yy - y1p) * (x2 - x1) / (y2p - y1p))
        if len(xs) >= 2:
            xs.sort()
            hspan(yy, int(xs[0]), int(xs[-1]) + 1, rgb)


def disc(cx, cy, r, rgb, a=1.0):
    ellipse(cx, cy, r, r, rgb, a)


def thick_line(x0, y0, x1, y1, w, rgb, a=1.0):
    """Line with round caps; coords in 1024-space, w in 1024-space."""
    import math
    length = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(length * SS * 2))
    for i in range(steps + 1):
        t = i / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, rgb, a)


def arc(cx, cy, r, a0, a1, w, rgb, a=1.0):
    """Arc (angles in degrees, 0 = east, positive = clockwise/down)."""
    import math
    steps = max(4, int(abs(a1 - a0) / 3))
    prev = None
    for i in range(steps + 1):
        ang = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(ang), cy + r * math.sin(ang))
        if prev is not None:
            thick_line(prev[0], prev[1], p[0], p[1], w, rgb, a)
        prev = p


def curve(points, w, rgb, a=1.0):
    """Smooth-ish polyline through points."""
    for i in range(len(points) - 1):
        thick_line(points[i][0], points[i][1],
                   points[i + 1][0], points[i + 1][1], w, rgb, a)


def heart(cx, cy, s, rgb):
    """Little heart, s = half-width in 1024-space."""
    disc(cx - s * 0.45, cy - s * 0.25, s * 0.55, rgb)
    disc(cx + s * 0.45, cy - s * 0.25, s * 0.55, rgb)
    poly([(cx - s, cy - s * 0.1), (cx + s, cy - s * 0.1),
          (cx, cy + s * 1.05)], rgb)


def sparkle(cx, cy, s, rgb):
    """Four-point sparkle."""
    poly([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28), (cx + s, cy),
          (cx + s * 0.28, cy + s * 0.28), (cx, cy + s),
          (cx - s * 0.28, cy + s * 0.28), (cx - s, cy),
          (cx - s * 0.28, cy - s * 0.28)], rgb)


# ---------------------------------------------------------------- scene
def draw_background():
    # wall: vertical gradient
    for yy in range(0, S(770)):
        t = yy / S(770)
        rgb = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        hspan(yy, 0, W, rgb)
    # floor
    for yy in range(S(770), H):
        hspan(yy, 0, W, FLOOR)
    # floor plank lines
    for y in (830, 900, 970):
        for yy in range(S(y), S(y) + 3 * SS):
            hspan(yy, 0, W, FLOOR_LINE)
    # sunbeam: soft diagonal band, blended per row with the wall gradient
    for yy in range(0, S(770)):
        t = yy / S(770)
        bg = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                   for i in range(3))
        # beam edges slide from (60..430) at top to (260..700) at y=770
        xl = S(60 + (260 - 60) * t)
        xr = S(430 + (700 - 430) * t)
        blend = tuple(int(bg[i] * 0.72 + BEAM[i] * 0.28) for i in range(3))
        hspan(yy, xl, xr, blend)


def draw_cushion():
    # soft shadow under the cushion
    ellipse(512, 968, 390, 42, (120, 70, 40), a=0.12)
    # rim, then cushion
    ellipse(512, 862, 405, 122, CUSHION_RIM)
    ellipse(512, 858, 398, 116, CUSHION)
    # folds
    arc(300, 900, 120, 200, 340, 4, CUSHION_FOLD, a=0.8)
    arc(720, 900, 120, 200, 340, 4, CUSHION_FOLD, a=0.8)
    arc(512, 940, 150, 190, 350, 4, CUSHION_FOLD, a=0.7)


def draw_tail():
    # curled tail wrapping around the cat's left side, in front of body
    curve([(330, 890), (250, 950), (185, 925), (175, 855)],
          44, FUR)
    # tail stripes
    for (x, y, ang) in [(262, 942, 55), (205, 928, 15), (180, 880, -40)]:
        import math
        r = math.radians(ang)
        dx, dy = 22 * math.cos(r), 22 * math.sin(r)
        thick_line(x - dx, y - dy, x + dx, y + dy, 9, FUR_DARK)
    disc(175, 848, 22, CREAM)  # pale tail tip


def draw_yarn():
    # loose strand first (under the ball, over the cushion)
    curve([(742, 872), (690, 905), (640, 922), (600, 928)],
          8, YARN)
    # ball
    circle(815, 880, 92, YARN_DARK)
    circle(815, 880, 88, YARN)
    # wound-yarn curves
    arc(815, 880, 66, 195, 345, 6, YARN_DARK)
    arc(815, 880, 66, 15, 165, 6, YARN_LIGHT)
    arc(815, 880, 42, 250, 60, 6, YARN_DARK)
    arc(815, 880, 42, 70, 240, 6, YARN_LIGHT)
    arc(815, 880, 84, 100, 260, 5, YARN_DARK)
    disc(790, 852, 12, YARN_LIGHT)  # sheen


def draw_cat():
    # ---- ears (behind head): upright triangles, pink inner fully inside
    poly([(350, 400), (378, 288), (452, 382)], FUR_DARK)
    poly([(354, 394), (380, 296), (446, 378)], FUR)
    poly([(368, 382), (382, 312), (428, 372)], EAR_INNER)
    poly([(690, 400), (662, 288), (588, 382)], FUR_DARK)
    poly([(686, 394), (660, 296), (594, 378)], FUR)
    poly([(672, 382), (658, 312), (612, 372)], EAR_INNER)

    # ---- body (loaf, sitting) with soft outline
    ellipse(470, 792, 208, 188, FUR_DARK)
    ellipse(470, 790, 202, 182, FUR)
    # cream belly
    ellipse(470, 835, 128, 118, CREAM)
    # body stripes, kept on the body surface
    arc(340, 700, 45, 100, 190, 10, FUR_DARK)
    arc(600, 700, 45, -10, 80, 10, FUR_DARK)

    # ---- head with soft outline
    circle(470, 520, 184, FUR_DARK)
    circle(470, 520, 178, FUR)
    # cream muzzle patch
    ellipse(470, 572, 132, 102, CREAM)
    # forehead stripes: three short tabby marks
    thick_line(430, 352, 424, 384, 9, FUR_DARK)
    thick_line(470, 348, 470, 382, 9, FUR_DARK)
    thick_line(510, 352, 516, 384, 9, FUR_DARK)
    # cheek stripes
    arc(318, 560, 34, 100, 200, 8, FUR_DARK)
    arc(622, 560, 34, -20, 80, 8, FUR_DARK)

    # ---- eyes: big, round, glossy
    for ex in (400, 540):
        circle(ex, 518, 48, (255, 255, 255))
        circle(ex, 518, 44, IRIS)
        circle(ex, 518, 27, PUPIL)
        circle(ex - 13, 503, 14, (255, 255, 255))
        circle(ex + 13, 532, 6, (255, 255, 255))
    # gentle upper-lid line for a soft expression
    arc(400, 518, 52, 200, 340, 4, FUR_DARK)
    arc(540, 518, 52, 200, 340, 4, FUR_DARK)

    # ---- blush
    ellipse(348, 602, 38, 22, BLUSH, a=0.55)
    ellipse(592, 602, 38, 22, BLUSH, a=0.55)

    # ---- tiny pink nose + mouth
    poly([(455, 584), (485, 584), (470, 606)], NOSE)
    disc(470, 604, 7, NOSE)
    arc(470, 606, 22, 30, 150, 4, MOUTH)

    # ---- whiskers
    for (x0, y0, x1, y1) in [(332, 588, 214, 556), (332, 600, 208, 600),
                             (334, 612, 216, 644)]:
        thick_line(x0, y0, x1, y1, 3, WHISKER, a=0.8)
    for (x0, y0, x1, y1) in [(608, 588, 726, 556), (608, 600, 732, 600),
                             (606, 612, 724, 644)]:
        thick_line(x0, y0, x1, y1, 3, WHISKER, a=0.8)

    # ---- front paws tucked at the base, with toe lines
    ellipse(398, 928, 58, 40, CREAM)
    ellipse(542, 928, 58, 40, CREAM)
    for px in (398, 542):
        thick_line(px - 14, 902, px - 14, 940, 3, (214, 170, 130))
        thick_line(px + 14, 902, px + 14, 940, 3, (214, 170, 130))


def draw_extras():
    # one small heart floating by the yarn, a couple of sparkles
    heart(818, 716, 22, HEART)
    sparkle(250, 300, 16, SPARKLE)
    sparkle(790, 300, 13, SPARKLE)
    sparkle(880, 520, 11, SPARKLE)


# ---------------------------------------------------------------- output
def downsample():
    """Average 2x2 supersampled blocks down to 1024x1024."""
    out = bytearray(OW * OH * 3)
    for oy in range(OH):
        r0 = (2 * oy) * W * 3
        r1 = r0 + W * 3
        o = oy * OW * 3
        for ox in range(OW):
            i0 = r0 + ox * 6
            i1 = r1 + ox * 6
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) // 4
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) // 4
            o += 3
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = OW * 3
    for y in range(OH):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", OW, OH, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(outdir, exist_ok=True)
    except OSError as e:
        raise SystemExit(f"cannot create output dir {outdir}: {e}")
    draw_background()
    draw_cushion()
    draw_cat()
    draw_tail()
    draw_yarn()
    draw_extras()
    pixels = downsample()
    path = os.path.join(outdir, "entry.png")
    size = write_png(path, pixels)
    print(f"wrote {path} ({OW}x{OH}, {size} bytes)")


if __name__ == "__main__":
    main()
