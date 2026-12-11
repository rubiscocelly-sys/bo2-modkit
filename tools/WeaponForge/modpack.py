# -*- coding: utf-8 -*-
"""modpack: merge the assets of another installed mod into mp_weaponforge.

The game loads exactly one mod at a time (CLAUDE.md section 2), so a skin mod such as
mp_qxsq_dm and WeaponForge's mp_weaponforge can never be active together. This module
takes an installed mod's mod.ff + mod.iwd, unpacks it with OAT Unlinker into a scratch
tree, and hands WeaponForge the raw files plus zone lines so the next build carries those
assets itself (same idea as CharForge / AnimForge packs, only asset based).

Rules that matter (learned the hard way in _modtools/QxsqDM, see its README):
  * the unpacked tree must land under <base>/raw/ because the Linker's asset search path
    is "?base?/raw"; zone_source/ has to sit next to it
  * images only keep their pixels when the zone says ">iwd,mod": OAT writes iwi files into
    mod.iwd, an ff-only build ends up with pixel-less images
  * everything the unpacked zone lists as a reference ("image,,name") must stay a
    reference, otherwise the Linker creates an empty image under a stock name and blanks
    a global texture (weapon_camo_neutral and friends)
  * our own assets have to survive the slim pack mode, which turns every image/material/
    xmodel into a reference: they are returned in `own` and excluded there

Two mods built on the same base asset cannot simply be dropped on top of each other.
A camo mod ships the *whole* camo asset (one JSON per weapon, a 15 slot array) plus the
whole weaponoptions/attachmenttable stringtables, all under identical names, so a plain
"first file wins" copy keeps one mod and silently deletes the other: its materials and
images still land in mod.iwd (different names never clash) and its menu thumbnail still
gets replaced (menu_camo_*_pattern is named per camo), yet nothing in game ever points
at it. That is exactly the "only the preview image of the second skin shows up" symptom.
So the same-named assets that several mods ship whole are merged field by field:

  * camo/<weapon>.json   -> slot by slot, attributing each slot through the material
                            names a mod packs itself, so two mods that repaint two
                            different slots both survive
  * mp/*.csv stringtable -> row by row, using the stock table as the baseline so only
                            rows a mod really changed are taken over
  * mp/statstable.csv    -> row by key (first column), stock table as baseline; this is
                            how a weapon port adds its CaC entry in a reserved empty row,
                            and two weapon ports then keep one row each
  * <lang>/localizedstrings/*.str -> block by REFERENCE, so two mods can both ship
                            localize,mod and keep their own WEAPON_* strings

A weapon port also ships a soundbank and needs its compiled bank file next to mod.ff;
the Linker writes <bank>.sabl into zone_out, `unpack` reports the bank names and
forge_core.install copies the .sabl into the mod folder (and mod\\sound\\). That file is
not part of mod.ff, so without this step a merged weapon has no sound at all.

Anything else that clashes is still first-wins, but every clash is reported.
"""
import json
import os
import shutil
import subprocess

# asset types whose names go into the slim-mode "do not reference this" set
REF_TYPES = {"image", "xanim", "material", "xmodel", "techniqueset", "fx",
             "physpreset", "tracer", "camo"}

# type -> label used in the summary
TYPE_LABELS = {"xmodel": "模型", "material": "材质", "image": "贴图", "xanim": "动画",
               "weapon": "武器", "attachmentunique": "配件组合", "attachment": "配件",
               "techniqueset": "techniqueset", "fx": "特效", "sound": "音效",
               "stringtable": "stringtable", "rawfile": "rawfile", "menu": "菜单",
               "localize": "本地化文本", "scriptparsetree": "脚本", "physpreset": "物理预设",
               "tracer": "曳光", "camo": "迷彩"}

TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
# stock tables dumped from patch_mp.ff (see vanilla/README); used as the merge baseline
VANILLA_DIR = os.path.join(TOOL_DIR, "vanilla")

# stringtables that mods ship as a whole file: merged per row instead of dropped
MERGE_CSV = ("mp/weaponoptions.csv", "mp/attachmenttable.csv")
# statstable is also shipped whole, but its rows are keyed by the first column and a new
# weapon goes into a reserved empty row: merge by key, with the stock table as baseline
STATSTABLE = "mp/statstable.csv"
# camo assets: one JSON per weapon holding the complete camoMaterials slot array
CAMO_PREFIX = "camo/"
# localize,mod is one .str per language: merge REFERENCE blocks instead of first-wins
LOCALIZED_SUFFIX = "/localizedstrings/"
# consolidated soundbank name used when merging multiple weapon soundbanks into one asset
MERGED_BANK = "mpl_merged.all"
# repository for child weapon mods so they do not clutter storage/t6/mods in-game
WEAPON_MODS_DIR = os.path.join(TOOL_DIR, "weapon_mods")


