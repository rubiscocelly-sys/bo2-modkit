"""Build BO2 dual-wield (_dw_mp + _lh_mp) models, weapons, and statstable row with MW3 akimbo stats."""
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def _rename_lh_bones(bones, surf):
    """Suffix every bone name in (bones, surf) with '1' for BO2 _lh view/world models."""
    nb = [(b + '1', (p + '1' if p else None), t) for b, p, t in bones]
    ns = {}
    for k, tris in surf.items():
        ns[k] = [[(p, n, u, wb + '1') for p, n, u, wb in tri] for tri in tris]
    return nb, ns


def build_dw(cfg, raw, lines, own, kv, mw3, helpers):
    """Build _dw_view/_lh_view/_dw_world/_lh_world, copy dw xanims, write _dw_mp/_lh_mp + statstable row."""
    dw = cfg['dw']
    split_model = helpers['split_model']
    write_gltf = helpers['write_gltf']
    xmodel_lods = helpers['xmodel_lods']
    matnames_fn = helpers['matnames']
    read_wf = helpers['read_wf']
    write_wf = helpers['write_wf']
    REF = helpers['REF']
    VANILLA = helpers['VANILLA']
    log = helpers['log']

    # 1. Unsplit viewmodel for _dw and _lh (BO2 kard_dw/lh keep mag inside gunModel)
    cfg_nosplit = dict(cfg, mag=None, world_mag=None)
    camo_view_ref = []
    vb, vs, _, _, _, mw_mats = split_model(cfg_nosplit, view_ref=camo_view_ref)
    matnames = matnames_fn(cfg, mw_mats)
    vb_lh, vs_lh = _rename_lh_bones(vb, vs)

    view_dw = cfg['view'] + '_dw'
    view_lh = cfg['view'] + '_lh'
    for name, bones, surf in ((view_dw, vb, vs), (view_lh, vb_lh, vs_lh)):
        nv, nt = write_gltf(os.path.join(raw, 'model_export', name + '_lod0.gltf'), name + '_lod0_skel',
                            bones, surf, matnames)
        x = json.load(open(os.path.join(REF, 'ref_gltf', 'xmodel', cfg['view_tpl'] + '.json'), encoding='utf-8'))
        x['lods'] = [{'distance': x['lods'][0]['distance'], 'file': 'model_export/%s_lod0.gltf' % name}]
        json.dump(x, open(os.path.join(raw, 'xmodel', name + '.json'), 'w', encoding='utf-8'), indent=4)
        lines.append('xmodel,%s' % name)
        own.add(name)
        log('%s: %d verts, %d tris' % (name, nv, nt))

    # 2. Unsplit worldmodels for _dw and _lh
    world_dw = cfg['world'] + '_dw'
    world_lh = cfg['world'] + '_lh'
    gl_dw, gl_lh, wm_mats = [], [], []
    for path in cfg['world_models']:
        wb, ws, _, _, _, wm_mw = split_model(cfg_nosplit, path, view_ref=camo_view_ref)
        gl_dw.append((wb, ws))
        gl_lh.append(_rename_lh_bones(wb, ws))
        wm_mats.append(matnames_fn(cfg, wm_mw))
    xmodel_lods(raw, world_dw, cfg['world_tpl'], gl_dw, wm_mats)
    xmodel_lods(raw, world_lh, cfg['world_tpl'], gl_lh, wm_mats)
    lines += ['xmodel,%s' % world_dw, 'xmodel,%s' % world_lh]
    own |= {world_dw, world_lh}

    # 3. Copy dw xanims
    dw_xdir = os.path.join(HERE, 'work', dw['gun_key'], 'xanim_dw')
    for f in sorted(os.listdir(dw_xdir)):
        shutil.copyfile(os.path.join(dw_xdir, f), os.path.join(raw, 'xanim', f))
        lines.append('xanim,%s' % f)
        own.add(f)

    # 4. Build _dw_mp and _lh_mp weapon files with MW3 akimbo stats
    base_name = cfg['gun']
    dw_weap = base_name + '_dw_mp'
    lh_weap = base_name + '_lh_mp'
    pre = dw['anim_prefix']
    main_d = dict(kv)

    # Copy MW3 gameplay/damage/spread/kick/sound/icon/camo fields from main weapon
    copy_from_main = {
        'displayName', 'hudIcon', 'killIcon', 'ammoCounterIcon', 'weaponClass', 'fireType', 'camo',
        'clipSize', 'damage', 'minDamage', 'maxDamageRange', 'minDamageRange',
        'damage2', 'damage3', 'damage4', 'damage5',
        'damageRange2', 'damageRange3', 'damageRange4', 'damageRange5',
        'fireSound', 'fireSoundPlayer', 'emptyFireSound', 'emptyFireSoundPlayer',
        'adsViewKickMinMagnitude', 'hipViewKickMinMagnitude',
        'hipSpreadStandMin', 'hipSpreadMax', 'hipSpreadDuckedMin', 'hipSpreadDuckedMax',
        'hipSpreadProneMin', 'hipSpreadProneMax', 'hipSpreadFireAdd',
        'hipSpreadMoveAdd', 'hipSpreadTurnAdd', 'hipSpreadDecayRate',
        'hipSpreadDuckedDecay', 'hipSpreadProneDecay',
        'hipGunKickAccel', 'hipGunKickPitchMin', 'hipGunKickPitchMax',
        'hipGunKickYawMin', 'hipGunKickYawMax', 'hipGunKickSpeedMax',
        'hipGunKickSpeedDecay', 'hipGunKickStaticDecay',
        'hipGunKickReducedKickBullets', 'hipGunKickReducedKickPercent',
        'hipViewKickPitchMin', 'hipViewKickPitchMax', 'hipViewKickYawMin', 'hipViewKickYawMax',
        'hipViewKickCenterSpeed',
        'rechamberTime', 'rechamberWhileAds', 'tracerType', 'enemyTracerType',
        'viewShellEjectEffect', 'worldShellEjectEffect',
        'viewLastShotEjectEffect', 'worldLastShotEjectEffect',
        'shellCasing', 'shellCasingPlayer',
    }
    for k in list(main_d):
        if k.startswith('loc'):
            copy_from_main.add(k)

    # MW3 akimbo timings
    aki_times = {
        'fireTime': 'fireTimeAkimbo',
        'rechamberTime': 'rechamberTimeAkimbo',
        'reloadTime': 'reloadTimeAkimbo',
        'reloadEmptyTime': 'reloadEmptyTimeAkimbo',
        'reloadAddTime': 'reloadAddTimeAkimbo',
        'raiseTime': 'raiseTimeAkimbo',
        'dropTime': 'dropTimeAkimbo',
        'emptyRaiseTime': 'emptyRaiseTimeAkimbo',
        'emptyDropTime': 'emptyDropTimeAkimbo',
        'firstRaiseTime': 'firstRaiseTimeAkimbo',
        'quickRaiseTime': 'quickRaiseTimeAkimbo',
        'quickDropTime': 'quickDropTimeAkimbo',
        'sprintInTime': 'sprintInTimeAkimbo',
        'sprintOutTime': 'sprintOutTimeAkimbo',
    }

    r_anims = {
        'idleAnim': pre + 'right_idle', 'emptyIdleAnim': pre + 'right_idle',
        'fireAnim': pre + 'right_fire', 'lastShotAnim': pre + 'right_fire',
        'reloadAnim': pre + 'right_reload', 'reloadAnimRight': pre + 'right_reload',
        'reloadEmptyAnim': pre + 'right_reload_empty',
        'raiseAnim': pre + 'pullout', 'emptyRaiseAnim': pre + 'pullout',
        'dropAnim': pre + 'putaway', 'emptyDropAnim': pre + 'putaway',
        'firstRaiseAnim': pre + 'first_raise',
        'altRaiseAnim': pre + 'pullout', 'altDropAnim': pre + 'putaway',
        'quickRaiseAnim': pre + 'pullout', 'quickDropAnim': pre + 'putaway',
        'sprintInAnim': pre + 'sprint_in', 'sprintLoopAnim': pre + 'sprint_loop',
        'sprintOutAnim': pre + 'sprint_out',
        'crawlInAnim': pre + 'idle_both', 'crawlForwardAnim': pre + 'idle_both',
        'crawlBackAnim': pre + 'idle_both', 'crawlRightAnim': pre + 'idle_both',
        'crawlLeftAnim': pre + 'idle_both', 'crawlOutAnim': pre + 'idle_both',
        'crawlEmptyInAnim': pre + 'idle_both', 'crawlEmptyForwardAnim': pre + 'idle_both',
        'crawlEmptyBackAnim': pre + 'idle_both', 'crawlEmptyRightAnim': pre + 'idle_both',
        'crawlEmptyLeftAnim': pre + 'idle_both', 'crawlEmptyOutAnim': pre + 'idle_both',
        'dtp_in': pre + 'idle_both', 'dtp_loop': pre + 'idle_both', 'dtp_out': pre + 'idle_both',
    }
    l_anims = {
        'idleAnimLeft': pre + 'left_idle', 'emptyIdleAnimLeft': pre + 'left_idle',
        'fireAnimLeft': pre + 'left_fire', 'lastShotAnimLeft': pre + 'left_fire',
        'reloadAnimLeft': pre + 'left_reload', 'reloadEmptyAnimLeft': pre + 'left_reload_empty',
        'raiseAnim': pre + 'pullout', 'emptyRaiseAnim': pre + 'pullout',
        'dropAnim': pre + 'putaway', 'emptyDropAnim': pre + 'putaway',
        'firstRaiseAnim': pre + 'first_raise',
        'altRaiseAnim': pre + 'pullout', 'altDropAnim': pre + 'putaway',
        'quickRaiseAnim': pre + 'pullout', 'quickDropAnim': pre + 'putaway',
        'sprintInAnim': pre + 'sprint_in', 'sprintLoopAnim': pre + 'sprint_loop',
        'sprintOutAnim': pre + 'sprint_out',
    }

    for wname, tpl_name, peer, gm, wm, amap in (
        (dw_weap, 'kard_dw_mp', lh_weap, view_dw, world_dw, r_anims),
        (lh_weap, 'kard_lh_mp', dw_weap, view_lh, world_lh, l_anims),
    ):
        tkv = read_wf(os.path.join(VANILLA, 'weapons', tpl_name))
        out_kv = []
        extra_dw_fields = dw.get('fields') or {}
        for k, v in tkv:
            if k in extra_dw_fields:
                v = str(extra_dw_fields[k])
            elif k == 'hipViewKickMinMagnitude':
                v = '0'
            elif k == 'flourishTime' and mw3.get('fireTimeAkimbo') not in (None, ''):
                v = str(mw3['fireTimeAkimbo'])
            elif k in aki_times and mw3.get(aki_times[k]) not in (None, ''):
                v = str(mw3[aki_times[k]])
            elif k in copy_from_main and k in main_d:
                v = main_d[k]
            elif k == 'sprintLoopTime' and mw3.get('sprintLoopTimeAkimbo') not in (None, ''):
                v = str(mw3['sprintLoopTimeAkimbo'])
            elif k == 'startAmmo':
                v = '8'
            elif k == 'maxAmmo':
                v = '16'
            elif k == 'aimDownSight':
                v = '0'
            elif k == 'dualWield':
                v = '1'
            elif k == 'DualWieldWeapon':
                v = peer
            elif k == 'gunModel':
                v = gm
            elif k == 'worldModel':
                v = wm
            elif k in amap:
                v = amap[k]
            out_kv.append((k, v))
        write_wf(os.path.join(raw, 'weapons', wname), out_kv)
        lines.append('weapon,%s' % wname)
        own.add(wname)
        log('dw weapon %s (peer=%s, fireTime=%s)' % (wname, peer, dict(out_kv).get('fireTime')))

    return dw['statstable_key'], '%s,,weapon_pistol,%s,%s_dw,,%s,%s_DESC,,,,,-1,secondary,,,,,' % (
        dw['statstable_key'], main_d['displayName'], base_name, main_d['hudIcon'], main_d['displayName']
    )
