"""Dual Wield (dw) + 6 attachments compatibility override.

In stock BO2 (`mp/attachmenttable.csv`, a stringtable inside `patch_mp.ff`),
row id 4 (`dw`, slot `bottom`) has an empty compatibility list in column 11,
and none of the 6 target attachments list `dw`:
  - `fmj`       (FMJ, slot `trigger`)
  - `steadyaim` (Laser Sight, slot `gunperk`, icon `cac_mods_laser`)
  - `extbarrel` (Long Barrel, slot `muzzle`)
  - `silencer`  (Suppressor, slot `muzzle`)
  - `dualclip`  (Fast Mag, slot `trigger`)
  - `extclip`   (Extended Clip, slot `trigger`)

Both the CAC UI (`Engine.AreAttachmentsCompatible` -> `0x00974010` -> `0x00487730`)
and engine loadout validation check column 11 bidirectionally (`dw` lists `<att>`
AND `<att>` lists `dw`). Weapon `statstable.csv` entries for stock BO2 pistols
and MW3 pistol/machine-pistol ports (`mp_mw3_pistols`, `mp_mw3_mpistols`,
`mp_mw3_weapons_lite`) already include these attachments alongside `dw`
(canonicalized via Attachment assets: e.g. `silencer_shotgun` -> `silencer`,
`extclip_b23r`/`extclip_sig` -> `extclip`, `dualclip_judge` -> `dualclip`;
note `judge` does not support `extclip`).

Runtime caveat (untested in-game):
  In `t6mp.exe` (`getloadoutweapon` at `0x00855430`), equipping `dw` alongside
  another attachment builds `<gun>_dw_<att>_mp` rather than `<gun>_mp+dw+<att>`,
  and `<gun>_dw_mp` / `<gun>_lh_mp` have empty `attachments` / `attachmentUniques`.
  No combo `attachmentunique` assets are generated here (same spawn crash risk
  0xC0000005 as `dualmag`'s `fast_mag_combo_au`, and `getloadoutweapon` does not
  reference `au_<gun>_dw+<att>`).
"""
import os
import shutil
import subprocess
import sys

KEY = "dw_attach_compat"
COMPAT_ATTACHMENTS = ("fmj", "steadyaim", "extbarrel", "silencer", "dualclip", "extclip")
_TARGET_ROWS = frozenset(("dw",) + COMPAT_ATTACHMENTS)
_HERE = os.path.dirname(os.path.abspath(__file__))


def enabled(profile):
    """Profile switch (default OFF since 1127 test: dw+att spawns a broken sidearm slot).
    Automatically enabled whenever experimental `dw_attach_variant` is on so CAC allows the combo."""
    return bool(profile.get(KEY, False) or profile.get("dw_attach_variant", False))


def _vanilla_dir():
    try:
        import forge_core
        return forge_core.VANILLA_DIR
    except ImportError:
        return os.path.join(_HERE, "vanilla")


