# 南京大学硕士论文写作 Harness

一套面向南京大学学术型和专业型硕士研究生的写作工具，支持 Word 建稿、章节规划、格式检查和盲审前自查。可直接使用空白模板，也可作为 Codex 技能或 Python 命令行工具使用。

## 直接使用 Word

- [学术学位硕士空白模板](nju-thesis-harness/assets/academic.docx)
- [专业学位硕士空白模板](nju-thesis-harness/assets/professional.docx)
- [规范索引及官方文件入口](nju-thesis-harness/references/rules.md)
- [论文结构与写作方法](nju-thesis-harness/references/writing.md)
- [Word 排版、目录更新与送审检查](nju-thesis-harness/references/word.md)

下载后另存副本，替换 `〔〕` 中的写作提示。修改完标题和题注后，在 Word 中按 Ctrl+A、F9 更新各项域和目录。

## 在 Codex 中使用

把仓库中的 [nju-thesis-harness](nju-thesis-harness/) 子目录完整复制到 `~/.codex/skills/`。确认 `~/.codex/skills/nju-thesis-harness/SKILL.md` 存在。重新打开 Codex 后可这样调用。

```text
$nju-thesis-harness 请帮我新建南京大学硕士论文写作项目，并给出分章计划。
```

## 通过命令行使用

在仓库根目录运行。Python 3.9 及以上版本即可，无需额外依赖。以下命令将写作项目保存在仓库之外。

```bash
python nju-thesis-harness/scripts/thesis.py verify
python nju-thesis-harness/scripts/thesis.py init ../my-thesis --degree academic
python nju-thesis-harness/scripts/thesis.py plan ../my-thesis
python nju-thesis-harness/scripts/thesis.py check ../my-thesis/draft.docx --stage draft
```

专硕选择 `--degree professional`。建稿后可按需修改项目内的 `plan.json`，再次运行 `plan` 更新预算。检查阶段可选 `draft`、`blind`、`final`。完整操作见 [SKILL.md](nju-thesis-harness/SKILL.md)。

## 使用边界

脚本在本地运行，不上传文稿。请将草稿、原始资料及检查报告存放在技能和仓库之外。盲审检查只提示风险，不会自动移除身份信息。

这是独立整理的辅助工具，未获校方认证。提交前请核对[南京大学研究生院](https://grawww.nju.edu.cn/)及所在院系当批次文件。示例篇幅和排版预设可调整。
