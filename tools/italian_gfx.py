"""Italian pictures with words for Disney's The Lion King.

    python tools/italian_gfx.py <LIONKING.EPF> <out dir>      writes the changed files, to look at them

All the words drawn as sprites use one italic font, each in its own row of 16 palette colours (same index inside
the row): level titles (LEVELS.MCH, 14 sprites of 204x46) and the hint and pause sprites (CONFUSE.MCH) in row 8,
"CONTINUE? YES NO" (CONTINUE.MCH) in row 1, "LEVEL COMPLETE" (COMPLETE.MCH) in row 0, "BUGS COLLECTED" (COLLECT.MCH)
in row 1. The new words are written with letters cut out of the English ones: each letter is one connected shape,
kept with its height above or below the line, so the new words bounce like the old ones. The font has no F, Q, Z:
F is an E whose bottom arm is replaced by the foot of a P. "GAME OVER" (GAMEOVER.MCH) stays, as in Italian games.
"""
import os
import statistics
import struct
import sys

import epf
import mapimg
import mch

# English text of each sprite: lines split by |, # = two letters drawn as one shape (not used)
LEVELS_EN = ["THE PRIDELANDS", "CAN'T WAIT|TO BE KING", "THE ELEPHANT|GRAVEYARD", "THE STAMPEDE", "SIMBA'S EXILE",
             "HAKUNA MATATA", "SIMBA'S|DESTINY", "BE PREPARED", "SIMBA'S|RETURN", "PRIDE ROCK", "#G TOSS",
             "#G HUNT 1", "#G HUNT 2", "#G HUNT 3"]
# None = the English sprite stays
LEVELS_IT = ["LE TERRE|DEL BRANCO", "VOGLIO|DIVENTARE RE", "IL CIMITERO|DEGLI ELEFANTI", "LA CARICA|DEGLI GNU",
             "L'ESILIO|DI SIMBA", None, "IL DESTINO|DI SIMBA", "SIATE PRONTI", "IL RITORNO|DI SIMBA",
             "LA RUPE|DEI RE", "LANCIO|DEGLI INSETTI", "CACCIA AGLI|INSETTI 1", "CACCIA AGLI|INSETTI 2",
             "CACCIA AGLI|INSETTI 3"]
CONFUSE_EN = ["ROAR AT|MONKEYS", "PAWS"]
# the hint gets 3 lines, 8 rows more at the bottom (the pause sprite is drawn from its top left corner, at a
# fixed place: a wider sprite would not stay centred)
CONFUSE_IT = [("RUGGISCI|ALLE|SCIMMIE", (106, 46), [13, 29, 45]), ("PAUSA", None, None)]
CONTINUE_EN = "CONTINUE?|YES NO"
COMPLETE_EN, COMPLETE_IT = "LEVEL|COMPLETE", "LIVELLO|SUPERATO"
COLLECT_EN, COLLECT_IT = "BUGS COLLECTED", "INSETTI PRESI"

# grave accent over a letter, top to bottom: palette index inside the row ('.' = transparent)
GRAVE = ["fe2...", ".fee2.", "..ff3."]


def shapes(grid):
    """Connected shapes (8 neighbours) of the drawn pixels: [(x0, y0, x1, y1, {(x, y): colour})], left to right."""
    h, w = len(grid), len(grid[0])
    seen, out = set(), []
    for y in range(h):
        for x in range(w):
            if grid[y][x] is None or (x, y) in seen:
                continue
            stack, pixels = [(x, y)], {}
            seen.add((x, y))
            while stack:
                a, b = stack.pop()
                pixels[(a, b)] = grid[b][a]
                for c in (a - 1, a, a + 1):
                    for d in (b - 1, b, b + 1):
                        if 0 <= c < w and 0 <= d < h and grid[d][c] is not None and (c, d) not in seen:
                            seen.add((c, d))
                            stack.append((c, d))
            xs, ys = [p[0] for p in pixels], [p[1] for p in pixels]
            out.append((min(xs), min(ys), max(xs), max(ys), pixels))
    return sorted(out, key=lambda s: s[0])


