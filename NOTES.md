# Disney's The Lion King (DOS, 1994): port notes

Goal: the original DOS game runs on Windows 10/11 from a folder, at the monitor's resolution, with nothing installed
and nothing written to Windows (no registry, no AppData). Route: a bundled, portable DOSBox Staging started by a small
launcher, as in the Aladdin and Jungle Book ports. No code patch is needed.

## Sources (local, not in git)

| Path | Contents |
| --- | --- |
| `disney_the_lion_king_game-2018-Aug-28-0439.rar` | as received: GOG installer `setup_the_lion_king_2.0.0.3.exe` (Inno Setup, unpacked with innoextract 1.9, never run) |
| `scratch/gog_extract/app/` | the GOG installer unpacked by `tools/build.py` |

## The GOG release

English only; `Manual.pdf` (a scan of the manual, not copied). GOG ran the DOS game in DOSBox 0.74
(`dosbox_lionking.conf`: svga_s3, 16 MB, `cycles=fixed 15000`, `sbtype=sb1` 220/7/1, joystick `2axis` with
`timed=false`; `dosbox_lionking_settings.conf` runs `INSTALL.EXE`).

Game files: `LIONKING.EXE` (DOS), `LIONKING.EPF` (3 MB, every level, sprite, sound and music file in one "EPFS"
archive, the format of The Jungle Book, also by East Point Software), `LIONKING.CFG` (sound setup), `INSTALL.EXE`
(sound setup, 16-bit). The game writes no files (no saves, no settings).

## LIONKING.EXE

- 673469 bytes, MD5 `b200b36332f8836f6fa57c3d390dec5b`. Watcom C/C++32, LE executable bound to DOS/4GW. Object 2
  (data) = file offset − 84C14h. Picture: VGA mode 13h, 320x200 in 256 colours. Sound: Otto Chrons' DSMI (MCP/AMP):
  the music is modules (`*.AMF` in the EPF), the effects digital samples; drivers for Sound Blaster / Pro / 16,
  Pro Audio Spectrum, Windows Sound System, Gravis Ultrasound. No FM.
- Start: a text screen "Disney's The Lion King / Press ENTER to continue" with an input field: the manual-based copy
  protection (two numbers, column 36 and 43 of the second line, fall outside the 320-pixel screen; up to 12 typed
  letters are compared with 5 words of a 62-byte record at file 874B2h, 3 tries, then "Incorrect password"). GOG
  blanked the words, so Enter alone passes. Then Disney/Virgin and East Point logos (`CREDITS.MAP`), the title and
  its menu (start, options), and the attract demo if nothing is pressed.
- Menus: arrows move, the roar key (Ctrl) chooses and changes a value. Options: difficulty (easy,
  normal, difficult), music yes/no, sound effects yes/no, redefine keys, exit. Esc on the title quits to DOS
  ("Thank you for playing The Lion King." on the DOS screen, which DOSBox closes at once); Esc in a level goes back to
  the title.
- Timing: the game logic follows the timer (the attract demo takes 24-25 s at `cycles=max` and at 15000), but the
  title screen counts loops before it starts the demo: at `max` the menu stays about 1 s, at 30000 about 11 s (about
  66 frames a second in the demo, `max` 69, 15000 36). Default: 30000.
- Keyboard: own handler, PC scan codes. Default keys at file offset 8771Eh: `48 50 4B 4D 39 38 1D 2A` = up, down,
  left, right, jump (Space), slash (Alt), roar (Ctrl), maul (left Shift), the order of Options > Redefine Keys. P
  pauses ("PAWS"). Redefined keys are not saved. Key names for that screen: 4 letters per scan code from 8781Dh
  (none for P: it cannot be chosen). The launcher writes the 8 bytes from `[controls]`.
- Joystick: the game reads port 201h (`mov dx,201h`, three places around file offset 4E1ADh).

## LIONKING.CFG (written by INSTALL.EXE; LionKing.exe writes it from lionking.ini)

Text, CRLF: `SOUND <card>` (SB, PRO, PRO+, PRO16 = Pro Audio Spectrum, Pro Audio Spectrum +, Pro Audio Spectrum 16,
WSS, ULTRA, or NONE), blank line, `MUSIC 1`, `EFFECTS 1`, blank line, one line per card with port, IRQ and DMA
(`SB 220 7 1`, ...). Music and effects are switched in the game's Options.

## The port

- DOSBox Staging 0.83.1 x64, portable (`dosbox-staging.conf` next to `dosbox.exe`; nothing in
  `%LOCALAPPDATA%\DOSBox`). Base settings `src/dosbox-staging.conf`: svga_s3, 16 MB, EMS/XMS/UMB,
  `cpu_cycles = 30000`, sb16 220/7/1/5, no MIDI, no mouse (`mouse_capture = nomouse`), joystick auto with
  `timed = off`, screenshots in `..\screenshots`. Autoexec mounts `..\lionking` as C: and runs `LIONKING.EXE`.
