"""sounds.GUNS['as50'] draft: MW3 AS50 sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['as50'] = dict(
    bank='mpl_as50_mw3.all',
    aliases={
        'wpn_as50mw3_fire_plr': ('wpn_as50_fire_plr', r'weapons\aw50\weap_aw50_slst_1.wav', '', (1.05, 1.15)),
        'wpn_as50mw3_fire_npc': ('wpn_as50_fire_npc', r'weapons\aw50\weap_aw50_slmn_1.wav',
                                 'wpn_as50_fire_dist', (1.05, 1.15)),
        # 2026-12-02: MW3 soundOverrides silencer03 -> weap_snipersilenced_fire_{plr,npc}; was a foley placeholder
        'wpn_as50mw3_sil_fire_plr': ('wpn_as50_silencer_fire_plr',
                                     r'weapons\sniper\weap_snipersilenced_slst_1.wav', '', (0.95, 1.05)),
        'wpn_as50mw3_sil_fire_npc': ('wpn_as50_silencer_fire_npc',
                                     r'weapons\sniper\weap_snipersilenced_slmn_1.wav', '', (0.95, 1.05)),
        'wpn_as50mw3_dryfire_plr': ('wpn_as50_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_as50mw3_dryfire_npc': ('wpn_as50_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_as50mw3_lift': ('fly_mp7_start', r'foley\wpfoly_as50_reload_lift_v1.wav', '', (1, 1)),
        'fly_as50mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_as50_reload_clipout_v1.wav', '', (1, 1)),
        'fly_as50mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_as50_reload_clipin_v1.wav', '', (1, 1)),
        'fly_as50mw3_chamber_open': ('fly_mp7_charge', r'foley\wpfoly_as50_reload_open_v1.wav', '', (1, 1)),
        'fly_as50mw3_chamber_close': ('fly_mp7_charge', r'foley\wpfoly_as50_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_as50mw3_fire_npc',
            'fireSoundPlayer': 'wpn_as50mw3_fire_plr',
            'emptyFireSound': 'wpn_as50mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_as50mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_as50mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_as50mw3_sil_fire_plr'},
    notes={
        'weap_as50_lift_plr': ['sndnt#fly_as50mw3_lift'],
        'weap_as50_clipout_plr': ['sndnt#fly_as50mw3_clipout', 'rmbnt#reload_large'],
        'weap_as50_clipin_plr': ['sndnt#fly_as50mw3_clipin', 'rmbnt#reload_large'],
        'weap_as50_chamber_open_plr': ['sndnt#fly_as50mw3_chamber_open', 'rmbnt#reload_small'],
        'weap_as50_chamber_close_plr': ['sndnt#fly_as50mw3_chamber_close', 'rmbnt#reload_rechamber'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'reload_vm': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['as50']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('as50_sounds ALL OK (%d aliases)' % len(GUNS['as50']['aliases']))


if __name__ == '__main__':
    _check()
