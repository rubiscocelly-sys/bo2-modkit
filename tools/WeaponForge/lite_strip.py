# -*- coding: utf-8 -*-
"""Lightweight asset stripper for WeaponForge (mp_weaponforge_lite).

Operates in-place on the staged build_lite/raw directory, zone_lines, and own_names
right before Linker runs. Never modifies original mods or vanilla files.

Rules:
  1. Strip dualoptic (Hybrid/Dual Optic) from ALL weapons:
     - remove dualoptic_* weapon files, zone lines, and own_names entries
     - remove any attachmentunique containing "dualoptic"
     - remove "dualoptic" from attachments and stripped AUs from attachmentUniques
       in all remaining weapon files under raw_root/weapons/
     - remove "dualoptic" from column 8 of all weapon rows in raw_root/mp/statstable.csv
  2. Strip sf (Select Fire) from ALL Full Auto weapons only:
     - keep sf on non-Full Auto weapons (3-Round Burst, Single Shot, 4-Round Burst, etc.)
     - remove sf_<base>_mp where <base>_mp has fireType == "Full Auto"
     - remove Select Fire AUs belonging to Full Auto weapons (verified via parent
       weapon attachmentUniques and non-full-auto protection set)
     - remove "sf" from attachments and stripped AUs from attachmentUniques
       in Full Auto weapon files under raw_root/weapons/
     - remove "sf" from column 8 of Full Auto weapon rows in raw_root/mp/statstable.csv
"""
import os

import forge_core as core


def _is_dualoptic_au(au_name):
    return "dualoptic" in au_name


def _is_sf_au(au_name, base=None):
    if base and au_name.startswith("au_" + base + "_"):
        rest = au_name[len("au_" + base + "_"):]
        return "sf" in rest.split("+")
    return au_name.endswith("_sf") or "_sf+" in au_name or "+sf" in au_name


def _parse_zone_entry(line):
    """Return (typ, name) for an asset or reference zone line, else (None, None)."""
    s = line.strip()
    if not s or s.startswith("//") or s.startswith(">"):
        return None, None
    parts = s.split(",")
    if len(parts) < 2:
        return None, None
    typ = parts[0].strip()
    name = parts[1].strip()
    if not name and len(parts) >= 3:
        name = ",".join(parts[2:]).strip()
    return typ, name


def _load_weapon_info(raw_root):
    """Load fireType and attachmentUniques from raw_root/weapons/ with VANILLA_DIR fallback.

    Returns:
      raw_weapons: dict of weapon_name -> AssetFile for non-attachment weapon files in raw_root
      full_auto_weapons: set of weapon names whose effective fireType == "Full Auto"
      non_full_auto_weapons: set of weapon names whose effective fireType != "Full Auto"
      full_auto_bases: set of weapon base names (without _mp) that are Full Auto
      non_full_auto_bases: set of weapon base names (without _mp) that are not Full Auto
      weapon_aus: dict of weapon_name -> list of attachmentUnique names
    """
    raw_weapons = {}
    full_auto_weapons = set()
    non_full_auto_weapons = set()
    full_auto_bases = set()
    non_full_auto_bases = set()
    weapon_aus = {}

    wdir = os.path.join(raw_root, "weapons")
    vdir = os.path.join(core.VANILLA_DIR, "weapons")

    seen = set()
    for folder, is_raw in ((wdir, True), (vdir, False)):
        if not os.path.isdir(folder):
            continue
        for wname in sorted(os.listdir(folder)):
            if wname in seen:
                continue
            wp = os.path.join(folder, wname)
            if not os.path.isfile(wp):
                continue
            seen.add(wname)
            if wname.startswith("sf_") or wname.startswith("dualoptic_"):
                continue
            wf = core.AssetFile.load(wp)
            if is_raw:
                raw_weapons[wname] = wf
            base = wname[:-3] if wname.endswith("_mp") else wname
            ft = (wf.get("fireType") or "").strip()
            if ft == "Full Auto":
                full_auto_weapons.add(wname)
                full_auto_bases.add(base)
            else:
                non_full_auto_weapons.add(wname)
                non_full_auto_bases.add(base)
            aus = [a.strip() for a in (wf.get("attachmentUniques") or "").split("\n") if a.strip()]
            weapon_aus[wname] = aus

    return (
        raw_weapons,
        full_auto_weapons,
        non_full_auto_weapons,
        full_auto_bases,
        non_full_auto_bases,
        weapon_aus,
    )


