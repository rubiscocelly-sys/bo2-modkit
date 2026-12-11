"""sounds.GUNS['pecheneg'] draft: MW3 PKP Pecheneg sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['pecheneg'] = dict(
    bank='mpl_pecheneg_mw3.all',
    aliases={
        'wpn_pechenegmw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\pecheneg\weap_pecheneg_slst_1.wav', '', (0.95, 1.05)),
        'wpn_pechenegmw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\pecheneg\weap_pecheneg_slmn_1.wav',
                                     'wpn_hk416_fire_npc_dist', (0.95, 1.05)),
        'wpn_pechenegmw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                         r'weapons\m240\wpnfire_lmg_silenced_plyr.wav', '', (1.00, 1.05)),
        'wpn_pechenegmw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                         r'weapons\m240\wpnfire_lmg_silenced_npc.wav', '', (1.00, 1.05)),
        'wpn_pechenegmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav', '', (1.00, 1.00)),
        'wpn_pechenegmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav', '', (0.95, 0.95)),
        'fly_pechenegmw3_lift': ('fly_mp7_start', r'foley\wpfoly_pecheneg_reload_lift_v1.wav', '', (1, 1)),
        'fly_pechenegmw3_open': ('fly_mp7_start', r'foley\wpfoly_pecheneg_reload_open_v1.wav', '', (1, 1)),
        'fly_pechenegmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_pecheneg_reload_clipout_v1.wav', '', (1, 1)),
        'fly_pechenegmw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_pecheneg_reload_clipin_v1.wav', '', (1, 1)),
        'fly_pechenegmw3_close': ('fly_hk416_mag_in', r'foley\wpfoly_pecheneg_reload_close_v1.wav', '', (1, 1)),
        'fly_pechenegmw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_pecheneg_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_pechenegmw3_fire_npc',
            'fireSoundPlayer': 'wpn_pechenegmw3_fire_plr',
            'emptyFireSound': 'wpn_pechenegmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_pechenegmw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_pechenegmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_pechenegmw3_sil_fire_plr'},
    notes={
        'weap_pecheneg_lift_plr': ['sndnt#fly_pechenegmw3_lift'],
        'weap_pecheneg_open_plr': ['sndnt#fly_pechenegmw3_open', 'rmbnt#reload_small'],
        'weap_pecheneg_clipout_plr': ['sndnt#fly_pechenegmw3_clipout', 'rmbnt#reload_large'],
        'weap_pecheneg_clipin_plr': ['sndnt#fly_pechenegmw3_clipin', 'rmbnt#reload_large'],
        'weap_pecheneg_close_plr': ['sndnt#fly_pechenegmw3_close', 'rmbnt#reload_medium'],
        'weap_pecheneg_chamber_plr': ['sndnt#fly_pechenegmw3_chamber', 'rmbnt#reload_rechamber'],
        'melee_knife_stab': [],
        'interruptible': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['pecheneg']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('pecheneg_sounds ALL OK (%d aliases)' % len(GUNS['pecheneg']['aliases']))


if __name__ == '__main__':
    _check()
