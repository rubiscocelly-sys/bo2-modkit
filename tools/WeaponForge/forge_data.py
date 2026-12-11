# -*- coding: utf-8 -*-
"""Static data for WeaponForge: weapon names, categories and editable fields."""

CATEGORIES = [
    "突击步枪", "冲锋枪", "霰弹枪", "轻机枪", "狙击步枪", "手枪",
    "发射器", "特殊武器", "连杀奖励武器", "赌局模式变体", "其他",
]

# base name (without _mp) -> (category, display name)
WEAPONS = {
    "an94": ("突击步枪", "AN-94"),
    "hk416": ("突击步枪", "M27"),
    "sa58": ("突击步枪", "FAL OSW"),
    "saritch": ("突击步枪", "SMR"),
    "scar": ("突击步枪", "SCAR-H"),
    "sig556": ("突击步枪", "SWAT-556"),
    "tar21": ("突击步枪", "MTAR"),
    "type95": ("突击步枪", "Type 25"),
    "xm8": ("突击步枪", "M8A1"),

    "evoskorpion": ("冲锋枪", "Skorpion EVO"),
    "insas": ("冲锋枪", "MSMC"),
    "mp7": ("冲锋枪", "MP7"),
    "pdw57": ("冲锋枪", "PDW-57"),
    "qcw05": ("冲锋枪", "Chicom CQB"),
    "vector": ("冲锋枪", "Vector K10"),

    "870mcs": ("霰弹枪", "R870 MCS"),
    "ksg": ("霰弹枪", "KSG"),
    "saiga12": ("霰弹枪", "S12"),
    "srm1216": ("霰弹枪", "M1216"),

    "hamr": ("轻机枪", "HAMR"),
    "lsat": ("轻机枪", "LSAT"),
    "mk48": ("轻机枪", "Mk 48"),
    "qbb95": ("轻机枪", "QBB LSW"),

    "as50": ("狙击步枪", "XPR-50"),
    "ballista": ("狙击步枪", "Ballista"),
    "dsr50": ("狙击步枪", "DSR 50"),
    "svu": ("狙击步枪", "SVU-AS"),

    "beretta93r": ("手枪", "B23R"),
    "beretta93r_dw": ("手枪", "B23R（双持）"),
    "fiveseven": ("手枪", "Five-seven"),
    "fiveseven_dw": ("手枪", "Five-seven（双持）"),
    "fnp45": ("手枪", "Tac-45"),
    "fnp45_dw": ("手枪", "Tac-45（双持）"),
    "kard": ("手枪", "KAP-40"),
    "kard_dw": ("手枪", "KAP-40（双持）"),
    "judge": ("手枪", "Executioner"),
    "judge_dw": ("手枪", "Executioner（双持）"),

    "smaw": ("发射器", "SMAW"),
    "fhj18": ("发射器", "FHJ-18 AA"),
    "usrpg": ("发射器", "RPG"),

    "crossbow": ("特殊武器", "十字弩"),
    "knife_ballistic": ("特殊武器", "弹道刀"),
    "riotshield": ("特殊武器", "防爆盾"),
    "knife_held": ("特殊武器", "近战刀（手持）"),

    "minigun": ("连杀奖励武器", "Death Machine"),
    "inventory_minigun": ("连杀奖励武器", "Death Machine（连杀栏）"),
    "m32": ("连杀奖励武器", "War Machine"),
    "inventory_m32": ("连杀奖励武器", "War Machine（连杀栏）"),
}

# Categories counted as "guns" for batch operations.
GUN_CATEGORIES = {"突击步枪", "冲锋枪", "霰弹枪", "轻机枪", "狙击步枪", "手枪"}

# Weapons Plutonium patches at load time (see console.log
# "Applying pre-patched weapon values for 'dsr50_mp'").
PLUTONIUM_PREPATCHED = {"dsr50_mp"}

INCH_PER_METER = 39.37

