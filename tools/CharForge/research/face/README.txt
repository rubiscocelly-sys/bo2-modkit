Face expression research (2026-12-03). Write-up: skills/bo2-player-model/cases/face_research.md (or CharForge README.md).

stock_scripts\     gsc-tool decompiles of the stock face system (dumped locally from common_mp / patch_mp):
                   _serverfaceanim_mp.gsc, _clientfaceanim_mp.csc, _face_utility_mp.csc,
                   _callbacks.csc, _callbacksetup.gsc, _load.csc, _load_mp.gsc (= maps/mp/_load.gsc)
stock_pf_xanim\    the 6 stock face xanims (Unlinker raw, delta format -> read with physbake.split)
pf_tracks.txt      per-bone rotation / translation range of each pf_* anim
multiplayer.atr    stock MP anim tree (head : client separate { pf_* })
pmxmorph.py        pmx.load + morph section reader (UE4-extracted PMX have 0 morphs; face is bone-rigged)
