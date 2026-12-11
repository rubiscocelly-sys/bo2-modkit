# -*- coding: utf-8 -*-
"""Export this Plutonium r4047 setup to a folder laid out for T6Requiem (Android).

T6Requiem reads everything relative to the game folder picked in its launcher
(no storage\\t6\\):
    scripts\\mp\\*.gsc, scripts\\zm\\*.gsc   autoexec scripts, COMPILED (gsc-tool -s pc)
    mods\\<name>\\mod.ff, mod.iwd, mod.json   loadmod <name>
    raw\\ui_mp\\...lua                        Lua overrides (checked before the zones)
See CLAUDE.md section 6d (static analysis of T6Requiem v2.3.0-beta, not tested in game).

usage:
    python -I requiem_export.py --list
    python -I requiem_export.py [--out DIR] [--mods mp_a mp_b | --all-mods]
                                [--skip-scripts a.gsc ...] [--no-scripts]
                                [--lobby-lua] [--with-game] [--dry-run]

The output folder is an overlay for the game folder on the phone. --with-game also
copies zone\\all, zone\\english, sound, video (about 22 GB, incremental).
Files exported by an earlier run but not selected now are removed (only files
listed in the previous requiem_manifest.txt, nothing else is ever deleted).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
GAME = os.path.dirname(TOOLS)
STORAGE = os.path.join(GAME, "storage", "t6")
GSC_TOOL = os.path.join(TOOLS, "gsc-tool", "gsc-tool.exe")
DEFAULT_OUT = os.path.join(os.path.dirname(GAME), "T6Requiem_export")
MANIFEST = "requiem_manifest.txt"
README = "README_Requiem.txt"

MOD_FILES = ("mod.ff", "mod.iwd", "mod.json")
# Lua we wrote ourselves; the other files under storage\t6\ui* come from the
# bundle and overlap T6Requiem's own menus, so they are never exported.
LOBBY_LUA = "ui_mp/t6/menus/privategamelobby_project.lua"
GAME_DIRS = ("zone/all", "zone/english", "sound", "video")
# Root files the engine opens at startup; without localization_mp.txt the
# launcher refuses to start the engine ("engine cannot read the game folder").
GAME_ROOT_FILES = ("localization.txt", "localization_mp.txt", "localization_zm.txt")


def say(msg):
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode(sys.stdout.encoding or "ascii", "replace").decode(sys.stdout.encoding or "ascii"))


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def list_scripts():
    out = []
    for mode in ("mp", "zm"):
        d = os.path.join(STORAGE, "scripts", mode)
        if os.path.isdir(d):
            for n in sorted(os.listdir(d)):
                if n.lower().endswith(".gsc") and os.path.isfile(os.path.join(d, n)):
                    out.append((mode, n))
    return out


def list_mods():
    d = os.path.join(STORAGE, "mods")
    mods = []
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isdir(p) and os.path.isfile(os.path.join(p, "mod.ff")):
            size = sum(os.path.getsize(os.path.join(p, f)) for f in MOD_FILES if os.path.isfile(os.path.join(p, f)))
            mods.append((n, size))
    return mods


def compile_gsc(src):
    """Compile one source file with gsc-tool; returns the compiled bytes."""
    tmp = tempfile.mkdtemp(prefix="reqgsc_")
    try:
        name = os.path.basename(src)
        shutil.copy(src, os.path.join(tmp, name))
        p = subprocess.run([GSC_TOOL, "-m", "comp", "-g", "t6", "-s", "pc", name], cwd=tmp,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = p.stdout.decode("utf-8", "replace").strip()
        res = os.path.join(tmp, "compiled", "t6", name)
        if p.returncode != 0 or not os.path.isfile(res):
            raise RuntimeError("gsc-tool failed for %s:\n%s" % (src, log))
        data = open(res, "rb").read()
        if not data.startswith(b"\x80GSC"):
            raise RuntimeError("gsc-tool output for %s is not a T6 GSC object" % src)
        return data
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Plan:
    def __init__(self, out, dry):
        self.out, self.dry = out, dry
        self.files = {}      # rel path -> "sha1 size"
        self.copied = self.skipped = 0
        self.bytes = 0

    def dest(self, rel):
        return os.path.join(self.out, rel.replace("/", os.sep))

    def put_bytes(self, rel, data):
        d = self.dest(rel)
        same = os.path.isfile(d) and open(d, "rb").read() == data
        if not same and not self.dry:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            with open(d, "wb") as f:
                f.write(data)
        self.files[rel] = "%s %d" % (hashlib.sha1(data).hexdigest(), len(data))
        self._count(same, len(data))

    def put_file(self, rel, src, hash_it=True):
        d = self.dest(rel)
        st = os.stat(src)
        same = os.path.isfile(d) and os.path.getsize(d) == st.st_size and int(os.path.getmtime(d)) == int(st.st_mtime)
        if not same and not self.dry:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(src, d)
        self.files[rel] = "%s %d" % (sha1(src) if hash_it else "-", st.st_size)
        self._count(same, st.st_size)

    def _count(self, same, size):
        if same:
            self.skipped += 1
        else:
            self.copied += 1
            self.bytes += size


def read_manifest(out):
    p = os.path.join(out, MANIFEST)
    rels = []
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8"):
            line = line.rstrip("\n")
            if line and not line.startswith("#"):
                rels.append(line.split("\t")[0])
    return rels


def write_readme(out, plan, args, mods, scripts):
    lines = [
        "T6Requiem export  (generated by _modtools\\RequiemExport\\requiem_export.py)",
        "",
        "1. Copy the PC game data to the phone game folder (once):",
        "     zone\\all, zone\\english, sound, video" + ("   <- included in this export" if args.with_game else ""),
        "2. Copy EVERYTHING in this folder into the same phone game folder",
        "   (merge: scripts\\, mods\\, raw\\ go next to zone\\).",
        "3. In the T6Requiem launcher pick that folder as the game folder.",
        "4. Offline / private match only: T6Requiem disables custom scripts in matchmaking.",
        "5. Load a mod in game: console  loadmod <name>   (unloadmod to go back).",
        "",
        "Scripts (compiled with gsc-tool -m comp -g t6 -s pc):",
    ] + ["   scripts\\%s\\%s" % s for s in scripts] + [
        "",
        "Mods:",
    ] + (["   mods\\%s" % m for m in mods] or ["   (none)"]) + [
        "",
        "Lobby Lua (17-bot menu): " + ("raw\\" + LOBBY_LUA.replace("/", "\\") if args.lobby_lua else "not exported"),
        "",
        "NOT TESTED ON T6REQUIEM YET. If the game crashes or menus break, remove raw\\ first,",
        "then mods\\, then scripts\\ to find the cause. Send back the log the launcher shows",
        "(lines starting with [scripts] / [mods]).",
    ]
    if not args.dry_run:
        with open(os.path.join(out, README), "w", encoding="utf-8") as f:
            f.write("\r\n".join(lines) + "\r\n")


def main():
    ap = argparse.ArgumentParser(description="Export scripts/mods to a T6Requiem game folder overlay")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output folder (default: %(default)s)")
    ap.add_argument("--list", action="store_true", help="list scripts and mods, export nothing")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--mods", nargs="*", default=[], help="mod folder names to export")
    g.add_argument("--all-mods", action="store_true", help="export every mod that has a mod.ff")
    ap.add_argument("--skip-scripts", nargs="*", default=[], help="script file names to leave out")
    ap.add_argument("--no-scripts", action="store_true", help="export no scripts")
    ap.add_argument("--lobby-lua", action="store_true", help="also export our 17-bot lobby Lua (may clash with T6Requiem menus)")
    ap.add_argument("--with-game", action="store_true", help="also copy zone\\all, zone\\english, sound, video (~22 GB)")
    ap.add_argument("--dry-run", action="store_true", help="show what would be written")
    args = ap.parse_args()

    scripts = list_scripts()
    mods = list_mods()
    if args.list:
        say("scripts (storage\\t6\\scripts):")
        for m, n in scripts:
            say("   %s\\%s" % (m, n))
        say("mods (storage\\t6\\mods, with mod.ff):")
        for n, s in mods:
            say("   %-20s %7.1f MB" % (n, s / 1048576.0))
        return 0

    out = os.path.abspath(args.out)
    if os.path.normcase(out).startswith(os.path.normcase(GAME + os.sep)) or os.path.normcase(out) == os.path.normcase(GAME):
        say("ERROR: --out must not be inside the game folder (%s)" % GAME)
        return 2
    if not os.path.isfile(GSC_TOOL) and not args.no_scripts:
        say("ERROR: gsc-tool not found: %s" % GSC_TOOL)
        return 2

    known = {n for n, _ in mods}
    sel_mods = [n for n, _ in mods] if args.all_mods else list(dict.fromkeys(args.mods))
    bad = [m for m in sel_mods if m not in known]
    if bad:
        say("ERROR: unknown mod(s): %s  (use --list)" % ", ".join(bad))
        return 2
    skip = {s.lower() for s in args.skip_scripts}
    sel_scripts = [] if args.no_scripts else [(m, n) for m, n in scripts if n.lower() not in skip]

    plan = Plan(out, args.dry_run)
    if not args.dry_run:
        os.makedirs(out, exist_ok=True)

    # 1. scripts (compile all first so a failure writes nothing)
    compiled = []
    for mode, name in sel_scripts:
        data = compile_gsc(os.path.join(STORAGE, "scripts", mode, name))
        compiled.append(("scripts/%s/%s" % (mode, name), data))
        say("  compiled  scripts\\%s\\%-26s %6d bytes" % (mode, name, len(data)))
    for rel, data in compiled:
        plan.put_bytes(rel, data)

    # 2. mods (only the mod files, never the player data the game writes there)
    for m in sel_mods:
        for f in MOD_FILES:
            src = os.path.join(STORAGE, "mods", m, f)
            if os.path.isfile(src):
                plan.put_file("mods/%s/%s" % (m, f), src)
        say("  mod       mods\\%s" % m)

    # 3. lobby Lua
    if args.lobby_lua:
        src = os.path.join(STORAGE, LOBBY_LUA.replace("/", os.sep))
        plan.put_file("raw/" + LOBBY_LUA, src)
        say("  lua       raw\\%s" % LOBBY_LUA.replace("/", "\\"))

    # 4. game data
    if args.with_game:
        for d in GAME_DIRS:
            base = os.path.join(GAME, d.replace("/", os.sep))
            for root, _, names in os.walk(base):
                for n in names:
                    src = os.path.join(root, n)
                    rel = os.path.relpath(src, GAME).replace(os.sep, "/")
                    plan.put_file(rel, src, hash_it=False)
        for n in GAME_ROOT_FILES:
            plan.put_file(n, os.path.join(GAME, n))
        say("  game data %s, %s" % (", ".join(GAME_DIRS), ", ".join(GAME_ROOT_FILES)))

    # 5. remove files from the previous export that are no longer selected
    removed = 0
    for rel in read_manifest(out):
        if rel not in plan.files:
            p = plan.dest(rel)
            if os.path.isfile(p):
                removed += 1
                say("  remove    %s" % rel)
                if not args.dry_run:
                    os.remove(p)
                    d = os.path.dirname(p)
                    while d != out and os.path.isdir(d) and not os.listdir(d):
                        os.rmdir(d)
                        d = os.path.dirname(d)

    if not args.dry_run:
        with open(os.path.join(out, MANIFEST), "w", encoding="utf-8") as f:
            f.write("# path\tsha1 size   (written by requiem_export.py; used to clean up the next export)\n")
            for rel in sorted(plan.files):
                f.write("%s\t%s\n" % (rel, plan.files[rel]))
        write_readme(out, plan, args, sel_mods, [(m, n) for m, n in sel_scripts])

    say("%s%s: %d written (%.1f MB), %d unchanged, %d removed" % (
        "[dry run] " if args.dry_run else "", out, plan.copied, plan.bytes / 1048576.0, plan.skipped, removed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
