# ZoneTool IW5 (`mp_shipment.ff`) Format Analysis & Conversion Report

## Header

The source fastfile (`<MW3_GAME>\storage\iw5\usermaps\mp_shipment\mp_shipment.ff`) was built with ZoneTool (Plutonium IW5) and uses a non-standard outer container compared to stock unsigned IW5 fastfiles:

| Field | Offset | Stock Unsigned IW5 `.ff` | ZoneTool `mp_shipment.ff` |
|---|---:|---|---|
| Magic | `0x00` | `IWffu100` (8 bytes) | `IWffu100` (8 bytes) |
| Format version | `0x08` | `1` (`0x00000001`, u32 LE) | `2000` (`0x000007d0`, u32 LE) |
| Flags / Timestamp | `0x0C` | 9 zero bytes (`allowOnlineUpdate = 0`, 8-byte `FILETIME = 0`) | 9 zero bytes |
| Compressed payload | `0x15` | Single **zlib** deflate stream (`0x78 ...`) | Single **Zstandard (`zstd`)** frame (`0x28 0xB5 0x2F 0xFD`) |

Decompressing the zstd frame yields `mp_shipment.zone` (`24,521,024` bytes = `0x1762940`). Inside the decompressed zone, the 44-byte `XFile` header matches standard IW5 (`iw5x86`, 9 blocks):

- `XFile.size` (`0x00`): `0x1762914` (`24,520,980` = `len(zone) - 44`)
- `XFile.externalSize` (`0x04`): `0x0`
- `XFile.blockSize[0..8]` (`0x08..0x2B`):
  - `0` (temp): `0x4db388`
  - `1` (unused): `0x0`
  - `2` (runtime, zero-filled, not stored in stream): `0xd230`
  - `3` (virtual): `0x9dac5f`
  - `4` (unused): `0x0`
  - `5` (unused): `0x0`
  - `6` (vertex): `0x7aa6e0`
  - `7` (index): `0x104970`
  - `8` (script): `0x0`
- `XAssetList` (`0x2C..0x3B`): `stringCount = 219`, `strings = -1`, `assetCount = 2085`, `assets = -1`.
- Asset type numbering matches stock `iw5x86` (`types.json`), with 18 distinct types (`physpreset`, `phys_collmap`, `xmodelsurfs`, `xmodel`, `material`, `pixelshader`, `vertexshader`, `vertexdecl`, `techset`, `image`, `col_map_mp`, `com_map`, `glass_map`, `map_ents`, `fx_map`, `gfx_map`, `fx`, `rawfile`).
- `XAsset` array starts at `0x1072` (`4210`, immediately after the 219 NUL-terminated script strings, without 2 bytes of file padding). Backrefs inside the zone (e.g., `0x3000103d` in the first `techset`, pointing to `XAsset[0].header` at virtual offset `0x103c`) confirm that ZoneTool aligns block 3's **in-memory** cursor (`0x1036 -> 0x1038`) without inserting padding bytes into the file stream, matching `iw5mp.exe` (`DB_AllocStreamPos`) and OAT/GrayWolf stream readers.

## Difference

Walking `mp_shipment.zone` against the `iw5x86` profile (`<GRAYWOLF>/zonekit/profiles/iw5x86/`) identified **four** ZoneTool serialization differences that caused OAT 0.34.1 (`Zone tried to reference invalid block 11`) and GrayWolf 0.13.0 (`not walked to its end`) to fail on the raw re-wrapped fastfile:

