#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit all sound fields and notetrack sound aliases for MW3 launchers across MW3 zones and IWDs."""
import bisect
import glob
import os
import re
import struct
import sys
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths

MW3_DIR = os.path.normpath(paths.MW3_GAME)
WEAP_DIR = os.path.join(paths.IW5, "weapons")
XANIM_DIR = os.path.join(paths.IW5, "xanim")

LAUNCHERS = [
    "iw5_smaw_mp",
    "rpg_mp",
    "javelin_mp",
    "stinger_mp",
    "iw5_xm25_mp",
    "xm25_mp",
    "m320_mp",
    "at4_mp",
]

WAV_RE = re.compile(rb"[A-Za-z0-9_\-/\.]+\.wav\x00")
ALIAS_HDR_RE = re.compile(
    rb"\xff\xff\xff\xff\xff\xff\xff\xff([\x01-\x40])\x00\x00\x00([A-Za-z0-9_]{2,80})\x00"
)
LOADED_HDR_RE = re.compile(
    rb"\xff\xff\xff\xff\x01\x00\x00\x00.{24}\xfe\xff\xff\xff([A-Za-z0-9_/\-\.]+\.wav)\x00",
    re.DOTALL,
)


def load_ff(path):
    with open(path, "rb") as f:
        d = f.read()
    magic = d[:8]
    if magic == b"IWffu100":
        i = min(x for x in (d.find(b"\x78\xda", 0, 4096), d.find(b"\x78\x9c", 0, 4096)) if x >= 0)
        dec = zlib.decompressobj()
        return dec.decompress(d[i:]) + dec.flush()
    elif magic == b"IWff0100":
        # Signed fastfile: 0x4015 header/sig, then 0x2000-byte hash block every 0x200000 bytes
        buf = bytearray()
        pos = 0x4015
        while pos < len(d):
            buf += d[pos : pos + 0x200000]
            pos += 0x200000 + 0x2000
        dec = zlib.decompressobj()
        return dec.decompress(bytes(buf)) + dec.flush()
    raise ValueError(f"Unknown magic {magic!r} in {path}")


