# -*- coding: utf-8 -*-
"""WeaponForge core: vanilla dump, weapon file parsing, profile, build + install.

Pipeline:
  1. OAT Unlinker dumps weapon / attachment / attachmentunique from
     zone/all/common_mp.ff into ./vanilla (once).
  2. Edits live in profile.json as {weapon: {field: value}}.
  3. Build writes modified copies into ./build/raw, generates mod.zone and runs
     OAT Linker with patch_mp.ff + common_mp.ff loaded. Assets the linker
     cannot find are added as references and the build is retried.
  4. Install copies mod.ff to storage/t6/mods/mp_weaponforge/.
  5. Optional: CharForge character packages (player models) are merged into the same mod.ff
     (+ mod.iwd for their textures); see _modtools/CharForge/charpack.py.
"""
import json
import glob
import os
import re
import shutil
import subprocess
import sys

from forge_data import FIELD_INDEX, GUN_CATEGORIES, weapon_info

_TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)
import paths as _paths  # noqa: E402

CHARFORGE_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "CharForge"))
if CHARFORGE_DIR not in sys.path:
    sys.path.insert(0, CHARFORGE_DIR)
import charpack  # noqa: E402  (CharForge character packages: player models)

ANIMFORGE_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "AnimForge"))
if ANIMFORGE_DIR not in sys.path:
    sys.path.insert(0, ANIMFORGE_DIR)
import animpack  # noqa: E402  (AnimForge animation packs: first-person weapon animations)

import scopepack  # noqa: E402  (sniper scope overlay -> big thin ring)
import cardpack  # noqa: E402  (calling card "Hexed" + emblem icon masks)
import dualmag  # noqa: E402  (Fast Mag + Ext Clip: table patch + combo attachmentunique)
import dwcompat  # noqa: E402  (Dual Wield + 6 attachments: table patch)
import dwvariant  # noqa: E402  (Dual Wield + attachments runtime variant experiment)
import modpack  # noqa: E402  (assets of another installed mod merged into this one)
import modpreview  # noqa: E402  (mod kind + menu thumbnail for the mod list sidebar)

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(TOOL_DIR, "config.json")
PROFILE_PATH = os.path.join(TOOL_DIR, "profile.json")
PRESET_DIR = os.path.join(TOOL_DIR, "presets")
VANILLA_DIR = os.path.join(TOOL_DIR, "vanilla")
BUILD_DIR = os.path.join(TOOL_DIR, "build")
REF_CACHE = os.path.join(TOOL_DIR, "ref_cache.txt")
BUILD_CHARS = os.path.join(BUILD_DIR, "characters.json")  # which packages the last build merged
BUILD_ANIMS = os.path.join(BUILD_DIR, "animpacks.json")   # which animation packs the last build merged
BUILD_CARDS = os.path.join(BUILD_DIR, "cards.json")       # whether the last build had calling card / emblem
BUILD_MODPACKS = os.path.join(BUILD_DIR, "modpacks.json")  # which installed mods were merged as assets
BUILD_SOUNDBANKS = os.path.join(BUILD_DIR, "soundbanks.json")  # <bank>.sabl files the last build wrote

MOD_NAME = "mp_weaponforge"
REF_TYPES = {"image", "xanim", "material", "xmodel", "techniqueset", "fx",
             "physpreset", "tracer", "camo"}
ENC = "latin-1"  # byte-safe round trip of game text files


# ---------------------------------------------------------------- config / paths

def load_config():
    cfg = {"game_dir": _paths.GAME}
    if os.path.isfile(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            cfg.update({k: v for k, v in data.items() if v})
    cfg["game_dir"] = cfg.get("game_dir") or _paths.GAME
    cfg["oat_dir"] = cfg.get("oat_dir") or _paths.OAT_341
    return cfg


class Paths:
    def __init__(self, cfg=None):
        cfg = cfg or load_config()
        self.game = cfg["game_dir"]
        self.oat = cfg["oat_dir"]
        self.linker = os.path.join(self.oat, "Linker.exe")
        self.unlinker = os.path.join(self.oat, "Unlinker.exe")
        self.zone_all = os.path.join(self.game, "zone", "all")
        self.common_mp = os.path.join(self.zone_all, "common_mp.ff")
        self.patch_mp = os.path.join(self.zone_all, "patch_mp.ff")
        self.mod_dir = os.path.join(self.game, "storage", "t6", "mods", MOD_NAME)

    def check(self):
        missing = [p for p in (self.linker, self.unlinker, self.common_mp, self.patch_mp)
                   if not os.path.isfile(p)]
        return missing


# ---------------------------------------------------------------- process helper

def run(cmd, cwd=None):
    flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       creationflags=flags)
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


# ---------------------------------------------------------------- weapon file

class AssetFile:
    """'WEAPONFILE\\key\\value\\key\\value...' style text asset, order preserved."""

    def __init__(self, text):
        parts = text.split("\\")
        self.header = parts[0]
        body = parts[1:]
        self.tail = None
        if len(body) % 2 == 1:
            self.tail = body.pop()
        self.keys = body[0::2]
        self.values = body[1::2]
        self.index = {k: i for i, k in enumerate(self.keys)}

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding=ENC, newline="") as f:
            return cls(f.read())

    def get(self, key, default=None):
        i = self.index.get(key)
        return self.values[i] if i is not None else default

    def has(self, key):
        return key in self.index

    def set(self, key, value):
        self.values[self.index[key]] = value

    def dump(self):
        out = [self.header]
        for k, v in zip(self.keys, self.values):
            out.append(k)
            out.append(v)
        if self.tail is not None:
            out.append(self.tail)
        return "\\".join(out)

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding=ENC, newline="") as f:
            f.write(self.dump())


# ---------------------------------------------------------------- vanilla data

def vanilla_ready():
    return os.path.isdir(os.path.join(VANILLA_DIR, "weapons"))


def dump_vanilla(paths, log=print):
    """Dump weapons / attachments from common_mp.ff into ./vanilla."""
    tmp = VANILLA_DIR + "_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    log("正在从 common_mp.ff 导出原版武器数据（约 1 分钟）…")
    code, out = run([paths.unlinker, "--include-assets", "weapon,attachment,attachmentunique",
                     "-o", tmp, paths.common_mp])
    if code != 0 or not os.path.isdir(os.path.join(tmp, "weapons")):
        raise RuntimeError("Unlinker 导出失败：\n" + out[-2000:])
    shutil.rmtree(VANILLA_DIR, ignore_errors=True)
    os.rename(tmp, VANILLA_DIR)
    log("导出完成。")


class Vanilla:
    def __init__(self):
        self.weapons = self._load_dir("weapons")
        self.attachments = self._load_dir("attachment")
        self.attachments_unique = self._load_dir("attachmentunique")
        self.enum_values = self._collect_enums()

    @staticmethod
    def _load_dir(sub):
        d = os.path.join(VANILLA_DIR, sub)
        out = {}
        if os.path.isdir(d):
            for name in sorted(os.listdir(d)):
                p = os.path.join(d, name)
                if os.path.isfile(p):
                    out[name] = AssetFile.load(p)
        return out

    def _collect_enums(self):
        enums = {}
        for key, (_, _, kind, _) in FIELD_INDEX.items():
            if kind == "enum":
                vals = sorted({w.get(key) for w in self.weapons.values() if w.get(key)})
                enums[key] = vals
        return enums

    def category(self, name):
        return weapon_info(name)[0]

    def names_in(self, scope, current=None):
        """scope: weapon | category | guns | all"""
        if scope == "weapon":
            return [current] if current else []
        if scope == "category":
            cat = self.category(current) if current else None
            return [n for n in self.weapons if self.category(n) == cat]
        if scope == "guns":
            return [n for n in self.weapons if self.category(n) in GUN_CATEGORIES]
        return list(self.weapons)

    def au_for_weapon(self, name):
        """attachmentunique assets belonging to weapon `name` (longest base match)."""
        base = name[:-3] if name.endswith("_mp") else name
        bases = sorted({(n[:-3] if n.endswith("_mp") else n) for n in self.weapons},
                       key=len, reverse=True)
        out = []
        for au in self.attachments_unique:
            if not au.startswith("au_"):
                continue
            rest = au[3:]
            owner = next((b for b in bases if rest == b or rest.startswith(b + "_")), None)
            if owner == base:
                out.append(au)
        return out


# ---------------------------------------------------------------- numbers

def fmt_num(x):
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return ("%.4f" % x).rstrip("0").rstrip(".")


def parse_num(s):
    return float(str(s).strip())


def validate(key, value):
    """Return normalised string value or raise ValueError."""
    f = FIELD_INDEX.get(key)
    kind = f[2] if f else None
    s = str(value).strip()
    if kind in ("int", "bool"):
        v = parse_num(s)
        if kind == "bool" and v not in (0, 1):
            raise ValueError("只能是 0 或 1")
        return str(int(round(v)))
    if kind == "float":
        return fmt_num(parse_num(s))
    return s