def mod_dir(paths, mod):
    d = os.path.join(paths.game, "storage", "t6", "mods", mod)
    if os.path.isdir(d):
        return d
    w = os.path.join(WEAPON_MODS_DIR, mod)
    if os.path.isdir(w):
        return w
    return d


def installed(paths):
    """Names of the mods in storage/t6/mods or weapon_mods that ship a mod.ff (skip mp_weaponforge)."""
    seen = set()
    for root in (os.path.join(paths.game, "storage", "t6", "mods"), WEAPON_MODS_DIR):
        if not os.path.isdir(root):
            continue
        for name in os.listdir(root):
            if not name.startswith("mp_") or name == "mp_weaponforge":
                continue
            if os.path.isfile(os.path.join(root, name, "mod.ff")):
                seen.add(name)
    return sorted(seen)


def scan_weapon_mods():
    """Return charpack.scan_mods()-shaped entries for child weapon mods in WEAPON_MODS_DIR."""
    out = []
    if not os.path.isdir(WEAPON_MODS_DIR):
        return out
    for name in sorted(os.listdir(WEAPON_MODS_DIR)):
        d = os.path.join(WEAPON_MODS_DIR, name)
        if not os.path.isdir(d) or not os.path.isfile(os.path.join(d, "mod.ff")):
            continue
        files = {fn: os.path.getsize(os.path.join(d, fn))
                 for fn in os.listdir(d) if os.path.isfile(os.path.join(d, fn))}
        desc = ""
        mj = os.path.join(d, "mod.json")
        if os.path.isfile(mj):
            try:
                with open(mj, "r", encoding="utf-8") as f:
                    desc = json.load(f).get("description", "")
            except (OSError, ValueError):
                pass
        out.append({"mod": name, "files": files, "characters": [], "description": desc})
    return out


def check(names, paths=None):
    """Raise when a mod to merge is not installed (silently dropping it would build a wrong mod)."""
    have = set(installed(paths)) if paths else set()
    missing = [n for n in names if paths and n not in have]
    if missing:
        raise ValueError("这些 mod 没有装（找不到 mod.ff）：" + "、".join(missing))


def _run(cmd):
    flags = 0x08000000 if os.name == "nt" else 0
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       creationflags=flags)
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


def _parse_zone(text):
    """Split an unpacked zone into (own asset lines, reference lines, own (type, name) set).

    "image,name" is an asset the mod packs itself, "image,,name" is a reference to an asset
    the Linker has to look up in patch_mp/common_mp.
    """
    own_lines, ref_lines, own = [], [], set()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//") or line.startswith(">"):
            continue
        parts = line.split(",")
        if len(parts) < 2:
            continue
        typ = parts[0].strip()
        name = parts[1].strip()
        if name:  # packed by the mod: we have to build it from the unpacked raw files
            own_lines.append("%s,%s" % (typ, name))
            own.add((typ, name))
        else:  # reference: keep it a reference or a stock texture gets blanked
            ref = ",".join(parts[2:]).strip()
            if ref:
                ref_lines.append("%s,,%s" % (typ, ref))
    return own_lines, ref_lines, own


# ---------------------------------------------------------------- asset level merge

def _read_lines(path):
    """Read a game text table byte-safely; the toolchain uses latin-1 for these (forge_core ENC)."""
    with open(path, "r", encoding="latin-1", errors="strict", newline="") as f:
        return f.read().split("\n")


def _norm_row(line):
    """Whitespace-insensitive form of a csv row (the stock tables pad cells with spaces)."""
    return ",".join(c.strip() for c in line.split(","))


def _row_key(line):
    return line.split(",")[0].strip()


def _row_empty(line):
    return all(not c.strip() for c in line.split(",")[1:])


def _split_tail(lines):
    n = 0
    while lines and not lines[-1].strip():
        n += 1
        lines = lines[:-1]
    return lines, n


def stock_table(paths, rel):
    """Cached stock copy of one stringtable from patch_mp.ff (same idea as dualmag)."""
    cache = os.path.join(VANILLA_DIR, rel)
    if os.path.isfile(cache):
        return cache
    tmp = cache + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    flags = 0x08000000 if os.name == "nt" else 0
    p = subprocess.run([paths.unlinker, "--include-assets", "stringtable", "-o", tmp,
                        paths.patch_mp], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, creationflags=flags)
    src = os.path.join(tmp, rel)
    if p.returncode != 0 or not os.path.isfile(src):
        shutil.rmtree(tmp, ignore_errors=True)
        return None
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    shutil.copy2(src, cache)
    shutil.rmtree(tmp, ignore_errors=True)
    return cache


