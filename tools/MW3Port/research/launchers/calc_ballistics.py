"""Reproducible ballistics calculator and BO2 weapon-field validator for MW3 launchers."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

ROOT = paths.GAME
MW3_DIR = os.path.join(paths.IW5, "weapons")
BO2_DIR = os.path.join(paths.TOOLS, "WeaponForge", "vanilla", "weapons")
WORK_DIR = os.path.join(paths.TOOLS, "MW3Port", "work")

GRAVITY_BO2 = 800.0  # bg_gravity default in t6mp.exe (sub_4DCBF0 / sub_44CE20)
UNIT_TO_M = 0.0254   # 1 CoD unit = 1 inch = 0.0254 m

MW3_WEAPONS = [
    ("SMAW", "iw5_smaw_mp"),
    ("RPG-7", "rpg_mp"),
    ("Javelin", "javelin_mp"),
    ("Stinger", "stinger_mp"),
    ("XM25", "iw5_xm25_mp"),
    ("M320", "m320_mp"),
]

CHECK_KEYS = [
    "weaponType",
    "weaponClass",
    "guidedMissileType",
    "requireLockonToFire",
    "maxSteeringAccel",
    "projectileSpeed",
    "projectileSpeedUp",
    "projectileSpeedRelativeUp",
    "projectileSpeedForward",
    "projectileTakeParentVel",
    "projectileActivateDist",
    "projectileLifetime",
    "timeToAccelerate",
    "projectileCurvature",
    "destabilizeDistance",
    "destabilizationCurvatureMax",
    "destabilizationRateTime",
    "projIgnitionDelay",
    "fuseTime",
    "projImpactExplode",
    "airburstWeapon",
]

# Recommended BO2 configs for each of the 6 MW3 launchers
RECOMMENDED_BO2 = {
    "SMAW": {
        "base_ref": "smaw_mp",
        "weaponType": "projectile",
        "weaponClass": "rocketlauncher",
        "guidedMissileType": "Sidewinder",
        "requireLockonToFire": "0",
        "maxSteeringAccel": "5000",
        "projectileSpeed": "2500",
        "projectileSpeedUp": "0",
        "projectileSpeedRelativeUp": "0",
        "projectileSpeedForward": "0",
        "projectileTakeParentVel": "0",
        "projectileActivateDist": "0",
        "projectileLifetime": "7",
        "timeToAccelerate": "0",
        "projectileCurvature": "0",
        "destabilizeDistance": "500",
        "destabilizationCurvatureMax": "5",
        "destabilizationRateTime": "0.8",
        "projIgnitionDelay": "0",
        "fuseTime": "0",
        "projImpactExplode": "1",
        "airburstWeapon": "0",
    },
    "RPG-7": {
        "base_ref": "usrpg_mp",
        "weaponType": "projectile",
        "weaponClass": "rocketlauncher",
        "guidedMissileType": "None",
        "requireLockonToFire": "0",
        "maxSteeringAccel": "3000",
        "projectileSpeed": "1600",
        "projectileSpeedUp": "0",
        "projectileSpeedRelativeUp": "0",
        "projectileSpeedForward": "0",
        "projectileTakeParentVel": "0",
        "projectileActivateDist": "0",
        "projectileLifetime": "5",
        "timeToAccelerate": "0",
        "projectileCurvature": "0",
        "destabilizeDistance": "500",
        "destabilizationCurvatureMax": "7",
        "destabilizationRateTime": "0.4",
        "projIgnitionDelay": "0",
        "fuseTime": "0",
        "projImpactExplode": "1",
        "airburstWeapon": "0",
    },
    "Javelin": {
        "base_ref": "smaw_mp or usrpg_mp",
        "weaponType": "projectile",
        "weaponClass": "rocketlauncher",
        "guidedMissileType": "None",
        "requireLockonToFire": "0",
        "maxSteeringAccel": "3000",
        "projectileSpeed": "600",
        "projectileSpeedUp": "0",
        "projectileSpeedRelativeUp": "0",
        "projectileSpeedForward": "0",
        "projectileTakeParentVel": "0",
        "projectileActivateDist": "0",
        "projectileLifetime": "30",
        "timeToAccelerate": "0",
        "projectileCurvature": "0",
        "destabilizeDistance": "300",
        "destabilizationCurvatureMax": "10",
        "destabilizationRateTime": "0.4",
        "projIgnitionDelay": "0",
        "fuseTime": "0",
        "projImpactExplode": "1",
        "airburstWeapon": "0",
    },
    "Stinger": {
        "base_ref": "fhj18_mp",
        "weaponType": "projectile",
        "weaponClass": "rocketlauncher",
        "guidedMissileType": "Sidewinder",
        "requireLockonToFire": "1",
        "maxSteeringAccel": "10000",
        "projectileSpeed": "4000",
        "projectileSpeedUp": "0",
        "projectileSpeedRelativeUp": "0",
        "projectileSpeedForward": "0",
        "projectileTakeParentVel": "0",
        "projectileActivateDist": "0",
        "projectileLifetime": "7",
        "timeToAccelerate": "0",
        "projectileCurvature": "0",
        "destabilizeDistance": "400",
        "destabilizationCurvatureMax": "7",
        "destabilizationRateTime": "0.4",
        "projIgnitionDelay": "0",
        "fuseTime": "0",
        "projImpactExplode": "1",
        "airburstWeapon": "0",
    },
    "XM25": {
        "base_ref": "gl_hk416_mp / m32_mp",
        "weaponType": "projectile",
        "weaponClass": "grenade",
        "guidedMissileType": "None",
        "requireLockonToFire": "0",
        "maxSteeringAccel": "3000",
        "projectileSpeed": "2500",
        "projectileSpeedUp": "10",
        "projectileSpeedRelativeUp": "0",
        "projectileSpeedForward": "0",
        "projectileTakeParentVel": "0",
        "projectileActivateDist": "175",
        "projectileLifetime": "30",
        "timeToAccelerate": "0",
        "projectileCurvature": "0",
        "destabilizeDistance": "2000",
        "destabilizationCurvatureMax": "3",
        "destabilizationRateTime": "0.4",
        "projIgnitionDelay": "0",
        "fuseTime": "0",
        "projImpactExplode": "1",
        "airburstWeapon": "0",
    },
    "M320": {
        "base_ref": "gl_hk416_mp",
        "weaponType": "projectile",
        "weaponClass": "grenade",
        "guidedMissileType": "None",
        "requireLockonToFire": "0",
        "maxSteeringAccel": "3000",
        "projectileSpeed": "2400",
        "projectileSpeedUp": "10",
        "projectileSpeedRelativeUp": "0",
        "projectileSpeedForward": "0",
        "projectileTakeParentVel": "0",
        "projectileActivateDist": "330",
        "projectileLifetime": "30",
        "timeToAccelerate": "0",
        "projectileCurvature": "0",
        "destabilizeDistance": "750",
        "destabilizationCurvatureMax": "5",
        "destabilizationRateTime": "0.4",
        "projIgnitionDelay": "0",
        "fuseTime": "0",
        "projImpactExplode": "1",
        "airburstWeapon": "0",
    },
}


def parse_weapon(path):
    with open(path, "r", encoding="latin1") as f:
        parts = f.read().split("\\")
    return {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def main():
    bo2_sample = parse_weapon(os.path.join(BO2_DIR, "usrpg_mp"))
    bo2_gl_sample = parse_weapon(os.path.join(BO2_DIR, "gl_hk416_mp"))
    valid_bo2_keys = set(bo2_sample.keys()) & set(bo2_gl_sample.keys())

    # Validate every suggested field key exists in BO2 weapon text
    for k in CHECK_KEYS:
        assert k in valid_bo2_keys, f"Invalid BO2 key: {k}"
    print(f"Verified all {len(CHECK_KEYS)} BO2 keys exist in vanilla BO2 weapon files (total keys={len(bo2_sample)}).")

    print("\n=== Launch Angle & Drop Kinematics ===")
    for label, fname in MW3_WEAPONS:
        d = parse_weapon(os.path.join(MW3_DIR, fname))
        spd = float(d["projectileSpeed"])
        up = float(d["projectileSpeedUp"])
        ddist = float(d["destabilizeDistance"])
        dmax = float(d["destabilizationCurvatureMax"])
        drate = float(d["destabilizationRateTime"])
        act = float(d["projectileActivateDist"])

        bo2_angle = math.degrees(math.atan2(up, spd))
        bo2_vmag = math.hypot(spd, up)
        destab_ms = (ddist / spd) * 1000.0 if spd > 0 else 0.0

        print(f"\n[{label} ({fname})]")
        print(f"  MW3 class={d['weaponClass']}, guided={d['guidedMissileType']}, reqLock={d['requireLockonToFire']}")
        used_note = "used in MW3 grenade" if d["weaponClass"] == "grenade" else "ignored in MW3 rocketlauncher"
        print(f"  speed={spd:.0f} u/s ({spd*UNIT_TO_M:.2f} m/s), speedUp={up:.0f} ({used_note})")
        print(f"  If BO2 keeps speedUp={up:.0f} in G_FireRocket/GL: pitch=+{bo2_angle:.2f} deg, |v|={bo2_vmag:.1f} u/s")
        print(f"  Destabilize: dist={ddist:.0f} u ({ddist*UNIT_TO_M:.2f} m), delay={destab_ms:.1f} ms, maxRate={dmax:.1f} deg/s, period={drate:.2f} s")
        print(f"  ActivateDist={act:.0f} u ({act*UNIT_TO_M:.2f} m)")

        # Gravity drop table for parabolic flight (g=800)
        for dist_m in (20, 40, 60):
            dist_u = dist_m / UNIT_TO_M
            t = dist_u / spd
            drop_u = 0.5 * GRAVITY_BO2 * t * t
            print(f"  Parabolic drop @ {dist_m}m ({dist_u:.0f} u): t={t:.3f} s, drop={drop_u:.1f} u ({drop_u*UNIT_TO_M:.2f} m)")

    print("\n=== Recommended BO2 Fields Diff vs MW3 Source ===")
    for label, fname in MW3_WEAPONS:
        src = parse_weapon(os.path.join(MW3_DIR, fname))
        rec = RECOMMENDED_BO2[label]
        diffs = []
        for k in CHECK_KEYS:
            sv = src.get(k, "<none>")
            rv = rec[k]
            if sv != rv:
                diffs.append(f"{k}: MW3={sv} -> BO2={rv}")
        print(f"{label:8s} (ref {rec['base_ref']}): " + (", ".join(diffs) if diffs else "identical"))


if __name__ == "__main__":
    main()