# ---------------------------------------------------------------- profile

def new_profile():
    return {"version": 1, "pack_mode": "full", "sync_locations": False, "dual_sync": True,
            "unlimited_sprint": False, "unlimited_sprint_bots": False,
            "scav_gl_ammo": False, "scav_drop_explosive": False,
            "fast_mag_ext_clip": True, "dw_attach_compat": False, "dw_attach_variant": False,
            "grip_buff_10x": False,
            "weapons": {},
            "merge_mods": []}  # installed mods whose assets are packed into this one


GRIP_10X_FIELDS = {
    "adsRecoilReductionRate": "0.5",
    "adsRecoilReductionLimit": "0.5",
    "adsViewKickCenterSpeedScale": "1.2",
}


def load_profile():
    if os.path.isfile(PROFILE_PATH):
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            p = json.load(f)
        base = new_profile()
        base.update(p)
        return base
    return new_profile()


def save_profile(profile):
    tmp = PROFILE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PROFILE_PATH)


def current_value(profile, vanilla, weapon, key):
    edits = profile["weapons"].get(weapon, {})
    if key in edits:
        return edits[key]
    w = vanilla.weapons.get(weapon)
    return w.get(key) if w else None


def set_value(profile, vanilla, weapon, key, value):
    """Store an edit (or drop it when equal to vanilla). Returns normalised value."""
    v = validate(key, value)
    orig = vanilla.weapons[weapon].get(key)
    edits = profile["weapons"].setdefault(weapon, {})
    same = False
    try:
        same = abs(parse_num(v) - parse_num(orig)) < 1e-9
    except (TypeError, ValueError):
        same = v == orig
    if same:
        edits.pop(key, None)
    else:
        edits[key] = v
    if not edits:
        profile["weapons"].pop(weapon, None)
    return v


def apply_rule(profile, vanilla, names, key, op, value):
    """op: mul | set | add. Returns number of weapons changed."""
    changed = 0
    for n in names:
        w = vanilla.weapons.get(n)
        if not w or not w.has(key):
            continue
        cur = current_value(profile, vanilla, n, key)
        kind = FIELD_INDEX.get(key, (None, None, "float"))[2]
        if op == "set":
            new = value
        else:
            try:
                c = parse_num(cur)
                v = parse_num(value)
            except (TypeError, ValueError):
                continue
            if op == "mul":
                if c == 0:
                    continue
                new = c * v
            else:
                new = c + v
            if kind in ("int", "bool"):
                new = int(round(new))
            new = fmt_num(new) if not isinstance(new, str) else new
        before = cur
        after = set_value(profile, vanilla, n, key, new)
        if before != after:
            changed += 1
    return changed


def apply_preset(profile, vanilla, preset):
    n = 0
    for r in preset.get("rules", []):
        names = vanilla.names_in(r.get("scope", "guns"))
        n += apply_rule(profile, vanilla, names, r["key"], r.get("op", "set"), r["value"])
    for weapon, edits in preset.get("weapons", {}).items():
        if weapon not in vanilla.weapons:
            continue
        for k, v in edits.items():
            if vanilla.weapons[weapon].has(k):
                set_value(profile, vanilla, weapon, k, v)
                n += 1
    return n


def list_presets():
    out = []
    if os.path.isdir(PRESET_DIR):
        for fn in sorted(os.listdir(PRESET_DIR)):
            if fn.lower().endswith(".json"):
                p = os.path.join(PRESET_DIR, fn)
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    d["_path"] = p
                    out.append(d)
                except (OSError, ValueError):
                    pass
    return out


def save_preset(profile, name, description=""):
    os.makedirs(PRESET_DIR, exist_ok=True)
    safe = re.sub(r'[\\/:*?"<>|]+', "_", name).strip() or "preset"
    path = os.path.join(PRESET_DIR, safe + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"name": name, "description": description, "rules": [],
                   "weapons": profile["weapons"]}, f, ensure_ascii=False, indent=2)
    return path


# ---------------------------------------------------------------- build

MISSING_RE = re.compile(r'Missing asset "([^"]+)" of type "([^"]+)"')


def _link(paths, zone_lines, log):
    """Run Linker until no missing assets remain. Returns path of mod.ff."""
    src = os.path.join(BUILD_DIR, "zone_source")
    os.makedirs(src, exist_ok=True)
    # references found in earlier builds; unused ones are harmless
    refs = []
    if os.path.isfile(REF_CACHE):
        with open(REF_CACHE, "r", encoding="ascii") as f:
            refs = [l.strip() for l in f if l.strip() and l.strip() not in zone_lines]
    for attempt in range(1, 121):
        with open(os.path.join(src, "mod.zone"), "w", encoding="ascii") as f:
            f.write("\n".join(dict.fromkeys(zone_lines + refs)) + "\n")
        code, out = run([paths.linker, "-b", BUILD_DIR, "--load", paths.patch_mp,
                         "--load", paths.common_mp, "mod"])
        missing = []
        for m in MISSING_RE.finditer(out):
            line = "%s,,%s" % (m.group(2), m.group(1))
            if line not in refs and line not in missing:
                missing.append(line)
        if "Created zone" in out and code == 0:
            log("链接成功（第 %d 次尝试，%d 个外部引用）。" % (attempt, len(refs)))
            cached = set()
            if os.path.isfile(REF_CACHE):
                with open(REF_CACHE, "r", encoding="ascii") as f:
                    cached = {l.strip() for l in f if l.strip()}
            with open(REF_CACHE, "w", encoding="ascii") as f:
                f.write("\n".join(sorted(cached | set(refs))) + "\n")
            return os.path.join(BUILD_DIR, "zone_out", "mod", "mod.ff")
        if not missing:
            errs = "\n".join(l for l in out.splitlines() if "ERROR" in l)
            raise RuntimeError("Linker 失败：\n" + (errs or out[-2000:]))
        log("  登记外部引用：" + ", ".join(m.split(",,")[1] for m in missing))
        refs.extend(missing)
    raise RuntimeError("Linker 重试次数过多，已放弃。")


def _list_zone(paths, ff):
    code, out = run([paths.unlinker, "--list", ff])
    entries = []
    for line in out.splitlines():
        m = re.match(r"^([a-z_]+), (.*)$", line)
        if m:
            entries.append((m.group(1), m.group(2)))
    return entries


DAMAGE_GROUP = ("damage", "damage2", "damage3", "damage4", "damage5", "minDamage",
                "maxDamageRange", "damageRange2", "damageRange3", "damageRange4",
                "damageRange5", "minDamageRange")


def _sync_group(key):
    if key in DAMAGE_GROUP:
        return DAMAGE_GROUP
    if key.startswith("loc"):
        return None  # handled as "all loc* keys"
    return (key,)


def dual_wield_partner(vanilla, weapon):
    """Left-hand weapon of a dual-wield weapon (e.g. fiveseven_dw_mp -> fiveseven_lh_mp)."""
    w = vanilla.weapons.get(weapon)
    if not w or w.get("inventoryType") == "dwlefthand":
        return None  # left-hand assets point back at the right hand; never sync backwards
    lh = w.get("DualWieldWeapon")
    return lh if lh and lh in vanilla.weapons and lh != weapon else None


def effective_edits(profile, vanilla):
    """Profile edits plus derived left-hand edits for dual-wield weapons."""
    edited = {w: dict(e) for w, e in profile["weapons"].items() if e and w in vanilla.weapons}
    if not profile.get("dual_sync", True):
        return edited, {}
    derived_info = {}
    for weapon, edits in list(edited.items()):
        lh = dual_wield_partner(vanilla, weapon)
        if not lh:
            continue
        lw = vanilla.weapons[lh]
        derived = {}
        for key in edits:
            group = _sync_group(key)
            if group is None:
                group = [k for k in vanilla.weapons[weapon].keys if k.startswith("loc")]
            for k in group:
                if lw.has(k):
                    derived[k] = current_value(profile, vanilla, weapon, k)
        derived = {k: v for k, v in derived.items() if v is not None and v != lw.get(k)}
        derived.update(profile["weapons"].get(lh, {}))  # explicit left-hand edits win
        if derived:
            edited[lh] = derived
            derived_info[lh] = weapon
    return edited, derived_info


def available_characters():
    """CharForge packages that can be merged (built with charforge.py build)."""
    try:
        return charpack.list_packages()
    except Exception:
        return []


def selected_characters(profile, log=print):
    names = profile.get("characters") or []
    have = {c["name"]: c for c in available_characters()}
    chars = []
    for n in names:
        if n in have:
            chars.append(have[n])
        else:
            log("人物模型 %s 的构建结果不存在（先用 CharForge 构建），已跳过。" % n)
    charpack.check(chars)
    return chars


def available_animpacks():
    """AnimForge animation packs that can be merged (built with animforge.py pack)."""
    try:
        return animpack.list_packages()
    except Exception:
        return []


