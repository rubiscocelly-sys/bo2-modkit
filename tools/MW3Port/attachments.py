"""Weapon-side attachment assets for a ported MW3 gun, generated from the stock gun's (hk416):

  au_<gun>_*        copies of au_<stock>_* (grenade launcher left out): mounts moved (attach.json + world rule),
                    animation names mapped to the port's anims, laser / mms special first-raise removed,
                    fast mag = stock attachment stats only (no dual-mag model / flip reloads),
                    grip = MW3 foregrip model on the gun's tag_foregrip + the generated grip anims;
                    a gun without grip_* anims (default since 2026-11-18) gets neither: no model, plain anims
  sf_<gun>_mp, dualoptic_<gun>_mp   alias weapons = the port's weapon + the stock alias' differences
  weapon fields `attachments` / `attachmentUniques`, statstable column 8 (attachment list)

Used by build_mod.py (import, no CLI).
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
import iw5port as P  # noqa: E402
from qmath import qangle, qaxis, qmul, qnorm  # noqa: E402

VANILLA = os.path.join(P.TOOLS, 'WeaponForge', 'vanilla')


def rd(path):
    s = open(path, encoding='latin-1').read().split('\\')
    return list(zip(s[1::2], s[2::2]))


def fmt(v):
    if isinstance(v, float):
        if abs(v) < 5e-5:
            v = 0.0
        return ('%.4f' % v).rstrip('0').rstrip('.')
    return str(v)


def _angles_to_quat(pitch, yaw, roll):
    """BO2 (Pitch=Y, Yaw=Z, Roll=X) degrees -> COD quaternion (x, y, z, w)."""
    return qnorm(qmul(qaxis((0, 0, 1), yaw), qmul(qaxis((0, 1, 0), pitch), qaxis((1, 0, 0), roll))))


def _quat_to_angles(q):
    """COD quaternion (x, y, z, w) -> BO2 (Pitch=Y, Yaw=Z, Roll=X) degrees."""
    x, y, z, w = qnorm(q)
    sp = max(-1.0, min(1.0, -2.0 * (x * z - y * w)))
    pitch = math.degrees(math.asin(sp))
    if abs(sp) > 0.999999:
        yaw = math.degrees(math.atan2(-(2.0 * (x * y - z * w)), 1.0 - 2.0 * (x * x + z * z)))
        roll = 0.0
    else:
        yaw = math.degrees(math.atan2(2.0 * (x * y + z * w), 1.0 - 2.0 * (y * y + z * z)))
        roll = math.degrees(math.atan2(2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)))
    return tuple(0.0 if abs(a) < 5e-5 else a for a in (pitch, yaw, roll))


class AnimMap:
    """stock anim name -> port anim name (or '' = no override)"""

    def __init__(self, stock, port_prefix, have):
        self.stock = 'viewmodel_%s_' % ('svu_as' if stock == 'svu' else stock)
        self.pre = port_prefix
        self.have = set(have)
        self.has_grip = any(h.startswith('grip_') for h in self.have)

    def __call__(self, v):
        if not v.startswith(self.stock):
            return v
        r = v[len(self.stock):]
        tac = r.startswith('tactical_')
        if tac:
            r = r[len('tactical_'):]
        grip = r.startswith('grip_')
        if grip:
            r = r[5:]
        if 'd2p_' in r:
            if tac and 'tac_idle' in self.have:
                return self.pre + 'tac_idle'
            return ''
        if tac and r.startswith('crawl_'):
            n = 'tac_' + r
            return self.pre + (n if n in self.have else 'tac_idle')
        r = (r.replace('acog_ads_fire', 'ads_fire')
              .replace('rangefinder_ads_fire', 'ads_fire')
              .replace('mms_ads_fire', 'ads_fire')
              .replace('mms_last_shot', 'ads_fire'))
        if r == 'ads_fire' and 'ads_fire' not in self.have and 'fire_ads' in self.have:
            r = 'fire_ads'
        if r == 'first_raise':
            r = 'first_time_pullout' if 'first_time_pullout' in self.have else 'pullout'
        if r.startswith('fastmag'):
            r = 'reload_empty' if 'empty' in r else 'reload'
        if grip and r in ('ads_up', 'ads_down') and ('grip_' + r) not in self.have:
            grip = False                       # stock grip ADS == plain ADS unless gun has native grip ADS
        if grip and not self.has_grip:
            grip = False                       # gun ported without grip anims: grip uses the plain anims
        n = ('tac_' if tac else 'grip_' if grip else '') + r
        if n not in self.have:
            raise SystemExit('no port anim for %s (-> %s)' % (v, n))
        return self.pre + n


# MW3 silencer (2026-12-02). MW3 attaches its own suppressor model (attachment asset silencer /
# silencer02 / silencer03 -> viewmodel_silencer_01/02/03, root tag_silencer, origin = rear end)
# to the gun's tag_silencer bone with no offset and no hideTags. The old rule (stock BO2 silencer
# model + stock offset + (MW3 muzzle - stock muzzle)) kept the BO2 slide-over depth (AR 7.2 in,
# LMG 5.0, SMG 3.8 behind the muzzle): the can swallowed the front sight and barely reached the
# muzzle. Kind per gun read from the MW3 weapon files (attachment list / soundOverrides).
MW3_SIL_KIND = {
    **{g: '01' for g in ('acr', 'ak47', 'cm901', 'fad', 'm4', 'g36c', 'm16', 'mk14', 'scar', 'type95',
                         'm60', 'mg36', 'mk46', 'pecheneg', 'sa80',
                         'mp5', 'mp7', 'p90', 'pp90m1', 'ump45', 'pm9')},
    **{g: '02' for g in ('44magnum', 'mp412')},         # revolvers: MW3 can (MW3 itself has none on them)
    # user 2026-12-02: pistols / machine pistols keep the BO2 box silencer (t6_attach_pistol_silencer,
    # bore near the top of the box), see BOX_* below
    **{g: 'box' for g in ('fmg9', 'g18', 'mp9', 'skorpion', 'deserteagle', 'fnfiveseven', 'p99', 'usp45')},
    **{g: '03' for g in ('as50', 'barrett', 'dragunov', 'l96a1', 'msr', 'rsass',
                         'aa12', 'ksg', 'spas12', 'striker', 'usas12',
                         '1887')},       # 1887: no MW3 silencer; stock 870mcs au kept -> shotgun can
}
MW3_SIL_TIP_TAGS = ('tag_tip',)      # MW3 muzzle-brake bone (Barrett, AS50): hidden under the can
# BO2 box silencer (t6_attach_pistol_silencer_view: x 0..7.91, z -1.22..+0.58 around its origin; world model 0.88x).
# Stock Kard spacing: rear 0.44 in behind the muzzle, origin 0.07 above the bore -> box top = bore + 0.65.
# The top may rise at most BOX_SIGHT_MARGIN above the front sight (highest gun vertex within BOX_SIGHT_WIN
# behind the muzzle, |y| < 0.3); per gun: silencer_box_offset=(x, y, z) in tag_silencer space.
BOX_DX, BOX_DZ, BOX_TOP, BOX_SIGHT_WIN, BOX_SIGHT_MARGIN, BOX_WORLD_SCALE = -0.44, 0.07, 0.58, 3.0, 0.05, 0.88


def box_offset(m, world, cfg):
    """(x, y, z) of the box silencer origin in tag_silencer space, and the measured front-sight top above the bore"""
    gi = world['j_gun'].inv()
    t = gi * world['tag_silencer']
    x0, z0 = t.p[0], t.p[2]
    tops = [p[2] for p in (gi.apply(v) for v, _ in m['verts'])
            if x0 - BOX_SIGHT_WIN < p[0] < x0 + 0.2 and abs(p[1]) < 0.3]
    sight = (max(tops) - z0) if tops else None
    if cfg.get('silencer_box_offset'):
        return tuple(cfg['silencer_box_offset']), sight
    dz = BOX_DZ if sight is None else min(BOX_DZ, sight + BOX_SIGHT_MARGIN - BOX_TOP)
    # centre the box on the gun centreline (j_gun y=0): some MW3 tag_silencer bones sit off-axis
    # (fiveseven y +0.085, deserteagle -0.123), 2026-12-02 user saw the fiveseven box shifted left
    return (BOX_DX, -t.p[1], dz), sight


def mw3_silencer(cfg, gun_key):
    """-> dict(kind, view, world) or None (cfg mw3_silencer=False keeps the old BO2 silencer).
    cfg mw3_silencer='01'/'02'/'03' overrides the kind."""
    if cfg.get('mw3_silencer') is False:
        return None
    k = cfg.get('mw3_silencer') or MW3_SIL_KIND.get(gun_key)
    if not k:
        return None
    return dict(kind=k, view='t6_attach_silencer%s_mw3_view' % k, world='t6_attach_silencer%s_mw3_world' % k)


def world_offset(key, stock_au, view_new, cfg):
    """third-person mount on the MW3 world model (= view model shifted by cfg['world_shift'])"""
    sx = cfg['world_shift']
    vo = [float(stock_au.get('viewModelOffset' + k, 0) or 0) for k in 'XYZ']
    wo = [float(stock_au.get('worldModelOffset' + k, 0) or 0) for k in 'XYZ']
    base = key.split('+')[0]
    if base == 'silencer':
        # stock: world offset relative to the stock world muzzle
        return [cfg['mw3_world_flash'][i] + wo[i] - cfg['stock_world_flash'][i] for i in range(3)]
    if view_new is None:
        return None
    out = [view_new[i] + sx[i] for i in range(3)]
    if base in cfg['optic_keys']:
        # world / view optic models sit differently on their rail: keep the stock world-vs-view height step
        out[2] += (wo[2] - cfg['stock_world_rail']) - (vo[2] - cfg['stock_view_rail'])
    return out


def make(cfg, mounts, weapon_kv, have_anims, grip_models, port_mag):
    """-> (weapon kv (edited), {name: kv} alias weapons, {name: kv} au, attachment list for statstable)"""
    sg, gun = cfg['stock_gun'], cfg['gun']
    optic_tags = cfg.get('optic_tags') or {}
    m = P.read_xmodel_export(cfg['model'])
    world = {b: t for b, _, t in m['bones']}
    view_bones = set(world)
    wm_paths = cfg.get('world_models') or ()
    world_bones = ({b for b, _, _ in P.read_xmodel_export(wm_paths[0])['bones']}
                   if wm_paths and os.path.isfile(wm_paths[0]) else None)
    tag_inv = {}
    if optic_tags:
        gun_w = world['j_gun']
        for tag in set(optic_tags.values()):
            # Convert j_gun-space mount offsets (position + rotation) into the target bone's rest frame.
            tag_inv[tag] = (gun_w.inv() * world[tag]).inv()
    w_locs = {k: v for k, v in weapon_kv if k.startswith('loc') and v != ''}
    amap = AnimMap(sg, cfg['anim_prefix'], have_anims)
    auv = os.path.join(VANILLA, 'attachmentunique')
    aus = {}
    items = []
    skip = set(cfg.get('skip_atts', ('gl',)))
    for f in sorted(os.listdir(auv)):
        if not f.startswith('au_%s_' % sg):
            continue
        key = f[len('au_%s_' % sg):]
        if any(p in skip for p in key.split('+')):
            continue
        if key in ('reflex', 'mms') and key not in cfg['optic_keys']:
            continue
        src_path = os.path.join(auv, f)
        if key == 'is' and cfg.get('replace_is_with_reflex'):
            key = 'reflex'
            src_path = os.path.join(auv, 'au_lsat_reflex')
        items.append((key, src_path))
    if cfg.get('add_reflex') and not any(k == 'reflex' for k, _ in items):
        items.append(('reflex', os.path.join(auv, 'au_lsat_reflex')))
    if cfg.get('add_grip') and not any(k == 'grip' for k, _ in items):
        items.append(('grip', os.path.join(auv, 'au_%s_none' % sg)))
    for key, src_path in items:
        kv = rd(src_path)
        d = dict(kv)
        new = dict()
        if key == 'grip' and cfg.get('add_grip'):
            new['attachmentType'] = 'grip'
        att = d.get('attachmentType')
        base = key.split('+')[0]
        mt = mounts.get(key)
        if d.get('viewModel') or (base == 'grip' and grip_models is not None):
            if base == 'dualclip' or (cfg.get('no_laser_model') and base == 'steadyaim'):
                new.update(viewModel='', worldModel='', disableBaseWeaponClip='0',
                           viewModelTag='', worldModelTag='',
                           viewModelOffsetPitch='0', worldModelOffsetPitch='0')
                for k in 'XYZ':
                    new['viewModelOffset' + k] = '0'
                    new['worldModelOffset' + k] = '0'
                if cfg.get('no_laser_model') and base == 'steadyaim':
                    new.update(viewModelAdditional='', worldModelAdditional='',
                               viewFlashEffect='', worldFlashEffect='')
                    for k in 'XYZ':
                        new['viewModelAddOffset' + k] = '0'
                        new['worldModelAddOffset' + k] = '0'
            elif base == 'tacknife' and cfg.get('tacknife_model'):
                new.update(viewModel=cfg['tacknife_model'], worldModel='', viewModelTag='', worldModelTag='')
                for k in 'XYZ':
                    new['viewModelOffset' + k] = '0'
                    new['worldModelOffset' + k] = '0'
            elif base == 'silencer' and cfg.get('_mw3_sil'):
                # MW3 can on the MW3 tag_silencer (see MW3_SIL_KIND); no tag_silencer -> rear end on the muzzle
                ms = cfg['_mw3_sil']
                box = ms['kind'] == 'box'
                if not box:
                    new.update(viewModel=ms['view'], worldModel=ms['world'])
                for k in ('Pitch', 'Yaw', 'Roll'):
                    new['viewModelOffset' + k] = '0'
                    new['worldModelOffset' + k] = '0'
                sbone = cfg.get('silencer_bone')
                if box:
                    # stock BO2 box model kept; tag_silencer follows the gun's own barrel bone (FMG9 j_gun_child)
                    if 'tag_silencer' not in view_bones:
                        raise SystemExit('box silencer needs tag_silencer in the view model (%s)' % gun)
                    vo, sight = box_offset(m, world, cfg)
                    new['viewModelTag'] = 'tag_silencer'
                    print('[attachments] au_%s_%s: BO2 box on tag_silencer %s, box top %+.3f / front sight %s above bore'
                          % (gun, key, [round(v, 3) for v in vo], vo[2] + BOX_TOP,
                             '%+.3f' % sight if sight is not None else '?'))
                elif sbone:
                    # can on a moving barrel bone (MP412 break-top: j_reload), rear end on the rest muzzle
                    inv = (world['j_gun'].inv() * world[sbone]).inv()
                    vo = inv.apply((world['j_gun'].inv() * world['tag_flash']).p)
                    new['viewModelTag'] = sbone
                    if qangle(inv.q, (0.0, 0.0, 0.0, 1.0)) > 1e-4:
                        for k, ang in zip(('Pitch', 'Yaw', 'Roll'), _quat_to_angles(inv.q)):
                            new['viewModelOffset' + k] = fmt(ang)
                    print('[attachments] au_%s_%s: can on %s at %s' % (gun, key, sbone, [round(v, 3) for v in vo]))
                elif 'tag_silencer' in view_bones:
                    new['viewModelTag'] = 'tag_silencer'
                    vo = (0.0, 0.0, 0.0)
                else:
                    new['viewModelTag'] = ''
                    vo = (world['j_gun'].inv() * world['tag_flash']).p
                    print('[attachments] au_%s_%s: no tag_silencer -> can at tag_flash %s'
                          % (gun, key, [round(v, 3) for v in vo]))
                if box and world_bones is not None and 'tag_silencer' in world_bones:
                    new['worldModelTag'] = 'tag_silencer'
                    wo_ = (vo[0] * BOX_WORLD_SCALE, vo[1], vo[2] * BOX_WORLD_SCALE)   # y = centreline fix, not box size
                elif not box and not sbone and world_bones is not None and 'tag_silencer' in world_bones:
                    new['worldModelTag'] = 'tag_silencer'
                    wo_ = (0.0, 0.0, 0.0)
                elif sbone:
                    new['worldModelTag'] = ''
                    wo_ = tuple((world['j_gun'].inv() * world['tag_flash']).p[i] + cfg['world_shift'][i]
                                for i in range(3))
                else:
                    new['worldModelTag'] = ''
                    wo_ = tuple(vo[i] + cfg['world_shift'][i] for i in range(3)) if new['viewModelTag'] == '' \
                        else tuple((world['j_gun'].inv() * world['tag_silencer']).p[i] + cfg['world_shift'][i]
                                   for i in range(3))
                for i, k in enumerate('XYZ'):
                    new['viewModelOffset' + k] = fmt(vo[i])
                    new['worldModelOffset' + k] = fmt(wo_[i])
                # MW3 attachments carry no hideTags; the stock BO2 ones name BO2 bones (tag_sights on
                # ballista would hide the MW3 iron sight). Only the MW3 brake bone (Barrett/AS50 tag_tip).
                hide = list(cfg.get('silencer_hide_tags',
                                    [t for t in MW3_SIL_TIP_TAGS if t in view_bones]))
                new['hideTags'] = '\n'.join(hide)
            elif cfg.get('clear_sniper_gadgets') and base in ('swayreduc', 'vzoom'):
                new.update(viewModel='', worldModel='')
                for k in 'XYZ':
                    new['viewModelOffset' + k] = '0'
                    new['worldModelOffset' + k] = '0'
            elif (base == 'grip' or key == 'grip+sf') and grip_models is None:
                # no grip anims for this gun (rule 2026-11-18) -> no grip model either: stats only
                new.update(viewModel='', worldModel='')
                for k in 'XYZ':
                    new['viewModelOffset' + k] = '0'
                    new['worldModelOffset' + k] = '0'
            elif base == 'grip' or (key == 'grip+sf'):
                new.update(viewModel=grip_models['view'], worldModel=grip_models['world'])
                for i, k in enumerate('XYZ'):
                    new['viewModelOffset' + k] = fmt(grip_models['view_offset'][i])
                    new['worldModelOffset' + k] = fmt(grip_models['world_offset'][i])
            else:
                vn = mt['new']
                tag = optic_tags.get(base)
                if tag:
                    voff = tag_inv[tag].apply(vn)
                    new['viewModelTag'] = tag
                    if qangle(tag_inv[tag].q, (0.0, 0.0, 0.0, 1.0)) > 1e-4:
                        p0, y0, r0 = [float(d.get('viewModelOffset' + k, 0) or 0)
                                      for k in ('Pitch', 'Yaw', 'Roll')]
                        q_off = qnorm(qmul(tag_inv[tag].q, _angles_to_quat(p0, y0, r0)))
                        for k, ang in zip(('Pitch', 'Yaw', 'Roll'), _quat_to_angles(q_off)):
                            new['viewModelOffset' + k] = fmt(ang)
                else:
                    voff = vn
                    vtag = d.get('viewModelTag', '')
                    if vtag and vtag not in view_bones:
                        new['viewModelTag'] = ''
                        print('[attachments] au_%s_%s: viewModelTag %s not in model -> cleared' % (gun, key, vtag))
                for i, k in enumerate('XYZ'):
                    new['viewModelOffset' + k] = fmt(voff[i])
                wn = world_offset(key, d, vn, cfg)
                for i, k in enumerate('XYZ'):
                    new['worldModelOffset' + k] = fmt(wn[i])
                wtag = d.get('worldModelTag', '')
                if wtag and world_bones is not None and wtag not in world_bones:
                    new['worldModelTag'] = ''
                    print('[attachments] au_%s_%s: worldModelTag %s not in world model -> cleared' % (gun, key, wtag))
                if d.get('viewModelAdditional'):
                    sv = [float(d.get('viewModelOffset' + k, 0) or 0) for k in 'XYZ']
                    sa = [float(d.get('viewModelAddOffset' + k, 0) or 0) for k in 'XYZ']
                    for i, k in enumerate('XYZ'):
                        new['viewModelAddOffset' + k] = fmt(voff[i] + sa[i] - sv[i])
                if d.get('worldModelAdditional'):
                    sw = [float(d.get('worldModelOffset' + k, 0) or 0) for k in 'XYZ']
                    swa = [float(d.get('worldModelAddOffset' + k, 0) or 0) for k in 'XYZ']
                    for i, k in enumerate('XYZ'):
                        new['worldModelAddOffset' + k] = fmt(wn[i] + swa[i] - sw[i])
        # every stock au carries altDropAnim=putaway (GL switch). When a fire-select attachment is combined with
        # another one, that value wins over au_*_sf's select_fire_in and the fire-mode switch plays the putaway
        # (AK-47, user 2026-11-20) -> point it at select_fire_in on every au that is not a select-fire/dual-optic au
        if (d.get('altDropAnim', '').endswith('_putaway') and 'sf' not in key.split('+') and base != 'dualoptic'
                and cfg.get('sf_anim_fix', True)
                and os.path.isfile(os.path.join(VANILLA, 'attachmentunique', 'au_%s_sf' % sg))):
            new['altDropAnim'] = amap('viewmodel_%s_select_fire_in' % sg)
        if base in ('steadyaim', 'mms'):
            new.update(firstRaiseAnim='', firstRaiseTime='0')        # no special first raise
        if base == 'tacknife':
            new['firstRaiseTime'] = '0'                              # keep base weapon's MW3 firstRaiseTime
            if 'tac_reload_empty' in have_anims:
                new['reloadEmptyAnim'] = cfg['anim_prefix'] + 'tac_reload_empty'
        if base == 'dualclip':
            for k in ('reloadAnim', 'reloadEmptyAnim', 'reloadQuickAnim', 'reloadQuickEmptyAnim',
                      'reloadStartAnim', 'reloadEndAnim'):
                if d.get(k):
                    if d[k].endswith(('_fastmag_in', '_fastmag_loop', '_fastmag_out')):
                        new[k] = cfg['anim_prefix'] + cfg['anims'][k]
                    else:
                        new[k] = amap(d[k].replace('fastmag_empty_quick', 'fastmag_empty')
                                      .replace('fastmag_quick', 'fastmag'))
        if cfg.get('hide_rail_without_optic') and base not in cfg['optic_keys']:
            tags = [t for t in new.get('hideTags', d.get('hideTags', '')).split('\n') if t]
            if 'tag_rail' not in tags:
                tags.append('tag_rail')
            new['hideTags'] = '\n'.join(tags)
        if cfg.get('rear_sight_lift'):
            tags = [t for t in new.get('hideTags', d.get('hideTags', '')).split('\n') if t]
            if 'tag_sights_on' in tags and 'tag_sight_rear' not in tags:
                tags.append('tag_sight_rear')
                new['hideTags'] = '\n'.join(tags)
        if cfg.get('scope_hide_tags'):
            stags = cfg['scope_hide_tags'] if isinstance(cfg['scope_hide_tags'], (list, tuple)) else [cfg['scope_hide_tags']]
            tags = [t for t in new.get('hideTags', d.get('hideTags', '')).split('\n') if t and t != 'tag_sights']
            if base in ('acog', 'ir', 'reflex'):
                for st in stags:
                    if st not in tags:
                        tags.append(st)
            else:
                tags = [t for t in tags if t not in stags]
            new['hideTags'] = '\n'.join(tags)
        new.update(w_locs)
        out = []
        for k, v in kv:
            if k in new:
                v = new[k]
            elif isinstance(v, str) and (v.startswith(amap.stock) or (
                    key == 'reflex' and (cfg.get('replace_is_with_reflex') or cfg.get('add_reflex'))
                    and v.startswith('viewmodel_lsat_'))):
                if key == 'reflex' and v.startswith('viewmodel_lsat_'):
                    v = amap.stock + v[len('viewmodel_lsat_'):]
                v = amap(v)
            elif k == 'altWeapon' and v:
                v = v.replace('_%s_' % sg, '_%s_' % gun)
            out.append((k, v))
        aus['au_%s_%s' % (gun, key)] = out
    # weapon lists
    w = dict(weapon_kv)
    skip_w = set(cfg.get('skip_weapon_atts', skip))
    atts = [a for a in w['attachments'].split('\n') if a and a not in skip_w
            and not (a in ('reflex', 'mms') and a not in cfg['optic_keys'])]
    if cfg.get('replace_is_with_reflex'):
        atts = ['reflex' if a == 'is' else a for a in atts]
    if cfg.get('add_reflex') and 'reflex' not in atts:
        atts.insert(0, 'reflex')
    # reflex_att: per-class reflex attachment asset (like stock reflex_pistol); the au stays au_<gun>_reflex
    # because the au name follows attachmentType. build_mod writes the asset (reflex_variant()).
    ra = cfg.get('reflex_att')
    if ra:
        atts = [ra if a == 'reflex' else a for a in atts]
    if cfg.get('add_grip') and 'grip' not in atts:
        atts.append('grip')
    uniq = [u.replace('au_%s_' % sg, 'au_%s_' % gun) for u in w['attachmentUniques'].split('\n') if u]
    if cfg.get('replace_is_with_reflex'):
        uniq = [('au_%s_reflex' % gun) if u == ('au_%s_is' % gun) else u for u in uniq]
    if cfg.get('add_reflex') and ('au_%s_reflex' % gun) not in uniq:
        uniq.insert(0, 'au_%s_reflex' % gun)
    if cfg.get('add_grip') and ('au_%s_grip' % gun) not in uniq:
        uniq.append('au_%s_grip' % gun)
    uniq = [u for u in uniq if u in aus]
    missing = set(aus) - set(uniq)
    if missing:
        raise SystemExit('au not listed by the stock weapon: %s' % sorted(missing))
    wkv = [(k, '\n'.join(atts) if k == 'attachments' else '\n'.join(uniq) if k == 'attachmentUniques' else v)
           for k, v in weapon_kv]
    # alias weapons: port weapon + the stock alias' differences
    stock = dict(rd(os.path.join(VANILLA, 'weapons', '%s_mp' % sg)))
    aliases = {}
    for pre in ('sf', 'dualoptic'):
        if not os.path.isfile(os.path.join(VANILLA, 'weapons', '%s_%s_mp' % (pre, sg))):
            continue                  # e.g. MP7 has no dualoptic alias weapon
        al = dict(rd(os.path.join(VANILLA, 'weapons', '%s_%s_mp' % (pre, sg))))
        kv = []
        for k, v in wkv:
            if pre == 'dualoptic' and k in ('altDropAnim', 'altRaiseAnim'):
                # port weapon may carry weapon-level select-fire alt anims (AK-47); the dual-optic alias keeps the stock ones
                v = amap(al[k]) if al[k].startswith('viewmodel_%s_' % sg) else al[k]
            elif al.get(k) != stock.get(k):
                v = al[k]
                if v.startswith('viewmodel_%s_' % sg):
                    v = amap(v)
                elif k == 'altWeapon':
                    v = '%s_mp' % gun
            kv.append((k, v))
        if pre == 'sf' and cfg.get('sf_override'):
            # per-gun fire-mode override (MK14 semi -> full auto, Type 95 burst -> full auto), applied after the stock hk416 delta
            ov = cfg['sf_override']
            kv = [(k, ov.get(k, v)) for k, v in kv]
        aliases['%s_%s_mp' % (pre, gun)] = kv
    statstable_atts = ' '.join(('reflex' if a == 'is' and cfg.get('replace_is_with_reflex') else a)
                               for a in cfg['stock_statstable_atts'].split() if a not in skip_w)
    if cfg.get('add_reflex') and 'reflex' not in statstable_atts.split():
        statstable_atts = ('reflex ' + statstable_atts).strip()
    if cfg.get('add_grip') and 'grip' not in statstable_atts.split():
        statstable_atts = (statstable_atts + ' grip').strip()
    if ra:   # stock statstable lists the variant name too (reflex_pistol, acog_sniper)
        statstable_atts = ' '.join(ra if a == 'reflex' else a for a in statstable_atts.split())
    return wkv, aliases, aus, statstable_atts


# Sniper reflex (2026-11-26). CG ADS FOV (t6mp 0x797eb0): fov stays at the hip value until
# adsFrac > 1 - zoomInFrac, then lerps to adsZoomFov; at adsFrac == 1 it is adsZoomFov.
# zoomInFrac = attachment +0x44 if it differs from the default attachment, else the weapon's
# (0x613f90). Stock 'reflex' has 0 -> a sniper base (adsZoomInFrac 0, scope hides the snap)
# keeps 65 for the whole ADS-in and snaps to 50 at the end. Fix = own variant with the 'is'
# fracs, the way stock pistols use reflex_pistol (adsZoomInFrac 0.9).
REFLEX_VARIANTS = {
    'reflex_sniper': {'adsZoomInFrac': '0.5', 'adsZoomOutFrac': '0.4'},
}


def reflex_variant(name):
    """(kv list) the stock reflex attachment with the variant's overrides."""
    ov = REFLEX_VARIANTS[name]
    kv = rd(os.path.join(VANILLA, 'attachment', 'reflex'))
    assert dict(kv).get('attachmentType') == 'reflex'
    return [(k, ov.get(k, v)) for k, v in kv]