def merge_statstable(dst, src, vanilla_path=None):
    """Merge mp/statstable.csv by row key, with the stock table as a three-way baseline.

    A weapon port fills one of the reserved empty rows (ACR: row 33) and may also
    normalise whitespace in unrelated rows; another port fills a different row. Keying on
    the first column keeps one row per weapon, and the baseline stops a stock row from
    overwriting a row an earlier mod already claimed.
    Returns (rows taken, rows added, rows in conflict).
    """
    a, a_tail = _split_tail(_read_lines(dst))
    b, b_tail = _split_tail(_read_lines(src))
    header = None
    if a and b and _row_key(a[0]) == _row_key(b[0]) and not _row_key(a[0]).isdigit():
        header = a[0]
        a, b = a[1:], b[1:]
    base = {}
    if vanilla_path and os.path.isfile(vanilla_path):
        v, _ = _split_tail(_read_lines(vanilla_path))
        if v and header and _row_key(v[0]) == _row_key(header):
            v = v[1:]
        base = {_row_key(line): _norm_row(line) for line in v if line.strip()}

    rows, order = {}, []
    for line in a:
        k = _row_key(line)
        rows[k] = line
        if k not in order:
            order.append(k)
    taken, added, clash = [], [], []
    for line in b:
        k = _row_key(line)
        if k not in rows:  # a new weapon row: insert at its numeric position
            rows[k] = line
            added.append(k)
            idx = len(order)
            if k.isdigit():
                for i, ok in enumerate(order):
                    if ok.isdigit() and int(ok) > int(k):
                        idx = i
                        break
            order.insert(idx, k)
            continue
        if _norm_row(rows[k]) == _norm_row(line):
            continue
        if base:
            dst_changed = _norm_row(rows[k]) != base.get(k, _norm_row(rows[k]))
            src_changed = _norm_row(line) != base.get(k, _norm_row(line))
            if not src_changed:      # incoming still ships the stock row
                continue
            if dst_changed:          # both mods changed the same row
                clash.append(k)
        else:
            if _row_empty(line) and not _row_empty(rows[k]):
                continue  # no baseline: never blank a row an earlier mod already filled
            if not _row_empty(rows[k]):  # a filled row is a real conflict
                clash.append(k)
        rows[k] = line
        taken.append(k)

    out = ([header] if header else []) + [rows[k] for k in order]
    out += [""] * max(1, a_tail, b_tail)
    with open(dst, "w", encoding="latin-1", errors="strict", newline="") as f:
        f.write("\n".join(out))
    return taken, added, clash


def _parse_localized(text):
    """Split a .str file into its header lines and one block per REFERENCE."""
    head, blocks = [], []
    cur = None
    for raw in text.replace("\r\n", "\n").split("\n"):
        s = raw.strip()
        if not s:
            continue
        key, _, value = s.partition(" ")
        value = value.strip()
        if key == "REFERENCE":
            cur = {"ref": value, "langs": []}
            blocks.append(cur)
        elif key.startswith("LANG_"):
            if cur is not None:
                cur["langs"].append((key, value))
        elif key == "ENDMARKER":
            break
        elif cur is None:
            head.append(s)
    return head, blocks


def merge_localized(dst, src):
    """Merge two .str files (localize,mod): one block per REFERENCE, incoming text wins."""
    with open(dst, "r", encoding="utf-8", errors="replace") as f:
        head, ablocks = _parse_localized(f.read())
    with open(src, "r", encoding="utf-8", errors="replace") as f:
        bhead, bblocks = _parse_localized(f.read())
    if not head:
        head = bhead
    index = {blk["ref"]: i for i, blk in enumerate(ablocks)}
    added, replaced = [], []
    for blk in bblocks:
        i = index.get(blk["ref"])
        if i is None:
            index[blk["ref"]] = len(ablocks)
            ablocks.append(blk)
            added.append(blk["ref"])
            continue
        langs = dict(ablocks[i]["langs"])
        for k, v in blk["langs"]:
            if langs.get(k) != v:
                replaced.append(blk["ref"])
            langs[k] = v
        ablocks[i]["langs"] = list(langs.items())
    lines = list(head) + [""]
    for blk in ablocks:
        lines.append("%-19s %s" % ("REFERENCE", blk["ref"]))
        for k, v in blk["langs"]:
            lines.append("%-19s %s" % (k, v))
        lines.append("")
    lines.append("ENDMARKER")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return added, replaced


