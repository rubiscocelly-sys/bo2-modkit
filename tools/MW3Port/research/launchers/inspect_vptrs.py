#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Archive helper from round 1: inspect LoadedSound PCM tables, virtual pointers (0x3xxxxxxx),
and scan zone/chinese/*.ff for aliases missing from common.ff."""
import glob
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

sys.path.insert(0, os.path.join(paths.IW5, "_meta"))
import iw5_wav_extract

MW3_DIR = os.path.normpath(paths.MW3_GAME)
COMMON_CACHE = os.path.join(paths.TOOLS, "MW3Port", "work", "_mw3_common_dec.bin")
SOUND_DIR = os.path.join(paths.IW5, "sound")


def load_ff_bytes(path):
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


def inspect_zone_around_alias(raw, alias_name):
    pat = b"\xff\xff\xff\xff\xff\xff\xff\xff"
    idx = 0
    hits = []
    target = alias_name.encode("latin-1") + b"\x00"
    while True:
        p = raw.find(target, idx)
        if p < 0:
            break
        if p >= 12 and raw[p - 12 : p - 4] == pat:
            cnt = struct.unpack_from("<I", raw, p - 4)[0]
            if 1 <= cnt <= 64:
                arr_off = p + len(target)
                u = struct.unpack_from("<28I", raw, arr_off)
                f = struct.unpack_from("<28f", raw, arr_off)
                tail = raw[arr_off + cnt * 0x70 : arr_off + cnt * 0x70 + 128]
                hits.append((p - 12, cnt, u, f, tail))
        idx = p + 1
    return hits


def main():
    common_raw = open(COMMON_CACHE, "rb").read()
    loc_raw = load_ff_bytes(os.path.join(MW3_DIR, r"zone\chinese\localized_common_mp.ff"))
    surv_raw = load_ff_bytes(os.path.join(MW3_DIR, r"zone\chinese\common_survival.ff"))

    c_map = {e["name"].lower(): e for e in iw5_wav_extract.find_entries(common_raw)}
    l_map = {e["name"].lower(): e for e in iw5_wav_extract.find_entries(loc_raw)}
    s_map = {e["name"].lower(): e for e in iw5_wav_extract.find_entries(surv_raw)}
    print(f"LoadedSound PCM entries: common.ff={len(c_map)}, localized_common_mp.ff={len(l_map)}, common_survival.ff={len(s_map)}")

    for al in ["drone_at4_fire_npc", "weap_at4_fire_plr", "weap_at4_fire_npc", "javelin_fire_npc", "javelin_fire_plr", "stinger_fire_npc", "stinger_fire_plr", "weap_rpg_fire_npc", "weap_rpg_fire_plr"]:
        print(f"  [{al}] common={len(inspect_zone_around_alias(common_raw, al))} loc_mp={len(inspect_zone_around_alias(loc_raw, al))}")


if __name__ == "__main__":
    main()
