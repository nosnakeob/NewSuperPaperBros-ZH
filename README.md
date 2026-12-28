<h1 align="center">超级纸片马里奥 · PC 版中文适配</h1>

<p align="center">
  将已有的 Wii 汉化资源转换成 <a href="https://github.com/josiahg2502-glitch/NewSuperPaperBros">New Super Paper Bros.</a> 简体中文模组
</p>

<p align="center">
  <strong><a href="https://github.com/nosnakeob/NewSuperPaperBros-ZH/releases/latest/download/SPM-ZH-windows-x64.zip">下载 Windows x64 工具包</a></strong>
  · <a href="#安装">安装指南</a>
  · <a href="#大字模式">大字模式</a>
  · <a href="#圆体与高清贴图">圆体与高清贴图</a>
  · <a href="#常见问题">常见问题</a>
  · <a href="#english">English</a>
</p>

<p align="center">
  <a href="screenshots/dialogue.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/dialogue.png" width="100%" alt="峡谷镇的居民对话，24×24 幼圆加粗，长句完整显示在对话框内"></a>
</p>

以上为 **24×24 幼圆加粗 + 中文高清贴图** 的游戏实测画面。[按截图效果生成](#圆体与高清贴图) · [查看原图](screenshots/)

<table>
  <tr>
    <th width="50%">中文标题</th>
    <th width="50%">存档命名</th>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/title.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/title.png" width="100%" alt="标题画面中的中文标识和请按下 ② 提示"></a></td>
    <td width="50%"><a href="screenshots/keyboard.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/keyboard.png" width="100%" alt="补齐重音字母、连字、爱心和星形等字符的美版键盘"></a></td>
  </tr>
</table>

<details>
<summary>查看计分栏、暂停菜单与读档画面</summary>

<a href="screenshots/hud.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/hud.png" width="100%" alt="屏幕上方显示分数与金币，屏幕下方显示搜查方法和菜单画面"></a>

<table>
  <tr>
    <th width="50%">暂停菜单</th>
    <th width="50%">读档确认</th>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/menu.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/menu.png" width="100%" alt="暂停菜单中的角色、精灵、道具和属性说明"></a></td>
    <td width="50%"><a href="screenshots/confirm.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/confirm.png" width="100%" alt="读取数据 1 的提示框和底部中文按钮"></a></td>
  </tr>
</table>

</details>

默认保留 **16×16 原字库**，转换 8,527 条消息和 2,039 个原字形。两种字号都补齐了存档命名键盘上缺失的 45 个字符，修正了 [5-1 的输入提示与判定](#常见问题)。启动器、PC 设置和部分图片仍为英文。

## 安装

**先准备好下列三项。** 工具包只含转换工具和插件，游戏和汉化资源需自行提供。整个转换过程可离线完成。

| 准备项 | 已验证版本 | 怎么选 |
| --- | --- | --- |
| [PC 原生版](https://github.com/josiahg2502-glitch/NewSuperPaperBros/releases/tag/v1.0.8) | Windows x64 v1.0.8，已导入美版 `R8PE01 Rev 0` | `--game` 指向同时包含 `Disc` 和 `engine` 的安装目录 |
| Wii 汉化资源 | `R8PC01`，基于日版的汉化 | `--zh` 指向包含 `font`、`msg`、`win` 的 `files` 目录 |
| Python | 推荐 3.12 | 在 PowerShell 运行 `python --version` 检查，默认模式无需第三方 Python 包 |

<details>
<summary>只有 Wii 汉化镜像？展开查看需要导出的文件</summary>

在 Dolphin 的游戏属性中打开文件系统，导出数据分区的 `files` 目录。汉化资源沿用日版的 JP 路径。请传入导出的目录，脚本无法直接读取 WBFS、ISO 或存档文件。

```text
files/
├── font/papermarioset_JPN.bfn
├── msg/JP/global.txt
├── msg/JP/machi.txt
├── msg/JP/stg1.txt … stg8.txt
└── win/jp/filesel.tpl, nameent.tpl, pause.tpl
```

</details>

### 1. 下载并解压

在 [Releases](https://github.com/nosnakeob/NewSuperPaperBros-ZH/releases/latest) 下载 **`SPM-ZH-windows-x64.zip`**，解压到单独的目录。这个包已包含 `zh.dll`，可以直接使用。GitHub 自动生成的 Source code 包需要自行编译。

### 2. 生成中文模组

在解压目录打开 PowerShell，把下面两个示例路径换成自己的路径并运行。只想校验输入时，在命令末尾加 `--check`。

```powershell
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files"
```

看到 `Built` 后，在当前目录下找到 **`out\SPM-ZH`**。默认使用 16×16 字库，不会改动游戏文件或存档。

#### 大字模式

**直接放大原字库到 24×24**，在生成命令中加 `--font-size 24` 即可。仍然传入原始 R8PC01 资源，无需额外下载字体或安装 Python 包。

```powershell
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files" --font-size 24 --output "out24"
```

#### 圆体与高清贴图

**复现上面的实机截图**，将以下两个文件放到 `build.py` 旁边，保留文件原貌。

- [`char_list.txt`](https://github.com/Qi-Busiyi-Hanhuazu/SuperPaperMarioChsLocalizationRevise/blob/f110bc7e448212634d1b0aae8a2bd9fed4f079d4/acg_hanhuazu/char_list.txt) 是原 ACG 字库的字符表。下载原始文件，保留开头的空格和字符顺序。
- [`Wii.zip`](https://github.com/user-attachments/files/36901354/Wii.zip) 是 [#1 中提供的中文高清贴图包](https://github.com/nosnakeob/NewSuperPaperBros-ZH/issues/1#issuecomment-8130958097)，出处见[原作者视频](https://www.bilibili.com/video/BV1G3411F7Fy/)。直接使用原压缩包，文件名可以改，请勿重新打包。

```powershell
python -m pip install Pillow xxhash
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files" --rounded --charset ".\char_list.txt" --hd-pack ".\Wii.zip" --output "out-round"
```

生成的模组在 **`out-round\SPM-ZH`**。两个选项可分开使用。

| 想要的效果 | 在默认生成命令后添加 | 额外准备 |
| --- | --- | --- |
| 仅用 24×24 圆体 | `--rounded` | Pillow、Windows 幼圆和工具包目录下的 `char_list.txt` |
| 16×16 字库配高清贴图 | `--hd-pack ".\Wii.zip"` | Pillow 和原压缩包 |
| 原字库放大到 24×24，配高清贴图 | `--font-size 24 --hd-pack ".\Wii.zip"` | Pillow、xxhash 和原压缩包 |

`--rounded` 会读取本机 `%WINDIR%\Fonts\SIMYOU.TTF`，自动启用 24×24 并适度加粗。若未安装幼圆，或想使用其他已获授权的字体，可改用 `--font-size 24 --ttf`。以下示例沿用上一版截图中的微软雅黑粗体。

```powershell
python -m pip install Pillow
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files" --font-size 24 --ttf "$env:WINDIR\Fonts\msyhbd.ttc" --charset ".\char_list.txt" --output "out24-ttf"
```

大字模式使用三页字库，常规汉字每字占 19 像素宽。自选字体缺字时回退到原字形。请使用原始 BFN 和配套文本。工具包不附带字体、字符表或高清贴图。

### 3. 复制并启用

退出游戏，在启动器点击 **Mods → Open the mods folder**，把整个 **`SPM-ZH` 文件夹**复制进去。更新版本或更换字号时，先把旧文件夹移到 `mods` 之外备份，只保留一个版本。回到 Mods 页勾选 `SPM-ZH` 并重启游戏。读档页出现上图中的“存档复制”和“返回”就说明中文菜单已载入。

> [!IMPORTANT]
> 从 v0.2.0 升级需要重新生成并整体替换模组。新版键盘同时依赖插件、字库、字形映射和配套文本，混用旧文件可能导致乱码或无法启动。

<details>
<summary>核对安装目录</summary>

```text
engine/UserData/mods/SPM-ZH/
├── code/zh.dll
├── glyphs.bin
├── textures/    # 仅启用 --hd-pack 时生成
└── files/
    ├── font/
    ├── msg/US/
    └── win/us/
```

如果目录多套了一层 `SPM-ZH`，请把包含 `glyphs.bin` 的那一层直接放进 `mods`。

</details>

## 常见问题

<details>
<summary>5-1 的居民要我输入什么？（含这一段的操作提示和实机画面）</summary>

键盘出现时，输入小写 **`please`**，选“结束”。第二次仍然输入同一个词。对方要求再来三遍时，每次都单独输入并确认一次。五次都答对后，居民会给出下一步提示。

<table>
  <tr>
    <th width="50%">对话提示</th>
    <th width="50%">键盘输入</th>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/crag.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/crag.png" width="100%" alt="5-1 居民要求输入 please"></a></td>
    <td width="50%"><a href="screenshots/input.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@8b17f48b60eb1ac5ed19c38db4050fd814eb0f66/screenshots/input.png" width="100%" alt="键盘下方提示请输入小写 please，输入栏已有六个字母"></a></td>
  </tr>
</table>

</details>

**高清贴图没有生效怎么办？**

确认模组内有 `textures` 文件夹，且引擎已开启贴图替换（`texture_replacements = true`）。标题画面会显示“请按下”和独立的 ② 图标，游戏中的计分栏会显示“分数”和“金币”。16×16 模式生成 22 张贴图，24×24 模式生成 24 张。使用自选字体时，高清字库也会按同一字体重绘。

若工具提示压缩包不匹配，可用 `Get-FileHash .\Wii.zip` 核对原包的 SHA-256 值。

```text
46fcc7eec1785131f395cfa0cfbbad925f9eab523a4a2b7cc5585efa97c6d875
```

<details>
<summary>装过其他高清包，为什么标题、分数和金币仍是英文？</summary>

v1.0.8 [优先读取全局贴图，再按模组文件夹名从后往前读取](https://github.com/josiahg2502-glitch/NewSuperPaperBros/blob/v1.0.8/wiicompiled/aurora-main/lib/gfx/texture_replacement.cpp#L535-L546)。如果英文高清包放在 `engine/UserData/texture_replacements` 里，同一位置的中文贴图就不会生效。

以 `SPM_HD_4x_BC3` 为例，退出游戏，先把原包备份到 `mods` 和全局贴图目录之外。将整个 `SPM_HD_4x_BC3` 文件夹从全局贴图目录移到 `engine/UserData/mods/SPM-HD/textures/` 下。可自行新建这两层目录，不要在全局目录保留另一份。重启后启用 `SPM-HD` 和 `SPM-ZH`。

```text
engine/UserData/mods/
├── SPM-HD/textures/SPM_HD_4x_BC3/    # 原来的高清包
└── SPM-ZH/textures/                  # --hd-pack 生成的中文贴图
```

这样，同一位置使用中文贴图，其余部分仍用原高清包。停用 `SPM-ZH` 即可恢复英文显示。若要撤销这次整理，退出游戏后将原包移回原目录。

</details>

**旧存档能继续玩吗？**

已在独立副本中实测读取已导入的旧档并与城镇居民对话。工具不负责导入或转换存档。美版命名键盘保留原有输入规则，共 113 个可见字符和一个空格键。部分旧中文档名可能显示不正确，尤其是原编码使用 `0x8C` 或 `0x9C` 作前缀的字符。

**提示 `Version mismatch` 怎么办？**

先检查报错文件的路径、引擎版本和游戏区域。同一游戏编号的汉化镜像也可能有不同资源，可对照 [输入文件校验值](inputs.json) 核查。升级引擎前请先停用模组。

**如何更新或切回英文？**

在 Mods 页取消勾选 `SPM-ZH` 并重启即可恢复英文。再次生成时可加 `--output ".\new-build"` 指定新目录。生成器不会覆盖已有模组。更新时先将旧版完整移出 `mods`，避免混用插件和字形表。

**游戏内文字显示异常怎么办？**

尚未逐章通关，商店、小游戏、烹饪等动态文本仍可能有排版或占位符问题。可先停用其他模组，核对引擎版本和模组目录。如果仍有异常，取消勾选本模组并重启即可恢复英文。

## 开发与构建

<details>
<summary>从源码编译插件并运行测试</summary>

在 Visual Studio 2022 的 **x64 Native Tools Command Prompt** 中运行。需安装 MSVC 和 Windows SDK，编译会用到上游安装目录自带的 `mod-sdk/spm_mod_api.h`。

```bat
python -m pip install Pillow xxhash
python -m unittest -v
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files" --compile
```

单元测试使用合成数据，无需游戏。未安装相应可选依赖时，会跳过部分高清贴图测试。`--compile` 在本机编译插件，发布包默认使用经过校验的预编译插件。

</details>

<details>
<summary>如何处理消息顺序、占位符和字库兼容问题</summary>

[build.py](build.py) 按照美版键名和出现顺序对齐 10 个文本文件中的消息，保留重复条目，按美版事件调用约定转换数字及物品占位符。它从本地 BFN 字库构建一张双向映射，用不重叠的前缀和后缀字节表示中文字符。

[zh.c](zh.c) 通过上游模组 API 让前缀占零宽度，在后缀到达时返回完整字形。插件将较大的字库放到备用内存堆，绘制文字时把采样高度从 256 调为 1024，随后恢复原值。

[font24.py](font24.py) 将 24×24 字形写入三张 512×1024 的 I4 纹理。每页可放 21×42 = 882 个字形，两页或一张 1024×1024 纹理只能放 1,764 个。美版绘制函数会将行号折回页内，插件在实际绘制时按字形编号切换纹理。16×16 模式保留第一张原始字库，新增第二张用于键盘字符。

[keyboard_font.py](keyboard_font.py) 从本机美版 BFN 提取命名键盘字符，保留重音、连字和特殊符号。新版 `glyphs.bin` 使用 `ZK16` 或 `ZK24` 标记，并在映射表后附上可见键位的编码。为让 Œ 和 œ 可以单独输入，中文前缀 `0x8C` 和 `0x9C` 改用 `0xF7` 和 `0xF8`。

[hd_pack.py](hd_pack.py) 校验原压缩包，将标题、开始提示和计分栏贴图匹配到美版。24×24 模式按实际字形位置重排高清字库，以各页纹理的 xxHash64 值命名。

绘制 24×24 字形时，美版引擎跳过每格顶部两行。生成器在实际采样区域的上下各留一行空白，将笔画放在从 0 开始计数的第 3 至 22 行，避免裁掉字头或字脚。

</details>

## English

An unofficial Simplified Chinese localization adapter for New Super Paper Bros. v1.0.8 on Windows x64. Supply your own imported US Rev 0 game (R8PE01) and extracted Chinese fan translation resources (R8PC01).

1. Download and extract the [Windows kit](https://github.com/nosnakeob/NewSuperPaperBros-ZH/releases/latest/download/SPM-ZH-windows-x64.zip). Python 3.12 is recommended.
2. Run `python build.py --game <PC-root> --zh <extracted-files-directory>` in the extracted kit folder.
3. Copy the complete `out/SPM-ZH` folder into `engine/UserData/mods`, enable it and restart. Source builds require `--compile` in the VS 2022 x64 Native Tools prompt.

Both font sizes restore the 45 missing name-entry characters and correct the Chapter 5-1 keyboard prompt and answer check. Move the previous mod outside the mods folder and regenerate the entire mod when upgrading.

For larger text, add `--font-size 24`. To match the screenshots, install Pillow and xxhash, put the original `char_list.txt` and `Wii.zip` next to `build.py`, then add `--rounded --hd-pack ".\Wii.zip"`. The rounded preset uses Windows YouYuan. See [the setup instructions](#圆体与高清贴图) for file links, custom fonts and the separate HD option. No game data, fonts or texture packs are included.

## 致谢与许可

译文、字库和中文菜单来自原 Wii 民间汉化团队。感谢原汉化作者、高清贴图制作者和 PC 移植项目的开发者，也感谢 [Darth-Koopa 在 #1 中提供的截图和复测建议](https://github.com/nosnakeob/NewSuperPaperBros-ZH/issues/1)。本项目只做移植适配，与任天堂、上游项目和原汉化团队均无隶属关系。

[MIT](LICENSE) 仅适用于本项目原创代码和文档。截图用于展示适配效果，画面中的游戏内容、汉化资源及上游 SDK 的权利归各自权利人所有。请使用自己有权使用的资源。
