"""sounds.GUNS['sa80'] draft: MW3 L86 LSW sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['sa80'] = dict(
    bank='mpl_sa80_mw3.all',
    aliases={
        'wpn_sa80mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\sa80\weap_sa80_slst_1b.wav', '', (0.95, 1.05)),
        'wpn_sa80mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\sa80\weap_sa80_slmn_1b.wav',
                                 'wpn_hk416_fire_npc_dist', (0.95, 1.05)),
        'wpn_sa80mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                     r'weapons\m240\wpnfire_lmg_silenced_plyr.wav', '', (1.00, 1.05)),
        'wpn_sa80mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                     r'weapons\m240\wpnfire_lmg_silenced_npc.wav', '', (1.00, 1.05)),
        'wpn_sa80mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav', '', (1.00, 1.00)),
        'wpn_sa80mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav', '', (0.95, 0.95)),
        'fly_sa80mw3_lift': ('fly_mp7_start', r'foley\wpfoly_sa80_reload_lift_v1.wav', '', (1, 1)),
        'fly_sa80mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_sa80_reload_clipout_v1.wav', '', (1, 1)),
        'fly_sa80mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_sa80_reload_clipin_v1.wav', '', (1, 1)),
        'fly_sa80mw3_hit': ('fly_hk416_mag_in', r'foley\wpfoly_sa80_reload_hit_v1.wav', '', (1, 1)),
        'fly_sa80mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_sa80_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_sa80mw3_fire_npc',
            'fireSoundPlayer': 'wpn_sa80mw3_fire_plr',
            'emptyFireSound': 'wpn_sa80mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_sa80mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_sa80mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_sa80mw3_sil_fire_plr'},
    notes={
        'weap_sa80_lift_plr': ['sndnt#fly_sa80mw3_lift'],
        'weap_sa80_clipout_plr': ['sndnt#fly_sa80mw3_clipout', 'rmbnt#reload_large'],
        'weap_sa80_clipin_plr': ['sndnt#fly_sa80mw3_clipin', 'rmbnt#reload_large'],
        'weap_sa80_hit_plr': ['sndnt#fly_sa80mw3_hit', 'rmbnt#reload_medium'],
        'weap_sa80_chamber_plr': ['sndnt#fly_sa80mw3_chamber', 'rmbnt#reload_rechamber'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['sa80']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('sa80_sounds ALL OK (%d aliases)' % len(GUNS['sa80']['aliases']))


if __name__ == '__main__':
    _check()
