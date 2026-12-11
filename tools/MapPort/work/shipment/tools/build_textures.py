#!/usr/bin/env python3
"""Convert GrayWolf MW3 Shipment materials and albedo images to BO2 (T6) format."""

from collections import Counter
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WORK_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, ".."))
MAPPORT_DIR = os.path.normpath(os.path.join(WORK_DIR, "..", ".."))
sys.path.insert(0, os.path.dirname(MAPPORT_DIR))
import paths

MATERIALS_JSON = os.path.join(WORK_DIR, "gw", "mw3", "maps", "mp_shipment.materials.json")
TEMPLATES_DIR = os.path.join(WORK_DIR, "templates")
BUILD_DIR = os.path.join(WORK_DIR, "build")
ZONE_RAW_DIR = os.path.join(BUILD_DIR, "zone_raw", "mp_shipment")
OUT_MATERIALS_DIR = os.path.join(ZONE_RAW_DIR, "materials", "shp")
OUT_IMAGES_DIR = os.path.join(ZONE_RAW_DIR, "images")
SCRATCH_TMP_DIR = os.path.join(WORK_DIR, "scratch", "textures_tmp")

IMAGE_CONVERTER = os.path.join(MAPPORT_DIR, "tools", "OAT_BSP_2.0", "ImageConverter.exe")
IW5_MAIN_GLOB = os.path.normpath(os.path.join(paths.MW3_GAME, "main", "iw_*.iwd"))
IW5_USERMAP_IWD = os.path.normpath(os.path.join(paths.MW3_GAME, "storage", "iw5", "usermaps", "mp_shipment", "mp_shipment.iwd"))

TEMPLATE_NAMES = ("opaque", "alphatest", "decal_blend", "decal_multiply", "decal_add")

GLB_TYPE_BY_CLASS = {
    "opaque": "lit_opaque",
    "alphatest": "lit_opaque",
    "decal_blend": "lit_transparent",
    "decal_multiply": "emissive_transparent",
    "decal_add": "emissive_transparent",
}

SURFACE_RULES = (
    ("glass", ("glass", "window")),
    ("cloth", ("cloth", "flag")),
    ("grass", ("grass", "pine", "tree", "canopy")),
    ("asphalt", ("asphalt",)),
    ("brick", ("brick", "cinderblock")),
    ("concrete", ("concrete", "plaster", "stone")),
    ("dirt", ("dirt", "gravel", "sand")),
    ("wood", ("wood", "pallet", "crate", "cardboard", "pinewood", "bark")),
    ("plastic", ("plastic", "styroform", "trashbag", "outhouse", "rubber", "tire")),
    (
        "metal",
        (
            "metal",
            "cargocontainer",
            "corrugated",
            "chainlink",
            "barrel",
            "dumpster",
            "shoppingcart",
            "i_beam",
            "steel",
            "chrome",
            "tanker_truck",
            "truck_cab",
            "truck_trailer",
            "delivery_truck",
            "vehicle_truck",
            "airconditioner",
            "electric_box",
            "tower",
            "crane",
            "streetlight",
            "water_tank",
            "bike",
            "stinger",
            "folding_chair",
            "folding_table",
        ),
    ),
)


def guess_surface(name: str) -> str:
    low = name.lower()
    for surface, tokens in SURFACE_RULES:
        if any(tok in low for tok in tokens):
            return surface
    return "default"


def classify_material(mat: dict) -> tuple[str, str]:
    """Return (class_name, skip_reason)."""
    alpha = (mat.get("alpha") or "").lower()
    techset = (mat.get("techset") or "").lower()

    if "sky" in techset:
        return "skip", f"skybox techset ({techset})"
    if "ocean" in techset:
        return "skip", f"ocean techset ({techset})"
    if "shadowcaster" in techset:
        return "skip", f"shadowcaster techset ({techset})"

    if "unlit_multiply" in techset:
        return "decal_multiply", ""
    if "unlit_add" in techset:
        return "decal_add", ""
    if alpha == "blend" or "_b0" in techset:
        return "decal_blend", ""
    if alpha == "cutout" and ("_t0" in techset or "ambient_t0" in techset or "flag_t0" in techset):
        return "alphatest", ""
    if alpha == "opaque" or "unlit_replace" in techset:
        return "opaque", ""

    return "skip", f"unhandled alpha/techset ({alpha}/{techset})"


