"""sounds.GUNS['g18'] config: MW3 G18 (iw5_g18_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['g18'] = dict(
    bank='mpl_g18_mw3.all',
    limit_count=12,
    aliases={
        'wpn_g18_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\glock\weap_glock_slst_1d2.wav',
                                 '', (1.05, 1.15)),
        'wpn_g18_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\glock\weap_glock_slmn_1d2.wav',
                                 'wpn_mp7_fire_npc_dist', (1.05, 1.15)),
        'wpn_g18_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                     r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.95, 1.05)),
        'wpn_g18_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                     r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.95, 1.05)),
        'wpn_g18_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                    '', (1.00, 1.00)),
        'wpn_g18_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                    '', (0.95, 0.95)),
        'fly_g18mw3_lift': ('fly_mp7_start', r'foley\wpfoly_glock_reload_lift_v1.wav', '', (1, 1)),
        'fly_g18mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_glock_reload_clipout_v1.wav', '', (1, 1)),
        'fly_g18mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_glock_reload_clipin_v1.wav', '', (1, 1)),
        'fly_g18mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_glock_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_g18_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_g18_mw3_fire_plr',
            'emptyFireSound': 'wpn_g18_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_g18_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_g18_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_g18_mw3_sil_fire_plr'},
    notes={
        'weap_glock_lift_plr': ['sndnt#fly_g18mw3_lift'],
        'weap_glock_clipout_plr': ['sndnt#fly_g18mw3_clipout', 'rmbnt#reload_large'],
        'weap_glock_clipin_plr': ['sndnt#fly_g18mw3_clipin', 'rmbnt#reload_large'],
        'weap_glock_chamber_plr': ['sndnt#fly_g18mw3_chamber', 'rmbnt#reload_medium'],
        'weap_glock_first_lift_plr': ['sndnt#fly_g18mw3_lift'],
        'weap_glock_first_lift_chamber_plr': ['sndnt#fly_g18mw3_chamber', 'rmbnt#reload_medium'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
