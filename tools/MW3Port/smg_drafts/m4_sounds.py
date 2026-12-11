"""sounds.GUNS['m4'] draft: MW3 M4A1 sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py (tool key 'm4'; the asset gun id is 'm4mw3').
It uses only BO2 template rows that already exist in bo2_alias_templates.csv, so no new
CSV rows are needed (verified by the self-check below).

MW3 facts (iw5_m4_mp, verified with mw3_aliases.py on the retail common.ff):
  fireSoundPlayer = weap_m4carbine_fire_plr     zone ptr; family `_aki` uses
                                                weapons/m4/weap_m4_slst_65d.wav (2ch, 1.711 s)
  fireSound       = weap_m4carbine_fire_npc     alias NOT in the zone -> mono sibling slmn_65d
                                                (1ch, 1.711 s; same duration -> not doubled)
  emptyFireSound  = weap_dryfire_smg_{npc,plr}  -> weapons/weap_dryfire_smg.wav (0.216 s)
  soundOverrides  silencer -> weap_m4silenced_fire_{plr,npc}; the `_plr` record is a zone ptr,
                  `_aki` inlines weapons/m4/weap_m4_silencer_slst_2b.wav (2ch, 1.074 s) and
                  slmn_2b.wav is the mono twin (1.074 s)
  notetrackSoundMap -> weap_m4carbine_{lift,clipout,clipin,chamber_close,first_chamber}_plr
                  (+ weap_ak47_chamber_plr).  The foley aliases are zone pointers; the matching
                  wavs are the only wpfoly_m4* files in 素材\\iw5\\sound:
                  foley\\wpfoly_m4reload_{lift,clipout,clipin,chamber}_v10.wav.
                  weap_m4carbine_first_chamber_plr points at the SAME SoundFile as
                  weap_ak47_chamber_plr (both 0x331ae449) -> wpfoly_ak47_reload_chamber_v4.wav
                  (this is also the file the ACR port used for its first chamber).

Stereo check: fire 1.711 / 1.711 s, silenced 1.074 / 1.074 s -> no double-length wavs.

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

GUNS['m4'] = dict(
    bank='mpl_m4_mw3.all',

    # BO2 alias: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    aliases={
        # player fire: stereo slst_65d, 1.711 s with its own tail -> no Secondary
        'wpn_m4mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\m4\weap_m4_slst_65d.wav',
                               '', (0.95, 1.05)),
        # NPC fire: no weap_m4carbine_fire_npc alias in the zone -> mono sibling; there is no
        # MW3 M4 distant wav in 素材\iw5\sound, so the far layer is the stock hk416 one.
        'wpn_m4mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\m4\weap_m4_slmn_65d.wav',
                               'wpn_hk416_fire_npc_dist', (0.95, 1.05)),
        # silenced: soundOverrides silencer -> M4 silenced family (pitch from weap_m4silenced_fire_plr)
        'wpn_m4mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                   r'weapons\m4\weap_m4_silencer_slst_2b.wav', '', (0.95, 1.05)),
        'wpn_m4mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                   r'weapons\m4\weap_m4_silencer_slmn_2b.wav', '', (0.95, 1.05)),
        # dry fire: weap_dryfire_smg_plr (1.00) / _npc (0.95), one file for both
        'wpn_m4mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                  '', (1.00, 1.00)),
        'wpn_m4mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                  '', (0.95, 0.95)),
        # reload foley (wpfoly_m4reload_*_v10, pitch 1.00-1.00 in the MW3 alias records)
        'fly_m4mw3_lift': ('fly_mp7_start', r'foley\wpfoly_m4reload_lift_v10.wav', '', (1, 1)),
        'fly_m4mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_m4reload_clipout_v10.wav', '', (1, 1)),
        'fly_m4mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_m4reload_clipin_v10.wav', '', (1, 1)),
        'fly_m4mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_m4reload_chamber_v10.wav', '', (1, 1)),
        # first draw chamber: weap_m4carbine_first_chamber_plr shares its SoundFile with
        # weap_ak47_chamber_plr -> the AK47 chamber v4 wav
        'fly_m4mw3_first_chamber': ('fly_mp7_charge', r'foley\wpfoly_ak47_reload_chamber_v4.wav',
                                    '', (1, 1)),
    },

    # weapon fields written by build_mod.sounds.build()
    weapon={'fireSound': 'wpn_m4mw3_fire_npc',
            'fireSoundPlayer': 'wpn_m4mw3_fire_plr',
            'emptyFireSound': 'wpn_m4mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_m4mw3_dryfire_plr'},
    # silencer au fields (known limitation: au fireSound fields do not take effect on a mod-added
    # weapon, see cases/mp7.md; kept for completeness)
    silencer={'fireSound': 'wpn_m4mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_m4mw3_sil_fire_plr'},

    # Notes: only the MW3 notetrackSoundMap names. pack_anims drops anything not listed.
    notes={
        'weap_m4carbine_lift_plr': ['sndnt#fly_m4mw3_lift'],
        'weap_m4carbine_clipout_plr': ['sndnt#fly_m4mw3_clipout', 'rmbnt#reload_large'],
        'weap_m4carbine_clipin_plr': ['sndnt#fly_m4mw3_clipin', 'rmbnt#reload_large'],
        'weap_m4carbine_chamber_close_plr': ['sndnt#fly_m4mw3_chamber', 'rmbnt#reload_medium'],
        'weap_m4carbine_first_chamber_plr': ['sndnt#fly_m4mw3_first_chamber', 'rmbnt#reload_medium'],
        # listed in the MW3 map but not emitted by any base animation; mapped for completeness
        'weap_ak47_chamber_plr': ['sndnt#fly_m4mw3_first_chamber', 'rmbnt#reload_medium'],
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
            print('  %-26s tpl=%-22s %-8s %-56s pitch %s  %s'
                  % (name, t, 'OK' if tpl_ok else 'MISSING', wav, pitch,
                     info if exists else 'WAV MISSING'))
            ok &= exists and tpl_ok
        # stereo / mono duration checks (player vs NPC fire, silenced pair)
        for tag, a, b in (('fire', 'wpn_m4mw3_fire_plr', 'wpn_m4mw3_fire_npc'),
                          ('silenced', 'wpn_m4mw3_sil_fire_plr', 'wpn_m4mw3_sil_fire_npc')):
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