1. **64-byte XOR obfuscation on `techset`, `fx_map`, and `com_map` struct headers**
   - **`techset` (`MaterialTechniqueSet`, 41 assets, `0xe4` = 228 bytes each)**: The first asset where OAT fails is asset #24 (`wc_ocean_foam_detail_flatn`) at zone offset `0xd921`. Its `0xe4`-byte struct header begins with `e6 b8 a4 b5 5b 69 03 02 ...` instead of `ff ff ff ff ...`, causing OAT to read `0xb5a4b8e6` (`(0xb5a4b8e6 - 1) >> 28 == 11`, i.e., `invalid block 11`). All 41 `techset` headers are XORed with a repeating 64-byte key (`19475b4a5b690302...3a5b6004045a1559`); the technique/pass/arg payloads immediately following (`0xda05` onward for asset #24) are unencrypted.
   - **`fx_map` (`FxWorld`, asset #1360 at `0xd211dd`, `0x74` = 116 bytes)**: The `0x74`-byte header begins with `ee fa c9 b6 32 4b 2a 19 ...`, XORed with a different repeating 64-byte key (`11053649324b2a19...29563c1d080b1b46`). Decoding yields `name = -1`, `firstActiveFx` (`+0x24`) = `0x0000ffff`, and all other fields `0`.
   - **`com_map` (`ComWorld`, asset #1361 at `0xd2126c`, `0x10` = 16 bytes)**: The 16-byte header is `fb ab cc f1 07 11 5b 4b 3d 59 4f 51 14 6d 50 05`, followed in plaintext by `"maps/mp/mp_shipment.d3dbsp\0"`, two `0x50`-byte `ComPrimaryLight` structs (`0xd21297..0xd21337`), and two empty `defName` strings (`00 00` at `0xd21337..0xd21339`) right before `image` #1362 (`sp_ambush_ft` at `0xd21339`). Thus the decoded `ComWorld` header is `{ name=-1, isInUse=1, primaryLightCount=2, primaryLights=-1 }`.

2. **Raw 32-bit ZoneTool heap pointers (`0x5bxxxxxx`–`0x5dxxxxxx`) left in inline pointer slots**
   - In 18 places across 3 struct types, ZoneTool serialized inline array data directly into the stream, but left a raw 32-bit process heap pointer (`0x5xxxxxxx`, which decodes as nonexistent block 4/5) instead of writing the inline sentinel `0xffffffff` (`-1`):
     - `phys_collmap` (`PhysGeomList.geoms` at `+0x08`): all 16 `phys_collmap` assets (`#1016` at `0x879300` with `0x5c2a134c` through `#2035` at `0x174592d` with `0x5d11b7c8`).
     - `col_map_mp` (`clipMap_t.staticModelList` at `+0x50`): asset `#1359` at `0xca09cb` has `0x5bb32c86` (`1343` `cStaticModel_s` entries follow inline).
     - `fx` (`FxElemDef.visuals.array` at `+0xBC`): asset `#1928` (`weather/fog_bog_a`, elem 1) at `0x16ca10d` has `0x5d09a54d` (`2` material pointers follow inline).
   - *(Note: `gfx_map` `GfxWorldDpvsStatic + 0x60` at `0x1243565` also contains `0x5c71edbe`, which is a runtime-only field ignored by IW5/OAT/GrayWolf zone loaders.)*

3. **Uncompressed trailing `rawfile` (`mp_shipment`, asset #2084 at `0x17628fd`)**
   - Stock IW5 `rawfile` assets store a zlib-compressed buffer with `compressedLen > 0`. Asset `#2084` (`"mp_shipment"`) has `compressedLen = 0`, `len = 38`, followed by the 39-byte NUL-terminated string `"Compiled using ZoneTool by RektInator.\0"` (`0x1762919..0x1762940`).
   - OAT handles `compressedLen == 0`, whereas GrayWolf's `iw5x86` walker only consumes `compressedLen` (`0`) bytes, leaving 39 unconsumed bytes at EOF and reporting `(not walked to its end)`.

4. **Re-wrapping container mismatch**
   - ZoneTool's `mp_shipment.ff` uses version `2000` + zstd rather than standard IW5 unsigned version `1` + zlib.

## Converter

`convert_zone.py` (`tools/MapPort/work/shipment/tools/convert_zone.py`) uses Python 3.10 standard library only (`argparse`, `base64`, `json`, `os`, `re`, `struct`, `sys`, `zlib`) with an embedded, zlib-compressed copy of the `iw5x86` stream profile (no external runtime file dependencies). It performs the following steps:

1. Reads the decompressed `.zone` (`XFile` header, `XAssetList`, 219 script strings, and 2,085 `XAsset` entries) and walks every inline asset from offset `0x519a` to `0x1762940`, validating block cursors and backref bounds against `XFile.blockSize[]`.
2. Decodes XORed `techset` (`41`), `fx_map` (`1`), and `com_map` (`1`) headers back to standard IW5 structs.
3. Replaces unconverted `0x5xxxxxxx` ZoneTool heap pointers in dereferenced `LIST`/`SUB`/`STR`/`ASSET`/`BYTES` slots with `0xffffffff` (`18` fixes).
4. Zlib-compresses any uncompressed `rawfile` (`compressedLen == 0`, `len > 0`) payload (`39 -> 46` bytes for `#2084`), updates `compressedLen`, and adjusts `XFile.size` and `XFile.blockSize[3]` by the byte-size delta (`+7`).
5. Wraps the rewritten zone (`24,521,031` bytes) with the standard 21-byte unsigned IW5 header (`IWffu100`, version `1`, 9 zero bytes) and zlib-deflate stream (`8,127,150` bytes).

**Limits**:
- Input must be the decompressed `.zone` (not the raw zstd `.ff`, as Python 3.10 lacks stdlib zstd).
- The `com_map` header decoder matches the `mp_shipment` encrypted prefix (`fbabccf1...`) and fails loudly on unknown encrypted `com_map` keys; similarly, unknown ZoneTool-encrypted asset types not present in `mp_shipment` (e.g., `weapon`, `sound`, `xanim`) would raise an invalid-backref error rather than silently corrupting the stream.
- All 2,085 assets are preserved (0 dropped).

## Result

- **Converter run** (`tools/MapPort/work/shipment/out/mp_shipment.ff`):
  - Rewritten zone: `24,521,031` bytes; output `.ff`: `8,127,150` bytes.
  - Patches applied: `techset_decoded=41`, `fx_map_decoded=1`, `com_map_decoded=1`, `heap_ptrs_fixed=18`, `rawfiles_compressed=1`.
- **OAT 0.34.1 `Unlinker.exe --no-color --list out\mp_shipment.ff`**:
  - Exit code `0`, `Finished with 0 warnings, 0 errors`, **2,085** assets listed:
    - `clipmap`: 1 (`maps/mp/mp_shipment.d3dbsp`)
    - `comworld`: 1 (`maps/mp/mp_shipment.d3dbsp`)
    - `fxworld`: 1 (`maps/mp/mp_shipment.d3dbsp`)
    - `gfxworld`: 1 (`maps/mp/mp_shipment.d3dbsp`)
    - `glassworld`: 1 (`maps/mp/mp_shipment.d3dbsp`)
    - `mapents`: 1 (`maps/mp/mp_shipment.d3dbsp`)
    - `fx`: 6, `image`: 600, `material`: 222, `physcollmap`: 16, `physpreset`: 15, `pixelshader`: 649, `rawfile`: 7, `techniqueset`: 41, `vertexdecl`: 11, `vertexshader`: 233, `xmodel`: 78, `xmodelsurfs`: 201.
- **GrayWolf 0.13.0 `disk-export ... --game mw3 --type map`**:
  - `export end: 1/1 zones read to their end, 1 files written` (`mp_shipment` zone opened in 74 ms).
  - Exported 13 files into `gw_verify/mw3/`:
    - `maps/mp_shipment.glb` (`10,821,820` bytes)
    - `maps/mp_shipment.map_ents` (`37,424` bytes)
    - `maps/mp_shipment.materials.json` (`166,006` bytes)
    - `maps/mp_shipment_import.py` (`79,026` bytes)
    - `models/com_plasticcase_green_big_us_dirt/*` (4 files pulled from `mp_alpha`) + `images/*.png` (3 files pulled from `mp_alpha`/`berlin`) + `export.log` + `failures.txt` (433 map image entries without pixels in MW3 stock `.iwd`s because `mp_shipment`'s custom `.iwd` is not in MW3 `main/`).
- **Acceptance script (`python -I tools/MapPort\checks\check.py S`)**:
  - `convert_zone.py` succeeded, OAT `--list` succeeded with 0 errors and all 2,085 assets listed, and GrayWolf wrote 13 files (`GrayWolf wrote 13 files`).
  - `check.py S` exited with code `1` on one threshold check: `OAT list: only 222 material (expect >= 500)`, because the source `mp_shipment.zone` itself contains only `222` `material` assets (type `5:222` in the source `XAsset` histogram; 0 assets were dropped).
