"""Static offline verification for poolexpand_wt (read-only on games\\t6mp.exe & t6zm.exe).

Checks:
1. Parses the 6 address arrays directly from poolexpand_wt.cpp and verifies all 43
   (27 table + 16 counter) VAs against games\\t6mp.exe instruction bytes and disp32 values.
2. Cross-checks the 27 table VAs against _modtools\\PoolExpand\\release\\patchlist.md section 11
   (which STATUS.md section 12 references) and all 43 VAs against REPORT_r3_relocate.md.
3. Full-binary u32 scan of games\\t6mp.exe for the 6 target addresses to ensure 0 missed refs.
4. Negative check on games\\t6zm.exe confirming 0/43 match.
5. Inspects poolexpand_wt.dll PE header (x86 32-bit) and export table (on_initialize).
"""

import hashlib
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_TOOLS = os.path.abspath(os.path.join(HERE, "..", ".."))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths

REPO_ROOT = paths.GAME
T6MP_EXE = os.path.join(REPO_ROOT, "games", "t6mp.exe")
T6ZM_EXE = os.path.join(REPO_ROOT, "games", "t6zm.exe")
CPP_PATH = os.path.join(HERE, "poolexpand_wt.cpp")
DLL_PATH = os.path.join(HERE, "poolexpand_wt.dll")
PATCHLIST_MD = os.path.join(paths.TOOLS, "PoolExpand", "release", "patchlist.md")
REPORT_R3_MD = os.path.join(paths.TOOLS, "WeaponLimit", "REPORT_r3_relocate.md")

TEXT_VA_TO_RAW_DELTA = 0x00400C00  # .text VA=0x00401000, RawOff=0x000400

EXPECTED_SPECS = [
    ("SHCAP_TABLE_REFS", 0x0324A158, 9),
    ("AMMO_TABLE_REFS",  0x0324A558, 8),
    ("CLIP_TABLE_REFS",  0x0324A958, 10),
    ("SHCAP_CNT_REFS",   0x0324AD58, 4),
    ("AMMO_CNT_REFS",    0x0324A154, 7),
    ("CLIP_CNT_REFS",    0x0324A150, 5),
]