def sanitize_image_name(stem: str, used: dict[str, str]) -> str:
    base = "shp_" + re.sub(r"[^a-z0-9_]", "_", stem.lower())
    key = stem.lower()
    if key in used:
        return used[key]
    candidate = base
    idx = 2
    existing = set(used.values())
    while candidate in existing:
        candidate = f"{base}_{idx}"
        idx += 1
    used[key] = candidate
    return candidate


def build_iwi_index() -> dict[str, tuple[str, str]]:
    """Index images/<name>.iwi across MW3 iw_*.iwd and shipment usermap iwd."""
    archives = sorted(glob.glob(IW5_MAIN_GLOB))
    if os.path.isfile(IW5_USERMAP_IWD):
        archives.append(IW5_USERMAP_IWD)
    index: dict[str, tuple[str, str]] = {}
    for archive in archives:
        with zipfile.ZipFile(archive, "r") as zf:
            for info in zf.infolist():
                norm = info.filename.replace("\\", "/").lower()
                if norm.startswith("images/") and norm.endswith(".iwi"):
                    stem = norm[len("images/") : -len(".iwi")]
                    index[stem] = (archive, info.filename)
    return index


def run_converter_files(opts: list[str], files: list[str], batch_size: int = 64) -> None:
    for i in range(0, len(files), batch_size):
        batch = files[i : i + batch_size]
        res = subprocess.run(
            [IMAGE_CONVERTER, "--no-color", *opts, *batch],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(
                f"ImageConverter failed ({' '.join(opts)}): rc={res.returncode}\n{res.stdout}\n{res.stderr}"
            )


def load_templates() -> dict[str, dict]:
    templates = {}
    for name in TEMPLATE_NAMES:
        path = os.path.join(TEMPLATES_DIR, f"{name}.json")
        with open(path, "r", encoding="utf-8") as f:
            templates[name] = json.load(f)
    return templates


def make_material_doc(template: dict, color_image: str) -> dict:
    doc = copy.deepcopy(template)
    for tex in doc.get("textures", []):
        if tex.get("name") == "colorMap":
            tex["image"] = color_image
        elif tex.get("name") == "normalMap":
            tex["image"] = "$identitynormalmap"
    return doc


def main() -> int:
    with open(MATERIALS_JSON, "r", encoding="utf-8") as f:
        gw_data = json.load(f)
    materials = gw_data["materials"]
    templates = load_templates()
    iwi_index = build_iwi_index()

    # Clean output and temp directories for a deterministic rebuild from scratch.
    shutil.rmtree(BUILD_DIR, ignore_errors=True)
    shutil.rmtree(SCRATCH_TMP_DIR, ignore_errors=True)
    os.makedirs(OUT_MATERIALS_DIR, exist_ok=True)
    os.makedirs(OUT_IMAGES_DIR, exist_ok=True)
    os.makedirs(SCRATCH_TMP_DIR, exist_ok=True)

    material_map: dict[str, dict] = {}
    used_image_names: dict[str, str] = {}
    # Maps sanitized output image name -> original IW5 stem
    images_to_convert: dict[str, str] = {}
    counts: Counter[str] = Counter()

    for mat in materials:
        gw_name = mat["name"]
        cls, reason = classify_material(mat)
        surface = guess_surface(gw_name)
        counts[cls] += 1

        if cls == "skip":
            material_map[gw_name] = {
                "class": "skip",
                "glb_type": "skip",
                "surface": surface,
                "reason": reason,
            }
            continue

        albedo_path = (mat.get("albedo") or {}).get("path") or ""
        if not albedo_path:
            raise RuntimeError(f"Material {gw_name} has no albedo path")
        albedo_stem = os.path.splitext(os.path.basename(albedo_path))[0]
        sanitized = sanitize_image_name(albedo_stem, used_image_names)
        images_to_convert[sanitized] = albedo_stem

        t6_name = f"shp/{gw_name}"
        material_map[gw_name] = {
            "class": cls,
            "glb_type": GLB_TYPE_BY_CLASS[cls],
            "t6": t6_name,
            "color_image": sanitized,
            "surface": surface,
        }

        mat_doc = make_material_doc(templates[cls], sanitized)
        out_mat_path = os.path.join(OUT_MATERIALS_DIR, f"{gw_name}.json")
        with open(out_mat_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(mat_doc, f, indent=4)
            f.write("\n")

    # Extract IW5 IWIs into scratch temp dir under sanitized names.
    extracted_iwis: list[str] = []
    archive_handles: dict[str, zipfile.ZipFile] = {}
    try:
        for sanitized, orig_stem in sorted(images_to_convert.items()):
            key = orig_stem.lower()
            if key not in iwi_index:
                raise RuntimeError(f"Missing IW5 image in archives: {orig_stem}.iwi")
            archive_path, member_name = iwi_index[key]
            zf = archive_handles.get(archive_path)
            if zf is None:
                zf = zipfile.ZipFile(archive_path, "r")
                archive_handles[archive_path] = zf
            tmp_iwi = os.path.join(SCRATCH_TMP_DIR, f"{sanitized}.iwi")
            with open(tmp_iwi, "wb") as out_f:
                out_f.write(zf.read(member_name))
            extracted_iwis.append(tmp_iwi)
    finally:
        for zf in archive_handles.values():
            zf.close()

    # Step 1: IW5 IWI -> DDS
    run_converter_files(["--iw5"], extracted_iwis)

    dds_files: list[str] = []
    failures: list[str] = []
    for sanitized in sorted(images_to_convert):
        tmp_iwi = os.path.join(SCRATCH_TMP_DIR, f"{sanitized}.iwi")
        tmp_dds = os.path.join(SCRATCH_TMP_DIR, f"{sanitized}.dds")
        if os.path.isfile(tmp_iwi):
            os.remove(tmp_iwi)
        if not os.path.isfile(tmp_dds):
            failures.append(f"{sanitized}: missing DDS after --iw5")
        else:
            dds_files.append(tmp_dds)

    # Step 2: DDS -> T6 IWI
    if dds_files:
        run_converter_files(["--t6"], dds_files)

    written_images: list[str] = []
    for sanitized in sorted(images_to_convert):
        tmp_iwi = os.path.join(SCRATCH_TMP_DIR, f"{sanitized}.iwi")
        if not os.path.isfile(tmp_iwi):
            failures.append(f"{sanitized}: missing T6 IWI after --t6")
            continue
        with open(tmp_iwi, "rb") as f:
            hdr = f.read(4)
        if hdr[:3] != b"IWi" or hdr[3] != 27:
            failures.append(f"{sanitized}: invalid T6 header {hdr!r}")
            continue
        dst_iwi = os.path.join(OUT_IMAGES_DIR, f"{sanitized}.iwi")
        shutil.copyfile(tmp_iwi, dst_iwi)
        written_images.append(f"{sanitized}.iwi")

    with open(os.path.join(BUILD_DIR, "material_map.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(material_map, f, indent=4, sort_keys=True)
        f.write("\n")

    with open(os.path.join(BUILD_DIR, "iwd_images.txt"), "w", encoding="utf-8", newline="\n") as f:
        for img_fn in written_images:
            f.write(img_fn + "\n")

    kept = sum(v for k, v in counts.items() if k != "skip")
    summary_parts = [f"{k}={counts.get(k, 0)}" for k in (*TEMPLATE_NAMES, "skip")]
    print(
        f"Summary: total={len(materials)}, kept={kept}, "
        + ", ".join(summary_parts)
        + f", images={len(written_images)}, failures={len(failures)}"
    )
    if failures:
        for err in failures:
            print(f"FAILURE: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