def lines_of(sprite, text):
    """The shapes of an English sprite, line by line: [(line text, shapes, baseline)]."""
    w, h, runs = sprite
    found = shapes(mch.to_pixels(w, h, runs))
    lines = text.split("|")
    if len(found) != sum(len(line.replace(" ", "")) for line in lines):
        raise ValueError(f"{text}: {len(found)} shapes")
    rows = [found] if len(lines) == 1 else [[s for s in found if (s[1] + s[3]) / 2 < h / 2],
                                             [s for s in found if (s[1] + s[3]) / 2 >= h / 2]]
    out = []
    for line, row in zip(lines, rows):
        if len(row) != len(line.replace(" ", "")):
            raise ValueError(f"{text}: {line!r} has {len(row)} shapes")
        out.append((line, row, statistics.median_low(s[3] for s in row)))
    return out


class Glyph:
    def __init__(self, x0, y0, x1, y1, pixels, baseline):
        self.w, self.h = x1 - x0 + 1, y1 - y0 + 1
        # index inside the row; the one pixel of index 1 (only the level titles use it) becomes 2
        self.pixels = {(x - x0, y - y0): max(c & 15, 2) for (x, y), c in pixels.items()}
        self.drop = y1 - baseline                   # bottom row below (+) or above (-) the line