def selected_animpacks(profile, log=print):
    have = {p["name"]: p for p in available_animpacks()}
    packs = []
    for n in profile.get("animpacks") or []:
        if n in have:
            packs.append(have[n])
        else:
            log("动作包 %s 不存在（先用 AnimForge 构建），已跳过。" % n)
    animpack.check(packs)
    return packs


def available_modpacks(paths=None):
    """Installed mods whose assets can be merged (any mp_* with a mod.ff, except ourselves)."""
    try:
        return modpack.installed(paths or Paths())
    except Exception:
        return []


def selected_modpacks(profile, paths, log=print):
    """Installed mods the profile asked to merge; a missing one is an error, not a silent skip."""
    want = [n for n in (profile.get("merge_mods") or []) if n]
    if not want:
        return []
    have = set(available_modpacks(paths))
    gone = [n for n in want if n not in have]
    if gone:
        log("要合并的 mod 已经不在游戏里，已跳过：" + "、".join(gone))
    return [n for n in want if n in have]


def build(profile, vanilla, paths, log=print):
    """Build mod.ff from profile. Returns (path, summary)."""
    missing = paths.check()
    if missing:
        raise RuntimeError("找不到必要文件：\n" + "\n".join(missing))
    edited, derived_info = effective_edits(profile, vanilla)
    scav_gl = scav_weapon_edits(profile, vanilla, edited)
    chars = selected_characters(profile, log)
    packs = selected_animpacks(profile, log)
    mpacks = selected_modpacks(profile, paths, log)
    card_on, emblem_on = cardpack.active(profile)
    scope_on = scopepack.active(profile)
    if not edited and not profile.get("unlimited_sprint") and not scav_enabled(profile) \
            and not chars and not packs and not mpacks \
            and not card_on and not emblem_on and not scope_on \
            and not dualmag.enabled(profile) and not dwcompat.enabled(profile) \
            and not dwvariant.enabled(profile) and not profile.get("grip_buff_10x"):
        raise RuntimeError("当前没有任何修改，无需安装。")
    for lh, dw in sorted(derived_info.items()):
        log("双持同步：%s → %s（%d 项）" % (dw, lh, len(edited[lh])))
    if scav_gl:
        log("食腐鸟：%d 把下挂榴弹 maxAmmo=%s、startAmmo=%s（出生 1+%s，每包 +%d 发）"
            % (len(scav_gl_weapons(vanilla)), SCAV_GL_MAXAMMO, SCAV_GL_STARTAMMO,
               scav_spawn_reserve(), SCAV_GL_AMOUNT))

    shutil.rmtree(BUILD_DIR, ignore_errors=True)
    raw = os.path.join(BUILD_DIR, "raw")
    zone = ["// generated by WeaponForge", ">game,T6", ""]

    # a small text asset so the zone is never empty (e.g. only global options enabled)
    info = os.path.join(raw, "weaponforge", "info.txt")
    os.makedirs(os.path.dirname(info), exist_ok=True)
    with open(info, "w", encoding="ascii") as f:
        f.write("WeaponForge mod: %d weapon(s); unlimited_sprint=%d scav_gl=%d scav_explosive=%d\n"
                % (len(edited), 1 if profile.get("unlimited_sprint") else 0,
                   1 if profile.get("scav_gl_ammo") else 0,
                   1 if profile.get("scav_drop_explosive") else 0))
    zone.append("rawfile,weaponforge/info.txt")
    merge_lines, merge_own, merge_summary, merge_meta = [], set(), "", {}
    if mpacks:
        log("解包外部 mod：" + "、".join(mpacks))
        merge_lines, merge_own, merge_summary, merge_meta = modpack.prepare(
            paths, mpacks, raw, os.path.join(BUILD_DIR, "_merge_src"), log)
        if merge_meta.get("weapons"):
            log("  合并 mod 新增武器：" + "、".join(merge_meta["weapons"]))
        # images only keep their pixels when the Linker writes them into mod.iwd
        if modpack.has_images(merge_lines):
            zone.insert(2, ">iwd,mod")
    if scope_on and mpacks:
        scopepack.patch_merged(raw, AssetFile, log)
    if chars or card_on or emblem_on or scope_on:
        # character / card / emblem textures are not stored in the ff: the Linker writes them to mod.iwd
        if ">iwd,mod" not in zone:
            zone.insert(2, ">iwd,mod")
    card_lines, card_names, card_summary = cardpack.prepare(profile, raw, paths.oat, log)
    scope_lines, scope_names, scope_summary = scopepack.prepare(profile, vanilla, raw, paths.oat, log)
    zone.extend(scope_lines)
    zone.extend(card_lines)  # before the characters (their xmodels must stay last / consecutive)

    # sub-assets weapons read from raw files (accuracy graphs etc.)
    for sub in os.listdir(VANILLA_DIR):
        src = os.path.join(VANILLA_DIR, sub)
        if os.path.isdir(src) and sub not in ("weapons", "attachment", "attachmentunique", "zone_source"):
            # merged external mods may already have created this folder (e.g. mp/ stringtables):
            # merge into it and never overwrite a file a merged mod put there
            shutil.copytree(src, os.path.join(raw, sub), dirs_exist_ok=True,
                            copy_function=lambda s, d: None if os.path.exists(d)
                            else shutil.copy2(s, d))

    # animation packs: their anim / reload-time fields go first, stat edits of the profile win
    pack_w, pack_au = animpack.edits(packs)
    pack_w = {w: e for w, e in pack_w.items() if w in vanilla.weapons}
    au_edits = {au: dict(e) for au, e in pack_au.items() if au in vanilla.attachments_unique}
    if scope_on:  # sniper scope ring: overlay material + size fields (profile edits still win)
        sc_w, sc_au = scopepack.edits(vanilla)
        for w, e in sc_w.items():
            pack_w.setdefault(w, {}).update(e)
        for au, e in sc_au.items():
            au_edits.setdefault(au, {}).update(e)
    all_weapons = sorted(set(edited) | set(pack_w))
    for weapon in all_weapons:
        edits = dict(pack_w.get(weapon, {}))
        edits.update(edited.get(weapon, {}))
        wf = AssetFile(vanilla.weapons[weapon].dump())
        for k, v in edits.items():
            if wf.has(k):
                wf.set(k, v)
        wf.save(os.path.join(raw, "weapons", weapon))
        zone.append("weapon," + weapon)

        loc_edits = {k: v for k, v in edited.get(weapon, {}).items() if k.startswith("loc")}
        if profile.get("sync_locations") and loc_edits:
            for au in vanilla.au_for_weapon(weapon):
                af = vanilla.attachments_unique[au]
                hit = {k: v for k, v in loc_edits.items() if af.has(k)}
                if hit:
                    au_edits.setdefault(au, {}).update(hit)
    au_written = 0
    for au, e in sorted(au_edits.items()):
        af = AssetFile(vanilla.attachments_unique[au].dump())
        for k, v in e.items():
            if af.has(k):
                af.set(k, v)
        af.save(os.path.join(raw, "attachmentunique", au))
        zone.append("attachmentunique," + au)
        au_written += 1
    table_editors = []
    if dualmag.enabled(profile):
        table_editors.append(dualmag._edit_rows)
    if dwcompat.enabled(profile):
        table_editors.append(dwcompat._edit_rows)
    if table_editors:
        # table: the pair matrix lives in patch_mp; a single mod zone stringtable overrides it (stock untouched)
        tpath = os.path.join(raw, "mp", "attachmenttable.csv")
        if os.path.isfile(tpath) and merge_lines:  # a merged mod (e.g. camo) ships its own table: edit that one
            with open(tpath, "rb") as f:
                table = f.read().decode("latin-1")
        else:
            cache = dwcompat.ensure_stock_table(paths, log)
            with open(cache, "rb") as f:
                table = f.read().decode("latin-1")
        for edit_rows in table_editors:
            table = edit_rows(table)
        os.makedirs(os.path.dirname(tpath), exist_ok=True)
        with open(tpath, "w", encoding="latin-1", newline="") as f:
            f.write(table)
        zone.append("stringtable,mp/attachmenttable.csv")
    if dualmag.enabled(profile):
        # per-gun combination assets are opt-in: they crash the game (0xC0000005 at spawn) in testing
        added_au = {}
        if profile.get("fast_mag_combo_au", False):
            added_au = dualmag.combo_aus(vanilla, au_edits, log)
            for au, af in sorted(added_au.items()):
                af.save(os.path.join(raw, "attachmentunique", au))
                zone.append("attachmentunique," + au)
        log("Fast Mag + Ext Clip: table override + %d combo assets" % len(added_au))
    if dwcompat.enabled(profile):
        log("Dual Wield + 6 attachments: table override (dw <-> %s)"
            % ", ".join(dwcompat.COMPAT_ATTACHMENTS))
    if profile.get("grip_buff_10x") and "grip" in vanilla.attachments:
        gf = AssetFile(vanilla.attachments["grip"].dump())
        for k, v in GRIP_10X_FIELDS.items():
            if gf.has(k):
                gf.set(k, v)
        gf.save(os.path.join(raw, "attachment", "grip"))
        zone.append("attachment,grip")
        log("握把效果 ×10：adsRecoilReductionRate/Limit=0.5, adsViewKickCenterSpeedScale=1.2")
    dwv_own = set()
    if dwvariant.enabled(profile):
        _dwv_pairs, dwv_own = dwvariant.prepare(vanilla, raw, zone, log)
    if merge_lines:
        # anything this tool writes itself wins over the same-named asset of a merged mod
        have = set(zone)
        kept = [l for l in merge_lines if l not in have]
        dropped = len(merge_lines) - len(kept)
        zone.extend(kept)
        log("%s：%d 条 zone 行%s" % (merge_summary, len(kept),
                                     "（%d 条与本工具的改动同名，以本工具为准）" % dropped
                                     if dropped else ""))
    if packs:
        animpack.copy_raw(packs, raw)
        zone.extend(animpack.zone_lines(packs))
        log("合并动作包：" + "、".join(p.get("label") or p["name"] for p in packs))

    if chars:
        charpack.copy_raw(chars, raw)
        zone.extend(charpack.zone_lines(chars))  # last, so each character's xmodels are consecutive
        log("合并人物模型：" + "、".join("%s→%s" % (c.get("label") or c["name"], "/".join(
            charpack.FACTIONS.get(f, f) for f in c["factions"])) for c in chars))
    log("写入 %d 把武器%s，开始链接…" % (
        len(all_weapons), "、%d 个配件组合" % au_written if au_written else ""))
    ff = _link(paths, zone, log)

    if profile.get("pack_mode") == "slim":
        log("精简模式：把模型/动画/贴图等改为引用原版，重新链接…")
        # character / animation-pack assets exist only in this mod: never reference them
        own = charpack.asset_names(chars) | animpack.asset_names(packs) | card_names | scope_names \
            | merge_own | dwv_own
        refs = sorted({"%s,,%s" % (t, n.lstrip(",")) for t, n in _list_zone(paths, ff)
                       if t in REF_TYPES and not n.startswith(",") and n not in own})
        ff = _link(paths, zone + refs, log)

    if chars:
        charpack.post_link(ff, chars, log)
    banks = _soundbanks(ff)
    with open(BUILD_CHARS, "w", encoding="utf-8") as f:
        json.dump([c["name"] for c in chars], f)
    with open(BUILD_ANIMS, "w", encoding="utf-8") as f:
        json.dump([p["name"] for p in packs], f)
    with open(BUILD_CARDS, "w", encoding="utf-8") as f:
        json.dump({"card": card_on, "emblem": emblem_on}, f)
    with open(BUILD_MODPACKS, "w", encoding="utf-8") as f:
        json.dump(mpacks, f, ensure_ascii=False)
    with open(BUILD_SOUNDBANKS, "w", encoding="utf-8") as f:
        json.dump(banks, f, ensure_ascii=False)

    size = os.path.getsize(ff)
    summary = "%d 把武器，mod.ff %.1f KB" % (len(edited), size / 1024.0)
    if mpacks:
        iwd = os.path.join(os.path.dirname(ff), "mod.iwd")
        summary += "，合并外部 mod %s（mod.iwd %.1f MB）" % (
            "、".join(mpacks), os.path.getsize(iwd) / 1048576.0 if os.path.isfile(iwd) else 0.0)
    if banks:
        summary += "，音效 bank %s" % "、".join(banks)
    if chars:
        iwd = os.path.join(os.path.dirname(ff), "mod.iwd")
        summary += "，%d 个人物模型（mod.iwd %.1f MB）" % (len(chars), os.path.getsize(iwd) / 1048576.0)
    if packs:
        summary += "，%d 个动作包" % len(packs)
    if card_summary:
        summary += "，" + card_summary
    if scope_summary:
        summary += "，" + scope_summary
    scav_bits = [s for s, on in (("食腐鸟补下挂榴弹", profile.get("scav_gl_ammo")),
                                 ("爆炸击杀掉包", profile.get("scav_drop_explosive")),
                                 ("握把效果×10", profile.get("grip_buff_10x")),
                                 ("双持+配件(实验)", dwvariant.enabled(profile))) if on]
    if scav_bits:
        summary += "，" + "、".join(scav_bits)
    log("构建完成：" + summary)
    return ff, summary


