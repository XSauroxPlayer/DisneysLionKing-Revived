"""Italian translation of the texts in LIONKING.EXE and of the pictures with words in LIONKING.EPF (Disney's The
Lion King, GOG build).

    python tools/italian.py <LIONKING.EXE in> <LIONKING.EXE out> <LIONKING.EPF in> <LIONKING.EPF out>

Texts (see NOTES.md, "Italian translation"): a text record is u32 address of the buffer it is drawn from, u16 number
of lines, then the lines, each ended by 0 (an empty line is a lone 0). Letters are drawn with F8X8_S.MCH, glyph =
character - 20h (a-z as A-Z); the font has A-Z, digits, ! " $ % & ' ( ) * + , - . / : ; = ? and @ for the copyright
sign. Its letters fill all 8 rows, so an accent is written as an apostrophe, as Italian games of the time did
("DIFFICOLTA'"). Records that change length are rewritten in their block: the pointers to them and the buffer
address at their start are LE fixups, which move with them (tools/le.py). Anything else pointing into a rewritten
block, or from it, stops the build.
"""
import struct
import sys

import epf
import italian_gfx
import le

GOG_SIZE = 673469
ALLOWED = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!\"$%&'()*+,-./:;=? @")
ACCENTS = {"À": "A'", "È": "E'", "É": "E'", "Ì": "I'", "Ò": "O'", "Ù": "U'"}


def text(s, length=None):
    """Bytes of s in the menu font, padded with spaces to length."""
    s = "".join(ACCENTS.get(c, c) for c in s)
    bad = set(s) - ALLOWED
    if bad:
        raise ValueError(f"{s!r}: {''.join(sorted(bad))} not in the font")
    if length is not None:
        if len(s) > length:
            raise ValueError(f"{s!r}: longer than {length}")
        s = s.ljust(length)
    return s.encode("ascii")


# --- fixed-length texts, changed in place: (English, Italian) -------------------------------------------------
IN_PLACE = [
    # the start screen (the password field is further along the second line, from column 36)
    (b"Disney's The Lion King", "IL RE LEONE DI DISNEY"),
    (b"Press ENTER to continue   ", "PREMI INVIO PER CONTINUARE"),
    # title menu
    (b"start\0\0options", "GIOCA\0\0OPZIONI"),
    (b"cheat enabled", "TRUCCO ATTIVO"),
    # Options > Redefine Keys
    (b"Define keyboard controls", "CONFIGURA I TASTI"),
]
# the 8 key labels: 21 letters, the game writes the key name over the last 4
KEY_LABELS = [
    (b"   Up key            ", "  SU"),
    (b"   Down key          ", "  GIÙ"),
    (b"   Left key          ", "  SINISTRA"),
    (b"   Right key         ", "  DESTRA"),
    (b"   Jump              ", "  SALTO"),
    (b"   Slash (Adult)     ", "  ZAMPATA ADULTO"),
    (b"   Roar              ", "  RUGGITO"),
    (b"   Maul (Adult)      ", "  PRESA ADULTO"),
]
KEY_NAME = 4
# key names: 4 letters per PC scan code, from file offset 8781Dh
KEY_NAMES_AT = 0x8781D
KEY_NAMES = {0x1C: (b" RET", " INV"), 0x39: (b" SPC", "SPAZ"), 0x48: (b" UP ", " SU "), 0x4B: (b"LEFT", " SIN"),
             0x4D: (b"RGHT", " DES"), 0x50: (b"DOWN", "GIÙ")}

# printed on the DOS screen when the game quits (DOSBox closes right after): plain text, not longer
CONSOLE = [
    (b"Thank you for playing The Lion King.", b"Grazie per aver giocato!"),
    (b"Incorrect password\r\n", b"Password errata\r\n"),
]

# --- the options menu and its values: one block of records, rewritten -------------------------------------------
OPTIONS_BLOCK = (0x87A49, 0x87AC0)
OPTIONS = [
    # labels at x = 80, values at x = 192: 13 letters at most on the lines with a value
    ["DIFFICOLTÀ", "", "MUSICA", "", "EFFETTI", "", "COMANDI", "", "ESCI"],
    ["FACILE"], ["NORMALE"], ["DIFFICILE"], ["SÌ"], ["NO"],
]


