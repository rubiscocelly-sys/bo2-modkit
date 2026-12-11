"""MW3 weapon sounds -> a BO2 sound bank inside the mod (used by build_mod.py and pack_anims.py).
ACR tested in game 2026-11-18: fire, silencer, dry fire, reload foley OK. Find MW3 aliases with mw3_aliases.py.

MW3 side (2026-11-18): the wavs were cut out of the retail zone\\chinese\\common.ff (素材\\iw5\\sound,
INDEX.md there). Alias -> wav and pitch/volume were read from the MW3 snd_alias_list records in the
decompressed zone (each list: name, 0x70-byte snd_alias_t, then an inline SoundFile + loadedsound when the
wav is first used; later uses are zone pointers). Fire: weap_magpul_fire_plr is a pointer, its family
(weap_magpul_fire_aki, same mixer) uses weapons/magpul/weap_magpul_slst_4b.wav (the only stereo magpul shot).
Silencer: iw5_acr_mp soundOverrides -> weap_m4silenced_fire_* (M4 silencer, not the magpul one).

BO2 side: one `soundbank,<bank>` zone asset; raw\\soundbank\\<bank>.aliases.csv (60 columns, rows copied
from the stock hk416 aliases in bo2_alias_templates.csv, only name / file / secondary / pitch changed) +
the wavs at the FileSource path (FileSource must end in .wav). Linker writes zone_out\\<mod>\\<bank>.sabl
next to mod.ff (loaded sounds, PCM). Plutonium r4047 adds a mod zone's bank as "prioritized"
(console: Adding prioritized sound bank ...). Linker warns unless the wav is 48 kHz -> resampled here.
"""
import audioop
import csv
import io
import math
import os
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import paths  # noqa: E402
GAME = paths.GAME
MW3_SOUND = os.path.join(paths.IW5, 'sound')
TEMPLATES = os.path.join(HERE, 'bo2_alias_templates.csv')


def cents(ratio):
    return int(round(1200 * math.log2(ratio)))


# gun -> bank, aliases (BO2 name: template row, MW3 wav, secondary, MW3 pitch range), weapon fields,
# silencer fields, notetrack map (MW3 note -> BO2 notes; rumble kept from the stock hk416 mapping)
GUNS = {
    'acr': dict(
        bank='mpl_acr_mw3.all',
        aliases={
            'wpn_acr_mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\magpul\weap_magpul_slst_4b.wav', '', (1.10, 1.20)),
            'wpn_acr_mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\magpul\weap_magpul_slmn_4b.wav',
                                     'wpn_hk416_fire_npc_dist', (1.10, 1.20)),
            'wpn_acr_mw3_sil_fire_plr': ('wpn_hk416_silencer_fire_plr', r'weapons\m4\weap_m4_silencer_slst_2b.wav',
                                         '', (0.95, 1.05)),
            'wpn_acr_mw3_sil_fire_npc': ('wpn_hk416_silencer_fire_npc', r'weapons\m4\weap_m4_silencer_slmn_2b.wav',
                                         '', (0.95, 1.05)),
            'wpn_acr_mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav', '', (1, 1)),
            'wpn_acr_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav', '', (1, 1)),
            'fly_acr_mw3_lift': ('fly_hk416_mag_in', r'foley\wpfoly_m4reload_lift_v10.wav', '', (1, 1)),
            'fly_acr_mw3_clipout': ('fly_hk416_mag_in', r'foley\wpfoly_m4reload_clipout_v10.wav', '', (1, 1)),
            'fly_acr_mw3_clipin': ('fly_hk416_mag_in', r'foley\wpfoly_m4reload_clipin_v10.wav', '', (1, 1)),
            'fly_acr_mw3_chamber': ('fly_hk416_mag_in', r'foley\wpfoly_m4reload_chamber_v10.wav', '', (1, 1)),
            'fly_acr_mw3_first_chamber': ('fly_hk416_mag_in', r'foley\wpfoly_ak47_reload_chamber_v4.wav', '', (1, 1)),
        },
        weapon={'fireSound': 'wpn_acr_mw3_fire_npc', 'fireSoundPlayer': 'wpn_acr_mw3_fire_plr',
                'emptyFireSound': 'wpn_acr_mw3_dryfire_npc', 'emptyFireSoundPlayer': 'wpn_acr_mw3_dryfire_plr'},
        silencer={'fireSound': 'wpn_acr_mw3_sil_fire_npc', 'fireSoundPlayer': 'wpn_acr_mw3_sil_fire_plr'},
        notes={
            'weap_acr_lift_plr': ['sndnt#fly_acr_mw3_lift'],
            'weap_acr_clipout_plr': ['sndnt#fly_acr_mw3_clipout', 'rmbnt#reload_large'],
            'weap_acr_clipin_plr': ['sndnt#fly_acr_mw3_clipin', 'rmbnt#reload_large'],
            'weap_acr_chamber_close_plr': ['sndnt#fly_acr_mw3_chamber', 'rmbnt#reload_medium'],
            'weap_acr_first_chamber_plr': ['sndnt#fly_acr_mw3_first_chamber', 'rmbnt#reload_small'],
            'viewmodel_small': [],               # MW3 view-kick cue, BO2 has no equivalent
        },
    ),
}



