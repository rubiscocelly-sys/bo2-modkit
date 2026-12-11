"""sounds.GUNS['p99'] config: MW3 P99 (iw5_p99_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['p99'] = dict(
    bank='mpl_p99_mw3.all',
    limit_count=12,
    aliases={
        'wpn_p99_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\p99\weap_p99_slst_1.wav',
                                 '', (1.05, 1.15)),
        'wpn_p99_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\p99\weap_p99_slmn_1.wav',
                                 'wpn_mp7_fire_npc_dist', (1.05, 1.15)),
        'wpn_p99_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                     r'weapons\colt45\weap_usp45sd_slst_y1.wav', '', (0.75, 0.85)),
        'wpn_p99_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                     r'weapons\colt45\weap_usp45sd_slmn_y1.wav', '', (0.75, 0.85)),
        'wpn_p99_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                    '', (1.00, 1.00)),
        'wpn_p99_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                    '', (0.95, 0.95)),
        'fly_p99mw3_lift': ('fly_mp7_start', r'foley\wpfoly_p99_reload_lift_v1.wav', '', (1, 1)),
        'fly_p99mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_p99_reload_clipout_v1.wav', '', (1, 1)),
        'fly_p99mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_p99_reload_clipin_v1.wav', '', (1, 1)),
        'fly_p99mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_p99_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_p99_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_p99_mw3_fire_plr',
            'emptyFireSound': 'wpn_p99_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_p99_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_p99_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_p99_mw3_sil_fire_plr'},
    notes={
        'weap_p99_lift_plr': ['sndnt#fly_p99mw3_lift'],
        'weap_p99_clipout_plr': ['sndnt#fly_p99mw3_clipout', 'rmbnt#reload_large'],
        'weap_p99_clipin_plr': ['sndnt#fly_p99mw3_clipin', 'rmbnt#reload_large'],
        'weap_p99_chamber_plr': ['sndnt#fly_p99mw3_chamber', 'rmbnt#reload_medium'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'vm_reload': [],
    },
)
