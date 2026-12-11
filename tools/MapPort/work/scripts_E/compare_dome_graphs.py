import json
import math
import pathlib
import re

DOME_ENTS = pathlib.Path("_modtools/MapPort/work/iw5_dome/maps/mp/mp_dome.d3dbsp.ents")
DOME_WPS_JSON = pathlib.Path("_modtools/MapPort/research/E_dome_waypoints.json")


def parse_iw5_ents_nodes(path: pathlib.Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.findall(r"\{([^}]*)\}", text, flags=re.S)
    nodes = []
    for b in blocks:
        kv = {}
        for m in re.finditer(r'(?:"([^"]+)"|(\d+))\s+"([^"]*)"', b):
            k = m.group(1) or m.group(2)
            kv[k] = m.group(3)
        cn = kv.get("classname") or kv.get("1668", "")
        if cn.startswith("node_"):
            org_str = kv.get("origin") or kv.get("1669", "")
            parts = [float(x) for x in org_str.split()]
            if len(parts) == 3:
                nodes.append({
                    "classname": cn,
                    "origin": parts,
                    "targetname": kv.get("targetname") or kv.get("1673"),
                    "target": kv.get("target") or kv.get("1672"),
                })
    return nodes


def dist3(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def main():
    wps_data = json.loads(DOME_WPS_JSON.read_text(encoding="utf-8"))
    wps = wps_data["waypoints"]
    ents_nodes = parse_iw5_ents_nodes(DOME_ENTS)

    print(f"Bot Warfare waypoints: {len(wps)}")
    from collections import Counter
    print(f"Native IW5 node_* entities: {len(ents_nodes)}", dict(Counter(n["classname"] for n in ents_nodes)))

    # Edge statistics in Bot Warfare graph
    directed_edges = sum(len(w["children"]) for w in wps)
    edge_pairs = set()
    one_way = []
    for i, w in enumerate(wps):
        for c in w["children"]:
            edge_pairs.add((i, c))
            if i not in wps[c]["children"]:
                one_way.append((i, c, w["type"], wps[c]["type"]))
    edge_lengths = [dist3(wps[i]["origin"], wps[c]["origin"]) for i, c in edge_pairs]
    print(f"Directed edges: {directed_edges}, one-way edges: {len(one_way)}")
    if one_way:
        print(f"Sample one-way edges: {one_way[:5]}")
    print(f"Edge length min/median/max: {min(edge_lengths):.1f} / {sorted(edge_lengths)[len(edge_lengths)//2]:.1f} / {max(edge_lengths):.1f}")

    # Nearest native node for each Bot Warfare waypoint
    nn_dists = []
    exact_matches = 0
    within_32 = 0
    within_64 = 0
    for w in wps:
        d = min(dist3(w["origin"], n["origin"]) for n in ents_nodes)
        nn_dists.append(d)
        if d < 1.0:
            exact_matches += 1
        if d <= 32.0:
            within_32 += 1
        if d <= 64.0:
            within_64 += 1

    nn_sorted = sorted(nn_dists)
    print(f"WP -> nearest native node_*: min={nn_sorted[0]:.2f}, median={nn_sorted[len(nn_sorted)//2]:.2f}, p90={nn_sorted[int(len(nn_sorted)*0.9)]:.2f}, max={nn_sorted[-1]:.2f}")
    print(f"Matches <1u: {exact_matches}, <=32u: {within_32}, <=64u: {within_64}")

    # Nearest Bot Warfare waypoint for each native node
    rev_dists = [min(dist3(n["origin"], w["origin"]) for w in wps) for n in ents_nodes]
    rev_sorted = sorted(rev_dists)
    print(f"Native node_* -> nearest WP: min={rev_sorted[0]:.2f}, median={rev_sorted[len(rev_sorted)//2]:.2f}, p90={rev_sorted[int(len(rev_sorted)*0.9)]:.2f}, max={rev_sorted[-1]:.2f}")

    # Bounding boxes
    def bbox(pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        return ([min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)])

    print("WP bbox:", bbox([w["origin"] for w in wps]))
    print("Native node_* bbox:", bbox([n["origin"] for n in ents_nodes]))

    # Check native node_* target links
    targeted = [n for n in ents_nodes if n["target"]]
    print(f"Native node_* with target field: {len(targeted)}")


if __name__ == "__main__":
    main()
