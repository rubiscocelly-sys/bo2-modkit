"""Black Ops 2 (T6, PC) fastfile container: decrypt + inflate to the raw zone stream, and the reverse.

Format (from OpenAssetTools v0.34.0 ZoneLoaderFactoryT6 / Salsa20 / XChunk processors):
  header: magic(8) "TAffu100" (unsigned) or "TAff0100" (signed) + uint32 version 0x93
  signed only: "PHEEBs71" + uint32 0 + char name[32] + RSA sig[256]
  then chunks: uint32 size + data; chunk i belongs to stream i % 4; a chunk header never straddles a
  0x80000 boundary (padding is skipped). Each chunk: Salsa20 (PC key, IV = first 8 bytes of the
  stream's current hash block) -> raw deflate. After each chunk the stream's next hash block is XORed
  with SHA1(decrypted chunk). Hash blocks start filled with the zone name (each char repeated 4x).

python t6ff.py unpack <in.ff> <zone_name> <out.bin>
python t6ff.py pack <in.bin> <zone_name> <out.ff>      (writes unsigned TAffu100)
python t6ff.py selftest
"""
import hashlib, struct, sys, zlib

KEY = bytes.fromhex('641D8A2FE31D3AA63622BBC9CE8587229D42B0F8ED9B924130BF88B65EDC50BE')
STREAMS = 4
HASH_BLOCKS = 200
XCHUNK = 0x8000
BUFFER = 0x80000


def _salsa20_block(key_words, nonce_words, counter):
    c = (0x61707865, 0x3320646e, 0x79622d32, 0x6b206574)
    k = key_words
    s = [c[0], k[0], k[1], k[2], k[3], c[1], nonce_words[0], nonce_words[1],
         counter & 0xffffffff, counter >> 32, c[2], k[4], k[5], k[6], k[7], c[3]]
    x = list(s)

    def r(v, n):
        return ((v << n) & 0xffffffff) | (v >> (32 - n))
    for _ in range(10):
        # column round
        x[4] ^= r((x[0] + x[12]) & 0xffffffff, 7); x[8] ^= r((x[4] + x[0]) & 0xffffffff, 9)
        x[12] ^= r((x[8] + x[4]) & 0xffffffff, 13); x[0] ^= r((x[12] + x[8]) & 0xffffffff, 18)
        x[9] ^= r((x[5] + x[1]) & 0xffffffff, 7); x[13] ^= r((x[9] + x[5]) & 0xffffffff, 9)
        x[1] ^= r((x[13] + x[9]) & 0xffffffff, 13); x[5] ^= r((x[1] + x[13]) & 0xffffffff, 18)
        x[14] ^= r((x[10] + x[6]) & 0xffffffff, 7); x[2] ^= r((x[14] + x[10]) & 0xffffffff, 9)
        x[6] ^= r((x[2] + x[14]) & 0xffffffff, 13); x[10] ^= r((x[6] + x[2]) & 0xffffffff, 18)
        x[3] ^= r((x[15] + x[11]) & 0xffffffff, 7); x[7] ^= r((x[3] + x[15]) & 0xffffffff, 9)
        x[11] ^= r((x[7] + x[3]) & 0xffffffff, 13); x[15] ^= r((x[11] + x[7]) & 0xffffffff, 18)
        # row round
        x[1] ^= r((x[0] + x[3]) & 0xffffffff, 7); x[2] ^= r((x[1] + x[0]) & 0xffffffff, 9)
        x[3] ^= r((x[2] + x[1]) & 0xffffffff, 13); x[0] ^= r((x[3] + x[2]) & 0xffffffff, 18)
        x[6] ^= r((x[5] + x[4]) & 0xffffffff, 7); x[7] ^= r((x[6] + x[5]) & 0xffffffff, 9)
        x[4] ^= r((x[7] + x[6]) & 0xffffffff, 13); x[5] ^= r((x[4] + x[7]) & 0xffffffff, 18)
        x[11] ^= r((x[10] + x[9]) & 0xffffffff, 7); x[8] ^= r((x[11] + x[10]) & 0xffffffff, 9)
        x[9] ^= r((x[8] + x[11]) & 0xffffffff, 13); x[10] ^= r((x[9] + x[8]) & 0xffffffff, 18)
        x[12] ^= r((x[15] + x[14]) & 0xffffffff, 7); x[13] ^= r((x[12] + x[15]) & 0xffffffff, 9)
        x[14] ^= r((x[13] + x[12]) & 0xffffffff, 13); x[15] ^= r((x[14] + x[13]) & 0xffffffff, 18)
    return struct.pack('<16I', *[(a + b) & 0xffffffff for a, b in zip(x, s)])


