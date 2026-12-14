# Disney's The Lion King Revived

*[Leggi in italiano](README.it.md)*

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/xsauroxplayer)

![The Pridelands, sharp scaling](docs/screenshot.png)

![The Italian version: options and a level title](docs/screenshot-it.png)

**Disney's The Lion King** (Virgin Interactive, 1994), the platformer by Westwood Studios in its DOS version by
East Point Software, ready to play on Windows 10 and 11, in English or in Italian. It is a 32-bit DOS game (DOS/4GW): it runs in a bundled, portable
DOSBox Staging, set up for it and started by a small launcher.

## Play

1. Download `DisneysLionKing-Revived.zip` from the [Releases](../../releases) page and unzip it.
2. Run `LionKing\LionKing.exe` and choose the language (English or Italiano; tick "Don't ask again" to skip the
   question next time).
3. The game starts with a text screen ("Press ENTER to continue"): press Enter. On the title menu, choose with the
   arrows and the roar key (Ctrl).

You don't need to install anything. The game runs in full screen at the size of your monitor, with its original 4:3
shape and sharp pixels, at its original speed. Nothing is written outside the game folder and nothing goes to the
registry.

Game keys (change them in `lionking.ini`): arrows to run, look up and crouch, Space jump, Ctrl roar (it also
chooses in the menus), Alt slash and Shift maul (grown-up Simba), P pause, Esc back to the title screen (on the title
screen, Esc quits). A gamepad works as a joystick.

DOSBox keys: Alt+Enter switches between window and full screen, Ctrl+F5 saves a screenshot in `screenshots\`,
Ctrl+F9 quits.

## What it fixes

- **Running from a folder.** GOG's DOSBox 0.74 is replaced by DOSBox Staging, portable (its `dosbox-staging.conf`
  sits next to `dosbox.exe`); the launcher starts it without a console window.
- **Display.** Full screen at the monitor's resolution, 4:3, sharp scaling of the 320x200 picture (or a CRT shader).
- **Sound.** Sound Blaster 16: digital music (modules) and effects, set up without the old DOS setup program.
- **Speed.** A fixed emulated CPU speed that keeps the title menu on screen as long as on the PCs of the time (at
  full speed the attract demo starts after one second); the game itself keeps its own speed either way.
- **Italian translation.** All the texts: start screen, menus, options, redefine keys (key names too), and the words
  drawn as pictures: the 14 level titles, pause, the continue question, "level complete", the bonus count, a hint,
  and the roles in the end credits. The new words are made of the game's own letters (an F, a yellow Z and a yellow
  apostrophe are built from the others); the small menu font has no room above its letters, so there an accent is an
  apostrophe, as Italian games of the time did ("DIFFICOLTA'").
- **Controls.** The keys are set in one ini file (the game forgets redefined keys when you quit). The joystick is
  read in a way that does not depend on the emulated CPU speed.

## Settings

`lionking.ini`, next to `LionKing.exe`:

| Section | Key | Values (default first) | Effect |
| --- | --- | --- | --- |
| `[display]` | `fullscreen` | `on`, `off` | full screen or a window |
| `[display]` | `shader` | `sharp`, `crt`, `smooth`, any DOSBox Staging shader | scaling: crisp pixels, CRT monitor emulation, bilinear |
| `[display]` | `aspect` | `on`, `off` | 4:3 like the original monitors, or square pixels |
| `[sound]` | `sound` | `on`, `off` | Sound Blaster 16, or no sound card |
| `[controls]` | `up`, `down`, `left`, `right`, `jump`, `slash`, `roar`, `maul` | `up`, `down`, `left`, `right`, `space`, `alt`, `ctrl`, `shift`; also letters, digits, `enter`, `tab`... | game keys |
| `[game]` | `language` | `auto`, `en`, `it` | language of the texts (`auto`: Italian on an Italian Windows); saved by the language window |
| `[game]` | `cycles` | `30000`, a number, `max` | emulated CPU speed (the game keeps its own speed; it changes how long the title menu waits) |
| `[launcher]` | `ask` | `1`, `0` | ask the language at every start |

`LionKing.exe [--lang en|it] [--ask] [--log <file>] [DOSBox options...]`: `--lang` skips the language window,
`--ask` shows it even with `ask = 0`, `--log` saves DOSBox's log, other arguments go to DOSBox (for example
`--set fullscreen=off`).

## Building

Needs Python 3, 7-Zip, Visual Studio 2022 with C++ and the GOG installer `setup_the_lion_king_*.exe` (or the `.rar`
that holds it) in the project folder or in `gog\`. The installer is unpacked with innoextract, never run. The game is
not in this repository.

```
powershell -ExecutionPolicy Bypass -File tools/make_dist.ps1 [-Installer path\to\setup_the_lion_king_2.0.0.3.exe]
```

It runs `tools\get_deps.py` (downloads DOSBox Staging 0.83.1 and innoextract 1.9 into `deps\`, checked by SHA-256),
`tools\build.py` (the game folder: game files, the English and Italian sets in `lang\`, DOSBox, settings) and
`build.bat` (the launcher), then writes `dist\LionKing\` and `dist\DisneysLionKing-Revived.zip`.

| Path | Contents |
| --- | --- |
| `launcher\` | `LionKing.exe` (C): language window, settings from `lionking.ini`, then DOSBox |
| `src\` | `dosbox-staging.conf` (base DOSBox settings), `lionking.ini` (default settings) |
| `tools\` | `build.py`, `make_dist.ps1`, `get_deps.py`, `run_test.ps1` (automated test runs), `ghidra\ExportDecomp.java`; the translation: `italian.py` (texts in `LIONKING.EXE`), `italian_gfx.py` (words drawn as sprites, credits), with `le.py`, `epf.py`, `mch.py`, `mapimg.py` for the file formats |
| `NOTES.md` | how the game, its files and the fixes work |

## Testing

`tools\run_test.ps1` starts the game in a window placed off-screen that never takes the focus, posts keys to it at
given seconds, takes screenshots, then closes it. It does not touch the real keyboard and mouse, so it can run while
you use the PC:

```
powershell -File tools/run_test.ps1 -Launcher -Lang en -Seconds 40 -Shots "30 35" -Actions "7:key Enter;21.5:hold Ctrl 250;30:hold Right 2000"
```

`-Set "setting=value;..."` passes DOSBox settings, `-Command "INSTALL"` runs another DOS program (several separated
by `;`), `key ctrl+F6` records the sound and `key ctrl+F7` a video to `screenshots\`, `-Lang it` picks the launcher's
language (without it the launcher may stop at its language window).

## License

The code in this repository is under the [MIT License](LICENSE). Disney's The Lion King and its data belong to their
rights holders. DOSBox Staging (GPL-2.0-or-later) and innoextract keep their own licenses.

## Support

This project is free. If it is useful to you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/xsauroxplayer).
