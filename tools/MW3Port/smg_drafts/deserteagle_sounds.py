"""sounds.GUNS['deserteagle'] config: MW3 Desert Eagle (iw5_deserteagle_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['deserteagle'] = dict(
    bank='mpl_deserteagle_mw3.all',
    limit_count=12,
    aliases={
        'wpn_deserteagle_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\de\weap_deserteagle_slst_2.wav',
                                         '', (0.95, 1.05)),
        'wpn_deserteagle_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\de\weap_deserteagle_slmn_2.wav',
                                         'wpn_mp7_fire_npc_dist', (0.95, 1.05)),
        'wpn_deserteagle_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                             r'weapons\colt45\weap_usp45sd_slst_y1.wav', '', (0.75, 0.85)),
        'wpn_deserteagle_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                             r'weapons\colt45\weap_usp45sd_slmn_y1.wav', '', (0.75, 0.85)),
        'wpn_deserteagle_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                            '', (1.00, 1.00)),
        'wpn_deserteagle_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                            '', (0.95, 0.95)),
        'fly_deserteaglemw3_lift': ('fly_mp7_start', r'foley\wpfoly_colt1911_reload_lift_v1.wav', '', (1, 1)),
        'fly_deserteaglemw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_de50_reload_clipout_v1.wav', '', (1, 1)),
        'fly_deserteaglemw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_de50_reload_clipin_v1.wav', '', (1, 1)),
        'fly_deserteaglemw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_de50_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_deserteagle_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_deserteagle_mw3_fire_plr',
            'emptyFireSound': 'wpn_deserteagle_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_deserteagle_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_deserteagle_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_deserteagle_mw3_sil_fire_plr'},
    notes={
        'weap_de50_clift_plr': ['sndnt#fly_deserteaglemw3_lift'],
        'weap_de50_clipout_plr': ['sndnt#fly_deserteaglemw3_clipout', 'rmbnt#reload_large'],
        'weap_de50_clipin_plr': ['sndnt#fly_deserteaglemw3_clipin', 'rmbnt#reload_large'],
        'weap_de50_chamber_plr': ['sndnt#fly_deserteaglemw3_chamber', 'rmbnt#reload_medium'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
