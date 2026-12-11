"""Patch T6Requiem's MP guest engine so the 'image' asset pool is doubled (5376 -> 10752).

1. DB_Init()::s_grow (va 0x11f0c38, read-only PT_LOAD where va == file offset) is a
   15-entry table of (XAssetType, factor). Entry 4 is (30, 2) and does nothing in MP
   (no such pool). It becomes (8 = image, 2). DB_Init then allocates a new, larger
   pool with operator new[] and stores it in DB_XAssetPool[8].
2. v1 stopped there and every streamed image went missing (user test 2026-11-12:
   UI blank / flat colour, log "ERROR: image ... is missing" x2741): the IPak image
   streaming code does not use DB_XAssetPool but the static g_GfxImagePool through
   the GOT slot 0x1955df8, with the count hard-coded. So, in
   IPak_CompareImageOffsets, IPak_CompareImagePartHashes, IPak_BuildAdjacencyInfo and
   IPak_InvalidateImages every "adrp xN, GOT page; ldr wN, [xN, #0xdf8]" becomes
   "adrp xN, page(DB_XAssetPool[8]); ldr wN, [xN, #off]" (same pool layout: 4-byte
   free head + 80-byte GfxImage entries; unpatched it would read the same pointer),
   BuildAdjacencyInfo's loop count 0x1500 -> 0x2a00 and InvalidateImages' 0x380
   (x6 unrolled) -> 0x700. The adjacency list in g_fileBuf holds 0x11500 int16
   entries (one per streamed image part, 1 part per GfxImage) - enough for 10752.

3. (v3, 2026-11-14) material pool 4992 -> 9984. s_grow entry 14 (physpreset x2, useless) becomes
   (6 = material, 2). Two more things have to follow, same lesson as the PC PoolExpand patch:
   - rgp.sortedMaterials is a static float-sized hazard: rgp is 20736 bytes, sortedMaterials[4992]
     at +0, dirty byte at +0x4e00, count at +0x4e04. DB_GetAllXAssetOfType (0x9653c4) does not
     bound-check, so >4992 materials write over the rest of rgp. Draw surfaces only index it with
     (sortedIndex & 0xfff), so only the first 4096 entries are ever read. Material_Sort (0xb15a14)
     is replaced by code in a dead function (bdPooledStorage___preUpload, 0x241620, Demonware upload
     that never runs offline): malloc 9984*4, collect + sort there, copy min(count,4992) entries to
     rgp, store that count at rgp+0x4e04, free.
   - ghidra_check_material_pool (0x69eff8, debug free-list validator called by DB_AllocMaterial and
     DB_AddXAsset) walks the static g_MaterialPool: neutered with an immediate ret.

usage:  python -I patch_guest.py <T6Requiem.apk or t6mp_guest.elf> <output.elf>
Phone: launcher Settings > Environment variables
  T6_GUEST_ELF_MP=/storage/emulated/0/cod9/t6mp_guest_img2x.elf
Only for APK v2.3.0-beta (guest sha256 checked below); other builds are refused.
"""
import hashlib
import struct
import sys
import zipfile

ORIG_SHA256 = "9df79c3f2ccd93d20ed6a16014546f23db4a0ef0575d60b82d9a07a5b7ebf3b4"
S_GROW = 0x11f0c38
ENTRY = 4
OLD = (30, 2)
NEW = (8, 2)          # XASSET_TYPE_IMAGE, x2
EXPECT_TABLE = (31, 4, 25, 2, 28, 2, 29, 2, 30, 2, 5, 2, 4, 2, 7, 2, 33, 2, 34, 2, 42, 2, 24, 2, 48, 2, 41, 2, 1, 2)

