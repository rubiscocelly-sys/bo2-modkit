"""sounds.GUNS['l96a1'] draft: MW3 L118A sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['l96a1'] = dict(
    bank='mpl_l96a1_mw3.all',
    aliases={
        'wpn_l96a1mw3_fire_plr': ('wpn_ballista_fire_plr', r'weapons\l96a1\weap_l96a1_slst_1.wav', '', (0.95, 1.05)),
        'wpn_l96a1mw3_fire_npc': ('wpn_ballista_fire_npc', r'weapons\l96a1\weap_l96a1_slmn_1.wav',
                                  'wpn_ballista_fire_dist', (0.95, 1.05)),
        # 2026-12-02: MW3 soundOverrides silencer03 -> weap_snipersilenced_fire_{plr,npc}; was a foley placeholder
        'wpn_l96a1mw3_sil_fire_plr': ('wpn_ballista_silencer_fire_plr',
                                      r'weapons\sniper\weap_snipersilenced_slst_1.wav', '', (0.95, 1.05)),
        'wpn_l96a1mw3_sil_fire_npc': ('wpn_ballista_silencer_fire_npc',
                                      r'weapons\sniper\weap_snipersilenced_slmn_1.wav', '', (0.95, 1.05)),
        'wpn_l96a1mw3_dryfire_plr': ('wpn_ballista_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_l96a1mw3_dryfire_npc': ('wpn_ballista_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_l96a1mw3_lift': ('fly_mp7_start', r'foley\wpfoly_l96_reload_lift_v1.wav', '', (1, 1)),
        'fly_l96a1mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_l96_reload_clipout_v1.wav', '', (1, 1)),
        'fly_l96a1mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_l96_reload_clipin_v1.wav', '', (1, 1)),
        'fly_l96a1mw3_chamber_open': ('fly_mp7_charge', r'foley\wpfoly_l96_reload_boltopen_v1.wav', '', (1, 1)),
        'fly_l96a1mw3_chamber_close': ('fly_mp7_charge', r'foley\wpfoly_l96_reload_boltclose_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_l96a1mw3_fire_npc',
            'fireSoundPlayer': 'wpn_l96a1mw3_fire_plr',
            'emptyFireSound': 'wpn_l96a1mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_l96a1mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_l96a1mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_l96a1mw3_sil_fire_plr'},
    notes={
        'weap_l96a1_lift_plr': ['sndnt#fly_l96a1mw3_lift'],
        'weap_l96a1_clipout_plr': ['sndnt#fly_l96a1mw3_clipout', 'rmbnt#reload_large'],
        'weap_l96a1_clipin_plr': ['sndnt#fly_l96a1mw3_clipin', 'rmbnt#reload_large'],
        'weap_l96a1_chamber_open_plr': ['sndnt#fly_l96a1mw3_chamber_open', 'rmbnt#reload_small'],
        'weap_l96a1_chamber_close_plr': ['sndnt#fly_l96a1mw3_chamber_close', 'rmbnt#reload_rechamber'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['l96a1']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('l96a1_sounds ALL OK (%d aliases)' % len(GUNS['l96a1']['aliases']))


if __name__ == '__main__':
    _check()
