"""The LE executable inside LIONKING.EXE (Watcom, bound to DOS/4GW): objects, pages and internal fixups.

LIONKING.EXE = the DOS/4GW extender, then at BASE an MZ stub whose e_lfanew points to the LE header. Page data
offsets in the header count from BASE, the other tables from the LE header. Object 1 is the code, object 2 the data.

A pointer in the program is a fixup record: where it is (page, offset in the page) and what it points to (object,
offset). The loader writes the target address over the source bytes, so moving data means changing the target
offsets in the fixup records (and, to keep the file tidy, the bytes in the page data too).
"""
import struct

MAGIC_OFFSET = 0x3C


class Fixup:
    """One source of an internal fixup."""

    def __init__(self, page, src, src_type, obj, target, target_pos, target_size, src_pos):
        self.page, self.src, self.src_type = page, src, src_type
        self.src_pos = src_pos                                         # where the source offset is stored
        self.obj, self.target = obj, target
        self.target_pos, self.target_size = target_pos, target_size   # where the target offset is stored in the file


class LE:
    def __init__(self, data):
        self.data = bytearray(data)
        d = self.data
        self.le = d.find(b"LE\0\0")
        base = None
        for off in range(0, self.le, 2):
            if d[off:off + 2] == b"MZ" and off + struct.unpack_from("<I", d, off + MAGIC_OFFSET)[0] == self.le:
                base = off
        if base is None:
            raise ValueError("no MZ stub pointing to the LE header")
        self.base = base
        h = lambda o: struct.unpack_from("<I", d, self.le + o)[0]
        self.page_size, self.page_count = h(0x28), h(0x14)
        self.last_page = h(0x2C)
        self.fixpage, self.fixrec = self.le + h(0x68), self.le + h(0x6C)
        self.data_pages = base + h(0x80)
        self.objects = []
        for i in range(h(0x44)):
            vs, vbase, flags, pidx, pcnt, _ = struct.unpack_from("<6I", d, self.le + h(0x40) + i * 24)
            self.objects.append({"size": vs, "base": vbase, "first_page": pidx, "pages": pcnt})
        self.fixups = self._read_fixups()

    def file_offset(self, obj, off):
        """File offset of byte off of object obj (1-based), if it is in the file."""
        o = self.objects[obj - 1]
        page = o["first_page"] + off // self.page_size
        return self.data_pages + (page - 1) * self.page_size + off % self.page_size

    def object_offset(self, file_off):
        for n, o in enumerate(self.objects, 1):
            start = self.file_offset(n, 0)
            if start <= file_off < start + o["pages"] * self.page_size:
                return n, file_off - start
        raise ValueError(f"{file_off:X}h is not in an object")

    def _read_fixups(self):
        d, out = self.data, []
        for page in range(1, self.page_count + 1):
            p = self.fixrec + struct.unpack_from("<I", d, self.fixpage + (page - 1) * 4)[0]
            end = self.fixrec + struct.unpack_from("<I", d, self.fixpage + page * 4)[0]
            while p < end:
                src_type, flags = d[p], d[p + 1]
                p += 2
                if src_type & 0x20:
                    count = d[p]
                    p += 1
                else:
                    src_pos = p
                    src = struct.unpack_from("<h", d, p)[0]
                    p += 2
                if flags & 3 != 0:
                    raise ValueError(f"page {page}: external fixup type {flags & 3}")
                if flags & 0x40:
                    obj = struct.unpack_from("<H", d, p)[0]
                    p += 2
                else:
                    obj = d[p]
                    p += 1
                target, tpos, tsize = None, None, 0
                if src_type & 0x0F != 2:                          # selector fixups have no offset
                    tsize = 4 if flags & 0x10 else 2
                    tpos = p
                    target = struct.unpack_from("<I" if tsize == 4 else "<H", d, p)[0]
                    p += tsize
                if flags & 0x04:
                    p += 4 if flags & 0x20 else 2
                if src_type & 0x20:
                    for _ in range(count):
                        out.append(Fixup(page, struct.unpack_from("<h", d, p)[0], src_type & 0x0F, obj, target, tpos,
                                         tsize, p))
                        p += 2
                else:
                    out.append(Fixup(page, src, src_type & 0x0F, obj, target, tpos, tsize, src_pos))
        return out

    def page_object(self, page):
        for n, o in enumerate(self.objects, 1):
            if o["first_page"] <= page < o["first_page"] + o["pages"]:
                return n, (page - o["first_page"]) * self.page_size
        raise ValueError(page)

    def retarget(self, fix, new_target):
        """Points fixup fix at new_target (same object), in the record and in the page data."""
        if fix.target_size == 2 and new_target > 0xFFFF:
            raise ValueError("16-bit target offset")
        struct.pack_into("<I" if fix.target_size == 4 else "<H", self.data, fix.target_pos, new_target)
        if fix.src_type == 7 and fix.src >= 0:                    # 32-bit offset: keep the page bytes in step
            obj, start = self.page_object(fix.page)
            pos = self.file_offset(obj, start + fix.src)
            old = struct.unpack_from("<I", self.data, pos)[0]
            if old == fix.target:
                struct.pack_into("<I", self.data, pos, new_target)
        fix.target = new_target

    def source(self, fix):
        """(object, offset) of the bytes the loader patches."""
        obj, start = self.page_object(fix.page)
        return obj, start + fix.src

    def move_source(self, fix, new_src):
        """Moves the patched bytes of fix to offset new_src of its object, in the same page."""
        obj, start = self.page_object(fix.page)
        if not 0 <= new_src - start <= self.page_size - 4:
            raise ValueError(f"fixup source {new_src:X}h leaves page {fix.page}")
        struct.pack_into("<h", self.data, fix.src_pos, new_src - start)
        fix.src = new_src - start

    def sources(self, obj, start, end):
        """Fixups whose patched bytes start in [start, end) of object obj."""
        return [f for f in self.fixups if self.source(f)[0] == obj and start <= self.source(f)[1] < end]

    def refs(self, obj, start, end):
        """Fixups pointing into [start, end) of object obj."""
        return [f for f in self.fixups if f.obj == obj and f.target is not None and start <= f.target < end]
