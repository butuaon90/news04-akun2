"""THE WORLD TODAY: a one-day front page for Friday 4 December 2026.

A self-contained, deterministic picture maker. Standard library only.
It draws a masthead, a lead story with an illustration, a timeline of
the day from east to west, and a grid of further stories, then writes
one PNG to /output/entry.png. No network, no clock, no randomness.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (252, 252, 247)
INK = (22, 22, 22)
RED = (176, 30, 30)
GREY = (112, 112, 108)
FAINT = (214, 214, 206)
SKY = (141, 183, 214)
SEA = (43, 96, 145)
SUN = (241, 183, 63)
CLOUD = (250, 250, 246)
HULL = (28, 30, 34)
BOX_RED = (178, 52, 44)
BOX_BLUE = (52, 94, 158)
BOX_YELLOW = (233, 190, 60)
BOX_GREEN = (64, 128, 84)

# A 5x7 bitmap font, drawn from scratch for this page. Each glyph is
# seven rows of five pixels; "1" is ink and "0" is empty.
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
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    ",": ("00000", "00000", "00000", "00000", "00110", "00100", "01000"),
    ":": ("00000", "00110", "00110", "00000", "00110", "00110", "00000"),
    ";": ("00000", "00110", "00110", "00000", "00110", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}


def new_canvas():
    return bytearray(bytes(PAPER) * (WIDTH * HEIGHT))


def set_px(canvas, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (y * WIDTH + x) * 3
        canvas[i] = color[0]
        canvas[i + 1] = color[1]
        canvas[i + 2] = color[2]


def fill_rect(canvas, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(WIDTH, x + w)
    y1 = min(HEIGHT, y + h)
    for yy in range(y0, y1):
        base = (yy * WIDTH + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            canvas[i] = color[0]
            canvas[i + 1] = color[1]
            canvas[i + 2] = color[2]


def draw_line(canvas, x0, y0, x1, y1, color):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        set_px(canvas, x, y, color)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def fill_circle(canvas, cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = math.isqrt(r * r - dy * dy)
        fill_rect(canvas, cx - dx, cy + dy, 2 * dx + 1, 1, color)


def fill_poly(canvas, points, color):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                xs.append(x)
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(canvas, int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1, 1, color)


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(canvas, x, y, text, scale, color):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(canvas, cx + col * scale, y + row * scale,
                              scale, scale, color)
        cx += 6 * scale


def wrap_text(text, scale, max_width):
    char_w = 6 * scale
    per_line = max(1, max_width // char_w)
    lines = []
    for word in text.split(" "):
        while len(word) > per_line:
            lines.append(word[:per_line])
            word = word[per_line:]
        if not lines:
            lines.append(word)
        elif len(lines[-1]) + 1 + len(word) <= per_line:
            lines[-1] = lines[-1] + " " + word
        else:
            lines.append(word)
    return lines


def draw_block(canvas, x, y, text, scale, max_width, pitch, color):
    lines = wrap_text(text, scale, max_width)
    for i, line in enumerate(lines):
        draw_text(canvas, x, y + i * pitch, line, scale, color)
    return lines


# --- picture sections: masthead, lead story, timeline, grid ---

def png_bytes(canvas):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)
        raw += canvas[y * WIDTH * 3:(y + 1) * WIDTH * 3]
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


LEAD_KICKER = "STRAIT OF HORMUZ"
LEAD_HEADLINE = "IRAN CLAIMS TANKER HIT A MINE IN THE STRAIT OF HORMUZ"
LEAD_SUMMARY = ("IRAN SAYS A TANKER HIT A MINE AND CAUGHT FIRE. THE CLAIM IS "
                "UNVERIFIED AND NO SHIP WAS NAMED. BRENT NEARED $95. A UK "
                "MONITOR VERIFIED A SEPARATE LNG STRIKE; THE CREW IS SAFE.")

TIMELINE = [
    ("BEIJING", "MORNING", "KIM ARRIVES FOR XI SUMMIT"),
    ("NEW DELHI", "MORNING", "WOMEN'S BILLS PASS IN PARLIAMENT"),
    ("ABU DHABI", "MIDDAY", "UAE QUITS SUDAN MEDIATION GROUP"),
    ("ANKARA", "MIDDAY", "QUAKE OF 5.5 HITS CORUM"),
    ("KYIV", "AFTERNOON", "STRIKE HITS KYIV SHOPPING CENTRE"),
    ("GENEVA", "AFTERNOON", "GUKESH DRAWS GAME 7 IN GENEVA"),
    ("WASHINGTON", "EVENING", "JOBS REPORT DUE: 92K EXPECTED"),
]

GRID = [
    ("NORWAY", "NOBEL PRIZE CHIEF TO BE AXED"),
    ("MOSCOW", "ENVOYS SUMMONED OVER FAKE CALL"),
    ("HORN OF AFRICA", "UN SEEKS $2.8BN AGAINST HUNGER"),
    ("KATHMANDU", "5,366 DEAD IN NEPAL FLOODS"),
    ("OTTAWA", "CARNEY DROPS CLIMATE TARGET"),
    ("MEXICO", "QUAKE OF 6.8 FELT IN CAPITAL"),
    ("GAZA", "ISRAEL OKS GAZA FORCE PLAN"),
    ("SENATE", "HUANG GRILLED OVER CHIP SMUGGLING"),
    ("CLIMATE", "STRONGEST EL NINO ON RECORD TO PEAK"),
]


def draw_masthead(canvas):
    title = "THE WORLD TODAY"
    draw_text(canvas, (WIDTH - text_width(title, 8)) // 2, 26, title, 8, INK)
    fill_rect(canvas, 36, 100, 952, 6, RED)
    date = "FRIDAY, 4 DECEMBER 2026"
    draw_text(canvas, (WIDTH - text_width(date, 3)) // 2, 116, date, 3, INK)
    draw_text(canvas, 36, 120, "WORLD EDITION", 2, GREY)
    right = "ONE DAY, ONE PAGE"
    draw_text(canvas, WIDTH - 36 - text_width(right, 2), 120, right, 2, GREY)
    fill_rect(canvas, 36, 148, 952, 3, INK)


def draw_scene(canvas):
    x0, y0, x1, y1 = 692, 164, 988, 470
    fill_rect(canvas, x0, y0, x1 - x0, 3, INK)
    fill_rect(canvas, x0, y1 - 3, x1 - x0, 3, INK)
    fill_rect(canvas, x0, y0, 3, y1 - y0, INK)
    fill_rect(canvas, x1 - 3, y0, 3, y1 - y0, INK)
    fill_rect(canvas, x0 + 3, y0 + 3, x1 - x0 - 6, 163, SKY)
    fill_circle(canvas, 935, 215, 32, (250, 210, 110))
    fill_circle(canvas, 935, 215, 24, SUN)
    fill_rect(canvas, 720, 200, 70, 14, CLOUD)
    fill_rect(canvas, 745, 214, 56, 12, CLOUD)
    fill_rect(canvas, 880, 262, 64, 12, CLOUD)
    fill_rect(canvas, x0 + 3, 330, x1 - x0 - 6, y1 - 3 - 330, SEA)
    for wy in (350, 375, 400, 430):
        for wx in range(700, 980, 46):
            draw_line(canvas, wx, wy, wx + 24, wy, (190, 215, 235))
    fill_circle(canvas, 758, 320, 8, (205, 205, 200))
    fill_circle(canvas, 770, 306, 10, (205, 205, 200))
    fill_circle(canvas, 784, 290, 12, (205, 205, 200))
    fill_rect(canvas, 742, 332, 24, 26, HULL)
    fill_rect(canvas, 742, 332, 24, 6, BOX_RED)
    fill_rect(canvas, 745, 358, 52, 28, BOX_RED)
    fill_rect(canvas, 800, 358, 52, 28, BOX_BLUE)
    fill_rect(canvas, 855, 358, 52, 28, BOX_YELLOW)
    fill_rect(canvas, 910, 362, 40, 24, BOX_GREEN)
    fill_poly(canvas, [(735, 388), (955, 388), (935, 416), (755, 416)], HULL)
    draw_line(canvas, 940, 388, 940, 350, INK)
    fill_rect(canvas, 940, 350, 18, 10, RED)


def draw_lead(canvas):
    draw_text(canvas, 36, 164, LEAD_KICKER, 3, RED)
    draw_block(canvas, 36, 194, LEAD_HEADLINE, 5, 620, 42, INK)
    draw_block(canvas, 36, 336, LEAD_SUMMARY, 3, 620, 23, INK)
    draw_scene(canvas)
    draw_text(canvas, 692, 476, "THE STRAIT OF HORMUZ.", 2, GREY)
    draw_text(canvas, 692, 492, "ILLUSTRATION.", 2, GREY)
    fill_rect(canvas, 36, 514, 952, 3, INK)


def draw_timeline(canvas):
    draw_text(canvas, 36, 530, "THE DAY UNFOLDS: EAST TO WEST", 3, INK)
    fill_rect(canvas, 36, 560, 952, 2, FAINT)
    for i, (city, part, head) in enumerate(TIMELINE):
        x = 36 + i * 136
        if i:
            fill_rect(canvas, x - 4, 574, 1, 94, FAINT)
        draw_text(canvas, x, 574, city, 2, RED)
        draw_text(canvas, x, 592, part, 2, GREY)
        draw_block(canvas, x, 610, head, 2, 128, 16, INK)
    fill_rect(canvas, 36, 684, 952, 3, INK)


def draw_grid(canvas):
    for idx, (tag, head) in enumerate(GRID):
        row, col = divmod(idx, 3)
        x = 36 + col * 320
        y = 700 + row * 92
        fill_rect(canvas, x, y - 6, 304, 2, INK)
        draw_text(canvas, x, y + 4, tag, 2, RED)
        draw_block(canvas, x, y + 24, head, 3, 304, 22, INK)
    fill_rect(canvas, 36, 980, 952, 2, INK)


def draw_footer(canvas):
    foot = "THE WORLD TODAY - FRIDAY, 4 DECEMBER 2026 - ALL TIMES GMT"
    draw_text(canvas, (WIDTH - text_width(foot, 2)) // 2, 990, foot, 2, GREY)


def main():
    canvas = new_canvas()
    draw_masthead(canvas)
    draw_lead(canvas)
    draw_timeline(canvas)
    draw_grid(canvas)
    draw_footer(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes(canvas))


if __name__ == "__main__":
    main()
