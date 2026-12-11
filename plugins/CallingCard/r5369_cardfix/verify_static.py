# Offline self-check for cardfix.dll.
# 1) every patch site in cardfix.cpp matches games\t6mp.exe byte for byte
#    (4 alloc call sites, C1 jz, 19-byte bot card window)
# 2) the 4 call sites are the ONLY references to sub_6EB060 that can pass type 1
#    (every other direct call pushes a constant type 0/2/3; no data pointer to it)
# 3) the default bot row list = 117 weapons rows + 6 dlc rows
# 4) DLL is PE32 x86 and exports only on_initialize
import csv, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths
ROOT = paths.GAME
d = open(os.path.join(ROOT, 'games', 't6mp.exe'), 'rb').read()
SRC = open(os.path.join(HERE, 'cardfix.cpp'), encoding='ascii').read()
errs = []

pe = struct.unpack_from('<I', d, 0x3c)[0]
ns = struct.unpack_from('<H', d, pe + 6)[0]
so = struct.unpack_from('<H', d, pe + 20)[0]
secs = []
for i in range(ns):
    o = pe + 24 + so + 40 * i
    vs, va, rs, ro = struct.unpack_from('<IIII', d, o + 8)
    secs.append((0x400000 + va, rs, ro))


def v2f(v):
    for va, rs, ro in secs:
        if va <= v < va + rs:
            return v - va + ro


def f2v(f):
    for va, rs, ro in secs:
        if ro <= f < ro + rs:
            return va + f - ro


ALLOC = 0x6EB060
sites = [int(x, 16) for x in re.findall(r'0x([0-9A-F]{8})u,\s*//\s*sub_', SRC)]
print('call sites in source:', [hex(s) for s in sites])
if len(sites) != 4:
    errs.append('expected 4 call sites')
for s in sites:
    b = d[v2f(s):v2f(s) + 5]
    tgt = s + 5 + struct.unpack('<i', b[1:])[0]
    ok = b[0] == 0xE8 and tgt == ALLOC
    print('  0x%08X %s -> 0x%08X %s' % (s, b.hex(' '), tgt, 'OK' if ok else 'MISMATCH'))
    if not ok:
        errs.append('site 0x%08X' % s)

c1 = d[v2f(0x5BF907):v2f(0x5BF907) + 2]
print('C1 0x005BF907', c1.hex(' '), 'OK' if c1 == bytes([0x74, 0x1C]) else 'MISMATCH')
if c1 != bytes([0x74, 0x1C]):
    errs.append('C1 site')
ctx = d[v2f(0x5BF905):v2f(0x5BF915)]
if ctx[:2] != bytes([0x85, 0xC0]) or bytes([0x83, 0xC9, 0x02]) not in ctx:
    errs.append('C1 context')

# bot card window: bytes in source (bot_orig) must equal the exe; test bl,bl right after
m = re.search(r'bot_orig\[19\]\s*=\s*\{([^}]*)\}', SRC)
bo = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(1))) if m else b''
ex = d[v2f(0x5BF70C):v2f(0x5BF70C) + 19]
print('bot site 0x005BF70C', ex.hex(' '), 'OK' if (bo == ex and len(bo) == 19) else 'MISMATCH (source %s)' % bo.hex(' '))
if bo != ex or len(bo) != 19:
    errs.append('bot site bytes')
if d[v2f(0x5BF71F):v2f(0x5BF71F) + 2] != bytes([0x84, 0xDB]):
    errs.append('bot site: test bl,bl not right after window')
# no branch into the middle of the window (0x5BF70D..0x5BF71E) from short/near jumps nearby
for va in range(0x5BF5C0, 0x5BF960):
    f = v2f(va)
    op = d[f]
    if 0x70 <= op <= 0x7F or op == 0xEB:
        tgt = va + 2 + struct.unpack('<b', d[f + 1:f + 2])[0]
        if 0x5BF70C < tgt < 0x5BF71F:
            errs.append('possible short jump into bot window from 0x%X' % va)

# slug-leak site: call _memset inside sub_5E05B0's pool loop (esi = type table)
m = re.search(r'clr_orig\[5\]\s*=\s*\{([^}]*)\}', SRC)
co = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', m.group(1))) if m else b''
cs = d[v2f(0x5E05ED):v2f(0x5E05ED) + 5]
ctgt = 0x5E05F2 + struct.unpack('<i', cs[1:])[0]
loop = d[v2f(0x5E05DB):v2f(0x5E05DB) + 5]
print('clear site 0x005E05ED', cs.hex(' '), '-> 0x%08X' % ctgt,
      'OK' if (co == cs and loop == bytes([0xBE, 0xE0, 0x0A, 0x02, 0x01])) else 'MISMATCH')