def _slot_mats(entry):
    """camoMaterial names one camoMaterials[] slot points at."""
    out = set()
    for mat in entry.get("materials") or []:
        for ov in mat.get("materialOverrides") or []:
            name = ov.get("camoMaterial")
            if name:
                out.add(name)
    return out


def merge_camo(dst, src, have_mats, mod_mats):
    """Merge two full camo assets slot by slot.

    have_mats: material names the already merged mods pack themselves
    mod_mats : material names the incoming mod packs itself
    A slot is attributed through those names: if only the incoming mod filled it with its
    own material it takes the slot, if an earlier mod already claimed it that claim stays,
    and only a slot both mods claim is a real conflict (incoming wins, as before).
    Returns (slots taken, slots in conflict, fields moved).
    """
    with open(dst, "r", encoding="utf-8") as f:
        a = json.load(f)
    with open(src, "r", encoding="utf-8") as f:
        b = json.load(f)
    ma, mb = a.get("camoMaterials"), b.get("camoMaterials")
    if not isinstance(ma, list) or not isinstance(mb, list):
        raise RuntimeError("不是 camo 资产（缺 camoMaterials 数组）")
    if len(ma) != len(mb):
        raise RuntimeError("槽数不同（%d vs %d）" % (len(ma), len(mb)))
    taken, clash = [], []
    for i in range(len(ma)):
        if ma[i] == mb[i]:
            continue
        a_own = bool(_slot_mats(ma[i]) & have_mats)
        b_own = bool(_slot_mats(mb[i]) & mod_mats)
        if b_own and not a_own:      # incoming mod repaints a stock slot
            ma[i] = mb[i]
            taken.append(i)
        elif a_own and not b_own:    # already claimed by an earlier mod
            continue
        elif a_own and b_own:        # both mods want the same slot
            ma[i] = mb[i]
            clash.append(i)
        # neither side uses its own material yet the slots differ: stock revision
        # difference, keep the earlier one
    moved_fields = []
    for k in sorted(a):
        if k == "camoMaterials" or k not in b or a[k] == b[k]:
            continue
        a[k] = b[k]
        moved_fields.append(k)
    a["camoMaterials"] = ma
    tmp = dst + ".merging"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(a, f, indent=4, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, dst)
    return taken, clash, moved_fields


def merge_csv(dst, src, vanilla_path):
    """Merge two stringtables row by row.

    Rows are matched by *position*, never by the first column: attachmenttable numbers
    its attachment half and its camo half independently, so "17" appears twice and keying
    on the first column silently drops a whole section. The stock table is the baseline,
    so only rows the incoming mod really changed are taken over and two mods editing
    different rows both survive. Returns (rows taken, rows in conflict).
    """
    a = _read_lines(dst)
    b = _read_lines(src)
    if len(a) != len(b):
        raise RuntimeError("行数不同（%d vs %d），无法按位置合并" % (len(a), len(b)))
    for i, (la, lb) in enumerate(zip(a, b)):
        ka, kb = la.split(",")[0], lb.split(",")[0]
        if ka != kb:
            raise RuntimeError("第 %d 行结构不同（%s vs %s）" % (i, ka, kb))
    v = None
    if vanilla_path and os.path.isfile(vanilla_path):
        v = _read_lines(vanilla_path)
        if len(v) != len(a):
            v = None  # stock copy does not line up: every differing row counts as a conflict

    taken, clash = [], []
    for i, (la, lb) in enumerate(zip(a, b)):
        if la == lb:
            continue
        key = la.split(",")[0]
        if v is not None:
            a_changed = la != v[i]
            b_changed = lb != v[i]
        else:
            a_changed = b_changed = True
        if b_changed and not a_changed:      # incoming mod is the one that edited it
            a[i] = lb
            taken.append(key)
        elif a_changed and b_changed:        # both edited the same row
            a[i] = lb
            clash.append(key)
        # else: only the earlier mod edited this row, leave it alone
    with open(dst, "w", encoding="latin-1", errors="strict", newline="") as f:
        f.write("\n".join(a))
    return taken, clash


# ---------------------------------------------------------------- file copying

def merge_aliases(dst, src):
    """Merge soundbank alias table src into dst by alias Name (first column); src wins on clash.

    Returns (added, replaced). Raises if the headers differ.
    """
    def read(p):
        with open(p, "r", encoding="latin-1", errors="strict", newline="") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
        return (lines[0] if lines else ""), lines[1:]

    h_dst, rows_dst = read(dst)
    h_src, rows_src = read(src)
    if h_dst != h_src:
        raise ValueError("alias 表头不同")
    order, rows = [], {}
    for ln in rows_dst:
        k = ln.split(",", 1)[0]
        if k not in rows:
            order.append(k)
        rows[k] = ln
    added = replaced = 0
    for ln in rows_src:
        k = ln.split(",", 1)[0]
        if k not in rows:
            order.append(k)
            added += 1
        elif rows[k] != ln:
            replaced += 1
        rows[k] = ln
    with open(dst, "w", encoding="latin-1", errors="strict", newline="") as f:
        f.write("\n".join([h_dst] + [rows[k] for k in order]) + "\n")
    return added, replaced