# =====================================================================================
# 任务 D 草稿 3/6 —— sounds.GUNS['mp7']（MW3 MP7 声音库 + notetrack 映射）
# 合并方式：把下面这一段加进
#   _modtools\MW3Port\sounds.py 的 GUNS 字典
# 前置：config_draft\alias_templates_mp7_append.csv 的 9 行必须并进
#   _modtools\MW3Port\bo2_alias_templates.csv（60 列、无表头、无重名，已校验），
#   否则 sounds.build() 在 tpl[t] 上 KeyError。
# 依据：REPORT_A §3（别名 -> wav/音量/音高）、REPORT_D §3。
# =====================================================================================

GUNS['mp7'] = dict(
    bank='mpl_mp7_mw3.all',

    # BO2 别名: (模板行, MW3 wav（相对 素材\iw5\sound）, Secondary, MW3 播放音高区间)
    # 名字：wpn_mp7_mw3_*（武器字段用）/ fly_mp7_mw3_*（xanim notetrack 用）。
    # sounds.py 只改 Name / FileSource / Secondary / PitchMin,Max，音量沿用模板行。
    aliases={
        # 玩家开火：MW3 唯一立体声枪声。2.0383 s，和 slmn 同长（REPORT_A §3.3 核对过，没翻倍）。
        # 不挂 Secondary：MW3 这段 2 秒的采样本身带尾音（ACR 实测结论）。
        'wpn_mp7_mw3_fire_plr': ('wpn_mp7_fire_plr', r'weapons\mp7\weap_mp7_slst_1.wav',
                                 '', (0.95, 1.05)),
        # NPC：MW3 没有 weap_mp7_fire_npc 这个别名（zone 里搜不到），用同名单声道 + BO2 原版远处枪声
        'wpn_mp7_mw3_fire_npc': ('wpn_mp7_fire_npc', r'weapons\mp7\weap_mp7_slmn_1.wav',
                                 'wpn_mp7_fire_npc_dist', (0.95, 1.05)),
        # 消音：MW3 soundOverrides 指向 MP5SD；MW3 也没有 weap_mp5sd_fire_plr/_npc 别名，
        # 用库里唯一的 MP5 消音立体声/单声道。音高借 weap_mp5sd_fire_aki 的 0.80-0.90
        # —— 这是整份草稿里最不确定的一条，实测太闷就改回 (0.95, 1.05)。
        'wpn_mp7_mw3_sil_fire_plr': ('wpn_mp7_silencer_fire_plr',
                                     r'weapons\mp5\weap_mp5_silencer_slst_2d.wav', '', (0.80, 0.90)),
        'wpn_mp7_mw3_sil_fire_npc': ('wpn_mp7_silencer_fire_npc',
                                     r'weapons\mp5\weap_mp5_silencer_slmn_2d.wav', '', (0.80, 0.90)),
        # 空仓扳机：MW3 emptyFireSound(Player) = weap_dryfire_pistol_plr/_npc，同一个 wav。
        # mpl_common.all 里没有 wpn_mp7_dryfire_npc 这一行（只有 _plr），NPC 借
        # wpn_hk416_dryfire_npc 模板（Vol 82 / 音高 -125..125，比 plr 的 93 轻），
        # 比直接套 plr 行更接近 BO2 的 NPC 行为。
        'wpn_mp7_mw3_dryfire_plr': ('wpn_mp7_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                    '', (1.00, 1.00)),
        'wpn_mp7_mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                    '', (0.95, 0.95)),
        # 换弹 foley：MW3 notetrackSoundMap -> weap_mp7_{lift,clipout,clipin,chamber}_plr
        'fly_mp7_mw3_lift': ('fly_mp7_start', r'foley\wpfoly_mp7_reload_lift_v1.wav', '', (1, 1)),
        'fly_mp7_mw3_clipout': ('fly_mp7_mag_out', r'foley\wpfoly_mp7_reload_clipout_v1.wav', '', (1, 1)),
        'fly_mp7_mw3_clipin': ('fly_mp7_mag_in', r'foley\wpfoly_mp7_reload_clipin_v1.wav', '', (1, 1)),
        'fly_mp7_mw3_chamber': ('fly_mp7_charge', r'foley\wpfoly_mp7_reload_chamber_v1.wav', '', (1, 1)),
    },

    # 武器字段（MW3 iw5_mp7_mp 实测）
    weapon={'fireSound': 'wpn_mp7_mw3_fire_npc',
            'fireSoundPlayer': 'wpn_mp7_mw3_fire_plr',
            'emptyFireSound': 'wpn_mp7_mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_mp7_mw3_dryfire_plr'},
    # 消音字段（build_mod 会把这组套到 attachmentType=silencer 的 au 上）
    silencer={'fireSound': 'wpn_mp7_mw3_sil_fire_npc',
              'fireSoundPlayer': 'wpn_mp7_mw3_sil_fire_plr'},

    # MW3 notetrackSoundMap 的 12 条全部列在这里（pack_anims 只搬这个表里有的 note）。
    notes={
        # --- 实际会在 MP7 动画里触发的 4 条（25 个 MW3 MP7 xanim 实测）
        'weap_mp7_lift_plr': ['sndnt#fly_mp7_mw3_lift'],
        'weap_mp7_clipout_plr': ['sndnt#fly_mp7_mw3_clipout', 'rmbnt#reload_large'],
        'weap_mp7_clipin_plr': ['sndnt#fly_mp7_mw3_clipin', 'rmbnt#reload_large'],
        'weap_mp7_chamber_plr': ['sndnt#fly_mp7_mw3_chamber', 'rmbnt#reload_medium'],

        # --- MP9 的 4 条：也在 notetrackSoundMap 里，但 25 个 MP7 动画一次都没触发
        #     （它们是给 MP9 / 共享刀动画用的）。按任务要求全部指到 MP7 自己的 foley，
        #     这样即使以后从别处借来带 MP9 note 的动作也有声，声音库不用多 4 个别名。
        #     要用 MP9 原采样的话：素材\iw5\sound\foley\wpfoly_mp9_reload_*_v1.wav 都在，
        #     另加 4 个 fly_mp7_mw3_mp9_* 别名即可。
        'weap_mp9_lift_plr': ['sndnt#fly_mp7_mw3_lift'],
        'weap_mp9_clipout_plr': ['sndnt#fly_mp7_mw3_clipout', 'rmbnt#reload_large'],
        'weap_mp9_clipin_plr': ['sndnt#fly_mp7_mw3_clipin', 'rmbnt#reload_large'],
        'weap_mp9_chamber_plr': ['sndnt#fly_mp7_mw3_chamber', 'rmbnt#reload_medium'],

        # --- 近战刀：MP7 动画不触发；BO2 近战走刀的系统，不需要枪上的 note
        'melee_knife_stab': [],

        # --- HAMR 混合瞄具切换的 3 条：只在 viewmodel_mp7_hamr_reflex_switch_on/off 里触发，
        #     这两个动画我们没打包（BO2 MP7 没有 dualoptic/hamr 配件，也不生成 dualoptic_mp7mw3_mp），
        #     而且 mpl_common.all 里根本没有对应 BO2 模板行（REPORT_A §3.7-6）。丢弃。
        'weap_hybrid_scope_lift_plr': [],
        'weap_hybrid_scope_on_plr': [],
        'weap_hybrid_scope_off_plr': [],

        # --- MW3 的引擎震动 note（不在 sound map 里，是动画自带的）：
        #     BO2 没这个概念，震动已经用上面的 rmbnt# 补上了。丢弃。
        'viewmodel_small': [],
        'viewmodel_medium': [],

        # 另外 fire/reload 里还有 'interruptible'（MW3 开火/换弹可中断点）：
        # BO2 的 xanim 没有这个 note（stock viewmodel_mp7_fire 是 0 个 note），丢弃，
        # 不在表里列 = pack_anims 会打进 notes_dropped，正常。
    },
)


# -------------------------------------------------------------------------------------
# 建库后要听的点（REPORT_A §3.7）：
#   1. 玩家开火 / 连射尾音：wpn_mp7_slst_1 2.04 s，不挂 Secondary。
#   2. NPC / 远处：wpn_mp7_fire_npc_dist 跨库引用（ACR 同做法）。
#   3. 消音：MW5SD 采样 + 0.80-0.90 音高（最不确定）。
#   4. 空仓扳机：dryfire_pistol，NPC 借 plr 行（BO2 没有 wpn_mp7_dryfire_npc）。
#   5. 换弹 4 段：lift@0 / clipout / clipin / chamber，reload_empty 第 83 帧 chamber。
#   6. console 里找 "Adding prioritized sound bank mpl_mp7_mw3.all" 与
#      "SOUND: Unable to find sound bank entry"。
# -------------------------------------------------------------------------------------


# M320 launcher (2026-11-19; drafted separately (m320port sounds_draft.py); all wavs exist, slst/slmn same
# length). Pitch ratio -> cents. No silencer (no attachment system).
GUNS['m320'] = dict(
    bank='mpl_m320_mw3.all',

    # BO2 alias name: (template row, MW3 wav relative to 素材\iw5\sound, Secondary, MW3 pitch ratio)
    # sounds.py rewrites only Name / FileSource / Secondary / PitchMin,PitchMax.
    aliases={
        # MW3 weap_m320_fire_plr : vol 0.75-0.80, pitch 0.95-1.05 (=-89..+85 cents)
        # stereo twin of the zone-pointer alias; 1.3275 s, has its own tail -> no Secondary
        # (same reasoning as ACR / MP7).
        'wpn_m320mw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\m320\weap_m320_slst_1.wav',
                                 '', (0.95, 1.05)),
        # MW3 weap_m320_fire_npc : DOES NOT EXIST -> same pitch as _plr (0.95-1.05 = -89..+85),
        # vol from the mono twin (0.75-0.80); mono slmn_1 + BO2 launcher-class distant report.
        # wpn_rpg_fire_dist_npc exists in mpl_common (storage\t6\soundaliaslists\mp\*.json id 1641).
        # Fallback if it layers badly: wpn_hk416_fire_npc_dist (what ACR uses).
        'wpn_m320mw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\m320\weap_m320_slmn_1.wav',
                                 'wpn_rpg_fire_dist_npc', (0.95, 1.05)),
        # MW3 weap_dryfire_pistol_plr : vol 0.60-0.65, pitch 1.00-1.00 (=0..0 cents)
        'wpn_m320mw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_pistol.wav',
                                    '', (1.00, 1.00)),
        # MW3 weap_dryfire_pistol_npc : vol 0.40-0.45, pitch 0.95-0.95 (=-89..-89 cents)
        'wpn_m320mw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_pistol.wav',
                                    '', (0.95, 0.95)),
        # MW3 weap_m320_lift_plr : vol 0.55-0.60, pitch 1.00-1.00 (0 cents)  [reload foley]
        'fly_m320mw3_lift': ('fly_hk416_mag_in', r'foley\wpfoly_m320_reload_lift_v1.wav', '', (1, 1)),
        # MW3 weap_m320_chamber_open_plr : vol 0.55-0.60, pitch 1.00-1.00 (0 cents)
        'fly_m320mw3_chamber_open': ('fly_hk416_mag_in', r'foley\wpfoly_m320_reload_open_v1.wav',
                                     '', (1, 1)),
        # MW3 weap_m320_eject_plr : vol 0.55-0.60, pitch 1.00-1.00 (0 cents)
        'fly_m320mw3_eject': ('fly_hk416_mag_in', r'foley\wpfoly_m320_reload_eject_v1.wav', '', (1, 1)),
        # MW3 weap_m320_load_plr : vol 0.55-0.60, pitch 1.00-1.00 (0 cents)
        'fly_m320mw3_load': ('fly_hk416_mag_in', r'foley\wpfoly_m320_reload_load_v1.wav', '', (1, 1)),
        # MW3 weap_m320_chamber_close_plr : vol 0.55-0.60, pitch 1.00-1.00 (0 cents)
        'fly_m320mw3_chamber_close': ('fly_hk416_mag_in', r'foley\wpfoly_m320_reload_close_v1.wav',
                                      '', (1, 1)),
    },

    # weapon fields (build_mod applies these to weapons\<gun>, the alias weapons inherit them)
    weapon={'fireSound': 'wpn_m320mw3_fire_npc',
            'fireSoundPlayer': 'wpn_m320mw3_fire_plr',
            'emptyFireSound': 'wpn_m320mw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_m320mw3_dryfire_plr'},
    # no attachment system on this gun (ignoreAttachments=1) -> no silenced aliases. Must stay a
    # dict: sounds.build() does dict(cfg['silencer']) unconditionally.
    silencer={},

    notes={
        # all 5 notes that iw5_m320_mp's notetrackSoundMap actually declares.
        # These 5 sndnt# names and the rmbnt# choices already match
        # work\\m320\\pack_report.json (pack_anims.GUNS['m320'] packed 2026-11-19: reload has
        # lift@2, chamber_open@5 + reload_medium, eject@18, load@42 + reload_large,
        # chamber_close@56 + reload_medium), so re-packing with this table changes nothing.
        'weap_m320_lift_plr': ['sndnt#fly_m320mw3_lift'],
        'weap_m320_chamber_open_plr': ['sndnt#fly_m320mw3_chamber_open', 'rmbnt#reload_medium'],
        'weap_m320_eject_plr': ['sndnt#fly_m320mw3_eject'],
        'weap_m320_load_plr': ['sndnt#fly_m320mw3_load', 'rmbnt#reload_large'],
        'weap_m320_chamber_close_plr': ['sndnt#fly_m320mw3_chamber_close', 'rmbnt#reload_medium'],
        # BO2 melee is the knife system, no gun-side note needed
        'melee_knife_stab': [],
    },
)


