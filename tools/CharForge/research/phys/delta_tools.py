"""Edit stock T6 player xanims (delta animations, flags 0x7) without understanding the delta part:
keep header + delta bytes as they are, re-encode only the bone part with AnimForge's xanim writer.
Verified: OAT Linker links the result under the stock name, read-back delta bytes identical, quat error 3e-5.
"""
import os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import paths  # noqa: E402
sys.path.insert(0, os.path.join(paths.TOOLS, 'AnimForge'))
import xanim  # noqa: E402


def split(data):
    """-> (XAnim of the bone part, offset where the bone part starts)."""
    nb = struct.unpack_from('<H', data, 4)[0]
    nbytes = (nb + 7) // 8
    hdr = bytearray(data[:10])
    hdr[6] &= ~2 & 0xFF
    for m in re.finditer(rb'(?:tag_|j_|pelvis|back_|neck|head|shoulder|torso)[a-z0-9_]*\x00', data):
        o = m.start() - 2 * nbytes
        if o < 10:
            continue
        try:
            return xanim.parse(bytes(hdr) + data[o:]), o
        except Exception:
            continue
    raise ValueError('cannot split delta part')


def splice(orig, a, o):
    """Stock header (bone count updated) + stock delta bytes + re-encoded bone part of `a`."""
    body = xanim.encode(a)
    h = bytearray(orig[:10])
    struct.pack_into('<H', h, 4, len(a.bones))
    return bytes(h) + orig[10:o] + body[10:]
