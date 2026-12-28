# Git 提交规范

本仓库采用 Conventional Commits。普通提交的首行使用 `type(scope): 中文摘要`。

- 类型使用 `feat`、`fix`、`docs`、`test`、`refactor`、`perf`、`build`、`ci`、`style`、`chore` 或 `revert`。
- 范围以小写英文字母开头，可包含小写字母、数字和连字符。按改动选用 `font`、`keyboard`、`textures`、`builder`、`plugin`、`readme`、`repo` 等。
- 使用半角冒号和一个空格。整行不超过 72 个字符，中文摘要以动词开头，说明具体改动，末尾不加句号。
- 正文与标题之间空一行。需要时说明原因和验证结果。仅关联议题时用 `Refs: #1`，不要自动关闭待复测的议题。

示例

```text
fix(font): 调整大字字形位置以免顶部笔画被裁切

Refs: #1
```

在新克隆的仓库中运行 `git config --local core.hooksPath .githooks` 启用提交检查，需要 PATH 中的 Python 3。若已配置其他钩子，先合并检查逻辑，保留原有钩子。提交前逐项确认暂存文件和标题。Git 自动生成的合并与回退标题可保留。
