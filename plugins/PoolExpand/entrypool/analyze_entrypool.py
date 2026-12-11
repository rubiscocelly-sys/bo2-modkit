#!/usr/bin/env python3
"""Read-only static analysis of XAssetEntry pool (0x14342E0) and db_hashTable (0x131D740)
in games/t6mp.exe using pefile + capstone.
"""
import struct
import pefile
import capstone

EXE_PATH = r"games\t6mp.exe"

XASSET_ENTRY_BASE = 0x014342E0
XASSET_ENTRY_SIZE = 16
XASSET_ENTRY_COUNT = 38400  # 0x9600 (slot 0 reserved as NULL; 1..38399 usable)
XASSET_ENTRY_END = XASSET_ENTRY_BASE + XASSET_ENTRY_COUNT * XASSET_ENTRY_SIZE  # 0x014CA2E0
XASSET_LAST_ENTRY = XASSET_ENTRY_END - XASSET_ENTRY_SIZE  # 0x014CA2D0

DB_HASHTABLE_BASE = 0x0131D740
DB_HASHTABLE_BUCKETS = 38400  # 0x9600 uint16_t entries
DB_HASHTABLE_BYTES = DB_HASHTABLE_BUCKETS * 2  # 0x12C00

G_FREE_HEAD = 0x012EAB34
G_ENTRY_COUNT = 0x01805CB0
G_ENTRY_PEAK = 0x01805CB4
G_ASSET_COUNT = 0x01805CAC

FUNC_INFO = {
    0x00479C40: "DB_FindXAssetHeader",
    0x004DCE80: "DB_EnumXAssets_WithTimeout",
    0x004F3F70: "DB_IsXAssetDefault",
    0x005BC550: "DB_EnumXAssets_FastFile",
    0x005CE170: "DB_ClearAssetInUseFlags",
    0x005EB580: "DB_EnumXAssets",
    0x0068BA80: "DB_GetAllXAssetOfType",
    0x007FD3D0: "DB_InitPools",
    0x007FD4B0: "DB_AllocXAssetEntry",
    0x007FD5B0: "DB_FindXAssetEntry",
    0x007FD620: "DB_CreateDefaultEntry",
    0x007FD710: "DB_ReleaseXAssets",
    0x007FD770: "DB_UnloadXAssetsMemoryForZone",
    0x007FD8C0: "DB_LinkXAssetEntry",
    0x007FDD10: "DB_TouchXAsset",
    0x007FE4D0: "DB_UnloadXZone",
    0x007FE790: "DB_FreeAllXAssetEntries",
    0x007FE910: "DB_FreeUnusedXAssets",
}


