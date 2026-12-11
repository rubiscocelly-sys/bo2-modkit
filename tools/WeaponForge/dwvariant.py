"""Experimental Dual Wield + attachments runtime variant support.

In stock BO2 (`t6mp.exe`), equipping Dual Wield (`dw`) alongside another
attachment causes `getloadoutweapon` (`0x00855430`) to concatenate underscore-
delimited names (`<base>_dw_<att1>[_<att2>]_mp`), which do not exist as weapon
assets, breaking the sidearm slot at spawn.

This module enables `<base>_dw_mp+<att1>[+<att2>]` weapon variants cleanly:
1. GSC (`weaponforge_dwvariant.gsc`, deployed via `install_scripts`) replaces
   `maps/mp/gametypes/_class::giveloadout` (no callback to original; full body
   copied) and rewrites `<base>_dw_<att1>[_<att2>]_mp` to
   `<base>_dw_mp+<att1>[+<att2>]` before `removeduplicateattachments` /
   `giveweapon` / loadout field bookkeeping.
2. At `forge_core.build` time, `prepare()` dynamically scans `vanilla` AND
   `raw/weapons/` (covering merged mods such as MW3 pistols/machine pistols) for
   every `<base>_dw_mp` + `<base>_lh_mp` pair, sets allowed attachments
   (`defaultattachment` + `fmj`, `steadyaim`, `extbarrel`, `silencer*`,
   `dualclip*`, `extclip*`) on BOTH hands (because `BG_GetDualWieldWeapon` at
   `0x00554d60` forwards the same attachment bitmask bits `[25:8]` to the left
   hand), and generates minimal clean `attachmentunique` assets:
     - `au_<base>_dw_none` / `au_<base>_lh_none` (at index 0 so
       `BG_GetAttachmentUnique` `0x0068dde0` never dereferences NULL)
     - `au_<base>_dw_extclip` / `au_<base>_lh_extclip` (when extclip supported,
       so clip table init `0x00525260` creates extended clip entries)
     - `au_<base>_dw_silencer` / `au_<base>_lh_silencer` (when silencer supported,
       copying only sound/flash keys without single-hand submodels/anims)
   Other attachments (`fmj`, `steadyaim`, `extbarrel`, `dualclip`) rely on their
   `attachment/*` asset stats and fall back to `[0]` (`none`) without overriding
   dual-wield reload animations or `segmentedReload`.

Status: UNTESTED in-game (offline verified only).
"""
import os
import shutil
import sys
import tempfile

KEY = "dw_attach_variant"
ALLOWED_TYPES = frozenset(("fmj", "steadyaim", "extbarrel", "silencer", "dualclip", "extclip"))
_SILENCER_COPY_KEYS = (
    "fireSound",
    "fireSoundPlayer",
    "startFireSound",
    "startFireSoundPlayer",
    "killcamStartFireSoundPlayer",
    "viewFlashEffect",
    "worldFlashEffect",
)
_NONE_CLEAR_KEYS = (
    "viewModel",
    "worldModel",
    "reloadAnim",
) + _SILENCER_COPY_KEYS
_HERE = os.path.dirname(os.path.abspath(__file__))
_ENC = "latin-1"


def enabled(profile):
    """Experimental profile switch (default OFF)."""
    return bool(profile.get(KEY, False))


class _AssetFile:
    """Minimal pure-stdlib WEAPONFILE parser/writer matching forge_core.AssetFile."""

    def __init__(self, text):
        parts = text.split("\\")
        self.header = parts[0]
        body = parts[1:]
        self.tail = body.pop() if len(body) % 2 == 1 else None
        self.keys = body[0::2]
        self.values = body[1::2]
        self.index = {k: i for i, k in enumerate(self.keys)}

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding=_ENC, newline="") as f:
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
        with open(path, "w", encoding=_ENC, newline="") as f:
            f.write(self.dump())


def _load_asset(raw, sub, name, vanilla_map):
    p = os.path.join(raw, sub, name)
    if os.path.isfile(p):
        return _AssetFile.load(p)
    v = vanilla_map.get(name) if vanilla_map else None
    if v is not None:
        return _AssetFile(v.dump())
    return None


