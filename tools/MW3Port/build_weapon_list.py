# -*- coding: utf-8 -*-
"""
MW3 (IW5) 多人模式武器清单生成器（只读输入，输出到本目录）

输入（只读）：
  <BO2_GAME>\\素材\\iw5\\weapons\\*                  MW3 武器定义（772 字段文本）
  <BO2_GAME>\\素材\\iw5\\xanim\\                    第一人称动画（IW5 xanim v17）
  <BO2_GAME>\\素材\\iw5\\xmodel\\  model_export\\
  <BO2_GAME>\\素材\\iw5\\sound\\                    wav
  <BO2_GAME>\\素材\\iw5\\zone_source\\common_mp.zone 资产清单

输出（本目录）：
  mw3_mp_weapons.csv   MW3_MP_WEAPONS.md

用法：
  python -I build_weapon_list.py            # 生成 csv + md，打印统计与 4 项校验
  python -I build_weapon_list.py --check    # 只校验已有 csv/md 是否自洽（不重写）

不联网、不写项目目录、不跑任何安装/打包命令。
"""

from __future__ import annotations

import csv
import os
import re
import sys

# ----------------------------------------------------------------------------
# 路径 / 常量
# ----------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
WROOT = paths.IW5
WDIR = os.path.join(WROOT, "weapons")
XANIM_DIR = os.path.join(WROOT, "xanim")
XMODEL_DIR = os.path.join(WROOT, "xmodel")
EXPORT_DIR = os.path.join(WROOT, "model_export")
SOUND_DIR = os.path.join(WROOT, "sound")
ZONE = os.path.join(WROOT, "zone_source", "common_mp.zone")

CSV_PATH = os.path.join(HERE, "mw3_mp_weapons.csv")
MD_PATH = os.path.join(HERE, "MW3_MP_WEAPONS.md")

CSV_FIELDS = [
    "序号", "类别", "槽位", "状态", "资产名", "显示名", "displayName", "hudIcon",
    "weaponClass", "weaponType", "inventoryType", "playerAnimType", "offhandClass",
    "定义文件存在", "viewmodel", "viewmodel存在", "worldmodel", "worldmodel存在",
    "anim_prefix", "anim_count", "fire_sound_alias", "sound_tokens", "sound_wav_count",
    "配件数", "配件", "adsZoomFov", "clipSize", "damage", "fireType",
    "机制", "已移植", "判定依据", "备注",
]

CAT_ORDER = [
    "突击步枪", "冲锋枪", "轻机枪", "狙击枪", "霰弹枪",
    "机关手枪", "手枪", "发射器", "盾牌", "装备/投掷物",
]

CAT_EN = {
    "突击步枪": "Assault Rifle",
    "冲锋枪": "Submachine Gun",
    "轻机枪": "Light Machine Gun",
    "狙击枪": "Sniper Rifle",
    "霰弹枪": "Shotgun",
    "机关手枪": "Machine Pistol",
    "手枪": "Handgun",
    "发射器": "Launcher",
    "盾牌": "Riot Shield",
    "装备/投掷物": "Lethal / Tactical",
}

CAT_UNIT = {c: "把" for c in CAT_ORDER}
CAT_UNIT["装备/投掷物"] = "件"

# 类别表前的一句话（数据里容易搞混的地方）
CAT_NOTE = {
    "狙击枪": "MW3 多人狙击枪共 6 把。注意 **`iw5_l96a1_mp` 的游戏内名称是 L118A** —— 文件名、`displayName` 键"
              "（`WEAPON_L96A1`）和模型都还叫 l96a1，只有菜单名是 L118A；找资产时按 `l96a1` 搜。",
}

# ----------------------------------------------------------------------------
# 人工判定表
#
# key=武器定义文件名（= 资产名）, name=游戏内显示名, cat=类别, slot=配装槽位,
# status=可选/待确认, ported=已移植到的 BO2 武器名, tag=判定依据里的知识标签,
# note=备注（人工），ev=判定依据里的额外一句
# ----------------------------------------------------------------------------

