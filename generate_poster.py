#!/usr/bin/env python3
"""Build the poster for make.fun bounty news-image-20261128.

Renders a 1024x1024 broadsheet poster summing up Saturday
28 November 2026 in twelve verified world-news stories, using only
the Python standard library: the PNG encoder is written by hand
(zlib + struct) and the text is drawn with a small 5x7 bitmap font
defined below. No Pillow, no network access, no timestamps anywhere,
so the output is fully deterministic: the same input always produces
byte-identical PNG output.

Usage:
    python3 generate_poster.py [output-path]
"""

import hashlib
import struct
import sys
import zlib

WIDTH, HEIGHT = 1024, 1024
MAX_BYTES = 1024 * 1024

PAPER = (247, 243, 232)
INK = (26, 26, 26)
NAVY = (31, 56, 100)
RED = (158, 27, 27)
RULE = (196, 188, 168)
WHITE = (255, 255, 255)

# 5x7 bitmap font. Each glyph is seven rows of five bits, "1" = ink.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "·": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "#": ("10101", "10101", "11111", "10101", "11111", "10101", "10101"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    "`": ("01000", "00100", "00000", "00000", "00000", "00000", "00000"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "{": ("00110", "01000", "01000", "11110", "01000", "01000", "00110"),
    "}": ("01100", "00010", "00010", "01111", "00010", "00010", "01100"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "\\": ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
}

BLANK = ("00000",) * 7


def new_canvas():
    return bytearray(bytes(PAPER) * (WIDTH * HEIGHT))