def _all_names(raw, sub, vanilla_map):
    names = set(vanilla_map) if vanilla_map else set()
    d = os.path.join(raw, sub)
    if os.path.isdir(d):
        for fn in os.listdir(d):
            if os.path.isfile(os.path.join(d, fn)):
                names.add(fn)
    return sorted(names)


def _find_none_template(raw, vanilla):
    for preferred in ("au_kard_none", "au_fiveseven_none"):
        af = _load_asset(raw, "attachmentunique", preferred, vanilla.attachments_unique)
        if af is not None:
            return af
    for name in _all_names(raw, "attachmentunique", vanilla.attachments_unique):
        if not name.endswith("_none"):
            continue
        af = _load_asset(raw, "attachmentunique", name, vanilla.attachments_unique)
        if (
            af is not None
            and af.get("attachmentType") == "none"
            and not af.get("reloadAnim")
            and not af.get("viewModel")
            and af.get("segmentedReload", "0") == "0"
        ):
            return af
    raise RuntimeError("No clean *_none attachmentunique template found for dwvariant")


def _make_clean_none_au(template_af, weapon_af):
    af = _AssetFile(template_af.dump())
    if af.has("attachmentType"):
        af.set("attachmentType", "none")
    for k in _NONE_CLEAR_KEYS:
        if af.has(k):
            af.set(k, "")
    for k in ("segmentedReload", "reloadAmmoAdd", "reloadStartAdd"):
        if af.has(k):
            af.set(k, "0")
    for k in ("camo", "hideTags"):
        if af.has(k) and weapon_af.has(k):
            af.set(k, weapon_af.get(k, ""))
    for k in af.keys:
        if k.startswith("loc") and not k.startswith("lockOn") and weapon_af.has(k):
            af.set(k, weapon_af.get(k))
    return af


def _find_silencer_au(base, base_wf, raw, vanilla):
    direct = _load_asset(raw, "attachmentunique", "au_%s_silencer" % base, vanilla.attachments_unique)
    if direct is not None and direct.get("attachmentType") == "silencer":
        return direct
    for au_name in (base_wf.get("attachmentUniques") or "").split():
        cand = _load_asset(raw, "attachmentunique", au_name, vanilla.attachments_unique)
        if cand is not None and cand.get("attachmentType") == "silencer":
            return cand
    return None


def _allowed_attachments(base_wf, raw, vanilla):
    raw_list = (base_wf.get("attachments") or "").split()
    atts = ["defaultattachment"]
    seen = {"defaultattachment"}
    types = set()
    for att_name in raw_list:
        if att_name in seen or att_name == "dw":
            continue
        att_af = _load_asset(raw, "attachment", att_name, vanilla.attachments)
        if att_af is None:
            continue
        atype = att_af.get("attachmentType")
        if atype in ALLOWED_TYPES:
            atts.append(att_name)
            seen.add(att_name)
            types.add(atype)
    return atts, types


