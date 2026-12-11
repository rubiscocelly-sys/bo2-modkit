#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect exact binary details of Javelin, Stinger, RPG, SMAW, XM25, M320, AT4 audio aliases
across localized_common_mp.ff, common_survival.ff, mp_*.ff, and iw_*.iwd."""
import bisect
import glob
import os
import re
import struct
import sys
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

sys.path.insert(0, os.path.join(paths.IW5, "_meta"))
import iw5_wav_extract

MW3_DIR = os.path.normpath(paths.MW3_GAME)
COMMON_CACHE = os.path.join(paths.TOOLS, "MW3Port", "work", "_mw3_common_dec.bin")
SOUND_DIR = os.path.join(paths.IW5, "sound")

ALIAS_HDR_RE = re.compile(
    rb"\xff\xff\xff\xff\xff\xff\xff\xff([\x01-\x40])\x00\x00\x00([A-Za-z0-9_]{2,80})\x00"
)
WAV_RE = re.compile(rb"[A-Za-z0-9_\-/\.]+\.wav\x00")


def load_ff(path):
    with open(path, "rb") as f:
        d = f.read()
    magic = d[:8]
    if magic == b"IWffu100":
        i = min(x for x in (d.find(b"\x78\xda", 0, 4096), d.find(b"\x78\x9c", 0, 4096)) if x >= 0)
        dec = zlib.decompressobj()
        return dec.decompress(d[i:]) + dec.flush()
    elif magic == b"IWff0100":
        buf = bytearray()
        pos = 0x4015
        while pos < len(d):
            buf += d[pos : pos + 0x200000]
            pos += 0x200000 + 0x2000
        dec = zlib.decompressobj()
        return dec.decompress(bytes(buf)) + dec.flush()
    return None


def index_zone(raw):
    anchors = []
    for m in ALIAS_HDR_RE.finditer(raw):
        cnt = m.group(1)[0]
        p = m.end()
        if p + cnt * 0x70 <= len(raw):
            u0 = struct.unpack_from("<I", raw, p)[0]
            if (u0 >> 28) == 3:
                anchors.append((u0, m.start(), m.group(2).decode("latin-1"), cnt, p))
    anchors.sort(key=lambda x: x[0])
    vptrs = [a[0] for a in anchors]
    by_name = {a[2]: a for a in anchors}
    return anchors, vptrs, by_name


def dump_alias_raw(raw, idx, name):
    anchors, vptrs, by_name = idx
    if name not in by_name:
        return None
    vptr, foff, nm, cnt, p = by_name[name]
    print(f"  [{nm}] vptr=0x{vptr:08x} foff=0x{foff:08x} cnt={cnt}")
    for k in range(cnt):
        u = struct.unpack_from("<28I", raw, p + k * 0x70)
        f = struct.unpack_from("<28f", raw, p + k * 0x70)
        sf = u[5]
        sec = u[2]
        sf_ow = None
        if sf != 0xFFFFFFFF and (sf >> 28) == 3:
            i = bisect.bisect_right(vptrs, sf) - 1
            sf_ow = anchors[i][2] if i >= 0 else f"before_first:0x{sf:08x}"
        sec_ow = None
        if sec != 0xFFFFFFFF and (sec >> 28) == 3:
            i = bisect.bisect_right(vptrs, sec) - 1
            sec_ow = anchors[i][2] if i >= 0 else f"before_first:0x{sec:08x}"
        print(f"    entry#{k}: sf=0x{sf:08x}({sf_ow}) sec=0x{sec:08x}({sec_ow}) vol={f[7]:.3f}..{f[8]:.3f} pitch={f[10]:.3f}..{f[11]:.3f}")
    tail_off = p + cnt * 0x70
    # find next anchor by foff
    next_foffs = [a[1] for a in anchors if a[1] > foff]
    next_foff = min(next_foffs) if next_foffs else len(raw)
    tail = raw[tail_off : min(next_foff, tail_off + 0x400)]
    # Print printable strings and SoundFile patterns in tail
    strs = [(hex(m.start()), m.group().decode("latin-1")) for m in re.finditer(rb"[A-Za-z0-9_/\-\.]{3,80}\x00", tail)]
    sfs = [(hex(m.start()), m.group(1)[0], hex(struct.unpack("<I", m.group(2))[0]), hex(struct.unpack("<I", m.group(3))[0]))
           for m in re.finditer(rb"([\x01\x02])\x01\x00\x00(.{4})(.{4})", tail, re.DOTALL)]
    print(f"    tail strs: {strs[:15]}")
    print(f"    tail sfs : {sfs[:10]}")
    # Also check if there are inline secondary snd_alias_t blocks in tail
    for m in re.finditer(rb"([a-z0-9_]{5,50})\x00", tail):
        s = m.group(1).decode("latin-1")
        if not s.endswith("wav") and s != nm:
            # check if followed by 0x70-byte snd_alias_t?
            after = tail[m.end():m.end()+0x70]
            if len(after) == 0x70:
                u2 = struct.unpack_from("<28I", after, 0)
                f2 = struct.unpack_from("<28f", after, 0)
                if 0.0 <= f2[7] <= 2.0 and 0.0 <= f2[8] <= 2.0 and 0.1 <= f2[10] <= 3.0:
                    print(f"    inline_sec '{s}': sf=0x{u2[5]:08x} vol={f2[7]:.3f}..{f2[8]:.3f} pitch={f2[10]:.3f}..{f2[11]:.3f}")


def main():
    c_raw = open(COMMON_CACHE, "rb").read()
    l_raw = load_ff(os.path.join(MW3_DIR, r"zone\chinese\localized_common_mp.ff"))
    s_raw = load_ff(os.path.join(MW3_DIR, r"zone\chinese\common_survival.ff"))
    d_raw = load_ff(os.path.join(MW3_DIR, r"zone\chinese\mp_dome.ff"))

    c_idx = index_zone(c_raw)
    l_idx = index_zone(l_raw)
    s_idx = index_zone(s_raw)
    d_idx = index_zone(d_raw)

    print("=== 1. RPG fire & loop aliases across all mp_*.ff ===")
    mp_ffs = sorted(glob.glob(os.path.join(MW3_DIR, r"zone\chinese\mp_*.ff")))
    for p in mp_ffs:
        bn = os.path.basename(p)
        if bn.endswith("_load.ff"):
            continue
        raw = d_raw if bn == "mp_dome.ff" else load_ff(p)
        hits = []
        for al in ["weap_rpg_fire_plr", "weap_rpg_fire_npc", "weap_rpg_loop"]:
            b = al.encode() + b"\x00"
            has_anchor = False
            has_str = (b in raw)
            pos = 0
            while True:
                i = raw.find(b, pos)
                if i < 0: break
                if i >= 12 and raw[i-12:i-4] == b"\xff\xff\xff\xff\xff\xff\xff\xff":
                    has_anchor = True
                    break
                pos = i + 1
            hits.append(f"{al}:{'ANCHOR' if has_anchor else ('str' if has_str else '-')}")
        print(f"  {bn:22s} -> {' | '.join(hits)}")

    print("\n=== 2. Dump RPG aliases in localized_common_mp.ff, common_survival.ff, mp_dome.ff ===")
    for zn, raw, idx in [("localized_common_mp.ff", l_raw, l_idx), ("common_survival.ff", s_raw, s_idx), ("mp_dome.ff", d_raw, d_idx)]:
        print(f"-- {zn} --")
        for al in ["weap_rpg_fire_npc", "weap_rpg_fire_plr", "weap_rpg_loop", "weap_at4_fire_npc", "weap_at4_fire_plr"]:
            dump_alias_raw(raw, idx, al)

    print("\n=== 3. Dump Javelin & Stinger aliases in localized_common_mp.ff ===")
    for al in [
        "javelin_fire_npc", "javelin_fire_plr", "javelin_ignition",
        "stinger_fire_npc", "stinger_fire_plr", "stinger_ignition",
        "move_javelin_proj_loop1", "move_javelin_proj_loop2", "move_javelin_proj_loop_flame",
        "exp_javelin_armor_destroy", "cobra_helicopter_crash_close",
        "exp_stinger_armor_destroy",
        "weap_javelin_lift_plr", "weap_javelin_tube_plr", "weap_javelin_first_lift_plr", "weap_javelin_first_cap_plr",
        "weap_javelin_raise_plr", "weap_javelin_drop_plr",
        "weap_stinger_lift_plr", "weap_stinger_open_plr",
    ]:
        dump_alias_raw(l_raw, l_idx, al)

    print("\n=== 4. Check LoadedSound entries in localized_common_mp.ff for javelin/stinger/flame/explosions ===")
    ls_l = iw5_wav_extract.find_entries(l_raw)
    for e in ls_l:
        nl = e["name"].lower()
        if any(k in nl for k in ("javelin", "stinger", "rpg", "armor", "mrk_building", "cobra")):
            dur = (e["nsamples"] / e["ch"]) / e["rate"]
            print(f"  loc_mp LS: {e['name']:54s} {e['rate']}Hz {e['ch']}ch {dur:.3f}s ({e['data_len']}B)")

    print("\n=== 5. Check IWDs for explosions/javelin/stinger/rpg ===")
    for p in sorted(glob.glob(os.path.join(MW3_DIR, "main", "*.iwd"))):
        bn = os.path.basename(p)
        with zipfile.ZipFile(p) as z:
            for info in z.infolist():
                fl = info.filename.lower()
                if fl.startswith("sound/") and any(k in fl for k in ("javelin", "stinger", "mrk_building_big_explod", "exp_metal_armor")):
                    print(f"  {bn}: {info.filename} ({info.file_size} B)")


if __name__ == "__main__":
    main()
