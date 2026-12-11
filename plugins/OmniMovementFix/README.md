# OmniMovementFix — 全向冲刺侧移速度补丁（Plutonium r5369 插件补丁脚本）

> **安全与免责声明（必读）**
> - **严格仅限离线 / LAN 模式使用**：切勿在联机或公共服务器上加载本工具产出的任何补丁 DLL（Plutonium 非 LAN 模式加载插件存在反作弊封号风险）。
> - **不分发第三方或预编译 DLL**：本仓库仅提供 Python 二进制补丁脚本 `patch_omnimovement.py`，不分发原版或修改后的 `omnimovement.dll`。请自行从原作者渠道获取原版 `omnimovement.dll` 后在本地修补。
> - **版本兼容性与自担风险**：若原版 `omnimovement.dll` 或 `t6mp.exe` 版本更新导致特征字节/地址变化，脚本内置断言会立即中止且不输出损坏文件。使用本工具的风险由使用者自行承担。

## 1. 解决什么问题

第三方 Plutonium 插件 `omnimovement.dll`（作者 j@leetinservers）在 T6 多人模式中启用全向冲刺后，侧向冲刺（sideways sprint）速度仍低于正向冲刺。反汇编 `t6mp.exe` 定位到两处原因：

1. `PM_GroundMove`（`0x9475A0`）：冲刺时 `rightmove *= GetSprintStrafeScale()`，而 `0x665940` 直接 `fld [0xC22528]` 读取硬编码浮点常量 `0.667f`（不读取 dvar）。
2. 速度缩放函数 `0x943FB0`：后退与侧移项分别乘以 `player_backSpeedScale`（`0x944002`）与 `player_strafeSpeedScale`（`0x94403B`），默认 `0.7` / `0.8`；原插件的 dvar 写入未能生效。

## 2. 补丁原理与校验机制

与本仓库其他 C++ 插件（通过 `build.bat` + Visual Studio 2022 `vswhere` / `VSDEVCMD` 编译）不同，本工具是一个**离线 Python PE 补丁脚本**，不需要 Visual Studio 编译器：

- 在 `omnimovement.dll` 的代码空隙（RVA `0x3880`，文件偏移 `0x2C80`）注入一段位置无关代码（code cave），挂接在原插件 dvar 回调末尾（文件偏移 `0xB27`）：
  1. 通过 IAT 调用 `VirtualProtect` 将 `0xC22528` 改为可写并写入 `1.0f`。
  2. 将 `0x944002` 与 `0x94403B` 两处 11 字节的 `mov eax, [dvar]; push eax; call getfloat` 替换为 `fld1; push eax; nop×8`，并还原页保护属性。
- **补丁前字节校验（不匹配即中止）**：
  - 严格校验 `omnimovement.dll` 文件偏移 `0xB27` 处 20 字节特征（`5e85c0740ec740180000b443c7401c0000b443c3`）；
  - 严格校验目标 code cave 区域全为 `0x00`；
  - 任意一项不符即抛出 `AssertionError` 中止运行，不会写出损坏的 DLL。

## 3. 使用方法

### 前置依赖
- Python 3.10+
- `pefile`（安装：`pip install pefile`）
- 用户自行获取的未修改原版 `omnimovement.dll`

### 运行命令
```powershell
python plugins/OmniMovementFix/patch_omnimovement.py <原版_omnimovement.dll> <输出_omnimovement.dll>
```

成功时会输出 `ok <输出路径> <cave长度>`。

## 4. 安装与卸载（Plutonium r5369 LAN）

1. 完全关闭游戏与 Plutonium。
2. 将生成的 `omnimovement.dll` 放入 Plutonium r5369 插件目录：
   ```text
   %LOCALAPPDATA%\Plutonium\plugins\
   ```
3. 仅在 **LAN 模式**下启动游戏。
4. **卸载**：关闭游戏后删除 `%LOCALAPPDATA%\Plutonium\plugins\omnimovement.dll`（或换回未修改的原版 DLL）。
