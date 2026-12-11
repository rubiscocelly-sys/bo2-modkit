"""One-off (2026-11-20): rename the seven MW3 rifles to the unified weapon id mw3_<gun>_mp.
Edits build_mod.py / smg_drafts\<gun>_build.py (weapon=, gun=), renames work\<gun>\base\weapons\<old>,
and rewrites the statstable reference column (col 4) in work\<gun>\base\mp\statstable.csv.
Idempotent: skips guns that are already renamed."""
import os, re, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
# tool key -> (old weapon file, old gun id, statstable key)
RIFLES = {'acr': ('acr_mp', 'acr', '33'), 'm4': ('m4mw3_mp', 'm4mw3', '23'), 'ak47': ('ak47mw3_mp', 'ak47mw3', '34'),
          'g36c': ('g36cmw3_mp', 'g36cmw3', '35'), 'cm901': ('cm901mw3_mp', 'cm901mw3', '40'),
          'fad': ('fadmw3_mp', 'fadmw3', '41'), 'm16': ('m16mw3_mp', 'm16mw3', '46')}
for g, (ow, og, key) in RIFLES.items():
    new = 'mw3_%s' % g
    cfgf = os.path.join(HERE, 'build_mod.py') if g == 'acr' else os.path.join(HERE, 'smg_drafts', g + '_build.py')
    s = open(cfgf, encoding='utf-8').read()
    a, b = "weapon='%s'," % ow, "gun='%s'" % og
    if a in s:
        if not os.path.exists(cfgf + '.bak17'):
            shutil.copyfile(cfgf, cfgf + '.bak17')
        pat = re.compile(r"^(\s+)%s" % re.escape(b), re.M)
        assert s.count(a) == 1 and len(pat.findall(s)) == 1, g
        s = s.replace(a, "weapon='%s_mp'," % new)
        s = pat.sub(lambda m: m.group(1) + "gun='%s'" % new, s)
        open(cfgf, 'w', encoding='utf-8').write(s)
    base = os.path.join(HERE, 'work', g, 'base')
    src = os.path.join(base, 'weapons', ow)
    if os.path.isfile(src):
        os.replace(src, os.path.join(base, 'weapons', new + '_mp'))
    sp = os.path.join(base, 'mp', 'statstable.csv')
    rows = open(sp, encoding='latin-1', newline='').read().split('\n')
    for i, r in enumerate(rows):
        c = r.split(',')
        if c[0] == key and len(c) > 8 and c[3]:
            c[4] = new
            rows[i] = ','.join(c)
    open(sp, 'w', encoding='latin-1', newline='').write('\n'.join(rows))
    print(g, '->', new + '_mp')
