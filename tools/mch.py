"""Reads and writes the sprite banks (*.MCH) of Disney's The Lion King (same format as in The Jungle Book).

    python tools/mch.py show <file.MCH> <out.png> [palette.png]    all sprites side by side, numbered

Layout (from PutSprite in The Jungle Book's JUNGLEW.EXE, 4015CEh): u16 count, then count records of u16 width, u16 height,
u32 offset of the sprite data from the start of the file. Sprite data: runs of u8 x, u8 y, u8 n, n palette indices
(x counts from the right edge in the mirrored drawing, but is the column for the normal one), ended by FFh.
Index 0 inside a run is drawn like any other colour: transparency is the space between runs.
"""
import struct
import sys


def read(data):
    count = struct.unpack_from("<H", data, 0)[0]
    sprites = []
    for i in range(count):
        w, h, off = struct.unpack_from("<HHI", data, 2 + i * 8)
        runs = []
        p = off
        while data[p] != 0xFF:
            x, y, n = data[p], data[p + 1], data[p + 2]
            runs.append((x, y, bytes(data[p + 3:p + 3 + n])))
            p += 3 + n
        sprites.append((w, h, runs))
    return sprites


def write(sprites):
    """sprites: list of (width, height, runs). Returns the bank."""
    head = bytearray(struct.pack("<H", len(sprites)))
    body = bytearray()
    base = 2 + 8 * len(sprites)
    for w, h, runs in sprites:
        head += struct.pack("<HHI", w, h, base + len(body))
        for x, y, px in runs:
            body += bytes((x, y, len(px))) + px
        body.append(0xFF)
    return bytes(head + body)


def to_pixels(w, h, runs):
    """A w*h grid of palette indices, None = transparent."""
    grid = [[None] * w for _ in range(h)]
    for x, y, px in runs:
        for i, c in enumerate(px):
            if 0 <= y < h and 0 <= x + i < w:
                grid[y][x + i] = c
    return grid


def from_pixels(grid):
    """Runs from a grid of palette indices (None = transparent)."""
    runs = []
    for y, row in enumerate(grid):
        x = 0
        while x < len(row):
            if row[x] is None:
                x += 1
                continue
            start = x
            while x < len(row) and row[x] is not None and x - start < 255:
                x += 1
            runs.append((start, y, bytes(row[start:x])))
    return runs


def show(path, out, palette=None):
    from PIL import Image, ImageDraw
    sprites = read(open(path, "rb").read())
    pal = palette or [((i * 37) % 256, (i * 91) % 256, (i * 157) % 256) for i in range(256)]
    scale = 3
    widths = [max(w, 8) for w, _, _ in sprites]
    height = max(h for _, h, _ in sprites) + 12
    total = sum(widths) + 4 * len(sprites)
    cols = max(1, min(len(sprites), (1200 // scale) // (max(widths) + 4)))
    rows = (len(sprites) + cols - 1) // cols
    cell = max(widths) + 4
    img = Image.new("RGB", (cols * cell * scale, rows * height * scale), (40, 40, 40))
    draw = ImageDraw.Draw(img)
    for i, (w, h, runs) in enumerate(sprites):
        cx, cy = (i % cols) * cell, (i // cols) * height
        grid = to_pixels(w, h, runs)
        for y in range(h):
            for x in range(w):
                c = grid[y][x]
                if c is not None:
                    draw.rectangle([(cx + x) * scale, (cy + 10 + y) * scale, (cx + x + 1) * scale - 1,
                                    (cy + 10 + y + 1) * scale - 1], fill=pal[c])
        draw.text((cx * scale, cy * scale), str(i), fill=(255, 255, 0))
    img.save(out)
    print(f"{len(sprites)} sprites, total width {total}")


if __name__ == "__main__":
    if sys.argv[1] == "show":
        show(sys.argv[2], sys.argv[3])
