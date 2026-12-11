import os
import struct
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, idautils, idc

# Verify exact float constants in sub_6943D0 and exact instruction bytes at all 6 active read sites
float_addrs = [
    ("bot_Fov_def", 0xBFD5BC),
    ("bot_Fov_max", 0xC191F8),
    ("bot_SprintDistance_def", 0xBEA7A8),
    ("bot_MeleeDist_def", 0xC2B338),
    ("bot_YawSpeed_def", 0xC25A04),
    ("bot_YawSpeed_max", 0xC6C564),
    ("bot_YawSpeedAds_def", 0xC07334),
    ("bot_PitchUp_def", 0xBDA1C0),
    ("bot_PitchUp_min", 0xBD8A90),
    ("bot_PitchDown_def", 0xC35024),
    ("bot_PitchDown_max", 0xC12844),
    ("bot_StrafeChance_def", 0xC498D4), # wait let's check exact addr for strafechance
]

for lbl, ea in float_addrs:
    raw = ida_bytes.get_bytes(ea, 4)
    val = struct.unpack("<f", raw)[0]
    print(f"  {lbl:25s} (0x{ea:08X}) = {val}")

# Verify exact instruction sequences at the 5 hookable read sites (+ bot_Fov)
print("\n=== Detailed disassembly around active read sites ===")
ranges = [
    ("bot_Fov (sub_56EF00)", 0x0056EF19, 0x0056EF90),
    ("bot_FireTime (sub_56EF00)", 0x0056F138, 0x0056F17C),
    ("bot_AllowGrenades (sub_54D190)", 0x0054D1BC, 0x0054D1E2),
    ("bot_SprintDistance (sub_669430)", 0x00669742, 0x00669772),
    ("bot_YawSpeed (sub_81F4A0)", 0x0081F52A, 0x0081F560),
]
for title, start, end in ranges:
    print(f"\n--- {title} ---")
    ea = start
    while ea < end:
        sz = idc.get_item_size(ea)
        bs = ida_bytes.get_bytes(ea, sz).hex(" ")
        print(f"  0x{ea:08X} ({sz}B) [{bs:24s}]: {idc.GetDisasm(ea)}")
        ea += sz

# Also check Dvar_GetFloat(0x004645D0), Dvar_GetInt(0x0044DFC0), Dvar_GetBool(0x006226F0) prologues
for name, ea in [("Dvar_GetInt", 0x0044DFC0), ("Dvar_GetFloat", 0x004645D0), ("Dvar_GetBool", 0x006226F0)]:
    print(f"\n--- {name} @ 0x{ea:08X} ---")
    cur = ea
    for _ in range(8):
        sz = idc.get_item_size(cur)
        bs = ida_bytes.get_bytes(cur, sz).hex(" ")
        print(f"  0x{cur:08X} ({sz}B) [{bs:24s}]: {idc.GetDisasm(cur)}")
        cur += sz

idapro.close_database(False)