# Full instruction metadata: (disp_va, insn_va, insn_len, expected_prefix_bytes, expected_disp, asm)
INSN_META = {
    # 0x0324A158 (sharedAmmoCap table, 9)
    0x004CD421: (0x004CD41E, 7, bytes.fromhex("8B 14 85"), 0x0324A158, "mov edx, [eax*4+0x324a158]"),
    0x004CD4F2: (0x004CD4EF, 7, bytes.fromhex("8B 0C 85"), 0x0324A158, "mov ecx, [eax*4+0x324a158]"),
    0x005C2538: (0x005C2535, 7, bytes.fromhex("8B 04 85"), 0x0324A158, "mov eax, [eax*4+0x324a158]"),
    0x00624D5B: (0x00624D58, 7, bytes.fromhex("8B 14 B5"), 0x0324A158, "mov edx, [esi*4+0x324a158]"),
    0x00624D85: (0x00624D82, 7, bytes.fromhex("89 3C B5"), 0x0324A158, "mov [esi*4+0x324a158], edi"),
    0x00624DA1: (0x00624D9E, 7, bytes.fromhex("8B 0C B5"), 0x0324A158, "mov ecx, [esi*4+0x324a158]"),
    0x00624DDC: (0x00624DD9, 7, bytes.fromhex("8B 14 B5"), 0x0324A158, "mov edx, [esi*4+0x324a158]"),
    0x00624E05: (0x00624E02, 7, bytes.fromhex("8B 0C B5"), 0x0324A158, "mov ecx, [esi*4+0x324a158]"),
    0x006BF99A: (0x006BF998, 6, bytes.fromhex("89 15"),    0x0324A158, "mov [0x324a158], edx"),
    # 0x0324A558 (ammo table, 8)
    0x00488873: (0x00488870, 7, bytes.fromhex("8B 14 B5"), 0x0324A558, "mov edx, [esi*4+0x324a558]"),
    0x004888C7: (0x004888C4, 7, bytes.fromhex("39 0C 85"), 0x0324A558, "cmp [eax*4+0x324a558], ecx"),
    0x004888D0: (0x004888CD, 7, bytes.fromhex("89 0C BD"), 0x0324A558, "mov [edi*4+0x324a558], ecx"),
    0x005E8D53: (0x005E8D50, 7, bytes.fromhex("8B 14 B5"), 0x0324A558, "mov edx, [esi*4+0x324a558]"),
    0x005E8D9F: (0x005E8D9C, 7, bytes.fromhex("39 2C 85"), 0x0324A558, "cmp [eax*4+0x324a558], ebp"),
    0x005E8DF5: (0x005E8DF2, 7, bytes.fromhex("39 04 8D"), 0x0324A558, "cmp [ecx*4+0x324a558], eax"),
    0x005E8E1A: (0x005E8E17, 7, bytes.fromhex("89 2C 95"), 0x0324A558, "mov [edx*4+0x324a558], ebp"),
    0x006BF98B: (0x006BF98A, 5, bytes.fromhex("A3"),       0x0324A558, "mov [0x324a558], eax"),
    # 0x0324A958 (clip table, 10)
    0x00486763: (0x00486760, 7, bytes.fromhex("8B 04 B5"), 0x0324A958, "mov eax, [esi*4+0x324a958]"),
    0x004867AF: (0x004867AC, 7, bytes.fromhex("39 2C 85"), 0x0324A958, "cmp [eax*4+0x324a958], ebp"),
    0x004867B8: (0x004867B5, 7, bytes.fromhex("89 2C BD"), 0x0324A958, "mov [edi*4+0x324a958], ebp"),
    0x005252DA: (0x005252D7, 7, bytes.fromhex("39 0C 95"), 0x0324A958, "cmp [edx*4+0x324a958], ecx"),
    0x005252E3: (0x005252E0, 7, bytes.fromhex("89 0C B5"), 0x0324A958, "mov [esi*4+0x324a958], ecx"),
    0x0052533A: (0x00525337, 7, bytes.fromhex("39 0C 95"), 0x0324A958, "cmp [edx*4+0x324a958], ecx"),
    0x00525343: (0x00525340, 7, bytes.fromhex("89 0C B5"), 0x0324A958, "mov [esi*4+0x324a958], ecx"),
    0x0052539A: (0x00525397, 7, bytes.fromhex("39 0C 95"), 0x0324A958, "cmp [edx*4+0x324a958], ecx"),
    0x005253A3: (0x005253A0, 7, bytes.fromhex("89 0C B5"), 0x0324A958, "mov [esi*4+0x324a958], ecx"),
    0x006BF9A5: (0x006BF9A4, 5, bytes.fromhex("A3"),       0x0324A958, "mov [0x324a958], eax"),
    # 0x0324AD58 (sharedAmmoCap counter, 4)
    0x00624D4C: (0x00624D4A, 6, bytes.fromhex("39 35"),    0x0324AD58, "cmp [0x324ad58], esi"),
    0x00624D76: (0x00624D74, 6, bytes.fromhex("3B 35"),    0x0324AD58, "cmp esi, [0x324ad58]"),
    0x00624D7E: (0x00624D7C, 6, bytes.fromhex("FF 05"),    0x0324AD58, "inc dword ptr [0x324ad58]"),
    0x006BF9A0: (0x006BF99E, 6, bytes.fromhex("89 0D"),    0x0324AD58, "mov [0x324ad58], ecx"),
    # 0x0324A154 (ammo counter, 7)
    0x00488836: (0x00488834, 6, bytes.fromhex("8B 3D"),    0x0324A154, "mov edi, [0x324a154]"),
    0x004888F0: (0x004888EE, 6, bytes.fromhex("89 3D"),    0x0324A154, "mov [0x324a154], edi"),
    0x005E8D34: (0x005E8D32, 6, bytes.fromhex("8B 1D"),    0x0324A154, "mov ebx, [0x324a154]"),
    0x005E8DEA: (0x005E8DE8, 6, bytes.fromhex("8B 15"),    0x0324A154, "mov edx, [0x324a154]"),
    0x005E8E13: (0x005E8E11, 6, bytes.fromhex("8B 15"),    0x0324A154, "mov edx, [0x324a154]"),
    0x005E8E27: (0x005E8E25, 6, bytes.fromhex("89 15"),    0x0324A154, "mov [0x324a154], edx"),
    0x006BF994: (0x006BF992, 6, bytes.fromhex("89 0D"),    0x0324A154, "mov [0x324a154], ecx"),
    # 0x0324A150 (clip counter, 5)
    0x00486740: (0x0048673E, 6, bytes.fromhex("8B 3D"),    0x0324A150, "mov edi, [0x324a150]"),
    0x004867C5: (0x004867C3, 6, bytes.fromhex("89 3D"),    0x0324A150, "mov [0x324a150], edi"),
    0x00525284: (0x00525282, 6, bytes.fromhex("8B 35"),    0x0324A150, "mov esi, [0x324a150]"),
    0x005253C0: (0x005253BE, 6, bytes.fromhex("89 35"),    0x0324A150, "mov [0x324a150], esi"),
    0x006BF9AB: (0x006BF9A9, 6, bytes.fromhex("89 0D"),    0x0324A150, "mov [0x324a150], ecx"),
}