# SMAW (2026-11-19, from the rocketport draft)
GUNS['smaw'] = dict(
    bank='mpl_smaw_mw3.all',

    # BO2 alias name: (template row, MW3 wav relative to the MW3 sound root, Secondary, MW3 pitch ratio)
    # sounds.py rewrites only Name / FileSource / Secondary / PitchMin,PitchMax.
    aliases={
        # MW3 weap_smaw_fire_plr : vol 0.90, pitch 1.00 -> 0 cents
        # stereo file, 3.16 s with its own tail -> no Secondary (same reasoning as ACR / M320)
        'wpn_smawmw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\smaw\weap_smaw_slst_1.wav',
                                 '', (1.00, 1.00)),
        # MW3 weap_smaw_fire_npc : vol 0.90, pitch 1.00 -> 0 cents; mono twin + BO2 launcher-class
        # distant report (wpn_rpg_fire_dist_npc, same choice as M320)
        'wpn_smawmw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\smaw\weap_smaw_slmn_1.wav',
                                 'wpn_rpg_fire_dist_npc', (1.00, 1.00)),
        # MW3 has no weap_dryfire_smg_npc alias (only the _plr zone pointer, pitch 1.00) and no
        # player empty-fire alias at all -> both use the one mono smg dry-fire file, pitch 1.00
        'wpn_smawmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_smg.wav',
                                    '', (1.00, 1.00)),
        'wpn_smawmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_smg.wav',
                                    '', (1.00, 1.00)),
        # MW3 weap_smaw_lift_plr : vol 0.55-0.60, pitch 1.00 (0 cents)  [reload foley]
        'fly_smawmw3_lift': ('fly_hk416_mag_in', r'foley\wpfoly_smaw_reload_lift_v1.wav', '', (1, 1)),
        # MW3 weap_smaw_chamber_plr : vol 0.55-0.60, pitch 1.00 (0 cents)
        'fly_smawmw3_chamber': ('fly_hk416_mag_in', r'foley\wpfoly_smaw_reload_chamber_v1.wav',
                                '', (1, 1)),
        # INFERRED file (see the docstring): the packed putaway / putaway_fast need this name, but
        # MW3's own note (weap_stinger_drop_plr) has no alias. AT4 drop foley = the launcher drop
        # sample MW3 reuses for the RPG. Delete this entry for a silent drop.
        'fly_smawmw3_drop': ('fly_hk416_mag_in', r'foley\wpfoly_at4_drop_v1.wav', '', (1, 1)),
    },

    # weapon fields (build_mod applies these to weapons\<gun>, the alias weapons inherit them)
    weapon={'fireSound': 'wpn_smawmw3_fire_npc',
            'fireSoundPlayer': 'wpn_smawmw3_fire_plr',
            'emptyFireSound': 'wpn_smawmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_smawmw3_dryfire_plr'},
    # no attachment system on this gun -> no silenced aliases. Must stay a dict:
    # sounds.build() does dict(cfg['silencer']) unconditionally.
    silencer={},

    notes={
        # matches pack_anims.GUNS['smaw'] exactly (that dict is what was packed on 2026-11-19/20)
        'weap_smaw_lift_plr': ['sndnt#fly_smawmw3_lift'],
        'weap_smaw_chamber_plr': ['sndnt#fly_smawmw3_chamber', 'rmbnt#reload_large'],
        'weap_stinger_drop_plr': ['sndnt#fly_smawmw3_drop'],
        # BO2 melee is the knife system, no gun-side note needed
        'melee_knife_stab': [],
        # hand foley notetracks without an SMAW alias
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'viewmodel_small': [],
    },
)


