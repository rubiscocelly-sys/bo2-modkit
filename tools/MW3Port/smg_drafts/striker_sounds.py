"""sounds.GUNS['striker'] draft: MW3 Striker sound bank + notetrack mapping."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

GUNS = {}

GUNS['striker'] = dict(
    bank='mpl_striker_mw3.all',
    aliases={
        'wpn_strikermw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\shotgun\weap_stryker_slst_1b2.wav', '', (1.00, 1.10)),
        'wpn_strikermw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\shotgun\weap_stryker_slmn_1b.wav',
                                    'wpn_hk416_fire_npc_dist', (0.95, 1.05)),
        'wpn_strikermw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                        r'weapons\shotgun\weap_shotgunsilenced_slst_17.wav', '', (0.90, 1.00)),
        'wpn_strikermw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                        r'weapons\shotgun\weap_shotgunsilenced_slmn_17.wav', '', (0.85, 0.95)),
        'wpn_strikermw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav', '', (1.00, 1.00)),
        'wpn_strikermw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav', '', (0.95, 0.95)),
        'fly_strikermw3_lift': ('fly_mp7_start', r'foley\wpfoly_striker_reload_lift_v1.wav', '', (1, 1)),
        'fly_strikermw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_striker_reload_shell_v1.wav', '', (1, 1)),
        'fly_strikermw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_striker_reload_button_v1.wav', '', (1, 1)),
        'fly_strikermw3_end': ('fly_mp7_charge', r'foley\wpfoly_striker_reload_end_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_strikermw3_fire_npc',
            'fireSoundPlayer': 'wpn_strikermw3_fire_plr',
            'emptyFireSound': 'wpn_strikermw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_strikermw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_strikermw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_strikermw3_sil_fire_plr'},
    notes={
        'weap_striker_lift_plr': ['sndnt#fly_strikermw3_lift'],
        'weap_striker_clipin_plr': ['sndnt#fly_strikermw3_clipin', 'rmbnt#reload_medium'],
        'weap_striker_chamber_plr': ['sndnt#fly_strikermw3_chamber', 'rmbnt#reload_small'],
        'weap_striker_end_plr': ['sndnt#fly_strikermw3_end', 'rmbnt#reload_rechamber'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'interruptible': [],
    },
)
