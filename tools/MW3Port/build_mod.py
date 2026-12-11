"""Build the in-game test mod for one MW3 gun: new weapon (acr_mp) with the MW3 first-person model at
its MW3-native position, the magazine as its own attachment model, MW3 animations and MW3 timings.

  python -I build_mod.py --gun acr [--install]

Inputs
  work\\<gun>\\base\\        unlinked from an earlier test mod mp_acr_final_big (weapon acr_mp = full hk416_mp copy,
                            statstable idx 33, localize, menu icons; icon pixels from its mod.iwd)
  work\\<gun>\\xanim\\       pack_anims.py output
  MW3 xmodel_export        gun mesh (tag_sight_off = folded backup sight for optics: dropped;
                            tag_clip verts -> separate magazine model; tag_sight_on renamed tag_sights)
  BO2-format textures      the Redacted ACR images (col / nml / spc), material = stock hk416 weapon
                            material with those images + white occlusion
Output: build\\<gun>\\zone_out\\<mod>\\mod.ff + mod.iwd (thin: stock assets are references).
Third-person model, attachments and damage/recoil stats stay hk416 for now.
"""
import argparse
import base64
from collections import defaultdict
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
sys.path.insert(0, HERE)
import iw5port as P  # noqa: E402
import sounds as SND  # noqa: E402
from qmath import T  # noqa: E402

GAME = paths.GAME
# 2026-12-02: OAT 0.34.1 fixes au_*_none sound/fx override flags (silencer). BO2_OAT env overrides.
OAT = os.environ.get('BO2_OAT') or os.path.join(P.TOOLS, 'OpenAssetTools_0.34.1')
sys.path.insert(0, os.path.join(P.TOOLS, 'CharForge'))

RED = paths.MW3_REF
REF = os.path.join(RED, 'acr_model_swap')

# MW3 shell-eject models for the rifle casing. BO2 common_mp references
# fx_rifle_shell / fx_rifle_shell_blur by name (xmodel,,), so a same-name xmodel can
# replace them; the fx asset and the stock mc/mtl_fx_shell[_alpha] materials stay BO2's.
# This is opt-in (--fx-shell): while the mod is loaded, every BO2 weapon that uses the
# rifle shell fx gets the MW3 casing, not only the ported gun. MP7 uses fx_pistol_shell,
# which common_mp defines itself and every pistol shares, so it is deliberately not
# overridden (see extract_fx.py --gun mp7).
FX_SHELL_MODELS = (
    ('fx_rifle_shell', 'fx_pistol_shell',
     os.path.join(P.MW3_ROOT, r'model_export\fx_rifle_shell_lod0.xmodel_export'), 'mc/mtl_fx_shell'),
    ('fx_rifle_shell_blur', 'fx_pistol_shell',
     os.path.join(P.MW3_ROOT, r'model_export\fx_rifle_shell_blur_lod0.xmodel_export'),
     'mc/mtl_fx_shell_alpha'),
)

GUNS = {
    'acr': dict(
        mod='mp_acr_mw3',
        weapon='mw3_acr_mp',
        model=os.path.join(P.MW3_ROOT, r'acr\model_export\viewmodel_remington_acr_iw5_lod0.xmodel_export'),
        view='t6_wpn_ar_acr_mw3_view',
        mag='t6_attach_mag_acr_mw3_view',
        view_tpl='t6_wpn_ar_hk416_view', mag_tpl='t6_attach_mag_hk416_view',
        material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_ar_hk416.json'),
        material='mc/mtl_t6_wpn_ar_acr_mw3',
        images={'colorMap': os.path.join(RED, r'iwi_fixed\~-gweapon_remington_acr_col.iwi'),
                'normalMap': os.path.join(RED, r'iwi_fixed\weapon_remington_acr_nml.iwi'),
                'specularMap': os.path.join(GAME, r'data\images\~~-gweapon_remington_acr_spc-~e8fffad3.iwi')},
        drop_bones=['tag_sight_off'],
        rename={'tag_sight_on': 'tag_sights'},
        anim_prefix='viewmodel_acr_',
        anims={  # weapon field -> anim name
            'idleAnim': 'idle', 'emptyIdleAnim': 'idle', 'fireAnim': 'fire', 'lastShotAnim': 'fire',
            'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire',
            'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload_empty',
            'raiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout', 'dropAnim': 'putaway', 'emptyDropAnim': 'putaway',
            'firstRaiseAnim': 'first_time_pullout', 'flourishAnim': 'first_time_pullout',
            'quickRaiseAnim': 'pullout_quick', 'quickDropAnim': 'putaway_quick',
            'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
            'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward', 'crawlBackAnim': 'crawl_back',
            'crawlRightAnim': 'crawl_right', 'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
            'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down'},
        mw3_weapon='iw5_acr_mp',
        times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime', 'raiseTime', 'dropTime',
               'emptyRaiseTime', 'emptyDropTime', 'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
               'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
               'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
        extra={'reloadQuickTime': 'reloadTime', 'reloadQuickEmptyTime': 'reloadEmptyTime',
               'reloadQuickAddTime': 'reloadAddTime'},
        displayname='ACR (MW3)',
        stats=True,
        fields={'sprintLoopTime': '0.869'},   # old 0.579 x 1.5 (user 2026-11-20)
        # third person: MW3 world model (3 LODs, distances from the stock world model), mag split off
        world='t6_wpn_ar_acr_mw3_world', world_mag='t6_attach_mag_acr_mw3_world',
        world_tpl='t6_wpn_ar_hk416_world', world_mag_tpl='t6_attach_mag_hk416_world',
        world_models=[os.path.join(P.MW3_ROOT, r'acr\model_export\weapon_remington_acr_iw5_lod%d.xmodel_export' % i)
                      for i in range(3)],
        # attachments (attachments.py); grip = MW3 foregrip on tag_foregrip
        gun='mw3_acr', stock_gun='hk416',
        stock_statstable_atts='reflex fastads dualclip acog grip stalker rangefinder steadyaim sf holo silencer '
                              'fmj dualoptic extclip gl mms',
        statstable_key='33',
        world_shift=(-12.466, 0.0, 0.0),   # MW3 view tag_flash 23.696 -> world 11.23 (same mesh, shifted)
        mw3_world_flash=(11.23, 0.0, -0.09), stock_world_flash=(11.02, 0.0, -0.44),
        stock_world_rail=1.01, stock_view_rail=3.96,
        optic_keys={'reflex', 'acog', 'holo', 'rangefinder', 'mms', 'dualoptic'},
        grip_view='t6_attach_grip_acr_mw3_view', grip_world='t6_attach_grip_acr_mw3_world',
        grip_view_model=os.path.join(P.MW3_ROOT, r'model_export\viewmodel_remington_foregrip_lod0.xmodel_export'),
        grip_world_models=[os.path.join(P.MW3_ROOT, r'model_export\weapon_remington_foregrip_lod%d.xmodel_export' % i)
                           for i in range(3)],
        grip_material='mc/mtl_t6_attach_grip_acr_mw3',
        grip_images={'colorMap': 'weapon_remington_foregrip_col', 'normalMap': 'weapon_remington_foregrip_nml',
                     'specularMap': '~weapon_remington_foregrip_co~af898b21'},
        tag_foregrip=(12.225, 0.0, -1.042),
        # MW3 shell-eject geometry (stock BO2 fx + stock mc/mtl_fx_shell[_alpha])
        fx_models=FX_SHELL_MODELS,
        camo_partition=dict(
            asset='camo_mw3_acr',
            base_camo='camo_hk416',
            mat_a='mc/mtl_t6_wpn_ar_acr_mw3_camo1',
            mat_b='mc/mtl_t6_wpn_ar_acr_mw3_camo2',
            a_shells=[0, 1, 5, 13, 14, 25],
            b_shells=[i for i in range(61) if i not in (0, 1, 5, 13, 14, 25)],
            b_tri_fn=lambda c: (c[2] < -1.85 and -2.0 < c[0] < 3.5) or (c[2] > 1.38 and -1.5 < c[0] < 17.5),
        ),
    ),
}

# =====================================================================================
# 任务 D 草稿 6/6 —— build_mod.GUNS['mp7']（打包 mod.ff / mod.iwd 的全部配置）
# 合并方式：把下面这一段加进
#   _modtools\MW3Port\build_mod.py 的 GUNS 字典
# 前置：mp7_port\base\ 整份复制到 _modtools\MW3Port\work\mp7\base\
#       （build_mod 的 base_in = work\<gun>\base，读 weapons\mp7mw3_mp、
#         mp\statstable.csv、english\、materials\、iwd\images\）
# 握把规则：不写 grip_view / grip_world / grip_view_model / grip_world_models /
#   grip_material / grip_images / tag_foregrip（MW3 MP7 没有握把动作）。
# 没有 dualoptic：optic_keys 不含 dualoptic，attachments.make 仍会照原版 mp7 的
#   au 表生成（mp7 本来就没有 dualoptic 这个 au）。
# 数值测量过程见 REPORT_D §6。
# =====================================================================================

