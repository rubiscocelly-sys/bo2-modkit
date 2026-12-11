import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)
import idautils, ida_funcs, ida_name, idc

terms = ["reaction", "deathtime", "firetime", "adstime", "crouchtime", "strafetime", "strafechance",
         "leadbias", "meleedist", "pitchup", "pitchdown", "grenadetime", "yawspeed", "fov", "sprintdist"]

for s in idautils.Strings():
    sl = str(s).lower()
    if any(t in sl for t in terms):
        xrefs = list(idautils.XrefsTo(s.ea))
        xstr = ", ".join(f"{x.frm:08X}({ida_name.get_name(ida_funcs.get_func(x.frm).start_ea) if ida_funcs.get_func(x.frm) else '?'})" for x in xrefs)
        print(f"0x{s.ea:08X}: {str(s)!r} -> [{xstr}]")

idapro.close_database(False)
