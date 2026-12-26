<h1 align="center">超级纸片马里奥 · PC 版中文适配</h1>

<p align="center">
  将已有的 Wii 汉化资源转换成 <a href="https://github.com/josiahg2502-glitch/NewSuperPaperBros">New Super Paper Bros.</a> 简体中文模组
</p>

<p align="center">
  <strong><a href="https://github.com/nosnakeob/NewSuperPaperBros-ZH/releases/latest/download/SPM-ZH-windows-x64.zip">下载 Windows x64 工具包</a></strong>
  · <a href="#安装">安装指南</a>
  · <a href="#常见问题">常见问题</a>
  · <a href="#english">English</a>
</p>

<p align="center">
  <a href="screenshots/dialogue.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@afd62e6b79c65c62efab22912c5031a69791239c/screenshots/dialogue.png" width="100%" alt="峡谷镇的居民对话，中文分两行显示，右下角有翻页提示"></a>
</p>

<table>
  <tr>
    <th width="50%">暂停菜单 · 角色与属性</th>
    <th width="50%">读档确认 · 中文操作按钮</th>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/menu.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@afd62e6b79c65c62efab22912c5031a69791239c/screenshots/menu.png" width="100%" alt="暂停菜单中的角色、精灵、道具和属性说明"></a></td>
    <td width="50%"><a href="screenshots/confirm.png"><img src="https://cdn.jsdelivr.net/gh/nosnakeob/NewSuperPaperBros-ZH@afd62e6b79c65c62efab22912c5031a69791239c/screenshots/confirm.png" width="100%" alt="读取数据 1 的提示框和底部中文按钮"></a></td>
  </tr>
</table>

点击图片放大，或[查看全部截图](screenshots/)。适配范围包括 **8,527 条文本、2,039 个字形**，以及存档选择、命名和暂停菜单。启动器、PC 设置和部分图片仍为英文。

> 本项目仅分享个人移植成果，按现状提供，不承诺后续维护、版本适配或技术支持。欢迎自行研究和修改。

## 安装

**先准备好下列三项。** 工具包只含转换工具和插件，游戏和汉化资源需自行提供。整个转换过程可离线完成。

| 准备项 | 已验证版本 | 怎么选 |
| --- | --- | --- |
| [PC 原生版](https://github.com/josiahg2502-glitch/NewSuperPaperBros/releases/tag/v1.0.8) | Windows x64 v1.0.8，已导入美版 `R8PE01 Rev 0` | `--game` 指向同时包含 `Disc` 和 `engine` 的安装目录 |
| Wii 汉化资源 | `R8PC01`，基于日版的汉化 | `--zh` 指向包含 `font`、`msg`、`win` 的 `files` 目录 |
| Python | 推荐 3.12 | 在 PowerShell 运行 `python --version` 检查，无需安装第三方包 |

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

看到 `Built` 后，在当前目录下找到 **`out\SPM-ZH`**。默认输出不会改动游戏文件或存档。

### 3. 复制并启用

退出游戏，在启动器点击 **Mods → Open the mods folder**，把整个 **`SPM-ZH` 文件夹**复制进去。回到 Mods 页勾选 `SPM-ZH` 并重启游戏。读档页出现上图中的“存档复制”和“返回”就说明中文菜单已载入。

> [!IMPORTANT]
> 请完整复制模组。单独替换字库或缺少插件可能导致游戏无法启动。

<details>
<summary>核对安装目录</summary>

```text
engine/UserData/mods/SPM-ZH/
├── code/zh.dll
├── glyphs.bin
└── files/
    ├── font/
    ├── msg/US/
    └── win/us/
```

如果目录多套了一层 `SPM-ZH`，请把包含 `glyphs.bin` 的那一层直接放进 `mods`。

</details>

## 常见问题

**旧存档能继续玩吗？**

已在独立副本中实测读取已导入的旧档并与城镇居民对话。工具不负责导入或转换存档。旧档名中超出兼容编码范围的字符可能显示不正确，新建档案仍使用美版输入规则。

**提示 `Version mismatch` 怎么办？**

先检查报错文件的路径、引擎版本和游戏区域。同一游戏编号的汉化镜像也可能有不同资源，可对照 [输入文件校验值](inputs.json) 核查。升级引擎前请先停用模组。

**如何更新或切回英文？**

在 Mods 页取消勾选 `SPM-ZH` 并重启即可恢复英文。再次生成时可加 `--output "D:\Temp\new-build"` 指定新目录。生成器不会覆盖已有模组。更新时先将旧版完整移出 `mods`，避免混用插件和字形表。

**游戏内文字显示异常怎么办？**

尚未逐章通关，商店、小游戏、烹饪等动态文本仍可能有排版或占位符问题。可先停用其他模组，核对引擎版本和模组目录。如果仍有异常，取消勾选本模组并重启即可恢复英文。

## 开发与构建

<details>
<summary>从源码编译插件并运行测试</summary>

在 Visual Studio 2022 的 **x64 Native Tools Command Prompt** 中运行。需安装 MSVC 和 Windows SDK，编译会用到上游安装目录自带的 `mod-sdk/spm_mod_api.h`。

```bat
python -m unittest -v
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files" --compile
```

单元测试使用合成数据，无需游戏。`--compile` 在本机编译插件，发布包默认使用经过校验的预编译插件。

</details>

<details>
<summary>如何处理消息顺序、占位符和字库兼容问题</summary>

[build.py](build.py) 按照美版键名和出现顺序对齐 10 个文本文件中的消息，保留重复条目，按美版事件调用约定转换数字及物品占位符。它从本地 BFN 字库构建一张双向映射，用不重叠的前缀和后缀字节表示中文字符。

[zh.c](zh.c) 通过上游模组 API 让前缀占零宽度，在后缀到达时返回完整字形。插件将较大的字库放到备用内存堆，绘制文字时把采样高度从 256 调为 1024，随后恢复原值。

</details>

## English

This project is shared as-is for reference. Ongoing maintenance, compatibility updates and technical support are not guaranteed. Feel free to fork and adapt it.

An unofficial Simplified Chinese localization adapter for New Super Paper Bros. v1.0.8 on Windows x64. Supply your own imported US Rev 0 game (R8PE01) and extracted Chinese fan translation resources (R8PC01).

1. Download and extract the [Windows kit](https://github.com/nosnakeob/NewSuperPaperBros-ZH/releases/latest/download/SPM-ZH-windows-x64.zip). Python 3.12 is recommended.
2. Run `python build.py --game <PC-root> --zh <extracted-files-directory>` in the extracted kit folder.
3. Copy the complete `out/SPM-ZH` folder into `engine/UserData/mods`, enable it and restart. Source builds require `--compile` in the VS 2022 x64 Native Tools prompt.

## 致谢与许可

译文、字库和中文菜单来自原 Wii 民间汉化团队。感谢原汉化作者和 PC 移植项目的开发者。本项目只做移植适配，与任天堂、上游项目和原汉化团队均无隶属关系。

[MIT](LICENSE) 仅适用于本项目原创代码和文档。截图用于展示适配效果，画面中的游戏内容、汉化资源及上游 SDK 的权利归各自权利人所有。请使用自己有权使用的资源。
