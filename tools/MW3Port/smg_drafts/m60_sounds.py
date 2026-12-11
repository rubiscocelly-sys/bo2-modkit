"""sounds.GUNS['m60'] draft: MW3 M60E4 sound bank + notetrack mapping."""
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

GUNS['m60'] = dict(
    bank='mpl_m60_mw3.all',
    aliases={
        'wpn_m60mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\m60\weap_m60_slst_1.wav', '', (0.95, 1.05)),
        'wpn_m60mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\m60\weap_m60_sl_1.wav',
                                'wpn_hk416_fire_npc_dist', (0.95, 1.05)),
        'wpn_m60mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                    r'weapons\m240\wpnfire_lmg_silenced_plyr.wav', '', (1.00, 1.05)),
        'wpn_m60mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                    r'weapons\m240\wpnfire_lmg_silenced_npc.wav', '', (1.00, 1.05)),
        'wpn_m60mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav', '', (1.00, 1.00)),
        'wpn_m60mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav', '', (0.95, 0.95)),
        'fly_m60mw3_lift': ('fly_mp7_start', r'foley\wpfoly_m60_reload_lift_v1.wav', '', (1, 1)),
        'fly_m60mw3_open': ('fly_mp7_start', r'foley\wpfoly_m60_reload_open_v1.wav', '', (1, 1)),
        'fly_m60mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_m60_reload_clipout_v1.wav', '', (1, 1)),
        'fly_m60mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_m60_reload_clipin_v1.wav', '', (1, 1)),
        'fly_m60mw3_close': ('fly_hk416_mag_in', r'foley\wpfoly_m60_reload_close_v1.wav', '', (1, 1)),
        'fly_m60mw3_hit': ('fly_hk416_mag_in', r'foley\wpfoly_m60_reload_hit_v1.wav', '', (1, 1)),
        'fly_m60mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_m60_reload_chamber_v1.wav', '', (1, 1)),
        'fly_m60mw3_raise': ('fly_mp7_start', r'foley\wpfoly_m60_reload_raise_v1.wav', '', (1, 1)),
        'fly_m60mw3_drop': ('fly_mp7_start', r'foley\wpfoly_m60_reload_drop_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_m60mw3_fire_npc',
            'fireSoundPlayer': 'wpn_m60mw3_fire_plr',
            'emptyFireSound': 'wpn_m60mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_m60mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_m60mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_m60mw3_sil_fire_plr'},
    notes={
        'weap_m60_lift_plr': ['sndnt#fly_m60mw3_lift'],
        'weap_m60_open_plr': ['sndnt#fly_m60mw3_open', 'rmbnt#reload_small'],
        'weap_m60_clipout_plr': ['sndnt#fly_m60mw3_clipout', 'rmbnt#reload_large'],
        'weap_m60_clipin_plr': ['sndnt#fly_m60mw3_clipin', 'rmbnt#reload_large'],
        'weap_m60_close_plr': ['sndnt#fly_m60mw3_close', 'rmbnt#reload_medium'],
        'weap_m60_hit_plr': ['sndnt#fly_m60mw3_hit', 'rmbnt#reload_medium'],
        'weap_m60_chamber_plr': ['sndnt#fly_m60mw3_chamber', 'rmbnt#reload_rechamber'],
        'weap_m60_raise_plr': ['sndnt#fly_m60mw3_raise'],
        'weap_m60_drop_plr': ['sndnt#fly_m60mw3_drop'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['m60']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('m60_sounds ALL OK (%d aliases)' % len(GUNS['m60']['aliases']))


if __name__ == '__main__':
    _check()