# RPG (2026-11-19, from the rocketport draft)
GUNS['rpg'] = dict(
    bank='mpl_rpg_mw3.all',

    # BO2 alias name: (template row, MW3 wav relative to the MW3 sound root, Secondary, MW3 pitch ratio)
    # sounds.py rewrites only Name / FileSource / Secondary / PitchMin,PitchMax.
    aliases={
        # INFERRED (note A): the only stereo RPG fire wav. 3.99 s, own tail -> no Secondary.
        'wpn_rpgmw3_fire_plr': ('wpn_hk416_fire_plr', r'weapons\rpg7\weap_rpg7_slst_1.wav',
                                '', (0.95, 1.05)),   # 1125 confirmed: mp_*.ff alias, pitch 0.95-1.05
        # INFERRED (note A): mono twin + BO2 launcher-class distant report.
        'wpn_rpgmw3_fire_npc': ('wpn_hk416_fire_npc', r'weapons\rpg7\weap_rpg_slmn_2.wav',
                                'wpn_rpg_fire_dist_npc', (0.85, 0.95)),   # 1125 confirmed: localized_common_mp, pitch 0.85-0.95
        # MW3 weap_dryfire_rifle_plr : zone ptr, pitch 1.00 -> 0 cents; only the mono wav exists
        'wpn_rpgmw3_dryfire_plr': ('wpn_hk416_dryfire_plr', r'weapons\weap_dryfire_rifle.wav',
                                   '', (1.00, 1.00)),
        # MW3 weap_dryfire_rifle_npc : vol 0.40-0.45, pitch 0.95 -> -89 cents
        'wpn_rpgmw3_dryfire_npc': ('wpn_hk416_dryfire_npc', r'weapons\weap_dryfire_rifle.wav',
                                   '', (0.95, 0.95)),
        # MW3 weap_rpg_lift_plr : vol 0.55-0.60, pitch 1.00 (0 cents)  [reload foley]
        'fly_rpgmw3_lift': ('fly_hk416_mag_in', r'foley\wpfoly_rpg_reload_lift_v1.wav', '', (1, 1)),
        # MW3 weap_rpg_insert_plr (zone ptr) / insert_npc : same file, player pitch 1.00
        'fly_rpgmw3_insert': ('fly_hk416_mag_in', r'foley\wpfoly_rpg_reload_insert_v2.wav',
                              '', (1, 1)),
        # MW3 weap_rpg_twist_plr (zone ptr) / twist_npc : same file, player pitch 1.00
        'fly_rpgmw3_twist': ('fly_hk416_mag_in', r'foley\wpfoly_rpg_reload_twist_v2.wav',
                             '', (1, 1)),
        # MW3 weap_rpg_drop_plr : vol 0.55-0.60, pitch 1.00; AT4 drop foley reused by the RPG
        'fly_rpgmw3_drop': ('fly_hk416_mag_in', r'foley\wpfoly_at4_drop_v1.wav', '', (1, 1)),
    },

    # weapon fields (build_mod applies these to weapons\<gun>, the alias weapons inherit them)
    weapon={'fireSound': 'wpn_rpgmw3_fire_npc',
            'fireSoundPlayer': 'wpn_rpgmw3_fire_plr',
            'emptyFireSound': 'wpn_rpgmw3_dryfire_npc',
            'emptyFireSoundPlayer': 'wpn_rpgmw3_dryfire_plr'},
    # no attachment system on this gun -> no silenced aliases. Must stay a dict:
    # sounds.build() does dict(cfg['silencer']) unconditionally.
    silencer={},

    notes={
        # matches pack_anims.GUNS['rpg'] exactly (that dict is what was packed on 2026-11-19/20)
        'weap_rpg_lift_plr': ['sndnt#fly_rpgmw3_lift'],
        'weap_rpg_insert_plr': ['sndnt#fly_rpgmw3_insert', 'rmbnt#reload_large'],
        'weap_rpg_twist_plr': ['sndnt#fly_rpgmw3_twist', 'rmbnt#reload_medium'],
        'weap_rpg_drop_plr': ['sndnt#fly_rpgmw3_drop'],
        # BO2 melee is the knife system, no gun-side note needed
        'melee_knife_stab': [],
        # hand foley notetracks without an RPG alias
        'viewmodel_medium': [],
        'viewmodel_large': [],
        'viewmodel_small': [],
    },
)