SPRINT_SCRIPT_NAME = "weaponforge_sprint.gsc"
SPRINT_SCRIPT = r"""/*
	weaponforge_sprint.gsc - generated by WeaponForge. Do not edit; reinstall from the tool.
	Unlimited sprint via the stock perk specialty_unlimitedsprint (used by the
	One in the Chamber wager mode). Only active while mod %(mod)s is loaded.
*/

init()
{
	if ( !issubstr( getdvar( "fs_game" ), "%(mod)s" ) )
	{
		return;
	}

	level.wf_sprint_bots = %(bots)d;
	level thread wf_sprint_on_connect();
}

wf_sprint_on_connect()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread wf_sprint_on_spawn();
	}
}

wf_sprint_on_spawn()
{
	self endon( "disconnect" );

	for ( ;; )
	{
		self waittill( "spawned_player" );

		if ( !level.wf_sprint_bots && self istestclient() )
		{
			continue;
		}

		self thread wf_sprint_keep();
	}
}

// loadout changes clear perks, so keep re-applying while alive
wf_sprint_keep()
{
	self endon( "disconnect" );
	self endon( "death" );
	self notify( "wf_sprint_keep" );
	self endon( "wf_sprint_keep" );

	for ( ;; )
	{
		if ( !self hasperk( "specialty_unlimitedsprint" ) )
		{
			self setperk( "specialty_unlimitedsprint" );
		}

		wait 0.5;
	}
}
"""


def sprint_script_path(paths):
    return os.path.join(paths.game, "storage", "t6", "scripts", "mp", SPRINT_SCRIPT_NAME)


# ---------------------------------------------------------------- scavenger QoL
#
# Two independent options, both only active while mp_weaponforge is loaded:
#   scav_gl_ammo        - the bag also refills the underbarrel launcher (gl_*_mp)
#   scav_drop_explosive - explosive kills drop a bag too
# The first one needs a weapon edit as well: in the stock game every gl_*_mp has
# maxAmmo=1 (ammoCountClipRelative=0, so the value is an absolute round count),
# which caps the reserve at one round no matter what the script does.

SCAV_SCRIPT_NAME = "scav_tweak.gsc"
SCAV_GL_AMOUNT = 1          # rounds given per bag
SCAV_GL_MAXAMMO = "3"       # reserve cap
# startAmmo is the ABSOLUTE round count on spawn (ammoCountClipRelative=0 on gl_*),
# so 3 means one loaded + two in reserve. The stock game ships 2 (one + one).
SCAV_GL_STARTAMMO = "3"


def scav_spawn_reserve():
    """Rounds in reserve at spawn, for display only (startAmmo - the loaded one)."""
    return str(int(SCAV_GL_STARTAMMO) - 1)
SCAV_GL_WEAPONS = ("gl_an94_mp", "gl_hk416_mp", "gl_sa58_mp", "gl_saritch_mp", "gl_scar_mp",
                   "gl_sig556_mp", "gl_tar21_mp", "gl_type95_mp", "gl_xm8_mp")


def scav_enabled(profile):
    return bool(profile.get("scav_gl_ammo") or profile.get("scav_drop_explosive"))


def scav_gl_weapons(vanilla):
    """All underbarrel launchers: inventoryType=altmode and a gl_ name prefix."""
    names = [n for n, w in vanilla.weapons.items()
             if n.startswith("gl_") and w.get("inventoryType") == "altmode"]
    return sorted(names) or list(SCAV_GL_WEAPONS)


def scav_weapon_edits(profile, vanilla, edited):
    """Fold the gl_* ammo changes into `edited` (explicit per-weapon edits win)."""
    if not profile.get("scav_gl_ammo"):
        return 0
    changed = 0
    for name in scav_gl_weapons(vanilla):
        wf = vanilla.weapons.get(name)
        if wf is None:
            continue
        e = edited.setdefault(name, {})
        for key, value in (("maxAmmo", SCAV_GL_MAXAMMO), ("startAmmo", SCAV_GL_STARTAMMO)):
            if key in e or not wf.has(key) or wf.get(key) == value:
                continue
            e[key] = value
            changed += 1
        if not e:
            edited.pop(name, None)
    return changed


def scav_script_path(paths):
    return os.path.join(paths.game, "storage", "t6", "scripts", "mp", SCAV_SCRIPT_NAME)