def replace_once(data, old, new):
    if len(old) != len(new):
        raise ValueError(f"{old!r}: length changes")
    i = data.find(old)
    if i < 0 or data.find(old, i + 1) >= 0:
        raise ValueError(f"{old!r}: not found exactly once")
    data[i:i + len(old)] = new


def records(data, start, end):
    """[(offset, length)] of the text records from start up to end."""
    out, p = [], start
    while p < end:
        q = p + 6
        for _ in range(struct.unpack_from("<H", data, p + 4)[0]):
            q = data.index(0, q) + 1
        out.append((p, q - p))
        p = q
    if p != end:
        raise ValueError(f"records from {start:X}h end at {p:X}h, not {end:X}h")
    return out


def rewrite_records(exe, start, end, lines):
    """Writes the records again with new lines (same buffers) over [start, end), zero-filled, and moves the fixups:
    the pointers to each record and the buffer address at its start."""
    d = exe.data
    old = records(d, start, end)
    if len(old) != len(lines):
        raise ValueError(f"block {start:X}h: {len(old)} records, {len(lines)} given")
    obj, ostart = exe.object_offset(start)
    _, oend = exe.object_offset(end)
    moved, new = {}, bytearray()
    for (pos, _), rec in zip(old, lines):
        moved[exe.object_offset(pos)[1]] = ostart + len(new)
        new += d[pos:pos + 4] + struct.pack("<H", len(rec)) + b"".join(text(s) + b"\0" for s in rec)
    if len(new) > end - start:
        raise ValueError(f"block {start:X}h: {len(new)} bytes, room for {end - start}")
    refs, sources = exe.refs(obj, ostart, oend), exe.sources(obj, ostart, oend)
    for fix in refs:
        if fix.target not in moved:
            raise ValueError(f"fixup to {fix.target:X}h in block {start:X}h not accounted for")
    for fix in sources:
        if exe.source(fix)[1] not in moved:
            raise ValueError(f"fixup source at {exe.source(fix)[1]:X}h in block {start:X}h not accounted for")
    for fix in refs:
        exe.retarget(fix, moved[fix.target])
    for fix in sources:
        exe.move_source(fix, moved[exe.source(fix)[1]])
    d[start:end] = new + bytes(end - start - len(new))
    return len(new), end - start


def translate_exe(data):
    if len(data) != GOG_SIZE:
        raise ValueError("not the GOG LIONKING.EXE")
    exe = le.LE(data)
    d = exe.data
    for old, new in IN_PLACE:
        replace_once(d, old, b"\0".join(text(n, len(o)) for n, o in zip(new.split("\0"), old.split(b"\0"))))
    for old, new in KEY_LABELS:
        replace_once(d, old, text(new, len(old) - KEY_NAME) + old[-KEY_NAME:])
    for code, (old, new) in KEY_NAMES.items():
        at = KEY_NAMES_AT + KEY_NAME * code
        if d[at:at + KEY_NAME] != old:
            raise ValueError(f"key name {code:X}h is not {old!r}")
        d[at:at + KEY_NAME] = text(new, KEY_NAME)
    for old, new in CONSOLE:
        replace_once(d, old, new + bytes(len(old) - len(new)))
    report = [("options", rewrite_records(exe, *OPTIONS_BLOCK, OPTIONS))]
    return bytes(d), report


def translate_epf(data):
    """LIONKING.EPF with the Italian pictures (changed files stored uncompressed)."""
    entries = {e.name: e for e in epf.read_dir(data)}
    return epf.replace(data, italian_gfx.graphics(lambda name: epf.read_file(data, entries[name])))


def main():
    exe_in, exe_out, epf_in, epf_out = sys.argv[1:5]
    out, report = translate_exe(open(exe_in, "rb").read())
    for name, (used, room) in report:
        print(f"{name}: {used} of {room} bytes")
    open(exe_out, "wb").write(out)
    open(epf_out, "wb").write(translate_epf(open(epf_in, "rb").read()))


if __name__ == "__main__":
    main()