def ensure_stock_table(paths, log=print):
    """Ensure stock mp/attachmenttable.csv is cached in vanilla/mp and return its path."""
    cache = os.path.join(_vanilla_dir(), "mp", "attachmenttable.csv")
    if not os.path.isfile(cache):
        tmp = cache + ".tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        os.makedirs(tmp, exist_ok=True)
        code = subprocess.call(
            [paths.unlinker, "--include-assets", "stringtable", "-o", tmp, paths.patch_mp],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        src = os.path.join(tmp, "mp", "attachmenttable.csv")
        if code != 0 or not os.path.isfile(src):
            raise RuntimeError("cannot dump mp/attachmenttable.csv from patch_mp.ff")
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        shutil.copy2(src, cache)
        shutil.rmtree(tmp, ignore_errors=True)
        log("cached stock attachment table -> " + cache)
    return cache


def _append_tokens(col_val, tokens):
    have = col_val.split()
    have_set = set(have)
    for tok in tokens:
        if tok not in have_set:
            have.append(tok)
            have_set.add(tok)
    return " ".join(have)


def _edit_rows(text):
    """Pure transform: bidirectionally link dw with the 6 attachments in column 11."""
    lines = text.split("\n")
    seen = 0
    for i, line in enumerate(lines):
        cells = line.split(",")
        if len(cells) > 11 and cells[2] == "attachment" and cells[4] in _TARGET_ROWS:
            seen += 1
            adds = COMPAT_ATTACHMENTS if cells[4] == "dw" else ("dw",)
            updated = _append_tokens(cells[11], adds)
            if updated != cells[11]:
                cells[11] = updated
                lines[i] = ",".join(cells)
    if seen != len(_TARGET_ROWS):
        raise RuntimeError(
            "attachment table: expected %d rows to edit, got %d" % (len(_TARGET_ROWS), seen)
        )
    return "\n".join(lines)


def table_csv(paths, log=print):
    """attachment table CSV with dw <-> 6 attachments added; stock copy cached in vanilla/mp."""
    cache = ensure_stock_table(paths, log)
    with open(cache, "rb") as f:
        return _edit_rows(f.read().decode("latin-1"))


def _compat_map(text):
    out = {}
    for line in text.split("\n"):
        cells = line.split(",")
        if len(cells) > 11 and cells[2] == "attachment" and cells[4] in _TARGET_ROWS:
            out[cells[4]] = cells[11]
    return out


def selftest():
    charforge_dir = os.path.normpath(os.path.join(_HERE, "..", "CharForge"))
    for d in (charforge_dir, _HERE):
        if d not in sys.path:
            sys.path.insert(0, d)
    import dualmag

    cache = os.path.join(_vanilla_dir(), "mp", "attachmenttable.csv")
    if not os.path.isfile(cache):
        raise RuntimeError("missing cached stock table: " + cache)
    with open(cache, "rb") as f:
        stock = f.read().decode("latin-1")

    edited = _edit_rows(stock)
    before_map = _compat_map(stock)
    after_map = _compat_map(edited)

    print("dwcompat selftest on:", cache)
    for ref in ("dw",) + COMPAT_ATTACHMENTS:
        print("  %-10s before: %r" % (ref, before_map[ref]))
        print("  %-10s after : %r" % (ref, after_map[ref]))

    # 1. Mutual compatibility checks on dwcompat output
    dw_tokens = set(after_map["dw"].split())
    for att in COMPAT_ATTACHMENTS:
        assert att in dw_tokens, "%s missing from dw row" % att
        assert "dw" in after_map[att].split(), "dw missing from %s row" % att

    # 2. Unrelated rows stay byte-identical
    for i, (la, lb) in enumerate(zip(stock.split("\n"), edited.split("\n"))):
        cells = la.split(",")
        if not (len(cells) > 11 and cells[2] == "attachment" and cells[4] in _TARGET_ROWS):
            assert la == lb, "unexpected edit at line %d" % (i + 1)

    # 3. Idempotency
    assert _edit_rows(edited) == edited, "_edit_rows is not idempotent"

    # 4. Coexistence & order-independence with dualmag._edit_rows
    ab = _edit_rows(dualmag._edit_rows(stock))
    ba = dualmag._edit_rows(_edit_rows(stock))
    assert _edit_rows(ab) == ab, "combined table not idempotent under dwcompat"
    assert dualmag._edit_rows(ab) == ab, "combined table not idempotent under dualmag"

    ab_map = _compat_map(ab)
    ba_map = _compat_map(ba)
    for ref in ("dw",) + COMPAT_ATTACHMENTS:
        assert set(ab_map[ref].split()) == set(ba_map[ref].split()), "order mismatch on %s" % ref
    assert "extclip" in ab_map["dualclip"].split() and "dw" in ab_map["dualclip"].split()
    assert "dualclip" in ab_map["extclip"].split() and "dw" in ab_map["extclip"].split()
    for att in COMPAT_ATTACHMENTS:
        assert att in ab_map["dw"].split()
        assert "dw" in ab_map[att].split()

    print("ALL ASSERTIONS PASSED (idempotent, order-independent, coexists with dualmag)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd in ("selftest", "--selftest"):
        selftest()
    else:
        raise SystemExit("usage: python -I dwcompat.py selftest")
