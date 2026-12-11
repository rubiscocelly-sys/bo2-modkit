#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Archive helper from round 1: trace secondary/nested aliases and search all chinese/*.ff for orphan alias anchors."""
import bisect
import glob
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

MW3_DIR = os.path.normpath(paths.MW3_GAME)
COMMON_CACHE = os.path.join(paths.TOOLS, "MW3Port", "work", "_mw3_common_dec.bin")

ALIAS_HDR_RE = re.compile(
    rb"\xff\xff\xff\xff\xff\xff\xff\xff([\x01-\x40])\x00\x00\x00([A-Za-z0-9_]{2,80})\x00"
)
WAV_RE = re.compile(rb"[A-Za-z0-9_\-/\.]+\.wav\x00")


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


def index_anchors(raw):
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


def main():
    c_raw = open(COMMON_CACHE, "rb").read()
    orphans = [
        "weap_at4_raise_first_plr", "weap_at4_raise_plr", "weap_at4_drop_plr",
        "weap_stinger_drop_plr", "projectile_bounce",
        "weap_m79_first_lift_plr", "weap_m79_putaway_plr", "weap_m79_lift_plr",
        "weap_m79_open_plr", "weap_m79_clipout_plr", "weap_m79_clipin_plr", "weap_m79_chamber_plr",
    ]
    for p in sorted(glob.glob(os.path.join(MW3_DIR, r"zone\chinese\*.ff"))):
        bn = os.path.basename(p)
        if bn.endswith("_load.ff") or os.path.getsize(p) < 50000:
            continue
        raw = c_raw if bn == "common.ff" else load_ff_bytes(p)
        if not raw:
            continue
        for o in orphans:
            b = o.encode("latin-1") + b"\x00"
            idx = raw.find(b)
            if idx >= 12 and raw[idx - 12 : idx - 4] == b"\xff\xff\xff\xff\xff\xff\xff\xff":
                print(f"ANCHOR {o} in {bn}")


if __name__ == "__main__":
    main()
