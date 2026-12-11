"""Fast Mag (dualclip) + Extended Clip (extclip) coexistence.

Two independent pieces:

1. patch_ff(): the attachment table `mp/attachmenttable.csv` (a stringtable inside patch_mp.ff) stores
   the pair matrix in a per-row text column.  For `dualclip` and `extclip` neither row lists the other, so
   the CAC UI reports them as mutually exclusive ("Selecting this will replace ...").  OAT cannot rewrite
   that table: its column names are internal ids, not text, and the Linker writes NULL ids for every
   column, which would break the UI's `Engine.TableLookup(..., "mutually_excl")`.  The table is therefore
   edited in place in the decrypted fastfile: both rows end with the token `longbreath`, which no MP
   weapon supports (0 of 34), so it is replaced by the other attachment's name.

2. combo_aus(): for every weapon that supports both attachments, adds
   `au_<gun>_dualclip+extclip` and `au_<gun>_extclip+dualclip`, copied from the (already edited)
   `au_<gun>_dualclip` asset.  Whichever of the two orders the engine asks for, the gun keeps the Fast Mag
   model and the Fast Mag / M16 reload animation set instead of falling back to the plain one.
"""
import os
import subprocess
import shutil
import sys

import t6ff

LONG = b"longbreath"
DUAL_ROW = (b"acog dualoptic extbarrel fastads fmj gl grip holo ir is mms rangefinder reflex rf sf "
            b"silencer stalker steadyaim swayreduc tacknife vzoom longbreath")
EXT_ROW = (b"acog dualoptic extbarrel fastads fmj gl grip holo ir is mms rangefinder reflex rf "
           b"silencer sf stalker steadyaim swayreduc tacknife vzoom longbreath")
# what each row gains; same byte count as the token it replaces, so nothing else in the file moves
EXT_GAIN = b"dualclip  "
DUAL_GAIN = b"extclip   "
assert len(EXT_GAIN) == len(LONG) == len(DUAL_GAIN)


def _unique(buf, needle, what):
    first = buf.find(needle)
    if first < 0:
        raise RuntimeError("%s not found in the fastfile" % what)
    if buf.find(needle, first + 1) >= 0:
        raise RuntimeError("%s is not unique in the fastfile" % what)
    return first


def patch_plain(raw):
    """Edit the two rows inside the decrypted patch_mp. Returns (new_raw, report)."""
    buf = bytearray(raw)
    hits = []
    for row, gain, name in ((DUAL_ROW, DUAL_GAIN, "dualclip"), (EXT_ROW, EXT_GAIN, "extclip")):
        at = _unique(buf, row, "%s compatibility list" % name)
        start = at + len(row) - len(LONG)
        buf[start:start + len(LONG)] = gain
        hits.append((name, at, start))
    return bytes(buf), hits


def patch_ff(src, dst, log=print):
    """Write a patched copy of patch_mp.ff; the original is not touched."""
    raw, _ = t6ff.unpack(open(src, 'rb').read(), 'patch_mp')
    new_raw, hits = patch_plain(raw)
    for name, _at, start in hits:
        log("  %-9s -> %r" % (name, new_raw[start:start + 10]))
    out = t6ff.pack(new_raw, 'patch_mp')
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    with open(dst, 'wb') as f:
        f.write(out)
    return out


def verify_ff(path, log=print):
    """Re-open the patched fastfile and check the two edited rows are present exactly once."""
    raw, _ = t6ff.unpack(open(path, 'rb').read(), 'patch_mp')
    ok = True
    for row, gain, name in ((DUAL_ROW, DUAL_GAIN, "dualclip"), (EXT_ROW, EXT_GAIN, "extclip")):
        want = row[:-len(LONG)] + gain
        hit = raw.count(want)
        log("  verify %-9s new row: %d" % (name, hit))
        ok = ok and hit == 1
    left = raw.count(LONG)
    log("  verify 'longbreath' occurrences left: %d" % left)
    return ok


# ---------------------------------------------------------------- combo attachmentunique

def _attachments(weapon):
    return (weapon.get("attachments") or "").split()


