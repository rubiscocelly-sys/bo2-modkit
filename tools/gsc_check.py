# -*- coding: utf-8 -*-
"""Static check for hand-written T6 GSC scripts.

gsc-tool only checks syntax; it does NOT report calls to functions that do not
exist ("Unresolved external" only shows up when the game links the script).
This tool runs gsc-tool and additionally flags local function references that
are not defined in the same file:
  - ::name                       (function pointers, replacefunc targets)
  - thread name( / name(         when name starts with one of the file's own
                                 prefixes (derived from functions it defines)
Qualified calls (path\\file::name) and engine builtins are not checked.

usage: python gsc_check.py [file.gsc ...]   (default: storage/t6/scripts/mp/*.gsc
                                             except third-party bots*.gsc / ranked.gsc)
"""
import glob
import os
import re
import subprocess
import sys
import tempfile
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import paths

GAME = paths.GAME
GSC_TOOL = paths.GSC_TOOL
THIRD_PARTY = {"bots.gsc", "bots_adapter_pt6.gsc", "ranked.gsc"}

DEF_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*$", re.M)
PTR_RE = re.compile(r"(?<![\w\\])::([A-Za-z_][A-Za-z0-9_]*)")
CALL_RE = re.compile(r"(?<![\w\\:.])([A-Za-z_][A-Za-z0-9_]*)\s*\(")
KEYWORDS = {"if", "while", "for", "foreach", "switch", "return", "wait", "thread",
            "isdefined", "notify", "endon", "waittill"}


def strip_comments(src):
    src = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    src = re.sub(r"//[^\n]*", "", src)
    src = re.sub(r'"(?:\\.|[^"\\])*"', '""', src)
    return src


def check_unresolved(path):
    with open(path, "r", encoding="latin-1") as f:
        src = strip_comments(f.read())
    defined = set(DEF_RE.findall(src) and [m[0] for m in DEF_RE.findall(src)])
    prefixes = {name.split("_")[0] + "_" for name in defined if "_" in name}
    prefixes |= {"_".join(name.split("_")[:2]) + "_" for name in defined if name.count("_") >= 2}
    problems = []
    for m in PTR_RE.finditer(src):
        if m.group(1) not in defined:
            problems.append("::%s" % m.group(1))
    for m in CALL_RE.finditer(src):
        name = m.group(1)
        if name in defined or name in KEYWORDS:
            continue
        line_start = src.rfind("\n", 0, m.start()) + 1
        if DEF_RE.match(src[line_start:src.find("\n", m.start())]):
            continue  # it's a definition line
        if any(name.startswith(p) for p in prefixes if len(p) > 4):
            problems.append("%s(" % name)
    return sorted(set(problems))


def check_syntax(path):
    if not os.path.isfile(GSC_TOOL):
        return "gsc-tool not found"
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(path, tmp)
        p = subprocess.run([GSC_TOOL, "-m", "comp", "-g", "t6", "-s", "pc", "-y", os.path.basename(path)],
                           cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = p.stdout.decode("utf-8", "replace").strip().splitlines()
        return out[-1] if out else "?"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    files = argv or [f for f in sorted(glob.glob(os.path.join(paths.SCRIPTS_MP, "*.gsc")))
                     if os.path.basename(f) not in THIRD_PARTY]
    bad = 0
    for f in files:
        syn = check_syntax(f)
        unresolved = check_unresolved(f)
        ok = syn.startswith("compiled") and not unresolved
        bad += 0 if ok else 1
        print("%s %-28s %s%s" % ("OK " if ok else "BAD", os.path.basename(f), syn,
                                  ("  | unresolved: " + ", ".join(unresolved)) if unresolved else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