def _copy_tree(src, dst, name_map, log, ctx, raw_root):
    """Copy the unpacked tree into the build raw folder, merging same-named assets.

    relpath is always taken against raw_root so the asset kind check sees the same
    "camo/xxx.json" / "mp/weaponoptions.csv" shape the zone uses.
    """
    clashes = []
    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        out_dir = dst if rel == "." else os.path.join(dst, rel)
        for fn in files:
            s = os.path.join(root, fn)
            d = os.path.join(out_dir, fn)
            relpath = os.path.relpath(d, raw_root).replace("\\", "/")
            if os.path.isfile(d):
                with open(s, "rb") as a, open(d, "rb") as b:
                    if a.read() == b.read():
                        continue
                if relpath.startswith(CAMO_PREFIX) and relpath.endswith(".json"):
                    try:
                        taken, clash, moved = merge_camo(d, s, ctx["have_mats"],
                                                         ctx["mod_mats"])
                    except Exception as e:
                        clashes.append("%s（迷彩槽合并失败：%s）" % (relpath, e))
                        continue
                    ctx["camo_taken"] += taken
                    ctx["camo_clash"] += clash
                    note = "    合并 %s：采用槽 %s" % (relpath, taken or "无")
                    if clash:
                        note += "，抢同一槽 %s（后合并者优先）" % clash
                    if moved:
                        note += "，非槽位字段取自后者（%s）" % "、".join(moved)
                    log(note)
                    continue
                if LOCALIZED_SUFFIX in relpath and relpath.endswith(".str"):
                    try:
                        added, replaced = merge_localized(d, s)
                    except Exception as e:
                        clashes.append("%s（本地化文本合并失败：%s）" % (relpath, e))
                        continue
                    ctx["str_added"] += added
                    ctx["str_replaced"] += replaced
                    note = "    合并 %s：新增 %d 条、覆盖 %d 条" % (relpath, len(added), len(replaced))
                    if added:
                        note += "（%s）" % "、".join(added[:6])
                    log(note)
                    continue
                if relpath == STATSTABLE:
                    if ctx.get("vanilla_statstable") is None:
                        ctx["vanilla_statstable"] = stock_table(ctx["paths"], STATSTABLE) or ""
                    try:
                        taken, added, clash = merge_statstable(
                            d, s, ctx["vanilla_statstable"] or None)
                    except Exception as e:
                        clashes.append("%s（statstable 合并失败：%s）" % (relpath, e))
                        continue
                    ctx["st_taken"] += taken
                    ctx["st_added"] += added
                    ctx["st_clash"] += clash
                    note = "    合并 %s：采用行 %s" % (relpath, sorted(set(taken + added)) or "无")
                    if clash:
                        note += "，两个 mod 同改一行 %s（后合并者优先）" % sorted(set(clash))
                    log(note)
                    continue
                if relpath == "mp/statsmilestones1.csv":
                    # 2026-11-26 camo_unlock: col 2 = min target, col 13 include lists = union (order independent)
                    import camo_unlock
                    try:
                        n_m = camo_unlock.merge_file(d, s)
                    except Exception as e:
                        clashes.append("%s（statsmilestones 合并失败：%s）" % (relpath, e))
                        continue
                    log("    合并 %s：%d 行合并（目标取小、包含名单取并集）" % (relpath, n_m))
                    continue
                if relpath in MERGE_CSV:
                    vanilla = os.path.join(VANILLA_DIR, relpath)
                    try:
                        taken, clash = merge_csv(d, s, vanilla)
                    except Exception as e:
                        clashes.append("%s（stringtable 合并失败：%s）" % (relpath, e))
                        continue
                    name = os.path.basename(relpath)
                    if taken:
                        ctx["csv_taken"].append("%s 行%s" % (name, "、".join(sorted(set(taken)))))
                    if clash:
                        ctx["csv_clash"].append("%s 行%s" % (name, "、".join(sorted(set(clash)))))
                    note = "    合并 %s：采用行 %s" % (relpath, sorted(set(taken)) or "无")
                    if clash:
                        note += "，两个 mod 同改一行 %s（后合并者优先）" % sorted(set(clash))
                    if not (vanilla and os.path.isfile(vanilla)):
                        note += "；没有原版基线，无法判断谁改过"
                    log(note)
                    continue
                if relpath.startswith("soundbank/") and relpath.endswith(".aliases.csv"):
                    # two collections that both ship "mpl_merged.all" (e.g. mp_mw3_lmgs +
                    # mp_mw3_weapons_lite): keep every alias, otherwise the second mod's
                    # weapons lose all sound (2026-11-25).
                    try:
                        added, replaced = merge_aliases(d, s)
                    except Exception as e:
                        clashes.append("%s（音效 alias 合并失败：%s）" % (relpath, e))
                        continue
                    log("    合并 %s：新增 %d 条、覆盖 %d 条 alias" % (relpath, added, replaced))
                    continue
                clashes.append(relpath)
                continue
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copyfile(s, d)
            name_map.append(relpath)
    return clashes


