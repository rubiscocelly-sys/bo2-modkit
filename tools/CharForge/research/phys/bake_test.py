"""Physics research, step 2 (2026-11-08): does a chain bone added to a character model get driven by
tracks added to the stock player anims, and what happens when anims without those tracks blend in?

Writes overridden pb_stand_alert / pb_sprint (stock delta + bone part kept, j_sk_hair_1..4 tracks added
with a hand-made test motion, NOT a simulation) and links them together with a built CharForge package
into one test mod.

python -I bake_test.py <package name> <mod name>       (e.g. mychar_phys mp_phystest)
"""
import os, sys, math, json, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CF = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.dirname(CF))
import paths  # noqa: E402
sys.path.insert(0, CF)
sys.path.insert(0, HERE)
import charpack  # noqa: E402
from delta_tools import split, splice  # noqa: E402

STOCK = os.path.join(CF, 'research', 'xanim')
GAME = charpack.GAME


def qeuler(dx, dy, dz):
    """Same convention as preview.py --pose: R = Rz * Ry * Rx (local, degrees)."""
    def q(axis, a):
        s = math.sin(math.radians(a) / 2)
        v = [0.0, 0.0, 0.0]
        v[axis] = s
        return (v[0], v[1], v[2], math.cos(math.radians(a) / 2))

    def mul(p, r):
        x1, y1, z1, w1 = p
        x2, y2, z2, w2 = r
        return (w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2)
    return mul(q(2, dz), mul(q(1, dy), q(0, dx)))


def motion_stand(k, ph):
    """Idle: the braid hangs straighter than the bind pose and sways side to side (0.5 Hz-ish)."""
    if k == 0:
        return qeuler(10 * math.sin(ph), 0, -25)
    return qeuler(6 * math.sin(ph - 0.7 * k), 0, -5)


def motion_sprint(k, ph):
    """Sprint: lifted backwards, bouncing twice per cycle (two steps), swinging once per cycle."""
    if k == 0:
        return qeuler(12 * math.sin(ph), 0, 30 + 8 * math.sin(2 * ph))
    return qeuler(8 * math.sin(ph - 0.7 * k), 0, 8 + 6 * math.sin(2 * ph - 0.8 * k))


TESTS = {'pb_stand_alert': (motion_stand, 2.0), 'pb_sprint': (motion_sprint, None)}
CHAIN = ['j_sk_hair_%d' % (k + 1) for k in range(4)]


def bake(name, dst):
    fn, period = TESTS[name]
    orig = open(os.path.join(STOCK, name), 'rb').read()
    a, o = split(orig)
    length = a.frames / float(a.fps)
    cycles = max(1, round(length / period)) if period else 1
    for k, b in enumerate(CHAIN):
        a.bones.append(b)
        a.quats[b] = [fn(k, 2 * math.pi * cycles * f / a.frames) for f in range(a.frames + 1)]
        a.trans[b] = None
    data = splice(orig, a, o)
    split(data)  # re-parse check
    open(dst, 'wb').write(data)
    print('%-16s %d frames (%.2f s), %d cycles, %d -> %d bytes' % (name, a.frames, length, cycles, len(orig), len(data)))


def main():
    pkg, mod = sys.argv[1], sys.argv[2]
    if charpack.game_running():
        raise SystemExit('game is running: close Plutonium first')
    m = charpack.load(pkg)
    work = os.path.join(CF, 'work', '_phys_' + mod.lower())
    if os.path.isdir(work):
        shutil.rmtree(work)
    raw = os.path.join(work, 'raw')
    os.makedirs(os.path.join(raw, 'xanim'))
    for n in TESTS:
        bake(n, os.path.join(raw, 'xanim', n))
    charpack.copy_raw([m], raw)
    zs = os.path.join(work, 'zone_source')
    os.makedirs(zs)
    lines = ['>game,T6', '>name,mod', '>iwd,mod', ''] + ['xanim,%s' % n for n in TESTS] + charpack.zone_lines([m])
    open(os.path.join(zs, 'mod.zone'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    oat = paths.LINKER
    r = subprocess.run([oat, '--base-folder', work, '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
                        '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'), 'mod'],
                       capture_output=True, text=True, errors='replace')
    print('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if not l.startswith(('Loaded ', 'Unloaded ')))[-1500:])
    out = os.path.join(work, 'zone_out', 'mod')
    ff, iwd = os.path.join(out, 'mod.ff'), os.path.join(out, 'mod.iwd')
    if r.returncode != 0 or not (os.path.isfile(ff) and os.path.isfile(iwd)):
        raise SystemExit('Linker failed')
    charpack.post_link(ff, [m], log=print)
    dst = os.path.join(charpack.MODS, mod)
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
    shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
    json.dump({'name': mod, 'author': 'CharForge research', 'version': '0.2',
               'description': 'Physics test: %s + baked hair tracks in %s' % (pkg, ', '.join(TESTS))},
              open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'))
    charpack.register(mod, [m], log=print)
    print('installed %s (mod.ff %.1f MB)' % (dst, os.path.getsize(ff) / 1048576))


if __name__ == '__main__':
    main()