GUNS['mp7'] = dict(
    mod='mp_mp7_mw3',
    weapon='mp7mw3_mp',

    # --- 第一人称模型 -------------------------------------------------------------
    # MW3 原模（P.MW3_ROOT = 素材\iw5）。里面只有 tag_sight_on，没有 tag_sight_off。
    model=os.path.join(P.MW3_ROOT, r'model_export\viewmodel_mp7_iw5_lod0.xmodel_export'),
    view='t6_wpn_smg_mp7_mw3_view',
    mag='t6_attach_mag_mp7_mw3_view',
    # 模板 = BO2 原版 MP7 的 xmodel json（只借 LOD 距离 / 其它元数据）
    view_tpl='t6_wpn_smg_mp7_view',
    mag_tpl='t6_attach_mag_mp7_view',

    # --- 材质 / 贴图 --------------------------------------------------------------
    # BO2 里没有 plain 的 mc/mtl_t6_wpn_smg_mp7（common_mp 的 material 清单里只有
    # camo1..4 + thermal，asset list 与本次 dump 都核对过）。BO2 原版 MP7 枪模的
    # 8 个材质槽就是 mtl_t6_wpn_smg_mp7_camo1..4（见 stock 的 GLB material 列表），
    # 所以拿 camo1 当模板 = 原版 MP7 自己的默认材质，techniqueSet / stateBits 全一致。
    # 代价：新材质名 mtl_t6_wpn_smg_mp7_mw3 不在 camo_mp7 的替换表里，MW3 这把枪
    #       不会跟着 BO2 迷彩变（ACR 同理，是新材质名的通病）。
    material_tpl=os.path.join(HERE, 'work', 'mp7', 'ref_material', 'mtl_t6_wpn_smg_mp7_camo1.json'),
    material='mc/mtl_t6_wpn_smg_mp7_mw3',
    # 用 base\images 里已经转好的 BO2 格式 IWI（= mod.iwd 里那份，同一份字节）
    images={'colorMap': os.path.join(HERE, r'work\mp7\base\images\weapon_mp7_col.iwi'),
            'normalMap': os.path.join(HERE, r'work\mp7\base\images\weapon_mp7_nrml.iwi'),
            'specularMap': os.path.join(HERE, r'work\mp7\base\images\weapon_mp7_spc.iwi')},

    # MW3 MP7 模型里没有 tag_sight_off（只有立起来的 tag_sight_on），所以没有要丢的骨头；
    # tag_sight_on -> tag_sights，让 BO2 装瞄具时的 hideTags tag_sights 能藏掉机械瞄具。
    drop_bones=[],
    rename={'tag_sight_on': 'tag_sights'},

    # --- 动画（weapon 字段 -> work\mp7\xanim\viewmodel_mp7_<名字>）------------------
    # NOTE names must NOT equal the stock MP7's (viewmodel_mp7_*, au_mp7_*, sf_mp7_mp): same-name assets in mod.ff
    # override the stock MP7 (found 2026-11-18: stock MP7 got MW3 reload sounds / silencer flash)
    anim_prefix='viewmodel_mp7mw3_',
    anims={
        'idleAnim': 'idle',
        'emptyIdleAnim': 'idle',            # MW3 emptyIdleAnim = idle（空仓不换姿态）
        'fireAnim': 'fire',
        'lastShotAnim': 'fire',             # MW3 lastShotAnim = fire
        # TODO(ads_fire)：MW3 没有普通 ads_fire（adsFireAnim / adsLastShotAnim 都指 fire）。
        #   暂时映射到 'fire'，等 Blender 里单独做完 ads_fire 再改成 'ads_fire'。
        #   （make_scene 已经会导出一个 = fire 的 ads_fire 占位动作，改的时候直接换名即可。）
        'adsFireAnim': 'ads_fire',
        'adsLastShotAnim': 'ads_fire',
        'reloadAnim': 'reload',
        'reloadEmptyAnim': 'reload_empty',
        'raiseAnim': 'pullout',
        'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway',
        'emptyDropAnim': 'putaway',
        # MW3 没有 first_time_pullout（firstRaiseAnim 就是普通 pullout）
        'firstRaiseAnim': 'pullout',
        'altRaiseAnim': 'pullout',          # MW3 altRaiseAnim = pullout
        'altDropAnim': 'putaway',           # MW3 altDropAnim = putaway
        'quickRaiseAnim': 'pullout_quick',
        # BO2 原版 MP7 没有 viewmodel_mp7_putaway_quick（66 个 xanim 里没有），
        # 原版 quickDropAnim 本来就写 viewmodel_mp7_putaway -> 这里跟着用 putaway。
        'quickDropAnim': 'putaway',
        'sprintInAnim': 'sprint_in',
        'sprintLoopAnim': 'sprint_loop',
        'sprintOutAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in',
        'crawlForwardAnim': 'crawl_forward',
        'crawlBackAnim': 'crawl_back',
        'crawlRightAnim': 'crawl_right',
        'crawlLeftAnim': 'crawl_left',
        'crawlOutAnim': 'crawl_out',
        # 空仓匍匐：ACR 没管这 6 个字段（会留在原版枪的动画上），MP7 顺手指到自己的
        # 迁移版（同一套 crouch 动作），不额外占资产。
        'crawlEmptyInAnim': 'crawl_in',
        'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back',
        'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left',
        'crawlEmptyOutAnim': 'crawl_out',
        'adsUpAnim': 'ads_up',
        'adsDownAnim': 'ads_down',
        # 不做：flourishAnim（MW3 没有检视动作，BO2 原版也是空）
        # 不动：dtp_in / dtp_loop / dtp_out -> 仍是 BO2 的 viewmodel_mp7_d2p_*
        #       （MW3 MP7 没有趴下转态动作；ACR 的 dtp_* 也一样留在 hk416 上，
        #        这条是已知差异，见 REPORT_D §8）
    },

    # --- MW3 数值 / 时间 -----------------------------------------------------------
    mw3_weapon='iw5_mp7_mp',                # red32n_research\mw3_weapon_stats\mw3_weapons_full.json
    times=['adsReloadTransTime', 'adsTransInTime', 'adsTransOutTime',
           'raiseTime', 'dropTime', 'emptyRaiseTime', 'emptyDropTime',
           'firstRaiseTime', 'quickRaiseTime', 'quickDropTime',
           'reloadTime', 'reloadEmptyTime', 'reloadAddTime',
           'sprintInTime', 'sprintLoopTime', 'sprintOutTime'],
    # MW3 没有 reloadQuick* 三个字段；快速弹匣的加速来自 BO2 通用 dualclip 的
    # reloadTimeScale 0.675，这里让 quick = 普通（和 ACR 一样）
    extra={'reloadQuickTime': 'reloadTime',
           'reloadQuickEmptyTime': 'reloadEmptyTime',
           'reloadQuickAddTime': 'reloadAddTime'},
    displayname='MP7 (MW3)',
    stats=True,
    fields={'sprintLoopTime': '0.643'},   # 0.579 / 0.9 (9/10 speed, user 2026-11-21)

    # --- 第三人称（世界模型）-------------------------------------------------------
    world='t6_wpn_smg_mp7_mw3_world',
    world_mag='t6_attach_mag_mp7_mw3_world',
    world_tpl='t6_wpn_smg_mp7_world',
    world_mag_tpl='t6_attach_mag_mp7_world',
    world_models=[os.path.join(P.MW3_ROOT, r'model_export\weapon_mp7_iw5_lod%d.xmodel_export' % i)
                  for i in range(3)],
    # MW3 世界模型 = 第一人称网格平移（实测：bbox 尺寸完全相同 27.415 x 2.751 x 12.28；
    #   view bbox x -14.317..13.098 -> world -25.536..1.879，dz -1.685/-1.693）
    #   -> world_shift = tag_flash 差 = (1.8781-13.0983, 0, -1.2843-0.4074)
    world_shift=(-11.2199, 0.0, -1.6917),
    mw3_world_flash=(1.8781, 0.0, -1.2843),
    stock_world_flash=(0.5467, 0.0, -1.4505),
    # 公式里只有 (stock_world_rail - stock_view_rail) 起作用（绝对值会抵消）。
    # 这里取 BO2 MP7 的 reflex 挂点高度：view 2.564 / world 0.587（差 -1.977）。
    # ACR 用的 3.96 / 1.01（差 -2.95）和 hk416 自己的 view->world 枪口差 -2.87、
    # reflex 挂点差 -3.06 同量级，但我没法从 BO2 资产里复现那两个绝对值
    # （hk416 view 网格最高点 5.168、world 2.199，都不是 3.96 / 1.01），
    # 所以 MP7 直接用能查到的原版挂点当基准 -> reflex 的修正量为 0。
    stock_view_rail=2.564,
    stock_world_rail=0.587,

    # --- 配件（attachments.py）-----------------------------------------------------
    gun='mp7mw3',            # au_mp7mw3_*, sf_mp7mw3_mp (stock names au_mp7_* / sf_mp7_mp would override the stock MP7)
    stock_gun='mp7',
    # BO2 原版 mp7_mp 的 statstable 第 8 列（逐字符抄；attachments.make 只删 'gl'，MP7 没有）
    stock_statstable_atts='reflex steadyaim_smg silencer_smg dualclip holo grip_smg fastads_smg '
                          'fmj extbarrel rangefinder stalker_smg extclip sf rf_fast mms',
    statstable_key='20',                    # 大厅里新枪的 statstable key（SMG 块 13..19 之后）
    # 只有这 4 个瞄具在 BO2 MP7 的 au 里存在（没有 acog / dualoptic）
    optic_keys={'reflex', 'holo', 'rangefinder', 'mms'},
    # MP7 用 shellejects/pistol -> fx_pistol_shell；这个 xmodel 是 common_mp 自己定义的
    # （所有手枪共用），同名覆盖会改掉全部手枪的抛壳，所以不写 fx_models。
    camo_partition=dict(
        asset='camo_mw3_mp7',
        base_camo='camo_mp7',
        mat_a='mc/mtl_t6_wpn_smg_mp7_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_smg_mp7_mw3_camo2',
        a_shells=[0, 16, 33, 37],
        b_shells=[i for i in range(90) if i not in (0, 16, 33, 37)],
        b_tri_fn=lambda c: (c[2] > 2.46 and -4.8 < c[0] < 8.0),
    ),
)


# -------------------------------------------------------------------------------------
# 合并/构建时要注意的 6 件事（详见 REPORT_D §7 / §8）：
#
# 1. 依赖 SND.GUNS['mp7']（sounds 草稿），build_mod 会调 sounds.build 生成
#    raw\soundbank\mpl_mp7_mw3.all.aliases.csv + wav。没有 sounds 项就没有声音。
#
# 2. 依赖 work\mp7\attach.json / bo2_only.json（attach_anims / bo2_only 的产物），
#    cfg['anims'] 里引用的 crawl_* / pullout_quick 必须真的被打包了，
#    否则 'anims not packed' 直接退出。
#
# 3. attachments.make 会为 au_mp7_* 的每个动画名走 AnimMap：
#    - 我们没打 grip_* -> has_grip=False -> 握把 au 的动画全部映射回普通版；
#    - grip_models=None -> 握把 au 的 viewModel/worldModel 清空（只保留数值）；
#    - 'viewmodel_mp7_grip_first_raise' 会被映射成 viewmodel_mp7_first_time_pullout
#      -> bo2_only 草稿里补的 first_time_pullout 就是为它准备的，别删；
#    - 'rangefinder_ads_fire' -> 'ads_fire'，make_scene 的 ads_fire（=fire 占位）在，
#      所以这里有资产，不会 KeyError。
#
# 4. 时间：MW3 的 reloadTime = 3.0 / reloadEmptyTime = 3.63 / reloadAddTime = 2.167。
#    比 BO2 原版 MP7（1.8 / 2.4）慢很多，这是 MW3 的动作长度；不喜欢的话在
#    times 里换成 BO2 值，但动作会被截断（换弹动画本身 90/109 帧）。
#
# 5. 数值：stats=True 会照抄 damage 35 / minDamage 20 / 500-750 英寸 / fireTime 0.067
#    （895.5 rpm），并把 damage2..5、damageRange2..5 清 0；hipViewKickYaw 的
#    Min 50 > Max -50 会被 STAT_PAIRS 排序后再写。弹药、晃动、bob、近战、移速保留 BO2。
#
# 6. 已知未覆盖：
#    - dtp_*（趴下转态）仍指 BO2 的 viewmodel_mp7_d2p_*（MW3 没有这套动作）；
#    - 迷彩不会作用到新材质名（见 material 注释）；
#    - 第三人称挂点用的是「第一人称挂点 + 世界模型平移」，和 BO2 原版世界挂点
#      差约 1 英寸（x）/ 0.3 英寸（z），需要进游戏看第三人称瞄具/消音器位置。
# -------------------------------------------------------------------------------------


MW3_IMAGES = os.path.join(P.MW3_ROOT, 'images')
SIL_MAT = 'mc/mtl_t6_attach_suppressor_mw3'     # MW3 silencer can material (2026-12-02)

# ------------------------------------------------------------------ MW3 stats -> BO2 fields
# Same-name fields copied as-is (same IW lineage, same units; see mw3_weapon_stats\REPORT.md).
STAT_COPY = ['damage', 'minDamage', 'maxDamageRange', 'minDamageRange', 'fireTime', 'clipSize',
             'locHead', 'locHelmet', 'locNeck', 'locTorsoUpper', 'locTorsoLower',
             'hipSpreadStandMin', 'hipSpreadDuckedMin', 'hipSpreadProneMin', 'hipSpreadMax',
             'hipSpreadDuckedMax', 'hipSpreadProneMax', 'hipSpreadDecayRate', 'hipSpreadFireAdd',
             'hipSpreadMoveAdd', 'hipSpreadTurnAdd', 'hipSpreadDuckedDecay', 'hipSpreadProneDecay', 'adsSpread',
             'adsViewKickCenterSpeed', 'hipViewKickCenterSpeed',
             'adsGunKickReducedKickBullets', 'adsGunKickReducedKickPercent',
             'hipGunKickReducedKickBullets', 'hipGunKickReducedKickPercent',
             'adsGunKickAccel', 'adsGunKickSpeedMax', 'adsGunKickSpeedDecay', 'adsGunKickStaticDecay',
             'hipGunKickAccel', 'hipGunKickSpeedMax', 'hipGunKickSpeedDecay', 'hipGunKickStaticDecay']
# MW3 stores some Min > Max (e.g. yaw 50 / -50); BO2 stock always has Min <= Max -> write sorted
STAT_PAIRS = [('adsViewKickPitchMin', 'adsViewKickPitchMax'), ('adsViewKickYawMin', 'adsViewKickYawMax'),
              ('hipViewKickPitchMin', 'hipViewKickPitchMax'), ('hipViewKickYawMin', 'hipViewKickYawMax'),
              ('adsGunKickPitchMin', 'adsGunKickPitchMax'), ('adsGunKickYawMin', 'adsGunKickYawMax'),
              ('hipGunKickPitchMin', 'hipGunKickPitchMax'), ('hipGunKickYawMin', 'hipGunKickYawMax')]
