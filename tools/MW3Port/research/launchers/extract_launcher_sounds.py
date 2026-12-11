#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract missing launcher wavs from localized_common_mp.ff and main/iw_12.iwd into 素材/iw5/sound/_launchers/,
and print exact metadata (alias, zone, wav, rate, ch, duration, vol_min/max, pitch_min/max)."""
import bisect
import os
import re
import struct
import sys
import wave
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

sys.path.insert(0, os.path.join(paths.IW5, "_meta"))
import iw5_wav_extract

MW3_DIR = os.path.normpath(paths.MW3_GAME)
LOC_MP = os.path.join(MW3_DIR, r"zone\chinese\localized_common_mp.ff")
IWD_12 = os.path.join(MW3_DIR, r"main\iw_12.iwd")
COMMON_CACHE = os.path.join(paths.TOOLS, "MW3Port", "work", "_mw3_common_dec.bin")
DOME_FF = os.path.join(MW3_DIR, r"zone\chinese\mp_dome.ff")
OUT_DIR = os.path.join(paths.IW5, "sound", "_launchers")
SOUND_DIR = os.path.join(paths.IW5, "sound")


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
    raise ValueError(f"Unknown magic {magic!r}")


def get_alias_vol_pitch(raw, alias_name):
    pat = b"\xff\xff\xff\xff\xff\xff\xff\xff"
    b = alias_name.encode("latin-1") + b"\x00"
    pos = 0
    while True:
        p = raw.find(b, pos)
        if p < 0:
            return None
        if p >= 12 and raw[p - 12 : p - 4] == pat:
            cnt = struct.unpack_from("<I", raw, p - 4)[0]
            if 1 <= cnt <= 64:
                arr = p + len(b)
                out = []
                for k in range(cnt):
                    f = struct.unpack_from("<28f", raw, arr + k * 0x70)
                    out.append((f[7], f[8], f[10], f[11]))
                return out
        pos = p + 1


def wav_info_disk(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        rate = w.getframerate()
        nframes = w.getnframes()
        sw = w.getsampwidth()
        return rate, sw * 8, ch, nframes / rate


def main():
    loc_raw = load_ff(LOC_MP)
    c_raw = open(COMMON_CACHE, "rb").read()
    dome_raw = load_ff(DOME_FF)

    ls_loc = {e["name"].lower(): e for e in iw5_wav_extract.find_entries(loc_raw)}

    # Check what LoadedSounds exist between 0x00500000 and 0x01000000 in loc_raw (for _boom and _low)
    print("=== LoadedSounds in loc_mp 0x00500000..0x01000000 ===")
    for e in iw5_wav_extract.find_entries(loc_raw):
        if 0x00500000 <= e["data_off"] <= 0x01000000:
            dur = (e["nsamples"] / e["ch"]) / e["rate"]
            print(f"  @0x{e['data_off']:08x} {e['name']:48s} {e['rate']}Hz {e['ch']}ch {dur:.3f}s")

    # Target LoadedSounds to extract from localized_common_mp.ff
    extract_from_loc = [
        # Javelin / Stinger fire & dist
        "weapons/javelin/weap_javelin_fire_v1.wav",
        "weapons/javelin/weap_javelin_fire_dist_v1.wav",
        # Javelin / Stinger / SMAW ignition & dist
        "weapons/javelin/weap_javelin_ignition_v1.wav",
        "weapons/javelin/weap_javelin_ignition_dist_v1.wav",
        # Javelin / SMAW missile cone loops
        "weapons/javelin/move_05_proj_loop1_stereo.wav",
        "weapons/javelin/weap_rpg_loop_trail2_stereo.wav",
        # Javelin / Stinger foley
        "foley/wpfoly_javelin_reload_lift_v1.wav",
        "foley/wpfoly_javelin_reload_tube_v1.wav",
        "foley/wpfoly_javelin_pickup_lift_v1.wav",
        "foley/wpfoly_javelin_pickup_removecap_v1.wav",
        "foley/wpfoly_stinger_pickup_lift_v1.wav",
        "foley/wpfoly_stinger_pickup_open_v1.wav",
        # Javelin / Stinger armor destroy explosion layers
        "explosions/exp_metal_armor_veh02.wav",
        "explosions/exp_metal_armor_veh03.wav",
        "explosions/exp_metal_armor_veh08.wav",
        "explosions/exp_metal_armor_detail01.wav",
        "explosions/exp_metal_armor_detail02.wav",
    ]

    print("\n=== Extracting from localized_common_mp.ff ===")
    for rel in extract_from_loc:
        e = ls_loc.get(rel.lower())
        if not e:
            print(f"  [ERROR] Missing in loc_mp: {rel}")
            continue
        pcm = loc_raw[e["data_off"] : e["data_off"] + e["data_len"]]
        out_path = os.path.join(OUT_DIR, *rel.split("/"))
        iw5_wav_extract.write_wav(out_path, pcm, e["rate"], e["bits"], e["ch"])
        rate, bits, ch, dur = wav_info_disk(out_path)
        print(f"  [OK] {rel:48s} {rate}Hz {bits}bit {ch}ch {dur:.3f}s ({len(pcm)} B)")

    # Streamed explosion wavs from main/iw_12.iwd
    streamed_iwd = [
        ("sound/Explosions/mrk_building_big_explod_1b.wav", "explosions/mrk_building_big_explod_1b.wav"),
        ("sound/Explosions/mrk_building_big_explod_2b.wav", "explosions/mrk_building_big_explod_2b.wav"),
        ("sound/Explosions/mrk_building_big_explod_3b.wav", "explosions/mrk_building_big_explod_3b.wav"),
    ]
    print("\n=== Extracting streamed wavs from main/iw_12.iwd ===")
    with zipfile.ZipFile(IWD_12) as z:
        for src_name, dst_rel in streamed_iwd:
            data = z.read(src_name)
            out_path = os.path.join(OUT_DIR, *dst_rel.split("/"))
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as f:
                f.write(data)
            rate, bits, ch, dur = wav_info_disk(out_path)
            print(f"  [OK] {dst_rel:48s} {rate}Hz {bits}bit {ch}ch {dur:.3f}s ({len(data)} B)")

    # Print exact snd_alias_t vol_min/max & pitch_min/max for all relevant aliases
    print("\n=== Alias vol/pitch metadata ===")
    queries = [
        ("common.ff", c_raw, [
            "weap_smaw_fire_plr", "weap_smaw_fire_npc", "weap_smaw_lift_plr", "weap_smaw_chamber_plr",
            "weap_smaw_raise_plr", "weap_smaw_drop_plr",
            "weap_rpg_lift_plr", "weap_rpg_insert_plr", "weap_rpg_twist_plr", "weap_rpg_raise_plr", "weap_rpg_drop_plr",
            "weap_xm25_fire_plr", "weap_xm25_lift_plr", "weap_xm25_clipout_plr", "weap_xm25_clipin_plr", "weap_xm25_hit_plr", "weap_xm25_chamber_plr",
            "weap_m320_fire_plr", "weap_m320_lift_plr", "weap_m320_chamber_open_plr", "weap_m320_eject_plr", "weap_m320_load_plr", "weap_m320_chamber_close_plr",
            "weap_at4_fire_plr",
        ]),
        ("localized_common_mp.ff", loc_raw, [
            "javelin_fire_plr", "javelin_fire_npc", "javelin_ignition",
            "stinger_fire_plr", "stinger_fire_npc", "stinger_ignition",
            "move_javelin_proj_loop1", "move_javelin_proj_loop2", "move_javelin_proj_loop_flame",
            "exp_javelin_armor_destroy", "exp_stinger_armor_destroy",
            "weap_javelin_lift_plr", "weap_javelin_tube_plr", "weap_javelin_first_lift_plr", "weap_javelin_first_cap_plr",
            "weap_javelin_raise_plr", "weap_javelin_drop_plr",
            "weap_stinger_lift_plr", "weap_stinger_open_plr",
            "weap_rpg_fire_npc", "weap_xm25_fire_npc", "weap_m320_fire_npc", "weap_at4_fire_npc", "weap_at4_fire_plr",
        ]),
        ("mp_dome.ff", dome_raw, [
            "weap_rpg_fire_plr", "weap_rpg_loop",
        ]),
    ]
    for zname, raw, names in queries:
        print(f"-- {zname} --")
        for nm in names:
            vp = get_alias_vol_pitch(raw, nm)
            print(f"  {nm:32s}: {vp}")

    # Also check existing disk wav specs for SMAW/RPG/M320/XM25
    print("\n=== Existing disk wav specs in 素材/iw5/sound/ ===")
    existing = [
        "weapons/smaw/weap_smaw_slst_1.wav",
        "weapons/smaw/weap_smaw_slmn_1.wav",
        "weapons/rpg7/weap_rpg7_slst_1.wav",
        "weapons/rpg7/weap_rpg_slmn_2.wav",
        "weapons/rpg7/weap_rpg7loop_sl_1.wav",
        "weapons/rpg7/weap_rpg_trail_loop_flamehiss2.wav",
        "weapons/rpg7/weap_rpg_trail_loop_whippigwhistle3.wav",
        "weapons/m320/weap_m320_slst_1.wav",
        "weapons/m320/weap_m320_slmn_1.wav",
        "weapons/xm25/weap_xm25_slst_1.wav",
        "weapons/xm25/weap_xm25_slmn_1.wav",
        "foley/wpfoly_at4_raise_v1.wav",
        "foley/wpfoly_at4_drop_v1.wav",
    ]
    for rel in existing:
        p = os.path.join(SOUND_DIR, *rel.split("/"))
        rate, bits, ch, dur = wav_info_disk(p)
        print(f"  {rel:48s} {rate}Hz {bits}bit {ch}ch {dur:.3f}s")


if __name__ == "__main__":
    main()
