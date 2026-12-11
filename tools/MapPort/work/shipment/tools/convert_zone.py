"""Convert a decompressed ZoneTool IW5 zone into a standard unsigned IW5 fastfile (.ff).

Usage:
    python -I convert_zone.py <decompressed.zone> <out.ff> [-v]

Standard library only (Python 3.10+).
"""

import argparse
import base64
import json
import os
import re
import struct
import sys
import zlib

# Repeating 64-byte XOR keys used by ZoneTool on specific asset struct headers.
TECHSET_XOR_KEY = bytes.fromhex(
    "19475b4a5b6903021a1b2f1776260e0413535f063d5626020e1f41580f477b54"
    "416d091e071762584074150613107b442552161f0f035c153a5b6004045a1559"
)
FX_MAP_XOR_KEY = bytes.fromhex(
    "11053649324b2a1901004f1542712e522e1b290a060d091348347a53381b0914"
    "1c09030f5538371c0e4912161c4a274d4d3c07010f550f5b29563c1d080b1b46"
)
# Encrypted ZoneTool ComWorld header sentinel for mp_shipment.zone:
# decodes to ComWorld { name=-1, isInUse=1, primaryLightCount=2, primaryLights=-1 }.
COM_MAP_ENC_PREFIX = bytes.fromhex("fbabccf107115b4b3d594f51146d5005")

