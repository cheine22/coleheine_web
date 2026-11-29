#!/usr/bin/env python3
"""Recolour the CPH icon:  python3 tools/make_icon.py '#1e2a4c'

Writes src/assets/favicon.png (the browser-tab icon). Keep it the same colour
as --blue in src/style.css. The photography site has its own copy of this tool
for its sidebar icon; run both when the blue changes.

tools/cph-letters.png holds only the letters "CPH" (Newsreader Medium, drawn
in a browser so the real font is used) on a transparent background. This
script lays them, in cream, over a rounded square of the colour you give.
Pure standard library: a minimal PNG reader/writer, nothing to install.
"""

import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LETTER_COLOUR = (246, 243, 238)       # cream, as on the landing page
CORNER = 0.22                         # corner radius as a share of the side


def read_rgba(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, colour, _c, _f, interlace = struct.unpack(">IIBBBBB", body)
            assert (depth, colour, interlace) == (8, 6, 0), "expected 8-bit RGBA, non-interlaced"
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    raw, stride, rows, prev = zlib.decompress(idat), w * 4, [], bytearray(w * 4)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - 4] if i >= 4 else 0
            b = prev[i]
            c = prev[i - 4] if i >= 4 else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return w, h, rows


def write_rgba(path, w, h, rows):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def inside(x, y, size, r):
    """Is the point inside a rounded square of side `size`, corner radius r?"""
    cx = min(max(x, r), size - r)
    cy = min(max(y, r), size - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def main(colour):
    colour = colour.lstrip("#")
    assert len(colour) == 6, "give a colour like #13294b"
    bg = tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4))
    w, h, letters = read_rgba(os.path.join(ROOT, "tools", "cph-letters.png"))
    r, out = w * CORNER, []
    for y in range(h):
        line = bytearray()
        for x in range(w):
            # 4x4 samples per pixel give the rounded corners a smooth edge
            cover = sum(inside(x + (i + 0.5) / 4, y + (j + 0.5) / 4, w, r)
                        for i in range(4) for j in range(4)) / 16.0
            ink = letters[y][x * 4 + 3] / 255.0
            line += bytes(int(round(bg[k] * (1 - ink) + LETTER_COLOUR[k] * ink)) for k in range(3))
            line.append(int(round(255 * cover)))
        out.append(line)
    for rel in ("src/assets/favicon.png",):
        write_rgba(os.path.join(ROOT, rel), w, h, out)
        print("wrote", rel)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "#1e2a4c")