def salsa20_xor_ref(data, iv):
    """Reference implementation, one block at a time (slow: ~1 MB/s). Kept for the self-test."""
    kw = struct.unpack('<8I', KEY)
    nw = struct.unpack('<2I', iv)
    out = bytearray(len(data))
    n = (len(data) + 63) // 64
    for i in range(n):
        ks = _salsa20_block(kw, nw, i)
        a = i * 64
        chunk = data[a:a + 64]
        out[a:a + len(chunk)] = (int.from_bytes(chunk, 'little') ^ int.from_bytes(ks[:len(chunk)], 'little')
                                 ).to_bytes(len(chunk), 'little')
    return bytes(out)


# Fast path (~20 MB/s, pure stdlib): many blocks at once. Each of the 16 state words is one big int that holds
# every block's value in its own 64-bit lane (low 32 bits = value; the high 32 bits absorb add carries and
# rotate spill and are masked off), so one big-int operation does that step for all blocks.
SALSA_C = (0x61707865, 0x3320646e, 0x79622d32, 0x6b206574)


def _lanes(vals):
    return int.from_bytes(struct.pack('<%dQ' % len(vals), *vals), 'little')


def keystream(blocks):
    """blocks: list of (iv8, counter). Returns 64*len(blocks) keystream bytes."""
    L = len(blocks)
    rep = int.from_bytes(b'\x01' + bytes(7), 'little')
    rep = int.from_bytes((b'\x01' + bytes(7)) * L, 'little')
    M = 0xffffffff * rep
    kw = struct.unpack('<8I', KEY)
    n0 = _lanes([struct.unpack_from('<I', iv, 0)[0] for iv, _ in blocks])
    n1 = _lanes([struct.unpack_from('<I', iv, 4)[0] for iv, _ in blocks])
    c0 = _lanes([c & 0xffffffff for _, c in blocks])
    c1 = _lanes([c >> 32 for _, c in blocks])
    s = [SALSA_C[0] * rep, kw[0] * rep, kw[1] * rep, kw[2] * rep, kw[3] * rep, SALSA_C[1] * rep, n0, n1,
         c0, c1, SALSA_C[2] * rep, kw[4] * rep, kw[5] * rep, kw[6] * rep, kw[7] * rep, SALSA_C[3] * rep]
    x0, x1, x2, x3, x4, x5, x6, x7, x8, x9, x10, x11, x12, x13, x14, x15 = s
    for _ in range(10):
        t = (x0 + x12) & M; x4 ^= ((t << 7) | (t >> 25)) & M
        t = (x4 + x0) & M; x8 ^= ((t << 9) | (t >> 23)) & M
        t = (x8 + x4) & M; x12 ^= ((t << 13) | (t >> 19)) & M
        t = (x12 + x8) & M; x0 ^= ((t << 18) | (t >> 14)) & M
        t = (x5 + x1) & M; x9 ^= ((t << 7) | (t >> 25)) & M
        t = (x9 + x5) & M; x13 ^= ((t << 9) | (t >> 23)) & M
        t = (x13 + x9) & M; x1 ^= ((t << 13) | (t >> 19)) & M
        t = (x1 + x13) & M; x5 ^= ((t << 18) | (t >> 14)) & M
        t = (x10 + x6) & M; x14 ^= ((t << 7) | (t >> 25)) & M
        t = (x14 + x10) & M; x2 ^= ((t << 9) | (t >> 23)) & M
        t = (x2 + x14) & M; x6 ^= ((t << 13) | (t >> 19)) & M
        t = (x6 + x2) & M; x10 ^= ((t << 18) | (t >> 14)) & M
        t = (x15 + x11) & M; x3 ^= ((t << 7) | (t >> 25)) & M
        t = (x3 + x15) & M; x7 ^= ((t << 9) | (t >> 23)) & M
        t = (x7 + x3) & M; x11 ^= ((t << 13) | (t >> 19)) & M
        t = (x11 + x7) & M; x15 ^= ((t << 18) | (t >> 14)) & M
        t = (x0 + x3) & M; x1 ^= ((t << 7) | (t >> 25)) & M
        t = (x1 + x0) & M; x2 ^= ((t << 9) | (t >> 23)) & M
        t = (x2 + x1) & M; x3 ^= ((t << 13) | (t >> 19)) & M
        t = (x3 + x2) & M; x0 ^= ((t << 18) | (t >> 14)) & M
        t = (x5 + x4) & M; x6 ^= ((t << 7) | (t >> 25)) & M
        t = (x6 + x5) & M; x7 ^= ((t << 9) | (t >> 23)) & M
        t = (x7 + x6) & M; x4 ^= ((t << 13) | (t >> 19)) & M
        t = (x4 + x7) & M; x5 ^= ((t << 18) | (t >> 14)) & M
        t = (x10 + x9) & M; x11 ^= ((t << 7) | (t >> 25)) & M
        t = (x11 + x10) & M; x8 ^= ((t << 9) | (t >> 23)) & M
        t = (x8 + x11) & M; x9 ^= ((t << 13) | (t >> 19)) & M
        t = (x9 + x8) & M; x10 ^= ((t << 18) | (t >> 14)) & M
        t = (x15 + x14) & M; x12 ^= ((t << 7) | (t >> 25)) & M
        t = (x12 + x15) & M; x13 ^= ((t << 9) | (t >> 23)) & M
        t = (x13 + x12) & M; x14 ^= ((t << 13) | (t >> 19)) & M
        t = (x14 + x13) & M; x15 ^= ((t << 18) | (t >> 14)) & M
    xs = (x0, x1, x2, x3, x4, x5, x6, x7, x8, x9, x10, x11, x12, x13, x14, x15)
    out = bytearray(64 * L)
    for w in range(16):
        b = ((xs[w] + s[w]) & M).to_bytes(8 * L, 'little')
        for k in range(4):
            out[4 * w + k::64] = b[k::8]
    return out


