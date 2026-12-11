tools/MW3Port/ref -- reference inputs required by MW3Port (NOT shipped in this repository; dump locally from your own BO2 & MW3 installs).
Path constant: tools/paths.py -> paths.MW3_REF; build_mod.py uses RED = MW3_REF, REF = MW3_REF\acr_model_swap.

Expected layout (generated locally via OAT Unlinker from <BO2_GAME>\zone\all\common_mp.ff and <MW3_GAME>):
  acr_model_swap\ref_materials           stock BO2 material json (hk416 / usrpg / smaw templates, ...)
  acr_model_swap\ref_gltf\xmodel         stock BO2 xmodel json (skeleton / tag templates)
  acr_model_swap\ref_gltf\model_export   stock hk416 view + 9 attachment view models (glTF, embedded data;
                                         used by bo2_only.py and attach_preview.py)
  iwi_fixed                              ACR colour / normal iwi in BO2 format (mp_acr_mw3)
  mw3_weapon_stats\mw3_weapons_full.json MW3 weapondef values (used by build_mod.py STAT_COPY)

See tools/MW3Port/README.md for extraction commands.