class TitleFont:
    """Letters and spacing of the English sprites."""

    def __init__(self, sprites):
        self.letters, gaps, spaces = {}, [], []
        for sprite, text in sprites:
            for line, row, baseline in lines_of(sprite, text):
                i = 0
                for k, ch in enumerate(line):
                    if ch == " ":
                        continue
                    s = row[i]
                    if ch != "#":
                        self.letters.setdefault(ch, []).append(Glyph(*s, baseline))
                    if i + 1 < len(row):
                        (spaces if line[k + 1] == " " else gaps).append(row[i + 1][0] - s[2] - 1)
                    i += 1
        self.gap = statistics.median_low(gaps)
        self.space = statistics.median_low(spaces)
        e, p = self.letters["E"][0], self.letters["P"][0]
        self.letters["F"] = [letter_f(e, p)]
        self.used = {}

    def layout(self, line, gap):
        """[(x, glyph)] and the width of a line; the samples of a letter are taken in turn."""
        out, x, used = [], 0, dict(self.used)
        for ch in line:
            if ch == " ":
                x += self.space - gap
                continue
            if ch not in self.letters:
                raise ValueError(f"no {ch!r} in the title font")
            samples = self.letters[ch]
            out.append((x, samples[used.get(ch, 0) % len(samples)]))
            used[ch] = used.get(ch, 0) + 1
            x += out[-1][1].w + gap
        return out, x - gap, used

    def write(self, grid, line, centre, baseline, row, accents=()):
        """Draws a line centred on x = centre, letters closer by up to 2 pixels if it does not fit; accents =
        indices of the letters that get a grave accent."""
        for gap in (self.gap, self.gap - 1, self.gap - 2):
            glyphs, width, used = self.layout(line, gap)
            left = centre - width // 2
            if left >= 0 and left + width <= len(grid[0]):
                break
        else:
            raise ValueError(f"{line}: {width} pixels, room for {len(grid[0])}")
        self.used = used
        for n, (gx, g) in enumerate(glyphs):
            top = baseline + g.drop - g.h + 1
            for (px, py), c in g.pixels.items():
                if 0 <= top + py < len(grid):
                    grid[top + py][left + gx + px] = row * 16 + c
            if n in accents:
                for ay, shape in enumerate(GRAVE):
                    for ax, c in enumerate(shape):
                        if c != ".":
                            grid[top - len(GRAVE) - 1 + ay][left + gx + g.w // 2 - 2 + ax] = row * 16 + int(c, 16)


def letter_f(e, p):
    """F: the E without its bottom arm, then the foot of the P."""
    rows = 3                                        # the E's bottom arm and the P's foot are 3 rows
    g = Glyph(0, 0, e.w - 1, e.h - 1, {}, 0)
    g.pixels = {(x, y): c for (x, y), c in e.pixels.items() if y < e.h - rows}
    for (x, y), c in p.pixels.items():
        if y >= p.h - rows:
            g.pixels[(x, y - p.h + e.h)] = c
    g.drop = e.drop
    return g


def redraw(font, size, text, baselines, row):
    """A sprite of size (width, height) with text, its lines centred, on the given baselines."""
    w, h = size[:2]
    lines = text.split("|")
    if len(lines) != len(baselines):
        raise ValueError(f"{text}: {len(lines)} lines, {len(baselines)} baselines")
    grid = [[None] * w for _ in range(h)]
    for line, baseline in zip(lines, baselines):
        font.write(grid, line, w // 2, baseline, row)
    return w, h, mch.from_pixels(grid)


def baselines(sprite, text):
    return [baseline for _, _, baseline in lines_of(sprite, text)]


def level_baselines(sprites):
    """{number of lines: baselines}, the most common ones of the English level titles."""
    found = {}
    for sprite, text in zip(sprites, LEVELS_EN):
        found.setdefault(text.count("|") + 1, []).append(baselines(sprite, text))
    return {n: [statistics.median_low(b[i] for b in found[n]) for i in range(n)] for n in found}


def continue_sprite(font, sprite):
    """CONTINUE? / YES NO -> CONTINUI? / SÌ NO: the NO stays, SÌ goes where YES was."""
    w, h, runs = sprite
    (_, top, base1), (_, bottom, base2) = lines_of(sprite, CONTINUE_EN)
    grid = [[None] * w for _ in range(h)]
    font.write(grid, "CONTINUI?", (top[0][0] + top[-1][2] + 1) // 2, base1, 1)
    yes, no = bottom[:3], bottom[3:]
    for s in no:
        for (x, y), c in s[4].items():
            grid[y][x] = c
    font.write(grid, "SI", (yes[0][0] + yes[-1][2] + 1) // 2, base2, 1, accents={1})
    return w, h, mch.from_pixels(grid)


# --- end credits (PEOPLE_S.MAP: one screen of 40x373 cells, scrolled up) ------------------------------------------
# White tiles 1-32: & ' , - . / A-Z (names). Yellow tiles (roles and companies): 33-38 & - . / ( ), 39-47 A-I,
# 48-62 K-Y (no J, no Z), 63-65 the left end, middle and right end of the line under a company name.
WHITE = {n: c for n, c in enumerate("&',-./ABCDEFGHIJKLMNOPQRSTUVWXYZ", 1)}
YELLOW = {n: c for n, c in enumerate("&-./()ABCDEFGHIKLMNOPQRSTUVWXY", 33)}
UNDERLINE = (63, 64, 65)
# yellow letters the Italian roles need, drawn over yellow ones they do not use: tile -> (letter, white tile)
YELLOW_NEW = {61: ("Z", 32), 33: ("'", 2)}          # X (only in EXECUTIVE), & (only in MUSIC & SOUND)
CREDITS = {
    "PROGRAMMING": "PROGRAMMAZIONE",
    "TESTING": "COLLAUDO",
    "PRODUCER": "PRODUTTORE",
    "EXECUTIVE PRODUCER": "PRODUTTORE ESECUTIVO",
    "CREATIVE DIRECTOR/PRODUCER": "DIRETTORE CREATIVO/PRODUTTORE",
    "ASSISTANT PROGRAMMING": "ASSISTENTE ALLA PROGRAMMAZIONE",
    "PROGRAMMING SUPPORT": "SUPPORTO ALLA PROGRAMMAZIONE",
    "LEAD DESIGNER": "CAPO PROGETTISTA",
    "ASSISTANT DESIGNER": "ASSISTENTE PROGETTISTA",
    "BACKGROUND ART": "FONDALI",
    "ANIMATION": "ANIMAZIONE",
    "ANIMATION CLEAN-UP": "RIFINITURA ANIMAZIONI",
    "AUDIO DIRECTION": "DIREZIONE AUDIO",
    "MUSIC & SOUND": "MUSICA E SUONO",
    "SOUND DRIVER": "DRIVER AUDIO",
    "MANUAL DESIGN": "GRAFICA DEL MANUALE",
    "Q/A COORDINATION": "COORDINAMENTO COLLAUDO",
    "QUALITY ASSURANCE": "CONTROLLO QUALITA'",
    "VP PRODUCT DEVELOPMENT": "VICEPRESIDENTE SVILUPPO PRODOTTO",
    "SPECIAL THANKS TO": "RINGRAZIAMENTI SPECIALI",
    "SENIOR PRODUCER": "PRODUTTORE SENIOR",
    "ASSISTANT PRODUCER": "ASSISTENTE DI PRODUZIONE",
    "ARTWORK": "GRAFICA",
    "ADDITIONAL ART": "GRAFICA AGGIUNTIVA",
    "ART SUPPORT": "SUPPORTO GRAFICO",
    "STORYBOARDS/CONCEPT ART": "STORYBOARD/BOZZETTI",
    "ADDITIONAL MUSIC": "MUSICHE AGGIUNTIVE",
    "SOFTWARE PRODUCTION ADMIN.": "AMMINISTRAZIONE PRODUZIONE SOFTWARE",
    "PRODUCTION ASSISTANT": "ASSISTENTE DI PRODUZIONE",
    "PRODUCT ANALYST": "ANALISTA DI PRODOTTO",
    "CREATIVE/TECH CONSULTANT": "CONSULENTE CREATIVO/TECNICO",
    "PRODUCTION COORDINATOR": "COORDINATORE DI PRODUZIONE",
    "ASSISTANT TO THE PRODUCER": "ASSISTENTE DEL PRODUTTORE",
    "BUSINESS MANAGER": "RESPONSABILE COMMERCIALE",
    "PRODUCTION DESIGNER": "DIRETTORE ARTISTICO",
    "SUPERVISING ANIMATOR": "ANIMATORE SUPERVISORE",
    "ANIMATORS": "ANIMATORI",
    "ASSISTANT ANIMATORS": "ASSISTENTI ANIMATORI",
    "CLEAN-UP ARTISTS": "RIFINITORI",
    "IMAGE PROCESSING SPECIALIST": "SPECIALISTA ELABORAZIONE IMMAGINI",
    "ASSISTANT EDITOR": "ASSISTENTE AL MONTAGGIO",
    "SUPPORT ASSOCIATE TRAINEE": "TIROCINANTE DI SUPPORTO",
    "PRODUCTION COORDINATORS": "COORDINATORI DI PRODUZIONE",
    "ASSISTANT COORDINATORS": "ASSISTENTI COORDINATORI",
    "DESIGN SUPPORT": "SUPPORTO PROGETTAZIONE",
    "Q/A MANAGER": "RESPONSABILE COLLAUDO",
    "Q/A GROUP HEAD": "CAPOGRUPPO COLLAUDO",
    "LEAD ANALYST": "CAPO ANALISTA",
    "ANALYST": "ANALISTI",
    "ADDITIONAL TESTING": "COLLAUDO AGGIUNTIVO",     # underlined, like the company names
    "THE END": "FINE",                              # white
}


def credits(data):
    """PEOPLE_S.MAP with the roles in Italian, each line centred again (and its underline, if it has one)."""
    pic = mapimg.Picture(data)
    d = pic.data
    for tile, (_, white) in YELLOW_NEW.items():
        src = pic.tile(white)
        d[pic.tile_off + (tile - 1) * 64:pic.tile_off + tile * 64] = bytes(16 + c for c in src)
    yellow = {c: n for n, c in YELLOW.items() if n not in YELLOW_NEW}
    yellow.update({c: n for n, (c, _) in YELLOW_NEW.items()})
    white = {c: n for n, c in WHITE.items()}
    w, h, off = pic.screens[0]
    cells = pic.cells(0)

    def put(y, row):
        struct.pack_into(f"<{w}H", d, off + y * w * 2, *row)

    found = set()
    for y, row in enumerate(cells):
        tiles = [n & mapimg.TILE_MASK for n in row]
        is_yellow = any(n in YELLOW for n in tiles)
        text = "".join(" " if n == 0 else (YELLOW if is_yellow else WHITE).get(n, "#") for n in tiles).strip()
        if text not in CREDITS:
            continue
        found.add(text)
        new = CREDITS[text]
        start = (w - len(new)) // 2
        if start < 1:
            raise ValueError(f"credits: {new} is too long")
        table = yellow if is_yellow else white
        out = [0] * w
        for i, c in enumerate(new):
            out[start + i] = 0 if c == " " else table[c]
        put(y, out)
        if y + 1 < h and cells[y + 1][(w - len(text)) // 2] & mapimg.TILE_MASK in UNDERLINE:
            line = [0] * w
            line[start - 1], line[start + len(new)] = UNDERLINE[0], UNDERLINE[2]
            line[start:start + len(new)] = [UNDERLINE[1]] * len(new)
            put(y + 1, line)
    if set(CREDITS) - found:
        raise ValueError(f"credits: {sorted(set(CREDITS) - found)} not found")
    return bytes(d)


def graphics(read):
    """{file name: new contents} for every picture the translation changes; read(name) gives a file of
    LIONKING.EPF."""
    banks = {name: mch.read(read(name)) for name in ("LEVELS.MCH", "CONFUSE.MCH", "CONTINUE.MCH", "COMPLETE.MCH",
                                                     "COLLECT.MCH")}
    font = TitleFont(list(zip(banks["LEVELS.MCH"], LEVELS_EN)) + list(zip(banks["CONFUSE.MCH"], CONFUSE_EN)) +
                     [(banks["CONTINUE.MCH"][0], CONTINUE_EN)])
    title_lines = level_baselines(banks["LEVELS.MCH"])
    levels = [sprite if it is None else redraw(font, sprite, it, title_lines[it.count("|") + 1], 8)
              for sprite, it in zip(banks["LEVELS.MCH"], LEVELS_IT)]
    confuse = [redraw(font, size or sprite, it, lines or baselines(sprite, en), 8)
               for sprite, en, (it, size, lines) in zip(banks["CONFUSE.MCH"], CONFUSE_EN, CONFUSE_IT)]
    complete, collect = banks["COMPLETE.MCH"][0], banks["COLLECT.MCH"][0]
    return {
        "LEVELS.MCH": mch.write(levels),
        "CONFUSE.MCH": mch.write(confuse),
        "CONTINUE.MCH": mch.write([continue_sprite(font, banks["CONTINUE.MCH"][0])]),
        "COMPLETE.MCH": mch.write([redraw(font, complete, COMPLETE_IT, baselines(complete, COMPLETE_EN), 0)]),
        "COLLECT.MCH": mch.write([redraw(font, collect, COLLECT_IT, baselines(collect, COLLECT_EN), 1)]),
        "PEOPLE_S.MAP": credits(read("PEOPLE_S.MAP")),
    }


def main():
    data = open(sys.argv[1], "rb").read()
    entries = {e.name: e for e in epf.read_dir(data)}
    files = graphics(lambda name: epf.read_file(data, entries[name]))
    os.makedirs(sys.argv[2], exist_ok=True)
    for name, content in files.items():
        open(os.path.join(sys.argv[2], name), "wb").write(content)


if __name__ == "__main__":
    main()