def xor_many(pieces):
    """pieces: list of (data, iv8). Returns list of data XOR Salsa20(KEY, iv) keystream (counter from 0)."""
    blocks = []
    for d, iv in pieces:
        blocks.extend((iv, i) for i in range((len(d) + 63) // 64))
    ks = keystream(blocks) if blocks else b''
    out, p = [], 0
    for d, _ in pieces:
        n = len(d)
        out.append((int.from_bytes(d, 'little') ^ int.from_bytes(ks[p:p + n], 'little')).to_bytes(n, 'little'))
        p += (n + 63) // 64 * 64
    return out



def salsa20_xor(data, iv):
    return xor_many([(data, iv)])[0]


class _Hashes:
    def __init__(self, zone_name):
        name = zone_name.encode('ascii')[:31]
        buf = bytearray(HASH_BLOCKS * STREAMS * 20)
        off = 0
        for i in range(0, len(buf), 4):
            buf[i:i + 4] = bytes([name[off]]) * 4
            off = (off + 1) % len(name)
        self.buf = buf
        self.index = [0] * STREAMS

    def iv(self, stream):
        o = (self.index[stream] * STREAMS + stream) * 20
        return bytes(self.buf[o:o + 8])

    def advance(self, stream, plain):
        h = hashlib.sha1(plain).digest()
        self.index[stream] = (self.index[stream] + 1) % HASH_BLOCKS
        o = (self.index[stream] * STREAMS + stream) * 20
        for k in range(20):
            self.buf[o + k] ^= h[k]


def _chunks(data):
    """(offset, size) of every chunk of a fastfile; the sizes are in clear, only the bodies are encrypted."""
    magic = data[:8]
    if magic == b'TAffu100':
        pos = 12
    elif magic == b'TAff0100':
        pos = 12 + 300
    else:
        raise ValueError('unsupported magic %r' % magic)
    # the 0x80000 read buffer is counted from the start of the FILE (header and signature included): all
    # 191 stock zone/all/*.ff parse with that rule (mp_downhill.ff needs the skip), counting from the end
    # of the header breaks 3 of them and misread an OAT Linker output (2026-11-11)
    out = []
    while pos + 4 <= len(data):
        rel = pos % BUFFER
        if BUFFER - rel < 4:
            pos += BUFFER - rel
            continue
        size = struct.unpack_from('<I', data, pos)[0]
        pos += 4
        if size == 0 or pos + size > len(data):
            break
        if size > XCHUNK:
            raise ValueError('chunk %d size %#x too big' % (len(out), size))
        out.append((pos, size))
        pos += size
    return out


def unpack(data, zone_name):
    hashes = _Hashes(zone_name)
    chunks = _chunks(data)
    out = bytearray()
    # chunk i's IV depends on chunk i-4 (same stream), so decrypt one chunk per stream at a time
    for r in range(0, len(chunks), STREAMS):
        group = chunks[r:r + STREAMS]
        decs = xor_many([(data[p:p + n], hashes.iv((r + k) % STREAMS)) for k, (p, n) in enumerate(group)])
        for k, dec in enumerate(decs):
            hashes.advance((r + k) % STREAMS, dec)
            out += zlib.decompressobj(-zlib.MAX_WBITS).decompress(dec)
    return bytes(out), len(chunks)


def pack(zone, zone_name, version=0x93, level=9, plain_chunk=0x7FC0):
    """Mirror of the OAT Linker writer: plaintext is cut into 0x7FC0-byte pieces (the game's chunk buffer
    is 0x8000 incl. 64 bytes of slack; 0x8000-byte pieces crash the game on load), each piece raw-deflated
    and Salsa20-encrypted; the end is zero-padded to 64 bytes plus one extra 64-byte zero block."""
    comps = []
    for p in range(0, len(zone), plain_chunk):
        co = zlib.compressobj(level, zlib.DEFLATED, -zlib.MAX_WBITS)
        comp = co.compress(zone[p:p + plain_chunk]) + co.flush(zlib.Z_FINISH)
        if len(comp) > XCHUNK:
            raise ValueError('chunk %d does not compress below 0x8000' % len(comps))
        comps.append(comp)
    # the hash chain only needs the plaintext (compressed) chunks, so every IV is known before encrypting
    hashes = _Hashes(zone_name)
    ivs = []
    for i, comp in enumerate(comps):
        ivs.append(hashes.iv(i % STREAMS))
        hashes.advance(i % STREAMS, comp)
    encs = []
    for b in range(0, len(comps), 64):
        encs += xor_many(list(zip(comps[b:b + 64], ivs[b:b + 64])))
    out = bytearray(b'TAffu100' + struct.pack('<I', version))
    for enc in encs:
        rel = len(out) % BUFFER      # counted from the start of the file, see _chunks()
        if BUFFER - rel < 4:
            out += bytes(BUFFER - rel)
        out += struct.pack('<I', len(enc)) + enc
    # end: zero-pad to a 64-byte boundary, then one more 64-byte block of zeros (its first dword is the
    # zero-size terminator chunk). Matches the Linker byte for byte on every file tested so far.
    out += bytes((-len(out)) % 64)
    out += bytes(64)
    return bytes(out)


def selftest():
    import os
    for n in (0, 1, 63, 64, 65, 1000, 0x7FC0):
        d, iv = os.urandom(n), os.urandom(8)
        assert salsa20_xor(d, iv) == salsa20_xor_ref(d, iv), n
    pieces = [(os.urandom(3000 + 7 * i), os.urandom(8)) for i in range(6)]
    assert xor_many(pieces) == [salsa20_xor_ref(d, iv) for d, iv in pieces]
    z = os.urandom(50000) + bytes(300000) + os.urandom(20000)
    assert unpack(pack(z, 'mod'), 'mod') == (z, 12)
    print('t6ff selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        selftest()
        sys.exit(0)
    cmd, src, name, dst = sys.argv[1:5]
    raw = open(src, 'rb').read()
    if cmd == 'unpack':
        z, n = unpack(raw, name)
        open(dst, 'wb').write(z)
        print('unpacked %d chunks -> %d bytes' % (n, len(z)))
    else:
        f = pack(raw, name)
        open(dst, 'wb').write(f)
        print('packed %d bytes -> %d bytes' % (len(raw), len(f)))
