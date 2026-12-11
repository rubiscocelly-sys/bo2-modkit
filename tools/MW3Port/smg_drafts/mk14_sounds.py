"""sounds.GUNS['mk14'] draft: MW3 MK14 sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py (tool key 'mk14'; the asset gun id is
'mw3_mk14').  It uses only BO2 template rows that already exist in bo2_alias_templates.csv, so no
new CSV rows are needed (verified by the self-check below).  sounds.py rewrites only
Name / FileSource / Secondary / PitchMin,PitchMax; volume stays from the template row.

MW3 facts (iw5_mk14_mp + `python -I mw3_aliases.py "^^weap_(mk14|m14sniper)_"`, measured 2026-11-21):
  fireSoundPlayer = weap_m14sniper_fire_plr  zone ptr 0x331b5b09 (not inline); the same family's
                                         weap_m14sniper_fire_aki inlines
                                         weapons/m14/weap_m14_slst_5.wav (2 ch / 44.1 kHz / 3.894 s)
                                         -> the player fire uses the stereo slst file.
  fireSound       = weap_m14sniper_fire_npc  alias is NOT in the zone, but the extracted library has
                                         the mono twin weapons/m14/weap_m14_slmn_5.wav
                                         (1 ch / 3.953 s) -> the NPC row uses the mono file and the
                                         stock hk416 far layer as Secondary.
  emptyFireSound  = weap_dryfire_smg_{npc,plr} -> weapons/weap_dryfire_smg.wav (0.216 s)
  soundOverrides  silencer -> weap_magpulsilenced_fire_{plr,npc} (the Magpul silenced family the
                  ACR / M16A4 ports use): weapons/magpul/weap_magpulsilenced_{slst,slmn}_3d3.wav
                  (0.149 s), pitch 0.73-0.83 / 0.68-0.78.
  notetrackSoundMap -> weap_mk14_{lift,clipout,clipin,chamber}_plr, all inline:
                    foley/wpfoly_m14ebr_reload_lift_v1.wav
                    foley/wpfoly_m14ebr_reload_clipout_v1.wav
                    foley/wpfoly_m14ebr_reload_clipin_v1.wav
                    foley/wpfoly_m14ebr_reload_chamber_v1.wav
                  (the first draw, pullout_first @16, plays weap_mk14_chamber_plr too.)

Pitch (MW3 record -> BO2 cents with 1200*log2(ratio)):
  fire_plr 0.80-0.90 (-386..-182); fire_aki (AI/NPC) 0.75-0.85 (-498..-281);
  magpul silenced _plr 0.73-0.83 (-546..-323), _aki 0.68-0.78 (-667..-431);
  dryfire_smg_plr 1.00 (0), _npc 0.95 (-89); foley 1.00-1.00 (0).

Stereo check: fire 3.894 / 3.953 (ratio 1.015) s, silenced 0.149 / 0.149 s.

  python -I sounds_draft.py          (exit 0 = every wav + template row present)
"""
import csv
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['mk14'] = dict(
    bank='mpl_mk14_mw3.all',

    # BO2 alias: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    aliases={
        # player fire: stereo slst_5, 3.894 s with its own tail -> no Secondary
        'wpn_mw3_mk14_fire_plr': ('wpn_hk416_fire_plr', r'weapons\m14\weap_m14_slst_5.wav',
                                  '', (0.80, 0.90)),
        # NPC fire: no weap_m14sniper_fire_npc alias, but the mono twin exists -> mono + far layer
        'wpn_mw3_mk14_fire_npc': ('wpn_hk416_fire_npc', r'weapons\m14\weap_m14_slmn_5.wav',
                                  'wpn_hk416_fire_npc_dist', (0.75, 0.85)),
        # silenced: soundOverrides silencer -> the Magpul silenced family
        'wpn_mw3_mk14_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                      r'weapons\magpul\weap_magpulsilenced_slst_3d3.wav', '',
                                      (0.73, 0.83)),
        'wpn_mw3_mk14_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                      r'weapons\magpul\weap_magpulsilenced_slmn_3d3.wav', '',
                                      (0.68, 0.78)),
        # dry fire: weap_dryfire_smg_plr (1.00) / _npc (0.95), one mono file for both
        'wpn_mw3_mk14_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                     '', (1.00, 1.00)),
        'wpn_mw3_mk14_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                     '', (0.95, 0.95)),
        # reload foley: the MK14/M14EBR has its own four foley wavs
        'fly_mw3_mk14_lift': ('fly_mp7_start', r'foley\wpfoly_m14ebr_reload_lift_v1.wav',
                              '', (1, 1)),
        'fly_mw3_mk14_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_m14ebr_reload_clipout_v1.wav',
                                 '', (1, 1)),
        'fly_mw3_mk14_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_m14ebr_reload_clipin_v1.wav',
                                '', (1, 1)),
        'fly_mw3_mk14_chamber': ('fly_mp7_charge', r'foley\wpfoly_m14ebr_reload_chamber_v1.wav',
                                 '', (1, 1)),
    },

    # weapon fields written by build_mod.sounds.build()
    weapon={'fireSound': 'wpn_mw3_mk14_fire_npc',
            'fireSoundPlayer': 'wpn_mw3_mk14_fire_plr',
            'emptyFireSound': 'wpn_mw3_mk14_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_mw3_mk14_dryfire_plr'},
    # silencer au fields (known limitation: au fireSound fields do not take effect on a mod-added
    # weapon, see cases/mp7.md; kept for completeness)
    silencer={'fireSound': 'wpn_mw3_mk14_sil_fire_npc',
              'fireSoundPlayer': 'wpn_mw3_mk14_sil_fire_plr'},

    # Notes: only the MW3 notetrackSoundMap names. pack_anims drops anything not listed.
    notes={
        'weap_mk14_lift_plr': ['sndnt#fly_mw3_mk14_lift', 'rmbnt#reload_large'],
        'weap_mk14_clipout_plr': ['sndnt#fly_mw3_mk14_clipout', 'rmbnt#reload_large'],
        'weap_mk14_clipin_plr': ['sndnt#fly_mw3_mk14_clipin', 'rmbnt#reload_large'],
        'weap_mk14_chamber_plr': ['sndnt#fly_mw3_mk14_chamber', 'rmbnt#reload_medium'],
        # hybrid scope / underbarrel (shotgun / m320) / melee / view kick cues -> drop
        'melee_knife_stab': [],
        'weap_under_switch_shotgun_back': [],
        'weap_m4m16_switch_grenade': [],
        'weap_m4m16_switch_back': [],
        'weap_hybrid_flip_scope_lift_plr': [],
        'weap_hybrid_flip_scope_on_plr': [],
        'weap_hybrid_flip_scope_off_plr': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'interruptible': [],
    },
)


def cents(ratio):
    return int(round(1200 * math.log2(ratio)))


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
            print('  %-28s tpl=%-22s %-8s %-52s pitch %.2f-%.2f (%+d..%+d cents)  %s'
                  % (name, t, 'OK' if tpl_ok else 'MISSING', wav, pitch[0], pitch[1],
                     cents(pitch[0]), cents(pitch[1]), info if exists else 'WAV MISSING'))
            ok &= exists and tpl_ok
        # stereo / mono duration checks (player vs NPC fire, silenced pair)
        for tag, a, b in (('fire', 'wpn_mw3_mk14_fire_plr', 'wpn_mw3_mk14_fire_npc'),
                          ('silenced', 'wpn_mw3_mk14_sil_fire_plr', 'wpn_mw3_mk14_sil_fire_npc')):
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
        # every sndnt# target must be an alias in this bank
        bad = [n for v in cfg['notes'].values() for n in v
               if n.startswith('sndnt#') and n.split('#', 1)[1] not in cfg['aliases']]
        print('  sndnt# targets resolve: %s' % ('OK' if not bad else bad))
        ok &= not bad
        print('')

    print('result: %s' % ('ALL OK' if ok else 'FAILED'))
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()