if co != cs or len(co) != 5:
    errs.append('clear site bytes')
if loop != bytes([0xBE, 0xE0, 0x0A, 0x02, 0x01]):   # mov esi, offset dword_1020AE0
    errs.append('clear loop context')
# the other memset in sub_5E05B0 (user hash @0x5E05D3) goes to the same target and is NOT patched
other = d[v2f(0x5E05D3):v2f(0x5E05D3) + 5]
if other[0] != 0xE8 or 0x5E05D8 + struct.unpack('<i', other[1:])[0] != ctgt:
    errs.append('clear site target is not the same memset as 0x5E05D3')

# default bot row list
rows = [r for r in csv.reader(open(os.path.join(paths.CAMO_TABLES,
                                                'emblemsorbackings.csv'), encoding='latin-1')) if r[0] == 'background']
dm = re.search(r'g_bot_rows_str\[512\] = "([^"]+)"', SRC).group(1)
lst = []
for part in dm.split(','):
    a_, _, b_ = part.partition('-')
    lst += list(range(int(a_), int(b_ or a_) + 1))
cats = {}
for r_ in lst:
    cats.setdefault(rows[r_][9], []).append(r_)
print('default bot rows %d:' % len(lst), {k: len(v) for k, v in cats.items()},
      'dlc:', [rows[r_][3] for r_ in cats.get('dlc', [])])
if len(lst) != 123 or len(cats.get('weapons', [])) != 117 or len(cats.get('dlc', [])) != 6:
    errs.append('default bot row list')
ini = open(os.path.join(HERE, 'cardfix.ini'), encoding='ascii').read()
if 'rows=' + dm not in ini:
    errs.append('cardfix.ini rows= differs from the built-in default')

# every direct call to sub_6EB060; any absolute pointer to it
tva, trs, tro = secs[0]
txt = d[tro:tro + trs]
calls = []
for i in range(len(txt) - 5):
    if txt[i] in (0xE8, 0xE9):
        va = tva + i
        if va + 5 + struct.unpack_from('<i', txt, i + 1)[0] == ALLOC:
            calls.append(va)
absref = [hex(f2v(m_.start())) for m_ in re.finditer(re.escape(struct.pack('<I', ALLOC)), d)]
print('direct calls to sub_6EB060:', [hex(c) for c in calls], '| absolute refs:', absref)
if absref:
    errs.append('absolute reference to sub_6EB060 exists')
for c in calls:
    if c in sites:
        continue
    pre = d[v2f(c) - 8:v2f(c)]
    # push imm8 (6A xx) followed by 3 single-byte register pushes (50..57)
    imm = pre[-4] if pre[-5] == 0x6A and all(0x50 <= x <= 0x57 for x in pre[-3:]) else None
    print('  other call 0x%08X type push imm=%s' % (c, imm))
    if imm is None or imm == 1:
        errs.append('call 0x%08X may pass type 1' % c)

# DLL
b = open(os.path.join(HERE, 'cardfix.dll'), 'rb').read()
dpe = struct.unpack_from('<I', b, 0x3c)[0]
if struct.unpack_from('<H', b, dpe + 4)[0] != 0x14C:
    errs.append('dll not x86')
dns = struct.unpack_from('<H', b, dpe + 6)[0]
dso = struct.unpack_from('<H', b, dpe + 20)[0]
dsecs = []
for i in range(dns):
    o = dpe + 24 + dso + 40 * i
    vs, va, rs, ro = struct.unpack_from('<IIII', b, o + 8)
    dsecs.append((va, max(vs, rs), ro))


def r2o(r):
    for va, sz, ro in dsecs:
        if va <= r < va + sz:
            return r - va + ro


erva = struct.unpack_from('<I', b, dpe + 24 + 96)[0]
eo = r2o(erva)
nn = struct.unpack_from('<I', b, eo + 24)[0]
np_ = r2o(struct.unpack_from('<I', b, eo + 32)[0])
exps = [b[r2o(struct.unpack_from('<I', b, np_ + 4 * i)[0]):].split(b'\0')[0].decode() for i in range(nn)]
print('exports', exps)
if exps != ['on_initialize']:
    errs.append('exports')
print('FAIL ' + '; '.join(errs) if errs else 'PASS')
sys.exit(1 if errs else 0)
