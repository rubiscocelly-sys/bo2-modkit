"""sounds.GUNS['xm25'] config: MW3 XM25 (iw5_xm25_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['xm25'] = dict(
    bank='mpl_xm25_mw3.all',

    # BO2 alias name: (template row, wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    # Note: weap_xm25_slst_1.wav is 2ch stereo (1.789 s, own tail) -> no Secondary.
    # Pitch ratios: weap_xm25_fire_plr (common.ff) = 1.05..1.15; weap_xm25_fire_npc (loc_mp) = 1.00..1.10.
    aliases={
        'wpn_xm25mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\xm25\weap_xm25_slst_1.wav',
                                 '', (1.05, 1.15)),
        'wpn_xm25mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\xm25\weap_xm25_slmn_1.wav',
                                 'wpn_rpg_fire_dist_npc', (1.00, 1.10)),
        # MW3 weap_dryfire_smg_plr / _npc (localized_common_mp.ff: plr=1.00, npc=0.95)
        'wpn_xm25mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                    '', (1.00, 1.00)),
        'wpn_xm25mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                    '', (0.95, 0.95)),
        # Rechamber / reload_empty foley (common.ff, all pitch 1.00..1.00)
        'fly_xm25mw3_lift': ('fly_hk416_mag_in', r'foley\wpfoly_xm25_reload_lift_v1.wav', '', (1.00, 1.00)),
        'fly_xm25mw3_clipout': ('fly_hk416_mag_in', r'foley\wpfoly_xm25_reload_clipout_v1.wav', '', (1.00, 1.00)),
        'fly_xm25mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_xm25_reload_clipin_v1.wav', '', (1.00, 1.00)),
        'fly_xm25mw3_hit': ('fly_hk416_mag_in', r'foley\wpfoly_xm25_reload_hit_v1.wav', '', (1.00, 1.00)),
        'fly_xm25mw3_chamber': ('fly_hk416_mag_in', r'foley\wpfoly_xm25_reload_chamber_v1.wav', '', (1.00, 1.00)),
    },

    weapon={'fireSound': 'wpn_xm25mw3_fire_npc',
            'fireSoundPlayer': 'wpn_xm25mw3_fire_plr',
            'emptyFireSound': 'wpn_xm25mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_xm25mw3_dryfire_plr'},
    silencer={},

    notes={
        'weap_xm25_lift_plr': ['sndnt#fly_xm25mw3_lift'],
        'weap_xm25_clipout_plr': ['sndnt#fly_xm25mw3_clipout', 'rmbnt#reload_large'],
        'weap_xm25_clipin_plr': ['sndnt#fly_xm25mw3_clipin', 'rmbnt#reload_large'],
        'weap_xm25_hit_plr': ['sndnt#fly_xm25mw3_hit', 'rmbnt#reload_medium'],
        'weap_xm25_chamber_plr': ['sndnt#fly_xm25mw3_chamber', 'rmbnt#reload_medium'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'reload_vm': [],
        'melee_knife_stab': [],
    },
)