# Embedded iw5x86 zone profile (asset names, stream tables, block/alignment rules, empty-alloc rules),
# zlib-compressed and base64-encoded so convert_zone.py has zero external file dependencies.
_IW5_PROFILE_B64 = (
    "eNrtXe1v5raR/1d8i0sRp9uDRFISVVyDy6EpUFyvVyTph6IIDImSdo16bcP2bn3Xp//7ie/DmZH8PN5N2rt6PyR+ZoY/vg/JmSH1"
    "l1fXw7v5/tXP//KqevXzV7dv//v+9m6+nx9evX5VB8KFubm6ejfcriSxkh6H68t369/S/v3uZpqv7t/fLfcrRSXK+qNZf7wbHua7"
    "y8H+bC3Y5eMq/HaY5ruV0q2UD/Pdw/yYSDqRptnYVP1KeJjN21AgW8TLd8Ob2f6wxbu/eX892R+2YPfXk3l/98ExbeGublbY6SLJ"
    "2OKtVblYq3Lxztambhzl3YWvXG3L+OZquL+PBFvE4fJ2eHhrq1f74r29NFfzxcPdYP5kib2r5+3FfP1ghYQt4/IYEIQt5Jv80xbz"
    "6vLN24dpXuxvW8z3l5FrC7jcXNuqCtd88/X75fLKVki04bf9u3OVM8PV5f84ni3X8PAwmLerhEttC/Xnebi9ubYdVfnGme4u18Z9"
    "c3UzDle2qLJ2RbV/Cdewt4N58L9tuWyvDmb2BOVa4uG/b22G0hXuNv6yRTNvh7VBHlwvyi6Ng7WIg8vKFvFu+HOojbTluzd3l7cP"
    "gaJcGR/uLq/fPAyjJ9niXc12aIw3w93km0wJL/jePLy/m6dpeBgCw5bZ9oorg1K5r+xPW+Jhmm6uL1Jf/fX1K5eVG/yI9/M/vvr2"
    "69/86lA9rjV//eqr79a/qsMy6nGq1t///ofvvv72pytNHd5L8W/Vo45CZhUyXWuFvv39v68EoQ6LqYfZUn7z62+/s6mECcmEthja"
    "SsymAJbV4fP1XxQ7++Ksbs/PfnYWCednPz3bY3v+R6Q/f/X96zT2c3MIwzRHrJcO1VL277VW4zioola1OoQ81Zp/+Ou8kNBPSYgq"
    "5FIb2KQxb2Ezr9fCmUqPlatEnhm5HgPXre63KuvlS123nmOqTkOO3uSYgy4Z63AIxV9M21bVxVwX1VKHrvitD6L4bdzvgCIzSiEl"
    "16KWhBVGFYQVRxdDuDp0bUFQKMk6QJtSwiBCUx1UAdqogy56vtEHBVqhMan8MlPbXCsFqCpRG0C1s6ZtatfFQKvnLq6raquPdZ6T"
    "K9wXaRKW07SJI22tr/vPKtH3hUQcdY3yqKOxJQL1buE8boyddenvL86Un6fbXDhNn5G60AI/fu7FvF07LBWlVVl8/fuLMwHBOC4s"
    "yjNSFyXpbJ8EAVDu1hAohlsiKdC7G1iyPj/78sszeX72k7OflaqsMyB5Z7Wwzkq4K3Q0wy069/TU51Bxp3WsimtYMxbjWJuol7XF"
    "kgIm72PyvsrrWVekN2Ee1O0qNppUnPA7FHaLG6v6zNS2rF99++3Xdur3+gB2a6kG64qsV+mh8vp+bQDVJnUxqLyqxxRmnfouA6Oi"
    "5mpUU0iYKNEWEk5f+T0nVFY762rcLmivlNayGO1wlnrUYt04rDi//lUQqs7+6RdnJZpxe4uvf/vLX//KpRq1VXRgUQ9Um2umOhX8"
    "3TcWJPCNfIJvCN/tgVKVvNg0pRKv7fNZ9TifffmLM1EuKZUfb5/ZlTHsBNzfti+//s23X5eyiY3qObdFVuu/Irdvvv7ql4cq/uGH"
    "kBWpbI7xbzu6BMgWJYJp6nOc/4xbJO8x5rZCFQ4FsFi/WPvwfB3Jn1dw8ANWEgAcW4Coe0MBlg4XILRFRIr1ULmCX33zzVd/ONSp"
    "nDMePYv5m7ZqX6ntVl3MD9SqOrdqX01HtqrealVXh7JWtUCt+nSjgjY9skk3WrQeUt7aTaRYi0/QkKglo6qGbSvOOfqGZFjOqRL4"
    "ND29nStqM3Hs1HI7ctgnIh0X7WnA93wg1OYQugNltsDMdKDa5QSo8bQF/8IfKOLZ1AvbnSmEeOr8E1IVtWSPfylZH5Y3m4xbCr4I"
    "6Ryol2tbKGdCI+q4jtUFvN9bx/kUFnR1QHYe2GzttFeMlWtPYUnU/gAtRJsISIpjJLsBZt9VR5w54/mk+G3Q7xoA+CXW7Vlca+aW"
    "WQ9ZwCTm5Vo3vtZy5YqHH2Av0uuNwaCX7fq4ynqxXuFO5XY20Hzid+UhhwCy23U2Cy83dOxisEqFzZEXK/cm5RG4TpvbOphC0Mk8"
    "GkqqZJMQVVwLpgZX1re07UOXaxBbsJjLwAl+7v5dOtXRxu1r+OkUkv9bwT/zAc1TBPwzHZk8oQoq8IfNIzbIrF1NY/WqtPKIcHAI"
    "YkWDqNRxfiTb5ip05AytK6W1xw3pqalAm9bVIR4I/HEw1Sge8DZ4oXRDJfjS+bLEQTrURKcW61HOJfyF8o7UmGvdfVq4YgrVe+YQ"
    "XxWfTDQ7M8+BBrnlFPio8gfZ7cGL1LaqaNtW8Tp2ULtwKtWKLn/lcl2D4WMNfnmlKeU0I+dWnGLlGRq9udoOTS5U2UMKaO/qUHhC"
    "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"
)


