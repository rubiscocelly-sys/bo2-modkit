"""sounds.GUNS['1887'] draft: MW3 Model 1887 sound bank + notetrack mapping."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

GUNS = {}

GUNS['1887'] = dict(
    bank='mpl_1887_mw3.all',
    aliases={
        'wpn_1887mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\shotgun\weap_model1889_slst_1.wav', '', (0.85, 0.95)),
        'wpn_1887mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\shotgun\weap_model1889_slmn_1.wav',
                                 'wpn_hk416_fire_npc_dist', (0.80, 0.90)),
        'wpn_1887mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                     r'weapons\shotgun\weap_shotgunsilenced_slst_17.wav', '', (0.90, 1.00)),
        'wpn_1887mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                     r'weapons\shotgun\weap_shotgunsilenced_slmn_17.wav', '', (0.85, 0.95)),
        'wpn_1887mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_1887mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_1887mw3_lift': ('fly_mp7_start', r'foley\wpfoly_m1887_reload_lift_v1.wav', '', (1, 1)),
        'fly_1887mw3_open': ('fly_mp7_start', r'foley\wpfoly_m1887_reload_open_v1.wav', '', (1, 1)),
        'fly_1887mw3_loop': ('fly_hk416_mag_in', r'foley\wpfoly_m1887_reload_shell_v1.wav', '', (0.95, 1.05)),
        'fly_1887mw3_close': ('fly_mp7_charge', r'foley\wpfoly_m1887_reload_close_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_1887mw3_fire_npc',
            'fireSoundPlayer': 'wpn_1887mw3_fire_plr',
            'emptyFireSound': 'wpn_1887mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_1887mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_1887mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_1887mw3_sil_fire_plr'},
    notes={
        'weap_m1887_lift_plr': ['sndnt#fly_1887mw3_lift'],
        'weap_m1887_open_plr': ['sndnt#fly_1887mw3_open', 'rmbnt#reload_small'],
        'weap_m1887_loop_plr': ['sndnt#fly_1887mw3_loop', 'rmbnt#reload_medium'],
        'weap_m1887_close_plr': ['sndnt#fly_1887mw3_close', 'rmbnt#reload_rechamber'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'interruptible': [],
    },
)