def combo_aus(vanilla, au_edits, log=print):
    """{au name: AssetFile} for every gun with both attachments, in both combo orders."""
    from forge_core import AssetFile  # local import: forge_core imports this module

    out = {}
    for weapon in sorted(vanilla.weapons):
        att = _attachments(vanilla.weapons[weapon])
        if "dualclip" not in att or "extclip" not in att:
            continue
        gun = weapon[:-3] if weapon.endswith("_mp") else weapon
        base = "au_%s_dualclip" % gun
        if base not in vanilla.attachments_unique:
            # wager / variant guns reuse the base gun's attachmentunique
            base = "au_%s_dualclip" % gun.replace("_wager", "")
        if base not in vanilla.attachments_unique:
            log("  %s: no %s, skipped" % (weapon, base))
            continue
        src = vanilla.attachments_unique[base].dump()
        edits = au_edits.get(base, {})
        for name, second in (("au_%s_dualclip+extclip" % gun, "extclip"),
                             ("au_%s_extclip+dualclip" % gun, "dualclip")):
            af = AssetFile(src)
            for k, v in edits.items():
                if af.has(k):
                    af.set(k, v)
            af.set("attachmentType", second)
            out[name] = af
    return out


# ---------------------------------------------------------------- install / rollback

def install(paths, log=print):
    """Back up zone/all/patch_mp.ff once, then write the patched table over it."""
    src = os.path.join(paths.zone_all, "patch_mp.ff")
    bak = src + ".bak_dualmag"
    if not os.path.isfile(bak):
        shutil.copy2(src, bak)
        log("backup -> " + bak)
    tmp = src + ".new"
    patch_ff(bak, tmp, log)
    if not verify_ff(tmp, log):
        raise RuntimeError("patched fastfile failed verification, nothing written")
    os.replace(tmp, src)
    log("patched -> " + src)
    return src


def restore(paths, log=print):
    """Put the stock patch_mp.ff back."""
    src = os.path.join(paths.zone_all, "patch_mp.ff")
    bak = src + ".bak_dualmag"
    if not os.path.isfile(bak):
        raise RuntimeError("no backup at " + bak)
    shutil.copy2(bak, src)
    log("restored -> " + src)


if __name__ == "__main__":
    import forge_core

    p = forge_core.Paths()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "install":
        install(p)
    elif cmd == "restore":
        restore(p)
    else:
        print("verify:", verify_ff(os.path.join(p.zone_all, "patch_mp.ff")))

# ---------------------------------------------------------------- table override for the mod zone

TABLE_CACHE = None  # set lazily from forge_core.VANILLA_DIR


def enabled(profile):
    """Profile switch (default on). Off = no table override and no combo assets."""
    return bool(profile.get("fast_mag_ext_clip", True))


def _edit_rows(text):
    lines = text.split("\n")
    seen = 0
    for i, line in enumerate(lines):
        cells = line.split(",")
        if len(cells) > 11 and cells[4] in ("dualclip", "extclip"):
            seen += 1
            other = "extclip" if cells[4] == "dualclip" else "dualclip"
            if other not in cells[11].split():
                cells[11] = (cells[11] + " " + other).strip()
                lines[i] = ",".join(cells)
    if seen != 2:
        raise RuntimeError("attachment table: expected 2 rows to edit, got %d" % seen)
    return "\n".join(lines)


def table_csv(paths, log=print):
    """attachment table CSV with dualclip<->extclip added; the stock copy is cached in vanilla/mp."""
    import forge_core

    cache = os.path.join(forge_core.VANILLA_DIR, "mp", "attachmenttable.csv")
    if not os.path.isfile(cache):
        tmp = cache + ".tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        os.makedirs(tmp, exist_ok=True)
        code = subprocess.call([paths.unlinker, "--include-assets", "stringtable", "-o", tmp,
                                paths.patch_mp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        src = os.path.join(tmp, "mp", "attachmenttable.csv")
        if code != 0 or not os.path.isfile(src):
            raise RuntimeError("cannot dump mp/attachmenttable.csv from patch_mp.ff")
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        shutil.copy2(src, cache)
        shutil.rmtree(tmp, ignore_errors=True)
        log("cached stock attachment table -> " + cache)
    return _edit_rows(open(cache, "rb").read().decode("latin-1"))

