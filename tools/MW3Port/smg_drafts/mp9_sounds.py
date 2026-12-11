"""sounds.GUNS['mp9'] config: MW3 MP9 (iw5_mp9_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['mp9'] = dict(
    bank='mpl_mp9_mw3.all',
    limit_count=12,
    aliases={
        'wpn_mp9_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\pp2000\weap_pp2000_slmn_01c.wav',
                                 '', (0.95, 1.05)),
        'wpn_mp9_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\pp2000\weap_pp2000_slmn_01c.wav',
                                 'wpn_mp7_fire_npc_dist', (0.95, 1.05)),
        'wpn_mp9_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                     r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.95, 1.05)),
        'wpn_mp9_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                     r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.95, 1.05)),
        'wpn_mp9_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                    '', (1.00, 1.00)),
        'wpn_mp9_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                    '', (0.95, 0.95)),
        'fly_mp9mw3_lift': ('fly_mp7_start', r'foley\wpfoly_mp9_reload_lift_v1.wav', '', (1, 1)),
        'fly_mp9mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_mp9_reload_clipout_v1.wav', '', (1, 1)),
        'fly_mp9mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_mp9_reload_clipin_v1.wav', '', (1, 1)),
        'fly_mp9mw3_hit': ('fly_mp7_charge', r'foley\wpfoly_mp9_reload_hit_v1.wav', '', (1, 1)),
        'fly_mp9mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_mp9_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_mp9_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_mp9_mw3_fire_plr',
            'emptyFireSound': 'wpn_mp9_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_mp9_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_mp9_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_mp9_mw3_sil_fire_plr'},
    notes={
        'weap_mp9_lift_plr': ['sndnt#fly_mp9mw3_lift'],
        'weap_mp9_clipout_plr': ['sndnt#fly_mp9mw3_clipout', 'rmbnt#reload_large'],
        'weap_mp9_clipin_plr': ['sndnt#fly_mp9mw3_clipin', 'rmbnt#reload_large'],
        'weap_mp9_hit_plr': ['sndnt#fly_mp9mw3_hit', 'rmbnt#reload_medium'],
        'weap_mp9_chamber_plr': ['sndnt#fly_mp9mw3_chamber', 'rmbnt#reload_medium'],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
