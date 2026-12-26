# NewSuperPaperBros-ZH

把已有的《超级纸片马里奥》Wii 中文汉化资源转换为 [New Super Paper Bros.](https://github.com/josiahg2502-glitch/NewSuperPaperBros) 可加载的简体中文模组。

**[下载 Windows x64 工具包](https://github.com/nosnakeob/NewSuperPaperBros-ZH/releases/latest)** · [适配的上游版本 v1.0.8](https://github.com/josiahg2502-glitch/NewSuperPaperBros/releases/tag/v1.0.8) · [字体兼容问题 #67](https://github.com/josiahg2502-glitch/NewSuperPaperBros/issues/67)

译文、字库和中文菜单来自原 Wii 民间汉化团队。感谢原汉化作者及 PC 移植项目的开发者。本项目只做移植适配，与任天堂、上游项目和原汉化团队均无隶属关系。

## 使用前准备

工具离线运行，仅使用 Python 标准库。发布包包含 Windows x64 插件和转换脚本，**不含游戏、译文、字库、菜单图、存档或镜像下载功能**。请自行准备有权使用的以下文件。

| 输入 | 已验证版本 | 选择目录 |
| --- | --- | --- |
| PC 原生版 | Windows x64 v1.0.8，已导入美版 R8PE01 Rev 0 | 包含 `Disc` 和 `engine` 的安装根目录 |
| Wii 汉化资源 | R8PC01，基于日版的汉化 | 解包后的 `files` 目录 |
| Python | 推荐 3.12 | 命令行中能运行 `python --version` |

如果只有 Wii 镜像，可以在 Dolphin 的游戏属性中打开文件系统，导出数据分区的 `files` 目录。脚本直接读取下列文件，不能把 WBFS、ISO 或存档文件作为输入。汉化资源沿用日版的 JP 路径。

```text
files/
├── font/papermarioset_JPN.bfn
├── msg/JP/global.txt
├── msg/JP/machi.txt
├── msg/JP/stg1.txt … stg8.txt
└── win/jp/filesel.tpl, nameent.tpl, pause.tpl
```

## 安装

1. 下载 Releases 中的 **SPM-ZH-windows-x64.zip**，解压到单独的目录。GitHub 自动生成的 Source code 包需要自行编译。
2. 在解压目录打开 PowerShell，按自己的路径修改并运行下面的命令。只想校验输入可以在命令末尾加 `--check`。

```powershell
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files"
```

3. 看到 `Built` 后退出游戏，把整个 `out\SPM-ZH` 文件夹复制到启动器 **Mods → Open the mods folder** 打开的目录。最终应当能看到以下结构。不要只复制字库，缺少插件时游戏可能无法启动。

```text
engine/UserData/mods/SPM-ZH/
├── code/zh.dll
├── glyphs.bin
└── files/
    ├── font/
    ├── msg/US/
    └── win/us/
```

4. 在 Mods 页确认勾选 `SPM-ZH`，重新启动游戏。在选择存档的界面检查中文按钮。恢复英文时取消勾选并重启，或退出后把整个 `SPM-ZH` 移出模组目录。

生成器不会写入游戏安装目录或读取存档，默认输出到当前目录下的 `out`。再次生成可指定 `--output "D:\Temp\new-build"`，已有的同名模组不会被覆盖。更新时请先把旧版完整移出模组目录，避免混用不同版本的插件和字形表。

## 范围与限制

- 转换 10 个文本文件、8,527 条记录、2,039 个字形，适配存档选择、命名和暂停菜单资源。启动器、PC 设置及部分图片仍保留英文。
- 在独立副本实测了读档和城镇居民对话。未逐章通关，商店、小游戏、烹饪等动态文本仍可能有排版或占位符问题。
- 不转换或导入存档。旧档名中落在兼容编码范围内的字符会沿用原字形，其他字符可能显示不正确。新建档案沿用美版输入规则。
- 仅针对表中所列的引擎和资源。遇到 `Version mismatch` 时请核对文件路径和版本，输入文件的 SHA-256 见 [inputs.json](inputs.json)。汉化镜像即使有相同编号，内部资源也可能不同。升级引擎前请先停用模组。
- 如遇异常，先单独启用本模组。反馈时提供版本、所在章节、复现步骤和出错文件名即可，请勿上传游戏文件或个人存档。

## 从源代码构建

在 Visual Studio 2022 的 **x64 Native Tools Command Prompt** 中运行。需安装 MSVC 和 Windows SDK，使用上游安装目录自带的 `mod-sdk/spm_mod_api.h`。无需下载其他 Python 包。

```bat
python -m unittest -v
python build.py --game "D:\Games\NewSuperPaperBros" --zh "D:\SPM-CN\files" --compile
```

单元测试使用合成数据，无需游戏。源代码构建通过 `--compile` 在本机编译插件，发布包默认使用经过校验的预编译插件。

## 实现

[build.py](build.py) 依照美版键名和出现顺序对齐消息，保留重复条目，按美版事件调用约定转换数字及物品占位符。它从本地 BFN 字库构建一张双向映射，用不重叠的前缀和后缀字节表示中文字符。

[zh.c](zh.c) 通过上游模组 API 让前缀占零宽度，在后缀到达时返回完整字形。插件将较大的字库放到备用内存堆，在绘制文字时把采样高度从 256 调为 1024，随后恢复原值。引擎和游戏原文件无需修改。

## English

Unofficial Simplified Chinese localization adapter for New Super Paper Bros. v1.0.8 on Windows x64. Supply your own imported US Rev 0 game (R8PE01) and extracted Chinese fan translation resources (R8PC01). Download the Windows kit above, then run `python build.py --game <PC-root> --zh <extracted-files-directory>`. Copy the complete `out/SPM-ZH` folder into `engine/UserData/mods` and restart. Source builds require `--compile` in the VS 2022 x64 Native Tools prompt. No game or translation assets are distributed.

[MIT](LICENSE) 仅适用于本项目原创代码和文档。上游 SDK、游戏和汉化资源的权利归各自权利人所有。