# BO2 damage = piecewise-linear curve through (maxDamageRange, damage), (damageRangeN, damageN)...,
# (minDamageRange, minDamage); 0 = unused point (stock: minigun 600/35 -> 1200/30 -> 2500/20 without steps,
# hk416 builds steps with N / N+1 pairs). MW3 is linear damage -> minDamage, so the extra points are cleared.
STAT_CLEAR = ['damage2', 'damage3', 'damage4', 'damage5',
              'damageRange2', 'damageRange3', 'damageRange4', 'damageRange5',
              'adsViewKickMinMagnitude']
# kept BO2 (different scale or unclear, see REPORT.md): startAmmo/maxAmmo (BO2 counts magazines),
# sway / ads idle / bob, meleeDamage, locHelmet, moveSpeedScale, BO2-only recoil fields.


# =====================================================================================
# M320 GLM launcher (2026-11-19): standalone secondary-slot launcher, no attachment system, no magazine model.
# Weapon text / statstable row / localize / icons: work\m320ase (drafted in an earlier helper workspace, 'm320port').
# Textures: MW3 iwi -> dds -> T6 iwi at build time (pixels untouched). Models: MW3 xmodel_export as is.
# =====================================================================================
GUNS['m320'] = dict(
    mod='mp_m320_mw3',
    weapon='m320mw3_mp',
    model=os.path.join(P.MW3_ROOT, r'model_export/viewmodel_m320_gl_lod0.xmodel_export'),
    view='viewmodel_m320mw3_gl',
    mag=None, mag_tpl=None,
    view_tpl='t6_wpn_launch_usrpg_view',
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_usrpg.json'),
    material='mc/mtl_t6_wpn_launch_m320_mw3',
    material_grenade='mc/mtl_t6_wpn_launch_m320_mw3_grenade',
    material_grenade_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_usrpg.json'),
    material_map={'mc/mtl_weapon_m320': 'mc/mtl_t6_wpn_launch_m320_mw3',
                  'mc/mtl_weapon_m320_grenade': 'mc/mtl_t6_wpn_launch_m320_mw3_grenade'},
    images={'colorMap': ('weapon_m320_col', 'weapon_m320_mw3_col'),
            'normalMap': ('weapon_m320_nml', 'weapon_m320_mw3_nml'),
            'specularMap': ('~weapon_m320_spc-rgb&weapon_m~d2f566ec', 'weapon_m320_mw3_spc')},
    images_grenade={'colorMap': ('weapon_m320_grenade_col', 'weapon_m320_grenade_mw3_col'),
                    'normalMap': ('weapon_m320_grenade_nml', 'weapon_m320_grenade_mw3_nml'),
                    'specularMap': ('~weapon_m320_grenade_spc-rgb&~4d124811', 'weapon_m320_grenade_mw3_spc')},
    drop_bones=[], rename={},
    anim_prefix='viewmodel_m320mw3_',
    anims={
        'idleAnim': 'idle', 'emptyIdleAnim': 'idle', 'fireAnim': 'fire', 'lastShotAnim': 'fire',
        'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire', 'reloadAnim': 'reload',
        'raiseAnim': 'pullout', 'firstRaiseAnim': 'pullout', 'altRaiseAnim': 'pullout',
        'quickRaiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
        'dropAnim': 'putaway', 'altDropAnim': 'putaway', 'quickDropAnim': 'putaway', 'emptyDropAnim': 'putaway',
        'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
        'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
        'sprintInEmptyAnim': 'sprint_in', 'sprintLoopEmptyAnim': 'sprint_loop', 'sprintOutEmptyAnim': 'sprint_out',
        'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward', 'crawlBackAnim': 'crawl_back',
        'crawlRightAnim': 'crawl_right', 'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
        'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
        'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
        'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
        'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
        'dtp_empty_in': 'idle', 'dtp_empty_loop': 'idle', 'dtp_empty_out': 'idle',
    },
    mw3_weapon=None, times=[], extra={}, displayname='M320 GLM (MW3)', stats=False,
    world='weapon_m320mw3_gl', world_tpl='t6_wpn_launch_usrpg_world',
    world_models=[os.path.join(P.MW3_ROOT, r'model_export\weapon_m320_gl_lod%d.xmodel_export' % i) for i in range(3)],
    world_mag=None, world_mag_tpl=None,
    gun='m320', stock_gun='usrpg', no_attachments=True, statstable_key='56', optic_keys=set(),
    # overrides applied on top of work\m320ase\weapons\m320mw3_mp (user 2026-11-19): max explosion damage 135,
    # ammo 1 in the tube + 3 reserve (startAmmo is the total, maxAmmo the reserve cap), sprint LOOP at half speed (loop time x2)
    fields={'explosionInnerDamage': '135', 'startAmmo': '2', 'maxAmmo': '3',
            'sprintInTime': '0.36', 'sprintLoopTime': '1.13', 'sprintOutTime': '0.36',
            # 1125 ballistics: MW3 M320 = gravity arc (800), vel = dir*2400 + up 10, no drift.  weaponClass 'grenade'
            # was tried first: user test 1125 = grenade invisible + no trail.  BO2 sends every weaponType projectile
            # through G_FireRocket, where only guidedMissileType 3/7/4 switch to gravity -> use Ballistic (4) like
            # BO2 crossbow_mp: gravity arc, no destabilize, rocket projectile/trail path; class stays rocketlauncher.
            'guidedMissileType': 'Ballistic', 'destabilizationRateTime': '0'},
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_m320',
        base_camo='camo_usrpg',
        mat_a='mc/mtl_t6_wpn_launch_m320_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_launch_m320_mw3_camo2',
        a_shells=[1, 10],
        b_shells=[i for i in range(39) if i not in (1, 10)],
    ),
)


# =====================================================================================
# SMAW / RPG-7 launchers (2026-11-19).  Weapon text / statstable row / localize / icons: work/<gun>/base (drafted in an
# earlier helper workspace, 'rocketport').  Models and textures straight from MW3 (iwi -> dds -> T6 iwi at build time).
# =====================================================================================
_STD_ANIMS = {
    'idleAnim': 'idle', 'emptyIdleAnim': 'idle', 'fireAnim': 'fire', 'lastShotAnim': 'fire',
    'adsFireAnim': 'ads_fire', 'adsLastShotAnim': 'ads_fire', 'reloadAnim': 'reload', 'reloadEmptyAnim': 'reload',
    'raiseAnim': 'pullout', 'firstRaiseAnim': 'pullout', 'altRaiseAnim': 'pullout',
    'quickRaiseAnim': 'pullout', 'emptyRaiseAnim': 'pullout',
    'dropAnim': 'putaway', 'altDropAnim': 'putaway', 'quickDropAnim': 'putaway', 'emptyDropAnim': 'putaway',
    'adsUpAnim': 'ads_up', 'adsDownAnim': 'ads_down',
    'sprintInAnim': 'sprint_in', 'sprintLoopAnim': 'sprint_loop', 'sprintOutAnim': 'sprint_out',
    'sprintInEmptyAnim': 'sprint_in', 'sprintLoopEmptyAnim': 'sprint_loop', 'sprintOutEmptyAnim': 'sprint_out',
    'crawlInAnim': 'crawl_in', 'crawlForwardAnim': 'crawl_forward', 'crawlBackAnim': 'crawl_back',
    'crawlRightAnim': 'crawl_right', 'crawlLeftAnim': 'crawl_left', 'crawlOutAnim': 'crawl_out',
    'crawlEmptyInAnim': 'crawl_in', 'crawlEmptyForwardAnim': 'crawl_forward',
    'crawlEmptyBackAnim': 'crawl_back', 'crawlEmptyRightAnim': 'crawl_right',
    'crawlEmptyLeftAnim': 'crawl_left', 'crawlEmptyOutAnim': 'crawl_out',
    'dtp_in': 'idle', 'dtp_loop': 'idle', 'dtp_out': 'idle',
    'dtp_empty_in': 'idle', 'dtp_empty_loop': 'idle', 'dtp_empty_out': 'idle',
}

GUNS['smaw'] = dict(
    mod='mp_smaw_mw3',
    weapon='smawmw3_mp',
    model=os.path.join(P.MW3_ROOT, 'model_export/viewmodel_smaw_lod0.xmodel_export'),
    view='viewmodel_smawmw3',
    mag=None, mag_tpl=None,
    view_tpl='t6_wpn_launch_smaw_view',
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_smaw.json'),
    material='mc/mtl_t6_wpn_launch_smaw_mw3',
    material_map={'mc/mtl_weapon_smaw': 'mc/mtl_t6_wpn_launch_smaw_mw3'},
    images={'colorMap': ('weapon_smaw_col', 'weapon_smaw_mw3_col'),
            'normalMap': ('weapon_smaw_nml', 'weapon_smaw_mw3_nml'),
            'specularMap': ('~weapon_smaw_spc-rgb&weapon_s~af9bf3ba', 'weapon_smaw_mw3_spc')},
    drop_bones=[], rename={},
    anim_prefix='viewmodel_smawmw3_',
    anims=dict(_STD_ANIMS, quickDropAnim='putaway_fast'),
    mw3_weapon=None, times=[], extra={}, displayname='SMAW (MW3)', stats=False,
    world='weapon_smawmw3', world_tpl='t6_wpn_launch_smaw_world',
    world_models=[os.path.join(P.MW3_ROOT, 'model_export/weapon_smaw_lod%d.xmodel_export' % i) for i in range(3)],
    world_mag=None, world_mag_tpl=None,
    gun='smaw', stock_gun='smaw', no_attachments=True, statstable_key='60', optic_keys=set(),
    # MW3 launches rockets with an upward velocity component (projectileSpeedUp 500 = 11-17 deg); BO2 value is 0
    # (user 2026-11-19: shots left the muzzle ~30 deg above the crosshair)
    fields={'projectileSpeedUp': '0', 'sprintLoopTime': '2.12',   # loop anim 2.0 s (half speed)
            # 1125 ballistics (research\launchers\BALLISTICS.md): MW3 Sidewinder rockets never destabilize; BO2 Sidewinder
            # does when destabilizationRateTime > 0 -> 0 = straight like MW3
            'destabilizationRateTime': '0', 'maxSteeringAccel': '5000'},
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_smaw',
        base_camo='camo_smaw',
        mat_a='mc/mtl_t6_wpn_launch_smaw_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_launch_smaw_mw3_camo2',
        a_shells=[2, 12],
        b_shells=[i for i in range(67) if i not in (2, 12)],
    ),
)

