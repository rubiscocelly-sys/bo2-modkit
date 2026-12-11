"""sounds.GUNS['pm9'] config: MW3 PM-9 (iw5_m9_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['pm9'] = dict(
    bank='mpl_pm9_mw3.all',
    aliases={
        'wpn_pm9_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\minebea\weap_minebea_slst_1.wav',
                                 '', (0.95, 1.05)),
        'wpn_pm9_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\minebea\weap_minebea_slmn_1.wav',
                                 'wpn_mp7_fire_npc_dist', (0.95, 1.05)),
        'wpn_pm9_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                     r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.80, 0.90)),
        'wpn_pm9_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                     r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.80, 0.90)),
        'wpn_pm9_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                    '', (1.00, 1.00)),
        'wpn_pm9_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                    '', (0.95, 0.95)),
        'fly_pm9mw3_lift': ('fly_mp7_start', r'foley\wpfoly_miniuzi_reload_lift_v1.wav', '', (1, 1)),
        'fly_pm9mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_miniuzi_reload_clipout_v2.wav', '', (1, 1)),
        'fly_pm9mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_miniuzi_reload_clipin_v1.wav', '', (1, 1)),
        'fly_pm9mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_miniuzi_reload_chamber_v1.wav', '', (1, 1)),
    },
    weapon={'fireSound': 'wpn_pm9_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_pm9_mw3_fire_plr',
            'emptyFireSound': 'wpn_pm9_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_pm9_mw3_dryfire_plr'},
    silencer={'fireSound': 'wpn_pm9_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_pm9_mw3_sil_fire_plr'},
    notes={
        'weap_miniuzi_lift_plr': ['sndnt#fly_pm9mw3_lift'],
        'weap_miniuzi_clipout_plr': ['sndnt#fly_pm9mw3_clipout', 'rmbnt#reload_large'],
        'weap_miniuzi_clipin_plr': ['sndnt#fly_pm9mw3_clipin', 'rmbnt#reload_large'],
        'weap_miniuzi_chamber_plr': ['sndnt#fly_pm9mw3_chamber', 'rmbnt#reload_medium'],
        'weap_hybrid_scope_lift_plr': [],
        'weap_hybrid_scope_on_plr': [],
        'weap_hybrid_scope_off_plr': [],
        'melee_knife_stab': [],
        'viewmodel_small': [],
        'viewmodel_medium': [],
    },
)
