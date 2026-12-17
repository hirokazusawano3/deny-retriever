"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

The bounty asks for one editorial cartoon, written by the program to
/output/entry.png (PNG or JPEG, at most 1 MiB and 1024x1024): a
golden retriever sitting proudly in the middle of a sofa cushion
that has well and truly exploded, white fluff everywhere, wearing
the unshakeable calm of a dog who is certain nothing happened.

The grader runs this as python3 -P -s main.py with the standard
library only, so the cartoon is drawn with a small hand-rolled
rasterizer in this file — span-filled ellipses, polygons and thick
strokes on a 2x canvas, averaged down for anti-aliasing, and written
out with a minimal PNG encoder (zlib + struct, no imaging library).

Composition (the gag has to read in one glance):
  * The room is calm and ordinary — cream wall, wood floor, a rug —
    so the disaster has a straight man.
  * The sofa's left cushion sits intact, plump and smug. The right
    cushion is a burst star of torn fabric with its seams sprung.
  * The fluff is the evidence: drifts of it bury the seat, spill
    over the rug, dust the sofa back, and land on the dog himself.
  * The dog sits dead centre in the wreckage, chest out, chin up,
    eyes closed in serene pride, tongue out — a portrait sitting,
    not a caught criminal. One blob of fluff rides his head like a
    judge's wig, which is the whole defence.
  * The caption, lettered under the scene, is his entire testimony:
    "I REGRET NOTHING." Denial, stated proudly, in writing.
"""

import os
import struct
import zlib

SS = 2                      # supersample factor for anti-aliasing
W = 1024                    # final width and height
S = W * SS                  # canvas size while drawing
PX = bytearray(S * S * 3)   # RGB canvas


def _put(x, y, rgb):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        PX[i] = rgb[0]
        PX[i + 1] = rgb[1]
        PX[i + 2] = rgb[2]


def rect(x0, y0, x1, y1, rgb):
    """Filled axis-aligned rectangle, in final-image coordinates."""
    ax, ay = int(x0 * SS), int(y0 * SS)
    bx, by = int(x1 * SS), int(y1 * SS)
    row = bytes(rgb) * (bx - ax)
    for y in range(ay, by):
        i = (y * S + ax) * 3
        PX[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, rgb):
    """Filled ellipse via per-row spans."""
    cx, cy = cx * SS, cy * SS
    rx, ry = rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        half = rx * max(0.0, 1.0 - t * t) ** 0.5
        x0, x1 = int(cx - half), int(cx + half)
        row = bytes(rgb) * (x1 - x0)
        i = (y * S + x0) * 3
        PX[i:i + len(row)] = row


def polygon(points, rgb):
    """Filled polygon by scanline even-odd, final-image coords."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                nodes.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0, x1 = int(nodes[k]), int(nodes[k + 1])
            row = bytes(rgb) * (x1 - x0)
            i = (y * S + x0) * 3
            PX[i:i + len(row)] = row


def stroke(points, width, rgb):
    """A thick polyline: a filled circle stamped along each segment."""
    pts = [(x * SS, y * SS) for x, y in points]
    r = width * SS / 2.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        steps = max(int(max(abs(x1 - x0), abs(y1 - y0))), 1)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s / steps
            y = y0 + (y1 - y0) * s / steps
            for dy in range(int(-r), int(r) + 1):
                half = (r * r - dy * dy) ** 0.5
                xa, xb = int(x - half), int(x + half)
                row = bytes(rgb) * (xb - xa)
                j = (int(y + dy) * S + xa) * 3
                if 0 <= int(y + dy) < S and 0 <= xa and xb < S:
                    PX[j:j + len(row)] = row


