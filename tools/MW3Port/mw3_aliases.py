"""MW3 (IW5) sound aliases -> wav file, volume, pitch, read from the retail zone.

  python -I mw3_aliases.py "<regex>"            e.g. "^weap_(acr|magpul|m4silenced)_"
  python -I mw3_aliases.py "<regex>" --zone <ff>   (default: MW3 zone\\chinese\\common.ff)

Zone facts (2026-11-18, ACR):
- IWffu100 header, one zlib stream from the first 78 DA / 78 9C (common.ff 137.9 MB -> 183.7 MB).
  The decompressed zone is cached next to this script's work folder (work\\_mw3_common_dec.bin).
- snd_alias_list = (name ptr -1, head ptr -1, count) + inline name + count x 0x70-byte snd_alias_t:
  +0x00 aliasName (zone ptr), +0x08 secondary, +0x10 mixer, +0x14 SoundFile ptr,
  +0x1c/+0x20 volume min/max, +0x24 volMod index, +0x28/+0x2c pitch min/max (ratio).
- SoundFile ptr -1: SoundFile + loadedsound + "<path>.wav" follow inline (first use of that wav).
  Otherwise it is a zone pointer (0x3xxxxxxx) to an earlier SoundFile: not resolved here -> look at a
  sibling alias of the same family (e.g. _aki, same mixer) that has the file inline.
- Wavs themselves: 素材\\iw5\\sound (extracted with 素材\\iw5\\_meta\\iw5_wav_extract.py).
"""
import argparse
import os
import re
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
ZONE = os.path.normpath(os.path.join(paths.MW3_GAME, 'zone', 'chinese', 'common.ff'))
CACHE = os.path.join(HERE, 'work', '_mw3_common_dec.bin')
SZ = 0x70
WAV = re.compile(rb'[A-Za-z0-9_/\-]+\.wav')


def load(zone):
    if zone == ZONE and os.path.isfile(CACHE):
        return open(CACHE, 'rb').read()
    d = open(zone, 'rb').read()
    i = min(x for x in (d.find(b'\x78\xda', 0, 4096), d.find(b'\x78\x9c', 0, 4096)) if x >= 0)
    out = zlib.decompressobj().decompress(d[i:])
    if zone == ZONE:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        open(CACHE, 'wb').write(out)
    return out


def aliases(d, pat):
    rx = re.compile(pat)
    for m in re.finditer(rb'\xff\xff\xff\xff\xff\xff\xff\xff([\x01-\x20])\x00\x00\x00([a-z0-9_]{3,64})\x00', d):
        name = m.group(2).decode()
        if not rx.search(name):
            continue
        p = m.end()
        for k in range(m.group(1)[0]):
            if (struct.unpack_from('<I', d, p)[0] >> 28) != 3:
                break
            sf = struct.unpack_from('<I', d, p + 0x14)[0]
            vol = struct.unpack_from('<2f', d, p + 0x1c)
            pitch = struct.unpack_from('<2f', d, p + 0x28)
            wav = None
            if sf == 0xffffffff:
                end = p + SZ * (m.group(1)[0] - k)
                q = d.find(b'\x01\x01\x00\x00\xff\xff\xff\xff', end, end + 0x200)
                w = WAV.search(d, q, q + 0x80) if q >= 0 else None
                wav = w.group().decode() if w else None
            yield name, k, wav or ('(zone ptr 0x%08x)' % sf), vol, pitch
            p += SZ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pattern')
    ap.add_argument('--zone', default=ZONE)
    a = ap.parse_args()
    d = load(a.zone)
    for name, k, wav, vol, pitch in aliases(d, a.pattern):
        print('%-36s #%d  %-52s vol %.2f-%.2f  pitch %.2f-%.2f' % (name, k, wav, vol[0], vol[1], pitch[0], pitch[1]))


if __name__ == '__main__':
    main()