def fill_rect(buf, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(WIDTH, x + w)
    y1 = min(HEIGHT, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for yy in range(y0, y1):
        start = (yy * WIDTH + x0) * 3
        buf[start:start + len(row)] = row


def draw_glyph(buf, x, y, ch, scale, color):
    rows = FONT.get(ch, BLANK)
    for r in range(7):
        bits = rows[r]
        for c in range(5):
            if bits[c] == "1":
                fill_rect(buf, x + c * scale, y + r * scale, scale, scale, color)


def text_width(text, scale, bold=False):
    # Bold is a rendering effect (the glyph is drawn twice, 1 px apart);
    # it does not change the character advance, so wrapped text always
    # fits the width the wrap was computed for.
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def draw_text(buf, x, y, text, scale, color, bold=False):
    advance = 6 * scale
    cx = x
    for ch in text:
        draw_glyph(buf, cx, y, ch, scale, color)
        if bold:
            draw_glyph(buf, cx + 1, y, ch, scale, color)
        cx += advance
    return cx


def wrap(text, max_chars):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if len(trial) <= max_chars:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_block(buf, x, y, text, scale, color, max_chars, max_lines, line_h, bold=False):
    lines = wrap(text, max_chars)
    if len(lines) > max_lines:
        raise ValueError("text overflows block (%d lines): %r" % (len(lines), text))
    for i, line in enumerate(lines):
        draw_text(buf, x, y + i * line_h, line, scale, color, bold=bold)
    return len(lines)


# (kicker, headline, summary) for the ten grid stories, in reading order.
GRID = [
    ("UKRAINE",
     "RECORD DRONE NIGHT OVER MOSCOW",
     "Moscow claims 1,246 Ukrainian drones downed overnight, 462 bound for the capital. Kyiv stopped 141 of 162."),
    ("SAUDI ARABIA",
     "HOUTHI MISSILE AIMED AT RIYADH SHOT DOWN",
     "Saudi defences stop a Houthi cruise missile aimed at Riyadh, the third weapon type fired in 72 hours."),
    ("GAZA",
     "ISRAELI STRIKE KILLS TWO MSF STAFF IN GAZA",
     "An Israeli strike kills two MSF staff outside a Gaza City clinic. The charity's Gaza death toll is now 17."),
    ("AUSTRALIA",
     "LANDSLIDE ENDS 12 YEARS OF LABOR IN VICTORIA",
     "Australia's conservatives sweep Victoria. Jess Wilson, 36, is the first woman elected premier."),
    ("TAIWAN",
     "TAIWAN VOTES NUCLEAR BACK, SPLITS THE MAP",
     "Voters pass a referendum to revive nuclear power, 7.43m to 4.56m. Local polls split 11-10, KMT to DPP."),
    ("GERMANY",
     "GERMANY PASSES RECORD 556BN-EURO BUDGET",
     "The Bundestag passes a EUR 556bn budget for 2027, with EUR 210.4bn in new borrowing."),
    ("KENYA",
     "KENYA CULT LEADER GUILTY OF 123 DEATHS",
     "Paul Mackenzie is convicted of the manslaughter of 123 followers he told to fast to death in Shakahola forest."),
    ("PERU",
     "PERU HELICOPTER CRASH KILLS EIGHT",
     "A Peruvian Air Force helicopter crashes in the VRAEM valley. The pilot is the sole survivor."),
    ("LIBYA",
     "UKRAINE SINKS RUSSIAN WARSHIP OFF LIBYA",
     "Ukrainian drones sink the Russian warship Merkury off Benghazi in a solo operation, Kyiv says."),
    ("SPAIN",
     "SPAIN VOTES TOMORROW IN SNAP ELECTION",
     "Spaniards vote on Sunday in a snap election. Final polls put the People's Party ahead of the Socialists."),
]


def render():
    buf = new_canvas()

    # Masthead.
    fill_rect(buf, 0, 0, WIDTH, 96, NAVY)
    title = "THE WORLD IN ONE PAGE"
    draw_text(buf, (WIDTH - text_width(title, 4)) // 2, 16, title, 4, WHITE)
    subtitle = "SATURDAY, 28 NOVEMBER 2026 · 12 VERIFIED STORIES"
    draw_text(buf, (WIDTH - text_width(subtitle, 2)) // 2, 60, subtitle, 2, WHITE)
    fill_rect(buf, 0, 96, WIDTH, 6, RED)

    # Lead story, full width.
    draw_text(buf, 32, 116, "AFGHANISTAN", 2, RED, bold=True)
    draw_block(buf, 32, 140,
               "BLAST BESIDE AFGHAN SCHOOL KILLS 7 PUPILS",
               4, INK, 40, 2, 30, bold=True)
    draw_block(buf, 32, 206,
               "An explosion at a mining-explosives depot beside a middle school in "
               "Asadabad, Kunar, killed seven students and injured up to 99.",
               2, INK, 80, 2, 17)
    fill_rect(buf, 32, 250, WIDTH - 64, 2, RULE)

    # Grid of ten stories: two columns, five rows.
    col_x = (32, 528)
    row_y = (264, 392, 520, 648, 776)
    for i in range(6):
        fill_rect(buf, 32, 264 + i * 128, WIDTH - 64, 1, RULE)
    fill_rect(buf, 512, 264, 1, 640, RULE)
    for idx, (kicker, headline, summary) in enumerate(GRID):
        x = col_x[idx % 2]
        y = row_y[idx // 2]
        draw_text(buf, x, y, kicker, 2, RED, bold=True)
        draw_block(buf, x, y + 20, headline, 2, INK, 38, 2, 18, bold=True)
        draw_block(buf, x, y + 62, summary, 2, INK, 38, 3, 16)

    # Markets strip.
    fill_rect(buf, 32, 912, WIDTH - 64, 2, RED)
    draw_text(buf, 32, 924,
              "MARKETS - S&P 500 +1.6% TO 7,297.49 · NASDAQ +2.3% TO 24,129.50",
              2, INK, bold=True)
    draw_text(buf, 32, 942,
              "AI AND CHIP STOCKS REBOUND IN A SHORTENED POST-THANKSGIVING SESSION",
              2, INK)
    draw_text(buf, 32, 960,
              "ALSO: ARGENTINA BANS ITS CENTRAL BANK FROM PRINTING MONEY",
              2, INK)

    # Footer.
    fill_rect(buf, 32, 982, WIDTH - 64, 1, RULE)
    footer = "SOURCES: AP · REUTERS · AFP · ABC · XINHUA · MSF · CEC"
    draw_text(buf, 32, 992, footer, 2, INK)

    return bytes(buf)


def png_bytes(rgb):
    raw = b"".join(b"\x00" + rgb[y * WIDTH * 3:(y + 1) * WIDTH * 3]
                   for y in range(HEIGHT))
    compressed = zlib.compress(raw, 9)

    def chunk(kind, data):
        head = struct.pack(">I", len(data)) + kind + data
        return head + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", compressed)
            + chunk(b"IEND", b""))


def main():
    dest = sys.argv[1] if len(sys.argv) > 1 else "poster.png"
    data = png_bytes(render())
    if len(data) > MAX_BYTES:
        raise ValueError("poster is %d bytes, over the 1 MiB limit" % len(data))
    with open(dest, "wb") as handle:
        handle.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (dest, len(data), digest))


if __name__ == "__main__":
    main()
