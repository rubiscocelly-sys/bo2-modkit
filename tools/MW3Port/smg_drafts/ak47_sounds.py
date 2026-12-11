"""sounds.GUNS['ak47'] draft: MW3 AK-47 sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py (tool key 'ak47'; the asset gun id is 'ak47mw3').
Only existing BO2 template rows are used (verified below).

MW3 facts (iw5_ak47_mp, verified with mw3_aliases.py on the retail common.ff):
  fireSoundPlayer = weap_ak47_fire_plr     zone ptr; family `_aki` uses
                                           weapons/ak47/weap_ak47_slst_3.wav (2ch, 2.139 s)
                                           pitch 1.05-1.15 (aki 1.00-1.10)
  fireSound       = weap_ak47_fire_npc     alias NOT in the zone -> mono sibling slmn_21
                                           (1ch, 2.139 s; same duration -> not doubled)
  emptyFireSound  = weap_dryfire_smg_{npc,plr} -> weapons/weap_dryfire_smg.wav (0.216 s)
  soundOverrides  silencer -> weap_m4silenced_fire_{plr,npc}  (the AK reuses the M4 silenced
                  family; stereo slst_2b 1.074 s / mono slmn_2b 1.074 s)
  distant wav     weapons/distant/weap_ak47_fardist_11e.wav exists (1ch, 1.046 s) -> an own
                  dist alias is used for the NPC far layer instead of borrowing hk416's
  notetrackSoundMap -> weap_ak47_{lift,clipout,clipin,chamber}_plr; the alias records inline
                  foley/wpfoly_ak47_reload_{lift_v4,clipout_v5,clipin_v4,chamber_v4}.wav

Stereo check: fire 2.139 / 2.139 s, silenced 1.074 / 1.074 s.

  python -I sounds_draft.py          (exit 0 = every wav + template row present)
"""
import csv
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['ak47'] = dict(
    bank='mpl_ak47_mw3.all',

    aliases={
        # player fire: stereo slst_3, 2.139 s with its own tail -> no Secondary
        'wpn_ak47mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\ak47\weap_ak47_slst_3.wav',
                                 '', (1.05, 1.15)),
        # NPC fire: no weap_ak47_fire_npc alias in the zone -> mono sibling.  Pitch inferred
        # from weap_ak47_fire_aki (1.00-1.10), the closest surviving record.
        'wpn_ak47mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\ak47\weap_ak47_slmn_21.wav',
                                 'wpn_ak47mw3_fire_npc_dist', (1.00, 1.10)),
        # far layer: MW3's own AK distant gunshot (template row = a 3D NPC fire row)
        'wpn_ak47mw3_fire_npc_dist': ('wpn_hk416_fire_npc',
                                      r'weapons\distant\weap_ak47_fardist_11e.wav',
                                      '', (0.95, 1.05)),
        # silenced: MW3 soundOverrides -> M4 silenced family (pitch 0.95-1.05)
        'wpn_ak47mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                     r'weapons\m4\weap_m4_silencer_slst_2b.wav', '', (0.95, 1.05)),
        'wpn_ak47mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                     r'weapons\m4\weap_m4_silencer_slmn_2b.wav', '', (0.95, 1.05)),
        'wpn_ak47mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                    '', (1.00, 1.00)),
        'wpn_ak47mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                    '', (0.95, 0.95)),
        # reload foley (inline MW3 files, pitch 1.00-1.00)
        'fly_ak47mw3_lift': ('fly_mp7_start', r'foley\wpfoly_ak47_reload_lift_v4.wav', '', (1, 1)),
        'fly_ak47mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_ak47_reload_clipout_v5.wav', '', (1, 1)),
        'fly_ak47mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_ak47_reload_clipin_v4.wav', '', (1, 1)),
        'fly_ak47mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_ak47_reload_chamber_v4.wav', '', (1, 1)),
    },

    weapon={'fireSound': 'wpn_ak47mw3_fire_npc',
            'fireSoundPlayer': 'wpn_ak47mw3_fire_plr',
            'emptyFireSound': 'wpn_ak47mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_ak47mw3_dryfire_plr'},
    # silencer au fields (known limitation, see cases/mp7.md)
    silencer={'fireSound': 'wpn_ak47mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_ak47mw3_sil_fire_plr'},

    notes={
        'weap_ak47_lift_plr': ['sndnt#fly_ak47mw3_lift'],
        'weap_ak47_clipout_plr': ['sndnt#fly_ak47mw3_clipout', 'rmbnt#reload_large'],
        'weap_ak47_clipin_plr': ['sndnt#fly_ak47mw3_clipin', 'rmbnt#reload_large'],
        'weap_ak47_chamber_plr': ['sndnt#fly_ak47mw3_chamber', 'rmbnt#reload_medium'],
        # underbarrel / melee / switch notes: no BO2 equivalent here -> drop
        'melee_knife_stab': [],
        'weap_gp25_lift_plr': [],
        'weap_gp25_chamber_plr': [],
        'weap_shotattach_lift_plr': [],
        'weap_shotattach_clipin_plr': [],
        'weap_shotattach_end_plr': [],
        'weap_shotattach_chamber_plr': [],
        'weap_m4m16_switch_grenade': [],
        'weap_m4m16_switch_back': [],
        'weap_hybrid_flip_scope_lift_plr': [],
        'weap_hybrid_flip_scope_on_plr': [],
        'weap_hybrid_flip_scope_off_plr': [],
        'weap_under_switch_grenade_back': [],
        'weap_under_switch_shotgun_back': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)