GOT_IMAGEPOOL = 0x1955df8          # GOT slot holding &g_GfxImagePool
POOL_SLOT = 0x1bad9e0 + 8 * 4      # &DB_XAssetPool[8]
# (function va, size) - all code that reads the static image pool
FUNCS = {
    "IPak_CompareImageOffsets": (0x7c382c, 368),
    "IPak_CompareImagePartHashes": (0x7c399c, 392),
    "IPak_BuildAdjacencyInfo": (0xbc3e04, 3276),
    "IPak_InvalidateImages": (0xbc4ce8, 1216),
}
EXPECT_SITES = 22
# (va, old insn, new insn): mov w0,#0x1500 -> #0x2a00 ; mov w0,#0x380 -> #0x700
S_GROW_PHYS = 14                    # (1, 2) physpreset -> (6, 2) material
CHECK_FN = 0x69eff8
MATSORT = 0xb15a14
CAVE, CAVE_END = 0x241620, 0x241adc
A_MALLOC, A_FREE, A_MEMCPY = 0x1185bd4, 0x1185bf4, 0x1187f74
A_GETALL, A_SORTINT = 0x9653c4, 0x812a00
GOT_RGP = 0x1954000 + 0xb0
MOVS = [(0xbc3e9c, 0x5282a000, 0x52854000), (0xbc4d40, 0x52807000, 0x5280e000)]


def load(src):
    if src.lower().endswith(".apk"):
        with zipfile.ZipFile(src) as z:
            return z.read("assets/guest/t6mp_guest.elf")
    with open(src, "rb") as f:
        return f.read()


def adrp(rd, pc, target):
    imm = ((target & ~0xfff) - (pc & ~0xfff)) >> 12
    imm &= (1 << 21) - 1
    return 0x90000000 | ((imm & 3) << 29) | ((imm >> 2) << 5) | rd


def adrp_target(w, pc):
    imm = (((w >> 5) & 0x7ffff) << 2) | ((w >> 29) & 3)
    if imm & (1 << 20):
        imm -= 1 << 21
    return ((pc & ~0xfff) + (imm << 12)) & 0xffffffff


