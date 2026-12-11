"""sounds.GUNS['fad'] draft: MW3 FAD sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py (tool key 'fad'; the asset gun id is
'fadmw3').  It uses only BO2 template rows that already exist in bo2_alias_templates.csv, so no
new CSV rows are needed (verified by the self-check below).  sounds.py rewrites only
Name / FileSource / Secondary / PitchMin,PitchMax; volume stays from the template row.

MW3 facts (iw5_fad_mp + `python -I mw3_aliases.py "^weap_fad"` on the retail common.ff):
  fireSoundPlayer = weap_fad_fire_plr   zone ptr 0x331b19a9 (the first use is not inline, so the
                                        file comes from the sibling alias weap_fad_fire_aki,
                                        which inlines weapons/fad/weap_fad_slst_1.wav,
                                        2 ch / 44.1 kHz / 2.665 s)
  fireSound       = weap_fad_fire_npc   alias not in the zone -> the mono twin
                                        weapons/fad/weap_fad_slmn_1.wav (1 ch / 2.665 s)
  emptyFireSound  = weap_dryfire_smg_{npc,plr} -> weapons/weap_dryfire_smg.wav (1 ch / 0.216 s)
  soundOverrides  silencer -> **weap_m4silenced_fire_{plr,npc}** (the M4 silenced family, NOT a
                  FAD-specific sound): weapons/m4/weap_m4_silencer_{slst,slmn}_2b.wav (1.074 s)
  notetrackSoundMap -> weap_fad_{lift,clipout,clipin,hit}_plr, all inline wavs:
                  foley/wpfoly_fad_reload_{lift,clipout,clipin,hit}_v1.wav.  The FAD has NO
                  separate chamber sound: reload_empty plays `hit` at frame 76 (bolt released),
                  first draw is the plain pullout (its only note is `lift` at frame 0).

Pitch (MW3 record -> BO2 cents, sounds.py converts with 1200*log2(ratio)):
  fire_plr 0.95-1.05 (-89..+85); fire_aki (the NPC twin) 0.90-1.00 (-182..0);
  m4silenced_plr 0.95-1.05 (-89..+85), m4silenced_aki 0.90-1.00 (-182..0);
  dryfire_smg_plr 1.00 (0), dryfire_smg_npc 0.95 (-89); foley 1.00-1.00 (0).
  The NPC alias does not exist in the MW3 zone, so the NPC rows use the `_aki` pitch of the same
  family (that is the record MW3 itself plays for AI / distant use).

Stereo check: fire 2.665 / 2.665 s, silenced 1.074 / 1.074 s -> no double-length wavs.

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

GUNS['fad'] = dict(
    bank='mpl_fad_mw3.all',

    # BO2 alias: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    aliases={
        # player fire: stereo slst_1, 2.665 s with its own tail -> no Secondary
        'wpn_fadmw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\fad\weap_fad_slst_1.wav',
                                '', (0.95, 1.05)),
        # NPC fire: no weap_fad_fire_npc alias in the zone -> mono twin + the stock far layer
        'wpn_fadmw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\fad\weap_fad_slmn_1.wav',
                                'wpn_hk416_fire_npc_dist', (0.90, 1.00)),
        # silenced: soundOverrides silencer -> M4 silenced family (no FAD silenced sound exists)
        'wpn_fadmw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                    r'weapons\m4\weap_m4_silencer_slst_2b.wav', '', (0.95, 1.05)),
        'wpn_fadmw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                    r'weapons\m4\weap_m4_silencer_slmn_2b.wav', '', (0.90, 1.00)),
        # dry fire: weap_dryfire_smg_plr (1.00) / _npc (0.95), one mono file for both
        'wpn_fadmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                   '', (1.00, 1.00)),
        'wpn_fadmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                   '', (0.95, 0.95)),
        # reload foley (wpfoly_fad_reload_*_v1, pitch 1.00-1.00 in the MW3 alias records)
        'fly_fadmw3_lift': ('fly_mp7_start', r'foley\wpfoly_fad_reload_lift_v1.wav', '', (1, 1)),
        'fly_fadmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_fad_reload_clipout_v1.wav',
                               '', (1, 1)),
        'fly_fadmw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_fad_reload_clipin_v1.wav',
                              '', (1, 1)),
        # bolt release / chamber (used by reload_empty @76, and by nothing else in this anim set)
        'fly_fadmw3_hit': ('fly_mp7_charge', r'foley\wpfoly_fad_reload_hit_v1.wav', '', (1, 1)),
    },

    # weapon fields written by build_mod.sounds.build()
    weapon={'fireSound': 'wpn_fadmw3_fire_npc',
            'fireSoundPlayer': 'wpn_fadmw3_fire_plr',
            'emptyFireSound': 'wpn_fadmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_fadmw3_dryfire_plr'},
    # silencer au fields (known limitation: au fireSound fields do not take effect on a mod-added
    # weapon, see cases/mp7.md; kept for completeness)
    silencer={'fireSound': 'wpn_fadmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_fadmw3_sil_fire_plr'},

    # Notes: only the MW3 notetrackSoundMap names. pack_anims drops anything not listed.
    notes={
        'weap_fad_lift_plr': ['sndnt#fly_fadmw3_lift'],
        'weap_fad_clipout_plr': ['sndnt#fly_fadmw3_clipout', 'rmbnt#reload_large'],
        'weap_fad_clipin_plr': ['sndnt#fly_fadmw3_clipin', 'rmbnt#reload_large'],
        'weap_fad_hit_plr': ['sndnt#fly_fadmw3_hit', 'rmbnt#reload_medium'],
        # in the MW3 map but never triggered by this gun's anims (M4 shared mapping) -> drop
        'weap_m4carbine_clipout_plr': [],
        'weap_m4carbine_clipin_plr': [],
        'weap_m4carbine_chamber_close_plr': [],
        'weap_m4carbine_first_chamber_plr': [],
        'weap_ak47_chamber_plr': [],
        # hybrid scope / underbarrel / melee / view-kick cues: no BO2 equivalent here -> drop
        'melee_knife_stab': [],
        'weap_hybrid_flip_scope_lift_plr': [],
        'weap_hybrid_flip_scope_on_plr': [],
        'weap_hybrid_flip_scope_off_plr': [],
        'weap_under_switch_grenade_back': [],
        'weap_under_switch_shotgun_back': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'reload_vm': [],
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
            print('  %-26s tpl=%-22s %-8s %-56s pitch %.2f-%.2f (%+d..%+d cents)  %s'
                  % (name, t, 'OK' if tpl_ok else 'MISSING', wav, pitch[0], pitch[1],
                     cents(pitch[0]), cents(pitch[1]), info if exists else 'WAV MISSING'))
            ok &= exists and tpl_ok
        # stereo / mono duration checks (player vs NPC fire, silenced pair)
        for tag, a, b in (('fire', 'wpn_fadmw3_fire_plr', 'wpn_fadmw3_fire_npc'),
                          ('silenced', 'wpn_fadmw3_sil_fire_plr', 'wpn_fadmw3_sil_fire_npc')):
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