# Palette — warm room, deep red sofa, one golden dog, white evidence.
WALL = (240, 228, 199)
WALL_SHADE = (232, 214, 178)
FLOOR = (178, 134, 90)
FLOOR_LINE = (156, 114, 74)
RUG = (43, 108, 108)
RUG_RING = (64, 138, 134)
SOFA = (163, 51, 61)
SOFA_DARK = (138, 40, 50)
SOFA_LIGHT = (182, 70, 80)
FABRIC_TEAR = (120, 34, 44)
FLUFF = (252, 250, 244)
FLUFF_SHADE = (233, 228, 214)
GOLD = (228, 166, 76)
GOLD_DARK = (188, 126, 52)
GOLD_LIGHT = (246, 205, 130)
CREAM = (252, 238, 205)
NOSE = (74, 48, 40)
TONGUE = (238, 130, 140)
INK = (66, 44, 32)


def fluff_blob(cx, cy, r, shade=False):
    """One lump of cushion stuffing: overlapping soft circles."""
    base = FLUFF_SHADE if shade else FLUFF
    ellipse(cx, cy, r, r * 0.78, base)
    ellipse(cx - r * 0.45, cy + r * 0.12, r * 0.55, r * 0.42, base)
    ellipse(cx + r * 0.48, cy + r * 0.1, r * 0.6, r * 0.45, base)
    ellipse(cx - r * 0.1, cy - r * 0.3, r * 0.5, r * 0.36, FLUFF)


def draw_room():
    rect(0, 0, W, 648, WALL)
    rect(0, 612, W, 648, WALL_SHADE)          # skirting shadow line
    rect(0, 648, W, W, FLOOR)
    for x in range(60, W, 128):              # floorboards
        rect(x, 648, x + 4, W, FLOOR_LINE)
    ellipse(512, 838, 400, 96, RUG_RING)     # the rug, and its border
    ellipse(512, 838, 372, 84, RUG)


def draw_sofa():
    # Backrest and arms.
    rect(206, 322, 818, 566, SOFA)
    rect(206, 322, 818, 356, SOFA_LIGHT)
    rect(168, 420, 258, 668, SOFA_DARK)
    rect(766, 420, 856, 668, SOFA_DARK)
    rect(168, 420, 258, 452, SOFA)
    rect(766, 420, 856, 452, SOFA)
    # Seat base.
    rect(206, 540, 818, 664, SOFA_DARK)
    rect(206, 540, 818, 560, SOFA)
    # The intact left cushion: plump, seamed, minding its business.
    rect(252, 452, 492, 596, SOFA)
    rect(252, 452, 492, 470, SOFA_LIGHT)
    stroke([(258, 588), (486, 588)], 3, SOFA_DARK)
    stroke([(372, 458), (372, 590)], 3, SOFA_DARK)
    # The right cushion, burst: a torn star of fabric over the seat.
    cx, cy = 648, 520
    star = []
    import math
    for i in range(18):
        ang = i * 3.14159265 / 9.0
        rad = 128 if i % 2 == 0 else 62
        star.append((cx + rad * math.cos(ang), cy + rad * 0.62 * math.sin(ang)))
    polygon(star, FABRIC_TEAR)
    ellipse(cx, cy, 62, 38, SOFA_DARK)


def draw_fluff():
    """The evidence, distributed the way explosions distribute it."""
    # Drifts burying the burst cushion and the seat around it.
    for cx, cy, r in [(600, 556, 52), (664, 566, 60), (716, 548, 44),
                      (560, 578, 40), (700, 596, 48), (628, 600, 42),
                      (756, 584, 34), (520, 560, 30)]:
        fluff_blob(cx, cy, r)
    # Spill down the sofa front and across the rug.
    for cx, cy, r in [(676, 668, 40), (596, 700, 34), (740, 706, 38),
                      (420, 716, 30), (806, 668, 28), (330, 690, 24),
                      (700, 762, 26), (250, 742, 20)]:
        fluff_blob(cx, cy, r, shade=True)
    # Dusting on the backrest and one floater mid-air, still settling.
    for cx, cy, r in [(300, 380, 20), (742, 366, 24), (452, 348, 16),
                      (852, 470, 18), (150, 560, 16)]:
        fluff_blob(cx, cy, r)
    fluff_blob(858, 300, 15)