SCAV_SCRIPT = r"""/*
	scav_tweak.gsc - generated by WeaponForge. Do not edit; reinstall from the tool.
	Scavenger (specialty_scavenger) quality of life:
	  1) bags also refill the underbarrel grenade launcher (gl_*_mp)
	  2) explosive kills drop a bag too (the stock game only drops on bullet/melee kills)
	Only active while mod %(mod)s is loaded.
*/

init()
{
	if ( !issubstr( getdvar( "fs_game" ), "%(mod)s" ) )
	{
		return;
	}

	level.scav_gl_on = %(gl)d;
	level.scav_explosive_on = %(expl)d;
	level.scav_gl_amount = %(amount)d;

	if ( level.scav_gl_on )
	{
		func = getfunction( "maps/mp/gametypes/_weapons", "scavenger_think" );

		if ( isdefined( func ) )
		{
			replacefunc( func, ::wf_scavenger_think );
		}
	}

	if ( level.scav_explosive_on )
	{
		func = getfunction( "maps/mp/gametypes/_weapons", "dropweaponfordeath" );

		if ( isdefined( func ) )
		{
			replacefunc( func, ::wf_dropweaponfordeath );
		}
	}
}

/*
	Helper: the stock scavenger_think builds this list with array_exclude/arrayremovevalue
	from common_scripts\utility; we do it by hand so this file needs no #include.
*/
wf_scav_offhand_list( all, primaries )
{
	out = [];

	for ( i = 0; i < all.size; i++ )
	{
		w = all[i];

		if ( w == "knife_mp" )
		{
			continue;
		}

		if ( wf_scav_in_array( primaries, w ) )
		{
			continue;
		}

		out[out.size] = w;
	}

	return out;
}

wf_scav_in_array( arr, value )
{
	for ( i = 0; i < arr.size; i++ )
	{
		if ( arr[i] == value )
		{
			return true;
		}
	}

	return false;
}

/*
	Same as maps\mp\_utility::getdvarfloatdefault, inlined: that function is GSC, not a
	builtin (calling it unqualified is an "Unresolved external" at map load).
*/
wf_scav_clip_multiplier()
{
	value = getdvar( "scavenger_clip_multiplier" );

	if ( value == "" )
	{
		return 1;
	}

	return float( value );
}

wf_scav_explosive_mod( meansofdeath )
{
	switch ( meansofdeath )
	{
		case "MOD_GRENADE":
		case "MOD_GRENADE_SPLASH":
		case "MOD_EXPLOSIVE":
		case "MOD_EXPLOSIVE_SPLASH":
		case "MOD_PROJECTILE":
		case "MOD_PROJECTILE_SPLASH":
		case "MOD_IMPACT":
			return true;
	}

	return false;
}

/*
	Replacement for maps\mp\gametypes\_weapons::scavenger_think.
	Stock body plus: every owned gl_*_mp (underbarrel launcher) gets
	level.scav_gl_amount rounds, capped by weaponmaxammo() (3 with the matching
	weapon edit, 1 in the stock game). The original cannot be called once it is
	replaced, so the whole body lives here.
*/
wf_scavenger_think()
{
	self endon( "death" );
	self waittill( "scavenger", player );
	primaries = player getweaponslistprimaries();
	others = wf_scav_offhand_list( player getweaponslist( 1 ), primaries );
	player playsound( "fly_equipment_pickup_npc" );
	player playlocalsound( "fly_equipment_pickup_plr" );

	if ( isdefined( player.scavenger_icon ) )
	{
		player.scavenger_icon.alpha = 1;
		player.scavenger_icon fadeovertime( 2.5 );
		player.scavenger_icon.alpha = 0;
	}

	loadout_primary = player maps\mp\gametypes\_weapons::loadout_get_offhand_weapon( "primarygrenade" );
	loadout_primary_count = player maps\mp\gametypes\_weapons::loadout_get_offhand_count( "primarygrenadecount" );
	loadout_secondary = player maps\mp\gametypes\_weapons::loadout_get_offhand_weapon( "specialgrenade" );
	loadout_secondary_count = player maps\mp\gametypes\_weapons::loadout_get_offhand_count( "specialgrenadeCount" );

	for ( i = 0; i < others.size; i++ )
	{
		weapon = others[i];

		if ( maps\mp\gametypes\_weapon_utils::ishackweapon( weapon ) )
		{
			continue;
		}

		if ( getsubstr( weapon, 0, 3 ) == "gl_" )
		{
			gl_cap = weaponmaxammo( weapon );

			if ( !isdefined( gl_cap ) || gl_cap < 1 )
			{
				continue;
			}

			gl_stock = player getweaponammostock( weapon );

			if ( gl_stock < gl_cap )
			{
				gl_ammo = gl_stock + level.scav_gl_amount;

				if ( gl_ammo > gl_cap )
				{
					gl_ammo = gl_cap;
				}

				player setweaponammostock( weapon, gl_ammo );
				player.scavenged = 1;
			}

			continue;
		}

		switch ( weapon )
		{
			case "satchel_charge_mp":
				if ( player maps\mp\gametypes\_weaponobjects::anyobjectsinworld( weapon ) )
				{
					break;
				}
			case "bouncingbetty_mp":
			case "claymore_mp":
			case "frag_grenade_mp":
			case "hatchet_mp":
			case "sticky_grenade_mp":
				if ( isdefined( player.grenadetypeprimarycount ) && player.grenadetypeprimarycount < 1 )
				{
					break;
				}
			case "concussion_grenade_mp":
			case "emp_grenade_mp":
			case "flash_grenade_mp":
			case "nightingale_mp":
			case "pda_hack_mp":
			case "proximity_grenade_mp":
			case "sensor_grenade_mp":
			case "tabun_gas_mp":
			case "trophy_system_mp":
			case "willy_pete_mp":
				if ( isdefined( player.grenadetypesecondarycount ) && player.grenadetypesecondarycount < 1 )
				{
					break;
				}

				maxammo = weaponmaxammo( weapon );
				stock = player getweaponammostock( weapon );

				if ( isdefined( level.customloadoutscavenge ) )
				{
					maxammo = self [[ level.customloadoutscavenge ]]( weapon );
				}
				else if ( weapon == loadout_primary )
				{
					maxammo = loadout_primary_count;
				}
				else if ( weapon == loadout_secondary )
				{
					maxammo = loadout_secondary_count;
				}

				if ( stock < maxammo )
				{
					ammo = stock + 1;

					if ( ammo > maxammo )
					{
						ammo = maxammo;
					}

					player setweaponammostock( weapon, ammo );
					player.scavenged = 1;
					player thread maps\mp\_challenges::scavengedgrenade();
				}

				break;
		}
	}

	for ( i = 0; i < primaries.size; i++ )
	{
		weapon = primaries[i];

		if ( maps\mp\gametypes\_weapon_utils::ishackweapon( weapon ) )
		{
			continue;
		}

		stock = player getweaponammostock( weapon );
		start = player getfractionstartammo( weapon );
		clip = weaponclipsize( weapon );
		clip = clip * wf_scav_clip_multiplier();
		clip = int( clip );
		maxammo = weaponmaxammo( weapon );

		if ( stock < maxammo - clip )
		{
			ammo = stock + clip;
			player setweaponammostock( weapon, ammo );
			player.scavenged = 1;
			continue;
		}

		player setweaponammostock( weapon, maxammo );
		player.scavenged = 1;
	}
}

/*
	Replacement for maps\mp\gametypes\_weapons::dropweaponfordeath.
	Stock body (drop the victim's weapon on the ground) plus: when the killing
	blow was explosive, also run the scavenger drop that the stock game skips for
	MOD_GRENADE / MOD_EXPLOSIVE / MOD_PROJECTILE and their splash variants.
	Called once per non-suicide, non-teamkill death from callback_playerkilled.
*/
wf_dropweaponfordeath( attacker, sweapon, smeansofdeath )
{
	if ( isdefined( attacker ) && level.scav_explosive_on && wf_scav_explosive_mod( smeansofdeath ) )
	{
		self maps\mp\gametypes\_weapons::dropscavengerfordeath( attacker );
	}

	if ( level.disableweapondrop == 1 )
	{
		return;
	}

	weapon = self.lastdroppableweapon;

	if ( isdefined( self.droppeddeathweapon ) )
	{
		return;
	}

	if ( !isdefined( weapon ) )
	{
		return;
	}

	if ( weapon == "none" )
	{
		return;
	}

	if ( !self hasweapon( weapon ) )
	{
		return;
	}

	if ( !self anyammoforweaponmodes( weapon ) )
	{
		return;
	}

	if ( !maps\mp\gametypes\_weapons::shoulddroplimitedweapon( weapon, self ) )
	{
		return;
	}

	if ( maps\mp\killstreaks\_killstreak_weapons::isheldkillstreakweapon( weapon ) )
	{
		return;
	}

	clipammo = self getweaponammoclip( weapon );
	stockammo = self getweaponammostock( weapon );
	clip_and_stock_ammo = clipammo + stockammo;

	if ( !clip_and_stock_ammo )
	{
		return;
	}

	stockmax = weaponmaxammo( weapon );

	if ( stockammo > stockmax )
	{
		stockammo = stockmax;
	}

	item = self dropitem( weapon );

	if ( !isdefined( item ) )
	{
		return;
	}

	maps\mp\gametypes\_weapons::droplimitedweapon( weapon, self, item );
	self.droppeddeathweapon = 1;
	item itemweaponsetammo( clipammo, stockammo );
	item.owner = self;
	item.ownersattacker = attacker;
	item.sweapon = sweapon;
	item.smeansofdeath = smeansofdeath;
	item thread maps\mp\gametypes\_weapons::watchpickup();
	item thread maps\mp\gametypes\_weapons::deletepickupafterawhile();
}
"""