def wav_info(path):
    b = open(path, 'rb').read()
    if b[:4] != b'RIFF' or b[8:12] != b'WAVE':
        raise ValueError('not a RIFF/WAVE: %s' % path)
    p = 12
    fmt = None
    data = None
    while p + 8 <= len(b):
        cid = b[p:p + 4]
        sz = struct.unpack_from('<I', b, p + 4)[0]
        if cid == b'fmt ':
            fmt = struct.unpack_from('<HHIIHH', b, p + 8)
        elif cid == b'data':
            data = sz
        p += 8 + sz + (sz & 1)
    ch, rate, align = fmt[1], fmt[2], fmt[4]
    return ch, rate, (data or 0) / float(align) / rate


def main():
    ok = True
    tpl = set()
    with open(TEMPLATES, encoding='latin-1', newline='') as f:
        for row in csv.reader(f):
            if row:
                tpl.add(row[0])

    for gun, cfg in GUNS.items():
        print('=== %s  bank %s ===' % (gun, cfg['bank']))
        for name, (t, wav, sec, pitch) in cfg['aliases'].items():
            path = os.path.join(SND_ROOT, wav)
            exists = os.path.isfile(path)
            tpl_ok = t in tpl
            info = ''
            if exists:
                ch, rate, secs = wav_info(path)
                info = '%dch %dHz %.3fs' % (ch, rate, secs)
            print('  %-26s tpl=%-22s %-8s %-56s pitch %s  %s'
                  % (name, t, 'OK' if tpl_ok else 'MISSING', wav, pitch,
                     info if exists else 'WAV MISSING'))
            ok &= exists and tpl_ok
            if sec and sec not in cfg['aliases']:
                print('    (Secondary %s is not defined in this bank)' % sec)
                ok = False
        for tag, a, b in (('fire', 'wpn_ak47mw3_fire_plr', 'wpn_ak47mw3_fire_npc'),
                          ('silenced', 'wpn_ak47mw3_sil_fire_plr', 'wpn_ak47mw3_sil_fire_npc')):
            d = []
            for n in (a, b):
                p = os.path.join(SND_ROOT, cfg['aliases'][n][1])
                if os.path.isfile(p):
                    d.append(wav_info(p)[2])
            if len(d) == 2:
                ratio = max(d) / min(d) if min(d) else 0
                print('  %s stereo/mono duration: %.3f / %.3f s  ratio %.3f  %s'
                      % (tag, d[0], d[1], ratio, 'OK' if ratio < 1.2 else 'DOUBLE-LENGTH SUSPECT'))
                ok &= ratio < 1.2
        print('')

    print('result: %s' % ('ALL OK' if ok else 'FAILED'))
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()

