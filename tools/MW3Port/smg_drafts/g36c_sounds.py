"""sounds.GUNS['g36c'] draft: MW3 G36C sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py (tool key 'g36c'; the asset gun id is
'g36cmw3').  It uses only BO2 template rows that already exist in bo2_alias_templates.csv, so no
new CSV rows are needed (verified by the self-check below).

MW3 facts (iw5_g36c_mp + mw3_aliases.py on the retail common.ff):
  fireSoundPlayer = weap_g36c_fire_plr   zone ptr 0x331ae5bd; the only G36 fire wav in
                                         weapons/g36 is weap_g36_slst_1.wav (2ch, 1.801 s) and
                                         its mono twin weap_g36_slmn_1.wav (1ch, 1.801 s)
  fireSound       = weap_g36c_fire_npc   alias not in the zone -> mono sibling above
  emptyFireSound  = weap_dryfire_smg_{npc,plr} -> weapons/weap_dryfire_smg.wav (0.216 s)
  soundOverrides  silencer -> **weap_magpulsilenced_fire_{plr,npc}** (the ACR/Magpul silenced
                  family, NOT a G36 silenced sound); `_aki` inlines
                  weapons/magpul/weap_magpulsilenced_slst_3d3.wav (2ch, 0.149 s) + slmn twin
  notetrackSoundMap -> weap_g36_{lift,clipout,clipin,chamber}_plr, all inline wavs:
                  foley/wpfoly_g36c_reload_{lift,clipout,clipin,chamber}_v1.wav
                  (first_pullout uses lift@0 + chamber@14, so no separate first-chamber wav)

Pitch (MW3 record -> BO2 cents, sounds.py converts): fire_plr 0.90-1.00 (-182..0),
fire_aki 0.85-0.95; the NPC alias is missing -> same as plr.  Silenced 0.73-0.83 (-547..-323).

Stereo check: fire 1.801 / 1.801 s, silenced 0.149 / 0.149 s -> no double-length wavs.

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

GUNS['g36c'] = dict(
    bank='mpl_g36c_mw3.all',

    # BO2 alias: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    aliases={
        # player fire: stereo slst_1, 1.801 s with its own tail -> no Secondary
        'wpn_g36cmw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\g36\weap_g36_slst_1.wav',
                                 '', (0.90, 1.00)),
        # NPC fire: no weap_g36c_fire_npc alias in the zone -> mono sibling; there is no MW3 G36
        # distant wav, so the far layer is the stock hk416 one.
        'wpn_g36cmw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\g36\weap_g36_slmn_1.wav',
                                 'wpn_hk416_fire_npc_dist', (0.90, 1.00)),
        # silenced: soundOverrides silencer -> Magpul silenced family (ACR's), pitch 0.73-0.83
        'wpn_g36cmw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                     r'weapons\magpul\weap_magpulsilenced_slst_3d3.wav', '',
                                     (0.73, 0.83)),
        'wpn_g36cmw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                     r'weapons\magpul\weap_magpulsilenced_slmn_3d3.wav', '',
                                     (0.73, 0.83)),
        # dry fire: weap_dryfire_smg_plr (1.00) / _npc (0.95), one file for both
        'wpn_g36cmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                    '', (1.00, 1.00)),
        'wpn_g36cmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                    '', (0.95, 0.95)),
        # reload foley (wpfoly_g36c_reload_*_v1, pitch 1.00-1.00 in the MW3 alias records)
        'fly_g36cmw3_lift': ('fly_mp7_start', r'foley\wpfoly_g36c_reload_lift_v1.wav', '', (1, 1)),
        'fly_g36cmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_g36c_reload_clipout_v1.wav',
                                '', (1, 1)),
        'fly_g36cmw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_g36c_reload_clipin_v1.wav',
                               '', (1, 1)),
        # chamber: used by reload_empty @67 AND first_pullout @14 (same MW3 alias)
        'fly_g36cmw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_g36c_reload_chamber_v1.wav',
                                '', (1, 1)),
    },

    # weapon fields written by build_mod.sounds.build()
    weapon={'fireSound': 'wpn_g36cmw3_fire_npc',
            'fireSoundPlayer': 'wpn_g36cmw3_fire_plr',
            'emptyFireSound': 'wpn_g36cmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_g36cmw3_dryfire_plr'},
    # silencer au fields (known limitation: au fireSound fields do not take effect on a mod-added
    # weapon, see cases/mp7.md; kept for completeness)
    silencer={'fireSound': 'wpn_g36cmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_g36cmw3_sil_fire_plr'},

    # Notes: only the MW3 notetrackSoundMap names. pack_anims drops anything not listed.
    notes={
        'weap_g36_lift_plr': ['sndnt#fly_g36cmw3_lift'],
        'weap_g36_clipout_plr': ['sndnt#fly_g36cmw3_clipout', 'rmbnt#reload_large'],
        'weap_g36_clipin_plr': ['sndnt#fly_g36cmw3_clipin', 'rmbnt#reload_large'],
        'weap_g36_chamber_plr': ['sndnt#fly_g36cmw3_chamber', 'rmbnt#reload_medium'],
        # underbarrel / hybrid scope / melee / view-kick cues: no BO2 equivalent here -> drop
        'melee_knife_stab': [],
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
            print('  %-26s tpl=%-22s %-8s %-58s pitch %s  %s'
                  % (name, t, 'OK' if tpl_ok else 'MISSING', wav, pitch,
                     info if exists else 'WAV MISSING'))
            ok &= exists and tpl_ok
        # stereo / mono duration checks (player vs NPC fire, silenced pair)
        for tag, a, b in (('fire', 'wpn_g36cmw3_fire_plr', 'wpn_g36cmw3_fire_npc'),
                          ('silenced', 'wpn_g36cmw3_sil_fire_plr', 'wpn_g36cmw3_sil_fire_npc')):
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
