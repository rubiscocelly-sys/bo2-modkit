"""sounds.GUNS['dragunov'] draft: MW3 Dragunov sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['dragunov'] = dict(
    bank='mpl_dragunov_mw3.all',
    aliases={
        'wpn_dragunovmw3_fire_plr': ('wpn_svu_fire_plr', r'weapons\dragunov\weap_dragunov_slst_1.wav', '', (0.80, 0.90)),
        'wpn_dragunovmw3_fire_npc': ('wpn_svu_fire_npc', r'weapons\dragunov\weap_dragunov_slmn_1.wav',
                                     'wpn_svu_fire_dist', (0.80, 0.90)),
        # 2026-12-02: MW3 soundOverrides silencer03 -> weap_snipersilenced_fire_{plr,npc}; was a foley placeholder
        'wpn_dragunovmw3_sil_fire_plr': ('wpn_svu_silencer_fire_plr',
                                         r'weapons\sniper\weap_snipersilenced_slst_1.wav', '', (0.95, 1.05)),
        'wpn_dragunovmw3_sil_fire_npc': ('wpn_svu_silencer_fire_npc',
                                         r'weapons\sniper\weap_snipersilenced_slmn_1.wav', '', (0.95, 1.05)),
        'wpn_dragunovmw3_dryfire_plr': ('wpn_svu_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_dragunovmw3_dryfire_npc': ('wpn_svu_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_dragunovmw3_lift': ('fly_mp7_start', r'foley\wpfoly_dragunov_reload_lift_v1.wav', '', (1, 1)),
        'fly_dragunovmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_dragunov_reload_clipout_v2.wav', '', (1, 1)),
        'fly_dragunovmw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_dragunov_reload_clipin_v1.wav', '', (1, 1)),
        'fly_dragunovmw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_dragunov_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_dragunovmw3_fire_npc',
            'fireSoundPlayer': 'wpn_dragunovmw3_fire_plr',
            'emptyFireSound': 'wpn_dragunovmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_dragunovmw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_dragunovmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_dragunovmw3_sil_fire_plr'},
    notes={
        'weap_dragunovsniper_lift_plr': ['sndnt#fly_dragunovmw3_lift'],
        'weap_dragunovsniper_clipout_plr': ['sndnt#fly_dragunovmw3_clipout', 'rmbnt#reload_large'],
        'weap_dragunovsniper_clipin_plr': ['sndnt#fly_dragunovmw3_clipin', 'rmbnt#reload_large'],
        'weap_dragunovsniper_chamber_plr': ['sndnt#fly_dragunovmw3_chamber', 'rmbnt#reload_rechamber'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'reload_vm': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['dragunov']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('dragunov_sounds ALL OK (%d aliases)' % len(GUNS['dragunov']['aliases']))


if __name__ == '__main__':
    _check()
