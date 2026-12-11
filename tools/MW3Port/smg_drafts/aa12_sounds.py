"""sounds.GUNS['aa12'] draft: MW3 AA-12 sound bank + notetrack mapping."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

GUNS = {}

GUNS['aa12'] = dict(
    bank='mpl_aa12_mw3.all',
    aliases={
        'wpn_aa12mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\shotgun\weap_aa12_slst_1.wav', '', (1.15, 1.25)),
        'wpn_aa12mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\shotgun\weap_aa12_slmn_1.wav',
                                 'wpn_hk416_fire_npc_dist', (1.10, 1.20)),
        'wpn_aa12mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                     r'weapons\shotgun\weap_shotgunsilenced_slst_17.wav', '', (0.90, 1.00)),
        'wpn_aa12mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                     r'weapons\shotgun\weap_shotgunsilenced_slmn_17.wav', '', (0.85, 0.95)),
        'wpn_aa12mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav', '', (1.00, 1.00)),
        'wpn_aa12mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav', '', (0.95, 0.95)),
        'fly_aa12mw3_lift': ('fly_mp7_start', r'foley\wpfoly_aa12_reload_lift_v1.wav', '', (1, 1)),
        'fly_aa12mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_aa12_reload_clipout_v1.wav', '', (1, 1)),
        'fly_aa12mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_aa12_reload_clipin_v1.wav', '', (1, 1)),
        'fly_aa12mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_aa12_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_aa12mw3_fire_npc',
            'fireSoundPlayer': 'wpn_aa12mw3_fire_plr',
            'emptyFireSound': 'wpn_aa12mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_aa12mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_aa12mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_aa12mw3_sil_fire_plr'},
    notes={
        'weap_aa12_lift_plr': ['sndnt#fly_aa12mw3_lift'],
        'weap_aa12_clipout_plr': ['sndnt#fly_aa12mw3_clipout', 'rmbnt#reload_large'],
        'weap_aa12_clipin_plr': ['sndnt#fly_aa12mw3_clipin', 'rmbnt#reload_large'],
        'weap_aa12_chamber_plr': ['sndnt#fly_aa12mw3_chamber', 'rmbnt#reload_rechamber'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'interruptible': [],
    },
)