def prepare(vanilla, raw, zone, log=print):
    """Patch all stock + merged dual-wield weapon pairs in `raw` and generate clean AUs.

    Returns (pair_count, set_of_created_au_names).
    """
    none_tmpl = _find_none_template(raw, vanilla)
    zone_set = set(zone)

    def add_zone(line):
        if line not in zone_set:
            zone.append(line)
            zone_set.add(line)

    pair_count = 0
    created_aus = set()

    for dw_name in _all_names(raw, "weapons", vanilla.weapons):
        if not dw_name.endswith("_dw_mp"):
            continue
        base = dw_name[:-6]
        lh_name = base + "_lh_mp"
        base_name = base + "_mp"
        w_dw = _load_asset(raw, "weapons", dw_name, vanilla.weapons)
        w_lh = _load_asset(raw, "weapons", lh_name, vanilla.weapons)
        w_base = _load_asset(raw, "weapons", base_name, vanilla.weapons)
        if w_dw is None or w_lh is None or w_base is None:
            continue
        if w_dw.get("DualWieldWeapon") != lh_name or w_lh.get("inventoryType") != "dwlefthand":
            continue

        atts, atypes = _allowed_attachments(w_base, raw, vanilla)
        if len(atts) <= 1:
            continue

        sil_src = _find_silencer_au(base, w_base, raw, vanilla) if "silencer" in atypes else None
        if "silencer" in atypes and sil_src is None:
            log("  dwvariant warning: %s has silencer attachment but no silencer AU" % base)

        att_text = "\n".join(atts)
        for hand_tag, w_hand in (("dw", w_dw), ("lh", w_lh)):
            hand_none_name = "au_%s_%s_none" % (base, hand_tag)
            hand_none = _make_clean_none_au(none_tmpl, w_hand)
            hand_none.save(os.path.join(raw, "attachmentunique", hand_none_name))
            add_zone("attachmentunique," + hand_none_name)
            created_aus.add(hand_none_name)
            au_list = [hand_none_name]

            if "extclip" in atypes:
                ext_name = "au_%s_%s_extclip" % (base, hand_tag)
                ext_af = _AssetFile(hand_none.dump())
                ext_af.set("attachmentType", "extclip")
                ext_af.save(os.path.join(raw, "attachmentunique", ext_name))
                add_zone("attachmentunique," + ext_name)
                created_aus.add(ext_name)
                au_list.append(ext_name)

            if "silencer" in atypes and sil_src is not None:
                sil_name = "au_%s_%s_silencer" % (base, hand_tag)
                sil_af = _AssetFile(hand_none.dump())
                sil_af.set("attachmentType", "silencer")
                for k in _SILENCER_COPY_KEYS:
                    if sil_af.has(k) and sil_src.has(k):
                        v = sil_src.get(k, "")
                        if v:
                            sil_af.set(k, v)
                sil_af.save(os.path.join(raw, "attachmentunique", sil_name))
                add_zone("attachmentunique," + sil_name)
                created_aus.add(sil_name)
                au_list.append(sil_name)

            w_hand.set("attachments", att_text)
            w_hand.set("attachmentUniques", "\n".join(au_list))

        w_dw.save(os.path.join(raw, "weapons", dw_name))
        w_lh.save(os.path.join(raw, "weapons", lh_name))
        add_zone("weapon," + dw_name)
        add_zone("weapon," + lh_name)
        pair_count += 1

    log("DW + attachments assets: %d weapon pairs (%d weapons, %d attachmentunique)"
        % (pair_count, pair_count * 2, len(created_aus)))
    return pair_count, created_aus


class _SimpleVanilla:
    """Minimal vanilla container for standalone selftest without importing PIL/modpreview."""

    def __init__(self, vanilla_dir):
        self.weapons = self._load_dir(vanilla_dir, "weapons")
        self.attachments = self._load_dir(vanilla_dir, "attachment")
        self.attachments_unique = self._load_dir(vanilla_dir, "attachmentunique")

    @staticmethod
    def _load_dir(root, sub):
        d = os.path.join(root, sub)
        out = {}
        if os.path.isdir(d):
            for fn in sorted(os.listdir(d)):
                p = os.path.join(d, fn)
                if os.path.isfile(p):
                    out[fn] = _AssetFile.load(p)
        return out


