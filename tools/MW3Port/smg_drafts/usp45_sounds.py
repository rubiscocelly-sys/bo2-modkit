"""sounds.GUNS['usp45'] config: MW3 USP .45 (iw5_usp45_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['usp45'] = dict(
    bank='mpl_usp45_mw3.all',
    limit_count=12,
    aliases={
        'wpn_usp45_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\colt45\weap_usp45_slst_y1b.wav',
                                   '', (0.95, 1.05)),
        'wpn_usp45_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\colt45\weap_usp45_slmn_y1b.wav',
                                   'wpn_mp7_fire_npc_dist', (0.95, 1.05)),
        'wpn_usp45_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                       r'weapons\colt45\weap_usp45sd_slst_y1.wav', '', (0.75, 0.85)),
        'wpn_usp45_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                       r'weapons\colt45\weap_usp45sd_slmn_y1.wav', '', (0.75, 0.85)),
        'wpn_usp45_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                      '', (1.00, 1.00)),
        'wpn_usp45_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                      '', (0.95, 0.95)),
        'fly_usp45mw3_lift': ('fly_mp7_start', r'foley\wpfoly_usp_reload_lift_v1.wav', '', (1, 1)),
        'fly_usp45mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_usp_reload_clipout_v2.wav', '', (1, 1)),
        'fly_usp45mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_usp_reload_clipin_v1.wav', '', (1, 1)),
        'fly_usp45mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_usp_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_usp45_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_usp45_mw3_fire_plr',
            'emptyFireSound': 'wpn_usp45_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_usp45_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_usp45_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_usp45_mw3_sil_fire_plr'},
    notes={
        'weap_usp45_lift_plr': ['sndnt#fly_usp45mw3_lift'],
        'weap_usp45_clipout_plr': ['sndnt#fly_usp45mw3_clipout', 'rmbnt#reload_large'],
        'weap_usp45_clipin_plr': ['sndnt#fly_usp45mw3_clipin', 'rmbnt#reload_large'],
        'weap_usp45_chamber_plr': ['sndnt#fly_usp45mw3_chamber', 'rmbnt#reload_medium'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