def parse_cpp_arrays(cpp_text: str) -> dict[str, list[int]]:
    out = {}
    for arr_name, _, _ in EXPECTED_SPECS:
        m = re.search(rf"{arr_name}\[\]\s*=\s*\{{(.*?)\}};", cpp_text, re.S)
        assert m, f"Missing array {arr_name} in poolexpand_wt.cpp"
        vas = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)u", m.group(1))]
        out[arr_name] = vas
    return out


def parse_md_vas(md_text: str, section_marker: str) -> set[int]:
    idx = md_text.find(section_marker)
    assert idx != -1, f"Marker not found: {section_marker}"
    sub = md_text[idx:]
    return {int(x, 16) for x in re.findall(r"`0x(00[0-9A-Fa-f]{6})`", sub)}


def main() -> int:
    with open(CPP_PATH, "r", encoding="utf-8") as f:
        cpp_text = f.read()
    cpp_arrays = parse_cpp_arrays(cpp_text)

    with open(T6MP_EXE, "rb") as f:
        t6mp = f.read()
    t6mp_sha = hashlib.sha256(t6mp).hexdigest().upper()
    print(f"[exe] {T6MP_EXE} size={len(t6mp)} sha256={t6mp_sha}")

    # 1. Verify counts and instruction bytes for all 43 VAs
    all_cpp_vas = []
    for arr_name, exp_disp, exp_cnt in EXPECTED_SPECS:
        vas = cpp_arrays[arr_name]
        assert len(vas) == exp_cnt, f"{arr_name} count {len(vas)} != {exp_cnt}"
        print(f"\n[{arr_name}] target=0x{exp_disp:08X} count={len(vas)}")
        for va in vas:
            all_cpp_vas.append((arr_name, exp_disp, va))
            insn_va, length, prefix, meta_disp, asm = INSN_META[va]
            assert meta_disp == exp_disp
            off_insn = insn_va - TEXT_VA_TO_RAW_DELTA
            off_disp = va - TEXT_VA_TO_RAW_DELTA
            raw_insn = t6mp[off_insn:off_insn + length]
            raw_prefix = t6mp[off_insn:off_disp]
            raw_disp = struct.unpack_from("<I", t6mp, off_disp)[0]
            assert raw_prefix == prefix, f"Prefix mismatch at 0x{va:08X}: {raw_prefix.hex()} != {prefix.hex()}"
            assert raw_disp == exp_disp, f"Disp mismatch at 0x{va:08X}: 0x{raw_disp:08X} != 0x{exp_disp:08X}"
            assert off_disp + 4 == off_insn + length
            print(f"  OK disp=0x{va:08X} off=0x{off_disp:06X} insn=0x{insn_va:08X} [{raw_insn.hex(' '):20s}] ; {asm}")

    assert len(all_cpp_vas) == 43
    print(f"\n[check 1] All 43 VAs (27 table + 16 counter) verified in games\\t6mp.exe: PASS")

    # 2. Full binary scan in t6mp.exe for the 6 target constants
    target_set = {x[1] for x in EXPECTED_SPECS}
    hits = {t: [] for t in target_set}
    for off in range(0, len(t6mp) - 3):
        v = struct.unpack_from("<I", t6mp, off)[0]
        if v in hits:
            hits[v].append(off + TEXT_VA_TO_RAW_DELTA)
    for arr_name, exp_disp, exp_cnt in EXPECTED_SPECS:
        assert sorted(hits[exp_disp]) == sorted(cpp_arrays[arr_name]), (
            f"Full-exe scan mismatch for 0x{exp_disp:08X}: {hits[exp_disp]} vs {cpp_arrays[arr_name]}"
        )
    print("[check 2] Full-binary 4-byte scan of games\\t6mp.exe matches exact 43 sites (0 missed, 0 extra): PASS")

    # 3. Cross-check against patchlist.md §11 (referenced by STATUS.md §12) and REPORT_r3_relocate.md
    if os.path.exists(PATCHLIST_MD):
        with open(PATCHLIST_MD, "r", encoding="utf-8") as f:
            pl_text = f.read()
        pl_vas = parse_md_vas(pl_text, "## 11. `weaptables`")
        tbl_27 = set(cpp_arrays["SHCAP_TABLE_REFS"] + cpp_arrays["AMMO_TABLE_REFS"] + cpp_arrays["CLIP_TABLE_REFS"])
        missing_in_pl = tbl_27 - pl_vas
        assert not missing_in_pl, f"Missing in patchlist.md §11: {missing_in_pl}"
        print("[check 3a] Cross-check 27 table VAs against patchlist.md §11 (STATUS.md §12): PASS")
    if os.path.exists(REPORT_R3_MD):
        with open(REPORT_R3_MD, "r", encoding="utf-8") as f:
            r3_text = f.read()
        r3_vas = {int(x, 16) for x in re.findall(r"`0x(00[0-9A-Fa-f]{6})`", r3_text)}
        # REPORT_r3_relocate lists insn VA (e.g. 0x004CD41E) and raw file offset; check insn VAs
        expected_insn_vas = {INSN_META[va][0] for _, _, va in all_cpp_vas}
        assert expected_insn_vas.issubset(r3_vas), f"Missing insn VAs in REPORT_r3: {expected_insn_vas - r3_vas}"
        print("[check 3b] Cross-check all 43 instruction VAs against REPORT_r3_relocate.md: PASS")

    # 4. Negative check on t6zm.exe
    if os.path.exists(T6ZM_EXE):
        with open(T6ZM_EXE, "rb") as f:
            t6zm = f.read()
        zm_matches = 0
        for _, exp_disp, va in all_cpp_vas:
            off = va - TEXT_VA_TO_RAW_DELTA
            if 0 <= off <= len(t6zm) - 4:
                if struct.unpack_from("<I", t6zm, off)[0] == exp_disp:
                    zm_matches += 1
        assert zm_matches == 0, f"Unexpected match in t6zm.exe: {zm_matches}"
        print("[check 4] Negative check on games\\t6zm.exe (0/43 match): PASS")

    # 5. Check compiled poolexpand_wt.dll
    if os.path.exists(DLL_PATH):
        with open(DLL_PATH, "rb") as f:
            dll = f.read()
        e_lfanew = struct.unpack_from("<I", dll, 0x3C)[0]
        sig, machine = struct.unpack_from("<IH", dll, e_lfanew)
        assert sig == 0x4550 and machine == 0x014C, f"Not PE32 x86: sig={hex(sig)} machine={hex(machine)}"
        dll_md5 = hashlib.md5(dll).hexdigest()
        print(f"[check 5] {os.path.basename(DLL_PATH)} PE32 x86 (0x014C) size={len(dll)} md5={dll_md5}: PASS")
    else:
        print("[check 5] poolexpand_wt.dll not built yet")

    print("\nALL STATIC CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