def _assert_clean_outputs(raw, pairs, aus):
    assert pairs > 0, "expected dual-wield pairs"
    for au in sorted(aus):
        af = _AssetFile.load(os.path.join(raw, "attachmentunique", au))
        assert not af.get("reloadAnim"), "%s leaked reloadAnim=%r" % (au, af.get("reloadAnim"))
        assert not af.get("viewModel"), "%s leaked viewModel=%r" % (au, af.get("viewModel"))
        assert not af.get("worldModel"), "%s leaked worldModel=%r" % (au, af.get("worldModel"))
        assert af.get("segmentedReload", "0") == "0", "%s segmentedReload!=0" % au
        if au.endswith("_none"):
            assert af.get("attachmentType") == "none"
        elif au.endswith("_extclip"):
            assert af.get("attachmentType") == "extclip"
        elif au.endswith("_silencer"):
            assert af.get("attachmentType") == "silencer"
            assert af.get("fireSoundPlayer"), "%s missing fireSoundPlayer" % au

    wdir = os.path.join(raw, "weapons")
    for fn in sorted(os.listdir(wdir)):
        if not fn.endswith("_dw_mp"):
            continue
        base = fn[:-6]
        wd = _AssetFile.load(os.path.join(wdir, fn))
        wlh = _AssetFile.load(os.path.join(wdir, base + "_lh_mp"))
        atts = wd.get("attachments", "").split()
        assert atts and atts[0] == "defaultattachment", "%s bad attachments start" % fn
        assert "dw" not in atts, "%s should not contain dw" % fn
        assert wd.get("attachments") == wlh.get("attachments"), "%s != lh attachments" % base
        wd_aus = wd.get("attachmentUniques", "").split()
        wlh_aus = wlh.get("attachmentUniques", "").split()
        assert wd_aus and wd_aus[0] == "au_%s_dw_none" % base
        assert wlh_aus and wlh_aus[0] == "au_%s_lh_none" % base
        # left hand must keep its own loc multipliers / camo distinct from right hand
        dw_none = _AssetFile.load(os.path.join(raw, "attachmentunique", wd_aus[0]))
        lh_none = _AssetFile.load(os.path.join(raw, "attachmentunique", wlh_aus[0]))
        assert dw_none.get("locHead") == wd.get("locHead")
        assert lh_none.get("locHead") == wlh.get("locHead")


def selftest():
    vdir = os.path.join(_HERE, "vanilla")
    if not os.path.isdir(os.path.join(vdir, "weapons")):
        raise RuntimeError("vanilla cache missing at " + vdir)
    vanilla = _SimpleVanilla(vdir)

    with tempfile.TemporaryDirectory(prefix="wf_dwv_test_") as tmp:
        raw_v = os.path.join(tmp, "vanilla_raw")
        os.makedirs(raw_v, exist_ok=True)
        zone = []
        pairs1, aus1 = prepare(vanilla, raw_v, zone)
        assert pairs1 == 5, "expected 5 vanilla DW pairs, got %d" % pairs1
        _assert_clean_outputs(raw_v, pairs1, aus1)
        assert len(zone) == len(set(zone)), "duplicate zone lines in pass 1"

        # Idempotency check
        snap = {fn: open(os.path.join(raw_v, "weapons", fn), "rb").read()
                for fn in os.listdir(os.path.join(raw_v, "weapons"))}
        zlen = len(zone)
        pairs2, aus2 = prepare(vanilla, raw_v, zone)
        assert pairs2 == pairs1 and aus2 == aus1
        assert len(zone) == zlen, "second prepare added duplicate zone lines"
        for fn, data in snap.items():
            assert open(os.path.join(raw_v, "weapons", fn), "rb").read() == data

        # If MW3 dump exists from investigation, verify merged MW3 discovery too
        lite = os.path.join(_HERE, "_tmp_dwvariant", "mods_dump", "mp_mw3_weapons_lite")
        if os.path.isdir(lite):
            raw_m = os.path.join(tmp, "merged_raw")
            for sub in ("weapons", "attachment", "attachmentunique"):
                src_sub = os.path.join(lite, sub)
                if os.path.isdir(src_sub):
                    shutil.copytree(src_sub, os.path.join(raw_m, sub), dirs_exist_ok=True)
            z_m = []
            pairs_m, aus_m = prepare(vanilla, raw_m, z_m)
            assert pairs_m == 15, "expected 15 vanilla+MW3 DW pairs, got %d" % pairs_m
            _assert_clean_outputs(raw_m, pairs_m, aus_m)
            print("selftest merged OK: %d pairs, %d attachmentunique" % (pairs_m, len(aus_m)))

    print("selftest OK: %d vanilla pairs, %d attachmentunique (idempotent)" % (pairs1, len(aus1)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        selftest()
    else:
        print("usage: python dwvariant.py selftest")
