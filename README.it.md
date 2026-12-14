# Disney's The Lion King Revived

*[Read in English](README.md)*

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/xsauroxplayer)

![La versione italiana: le opzioni e il titolo di un livello](docs/screenshot-it.png)

**Disney's The Lion King** (Il Re Leone, Virgin Interactive, 1994), il platform di Westwood Studios nella versione
DOS di East Point Software, pronto da giocare su Windows 10 e 11, in inglese o in italiano. È un gioco DOS a 32 bit
(DOS/4GW): gira in un DOSBox Staging portatile incluso, configurato per lui e avviato da un piccolo launcher.

## Giocare

1. Scarica `DisneysLionKing-Revived.zip` dalla pagina [Releases](../../releases) ed estrailo.
2. Avvia `LionKing\LionKing.exe` e scegli la lingua (English o Italiano; spunta "Non chiedere più" per non ricevere
   la domanda le volte successive).
3. Il gioco parte con una schermata di testo ("PREMI INVIO PER CONTINUARE"): premi Invio. Nel menu del titolo scegli
   con le frecce e con il tasto del ruggito (Ctrl).

Non serve installare nulla. Il gioco va a schermo intero alla risoluzione del monitor, con le proporzioni 4:3
originali e i pixel nitidi, alla sua velocità originale. Non scrive nulla fuori dalla cartella del gioco e nulla nel
registro.

Tasti del gioco (si cambiano in `lionking.ini`): frecce per correre, guardare in alto e abbassarsi, Spazio salto,
Ctrl ruggito (sceglie anche nei menu), Alt zampata e Shift presa (Simba adulto), P pausa, Esc torna alla schermata del
titolo (dal titolo, Esc esce dal gioco). Un gamepad funziona come joystick.

