"""sounds.GUNS['msr'] draft: MW3 MSR sound bank + notetrack mapping."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths
GAME = paths.GAME
SND_ROOT = os.path.join(GAME, '素材', 'iw5', 'sound')
TEMPLATES = os.path.join(paths.TOOLS, 'MW3Port', 'bo2_alias_templates.csv')

GUNS = {}

GUNS['msr'] = dict(
    bank='mpl_msr_mw3.all',
    aliases={
        'wpn_msrmw3_fire_plr': ('wpn_dsr50_fire_plr', r'weapons\msr\weap_msr_slst_1.wav', '', (0.85, 0.95)),
        'wpn_msrmw3_fire_npc': ('wpn_dsr50_fire_npc', r'weapons\msr\weap_msr_slmn_1.wav',
                                'wpn_dsr50_fire_dist', (0.85, 0.95)),
        # 2026-12-02: MW3 soundOverrides silencer03 -> weap_snipersilenced_fire_{plr,npc}; was a foley placeholder
        'wpn_msrmw3_sil_fire_plr': ('wpn_dsr50_silencer_fire_plr',
                                    r'weapons\sniper\weap_snipersilenced_slst_1.wav', '', (0.95, 1.05)),
        'wpn_msrmw3_sil_fire_npc': ('wpn_dsr50_silencer_fire_npc',
                                    r'weapons\sniper\weap_snipersilenced_slmn_1.wav', '', (0.95, 1.05)),
        'wpn_msrmw3_dryfire_plr': ('wpn_dsr50_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_msrmw3_dryfire_npc': ('wpn_dsr50_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_msrmw3_lift': ('fly_mp7_start', r'foley\wpfoly_msr_reload_lift_v1.wav', '', (1, 1)),
        'fly_msrmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_msr_reload_clipout_v1.wav', '', (1, 1)),
        'fly_msrmw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_msr_reload_clipin_v1.wav', '', (1, 1)),
        'fly_msrmw3_chamber_open': ('fly_mp7_charge', r'foley\wpfoly_msr_reload_boltopen_v1.wav', '', (1, 1)),
        'fly_msrmw3_chamber_close': ('fly_mp7_charge', r'foley\wpfoly_msr_reload_boltclose_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_msrmw3_fire_npc',
            'fireSoundPlayer': 'wpn_msrmw3_fire_plr',
            'emptyFireSound': 'wpn_msrmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_msrmw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_msrmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_msrmw3_sil_fire_plr'},
    notes={
        'weap_msr_lift_plr': ['sndnt#fly_msrmw3_lift'],
        'weap_msr_clipout_plr': ['sndnt#fly_msrmw3_clipout', 'rmbnt#reload_large'],
        'weap_msr_clipin_plr': ['sndnt#fly_msrmw3_clipin', 'rmbnt#reload_large'],
        'weap_msr_chamber_open_plr': ['sndnt#fly_msrmw3_chamber_open', 'rmbnt#reload_small'],
        'weap_msr_chamber_close_plr': ['sndnt#fly_msrmw3_chamber_close', 'rmbnt#reload_rechamber'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


def _check():
    tpl = {r[0] for r in csv.reader(open(TEMPLATES, encoding='latin-1', newline='')) if r}
    for name, (t, wav, _, _) in GUNS['msr']['aliases'].items():
        assert t in tpl, 'missing tpl: ' + t
        p = os.path.join(SND_ROOT, wav)
        assert os.path.isfile(p), 'missing wav: ' + p
    print('msr_sounds ALL OK (%d aliases)' % len(GUNS['msr']['aliases']))


if __name__ == '__main__':
    _check()