GUNS['rpg'] = dict(
    mod='mp_rpg_mw3',
    weapon='rpgmw3_mp',
    model=os.path.join(P.MW3_ROOT, 'model_export/viewmodel_rpg7_lod0.xmodel_export'),
    rocket_model=os.path.join(P.MW3_ROOT, 'model_export/viewmodel_rpg7_rocket_lod0.xmodel_export'),
    view='viewmodel_rpgmw3',
    mag=None, mag_tpl=None,
    view_tpl='t6_wpn_launch_usrpg_view',
    material_tpl=os.path.join(REF, r'ref_materials\materials\mc\mtl_t6_wpn_launch_usrpg.json'),
    material='mc/mtl_t6_wpn_launch_rpg_mw3',
    material_map={'mc/mtl_weapon_rpg7_iw5': 'mc/mtl_t6_wpn_launch_rpg_mw3'},
    images={'colorMap': ('rpg7_iw5_col', 'rpg7_mw3_col'),
            'normalMap': ('rpg7_iw5_nml', 'rpg7_mw3_nml'),
            'specularMap': ('~rpg7_iw5_spc-rgb&rpg7_iw5_cos-l-67', 'rpg7_mw3_spc')},
    drop_bones=[], rename={},
    anim_prefix='viewmodel_rpgmw3_',
    anims=dict(_STD_ANIMS, emptyIdleAnim='idle_empty', lastShotAnim='fire_last', adsLastShotAnim='ads_fire_last',
               emptyRaiseAnim='pullout_empty', emptyDropAnim='putaway_empty',
               sprintInEmptyAnim='sprint_in_empty', sprintLoopEmptyAnim='sprint_loop_empty',
               sprintOutEmptyAnim='sprint_out_empty',
               crawlEmptyInAnim='crawl_in_empty', crawlEmptyForwardAnim='crawl_forward_empty',
               crawlEmptyBackAnim='crawl_back_empty', crawlEmptyRightAnim='crawl_right_empty',
               crawlEmptyLeftAnim='crawl_left_empty', crawlEmptyOutAnim='crawl_out_empty',
               dtp_empty_in='idle_empty', dtp_empty_loop='idle_empty', dtp_empty_out='idle_empty'),
    mw3_weapon=None, times=[], extra={}, displayname='RPG-7 (MW3)', stats=False,
    world='weapon_rpgmw3', world_tpl='t6_wpn_launch_usrpg_world',
    world_models=[os.path.join(P.MW3_ROOT, 'model_export/weapon_rpg7_lod%d.xmodel_export' % i) for i in range(3)],
    world_mag=None, world_mag_tpl=None,
    gun='rpg', stock_gun='usrpg', no_attachments=True, statstable_key='62', optic_keys=set(),
    fields={'projectileSpeedUp': '0', 'sprintLoopTime': '2.65',   # loop anim 2.5 s (24 fps / 2, 30 frames)
            # 1125 ballistics: MW3 RPG-7 = no gravity, random drift after 500 u (7 deg/s re-rolled every 0.4 s)
            'destabilizeDistance': '500', 'destabilizationCurvatureMax': '7', 'destabilizationRateTime': '0.4'},
    # White-Gold A/B fine partition (1126, preview: Camo/whitegold/tools/render_launchers.py)
    camo_partition=dict(
        asset='camo_mw3_rpg',
        base_camo='camo_usrpg',
        mat_a='mc/mtl_t6_wpn_launch_rpg_mw3_camo1',
        mat_b='mc/mtl_t6_wpn_launch_rpg_mw3_camo2',
        a_shells=[1, 8, 16, 20],
        b_shells=[i for i in range(38) if i not in (1, 8, 16, 20)],
        # rocket (1126 user): warhead body + rear taper x -5.6..4.8 -> A; nose probe, motor tube, fins -> B
        rocket_a_fn=lambda c: -5.6 <= c[0] <= 4.8,
    ),
)


import smg_guns  # noqa: E402
smg_guns.add('build_mod', GUNS)


def mw3_stats(mw3):
    out = {}
    for k in STAT_COPY:
        out[k] = str(mw3[k])
    for a, b in STAT_PAIRS:
        lo, hi = sorted((float(mw3[a]), float(mw3[b])))
        out[a], out[b] = '%g' % lo, '%g' % hi
    for k in STAT_CLEAR:
        out[k] = '0'
    return out


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ weapon file
def read_wf(p):
    s = open(p, encoding='latin-1').read().split('\\')
    assert s[0] == 'WEAPONFILE', s[0]
    keys, vals = s[1::2], s[2::2]
    return list(zip(keys, vals))


def write_wf(p, kv, prefix='WEAPONFILE'):
    open(p, 'w', encoding='latin-1', newline='').write(prefix + '\\' + '\\'.join(k + '\\' + v for k, v in kv))


# ------------------------------------------------------------------ glTF (OAT rigid model layout)
def mat4(t):
    x, y, z, w = t.q
    p = t.p
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), p[0]],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), p[1]],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), p[2]], [0, 0, 0, 1]]


def mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def inv_rigid(m):
    R = [[m[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(R[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [R[0] + [t[0]], R[1] + [t[1]], R[2] + [t[2]], [0, 0, 0, 1]]


Y_UP = T((-0.7071067811865476, 0.0, 0.0, 0.7071067811865476))   # OAT root: COD -> glTF


def write_gltf(path, skel_name, bones, surfaces, matnames):
    """bones: [(name, parent|None, T local COD)], root first. surfaces: {mat_index: [(corner)*3]},
    corner = (pos COD, normal COD, uv, bone). Vertex data in glTF space (x, z, -y)."""
    names = [b[0] for b in bones]
    idx = {n: i for i, n in enumerate(names)}
    nodes = []
    world = {}
    for n, p, t in bones:
        loc = (Y_UP * t) if p is None else t
        world[n] = mat4(loc) if p is None else mm(world[p], mat4(t))
        nodes.append({'name': n, 'translation': list(t.p if p else (0.0, 0.0, 0.0)),
                      'rotation': list(loc.q)})
    for n, p, t in bones:
        if p is not None:
            nodes[idx[p]].setdefault('children', []).append(idx[n])
    ibm = [inv_rigid(world[n]) for n in names]
    blob = bytearray()
    views, accs, meshes, mats = [], [], [], []

    def add(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        v = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}
        blob.extend(data)
        if target:
            v['target'] = target
        views.append(v)
        return len(views) - 1

    def acc(view, ctype, count, typ, **kw):
        a = {'bufferView': view, 'componentType': ctype, 'count': count, 'type': typ}
        a.update(kw)
        accs.append(a)
        return len(accs) - 1
    ibm_acc = acc(add(b''.join(struct.pack('<16f', *[m[r][c] for c in range(4) for r in range(4)]) for m in ibm)),
                  5126, len(ibm), 'MAT4')
    nv = 0
    for mi, (mat, tris) in enumerate(sorted(surfaces.items())):
        mats.append({'name': matnames[mat]})
        index, verts, ii = {}, [], []
        for tri in tris:
            for c in tri:
                key = (tuple(round(v, 6) for v in c[0]), tuple(round(v, 5) for v in c[1]),
                       tuple(round(v, 6) for v in c[2]), c[3])
                if key not in index:
                    index[key] = len(verts)
                    verts.append(key)
                ii.append(index[key])
        nv += len(verts)
        Pp = [(v[0][0], v[0][2], -v[0][1]) for v in verts]
        Nn = [(v[1][0], v[1][2], -v[1][1]) for v in verts]
        pos = acc(add(b''.join(struct.pack('<3f', *p) for p in Pp), 34962), 5126, len(Pp), 'VEC3',
                  min=[min(p[k] for p in Pp) for k in range(3)], max=[max(p[k] for p in Pp) for k in range(3)])
        nor = acc(add(b''.join(struct.pack('<3f', *n) for n in Nn), 34962), 5126, len(Nn), 'VEC3')
        tex = acc(add(b''.join(struct.pack('<2f', *v[2]) for v in verts), 34962), 5126, len(verts), 'VEC2')
        jo = acc(add(b''.join(struct.pack('<4B', idx[v[3]], 0, 0, 0) for v in verts), 34962), 5121, len(verts), 'VEC4')
        we = acc(add(b''.join(struct.pack('<4f', 1, 0, 0, 0) for _ in verts), 34962), 5126, len(verts), 'VEC4')
        ix = acc(add(struct.pack('<%dI' % len(ii), *ii), 34963), 5125, len(ii), 'SCALAR')
        meshes.append({'name': 'surf%d' % mi, 'primitives': [{'attributes': {
            'POSITION': pos, 'NORMAL': nor, 'TEXCOORD_0': tex, 'JOINTS_0': jo, 'WEIGHTS_0': we},
            'indices': ix, 'material': mi}]})
    nb = len(nodes)
    for k in range(len(meshes)):
        nodes.append({'name': 'surf%d' % k, 'mesh': k, 'skin': 0})
    nodes.append({'name': skel_name, 'children': list(range(nb, nb + len(meshes))) + [0]})
    g = {'asset': {'version': '2.0', 'generator': 'MW3Port'}, 'scene': 0, 'scenes': [{'nodes': [len(nodes) - 1]}],
         'nodes': nodes, 'meshes': meshes, 'materials': mats, 'accessors': accs, 'bufferViews': views,
         'skins': [{'joints': list(range(nb)), 'inverseBindMatrices': ibm_acc}],
         'buffers': [{'byteLength': len(blob),
                      'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(blob)).decode()}]}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(g, open(path, 'w', encoding='utf-8'))
    return nv, sum(len(t) for t in surfaces.values())


def _matnames(cfg, mw_mats):
    cp = cfg.get('camo_partition')
    if cp:
        class _CamoMatNames(dict):
            def __missing__(self, k):
                return cfg['material']
        d = {0: cp['mat_a'], 1: cp['mat_b'], 2: cfg['material']}
        if cp.get('scope_mat_a'):
            d[3] = cp['scope_mat_a']
        if cp.get('scope_mat_b'):
            d[4] = cp['scope_mat_b']
        mmap = cfg.get('material_map', {})
        for i, mn in enumerate(mw_mats):
            d[10 + i] = mmap.get(mn, cfg['material'])
        return _CamoMatNames(d)

    class _MatNames(dict):
        # world LODs can carry more or differently ordered material slots than the view model;
        # anything unmapped uses the single new material
        def __missing__(self, k):
            return cfg['material']
    m = _MatNames({i: cfg['material'] for i in range(len(mw_mats))})
    for i, mn in enumerate(mw_mats):
        if mn in cfg.get('material_map', {}):
            m[i] = cfg['material_map'][mn]
    return m


def _camo_shells(m, a_shells, b_shells, b_tri_fn=None):
    """Group model tris into welded 3D shells and map each tri to A (0), B (1), or X (2)."""
    pos_key = [tuple(round(c, 4) for c in v[0]) for v in m['verts']]
    pk_to_tris = defaultdict(list)
    for ti, (_, vv, _, _) in enumerate(m['tris']):
        for v in vv:
            pk_to_tris[pos_key[v]].append(ti)
    vis = [False] * len(m['tris'])
    shells = []
    for ti in range(len(m['tris'])):
        if vis[ti]:
            continue
        stack = [ti]
        vis[ti] = True
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in m['tris'][u][1]:
                for nb in pk_to_tris[pos_key[v]]:
                    if not vis[nb]:
                        vis[nb] = True
                        stack.append(nb)
        shells.append(comp)
    shells.sort(key=len, reverse=True)
    tri_slot = [2] * len(m['tris'])
    for idx, comp in enumerate(shells):
        s = 0 if idx in a_shells else 1 if idx in b_shells else 2
        for ti in comp:
            tri_slot[ti] = s
    centroids = []
    for ti, (_, vv, _, _) in enumerate(m['tris']):
        if len(set(vv)) < 3:
            continue
        ps = [m['verts'][v][0] for v in vv]
        c = (sum(p[0] for p in ps) / 3.0, sum(p[1] for p in ps) / 3.0, sum(p[2] for p in ps) / 3.0)
        if b_tri_fn and b_tri_fn(c):
            tri_slot[ti] = 1
        centroids.append((c, tri_slot[ti]))
    return tri_slot, centroids


def split_model(cfg, path=None, view_ref=None):
    """MW3 gun xmodel_export -> (view bones, view surfaces, mag bones, mag surfaces, mag offset, materials)"""
    m = P.read_xmodel_export(path or cfg['model'])
    cp = cfg.get('camo_partition')
    tri_slot = None
    if cp and path is None:
        tri_slot, centroids = _camo_shells(m, set(cp['a_shells']), set(cp['b_shells']), cp.get('b_tri_fn'))
        if isinstance(view_ref, list):
            view_ref[:] = centroids
    world = {b: t for b, _, t in m['bones']}
    L = P.local_rest(m['bones'])
    ren = cfg['rename']
    rsl = cfg.get('rear_sight_lift')
    has_rsl = bool(rsl) and path is None and any(b[0] == rsl[0] for b in m['bones'])
    view_bones = []
    for b, p, _ in m['bones']:
        if b in cfg['drop_bones'] or (b == 'tag_clip' and cfg.get('mag')):
            continue
        view_bones.append((ren.get(b, b), ren.get(p, p) if p else None, L[b][1]))
    if has_rsl:
        view_bones.append(('tag_sight_rear', ren.get(rsl[0], rsl[0]), T()))
    clip_w = world.get('tag_clip') or T()      # launcher: no magazine, world model has no tag_clip
    vsurf, msurf = {}, {}
    nview = nmag = 0
    ws = cfg.get('world_shift', (0.0, 0.0, 0.0))
    for ti, (mat, vv, uu, nn) in enumerate(m['tris']):
        if cp and len(set(vv)) < 3:
            continue
        bones = [m['verts'][v][1][0][0] for v in vv]   # single-bone weights (checked: 100%)
        if any(b in cfg['drop_bones'] or b in cfg.get('drop_mesh_bones', ()) for b in bones):
            continue
        if cp:
            mn = m['materials'][mat]
            mmap = cfg.get('material_map', {})
            # alt_src_mat (1126, SPAS12 body): a second MW3 material that still takes the A/B partition,
            # via the scope camo slots 3/4 (scope_mat_a/b cloned from scope_base_mat)
            alt = cp.get('alt_src_mat')
            if mn in mmap and mmap[mn] != cfg['material'] and mn != alt:
                skey = 10 + mat
            elif path is None:
                skey = tri_slot[ti]
            elif cfg.get('mag') and all(b == 'tag_clip' for b in bones):
                skey = 1
            else:
                ps = [m['verts'][v][0] for v in vv]
                cx = sum(p[0] for p in ps) / 3.0 - ws[0]
                cy = sum(p[1] for p in ps) / 3.0 - ws[1]
                cz = sum(p[2] for p in ps) / 3.0 - ws[2]
                skey = min(view_ref, key=lambda c: (c[0][0] - cx) ** 2 + (c[0][1] - cy) ** 2 + (c[0][2] - cz) ** 2)[1]
            if alt and mn == alt:
                skey = {0: 3, 1: 4}.get(skey, 10 + mat)
        else:
            skey = mat
        # winding: reverse the xmodel_export order (OAT's glTF path flips it again, see MODEL_SWAP_V2 A.4)
        order = (2, 1, 0)
        if cfg.get('mag') and all(b == 'tag_clip' for b in bones):
            inv = clip_w.inv()
            tri = []
            for k in order:
                pos = inv.apply(m['verts'][vv[k]][0])
                nrm = _rot(inv, nn[k])
                tri.append((pos, nrm, uu[k], 'tag_clip'))
            msurf.setdefault(skey, []).append(tri)
            nmag += 1
            continue
        tri = []
        lift = cfg.get('sight_lift')     # j_gun triangles above this z (sight base remnants) -> hidden with the sights
        lift = bool(lift) and path is None and all(b == 'j_gun' for b in bones) and any(m['verts'][v][0][2] > lift for v in vv)
        rlift = has_rsl and all(b == rsl[0] for b in bones) and any(m['verts'][v][0][2] > rsl[1] for v in vv)
        for k in order:
            b = 'tag_sight_on' if lift else 'tag_sight_rear' if rlift else bones[k]
            tri.append((m['verts'][vv[k]][0], nn[k], uu[k], ren.get(b, b)))
        vsurf.setdefault(skey, []).append(tri)
        nview += 1
    mag_bones = [('tag_clip', None, T())]
    off = clip_w.p
    log('model split: view %d tris (%d bones), mag %d tris, mag offset %s, materials %s'
        % (nview, len(view_bones), nmag, [round(v, 3) for v in off], m['materials']))
    return view_bones, vsurf, mag_bones, msurf, off, m['materials']


def rigid_model(path):
    """single-bone MW3 model (attachment) -> (bones, surfaces); all materials -> index 0"""
    m = P.read_xmodel_export(path)
    root = m['bones'][0][0]
    surf = {0: []}
    for mat, vv, uu, nn in m['tris']:
        surf[0].append([(m['verts'][vv[k]][0], nn[k], uu[k], root) for k in (2, 1, 0)])
    return [(root, None, T())], surf


def extract_knife_model(path, knife_mat='mc/mtl_weapon_bolo_knife'):
    """Extract the tag_knife / bolo knife mesh from an MW3 pistol xmodel_export -> (bones, surfaces)."""
    m = P.read_xmodel_export(path)
    L = P.local_rest(m['bones'])
    world = {b: t for b, _, t in m['bones']}
    kn_w = world.get('tag_knife') or T()
    inv = kn_w.inv()
    bones = [('tag_knife', None, T())]
    if 'tag_knife_fx' in L:
        bones.append(('tag_knife_fx', 'tag_knife', L['tag_knife_fx'][1]))
    mat_idx = m['materials'].index(knife_mat) if knife_mat in m['materials'] else -1
    surf = {0: []}
    for mat, vv, uu, nn in m['tris']:
        tri_bones = [m['verts'][v][1][0][0] for v in vv]
        if mat == mat_idx or all(b in ('tag_knife', 'tag_knife_fx') for b in tri_bones):
            surf[0].append([(inv.apply(m['verts'][vv[k]][0]), _rot(inv, nn[k]), uu[k], 'tag_knife')
                            for k in (2, 1, 0)])
    assert surf[0], 'no knife triangles found in %s' % path
    return bones, surf


def xmodel_lods(raw, name, tpl, lods, matnames):
    """write one glTF per LOD + the xmodel json (LOD distances from the stock template)"""
    x = json.load(open(os.path.join(REF, 'ref_gltf', 'xmodel', tpl + '.json'), encoding='utf-8'))
    dist = [l['distance'] for l in x['lods']]
    while len(dist) < len(lods):
        dist.append(dist[-1] * 2)
    x['lods'] = []
    for i, (bones, surf) in enumerate(lods):
        f = 'model_export/%s_lod%d.gltf' % (name, i)
        mn = matnames[i] if isinstance(matnames, (list, tuple)) else matnames
        nv, nt = write_gltf(os.path.join(raw, f.replace('/', os.sep)), '%s_lod%d_skel' % (name, i), bones, surf, mn)
        x['lods'].append({'distance': dist[i], 'file': f})
        log('%s lod%d: %d verts, %d tris, distance %g' % (name, i, nv, nt, dist[i]))
    x.pop('rootBoneName', None)
    os.makedirs(os.path.join(raw, 'xmodel'), exist_ok=True)
    json.dump(x, open(os.path.join(raw, 'xmodel', name + '.json'), 'w', encoding='utf-8'), indent=4)


def _rot(t, v):
    from qmath import qrot
    return qrot(t.q, v)


# ------------------------------------------------------------------ camo partition
WG_IMAGES = (
    '~-gcamo_whitegold_a_col',
    '~~-gcamo_whitegold_a_spc',
    'camo_whitegold_a_nml',
    '~-gcamo_whitegold_b_col',
    '~~-gcamo_whitegold_b_spc',
    'camo_whitegold_b_nml',
    'menu_camo_mtx_ben',
    'menu_camo_mtx_ben_32',
)


def _set_color_detail(doc, img_name):
    for t in doc.get('textures', []):
        if t.get('name') == 'colorDetailMap':
            t['image'] = img_name


def _build_camo_asset(cp, raw, wg_raw):
    """Build custom weaponCamo JSON from a stock BO2 camo template plus optional White Gold slot 9."""
    src = os.path.join(paths.CAMO_STOCK, 'patch_camo_assets', 'camo', cp['base_camo'] + '.json')
    doc = json.load(open(src, encoding='utf-8'))
    for entry in doc['camoMaterials']:
        for li, layer in enumerate(entry['materials']):
            ovs = layer.get('materialOverrides') or []
            if ovs:
                new_ovs = [{
                    'baseMaterial': cp['mat_a'] if li == 0 else cp['mat_b'],
                    'camoMaterial': ovs[0]['camoMaterial'],
                }]
                smat = cp.get('scope_mat_a') if li == 0 else cp.get('scope_mat_b')
                if smat:
                    new_ovs.append({
                        'baseMaterial': smat,
                        'camoMaterial': ovs[1]['camoMaterial'] if len(ovs) > 1 else ovs[0]['camoMaterial'],
                    })
                layer['materialOverrides'] = new_ovs
    if wg_raw and os.path.isdir(wg_raw):
        doc['camoMaterials'][8] = {
            'materials': [
                {
                    'materialOverrides': [{'baseMaterial': cp['mat_a'], 'camoMaterial': 'mc/mtl_weapon_camo_whitegold'}],
                    'shaderConsts': [3.0, 3.0, 0.33000001311302185, 0.0, 0.0, 0.0, 0.0, 0.0],
                    'useColorMap': False, 'useNormalMap': True, 'useSpecularMap': True,
                },
                {
                    'materialOverrides': [{'baseMaterial': cp['mat_b'], 'camoMaterial': 'mc/mtl_weapon_camo_whitegold_alt'}],
                    'shaderConsts': [10.0, 10.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                    'useColorMap': False, 'useNormalMap': True, 'useSpecularMap': False,
                },
            ]
        }
    os.makedirs(os.path.join(raw, 'camo'), exist_ok=True)
    out_p = os.path.join(raw, 'camo', cp['asset'] + '.json')
    with open(out_p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, indent=4)
        f.write('\n')


# ------------------------------------------------------------------ link
def link(base, mod, lines):
    zs = os.path.join(base, 'zone_source')
    os.makedirs(zs, exist_ok=True)
    loads = [
        '--load', os.path.join(GAME, 'zone', 'all', 'patch_mp.ff'),
        '--load', os.path.join(GAME, 'zone', 'all', 'common_mp.ff'),
    ]
    cp_ff = os.path.join(GAME, 'zone', 'all', 'common_patch_mp.ff')
    if os.path.isfile(cp_ff):
        loads += ['--load', cp_ff]
    refs = []
    for _ in range(40):
        open(os.path.join(zs, mod + '.zone'), 'w', encoding='utf-8').write(
            '\n'.join(['>game,T6', '>name,mod', '>iwd,mod', ''] + refs + lines) + '\n')
        r = subprocess.run([os.path.join(OAT, 'Linker.exe'), '--base-folder', base] + loads + [mod],
                           capture_output=True, text=True, errors='replace')
        out = r.stdout + r.stderr
        ff = os.path.join(base, 'zone_out', mod, 'mod.ff')
        if r.returncode == 0 and os.path.isfile(ff):
            return ff, out
        new = []
        for mt in re.finditer(r'Missing asset "([^"]+)" of type "([^"]+)"', out):
            ln = '%s,,%s' % (mt.group(2), mt.group(1))
            if ln not in refs and ln not in new:
                new.append(ln)
        if not new:
            raise SystemExit('Linker failed:\n' + '\n'.join(
                x for x in out.splitlines() if not x.startswith(('Loaded ', 'Unloaded ')))[-4000:])
        refs += new
        log('references +%d' % len(new))
    raise SystemExit('too many linker retries')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gun', default='acr')
    ap.add_argument('--install', action='store_true')
    ap.add_argument('--fx-shell', action='store_true',
                    help='replace fx_rifle_shell[_blur] with the MW3 casing (affects every '
                         'BO2 weapon that uses the rifle shell fx while this mod is loaded)')
    args = ap.parse_args()
    cfg = GUNS[args.gun]
    work = os.path.join(HERE, 'work', args.gun)
    base_in = os.path.join(work, 'base')
    build = os.path.join(HERE, 'build', args.gun)
    if os.path.isdir(build):
        shutil.rmtree(build, ignore_errors=True)   # a shell sitting in the readback folder keeps that dir locked
    raw = os.path.join(build, 'raw')
    os.makedirs(raw)
    own = set()
    lines = []

    # --- images: ACR textures + white occlusion + menu icons
    img = os.path.join(raw, 'images')
    os.makedirs(img)
    tex = {}
    mw3dds = []
    texg = {}
    extra_mats = cfg.get('extra_materials') or []
    extra_texs = [{} for _ in extra_mats]
    tex_targets = [(tex, cfg['images']), (texg, cfg.get('images_grenade', {}))] + [
        (extra_texs[i], em['images']) for i, em in enumerate(extra_mats)]
    # MW3 silencer can (2026-12-02, attachments.MW3_SIL_KIND): MW3 viewmodel/weapon_silencer_0N on tag_silencer
    sil = None
    if (cfg.get('stock_gun') and not cfg.get('no_attachments')
            and 'silencer' not in set(cfg.get('skip_atts', ('gl',)))
            and os.path.isfile(os.path.join(P.TOOLS, 'WeaponForge', 'vanilla', 'attachmentunique',
                                            'au_%s_silencer' % cfg['stock_gun']))):
        import attachments as AT
        sil = AT.mw3_silencer(cfg, args.gun)
    cfg['_mw3_sil'] = sil
    stex = {}
    if sil and sil['kind'] == 'box':
        log('silencer: stock BO2 box silencer on tag_silencer (attachments.box_offset)')
    elif sil:
        tex_targets.append((stex, {
            'colorMap': ('weapon_suppressor_01_col', 't6_attach_suppressor_mw3_col'),
            'normalMap': ('weapon_suppressor_01_nml', 't6_attach_suppressor_mw3_nml'),
            'specularMap': ('~weapon_suppressor_01_spc-rgb~c8037795', 't6_attach_suppressor_mw3_spc'),
        }))
        log('silencer: MW3 viewmodel_silencer_%s on tag_silencer' % sil['kind'])
    ktex = {}
    if cfg.get('tacknife_model'):
        kimgs = cfg.get('tacknife_images') or {
            'colorMap': ('weapon_bolo_knife_col', 'weapon_bolo_knife_mw3_col'),
            'normalMap': ('weapon_bolo_knife_nrml', 'weapon_bolo_knife_mw3_nml'),
            'specularMap': ('~weapon_bolo_knife_spec-rgb&w~63334b43', 'weapon_bolo_knife_mw3_spc'),
        }
        tex_targets.append((ktex, kimgs))
    for dst_, imgs in tex_targets:
        for sem, src in imgs.items():
            if isinstance(src, tuple):      # (MW3 iwi name, out name): IW5 iwi -> dds (pixels untouched) -> T6 iwi
                P.iw5_iwi_to_dds(os.path.join(MW3_IMAGES, src[0] + '.iwi'), os.path.join(img, src[1] + '.dds'))
                mw3dds.append(os.path.join(img, src[1] + '.dds'))
                dst_[sem] = src[1]
                continue
            name = os.path.splitext(os.path.basename(src))[0]
            shutil.copyfile(src, os.path.join(img, name + '.iwi'))
            dst_[sem] = name
    import charforge as CF
    from PIL import Image
    ao = 'mw3port_white_ao'
    open(os.path.join(img, ao + '.dds'), 'wb').write(CF.dds_with_mips(Image.new('RGB', (16, 16), (255, 255, 255)), 'DXT1'))
    subprocess.run([os.path.join(OAT, 'ImageConverter.exe'), '--t6', os.path.join(img, ao + '.dds')],
                   capture_output=True, text=True)
    os.remove(os.path.join(img, ao + '.dds'))
    assert os.path.isfile(os.path.join(img, ao + '.iwi')), 'ImageConverter failed'
    if mw3dds:
        mw3dds = list(dict.fromkeys(mw3dds))
        subprocess.run([os.path.join(OAT, 'ImageConverter.exe'), '--t6'] + mw3dds, capture_output=True, text=True)
        for q in mw3dds:
            assert os.path.isfile(q[:-4] + '.iwi'), 'ImageConverter failed for %s' % q
            os.remove(q)
    tex['occlusionMap'] = ao
    if texg:
        texg['occlusionMap'] = ao
    if ktex:
        ktex['occlusionMap'] = ao
    if stex:
        stex['occlusionMap'] = ao
    for et in extra_texs:
        et['occlusionMap'] = ao
    for f in os.listdir(os.path.join(base_in, 'iwd', 'images')):
        shutil.copyfile(os.path.join(base_in, 'iwd', 'images', f), os.path.join(img, f))
    # MW3 foregrip textures: IW5 iwi -> dds (pixels untouched) -> T6 iwi
    gtex = {'occlusionMap': ao}
    dds = []
    for sem, name in cfg.get('grip_images', {}).items():
        P.iw5_iwi_to_dds(os.path.join(MW3_IMAGES, name + '.iwi'), os.path.join(img, name + '.dds'))
        dds.append(os.path.join(img, name + '.dds'))
        gtex[sem] = name
    if dds:
        subprocess.run([os.path.join(OAT, 'ImageConverter.exe'), '--t6'] + dds, capture_output=True, text=True)
        for q in dds:
            assert os.path.isfile(q[:-4] + '.iwi'), 'ImageConverter failed for %s' % q
            os.remove(q)
    cp = cfg.get('camo_partition')
    wg_raw = cp.get('whitegold_raw') if cp else None
    if wg_raw and os.path.isdir(wg_raw):
        for iname in WG_IMAGES:
            shutil.copyfile(os.path.join(wg_raw, 'images', iname + '.iwi'), os.path.join(img, iname + '.iwi'))
    images = sorted(os.path.splitext(f)[0] for f in os.listdir(img))
    lines += ['image,%s' % n for n in images]
    own |= set(images)

    # --- materials: gun (stock weapon template + own images), menu icons (from base)
    md = os.path.join(raw, 'materials', 'mc')
    os.makedirs(md)
    mt = json.load(open(cfg['material_tpl'], encoding='utf-8'))
    for t in mt['textures']:
        if t['semantic'] in tex:
            t['image'] = tex[t['semantic']]
    if cp:
        _set_color_detail(mt, 'camo_off_solid')
    json.dump(mt, open(os.path.join(raw, 'materials', cfg['material'] + '.json'), 'w', encoding='utf-8'), indent=4)
    mats = [cfg['material']]
    if cp:
        for mat_name, det in ((cp['mat_a'], 'camo_off_pattern'), (cp['mat_b'], 'camo_off_solid')):
            cm = json.loads(json.dumps(mt))
            _set_color_detail(cm, det)
            json.dump(cm, open(os.path.join(raw, 'materials', mat_name + '.json'), 'w', encoding='utf-8'), indent=4)
            mats.append(mat_name)
        if wg_raw and os.path.isdir(wg_raw):
            for wm in ('mtl_weapon_camo_whitegold', 'mtl_weapon_camo_whitegold_alt'):
                shutil.copyfile(os.path.join(wg_raw, 'materials', 'mc', wm + '.json'),
                                os.path.join(md, wm + '.json'))
                mats.append('mc/' + wm)
    if cfg.get('material_grenade'):
        gt = json.load(open(cfg['material_grenade_tpl'], encoding='utf-8'))
        for t in gt['textures']:
            if t['semantic'] in texg:
                t['image'] = texg[t['semantic']]
        json.dump(gt, open(os.path.join(raw, 'materials', cfg['material_grenade'] + '.json'), 'w', encoding='utf-8'),
                  indent=4)
        mats.append(cfg['material_grenade'])
    for em, et in zip(extra_mats, extra_texs):
        emt = json.load(open(em.get('material_tpl', cfg['material_tpl']), encoding='utf-8'))
        for t in emt['textures']:
            if t['semantic'] in et:
                t['image'] = et[t['semantic']]
        # optional per-material constant override, e.g. {'Reflection_Amount': 0.2} (1125: stinger lens)
        for c in emt.get('constants', []):
            if c.get('name') in em.get('constants', {}):
                c['literal'] = [float(em['constants'][c['name']])] + list(c['literal'][1:])
        json.dump(emt, open(os.path.join(raw, 'materials', em['material'] + '.json'), 'w', encoding='utf-8'), indent=4)
        mats.append(em['material'])
    if cp and cp.get('scope_mat_a') and cp.get('scope_base_mat'):
        smt = json.load(open(os.path.join(raw, 'materials', cp['scope_base_mat'] + '.json'), encoding='utf-8'))
        for sm_name, det in ((cp['scope_mat_a'], 'camo_off_pattern'), (cp['scope_mat_b'], 'camo_off_solid')):
            scm = json.loads(json.dumps(smt))
            _set_color_detail(scm, det)
            json.dump(scm, open(os.path.join(raw, 'materials', sm_name + '.json'), 'w', encoding='utf-8'), indent=4)
            mats.append(sm_name)
    if cfg.get('grip_material'):
        gm = json.load(open(cfg['material_tpl'], encoding='utf-8'))
        for t in gm['textures']:
            if t['semantic'] in gtex:
                t['image'] = gtex[t['semantic']]
        json.dump(gm, open(os.path.join(raw, 'materials', cfg['grip_material'] + '.json'), 'w', encoding='utf-8'),
                  indent=4)
        mats.append(cfg['grip_material'])
    if cfg.get('tacknife_model'):
        kmat_name = cfg.get('tacknife_material', 'mc/mtl_t6_wpn_knife_mw3')
        kmat = json.load(open(cfg.get('tacknife_material_tpl', cfg['material_tpl']), encoding='utf-8'))
        for t in kmat['textures']:
            if t['semantic'] in ktex:
                t['image'] = ktex[t['semantic']]
        json.dump(kmat, open(os.path.join(raw, 'materials', kmat_name + '.json'), 'w', encoding='utf-8'), indent=4)
        mats.append(kmat_name)
    if sil and sil['kind'] != 'box':
        smat = json.load(open(os.path.join(REF, 'ref_materials', 'materials', 'mc', 'mtl_t6_attach_ar_silencer1.json'),
                              encoding='utf-8'))
        for t in smat['textures']:
            if t['semantic'] in stex:
                t['image'] = stex[t['semantic']]
        json.dump(smat, open(os.path.join(raw, 'materials', SIL_MAT + '.json'), 'w', encoding='utf-8'), indent=4)
        mats.append(SIL_MAT)
    for f in os.listdir(os.path.join(base_in, 'materials')):
        if f.endswith('.json'):
            shutil.copyfile(os.path.join(base_in, 'materials', f), os.path.join(raw, 'materials', f))
            mats.append(f[:-5])
    lines += ['material,%s' % n for n in mats]
    own |= set(mats)

    # --- xmodels
    def _merge_scope(bones, surf, mw_m, scope_path, stag, scope_ref=None):
        sm = P.read_xmodel_export(scope_path)
        gt = {b: t for b, _, t in bones}
        st = {b: t for b, _, t in sm['bones']}
        base_t = gt[stag]
        s_tri_slot = None
        if cp and cp.get('scope_mat_a'):
            if isinstance(scope_ref, list) and not scope_ref:
                s_tri_slot, sc_cent = _camo_shells(sm, set(cp.get('scope_a_shells', [0])), set())
                scope_ref[:] = sc_cent
        for ti, (mat, vv, uu, nn) in enumerate(sm['tris']):
            if cp and len(set(vv)) < 3:
                continue
            mname = sm['materials'][mat]
            if cp and cp.get('scope_mat_a'):
                if s_tri_slot is not None:
                    sl = s_tri_slot[ti]
                else:
                    ps = [sm['verts'][v][0] for v in vv]
                    cx = sum(p[0] for p in ps) / 3.0
                    cy = sum(p[1] for p in ps) / 3.0
                    cz = sum(p[2] for p in ps) / 3.0
                    sl = min(scope_ref, key=lambda c: (c[0][0] - cx) ** 2 + (c[0][1] - cy) ** 2 + (c[0][2] - cz) ** 2)[1]
                if mname == cp.get('scope_src_mat'):
                    key = 3 if sl == 0 else 4
                elif mname in cp.get('scope_gun_mats', ()):
                    key = 0 if sl == 0 else 1
                else:
                    if mname not in mw_m:
                        mw_m.append(mname)
                    key = 10 + mw_m.index(mname)
            else:
                if mname not in mw_m:
                    mw_m.append(mname)
                key = (10 + mw_m.index(mname)) if cp else mw_m.index(mname)
            tri = []
            for k in (2, 1, 0):
                pos, inf = sm['verts'][vv[k]]
                bn = inf[0][0] if inf else stag
                if bn in gt and bn in st:
                    p = gt[bn].apply(st[bn].inv().apply(pos))
                    wb = bn
                else:
                    p = base_t.apply(pos)
                    wb = stag
                tri.append((p, nn[k], uu[k], wb))
            surf.setdefault(key, []).append(tri)

    camo_view_ref = []
    camo_scope_ref = []
    vb, vs, mb, ms, mag_off, mw_mats = split_model(cfg, view_ref=camo_view_ref)
    if cfg.get('scope_model'):
        _merge_scope(vb, vs, mw_mats, cfg['scope_model'], cfg['scope_tag'], scope_ref=camo_scope_ref)
        log('scope merged into the view model on %s' % cfg['scope_tag'])
    matnames = _matnames(cfg, mw_mats)
    if cfg.get('rocket_model'):
        # RPG-7: MW3 draws the rocket as a separate model attached at tag_clip; BO2 keeps it in the gun model on
        # the tag_clip bone (the *_empty animations push tag_clip off screen).  The rocket model's own origin is
        # its tag_clip -> shift by the gun's tag_clip position.
        gm = P.read_xmodel_export(cfg['model'])
        clip_p = {b: t for b, _, t in gm['bones']}['tag_clip'].p
        rm = P.read_xmodel_export(cfg['rocket_model'])
        rocket_a = cp.get('rocket_a_fn') if cp else None
        for mat, vv, uu, nn in rm['tris']:
            if cp:
                # camo partition (1126): rocket_a_fn(centroid) -> A, rest of the rocket -> B;
                # without rocket_a_fn the rocket stays on the plain gun material (slot 2)
                ps = [rm['verts'][v][0] for v in vv]
                c = tuple(sum(p[i] for p in ps) / 3.0 for i in range(3))
                key = (0 if rocket_a(c) else 1) if rocket_a else 2
                if rocket_a and len(set(vv)) == 3:
                    # world LODs pick A/B by nearest view centroid -> add the rocket's (gun space) centroids
                    camo_view_ref.append((tuple(a + b for a, b in zip(c, clip_p)), key))
            else:
                key = mw_mats.index(rm['materials'][mat])
            vs.setdefault(key, []).append(
                [(tuple(a + b for a, b in zip(rm['verts'][vv[k]][0], clip_p)), nn[k], uu[k], 'tag_clip')
                 for k in (2, 1, 0)])
        log('rocket merged into the view model on tag_clip (offset %s)' % [round(v, 3) for v in clip_p])
    parts = [(cfg['view'], cfg['view_tpl'], vb, vs)]
    if cfg.get('mag'):
        parts.append((cfg['mag'], cfg['mag_tpl'], mb, ms))
    for name, tpl, bones, surf in parts:
        nv, nt = write_gltf(os.path.join(raw, 'model_export', name + '_lod0.gltf'), name + '_lod0_skel',
                            bones, surf, matnames)
        x = json.load(open(os.path.join(REF, 'ref_gltf', 'xmodel', tpl + '.json'), encoding='utf-8'))
        x['lods'] = [{'distance': x['lods'][0]['distance'], 'file': 'model_export/%s_lod0.gltf' % name}]
        os.makedirs(os.path.join(raw, 'xmodel'), exist_ok=True)
        json.dump(x, open(os.path.join(raw, 'xmodel', name + '.json'), 'w', encoding='utf-8'), indent=4)
        lines.append('xmodel,%s' % name)
        own.add(name)
        log('%s: %d verts, %d tris' % (name, nv, nt))

    # third person: world gun + world mag, LODs from the MW3 world model
    world_mag_off = None
    if cfg.get('world'):
        gl, ml, wm_mats = [], [], []
        for idx_lod, path in enumerate(cfg['world_models']):
            wb, ws, wmb, wms, world_mag_off, wm_mw = split_model(cfg, path, view_ref=camo_view_ref)
            wsm = (cfg.get('world_scope_models') or [])
            if idx_lod < len(wsm) and wsm[idx_lod]:
                _merge_scope(wb, ws, wm_mw, wsm[idx_lod], cfg['scope_tag'], scope_ref=camo_scope_ref)
            gl.append((wb, ws))
            wm_mats.append(_matnames(cfg, wm_mw))
            if not wms and ml and ml[-1][1]:
                wmb, wms = ml[-1]          # lower LOD lost the magazine: keep the previous LOD's mesh
            ml.append((wmb, wms))
        xmodel_lods(raw, cfg['world'], cfg['world_tpl'], gl, wm_mats)
        lines.append('xmodel,%s' % cfg['world'])
        own.add(cfg['world'])
        if cfg.get('world_mag'):
            xmodel_lods(raw, cfg['world_mag'], cfg['world_mag_tpl'], ml, wm_mats)
            lines.append('xmodel,%s' % cfg['world_mag'])
            own.add(cfg['world_mag'])
    # grip attachment: MW3 foregrip (root tag_foregrip at the origin)
    if cfg.get('grip_view'):
        gmat = {0: cfg['grip_material']}
        xmodel_lods(raw, cfg['grip_view'], 't6_wpn_ar_hk416_grip_view', [rigid_model(cfg['grip_view_model'])], gmat)
        xmodel_lods(raw, cfg['grip_world'], 't6_wpn_ar_hk416_grip_world',
                    [rigid_model(p) for p in cfg['grip_world_models']], gmat)
        lines += ['xmodel,%s' % cfg['grip_view'], 'xmodel,%s' % cfg['grip_world']]
        own |= {cfg['grip_view'], cfg['grip_world']}
    # tacknife attachment: MW3 bolo knife extracted from tag_knife (root tag_knife at origin)
    if cfg.get('tacknife_model'):
        kmat_name = cfg.get('tacknife_material', 'mc/mtl_t6_wpn_knife_mw3')
        xmodel_lods(raw, cfg['tacknife_model'], 't6_wpn_knife_melee',
                    [extract_knife_model(cfg['model'])], {0: kmat_name})
        lines.append('xmodel,%s' % cfg['tacknife_model'])
        own.add(cfg['tacknife_model'])

    # MW3 silencer can: root tag_silencer at the origin (rear end), same names in every port (identical assets)
    if sil and sil['kind'] != 'box':
        smod = os.path.join(P.MW3_ROOT, 'model_export')
        xmodel_lods(raw, sil['view'], 't6_attach_ar_silencer1_view',
                    [rigid_model(os.path.join(smod, 'viewmodel_silencer_%s_lod0.xmodel_export' % sil['kind']))],
                    {0: SIL_MAT})
        xmodel_lods(raw, sil['world'], 't6_attach_ar_silencer1_world',
                    [rigid_model(os.path.join(smod, 'weapon_silencer_%s_lod%d.xmodel_export' % (sil['kind'], i)))
                     for i in range(3)], {0: SIL_MAT})
        lines += ['xmodel,%s' % sil['view'], 'xmodel,%s' % sil['world']]
        own |= {sil['view'], sil['world']}

    # MW3 shell-eject models: opt-in (--fx-shell). Same-name replacements for the
    # models BO2's stock weapon/shellejects/fx_rifle already spawns. No fx asset is
    # created (OAT cannot build T6 fx); only the casing mesh changes, and it changes for
    # every weapon that uses that fx while this mod is loaded.
    if args.fx_shell:
        for name, tpl, path, mat in cfg.get('fx_models') or ():
            xmodel_lods(raw, name, tpl, [rigid_model(path)], {0: mat})
            lines.append('xmodel,%s' % name)
            own.add(name)
            log('%s: MW3 shell model (stock BO2 material %s)' % (name, mat))
    elif cfg.get('fx_models'):
        log('fx shell models skipped (pass --fx-shell to replace fx_rifle_shell[_blur])')

    # --- xanims
    xd = os.path.join(raw, 'xanim')
    os.makedirs(xd)
    anims = sorted(f[len(cfg['anim_prefix']):] for f in os.listdir(os.path.join(work, 'xanim'))
                   if f.startswith(cfg['anim_prefix']))
    for a in anims:
        n = cfg['anim_prefix'] + a
        shutil.copyfile(os.path.join(work, 'xanim', n), os.path.join(xd, n))
        lines.append('xanim,%s' % n)
        own.add(n)
    tac_xdir = os.path.join(work, 'xanim_tac')
    if cfg.get('tacknife_model') and os.path.isdir(tac_xdir):
        for f in sorted(os.listdir(tac_xdir)):
            if not f.startswith(cfg['anim_prefix']):
                continue
            shutil.copyfile(os.path.join(tac_xdir, f), os.path.join(xd, f))
            lines.append('xanim,%s' % f)
            own.add(f)
            anims.append(f[len(cfg['anim_prefix']):])
        anims.sort()
    missing = sorted(set(cfg['anims'].values()) - set(anims))
    if missing:
        raise SystemExit('anims not packed: %s' % missing)

    # --- weapon: base acr_mp + model / mag / anims / MW3 timings
    kv = read_wf(os.path.join(base_in, 'weapons', cfg['weapon']))
    d = dict(kv)
    mw3 = {}
    if cfg.get('mw3_weapon'):
        mw3 = json.load(open(os.path.join(RED, r'mw3_weapon_stats\mw3_weapons_full.json')))['weapons'][cfg['mw3_weapon']]
        mw3 = mw3.get('fields', mw3)
    set_ = {'gunModel': cfg['view']}
    if cfg.get('mag'):
        set_.update({'attachViewModel7': cfg['mag'],
                     'attachViewModelOffsetX7': '%.4g' % mag_off[0], 'attachViewModelOffsetY7': '%.4g' % mag_off[1],
                     'attachViewModelOffsetZ7': '%.4g' % mag_off[2]})
    for fld, a in cfg['anims'].items():
        set_[fld] = cfg['anim_prefix'] + a
    for fld in cfg['times']:
        set_[fld] = str(mw3[fld])
    for fld, src in cfg['extra'].items():
        set_[fld] = set_[src]
    if cfg.get('stats'):
        set_.update(mw3_stats(mw3))
    if cp:
        set_['camo'] = cp['asset']
    set_.update(cfg.get('fields', {}))
    # BO2 dualclip has dualMag=1 and reloadQuickAddTimeScale=1 (does not scale QuickAddTime by 0.675),
    # so pre-scale reloadQuickAddTime by 0.675 to align even-numbered fast-mag reloads with odd ones.
    if 'reloadQuickAddTime' in set_ and float(set_['reloadQuickAddTime'] or 0) > 0:
        add_t = float(set_.get('reloadAddTime') or set_['reloadQuickAddTime'])
        set_['reloadQuickAddTime'] = ('%.3f' % (add_t * 0.675)).rstrip('0').rstrip('.')
    # MW3 sounds: own sound bank (sounds.py); alias weapons inherit the fields through attachments.make
    snd_sil = None
    if args.gun in SND.GUNS:
        snd_lines, snd_fields, snd_sil, bank = SND.build(args.gun, raw, log)
        lines += snd_lines
        own.add(bank)
        set_.update(snd_fields)
    if cfg.get('world'):
        set_['worldModel'] = cfg['world']
        if cfg.get('world_mag'):
            set_.update({'attachWorldModel7': cfg['world_mag'], 'worldClipModel': cfg['world_mag']})
            for i, k in enumerate('XYZ'):
                set_['attachWorldModelOffset%s7' % k] = '%.4g' % world_mag_off[i]
    # accuracy graphs the weapon points at (Linker wants the files in rawccuracy\<aivsai|aivsplayer>\ when the
    # weapon is an own asset): copy the stock ones from the common_mp dump
    for fld, sub in (('aiVsAiAccuracyGraph', 'aivsai'), ('aiVsPlayerAccuracyGraph', 'aivsplayer')):
        an = dict(kv).get(fld)
        src_ = os.path.join(P.TOOLS, 'dumps', 'common_mp', 'accuracy', sub, an) if an else None
        if src_ and os.path.isfile(src_):
            os.makedirs(os.path.join(raw, 'accuracy', sub), exist_ok=True)
            shutil.copyfile(src_, os.path.join(raw, 'accuracy', sub, an))
            log('accuracy graph %s/%s copied' % (sub, an))
    changes = []
    for k, v in set_.items():
        assert k in d, 'field %s not in BO2 weapon' % k
        if d[k] != v:
            changes.append((k, d[k], v))
    kv = [(k, set_.get(k, v)) for k, v in kv]
    os.makedirs(os.path.join(raw, 'weapons'))
    for k, a, b in changes:
        log('  weapon %-26s %-30s -> %s' % (k, a, b))

    # --- attachments: au_<gun>_*, alias weapons, attachment lists (attachments.py)
    stat_atts = None
    if cfg.get('stock_gun') and not cfg.get('no_attachments'):
        import attachments as AT
        A = json.load(open(os.path.join(work, 'attach.json')))
        has_grip = any(a.startswith('grip_') for a in anims)
        if has_grip != bool(cfg.get('grip_view')):
            raise SystemExit('grip anims (%s) and grip model config (%s) must come together'
                             % (has_grip, bool(cfg.get('grip_view'))))
        # rule 2026-11-18: no MW3 grip anims -> no grip anims and no grip model (grip = stats only)
        gm = {'view': cfg['grip_view'], 'world': cfg['grip_world'], 'view_offset': cfg['tag_foregrip'],
              'world_offset': cfg.get('world_tag_foregrip')
              or tuple(a + b for a, b in zip(cfg['tag_foregrip'], cfg['world_shift']))}             if has_grip else None
        kv, aliases, aus, stat_atts = AT.make(cfg, A['mounts'], kv, anims, gm, None)
        if snd_sil:
            for n, akv in aus.items():
                if any(k in snd_sil and v for k, v in akv):
                    # some stock guns (MP7) repeat the base fire sounds in EVERY au: only the silencer au gets the
                    # silenced alias, the others get the new plain fire alias (found 2026-11-18: all 15 MP7 au sounded silenced)
                    kind = dict(akv).get('attachmentType')
                    src = snd_sil if kind == 'silencer' else {k: snd_fields[k] for k in snd_sil if k in snd_fields}
                    aus[n] = [(k, src[k] if k in src and v else v) for k, v in akv]
                    log('  %s (%s): fire sounds -> %s' % (n, kind, sorted(src.values())))
        os.makedirs(os.path.join(raw, 'attachmentunique'))
        for n, akv in sorted(aus.items()):
            write_wf(os.path.join(raw, 'attachmentunique', n), akv, 'ATTACHMENTUNIQUEFILE')
            lines.append('attachmentunique,%s' % n)
            own.add(n)
        for n, akv in sorted(aliases.items()):
            write_wf(os.path.join(raw, 'weapons', n), akv)
            lines.append('weapon,%s' % n)
            own.add(n)
        if cfg.get('reflex_att'):
            ra = cfg['reflex_att']
            os.makedirs(os.path.join(raw, 'attachment'), exist_ok=True)
            write_wf(os.path.join(raw, 'attachment', ra), AT.reflex_variant(ra), 'ATTACHMENTFILE')
            lines.append('attachment,%s' % ra)
            own.add(ra)
            log('attachment %s: %s' % (ra, AT.REFLEX_VARIANTS[ra]))
        log('attachments: %d au (%s), aliases %s, statstable list "%s"'
            % (len(aus), ' '.join(sorted(a[len('au_%s_' % cfg['gun']):] for a in aus)), sorted(aliases), stat_atts))
    write_wf(os.path.join(raw, 'weapons', cfg['weapon']), kv)
    lines.append('weapon,%s' % cfg['weapon'])
    own.add(cfg['weapon'])

    dw_row = None
    if cfg.get('dw'):
        import dw_build
        dw_row = dw_build.build_dw(cfg, raw, lines, own, kv, mw3, {
            'split_model': split_model, 'write_gltf': write_gltf, 'xmodel_lods': xmodel_lods,
            'matnames': _matnames, 'read_wf': read_wf, 'write_wf': write_wf,
            'REF': REF, 'VANILLA': os.path.join(P.TOOLS, 'WeaponForge', 'vanilla'), 'log': log,
        })

    # --- statstable + localize (from base)
    os.makedirs(os.path.join(raw, 'mp'))
    rows = open(os.path.join(base_in, 'mp', 'statstable.csv'), encoding='latin-1', newline='').read().split('\n')
    if stat_atts is not None:
        for i, r in enumerate(rows):
            c = r.split(',')
            if c[0] == cfg['statstable_key'] and len(c) > 8:
                c[8] = stat_atts
                rows[i] = ','.join(c)
                log('statstable row %s: %s' % (cfg['statstable_key'], rows[i]))
                break
        else:
            raise SystemExit('statstable row %s not found' % cfg['statstable_key'])
    if dw_row:
        dkey, dline = dw_row
        for i, r in enumerate(rows):
            if r.split(',')[0] == dkey:
                rows[i] = dline
                log('statstable dw row %s: %s' % (dkey, dline))
                break
        else:
            raise SystemExit('statstable dw row %s not found' % dkey)
    open(os.path.join(raw, 'mp', 'statstable.csv'), 'w', encoding='latin-1', newline='').write('\n'.join(rows))
    lines.append('stringtable,mp/statstable.csv')
    if cp:
        _build_camo_asset(cp, raw, wg_raw)
        lines.append('camo,%s' % cp['asset'])
        own.add(cp['asset'])
        if wg_raw and os.path.isdir(wg_raw):
            for tbl in ('weaponoptions.csv', 'attachmenttable.csv'):
                shutil.copyfile(os.path.join(wg_raw, 'mp', tbl), os.path.join(raw, 'mp', tbl))
                lines.append('stringtable,mp/%s' % tbl)
                own.add('mp/%s' % tbl)
    shutil.copytree(os.path.join(base_in, 'english'), os.path.join(raw, 'english'))
    lines.append('localize,mod')
    own |= {'mp/statstable.csv', 'mod'}

    # --- link; anything stock that got packed becomes a reference (thin pack)
    refs = []
    for _ in range(6):
        ff, out = link(build, cfg['mod'], refs + lines)
        r = subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--list', ff], capture_output=True, text=True,
                           errors='replace')
        listed = [x.strip() for x in r.stdout.splitlines() if re.match(r'^[a-z_]+, ', x.strip())]
        packed = [(x.split(', ', 1)[0], x.split(', ', 1)[1]) for x in listed if not x.split(', ', 1)[1].startswith(',')]
        foreign = ['%s,,%s' % (t, n) for t, n in packed if n not in own and t not in ('localize',)]
        if not foreign:
            break
        log('stock assets -> references: %d' % len(foreign))
        refs += foreign
    else:
        raise SystemExit('stock assets still packed')
    iwd = os.path.join(build, 'zone_out', cfg['mod'], 'mod.iwd')
    names = {os.path.splitext(os.path.basename(n))[0] for n in zipfile.ZipFile(iwd).namelist()}
    miss = [n for t, n in packed if t == 'image' and n not in names]
    if miss:
        raise SystemExit('images without pixels in mod.iwd: %s' % miss)
    log('mod.ff %d B, mod.iwd %d B, own assets %d, references %d'
        % (os.path.getsize(ff), os.path.getsize(iwd), len(packed), len(listed) - len(packed)))
    for t, n in packed:
        log('   %s, %s' % (t, n))

    # --- read back weapon fields + models
    rb = os.path.join(build, 'readback')
    subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--include-assets', 'weapon,xmodel,xanim', '-o', rb, ff],
                   capture_output=True, text=True, errors='replace')
    w = dict(read_wf(os.path.join(rb, 'weapons', cfg['weapon'])))
    bad = [k for k, v in set_.items() if str(w.get(k)) != v and not _num_eq(w.get(k), v)]
    log('readback weapon: %d fields, mismatched %s' % (len(w), bad))
    nx = len(os.listdir(os.path.join(rb, 'xanim')))
    exp_nx = len(anims) + (len(os.listdir(os.path.join(HERE, 'work', cfg['dw']['gun_key'], 'xanim_dw'))) if cfg.get('dw') else 0)
    log('readback xanims: %d (expected %d)' % (nx, exp_nx))
    for name in [n for n in (cfg['view'], cfg.get('mag'), cfg.get('tacknife_model')) if n]:
        p = os.path.join(rb, 'model_export', name + '_lod0.glb')
        log('readback %s: %s' % (name, 'ok' if os.path.isfile(p) else 'MISSING'))
        if not os.path.isfile(p):
            raise SystemExit('readback model missing: %s' % p)
    if bad or nx != exp_nx:
        raise SystemExit('readback check failed')
    sabl = None
    if args.gun in SND.GUNS:
        bank = SND.GUNS[args.gun]['bank']
        sabl = os.path.join(build, 'zone_out', cfg['mod'], bank + '.sabl')
        if not os.path.isfile(sabl) or os.path.getsize(sabl) < 1024:
            raise SystemExit('sound bank not written: %s' % sabl)
        sb = os.path.join(build, 'readback_snd')
        subprocess.run([os.path.join(OAT, 'Unlinker.exe'), '--include-assets', 'soundbank', '-o', sb, ff],
                       capture_output=True, text=True, errors='replace')
        csvp = os.path.join(sb, 'soundbank', bank + '.aliases.csv')
        got = {ln.split(',', 1)[0] for ln in open(csvp, encoding='latin-1').read().splitlines()[1:]} \
            if os.path.isfile(csvp) else set()
        want = set(SND.GUNS[args.gun]['aliases'])
        nwav = sum(len(fs) for _, _, fs in os.walk(os.path.join(sb, 'sound')))
        log('readback sound bank %s: %d B, aliases %d/%d, audio files %d'
            % (bank, os.path.getsize(sabl), len(got & want), len(want), nwav))
        if got & want != want:
            raise SystemExit('sound bank readback: missing %s' % sorted(want - got))

    if args.install:
        import charpack
        if charpack.game_running():
            raise SystemExit('game is running: close Plutonium first')
        coll_file = os.path.join(paths.TOOLS, 'WeaponForge', 'collections.json')
        coll_children = set()
        if os.path.isfile(coll_file):
            for cdef in json.load(open(coll_file, encoding='utf-8')).values():
                coll_children.update(cdef.get('children', ()))
        game_mod_dir = os.path.join(GAME, 'storage', 't6', 'mods', cfg['mod'])
        if cfg['mod'] in coll_children:
            dst = os.path.join(paths.TOOLS, 'WeaponForge', 'weapon_mods', cfg['mod'])
            if os.path.isdir(game_mod_dir):
                # 2026-11-25: NEVER rmtree a storage mod folder -- the game keeps player data there (mpStats,
                # mpClassSets, games_mp.log).  An rmtree here wiped mp_m320/smaw/rpg_mw3 saves.  Only move the
                # build files out (to _archive), keep the folder and its player data.
                arch = os.path.join(GAME, '_archive', time.strftime('%Y-%m-%d') + '_old_mod_builds', cfg['mod'])
                for rel in ('mod.ff', 'mod.iwd', 'mod.json'):
                    p_ = os.path.join(game_mod_dir, rel)
                    if os.path.isfile(p_):
                        os.makedirs(arch, exist_ok=True)
                        shutil.move(p_, os.path.join(arch, rel))
                for sub in ('', 'sound'):
                    d_ = os.path.join(game_mod_dir, sub)
                    for f_ in (os.listdir(d_) if os.path.isdir(d_) else []):
                        if f_.endswith('.sabl'):
                            os.makedirs(os.path.join(arch, sub), exist_ok=True)
                            shutil.move(os.path.join(d_, f_), os.path.join(arch, sub, f_))
        else:
            dst = game_mod_dir
        os.makedirs(dst, exist_ok=True)
        shutil.copyfile(ff, os.path.join(dst, 'mod.ff'))
        shutil.copyfile(iwd, os.path.join(dst, 'mod.iwd'))
        if sabl:
            # where Plutonium looks for a mod zone's bank is not confirmed: mod folder and mod\sound\
            shutil.copyfile(sabl, os.path.join(dst, os.path.basename(sabl)))
            os.makedirs(os.path.join(dst, 'sound'), exist_ok=True)
            shutil.copyfile(sabl, os.path.join(dst, 'sound', os.path.basename(sabl)))
        json.dump({'name': cfg['mod'], 'author': 'MW3Port', 'version': '0.2',
                   'description': 'MW3 %s: model, animations, sounds (personal use only)' % args.gun.upper()},
                  open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'))
        log('installed ->', dst)


def _num_eq(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-4
    except (TypeError, ValueError):
        return False


if __name__ == '__main__':
    main()
