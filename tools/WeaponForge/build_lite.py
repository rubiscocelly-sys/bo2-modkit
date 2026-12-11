# -*- coding: utf-8 -*-
"""Standalone pure weapons-only lightweight build tool (mp_mw3_weapons_lite).

Builds into _modtools/WeaponForge/build_lite/ without modifying profile.json,
original mods, build/, or storage/t6/mods/.

Includes ONLY the 49 pure MW3 weapon mods (all 6 MW3 SMGs including mp_p90_mw3, rifles,
LMGs, snipers, shotguns, machine pistols, pistols, launchers — NO non-MW3 custom weapons) with:
  - NO characters, NO calling card / emblem, NO animpacks, NO scopepack
  - NO camo mods, NO stock weapon stat edits, NO dualmag, NO grip_buff_10x
  - Bundled White Gold assets stripped from mp_mp5_mw3 in build_lite/raw
  - Full Auto Select Fire (sf_*) and all Dual Optic (dualoptic_*) stripped

Usage:
    python -I -X utf8 build_lite.py
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import forge_core as core  # noqa: E402
import lite_strip  # noqa: E402
import modpack  # noqa: E402

BUILD_LITE_DIR = os.path.join(HERE, "build_lite")

# 49 pure MW3 weapon mods only (all MW3 ports, 2026-11-25) (includes mp_p90_mw3; NO non-MW3 custom weapons).
WEAPON_MODS = [
    # Rifles (10)
    "mp_acr_mw3",
    "mp_m4_mw3",
    "mp_ak47_mw3",
    "mp_g36c_mw3",
    "mp_cm901_mw3",
    "mp_fad_mw3",
    "mp_m16_mw3",
    "mp_scar_mw3",
    "mp_type95_mw3",
    "mp_mk14_mw3",
    # SMGs (6)
    "mp_mp7_mw3",
    "mp_mp5_mw3",
    "mp_ump45_mw3",
    "mp_pm9_mw3",
    "mp_p90_mw3",
    "mp_pp90m1_mw3",
    # LMGs (5)
    "mp_m60_mw3",
    "mp_mg36_mw3",
    "mp_mk46_mw3",
    "mp_pecheneg_mw3",
    "mp_sa80_mw3",
    # Snipers (6)
    "mp_as50_mw3",
    "mp_barrett_mw3",
    "mp_dragunov_mw3",
    "mp_l96a1_mw3",
    "mp_msr_mw3",
    "mp_rsass_mw3",
    # Shotguns (6)
    "mp_1887_mw3",
    "mp_aa12_mw3",
    "mp_ksg_mw3",
    "mp_spas12_mw3",
    "mp_striker_mw3",
    "mp_usas12_mw3",
    # Machine Pistols (4)
    "mp_fmg9_mw3",
    "mp_g18_mw3",
    "mp_mp9_mw3",
    "mp_skorpion_mw3",
    # Pistols (6, with dual wield)
    "mp_44magnum_mw3",
    "mp_deserteagle_mw3",
    "mp_fnfiveseven_mw3",
    "mp_mp412_mw3",
    "mp_p99_mw3",
    "mp_usp45_mw3",
    # Launchers (6)
    "mp_smaw_mw3",
    "mp_rpg_mw3",
    "mp_m320_mw3",
    "mp_javelin_mw3",
    "mp_stinger_mw3",
    "mp_xm25_mw3",
]

LIMIT_WEAPON = 256
LIMIT_AU = 2048  # attachmentunique is pool[30], stock cap 2048 (2026-11-25)

BUNDLED_CAMO_TOKENS = ("whitegold", "blackgold", "bluewhite", "redwhite", "mtx_ben")
STRIPPED_STRINGTABLES = ("mp/weaponoptions.csv", "mp/attachmenttable.csv")

EXPECTED_CAMOS = [  # 1126: +9 launcher / L96A1 / SVD / RSASS partitions
    "camo_mp5mw3",
    "camo_mw3_1887",
    "camo_mw3_44magnum",
    "camo_mw3_aa12",
    "camo_mw3_acr",
    "camo_mw3_ak47",
    "camo_mw3_as50",
    "camo_mw3_barrett",
    "camo_mw3_cm901",
    "camo_mw3_deserteagle",
    "camo_mw3_dragunov",
    "camo_mw3_fad",
    "camo_mw3_fmg9",
    "camo_mw3_fnfiveseven",
    "camo_mw3_g18",
    "camo_mw3_g36c",
    "camo_mw3_javelin",
    "camo_mw3_ksg",
    "camo_mw3_l96a1",
    "camo_mw3_m16",
    "camo_mw3_m320",
    "camo_mw3_m4",
    "camo_mw3_m60",
    "camo_mw3_mg36",
    "camo_mw3_mk14",
    "camo_mw3_mk46",
    "camo_mw3_mp412",
    "camo_mw3_mp7",
    "camo_mw3_mp9",
    "camo_mw3_msr",
    "camo_mw3_p90",
    "camo_mw3_p99",
    "camo_mw3_pecheneg",
    "camo_mw3_pm9",
    "camo_mw3_pp90m1",
    "camo_mw3_rpg",
    "camo_mw3_rsass",
    "camo_mw3_sa80",
    "camo_mw3_scar",
    "camo_mw3_skorpion",
    "camo_mw3_smaw",
    "camo_mw3_spas12",
    "camo_mw3_stinger",
    "camo_mw3_striker",
    "camo_mw3_type95",
    "camo_mw3_ump45",
    "camo_mw3_usas12",
    "camo_mw3_usp45",
    "camo_mw3_xm25",
]
EXPECTED_PRESERVED_SF = [
    "sf_mw3_m16_mp",
    "sf_mw3_mk14_mp",
    "sf_mw3_type95_mp",
]


def select_weapon_mods(paths, log=print):
    """Verify all 49 pure MW3 weapon mods are installed."""
    have = set(modpack.installed(paths))
    missing = [m for m in WEAPON_MODS if m not in have]
    if missing:
        raise RuntimeError("Missing weapon mods (mod.ff not found): " + ", ".join(missing))
    log("Selected %d pure weapon mods" % len(WEAPON_MODS))
    return list(WEAPON_MODS)


def _strip_bundled_whitegold(raw, zone_lines, own_names, log=print):
    """Remove White Gold camo assets and extra stringtables bundled inside mp_mp5_mw3."""
    removed_files = []

    for rel in STRIPPED_STRINGTABLES:
        p = os.path.join(raw, rel.replace("/", os.sep))
        if os.path.isfile(p):
            os.remove(p)
            removed_files.append(rel)

    for sub in ("images", "materials"):
        d = os.path.join(raw, sub)
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                low = fn.lower()
                if any(tok in low for tok in BUNDLED_CAMO_TOKENS):
                    fp = os.path.join(root, fn)
                    os.remove(fp)
                    removed_files.append(os.path.relpath(fp, raw).replace("\\", "/"))

    # Reset camo_mp5mw3.json slot 9 (index 8) from whitegold to stock zmb_dlc2 materials.
    mp5_camo_path = os.path.join(raw, "camo", "camo_mp5mw3.json")
    if os.path.isfile(mp5_camo_path):
        with open(mp5_camo_path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        cm = doc.get("camoMaterials") or []
        if len(cm) > 8:
            slot9 = cm[8]
            layers = slot9.get("materials") or []
            replacements = (
                "mc/mtl_weapon_camo_zmb_dlc2",
                "mc/mtl_weapon_camo_zmb_dlc2_alt",
            )
            changed = False
            for li, layer in enumerate(layers):
                target_mat = replacements[min(li, len(replacements) - 1)]
                for ov in layer.get("materialOverrides") or []:
                    if "whitegold" in (ov.get("camoMaterial") or "").lower():
                        ov["camoMaterial"] = target_mat
                        changed = True
            if changed:
                with open(mp5_camo_path, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(doc, f, indent=4, ensure_ascii=False)
                    f.write("\n")
                log("Reset camo_mp5mw3.json slot 9 (index 8) from whitegold to stock zmb_dlc2")

    new_zone = []
    removed_zone = 0
    for line in zone_lines:
        s = line.strip()
        typ, name = lite_strip._parse_zone_entry(s)
        if typ == "stringtable" and name in STRIPPED_STRINGTABLES:
            removed_zone += 1
            continue
        if typ in ("image", "material") and name and any(tok in name.lower() for tok in BUNDLED_CAMO_TOKENS):
            removed_zone += 1
            continue
        new_zone.append(line)

    # Ensure external material refs for zmb_dlc2 exist so Linker resolves camo_mp5mw3 slot 9 cleanly.
    have_zone = set(new_zone)
    for ref_line in (
        "material,,mc/mtl_weapon_camo_zmb_dlc2",
        "material,,mc/mtl_weapon_camo_zmb_dlc2_alt",
    ):
        if ref_line not in have_zone:
            new_zone.append(ref_line)
            have_zone.add(ref_line)

    new_own = {n for n in own_names if not any(tok in n.lower() for tok in BUNDLED_CAMO_TOKENS)}
    log(
        "Stripped bundled White Gold & extra CSVs: %d files removed, %d zone lines removed"
        % (len(removed_files), removed_zone)
    )
    return new_zone, new_own


def _link_lite(paths, build_dir, zone_lines, log):
    """Run OAT Linker inside build_dir without touching forge_core.REF_CACHE."""
    src = os.path.join(build_dir, "zone_source")
    os.makedirs(src, exist_ok=True)
    lite_ref_cache = os.path.join(build_dir, "ref_cache.txt")

    refs = []
    zone_set = set(zone_lines)
    if os.path.isfile(lite_ref_cache):
        with open(lite_ref_cache, "r", encoding="ascii", errors="ignore") as f:
            for ln in f:
                s = ln.strip()
                if s and s not in zone_set and s not in refs:
                    refs.append(s)

    for attempt in range(1, 121):
        with open(os.path.join(src, "mod.zone"), "w", encoding="ascii") as f:
            f.write("\n".join(dict.fromkeys(zone_lines + refs)) + "\n")
        code, out = core.run(
            [paths.linker, "-b", build_dir, "--load", paths.patch_mp, "--load", paths.common_mp, "mod"]
        )
        missing = []
        for m in core.MISSING_RE.finditer(out):
            line = "%s,,%s" % (m.group(2), m.group(1))
            if line not in refs and line not in missing:
                missing.append(line)
        if "Created zone" in out and code == 0:
            log("Link succeeded (attempt %d, %d external refs)" % (attempt, len(refs)))
            with open(lite_ref_cache, "w", encoding="ascii") as f:
                f.write("\n".join(sorted(set(refs))) + "\n")
            return os.path.join(build_dir, "zone_out", "mod", "mod.ff")
        if not missing:
            errs = "\n".join(l for l in out.splitlines() if "ERROR" in l)
            raise RuntimeError("Linker failed:\n" + (errs or out[-2000:]))
        log("  Register external refs: " + ", ".join(m.split(",,")[1] for m in missing))
        refs.extend(missing)
    raise RuntimeError("Linker exceeded max retries")


def build_lite(log=print):
    """Stage and build pure weapons-only mp_mw3_weapons_lite into build_lite/."""
    paths = core.Paths()
    missing = paths.check()
    if missing:
        raise RuntimeError("Missing required files:\n" + "\n".join(missing))
    if not core.vanilla_ready():
        core.dump_vanilla(paths, log)

    mpacks = select_weapon_mods(paths, log)

    shutil.rmtree(BUILD_LITE_DIR, ignore_errors=True)
    raw = os.path.join(BUILD_LITE_DIR, "raw")
    os.makedirs(raw, exist_ok=True)
    zone = ["// generated by WeaponForge build_lite (pure weapons-only)", ">game,T6", ""]

    info = os.path.join(raw, "weaponforge", "info.txt")
    os.makedirs(os.path.dirname(info), exist_ok=True)
    with open(info, "w", encoding="ascii") as f:
        f.write("mp_mw3_weapons_lite: %d pure weapon mods\n" % len(mpacks))
    zone.append("rawfile,weaponforge/info.txt")

    log("Unpacking %d weapon mods..." % len(mpacks))
    merge_lines, merge_own, _merge_summary, merge_meta = modpack.prepare(
        paths, mpacks, raw, os.path.join(BUILD_LITE_DIR, "_merge_src"), log
    )
    if merge_meta.get("weapons"):
        log("  Merged weapons (%d): %s" % (len(merge_meta["weapons"]), ", ".join(merge_meta["weapons"])))
    if modpack.has_images(merge_lines):
        zone.insert(2, ">iwd,mod")

    # Copy non-table vanilla sub-assets (e.g. accuracy/) without touching mp/ stringtables.
    for sub in os.listdir(core.VANILLA_DIR):
        src = os.path.join(core.VANILLA_DIR, sub)
        if os.path.isdir(src) and sub not in ("weapons", "attachment", "attachmentunique", "zone_source", "mp"):
            shutil.copytree(
                src,
                os.path.join(raw, sub),
                dirs_exist_ok=True,
                copy_function=lambda s, d: None if os.path.exists(d) else shutil.copy2(s, d),
            )

    have = set(zone)
    kept = [l for l in merge_lines if l not in have]
    zone.extend(kept)

    own_names = set(merge_own)
    zone, own_names = _strip_bundled_whitegold(raw, zone, own_names, log=log)
    zone, own_names, strip_stats = lite_strip.strip_lite(raw, zone, own_names, log=log)

    # 2026-11-26: normal camos showed locked on MW3 ports -> statsmilestones1 camo targets = 0
    import camo_unlock
    camo_unlock.add(paths, raw, zone, log)
    own_names.add(camo_unlock.REL)

    ff = _link_lite(paths, BUILD_LITE_DIR, zone, log)

    banks = core._soundbanks(ff)
    meta_files = {
        "modpacks.json": mpacks,
        "soundbanks.json": banks,
        "strip_stats.json": strip_stats,
    }
    for fn, payload in meta_files.items():
        with open(os.path.join(BUILD_LITE_DIR, fn), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    return ff, paths, raw, strip_stats


def verify_build(ff, paths, raw, log=print):
    """Run OAT Unlinker --list on mod.ff and verify all weapons-only lite invariants."""
    log("\n=== Verification (OAT Unlinker --list on %s) ===" % ff)
    mod_entries = core._list_zone(paths, ff)
    common_entries = core._list_zone(paths, paths.common_mp)
    patch_entries = core._list_zone(paths, paths.patch_mp)

    stock_by_type = {}
    for entries in (common_entries, patch_entries):
        for t, n in entries:
            if not n.startswith(","):
                stock_by_type.setdefault(t, set()).add(n)

    own_by_type = {}
    ref_by_type = {}
    for t, n in mod_entries:
        if n.startswith(","):
            ref_by_type.setdefault(t, set()).add(n.lstrip(","))
        else:
            own_by_type.setdefault(t, set()).add(n)

    for typ in ("weapon", "attachmentunique", "camo", "stringtable", "image", "material", "soundbank"):
        own_set = own_by_type.get(typ, set())
        ref_set = ref_by_type.get(typ, set())
        stock_set = stock_by_type.get(typ, set())
        new_set = own_set - stock_set
        total_union = len(stock_set | own_set)
        log(
            "  %-18s own=%4d  ref=%4d  stock=%4d  new=%4d  total(stock+new)=%4d"
            % (typ, len(own_set), len(ref_set), len(stock_set), len(new_set), total_union)
        )

    w_own = own_by_type.get("weapon", set())
    au_own = own_by_type.get("attachmentunique", set())
    camo_own = own_by_type.get("camo", set())
    camo_ref = ref_by_type.get("camo", set())
    st_own = sorted(own_by_type.get("stringtable", set()))
    st_ref = sorted(ref_by_type.get("stringtable", set()))

    total_weapons = len(stock_by_type.get("weapon", set()) | w_own)
    total_aus = len(stock_by_type.get("attachmentunique", set()) | au_own)

    ok = True

    if total_weapons > LIMIT_WEAPON:
        log("FAIL: total weapons %d > %d" % (total_weapons, LIMIT_WEAPON))
        ok = False
    else:
        log("PASS: total weapons %d <= %d" % (total_weapons, LIMIT_WEAPON))

    if total_aus > LIMIT_AU:
        log("FAIL: total attachmentuniques %d > %d" % (total_aus, LIMIT_AU))
        ok = False
    else:
        log("PASS: total attachmentuniques %d <= %d" % (total_aus, LIMIT_AU))

    if st_own != ["mp/statsmilestones1.csv", "mp/statstable.csv"] or st_ref:
        log("FAIL: stringtable expected own=['mp/statsmilestones1.csv', 'mp/statstable.csv'] ref=[], got own=%s ref=%s"
            % (st_own, st_ref))
        ok = False
    else:
        log("PASS: stringtable only contains mp/statstable.csv + mp/statsmilestones1.csv (camo unlock)")

    camo_hits = [
        "%s:%s" % (t, n)
        for t, n in mod_entries
        if any(tok in n.lower() for tok in BUNDLED_CAMO_TOKENS)
    ]
    if camo_hits:
        log("FAIL: bundled custom camo/mtx_ben assets remain in mod.ff: %s" % camo_hits)
        ok = False
    else:
        log("PASS: 0 whitegold/blackgold/bluewhite/redwhite/mtx_ben assets in mod.ff")

    non_stock_camo_ref = sorted(camo_ref - stock_by_type.get("camo", set()))
    if sorted(camo_own) != sorted(EXPECTED_CAMOS) or non_stock_camo_ref:
        log(
            "FAIL: camo expected own=%s and only stock refs, got own=%s non_stock_ref=%s"
            % (sorted(EXPECTED_CAMOS), sorted(camo_own), non_stock_camo_ref)
        )
        ok = False
    else:
        log(
            "PASS: exactly 5 expected weapon camos packed (own=%s, stock_refs=%d)"
            % (sorted(camo_own), len(camo_ref))
        )

    dualoptic_weps = sorted(w for w in w_own if w.startswith("dualoptic_"))
    if dualoptic_weps:
        log("FAIL: dualoptic_* weapons remain in mod.ff: %s" % dualoptic_weps)
        ok = False
    else:
        log("PASS: 0 dualoptic_* custom weapons remain in mod.ff")

    raw_wdir = os.path.join(raw, "weapons")
    van_wdir = os.path.join(core.VANILLA_DIR, "weapons")
    remaining_sf = sorted(w for w in w_own if w.startswith("sf_") and w not in stock_by_type.get("weapon", set()))
    bad_sf = []
    for sw in remaining_sf:
        parent = sw[3:]
        ft = None
        for d in (raw_wdir, van_wdir):
            p = os.path.join(d, parent)
            if os.path.isfile(p):
                ft = (core.AssetFile.load(p).get("fireType") or "").strip()
                break
        if ft == "Full Auto":
            bad_sf.append(sw)
    if bad_sf or remaining_sf != sorted(EXPECTED_PRESERVED_SF):
        log("FAIL: sf_* mismatch, bad_full_auto=%s, remaining_sf=%s" % (bad_sf, remaining_sf))
        ok = False
    else:
        log("PASS: 0 Full Auto sf_* remain; preserved sf_*: %s" % remaining_sf)

    # Unpack camos from compiled mod.ff to verify camo_mp5mw3 slot 9 has no whitegold reference.
    verify_camo_dir = os.path.join(BUILD_LITE_DIR, "_verify_camo")
    shutil.rmtree(verify_camo_dir, ignore_errors=True)
    os.makedirs(verify_camo_dir, exist_ok=True)
    code, out = core.run([paths.unlinker, "--include-assets", "camo", "-o", verify_camo_dir, ff])
    if code != 0:
        raise RuntimeError("Unlinker camo verify failed:\n" + out[-1500:])

    for cname in EXPECTED_CAMOS:
        cpath = os.path.join(verify_camo_dir, "camo", cname + ".json")
        if not os.path.isfile(cpath):
            log("FAIL: %s missing from compiled mod.ff" % cname)
            ok = False
            continue
        with open(cpath, "r", encoding="utf-8") as f:
            doc = json.load(f)
        cm = doc.get("camoMaterials") or []
        slot9_mats = []
        if len(cm) > 8:
            for layer in cm[8].get("materials") or []:
                for ov in layer.get("materialOverrides") or []:
                    if ov.get("camoMaterial"):
                        slot9_mats.append(ov["camoMaterial"])
        if any("whitegold" in m.lower() for m in slot9_mats):
            log("FAIL: %s slot 9 still references whitegold: %s" % (cname, slot9_mats))
            ok = False
        else:
            log("  %s: slots=%d, slot 9 (index 8)=%s" % (cname, len(cm), slot9_mats))

    iwd = os.path.join(os.path.dirname(ff), "mod.iwd")
    sabl = core._soundbanks(ff)
    log(
        "Artifacts: mod.ff=%.2f MB, mod.iwd=%.2f MB, soundbanks=%s"
        % (
            os.path.getsize(ff) / 1048576.0,
            os.path.getsize(iwd) / 1048576.0 if os.path.isfile(iwd) else 0.0,
            sabl,
        )
    )

    if not ok:
        raise RuntimeError("Pure weapons-only lite build verification failed")
    log("ALL VERIFICATION CHECKS PASSED.")


def main():
    ff, paths, raw, _stats = build_lite(log=print)
    verify_build(ff, paths, raw, log=print)


if __name__ == "__main__":
    main()
