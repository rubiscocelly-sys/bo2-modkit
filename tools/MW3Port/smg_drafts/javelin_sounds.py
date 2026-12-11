"""sounds.GUNS['javelin'] config: MW3 Javelin (javelin_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['javelin'] = dict(
    bank='mpl_javelin_mw3.all',

    # BO2 alias name: (template row, wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    # NOTE: MW3 Javelin has only a mono fire wav (weap_javelin_fire_v1.wav, 1ch, 1.252 s); no stereo
    # _slst_ exists, so fire_plr also uses this mono wav.
    aliases={
        'wpn_javelinmw3_fire_plr': ('wpn_hk416_fire_plr',
                                    r'_launchers\weapons\javelin\weap_javelin_fire_v1.wav',
                                    '', (1.00, 1.00)),
        'wpn_javelinmw3_fire_npc': ('wpn_hk416_fire_npc',
                                    r'_launchers\weapons\javelin\weap_javelin_fire_v1.wav',
                                    'wpn_rpg_fire_dist_npc', (1.00, 1.00)),
        # MW3 weap_dryfire_smg_plr / _npc (localized_common_mp.ff: plr=1.00, npc=0.95)
        'wpn_javelinmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                       '', (1.00, 1.00)),
        'wpn_javelinmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                       '', (0.95, 0.95)),
        # Pullout / putaway / reload foley (localized_common_mp.ff, all pitch 1.00..1.00)
        'fly_javelinmw3_raise': ('fly_hk416_mag_in', r'foley\wpfoly_at4_raise_v1.wav', '', (1.00, 1.00)),
        'fly_javelinmw3_drop': ('fly_hk416_mag_in', r'foley\wpfoly_at4_drop_v1.wav', '', (1.00, 1.00)),
        'fly_javelinmw3_first_lift': ('fly_hk416_mag_in',
                                      r'_launchers\foley\wpfoly_javelin_pickup_lift_v1.wav', '', (1.00, 1.00)),
        'fly_javelinmw3_first_cap': ('fly_hk416_mag_in',
                                     r'_launchers\foley\wpfoly_javelin_pickup_removecap_v1.wav', '', (1.00, 1.00)),
        'fly_javelinmw3_lift': ('fly_hk416_mag_in',
                                r'_launchers\foley\wpfoly_javelin_reload_lift_v1.wav', '', (1.00, 1.00)),
        'fly_javelinmw3_tube': ('fly_hk416_mag_in',
                                r'_launchers\foley\wpfoly_javelin_reload_tube_v1.wav', '', (1.00, 1.00)),
    },

    weapon={'fireSound': 'wpn_javelinmw3_fire_npc',
            'fireSoundPlayer': 'wpn_javelinmw3_fire_plr',
            'emptyFireSound': 'wpn_javelinmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_javelinmw3_dryfire_plr'},
    silencer={},

    notes={
        'weap_javelin_raise_plr': ['sndnt#fly_javelinmw3_raise'],
        'weap_javelin_first_lift_plr': ['sndnt#fly_javelinmw3_first_lift'],
        'weap_javelin_first_cap_plr': ['sndnt#fly_javelinmw3_first_cap', 'rmbnt#reload_small'],
        'weap_javelin_drop_plr': ['sndnt#fly_javelinmw3_drop'],
        'weap_javelin_lift_plr': ['sndnt#fly_javelinmw3_lift'],
        'weap_javelin_tube_plr': ['sndnt#fly_javelinmw3_tube', 'rmbnt#reload_large'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'melee_knife_stab': [],
    },
)