import smg_guns  # noqa: E402
smg_guns.add('sounds', GUNS)


# ---------------------------------------------------------------------------------------------------------------
# 2026-11-25 (user: all launcher sounds MW3): the weapon-field sounds that were still BO2 stock.
# Source: research\launchers\SOUND.md (MW3 weapon field -> alias -> wav, zone-verified) + 素材\iw5\sound.
# Rules: MW3 field empty / null.wav -> BO2 field ''; ADS cloth sounds stay BO2 (MW3 has no such field);
# rocket explosions with an empty MW3 projExplosionSound come from the BO2 impact table (unchanged);
# M320 / XM25 projExplosionSound stays BO2 wpn_grenade_explode (MW3 field empty = impact table; leaving the BO2
# field empty could make the grenade silent).  Distant fire: only Javelin / Stinger have an MW3 *_dist alias.
_A = {   # shared MW3 sounds: key -> (template row, wav, pitch)
    'raise_npc':   ('wpn_rpg_raise_npc', r'misc\wpnarm_2.wav', (1.0, 1.0)),            # weap_raise (localized)
    'raise_plr':   ('wpn_rpg_raise_plr', r'misc\wpnarm_2.wav', (1.0, 1.0)),            # weap_raise_plr (localized)
    'pickup_npc':  ('wpn_rpg_raise_npc', r'misc\pu_weapon02.wav', (1.0, 1.0)),         # weap_pickup / weap_ammo_pickup
    'pickup_plr':  ('wpn_rpg_raise_plr', r'misc\pu_weapon02.wav', (1.0, 1.0)),
    'at4raise_npc': ('wpn_rpg_raise_npc', r'weapons\at4\wpn_at4_raise_v1.wav', (0.95, 1.05)),  # weap_rpg/smaw_raise_npc
    'at4raise_plr': ('wpn_rpg_raise_plr', r'foley\wpfoly_at4_raise_v1.wav', (1.0, 1.0)),       # weap_rpg/smaw_raise_plr
    'at4drop_npc': ('wpn_rpg_raise_npc', r'weapons\at4\wpn_at4_drop_v1.wav', (0.95, 1.05)),    # weap_rpg/smaw_drop_npc
    'at4drop_plr': ('wpn_rpg_raise_plr', r'foley\wpfoly_at4_drop_v1.wav', (1.0, 1.0)),         # weap_*_drop_plr
    'loop_flame':  ('wpn_rpg_loop', r'weapons\rpg7\weap_rpg_trail_loop_flamehiss2.wav', (1.10, 1.10)),  # move_javelin_proj_loop_flame
    'loop_rpg':    ('wpn_rpg_loop', r'weapons\rpg7\weap_rpg7loop_sl_1.wav', (1.35, 1.45)),            # weap_rpg_loop
    'ign_dist':    ('wpn_hk416_fire_npc', r'weapons\javelin\weap_javelin_ignition_dist_v1.wav', (0.95, 1.05)),
    'fire_dist':   ('wpn_hk416_fire_npc', r'weapons\javelin\weap_javelin_fire_dist_v1.wav', (1.0, 1.0)),
    'exp_javelin': ('wpn_grenade_explode', r'explosions\exp_metal_armor_veh02.wav', (1.0, 1.0)),   # 1 of 3 variants
    'exp_stinger': ('wpn_grenade_explode', r'_launchers\explosions\mrk_building_big_explod_1b.wav', (1.0, 1.0)),  # streamed, iw_12.iwd
}
_RAISE_GENERIC = dict(raiseSound='raise_npc', raiseSoundPlayer='', putawaySound='', putawaySoundPlayer='',
                      firstRaiseSound='', firstRaiseSoundPlayer='')
