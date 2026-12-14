"""Reads and writes LIONKING.EPF, the "EPFS" archive of Disney's The Lion King (East Point Software).

    python tools/epf.py list <LIONKING.EPF>
    python tools/epf.py extract <LIONKING.EPF> <out dir> [name...]

Layout (worked out on Disney's The Jungle Book, same engine: the loader in its Windows build JUNGLEW.EXE,
403FA8h..404512h):
    "EPFS", u32 offset of the directory, u8 0, u16 entry count, then the file data, one file after the other from
    offset 0Bh, then the directory: 22 bytes per entry, name (13 bytes, zero-terminated), u8 method, u32 stored size,
    u32 original size.
Methods: 0 = stored, 1 = LZW (below), 2 = "Method 2 not supported yet".
LZW: codes read most significant bit first, 9 bits at the start; 0..255 are bytes, new codes from 256. The highest
code of the current width (all ones) ends the file, the one below it empties the table (new codes from 256 again,
the width stays), and the width grows by one bit when the next new code would reach the one below that, up to 14.
"""
import os
import struct
import sys

ENTRY = struct.Struct("<13sBII")


class Entry:
    def __init__(self, name, method, size, length, offset):
        self.name, self.method, self.size, self.length, self.offset = name, method, size, length, offset


def read_dir(data):
    if data[:4] != b"EPFS":
        raise ValueError("not an EPFS archive")
    dir_off, count = struct.unpack_from("<I", data, 4)[0], struct.unpack_from("<H", data, 9)[0]
    entries, off = [], 0x0B
    for i in range(count):
        raw, method, size, length = ENTRY.unpack_from(data, dir_off + i * ENTRY.size)
        name = raw.split(b"\0", 1)[0].decode("ascii")
        entries.append(Entry(name, method, size, length, off))
        off += size
    if off != dir_off:
        raise ValueError(f"file data ends at {off:X}h, directory at {dir_off:X}h")
    return entries


def lzw_decode(src, length):
    out = bytearray()
    prefix, suffix = [0] * 16384, bytearray(16384)
    pos, buf, nbits = 0, 0, 0

    def code(width):
        nonlocal pos, buf, nbits
        while nbits < width:
            buf = ((buf << 8) | (src[pos] if pos < len(src) else 0)) & 0xFFFFFFFF
            pos += 1
            nbits += 8
        nbits -= width
        return (buf >> nbits) & ((1 << width) - 1)

    width = 9
    while True:
        next_code = 256
        old = code(width)
        if old == (1 << width) - 1:
            break
        out.append(old)
        first = old
        reset = False
        while True:
            c = code(width)
            if c == (1 << width) - 1:
                return bytes(out[:length])
            if c == (1 << width) - 2:
                reset = True
                break
            if len(out) > length:
                raise ValueError("LZW data longer than the file")
            stack = bytearray()
            cur = c
            if c >= next_code:           # KwKwK: the code being defined now
                stack.append(first)
                cur = old
            while cur > 255:
                stack.append(suffix[cur])
                cur = prefix[cur]
            stack.append(cur)
            first = cur
            stack.reverse()
            out += stack
            prefix[next_code], suffix[next_code] = old, first
            next_code += 1
            old = c
            if next_code > (1 << width) - 3 and width < 14:
                width += 1
        if not reset:
            break
    return bytes(out[:length])


def read_file(data, entry):
    raw = data[entry.offset:entry.offset + entry.size]
    if entry.method == 0:
        return raw
    if entry.method == 1:
        return lzw_decode(raw, entry.length)
    raise ValueError(f"{entry.name}: method {entry.method}")


def build(files):
    """files: list of (name, bytes, method, stored bytes). Returns the archive."""
    body = bytearray(b"EPFS" + b"\0" * 7)
    directory = bytearray()
    for name, length, method, stored in files:
        body += stored
        directory += ENTRY.pack(name.encode("ascii"), method, len(stored), length)
    struct.pack_into("<I", body, 4, len(body))
    struct.pack_into("<H", body, 9, len(files))
    return bytes(body + directory)


def replace(data, new_files):
    """The archive with some files replaced (stored uncompressed); the others keep their compressed bytes."""
    out = []
    for e in read_dir(data):
        if e.name in new_files:
            out.append((e.name, len(new_files[e.name]), 0, new_files[e.name]))
        else:
            out.append((e.name, e.length, e.method, data[e.offset:e.offset + e.size]))
    missing = set(new_files) - {e.name for e in read_dir(data)}
    if missing:
        raise ValueError(f"not in the archive: {sorted(missing)}")
    return build(out)


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    data = open(path, "rb").read()
    entries = read_dir(data)
    if cmd == "list":
        for e in entries:
            print(f"{e.name:13} m{e.method} {e.size:8} {e.length:8} @{e.offset:X}")
    elif cmd == "extract":
        out, names = sys.argv[3], set(n.upper() for n in sys.argv[4:])
        os.makedirs(out, exist_ok=True)
        for e in entries:
            if names and e.name not in names:
                continue
            content = read_file(data, e)
            if len(content) != e.length:
                print(f"{e.name}: {len(content)} bytes, expected {e.length}")
            open(os.path.join(out, e.name), "wb").write(content)


if __name__ == "__main__":
    main()