def _load_profile() -> tuple[dict, dict, dict, set]:
    """Decode the embedded iw5x86 profile data."""
    raw = zlib.decompress(base64.b64decode(_IW5_PROFILE_B64))
    prof = json.loads(raw.decode("utf-8"))
    blocks = {
        (k.split("|", 1)[0], int(k.split("|", 1)[1])): tuple(v)
        for k, v in prof["blocks"].items()
    }
    empties = {
        (item.split("|", 1)[0], int(item.split("|", 1)[1]))
        for item in prof["empties"]
    }
    return prof["names"], prof["tables"], blocks, empties


def _xor_bytes(buf: bytes, key: bytes) -> bytes:
    klen = len(key)
    return bytes(buf[i] ^ key[i % klen] for i in range(len(buf)))


class ZoneConverter:
    """Walks an IW5 zone stream and fixes ZoneTool serialization differences."""

    _FMT_MAP = {
        "u32": "<I",
        "i32": "<i",
        "u16": "<H",
        "i16": "<h",
        "u8": "<B",
        "i8": "<b",
    }

    def __init__(self, data: bytes, verbose: bool = False) -> None:
        self.data = bytearray(data)
        self.verbose = verbose
        self.names, self.tables, self.blocks, self.empties = _load_profile()

        if len(self.data) < 60:
            raise ValueError(f"Zone too small ({len(self.data)} bytes)")
        if self.data[:4] == b"IWff":
            raise ValueError("Input must be a decompressed .zone, not an .ff container")

        xfile = struct.unpack_from("<11I", self.data, 0)
        self.xfile_size = xfile[0]
        self.external_size = xfile[1]
        self.block_sizes = list(xfile[2:])

        self.pos = 44
        self.block_stack: list[int] = [0]
        self.block_cursors: list[int] = [0] * 9
        self.marks: dict[str, str | None] = {}
        self.mark_bufs: dict[str, bytes] = {}
        self.last_bytes_buf = b""
        self.in_asset = ""

        # Edits collected while walking the zone:
        self.in_place_patches: list[tuple[int, bytes]] = []
        self.rawfile_edits: list[tuple[int, int, int]] = []  # (struct_off, data_off, raw_len)
        self.stats = {
            "techset_decoded": 0,
            "fx_map_decoded": 0,
            "com_map_decoded": 0,
            "heap_ptrs_fixed": 0,
            "rawfiles_compressed": 0,
        }

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    def _cur_block(self) -> int:
        return self.block_stack[-1]

    def _push_block(self, block_idx: int) -> None:
        self.block_stack.append(block_idx)

    def _pop_block(self) -> None:
        self.block_stack.pop()

    def _align_block(self, align: int) -> None:
        if align <= 1:
            return
        b = self._cur_block()
        rem = self.block_cursors[b] % align
        if rem:
            self.block_cursors[b] += align - rem

    def _read_bytes(self, n: int) -> bytes:
        b = self._cur_block()
        if b == 2:
            self.block_cursors[b] += n
            return b"\x00" * n
        chunk = bytes(self.data[self.pos:self.pos + n])
        if len(chunk) < n:
            raise EOFError(f"Unexpected EOF at {hex(self.pos)} (needed {n} bytes) in {self.in_asset}")
        self.pos += n
        self.block_cursors[b] += n
        return chunk

    def _read_cstr(self) -> bytes:
        b = self._cur_block()
        start = self.pos
        end = self.data.index(b"\x00", start)
        s = bytes(self.data[start:end])
        self.pos = end + 1
        self.block_cursors[b] += end - start + 1
        return s

    def _check_backref(self, ptr: int, kind: str, table_name: str) -> None:
        blk = (ptr - 1) >> 28
        off = (ptr - 1) & 0xFFFFFFF
        if blk > 8 or off >= self.block_sizes[blk]:
            raise ValueError(
                f"Invalid {kind} backref {hex(ptr)} (blk={blk}, off={hex(off)}) "
                f"in {table_name} at {hex(self.pos)} during {self.in_asset}"
            )

    def _fix_heap_ptr(self, ptr: int, base_off: int | None, field_off: int, ctx: str) -> int:
        # ZoneTool occasionally leaves 32-bit heap pointers (0x5xxxxxxx) instead of -1 (0xffffffff).
        if (ptr & 0xF0000000) == 0x50000000:
            if base_off is None:
                raise ValueError(f"Cannot patch heap pointer {hex(ptr)} without file offset in {ctx}")
            self.in_place_patches.append((base_off + field_off, b"\xff\xff\xff\xff"))
            self.stats["heap_ptrs_fixed"] += 1
            self._log(f"  fix ptr {hex(ptr)} -> -1 at {hex(base_off + field_off)} ({ctx} in {self.in_asset})")
            return 0xFFFFFFFF
        return ptr

    def _eval_expr(self, expr: str, ctx_stack: list[tuple[bytearray, int | None]], elem_idx: int = 0) -> int:
        def repl_field(m: re.Match) -> str:
            kind, pcts, off_hex = m.group(1), m.group(2), m.group(3)
            off = int(off_hex, 16)
            idx = len(ctx_stack) - 1 - len(pcts)
            buf = ctx_stack[idx][0]
            return str(struct.unpack_from(self._FMT_MAP[kind], buf, off)[0])

        e = re.sub(r"(u32|i32|u16|i16|u8|i8)@(%*)0x([0-9a-fA-F]+)", repl_field, expr)

        if "$vfe" in e:
            arr = self.mark_bufs["vfe1e3c_44"]
            return struct.unpack_from("<I", arr, elem_idx * 4)[0]

        while "u16[" in e:
            start = e.index("u16[")
            depth = 0
            end = start + 3
            for j in range(start + 3, len(e)):
                if e[j] == "[":
                    depth += 1
                elif e[j] == "]":
                    depth -= 1
                    if depth == 0:
                        end = j
                        break
            inner = e[start + 4:end].replace(".", "0")
            off = int(eval(inner, {"__builtins__": {}}, {}))
            val = struct.unpack_from("<H", ctx_stack[-1][0], off)[0]
            e = e[:start] + str(val) + e[end + 1:]

        return int(eval(e, {"__builtins__": {}}, {}))

    def _decode_special_struct(self, name: str, raw: bytes, start_pos: int) -> bytes:
        if name == "techset":
            name_ptr = struct.unpack_from("<I", raw, 0)[0]
            if name_ptr not in (0, 0xFFFFFFFF):
                decoded = _xor_bytes(raw, TECHSET_XOR_KEY)
                self.in_place_patches.append((start_pos, decoded))
                self.stats["techset_decoded"] += 1
                return decoded
        elif name == "fx_map":
            name_ptr = struct.unpack_from("<I", raw, 0)[0]
            if name_ptr not in (0, 0xFFFFFFFF):
                decoded = _xor_bytes(raw, FX_MAP_XOR_KEY)
                self.in_place_patches.append((start_pos, decoded))
                self.stats["fx_map_decoded"] += 1
                return decoded
        elif name == "com_map":
            name_ptr = struct.unpack_from("<I", raw, 0)[0]
            if name_ptr not in (0, 0xFFFFFFFF):
                if raw == COM_MAP_ENC_PREFIX:
                    decoded = struct.pack("<iIIi", -1, 1, 2, -1)
                    self.in_place_patches.append((start_pos, decoded))
                    self.stats["com_map_decoded"] += 1
                    return decoded
                raise ValueError(f"Unknown encrypted com_map header at {hex(start_pos)}: {raw.hex()}")
        return raw

    def _run_table(
        self,
        name: str,
        ctx_stack: list[tuple[bytearray, int | None]],
        struct_buf: bytearray | None = None,
        elem_idx: int = 0,
        base_file_off: int | None = None,
    ) -> None:
        lines = self.tables[name]
        has_self = bool(lines and lines[0].startswith("SELF"))
        pushed_no_self = False
        if struct_buf is not None and not has_self:
            ctx_stack.append((struct_buf, base_file_off))
            pushed_no_self = True

        cond_stack: list[bool | None] = []
        rawfile_info = None

        for i, line in enumerate(lines):
            parts = line.split("|")
            op = parts[0]

            if op == "IF":
                active = all(cond_stack) if cond_stack else True
                cond_stack.append(bool(self._eval_expr(parts[1], ctx_stack, elem_idx)) if active else None)
                continue
            if op == "ELSE":
                if cond_stack[-1] is not None:
                    cond_stack[-1] = not cond_stack[-1]
                continue
            if op == "ENDIF":
                cond_stack.pop()
                continue
            if cond_stack and not all(bool(x) for x in cond_stack):
                continue

            blk_entry = self.blocks.get((name, i))

            if op == "SELF":
                sz = int(parts[1], 16)
                if struct_buf is None:
                    if blk_entry:
                        self._push_block(blk_entry[1])
                        self._align_block(blk_entry[2])
                    start_pos = self.pos
                    raw = self._decode_special_struct(name, self._read_bytes(sz), start_pos)
                    if name == "rawfile":
                        comp_len, raw_len = struct.unpack_from("<II", raw, 4)
                        if comp_len == 0 and raw_len > 0:
                            rawfile_info = (start_pos, raw_len)
                    if blk_entry:
                        self._pop_block()
                    ctx_stack.append((bytearray(raw), start_pos))
                else:
                    ctx_stack.append((struct_buf, base_file_off))

            elif op == "AT":
                off, sub = int(parts[1], 16), parts[2]
                if blk_entry:
                    self._push_block(blk_entry[1])
                    self._align_block(blk_entry[2])
                cur_buf, base = ctx_stack[-1]
                self._run_table(
                    sub,
                    ctx_stack,
                    struct_buf=cur_buf[off:],
                    elem_idx=elem_idx,
                    base_file_off=(base + off if base is not None else None),
                )
                if blk_entry:
                    self._pop_block()

            elif op in ("SUB", "SUB*", "SUB+"):
                off, sub = int(parts[1], 16), parts[2]
                cur_buf, base = ctx_stack[-1]
                ptr = self._fix_heap_ptr(struct.unpack_from("<I", cur_buf, off)[0], base, off, f"{name}.{op}")
                if ptr == 0xFFFFFFFF:
                    if blk_entry:
                        self._push_block(blk_entry[1])
                        self._align_block(blk_entry[2])
                    self._run_table(sub, ctx_stack)
                    if blk_entry:
                        self._pop_block()
                elif ptr == 0xFFFFFFFE:
                    self._push_block(3)
                    self._align_block(4)
                    self._read_bytes(4)
                    self._pop_block()
                elif ptr != 0:
                    self._check_backref(ptr, "SUB", name)

            elif op == "STR":
                off = int(parts[1], 16)
                cur_buf, base = ctx_stack[-1]
                ptr = self._fix_heap_ptr(struct.unpack_from("<I", cur_buf, off)[0], base, off, f"{name}.STR")
                if ptr == 0xFFFFFFFF:
                    if blk_entry:
                        self._push_block(blk_entry[1])
                        self._align_block(blk_entry[2])
                    self._read_cstr()
                    if blk_entry:
                        self._pop_block()
                elif ptr != 0:
                    self._check_backref(ptr, "STR", name)

            elif op == "ASSET":
                off, atype = int(parts[1], 16), parts[2]
                cur_buf, base = ctx_stack[-1]
                ptr = self._fix_heap_ptr(struct.unpack_from("<I", cur_buf, off)[0], base, off, f"{name}.ASSET")
                if ptr == 0xFFFFFFFF:
                    if blk_entry:
                        self._push_block(blk_entry[1])
                        self._align_block(blk_entry[2])
                    self._push_block(0)
                    self._align_block(4)
                    self._run_table(atype, ctx_stack)
                    self._pop_block()
                    if blk_entry:
                        self._pop_block()
                elif ptr == 0xFFFFFFFE:
                    self._push_block(3)
                    self._align_block(4)
                    self._read_bytes(4)
                    self._pop_block()
                elif ptr != 0:
                    self._check_backref(ptr, "ASSET", name)

            elif op in ("LIST", "LIST+"):
                off = int(parts[1], 16)
                cnt = self._eval_expr(parts[2], ctx_stack, elem_idx)
                elem_sz = int(parts[3], 16)
                sub = parts[4]
                cur_buf, base = ctx_stack[-1]
                ptr = self._fix_heap_ptr(struct.unpack_from("<I", cur_buf, off)[0], base, off, f"{name}.{op}")
                if ptr == 0xFFFFFFFF:
                    if blk_entry:
                        self._push_block(blk_entry[1])
                        if cnt > 0 or (name, i) in self.empties:
                            self._align_block(blk_entry[2])
                    if cnt > 0:
                        arr_start = self.pos
                        arr_buf = bytearray(self._read_bytes(cnt * elem_sz))
                        for idx in range(cnt):
                            elem_view = arr_buf[idx * elem_sz:(idx + 1) * elem_sz]
                            self._run_table(
                                sub,
                                ctx_stack,
                                struct_buf=elem_view,
                                elem_idx=idx,
                                base_file_off=arr_start + idx * elem_sz,
                            )
                    if blk_entry:
                        self._pop_block()
                elif ptr != 0:
                    self._check_backref(ptr, "LIST", name)

            elif op in ("BYTES", "BYTES+", "BYTES*"):
                off = int(parts[1], 16)
                cnt = self._eval_expr(parts[2], ctx_stack, elem_idx)
                cur_buf, base = ctx_stack[-1]
                ptr = self._fix_heap_ptr(struct.unpack_from("<I", cur_buf, off)[0], base, off, f"{name}.{op}")
                if ptr == 0xFFFFFFFF:
                    if blk_entry:
                        self._push_block(blk_entry[1])
                        if cnt > 0 or (name, i) in self.empties:
                            self._align_block(blk_entry[2])
                    if rawfile_info is not None and off == 0xC and cnt == 0:
                        rf_struct_off, raw_len = rawfile_info
                        data_off = self.pos
                        self._read_bytes(raw_len + 1)
                        self.rawfile_edits.append((rf_struct_off, data_off, raw_len))
                        self.last_bytes_buf = b""
                    else:
                        self.last_bytes_buf = self._read_bytes(cnt) if cnt > 0 else b""
                    if self.marks.get("pending_mark") == "vfe1e3c_44":
                        self.mark_bufs["vfe1e3c_44"] = self.last_bytes_buf
                        self.marks["pending_mark"] = None
                    if blk_entry:
                        self._pop_block()
                elif ptr != 0:
                    self._check_backref(ptr, "BYTES", name)

            elif op == "READ":
                cnt = self._eval_expr(parts[1], ctx_stack, elem_idx)
                if blk_entry:
                    self._push_block(blk_entry[1])
                    self._align_block(blk_entry[2])
                if cnt > 0:
                    self._read_bytes(cnt)
                if blk_entry:
                    self._pop_block()

            elif op == "MARK":
                if parts[1] == "vfe1e3c_44":
                    self.marks["pending_mark"] = "vfe1e3c_44"

            elif op == "ARRAY":
                cnt = self._eval_expr(parts[1], ctx_stack, elem_idx)
                elem_sz = int(parts[2], 16)
                sub = parts[3]
                if blk_entry:
                    self._push_block(blk_entry[1])
                    self._align_block(blk_entry[2])
                if cnt > 0:
                    arr_start = self.pos
                    arr_buf = bytearray(self._read_bytes(cnt * elem_sz))
                    for idx in range(cnt):
                        elem_view = arr_buf[idx * elem_sz:(idx + 1) * elem_sz]
                        self._run_table(
                            sub,
                            ctx_stack,
                            struct_buf=elem_view,
                            elem_idx=idx,
                            base_file_off=arr_start + idx * elem_sz,
                        )
                if blk_entry:
                    self._pop_block()

            else:
                raise ValueError(f"Unknown table op {op!r} in {name}")

        if has_self or pushed_no_self:
            ctx_stack.pop()

    def convert(self) -> bytes:
        """Walk the entire zone, apply all compatibility patches, and return rewritten zone bytes."""
        str_cnt, strs_ptr, asset_cnt, assets_ptr = struct.unpack_from("<IiIi", self.data, self.pos)
        self.pos += 16

        self._push_block(3)
        if strs_ptr == -1:
            str_ptrs = struct.unpack_from(f"<{str_cnt}i", self.data, self.pos)
            self.pos += 4 * str_cnt
            self.block_cursors[3] += 4 * str_cnt
            for p in str_ptrs:
                if p == -1:
                    self._read_cstr()
        self._pop_block()

        self._push_block(3)
        self._align_block(4)
        assets = []
        if assets_ptr == -1:
            for _ in range(asset_cnt):
                assets.append(struct.unpack_from("<Ii", self.data, self.pos))
                self.pos += 8
                self.block_cursors[3] += 8

        for idx, (atype, ptr) in enumerate(assets):
            tname = self.names[str(atype)]
            self.in_asset = f"{idx} ({tname})"
            if ptr == -1:
                self._push_block(0)
                self._align_block(4)
                self._run_table(tname, [])
                self._pop_block()

        if self.pos != len(self.data):
            raise ValueError(
                f"Zone walk ended at {hex(self.pos)} instead of EOF {hex(len(self.data))}"
            )

        for off, new_bytes in self.in_place_patches:
            self.data[off:off + len(new_bytes)] = new_bytes

        # Apply rawfile compression edits from end to start so earlier offsets remain valid.
        total_delta = 0
        for struct_off, data_off, raw_len in sorted(self.rawfile_edits, reverse=True):
            payload = bytes(self.data[data_off:data_off + raw_len])
            comp = zlib.compress(payload, 9)
            struct.pack_into("<I", self.data, struct_off + 4, len(comp))
            self.data[data_off:data_off + raw_len + 1] = comp
            total_delta += len(comp) - (raw_len + 1)
            self.stats["rawfiles_compressed"] += 1

        if total_delta != 0:
            self.xfile_size = len(self.data) - 44
            self.block_sizes[3] += total_delta
            struct.pack_into("<11I", self.data, 0, self.xfile_size, self.external_size, *self.block_sizes)

        return bytes(self.data)


def wrap_unsigned_iw5_ff(zone_bytes: bytes) -> bytes:
    """Wrap a decompressed IW5 zone in a standard unsigned IW5 fastfile container."""
    header = b"IWffu100" + struct.pack("<IB8s", 1, 0, b"\x00" * 8)
    return header + zlib.compress(zone_bytes, 6)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert ZoneTool IW5 zone to standard unsigned IW5 .ff")
    parser.add_argument("src_zone", help="Path to decompressed ZoneTool .zone file")
    parser.add_argument("out_ff", help="Path to output standard unsigned IW5 .ff file")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed conversion log")
    args = parser.parse_args(argv)

    with open(args.src_zone, "rb") as f:
        zone_data = f.read()

    converter = ZoneConverter(zone_data, verbose=args.verbose)
    rewritten = converter.convert()
    ff_bytes = wrap_unsigned_iw5_ff(rewritten)

    out_dir = os.path.dirname(os.path.abspath(args.out_ff))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.out_ff, "wb") as f:
        f.write(ff_bytes)

    print(
        f"Converted {args.src_zone} -> {args.out_ff} "
        f"(zone {len(rewritten)} bytes, ff {len(ff_bytes)} bytes, stats={converter.stats})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
