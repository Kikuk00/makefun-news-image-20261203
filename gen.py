#!/usr/bin/env python3
"""Draw the 3 December 2026 world-news front page and write entry.png.

Standard library only. Hand-rolled PNG encoder (zlib + struct + CRC32),
a 5x7 bitmap font defined below, and flat vector shapes. Deterministic:
no randomness, no clock, no network.
"""

import struct
import zlib
import binascii
import os

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
NAVY = (20, 33, 61)
NAVY2 = (30, 48, 88)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
INK = (24, 24, 24)
GREY = (120, 118, 110)
RED = (178, 52, 42)
TEAL = (27, 122, 110)
BLUE = (31, 95, 168)
PURPLE = (91, 74, 138)
GREEN = (46, 125, 70)
SKY = (135, 190, 220)
LIGHT = (238, 233, 220)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def fill_rect(x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i], px[i + 1], px[i + 2] = color


def rect_border(x, y, w, h, color, t=3):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def line(x0, y0, x1, y1, color, t=1):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for a in range(t):
            for b in range(t):
                put(x0 + a, y0 + b, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def filled_circle(cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
        for xx in range(cx - dx, cx + dx + 1):
            put(xx, yy, color)


def filled_ellipse(cx, cy, rx, ry, color):
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry if ry else 0
        dx = int(rx * (1 - t * t) ** 0.5) if abs(t) <= 1 else 0
        for xx in range(cx - dx, cx + dx + 1):
            put(xx, yy, color)


def filled_poly(points, color):
    # Scanline polygon fill.
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                t = (yy - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for xx in range(int(xs[k]), int(xs[k + 1]) + 1):
                put(xx, yy, color)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 strings of 5 cells, '#' = ink.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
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
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
}

CELL = 6  # glyph advance in font units (5 + 1 spacing)


def text_width(s, scale):
    return len(s) * CELL * scale - scale


def draw_text(x, y, s, scale, color):
    for ci, ch in enumerate(s):
        glyph = FONT.get(ch, FONT[" "])
        ox = x + ci * CELL * scale
        for r, row in enumerate(glyph):
            for c, cell in enumerate(row):
                if cell == "1":
                    fill_rect(ox + c * scale, y + r * scale, scale, scale, color)


def wrap_text(s, scale, max_w):
    """Greedy word wrap; returns list of lines."""
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_text_block(x, y, s, scale, color, max_w, line_h):
    for i, ln in enumerate(wrap_text(s, scale, max_w)):
        draw_text(x, y + i * line_h, ln, scale, color)


# ---------------------------------------------------------------- pictograms
def pic_skyline(x, y, s):
    """Beijing skyline with a red flag."""
    fill_rect(x, y, s, s, (214, 228, 238))
    fill_rect(x + 8, y + 45, 26, 65, NAVY2)
    fill_rect(x + 38, y + 25, 30, 85, NAVY)
    fill_rect(x + 72, y + 55, 24, 55, NAVY2)
    filled_circle(x + 84, y + 18, 10, GOLD)
    line(x + 53, y + 25, x + 53, y + 4, RED, 3)
    filled_poly([(53 + x, 4 + y), (53 + x, 16 + y), (72 + x, 10 + y)], RED)
    for bx in (12, 44, 76):
        fill_rect(x + bx, y + 60, 5, 5, GOLD)
        fill_rect(x + bx, y + 75, 5, 5, GOLD)


def pic_chart(x, y, s):
    """Rising market chart (Buffett)."""
    fill_rect(x, y, s, s, (224, 238, 226))
    bars = [(12, 62, 14, 34), (32, 48, 14, 48), (52, 36, 14, 60), (72, 20, 14, 76)]
    for bx, by, bw, bh in bars:
        fill_rect(x + bx, y + by, bw, bh, TEAL)
    line(x + 12, y + 58, x + 30, y + 44, NAVY, 4)
    line(x + 30, y + 44, x + 52, y + 32, NAVY, 4)
    line(x + 52, y + 32, x + 84, y + 14, NAVY, 4)
    filled_poly([(84 + x, 8 + y), (98 + x, 16 + y), (82 + x, 20 + y)], NAVY)


def pic_star(x, y, s):
    """Gold star over a film strip (Michael Caine)."""
    fill_rect(x, y, s, s, (242, 230, 200))
    import math
    cx, cy, r1, r2 = x + 55, y + 42, 36, 15
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r1 if i % 2 == 0 else r2
        pts.append((cx + int(r * math.cos(ang)), cy + int(r * math.sin(ang))))
    filled_poly(pts, GOLD)
    fill_rect(x + 8, y + 86, 94, 18, NAVY)
    for i in range(5):
        fill_rect(x + 14 + i * 18, y + 90, 10, 10, WHITE)


def pic_globe(x, y, s):
    """UN globe."""
    fill_rect(x, y, s, s, (222, 234, 244))
    filled_circle(x + 55, y + 55, 42, BLUE)
    filled_ellipse(x + 42, y + 40, 16, 10, GREEN)
    filled_ellipse(x + 70, y + 70, 14, 9, GREEN)
    filled_ellipse(x + 66, y + 32, 9, 6, GREEN)
    for dx in (-20, 0, 20):
        for yy in range(y + 16, y + 95):
            xx = x + 55 + dx
            if (xx - (x + 55)) ** 2 / 42.0 ** 2 + (yy - (y + 55)) ** 2 / 42.0 ** 2 <= 1:
                put(xx, yy, WHITE)
    line(x + 13, y + 55, x + 97, y + 55, WHITE, 2)


def pic_satellite(x, y, s):
    """Satellite in orbit (space weapon test)."""
    fill_rect(x, y, s, s, (228, 228, 240))
    for k in range(0, 360, 12):
        import math
        a = math.radians(k)
        ox = x + 55 + int(48 * math.cos(a))
        oy = y + 55 + int(20 * math.sin(a))
        put(ox, oy, GREY)
    fill_rect(x + 14, y + 46, 26, 18, BLUE)
    fill_rect(x + 70, y + 46, 26, 18, BLUE)
    fill_rect(x + 44, y + 42, 22, 26, NAVY)
    filled_circle(x + 55, y + 55, 6, GOLD)
    filled_circle(x + 92, y + 18, 3, RED)
    filled_circle(x + 20, y + 22, 3, GOLD)
    filled_circle(x + 88, y + 88, 3, WHITE)


def pic_boat(x, y, s):
    """Small boat on waves (migrant boat sinks)."""
    fill_rect(x, y, s, s, (216, 232, 240))
    filled_poly([(x + 22, y + 58), (x + 88, y + 58), (x + 78, y + 76), (x + 32, y + 76)],
                (122, 72, 32))
    line(x + 55, y + 58, x + 55, y + 22, NAVY, 3)
    filled_poly([(x + 55, y + 24), (x + 55, y + 54), (x + 82, y + 54)], WHITE)
    for wy, wx0 in ((86, 12), (96, 30), (86, 62), (96, 78)):
        line(x + wx0, wy, x + wx0 + 16, wy, BLUE, 3)
    filled_circle(x + 90, y + 16, 9, GOLD)


PICS = [pic_skyline, pic_chart, pic_star, pic_globe, pic_satellite, pic_boat]

# ---------------------------------------------------------------- stories
STORIES = [
    ("CHINA", RED,
     "KIM IN BEIJING",
     "KIM JONG UN ARRIVES IN BEIJING FOR HIS FIRST STATE VISIT TO CHINA "
     "IN 15 YEARS. XI WELCOMES HIM; CLOSER TIES PLEDGED."),
    ("BUSINESS", NAVY,
     "BUFFETT DEAD AT 96",
     "WARREN BUFFETT, BERKSHIRE HATHAWAY CHAIRMAN AND LEGENDARY INVESTOR, "
     "DIES AT 96. TRIBUTES POUR IN WORLDWIDE."),
    ("CULTURE", TEAL,
     "MICHAEL CAINE DEAD AT 93",
     "BRITISH ACTING LEGEND AND TWO-TIME OSCAR WINNER DIES AT 93."),
    ("MIDDLE EAST", PURPLE,
     "UN: WAR CRIMES IN LEBANON",
     "A UN INQUIRY FINDS REASONABLE GROUNDS TO BELIEVE ISRAEL MAY HAVE "
     "COMMITTED WAR CRIMES IN LEBANON."),
    ("SPACE", BLUE,
     "CHINA TESTED SPACE WEAPON",
     "CHINA TESTED A NEW IN-ORBIT SPACE WEAPON IN OCTOBER, REUTERS "
     "REPORTS. THE PENTAGON CONFIRMS."),
    ("AFRICA", NAVY2,
     "MIGRANT BOAT SINKS",
     "A MIGRANT BOAT SINKS OFF THE COAST OF MAURITANIA. SCORES FEARED DEAD."),
]


def draw_panel(x, y, w, h, num, tag, color, headline, summary, pic_fn):
    fill_rect(x, y, w, h, WHITE)
    rect_border(x, y, w, h, NAVY, 3)
    fill_rect(x + 3, y + 3, w - 6, 34, color)
    draw_text(x + 14, y + 11, tag, 2, WHITE)
    # Numbered badge at the right end of the strip.
    badge = str(num)
    bw = text_width(badge, 2)
    fill_rect(x + w - 16 - bw - 10, y + 9, bw + 10, 22, WHITE)
    draw_text(x + w - 16 - bw - 5, y + 12, badge, 2, color)
    # Headline, up to two lines, scale 3.
    lines = wrap_text(headline, 3, w - 28)
    for i, ln in enumerate(lines[:2]):
        draw_text(x + 14, y + 50 + i * 26, ln, 3, NAVY)
    fill_rect(x + 14, y + 50 + len(lines[:2]) * 26 + 2, 64, 3, GOLD)
    # Pictogram bottom-left, summary to its right.
    pic_y = y + 116
    pic_fn(x + 14, pic_y, 110)
    rect_border(x + 14, pic_y, 110, 110, NAVY, 2)
    draw_text_block(x + 140, pic_y + 4, summary, 2, INK, w - 154, 17)


def draw():
    fill_rect(0, 0, W, H, PAPER)
    rect_border(8, 8, W - 16, H - 16, NAVY, 4)

    # ---- masthead
    fill_rect(24, 24, 976, 144, NAVY)
    title = "THE WORLD TODAY"
    tw = text_width(title, 7)
    draw_text((W - tw) // 2, 40, title, 7, WHITE)
    fill_rect(200, 100, 624, 3, GOLD)
    date = "THURSDAY 3 DECEMBER 2026"
    dw = text_width(date, 3)
    draw_text((W - dw) // 2, 110, date, 3, GOLD)
    sub = "SIX STORIES FROM AROUND THE WORLD"
    sw = text_width(sub, 2)
    draw_text((W - sw) // 2, 140, sub, 2, WHITE)

    # ---- six panels, 2 columns x 3 rows
    pw, ph = 476, 248
    xs = (24, 524)
    ys = (188, 452, 716)
    for i, (tag, color, headline, summary) in enumerate(STORIES):
        draw_panel(xs[i % 2], ys[i // 2], pw, ph, i + 1, tag, color,
                   headline, summary, PICS[i])

    # ---- footer
    foot = "WORLD NEWS - THURSDAY 3 DECEMBER 2026"
    fw = text_width(foot, 2)
    draw_text((W - fw) // 2, 978, foot, 2, GREY)


# ---------------------------------------------------------------- PNG encode
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", binascii.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)  # filter: None
        raw += px[yy * W * 3:(yy + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", ihdr)
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


def main():
    draw()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    write_png(out)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