def ldr_w(rt, rn, off):
    assert off % 4 == 0 and off < 0x4000
    return 0xb9400000 | ((off // 4) << 10) | (rn << 5) | rt


def bl(pc, target):
    return 0x94000000 | (((target - pc) >> 2) & 0x3ffffff)


def b(pc, target):
    return 0x14000000 | (((target - pc) >> 2) & 0x3ffffff)


def movw(rd, imm):
    assert imm < 0x10000
    return 0x52800000 | (imm << 5) | rd


def movr(rd, rm):
    return 0x2a0003e0 | (rm << 16) | rd


def material_sort_code(base):
    """machine code of the replacement Material_Sort, placed at 'base'"""
    code = []
    pc = lambda: base + 4 * len(code)
    code += [0xa9bd7bfd, 0x910003fd, 0xa90153f3]          # stp x29,x30,[sp,-0x30]!; mov x29,sp; stp x19,x20,[sp,0x10]
    code += [movw(0, 9984 * 4)]
    code += [bl(pc(), A_MALLOC)]
    code += [movr(19, 0), movw(2, 9984), movr(1, 19), movw(0, 6)]
    code += [bl(pc(), A_GETALL)]
    code += [movr(20, 0), movr(0, 19), movr(1, 20)]
    code += [bl(pc(), A_SORTINT)]
    code += [movw(2, 4992)]
    code += [0x6b00001f | (2 << 16) | (20 << 5)]           # cmp w20,w2
    code += [0x1a800000 | (2 << 16) | (9 << 12) | (20 << 5) | 20]   # csel w20,w20,w2,ls
    code += [0x531e0000 | (29 << 10) | (20 << 5) | 2]      # lsl w2,w20,#2
    code += [adrp(0, pc(), GOT_RGP), ldr_w(0, 0, GOT_RGP & 0xfff)]
    code += [movr(1, 19)]
    code += [bl(pc(), A_MEMCPY)]
    code += [adrp(0, pc(), GOT_RGP), ldr_w(0, 0, GOT_RGP & 0xfff)]
    code += [0x91400000 | (4 << 10)]                       # add x0,x0,#4,lsl 12
    code += [0xb9000000 | ((0xe04 // 4) << 10) | 20]       # str w20,[x0,#0xe04]
    code += [movr(0, 19)]
    code += [bl(pc(), A_FREE)]
    code += [0xa94153f3, 0xa8c37bfd, 0xd65f03c0]           # ldp x19,x20; ldp x29,x30,[sp],0x30; ret
    return code


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data = bytearray(load(sys.argv[1]))
    sha = hashlib.sha256(data).hexdigest()
    if sha != ORIG_SHA256:
        sys.exit("unexpected guest build (sha256 %s); this patch is only for %s" % (sha, ORIG_SHA256))
    # code segment: va == file offset (first PT_LOAD at 0)
    table = struct.unpack_from("<30I", data, S_GROW)
    if table != EXPECT_TABLE:
        sys.exit("s_grow table not where expected: %r" % (table,))
    off = S_GROW + ENTRY * 8
    assert struct.unpack_from("<2I", data, off) == OLD
    struct.pack_into("<2I", data, off, *NEW)
    print("s_grow[%d] %r -> %r at 0x%x" % (ENTRY, OLD, NEW, off))

    sites = 0
    for name, (va, size) in FUNCS.items():
        n = 0
        for pc in range(va, va + size - 4, 4):
            w, = struct.unpack_from("<I", data, pc)
            if (w & 0x9f000000) != 0x90000000 or adrp_target(w, pc) != (GOT_IMAGEPOOL & ~0xfff):
                continue
            rd = w & 31
            w2, = struct.unpack_from("<I", data, pc + 4)
            if w2 != ldr_w(rd, rd, GOT_IMAGEPOOL & 0xfff):
                sys.exit("%s: adrp at 0x%x not followed by ldr of the image pool GOT slot" % (name, pc))
            struct.pack_into("<2I", data, pc, adrp(rd, pc, POOL_SLOT), ldr_w(rd, rd, POOL_SLOT & 0xfff))
            n += 1
        print("%-28s %2d image pool loads -> DB_XAssetPool[8]" % (name, n))
        sites += n
    if sites != EXPECT_SITES:
        sys.exit("expected %d sites, found %d" % (EXPECT_SITES, sites))
    for va, old, new in MOVS:
        w, = struct.unpack_from("<I", data, va)
        if w != old:
            sys.exit("unexpected instruction at 0x%x: %08x" % (va, w))
        struct.pack_into("<I", data, va, new)
        print("0x%x  mov w0,#0x%x -> #0x%x" % (va, (old >> 5) & 0xffff, (new >> 5) & 0xffff))

    # --- v3: material pool ---
    off = S_GROW + S_GROW_PHYS * 8
    assert struct.unpack_from("<2I", data, off) == (1, 2)
    struct.pack_into("<2I", data, off, 6, 2)
    print("s_grow[%d] (1, 2) -> (6, 2) at 0x%x" % (S_GROW_PHYS, off))
    w, = struct.unpack_from("<I", data, CHECK_FN)
    if w != 0xa9b97bfd:                       # stp x29,x30,[sp,#-0x70]!
        sys.exit("ghidra_check_material_pool prologue unexpected: %08x" % w)
    struct.pack_into("<I", data, CHECK_FN, 0xd65f03c0)
    print("0x%x ghidra_check_material_pool -> ret" % CHECK_FN)
    w, = struct.unpack_from("<I", data, MATSORT)
    if w != 0xa9bf7bfd:                       # stp x29,x30,[sp,#-0x10]!
        sys.exit("Material_Sort prologue unexpected: %08x" % w)
    if any(data[CAVE:CAVE_END]) is False:
        pass
    code = material_sort_code(CAVE)
    if CAVE + 4 * len(code) > CAVE_END:
        sys.exit("code cave too small")
    w, = struct.unpack_from("<I", data, CAVE)
    if w != 0xa9b37bfd:                       # stp x29,x30,[sp,#-0xd0]!  (bdPooledStorage___preUpload)
        sys.exit("code cave function unexpected: %08x" % w)
    for i in range(CAVE, CAVE_END, 4):        # fill the dead function: brk, then the code
        struct.pack_into("<I", data, i, 0xd4207d00)
    struct.pack_into("<%dI" % len(code), data, CAVE, *code)
    struct.pack_into("<I", data, MATSORT, b(MATSORT, CAVE))
    print("Material_Sort -> cave 0x%x (%d insns, 9984 entries, copies <=4992 to rgp)" % (CAVE, len(code)))

    with open(sys.argv[2], "wb") as f:
        f.write(data)
    print("output %s  %d bytes  sha256 %s" % (sys.argv[2], len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
