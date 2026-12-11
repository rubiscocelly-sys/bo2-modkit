import os
import json
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes
import ida_funcs
import ida_name
import idautils
import idc
import ida_hexrays
import ida_ua

ida_hexrays.init_hexrays_plugin()
out_dir = os.path.dirname(__file__)

# All 23 target dvars + related bot dvars
DVAR_GLOBALS = {
    # 23 requested
    "bot_MinDeathTime":    (0x021C46A4, "int", True),
    "bot_MaxDeathTime":    (0x021C46A8, "int", True),
    "bot_MinFireTime":     (0x021C4688, "int", True),
    "bot_MaxFireTime":     (0x021C4690, "int", True),
    "bot_PitchUp":         (0x021C46E0, "float", True),
    "bot_PitchDown":       (0x021C46C8, "float", True),
    "bot_Fov":             (0x021C469C, "float", True),
    "bot_MinAdsTime":      (0x021C46C4, "int", True),
    "bot_MaxAdsTime":      (0x021C46A0, "int", True),
    "bot_MinCrouchTime":   (0x021C46EC, "int", True),
    "bot_MaxCrouchTime":   (0x021C4708, "int", True),
    "bot_TargetLeadBias":  (0x021C467C, "int", True),
    "bot_MinReactionTime": (0x021C46CC, "int", True),
    "bot_MaxReactionTime": (0x021C4704, "int", True),
    "bot_StrafeChance":    (0x021C4700, "float", True),
    "bot_MinStrafeTime":   (0x021C46B4, "int", True),
    "bot_MaxStrafeTime":   (0x021C46D0, "int", True),
    "bot_AllowGrenades":   (0x021C46BC, "bool", True),
    "bot_MinGrenadeTime":  (0x021C46F4, "int", True),
    "bot_MaxGrenadeTime":  (0x021C46F0, "int", True),
    "bot_MeleeDist":       (0x021C46D4, "float", True),
    "bot_YawSpeed":        (0x021C468C, "float", True),
    "bot_SprintDistance":  (0x021C46F8, "float", True),
    # Related extra bot dvars
    "bot_YawSpeedAds":     (0x021C46AC, "float", False),
    "bot_PitchSpeed":      (0x021C4694, "float", False),
    "bot_PitchSpeedAds":   (0x021C4678, "float", False),
    "bot_MinPitchTime":    (0x021C46B8, "int", False),
    "bot_MaxPitchTime":    (0x021C4680, "int", False),
    "bot_GoalRadius":      (0x021C46E8, "float", False),
    "bot_CloseDistance":   (0x021C46FC, "float", False),
    "bot_CrouchDistance":  (0x021C46C0, "float", False),
    "bot_difficulty":      (0x021C46D8, "int", False),
}

results = {}
funcs_to_decompile = set()

for name, (ea, dtype, is_req) in DVAR_GLOBALS.items():
    xrefs = []
    for x in idautils.XrefsTo(ea):
        frm = x.frm
        fn = ida_funcs.get_func(frm)
        fn_ea = fn.start_ea if fn else None
        fn_name = ida_name.get_name(fn_ea) if fn_ea else "NOFUNC"
        insn_bytes = ida_bytes.get_bytes(frm, idc.get_item_size(frm))
        bhex = insn_bytes.hex(" ") if insn_bytes else ""
        dis = idc.GetDisasm(frm)
        # Also get next 3 instructions for context
        ctx = []
        cur = frm
        for _ in range(4):
            sz = idc.get_item_size(cur)
            ib = ida_bytes.get_bytes(cur, sz)
            ctx.append(f"{cur:08X} [{ib.hex(' ') if ib else ''}]: {idc.GetDisasm(cur)}")
            cur += sz
        xrefs.append({
            "frm": f"0x{frm:08X}",
            "func_ea": f"0x{fn_ea:08X}" if fn_ea else None,
            "func_name": fn_name,
            "disasm": dis,
            "bytes": bhex,
            "context": ctx,
            "is_reg": (fn_ea == 0x6943D0),
        })
        if fn_ea and fn_ea != 0x6943D0:
            funcs_to_decompile.add(fn_ea)
    results[name] = {
        "global_ea": f"0x{ea:08X}",
        "type": dtype,
        "requested": is_req,
        "xref_count": len(xrefs),
        "xrefs": xrefs,
    }

with open(os.path.join(out_dir, "dvar_xrefs.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print("Total unique non-reg functions referencing these dvars:", len(funcs_to_decompile))
for fea in sorted(funcs_to_decompile):
    print(f"  0x{fea:08X} {ida_name.get_name(fea)}")

# Decompile each function
dec_dir = os.path.join(out_dir, "decompiled")
os.makedirs(dec_dir, exist_ok=True)
for fea in sorted(funcs_to_decompile):
    try:
        cfunc = ida_hexrays.decompile(fea)
        fname = f"sub_{fea:08X}.c"
        with open(os.path.join(dec_dir, fname), "w", encoding="utf-8") as f:
            f.write(str(cfunc))
    except Exception as e:
        print(f"Failed to decompile 0x{fea:08X}: {e}")

# Also decompile Dvar_RegisterInt/Float/Bool to confirm dvar_t layout
for fea, label in [(0x5F24E0, "Dvar_RegisterInt"), (0x4445C0, "Dvar_RegisterFloat"), (0x4E0170, "Dvar_RegisterBool")]:
    try:
        cfunc = ida_hexrays.decompile(fea)
        with open(os.path.join(dec_dir, f"{label}_{fea:08X}.c"), "w", encoding="utf-8") as f:
            f.write(str(cfunc))
    except Exception as e:
        print(f"Failed {label}: {e}")

idapro.close_database(False)