# (key, label, kind, hint)
#   kind: int | float | enum | bool
#   hint: dist | rpm | clips | secs | mult | "" (how the hint column is computed)
FIELD_GROUPS = [
    ("伤害", [
        ("damage", "第 1 段伤害（近距离）", "int", ""),
        ("maxDamageRange", "第 1 段截止距离", "float", "dist"),
        ("damage2", "第 2 段伤害", "int", ""),
        ("damageRange2", "第 2 段起始距离", "float", "dist"),
        ("damage3", "第 3 段伤害", "int", ""),
        ("damageRange3", "第 3 段起始距离", "float", "dist"),
        ("damage4", "第 4 段伤害", "int", ""),
        ("damageRange4", "第 4 段起始距离", "float", "dist"),
        ("damage5", "第 5 段伤害", "int", ""),
        ("damageRange5", "第 5 段起始距离", "float", "dist"),
        ("minDamage", "最远段伤害", "int", ""),
        ("minDamageRange", "最远段起始距离", "float", "dist"),
        ("meleeDamage", "近战伤害", "int", ""),
        ("penetrateType", "穿透等级", "enum", ""),
        ("explosionInnerDamage", "爆炸中心伤害", "int", ""),
        ("explosionOuterDamage", "爆炸边缘伤害", "int", ""),
        ("explosionRadius", "爆炸半径", "float", "dist"),
        ("explosionRadiusMin", "爆炸最小半径", "float", "dist"),
    ]),
    ("部位倍率", [
        ("locHead", "头部", "float", "mult"),
        ("locHelmet", "头盔", "float", "mult"),
        ("locNeck", "颈部", "float", "mult"),
        ("locTorsoUpper", "上躯干", "float", "mult"),
        ("locTorsoMid", "中躯干", "float", "mult"),
        ("locTorsoLower", "下躯干", "float", "mult"),
        ("locRightArmUpper", "右上臂", "float", "mult"),
        ("locLeftArmUpper", "左上臂", "float", "mult"),
        ("locRightLegUpper", "右大腿", "float", "mult"),
        ("locLeftLegUpper", "左大腿", "float", "mult"),
    ]),
    ("射击", [
        ("fireTime", "射击间隔（秒）", "float", "rpm"),
        ("fireType", "射击模式", "enum", ""),
        ("burstFireDelay", "点射间隔（秒）", "float", "secs"),
        ("fireDelay", "开火延迟（秒）", "float", "secs"),
        ("lastFireTime", "末发后延迟（秒）", "float", "secs"),
        ("shotCount", "每发弹丸数", "int", ""),
        ("projectileSpeed", "弹体速度", "float", ""),
    ]),
    ("弹药与换弹", [
        ("clipSize", "弹匣容量", "int", ""),
        ("maxAmmo", "最大备弹", "int", "clips"),
        ("startAmmo", "初始备弹", "int", "clips"),
        ("unlimitedAmmo", "无限备弹", "bool", ""),
        ("reloadTime", "战术换弹时间（秒）", "float", "secs"),
        ("reloadEmptyTime", "空仓换弹时间（秒）", "float", "secs"),
        ("reloadAddTime", "弹药入匣时间点（秒）", "float", "secs"),
        ("reloadQuickTime", "快速换弹（秒）", "float", "secs"),
        ("reloadQuickEmptyTime", "快速空仓换弹（秒）", "float", "secs"),
    ]),
    ("机动与操控", [
        ("moveSpeedScale", "持枪移速倍率", "float", "mult"),
        ("adsMoveSpeedScale", "开镜移速倍率", "float", "mult"),
        ("adsTransInTime", "开镜时间（秒）", "float", "secs"),
        ("adsTransOutTime", "收镜时间（秒）", "float", "secs"),
        ("sprintOutTime", "冲刺后开火延迟（秒）", "float", "secs"),
        ("raiseTime", "掏枪时间（秒）", "float", "secs"),
        ("dropTime", "收枪时间（秒）", "float", "secs"),
        ("quickRaiseTime", "快速掏枪（秒）", "float", "secs"),
        ("quickDropTime", "快速收枪（秒）", "float", "secs"),
        ("adsZoomFov1", "开镜视野（越小倍率越大）", "float", ""),
    ]),
    ("后坐与散布", [
        ("adsViewKickPitchMin", "开镜垂直后坐 最小", "float", ""),
        ("adsViewKickPitchMax", "开镜垂直后坐 最大", "float", ""),
        ("adsViewKickYawMin", "开镜水平后坐 最小", "float", ""),
        ("adsViewKickYawMax", "开镜水平后坐 最大", "float", ""),
        ("adsViewKickCenterSpeed", "开镜后坐回正速度", "float", ""),
        ("hipViewKickPitchMin", "腰射垂直后坐 最小", "float", ""),
        ("hipViewKickPitchMax", "腰射垂直后坐 最大", "float", ""),
        ("hipViewKickYawMin", "腰射水平后坐 最小", "float", ""),
        ("hipViewKickYawMax", "腰射水平后坐 最大", "float", ""),
        ("adsSpread", "开镜散布", "float", ""),
        ("hipSpreadStandMin", "腰射散布 站立最小", "float", ""),
        ("hipSpreadDuckedMin", "腰射散布 蹲下最小", "float", ""),
        ("hipSpreadProneMin", "腰射散布 趴下最小", "float", ""),
        ("hipSpreadMax", "腰射散布 最大", "float", ""),
        ("hipSpreadFireAdd", "每发增加的腰射散布", "float", ""),
        ("hipSpreadMoveAdd", "移动增加的腰射散布", "float", ""),
        ("hipSpreadDecayRate", "腰射散布恢复速度", "float", ""),
    ]),
    ("其他", [
        ("aimAssistRange", "辅助瞄准距离（腰射）", "float", "dist"),
        ("aimAssistRangeAds", "辅助瞄准距离（开镜）", "float", "dist"),
        ("lockOnSpeed", "锁定速度", "float", ""),
        ("lockOnRadius", "锁定半径", "float", ""),
    ]),
]

FIELD_INDEX = {f[0]: f for _, fields in FIELD_GROUPS for f in fields}


def weapon_info(name):
    """(category, display name) for an asset name like 'an94_mp'."""
    base = name[:-3] if name.endswith("_mp") else name
    if base.endswith("_lh") and base[:-3] in WEAPONS:
        return "其他", WEAPONS[base[:-3]][1] + "（双持·左手）"
    if base.endswith("_wager"):
        inner = WEAPONS.get(base[:-6])
        return "赌局模式变体", (inner[1] if inner else base) + "（赌局）"
    if base in WEAPONS:
        return WEAPONS[base]
    return "其他", name
