# MenuMusic — BO2 音效库（`.sabs`）音乐流解包工具

从 BO2 的 `.sabs`（Sound Alias Bank Stream）音效库中提取内嵌的 48 kHz FLAC 音频流。

## 前置依赖

- 仅需 Python 3 标准库（零第三方依赖）
- 玩家自备正版 BO2 安装目录下的 `.sabs` 文件，位于 `<BO2_GAME>\sound\*.sabs`

## 用法

```powershell
python -I tools/MenuMusic/sabs_extract.py "<BO2_GAME>\sound\spl_code_post_gfx.all.sabs" <outdir>
```

## 输出与格式说明

- **输出**：在 `<outdir>` 下解出所有原始 48 kHz `.flac` 音频流，文件名以对应的 alias 哈希值（十六进制 ID）命名。
- **`.sabs` 文件头结构**：16 个 `uint32` 字段，其中 `[2]` = 条目大小（20 字节），`[10]` = 条目表偏移，`[12]` = 校验和偏移；每条记录为 `(id, size, offset, frames, cfg)`（均为 `uint32`）。
- **示例参考**：`<BO2_GAME>\sound\spl_code_post_gfx.all.sabs` 中 ID `cfe56feb` 为 205.9 秒立体声（与 OST《Adrenaline》时长一致，仅按时长匹配）。
- **限制**：本工具**仅支持解包提取**，暂未实现 `.sabs` 重打包（替换游戏内音乐仍需查明对应 alias 名称）。
