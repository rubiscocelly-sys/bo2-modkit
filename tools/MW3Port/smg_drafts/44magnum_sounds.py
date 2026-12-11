"""sounds.GUNS['44magnum'] config: MW3 .44 Magnum (iw5_44magnum_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['44magnum'] = dict(
    bank='mpl_44magnum_mw3.all',
    limit_count=12,
    aliases={
        'wpn_44magnum_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\anaconda\wpnfire_revolver_44mag.wav',
                                      '', (0.80, 0.90)),
        'wpn_44magnum_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\anaconda\wpnfire_revolver_44mag_mn.wav',
                                      'wpn_mp7_fire_npc_dist', (0.80, 0.90)),
        'wpn_44magnum_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                          r'weapons\colt45\weap_usp45sd_slst_y1.wav', '', (0.75, 0.85)),
        'wpn_44magnum_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                          r'weapons\colt45\weap_usp45sd_slmn_y1.wav', '', (0.75, 0.85)),
        'wpn_44magnum_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                         '', (1.00, 1.00)),
        'wpn_44magnum_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                         '', (0.95, 0.95)),
        'fly_44magnummw3_lift': ('fly_mp7_start', r'foley\wpfoly_anaconda_reload_lift_v1.wav', '', (1, 1)),
        'fly_44magnummw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_anaconda_reload_clipout_v1.wav', '', (1, 1)),
        'fly_44magnummw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_anaconda_reload_clipin_v1.wav', '', (1, 1)),
        'fly_44magnummw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_anaconda_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_44magnum_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_44magnum_mw3_fire_plr',
            'emptyFireSound': 'wpn_44magnum_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_44magnum_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_44magnum_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_44magnum_mw3_sil_fire_plr'},
    notes={
        'weap_coltanaconda_lift_plr': ['sndnt#fly_44magnummw3_lift'],
        'weap_coltanaconda_clipout_plr': ['sndnt#fly_44magnummw3_clipout', 'rmbnt#reload_large'],
        'weap_coltanaconda_clipin_plr': ['sndnt#fly_44magnummw3_clipin', 'rmbnt#reload_large'],
        'weap_coltanaconda_chamber_plr': ['sndnt#fly_44magnummw3_chamber', 'rmbnt#reload_medium'],
        'weap_deserteagle_fire_plr': [],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