def strip_lite(raw_root, zone_lines, own_names, log=print):
    """Strip Full Auto Select Fire and all Dual Optic assets from raw_root and zone_lines.

    Returns (new_zone_lines, new_own_names, stats).
    """
    (
        raw_weapons,
        full_auto_weapons,
        non_full_auto_weapons,
        full_auto_bases,
        non_full_auto_bases,
        weapon_aus,
    ) = _load_weapon_info(raw_root)

    wdir = os.path.join(raw_root, "weapons")
    audir = os.path.join(raw_root, "attachmentunique")

    # 1. Identify weapon files / zone entries to remove.
    removed_dualoptic_weapons = set()
    removed_sf_weapons = set()

    candidate_weapons = set()
    if os.path.isdir(wdir):
        for wname in os.listdir(wdir):
            if os.path.isfile(os.path.join(wdir, wname)):
                candidate_weapons.add(wname)
    for line in zone_lines:
        typ, name = _parse_zone_entry(line)
        if typ == "weapon" and name:
            candidate_weapons.add(name)

    for wname in sorted(candidate_weapons):
        if wname.startswith("dualoptic_"):
            removed_dualoptic_weapons.add(wname)
        elif wname.startswith("sf_"):
            parent = wname[3:]
            parent_base = parent[:-3] if parent.endswith("_mp") else parent
            if parent in full_auto_weapons or (
                parent not in non_full_auto_weapons and parent_base in full_auto_bases
            ):
                removed_sf_weapons.add(wname)

    removed_weapons = removed_dualoptic_weapons | removed_sf_weapons

    # 2. Identify attachmentunique assets to remove.
    # First walk parent weapons' attachmentUniques lists so non-full-auto sf AUs are protected.
    aus_to_remove = set()
    protected_non_fa_sf_aus = set()

    for wname, aus in weapon_aus.items():
        base = wname[:-3] if wname.endswith("_mp") else wname
        is_fa = wname in full_auto_weapons
        for au in aus:
            if _is_dualoptic_au(au):
                aus_to_remove.add(au)
            elif _is_sf_au(au, base):
                if is_fa:
                    aus_to_remove.add(au)
                else:
                    protected_non_fa_sf_aus.add(au)

    # Also scan staged attachmentunique files and zone_lines for any matching AU names.
    candidate_aus = set()
    if os.path.isdir(audir):
        for au in os.listdir(audir):
            if os.path.isfile(os.path.join(audir, au)):
                candidate_aus.add(au)
    for line in zone_lines:
        typ, name = _parse_zone_entry(line)
        if typ == "attachmentunique" and name:
            candidate_aus.add(name)

    all_bases_sorted = sorted(full_auto_bases | non_full_auto_bases, key=len, reverse=True)
    for au in sorted(candidate_aus):
        if _is_dualoptic_au(au):
            aus_to_remove.add(au)
        elif au not in protected_non_fa_sf_aus and _is_sf_au(au):
            if au.startswith("au_"):
                rest = au[3:]
                owner = next(
                    (b for b in all_bases_sorted if rest == b or rest.startswith(b + "_")),
                    None,
                )
                if (
                    owner
                    and owner in full_auto_bases
                    and owner not in non_full_auto_bases
                    and _is_sf_au(au, owner)
                ):
                    aus_to_remove.add(au)

    # Safety guard: never remove an sf AU belonging to a non-full-auto weapon.
    aus_to_remove -= protected_non_fa_sf_aus

    # 3. Delete stripped weapon and attachmentunique files from raw_root.
    removed_weapon_files = 0
    if os.path.isdir(wdir):
        for wname in sorted(removed_weapons):
            wp = os.path.join(wdir, wname)
            if os.path.isfile(wp):
                os.remove(wp)
                removed_weapon_files += 1

    removed_au_files = set()
    if os.path.isdir(audir):
        for au in sorted(aus_to_remove):
            aup = os.path.join(audir, au)
            if os.path.isfile(aup):
                os.remove(aup)
                removed_au_files.add(au)

    # 4. Update remaining weapon files in raw_root/weapons/.
    edited_weapon_files = 0
    if os.path.isdir(wdir):
        for wname in sorted(os.listdir(wdir)):
            if wname in removed_weapons:
                continue
            wp = os.path.join(wdir, wname)
            if not os.path.isfile(wp):
                continue
            wf = raw_weapons.get(wname) or core.AssetFile.load(wp)
            is_fa = (wf.get("fireType") or "").strip() == "Full Auto" or wname in full_auto_weapons
            changed = False

            if wf.has("attachments"):
                raw_atts = wf.get("attachments") or ""
                if raw_atts:
                    atts = [
                        a
                        for a in raw_atts.split("\n")
                        if a.strip() != "dualoptic" and not (is_fa and a.strip() == "sf")
                    ]
                    new_atts = "\n".join(atts)
                    if new_atts != raw_atts:
                        wf.set("attachments", new_atts)
                        changed = True

            if wf.has("attachmentUniques"):
                raw_aus = wf.get("attachmentUniques") or ""
                if raw_aus:
                    aus = [a for a in raw_aus.split("\n") if a.strip() not in aus_to_remove]
                    new_aus = "\n".join(aus)
                    if new_aus != raw_aus:
                        wf.set("attachmentUniques", new_aus)
                        changed = True

            if changed:
                wf.save(wp)
                edited_weapon_files += 1

    # 5. Update raw_root/mp/statstable.csv (col 8 attachment list).
    edited_statstable_rows = 0
    st_path = os.path.join(raw_root, "mp", "statstable.csv")
    if os.path.isfile(st_path):
        with open(st_path, "r", encoding=core.ENC, newline="") as f:
            lines = f.read().split("\n")
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            cells = line.split(",")
            if len(cells) <= 8:
                continue
            key = cells[0].strip()
            if i == 0 or not key.isdigit():
                continue
            ref = cells[4].strip()
            col8 = cells[8]
            if not ref or not col8.strip():
                continue
            is_fa = (ref + "_mp") in full_auto_weapons or (
                ref in full_auto_bases and ref not in non_full_auto_bases
            )
            tokens = col8.split()
            new_tokens = [
                t for t in tokens if t != "dualoptic" and not (is_fa and t == "sf")
            ]
            if len(new_tokens) != len(tokens):
                cells[8] = " ".join(new_tokens)
                lines[i] = ",".join(cells)
                edited_statstable_rows += 1
        if edited_statstable_rows:
            with open(st_path, "w", encoding=core.ENC, newline="") as f:
                f.write("\n".join(lines))

    # 6. Filter zone_lines and own_names.
    new_zone_lines = []
    removed_au_zone = set()
    for line in zone_lines:
        typ, name = _parse_zone_entry(line)
        if typ == "weapon" and name in removed_weapons:
            continue
        if typ == "attachmentunique" and name in aus_to_remove:
            removed_au_zone.add(name)
            continue
        new_zone_lines.append(line)

    actually_removed_aus = removed_au_files | removed_au_zone
    new_own_names = set(own_names) - removed_weapons - aus_to_remove

    stats = {
        "removed_sf_weapons": len(removed_sf_weapons),
        "removed_dualoptic_weapons": len(removed_dualoptic_weapons),
        "removed_weapons": len(removed_weapons),
        "removed_weapon_files": removed_weapon_files,
        "removed_aus": len(actually_removed_aus),
        "removed_au_files": len(removed_au_files),
        "removed_au_zone": len(removed_au_zone),
        "edited_weapon_files": edited_weapon_files,
        "edited_statstable_rows": edited_statstable_rows,
        "removed_sf_weapon_names": sorted(removed_sf_weapons),
        "removed_dualoptic_weapon_names": sorted(removed_dualoptic_weapons),
        "removed_au_names": sorted(actually_removed_aus),
        "preserved_non_fa_sf_aus": sorted(protected_non_fa_sf_aus),
    }

    log(
        "Lite strip: removed %d sf (Full Auto) weapons, %d dualoptic weapons, "
        "%d attachmentuniques; edited %d weapon files and %d statstable rows"
        % (
            stats["removed_sf_weapons"],
            stats["removed_dualoptic_weapons"],
            stats["removed_aus"],
            stats["edited_weapon_files"],
            stats["edited_statstable_rows"],
        )
    )
    return new_zone_lines, new_own_names, stats
