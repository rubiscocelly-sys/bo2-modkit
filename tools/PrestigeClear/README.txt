PrestigeClear - Prestige Master (prestige 11) rank icon -> fully transparent. mod = mp_prestigeclear
Assets (code_post_gfx_mp.ff): rank_prestige_11_128 (128 DXT5) / rank_prestige_11 (32 DXT3+mips) + materials
rank_prestige11_128 / rank_prestige11 (alpha-blend).
Build: python -I build.py [--no-install] (auto-dumps stock files into work/dump/ on first run).
Merge into WeaponForge: python -I merge_into_wf.py (edits tools/WeaponForge/profile.json merge_mods).
Status: user-tested OK in game (2026-11-28). See tools/PrestigeClear/README.md for details.
