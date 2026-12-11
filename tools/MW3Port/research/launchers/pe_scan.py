"""Minimal pure-Python PE section parser and string/pointer table scanner for iw5mp.exe & t6mp.exe."""
import struct
import sys


class PEFile:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.data = f.read()
        e_lfanew = struct.unpack_from("<I", self.data, 0x3C)[0]
        assert self.data[e_lfanew:e_lfanew + 4] == b"PE\x00\x00"
        num_sec = struct.unpack_from("<H", self.data, e_lfanew + 6)[0]
        opt_size = struct.unpack_from("<H", self.data, e_lfanew + 20)[0]
        opt_off = e_lfanew + 24
        self.image_base = struct.unpack_from("<I", self.data, opt_off + 28)[0]
        sec_off = opt_off + opt_size
        self.sections = []
        for i in range(num_sec):
            o = sec_off + i * 40
            name = self.data[o:o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
            vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", self.data, o + 8)
            self.sections.append((name, vaddr, max(vsize, rsize), raddr, rsize))

    def off_to_va(self, off):
        for _, vaddr, _, raddr, rsize in self.sections:
            if raddr <= off < raddr + rsize:
                return self.image_base + vaddr + (off - raddr)
        return None

    def va_to_off(self, va):
        rva = va - self.image_base
        for _, vaddr, _, raddr, rsize in self.sections:
            if vaddr <= rva < vaddr + rsize:
                return raddr + (rva - vaddr)
        return None

    def read_cstr(self, va):
        off = self.va_to_off(va)
        if off is None or off < 0 or off >= len(self.data):
            return None
        end = self.data.find(b"\x00", off, off + 256)
        if end == -1:
            return None
        try:
            return self.data[off:end].decode("ascii")
        except UnicodeDecodeError:
            return None

    def find_str_refs(self, targets):
        print(f"ImageBase=0x{self.image_base:08x}, sections={[(s[0], hex(self.image_base+s[1]), hex(s[4])) for s in self.sections]}")
        for s in targets:
            b = b"\x00" + s.encode("ascii") + b"\x00"
            idx = 0
            found = []
            while True:
                pos = self.data.find(b, idx)
                if pos == -1:
                    break
                va = self.off_to_va(pos + 1)
                if va is not None:
                    ptr = struct.pack("<I", va)
                    pidx = 0
                    refs = []
                    while True:
                        ppos = self.data.find(ptr, pidx)
                        if ppos == -1:
                            break
                        pva = self.off_to_va(ppos)
                        if pva is not None:
                            refs.append(pva)
                        pidx = ppos + 1
                    found.append((va, refs))
                idx = pos + 1
            for va, refs in found:
                print(f"  {s:30s} str=0x{va:08x} refs={[hex(r) for r in refs[:8]]}")


def dump_field_table(pe, sample_ref_va):
    """Given a pointer reference inside the WeaponDef field table, detect stride and dump projectile-related fields."""
    off = pe.va_to_off(sample_ref_va)
    # Try common strides: 12, 16, 20, 24 bytes
    for stride in (12, 16, 20):
        # check prev and next entries
        ok = 0
        for d in (-2, -1, 1, 2):
            pva = struct.unpack_from("<I", pe.data, off + d * stride)[0]
            s = pe.read_cstr(pva)
            if s and len(s) >= 2 and s[0].isalpha():
                ok += 1
        if ok >= 3:
            print(f"  -> Detected field table stride = {stride} bytes around 0x{sample_ref_va:08x}")
            # Walk backward to start of table
            cur = off
            while cur >= stride:
                pva = struct.unpack_from("<I", pe.data, cur - stride)[0]
                s = pe.read_cstr(pva)
                if s and len(s) >= 1 and (s[0].isalpha() or s[0] == "_"):
                    cur -= stride
                else:
                    break
            # Walk forward and print entries
            entries = []
            while cur + stride <= len(pe.data):
                vals = struct.unpack_from("<" + "I" * (stride // 4), pe.data, cur)
                s = pe.read_cstr(vals[0])
                if not s:
                    break
                entries.append((pe.off_to_va(cur), s, vals[1:]))
                cur += stride
            print(f"  -> Total table entries: {len(entries)}")
            for eva, name, rest in entries:
                if any(k in name.lower() for k in ("proj", "speed", "accel", "grav", "curv", "life", "activ", "destab", "guid", "steer", "airburst", "fuse", "timed", "weapontype", "weaponclass", "impact", "dud", "ignit", "bounce", "spin")):
                    print(f"     0x{eva:08x}: {name:34s} fields={[hex(x) for x in rest]}")
            return


if __name__ == "__main__":
    targets = [
        "projectileSpeed", "projectileSpeedUp", "projectileSpeedForward",
        "projectileSpeedRelativeUp", "projectileActivateDist", "timeToAccelerate",
        "projectileCurvature", "projectileLifetime", "destabilizeDistance",
        "destabilizationCurvatureMax", "destabilizationRateTime",
        "guidedMissileType", "isAirburstWeapon", "missileGravity",
        "g_gravity", "bg_weapon", "Weapon_RocketLauncher_Fire",
        "G_FireRocket", "G_FireGrenade", "G_RunMissile",
    ]
    for path in sys.argv[1:]:
        print("=" * 100)
        print("TARGET:", path)
        pe = PEFile(path)
        pe.find_str_refs(targets)
        # find projectileSpeed ref
        b = b"\x00projectileSpeed\x00"
        pos = pe.data.find(b)
        if pos != -1:
            va = pe.off_to_va(pos + 1)
            ptr = struct.pack("<I", va)
            ppos = pe.data.find(ptr)
            if ppos != -1:
                dump_field_table(pe, pe.off_to_va(ppos))