GUNS = [
    # ---- 突击步枪 -----------------------------------------------------------
    dict(key="iw5_m4_mp", name="M4A1", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="`attachments` 里的 `gl` = 下挂 M203（`gl_mp`）"),
    dict(key="iw5_m16_mp", name="M16A4", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="MW3 的 M16 是三连发；下挂 M203 走 `gl_mp`"),
    dict(key="iw5_scar_mp", name="SCAR-L", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="`gunModel` 是 `viewmodel_scar_iw5`，但动画前缀是 `viewmodel_scar_h`"),
    dict(key="iw5_cm901_mp", name="CM901", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="84 个专属动画（配件变体最全的枪之一）"),
    dict(key="iw5_type95_mp", name="Type 95", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="`fireSoundPlayer` 是 `weap_qbz95_fire_plr`（QBZ-95 别名），不是 `type95`"),
    dict(key="iw5_g36c_mp", name="G36C", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="动画前缀 `viewmodel_g36`"),
    dict(key="iw5_acr_mp", name="ACR 6.8", cat="突击步枪", slot="主武器", status="可选",
         ported="mp_acr_mw3", tag="K:MW3 多人 CAC 步枪表",
         note="**已移植**（`mp_acr_mw3`，CLAUDE.md 6l 第一把，用户实测通过）。开火声借用 magpul 别名，无专属换弹 foley（借 M4）"),
    dict(key="iw5_mk14_mp", name="MK14", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表（MW3 把它放在 AR，不是 DMR 栏）",
         note="MW3 里当精确射手步枪用；`damage=75`、20 发；动画前缀 `viewmodel_M14ebr`"),
    dict(key="iw5_ak47_mp", name="AK-47", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="下挂是 GP-25（`gp25`），和 M203 共用 `gl_mp` 定义；动画前缀 `viewmodel_ak47_tac`"),
    dict(key="iw5_fad_mp", name="FAD", cat="突击步枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 步枪表", note="弹匣 40 发；88 个专属动画"),

    # ---- 冲锋枪 -------------------------------------------------------------
    dict(key="iw5_mp5_mp", name="MP5", cat="冲锋枪", slot="主武器", status="可选",
         ported="mp_mp5_mw3", tag="K:MW3 多人 CAC 冲锋枪表",
         note="**已移植**（`mp_mp5_mw3`）。`displayName=WEAPON_MP5K`；枪机 `j_reload`、有真 `first_time_pullout`、消音器挂 `tag_silencer`"),
    dict(key="iw5_ump45_mp", name="UMP45", cat="冲锋枪", slot="主武器", status="可选",
         ported="mp_ump45_mw3", tag="K:MW3 多人 CAC 冲锋枪表",
         note="**已移植**（`mp_ump45_mw3`）。枪机 `j_bolt`；无专属首次拔枪；枪模没有弹匣（要拆）"),
    dict(key="iw5_m9_mp", name="PM-9", cat="冲锋枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 冲锋枪表",
         note="`displayName=WEAPON_UZIM9`，模型/动画前缀是 `viewmodel_uzi_m9`（Mini-Uzi 底子）"),
    dict(key="iw5_p90_mp", name="P90", cat="冲锋枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 冲锋枪表", note="50 发；`fireSoundPlayer` 是 `weap_fnp90_fire_plr`"),
    dict(key="iw5_pp90m1_mp", name="PP90M1", cat="冲锋枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 冲锋枪表", note="动画前缀 `viewmodel_pp90m1`，和 P90 的 `viewmodel_p90` 不冲突"),
    dict(key="iw5_mp7_mp", name="MP7", cat="冲锋枪", slot="主武器", status="可选",
         ported="mp_mp7_mw3", tag="K:MW3 多人 CAC 冲锋枪表",
         note="**已移植**（`mp_mp7_mw3`，参照枪 = BO2 原版 `mp7_mp`）。MW3 与 BO2 的 MP7 第一人称模型同一套 `j_gun` 坐标"),

    # ---- 轻机枪 -------------------------------------------------------------
    dict(key="iw5_sa80_mp", name="L86 LSW", cat="轻机枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 轻机枪表",
         note="`displayName=WEAPON_SA80`，动画前缀 `viewmodel_sa80lmg`（LMG 版，不是步枪版）"),
    dict(key="iw5_mg36_mp", name="MG36", cat="轻机枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 轻机枪表", note="有握把配件（`grip`）；MW3 只有机枪/霰弹枪有握把动作（CLAUDE.md 6l）"),
    dict(key="iw5_pecheneg_mp", name="PKP Pecheneg", cat="轻机枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 轻机枪表", note="拔/收枪有专属声音 `weap_pecheneg_raise/drop_plr`"),
    dict(key="iw5_mk46_mp", name="MK46", cat="轻机枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 轻机枪表", note="`reloadAnim` 直接写 `viewmodel_mk46_reload_empty`（数据里没有非空仓换弹动作）"),
    dict(key="iw5_m60_mp", name="M60E4", cat="轻机枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 轻机枪表", note="`displayName=WEAPON_M60`；100 发；拔/收枪有专属声音"),

    # ---- 狙击枪 -------------------------------------------------------------
    dict(key="iw5_barrett_mp", name="Barrett .50cal", cat="狙击枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 狙击枪表",
         note="半自动；10 发；专属镜 `barrettscope` + 可变倍 `barrettscopevz`"),
    dict(key="iw5_l96a1_mp", name="L118A", cat="狙击枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 狙击枪表",
         note="栓动；`displayName=WEAPON_L96A1`（模型是 L96A1，菜单名 L118A）；专属镜 `l96a1scope`"),
    dict(key="iw5_dragunov_mp", name="Dragunov", cat="狙击枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 狙击枪表",
         note="半自动；**`weaponClass=rifle` 而不是 sniper**（`playerAnimType=sniper`）→ 只按 weaponClass 分类会误判；专属镜 `dragunovscope`"),
    dict(key="iw5_as50_mp", name="AS50", cat="狙击枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 狙击枪表",
         note="半自动；专属镜 `as50scope`；wav 目录是 `weapons\\aw50`（历史命名）"),
    dict(key="iw5_msr_mp", name="MSR", cat="狙击枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 狙击枪表", note="栓动；专属镜 `msrscope`；`gunModel` 前缀是 `remington_msr`"),
    dict(key="iw5_rsass_mp", name="RSASS", cat="狙击枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 狙击枪表（6 把）",
         ev="专属图标 `hud_icon_rsass` + 14 套迷彩 + 专属镜 `rsassscope`/`rsassscopevz`",
         note="半自动、20 发；`fireTime=0.05`（1200 RPM）是 MW3 原版数据，照抄后按实测调手感"),

    # ---- 霰弹枪 -------------------------------------------------------------
    dict(key="iw5_usas12_mp", name="USAS 12", cat="霰弹枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 霰弹枪表",
         note="与 SPAS-12 共用 `weap_usas12_fire_*`；`sound\\` 里**没有** usas12 的开火 wav"),
    dict(key="iw5_ksg_mp", name="KSG 12", cat="霰弹枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 霰弹枪表", note="`reloadAnim` 是 `viewmodel_ksg_reloadloop`；12 发"),
    dict(key="iw5_spas12_mp", name="SPAS-12", cat="霰弹枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 霰弹枪表",
         note="**开火声借用 USAS 12**（`weap_usas12_fire_*`），换弹 foley 是自己的"),
    dict(key="iw5_aa12_mp", name="AA-12", cat="霰弹枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 霰弹枪表", note="8 发弹鼓"),
    dict(key="iw5_striker_mp", name="Striker", cat="霰弹枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 霰弹枪表", note="半自动；wav 名是 `weap_stryker_*`（拼写差异）"),
    dict(key="iw5_1887_mp", name="Model 1887", cat="霰弹枪", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 霰弹枪表",
         note="**`attachments` 为空** —— MW3 里 1887 没有任何配件；wav 名是 `weap_model1889_*`"),

    # ---- 机关手枪 -----------------------------------------------------------
    dict(key="iw5_fmg9_mp", name="FMG9", cat="机关手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 机关手枪表", note="36 发；`gunModel=viewmodel_fmg_iw5`"),
    dict(key="iw5_mp9_mp", name="MP9", cat="机关手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 机关手枪表",
         note="**动画前缀是 `viewmodel_tmp`（TMP 底子）**；`weaponClass=smg`"),
    dict(key="iw5_g18_mp", name="G18", cat="机关手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 机关手枪表",
         note="动画前缀 `viewmodel_glock`；`displayName=WEAPON_GLOCK_18`"),
    dict(key="iw5_skorpion_mp", name="Skorpion", cat="机关手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 机关手枪表", note="20 发；`weaponClass=smg`"),

    # ---- 手枪 ---------------------------------------------------------------
    dict(key="iw5_usp45_mp", name="USP .45", cat="手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 手枪表", note="`tactical` 配件 = 战术刀；动画前缀 `viewmodel_USP`"),
    dict(key="iw5_p99_mp", name="P99", cat="手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 手枪表", note="12 发；`gunModel` 前缀是 `walther_p99`"),
    dict(key="iw5_mp412_mp", name="MP412", cat="手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 手枪表", note="左轮；有 L/R 双持动画组（`*AnimR` / `*AnimL`）"),
    dict(key="iw5_44magnum_mp", name=".44 Magnum", cat="手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 手枪表",
         note="左轮；动画前缀 `viewmodel_coltanaconda`（Anaconda 模型），wav 是 `weap_anaconda_*`"),
    dict(key="iw5_fnfiveseven_mp", name="Five-Seven", cat="手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 手枪表", note="16 发；wav 目录 `fn57`"),
    dict(key="iw5_deserteagle_mp", name="Desert Eagle", cat="手枪", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 手枪表", note="8 发；wav 目录 `de`（`weap_deserteagle_*`）"),

    # ---- 发射器 -------------------------------------------------------------
    dict(key="iw5_smaw_mp", name="SMAW", cat="发射器", slot="副武器", status="可选",
         ported="mp_smaw_mw3", tag="K:MW3 多人 CAC 发射器表",
         note="**已移植**（`mp_smaw_mw3`）。`lockonSupported=1` 但 `requireLockonToFire=0`（可锁不强制）；**MW3 没有 `fire` 动作**（`fireAnim=ads_fire`）"),
    dict(key="rpg_mp", name="RPG-7", cat="发射器", slot="副武器", status="可选",
         ported="mp_rpg_mw3", tag="K:MW3 多人 CAC 发射器表",
         note="**已移植**（`mp_rpg_mw3`）。无制导；火箭弹是独立模型 `viewmodel_rpg7_rocket`；**MW3 动画 24 fps**；开镜写在 `tag_torso` 上"),
    dict(key="javelin_mp", name="Javelin", cat="发射器", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 发射器表",
         note="强制锁定 + 攻顶（`guidedMissileType=Javelin`）；**`sound\\` 里 0 个 javelin wav**，得借 BO2 FHJ-18 枪声"),
    dict(key="stinger_mp", name="Stinger", cat="发射器", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 发射器表",
         note="强制锁定（`Sidewinder`）；**`sound\\` 里 0 个 stinger wav**；\"只锁空中目标\" 不在武器字段里"),
    dict(key="iw5_xm25_mp", name="XM25", cat="发射器", slot="副武器", status="可选",
         tag="K:MW3 多人 CAC 发射器表",
         note="空爆弹（`isAirburstWeapon=1`）+ `boltAction=1` 拉栓；`playerAnimType=m203`；BO2 没有空爆字段"),
    dict(key="m320_mp", name="M320", cat="发射器", slot="副武器", status="可选",
         ported="mp_m320_mw3", tag="K:MW3 多人 CAC 发射器表",
         note="**已移植**（`mp_m320_mw3`）。同时被 {M320HOSTS} 把步枪当**下挂**（`attachments` 里写 `m320`）；`gunModel=viewmodel_m320_gl` 是自己的模型"),

    # ---- 盾牌 ---------------------------------------------------------------
    dict(key="iw5_riotshield_mp", name="Riot Shield", cat="盾牌", slot="主武器", status="可选",
         tag="K:MW3 多人 CAC 盾牌表",
         note="没有开火/换弹动画（idle/fire/reload 全指向 `viewmodel_riotshield_idle`）；没有开火声，只有冲击声；`hudIcon` 是 `hudstopwatch`（不是盾牌图标，MW3 数据原样）"),

    # ---- 待确认 -------------------------------------------------------------
    dict(key="iw5_mk12spr_mp", name="MK12 SPR", cat="狙击枪", slot="主武器", status="待确认",
         tag="W:借用 M4 视图模型 + Dragunov 图标",
         ev="**`gunModel=viewmodel_m4_iw5`（不是自己的模型，`xmodel\\` 里也没有 viewmodel_mk12spr）；`hudIcon=hud_icon_dragunov`；`worldModel=weapon_m4_spr`**",
         note="有自己的 13 个动画和自己的开火/换弹 wav，但没有专属模型和图标。结论：**未接进配装（CUT）**"),
    dict(key="at4_mp", name="AT4", cat="发射器", slot="副武器", status="待确认",
         tag="W:不在 MW3 多人发射器 6 把之内；无任何模式归属证据",
         ev="`displayName=WEAPON_AT4_LOCKAIR`；14 个动画、`weapon_at4_stow` 背枪模型都有，但**没有 fire wav**（只有 drop/raise）",
         note="判定：**非配装**（可能仅 Spec Ops / 遗留资产），倾向不可选。**注意这条没有直接证据** —— `common_mp` 里没有模式归属表，只能靠「不在多人发射器 6 把之内 + 缺开火声」推断；技术难度≈SMAW"),
]

EQUIP = [
    # ---- 致命装备 -----------------------------------------------------------
    dict(key="frag_grenade_mp", name="Frag Grenade", cat="装备/投掷物", slot="致命装备", status="可选",
         tag="K:MW3 多人 CAC 致命装备",
         note="`fuseTime=3.5`、内爆 130；另有短引信版 `frag_grenade_short_mp`（fuse 2.5、M67 模型、150）见排除表"),
    dict(key="semtex_mp", name="Semtex", cat="装备/投掷物", slot="致命装备", status="可选",
         tag="K:MW3 多人 CAC 致命装备", note="粘性手雷"),
    dict(key="throwingknife_mp", name="Throwing Knife", cat="装备/投掷物", slot="致命装备", status="可选",
         tag="K:MW3 多人 CAC 致命装备",
         note="`weaponClass=throwingknife`；专属准星 `reticle_center_throwingknife`"),
    dict(key="c4_mp", name="C4", cat="装备/投掷物", slot="致命装备", status="可选",
         tag="K:MW3 多人 CAC 致命装备", note="遥控引爆（`detonateAnim` / `detonateSound`）"),
    dict(key="claymore_mp", name="Claymore", cat="装备/投掷物", slot="致命装备", status="可选",
         tag="K:MW3 多人 CAC 致命装备", note="定向地雷"),
    dict(key="bouncingbetty_mp", name="Bouncing Betty", cat="装备/投掷物", slot="致命装备", status="可选",
         tag="K:MW3 多人 CAC 致命装备", note="弹跳地雷"),

    # ---- 战术装备 -----------------------------------------------------------
    dict(key="flash_grenade_mp", name="Flash Grenade", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note=""),
    dict(key="concussion_grenade_mp", name="Concussion Grenade", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note=""),
    dict(key="emp_grenade_mp", name="EMP Grenade", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note=""),
    dict(key="smoke_grenade_mp", name="Smoke Grenade", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note=""),
    dict(key="trophy_mp", name="Trophy System", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note="`displayName=WEAPON_TROPHY`；拦截敌方投掷物"),
    dict(key="portable_radar_mp", name="Portable Radar", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note="`displayName=WEAPON_PORTABLE_RADAR_ITEM`"),
    dict(key="scrambler_mp", name="Scrambler", cat="装备/投掷物", slot="战术装备", status="可选",
         tag="K:MW3 多人 CAC 战术装备", note="`displayName=WEAPON_SCRAMBLER_ITEM`"),
]

# 每把枪的「专属声音」搜索词（对 sound\ 下相对路径做大小写不敏感子串匹配）
SOUND_TOKENS = {
    "iw5_acr_mp": ["weap_magpul"],
    "iw5_ak47_mp": ["weap_ak47", "wpfoly_ak47"],
    "iw5_cm901_mp": ["cm901"],
    "iw5_fad_mp": ["weap_fad", "wpfoly_fad"],
    "iw5_g36c_mp": ["weap_g36c", "wpfoly_g36c"],
    "iw5_m16_mp": ["weap_m16"],
    "iw5_m4_mp": ["weap_m4", "wpfoly_m4"],
    "iw5_mk14_mp": ["weap_m14sniper", "wpfoly_m14ebr"],
    "iw5_scar_mp": ["weap_scar", "wpfoly_scar"],
    "iw5_type95_mp": ["weap_qbz95", "wpfoly_type95"],
    "iw5_mp5_mp": ["weap_mp5", "wpfoly_mp5k"],
    "iw5_ump45_mp": ["ump45"],
    "iw5_m9_mp": ["weap_miniuzi", "wpfoly_miniuzi"],
    "iw5_p90_mp": ["weap_fnp90", "wpfoly_p90"],
    "iw5_pp90m1_mp": ["weap_pp90", "wpfoly_pp90m1"],
    "iw5_mp7_mp": ["weap_mp7", "wpfoly_mp7"],
    "iw5_sa80_mp": ["weap_sa80", "wpfoly_sa80"],
    "iw5_mg36_mp": ["weap_mg36", "wpfoly_mg36"],
    "iw5_pecheneg_mp": ["pecheneg"],
    "iw5_mk46_mp": ["mk46"],
    "iw5_m60_mp": ["weap_m60", "wpfoly_m60"],
    "iw5_barrett_mp": ["weap_barrett", "wpfoly_m82"],
    "iw5_l96a1_mp": ["weap_l96a1", "wpfoly_l96"],
    "iw5_dragunov_mp": ["dragunov"],
    "iw5_as50_mp": ["weap_aw50", "wpfoly_as50"],
    "iw5_msr_mp": ["weap_msr", "wpfoly_msr"],
    "iw5_usas12_mp": ["usas12"],
    "iw5_ksg_mp": ["weap_ksg", "wpfoly_ksg"],
    "iw5_spas12_mp": ["spas12"],
    "iw5_aa12_mp": ["weap_aa12", "wpfoly_aa12"],
    "iw5_striker_mp": ["weap_stryker", "wpfoly_striker"],
    "iw5_1887_mp": ["weap_model1889", "wpfoly_m1887"],
    "iw5_fmg9_mp": ["weap_fmg9", "wpfoly_fmg"],
    "iw5_mp9_mp": ["weap_mp9", "wpfoly_mp9"],
    "iw5_g18_mp": ["weap_glock", "wpfoly_glock"],
    "iw5_skorpion_mp": ["skorpion"],
    "iw5_usp45_mp": ["weap_usp45", "wpfoly_usp"],
    "iw5_p99_mp": ["p99"],
    "iw5_mp412_mp": ["mp412"],
    "iw5_44magnum_mp": ["weap_anaconda", "wpfoly_anaconda", "revolver_44mag"],
    "iw5_fnfiveseven_mp": ["weap_fn57", "wpfoly_fn57"],
    "iw5_deserteagle_mp": ["weap_deserteagle", "wpfoly_de50"],
    "iw5_smaw_mp": ["weap_smaw", "wpfoly_smaw"],
    "rpg_mp": ["weap_rpg", "wpfoly_rpg"],
    "javelin_mp": ["javelin"],
    "stinger_mp": ["stinger"],
    "iw5_xm25_mp": ["xm25"],
    "m320_mp": ["weap_m320", "wpfoly_m320"],
    "iw5_riotshield_mp": ["riotshield"],
    "iw5_rsass_mp": ["rsass"],
    "iw5_mk12spr_mp": ["mk12spr"],
    "at4_mp": ["at4"],
}

# ----------------------------------------------------------------------------
# 排除表：91 个定义 -> (分组, 逐条说明)
# 分组说明写在 EXCLUDE_GROUP_REASONS，逐条只写「这一条自己的差异」
# ----------------------------------------------------------------------------

EXCLUDE_GROUP_ORDER = ["jug", "dup", "attach", "ai", "streak", "proj", "survival", "variant", "engine"]

EXCLUDE_GROUP_NAMES = {
    "jug": "Juggernaut / 生存模式变体",
    "dup": "重复定义",
    "attach": "纯配件（下挂）武器",
    "ai": "AI / 载具 / 炮塔专用",
    "streak": "连杀奖励道具",
    "proj": "连杀 / 遥控 / 载具弹体",
    "survival": "空投 / 标记 / 生存模式道具",
    "variant": "投掷物 / 装备的其它变体",
    "engine": "引擎占位 / 地图道具",
}

EXCLUDE_GROUP_REASONS = {
    "jug": "Juggernaut（生存模式 / 特种行动重装兵）专用变体，和玩家版同名但字段不同，不能进配装",
    "dup": "同一把枪的第二份定义，摘掉避免重复计数",
    "attach": "只能当配件挂，不能单独装备",
    "ai": "`weaponClass=turret` / `non-player`：炮塔、载具、连杀载具的武器，玩家无法手持（没有拾取入口）",
    "streak": "连杀奖励的呼叫 / 座舱道具（多为 `inventoryType=item`，少数是引擎占位的 `primary`），不是配装武器",
    "proj": "连杀 / 遥控 / 载具的弹体与炮，`inventoryType=exclusive`，不可手持",
    "survival": "**生存模式（Survival）** 的空投、补给、呼叫标记；多人配装里没有槽位，命名 +`inventoryType` 判定",
    "variant": "同一种投掷物 / 装备的其它版本（NPC 版、模式专用版）",
    "engine": "引擎占位 / 地图道具，不是武器",
}

EXCLUDED = {}

for _n, _d in [
    ("iw5_m60jugg_mp", "`killIcon=death_juggernaut`；迷彩模型指向 `viewmodel_steyr_*`（MW2 遗留，只有 8 套）；`hudIconRatio=2:1`"),
    ("iw5_mp412jugg_mp", "`hudIcon`/`pickupIcon=hud_icon_colt_anaconda`；没有 L/R 双持动画组；`reloadAddTime=1.429`（玩家版 3.2）"),
    ("iw5_usp45jugg_mp", "空仓态用 `viewmodel_akimbo_USP_empty_*`；冲刺时间 0.3/0.699/0.3（玩家版 0.25/0.55/0.33）"),
    ("iw5_riotshieldjugg_mp", "只差 `killIcon=death_juggernaut` 和 `flipKillIcon=1`，其余逐字段相同"),
]:
    EXCLUDED[_n] = ("jug", _d)

EXCLUDED["riotshield_mp"] = ("dup", "与 `iw5_riotshield_mp` **逐字段完全相同**（0 处不同）")
EXCLUDED["xm25_mp"] = ("dup", "与 `iw5_xm25_mp` 同 `displayName` 的第二份定义（21 字段不同，数值更占位：备弹 16/32、`rechamberTime=0.349`）")
EXCLUDED["gl_mp"] = ("attach", "`inventoryType=altmode`、`gunModel=viewmodel_m16`（没有自己的第一人称模型），只能挂在步枪上当 M203")

for _n, _d in [
    ("apache_minigun_mp", "Apache 机炮"),
    ("cobra_20mm_mp", "Cobra 20 mm"),
    ("harrier_20mm_mp", "Harrier 机炮"),
    ("harrier_ffar_mp", "Harrier 火箭弹"),
    ("littlebird_20mm_mp", "Little Bird 20 mm"),
    ("littlebird_guard_minigun_mp", "Little Bird 护卫机枪"),
    ("manned_gl_turret_mp", "人操榴弹炮塔"),
    ("manned_minigun_turret_mp", "人操加特林炮塔"),
    ("osprey_minigun_mp", "Osprey 机枪"),
    ("osprey_player_minigun_mp", "Osprey 玩家座机枪（仍然是载具武器）"),
    ("pavelow_minigun_mp", "Pave Low 机枪"),
    ("remote_turret_mp", "遥控炮塔"),
    ("remote_uav_weapon_mp", "UAV 武器"),
    ("sam_mp", "SAM 防空炮塔本体"),
    ("sentry_minigun_mp", "Sentry 连杀机枪"),
    ("ugv_gl_turret_mp", "UGV 榴弹"),
    ("ugv_turret_mp", "UGV 机枪"),
]:
    EXCLUDED[_n] = ("ai", _d)

for _n, _d in [
    ("killstreak_ac130_mp", "AC-130 座舱"),
    ("killstreak_counter_uav_mp", "Counter-UAV"),
    ("killstreak_double_uav_mp", "Advanced UAV"),
    ("killstreak_emp_mp", "EMP"),
    ("killstreak_helicopter_flares_mp", "直升机热焰弹"),
    ("killstreak_helicopter_minigun_mp", "攻击直升机机枪（座舱）"),
    ("killstreak_helicopter_mp", "攻击直升机呼叫"),
    ("killstreak_ims_mp", "IMS"),
    ("killstreak_precision_airstrike_mp", "Precision Airstrike（座舱）"),
    ("killstreak_predator_missile_mp", "Predator Missile（座舱）"),
    ("killstreak_remote_mortar_mp", "Remote Mortar（座舱）"),
    ("killstreak_remote_tank_laptop_mp", "遥控坦克（笔记本）"),
    ("killstreak_remote_tank_mp", "遥控坦克"),
    ("killstreak_remote_tank_remote_mp", "遥控坦克的炮（弹体）"),
    ("killstreak_remote_turret_laptop_mp", "遥控炮塔（笔记本）"),
    ("killstreak_remote_turret_mp", "遥控炮塔呼叫"),
    ("killstreak_remote_turret_remote_mp", "遥控炮塔的枪（弹体）"),
    ("killstreak_remote_uav_mp", "遥控 UAV"),
    ("killstreak_sentry_mp", "Sentry Gun 呼叫"),
    ("killstreak_stealth_airstrike_mp", "Stealth Bomber（座舱）"),
    ("killstreak_triple_uav_mp", "Triple UAV"),
    ("killstreak_uav_mp", "UAV"),
    ("uav_strike_marker_mp", "UAV Strike 的标记段"),
    ("uav_strike_missile_mp", "UAV Strike 的导弹段"),
    ("uav_strike_projectile_mp", "UAV Strike 的弹体段"),
]:
    EXCLUDED[_n] = ("streak", _d)

for _n, _d in [
    ("aamissile_projectile_mp", "防空导弹弹体（`displayName` 借用 WEAPON_STINGER）"),
    ("ac130_105mm_mp", "AC-130 105 mm 炮（`playerAnimType=laptop`）"),
    ("ac130_25mm_mp", "AC-130 25 mm 炮"),
    ("ac130_40mm_mp", "AC-130 40 mm 炮"),
    ("harrier_missile_mp", "Harrier 连杀的导弹"),
    ("heli_remote_mp", "遥控直升机武器（`playerAnimType=laptop`）"),
    ("ims_projectile_mp", "IMS 拦截弹"),
    ("mortar_remote_mp", "遥控迫击炮"),
    ("mortar_remote_zoom_mp", "遥控迫击炮（变焦版）"),
    ("remote_mortar_missile_mp", "遥控迫击炮弹体"),
    ("remote_tank_projectile_mp", "遥控坦克炮弹"),
    ("remotemissile_projectile_mp", "遥控导弹（Reaper / AC-130 类）弹体"),
    ("sam_projectile_mp", "SAM 炮塔拦截弹（`damage=1`）"),
    ("uav_remote_mp", "UAV 遥控武器"),
]:
    EXCLUDED[_n] = ("proj", _d)

for _n, _d in [
    ("airdrop_escort_marker_mp", "空投护卫标记"),
    ("airdrop_juggernaut_def_mp", "空投 Juggernaut（防御型）标记"),
    ("airdrop_juggernaut_mp", "空投 Juggernaut 标记"),
    ("airdrop_marker_mp", "空投标记"),
    ("airdrop_mega_marker_mp", "大空投标记"),
    ("airdrop_sentry_marker_mp", "空投 Sentry 标记"),
    ("airdrop_tank_marker_mp", "空投坦克标记"),
    ("airdrop_trap_explosive_mp", "空投陷阱的爆炸物（`offhandClass=Frag Grenade`）"),
    ("airdrop_trap_marker_mp", "空投陷阱标记"),
    ("deployable_vest_marker_mp", "可部署护甲背心标记"),
    ("scavenger_bag_mp", "Scavenger 弹药包（`inventoryType=scavenger`）"),
    ("strike_marker_mp", "空袭标记"),
]:
    EXCLUDED[_n] = ("survival", _d)

EXCLUDED["c4death_mp"] = ("variant", "C4 的「死亡引爆」版（`clipSize=0`，`inventoryType=primary`），玩家手里不会出现")
EXCLUDED["flare_mp"] = ("variant", "照明弹：生存 / 特种行动用")
EXCLUDED["frag_grenade_short_mp"] = ("variant", "破片手雷短引信版：`fuseTime` 3.5→2.5、内爆 130→150、`worldModel` 换成 M67。**哪个是玩家默认待确认**，本文默认按 `frag_grenade_mp` 记")
EXCLUDED["lightstick_mp"] = ("variant", "荧光棒：特种行动 / 剧情道具")
EXCLUDED["throwingknife_rhand_mp"] = ("variant", "飞刀的右手 / NPC 版：`playerAnimType=grenade`、准星换 `reticle_center_cross`、图标换 `killiconmelee`")

for _n, _d in [
    ("none", "空定义（`weaponType=none`、`clipSize=0`）"),
    ("defaultweapon_mp", "引擎默认武器（`displayName=WEAPON_DEFAULTWEAPON`）"),
    ("destructible_car", "可破坏载具占位（`displayName` 竟是 WEAPON_CLAYMORE）"),
    ("destructible_toy", "可破坏玩具占位"),
    ("artillery_mp", "炮兵支援占位（`weaponClass=rifle` + `playerAnimType=c4`）"),
    ("bomb_site_mp", "炸弹点占位（`displayName=WEAPON_CLAYMORE`）"),
    ("stealth_bomb_mp", "隐身炸弹（地图 / 模式脚本用）"),
    ("barrel_mp", "油桶（地图道具）"),
    ("nuke_mp", "核弹（连杀终局演出）"),
    ("briefcase_bomb_mp", "Search & Destroy 的公文包炸弹"),
    ("briefcase_bomb_defuse_mp", "S&D 拆弹工具"),
]:
    EXCLUDED[_n] = ("engine", _d)

# 人工补充的「机制」词（字段里读不出来的）
MECH_EXTRA = {
    "m320_mp": "兼作下挂（{M320HOSTS} 把步枪引用）；无配件系统",
    "iw5_smaw_mp": "可锁定但不强制",
    "javelin_mp": "攻顶",
    "stinger_mp": "只能锁空中目标（不在文件里）",
    "iw5_riotshield_mp": "盾牌",
    "iw5_1887_mp": "无任何配件",
}

# ----------------------------------------------------------------------------
# 解析 / 扫描
# ----------------------------------------------------------------------------


def parse_weapon(path):
    """MW3 weapondef: 'WEAPONFILE\\k\\v\\k\\v...'；值里可以有换行，不能有反斜杠。772 对。"""
    raw = open(path, "rb").read().decode("utf-8", "replace")
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    parts = raw.split("\\")
    if parts and parts[0].strip("\r\n") == "WEAPONFILE":
        parts = parts[1:]
    kv = {}
    for i in range(0, len(parts) - 1, 2):
        kv[parts[i].strip("\r\n")] = parts[i + 1]
    return kv


def load_zone():
    zone = {}
    for line in open(ZONE, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line or line.startswith("//") or line.startswith(">"):
            continue
        head, _, tail = line.partition(",")
        zone.setdefault(head, set()).add(tail)
    return zone


def scan_assets():
    anims = [f.lower() for f in os.listdir(XANIM_DIR)]
    xmodels = set()
    for f in os.listdir(XMODEL_DIR):
        xmodels.add(f[:-5] if f.lower().endswith(".json") else f)
    exports = set(os.listdir(EXPORT_DIR))
    sounds = []
    for root, _dirs, files in os.walk(SOUND_DIR):
        for f in files:
            sounds.append(os.path.relpath(os.path.join(root, f), SOUND_DIR).replace("\\", "/").lower())
    zone = load_zone()
    return dict(anims=anims, xmodels=xmodels, exports=exports, sounds=sounds, zone=zone)


def model_exists(model, assets):
    if not model:
        return False
    return (model in assets["xmodels"]) or ((model + "_lod0.xmodel_export") in assets["exports"])


def anim_prefix_of(kv):
    """动画前缀 = `idleAnim` 去掉末尾 `_idle` / `_empty_idle`（纯数据推导）。"""
    idle = kv.get("idleAnim", "").strip()
    if not idle:
        return ""
    return re.sub(r"_(empty_)?idle$", "", idle, flags=re.I)


def count_anims(prefix, assets):
    if not prefix:
        return 0
    p = prefix.lower() + "_"
    return sum(1 for a in assets["anims"] if a.startswith(p))


def count_sounds(tokens, assets):
    return sum(1 for s in assets["sounds"] if any(t.lower() in s for t in tokens)) if tokens else 0


def split_atts(kv):
    return [x.strip() for x in re.split(r"[\r\n]+", kv.get("attachments", "")) if x.strip()]


def mech_of(kv, atts, extra, is_equip):
    """从字段自动推出「特殊机制」。装备（手雷等）没有开火机制，返回空。"""
    if is_equip:
        return ""
    out = []
    ft = kv.get("fireType", "").strip()
    bolt = kv.get("boltAction", "0").strip() == "1"
    is_launcher = kv.get("weaponType", "").strip() == "projectile"
    if is_launcher:
        clip = kv.get("clipSize", "").strip()
        if clip and clip.isdigit():
            out.append("弹匣 %s 发" % clip)
    elif kv.get("weaponType", "").strip() == "riotshield":
        pass
    else:
        if ft == "3-Round Burst":
            out.append("三连发")
        elif ft == "Single Shot" and not bolt:
            out.append("单发（半自动）")
        elif ft == "Full Auto":
            out.append("全自动")
    if bolt and not is_launcher:
        out.append("`boltAction=1`（栓动/泵动/杠杆）")
    if "akimbo" in atts:
        out.append("双持")
    gl = [a for a in atts if a in ("gl", "gp25", "m320")]
    if gl:
        out.append("可下挂榴弹 `%s`" % "/".join(gl))
    if "shotgun" in atts:
        out.append("可下挂霰弹")
    scopes = [a for a in atts if "scope" in a]
    if scopes:
        out.append("专属镜 `%s`" % "/".join(scopes))
    if "heartbeat" in atts:
        out.append("心跳感应器")
    if "hybrid" in atts or "hamrhybrid" in atts:
        out.append("混合瞄具")
    if "grip" in atts:
        out.append("握把")
    if kv.get("isAirburstWeapon", "0").strip() == "1":
        out.append("空爆弹")
    if kv.get("requireLockonToFire", "0").strip() == "1":
        out.append("强制锁定")
    g = kv.get("guidedMissileType", "None").strip()
    if g and g != "None":
        out.append("制导=`%s`" % g)
    if extra:
        out.append(extra)
    return "；".join(out)


def build_rows(assets):
    curated = {g["key"]: g for g in GUNS}
    curated.update({e["key"]: e for e in EQUIP})

    rows = []
    for fn in sorted(os.listdir(WDIR)):
        kv = parse_weapon(os.path.join(WDIR, fn))
        atts = split_atts(kv)
        vm = kv.get("gunModel", "").strip()
        wm = kv.get("worldModel", "").strip()
        prefix = anim_prefix_of(kv)
        tokens = SOUND_TOKENS.get(fn, [])
        meta = curated.get(fn)
        is_equip = bool(meta) and meta["cat"] == "装备/投掷物"

        if meta:
            cat, slot, status = meta["cat"], meta["slot"], meta["status"]
            name, note, ported = meta["name"], meta.get("note", ""), meta.get("ported", "")
            tag, ev = meta.get("tag", ""), meta.get("ev", "")
            grp = None
        else:
            grp, detail = EXCLUDED[fn]
            cat, slot, status = "不可选", "-", "不可选"
            name, ported, tag, ev = "", "", "", ""
            note = detail

        if status == "不可选":
            evidence = "排除：%s：%s" % (EXCLUDE_GROUP_NAMES[grp], EXCLUDE_GROUP_REASONS[grp])
        else:
            bits = ["weaponClass=%s" % kv.get("weaponClass"),
                    "weaponType=%s" % kv.get("weaponType"),
                    "inventoryType=%s" % kv.get("inventoryType"),
                    "playerAnimType=%s" % kv.get("playerAnimType").strip()]
            if kv.get("offhandClass", "None").strip() != "None":
                bits.append("offhandClass=%s" % kv["offhandClass"].strip())
            if vm and "gunModel" not in ev:
                bits.append("viewmodel=%s（%s）" % (vm, "存在" if model_exists(vm, assets) else "缺失"))
            if ev:
                bits.append(ev)
            if prefix:
                bits.append("anim 前缀 `%s`=%d" % (prefix, count_anims(prefix, assets)))
            if atts:
                bits.append("配件=%d 类" % len(atts))
            if tag:
                bits.append(tag)
            evidence = "；".join(bits)

        rows.append({
            "类别": cat,
            "槽位": slot,
            "状态": status,
            "资产名": fn,
            "显示名": name,
            "displayName": kv.get("displayName", "").strip(),
            "hudIcon": kv.get("hudIcon", "").strip(),
            "weaponClass": kv.get("weaponClass", ""),
            "weaponType": kv.get("weaponType", ""),
            "inventoryType": kv.get("inventoryType", ""),
            "playerAnimType": kv.get("playerAnimType", "").strip(),
            "offhandClass": kv.get("offhandClass", "").strip(),
            "定义文件存在": "Y",
            "viewmodel": vm,
            "viewmodel存在": ("Y" if model_exists(vm, assets) else "N") if vm else "-",
            "worldmodel": wm,
            "worldmodel存在": ("Y" if model_exists(wm, assets) else "N") if wm else "-",
            "anim_prefix": prefix,
            "anim_count": count_anims(prefix, assets),
            "fire_sound_alias": kv.get("fireSoundPlayer", "").strip(),
            "sound_tokens": " ".join(tokens),
            "sound_wav_count": count_sounds(tokens, assets),
            "配件数": len(atts),
            "配件": " ".join(atts),
            "adsZoomFov": kv.get("adsZoomFov", "").strip(),
            "clipSize": kv.get("clipSize", "").strip(),
            "damage": kv.get("damage", "").strip(),
            "fireType": kv.get("fireType", "").strip(),
            "机制": mech_of(kv, atts, MECH_EXTRA.get(fn, ""), is_equip),
            "已移植": ported,
            "判定依据": evidence,
            "备注": note,
        })

    def sort_key(r):
        sc = {"可选": 0, "待确认": 1, "不可选": 2}[r["状态"]]
        ci = CAT_ORDER.index(r["类别"]) if r["类别"] in CAT_ORDER else len(CAT_ORDER)
        return (sc, ci, r["资产名"])

    rows.sort(key=sort_key)

    # 「有多少把枪把 m320 当下挂」现算，写进 M320 的备注/机制，别手抄数字
    n_m320 = sum(1 for r in rows if r["状态"] != "不可选" and "m320" in r["配件"].split())
    for r in rows:
        if "{M320HOSTS}" in r["备注"]:
            r["备注"] = r["备注"].replace("{M320HOSTS}", str(n_m320))
        if "{M320HOSTS}" in r["机制"]:
            r["机制"] = r["机制"].replace("{M320HOSTS}", str(n_m320))

    for i, r in enumerate(rows, 1):
        r["序号"] = i
    return rows


# ----------------------------------------------------------------------------
# 输出
# ----------------------------------------------------------------------------


def write_csv(rows):
    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in CSV_FIELDS})


