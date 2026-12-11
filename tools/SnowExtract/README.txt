SnowExtract - extract UE4.26 (Snowbreak) character models for CharForge
=======================================================================
(See README.md for .NET 10 build instructions, BO2_SNOW_PAKS config, and legal notice.)

Full technical reference (pak mounting flags, AppearID rule, face socket matrix, UseUV1 / TwoSided /
uncensor pak / twist-bone checks, burst-outfit mechanism, material library locations):
  skills/bo2-player-model/reference/snowbreak_extract.md
Workflow for building a BO2 mod from an extracted model: skills/bo2-player-model/SKILL.md

Core
  SnowExtract.dll (build locally from Program.cs / SnowExtract.csproj into bin\out with .NET 10 SDK;
      uses CUE4Parse 1.2.2):
      dotnet bin\out\SnowExtract.dll list|export|json|raw <PaksDir> <regex> [out]
      [--aes 0x..] [--game GAME_UE4_26] [--parse-game GAME_Snowbreak]
      (json = any asset's properties as JSON; raw = non-uasset files such as config txt / Lua)
  se.py        wrapper: python -I se.py [--mods] list|export|json|raw <regex> [outDir]. Supplies the user-provided
               AES key from aes_key.txt (never printed; not shipped); Paks dir comes from paths.SNOW_PAKS
               (BO2_SNOW_PAKS / tools/config.local.json); --mods = Paks\mods (unencrypted, UE4.26).
  aes_key.txt  user-supplied local AES key file for encrypted base paks (not shipped; never print or commit).

Model conversion
  gltf2pmx.py  glTF (body + face + --share parts) -> PMX with MMD bone names. Options --matrix/--parent (face),
               --share, --uv1 <material regex>, --static "<glb>|<node>|quat|t cm|scale|<material>". Must check
               afterwards: left wrist x > 0 (one mirror is required).
  face_socket.py <body.glb> <skeleton json> -> 12-number face matrix from socket_face01 (borrow another skin's
               matrix of the same character if the skeleton has none; check a forehead close-up).
  facereg.py   (Blender) register a face glb against a PMX.
  fxbake.py    bake unlit VFX materials (lv2_fx* / lv2_prop*) into RGBA textures; v4 params
               --white 0.05 --white-mix 0.45 --exposure 0.4.

Batch extraction (outputs to paths.MATERIAL / CharForge work directories)
  dorm_extract.py / dorm_suits.py     dorm outfits and extra suits (51 massage, 60 towel, 80 beach, 90/91 arcade)
  card_extract.py                     default combat outfit batch extraction
  skin_extract.py                     skin batch extraction
  dorm_overview.py / dorm_overview_suits.py   contact sheets of the dorm trees
  girl_preview.py                     per-character preview sheets; render cache is not invalidated on PMX rebuild
                                      - move old *_front/back.png away first.

Preview / rendering (Blender)
  render_pmx.py    EEVEE front/back renders of PMX (list file; optional 3rd column = CharForge config)
  render_glb.py    glb preview with FACEM=<matrix>, ZOOM=1 for head close-ups
  (bin\, obj\ = local build output of SnowExtract.dll, not shipped.)