- `LionKing.exe` (launcher, `launcher/launcher.c`): asks the language (window, `[game] language`,
  `[launcher] ask`, `--lang`, `--ask`), copies `lang\<code>\LIONKING.EXE` and `LIONKING.EPF` into `lionking\` when
  they differ (ignoring the key table), writes `lionking\LIONKING.CFG`, the key table in `lionking\LIONKING.EXE`
  (only when it changes) and `dosbox\lionking-run.conf` (fullscreen, shader, aspect, cycles, sbtype), then starts
  `dosbox.exe` without a console. `--log <file>` keeps DOSBox's log; other arguments go to DOSBox.
- Code: Ghidra has no LE loader and there is no Windows build of this game; `tools/le.py` reads the LE objects and
  fixups, and the code was read with Capstone (data references found through the fixups).

## Italian translation

`tools/build.py` writes `lang/en` (GOG's files) and `lang/it` (`italian.translate_exe`, `italian.translate_epf`).
Nothing in the code changes: only texts and pictures.

- **Texts in LIONKING.EXE.** A text record: u32 address of the buffer it is drawn from (a fixup), u16 number of
  lines, then the lines, each ended by 0 (an empty line is a lone 0); the routine at code 2F25h turns it into a list of
  glyphs (6 bytes each, after a 14-byte header). The menu font `F8X8_S.MCH` (65 glyphs, 8x8): glyph = character −
  20h, lowercase drawn as capitals, `{|}~` and 7Fh reach glyphs 59-63 (dashes); the letters fill all 8 rows, so there
  is no room for accents: they are apostrophes. Records: start screen 8739Dh (15 lines; the password field and the
  two numbers are fixups into its second line, so the lines keep their length), title menu 87D2Ch, "cheat enabled"
  87D41h, redefine keys 8774Ah (title and 8 labels of 21 letters; the key name is written over the last 4 of each,
  through pointers at 8772Ah), copyright 879B1h (unchanged). Options and their values (87A49h-87AC0h, then the
  value buffers): rewritten as one block; the pointers to the records and the buffer address at their start are
  fixups, moved by `le.py` (`retarget`, `move_source`). Labels sit at x 80, values at x 192.
- **Words drawn as sprites.** One italic font, each set in its own row of 16 palette colours with the same index
  inside the row: `LEVELS.MCH` (14 level titles, 204x46) and `CONFUSE.MCH` ("ROAR AT MONKEYS" hint, "PAWS") in row 8,
  `CONTINUE.MCH` ("CONTINUE? YES NO") and `COLLECT.MCH` ("BUGS COLLECTED") in row 1, `COMPLETE.MCH` ("LEVEL
  COMPLETE") in row 0, `GAMEOVER.MCH` (kept). `italian_gfx.py` cuts every letter of the English sprites out as one
  connected shape (8 neighbours) with its height against the line, and sets the new words with the median gap (up to
  2 pixels less when a line is too long). F is built from an E and the foot of a P; the grave accent of SÌ is drawn.
  Sprites are drawn from their top left corner (the pause at a fixed x 106, y 80), so a wider sprite would not stay
  centred: the hint gets three lines in 106x46 instead of two in 106x38.
- **End credits, `PEOPLE_S.MAP`.** One screen of 40x373 cells scrolled up; tiles 1-32 white `&',-./A-Z` (names),
  33-62 yellow (roles and companies: `&-./()`, A-I, K-Y), 63-65 the line under a company. Roles are rewritten and
  centred; the yellow X and & (not used in Italian) become a Z and an apostrophe, recoloured from the white ones
  (0/1/2 → 16/17/18). "THE END" → "FINE". `CREDITS.MAP` (logo screens) is kept.
- Changed EPF files are stored uncompressed.

## Testing notes

- `tools/run_test.ps1` runs DOSBox in a window shown without activation (`SDL_WINDOW_NO_ACTIVATION_WHEN_SHOWN=1`) and
  posts WM_KEYDOWN/WM_KEYUP with scan codes to it; it starts off-screen. Ctrl+F5 / Ctrl+F6 / Ctrl+F7 (posted) save
  screenshots, WAV and video in `screenshots\`. The Ctrl of those keys also reaches the game: start a video before the
  title menu appears, or it starts the game.
- Timeline at 30000 cycles: Enter at 7 s passes the start screen, the title menu appears at about 20-21 s, the roar
  key (`hold Ctrl 250`) at 21.5 s starts a game (Timon's loading screen, then the level title at about 27 s).
- Italian checked in game: start screen, title menu, options and all values, redefine keys with key names, level 1
  title, pause. Checked as pictures only: the other level titles, continue, level complete, bugs collected, the hint,
  the credits.
- Checked: intro, menu, options, redefine keys, play (run, jump, roar), pause, Esc to the title and out of the game,
  sound (recording), launcher settings.

## Open points

- A real gamepad and the full-screen picture need a check by eye.
- The hint "ROAR AT MONKEYS" was not seen in the game: its taller Italian sprite is drawn from the same top left
  corner, 8 rows lower at the bottom.