class ZoneAudioIndex:
    def __init__(self, zone_rel):
        self.zone_rel = zone_rel
        self.raw = load_ff(os.path.join(MW3_DIR, zone_rel))
        self.anchors = []  # sorted (vptr, foff, name, cnt, alias_off)
        self.anchor_vptrs = []
        self.aliases = {}  # name -> dict
        self.loaded_wavs = {}  # wav_path -> dict(rate, bits, ch, nsamples, fmt, data_off, data_len)
        self._parse()

    def _parse(self):
        raw = self.raw
        # 1. Collect all snd_alias_list anchors
        for m in ALIAS_HDR_RE.finditer(raw):
            cnt = m.group(1)[0]
            p = m.end()
            if p + cnt * 0x70 > len(raw):
                continue
            u0 = struct.unpack_from("<I", raw, p)[0]
            if (u0 >> 28) != 3:
                continue
            name = m.group(2).decode("latin-1")
            name_foff = m.start() + 12
            self.anchors.append((u0, name_foff, name, cnt, p))
        self.anchors.sort(key=lambda x: x[0])
        self.anchor_vptrs = [a[0] for a in self.anchors]

        # 2. Collect all LoadedSound entries (with real PCM or stub)
        # Note: in common.ff / localized_common_mp.ff, PCM follows wav_name\0
        for m in LOADED_HDR_RE.finditer(raw):
            wav_name = m.group(1).decode("latin-1")
            # LoadedSound: +0 name_ptr(ff..), +4 format(1), +8 data_ptr, +12 data_len, +16 rate, +20 bits, +24 ch, +28 nsamples, +32 block, +36 data_ptr2, +40 data(feffffff)
            fmt, _, data_len, rate, bits, ch, nsamples = struct.unpack_from("<7I", raw, m.start() + 4)
            data_off = m.end()
            if data_len > 0 and rate in (8000, 11025, 16000, 22050, 24000, 32000, 44100, 48000, 96000):
                pcm_len = nsamples * (bits // 8)
                self.loaded_wavs[wav_name.lower()] = dict(
                    name=wav_name,
                    rate=rate,
                    bits=bits,
                    ch=ch,
                    nsamples=nsamples,
                    data_off=data_off,
                    data_len=pcm_len,
                    raw_data_len=data_len,
                )

        # 3. Parse each snd_alias_list + inline SoundFile/StreamFile/LoadedSound
        for idx, (vptr, name_foff, name, cnt, p) in enumerate(self.anchors):
            next_foff = self.anchors[idx + 1][1] - 12 if idx + 1 < len(self.anchors) else len(raw)
            block = raw[p : min(next_foff, p + cnt * 0x70 + 0x1000)]
            entries = []
            for k in range(cnt):
                off = p + k * 0x70
                u = struct.unpack_from("<28I", raw, off)
                f = struct.unpack_from("<28f", raw, off)
                entries.append(
                    dict(
                        idx=k,
                        aliasName_ptr=u[0],
                        subtitle_ptr=u[1],
                        secondary_ptr=u[2],
                        chain_ptr=u[3],
                        mixer_ptr=u[4],
                        sf_ptr=u[5],
                        vol_min=f[7],
                        vol_max=f[8],
                        volMod=u[9],
                        pitch_min=f[10],
                        pitch_max=f[11],
                        dist_min=f[12],
                        dist_max=f[13],
                    )
                )
            # Extract inline strings & SoundFiles right after alias array
            tail_start = p + cnt * 0x70
            tail_end = min(next_foff, tail_start + 0x800)
            tail = raw[tail_start:tail_end]
            inline_wavs = [m.group(0)[:-1].decode("latin-1") for m in WAV_RE.finditer(tail)]
            # Also extract any inline SoundFile(type=2, streamed) entries in tail
            streamed = []
            for sm in re.finditer(rb"\x02\x01\x00\x00(.{4})(.{4})", tail, re.DOTALL):
                dptr, nptr = struct.unpack("<2I", sm.group(1) + sm.group(2))
                s_off = sm.end()
                dir_str = None
                file_str = None
                if dptr == 0xFFFFFFFF:
                    z0 = tail.find(b"\x00", s_off)
                    if z0 >= 0:
                        dir_str = tail[s_off:z0].decode("latin-1")
                        s_off = z0 + 1
                if nptr == 0xFFFFFFFF:
                    z1 = tail.find(b"\x00", s_off)
                    if z1 >= 0:
                        file_str = tail[s_off:z1].decode("latin-1")
                streamed.append((dptr, dir_str, nptr, file_str))
            # Also check inline LoadedSound ptr inside inline SoundFile(type=1)
            loaded_refs = []
            for lm in re.finditer(rb"\x01\x01\x00\x00(.{4})\x00\x00\x00\x00", tail, re.DOTALL):
                lptr = struct.unpack("<I", lm.group(1))[0]
                loaded_refs.append(lptr)

            # Inline secondary string (when sec_ptr == 0xffffffff)
            sec_str = None
            for e in entries:
                if e["secondary_ptr"] == 0xFFFFFFFF:
                    # First NUL-terminated ASCII string at tail_start (after subtitle if any)
                    m_sec = re.match(rb"([A-Za-z0-9_]{3,80})\x00", tail)
                    if m_sec:
                        sec_str = m_sec.group(1).decode("latin-1")
                    break

            self.aliases[name] = dict(
                name=name,
                vptr=vptr,
                foff=name_foff - 12,
                cnt=cnt,
                entries=entries,
                inline_wavs=inline_wavs,
                streamed=streamed,
                loaded_refs=loaded_refs,
                sec_str=sec_str,
            )

    def owner_of_vptr(self, vptr):
        if (vptr >> 28) != 3:
            return None
        i = bisect.bisect_right(self.anchor_vptrs, vptr) - 1
        if i < 0:
            return f"<before first anchor: 0x{vptr:08x}>"
        return self.anchors[i][2]

    def resolve_alias(self, name):
        a = self.aliases.get(name)
        if not a:
            return None
        res = []
        for e in a["entries"]:
            info = dict(e)
            if a["sec_str"] and e["secondary_ptr"] == 0xFFFFFFFF:
                info["secondary_name"] = a["sec_str"]
            elif (e["secondary_ptr"] >> 28) == 3:
                info["secondary_name"] = f"@{self.owner_of_vptr(e['secondary_ptr'])}(0x{e['secondary_ptr']:08x})"
            else:
                info["secondary_name"] = ""

            if e["sf_ptr"] == 0xFFFFFFFF:
                if a["streamed"]:
                    info["kind"] = "streamed"
                    items = []
                    for dptr, dstr, nptr, fstr in a["streamed"]:
                        if dstr is None and (dptr >> 28) == 3:
                            d_owner = self.owner_of_vptr(dptr)
                            # Try reading dir string if it's explosions etc.
                            dstr = self._try_read_str_near_owner(d_owner, dptr) or f"ptr@{d_owner}(0x{dptr:08x})"
                        items.append(f"{dstr}/{fstr}" if dstr else str(fstr))
                    info["targets"] = items
                elif a["inline_wavs"]:
                    info["kind"] = "loaded"
                    info["targets"] = a["inline_wavs"]
                elif a["loaded_refs"]:
                    info["kind"] = "loaded_ref"
                    tgts = []
                    for lp in a["loaded_refs"]:
                        if lp == 0xFFFFFFFF:
                            tgts.extend(a["inline_wavs"])
                        else:
                            ow = self.owner_of_vptr(lp)
                            oa = self.aliases.get(ow) if ow else None
                            tgts.append(f"{ow} -> {oa['inline_wavs'] if oa else '?'}")
                    info["targets"] = tgts
                else:
                    info["kind"] = "inline_unknown"
                    info["targets"] = []
            else:
                ow = self.owner_of_vptr(e["sf_ptr"])
                oa = self.aliases.get(ow) if ow else None
                info["kind"] = f"sf_ptr->{ow}"
                if oa:
                    if oa["inline_wavs"]:
                        info["targets"] = oa["inline_wavs"]
                    elif oa["streamed"]:
                        info["targets"] = [f"stream:{s}" for s in oa["streamed"]]
                    else:
                        info["targets"] = [f"ptr_chain:{oa['entries'][0]['sf_ptr']:08x}"]
                else:
                    info["targets"] = [f"0x{e['sf_ptr']:08x}"]
            res.append(info)
        return a, res

    def _try_read_str_near_owner(self, owner, vptr):
        if not owner or owner not in self.aliases:
            return None
        oa = self.aliases[owner]
        # Check streamed dir strings inside owner's tail
        for _, dstr, _, _ in oa["streamed"]:
            if dstr:
                return dstr
        return None


def main():
    # Index IWDs
    iwd_sounds = {}
    for p in sorted(glob.glob(os.path.join(MW3_DIR, "main", "*.iwd"))):
        b = os.path.basename(p)
        with zipfile.ZipFile(p) as z:
            for info in z.infolist():
                fl = info.filename.lower()
                if fl.startswith("sound/"):
                    iwd_sounds.setdefault(fl, []).append((b, info.filename, info.file_size))

    zone_paths = [
        r"zone\chinese\common.ff",
        r"zone\chinese\localized_common_mp.ff",
        r"zone\chinese\common_survival.ff",
        r"zone\chinese\mp_dome.ff",
    ]
    zidx = {zp: ZoneAudioIndex(zp) for zp in zone_paths}

    # Verify IWD matches for streamed sounds found in localized_common_mp.ff
    sep = "\\"
    sys_path_added = False
    import sys
    sys.path.insert(0, os.path.join(paths.TOOLS, "AnimForge"))
    import xanim

    for w in LAUNCHERS:
        raw = open(os.path.join(WEAP_DIR, w), "r", encoding="latin-1").read()
        parts = raw.split(sep)
        kv = dict(zip(parts[1::2], parts[2::2]))
        print("=" * 100)
        print(f"WEAPON: {w}")
        snd_fields = {}
        for k, v in kv.items():
            kl = k.lower()
            if ("sound" in kl and kl != "soundoverrides") or "notetrack" in kl:
                if v:
                    snd_fields[k] = v
        # Collect xanim notetracks
        anims = sorted({v for k, v in kv.items() if k.endswith("Anim") and v})
        xanim_notes = set()
        for an in anims:
            ap = os.path.join(XANIM_DIR, an)
            if os.path.isfile(ap):
                b = bytearray(open(ap, "rb").read())
                b[0] = 19
                xa = xanim.parse(bytes(b))
                for n, fr in xa.notes:
                    xanim_notes.add((an, n, fr))

        # Collect all alias names to check
        alias_refs = []
        for k, v in snd_fields.items():
            if k == "notetrackSoundMap":
                for line in v.splitlines():
                    toks = line.split()
                    if len(toks) >= 2:
                        alias_refs.append((f"noteMap:{toks[0]}", toks[1]))
            elif k in ("notetrackRumbleMap", "notetrackOverrides", "missileConeSoundEnabled",
                       "missileConeSoundPitchshiftEnabled", "missileConeSoundCrossfadeEnabled") or k.startswith("missileConeSound") and not "Alias" in k:
                continue
            else:
                alias_refs.append((k, v))
        for an, n, fr in sorted(xanim_notes):
            if not n.startswith(("viewmodel_", "nvg_", "reload_vm")):
                alias_refs.append((f"xanim:{an}@{fr}", n))

        seen_pairs = set()
        for src, al in alias_refs:
            if (src, al) in seen_pairs:
                continue
            seen_pairs.add((src, al))
            hits = []
            for zp, zi in zidx.items():
                r = zi.resolve_alias(al)
                if r:
                    a, entries = r
                    for e in entries:
                        hits.append((zp, e))
            if not hits:
                print(f"  [{src:40s}] {al:30s} -> NOT IN core 4 zones")
            else:
                for zp, e in hits:
                    print(
                        f"  [{src:40s}] {al:30s} -> {zp:34s} {e['kind']:28s} "
                        f"vol={e['vol_min']:.2f}..{e['vol_max']:.2f} pitch={e['pitch_min']:.2f}..{e['pitch_max']:.2f} "
                        f"sec={e['secondary_name'] or '-':24s} tgt={e['targets']}"
                    )
                    # Check IWD if streamed
                    if e["kind"] == "streamed":
                        for t in e["targets"]:
                            cand = "sound/" + t.lower()
                            if cand in iwd_sounds:
                                print(f"      -> IWD HIT: {iwd_sounds[cand]}")
                            else:
                                # search basename
                                bn = os.path.basename(cand)
                                b_hits = [v for k2, v in iwd_sounds.items() if k2.endswith("/" + bn)]
                                print(f"      -> IWD BASENAME HIT ({bn}): {b_hits}")


if __name__ == "__main__":
    main()
