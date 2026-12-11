#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""shoulder_b.py -- 离线评估「收窄肩宽 + 缩短手臂」对第三人称左手握枪的影响。

做法
----
原版骨架（templates/c_usa_mp_seal6_assault_fb_lod0.gltf）+ 原版第三人称 xanim。
引擎规则（见 CharForge 的 adjust_skeleton / pose_anim.py）：
  * 骨骼局部旋转 = 动画里的绝对值；
  * 骨骼局部位移 = 模型自己的 XModel.trans + 动画位移轨（偏移量）。
本脚本不写 XModel，只在内存里改 glTF 节点的 local translation 再 FK。

参数
----
delta : 肩宽收窄总量（英寸），左右各 delta/2。实现为把左右
        j_shoulder_{le,ri} 的局部平移（= 锁骨段 j_clavicle -> j_shoulder）
        沿各自锁骨方向缩短 delta/2，于是左右肩关节各向中心移动 delta/2。
kL/kR : 左/右整条手臂（上臂 j_elbow + 前臂 j_wrist 的局部平移）长度缩放。
        骨骼旋转仍是原版动画的绝对值，所以只改长度、不改姿势方向。

度量
----
在 tag_weapon_right 的局部坐标系里量：
  * 手腕 j_wrist_le；
  * 掌心近似点（定义见 palm_offset()）。
相对「原版骨架 + 原版动画」的偏差 e = (p - tag)_modified - (p - tag)_stock。
tag 局部轴（证据见 barrel_evidence()）：
  X = 枪管向 muzzle 的方向；Y = 模型左侧；Z = 上。
  e_x = 沿枪管分量；e_y/e_z = 垂直枪管的侧向/上下分量；
  perp = sqrt(e_y^2 + e_z^2) = 垂直枪管总偏差。

因为骨骼旋转与参数无关，e 对 (delta, kL, kR) 是仿射的：
  e = delta*A + (kL-1)*B + (1-kR)*C
所以每帧只 FK 一次，网格搜索时只做线性组合（并用直接 FK 自检）。

用法
----
  python -I -B shoulder_b.py selftest        # 自检：原版=0、delta=4 侧向、解析 vs 直接 FK
  python -I -B shoulder_b.py run            # 分组统计 + 网格搜索 + 推荐参数
  python -I -B shoulder_b.py all            # 额外扫描全部 1018 个动画（推荐参数下）