# ---------------------------------------------------------------- dual wield + attachments variant (experimental)
#
# Experimental runtime fix for equipping Dual Wield (dw) together with other
# attachments. Stock getloadoutweapon returns `<base>_dw_<att1>[_<att2>]_mp` which
# does not exist; wf_dwv_giveloadout rewrites it to `<base>_dw_mp+<att1>[+<att2>]`.

DWVARIANT_SCRIPT_NAME = "weaponforge_dwvariant.gsc"
DWVARIANT_SCRIPT = r"""/*
	weaponforge_dwvariant.gsc - generated by WeaponForge. Do not edit; reinstall from the tool.
	Experimental Dual Wield + attachments support: rewrites getloadoutweapon
	`<base>_dw_<att1>[_<att2>]_mp` strings to `<base>_dw_mp+<att1>[+<att2>]`.
	Only active while mod %(mod)s is loaded. (Untested in-game.)
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\killstreaks\_killstreaks;
#include maps\mp\teams\_teams;
#include maps\mp\gametypes\_class;

init()
{
	if ( !issubstr( getdvar( "fs_game" ), "%(mod)s" ) )
	{
		return;
	}

	func = getfunction( "maps/mp/gametypes/_class", "giveloadout" );

	if ( isdefined( func ) )
	{
		replacefunc( func, ::wf_dwv_giveloadout );
	}
}

// Convert `<base>_dw_<att1>[_<att2>...]_mp` -> `<base>_dw_mp+<att1>[+<att2>...]`
wf_dwv_rewrite( weapon )
{
	if ( !isdefined( weapon ) || weapon == "" || weapon == "weapon_null_mp" || weapon == "weapon_null" )
	{
		return weapon;
	}

	if ( issubstr( weapon, "+" ) || !issubstr( weapon, "_dw_" ) )
	{
		return weapon;
	}

	toks = strtok( weapon, "_" );

	if ( toks.size < 4 || toks[toks.size - 1] != "mp" )
	{
		return weapon;
	}

	dw_idx = -1;

	for ( i = toks.size - 3; i >= 1; i-- )
	{
		if ( toks[i] == "dw" )
		{
			dw_idx = i;
			break;
		}
	}

	if ( dw_idx < 1 )
	{
		return weapon;
	}

	base = toks[0];

	for ( i = 1; i < dw_idx; i++ )
	{
		base = base + "_" + toks[i];
	}

	out = base + "_dw_mp";

	for ( i = dw_idx + 1; i < toks.size - 1; i++ )
	{
		if ( toks[i] != "" && toks[i] != "none" && toks[i] != "dw" )
		{
			out = out + "+" + toks[i];
		}
	}

	return out;
}

/*
	Replacement for maps\mp\gametypes\_class::giveloadout.
	replacefunc does not chain back to the original, so the full stock body is kept
	verbatim with wf_dwv_rewrite() applied to primary and secondary loadout weapons.
*/
wf_dwv_giveloadout( team, class )
{
	pixbeginevent( "giveLoadout" );
	self takeallweapons();
	primaryindex = 0;
	self.specialty = [];
	self.killstreak = [];
	primaryweapon = undefined;
	self notify( "give_map" );
	class_num_for_killstreaks = 0;
	primaryweaponoptions = 0;
	secondaryweaponoptions = 0;
	playerrenderoptions = 0;
	primarygrenadecount = 0;
	iscustomclass = 0;

	if ( issubstr( class, "CLASS_CUSTOM" ) )
	{
		pixbeginevent( "custom class" );
		class_num = int( class[class.size - 1] ) - 1;

		if ( -1 == class_num )
		{
			class_num = 9;
		}

		self.class_num = class_num;
		self maps\mp\gametypes\_class::reset_specialty_slots( class_num );
		playerrenderoptions = self calcplayeroptions( class_num );
		class_num_for_killstreaks = class_num;
		iscustomclass = 1;
		pixendevent();
	}
	else
	{
		pixbeginevent( "default class" );
		assert( isdefined( self.pers["class"] ), "Player during spawn and loadout got no class!" );
		class_num = level.classtoclassnum[class];
		self.class_num = class_num;
		pixendevent();
	}

	knifeweaponoptions = self calcweaponoptions( class_num, 2 );
	self giveweapon( "knife_mp", 0, knifeweaponoptions );
	self.specialty = self getloadoutperks( class_num );

	if ( level.leaguematch )
	{
		for ( i = 0; i < self.specialty.size; i++ )
		{
			if ( maps\mp\gametypes\_class::isleagueitemrestricted( self.specialty[i] ) )
			{
				arrayremoveindex( self.specialty, i );
				i--;
			}
		}
	}

	self maps\mp\gametypes\_class::register_perks();
	self setactionslot( 3, "altMode" );
	self setactionslot( 4, "" );
	maps\mp\gametypes\_class::givekillstreaks( class_num_for_killstreaks );
	spawnweapon = "";
	initialweaponcount = 0;

	if ( isdefined( self.pers["weapon"] ) && self.pers["weapon"] != "none" && !maps\mp\killstreaks\_killstreaks::iskillstreakweapon( self.pers["weapon"] ) )
	{
		weapon = wf_dwv_rewrite( self.pers["weapon"] );
	}
	else
	{
		weapon = self getloadoutweapon( class_num, "primary" );
		weapon = wf_dwv_rewrite( weapon );
		weapon = maps\mp\gametypes\_class::removeduplicateattachments( weapon );

		if ( maps\mp\killstreaks\_killstreaks::iskillstreakweapon( weapon ) )
		{
			weapon = "weapon_null_mp";
		}
	}

	sidearm = self getloadoutweapon( class_num, "secondary" );
	sidearm = wf_dwv_rewrite( sidearm );
	sidearm = maps\mp\gametypes\_class::removeduplicateattachments( sidearm );

	if ( maps\mp\killstreaks\_killstreaks::iskillstreakweapon( sidearm ) )
	{
		sidearm = "weapon_null_mp";
	}

	self.primaryweaponkill = 0;
	self.secondaryweaponkill = 0;

	if ( self isbonuscardactive( 2, self.class_num ) )
	{
		self.primaryloadoutweapon = weapon;
		self.primaryloadoutaltweapon = weaponaltweaponname( weapon );
		self.secondaryloadoutweapon = sidearm;
		self.secondaryloadoutaltweapon = weaponaltweaponname( sidearm );
	}
	else
	{
		if ( self isbonuscardactive( 0, self.class_num ) )
		{
			self.primaryloadoutweapon = weapon;
		}

		if ( self isbonuscardactive( 1, self.class_num ) )
		{
			self.secondaryloadoutweapon = sidearm;
		}
	}

	if ( sidearm != "weapon_null_mp" )
	{
		secondaryweaponoptions = self calcweaponoptions( class_num, 1 );
	}

	primaryweapon = weapon;

	if ( primaryweapon != "weapon_null_mp" )
	{
		primaryweaponoptions = self calcweaponoptions( class_num, 0 );
	}

	if ( sidearm != "" && sidearm != "weapon_null_mp" && sidearm != "weapon_null" )
	{
		self giveweapon( sidearm, 0, secondaryweaponoptions );

		if ( self hasperk( "specialty_extraammo" ) )
		{
			self givemaxammo( sidearm );
		}

		spawnweapon = sidearm;
		initialweaponcount++;
	}

	primaryweapon = weapon;
	primarytokens = strtok( primaryweapon, "_" );
	self.pers["primaryWeapon"] = primarytokens[0];

	if ( primaryweapon != "" && primaryweapon != "weapon_null_mp" && primaryweapon != "weapon_null" )
	{
		if ( self hasperk( "specialty_extraammo" ) )
		{
			self givemaxammo( primaryweapon );
		}

		self giveweapon( primaryweapon, 0, primaryweaponoptions );
		spawnweapon = primaryweapon;
		initialweaponcount++;
	}

	if ( initialweaponcount < 2 )
	{
		self giveweapon( "knife_held_mp", 0, knifeweaponoptions );

		if ( initialweaponcount == 0 )
		{
			spawnweapon = "knife_held_mp";
		}
	}

	if ( !isdefined( self.spawnweapon ) && isdefined( self.pers["spawnWeapon"] ) )
	{
		self.spawnweapon = self.pers["spawnWeapon"];
	}

	if ( isdefined( self.spawnweapon ) && doesweaponreplacespawnweapon( self.spawnweapon, spawnweapon ) && !self.pers["changed_class"] )
	{
		spawnweapon = self.spawnweapon;
	}

	self.pers["changed_class"] = 0;
	assert( spawnweapon != "" );
	self.spawnweapon = spawnweapon;
	self.pers["spawnWeapon"] = self.spawnweapon;
	self setspawnweapon( spawnweapon );
	grenadetypeprimary = self getloadoutitemref( class_num, "primarygrenade" );

	if ( maps\mp\gametypes\_class::isleagueitemrestricted( grenadetypeprimary ) )
	{
		grenadetypeprimary = "";
	}

	if ( maps\mp\killstreaks\_killstreaks::iskillstreakweapon( grenadetypeprimary + "_mp" ) )
	{
		grenadetypeprimary = "";
	}

	grenadetypesecondary = self getloadoutitemref( class_num, "specialgrenade" );

	if ( maps\mp\gametypes\_class::isleagueitemrestricted( grenadetypesecondary ) )
	{
		grenadetypesecondary = "";
	}

	if ( maps\mp\killstreaks\_killstreaks::iskillstreakweapon( grenadetypesecondary + "_mp" ) )
	{
		grenadetypesecondary = "";
	}

	if ( grenadetypeprimary != "" && grenadetypeprimary != "weapon_null_mp" && self maps\mp\gametypes\_class::isequipmentallowed( grenadetypeprimary ) )
	{
		grenadetypeprimary = grenadetypeprimary + "_mp";
		primarygrenadecount = self getloadoutitem( class_num, "primarygrenadecount" );
	}

	if ( grenadetypesecondary != "" && grenadetypesecondary != "weapon_null_mp" && self maps\mp\gametypes\_class::isequipmentallowed( grenadetypesecondary ) )
	{
		grenadetypesecondary = grenadetypesecondary + "_mp";
		grenadesecondarycount = self getloadoutitem( class_num, "specialgrenadecount" );
	}

	if ( !( grenadetypeprimary != "" && grenadetypeprimary != "weapon_null_mp" && self maps\mp\gametypes\_class::isequipmentallowed( grenadetypeprimary ) ) )
	{
		if ( grenadetypesecondary != level.weapons["frag"] )
		{
			grenadetypeprimary = level.weapons["frag"];
		}
		else
		{
			grenadetypeprimary = level.weapons["flash"];
		}
	}

	self giveweapon( grenadetypeprimary );
	self setweaponammoclip( grenadetypeprimary, primarygrenadecount );
	self switchtooffhand( grenadetypeprimary );
	self.grenadetypeprimary = grenadetypeprimary;
	self.grenadetypeprimarycount = primarygrenadecount;

	if ( self.grenadetypeprimarycount > 1 )
	{
		self dualgrenadesactive();
	}

	if ( grenadetypesecondary != "" && grenadetypesecondary != "weapon_null_mp" && self maps\mp\gametypes\_class::isequipmentallowed( grenadetypesecondary ) )
	{
		self setoffhandsecondaryclass( grenadetypesecondary );
		self giveweapon( grenadetypesecondary );
		self setweaponammoclip( grenadetypesecondary, grenadesecondarycount );
		self.grenadetypesecondary = grenadetypesecondary;
		self.grenadetypesecondarycount = grenadesecondarycount;
	}

	self bbclasschoice( class_num, primaryweapon, sidearm );

	if ( !sessionmodeiszombiesgame() )
	{
		for ( i = 0; i < 3; i++ )
		{
			if ( level.loadoutkillstreaksenabled && isdefined( self.killstreak[i] ) && isdefined( level.killstreakindices[self.killstreak[i]] ) )
			{
				killstreaks[i] = level.killstreakindices[self.killstreak[i]];
				continue;
			}

			killstreaks[i] = 0;
		}

		self recordloadoutperksandkillstreaks( primaryweapon, sidearm, grenadetypeprimary, grenadetypesecondary, killstreaks[0], killstreaks[1], killstreaks[2] );
	}

	self maps\mp\teams\_teams::set_player_model( team, weapon );
	self maps\mp\gametypes\_class::initstaticweaponstime();
	self thread maps\mp\gametypes\_class::initweaponattachments( spawnweapon );
	self setplayerrenderoptions( playerrenderoptions );

	if ( isdefined( self.movementspeedmodifier ) )
	{
		self setmovespeedscale( self.movementspeedmodifier * self getmovespeedscale() );
	}

	if ( isdefined( level.givecustomloadout ) )
	{
		spawnweapon = self [[ level.givecustomloadout ]]();

		if ( isdefined( spawnweapon ) )
		{
			self thread maps\mp\gametypes\_class::initweaponattachments( spawnweapon );
		}
	}

	self maps\mp\gametypes\_class::cac_selector();

	if ( !isdefined( self.firstspawn ) )
	{
		if ( isdefined( spawnweapon ) )
		{
			self initialweaponraise( spawnweapon );
		}
		else
		{
			self initialweaponraise( weapon );
		}
	}
	else
	{
		self seteverhadweaponall( 1 );
	}

	self.firstspawn = 0;
	pixendevent();
}
"""


