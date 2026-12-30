#!/usr/bin/env python3
"""Generate the WorkoutCounter app icons (stopwatch glyph).

Pure stdlib (zlib + struct), no dependencies. Run from the repo root:
    python3 tools/generate_icons.py

Produces icons/<size>/harbour-workoutcounter.png for the sizes listed in
SAILFISHAPP_ICONS in harbour-workoutcounter.pro.
"""

import math
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = [86, 108, 128, 172]
SUPERSAMPLE = 4

BACKGROUND = (16, 110, 140, 255)     # petrol blue rounded square
FOREGROUND = (255, 255, 255, 255)    # white stopwatch glyph


def rounded_rect_contains(x, y, size, radius):
    """Point-in-rounded-rect test for a rect spanning [0,size] x [0,size]."""
    if x < 0 or y < 0 or x > size or y > size:
        return False
    cx = min(max(x, radius), size - radius)
    cy = min(max(y, radius), size - radius)
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def segment_distance(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def render(size):
    """Render one icon at SUPERSAMPLE x resolution, return flat RGBA rows."""
    s = size * SUPERSAMPLE
    radius = 0.20 * s
    cx, cy = 0.5 * s, 0.56 * s          # stopwatch centre
    r_outer = 0.30 * s
    ring = 0.055 * s                    # ring thickness
    hand_len = 0.20 * s
    hand_w = 0.045 * s
    dot_r = 0.045 * s
    btn_w, btn_h = 0.16 * s, 0.07 * s   # top button
    btn_cx, btn_cy = 0.5 * s, cy - r_outer - 0.02 * s

    pixels = bytearray()
    for y in range(s):
        for x in range(s):
            inside_bg = rounded_rect_contains(x + 0.5, y + 0.5, s, radius)
            color = BACKGROUND if inside_bg else (0, 0, 0, 0)

            if inside_bg:
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                dist = math.hypot(dx, dy)
                on_ring = abs(dist - (r_outer - ring / 2)) <= ring / 2
                on_dot = dist <= dot_r
                # hand pointing to 1-2 o'clock
                hx, hy = cx + hand_len * math.cos(-math.pi / 3), cy + hand_len * math.sin(-math.pi / 3)
                on_hand = segment_distance(x + 0.5, y + 0.5, cx, cy, hx, hy) <= hand_w / 2
                on_button = (abs(x + 0.5 - btn_cx) <= btn_w / 2
                             and abs(y + 0.5 - btn_cy) <= btn_h / 2)
                if on_ring or on_dot or on_hand or on_button:
                    color = FOREGROUND

            pixels += bytes(color)
    return pixels, s


def downsample(pixels, s, size):
    out = bytearray()
    factor = SUPERSAMPLE
    for y in range(size):
        for x in range(size):
            r = g = b = a = 0
            for sy in range(factor):
                for sx in range(factor):
                    i = ((y * factor + sy) * s + (x * factor + sx)) * 4
                    r += pixels[i]
                    g += pixels[i + 1]
                    b += pixels[i + 2]
                    a += pixels[i + 3]
            n = factor * factor
            out += bytes((r // n, g // n, b // n, a // n))
    return out


def write_png(path, size, rgba):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)  # filter type 0
        raw += rgba[y * stride:(y + 1) * stride]

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes)" % (path, len(png)))


def main():
    for size in SIZES:
        pixels, s = render(size)
        rgba = downsample(pixels, s, size)
        out_dir = os.path.join(ROOT, "icons", "%dx%d" % (size, size))
        os.makedirs(out_dir, exist_ok=True)
        write_png(os.path.join(out_dir, "harbour-workoutcounter.png"), size, rgba)


if __name__ == "__main__":
    main()
