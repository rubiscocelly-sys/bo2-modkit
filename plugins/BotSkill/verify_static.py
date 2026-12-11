"""Offline check: every byte window botskill.cpp verifies at runtime must match
games/t6mp.exe on disk, and each patched call must target the expected helper.
Usage: python _modtools/BotSkill/verify_static.py   (exit 0 = all OK)"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EXE = os.path.join(ROOT, "games", "t6mp.exe")
SRC = os.path.join(HERE, "botskill.cpp")

d = open(EXE, "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]
ns = struct.unpack_from("<H", d, pe + 6)[0]
osz = struct.unpack_from("<H", d, pe + 20)[0]
base = struct.unpack_from("<I", d, pe + 24 + 28)[0]
secs = []
for i in range(ns):
    o = pe + 24 + osz + 40 * i
    vs, va, rs, ra = struct.unpack_from("<IIII", d, o + 8)
    secs.append((va, rs, ra))


def v2f(v):
    for va, rs, ra in secs:
        if base + va <= v < base + va + rs:
            return v - base - va + ra
    raise ValueError("unmapped VA 0x%08X" % v)


src = open(SRC, encoding="ascii").read()
defs = dict((k, int(v, 16)) for k, v in re.findall(r"#define\s+(VA_\w+)\s+0x([0-9A-Fa-f]+)u", src))


def num(tok):
    tok = tok.strip()
    return defs[tok] if tok in defs else int(tok.rstrip("u"), 16)


fails = 0
# Site entries: { "name", VA, { bytes }, len, CALL_VA, TARGET, stub, &flag }
for name, va, body, ln, call_va, tgt in re.findall(
        r'\{\s*"([^"]+)",\s*(0x[0-9A-Fa-f]+u),\s*\{([^}]*)\},\s*(\d+),\s*(0x[0-9A-Fa-f]+u),\s*(\w+),', src):
    b = bytes(int(x, 16) for x in body.replace("\n", " ").split(",") if x.strip())
    va, call_va, tgt = num(va), num(call_va), num(tgt)
    ok = len(b) == int(ln) and d[v2f(va):v2f(va) + len(b)] == b
    rel = struct.unpack_from("<i", d, v2f(call_va) + 1)[0]
    ok_call = d[v2f(call_va)] == 0xE8 and (call_va + 5 + rel) & 0xFFFFFFFF == tgt
    print("%-5s site  %-16s window@0x%08X len=%d  call@0x%08X -> 0x%08X" % (
        "OK" if ok and ok_call else "FAIL", name, va, len(b), call_va, (call_va + 5 + rel) & 0xFFFFFFFF))
    fails += not (ok and ok_call)

# RegCheck entries: { "what", VA_or_hex, { bytes }, len }
for what, va, body, ln in re.findall(r'\{\s*"([^"]+)",\s*(VA_\w+|0x[0-9A-Fa-f]+u),\s*\{([^}]*)\},\s*(\d+)\s*\}', src):
    b = bytes(int(x, 16) for x in body.split(",") if x.strip())
    v = num(va)
    ok = len(b) == int(ln) and d[v2f(v):v2f(v) + len(b)] == b
    print("%-5s check %-26s @0x%08X len=%d" % ("OK" if ok else "FAIL", what, v, len(b)))
    fails += not ok

print("RESULT:", "PASS" if fails == 0 else "%d FAIL" % fails)
sys.exit(1 if fails else 0)
