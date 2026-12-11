CharForge - MMD (PMX) character -> BO2 MP player model (verified in game, 2026-11-07; updated 2026-12-03)
=============================================================================
(See README.md for full Chinese onboarding, template dumping, and stranger-usable setup.)

Workflow + pitfalls: skill skills/bo2-player-model/SKILL.md. Detail docs in the skill folder:
  reference/config_keys.md (every config key + defaults), reference/limits.md (engine hard limits),
  reference/snowbreak_extract.md (UE4 game extraction), reference/physics.md (baked chains),
  reference/mods_inventory.md (status notes), cases/*.md (research case studies).
UE4 extraction scripts: tools/SnowExtract/README.md (and README.txt).
Defaults for new characters: skeleton {"shoulder":0.6,"hip":0.5,"neck":1.0,"spine":1.0},
torso_depth 1.2, arm_thick 1.15, NO physics chains, joint_fix + prune_face for game-extracted models.

Build + install (Python 3.10+ + Pillow + numpy; Blender for LODs):
  python charforge.py info --pmx <model.pmx>      check required bones, per-material verts, suggest --parts
  python charforge.py build --config examples/charforge/example_character.json      (or --pmx/--name/--parts/--factions ...)
  python charforge.py install --name <char_name>
    -> storage\t6\mods\mp_<name>\mod.ff + mod.iwd + mod.json
    -> installed.json (registry: mod -> characters/factions) + storage\t6\scripts\mp\charforge.gsc
  python charforge.py uninstall --name <char_name>   (keeps the game's player data in the mod folder)
  python charforge.py install-merged --mod mp_<pack_name> --names char_a,char_b,...
    -> several packages linked into ONE mod (work/_merged_<mod>/); refuses while the game runs.
  Config "classes": ["assault"|"smg"|"sniper"|"shotgun"|"lmg"] = replace only those classes of the listed
  factions (stock bodytypes default/smg/rifle/spread/mg, chosen from the primary weapon class); [] = all.
  WeaponForge can merge any built package (work\<name>\character.json) into mp_weaponforge (UI checkbox).

Character config (see examples/charforge/example_character.json and examples/README.md):
pmx (relative to the json), name, label, factions (seals fbi isa pmc pla cd; game[team] names,
weather variants included), parts, scale, tex, torso_depth, arm_thick,
materials: {<ascii material>: {"normal": path|"", "flip_green": bool, "ilm": path, "kind": str}}.
User supplies their own PMX + textures (no third-party models are shipped in this repository).

Preview (reads glTF, e.g. Unlinker readback of the built mod.ff):
  python preview.py out.png front|side|back|vh "a.gltf+b.gltf" [stock.gltf] [--tex work\<name>] [--bones] [--pose bone=x,y,z ...]

How it works
- Skeletons: templates\ = stock SEAL assault body (102 bones) and longsleeve viewhands, dumped with OAT
  from your own BO2 install (see README.md).
- PMX bones are mapped to COD bones (pmx names -> pelvis/back_low/back_mid/j_spine4/neck/head/... like the
  stock skin uses); physics bones inherit the nearest mapped ancestor; long hair below the neck -> j_spine4.
- The mesh is re-posed into the stock bind pose per bone (rotate + stretch along the bone), so stock
  animations apply unchanged. Head and feet are only translated.
- Engine limit: an animated xmodel LOD may have at most 32767 verts (OAT error). The body is split into a
  main model (setmodel, gets hit detection: must hold head + limbs) and extra parts attached skinned with
  attach(part, "", 1).
- Engine limit (tested in game): an entity's DObj may have at most 160 bones, and every attached model's
  bones count (also duplicates of the body's). Attachments are therefore written with a pruned skeleton:
  only weighted bones + their ancestors (e.g. body 102 + 26 + 13 = 141).
  The held weapon (world model + attachment models, up to ~8+ bones), stowed riot shield (10) and
  carried sentry (15) count too: 158 crashed on spawn. build requires body+attachments <= 130
  -> put every material with hand weights (info: hands column) into part 0.
- Images: OAT T6 Linker reads .iwi only. Pillow writes DDS (DXT1 color, BC5 flat normal - patched to
  DXGI 83 BC5_UNORM, DXT5 spec), OAT ImageConverter --t6 converts to .iwi.
- Images in the built ff carry NO pixel data: the zone has ">iwd,mod", Linker writes mod.iwd (zip with
  images/*.iwi) and it must sit next to mod.ff. Without it every texture renders black (tested in game).
- Materials: clone of stock mc/mtl_c_usa_mp_seal6_ass_vest (techset mc_sw4_3d_char_cloth, from common_mp).
  Thermal (settled 2026-11-13): opaque materials point thermalMaterial at the stock patch_mp reference
  mc/mtl_c_usa_secserv_sam_head_thermal (no pixels packed); env CHARFORGE_THERMAL=own|white|char switches
  to the diagnostic variants. Rebuild + reinstall old mods to get thermal.
- The GSC replacefunc()s maps/mp/teams/_teams::set_player_model (all callers: class, bots, wager).

- Winding: conv_point mirrors MMD->glTF, so every triangle is reversed; the build checks that >=90% of
  triangles face along their vertex normals (stock SEAL: 99.6%). Wrong winding = inside-out model in game.
- LODs: Blender (headless, blender_lod.py) collapse-decimates lod0 to 0.35 / 0.15 / 0.06, switch distances
  300 / 600 / 900 / 11033 like the stock body. The engine has a skinned-vertex cache and handles overflow
  by forcing lower LODs (r_skinnedCacheOverflowLod*); with a single LOD the models flickered.

- Hitboxes (hitbox.py, runs after Linker): OAT computes XBoneInfo in model space incl. the origin while the
  engine reads it in bone space, and fills partClassification from the SP csv -> in game hits landed on the
  hair and there were no headshots. Stock bodies have no collSurfs; hits use 20 hand-made bone-space boxes
  (pelvis, back_low, back_mid, neck, head, j_helmet, clavicles, shoulders, elbows, wrists, hips, knees,
  ankles) + a full MP partClassification. hitbox.py decrypts mod.ff (t6ff.py: Salsa20 + SHA1-chained IV,
  4 streams, raw deflate), copies both arrays by bone name from c_usa_mp_seal6_assault_fb
  (faction_seals_mp.ff), zeroes the attachments' boxes, repacks as TAffu100 and verifies.
  Container rules (tested: a near-miss crashed the game on "Loading fastfile mod"): 0x7FC0 bytes of
  plaintext per chunk, raw deflate level 9; end = zero-pad to 64 bytes + one more 64-byte zero block
  (its first dword is the terminator). The Salsa20 IV comes from the ZONE FILE NAME: a mod.ff renamed to
  anything else no longer decrypts (OAT: "inflate of stream 1 failed").
  hitbox.py refuses to patch unless t6ff.pack reproduces the Linker's mod.ff byte for byte.
  Speed (2026-11-09): t6ff's Salsa20 runs many blocks at once in big-int lanes (~20 MB/s, pure stdlib;
  python -I t6ff.py selftest); hitbox.patch_many patches every character of a merged mod with ONE
  unpack/repack; the stock boxes are cached in work/_hitbox_stock_cache.json (keyed by the stock ff's
  size + mtime). 10 characters: ~7 s (was ~90 s per character).
- Physics bake cache: work/_phys_cache/<name>/ (key.json + xanim/), keyed by SHA1 of the lod0 glTF, the
  chains config, the stock anims and the code (physbake.py, charforge.py, AnimForge xanim.py). Unchanged
  inputs skip the simulation. CHARFORGE_NO_PHYS_CACHE=1 forces a re-bake.
- Shape: --torso-depth (front-back of pelvis..chest, default 1.2), --arm-thick (default 1.15).
- Skeleton (config only): "skeleton": {"shoulder": 0..1, "hip": 0..1, "neck": 0..1} moves the body's bind-pose
  joints toward the PMX proportions (0 = stock). shoulder is applied to the MESH only (bones stay stock): with
  moved shoulder bones the left hand was ~4 in off the gun in game (T6 has no standing/crouching left-hand IK).
  T6 adds anim translations as offsets to each model's own XModel.trans (stock body anims only translate
  root/tag/helper bones), so stock anims keep the proportions.
  Per character only; viewhands unchanged; omitted = byte-identical to before.

Verified in game: loading, textures, facing, no flicker, animations, ragdoll, first-person arms,
headshots + per-limb hit locations (games_mp.log: MOD_HEAD_SHOT;head, torso_mid, ...), hair not hittable,
torso/arm thickness; per-faction replacement, normal + spec maps, stand-alone mod and
WeaponForge-merged mp_weaponforge, plus face_rig + face_anims. Not done: skin shader; physics only exists
as baked playback-only chains (see skills/bo2-player-model/reference/physics.md; default is no physics).

Config keys added after the first version (all byte-identical to the old output when omitted; full table in
skills/bo2-player-model/reference/config_keys.md): classes, skeleton.{spine,legs,shoulder_bone,arm_bone},
long_hair, head_bones, bone_rules{prefix|match,skin,place}, wrap (dict or ordered list; keep, bones), foot_lift,
push, move, drop, hand_scale, thumb_slim/thumb_in/vh_arm_thick, lod_keep, joint_fix, prune_face,
face_rig/face_anims/face_donor, chains(+sim), copy_weights/viewhands_pmx,
materials.<m>.{alpha blend|test|unlit|unlit_opaque, two_sided, color, glow, kind, normal, flip_green, ilm}.
Commands: info | build | install | uninstall | install-merged (--mod --names).

Research / preview tools (research\): charpanel\ (CharPose Blender panel: prep.py <name>... then charpanel_build),
joints\ (pose.py, render_joints.py, bend_metric.py, profile.py ... joint_fix research), skelcmp\ (skeleton vs stock),
shoulderB\ (shoulder-width experiment), phys\ (delta_tools, physbake prototypes), mat_alpha.py, pmxsheet.py
(source PMX material sheet), matsheet.py (build product sheet), clip.py, hand_err.py (left-hand deviation: must be 0.00).

- Factions (charpack.py + generated charforge.gsc): the replaced set_player_model checks
  game[team] (after the stock multiteam team7/team8 -> allies mapping); listed factions get the character,
  every other faction calls the stock game["set_player_model"][team][bodytype] as before.
- Normal maps: <prefix>_*norm* next to the colour texture or "normal" in the config; green channel
  convention detected by the curl test (corr(d nx/dy, d ny/dx): stock SEAL maps +0.4..+0.8; DX-convention
  cloth maps around -0.45 -> auto-flipped, GL-convention hair maps around +0.78 -> kept). BC5. OAT computes
  tangents itself (binormal sign +-1 seen in the zone), glTF TANGENT is not read.
- Spec maps: DXT5, RGB = level, A = gloss, generated per material kind (skin 28/36, eye 80/170,
  hair 28+0.12*lum / 80, cloth from the toon ILM map: B = crease detail -> 22..60 / 30..60, G>128 = metal
  trims -> 150/150). Stock SEAL gear is ~50 / 25..65.

Files: charforge.py (convert/build/install/uninstall/info), charpack.py (packages, registry, GSC,
merge API for WeaponForge), characters\*.json (user character configs, not shipped), sources\ (user model
sources, not shipped), pmx.py (PMX reader), blender_lod.py (run inside Blender), hitbox.py (stock hitboxes),
t6ff.py (fastfile unpack/pack), t6xmodel.py (XModel locator), preview.py (PIL renderer),
faction_sheet.py + blender_render.py (stock faction contact sheets, Blender Workbench, LOD0),
templates\ (user-dumped stock SEAL skeletons + material), work\<name>\ (build output, safe to delete).
