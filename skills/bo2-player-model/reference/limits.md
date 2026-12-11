# 人物模型：引擎 / 工具硬限制（实测汇总）

| 限制项 | 数值 / 实测现象 | 处理方式 |
|---|---|---|
| 动画模型单 LOD 顶点数 | ≤ 32767（OAT 报 `Lod exceeds limit of 32767 vertices`） | 按材质拆为主体 + `attach(m, "", 1)` 附件（`parts`） |
| 单 DObj 骨骼数 | ≤ 160；附件骨骼（含重名）全算，还计入**手持武器、配件与背负/放置装备**（武器世界模型约 8、防暴盾 10、哨戒炮 15、Trophy 17）。主体+附件 158 在出生时即超限报错 | 附件只保留有权重骨骼及其祖先；**构建强制上限主体 + 附件 ≤ 130**；带手部权重材质一律放主体（避免附件带出 ~30 根手指骨）；`prune_face` 省 21 骨 |
| 单动画骨骼轨道数 | exe 内**无轨道数检查**，超过 160 写溢出崩溃（`0xC0000096`）。物理轨道烘进全局共用玩家动画，合并包内单动画携带全部人物链骨：原版最多 111（`pb_turn_90right`）+ 链骨骼 | **同一 mod 内所有带物理人物的链骨骼总计 ≤ 49（160 − 111；实测验证至 30）**；`physbake.merge` 超 160 报错、超 141 警告 |
| 图片 / 材质资产池 | 原版 `image` 5376 / `material` 4992；大量人物合并（如 30 人物自带 ~810 image、~404 material）容易触顶。**Plutonium r5369 官方已扩到 10752 / 9984**（无需旧版 r4047 PoolExpand 扩池 DLL；r5369 仅武器数量超限时另需去重表插件，见 `docs/R5369_MIGRATION.md`） | 单人物估算消耗约 10~13 张 image（颜色 + 法线 + 高光）；合包时留意资产池余量 |
| `mod.ff` 内图片无像素 | OAT 构建的 T6 图片在 `.ff` 里不含像素数据，缺 `.iwd` 则全身纯黑 | zone 写 `>iwd,mod`，`mod.iwd` 与 `mod.ff` 放在同一目录 |
| `mod.ff` 文件名 | Salsa20 IV 由 zone 文件名推导，改名后 Unlinker 报 `inflate of stream 1 failed` | 构建、回读、安装全程保持文件名 `mod.ff` |
| 游戏运行中覆盖 `mod.ff` | 重新载入该 mod 时读空指针崩溃 | 安装前完全关闭游戏与 Plutonium 进程；`install*` 命令会自动拦截 |
| 三角形绕序 | MMD → glTF 含左右手镜像，绕序反转 | 自动反转绕序，构建校验朝向与法线一致率 ≥ 90%（原版 99.6%）；`--static` 静态网格绕序全反时自动翻法线 |
| LOD 档位 | 仅有 LOD0 时，蒙皮顶点缓存溢出强制降 LOD 导致人物频闪 | Blender 生成 LOD1-3，切换距离 `300/600/900/11033` |
| 受击判定 | 原版玩家模型 `numCollSurfs = 0`，全靠 20 个骨骼空间判定框 + 部位表；OAT 生成的 `XBoneInfo` 坐标系错且部位表为单人版，导致打头发掉血/无爆头 | `hitbox.py` 从 `<BO2_GAME>/zone/all/faction_seals_mp.ff` 的 `c_usa_mp_seal6_assault_fb` 按骨骼名复制判定框与多人部位表；附件与 `j_sk_*` 判定框清零 |
| fastfile 容器格式 | Salsa20 + SHA1 链式 IV、4 流交错、每块 `0x7FC0` 字节、raw deflate level 9；尾部补零至 64 字节对齐再加 64 字节全零。每块写成 `0x8000` 或缺结束块均崩溃（`0xC0000005`）。`0x80000` 读缓冲边界（块头剩不足 4 字节跳下一缓冲）**从文件开头计**（含 12 字节头/签名块），全部 191 个原版 zone 均遵循此规则 | `tools/CharForge/t6ff.py`（`python -I tools/CharForge/t6ff.py selftest`）；打补丁前强制先逐字节复现 Linker 输出 |
| 骨骼朝向 | 不可更改，否则原版动画扭曲 | 网格逐骨骼旋转 + 沿骨拉伸摆进原版绑定姿态；头脚只平移 |
| 骨骼局部位移 | 第三人称 = `XModel.trans + 动画位移偏移`，旋转取动画绝对值（身体动画仅根骨、`tag_*`、`j_shoulderraise_*`、`j_elbow_bulge_*`、`j_knee_bulge_*` 带小偏移）。第一人称手臂 `XModel.trans` 全 0（动画存绝对值） | 第三人称可通过 `skeleton` 安全调整骨长/位置，第一人称手臂不改骨架 |
| 站姿/蹲姿第三人称左手 IK | **无**（武器仅含 `usingLeftHandProneIK`） | 肩宽只改网格；直接收窄肩骨会导致左手离枪约 4 英寸 |
| 原生人物物理 | **无**；`physconstraints` 仅车门/铰链，exe 弹簧仅载具天线 | 离线模拟烘焙进全身动画，见 `reference/physics.md` |
| 动画轨道混合规则 | 引擎仅在“均带该骨骼轨道”的动画间混合；缺失轨道在切换时瞬移 | 全部 734 个全身动画均须写入链骨骼轨道；`pt_*` 上半身动画不必写 |
| 半透明深度排序 | `alpha: "blend"` 材质不写深度，自身前后层重叠可能排序错乱 | 半透明头发暂不做；大块主体衣物避免误用 `blend` |
| 皮肤专用着色器 | `mc_sw4_3d_char_skin` 贴图规范尚未逆向 | 皮肤统一复用布料着色器 `mc_sw4_3d_char_cloth` |
| 引擎玩家上限 | 18 人（房主 + 17 Bot） | — |
| 多队模式 | `charforge.gsc` 对 `level.multiteam` 固定 `bodytype=default`（突击兵），`team7/8` 归 `allies`；人物替换照常生效（实测） | — |