# ---------------------------------------------------------------- unpack / prepare

def unpack(paths, mod, raw_root, work_root, log=print, have_mats=None):
    """Unpack one installed mod and merge its raw files into raw_root.

    have_mats: material names the mods merged before this one pack themselves (the camo
    merge needs it to tell a stock slot from an already claimed one).
    Returns {"lines", "refs", "own", "mats", "counts", "warnings", "size"}.
    """
    src = mod_dir(paths, mod)
    ff = os.path.join(src, "mod.ff")
    if not os.path.isfile(ff):
        raise RuntimeError("%s 没有 mod.ff" % mod)
    work = os.path.join(work_root, mod)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)
    code, out = _run([paths.unlinker, "--image-format", "IWI", "--model-format", "GLTF",
                      "-o", work, ff])
    if code != 0:
        raise RuntimeError("解包 %s 失败：\n%s" % (mod, out[-1500:]))

    zones = []
    zs = os.path.join(work, "zone_source")
    if os.path.isdir(zs):
        zones = [os.path.join(zs, f) for f in os.listdir(zs) if f.lower().endswith(".zone")]
    if not zones:
        raise RuntimeError("%s 解包后没有 zone 文件（Unlinker 输出异常）" % mod)
    with open(zones[0], "r", encoding="utf-8", errors="replace") as f:
        own_lines, ref_lines, own = _parse_zone(f.read())

    own_mats = {n for t, n in own if t == "material"}
    ctx = {"paths": paths, "vanilla_statstable": None, "have_mats": set(have_mats or ()),
           "mod_mats": own_mats, "camo_taken": [], "camo_clash": [],
           "csv_taken": [], "csv_clash": [], "str_added": [], "str_replaced": [],
           "st_taken": [], "st_added": [], "st_clash": []}

    copied, clashes = [], []
    for sub in sorted(os.listdir(work)):
        p = os.path.join(work, sub)
        if not os.path.isdir(p) or sub in ("zone_source", "zone_out"):
            continue
        clashes += _copy_tree(p, os.path.join(raw_root, sub), copied, log, ctx, raw_root)

    counts = {}
    for typ, _name in own:
        counts[typ] = counts.get(typ, 0) + 1
    warnings = []
    if clashes:
        warnings.append("同名文件无法合并，保留先合并的那份：%s" % "、".join(clashes[:6])
                        + ("…（共 %d 个）" % len(clashes) if len(clashes) > 6 else ""))
    if own:
        log("  合并 %s：%s" % (mod, "、".join("%d 个%s" % (n, TYPE_LABELS.get(t, t))
                                            for t, n in sorted(counts.items()))))
    if ref_lines:
        log("  保持原版引用 %d 项（否则会打出无像素的同名贴图）" % len(ref_lines))
    if ctx["camo_taken"] or ctx["camo_clash"]:
        log("  迷彩槽：采用 %d 个（%s）%s" % (
            len(ctx["camo_taken"]),
            "、".join(str(i) for i in sorted(set(ctx["camo_taken"]))) or "无",
            "，抢槽 %s" % sorted(set(ctx["camo_clash"])) if ctx["camo_clash"] else ""))
    if ctx["csv_taken"]:
        log("  stringtable 行：%s" % "；".join(ctx["csv_taken"]))
    if ctx["csv_clash"]:
        log("  ⚠ 两个 mod 抢同一行（后合并者优先）：%s" % "；".join(ctx["csv_clash"]))
    if ctx["st_taken"] or ctx["st_added"]:
        log("  statstable：采用行 %s%s" % (
            "、".join(sorted(set(ctx["st_taken"] + ctx["st_added"]))),
            "，同改一行 %s（后合并者优先）" % sorted(set(ctx["st_clash"])) if ctx["st_clash"] else ""))
    if ctx["str_added"] or ctx["str_replaced"]:
        log("  本地化文本：新增 %d 条、覆盖 %d 条" % (len(ctx["str_added"]), len(ctx["str_replaced"])))
    banks = sorted({n for t, n in own if t == "soundbank"})
    if banks:
        log("  音效 bank：%s（安装时连同 .sabl 一起复制）" % "、".join(banks))
    for w in warnings:
        log("  ⚠ " + w)
    return {"lines": own_lines, "refs": ref_lines, "own": own, "mats": own_mats,
            "counts": counts, "warnings": warnings,
            "camo_taken": ctx["camo_taken"], "camo_clash": ctx["camo_clash"],
            "csv_taken": ctx["csv_taken"], "csv_clash": ctx["csv_clash"],
            "soundbanks": banks, "weapons": [n for t, n in own if t == "weapon"],
            "size": os.path.getsize(ff) + (os.path.getsize(os.path.join(src, "mod.iwd"))
                                           if os.path.isfile(os.path.join(src, "mod.iwd")) else 0)}


