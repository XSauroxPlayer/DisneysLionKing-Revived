"""Builds the portable Disney's The Lion King folder.

    python tools/build.py [--out game] [--installer setup_the_lion_king_*.exe | the .rar that holds it]

The GOG installer (Inno Setup) is unpacked with innoextract, never run; a .rar holding it is opened with 7-Zip.
Without --installer the project folder and gog/ are searched. DOSBox Staging and innoextract come from deps/
(tools/get_deps.py downloads them; build.py runs it when needed).

Layout of the result:
    LionKing.exe           launcher (built by build.bat, copied if present)
    lionking.ini           settings read by the launcher
    README-Revived.txt
    dosbox/                DOSBox Staging, portable (dosbox-staging.conf next to dosbox.exe)
    lionking/              drive C: LIONKING.EXE (DOS/4GW), LIONKING.EPF (all the data), LIONKING.CFG, INSTALL.EXE
    lang/en, lang/it       LIONKING.EXE and LIONKING.EPF in each language (English original, Italian translation by
                           tools/italian.py); LionKing.exe copies one set into lionking/
    screenshots/           DOSBox screenshots and recordings (created by DOSBox)

Nothing is installed and nothing is written outside the output folder.
"""
import argparse
import glob
import hashlib
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import get_deps  # noqa: E402
import italian  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH = os.path.join(ROOT, "scratch")
DEPS = get_deps.DEPS
INNOEXTRACT = os.path.join(DEPS, "innoextract", "innoextract.exe")
DOSBOX = os.path.join(DEPS, f"dosbox-staging-{get_deps.DOSBOX_VERSION}")
SEVEN_ZIP = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "7-Zip", "7z.exe")

# The DOS game, as GOG ships it (MD5 checked: the launcher patches the key table at a fixed offset of LIONKING.EXE).
# INSTALL.EXE is the original sound setup; LionKing.exe writes LIONKING.CFG itself, but it still works.
# Not copied: Manual.pdf (GOG's scan of the manual), GOG's DOSBox 0.74 and its settings, the GOG Galaxy files.
GAME_FILES = {
    "LIONKING.EXE": "b200b36332f8836f6fa57c3d390dec5b",
    "LIONKING.EPF": "9d4ea3f431d3efa0288f38fec09f37bf",
    "LIONKING.CFG": None,
    "INSTALL.EXE": None,
}


def md5(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def find_installer():
    for pattern in ("setup_the_lion_king_*.exe", "gog/setup_the_lion_king_*.exe",
                    "*lion_king*.rar", "gog/*lion_king*.rar"):
        found = sorted(glob.glob(os.path.join(ROOT, pattern)))
        if found:
            return found[0]
    sys.exit("GOG installer not found: pass --installer setup_the_lion_king_*.exe (or the .rar holding it)")


def extract_installer(installer):
    """Unpacks the GOG installer's app\\ folder into scratch/gog_extract (once)."""
    dest = os.path.join(SCRATCH, "gog_extract")
    app = os.path.join(dest, "app")
    if all(os.path.exists(os.path.join(app, n)) for n in GAME_FILES):
        return app
    if installer.lower().endswith(".rar"):
        if not os.path.exists(SEVEN_ZIP):
            sys.exit(f"7-Zip not found: {SEVEN_ZIP}")
        rar_out = os.path.join(SCRATCH, "gog_installer")
        subprocess.run([SEVEN_ZIP, "e", "-y", f"-o{rar_out}", installer, "setup_the_lion_king_*.exe"],
                       check=True, stdout=subprocess.DEVNULL)
        found = glob.glob(os.path.join(rar_out, "setup_the_lion_king_*.exe"))
        if not found:
            sys.exit(f"{installer}: no setup_the_lion_king_*.exe inside")
        installer = found[0]
    subprocess.run([INNOEXTRACT, "-s", "-d", dest, "-I", "app", installer], check=True)
    return app


def copy_tree(src, dst, skip=()):
    for dirpath, _, files in os.walk(src):
        rel = os.path.relpath(dirpath, src)
        for name in files:
            if name in skip:
                continue
            os.makedirs(os.path.join(dst, rel), exist_ok=True)
            shutil.copy2(os.path.join(dirpath, name), os.path.join(dst, rel, name))


def write_languages(app, lang):
    """lang/en and lang/it: LIONKING.EXE (texts) and LIONKING.EPF (fonts, pictures with words, credits)."""
    english = {}
    for name in ("LIONKING.EXE", "LIONKING.EPF"):
        with open(os.path.join(app, name), "rb") as f:
            english[name] = f.read()
    exe, _ = italian.translate_exe(english["LIONKING.EXE"])
    italian_files = {"LIONKING.EXE": exe, "LIONKING.EPF": italian.translate_epf(english["LIONKING.EPF"])}
    for code, files in (("en", english), ("it", italian_files)):
        os.makedirs(os.path.join(lang, code), exist_ok=True)
        for name, data in files.items():
            with open(os.path.join(lang, code, name), "wb") as f:
                f.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "game"))
    ap.add_argument("--installer", default=None)
    args = ap.parse_args()

    if not all(os.path.exists(p) for p in (INNOEXTRACT, os.path.join(DOSBOX, "dosbox.exe"))):
        get_deps.main()
    app = extract_installer(os.path.abspath(args.installer) if args.installer else find_installer())
    out = os.path.abspath(args.out)

    # lionking/ (C:): the DOS game.
    game = os.path.join(out, "lionking")
    os.makedirs(game, exist_ok=True)
    for name, digest in GAME_FILES.items():
        src = os.path.join(app, name)
        if not os.path.exists(src):
            sys.exit(f"{app}: {name} missing")
        if digest and md5(src) != digest:
            sys.exit(f"{src}: not the GOG version (MD5 {md5(src)})")
        shutil.copy2(src, os.path.join(game, name))
    write_languages(app, os.path.join(out, "lang"))

    # dosbox/ (portable: the primary config sits next to dosbox.exe).
    dosbox_out = os.path.join(out, "dosbox")
    copy_tree(DOSBOX, dosbox_out, skip=("dosbox_with_debugger.exe",))
    shutil.copy2(os.path.join(ROOT, "src", "dosbox-staging.conf"), os.path.join(dosbox_out, "dosbox-staging.conf"))

    # Top level.
    ini = os.path.join(out, "lionking.ini")
    if not os.path.exists(ini):
        shutil.copy2(os.path.join(ROOT, "src", "lionking.ini"), ini)
    for src, name in ((os.path.join(ROOT, "docs", "README-Revived.txt"), "README-Revived.txt"),
                      (os.path.join(ROOT, "launcher", "build", "Release", "LionKing.exe"), "LionKing.exe")):
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(out, name))
    print(out)


if __name__ == "__main__":
    main()
