"""MW3-native actions (scene.json or Blender's edited.json) -> BO2 T6 xanims.

  python -I pack_anims.py --gun acr [--src work\\acr\\edited.json] [--out work\\acr\\xanim]

Conversion (exact, no retarget; see iw5port.py for the measured facts):
  hip-type anims (everything except ads_up/down):
      BO2 does not let them write tag_torso (the ADS anim owns it, hip = rest R).
      MW3 hip world of the torso = ADS_HIP * torso_mw(f). Fold the difference into the torso's children:
          C(f) = R^-1 * ADS_HIP * torso_mw(f)          child_bo2 = C(f) * child_mw
  ads_up / ads_down (MW3: only tag_ads):
          torso_bo2(f) = tag_ads(f) * ADS_HIP^-1 * R      (= R at hip; MW3-exact at full ADS)
  gun-model bones (j_bolt, tag_clip, ...): translation written as offset from rest.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
import xanim  # noqa: E402
import sounds as SND  # noqa: E402
from qmath import T  # noqa: E402

STOCK = os.path.join(P.TOOLS, 'AnimForge', 'stock', 'xanim')

GUNS = {
    'acr': dict(
        out_prefix='viewmodel_acr_',
        bo2_ref='viewmodel_hk416_idle',          # bone list / order
        slow={'sprint_loop': 1.5, 'grip_sprint_loop': 1.5},   # sprint LOOP 1.5x longer (user 2026-11-20)
        # MW3 note -> BO2 notes: the MW3 reload foley packed into the mod's sound bank (sounds.py);
        # before 2026-11-18 these pointed at stock hk416 foley (sndnt#fly_hk416_mag_out ...)
        notes=SND.GUNS['acr']['notes'],
    ),
}



# =====================================================================================
# 任务 D 草稿 2/6 —— pack_anims.GUNS['mp7']（MW3 MP7 -> BO2 mp7mw3_mp）
# 合并方式：把下面这一段加进
#   _modtools\MW3Port\pack_anims.py 的 GUNS 字典
# 依赖：sounds_mp7.py.txt 先合并（这里引用 SND.GUNS['mp7']['notes']）。
# 依据见 mp7_port\REPORT_D.md §2；以下数值都是实测，不是估计。
# =====================================================================================

GUNS['mp7'] = dict(
    out_prefix='viewmodel_mp7mw3_',
    ads_drop=0.0,    # baked in Blender instead (blender_ads_drop.py, 0.14 in); convert() can also do it at pack time

    # bo2_ref 只用来当“骨骼列表 + 顺序”模板（pack_anims 按它决定写哪些骨头、什么顺序）。
    # 选 BO2 原版 MP7 的待机，不选 hk416，理由（实测）：
    #   stock mp7 idle 76 根骨头，hk416 idle 71 根；MP7 多出的正是这枪自己的骨头。
    #   最关键是 j_reload —— MP7 没有 j_bolt / j_handle，枪机+拉机柄就是 j_reload，
    #   而 hk416 的骨骼列表里没有 j_reload（它只有 j_bolt/j_handle）。
    #   用 hk416 当模板 -> convert() 只写 ref_bones 里有的骨头 -> 换弹/空仓的枪机
    #   （viewmodel_mp7_reload_empty 的 chamber 段）整个丢掉。用 mp7 的列表才会写 j_reload。
    #   另外 mp7 列表还带 tag_grip_on/off、tag_covers、j_strap_a/b/c、j_mms_flip；
    #   其中 MW3 动画的 125 根骨头里没有 tag_grip_off/on、j_strap_a/b/c、j_mms_flip、
    #   tag_bullet，所以这几根会被 report 成 skipped_bones（rest 值即可，正常）。
    #   实测写出来的骨头数：76 - 7 = 69 根。
    # 读取位置：pack_anims.STOCK = _modtools\AnimForge\stock\xanim，2026-11-18 19:3x
    #   已经把 BO2 的 66 个 viewmodel_mp7_*（含 idle）+ 2 个 GLB 复制进去了，所以不用改工具。
    #   （核对命令：Get-ChildItem _modtools\AnimForge\stock\xanim -Filter viewmodel_mp7_* -> 66 个）
    bo2_ref='viewmodel_mp7_idle',
    slow={'sprint_loop': 10 / 9},   # sprint LOOP at 9/10 speed (27 fps, user 2026-11-21)

    # MW3 note -> BO2 note：全部在 sounds.GUNS['mp7']['notes'] 里定义（单一来源）
    notes=SND.GUNS['mp7']['notes'],
)


# -------------------------------------------------------------------------------------
# 合并后预期输出（pack_anims --gun mp7 会打印每行 bytes/frames/bones/notes）：
#   源动作来自 work\mp7\edited.json（Blender 导出），计划共 31 个：
#     make_scene 的 12 个（work\mp7\scene.json 已生成，实测 actions 就是这 12 个）：
#                          idle fire ads_fire reload reload_empty pullout putaway
#                          sprint_in sprint_loop sprint_out ads_up ads_down
#                         （make_scene 的 mp7 项有 alias={'ads_fire':'fire'}，
#                           所以 ads_fire 是 fire 的副本，占位用）
#     bo2_only 的 8 个：crawl_in/forward/back/left/right/out、pullout_quick、
#                       first_time_pullout（见 bo2_only 草稿）
#     attach_anims 的 10 个：reflex_ads_up/down、eotech_ads_up/down、
#                            rangefinder_ads_up/down、mms_ads_up/down、
#                            select_fire_in/out
#   notes：reload / reload_empty 各 4 段 foley（lift@0、clipout、clipin、chamber），
#          fire 的 interruptible 被丢弃（BO2 原版 fire 动画不带任何 note，实测）。
# -------------------------------------------------------------------------------------


def tq(qp):
    return T(tuple(qp[0]), tuple(qp[1]))


def convert(name, A, S, cfg, ref_bones):
    rest = {b: tq(S['rest'][b]) for b in S['order']}
    R = rest['tag_torso']
    ads_hip = tq(S['ads_hip'])
    nfr = A['frames'] + 1
    loc = {b: [tq(x) for x in fr] for b, fr in A['bones'].items()}
    a = xanim.XAnim()
    # fps: the Blender scene is always 30 fps, so the exported value is the scene rate, not the MW3 one -> cfg['fps']
    # carries the real MW3 rate for guns whose animations are not 30 fps (RPG-7: 24)
    base_fps = cfg.get('fps', A['fps'])
    a.fps, a.frames, a.looped, a.asset_type = base_fps, A['frames'], A['looped'], 1
    slow = cfg.get('slow', {}).get(name)
    if slow:                                  # slow-motion factor: same frames, lower fps (fps is a u16)
        a.fps = int(round(base_fps / slow))
    report = dict(name=name, kind=A['kind'], frames=A['frames'])

    if A['kind'] == 'ads':
        inv = ads_hip.inv() * R
        frames = [loc['tag_ads'][f] * inv for f in range(nfr)]
        drop = cfg.get('ads_drop', 0.0)
        if drop and name in ('ads_up', 'ads_down'):
            # sight picture fix (user, 2026-11-18, MP7): MW3 data put the rear sight's top edge exactly on the
            # screen centre (whole rear sight below the line of sight, only the front post visible). Raise the gun
            # relative to the camera by `drop` inches at full ADS, ramped by ADS progress (z of tag_torso).
            ps = [t.p for t in frames]
            ads_end = ps[-1] if name == 'ads_up' else ps[0]
            ads_start = ps[0] if name == 'ads_up' else ps[-1]
            span = sum((x - y) ** 2 for x, y in zip(ads_end, ads_start)) ** 0.5 or 1.0
            for i, t in enumerate(frames):
                s_ = min(1.0, sum((x - y) ** 2 for x, y in zip(ps[i], ads_start)) ** 0.5 / span)
                frames[i] = T(t.q, (t.p[0], t.p[1], t.p[2] + drop * s_))
            report['ads_drop'] = drop
        a.bones = ['tag_torso']
        a.quats = {'tag_torso': [t.q for t in frames]}
        a.trans = {'tag_torso': [t.p for t in frames]}
        report['torso_first'] = [round(v, 3) for v in frames[0].p]
        report['torso_last'] = [round(v, 3) for v in frames[-1].p]
    else:
        children = {b for b, p in S['parent'].items() if p == 'tag_torso'}
        C = [R.inv() * ads_hip * loc['tag_torso'][f] for f in range(nfr)]
        report['hip_shift'] = [round(v, 3) for v in C[0].p]
        gun = set(S['gun_bones'])
        missing = []
        a.bones = []
        for b in ref_bones:
            if b not in loc:
                missing.append(b)
                continue
            fr = loc[b]
            if b in children:
                fr = [C[f] * fr[f] for f in range(nfr)]
            a.bones.append(b)
            a.quats[b] = [t.q for t in fr]
            if b in gun:
                rp = rest[b].p
                a.trans[b] = [tuple(x - y for x, y in zip(t.p, rp)) for t in fr]
            else:
                a.trans[b] = [t.p for t in fr]
        report['skipped_bones'] = missing
    notes, dropped = [], []
    for n, f in A['notes']:
        if n in cfg['notes']:
            notes += [(m, f) for m in cfg['notes'][n]]
        elif '#' in n:            # already a BO2 note (sndnt#..., rmbnt#...), e.g. from bo2_only.py
            notes.append((n, f))
        else:
            dropped.append(n)
    a.notes = notes
    report['notes'] = notes
    report['notes_dropped'] = dropped
    return a, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    ap.add_argument('--src')
    ap.add_argument('--out')
    args = ap.parse_args()
    cfg = GUNS[args.gun]
    work = os.path.join(HERE, 'work', args.gun)
    S = json.load(open(os.path.join(work, 'scene.json')))
    src = args.src or os.path.join(work, 'edited.json')
    acts = json.load(open(src))['actions']
    out = args.out or os.path.join(work, 'xanim')
    os.makedirs(out, exist_ok=True)
    ref_bones = list(xanim.read(os.path.join(STOCK, cfg['bo2_ref'])).bones)
    ref_bones += [b for b in cfg.get('extra_bones', ()) if b not in ref_bones]   # model-own bones missing from the BO2 template
    reports = []
    converted = {}
    for name, A in acts.items():
        a, rep = convert(name, A, S, cfg, ref_bones)
        converted[name] = a
        p = os.path.join(out, cfg['out_prefix'] + name)
        data = xanim.write(a, p, qtol=2e-8, ttol=0.001)
        chk = xanim.read(p)
        rep.update(file=os.path.basename(p), bytes=len(data), bones=len(chk.bones), looped=chk.looped)
        reports.append(rep)
        print('%-36s %6d B  frames=%3d bones=%2d looped=%-5s notes=%d dropped=%s skip=%s'
              % (rep['file'], len(data), chk.frames, len(chk.bones), chk.looped, len(chk.notes),
                 sorted(set(rep['notes_dropped'])), rep.get('skipped_bones')))
    # hidden-rocket variants (RPG-7): BO2 hides the rocket (part of the gun model, bone tag_clip) in the
    # *_empty animations by pushing tag_clip far off screen (stock usrpg *_empty: offset (-348.59, 31.64, -232.71))
    import copy
    for new, src in cfg.get('hide_clip', {}).items():
        a = copy.deepcopy(converted[src])
        n = a.frames + 1
        if 'tag_clip' not in a.bones:
            a.bones.append('tag_clip')
        a.quats['tag_clip'] = a.quats.get('tag_clip') or [(0.0, 0.0, 0.0, 1.0)] * n
        a.trans['tag_clip'] = [(-348.59, 31.64, -232.71)] * n
        p = os.path.join(out, cfg['out_prefix'] + new)
        data = xanim.write(a, p, qtol=2e-8, ttol=0.001)
        chk = xanim.read(p)
        print('%-36s %6d B  frames=%3d (hidden rocket variant of %s)' % (os.path.basename(p), len(data), chk.frames, src))
    json.dump(reports, open(os.path.join(work, 'pack_report.json'), 'w'), indent=1)


# M320 launcher (2026-11-19). Template = BO2 stock usrpg idle for the arm/camera bone list; the M320 model's own
# bones (grenade round, breech, sight, muzzle tip) are not in any BO2 launcher animation -> extra_bones, otherwise
# the reload (barrel open, shell insert) would be dropped. Notes use the names planned for sounds.GUNS['m320mw3'].
GUNS['m320'] = dict(
    out_prefix='viewmodel_m320mw3_',
    bo2_ref='viewmodel_usrpg_idle',
    extra_bones=['j_aim_sight', 'j_grenade_m203', 'j_m203_tip', 'j_reload', 'tag_clip', 'tag_flash'],
    slow={'sprint_loop': 2},   # sprint LOOP at half speed (user 2026-11-19); in / out keep MW3 speed
    notes={
        'weap_m320_lift_plr': ['sndnt#fly_m320mw3_lift'],
        'weap_m320_chamber_open_plr': ['sndnt#fly_m320mw3_chamber_open', 'rmbnt#reload_medium'],
        'weap_m320_eject_plr': ['sndnt#fly_m320mw3_eject'],
        'weap_m320_load_plr': ['sndnt#fly_m320mw3_load', 'rmbnt#reload_large'],
        'weap_m320_chamber_close_plr': ['sndnt#fly_m320mw3_chamber_close', 'rmbnt#reload_medium'],
        'viewmodel_medium': [],
        'viewmodel_large': [],
    },
)


# SMAW / RPG-7 launchers (2026-11-19).  Template = BO2 stock smaw / usrpg idle (arm + camera bone list);
# model-own bones missing from it go in extra_bones.  RPG: MW3 fps is 24 (kept).  Note names follow
# sounds.GUNS['smaw'/'rpg'] (fly_<gun>mw3_*).
GUNS['smaw'] = dict(
    out_prefix='viewmodel_smawmw3_',
    bo2_ref='viewmodel_smaw_idle',
    extra_bones=['j_aim', 'tag_flash'],
    slow={'sprint_loop': 2},   # same loop-speed fix as M320 (2026-11-19)
    notes={
        'weap_smaw_lift_plr': ['sndnt#fly_smawmw3_lift'],
        'weap_smaw_chamber_plr': ['sndnt#fly_smawmw3_chamber', 'rmbnt#reload_large'],
        'weap_stinger_drop_plr': ['sndnt#fly_smawmw3_drop'],
    },
)
GUNS['rpg'] = dict(
    out_prefix='viewmodel_rpgmw3_',
    bo2_ref='viewmodel_usrpg_idle',
    extra_bones=['j_front_aim_flip', 'j_rear_aim_flip', 'tag_clip', 'tag_flash', 'tag_flash_silenced'],
    fps=24,                    # MW3 RPG-7 animations are 24 fps (Blender scene is 30)
    slow={'sprint_loop': 2},
    hide_clip={'idle_empty': 'idle_empty', 'pullout_empty': 'pullout', 'putaway_empty': 'putaway',
               'sprint_in_empty': 'sprint_in', 'sprint_loop_empty': 'sprint_loop', 'sprint_out_empty': 'sprint_out',
               'crawl_in_empty': 'crawl_in', 'crawl_forward_empty': 'crawl_forward', 'crawl_back_empty': 'crawl_back',
               'crawl_left_empty': 'crawl_left', 'crawl_right_empty': 'crawl_right', 'crawl_out_empty': 'crawl_out',
               'fire_last': 'fire', 'ads_fire_last': 'ads_fire'},
    notes={
        'weap_rpg_lift_plr': ['sndnt#fly_rpgmw3_lift'],
        'weap_rpg_insert_plr': ['sndnt#fly_rpgmw3_insert', 'rmbnt#reload_large'],
        'weap_rpg_twist_plr': ['sndnt#fly_rpgmw3_twist', 'rmbnt#reload_medium'],
        'weap_rpg_drop_plr': ['sndnt#fly_rpgmw3_drop'],
        'viewmodel_large': [],
        'viewmodel_small': [],
    },
)


import smg_guns  # noqa: E402
smg_guns.add('pack_anims', GUNS, SND)


if __name__ == '__main__':
    main()