"""
import sys, os, math, json, argparse, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths
CHAR = os.path.join(paths.TOOLS, 'CharForge')
sys.path.insert(0, CHAR)
sys.path.insert(0, os.path.join(CHAR, 'research'))
from charforge import (Skeleton, quat_mat, mmul, mvec, sub, add, mul, dot,
                       length, norm, transpose)
from pose_anim import parse_any

STOCK = os.path.join(CHAR, 'templates', 'c_usa_mp_seal6_assault_fb_lod0.gltf')
ANIMDIR = os.path.join(CHAR, 'work', '_stock_xanim', 'player')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')

TAG = 'tag_weapon_right'
LW, RW = 'j_wrist_le', 'j_wrist_ri'
SHL, SHR = 'j_shoulder_le', 'j_shoulder_ri'
CLL, CLR = 'j_clavicle_le', 'j_clavicle_ri'
SP4 = 'j_spine4'

# ---------------------------------------------------------------- animation groups
# 依据 common_mp 的 mp/playeranim.script：default（步枪）playerAnimType 的
# idle / walk / run / sprint / fireweapon / reload 实际会播放的动画。
GROUPS = {
    # idle 只放 playeranim.script 里 default（步枪）真正会播的：
    #   pb_stand_alert / pb_crouch_alert。
    # pb_hold_idle 是 playerAnimType hold（claymore/trophy 等手持装备）的 pose，
    # pb_rifle_*_flare_loop 是 flare 事件，不是持枪待机，已排除。
    'stand_idle': ['pb_stand_alert'],
    'crouch_idle': ['pb_crouch_alert'],
    'stand_ads': ['pb_stand_ads'],
    'crouch_ads': ['pb_crouch_ads'],
    'walk': ['pb_stand_shoot_walk_forward', 'pb_stand_shoot_walk_back',
             'pb_stand_shoot_walk_left', 'pb_stand_shoot_walk_right'],
    'crouch_walk': ['pb_crouch_shoot_run_forward', 'pb_crouch_shoot_run_back',
                    'pb_crouch_shoot_run_left', 'pb_crouch_shoot_run_right'],
    'run': ['pb_combatrun_forward_loop', 'pb_combatrun_back_loop',
            'pb_combatrun_left_loop', 'pb_combatrun_right_loop'],
    'crouch_run': ['pb_crouch_run_forward', 'pb_crouch_run_back',
                   'pb_crouch_run_left', 'pb_crouch_run_right'],
    'fire': ['pt_stand_shoot', 'pt_stand_shoot_ads',
             'pt_stand_shoot_auto', 'pt_stand_shoot_auto_ads',
             'pt_crouch_shoot', 'pt_crouch_shoot_ads',
             'pt_crouch_shoot_auto', 'pt_crouch_shoot_auto_ads',
             'pt_prone_shoot', 'pt_prone_ads_shoot',
             'pt_rifle_fire', 'pt_rifle_fire_ads', 'pt_rifle_fire_prone'],
    'reload': ['pt_reload_stand_rifle', 'pt_reload_crouch_rifle', 'pt_reload_prone_auto',
               'pt_reload_stand_auto', 'pt_reload_crouchwalk',
               'pt_rifle_stand_reload_handleclip', 'pt_rifle_stand_reload_rearclip',
               'pt_rifle_stand_reload_gl',
               'pt_rifle_crouch_reload_handleclip', 'pt_rifle_crouch_reload_rearclip',
               'pt_rifle_crouch_reload_gl',
               'pt_rifle_prone_reload_handleclip', 'pt_rifle_prone_reload_rearclip',
               'pt_rifle_prone_reload_gl'],
    'sprint': ['pb_sprint', 'pb_smg_sprint', 'pb_lmg_sprint'],
    # 趴下瞄准 = 双手持枪；爬行是另一回事（左手在拉身体，不一定在护木上），分开统计
    'prone': ['pb_prone_aim', 'pb_prone_aim_ads'],
    'prone_crawl': ['pb_prone_crawl'],
}
# 最常见、网格搜索的约束组：持枪站立/蹲、ADS、走动
COMMON = ['stand_idle', 'crouch_idle', 'stand_ads', 'crouch_ads', 'walk', 'crouch_walk']
GROUP_CN = {
    'stand_idle': '站立待机', 'crouch_idle': '蹲姿待机',
    'stand_ads': '站立ADS', 'crouch_ads': '蹲姿ADS',
    'walk': '站立走动', 'crouch_walk': '蹲姿走动',
    'run': '跑步', 'crouch_run': '蹲姿跑动', 'fire': '开火',
    'reload': '换弹(pt)', 'sprint': '冲刺', 'prone': '趴下瞄准', 'prone_crawl': '趴下爬行',
}

DELTAS = [round(x * 0.5, 3) for x in range(0, 13)]           # 0..6 step 0.5
KS = [round(0.75 + 0.025 * i, 4) for i in range(11)]          # 0.75..1.0 step 0.025
TARGET_SHOULDER = 9.5861       # skel_compare.csv 的参考角色骨架（多角色共用同一骨架）
TARGET_ARM = 17.3214
STOCK_SHOULDER = 15.4505
STOCK_ARM = 21.9271
TARGET_DELTA = STOCK_SHOULDER - TARGET_SHOULDER   # 5.8644
TARGET_K = TARGET_ARM / STOCK_ARM                 # 0.7900


# ---------------------------------------------------------------- math helpers
def pct(sorted_vals, q):
    """Linear-interpolated percentile, q in 0..1."""
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return sorted_vals[0]
    p = (n - 1) * q
    lo = int(math.floor(p))
    hi = min(lo + 1, n - 1)
    f = p - lo
    return sorted_vals[lo] * (1.0 - f) + sorted_vals[hi] * f


def describe(vals):
    """vals -> (n, median, p95, max, mean)."""
    s = sorted(vals)
    n = len(s)
    if not n:
        return (0, 0.0, 0.0, 0.0, 0.0)
    return (n, pct(s, 0.5), pct(s, 0.95), s[-1], sum(s) / n)


# ---------------------------------------------------------------- rig
class Rig:
    def __init__(self):
        self.sk = Skeleton(STOCK)
        self.g = self.sk.g
        self.nodes = self.g['nodes']
        self.names = [n.get('name') for n in self.nodes]
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get('children', []):
                self.parent[c] = i
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.base_t = {n: tuple(self.nodes[i].get('translation', (0.0, 0.0, 0.0)))
                       for i, n in enumerate(self.names)}
        self.bind_q = {n: tuple(self.nodes[i].get('rotation', (0.0, 0.0, 0.0, 1.0)))
                       for i, n in enumerate(self.names)}
        # 掌心近似点：腕关节到三根近节指骨（index/mid/pinky 的 _1）中点的 1/2 处。
        # 理由：_1 是掌指关节（握枪时贴着手枪握把/护木的那一排），取腕-指根中点即掌心。
        wl = self.sk.J(LW)
        kn = mul(add(add(self.sk.J('j_index_le_1'), self.sk.J('j_mid_le_1')),
                     self.sk.J('j_pinky_le_1')), 1.0 / 3.0)
        palm = add(wl, mul(sub(kn, wl), 0.5))
        Rwl = self.sk.world[self.idx[LW]][0]
        self.t_palm = mvec(transpose(Rwl), sub(palm, wl))
        self.palm_bind = palm
        # 需要 FK 的节点：tag / 左腕 / 胸口 的祖先链（含自身）
        self.need = set()
        for nm in (TAG, LW, RW, SP4, SHL, SHR, CLL, CLR):
            i = self.idx[nm]
            while True:
                self.need.add(i)
                if i not in self.parent:
                    break
                i = self.parent[i]

    # ---- local translation sets -------------------------------------------------
    def modified_translations(self, delta, kL, kR):
        """Return {name: local translation} with the parameterised skeleton."""
        t = dict(self.base_t)
        for side, k, sh in (('le', kL, SHL), ('ri', kR, SHR)):
            # 锁骨段缩短 delta/2（沿骨骼方向，朝锁骨根 = 身体中心）
            v = t[sh]
            lv = length(v)
            if lv > 1e-9:
                t[sh] = mul(v, max(0.05, lv - 0.5 * delta) / lv)
            # 上臂 + 前臂按 k 缩放
            for b in ('j_elbow_' + side, 'j_wrist_' + side):
                t[b] = mul(t[b], k)
        return t

    # ---- FK ---------------------------------------------------------------------
    def world(self, a, fr, trans=None):
        """World (R, t) for the needed bones. Rotations: anim absolute local quats;
        translations: model local translation + anim translation offset (engine rule)."""
        trans = trans or self.base_t
        out = {}

        def rec(i):
            if i in out:
                return out[i]
            n = self.nodes[i]
            nm = self.names[i]
            q = self.bind_q[nm] if nm in self.bind_q else (0.0, 0.0, 0.0, 1.0)
            tl = trans.get(nm, (0.0, 0.0, 0.0))
            if a is not None and nm != 'tag_origin' and nm in a.bones:
                qs = a.quats.get(nm)
                if qs and qs[fr] is not None:
                    q = qs[fr]
                ts = a.trans.get(nm)
                if ts and ts[fr] is not None:
                    tl = add(tl, ts[fr])
            R = quat_mat(q)
            if i in self.parent:
                PR, Pt = rec(self.parent[i])
                R, tl = mmul(PR, R), add(mvec(PR, tl), Pt)
            out[i] = (R, tuple(tl))
            return out[i]

        for i in self.need:
            rec(i)
        return {self.names[i]: out[i] for i in self.need}

    # ---- per-frame affine coefficients -----------------------------------------
    def coeffs(self, a, fr):
        W = self.world(a, fr)
        Rtag, ttag = W[TAG]
        Rwl, twl = W[LW]
        Rwr, twr = W[RW]
        Rsp, tsp = W[SP4]
        Rt = transpose(Rtag)
        Rs = transpose(Rsp)
        nL = norm(sub(W[CLL][1], W[SHL][1]))   # 左锁骨：肩关节 -> 锁骨根（向内）
        nR = norm(sub(W[CLR][1], W[SHR][1]))   # 右锁骨：肩关节 -> 锁骨根（向内）
        AL = sub(twl, W[SHL][1])               # 左整臂（肩->腕）
        AR = sub(twr, W[SHR][1])               # 右整臂（肩->腕）
        xL, xR = mvec(Rt, nL), mvec(Rt, nR)
        A = tuple(0.5 * (xL[k] - xR[k]) for k in range(3))
        B = mvec(Rt, AL)
        C = mvec(Rt, AR)
        g = mvec(Rs, nR)
        G = tuple(0.5 * x for x in g)
        H = mvec(Rs, AR)
        # 原版（未参数化）绝对位置，仅用于展示/核对
        palm = add(twl, mvec(Rwl, self.t_palm))
        rel_w = mvec(Rt, sub(twl, ttag))
        rel_p = mvec(Rt, sub(palm, ttag))
        return A, B, C, G, H, rel_w, rel_p

    # ---- direct measurement (not the affine shortcut) ---------------------------
    def measure(self, a, fr, delta, kL, kR, palm=False):
        """Direct FK with a parameterised skeleton. Returns e (3) in tag frame and
        the gun shift in chest frame (3)."""
        trans = self.modified_translations(delta, kL, kR)
        W = self.world(a, fr, trans)
        Rtag, ttag = W[TAG]
        Rwl, twl = W[LW]
        Rsp, tsp = W[SP4]
        p = add(twl, mvec(Rwl, self.t_palm)) if palm else twl
        e = mvec(transpose(Rtag), sub(p, ttag))
        # stock
        W0 = self.world(a, fr, self.base_t)
        Rtag0, ttag0 = W0[TAG]
        Rwl0, twl0 = W0[LW]
        p0 = add(twl0, mvec(Rwl0, self.t_palm)) if palm else twl0
        e0 = mvec(transpose(Rtag0), sub(p0, ttag0))
        de = sub(e, e0)
        dchest = mvec(transpose(W0[SP4][0]),
                      sub(W[TAG][1], W0[TAG][1]))
        return de, dchest


# ---------------------------------------------------------------- load frames
class Frame:
    __slots__ = ('group', 'anim', 'fr', 'A', 'B', 'C', 'G', 'H', 'relw', 'relp')

    def __init__(self, group, anim, fr, A, B, C, G, H, relw, relp):
        self.group, self.anim, self.fr = group, anim, fr
        self.A, self.B, self.C, self.G, self.H = A, B, C, G, H
        self.relw, self.relp = relw, relp


def parse(name):
    path = os.path.join(ANIMDIR, name)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    return parse_any(open(path, 'rb').read())


def collect(rig, groups, verbose=True):
    """Parse every anim in the groups and store per-frame affine coefficients."""
    frames = []
    warnings = []
    for g, names in groups.items():
        for nm in names:
            try:
                a = parse(nm)
            except FileNotFoundError:
                warnings.append('missing anim: ' + nm)
                print('  !! missing', nm)
                continue
            # 自检：上臂/前臂/肩骨上不应有非零位移轨（否则「按 k 缩放」会破坏线性假设）
            for b in ('j_shoulder_le', 'j_shoulder_ri', 'j_elbow_le', 'j_elbow_ri',
                      'j_wrist_le', 'j_wrist_ri'):
                ts = a.trans.get(b)
                if not ts:
                    continue
                m = 0.0
                for v in ts:
                    if v is not None:
                        m = max(m, max(abs(x) for x in v))
                if m > 0.5:
                    warnings.append('%s: %s has translation track max %.2f in' % (nm, b, m))
            for fr in range(a.frames + 1):
                A, B, C, G, H, rw, rp = rig.coeffs(a, fr)
                frames.append(Frame(g, nm, fr, A, B, C, G, H, rw, rp))
            if verbose:
                print('  %-34s %-14s frames=%4d bones=%3d' % (nm, g, a.frames + 1, len(a.bones)))
    return frames, warnings


# ---------------------------------------------------------------- evaluation
def e_perp(f, d, kL, kR):
    lx = kL - 1.0
    rk = 1.0 - kR
    ex = d * f.A[0] + lx * f.B[0] + rk * f.C[0]
    ey = d * f.A[1] + lx * f.B[1] + rk * f.C[1]
    ez = d * f.A[2] + lx * f.B[2] + rk * f.C[2]
    return ex, ey, ez


def gun_shift(f, d, kR):
    rk = kR - 1.0
    return tuple(d * f.G[k] + rk * f.H[k] for k in range(3))


def group_gather(frames):
    by = {}
    for f in frames:
        by.setdefault(f.group, []).append(f)
    return by


def stats_for(frames, d, kL, kR):
    """Per-group stats for one parameter set."""
    by = group_gather(frames)
    out = {}
    for g, fl in by.items():
        perp, side, up, along = [], [], [], []
        for f in fl:
            ex, ey, ez = e_perp(f, d, kL, kR)
            perp.append(math.hypot(ey, ez))
            side.append(ey)
            up.append(ez)
            along.append(ex)
        out[g] = {
            'n': len(perp),
            'perp_med': describe(perp)[1], 'perp_p95': describe(perp)[2],
            'perp_max': describe(perp)[3], 'perp_mean': describe(perp)[4],
            'side_med': describe(side)[1], 'side_p95': describe([abs(x) for x in side])[2],
            'up_med': describe(up)[1], 'up_p95': describe([abs(x) for x in up])[2],
            'along_med': describe(along)[1],
            'along_p95': describe([abs(x) for x in along])[2],
            'along_max': describe([abs(x) for x in along])[3],
        }
    return out


def gun_stats(frames, d, kR):
    rear, side, up, dist = [], [], [], []
    for f in frames:
        s = gun_shift(f, d, kR)
        # j_spine4 骨骼局部轴：X = 沿脊柱向上，Y = 胸口前方，Z = 左右。
        # （bind 姿势里 j_spine4 的局部 Y 就是世界 +X = 角色前方，已核对。）
        rear.append(-s[1])          # -前方分量 > 0 = 枪朝胸口后移
        up.append(s[0])
        side.append(s[2])
        dist.append(length(s))
    return {
        'rear_med': describe(rear)[1], 'rear_p95': describe(rear)[2],
        'rear_max': describe(rear)[3], 'rear_mean': describe(rear)[4],
        'side_p95': describe([abs(x) for x in side])[2],
        'up_p95': describe([abs(x) for x in up])[2],
        'dist_med': describe(dist)[1], 'dist_p95': describe(dist)[2],
        'dist_max': describe(dist)[3],
    }


def grid_search(frames, constraint):
    by = group_gather(frames)
    common = {g: [(f.A, f.B, f.C) for f in by[g]] for g in constraint}
    rows = []
    t0 = time.time()
    for d in DELTAS:
        for kL in KS:
            lx = kL - 1.0
            for kR in KS:
                rk = 1.0 - kR
                p95s = {}
                worst = 0.0
                for g, fl in common.items():
                    vals = []
                    ap = vals.append
                    for A, B, C in fl:
                        ey = d * A[1] + lx * B[1] + rk * C[1]
                        ez = d * A[2] + lx * B[2] + rk * C[2]
                        ap(math.hypot(ey, ez))
                    p = describe(vals)[2]
                    p95s[g] = p
                    if p > worst:
                        worst = p
                rows.append({'d': d, 'kL': kL, 'kR': kR, 'worst': worst,
                             'p95': p95s})
        print('  delta=%.2f done (%.1fs)' % (d, time.time() - t0), flush=True)
    return rows


def best_at(rows, d, thr=1e9):
    cand = [r for r in rows if abs(r['d'] - d) < 1e-9 and r['worst'] <= thr]
    if not cand:
        cand = [r for r in rows if abs(r['d'] - d) < 1e-9]
    # tie-break: 尽量少缩短手臂（k 大），其次少后移枪（kR 大）
    return min(cand, key=lambda r: (round(r['worst'], 4), -r['kL'], -r['kR']))


def fmt_row(r):
    return ('d=%.2f kL=%.3f kR=%.3f worstP95=%.2f' % (r['d'], r['kL'], r['kR'], r['worst']))


# ---------------------------------------------------------------- barrel evidence
def barrel_evidence(rig, anim='pb_stand_alert', fr=0, wpn_ff=None):
    print('\n=== 枪管轴证据 ===')
    a = parse(anim)
    W = rig.world(a, fr)
    Rtag = W[TAG][0]
    # 模型 bind 前方 = 世界 +X（conv_point: MMD 前方 -Z -> COD +X）。所选动画不含转身，
    # 且 tag_origin 是 identity，所以世界 +X 就是角色前方。
    fwd = (1.0, 0.0, 0.0)
    print('%s frame %d: tag_weapon_right 的世界坐标轴（tag 局部 -> 世界）' % (anim, fr))
    for k, nm in enumerate('XYZ'):
        ax = (Rtag[0][k], Rtag[1][k], Rtag[2][k])
        print('  局部 %s -> 世界 (%.3f, %.3f, %.3f)  ·角色前方(+X)=%.3f  ·世界上=%.3f'
              % (nm, ax[0], ax[1], ax[2], dot(ax, fwd), ax[1]))
    print('  角色前方 = 世界 +X = (1.000, 0.000, 0.000)（模型 bind 前方；所选动画不含转身）')
    # 左手在枪管方向上的位置
    twl, twr = W[LW][1], W[RW][1]
    d = sub(twl, twr)
    print('  右腕->左腕 = (%.2f, %.2f, %.2f) in，在 tag 局部 = (%.2f, %.2f, %.2f)'
          % (d[0], d[1], d[2],
             *mvec(transpose(Rtag), d)))
    print('  => 左腕（护木手）在枪管 +X 方向的前方，所以 +X 指向 muzzle。')
    if wpn_ff:
        try:
            sys.path.insert(0, CHAR)
            import t6ff
            import t6xmodel as X
            z = t6ff.unpack(open(wpn_ff, 'rb').read(), os.path.basename(wpn_ff)[:-3])
            z = z[0] if isinstance(z, tuple) else z
            for nm in ('t6_wpn_ar_hk416_world', 't6_wpn_ar_hk416_view'):
                try:
                    h, f = X.find_xmodel(z, nm)
                except KeyError:
                    continue
                mn, mx = f['mins'], f['maxs']
                print('  %s: X %.2f..%.2f (ext %.2f)  Y %.2f..%.2f (ext %.2f)  Z %.2f..%.2f (ext %.2f)'
                      % (nm, mn[0], mx[0], mx[0] - mn[0], mn[1], mx[1], mx[1] - mn[1],
                         mn[2], mx[2], mx[2] - mn[2]))
        except Exception as e:
            print('  (weapon bounds unavailable: %s)' % e)


# ---------------------------------------------------------------- selftest
def selftest(rig, wpn_ff=None):
    print('=== 自检 1：原版参数（delta=0, kL=kR=1）偏差 ==')
    names = ['pb_stand_alert', 'pb_crouch_alert', 'pb_stand_ads', 'pb_crouch_ads',
             'pb_stand_shoot_walk_forward', 'pb_combatrun_forward_loop', 'pb_sprint',
             'pt_stand_shoot', 'pt_reload_stand_rifle', 'pb_prone_aim']
    worst = 0.0
    for nm in names:
        a = parse(nm)
        m = 0.0
        for fr in range(a.frames + 1):
            de, _ = rig.measure(a, fr, 0.0, 1.0, 1.0)
            m = max(m, length(de))
        worst = max(worst, m)
        print('  %-32s frames=%4d  max|dev| = %.9f in' % (nm, a.frames + 1, m))
    print('  ==> 全局 max|dev| = %.9f in' % worst)

    print('\n=== 自检 2：delta=4, kL=kR=1（只收窄肩 4 英寸） ===')
    for nm in ['pb_stand_alert', 'pb_crouch_alert', 'pb_stand_ads']:
        a = parse(nm)
        fr = 0
        de, dc = rig.measure(a, fr, 4.0, 1.0, 1.0)
        print('  %-24s f0: e=(%+.3f, %+.3f, %+.3f)  |e|=%.3f  侧向=%+.3f  上下=%+.3f  垂直总=%.3f in'
              % (nm, de[0], de[1], de[2], length(de), de[1], de[2], math.hypot(de[1], de[2])))
        vals, lens, sides = [], [], []
        for k in range(a.frames + 1):
            d2, _ = rig.measure(a, k, 4.0, 1.0, 1.0)
            vals.append(math.hypot(d2[1], d2[2]))
            lens.append(length(d2))
            sides.append(abs(d2[1]))
        st, sl, ss = describe(vals), describe(lens), describe(sides)
        print('  %-24s 全动画: |e| p95 %.3f (中位 %.3f)  侧向|.| p95 %.3f  垂直总 p95 %.3f max %.3f in'
              % (nm, sl[2], sl[1], ss[2], st[2], st[3]))

    print('\n=== 自检 3：解析式 vs 直接 FK（随机组合） ===')
    combos = [(0.0, 1.0, 1.0), (4.0, 1.0, 1.0), (2.5, 0.85, 0.925),
              (5.86, TARGET_K, TARGET_K), (6.0, 0.75, 1.0), (3.0, 0.75, 0.85)]
    mx = 0.0
    for nm in ['pb_stand_alert', 'pb_crouch_ads', 'pb_stand_shoot_walk_left',
               'pb_sprint', 'pt_rifle_stand_reload_handleclip', 'pb_prone_aim']:
        a = parse(nm)
        for fr in sorted({0, a.frames // 3, (2 * a.frames) // 3, a.frames}):
            A, B, C, G, H, _, _ = rig.coeffs(a, fr)
            for d, kL, kR in combos:
                de, dc = rig.measure(a, fr, d, kL, kR)
                ex = d * A[0] + (kL - 1) * B[0] + (1 - kR) * C[0]
                ey = d * A[1] + (kL - 1) * B[1] + (1 - kR) * C[1]
                ez = d * A[2] + (kL - 1) * B[2] + (1 - kR) * C[2]
                err = max(abs(de[0] - ex), abs(de[1] - ey), abs(de[2] - ez))
                mx = max(mx, err)
    print('  解析式与直接 FK 的最大分量差 = %.3e in' % mx)

    barrel_evidence(rig, 'pb_stand_alert', 0, wpn_ff)


# ---------------------------------------------------------------- main run
def run(rig, args):
    t0 = time.time()
    print('=== 载入动画（%d 组，%d 个文件） ===' % (len(GROUPS), sum(len(v) for v in GROUPS.values())))
    frames, warnings = collect(rig, GROUPS)
    print('  共 %d 帧，%.1fs' % (len(frames), time.time() - t0))
    if warnings:
        print('  warnings:')
        for w in warnings:
            print('   -', w)
    by = group_gather(frames)

    # ---- baseline: stock ----
    st0 = stats_for(frames, 0.0, 1.0, 1.0)
    print('\n=== 原版骨架（delta=0, kL=kR=1）各组垂直偏差（应为 0） ===')
    for g in GROUPS:
        s = st0[g]
        print('  %-12s n=%5d  perp 中位 %.6f p95 %.6f max %.6f'
              % (GROUP_CN[g], s['n'], s['perp_med'], s['perp_p95'], s['perp_max']))

    # ---- delta=4, k=1 reproduction ----
    st4 = stats_for(frames, 4.0, 1.0, 1.0)
    print('\n=== delta=4, kL=kR=1：各组垂直偏差（侧向主导） ===')
    print('  %-10s %6s %8s %8s %8s | %8s %8s' % ('组', 'n', '中位', 'p95', 'max', '侧向p95', '上下p95'))
    for g in GROUPS:
        s = st4[g]
        print('  %-10s %6d %8.3f %8.3f %8.3f | %8.3f %8.3f'
              % (GROUP_CN[g], s['n'], s['perp_med'], s['perp_p95'], s['perp_max'],
                 s['side_p95'], s['up_p95']))

    # ---- grid（两套约束：常见组 / 全部组） ----
    print('\n=== 网格搜索 delta 0..6 (0.5), kL/kR 0.75..1.0 (0.025) ===')
    rows = grid_search(frames, COMMON)
    print('  [全部 13 组再搜一遍]')
    rows_all = grid_search(frames, list(GROUPS))
    # 持枪姿势：排除换弹（左手离开护木去拿弹匣）、爬行（左手拉身体）、冲刺
    # （单手持枪/枪压低，左手本来就不在护木上）。这些组的"相对枪的偏差"不是有效判据。
    holding_groups = [g for g in GROUPS if g not in ('reload', 'sprint', 'prone_crawl')]
    print('  [持枪姿势 %d 组再搜一遍]' % len(holding_groups))
    rows_hold = grid_search(frames, holding_groups)

    # csv
    os.makedirs(OUT, exist_ok=True)
    for nm, rr, gs in (('grid.csv', rows, COMMON), ('grid_all.csv', rows_all, list(GROUPS)),
                       ('grid_hold.csv', rows_hold, holding_groups)):
        path = os.path.join(OUT, nm)
        with open(path, 'w', encoding='utf-8') as fh:
            hdr = ['delta', 'kL', 'kR', 'worst_p95'] + ['p95_' + g for g in gs]
            fh.write(','.join(hdr) + '\n')
            for r in rr:
                fh.write('%.3f,%.3f,%.3f,%.4f' % (r['d'], r['kL'], r['kR'], r['worst'])
                         + ''.join(',%.4f' % r['p95'][g] for g in gs) + '\n')
        print('  ->', path)

    # best per delta
    print('\n=== 每个 delta 的最优 kL/kR（目标：常见组 worst p95 最小） ===')
    print('  %5s %7s %7s %10s | %8s %8s %8s %8s %8s %8s'
          % ('delta', 'kL', 'kR', 'worstP95', '站立', '蹲', '站ADS', '蹲ADS', '走动', '蹲走'))
    best_by_d = {}
    for d in DELTAS:
        r = min([x for x in rows if abs(x['d'] - d) < 1e-9],
                key=lambda x: (round(x['worst'], 4), -x['kL'], -x['kR']))
        best_by_d[d] = r
        print('  %5.2f %7.3f %7.3f %10.3f | %8.3f %8.3f %8.3f %8.3f %8.3f %8.3f'
              % (d, r['kL'], r['kR'], r['worst'],
                 *[r['p95'][g] for g in COMMON]))

    # 固定成目标模型的臂长比（kL=kR=0.790）时的常见组误差，便于和「最优 k」对照
    print('\n=== 固定 kL=kR=%.3f（目标模型 17.32/21.93）时的常见组 p95 ===' % TARGET_K)
    print('  %5s %8s %8s %8s %8s %8s %8s' % ('delta', '站立', '蹲', '站ADS', '蹲ADS', '走动', '蹲走'))
    for d in DELTAS:
        p95s = {g: describe([math.hypot(*e_perp(f, d, TARGET_K, TARGET_K)[1:])
                             for f in by[g]])[2] for g in COMMON}
        print('  %5.2f %8.3f %8.3f %8.3f %8.3f %8.3f %8.3f'
              % (d, *[p95s[g] for g in COMMON]))

    def threshold_table(rr, groups, label):
        print('\n=== 阈值（%s）：每组 p95 都 <= 阈值 时，delta 最大能到多少 ===' % label)
        oc = {}
        for thr in (1.0, 1.5, 2.0):
            ok = [r for r in rr if r['worst'] <= thr + 1e-12]
            if not ok:
                print('  <= %.2f in: 无解' % thr)
                continue
            dmax = max(r['d'] for r in ok)
            r = min([x for x in ok if abs(x['d'] - dmax) < 1e-9],
                    key=lambda x: (round(x['worst'], 4), -x['kL'], -x['kR']))
            oc[thr] = r
            print('  <= %.2f in: delta_max=%.2f  kL=%.3f kR=%.3f  worst p95=%.3f'
                  % (thr, r['d'], r['kL'], r['kR'], r['worst']))
            print('            各组 p95: ' + '  '.join('%s=%.2f' % (GROUP_CN[g], r['p95'][g]) for g in groups))
        return oc

    outcomes = threshold_table(rows, COMMON, '常见 6 组：站立/蹲/ADS/走动')
    outcomes_hold = threshold_table(rows_hold, holding_groups, '持枪姿势（不含换弹/冲刺/爬行）')
    outcomes_all = threshold_table(rows_all, list(GROUPS), '全部 13 组（含开火/换弹/冲刺/趴下瞄准/爬行）')

    # 全部组约束下每个 delta 的最优点（看 reload/prone 怎么卡住）
    print('\n=== 每个 delta 的最优 kL/kR（全部 13 组约束） ===')
    print('  %5s %7s %7s %10s | %8s %8s %8s' % ('delta', 'kL', 'kR', 'worstP95', '换弹', '趴下', '冲刺'))
    for d in DELTAS:
        r = min([x for x in rows_all if abs(x['d'] - d) < 1e-9],
                key=lambda x: (round(x['worst'], 4), -x['kL'], -x['kR']))
        print('  %5.2f %7.3f %7.3f %10.3f | %8.3f %8.3f %8.3f'
              % (d, r['kL'], r['kR'], r['worst'],
                 r['p95']['reload'], r['p95']['prone'], r['p95']['sprint']))

    # ---- detailed report for selected parameter sets ----
    selected = []
    for thr in (1.0, 1.5, 2.0):
        if thr in outcomes_hold:
            r = outcomes_hold[thr]
            selected.append(('hold<=%.1f' % thr, r))
    # 目标体型参数（9.59 in 肩宽 / 17.32 in 整臂）
    selected.append(('target', {'d': TARGET_DELTA, 'kL': TARGET_K, 'kR': TARGET_K,
                                'worst': float('nan'), 'p95': {}}))

    # 在目标 delta 上重新优化 kL/kR（网格只到 6.0，且最优点常在 kL 下界）
    def worst_at(d, kL, kR):
        p95s = {}
        for g in COMMON:
            vals = [math.hypot(*e_perp(f, d, kL, kR)[1:]) for f in by[g]]
            p95s[g] = describe(vals)[2]
        return max(p95s.values()), p95s
    tb = None
    for kL in KS:
        for kR in KS:
            w, p95s = worst_at(TARGET_DELTA, kL, kR)
            if tb is None or (round(w, 4), -kL, -kR) < (round(tb['worst'], 4), -tb['kL'], -tb['kR']):
                tb = {'d': TARGET_DELTA, 'kL': kL, 'kR': kR, 'worst': w, 'p95': p95s}
    selected.append(('target-best', tb))
    # 抵消最好的折中点：k 取目标模型臂长比，delta 约 2.5
    selected.append(('sweet-d2.5', {'d': 2.5, 'kL': TARGET_K, 'kR': TARGET_K,
                                    'worst': float('nan'), 'p95': {}}))
    # 自然臂长（k=目标模型 0.790）下的首选折中：肩宽 10.95，臂长 17.32
    selected.append(('natural-d4.5', {'d': 4.5, 'kL': TARGET_K, 'kR': TARGET_K,
                                      'worst': float('nan'), 'p95': {}}))

    out = open(os.path.join(OUT, 'results.txt'), 'w', encoding='utf-8')

    def emit(s=''):
        print(s)
        out.write(s + '\n')

    for tag, r in selected:
        d, kL, kR = r['d'], r['kL'], r['kR']
        emit('\n=== 参数组 %s: delta=%.3f kL=%.3f kR=%.3f ===' % (tag, d, kL, kR))
        st = stats_for(frames, d, kL, kR)
        emit('  %-10s %6s %8s %8s %8s | %8s %8s | %8s %8s | %8s %8s'
             % ('组', 'n', '中位', 'p95', 'max', '侧向p95', '上下p95', '沿枪中位', '沿枪p95', '枪后移中位', '枪后移p95'))
        gstats = {g: gun_stats(by[g], d, kR) for g in GROUPS}
        for g in GROUPS:
            s = st[g]
            gs = gstats[g]
            emit('  %-10s %6d %8.3f %8.3f %8.3f | %8.3f %8.3f | %+8.3f %8.3f | %8.3f %8.3f'
                 % (GROUP_CN[g], s['n'], s['perp_med'], s['perp_p95'], s['perp_max'],
                    s['side_p95'], s['up_p95'], s['along_med'], s['along_p95'],
                    gs['rear_med'], gs['rear_p95']))
        common_p95 = [st[g]['perp_p95'] for g in COMMON]
        emit('  常见组 max(p95)=%.3f  pooled 常见组 p95=%.3f'
             % (max(common_p95),
                describe([math.hypot(*e_perp(f, d, kL, kR)[1:]) for f in frames
                          if f.group in COMMON])[2]))
        emit('  枪相对胸口：后移 中位 %.3f p95 %.3f max %.3f in；3D 位移 中位 %.3f p95 %.3f in'
             % (gs['rear_med'], gs['rear_p95'], gs['rear_max'], gs['dist_med'], gs['dist_p95']))
        # worst anims in the selected set
        per_anim = {}
        per_anim_hold = {}
        for f in frames:
            ex, ey, ez = e_perp(f, d, kL, kR)
            v = math.hypot(ey, ez)
            per_anim.setdefault(f.anim, []).append(v)
            if f.group not in ('reload', 'sprint', 'prone_crawl'):
                per_anim_hold.setdefault(f.anim, []).append(v)
        rank = sorted(((describe(v)[2], describe(v)[3], k) for k, v in per_anim.items()),
                      reverse=True)
        emit('  最差动画（全部，按 p95）:')
        for p95, mxv, nm in rank[:6]:
            emit('    %-40s p95 %.3f max %.3f' % (nm, p95, mxv))
        rank_h = sorted(((describe(v)[2], describe(v)[3], k) for k, v in per_anim_hold.items()),
                        reverse=True)
        emit('  最差持枪动画（不含换弹/冲刺/爬行，按 p95）:')
        for p95, mxv, nm in rank_h[:8]:
            emit('    %-40s p95 %.3f max %.3f' % (nm, p95, mxv))
    # 严格（全部组）结果摘要
    emit('\n=== 严格约束（全部 13 组，含换弹/开火/爬行）阈值结果 ===')
    for thr in (1.0, 1.5, 2.0):
        r = outcomes_all.get(thr)
        if not r:
            emit('  <= %.2f in: 无解' % thr)
            continue
        emit('  <= %.2f in: delta=%.2f kL=%.3f kR=%.3f  worst p95=%.3f  (最差组 %s)'
             % (thr, r['d'], r['kL'], r['kR'], r['worst'],
                max(GROUPS, key=lambda g: r['p95'][g])))
        emit('            p95: ' + '  '.join('%s=%.2f' % (GROUP_CN[g], r['p95'][g]) for g in GROUPS))
    out.close()
    print('\nresults ->', os.path.join(OUT, 'results.txt'))
    return frames, rows, outcomes, outcomes_all


# ---------------------------------------------------------------- all-anim scan
def scan_all(rig, d, kL, kR):
    names = sorted(os.listdir(ANIMDIR))
    rows = []
    t0 = time.time()
    for i, nm in enumerate(names):
        try:
            a = parse(nm)
        except Exception:
            continue
        vals = []
        for fr in range(a.frames + 1):
            A, B, C, G, H, _, _ = rig.coeffs(a, fr)
            ey = d * A[1] + (kL - 1) * B[1] + (1 - kR) * C[1]
            ez = d * A[2] + (kL - 1) * B[2] + (1 - kR) * C[2]
            vals.append(math.hypot(ey, ez))
        st = describe(vals)
        rows.append((st[2], st[3], nm, a.frames + 1))
        if (i + 1) % 100 == 0:
            print('  %d/%d  %.1fs' % (i + 1, len(names), time.time() - t0), flush=True)
    rows.sort(reverse=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', nargs='?', default='run', choices=['selftest', 'run', 'all'])
    ap.add_argument('--wpn', default=os.path.join(paths.ZONE_ALL, 'common_mp.ff'))
    ap.add_argument('--delta', type=float, default=None)
    ap.add_argument('--kL', type=float, default=None)
    ap.add_argument('--kR', type=float, default=None)
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    logpath = os.path.join(OUT, 'selftest.txt' if args.mode == 'selftest' else 'console.txt')
    log = open(logpath, 'w', encoding='utf-8', buffering=1)
    old_stdout = sys.stdout
    sys.stdout = log
    # 进度/错误仍走 stderr，终端可见
    print('log -> %s' % logpath, file=sys.stderr)
    rig = Rig()
    if args.mode == 'selftest':
        selftest(rig, args.wpn)
        sys.stdout = old_stdout
        log.close()
        return
    frames, rows, outcomes, outcomes_all = run(rig, args)
    if args.mode == 'all':
        # 用 <=1.0 的结果或目标参数扫全部动画
        r = outcomes.get(1.0) or {'d': 1.0, 'kL': 0.9, 'kR': 0.95}
        d, kL, kR = args.delta if args.delta is not None else r['d'], \
            args.kL if args.kL is not None else r['kL'], \
            args.kR if args.kR is not None else r['kR']
        print('\n=== 全动画扫描 delta=%.2f kL=%.3f kR=%.3f ===' % (d, kL, kR))
        rows = scan_all(rig, d, kL, kR)
        path = os.path.join(OUT, 'all_anims_%.2f_%.3f_%.3f.csv' % (d, kL, kR))
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('p95,max,anim,frames\n')
            for p95, mxv, nm, nf in rows:
                fh.write('%.4f,%.4f,%s,%d\n' % (p95, mxv, nm, nf))
        print('  top 40 worst (p95 / max / frames):')
        for p95, mxv, nm, nf in rows[:40]:
            print('   %8.3f %8.3f  %-38s %4d' % (p95, mxv, nm, nf))
        print('  ->', path)
    sys.stdout = old_stdout
    log.close()


if __name__ == '__main__':
    main()