def main():
    pe = pefile.PE(EXE_PATH, fast_load=True)
    ib = pe.OPTIONAL_HEADER.ImageBase
    with open(EXE_PATH, "rb") as f:
        data = f.read()

    text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
    t_off = text_sec.PointerToRawData
    t_end = t_off + text_sec.SizeOfRawData
    t_va = ib + text_sec.VirtualAddress
    mv = memoryview(data)[t_off:t_end]

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True

    def va2off(va):
        return pe.get_offset_from_rva(va - ib)

    def find_func_start(va):
        off = va2off(va)
        cur = off
        while cur > t_off + 2:
            if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
                return ib + pe.get_rva_from_offset(cur)
            cur -= 1
        return max(t_va, va - 0x80)

    def locate_insn(raw_va):
        start = find_func_start(raw_va)
        if raw_va - start > 0x2000:
            start = max(t_va, raw_va - 0x80)
        off = va2off(start)
        for ins in md.disasm(data[off:va2off(raw_va) + 16], start):
            if ins.address <= raw_va < ins.address + ins.size:
                return start, ins
        return start, None

    def scan_exact_range(lo, hi):
        hits = []
        seen_ins = set()
        for i in range(0, len(mv) - 3):
            v = struct.unpack_from("<I", mv, i)[0]
            if lo <= v <= hi:
                raw_va = t_va + i
                func_va, ins = locate_insn(raw_va)
                if not ins or ins.address in seen_ins:
                    continue
                for op in ins.operands:
                    ov = None
                    if op.type == capstone.x86.X86_OP_IMM:
                        ov = op.imm & 0xFFFFFFFF
                    elif op.type == capstone.x86.X86_OP_MEM and op.mem.disp != 0:
                        ov = op.mem.disp & 0xFFFFFFFF
                    if ov is not None and ov == v:
                        seen_ins.add(ins.address)
                        # verify raw_va is indeed the 4-byte imm/disp inside ins
                        assert ins.address <= raw_va <= ins.address + ins.size - 4
                        hits.append((func_va, ins, raw_va, v))
                        break
        return hits

    print(f"Target: {EXE_PATH} (ImageBase=0x{ib:08X}, size={len(data)})")
    print(f".text VA=0x{t_va:08X}..0x{t_va + text_sec.SizeOfRawData:08X}")

    # 1. XAssetEntry references + capacity 0x95FF0
    entry_hits = scan_exact_range(XASSET_ENTRY_BASE, XASSET_ENTRY_END + 0x10)
    cap_hits = scan_exact_range(0x95FF0, 0x96000)

    all_patches = []
    for func_va, ins, patch_va, val in entry_hits:
        if val == XASSET_ENTRY_BASE:
            kind = "new_base"
        elif val == XASSET_ENTRY_BASE + 0x0C:
            kind = "new_base + 0x0C"
        elif val == XASSET_ENTRY_BASE + 0x10:
            kind = "new_base + 0x10"
        elif val == XASSET_LAST_ENTRY:
            kind = "new_base + (N - 1) * 16"
        else:
            kind = f"OTHER(0x{val:08X})"
        all_patches.append((func_va, ins, patch_va, val, kind))

    for func_va, ins, patch_va, val in cap_hits:
        all_patches.append((func_va, ins, patch_va, val, "(N - 1) * 16"))

    all_patches.sort(key=lambda x: x[1].address)

    print(f"\n=== XAssetEntry Patch Sites ({len(all_patches)} total) ===")
    for idx, (func_va, ins, patch_va, val, kind) in enumerate(all_patches, 1):
        fn = FUNC_INFO.get(func_va, f"sub_{func_va:08X}")
        off_in_insn = patch_va - ins.address
        print(f"{idx:2d}. insn=0x{ins.address:08X} patch_va=0x{patch_va:08X} (+{off_in_insn}) "
              f"orig=0x{val:08X} -> {kind:24s} | {fn:28s} | {ins.bytes.hex():20s} {ins.mnemonic} {ins.op_str}")

    # 2. db_hashTable references
    hash_hits = scan_exact_range(DB_HASHTABLE_BASE, DB_HASHTABLE_BASE + DB_HASHTABLE_BYTES - 1)
    print(f"\n=== db_hashTable (0x{DB_HASHTABLE_BASE:08X}) References ({len(hash_hits)} total) ===")
    for idx, (func_va, ins, patch_va, val) in enumerate(hash_hits, 1):
        fn = FUNC_INFO.get(func_va, f"sub_{func_va:08X}")
        print(f"{idx:2d}. insn=0x{ins.address:08X} | {fn:28s} | {ins.bytes.hex():20s} {ins.mnemonic} {ins.op_str}")

    # 3. 0x12C00 and 0x9600 and 0x1B4E81B5
    sz_hits = scan_exact_range(DB_HASHTABLE_BYTES, DB_HASHTABLE_BYTES)
    print(f"\n=== 0x12C00 (76800) References ({len(sz_hits)} total) ===")
    for func_va, ins, patch_va, val in sz_hits:
        fn = FUNC_INFO.get(func_va, f"sub_{func_va:08X}")
        print(f"  0x{ins.address:08X} ({fn}): {ins.mnemonic} {ins.op_str}")

    c_hits = scan_exact_range(XASSET_ENTRY_COUNT, XASSET_ENTRY_COUNT)
    print(f"\n=== 0x9600 (38400) References ({len(c_hits)} total) ===")
    for func_va, ins, patch_va, val in c_hits:
        fn = FUNC_INFO.get(func_va, f"sub_{func_va:08X}")
        print(f"  0x{ins.address:08X} ({fn}): {ins.mnemonic} {ins.op_str}")

    # 4. Free list head & counters
    for gva, gname in [(G_FREE_HEAD, "g_freeXAssetEntryHead"), (G_ENTRY_COUNT, "g_entryCount"), (G_ENTRY_PEAK, "g_entryPeak")]:
        ghits = scan_exact_range(gva, gva)
        print(f"\n=== {gname} (0x{gva:08X}): {len(ghits)} refs ===")
        for func_va, ins, patch_va, val in ghits:
            fn = FUNC_INFO.get(func_va, f"sub_{func_va:08X}")
            print(f"  0x{ins.address:08X} ({fn}): {ins.mnemonic} {ins.op_str}")


if __name__ == "__main__":
    main()