def dwvariant_script_path(paths):
    return os.path.join(paths.game, "storage", "t6", "scripts", "mp", DWVARIANT_SCRIPT_NAME)


def install_scripts(profile, paths, log=print):
    """Write or remove the global player-option scripts to match the profile."""
    p = sprint_script_path(paths)
    if profile.get("unlimited_sprint"):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="ascii", newline="\n") as f:
            f.write(SPRINT_SCRIPT % {"mod": MOD_NAME,
                                     "bots": 1 if profile.get("unlimited_sprint_bots") else 0})
        log("无限冲刺：已写入 %s（人机%s）" % (p, "也生效" if profile.get("unlimited_sprint_bots") else "不生效"))
    elif os.path.isfile(p):
        os.remove(p)
        log("无限冲刺：已关闭，删除 " + p)

    sp = scav_script_path(paths)
    if scav_enabled(profile):
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        gl_on = bool(profile.get("scav_gl_ammo"))
        expl_on = bool(profile.get("scav_drop_explosive"))
        with open(sp, "w", encoding="ascii", newline="\n") as f:
            f.write(SCAV_SCRIPT % {"mod": MOD_NAME,
                                   "gl": 1 if gl_on else 0,
                                   "expl": 1 if expl_on else 0,
                                   "amount": SCAV_GL_AMOUNT})
        log("食腐鸟：已写入 %s（%s）" % (sp, "、".join(
            [s for s, on in (("弹药包补下挂榴弹", gl_on), ("爆炸击杀也掉包", expl_on)) if on])))
    elif os.path.isfile(sp):
        os.remove(sp)
        log("食腐鸟：已关闭，删除 " + sp)

    dvp = dwvariant_script_path(paths)
    if dwvariant.enabled(profile):
        os.makedirs(os.path.dirname(dvp), exist_ok=True)
        with open(dvp, "w", encoding="ascii", newline="\n") as f:
            f.write(DWVARIANT_SCRIPT % {"mod": MOD_NAME})
        log("双持+配件(实验)：已写入 " + dvp)
    elif os.path.isfile(dvp):
        os.remove(dvp)
        log("双持+配件(实验)：已关闭，删除 " + dvp)


# ---------------------------------------------------------------- sound banks
#
# A merged weapon port ships a soundbank asset; the Linker compiles it into
# <bank>.sabl next to mod.ff. That file is not part of mod.ff, so it has to travel with
# the mod or the merged weapon is silent. Plutonium's search directory for a mod zone's
# bank is not confirmed, so it is copied both next to mod.ff and into mod\sound\ (same as
# MW3Port does for its standalone builds).

def _soundbanks(ff):
    out = os.path.dirname(ff)
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(out, "*.sabl")))


def _remove_sabl(mod_dir):
    removed = []
    for d in (mod_dir, os.path.join(mod_dir, "sound")):
        if not os.path.isdir(d):
            continue
        for p in glob.glob(os.path.join(d, "*.sabl")):
            try:
                os.remove(p)
                removed.append(p)
            except OSError:
                pass
    sd = os.path.join(mod_dir, "sound")
    try:
        if os.path.isdir(sd) and not os.listdir(sd):
            os.rmdir(sd)
    except OSError:
        pass
    return removed


def _install_sabl(mod_dir, log=print):
    try:
        with open(BUILD_SOUNDBANKS, "r", encoding="utf-8") as f:
            banks = json.load(f)
    except (OSError, ValueError):
        banks = []
    _remove_sabl(mod_dir)  # a previous build may have shipped a bank this one does not
    copied = []
    src_dir = os.path.join(BUILD_DIR, "zone_out", "mod")
    for name in banks:
        src = os.path.join(src_dir, name)
        if not os.path.isfile(src):
            log("  ⚠ 找不到音效 bank 文件：%s" % src)
            continue
        shutil.copyfile(src, os.path.join(mod_dir, name))
        sd = os.path.join(mod_dir, "sound")
        os.makedirs(sd, exist_ok=True)
        shutil.copyfile(src, os.path.join(sd, name))
        copied.append(name)
    return copied


