BaishaM27 —— 白纱奏鸣（外部步枪皮肤 Wp05a_Skin50006）做成 BO2 M27（hk416_mp）外观
mod 名：mp_bszm_m27（<BO2_GAME>\storage\t6\mods\mp_bszm_m27，mod.ff + mod.iwd + mod.json）。2026-11-16 构建并安装，用户实测正常，已定稿。
注：本仓库不包含任何第三方游戏模型、贴图或原版 BO2 转储文件，素材需用户自行准备且仅供个人自用。
方法、机制、坑的总说明：skills/bo2-weapon-model-swap/SKILL.md；案例：skills/bo2-weapon-model-swap/cases/baisha_m27.md。
快速上手指南：tools/BaishaM27/README.md。同一管线的衍生新武器：tools/BaiShaZouMing/（离线构建，未进游戏实测）。

两个变体（python -I build.py [--variant rds] [--install]，产物在 build\std、build\rds）
  mp_bszm_m27      自带瞄具当默认瞄具（2026-11-16 实测正常）
  mp_bszm_m27_rds  去掉自带瞄具，原版红点镜并进枪模当机瞄（棕色底座、红色镜框；开镜用原版红点镜的开镜动画），实测正常
  两个都替换 M27 的 UI 图标 menu_mp_weapons_hk416（列表 / HUD / 击杀信息）和 _big（配装预览）：
  tools\make_icons.py 将源图镜像成枪口朝左并裁成原版规格。

文件
  build.py         构建（+ --install 安装；游戏必须完全关闭）。读本地生成的 work\geom_*.json、本地贴图、stock\ 里的
                   原版 M27 资源、tools/WeaponForge/vanilla 的 au_hk416_*，写 build\。自带检查：非自己的资产全部改成引用、
                   打包的图都在 mod.iwd 里、回读 8 个 xmodel（骨骼 / 材质 / tag_flash）和 8 个 attachmentunique。
  export_geom.py   在 Blender 里运行（打开自备对位 .blend 场景），重新导出 work\geom_view / geom_world / geom_mag.json。
                   改了模型先跑它，再跑 build.py。
  tools\           pose_hands.py（原版动作摆手 → j_gun 空间 OBJ）、ads_raw.py（开镜动画原始轨道）、
                   make_ads.py（重做开镜/收镜动画）、make_icons.py（裁切武器图标）、
                   bl_helpers.py（Blender 里 exec：snap() 正交 / 透视截图到 work\snap）。
  stock\           （本地生成，不随仓库提供）从 common_mp.ff 导出的原版模型 gltf、xmodel json、材质 json、颜色图集。

替换 / 新增了什么（武器资产 hk416_mp / sf_ / gl_ / dualoptic_ 不改）
  xmodel  t6_wpn_ar_hk416_view / _world          同名覆盖（骨架照抄原版，tag_flash 移到新枪口）
          t6_attach_mag_hk416_view / _world      同名覆盖（新弹匣）
          t6_attach_fastmag_hk416_view / _world  原版建模，材质换成白 / 长笛金
          bszm_extmag_view / _world              原版普通弹匣建模，同样换色（扩容弹匣用）
  attachmentunique
          au_hk416_grip、acog+grip、dualclip+grip、holo+grip、rangefinder+grip、grip+sf
                                                 = 对应的无握把版本（不显示握把，动作和左手 IK 都是无握把的）
          au_hk416_extclip                       显示 bszm_extmag_*，disableBaseWeaponClip=1
          au_hk416_silencer                      跟着变长的枪管前移
  material / image  mtl_bszm_body / mag / scope（原版武器材质模板 + 颜色 / 法线 / 高光贴图，双面）、
                    mtl_bszm_fm_a / fm_b（原版材质，只换染色后的颜色图）

对位数值参考（都在 j_gun 空间，英寸）
  模型 1:1 不缩放，平移 (-6.707, 0, 1.154)：枪膛轴线 z 2.43 与原版重合，弹匣插槽落在原版弹匣偏移 (3.389, -0.383)，
  握把 / 扳机 / 弹匣井 / 顶部导轨（z 3.75 = 原版瞄具挂点高度）自然对齐。枪管比原版长 4.87。
  自带前握把（部件 22 / 59 / 148）：以后端 x 5.43 为基准沿枪管拉长 1.36 倍、加宽 1.6 倍、手掌区域底面压平到 z 1.12，
  钩环前移 2.52 到食指前，原版待机左手正好包住。
  自带瞄具：保持原高度（轴线水平 z 5.25）。原版机瞄线 = 镜头 (-5.0, 0, 5.22)、俯 0.0116 rad，两者不同，
  所以 tools\make_ads.py 重做了开镜 / 收镜动画（viewmodel_hk416_ads_up/down、gl_ads_up/down，同名覆盖，
  输出在 work\xanim\，build.py 打包）：末姿态镜头 (-5.0, 0, 5.25)、水平，时间曲线同原版；
  第一人称去掉两片镜片，筒内加一个红点（原版氚光材质）；挂 tag_sights，装原版瞄具时隐藏。
  拉机柄（部件 57）挂 j_handle。世界模型 = 第一人称坐标 + (-9.81, 0, -3.0)。
