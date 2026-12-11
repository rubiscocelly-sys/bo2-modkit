"""sounds.GUNS['ump45'] draft: MW3 UMP45 sound bank + notetrack mapping.

Merge this entry into _modtools\\MW3Port\\sounds.py. It uses only BO2 template rows that
already exist in bo2_alias_templates.csv (wpn_mp7_* / wpn_hk416_dryfire_npc / fly_mp7_*).

MW3 facts (iw5_ump45_mp, verified with mw3_aliases.py on the retail common.ff):
  fireSoundPlayer = weap_ump45_fire_plr  (zone ptr -> same family as weap_ump45_fire_aki,
                                          which shows weapons/ump45/weap_ump45_slst_10b.wav)
  fireSound       = weap_ump45_fire_npc  (alias not present in the zone -> mono sibling file)
  emptyFireSound  = weap_dryfire_pistol_{npc,plr} -> weapons/weap_dryfire_pistol.wav
  soundOverrides silencer -> weap_mp5sd_fire_{plr,npc} (same override as the MP5; the alias
                  names are not in the zone, the silenced MP5 wavs are used)
  notetrackSoundMap -> weap_ump45_{lift,clipout,clipin,chamber}_plr + hybrid scope notes

Stereo check: weap_ump45_slst_10b.wav is 1.609 s / 2 ch, weap_ump45_slmn_1c3b.wav is 1.579 s /
1 ch -> not double length (2% difference, normal stereo/mono edit).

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

GUNS['ump45'] = dict(
    bank='mpl_ump45_mw3.all',

    # BO2 alias: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    # The player fire alias only has a zone pointer in the MW3 zone table; the wav is the one
    # weap_ump45_fire_aki uses (same stereo family). MW3 pitch = weap_ump45_fire_plr 1.05-1.15.
    aliases={
        'wpn_ump45_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\ump45\weap_ump45_slst_10b.wav',
                                   '', (1.05, 1.15)),
        # NPC: no weap_ump45_fire_npc alias in the zone -> mono sibling; Secondary reuses the
        # stock cross-bank distant gunshot (no UMP45 dist alias exists).
        'wpn_ump45_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\ump45\weap_ump45_slmn_1c3b.wav',
                                   'wpn_mp7_fire_npc_dist', (1.05, 1.15)),
        # Silenced: the MW3 soundOverride points at MP5SD; pitch inferred from
        # weap_mp5sd_fire_aki (0.80-0.90); the plr/npc alias names are missing from the zone.
        'wpn_ump45_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                       r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.80, 0.90)),
        'wpn_ump45_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                       r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.80, 0.90)),
        # Dry fire: weap_dryfire_pistol_plr/_npc, one file for both.
        'wpn_ump45_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                      '', (1.00, 1.00)),
        'wpn_ump45_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                      '', (0.95, 0.95)),
        # Reload foley: MW3 notetrackSoundMap -> weap_ump45_{lift,clipout,clipin,chamber}_plr
        'fly_ump45mw3_lift': ('fly_mp7_start', r'foley\wpfoly_ump45_reload_lift_v1.wav', '', (1, 1)),
        'fly_ump45mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_ump45_reload_clipout_v1.wav', '', (1, 1)),
        'fly_ump45mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_ump45_reload_clipin_v1.wav', '', (1, 1)),
        'fly_ump45mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_ump45_reload_chamber_v1.wav', '', (1, 1)),
    },

    # weapon fields written by build_mod.sounds.build()
    weapon={'fireSound': 'wpn_ump45_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_ump45_mw3_fire_plr',
            'emptyFireSound': 'wpn_ump45_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_ump45_mw3_dryfire_plr'},
    # silencer au fields (known limitation: au fireSound fields do not take effect on a mod-added
    # weapon, see cases/mp7.md; kept for completeness / future engine fix)
    silencer={'fireSound': 'wpn_ump45_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_ump45_mw3_sil_fire_plr'},

    # Notes: only the MW3 notetrackSoundMap names. pack_anims drops anything not listed.
    notes={
        'weap_ump45_lift_plr': ['sndnt#fly_ump45mw3_lift'],
        'weap_ump45_clipout_plr': ['sndnt#fly_ump45mw3_clipout', 'rmbnt#reload_large'],
        'weap_ump45_clipin_plr': ['sndnt#fly_ump45mw3_clipin', 'rmbnt#reload_large'],
        'weap_ump45_chamber_plr': ['sndnt#fly_ump45mw3_chamber', 'rmbnt#reload_medium'],
        # hybrid scope notes are for the HAMR dual-optic; BO2 mp7 has no dualoptic au, and the
        # pack does not port the hamr switch anims -> drop them.
        'weap_hybrid_scope_lift_plr': [],
        'weap_hybrid_scope_on_plr': [],
        'weap_hybrid_scope_off_plr': [],
        'melee_knife_stab': [],
        # MW3 view-kick cues (not sound-map entries): BO2 has no equivalent -> drop.
        'viewmodel_small': [],
        # MW3 viewmodel_ump45_fire carries 'interruptible' (fire can be interrupted): BO2 has no
        # such xanim note -> drop.
        'interruptible': [],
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
    n = (data or 0) // align
    return ch, rate, n / float(rate)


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
        # stereo / mono length check for the fire pair
        pair = [cfg['aliases']['wpn_%s_mw3_fire_plr' % gun][1],
                cfg['aliases']['wpn_%s_mw3_fire_npc' % gun][1]]
        d = []
        for w in pair:
            p = os.path.join(SND_ROOT, w)
            if os.path.isfile(p):
                d.append(wav_info(p)[2])
        if len(d) == 2:
            ratio = max(d) / min(d) if min(d) else 0
            print('  fire stereo/mono duration: %.3f / %.3f s  ratio %.3f  %s'
                  % (d[0], d[1], ratio, 'OK' if ratio < 1.2 else 'DOUBLE-LENGTH SUSPECT'))
            ok &= ratio < 1.2
        print('')

    print('result: %s' % ('ALL OK' if ok else 'FAILED'))
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()
