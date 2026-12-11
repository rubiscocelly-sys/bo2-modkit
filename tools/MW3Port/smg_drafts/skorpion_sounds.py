"""sounds.GUNS['skorpion'] config: MW3 Skorpion (iw5_skorpion_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['skorpion'] = dict(
    bank='mpl_skorpion_mw3.all',
    limit_count=12,
    aliases={
        'wpn_skorpion_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\skorpion\weap_skorpion_slst_2.wav',
                                      '', (1.25, 1.35)),
        'wpn_skorpion_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\skorpion\weap_skorpion_slmn_1bx.wav',
                                      'wpn_mp7_fire_npc_dist', (1.25, 1.35)),
        'wpn_skorpion_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                          r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.95, 1.05)),
        'wpn_skorpion_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                          r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.95, 1.05)),
        'wpn_skorpion_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                         '', (1.00, 1.00)),
        'wpn_skorpion_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                         '', (0.95, 0.95)),
        'fly_skorpionmw3_lift': ('fly_mp7_start', r'foley\wpfoly_skorpion_reload_lift_v1.wav', '', (1, 1)),
        'fly_skorpionmw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_skorpion_reload_clipout_v1.wav', '', (1, 1)),
        'fly_skorpionmw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_skorpion_reload_clipin_v1.wav', '', (1, 1)),
        'fly_skorpionmw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_skorpion_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_skorpion_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_skorpion_mw3_fire_plr',
            'emptyFireSound': 'wpn_skorpion_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_skorpion_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_skorpion_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_skorpion_mw3_sil_fire_plr'},
    notes={
        'weap_skorpion_lift_plr': ['sndnt#fly_skorpionmw3_lift'],
        'weap_skorpion_clipout_plr': ['sndnt#fly_skorpionmw3_clipout', 'rmbnt#reload_large'],
        'weap_skorpion_clipin_plr': ['sndnt#fly_skorpionmw3_clipin', 'rmbnt#reload_large'],
        'weap_skorpion_chamber_close_plr': ['sndnt#fly_skorpionmw3_chamber', 'rmbnt#reload_medium'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
