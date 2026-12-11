"""Read-only verification helper for Round 2A (t6mp.exe r4047).

Verifies PEVA->file offset mapping, key .rdata strings, attachment/option tables,
and Weapon/WeaponDef cspField_t field offsets without external dependencies.
"""

from pathlib import Path
import struct

BIN_PATH = Path(__file__).resolve().parents[3] / "games" / "t6mp.exe"
IMAGE_BASE = 0x400000


def load_sections(data: bytes):
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    num_sec = struct.unpack_from("<H", data, pe_off + 6)[0]
    opt_sz = struct.unpack_from("<H", data, pe_off + 20)[0]
    sec_off = pe_off + 24 + opt_sz
    secs = []
    for i in range(num_sec):
        s = data[sec_off + i * 40 : sec_off + (i + 1) * 40]
        name = s[:8].rstrip(b"\x00").decode("latin1")
        vsz, va, rsz, ra = struct.unpack_from("<4I", s, 8)
        secs.append((name, IMAGE_BASE + va, max(vsz, rsz), ra))
    return secs


def va_to_off(secs, va: int):
    for _, sva, sz, ra in secs:
        if sva <= va < sva + sz:
            return ra + (va - sva)
    return None


def read_cstr(data: bytes, secs, va: int, limit: int = 120):
    off = va_to_off(secs, va)
    if off is None:
        return None
    raw = data[off : off + limit].split(b"\x00", 1)[0]
    return raw.decode("latin1", errors="replace")


def main():
    data = BIN_PATH.read_bytes()
    secs = load_sections(data)

    print("[1] Float constant 0x00C25A04:")
    print(f"    0x00C25A04 = {struct.unpack_from('<f', data, va_to_off(secs, 0x00C25A04))[0]}")

    print("[2] Key .rdata strings:")
    str_vas = [
        0x00BF1A10,
        0x00BE5420,
        0x00C36F50,
        0x00C096DC,
        0x00C179B8,
        0x00BF81C0,
        0x00C3BEF8,
        0x00BCFBA8,
        0x00BE0A14,
        0x00C04ABC,
        0x00C1D52C,
        0x00C397E0,
        0x00C23870,
    ]
    for va in str_vas:
        print(f"    0x{va:08X}: {read_cstr(data, secs, va)!r}")

    print("[3] Selected WeaponVariantDef/WeaponDef cspField_t entries (0x0104D8BC..0x0104D930):")
    for va in range(0x0104D8B0, 0x0104D934, 12):
        off = va_to_off(secs, va)
        nptr, fld_off, ftype = struct.unpack_from("<3I", data, off)
        name = read_cstr(data, secs, nptr)
        weapdef_off = f" (WeaponDef+0x{fld_off - 0x2CC:X})" if fld_off >= 0x2CC else ""
        print(f"    0x{va:08X}: {name!r:24s} off=0x{fld_off:03X}{weapdef_off} type={ftype}")

    print("[4] WeaponOption group table 0x0104B978:")
    off = va_to_off(secs, 0x0104B978)
    for i in range(6):
        ptr = struct.unpack_from("<I", data, off + i * 4)[0]
        print(f"    [{i}] 0x{ptr:08X} -> {read_cstr(data, secs, ptr)!r}")


if __name__ == "__main__":
    main()
