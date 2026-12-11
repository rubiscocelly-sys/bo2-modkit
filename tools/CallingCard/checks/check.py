# Acceptance checker for CallingCard research tasks. Written by Claude; workers must not edit.
# usage: python -I check.py A
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
OUT = os.path.join(ROOT, 'hydrogen')
errs = []

HEX = re.compile(r'0x[0-9A-Fa-f]{6,8}')


def report(name, min_chars, headings, min_addrs):
    p = os.path.join(OUT, name)
    if not os.path.isfile(p):
        errs.append('missing hydrogen/' + name)
        return ''
    t = open(p, encoding='utf-8').read()
    if len(t) < min_chars:
        errs.append('%s too short (%d < %d chars)' % (name, len(t), min_chars))
    for h in headings:
        if h not in t:
            errs.append('%s lacks heading: %r' % (name, h))
    n = len(set(HEX.findall(t)))
    if n < min_addrs:
        errs.append('%s cites only %d distinct addresses (< %d)' % (name, n, min_addrs))
    return t


def is_addr(v):
    return isinstance(v, str) and re.fullmatch(r'0x[0-9A-Fa-f]{6,8}', v) is not None


stage = sys.argv[1] if len(sys.argv) > 1 else ''
if stage == 'A':
    report('A_profile_cache.md', 6000,
           ['## A1 Lifecycle', '## A2 Demand count', '## A3 Bot XUID', '## A4 Pool expansion',
            '## Verdict', '## Unconfirmed'], 25)
    p = os.path.join(OUT, 'A_facts.json')
    d = None
    if not os.path.isfile(p):
        errs.append('missing hydrogen/A_facts.json')
    else:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            errs.append('A_facts.json invalid json: %s' % e)
    if d is not None:
        for k in ('cache_callers', 'flag_bits', 'fetch_path', 'pool_direct_refs', 'bot_xuid', 'self_two_slots'):
            if k not in d:
                errs.append('A_facts.json lacks key %r' % k)
        cc = d.get('cache_callers')
        if not isinstance(cc, list) or len(cc) < 9:
            errs.append('cache_callers must list all 9 callers of sub_6EB060')
        else:
            for c in cc:
                if not (isinstance(c, dict) and is_addr(c.get('func')) and 'type' in c and c.get('evidence')):
                    errs.append('cache_callers entry needs func(hex)/type/evidence: %r' % (c,))
                    break
        fb = d.get('flag_bits')
        if not isinstance(fb, dict):
            errs.append('flag_bits must be an object keyed by bit value')
        else:
            for bit in ('0x1', '0x2', '0x4', '0x8', '0x10'):
                e = fb.get(bit)
                if not (isinstance(e, dict) and isinstance(e.get('set_at'), list) and 'meaning' in e):
                    errs.append('flag_bits[%s] needs meaning + set_at list' % bit)
        pr = d.get('pool_direct_refs')
        if not isinstance(pr, list):
            errs.append('pool_direct_refs must be a list (may be empty)')
        s2 = d.get('self_two_slots')
        if not (isinstance(s2, dict) and s2.get('answer') in ('yes', 'no', 'unknown') and s2.get('evidence')):
            errs.append('self_two_slots needs answer(yes/no/unknown) + evidence')
    scripts = os.path.join(OUT, 'scripts')
    if not os.path.isdir(scripts) or not [f for f in os.listdir(scripts) if f.endswith('.py')]:
        errs.append('hydrogen/scripts/ must contain the idalib scripts used')
elif stage == 'BOT':
    report('BOT_card.md', 5000,
           ['## B1 Bot row formula', '## B2 Divisor', '## B3 Other readers', '## B4 Per-match seed',
            '## B5 Patch plan', '## Unconfirmed'], 20)
    p = os.path.join(OUT, 'BOT_facts.json')
    d = None
    if not os.path.isfile(p):
        errs.append('missing hydrogen/BOT_facts.json')
    else:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            errs.append('BOT_facts.json invalid json: %s' % e)
    if d is not None:
        for k in ('bot_row_site', 'divisor_func', 'other_readers', 'match_seed_candidates', 'clientnum_range'):
            if k not in d:
                errs.append('BOT_facts.json lacks key %r' % k)
        s = d.get('bot_row_site')
        exe = os.path.normpath(os.path.join(ROOT, '..', '..', 'games', 't6mp.exe'))
        if not (isinstance(s, dict) and is_addr(s.get('start_va')) and isinstance(s.get('bytes'), str)
                and isinstance(s.get('asm'), list) and s.get('asm') and isinstance(s.get('regs_live_after'), list)):
            errs.append('bot_row_site needs start_va(hex), bytes(hex string), asm(list), regs_live_after(list)')
        else:
            # the bytes must really be at start_va in games\t6mp.exe (.text: file off = va - 0x400C00)
            try:
                want = bytes.fromhex(s['bytes'].replace(' ', ''))
                va = int(s['start_va'], 16)
                with open(exe, 'rb') as f:
                    f.seek(va - 0x400C00)
                    got = f.read(len(want))
                if len(want) < 5:
                    errs.append('bot_row_site.bytes must cover at least 5 bytes (room for a call/jmp)')
                elif got != want:
                    errs.append('bot_row_site.bytes do not match t6mp.exe at %s (exe has %s)' % (s['start_va'], got.hex(' ')))
            except Exception as e:
                errs.append('bot_row_site check failed: %s' % e)
        dv = d.get('divisor_func')
        if not (isinstance(dv, dict) and is_addr(dv.get('va')) and dv.get('returns')):
            errs.append('divisor_func needs va(hex) + returns')
        orr = d.get('other_readers')
        if not isinstance(orr, list) or not all(isinstance(x, dict) and is_addr(x.get('func')) and x.get('what') for x in orr):
            errs.append('other_readers must be a list of {func(hex), what}')
        ms = d.get('match_seed_candidates')
        if not isinstance(ms, list) or not ms or not all(isinstance(x, dict) and is_addr(x.get('va')) and x.get('evidence') for x in ms):
            errs.append('match_seed_candidates must be a non-empty list of {va(hex), what, evidence}')
    scripts = os.path.join(OUT, 'scripts')
    if not [f for f in os.listdir(scripts) if f.startswith('bot_') and f.endswith('.py')] if os.path.isdir(scripts) else True:
        errs.append('hydrogen/scripts/ must contain the bot_*.py idalib scripts used')
else:
    errs.append('unknown stage %r' % stage)

if errs:
    print('FAIL')
    for e in errs:
        print(' -', e)
    sys.exit(1)
print('PASS stage', stage)