_PICKUP = dict(pickupSound='pickup_npc', pickupSoundPlayer='pickup_plr', ammoPickupSound='pickup_npc',
               ammoPickupSoundPlayer='')
# per gun: weapon field -> _A key ('' = MW3 has no sound); 'ignition' extra: (key, secondary key)
_LAUNCHER_SND = {
    'm320': dict(_RAISE_GENERIC, **_PICKUP, projectileSound=''),
    'smaw': dict(_PICKUP, raiseSound='at4raise_npc', raiseSoundPlayer='at4raise_plr', putawaySound='at4drop_npc',
                 putawaySoundPlayer='at4drop_plr', firstRaiseSound='at4raise_npc', firstRaiseSoundPlayer='at4raise_plr',
                 projectileSound='loop_flame', projIgnitionSound='ignition'),
    'rpg': dict(_PICKUP, raiseSound='at4raise_npc', raiseSoundPlayer='at4raise_plr', putawaySound='at4drop_npc',
                putawaySoundPlayer='at4drop_plr', firstRaiseSound='', firstRaiseSoundPlayer='',
                projectileSound='loop_rpg'),
    'javelin': dict(_RAISE_GENERIC, **_PICKUP, putawaySoundPlayer='at4drop_plr', projectileSound='loop_flame',
                    projIgnitionSound='ignition', projExplosionSound='exp_javelin'),
    'stinger': dict(_RAISE_GENERIC, **_PICKUP, projectileSound='loop_rpg', projIgnitionSound='ignition',
                    projExplosionSound='exp_stinger', lastShotSound='', lastShotSoundPlayer=''),
    'xm25': dict(_PICKUP, raiseSound='raise_npc', raiseSoundPlayer='raise_plr', putawaySound='', putawaySoundPlayer='',
                 firstRaiseSound='raise_npc', firstRaiseSoundPlayer='raise_plr', projectileSound=''),
}
_IGNITION = {'smaw': (0.80, (0.95, 1.05)), 'javelin': (0.80, (0.95, 1.05)), 'stinger': (0.99, (0.95, 1.05))}


