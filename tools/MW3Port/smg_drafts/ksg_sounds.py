"""sounds.GUNS['ksg'] draft: MW3 KSG 12 sound bank + notetrack mapping."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

GUNS = {}

GUNS['ksg'] = dict(
    bank='mpl_ksg_mw3.all',
    aliases={
        'wpn_ksgmw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\shotgun\weap_ksg_slst_1.wav', '', (0.95, 1.05)),
        'wpn_ksgmw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\shotgun\weap_ksg_slmn_1.wav',
                                'wpn_hk416_fire_npc_dist', (0.90, 1.00)),
        'wpn_ksgmw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr',
                                    r'weapons\shotgun\weap_shotgunsilenced_slst_17.wav', '', (0.90, 1.00)),
        'wpn_ksgmw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc',
                                    r'weapons\shotgun\weap_shotgunsilenced_slmn_17.wav', '', (0.85, 0.95)),
        'wpn_ksgmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_rifle.wav', '', (1.00, 1.00)),
        'wpn_ksgmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_rifle.wav', '', (0.95, 0.95)),
        'fly_ksgmw3_lift': ('fly_mp7_start', r'foley\wpfoly_ksg_reload_lift_v1.wav', '', (1, 1)),
        'fly_ksgmw3_loop_lift': ('fly_mp7_start', r'foley\wpfoly_ksg_reload_grabshell_v1.wav', '', (0.95, 1.05)),
        'fly_ksgmw3_loop_insert': ('fly_hk416_mag_in', r'foley\wpfoly_ksg_reload_shell_v1.wav', '', (0.95, 1.05)),
        'fly_ksgmw3_chamber_open': ('fly_mp7_charge', r'foley\wpfoly_ksg_reload_openchamber_v1.wav', '', (1, 1)),
        'fly_ksgmw3_chamber_close': ('fly_mp7_charge', r'foley\wpfoly_ksg_reload_closechamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_ksgmw3_fire_npc',
            'fireSoundPlayer': 'wpn_ksgmw3_fire_plr',
            'emptyFireSound': 'wpn_ksgmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_ksgmw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_ksgmw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_ksgmw3_sil_fire_plr'},
    notes={
        'weap_ksg_lift_plr': ['sndnt#fly_ksgmw3_lift'],
        'weap_ksg_loop_lift_plr': ['sndnt#fly_ksgmw3_loop_lift'],
        'weap_ksg_loop_insert_plr': ['sndnt#fly_ksgmw3_loop_insert', 'rmbnt#reload_medium'],
        'weap_ksg_chamber_open_plr': ['sndnt#fly_ksgmw3_chamber_open', 'rmbnt#reload_small'],
        'weap_ksg_chamber_close_plr': ['sndnt#fly_ksgmw3_chamber_close', 'rmbnt#reload_rechamber'],
        'weap_striker_lift_plr': ['sndnt#fly_ksgmw3_lift'],
        'weap_striker_clipin_plr': ['sndnt#fly_ksgmw3_loop_insert'],
        'weap_striker_chamber_plr': ['sndnt#fly_ksgmw3_chamber_open'],
        'weap_striker_end_plr': ['sndnt#fly_ksgmw3_chamber_close'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'interruptible': [],
    },
)