Tasti di DOSBox: Alt+Invio passa da finestra a schermo intero, Ctrl+F5 salva uno screenshot in `screenshots\`,
Ctrl+F9 esce.

## Cosa sistema

- **Avvio da una cartella.** Il DOSBox 0.74 di GOG è sostituito da DOSBox Staging, portatile (il suo
  `dosbox-staging.conf` sta accanto a `dosbox.exe`); il launcher lo avvia senza finestra di console.
- **Immagine.** Schermo intero alla risoluzione del monitor, 4:3, ingrandimento nitido dell'immagine 320x200 (oppure
  uno shader CRT).
- **Audio.** Sound Blaster 16: musica digitale (moduli) ed effetti, configurati senza il vecchio programma di setup.
- **Velocità.** Una velocità fissa della CPU emulata che lascia il menu del titolo sullo schermo quanto sui PC
  dell'epoca (alla massima velocità la demo parte dopo un secondo); il gioco mantiene comunque la sua velocità.
- **Traduzione italiana.** Tutti i testi: schermata iniziale, menu, opzioni, configurazione dei tasti (anche i nomi
  dei tasti), e le scritte disegnate: i 14 titoli dei livelli, la pausa, la domanda per continuare, "livello
  superato", il conteggio del bonus, un suggerimento e i ruoli nei titoli di coda. Le nuove scritte sono fatte con le
  lettere del gioco (una F, una Z gialla e un apostrofo giallo sono ricavati dalle altre); il piccolo font dei menu non
  ha spazio sopra le lettere, quindi lì l'accento è un apostrofo, come nei giochi italiani dell'epoca ("DIFFICOLTA'").
- **Comandi.** I tasti si impostano in un solo file ini (il gioco dimentica i tasti ridefiniti quando esci). Il
  joystick è letto in un modo che non dipende dalla velocità della CPU emulata.

## Impostazioni

`lionking.ini`, accanto a `LionKing.exe`:

| Sezione | Chiave | Valori (il primo è quello predefinito) | Effetto |
| --- | --- | --- | --- |
| `[display]` | `fullscreen` | `on`, `off` | schermo intero o finestra |
| `[display]` | `shader` | `sharp`, `crt`, `smooth`, qualsiasi shader di DOSBox Staging | ingrandimento: pixel nitidi, monitor CRT, bilineare |
| `[display]` | `aspect` | `on`, `off` | 4:3 come i monitor originali, oppure pixel quadrati |
| `[sound]` | `sound` | `on`, `off` | Sound Blaster 16, oppure nessuna scheda audio |
| `[controls]` | `up`, `down`, `left`, `right`, `jump`, `slash`, `roar`, `maul` | `up`, `down`, `left`, `right`, `space`, `alt`, `ctrl`, `shift`; anche lettere, cifre, `enter`, `tab`... | tasti del gioco |
| `[game]` | `language` | `auto`, `en`, `it` | lingua dei testi (`auto`: italiano su un Windows italiano); la salva la finestra della lingua |
| `[game]` | `cycles` | `30000`, un numero, `max` | velocità della CPU emulata (il gioco mantiene la sua velocità; cambia quanto aspetta il menu del titolo) |
| `[launcher]` | `ask` | `1`, `0` | chiede la lingua a ogni avvio |

`LionKing.exe [--lang en|it] [--ask] [--log <file>] [opzioni di DOSBox...]`: `--lang` salta la finestra della
lingua, `--ask` la mostra anche con `ask = 0`, `--log` salva il log di DOSBox, gli altri argomenti vanno a DOSBox (per
esempio `--set fullscreen=off`).

## Compilare

Servono Python 3, 7-Zip, Visual Studio 2022 con C++ e l'installer GOG `setup_the_lion_king_*.exe` (o il `.rar` che lo
contiene) nella cartella del progetto o in `gog\`. L'installer viene estratto con innoextract, mai eseguito. Il gioco
non è in questo repository.

```
powershell -ExecutionPolicy Bypass -File tools/make_dist.ps1 [-Installer percorso\setup_the_lion_king_2.0.0.3.exe]
```

Esegue `tools\get_deps.py` (scarica DOSBox Staging 0.83.1 e innoextract 1.9 in `deps\`, controllati con SHA-256),
`tools\build.py` (la cartella del gioco: file del gioco, i set inglese e italiano in `lang\`, DOSBox, impostazioni) e
`build.bat` (il launcher), poi scrive `dist\LionKing\` e `dist\DisneysLionKing-Revived.zip`.

| Percorso | Contenuto |
| --- | --- |
| `launcher\` | `LionKing.exe` (C): finestra della lingua, impostazioni da `lionking.ini`, poi DOSBox |
| `src\` | `dosbox-staging.conf` (impostazioni di base di DOSBox), `lionking.ini` (impostazioni predefinite) |
| `tools\` | `build.py`, `make_dist.ps1`, `get_deps.py`, `run_test.ps1` (test automatici), `ghidra\ExportDecomp.java`; la traduzione: `italian.py` (testi in `LIONKING.EXE`), `italian_gfx.py` (scritte disegnate, titoli di coda), con `le.py`, `epf.py`, `mch.py`, `mapimg.py` per i formati dei file |
| `NOTES.md` | come funzionano il gioco, i suoi file e le correzioni (in inglese) |

## Test

`tools\run_test.ps1` avvia il gioco in una finestra fuori dallo schermo che non prende mai il focus, le invia tasti
ai secondi indicati, salva screenshot e poi la chiude. Non tocca la tastiera e il mouse veri, quindi può girare mentre
usi il PC:

```
powershell -File tools/run_test.ps1 -Launcher -Lang it -Seconds 40 -Shots "30 35" -Actions "7:key Enter;21.5:hold Ctrl 250;30:hold Right 2000"
```

`-Set "impostazione=valore;..."` passa impostazioni a DOSBox, `-Command "INSTALL"` esegue un altro programma DOS
(più comandi separati da `;`), `key ctrl+F6` registra l'audio e `key ctrl+F7` un video in `screenshots\`, `-Lang it`
sceglie la lingua del launcher (senza, il launcher può fermarsi alla finestra della lingua).

## Licenza

Il codice di questo repository è sotto [licenza MIT](LICENSE). Disney's The Lion King e i suoi dati appartengono ai
rispettivi titolari dei diritti. DOSBox Staging (GPL-2.0-or-later) e innoextract hanno le loro licenze.

## Supporto

Questo progetto è gratuito. Se ti è utile, puoi [offrirmi un caffè su Ko-fi](https://ko-fi.com/xsauroxplayer).
