"""Compare projectile / launcher weapon fields across MW3 (iw5) and BO2 (t6)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

MW3_DIR = os.path.join(paths.IW5, "weapons")
BO2_DIR = os.path.join(paths.TOOLS, "WeaponForge", "vanilla", "weapons")
PORT_FILES = {
    "smawmw3_mp": os.path.join(paths.TOOLS, "MW3Port", "work", "smaw", "base", "weapons", "smawmw3_mp"),
    "rpgmw3_mp": os.path.join(paths.TOOLS, "MW3Port", "work", "rpg", "base", "weapons", "rpgmw3_mp"),
    "m320mw3_mp": os.path.join(paths.TOOLS, "MW3Port", "work", "m320", "base", "weapons", "m320mw3_mp"),
}


def parse_weapon(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        txt = f.read()
    parts = txt.split("\\")
    if parts and parts[0] == "WEAPONFILE":
        parts = parts[1:]
    out = {}
    for i in range(0, len(parts) - 1, 2):
        out[parts[i]] = parts[i + 1]
    return out


def main():
    mw3_names = [
        "iw5_smaw_mp", "rpg_mp", "javelin_mp", "stinger_mp",
        "iw5_xm25_mp", "xm25_mp", "m320_mp", "gl_mp", "at4_mp",
    ]
    bo2_names = ["smaw_mp", "usrpg_mp", "fhj18_mp", "m32_mp", "gl_hk416_mp", "frag_grenade_mp", "hatchet_mp"]

    mw3 = {n: parse_weapon(os.path.join(MW3_DIR, n)) for n in mw3_names}
    bo2 = {n: parse_weapon(os.path.join(BO2_DIR, n)) for n in bo2_names}
    port = {n: parse_weapon(p) for n, p in PORT_FILES.items()}

    all_keys = sorted(set().union(*[d.keys() for d in list(mw3.values()) + list(bo2.values())]))
    keywords = (
        "proj", "speed", "accel", "grav", "curv", "life", "activ", "fuse",
        "guid", "steer", "lock", "airburst", "impact", "explos", "dud",
        "ignit", "timed", "deton", "bounc", "roll", "drop", "parabol",
        "class", "type", "fire", "spread", "kick", "sway", "range", "damage",
        "drag", "spin", "flip", "time", "dist", "arc", "angle", "vel",
    )
    sel_keys = [k for k in all_keys if any(w in k.lower() for w in keywords)]

    print(f"Total unique keys: {len(all_keys)} | MW3 keys: {len(next(iter(mw3.values())))} | BO2 keys: {len(next(iter(bo2.values())))}")
    print(f"Selected ballistic/related keys: {len(sel_keys)}")
    print("=" * 120)

    mw3_only = sorted(set(next(iter(mw3.values())).keys()) - set(next(iter(bo2.values())).keys()))
    bo2_only = sorted(set(next(iter(bo2.values())).keys()) - set(next(iter(mw3.values())).keys()))

    print("\n--- Keys matching ballistic keywords in MW3 or BO2 ---")
    m_cols = ["iw5_smaw_mp", "rpg_mp", "javelin_mp", "stinger_mp", "iw5_xm25_mp", "m320_mp", "gl_mp", "at4_mp"]
    b_cols = ["smaw_mp", "usrpg_mp", "fhj18_mp", "m32_mp", "gl_hk416_mp"]

    for k in sel_keys:
        m_vals = {c: mw3[c].get(k, "<N/A>") for c in m_cols}
        b_vals = {c: bo2[c].get(k, "<N/A>") for c in b_cols}
        # Print only if at least one non-empty / non-zero / interesting value or if proj/speed/accel/grav/curv/guid/airburst
        interesting = any(w in k.lower() for w in ("proj", "speed", "accel", "grav", "curv", "activ", "guid", "steer", "lock", "airburst", "fuse", "timed", "bounc", "roll", "dud", "ignit"))
        non_trivial = any(v not in ("<N/A>", "", "0", "0.0", "None", "none") for v in list(m_vals.values()) + list(b_vals.values()))
        if interesting or non_trivial:
            print(f"\n[{k}]")
            print("  MW3: " + " | ".join(f"{c.replace('iw5_','').replace('_mp','')}:{m_vals[c]}" for c in m_cols))
            print("  BO2: " + " | ".join(f"{c.replace('_mp','')}:{b_vals[c]}" for c in b_cols))

    print("\n--- All BO2-only keys (not in MW3) ---")
    for k in bo2_only:
        b_vals = [f"{c.replace('_mp','')}:{bo2[c].get(k, '')}" for c in b_cols if bo2[c].get(k, "") not in ("", "0", "None", "none")]
        tag = " *NONZERO*" if b_vals else ""
        print(f"  {k}{tag}" + (f" -> {', '.join(b_vals)}" if b_vals else ""))

    print("\n--- All MW3-only keys (not in BO2) ---")
    for k in mw3_only:
        m_vals = [f"{c.replace('iw5_','').replace('_mp','')}:{mw3[c].get(k, '')}" for c in m_cols if mw3[c].get(k, "") not in ("", "0", "None", "none")]
        tag = " *NONZERO*" if m_vals else ""
        print(f"  {k}{tag}" + (f" -> {', '.join(m_vals)}" if m_vals else ""))


if __name__ == "__main__":
    main()
