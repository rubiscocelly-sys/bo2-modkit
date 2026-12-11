QxsqDM —— 千雪诉情（外部加特林武器皮肤 wp09a skin01）做成 BO2「死亡机器」皮肤
mod 名：mp_qxsq_dm（<BO2_GAME>\storage\t6\mods\mp_qxsq_dm，mod.ff + mod.iwd + mod.json）。2026-11-14 用户实测正常，已定稿。
注：本仓库不包含第三方模型、贴图或原版 BO2 资产，素材仅供个人自用。快速上手指南见 tools/QxsqDM/README.md。

和武器改动一起用：游戏一次只能加载一个 mod，所以这个皮肤和 mp_weaponforge 不能同时加载。
在 WeaponForge「模组管理」页把「mp_qxsq_dm（资产合并）」的开关打开（写 profile.json 的 merge_mods），
点「安装到游戏」——WeaponForge 会解包本 mod 的 mod.ff + mod.iwd（tools/WeaponForge/modpack.py），
把两个 xmodel、6+5 个材质、16 张贴图原样并进 mp_weaponforge；进游戏只加载 mp_weaponforge 即可。
本 mod 和 build.py 都不用改，仍然可以单独安装/加载。离线验证：合并后 mod.ff 里就是这里的
t6_wpn_minigun_view/world（76398 / 72420 顶点），16 张贴图与原 mod.iwd 逐字节一致。

文件
  build.py          构建（+ --install 安装；游戏必须完全关闭）。读本地生成的 work\geom_*.json、本地贴图、
                    原版死亡机器材质，写 build\（raw\、zone_source\、zone_out\、readback\），自带检查：
                    非自己的 image/material 全部改成引用（否则会用无像素的同名图覆盖 weapon_camo_neutral 等全局贴图）、
                    打包的图都在 mod.iwd 里、回读两个 xmodel 的材质和 tag_flash。
  export_geom.py    在 Blender 里运行（打开自备加特林对位 .blend 场景），重新导出 work\geom_view.json /
                    geom_world.json（COD 英寸 + 法线 + UV + 骨骼名）。改了模型先跑它，再跑 build.py。
  icons\            连续得分奖励图标：make_icons.py（将 Blender 相机渲染的 1024 图裁切成 4 张）。
  work\ / build\    （本地生成，不随仓库提供）几何输入与可重建的构建产物。

替换了什么（同名覆盖，武器资产 minigun_mp 不改）
  xmodel  t6_wpn_minigun_view（第一人称，j_gun / j_barrel / j_handle1 / j_handle2）
          t6_wpn_minigun_world（第三人称，tag_weapon / j_barrel，1 档 LOD）
  image   ks_menu_minigun_256 / ks_menu_minigun_menu / ks_menu_minigun_64 / dmachine_drop
          （材质 hud_ks_minigun_big、_256、_menu、hud_ks_minigun、hud_ks_minigun_drop 原样复制）

相关资料
  skills/bo2-weapon-model-swap/SKILL.md（方法、坑）
  skills/bo2-weapon-model-swap/cases/qxsq_deathmachine.md（全部机制、数值、铰链摆臂、第三人称、连杀图标）

坑速记：Linker 的 --base-folder 是含 raw\ 和 zone_source\ 的 build\（不是 build\raw，否则同名 xmodel 静默用原版）；
原版材质带进来的 image 必须写成 image,,名 引用；枪口半透明段不要用防暴盾玻璃模板（已改不透明双面材质）；
游戏开着时不要替换 mod.ff。
