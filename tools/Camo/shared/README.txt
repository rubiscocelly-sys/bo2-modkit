tools/Camo/shared -- shared inputs of the camo builds (Camo/blackgold, bluewhite, redwhite, whitegold)
and MW3Port/hud_icons.py.
Paths come from tools/paths.py (CAMO_SHARED / CAMO_STOCK / CAMO_TABLES / CAMO_GUN_MODELS).

Shipped in this repo:
  dxt.py                       DXT1 / DXT5 / BC5 encoder + DDS writer with mips (Pillow cannot write DXT)

User-dumped from your own legal BO2 install (NOT shipped; see tools/Camo/README.md for Unlinker commands):
  stock\patch_camo_assets\camo 48 stock camo_<gun>.json (common_patch_mp.ff, OAT Unlinker dump)
  stock\common_mp_mtl\...      mtl_weapon_camo_gold.json (template for every new camo material)
  stock\common_mp_img\images   camo_gold_nml.dds
  stock\patch_mp_img\images    camo_etching_nml.dds (512 normal, black/white gold A layer)
  stock\shared_dds             camo_code_nml.dds, ~-gcamo_code_spc.dds (shared images that must also go into
                               mod.iwd); the camo builds run ImageConverter here, so .iwi files appear next to them
  tables\mp                    patch_mp.ff stringtables (weaponoptions.csv, attachmenttable.csv, ...)
  gun_models\                  optional stock weapon .glb dumps for Blender preview scripts
