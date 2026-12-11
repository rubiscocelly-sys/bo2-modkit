MenuMusic - BO2 soundbank (.sabs) music extractor (Python 3 stdlib only, zero external deps)
Usage: python -I sabs_extract.py <BO2_GAME>\sound\<file.sabs> <outdir>
Dumps every embedded 48 kHz FLAC stream (filename = alias-name hash id).
Header: u32 x16, [2]=entry size 20, [10]=entry table offset, [12]=checksum offset.
Entry = id,size,offset,frames,cfg (u32 each).
Example: <BO2_GAME>\sound\spl_code_post_gfx.all.sabs id cfe56feb, 205.9 s stereo (same length as OST 45. Adrenaline).
Only matched by duration, not by ear. Re-packing .sabs / replacing in-game music is not implemented yet.
See tools/MenuMusic/README.md for Chinese guide.