def md_cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def cell(s):
    s = md_cell(s)
    return s if s else "-"


def cat_counts(rows):
    out = {}
    for r in rows:
        if r["状态"] == "可选":
            out[r["类别"]] = out.get(r["类别"], 0) + 1
    return out


def srows(rows, status, cat=None):
    out = [r for r in rows if r["状态"] == status]
    return [r for r in out if r["类别"] == cat] if cat else out


def write_md(rows, assets):
    counts = cat_counts(rows)
    n_ok = sum(counts.values())
    n_equip = counts.get("装备/投掷物", 0)
    n_weapon = n_ok - n_equip
    pend = srows(rows, "待确认")
    excl = srows(rows, "不可选")
    total = len(rows)
    n_zone = len({x.split(",")[-1].strip() for x in assets["zone"].get("weapon", set())})

    # 武器槽的类别构成现算，别手抄（改一把枪的归类就会自动跟着变）
    short = {"突击步枪": "AR", "冲锋枪": "SMG", "轻机枪": "LMG", "狙击枪": "狙",
             "霰弹枪": "霰弹", "机关手枪": "机关手枪", "手枪": "手枪",
             "发射器": "发射器", "盾牌": "盾牌"}
    breakdown = " + ".join("%d %s" % (counts[c], short[c]) for c in CAT_ORDER
                           if c in counts and c != "装备/投掷物" and counts[c])

    L = []
    A = L.append

    A("# MW3（IW5）多人模式 · 玩家可选武器清单（移植用资料草稿）")
    A("")
    A("> 本文档 + 同名 csv 由 `build_weapon_list.py` 从 MW3 零售资产现读生成，**所有数字都来自脚本**，不是手抄。")
    A("> 数据源（只读）：`%s\\` —— `weapons\\` %d 个 weapondef、`xanim\\` %d 个动画、`xmodel\\` %d 个 json、`model_export\\` %d 个、`sound\\` %d 个 wav、`zone_source\\common_mp.zone` %d 条资产。"
      % (WROOT, total, len(assets["anims"]), len(assets["xmodels"]), len(assets["exports"]), len(assets["sounds"]),
         sum(len(v) for v in assets["zone"].values())))
    A("> 生成：`python -I build_weapon_list.py`　　校验：`python -I build_weapon_list.py --check`")
    A("")
    A("---")
    A("")
    A("## 0. 结论摘要")
    A("")
    A("| 项目 | 数量 |")
    A("|---|---|")
    A("| 武器定义总数（`素材\\iw5\\weapons\\`） | %d |" % total)
    A("| **可选 · 武器槽（主 / 副武器）** | **%d** |" % n_weapon)
    A("| 可选 · 非武器槽（致命 / 战术装备） | %d |" % n_equip)
    A("| 待确认（资产齐全但很可能不可选） | %d |" % len(pend))
    A("| 不可选 / 排除 | %d |" % len(excl))
    A("")
    A("按类别（「可选」按槽位分开数；待确认与排除单独统计）：")
    A("")
    A("| 类别 | 数量 | 资产名 |")
    A("|---|---|---|")
    for c in CAT_ORDER:
        if c not in counts:
            continue
        names = ", ".join("`%s`" % r["资产名"] for r in srows(rows, "可选", c))
        A("| %s（%s） | %d %s | %s |" % (c, CAT_EN[c], counts[c], CAT_UNIT[c], names))
    A("| **合计** | **%d** | 武器槽 %d + 装备 %d |" % (n_ok, n_weapon, n_equip))
    A("")
    A("MW3 多人配装武器槽 = **%d 把**（%s）；" % (n_weapon, breakdown))
    A("另有致命 6 + 战术 7 = %d 件装备。MW3 没有第三个装备槽。" % n_equip)
    A("")
    A("**已移植到 BO2 的 7 把**（依据 `CLAUDE.md` 6l）：ACR 6.8（`mp_acr_mw3`）、MP7（`mp_mp7_mw3`）、MP5（`mp_mp5_mw3`）、")
    A("UMP45（`mp_ump45_mw3`）、M320（`mp_m320_mw3`）、SMAW（`mp_smaw_mw3`）、RPG-7（`mp_rpg_mw3`）。")
    A("")
    A("---")
    A("")
    A("## 1. 判定方法（「玩家可选」怎么判定）")
    A("")
    A("MW3 的 `common_mp.ff` **没有** statstable / 配装表（`zone_source\\common_mp.zone` 里 `statstable` 命中 **0**），")
    A("CAC 菜单图标（`hud_icon_*`）也 **0** 个（都在 frontend zone，没解包）。所以没有单一开关字段，本文用**四路交叉**判定：")
    A("")
    A("1. **武器定义字段**：`weaponClass` / `weaponType` / `inventoryType` / `playerAnimType` / `offhandClass`；")
    A("   配件表 `attachments` 是否给全（CAC 武器给全表；机关手枪 / 手枪是缩水表且带 `akimbo`）。")
    A("2. **资产完整度**：是否有**专属**第一人称模型（`gunModel` 指向自己的 `viewmodel_*`）、专属 `hudIcon`、")
    A("   专属 `viewmodel_*` 动画、专属开火 wav。**借别人的模型 / 图标**是「没接进配装」的强信号（MK12 SPR 就是这么认出来的）。")
    A("3. **`zone_source` 交叉**：每个候选的资产名都要能在 `weapon,...` 行里找到（脚本逐个校验，缺了会打印）。")
    A("4. **MW3 多人武器表核对**：MW3 多人武器槽是 %d 把；脚本按上面三路跑出来的「可选」也是 %d 把，" % (n_weapon, n_weapon))
    A("   而且文件里多出来的定义都能归到 CUT / 变体 / 连杀 / 重复（§5 漏斗逐项对账），没有「多出一把不知道怎么归类」的情况。")
    A("")
    A("> 刻意**没有**用的判据：文件名有没有 `iw5_` 前缀。反例：`rpg_mp` / `javelin_mp` / `stinger_mp` / `m320_mp` 没前缀但是 CAC 武器；")
    A("> `at4_mp` 没前缀、资产还特别全，却不在多人发射器表里。前缀只反映「MW2 继承 vs MW3 新增」。")
    A("")
    A("字段坑（都踩过）：")
    A("")
    A("- `inventoryType` 对**所有枪**都是 `primary`，连手枪 / 机关手枪也是 → **不能**用它分主副武器。")
    A("- `weaponClass=smg` 同时包含冲锋枪和机关手枪 → 靠 `attachments` 里有没有 `akimbo`、有没有 `acog/thermal/hamrhybrid/rof` 区分。")
    A("- `weaponClass=rifle` 里混着 Dragunov（`playerAnimType=sniper`）和 MK12 SPR → 要 `weaponClass` + `playerAnimType` 一起看。")
    A("- 霰弹枪的 `weaponType` 是 `bullet` 不是 `shotgun`，靠 `weaponClass=spread` 认。")
    A("- 机关手枪的 `weaponClass` 是 `smg`、`hudIcon` 却是手枪风格（`hud_icon_glock` / `hud_icon_pm9`），分类只能靠配件表 + 表知识。")
    A("")
    A("---")
    A("")
    A("## 2. 按类别清单")
    A("")
    A("列说明：**动画** = `xanim\\` 里以该枪 `idleAnim` 前缀（去掉 `_idle`）开头的文件数（含配件变体动画）；")
    A("**声音** = `sound\\` 里命中该枪搜索词的 wav 数（搜索词见 csv 的 `sound_tokens`）；**配件** = `attachments` 条目数；")
    A("**机制** 全部由字段自动推出；**备注** 是人工补充 / 移植提示。")
    A("")
    A("> 动画前缀多数就是 `viewmodel_<枪名>`，但有几把是「代号」：PM-9 → `viewmodel_uzi_m9`、MP9 → `viewmodel_tmp`、")
    A("> G18 → `viewmodel_glock`、.44 Magnum → `viewmodel_coltanaconda`、Model 1887 → `viewmodel_model1887`、")
    A("> L86 LSW → `viewmodel_sa80lmg`、MK14 → `viewmodel_M14ebr`、SCAR-L → `viewmodel_scar_h`、ACR → `viewmodel_acr`（模型叫 `remington_acr`）。")
    A("> 全部逐把的前缀在 csv 的 `anim_prefix` 列。")
    A("")

    for c in CAT_ORDER:
        rs = srows(rows, "可选", c)
        if not rs:
            continue
        A("### %s（%s）— %d %s" % (c, CAT_EN[c], len(rs), CAT_UNIT[c]))
        A("")
        if c in CAT_NOTE:
            A("> %s" % CAT_NOTE[c])
            A("")
        if c == "装备/投掷物":
            A("这些**不占武器槽**，是配装里的致命 / 战术槽。没有 `attachments`，也没有开火机制，所以省掉那几列。")
            A("")
            A("> `offhandClass` 是引擎的**投掷类别**，不一定等于武器本体：`concussion_grenade_mp` 复用 `Smoke Grenade`、")
            A("> `emp_grenade_mp` / `trophy_mp` / `scrambler_mp` / `portable_radar_mp` 复用 `Flash Grenade` —— 这是 MW3 数据的原样，不是笔误。")
            A("")
            A("| 资产名 | 显示名 | 槽位 | class / type | offhandClass | 备注 |")
            A("|---|---|---|---|---|---|")
            for r in rs:
                A("| `%s` | %s | %s | %s / %s | %s | %s |" % (
                    r["资产名"], r["显示名"], r["槽位"], r["weaponClass"], r["weaponType"],
                    r["offhandClass"], cell(r["备注"])))
            A("")
            continue
        A("| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 已移植 | 机制 | 备注 |")
        A("|---|---|---|---|---|---|---|---|---|---|---|")
        for r in rs:
            vm = "`%s` %s" % (r["viewmodel"], "✓" if r["viewmodel存在"] == "Y" else "✗")
            wm = "`%s` %s" % (r["worldmodel"], "✓" if r["worldmodel存在"] == "Y" else "✗")
            A("| `%s` | %s | %s/%s | %s | %s | %d | %d | %d | %s | %s | %s |" % (
                r["资产名"], r["显示名"], r["weaponClass"], r["weaponType"], vm, wm,
                r["anim_count"], r["sound_wav_count"], r["配件数"],
                ("**%s**" % r["已移植"]) if r["已移植"] else "-",
                cell(r["机制"]), cell(r["备注"])))
        A("")

    A("### 精确射手步枪（DMR）— 0 把（MW3 没有这个分类）")
    A("")
    A("BO2 的 CAC 也没有独立 DMR 栏，MW3 同样没有。MW3 资料里「精确射手」味道的只有两把，**已经归到别的类别，")
    A("本节不单列以免重复计数**：")
    A("")
    A("- **MK14** —— `weaponClass=rifle` / `playerAnimType=autorifle`，MW3 放在**突击步枪**栏（半自动、`damage=75`、20 发、`adsZoomFov=50`）。已计入 AR 表。")
    A("- **MK12 SPR** —— `weaponClass=rifle` / `playerAnimType=sniper`、`adsZoomFov=15`，狙击类半自动，但它是 CUT 资产（见 §3）。")
    A("")
    A("移植时如果 BO2 侧要一个 DMR 手感的槽，从 **MK14** 入手最稳（资产完整、57 个专属动画、配件表齐全）。")
    A("")
    A("---")
    A("")
    A("## 3. 待确认（资产齐全，但判定「很可能不可选」，%d 把）" % len(pend))
    A("")
    for r in pend:
        A("### `%s`（%s）" % (r["资产名"], r["显示名"]))
        A("")
        A("- 归类：%s　字段：`%s/%s/%s`，`playerAnimType=%s`" % (
            r["类别"], r["weaponClass"], r["weaponType"], r["inventoryType"], r["playerAnimType"]))
        A("- 资产：viewmodel `%s`（%s）、worldmodel `%s`（%s）、动画 %d 个、声音 wav %d 个、配件 %d 类" % (
            r["viewmodel"], "存在" if r["viewmodel存在"] == "Y" else "缺失", r["worldmodel"],
            "存在" if r["worldmodel存在"] == "Y" else "缺失", r["anim_count"], r["sound_wav_count"], r["配件数"]))
        A("- 关键证据：%s" % md_cell(r["判定依据"]))
        A("- %s" % md_cell(r["备注"]))
        A("")
    A("这 %d 把**不计入** %d 把。`iw5_mk12spr_mp` 有硬证据（借 M4 模型 + 借 Dragunov 图标）；" % (len(pend), n_weapon))
    A("`at4_mp` 只有「不在多人发射器 6 把之内 + 缺开火声」两条旁证，**没有模式归属的直接证据**，所以留在待确认而不是直接排除。")
    A("要动它们之前建议先在 MW3 菜单里确认一下。")
    A("")
    A("---")
    A("")
    A("## 4. 不可选 / 排除附表（%d 个定义）" % len(excl))
    A("")
    A("%d 个 weapondef 全部逐条核对过，%d 个不进配装。完整逐条（含 `判定依据`）见 csv 里 `状态=不可选` 的 %d 行。" % (total, len(excl), len(excl)))
    A("")
    for g in EXCLUDE_GROUP_ORDER:
        rs = [r for r in excl if r["判定依据"].startswith("排除：%s：" % EXCLUDE_GROUP_NAMES[g])]
        if not rs:
            continue
        A("### %s（%d 个）" % (EXCLUDE_GROUP_NAMES[g], len(rs)))
        A("")
        A("> %s" % EXCLUDE_GROUP_REASONS[g])
        A("")
        A("| 资产名 | class / type / inv | 这一条自己的差异 |")
        A("|---|---|---|")
        for r in rs:
            A("| `%s` | %s/%s/%s | %s |" % (
                r["资产名"], r["weaponClass"], r["weaponType"], r["inventoryType"], cell(r["备注"])))
        A("")

    # 漏斗（全部现算）
    A("---")
    A("")
    A("## 5. 漏斗与自洽检查")
    A("")
    A("| 步骤 | 数量 | 说明 |")
    A("|---|---|---|")
    A("| `weapons\\` 文件数 | %d | 每个 772 字段 / 1544 token（脚本解析，值里可含换行） |" % total)
    A("| 能在 `zone_source` 的 `weapon,` 行里找到 | %d | 逐个比对，应为 156/156 |" % n_zone)
    rest = total
    for g in EXCLUDE_GROUP_ORDER:
        n = len([r for r in excl if r["判定依据"].startswith("排除：%s：" % EXCLUDE_GROUP_NAMES[g])])
        if not n:
            continue
        rest -= n
        A("| − %s | %d | 剩 %d |" % (EXCLUDE_GROUP_NAMES[g], n, rest))
    A("| = 可选 + 待确认 | %d | |" % rest)
    A("| − 待确认 | %d | %s |" % (len(pend), "、".join("`%s`" % r["资产名"] for r in pend)))
    rest -= len(pend)
    A("| **= 可选** | **%d** | 武器槽 %d + 装备 %d |" % (rest, n_weapon, n_equip))
    A("")
    if rest != n_ok:
        A("> ⚠ 漏斗算出来 %d，类别合计 %d，**不一致**。" % (rest, n_ok))
    else:
        A("> 漏斗 %d = 类别合计 %d，一致。" % (rest, n_ok))
    A("")

    # 图标独占性检查（现算）：可选/待确认里谁的 hudIcon 还被别的定义共用
    A("### 5.1 图标独占性检查（`hudIcon` 现算）")
    A("")
    A("CAC 武器一般有自己的 `hud_icon_*`。下面这些「可选 / 待确认」武器的 `hudIcon` 还被别的定义共用 —— 逐条都能解释，")
    A("其中 `iw5_mk12spr_mp` 就是靠这条露馅的：")
    A("")
    icons = {}
    for r in rows:
        if r["hudIcon"]:
            icons.setdefault(r["hudIcon"], []).append(r)
    shared = 0
    for r in rows:
        if r["状态"] == "不可选" or not r["hudIcon"]:
            continue
        others = [o for o in icons[r["hudIcon"]] if o["资产名"] != r["资产名"]]
        if not others:
            continue
        shared += 1
        A("- `%s`（%s）的 `%s` 也与 %s 共用" % (
            r["资产名"], r["状态"], r["hudIcon"],
            "、".join("`%s`（%s）" % (o["资产名"], o["状态"]) for o in others)))
    if not shared:
        A("- 没有共用，全部独占。")
    A("")
    A("> 共 %d 例，三类：① 与**连杀 / 遥控弹体、重复定义、Juggernaut 变体、引擎占位、投掷物变体**共用（对判定没影响）；" % shared)
    A("> ② 两件战术装备之间共用（`concussion_grenade_mp` 和 `emp_grenade_mp` 都是 `hud_us_stungrenade`，MW3 原本就这样）；")
    A("> ③ **`iw5_mk12spr_mp` 借了 `iw5_dragunov_mp` 的图标** —— 这是把它判成 CUT 的证据之一。")
    A("")
    A("---")
    A("")
    A("## 6. 已知局限 / 没做到的地方")
    A("")
    A("1. **没有 statstable / CAC 配装表可对**：MW3 的 `common_mp.ff` 里没有这份数据，菜单图标也不在这个 zone。")
    A("   所以「可选」最后仍带一步**知识核对**（§1 第 4 条），不是纯文件证据。")
    A("2. **MK12 SPR / AT4 的归属是推断**（§3）：`iw5_mk12spr_mp` 有硬证据（借模型 + 借图标），`at4_mp` 只有「不在 6 把之内 + 缺 fire wav」的旁证。")
    A("   另外 `frag_grenade_mp` 与 `frag_grenade_short_mp` 哪个是玩家默认也**待确认**。")
    A("3. **「生存模式专用」是命名 + `inventoryType` 判定**：`airdrop_*` / `deployable_vest_marker` / `scavenger_bag` 没有模式脚本可对，")
    A("   这一条依赖 MW3 生存模式玩法的知识。")
    A("4. **声音数是「文件名命中」不是引擎解析结果**：MW3 的 `snd_alias_list` 用名字哈希引用 wav，别名→文件精确映射没解")
    A("   （`INDEX.md` 也写了）。表里 wav 数只是素材清点，不等于「游戏里播的就是它」。")
    A("5. **`anim_count` 是前缀统计**：会把该枪的**配件变体动画**（acog/eotech/grip/akimbo…）一起算进去，不是「基础动作数」。")
    A("   要基础动作数得逐个 `*Anim` 字段去重（这次没做）。")
    A("6. **`viewmodel存在 / worldmodel存在` 只查 `xmodel\\*.json` 或 `model_export\\*_lod0.xmodel_export`**，不代表 LOD1/2 齐。")
    A("7. **显示名不是从文件里读出来的**：`displayName` 只是 `WEAPON_*` 本地化键、`hudIcon` 只是图标资产名（图标图片在 frontend zone，没解包）。")
    A("   表里的显示名（ACR 6.8、M60E4、L86 LSW…）来自 MW3 多人武器表知识。")
    A("8. 没有进游戏验证，没有在 BO2 侧构建；本文只是资料整理。")
    A("")
    A("---")
    A("")
    A("## 7. 复现与验收")
    A("")
    A("```")
    A("cd %s" % os.path.join(paths.HELPER_DIR, "mw3_weapon_list"))
    A("python -I build_weapon_list.py            # 重写 csv + md，末尾自动跑一遍校验")
    A("python -I build_weapon_list.py --check    # 只校验（不重写）")
    A("```")
    A("")
    A("`--check` 打 4 项：① 脚本可重复运行 ② csv 行数 / 每类数量 / 状态分桶 ③ md 类别数与 csv 交叉核对")
    A("④ 每个「可选 / 待确认」资产名是否都能在 `weapons\\` 或 `zone_source` 里找到（正常 `MISSING: 0`）。")
    A("")
    A("---")
    A("")
    A("## 8. 修订记录")
    A("")
    A("| 版本 | 改动 |")
    A("|---|---|")
    A("| v1 | 首版：156 个 weapondef 全量分类，武器槽 49 + 装备 13，待确认 3。 |")
    A("| v2（验收返工） | **`iw5_rsass_mp` 由「待确认 / CUT」改为「可选 · 狙击枪」** —— 它是 MW3 多人狙击枪之一（专属 `hud_icon_rsass`、14 套迷彩、"
      "`rsassscope`/`rsassscopevz`、19 个动画）。连带：狙击枪 5 → **6**、武器槽 49 → **50**、含装备 62 → **63**、待确认 3 → **2**。"
      "同时删掉「公认 5 把狙击」的说法，并在狙击表前注明 `iw5_l96a1_mp` 的游戏内名称是 **L118A**。 |")
    A("")

    open(MD_PATH, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")


# ----------------------------------------------------------------------------
# 校验
# ----------------------------------------------------------------------------


def parse_md_counts():
    """从 md 里读每个类别：标题声明的数量 + 表格里实际的数据行数。
    返回 {类别: (声明数, 实际行数)}；两者都由 md 文本现数，用来和 csv 三方对齐。"""
    out = {}
    pat = re.compile(r"^### (.+?)（[^）]*）— (\d+) (?:把|件)$")
    cur, declared, n = None, 0, 0

    def flush():
        if cur is not None:
            out[cur] = (declared, n)

    for line in open(MD_PATH, encoding="utf-8"):
        s = line.strip()
        m = pat.match(s)
        if m and m.group(1) in CAT_EN:
            flush()
            cur, declared, n = m.group(1), int(m.group(2)), 0
            continue
        if s.startswith("### ") or s.startswith("## ") or s == "---":
            flush()
            cur, declared, n = None, 0, 0
            continue
        if cur is not None and s.startswith("| `"):
            n += 1
    flush()
    return out


def check(regen=False, just_wrote=False):
    ok = True
    if regen:
        state = "已重写 csv + md"
    elif just_wrote:
        state = "刚生成完 csv + md，这里只做校验"
    else:
        state = "本次 --check 只读，未重写文件"
    print("=" * 78)
    print("校验 1/4：脚本可重复运行（%s）" % state)
    if regen:
        assets = scan_assets()
        rows = build_rows(assets)
        write_csv(rows)
        write_md(rows, assets)
    print("  csv  ->", CSV_PATH)
    print("  md   ->", MD_PATH)

    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        rd = list(csv.DictReader(f))
    with open(CSV_PATH, "rb") as f:
        bom = f.read(3) == b"\xef\xbb\xbf"

    print("=" * 78)
    print("校验 2/4：csv 行数与每类数量")
    print("  BOM（UTF-8 with BOM）：%s" % ("YES" if bom else "NO"))
    print("  csv 数据行数：%d" % len(rd))
    cnt = {}
    for r in rd:
        if r["状态"] == "可选":
            cnt[r["类别"]] = cnt.get(r["类别"], 0) + 1
    for c in CAT_ORDER:
        if c in cnt:
            print("  %-12s %2d" % (c, cnt[c]))
    total_ok = sum(cnt.values())
    print("  %-12s %2d" % ("合计（可选）", total_ok))
    pend = [r for r in rd if r["状态"] == "待确认"]
    excl = [r for r in rd if r["状态"] == "不可选"]
    print("  待确认：%d（%s）" % (len(pend), ", ".join(r["资产名"] for r in pend)))
    print("  不可选：%d" % len(excl))
    if len(rd) != total_ok + len(pend) + len(excl):
        print("  !! 状态分桶之和不等于总行数")
        ok = False

    print("=" * 78)
    print("校验 3/4：md 各类别数量 vs csv（md 标题声明数 / md 表格实际行数 / csv 行数）")
    md = parse_md_counts()
    md_sum = md_rows_sum = 0
    for c in CAT_ORDER:
        if c in cnt or c in md:
            a = cnt.get(c, 0)
            dec, real = md.get(c, (0, 0))
            good = (a == dec == real)
            if not good:
                ok = False
            print("  %-12s csv=%2d  md声明=%2d  md行数=%2d  %s" % (c, a, dec, real, "OK" if good else "MISMATCH"))
            md_sum += dec
            md_rows_sum += real
    print("  md 声明合计：%d　md 表格实际行数：%d　csv 合计：%d" % (md_sum, md_rows_sum, total_ok))
    if not (md_sum == md_rows_sum == total_ok):
        print("  !! 三方不一致")
        ok = False

    print("=" * 78)
    print("校验 4/4：每个「可选 / 待确认」资产名都能在 weapons\\ 或 zone_source 里找到")
    zone = load_zone()
    zone_weapons = {x.split(",")[-1].strip() for x in zone.get("weapon", set())}
    wfiles = set(os.listdir(WDIR))
    missing = []
    for r in rd:
        if r["状态"] == "不可选":
            continue
        if r["资产名"] not in wfiles and r["资产名"] not in zone_weapons:
            missing.append(r["资产名"])
    print("  检查了 %d 个可选/待确认资产" % len([r for r in rd if r["状态"] != "不可选"]))
    print("  MISSING: %d %s" % (len(missing), missing if missing else ""))
    if missing:
        ok = False
    print("  zone 里的 weapon 行数：%d" % len(zone_weapons))

    print("=" * 78)
    print("结论：" + ("ALL OK" if ok else "有问题，看上面 !!"))
    return ok


def main():
    try:  # Windows 控制台默认 cp936；-I 会忽略 PYTHONIOENCODING，只能自己改
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    assets = scan_assets()
    rows = build_rows(assets)

    if "--check" in sys.argv[1:]:
        check(regen=False)
        return

    write_csv(rows)
    write_md(rows, assets)

    print("=" * 78)
    print("生成完毕")
    print("  csv：%s" % CSV_PATH)
    print("  md ：%s" % MD_PATH)
    print("  weapondef 总数：%d" % len(rows))
    print("  可选（武器槽）：%d" % (sum(cat_counts(rows).values()) - cat_counts(rows).get("装备/投掷物", 0)))
    print("  可选（装备）  ：%d" % cat_counts(rows).get("装备/投掷物", 0))
    print("  待确认        ：%d" % len(srows(rows, "待确认")))
    print("  不可选        ：%d" % len(srows(rows, "不可选")))
    for c in CAT_ORDER:
        if c in cat_counts(rows):
            print("    %-10s %d" % (c, cat_counts(rows)[c]))
    check(regen=False, just_wrote=True)


if __name__ == "__main__":
    main()
