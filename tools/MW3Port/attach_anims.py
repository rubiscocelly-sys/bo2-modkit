"""Attachment animations + view-model mount offsets for a ported MW3 gun.

  python -I attach_anims.py --gun acr      -> work\\<gun>\\attach.json  (actions, MW3-native, + mounts)

1. Mounts (j_gun space) of the BO2 attachment models on the MW3 gun, from the stock gun's au offsets:
     optics   + OPTIC_SHIFT (x: right-hand grip of the two guns, z: top-rail height)
     silencer + (muzzle of the MW3 gun - muzzle of the stock gun)
     laser / grip: explicit (cfg)
2. Optic ADS: for every stock optic ADS anim (torso only) the end pose is moved so the optic sits exactly
   where the stock optic sits in front of the camera (same sight picture as BO2):
       torso_new_end = torso_stock_end * tw_stock * mount_stock * mount_new^-1 * (C * tw_mw3)^-1
   The time curve is the MW3 iron-sight ADS curve, morphed: torso(f) = torso_iron(f) * (E_iron^-1 E_new)^s(f).
   Written back as MW3-native tag_ads (pack_anims turns it into BO2 tag_torso again).
3. Stock-only anims with hand motion (select fire, dual-optic flip): bo2_only.transfer(hand_delta=True).
4. Grip variants of every hip anim: the left hand is moved from the MW3 idle handguard hold onto the MW3
   foregrip hold (MW3 mg36 grip idle: left wrist + fingers relative to tag_foregrip), with weight 1 near the
   idle hold, fading to 0 when the hand leaves (reloads), then two-bone IK.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
import xanim  # noqa: E402
import bo2rig  # noqa: E402
import bo2_only as B  # noqa: E402
from qmath import T, qnorm, qslerp, qmul, qconj, vlen, vsub  # noqa: E402

STOCK = os.path.join(P.TOOLS, 'AnimForge', 'stock', 'xanim')
VANILLA = os.path.join(P.TOOLS, 'WeaponForge', 'vanilla')
DUMP = P.MW3_ROOT

GUNS = {
    'acr': dict(
        stock_gun='hk416',
        stock_model=B.GUNS['acr']['stock_model'],
        mw3_flash=(23.696, 0.0, -0.091), stock_flash=(22.677, -0.002, 2.43),
        optic_shift=(0.75, 0.0, -2.23),     # right wrist x: hk416 -3.81 / ACR -3.06; top rail z: 3.96 / 1.73
        laser=(11.5, -1.456, -0.03),         # right side of the ACR handguard (hk416: 11.898, -1.266, 2.432)
        grip_model=os.path.join(DUMP, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
        grip_src=dict(model=os.path.join(DUMP, r'model_export\viewmodel_mg36_lod0.xmodel_export'),
                      anim=os.path.join(DUMP, r'xanim\viewmodel_mg36_grip_idle')),
        optics={'reflex': 'reflex', 'acog': 'acog', 'holo': 'eotech', 'rangefinder': 'rangefinder',
                'mms': 'mms', 'dualoptic': ('rmr_top', 'rmr_bottom')},
        transfer=['select_fire_in', 'select_fire_out', 'rmr_alt_raise_up', 'rmr_alt_raise_down'],
        grip=['idle', 'fire', 'ads_fire', 'reload', 'reload_empty', 'pullout', 'putaway', 'first_time_pullout',
              'pullout_quick', 'putaway_quick', 'sprint_in', 'sprint_loop', 'sprint_out',
              'crawl_in', 'crawl_forward', 'crawl_back', 'crawl_left', 'crawl_right', 'crawl_out',
              'select_fire_in', 'select_fire_out'],
        grip_fade=(1.5, 4.0),               # left wrist distance (in) from the idle hold: full grip .. none
        # ACR is the one exception (tested 2026-11-18). New guns: only list `grip` if the MW3 gun has its own
        # grip anims (MW3: LMGs / shotguns); otherwise grip=[] and no grip_src -> plain anims for the grip.
    ),
}



# =====================================================================================
# 任务 D 草稿 4/6 —— attach_anims.GUNS['mp7']（配件挂点 + 瞄具开镜动画）
# 合并方式：把下面这一段加进
#   _modtools\MW3Port\attach_anims.py 的 GUNS 字典
# 握把规则（用户 2026-11-18 定）：MW3 MP7 没有握把动作 -> grip=[]、不写 grip_src /
#   grip_model / grip_fade / grip_view；握把配件只保留 BO2 数值、不显示模型、用无握把动画。
#   没有 dualoptic：optics 映射不含 dualoptic，transfer 不含 rmr_alt_*。
# 实测过程见 REPORT_D §4。
# =====================================================================================

GUNS['mp7'] = dict(
    stock_gun='mp7',

    # BO2 原版 MP7 的第一人称枪模（任务 C 导出的 GLB，bo2rig.Rig 直接吃）
    stock_model=os.path.join(P.TOOLS, 'AnimForge', 'stock', 'model_export', 't6_wpn_smg_mp7_view_lod0.glb'),

    # --- 枪口（j_gun 空间，英寸）-------------------------------------------------------
    # MW3 viewmodel_mp7_iw5_lod0.xmodel_export 的 tag_flash = (13.0983, 0.0, 0.4074)
    # BO2 t6_wpn_smg_mp7_view_lod0.glb       的 tag_flash = (13.0983, 0.0, 0.4074)
    # 两个数完全相等 -> 消音器挂点 = 原版 au_mp7_silencer 的 viewModelOffset 原样不动。
    mw3_flash=(13.0983, 0.0, 0.4074),
    stock_flash=(13.0983, 0.0, 0.4074),

    # --- 瞄具平移（x 按两枪右手腕、z 按上导轨）-----------------------------------------
    # 右手腕（j_gun 空间 x，待机第 0 帧，自己 FK 出来的）：
    #   BO2 viewmodel_mp7_idle: (-3.7248, -0.8900, -2.8807)
    #   MW3 viewmodel_mp7_idle: (-3.7240, -0.6699, -2.5334)   <- x 差 0.0008
    # 上导轨顶（网格实测，x∈[-3,2]、|y|<1.5、z>0 的最高点）：
    #   BO2 = 3.400，MW3 = 3.390  -> 差 -0.010
    # 两项都 <=0.01 英寸，比测量本身的分辨率还小；而且两支枪的模型锚点差全是 0
    # （tag_flash / j_reload / tag_brass / tag_grip_on-j_grip 逐项相减 = 0.0000），
    # 说明 MW3 MP7 和 BO2 MP7 的第一人称模型在 j_gun 空间是同一套坐标。
    # 所以瞄具挂点原样沿用 BO2 的 au_mp7_* viewModelOffset，不再平移。
    # 注：ACR 的 optic_shift=(0.75,0,-2.23) 是因为 ACR 的上导轨在 j_gun 空间里确实
    #     比 hk416 低 2.23 英寸；MP7 没有这个差异，不能照抄一个非零值。
    optic_shift=(0.0, 0.0, 0.0),

    # --- 激光（DBAL）---------------------------------------------------------------
    # BO2 au_mp7_steadyaim 的 viewModelOffset = (6.462, -0.914, 0.425)，挂在同一支枪上；
    # 模型坐标一致（见上），所以直接用这个值。
    laser=(6.462, -0.914, 0.425),

    # --- 瞄具：BO2 MP7 的 au 只有 reflex / holo / mms / rangefinder（没有 acog，
    #     也没有 dualoptic）。值 = BO2 原版动画名前缀。
    optics={'reflex': 'reflex', 'holo': 'eotech',
            'rangefinder': 'rangefinder', 'mms': 'mms'},

    # --- 从原版迁移的手部动作动画：只切射击模式两个。
    #     BO2 MP7 没有 dualoptic_mp7_mp（REPORT_B §7.2），所以没有 rmr_alt_raise_*。
    transfer=['select_fire_in', 'select_fire_out'],

    # --- 握把：MW3 MP7 没有握把动作 -> 不做握把变体（不显示模型、用无握把动画）。
    #     所以不写 grip_src / grip_model / grip_fade。
    grip=[],
)


# -------------------------------------------------------------------------------------
# 这个草稿跑之前，attach_anims.py 必须改 1 处（见 REPORT_D §7-B），另有 1 处确认不用改：
#   A. 不用改 STOCK：2026-11-18 已经把 BO2 的 66 个 viewmodel_mp7_*（含 idle、
#      reflex/holo/mms/rangefinder 的 ads_up/down、select_fire_in/out）复制到
#      _modtools\AnimForge\stock\xanim，GLB 也在 AnimForge\stock\model_export。
#   B. main() 里这三行是无条件执行的：
#         gun = P.read_xmodel_export(GUN_MODEL[args.gun])
#         fg_acr = P.local_rest(gun['bones'])['tag_foregrip'][1]
#         ...
#         mo['_grip'] = dict(offset=list(fg_acr.p), q=list(fg_acr.q), model=cfg['grip_model'])
#      MP7 的 GUN_MODEL 没有条目、MW3 MP7 模型也没有 tag_foregrip -> KeyError。
#      改法：把 fg_acr 那两行挪进 if cfg.get('grip'): 里，mo['_grip'] 也只在
#      cfg.get('grip') 时写。ACR 的行为不变。
#   C. 什么都不用改的：mounts() 会为 au_mp7 的每个带模型配件找到规则
#      （dualclip/dualclip+grip 跳过；grip/grip+sf -> None；silencer -> 枪口差 0；
#       steadyaim -> laser），已按 BO2 原版 15 个 au 逐个数过。
#
# 预期输出（python -I attach_anims.py --gun mp7）：
#   mount mp7_holo        t6_attach_optic_holo_view   stock [-0.416,0,2.616] -> 同一个值
#   mount mp7_mms         t6_attach_optic_mms_view    ...
#   mount mp7_reflex      t6_attach_optic_reflex_view ...
#   mount mp7_rangefinder t6_attach_optic_rangefinder_view ...
#   mount mp7_silencer    t6_attach_smg_silencer1_view stock [9.32,0,0.407] -> 同一个值
#   mount mp7_steadyaim   t6_attach_dbal_view          -> [6.462,-0.914,0.425]
#   grip: no grip anims (grip attachment uses the plain anims)
#   transfer select_fire_in / select_fire_out  over-reach 应为 0.000
#   共 10 个动作进 attach.json：4 个瞄具 x ads_up/ads_down + 2 个 select_fire
# -------------------------------------------------------------------------------------


import smg_guns  # noqa: E402
smg_guns.add('attach_anims', GUNS)


def tq(qp):
    return T(tuple(qp[0]), tuple(qp[1]))


def tl(t):
    return [list(t.q), list(t.p)]


def rd_wf(p):
    s = open(p, encoding='latin-1').read().split('\\')
    return dict(zip(s[1::2], s[2::2]))


def vec(d, pre):
    return tuple(float(d.get(pre + k, 0) or 0) for k in 'XYZ')


def qpow_(q, t):
    return qslerp((0.0, 0.0, 0.0, 1.0), q, t)


def tpow(t, s):
    """fraction s of a rigid transform (slerp rotation, lerp translation)"""
    return T(qnorm(qpow_(t.q, s)), tuple(v * s for v in t.p))


def mounts(cfg):
    """{au name (stock): (view offset (x,y,z), roll)} for the MW3 gun"""
    sg = cfg['stock_gun']
    out = {}
    for f in sorted(os.listdir(os.path.join(VANILLA, 'attachmentunique'))):
        if not f.startswith('au_%s_' % sg):
            continue
        d = rd_wf(os.path.join(VANILLA, 'attachmentunique', f))
        att = d.get('attachmentType')
        key = f[len('au_%s_' % sg):]
        base = key.split('+')[0]
        o = vec(d, 'viewModelOffset')
        if not d.get('viewModel'):
            continue
        if base in cfg['optics'] or base in ('swayreduc', 'vzoom') or (base in ('acog', 'holo', 'rangefinder') and att == 'grip'):
            ex_key = 'vzoom' if key == 'ir+vzoom' else base
            ex = (cfg.get('optic_extra') or {}).get(ex_key, (0.0, 0.0, 0.0))
            n = tuple(a + b + c for a, b, c in zip(o, cfg['optic_shift'], ex))
        elif base == 'silencer':
            n = tuple(a + m - s for a, m, s in zip(o, cfg['mw3_flash'], cfg['stock_flash']))
        elif base == 'steadyaim':
            n = cfg['laser']
        elif base in ('grip',) or key == 'grip+sf':
            n = None          # MW3 foregrip model at the gun's own tag_foregrip
        elif base in ('dualclip', 'gl', 'tacknife') or 'tacknife' in key.split('+') or att == 'gl' or (not cfg['optics'] and base in ('reflex', 'mms', 'acog', 'holo', 'rangefinder', 'ir', 'dualoptic')):
            continue
        else:
            raise SystemExit('no mount rule for %s' % f)
        out[key] = dict(stock=o, new=n, roll=float(d.get('viewModelOffsetRoll', 0) or 0), model=d['viewModel'])
    if (cfg.get('replace_is_with_reflex') or cfg.get('add_reflex')) and 'reflex' not in out:
        d = rd_wf(os.path.join(VANILLA, 'attachmentunique', 'au_lsat_reflex'))
        o = vec(d, 'viewModelOffset')
        ex = (cfg.get('optic_extra') or {}).get('reflex', (0.0, 0.0, 0.0))
        n = tuple(a + b + c for a, b, c in zip(o, cfg['optic_shift'], ex))
        out['reflex'] = dict(stock=o, new=n, roll=float(d.get('viewModelOffsetRoll', 0) or 0), model=d['viewModel'])
    return out


def fk(order, parent, local):
    w = {}
    for b in order:
        p = parent[b]
        w[b] = (w[p] * local[b]) if p else local[b]
    return w


def frame_locals(A, order, f):
    return {b: tq(A['bones'][b][f]) for b in order}


def _anim_gun(sg):
    return 'svu_as' if sg == 'svu' else sg


def optic_ads(S, acts, cfg, mount_stock, mount_new, stock_anim_name, stock_gun_override=None):
    """MW3-native 'ads' action (tag_ads track) for one stock optic ADS anim"""
    sg = _anim_gun(stock_gun_override or cfg['stock_gun'])
    order = S['order']
    R = tq(S['rest']['tag_torso'])
    HIP = tq(S['ads_hip'])
    idle = frame_locals(acts['idle'], order, 0)
    C = R.inv() * HIP * idle['tag_torso']
    tw_new = C * idle['tag_weapon']
    st_idle = xanim.read(os.path.join(STOCK, 'viewmodel_%s_idle' % sg))
    tw_st = T((0, 0, 0, 1), st_idle.trans['tag_weapon'][0])
    K = tw_st * T(p=mount_stock) * T(p=mount_new).inv() * tw_new.inv()
    sa = xanim.read(os.path.join(STOCK, 'viewmodel_%s_%s' % (sg, stock_anim_name)))
    up = 'ads_up' in stock_anim_name
    qs_ = sa.quats.get('tag_torso') or [(0.0, 0.0, 0.0, 1.0)] * len(sa.trans['tag_torso'])   # MP7: translation-only track
    tq_ = [T(qnorm(q), p) for q, p in zip(qs_, sa.trans['tag_torso'])]
    E_stock = tq_[-1] if up else tq_[0]
    E_new = E_stock * K
    iron = acts['ads_up' if up else 'ads_down']
    nfr = iron['frames'] + 1
    torso_iron = [tq(iron['bones']['tag_ads'][f]) * HIP.inv() * R for f in range(nfr)]
    E_iron = torso_iron[-1] if up else torso_iron[0]
    hip_p = R.p
    span = vlen(vsub(E_iron.p, hip_p)) or 1.0
    D = E_iron.inv() * E_new
    bones = {b: list(iron['bones'][b]) for b in order}
    trk = []
    for f in range(nfr):
        s = min(1.0, vlen(vsub(torso_iron[f].p, hip_p)) / span)
        torso = torso_iron[f] * tpow(D, s)
        trk.append(tl(torso * R.inv() * HIP))
    bones['tag_ads'] = trk
    return dict(fps=iron['fps'], frames=iron['frames'], looped=False, kind='ads', notes=[],
                src_bones=['(optic %s)' % stock_anim_name], bones=bones), E_new


def grip_hold(cfg, S):
    """left wrist (j_gun space, relative to tag_foregrip) + left finger locals from the MW3 mg36 grip idle"""
    vh = P.read_xmodel_export(os.path.join(DUMP, r'model_export\viewmodel_base_viewhands_lod0.xmodel_export'))
    L = P.local_rest(vh['bones'])
    g = P.read_xmodel_export(cfg['grip_src']['model'])
    fg = P.local_rest(g['bones'])['tag_foregrip'][1]
    a = P.load_iw5_anim(cfg['grip_src']['anim'])
    order, parent = S['order'], S['parent']
    loc = {}
    for b in order:
        q = a.quats.get(b)
        t = a.trans.get(b)
        r = tq(S['rest'][b])
        loc[b] = T(q[0] if q else r.q, t[0] if t else r.p)
    w = fk(order, parent, loc)
    rel = fg.inv() * (w['tag_weapon'].inv() * w['j_wrist_le'])     # j_gun == tag_weapon (identity)
    fingers = {b: loc[b] for b in B.FINGERS if b.endswith(('_le', '_le_0', '_le_1', '_le_2', '_le_3')) and b in loc}
    return rel, fingers


def grip_variant(A, S, idle_loc, target_gun, fingers, fade):
    order, parent = S['order'], S['parent']
    wi = fk(order, parent, idle_loc)
    Lidle = wi['j_gun'].inv() * wi['j_wrist_le']
    Corr = Lidle.inv() * target_gun
    nfr = A['frames'] + 1
    out = {b: [] for b in order}
    wmin = 1.0
    for f in range(nfr):
        loc = frame_locals(A, order, f)
        w = fk(order, parent, loc)
        Lg = w['j_gun'].inv() * w['j_wrist_le']
        d = vlen(vsub(Lg.p, Lidle.p))
        a, b = fade
        x = min(1.0, max(0.0, (b - d) / (b - a)))
        wgt = x * x * (3 - 2 * x)
        wmin = min(wmin, wgt)
        if wgt > 0:
            Wt = w['j_gun'] * Lg * tpow(Corr, wgt)
            pole = w['j_elbow_le'].p
            B.solve_arm(loc, 'le', w['tag_torso'], loc['j_shoulder_le'], Wt, pole, idle_loc, wi)
            for fb, ft in fingers.items():
                loc[fb] = T(qnorm(qslerp(loc[fb].q, ft.q, wgt)), loc[fb].p)
        for bn in order:
            out[bn].append(tl(loc[bn]))
    return dict(A, bones=out, src_bones=['(grip variant)']), wmin


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    args = ap.parse_args()
    cfg = GUNS[args.gun]
    work = os.path.join(HERE, 'work', args.gun)
    S = json.load(open(os.path.join(work, 'scene.json')))
    acts = dict(S['actions'])
    acts.update(json.load(open(os.path.join(work, 'bo2_only.json')))['actions'])
    if os.path.isfile(os.path.join(work, 'edited.json')):       # user edits win
        acts.update(json.load(open(os.path.join(work, 'edited.json')))['actions'])
    order = S['order']
    idle_loc = frame_locals(acts['idle'], order, 0)
    M = mounts(cfg)
    new = {}
    # --- optic ADS
    ends = {}
    for au, anims in cfg['optics'].items():
        anims = anims if isinstance(anims, tuple) else (anims,)
        mt = M[au]
        for an in anims:
            for ud in ('ads_up', 'ads_down'):
                nm = '%s_%s' % (an, ud)
                sg_ov = None
                if not os.path.isfile(os.path.join(STOCK, 'viewmodel_%s_%s' % (_anim_gun(cfg['stock_gun']), nm))):
                    if au == 'reflex' and (cfg.get('replace_is_with_reflex') or cfg.get('add_reflex')) and os.path.isfile(os.path.join(STOCK, 'viewmodel_lsat_%s' % nm)):
                        sg_ov = 'lsat'
                    else:
                        continue
                a, E = optic_ads(S, acts, cfg, mt['stock'], mt['new'], nm, stock_gun_override=sg_ov)
                new[nm] = a
                ends[nm] = [round(v, 3) for v in E.p]
    # --- stock-only anims with hand motion
    if cfg.get('transfer'):
        rig = bo2rig.Rig(cfg['stock_model'])
        st_idle = xanim.read(os.path.join(STOCK, 'viewmodel_%s_idle' % _anim_gun(cfg['stock_gun'])))
        # sf_ref: the fire-selector side decides the BO2 reference gun (selector on the right: an94)
        sfr = cfg.get('sf_ref')
        sf_rig = bo2rig.Rig(sfr['model']) if sfr else None
        sf_idle = xanim.read(os.path.join(STOCK, 'viewmodel_%s_idle' % sfr['gun'])) if sfr else None
        for n in cfg['transfer']:
            use_sf = bool(sfr) and n.startswith('select_fire')
            sg_ = sfr['gun'] if use_sf else _anim_gun(cfg['stock_gun'])
            a = xanim.read(os.path.join(STOCK, 'viewmodel_%s_%s' % (sg_, n)))
            bones, reach = B.transfer(n, a, sf_idle if use_sf else st_idle, sf_rig if use_sf else rig, S, idle_loc,
                                      hand_delta=True)
            new[n] = dict(fps=a.fps, frames=a.frames, looped=a.looped, kind='hip', notes=list(a.notes),
                          src_bones=['(from %s %s)' % (sg_, n)], bones=bones)
            print('transfer %-20s frames %3d  over-reach %.3f' % (n, a.frames, reach))
    acts.update(new)
    # --- grip variants (only when cfg['grip'] lists anims; rule since 2026-11-18: a gun whose MW3 original has
    #     no grip anims gets none -> the grip attachment plays the plain anims, see attachments.AnimMap).
    #     LMGs with native MW3 grip_* anims have grip=[] (already loaded) and set grip_model for the foregrip mount.
    fg_acr = None
    gp = None
    if cfg.get('grip') or cfg.get('grip_model'):
        gun_path = cfg.get('model') or GUN_MODEL[args.gun]
        gun = P.read_xmodel_export(gun_path)
        fg_acr = P.local_rest(gun['bones'])['tag_foregrip'][1]
        gp = list(cfg['grip_offset']) if cfg.get('grip_offset') else list(fg_acr.p)
    if cfg.get('grip'):
        rel, fingers = grip_hold(cfg, S)
        target = fg_acr * rel
        print('grip: tag_foregrip %s, left wrist target %s (idle hold %s)'
              % ([round(v, 3) for v in fg_acr.p], [round(v, 2) for v in target.p],
                 [round(v, 2) for v in (fk(order, S['parent'], idle_loc)['j_gun'].inv()
                                        * fk(order, S['parent'], idle_loc)['j_wrist_le']).p]))
        for n in cfg['grip']:
            g, wmin = grip_variant(acts[n], S, idle_loc, target, fingers, cfg['grip_fade'])
            new['grip_' + n] = g
            print('grip_%-22s frames %3d  min weight %.2f' % (n, g['frames'], wmin))
    elif cfg.get('grip_model'):
        print('grip: native MW3 grip anims + foregrip mount at %s' % [round(v, 3) for v in gp])
    else:
        print('grip: no grip anims (grip attachment uses the plain anims)')
    mo = {k: dict(v, new=list(v['new']) if v['new'] else None, stock=list(v['stock'])) for k, v in M.items()}
    if fg_acr is not None:
        mo['_grip'] = dict(offset=gp, q=list(fg_acr.q), model=cfg['grip_model'])
    json.dump(dict(gun=args.gun, actions=new, mounts=mo, optic_ends=ends),
              open(os.path.join(work, 'attach.json'), 'w'), separators=(',', ':'))
    for k, v in sorted(mo.items()):
        if not k.startswith('_'):
            print('mount %-20s %-34s stock %s -> %s' % (k, v['model'], v['stock'], v['new']))
    print('optic ADS ends (BO2 torso):', ends)
    print('wrote', os.path.join(work, 'attach.json'), len(new), 'actions')


GUN_MODEL = {'acr': os.path.join(P.MW3_ROOT, r'acr\model_export\viewmodel_remington_acr_iw5_lod0.xmodel_export')}

if __name__ == '__main__':
    main()
