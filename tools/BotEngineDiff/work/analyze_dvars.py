import os
import sys
import idapro

# Open the copied database only
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
print("Opening:", DB_PATH)
idapro.open_database(DB_PATH, True)

import ida_bytes
import ida_funcs
import ida_name
import ida_search
import ida_segment
import idautils
import idc
import ida_hexrays

print("Hex-Rays ready:", ida_hexrays.init_hexrays_plugin())

DVARS = [
    "bot_MinDeathTime",
    "bot_MaxDeathTime",
    "bot_MinFireTime",
    "bot_MaxFireTime",
    "bot_PitchUp",
    "bot_PitchDown",
    "bot_Fov",
    "bot_MinAdsTime",
    "bot_MaxAdsTime",
    "bot_MinCrouchTime",
    "bot_MaxCrouchTime",
    "bot_TargetLeadBias",
    "bot_MinReactionTime",
    "bot_MaxReactionTime",
    "bot_StrafeChance",
    "bot_MinStrafeTime",
    "bot_MaxStrafeTime",
    "bot_AllowGrenades",
    "bot_MinGrenadeTime",
    "bot_MaxGrenadeTime",
    "bot_MeleeDist",
    "bot_YawSpeed",
    "bot_SprintDistance",
]

# Build string map from idautils.Strings
strs = {}
for s in idautils.Strings():
    val = str(s)
    if val.startswith("bot_") or "bot_" in val:
        strs.setdefault(val, []).append(s.ea)

print("Found bot_ strings count:", len(strs))
for name in DVARS:
    eas = strs.get(name, [])
    print(f"STRING {name}: {[hex(x) for x in eas]}")
    for ea in eas:
        for xref in idautils.XrefsTo(ea):
            fn = ida_funcs.get_func(xref.frm)
            fn_name = ida_name.get_name(fn.start_ea) if fn else "NOFUNC"
            fn_ea = hex(fn.start_ea) if fn else "N/A"
            print(f"   xref from {hex(xref.frm)} in {fn_name} ({fn_ea}) disasm={idc.GetDisasm(xref.frm)}")

idapro.close_database(False)