def merge_soundbanks(raw_root, banks, merged_name=MERGED_BANK, log=print):
    """Merge multiple soundbank alias tables into a single bank to avoid T6's 32 soundbank limit."""
    sb_dir = os.path.join(raw_root, "soundbank")
    if not os.path.isdir(sb_dir):
        return None
    sb_files = os.listdir(sb_dir)
    candidates = []
    for b in banks:
        alias_fn = b + ".aliases.csv"
        if [f for f in sb_files if f.startswith(b + ".")] == [alias_fn]:
            candidates.append(b)
    if len(candidates) <= 1:
        return None
    header = None
    rows, seen, used = [], set(), []
    for b in candidates:
        p = os.path.join(sb_dir, b + ".aliases.csv")
        with open(p, "r", encoding="latin-1", errors="strict", newline="") as f:
            raw_lines = f.read().splitlines()
        non_empty = [ln for ln in raw_lines if ln.strip()]
        if not non_empty:
            continue
        if header is None:
            header = non_empty[0]
        elif non_empty[0] != header:
            continue
        used.append(b)
        for ln in non_empty[1:]:
            key = ln.strip()
            if key not in seen:
                seen.add(key)
                rows.append(ln)
    if len(used) <= 1 or not header:
        return None
    out_p = os.path.join(sb_dir, merged_name + ".aliases.csv")
    with open(out_p, "w", encoding="latin-1", errors="strict", newline="") as f:
        f.write("\n".join([header] + rows) + "\n")
    for b in used:
        if b != merged_name:
            try:
                os.remove(os.path.join(sb_dir, b + ".aliases.csv"))
            except OSError:
                pass
    log("  合并音效 bank：%d 个 -> %s（共 %d 条 alias）" % (len(used), merged_name, len(rows)))
    return set(used)


def propagate_custom_camos(raw_root, have_mats, log=print):
    """Apply merged custom camo mod slots (e.g. Black Gold / White Gold / Red White) onto custom MW3 weapon camo JSONs."""
    cdir = os.path.join(raw_root, "camo")
    if not os.path.isdir(cdir) or not have_mats:
        return
    custom_prefix = ("camo_mw3_", "camo_mp5mw3")
    stock_files, custom_files = [], []
    for fn in sorted(os.listdir(cdir)):
        if not fn.endswith(".json"):
            continue
        (custom_files if fn.startswith(custom_prefix) else stock_files).append(os.path.join(cdir, fn))
    if not stock_files or not custom_files:
        return
    # Collect representative 2-layer custom slots from stock camo JSONs
    slot_tpls = {}
    for p in stock_files:
        try:
            doc = json.load(open(p, "r", encoding="utf-8"))
        except Exception:
            continue
        cm = doc.get("camoMaterials") or []
        for idx, entry in enumerate(cm):
            mats = _slot_mats(entry)
            if not (mats & have_mats):
                continue
            layers = entry.get("materials") or []
            n_nonempty = sum(1 for l in layers if l.get("materialOverrides"))
            prev = slot_tpls.get(idx)
            if prev is None or n_nonempty > prev[0]:
                slot_tpls[idx] = (n_nonempty, entry)
    if not slot_tpls:
        return
    updated = 0
    for p in custom_files:
        try:
            doc = json.load(open(p, "r", encoding="utf-8"))
        except Exception:
            continue
        cm = doc.get("camoMaterials") or []
        # Discover this weapon's own layer 0 / layer 1 baseMaterial lists from any populated slot
        bases = [[], []]
        for entry in cm:
            layers = entry.get("materials") or []
            for li in (0, 1):
                if li < len(layers):
                    bs = [ov["baseMaterial"] for ov in (layers[li].get("materialOverrides") or []) if ov.get("baseMaterial")]
                    if len(bs) > len(bases[li]):
                        bases[li] = bs
        if not bases[0]:
            continue
        changed = False
        for idx, (_, tpl_entry) in sorted(slot_tpls.items()):
            if idx >= len(cm):
                continue
            new_layers = []
            for li, tpl_layer in enumerate(tpl_entry.get("materials") or []):
                nl = dict(tpl_layer)
                t_ovs = tpl_layer.get("materialOverrides") or []
                if t_ovs and li < 2 and bases[li]:
                    c_mats = [ov["camoMaterial"] for ov in t_ovs if ov.get("camoMaterial")]
                    if c_mats:
                        nl["materialOverrides"] = [
                            {"baseMaterial": bm, "camoMaterial": c_mats[min(bi, len(c_mats) - 1)]}
                            for bi, bm in enumerate(bases[li])
                        ]
                new_layers.append(nl)
            new_entry = {"materials": new_layers}
            if cm[idx] != new_entry:
                cm[idx] = new_entry
                changed = True
        if changed:
            doc["camoMaterials"] = cm
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                json.dump(doc, f, indent=4, ensure_ascii=False)
                f.write("\n")
            updated += 1
    if updated:
        log("  自定义迷彩槽（%s）已同步到 %d 个 MW3 武器 camo 资产" % (
            "、".join(str(i + 1) for i in sorted(slot_tpls)), updated))