def _apply_launcher_sounds():
    for g, fields in _LAUNCHER_SND.items():
        if g not in GUNS:
            continue
        cfg = GUNS[g]
        al, wf = cfg['aliases'], cfg['weapon']
        pre = 'wpn_%smw3_' % g
        for field, key in fields.items():
            if not key:
                wf[field] = ''
                continue
            name = pre + ('ignition' if key == 'ignition' else key)
            if key == 'ignition':
                al[pre + 'ign_dist'] = (_A['ign_dist'][0], _A['ign_dist'][1], '', _A['ign_dist'][2])
                al[name] = ('wpn_hk416_fire_npc', r'weapons\javelin\weap_javelin_ignition_v1.wav', pre + 'ign_dist',
                            _IGNITION[g][1])
            else:
                tpl, wav, pitch = _A[key]
                al[name] = (tpl, wav, '', pitch)
            wf[field] = name
        if g in ('javelin', 'stinger'):    # MW3 javelin_fire_npc carries javelin_fire_npc_dist as secondary
            al[pre + 'fire_dist'] = (_A['fire_dist'][0], _A['fire_dist'][1], '', _A['fire_dist'][2])
            t, w, _sec, p = al[pre + 'fire_npc']
            al[pre + 'fire_npc'] = (t, w, pre + 'fire_dist', p)


