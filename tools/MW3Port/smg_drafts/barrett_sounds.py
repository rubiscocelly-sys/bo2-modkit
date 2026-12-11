"""sounds.GUNS['barrett'] draft: MW3 Barrett .50cal sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['barrett'] = dict(
    bank='mpl_barrett_mw3.all',
    aliases={
        'wpn_barrettmw3_fire_plr': ('wpn_as50_fire_plr', r'weapons\barrett\weap_barrett_slst_2b.wav', '', (0.95, 1.05)),
        'wpn_barrettmw3_fire_npc': ('wpn_as50_fire_npc', r'weapons\barrett\weap_barrett_slmn_1.wav',
                                    'wpn_as50_fire_dist', (0.95, 1.05)),
        # 2026-12-02: MW3 soundOverrides silencer03 -> weap_snipersilenced_fire_{plr,npc}; was a foley placeholder
        'wpn_barrettmw3_sil_fire_plr': ('wpn_as50_silencer_fire_plr',
                                        r'weapons\sniper\weap_snipersilenced_slst_1.wav', '', (0.95, 1.05)),
        'wpn_barrettmw3_sil_fire_npc': ('wpn_as50_silencer_fire_npc',
                                        r'weapons\sniper\weap_snipersilenced_slmn_1.wav', '', (0.95, 1.05)),
        'wpn_barrettmw3_dryfire_plr': ('wpn_as50_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_barrettmw3_dryfire_npc': ('wpn_as50_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_barrettmw3_lift': ('fly_mp7_start', r'foley\wpfoly_m82_reload_lift_v1.wav', '', (1, 1)),
        'fly_barrettmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_m82_reload_clipout_v1.wav', '', (1, 1)),
        'fly_barrettmw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_m82_reload_clipin_v1.wav', '', (1, 1)),
        'fly_barrettmw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_m82_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_barrettmw3_fire_npc',
            'fireSoundPlayer': 'wpn_barrettmw3_fire_plr',
            'emptyFireSound': 'wpn_barrettmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_barrettmw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_barrettmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_barrettmw3_sil_fire_plr'},
    notes={
        'weap_m95_lift_plr': ['sndnt#fly_barrettmw3_lift'],
        'weap_m95_clipout_plr': ['sndnt#fly_barrettmw3_clipout', 'rmbnt#reload_large'],
        'weap_m95_clipin_plr': ['sndnt#fly_barrettmw3_clipin', 'rmbnt#reload_large'],
        'weap_m95_chamber_close_plr': ['sndnt#fly_barrettmw3_chamber', 'rmbnt#reload_rechamber'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['barrett']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('barrett_sounds ALL OK (%d aliases)' % len(GUNS['barrett']['aliases']))


if __name__ == '__main__':
    _check()