def prepare(paths, names, raw_root, work_root, log=print):
    """Merge every requested mod. Returns (zone lines, own asset names, summary, meta)."""
    lines, refs, own, parts = [], [], set(), []
    banks, weapons = [], []
    have_mats = set()
    for mod in names:
        r = unpack(paths, mod, raw_root, work_root, log, have_mats)
        lines += r["lines"]
        refs += r["refs"]
        own |= r["own"]
        have_mats |= r["mats"]
        banks += [b for b in r["soundbanks"] if b not in banks]
        weapons += [w for w in r["weapons"] if w not in weapons]
        parts.append("%s（%s）" % (mod, "、".join(
            "%d 个%s" % (n, TYPE_LABELS.get(t, t)) for t, n in sorted(r["counts"].items())) or "无资产"))
    propagate_custom_camos(raw_root, have_mats, log)
    if len(banks) > 1:
        collapsed = merge_soundbanks(raw_root, banks, MERGED_BANK, log)
        if collapsed:
            lines = [
                ("soundbank," + MERGED_BANK
                 if l.startswith("soundbank,") and l.split(",", 1)[1].strip() in collapsed else l)
                for l in lines
            ]
            own = {o for o in own if not (o[0] == "soundbank" and o[1] in collapsed)} | {("soundbank", MERGED_BANK)}
            banks = [MERGED_BANK] + [b for b in banks if b not in collapsed]
    own_names = {n for t, n in own if t in REF_TYPES}
    # Filter out any external ref (type,,name) when another merged mod owns (type,name),
    # otherwise OAT Linker lets the later ref override the owned asset (e.g. camo_hk416/camo_mp7).
    filtered_refs = []
    for line in refs:
        if ",," in line:
            t, n = line.split(",,", 1)
            if (t.strip(), n.strip()) in own:
                continue
        filtered_refs.append(line)
    # several mods ship the same zone line for the same asset: emit each once
    merged, seen = [], set()
    for line in lines + filtered_refs:
        if line in seen:
            continue
        seen.add(line)
        merged.append(line)
    return (merged, own_names, "合并外部 mod：" + "；".join(parts),
            {"soundbanks": banks, "weapons": weapons})


def has_images(lines):
    return any(l.startswith("image,") and not l.startswith("image,,") for l in lines)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import forge_core as core

    paths = core.Paths()
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        for n in installed(paths):
            print(n)
    elif len(sys.argv) > 1:
        raw = os.path.join(core.BUILD_DIR, "_probe_raw")
        shutil.rmtree(raw, ignore_errors=True)
        os.makedirs(raw, exist_ok=True)
        lines, own, summary, meta = prepare(paths, sys.argv[1:], raw,
                                            os.path.join(core.BUILD_DIR, "_probe_src"))
        print(summary)
        print("zone 行 %d 条（其中贴图 %s），own %d 个，新增武器 %s，音效 bank %s" % (
            len(lines), "有" if has_images(lines) else "无", len(own),
            "、".join(meta["weapons"]) or "无", "、".join(meta["soundbanks"]) or "无"))
    else:
        print("usage: modpack.py --list | modpack.py <mod> [mod...]")