# ---------------------------------------------------------------- map zones of merged mods (2026-12-05)
# A merged mod that is a custom MAP (mp_shipment: mod.ff = vision / compass / loadscreen, plus <map>.ff with the BSP and
# mod.iwd with the world textures) cannot be loaded next to mp_weaponforge (one mod at a time). mod.ff is merged like any
# other mod; the map zone(s) are copied next to mod.ff and the map's textures (only referenced by the map zone, so the
# Linker does not write them) are appended to the installed mod.iwd.
MAPZONES_MANIFEST = "wf_mapzones.json"


def _mod_roots(paths):
    return [os.path.join(paths.game, "storage", "t6", "mods"), modpack.WEAPON_MODS_DIR]


def _remove_map_zones(mod_dir, log=print):
    mf = os.path.join(mod_dir, MAPZONES_MANIFEST)
    if not os.path.isfile(mf):
        return []
    removed = []
    try:
        with open(mf, "r", encoding="utf-8") as f:
            names = json.load(f)
    except (OSError, ValueError):
        names = []
    for n in names:
        p = os.path.join(mod_dir, n)
        if os.path.isfile(p):
            os.remove(p)
            removed.append(n)
    os.remove(mf)
    return removed


def _install_map_zones(paths, merged, iwd_dst, log=print):
    import zipfile
    _remove_map_zones(paths.mod_dir)
    copied = []
    for name in merged:
        for root in _mod_roots(paths):
            d = os.path.join(root, name)
            if not os.path.isdir(d):
                continue
            ffs = [f for f in sorted(os.listdir(d)) if f.lower().endswith(".ff") and f.lower() != "mod.ff"]
            if not ffs:
                continue
            for f in ffs:
                shutil.copyfile(os.path.join(d, f), os.path.join(paths.mod_dir, f))
                copied.append(f)
            iwd_src = os.path.join(d, "mod.iwd")
            if os.path.isfile(iwd_src):
                if not os.path.isfile(iwd_dst):
                    shutil.copyfile(iwd_src, iwd_dst)
                    added = -1
                else:
                    added = 0
                    with zipfile.ZipFile(iwd_src) as zin, zipfile.ZipFile(
                            iwd_dst, "a", compression=zipfile.ZIP_STORED, allowZip64=True) as zout:
                        have = set(zout.namelist())
                        for info in zin.infolist():
                            if info.filename in have:
                                continue
                            zout.writestr(info.filename, zin.read(info.filename))
                            added += 1
                log("地图 mod %s：复制地图 zone %s；mod.iwd %s" % (
                    name, "、".join(ffs), "整包复制" if added < 0 else "追加 %d 个贴图" % added))
            else:
                log("地图 mod %s：复制地图 zone %s（没有 mod.iwd）" % (name, "、".join(ffs)))
            break
    if copied:
        with open(os.path.join(paths.mod_dir, MAPZONES_MANIFEST), "w", encoding="utf-8") as f:
            json.dump(copied, f)
    return copied


def install(ff, paths, summary, log=print):
    os.makedirs(paths.mod_dir, exist_ok=True)
    shutil.copyfile(ff, os.path.join(paths.mod_dir, "mod.ff"))
    names = []
    if os.path.isfile(BUILD_CHARS):
        with open(BUILD_CHARS, "r", encoding="utf-8") as f:
            names = json.load(f)
    chars = [c for c in available_characters() if c["name"] in names]
    iwd_src = os.path.join(os.path.dirname(ff), "mod.iwd")
    iwd_dst = os.path.join(paths.mod_dir, "mod.iwd")
    if os.path.isfile(iwd_src):  # characters and/or calling card / emblem textures (build dir is fresh)
        shutil.copyfile(iwd_src, iwd_dst)
    elif os.path.isfile(iwd_dst):
        os.remove(iwd_dst)  # a previous build had textures; they are not needed any more
    banks = _install_sabl(paths.mod_dir, log)
    if banks:
        log("音效 bank：已复制 %s（mod 根目录 + sound\\）" % "、".join(banks))
    merged = []
    if os.path.isfile(BUILD_MODPACKS):
        with open(BUILD_MODPACKS, "r", encoding="utf-8") as f:
            merged = json.load(f)
    _install_map_zones(paths, merged, iwd_dst, log)
    desc = "WeaponForge merged pack (%d mods, %d chars)" % (len(merged), len(chars))
    if banks:
        desc += " | " + ", ".join(banks)
    with open(os.path.join(paths.mod_dir, "mod.json"), "w", encoding="utf-8") as f:
        json.dump({"name": MOD_NAME, "author": "WeaponForge",
                   "description": desc,
                   "version": "1.0"}, f, ensure_ascii=False)
    log("已安装到：" + paths.mod_dir)
    charpack.register(MOD_NAME, chars, log)  # (re)writes storage/t6/scripts/mp/charforge.gsc
    pnames = []
    if os.path.isfile(BUILD_ANIMS):
        with open(BUILD_ANIMS, "r", encoding="utf-8") as f:
            pnames = json.load(f)
    animpack.register(MOD_NAME, [p for p in available_animpacks() if p["name"] in pnames], charpack.MODS)
    state = {"card": False, "emblem": False}
    if os.path.isfile(BUILD_CARDS):
        with open(BUILD_CARDS, "r", encoding="utf-8") as f:
            state.update(json.load(f))
    cardpack.write_installed(state)


def uninstall(paths, log=print):
    """Remove only the files we install. The game writes per-mod player data
    (mpClassSets, mpStats, games_mp.log) into the same folder; keep it."""
    removed = []
    sp = sprint_script_path(paths)
    if os.path.isfile(sp):
        os.remove(sp)
        log("已删除无限冲刺脚本：" + sp)
    sc = scav_script_path(paths)
    if os.path.isfile(sc):
        os.remove(sc)
        log("已删除食腐鸟脚本：" + sc)
    dv = dwvariant_script_path(paths)
    if os.path.isfile(dv):
        os.remove(dv)
        log("已删除双持+配件脚本：" + dv)
    for fn in ("mod.ff", "mod.iwd", "mod.json"):
        p = os.path.join(paths.mod_dir, fn)
        if os.path.isfile(p):
            os.remove(p)
            removed.append(fn)
    mz = _remove_map_zones(paths.mod_dir, log)
    if mz:
        log("已删除地图 zone：%s" % "、".join(mz))
        removed += mz
    sabl = _remove_sabl(paths.mod_dir)
    if sabl:
        log("已删除音效 bank：%s" % "、".join(os.path.basename(p) for p in sabl))
        removed += [os.path.basename(p) for p in sabl]
    charpack.register(MOD_NAME, [], log)
    animpack.register(MOD_NAME, [], charpack.MODS)
    cardpack.write_installed({"card": False, "emblem": False})
    if not removed:
        log("游戏里没有安装 " + MOD_NAME + "。")
        return False
    left = os.listdir(paths.mod_dir) if os.path.isdir(paths.mod_dir) else []
    if not left:
        os.rmdir(paths.mod_dir)
        log("已删除：" + paths.mod_dir)
    else:
        log("已删除 %s；保留了游戏写入的玩家数据：%s" % (", ".join(removed), ", ".join(left)))
    return True


def is_installed(paths):
    return os.path.isfile(os.path.join(paths.mod_dir, "mod.ff"))


def merged_modpacks():
    """External mods the last build merged into mp_weaponforge (empty when unknown)."""
    try:
        with open(BUILD_MODPACKS, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


# ---------------------------------------------------------------- self test

def _selftest():
    paths = Paths()
    if not vanilla_ready():
        dump_vanilla(paths)
    v = Vanilla()
    bad = 0
    for group in (v.weapons, v.attachments_unique):
        for name, a in group.items():
            path = os.path.join(VANILLA_DIR, "weapons" if group is v.weapons else "attachmentunique", name)
            with open(path, "r", encoding=ENC, newline="") as f:
                if f.read() != a.dump():
                    bad += 1
    print("round-trip: %d weapons, %d attachmentunique, %d mismatches"
          % (len(v.weapons), len(v.attachments_unique), bad))
    unmapped = [n for n in v.weapons if v.category(n) == "其他"
                and v.weapons[n].get("weaponClass") in ("rifle", "smg", "mg", "spread", "pistol", "pistol spread")
                and v.weapons[n].get("inventoryType") == "primary"]
    print("unmapped primary guns:", unmapped)
    print("enums:", v.enum_values)
    print("au for an94_mp:", len(v.au_for_weapon("an94_mp")),
          "| kard_mp:", len(v.au_for_weapon("kard_mp")),
          "| kard_dw_mp:", len(v.au_for_weapon("kard_dw_mp")))
    prof = new_profile()
    set_value(prof, v, "an94_mp", "clipSize", "99")
    print("rule mul damage x1.5 on guns:", apply_rule(prof, v, v.names_in("guns"), "damage", "mul", "1.5"),
          "| an94 damage ->", current_value(prof, v, "an94_mp", "damage"))
    prof["sync_locations"] = True
    set_value(prof, v, "an94_mp", "locHead", "2")
    for mode in ("full", "slim"):
        prof["pack_mode"] = mode
        ff, summary = build(prof, v, paths)
        print(mode, "->", summary)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