def draw_dog():
    """The defendant: seated centre, chest out, conscience clear."""
    # Tail, curled on the rug to his right, at peace with the world.
    stroke([(596, 856), (676, 872), (724, 848)], 17, GOLD_DARK)
    # Haunches and body.
    ellipse(408, 776, 66, 84, GOLD_DARK)
    ellipse(616, 776, 66, 84, GOLD_DARK)
    ellipse(512, 742, 118, 116, GOLD)
    ellipse(512, 772, 74, 84, GOLD_LIGHT)      # the proud chest
    # Front legs and paws, planted like a statue's.
    rect(448, 742, 484, 856, GOLD)
    rect(540, 742, 576, 856, GOLD)
    ellipse(464, 862, 34, 16, GOLD_LIGHT)
    ellipse(560, 862, 34, 16, GOLD_LIGHT)
    stroke([(452, 856), (476, 856)], 3, GOLD_DARK)
    stroke([(548, 856), (572, 856)], 3, GOLD_DARK)
    # Ears first (behind the head), long and unbothered.
    ellipse(438, 566, 27, 64, GOLD_DARK)
    ellipse(586, 566, 27, 64, GOLD_DARK)
    # Head, held high.
    ellipse(512, 540, 80, 74, GOLD)
    ellipse(512, 508, 62, 40, GOLD_LIGHT)
    # The judge's wig: one blob of fluff, worn as innocence.
    fluff_blob(512, 452, 30)
    # Closed eyes, arched in serenity — not a flicker of guilt.
    stroke([(452, 536), (466, 524), (484, 536)], 6, INK)
    stroke([(540, 536), (554, 524), (572, 536)], 6, INK)
    # Muzzle, nose, and a tongue out for the portrait.
    ellipse(512, 584, 44, 30, CREAM)
    ellipse(512, 566, 17, 12, NOSE)
    stroke([(512, 578), (512, 592)], 4, INK)
    stroke([(512, 592), (494, 600)], 4, INK)
    rect(498, 596, 526, 636, TONGUE)
    ellipse(512, 636, 14, 8, TONGUE)
    stroke([(512, 600), (512, 630)], 3, (214, 100, 112))


def draw_foreground_fluff():
    """A drift in front of the dog, so he sits IN the pile, not
    merely in front of it: blobs overlap his paws and the rug line
    in front of his chest, burying him to the ankles in evidence."""
    for cx, cy, r in [(398, 852, 30), (468, 880, 38), (560, 880, 36),
                      (634, 850, 28), (512, 896, 30)]:
        fluff_blob(cx, cy, r)


# A 5x7 bitmap font, just enough lettering for the testimony.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(text, cx, y, scale, rgb):
    """Letter the caption, centred at cx, block capitals."""
    step = 6 * scale
    width = step * len(text) - scale
    x = cx - width // 2
    for ch in text:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(x + col_i * scale, y + row_i * scale,
                         x + (col_i + 1) * scale, y + (row_i + 1) * scale,
                         rgb)
        x += step


def downscale():
    """Average each 2x2 block of the big canvas into one pixel."""
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            i = (y * W + x) * 3
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * S + x * SS) * 3
                for dx in range(SS):
                    j = base + dx * 3
                    acc[0] += PX[j]
                    acc[1] += PX[j + 1]
                    acc[2] += PX[j + 2]
            n = SS * SS
            out[i] = acc[0] // n
            out[i + 1] = acc[1] // n
            out[i + 2] = acc[2] // n
    return out


def png_bytes(rgb):
    """Minimal true-colour PNG: IHDR, one IDAT, IEND."""
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw_room()
    draw_sofa()
    draw_fluff()
    draw_dog()
    draw_foreground_fluff()
    draw_text("I REGRET NOTHING.", 512, 940, 6, INK)
    data = png_bytes(downscale())
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(data)
    except OSError:
        with open("entry.png", "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()

