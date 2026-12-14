"""Reads and writes the full-screen pictures (*.MAP) of Disney's The Lion King (same format as in The Jungle Book).

    python tools/mapimg.py show <file.MAP> <out prefix>      one PNG per screen

Layout: u32 offset of the palette (256 colours, 6-bit RGB), u32 offset of the tiles (8x8 pixels, 64 bytes each,
row by row), then screens: u32 width and u32 height in tiles and u32 offset of width*height u16 tile numbers, row by
row; a zero width ends the list. Tile number bits above the tile index are flags (see TILE_MASK).
"""
import struct
import sys

TILE_MASK = 0x1FFF


class Picture:
    def __init__(self, data):
        self.data = bytearray(data)
        pal_off, self.tile_off = struct.unpack_from("<II", data, 0)
        self.palette = [tuple(c * 255 // 63 for c in data[pal_off + i * 3:pal_off + i * 3 + 3]) for i in range(256)]
        self.pal_off = pal_off
        self.screens = []
        p = 8
        while True:
            w, h, off = struct.unpack_from("<III", data, p)
            if w == 0:
                break
            self.screens.append((w, h, off))
            p += 12
        first_map = min(off for _, _, off in self.screens)
        self.tile_count = (first_map - self.tile_off) // 64

    def tile(self, n):
        """The pixels of map cell value n: tile n - 1 (as the game reads it); 0 is an empty cell."""
        if n & TILE_MASK == 0:
            return bytes(64)
        o = self.tile_off + ((n & TILE_MASK) - 1) * 64
        return self.data[o:o + 64]

    def cells(self, screen):
        w, h, off = self.screens[screen]
        return [[struct.unpack_from("<H", self.data, off + (y * w + x) * 2)[0] for x in range(w)] for y in range(h)]

    def pixels(self, screen):
        """Rows of palette indices."""
        w, h, _ = self.screens[screen]
        rows = [bytearray(w * 8) for _ in range(h * 8)]
        for ty, line in enumerate(self.cells(screen)):
            for tx, n in enumerate(line):
                t = self.tile(n)
                hflip, vflip = n & 0x4000, n & 0x8000
                for y in range(8):
                    src = t[(7 - y if vflip else y) * 8:(7 - y if vflip else y) * 8 + 8]
                    if hflip:
                        src = src[::-1]
                    rows[ty * 8 + y][tx * 8:tx * 8 + 8] = src
        return rows

    def image(self, screen):
        from PIL import Image
        rows = self.pixels(screen)
        img = Image.new("P", (len(rows[0]), len(rows)))
        img.putdata([c for r in rows for c in r])
        img.putpalette([v for c in self.palette for v in c])
        return img


def main():
    if sys.argv[1] == "show":
        pic = Picture(open(sys.argv[2], "rb").read())
        flags = set()
        for i in range(len(pic.screens)):
            for line in pic.cells(i):
                for n in line:
                    flags.add(n & ~TILE_MASK & 0xFFFF)
            pic.image(i).convert("RGB").save(f"{sys.argv[3]}_{i}.png")
        print(f"{len(pic.screens)} screens {[s[:2] for s in pic.screens]}, {pic.tile_count} tiles, flags {sorted(hex(f) for f in flags)}")


if __name__ == "__main__":
    main()