_apply_launcher_sounds()


def to_48k(src, dst):
    w = wave.open(src)
    ch, sw, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    data = w.readframes(n)
    w.close()
    if sw != 2:
        raise SystemExit('%s: %d-bit wav, expected 16' % (src, sw * 8))
    if rate != 48000:
        data, _ = audioop.ratecv(data, sw, ch, rate, 48000, None)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    o = wave.open(dst, 'wb')
    o.setnchannels(ch)
    o.setsampwidth(sw)
    o.setframerate(48000)
    o.writeframes(data)
    o.close()
    return ch, rate, n / rate


def build(gun, raw, log=print):
    """write raw\\soundbank\\<bank>.aliases.csv + raw\\sound\\wpn\\<gun>_mw3\\*.wav
    -> (zone lines, weapon field updates, silencer field updates, bank name)"""
    cfg = GUNS[gun]
    rows = list(csv.reader(open(TEMPLATES, newline='')))
    head, tpl = rows[0], {r[0]: r for r in rows[1:]}
    col = {c: i for i, c in enumerate(head)}
    out = [head]
    for name, (t, wav, sec, (p0, p1)) in cfg['aliases'].items():
        r = list(tpl[t])
        rel = r'sound\wpn\%s_mw3\%s.LN65.pc.snd.wav' % (gun, name)
        ch, rate, dur = to_48k(os.path.join(MW3_SOUND, wav), os.path.join(raw, rel))
        r[col['Name']] = name
        r[col['FileSource']] = 'raw\\' + rel
        r[col['Secondary']] = sec
        r[col['PitchMin']], r[col['PitchMax']] = str(cents(p0)), str(cents(p1))
        if cfg.get('limit_count') and 'fire_plr' in name:
            r[col['LimitCount']] = str(cfg['limit_count'])
            r[col['EntityLimitCount']] = str(cfg['limit_count'])
        out.append(r)
        log('  sound %-28s %-48s %dch %5d Hz %.2f s  pitch %s..%s  sec %s'
            % (name, wav, ch, rate, dur, r[col['PitchMin']], r[col['PitchMax']], sec or '-'))
    os.makedirs(os.path.join(raw, 'soundbank'), exist_ok=True)
    f = io.StringIO()
    csv.writer(f, lineterminator='\n').writerows(out)
    open(os.path.join(raw, 'soundbank', cfg['bank'] + '.aliases.csv'), 'w', newline='').write(f.getvalue())
    return ['soundbank,%s' % cfg['bank']], dict(cfg['weapon']), dict(cfg['silencer']), cfg['bank']
