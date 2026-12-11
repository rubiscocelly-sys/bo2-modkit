"""sounds.GUNS['stinger'] config: MW3 Stinger (stinger_mp) sound bank + notetrack mapping."""

GUNS = {}

GUNS['stinger'] = dict(
    bank='mpl_stinger_mw3.all',

    # BO2 alias name: (template row, wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    # NOTE: MW3 Stinger fire aliases (stinger_fire_npc/_plr) share Javelin's mono wav
    # (weap_javelin_fire_v1.wav, 1ch, 1.252 s); no stereo _slst_ exists, so fire_plr also uses it.
    aliases={
        'wpn_stingermw3_fire_plr': ('wpn_hk416_fire_plr',
                                    r'_launchers\weapons\javelin\weap_javelin_fire_v1.wav',
                                    '', (1.00, 1.00)),
        'wpn_stingermw3_fire_npc': ('wpn_hk416_fire_npc',
                                    r'_launchers\weapons\javelin\weap_javelin_fire_v1.wav',
                                    'wpn_rpg_fire_dist_npc', (1.00, 1.00)),
        # MW3 weap_dryfire_smg_plr / _npc (localized_common_mp.ff: plr=1.00, npc=0.95)
        'wpn_stingermw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                       '', (1.00, 1.00)),
        'wpn_stingermw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                       '', (0.95, 0.95)),
        # Pullout / first_time_pullout / putaway foley (localized_common_mp.ff, pitch 1.00..1.00)
        # Note: viewmodel_stinger_reload in MW3 has no sound notetrack (only viewmodel_medium@52).
        'fly_stingermw3_lift': ('fly_hk416_mag_in',
                                r'_launchers\foley\wpfoly_stinger_pickup_lift_v1.wav', '', (1.00, 1.00)),
        'fly_stingermw3_open': ('fly_hk416_mag_in',
                                r'_launchers\foley\wpfoly_stinger_pickup_open_v1.wav', '', (1.00, 1.00)),
    },

    weapon={'fireSound': 'wpn_stingermw3_fire_npc',
            'fireSoundPlayer': 'wpn_stingermw3_fire_plr',
            'emptyFireSound': 'wpn_stingermw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_stingermw3_dryfire_plr'},
    silencer={},

    notes={
        'weap_stinger_lift_plr': ['sndnt#fly_stingermw3_lift'],
        'weap_stinger_open_plr': ['sndnt#fly_stingermw3_open', 'rmbnt#reload_small'],
        'viewmodel_small': [],
        'viewmodel_medium': [],
        'melee_knife_stab': [],
    },
)
