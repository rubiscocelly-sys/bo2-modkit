"""sounds.GUNS['p90'] config: MW3 P90 (iw5_p90_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['p90'] = dict(
    bank='mpl_p90_mw3.all',
    aliases={
        'wpn_p90_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\p90\weap_p90_slst_1.wav',
                                 '', (0.90, 1.00)),
        'wpn_p90_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\p90\weap_p90_slmn_1.wav',
                                 'wpn_mp7_fire_npc_dist', (0.90, 1.00)),
        # 2026-12-02: MW3 P90 soundOverrides = weap_mp5sd (same as the other SMGs), was p90 silencer wav 0.93-1.03
        'wpn_p90_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                     r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.8, 0.9)),
        'wpn_p90_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                     r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.8, 0.9)),
        'wpn_p90_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                    '', (1.00, 1.00)),
        'wpn_p90_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                    '', (0.95, 0.95)),
        'fly_p90mw3_first_lift': ('fly_mp7_start', r'foley\wpfoly_p90_pickup_lift_v1.wav', '', (1, 1)),
        'fly_p90mw3_lift': ('fly_mp7_start', r'foley\wpfoly_p90_reload_lift_v1.wav', '', (1, 1)),
        'fly_p90mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_p90_reload_clipout_v1.wav', '', (1, 1)),
        'fly_p90mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_p90_reload_clipin_v1.wav', '', (1, 1)),
        'fly_p90mw3_hit': ('fly_mp7_mag_in', r'foley\wpfoly_p90_reload_hit_v1.wav', '', (1, 1)),
        'fly_p90mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_p90_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_p90_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_p90_mw3_fire_plr',
            'emptyFireSound': 'wpn_p90_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_p90_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_p90_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_p90_mw3_sil_fire_plr'},
    notes={
        'weap_p90_first_lift_plr': ['sndnt#fly_p90mw3_first_lift'],
        'weap_p90_first_chamber_plr': ['sndnt#fly_p90mw3_chamber', 'rmbnt#reload_medium'],
        'weap_p90_lift_plr': ['sndnt#fly_p90mw3_lift'],
        'weap_p90_clipout_plr': ['sndnt#fly_p90mw3_clipout', 'rmbnt#reload_large'],
        'weap_p90_clipin_plr': ['sndnt#fly_p90mw3_clipin', 'rmbnt#reload_large'],
        'weap_p90_hit_plr': ['sndnt#fly_p90mw3_hit', 'rmbnt#reload_small'],
        'weap_p90_chamber_plr': ['sndnt#fly_p90mw3_chamber', 'rmbnt#reload_medium'],
        'weap_hybrid_scope_lift_plr': [],
        'weap_hybrid_scope_on_plr': [],
        'weap_hybrid_scope_off_plr': [],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
