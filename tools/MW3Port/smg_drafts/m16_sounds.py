"""sounds.GUNS['m16'] draft: MW3 M16A4 sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py (tool key 'm16'; the asset gun id is
'm16mw3').  It uses only BO2 template rows that already exist in bo2_alias_templates.csv, so no
new CSV rows are needed (verified by the self-check below).  sounds.py rewrites only
Name / FileSource / Secondary / PitchMin,PitchMax; volume stays from the template row.

MW3 facts (iw5_m16_mp + `python -I mw3_aliases.py "^weap_(m16|m4carbine|magpulsilenced)"`):
  fireSoundPlayer = weap_m16_fire_plr   zone ptr 0x331b5ddd (not inline), file from the sibling
                                        weap_m16_fire_aki which inlines
                                        weapons/m16/weap_m16_slst_1.wav (2 ch / 44.1 kHz / 1.730 s)
  fireSound       = weap_m16_fire_npc   alias not in the zone AND there is no mono twin in the
                                        extracted library (weapons/m16 only has slst_1) -> the NPC
                                        row reuses the stereo wav; the 3D NPC path accepts it, it
                                        is just 2x the data.  A mono re-encode can be added later
                                        without touching the alias names.
  emptyFireSound  = weap_dryfire_smg_{npc,plr} -> weapons/weap_dryfire_smg.wav (0.216 s)
  soundOverrides  silencer -> **weap_magpulsilenced_fire_{plr,npc}** (Magpul silenced family, the
                  same one the ACR port uses): weapons/magpul/weap_magpulsilenced_{slst,slmn}_3d3.wav
                  (0.149 s), pitch 0.73-0.83 / 0.68-0.78 -- a much deeper pitch than the fire.
  notetrackSoundMap -> weap_m16_{lift,clipout,clipin,chamber_close,first_chamber}_plr.
                  All five are zone pointers, but their SoundFile pointers are BYTE-IDENTICAL to
                  the M4 Carbine's foley aliases (measured 2026-11-21):
                    weap_m16_lift_plr          0x331ae505 = weap_m4carbine_lift_plr
                    weap_m16_clipout_plr       0x331ae385 = weap_m4carbine_clipout_plr
                    weap_m16_clipin_plr        0x331ae2c5 = weap_m4carbine_clipin_plr
                    weap_m16_chamber_close_plr 0x331ae209 = weap_m4carbine_chamber_close_plr
                    weap_m16_first_chamber_plr 0x331ae449 = weap_m4carbine_first_chamber_plr
                                                 = weap_ak47_chamber_plr
                  -> the M16A4 in MW3 plays the M4 foley:
                     foley/wpfoly_m4reload_{lift,clipout,clipin,chamber}_v10.wav, and
                     first_chamber = foley/wpfoly_ak47_reload_chamber_v4.wav (that is the wav the
                     ACR port resolved for the shared 0x331ae449 pointer; a M16-specific chamber
                     wav does not exist anywhere in the zone: the only *m16* wav names are the
                     fire sound and the elm_gun_m16 environment gunshots).
                  The M16 also has no `hit` (bolt release) note: reload_empty ends with
                  chamber_close @52, first_time_pullout plays first_chamber @12.

Pitch (MW3 record -> BO2 cents with 1200*log2(ratio)):
  fire_plr 0.95-1.05 (-89..+84); fire_aki (AI) 0.90-1.00 (-182..0);
  magpul silenced _plr 0.73-0.83 (-546..-323), _aki 0.68-0.78 (-667..-431);
  dryfire_smg_plr 1.00 (0), _npc 0.95 (-89); foley 1.00-1.00 (0).

Stereo check: fire has no mono twin (ratio 1.000 by definition), silenced 0.149 / 0.149 s.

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

GUNS['m16'] = dict(
    bank='mpl_m16_mw3.all',

    # BO2 alias: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    aliases={
        # player fire: stereo slst_1, 1.730 s with its own tail -> no Secondary
        'wpn_m16mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\m16\weap_m16_slst_1.wav',
                                '', (0.95, 1.05)),
        # NPC fire: no weap_m16_fire_npc alias and no mono twin -> same stereo wav + far layer
        'wpn_m16mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\m16\weap_m16_slst_1.wav',
                                'wpn_hk416_fire_npc_dist', (0.90, 1.00)),
        # silenced: soundOverrides silencer -> Magpul silenced family (the ACR family)
        'wpn_m16mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                    r'weapons\magpul\weap_magpulsilenced_slst_3d3.wav', '',
                                    (0.73, 0.83)),
        'wpn_m16mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                    r'weapons\magpul\weap_magpulsilenced_slmn_3d3.wav', '',
                                    (0.68, 0.78)),
        # dry fire: weap_dryfire_smg_plr (1.00) / _npc (0.95), one mono file for both
        'wpn_m16mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                   '', (1.00, 1.00)),
        'wpn_m16mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                   '', (0.95, 0.95)),
        # reload foley = the M4 foley (see the pointer table above), pitch 1.00
        'fly_m16mw3_lift': ('fly_mp7_start', r'foley\wpfoly_m4reload_lift_v10.wav', '', (1, 1)),
        'fly_m16mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_m4reload_clipout_v10.wav',
                               '', (1, 1)),
        'fly_m16mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_m4reload_clipin_v10.wav',
                              '', (1, 1)),
        'fly_m16mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_m4reload_chamber_v10.wav',
                               '', (1, 1)),
        'fly_m16mw3_first_chamber': ('fly_hk416_mag_in',
                                     r'foley\wpfoly_ak47_reload_chamber_v4.wav', '', (1, 1)),
    },

    # weapon fields written by build_mod.sounds.build()
    weapon={'fireSound': 'wpn_m16mw3_fire_npc',
            'fireSoundPlayer': 'wpn_m16mw3_fire_plr',
            'emptyFireSound': 'wpn_m16mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_m16mw3_dryfire_plr'},
    # silencer au fields (known limitation: au fireSound fields do not take effect on a mod-added
    # weapon, see cases/mp7.md; kept for completeness)
    silencer={'fireSound': 'wpn_m16mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_m16mw3_sil_fire_plr'},

    # Notes: only the MW3 notetrackSoundMap names. pack_anims drops anything not listed.
    notes={
        'weap_m16_lift_plr': ['sndnt#fly_m16mw3_lift'],
        'weap_m16_clipout_plr': ['sndnt#fly_m16mw3_clipout', 'rmbnt#reload_large'],
        'weap_m16_clipin_plr': ['sndnt#fly_m16mw3_clipin', 'rmbnt#reload_large'],
        'weap_m16_chamber_close_plr': ['sndnt#fly_m16mw3_chamber', 'rmbnt#reload_medium'],
        'weap_m16_first_chamber_plr': ['sndnt#fly_m16mw3_first_chamber', 'rmbnt#reload_small'],
        # hybrid scope / underbarrel / melee / view-kick cues: no BO2 equivalent here -> drop
        'weap_under_switch_shotgun': [],
        'weap_under_switch_grenade_back': [],
        'weap_hybrid_flip_scope_lift_plr': [],
        'weap_hybrid_flip_scope_on_plr': [],
        'weap_hybrid_flip_scope_off_plr': [],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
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
            print('  %-26s tpl=%-22s %-8s %-56s pitch %.2f-%.2f (%+d..%+d cents)  %s'
                  % (name, t, 'OK' if tpl_ok else 'MISSING', wav, pitch[0], pitch[1],
                     cents(pitch[0]), cents(pitch[1]), info if exists else 'WAV MISSING'))
            ok &= exists and tpl_ok
        # stereo / mono duration checks (player vs NPC fire, silenced pair)
        for tag, a, b in (('fire', 'wpn_m16mw3_fire_plr', 'wpn_m16mw3_fire_npc'),
                          ('silenced', 'wpn_m16mw3_sil_fire_plr', 'wpn_m16mw3_sil_fire_npc')):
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
