# Offline self-check for cardmon.dll (read-only calling card monitor).
# 1) every code operand / type-table value the plugin's precheck expects matches games\t6mp.exe
# 2) cardmon.dll is PE32 x86, exports only on_initialize, imports nothing that writes memory
import os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
EXE = os.path.join(ROOT, 'games', 't6mp.exe')
DLL = os.path.join(HERE, 'cardmon.dll')
SRC = open(os.path.join(HERE, 'cardmon.cpp'), encoding='ascii').read()
errs = []

def sections(d):
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    ns = struct.unpack_from('<H', d, pe + 6)[0]
    so = struct.unpack_from('<H', d, pe + 20)[0]
    base = struct.unpack_from('<I', d, pe + 24 + 28)[0]
    out = []
    for i in range(ns):
        o = pe + 24 + so + 40 * i
        vs, va, rs, ro = struct.unpack_from('<IIII', d, o + 8)
        out.append((va, vs, ro, rs))
    return pe, base, out

def rd32(d, base, secs, va):
    for sva, vs, ro, rs in secs:
        if base + sva <= va < base + sva + rs:
            return struct.unpack_from('<I', d, va - base - sva + ro)[0]
    raise KeyError(hex(va))

defs = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'#define\s+(\w+)\s+0x([0-9A-Fa-f]+)u', SRC)}
def ev(expr):
    expr = expr.strip()
    m = re.fullmatch(r'(\w+)\s*\+\s*(\d+)', expr)
    if m: return defs[m.group(1)] + int(m.group(2))
    if expr in defs: return defs[expr]
    return int(expr.rstrip('u'), 16)

d = open(EXE, 'rb').read()
_, base, secs = sections(d)
checks = re.findall(r'\{\s*0x([0-9A-Fa-f]{8})u,\s*([^}]+?)\s*\}', SRC)
if len(checks) != 14: errs.append('expected 14 code checks in source, found %d' % len(checks))
for va, exp in checks:
    va = int(va, 16); want = ev(exp); got = rd32(d, base, secs, va)
    print('code 0x%08X = 0x%08X %s' % (va, got, 'OK' if got == want else 'MISMATCH want 0x%08X' % want))
    if got != want: errs.append('code 0x%08X' % va)
tbl = [rd32(d, base, secs, defs['TYPE_TABLE_VA'] + 4 * i) for i in range(25)]
t1, t2 = tbl[5:10], tbl[10:15]
print('type1', [hex(x) for x in t1]); print('type2', [hex(x) for x in t2])
if t1[:3] != [18, defs['SLOT_SIZE'], defs['T1_POOL_VA']] or t1[4] != defs['PROFILE_DTOR_VA']: errs.append('type1 entry')
if t2[:3] != [12, defs['SLOT_SIZE'], defs['T2_POOL_VA']] or t2[4] != defs['PROFILE_DTOR_VA']: errs.append('type2 entry')

# DLL checks
b = open(DLL, 'rb').read()
pe, dbase, dsecs = sections(b)
mach = struct.unpack_from('<H', b, pe + 4)[0]
if mach != 0x14C: errs.append('dll machine 0x%X' % mach)
opt = pe + 24
def dd(i): return struct.unpack_from('<II', b, opt + 96 + 8 * i)
def r2o(rva):
    for va, vs, ro, rs in dsecs:
        if va <= rva < va + max(vs, rs): return rva - va + ro
def cstr(o): return b[o:b.index(b'\0', o)].decode()
erva, _ = dd(0)
eo = r2o(erva); nn = struct.unpack_from('<I', b, eo + 24)[0]; np_ = r2o(struct.unpack_from('<I', b, eo + 32)[0])
exports = [cstr(r2o(struct.unpack_from('<I', b, np_ + 4 * i)[0])) for i in range(nn)]
print('exports', exports)
if exports != ['on_initialize']: errs.append('exports %r' % exports)
irva, _ = dd(1); io = r2o(irva); imports = []
while True:
    oft, _, _, name, ft = struct.unpack_from('<5I', b, io)
    if not name: break
    dll = cstr(r2o(name)); t = r2o(oft or ft)
    while True:
        e = struct.unpack_from('<I', b, t)[0]
        if not e: break
        if not e & 0x80000000: imports.append(dll + '!' + cstr(r2o(e) + 2))
        t += 4
    io += 20
# VirtualProtect is pulled in by the static CRT (/MT); the plugin source itself must never call it
bad = [i for i in imports if re.search(r'WriteProcessMemory|NtWrite|SetWindowsHook|CreateRemoteThread', i)]
src_code = re.sub(r'//.*', '', SRC)
bad_src = re.findall(r'(VirtualProtect|VirtualAlloc|WriteProcessMemory|FlushInstructionCache)\s*\(', src_code)
print('imports from', sorted({i.split('!')[0] for i in imports}), '| forbidden imports:', bad, '| forbidden calls in source:', bad_src)
if bad: errs.append('forbidden imports %r' % bad)
if bad_src: errs.append('forbidden calls in source %r' % bad_src)
print('FAIL ' + '; '.join(errs) if errs else 'PASS')
sys.exit(1 if errs else 0)
