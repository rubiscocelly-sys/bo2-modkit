import json
import pathlib
import re
from collections import Counter

BOTWARFARE_DIR = pathlib.Path("_modtools/MapPort/work/botwarfare_iw5")
WPS_DOME = BOTWARFARE_DIR / "scripts/mp/mp_dome/wps_dome.gsc"
OUT_JSON = pathlib.Path("_modtools/MapPort/research/E_dome_waypoints.json")


def scan_all_wps():
    props = Counter()
    types = Counter()
    samples = {}
    for p in sorted((BOTWARFARE_DIR / "scripts/mp").rglob("wps_*.gsc")):
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"waypoints\[\d+\]\.([A-Za-z0-9_]+)", text):
            props[m.group(1)] += 1
        for m in re.finditer(r'waypoints\[\d+\]\.type\s*=\s*"([^"]+)"', text):
            t = m.group(1)
            types[t] += 1
            if t not in samples:
                # capture surrounding block for this waypoint
                start = max(0, m.start() - 200)
                end = min(len(text), m.end() + 200)
                samples[t] = (p.name, text[start:end])
        # also check any non-standard fields like angles/jav_point/etc.
        for m in re.finditer(r"waypoints\[\d+\]\.(?!origin|type|children)([A-Za-z0-9_]+)\s*=\s*([^;]+);", text):
            k = m.group(1)
            if f"field:{k}" not in samples:
                samples[f"field:{k}"] = (p.name, m.group(0))
    print("=== All wps_*.gsc properties ===")
    for k, v in props.most_common():
        print(f"  {k}: {v}")
    print("=== All wps_*.gsc types ===")
    for k, v in types.most_common():
        print(f"  {k}: {v}")
    print("=== Sample extra fields ===")
    for k, v in samples.items():
        if k.startswith("field:"):
            print(f"  {k} ({v[0]}): {v[1]}")


def parse_vec3(expr: str):
    expr = expr.strip()
    m = re.fullmatch(r"\(\s*([+-]?\d+(?:\.\d+)?)\s*,\s*([+-]?\d+(?:\.\d+)?)\s*,\s*([+-]?\d+(?:\.\d+)?)\s*\)", expr)
    if not m:
        raise ValueError(f"Unexpected vec3: {expr}")
    return [float(m.group(1)), float(m.group(2)), float(m.group(3))]


def parse_wps_file(path: pathlib.Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    # Remove /* ... */ comments
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    waypoints = {}

    # Match spawnstruct
    for m in re.finditer(r"waypoints\[(\d+)\]\s*=\s*spawnstruct\(\)\s*;", text):
        idx = int(m.group(1))
        waypoints[idx] = {}

    # Match simple fields: waypoints[i].field = value;
    for m in re.finditer(r"waypoints\[(\d+)\]\.([A-Za-z0-9_]+)\s*=\s*([^;]+);", text):
        idx = int(m.group(1))
        field = m.group(2)
        val = m.group(3).strip()
        wp = waypoints.setdefault(idx, {})
        if field in ("origin", "angles", "jav_point"):
            wp[field] = parse_vec3(val)
        elif field == "type":
            wp[field] = val.strip('"')
        elif field == "children":
            # e.g., [] if empty
            if val == "[]":
                wp["children"] = []
            else:
                raise ValueError(f"Unexpected children assignment: {val}")
        else:
            # Keep any other field parsed cleanly
            if val.startswith('"') and val.endswith('"'):
                wp[field] = val.strip('"')
            else:
                try:
                    wp[field] = int(val)
                except ValueError:
                    try:
                        wp[field] = float(val)
                    except ValueError:
                        wp[field] = val

    # Match indexed fields like waypoints[i].children[j] = k;
    for m in re.finditer(r"waypoints\[(\d+)\]\.children\[(\d+)\]\s*=\s*(\d+)\s*;", text):
        idx = int(m.group(1))
        cidx = int(m.group(2))
        cval = int(m.group(3))
        wp = waypoints.setdefault(idx, {})
        children = wp.setdefault("children", {})
        children[cidx] = cval

    ordered = []
    max_idx = max(waypoints.keys()) if waypoints else -1
    assert set(waypoints.keys()) == set(range(max_idx + 1)), "Non-contiguous waypoint indices!"
    for idx in range(max_idx + 1):
        wp = waypoints[idx]
        if isinstance(wp.get("children"), dict):
            cdict = wp["children"]
            assert set(cdict.keys()) == set(range(len(cdict))), f"Non-contiguous children at {idx}"
            wp["children"] = [cdict[j] for j in range(len(cdict))]
        elif "children" not in wp:
            wp["children"] = []
        ordered.append(wp)
    return ordered


if __name__ == "__main__":
    scan_all_wps()
    dome_wps = parse_wps_file(WPS_DOME)
    dome_types = Counter(wp.get("type") for wp in dome_wps)
    dome_fields = Counter(k for wp in dome_wps for k in wp.keys())
    print("\n=== mp_dome stats ===")
    print("Count:", len(dome_wps))
    print("Fields:", dict(dome_fields))
    print("Types:", dict(dome_types))
    payload = {
        "map": "mp_dome",
        "count": len(dome_wps),
        "waypoints": dome_wps,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size} bytes)")
