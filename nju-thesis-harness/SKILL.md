---
name: nju-thesis-harness
description: "为南京大学学术型、专业型硕士学位论文建立 Word 写作项目，梳理论证结构，规划篇幅，检查格式、引文和送审风险。适用于南大硕士论文的建稿、修改、排版与提交前自查。其他学校、本科、博士及期刊投稿不直接套用。"
---

# 南京大学硕士论文写作

## 入口

收到请求后，先识别任务是建稿、规划、写作、修改还是检查。只执行所需阶段。以本目录为资源根目录，所有新稿和报告都保存在使用者单独的项目目录里。未经要求，不上传稿件，不将项目资料写回技能。

- 先读 [校级规范与适用范围](references/rules.md)，区分校级明文、硕士参照、院系补充和可调整的排版建议。对当前批次的要求，优先查研究生院和所在院系最新原文。
- 做章节设计、起草或修改时读 [论证与写作流程](references/writing.md)。使用本次给出的证据，严禁把假设、示例和待补数据写成已证实的结果。
- 做 Word 编辑、匿名检查或交稿时读 [Word 操作与送审检查](references/word.md)。模板是通用起点，不能保证覆盖每个院系的补充要求。

## 使用方式

可直接复制 assets 内的学硕或专硕空白 DOCX。命令行需要 Python 3.9 或以上，仅用标准库。以下命令在技能目录执行，输出路径可改成自己的绝对路径。Windows 也可以把 python 换成 py -3。

```text
python scripts/thesis.py init ../my-thesis --degree academic
python scripts/thesis.py plan ../my-thesis
python scripts/thesis.py check ../my-thesis/draft.docx --stage draft
python scripts/thesis.py check ../my-thesis/review.docx --stage blind --out ../my-thesis/review-check.md
python scripts/thesis.py check ../my-thesis/draft.docx --stage final
python scripts/thesis.py verify
```

1. 学硕用 academic，专硕用 professional。尚未明确学位类型时，可先做论证规划，建稿前核实封面类型。已经有稿件时，在副本上工作，单独使用 check 即可。
2. init 创建 draft.docx、plan.json 和 plan.md。在 plan.json 中设置目标字数、正文页数、章节名称和比例权重，运行 plan 生成新的分章预算。plan.md 专供脚本重建，人工笔记另存。脚本不会根据预算修改 Word 章节。
3. 先对照研究问题与证据，再编辑段落和图表。发生结构调整时同步更新提纲、摘要线索、交叉引用、目录和篇幅。保留未受影响的部分，报告改动和仍缺的证据。
4. check 只读检查本地 DOCX。draft 用于起草，blind 用于已另存的送审副本，final 用于正式归档稿。先修复“需处理”，再核实“提醒”，最后按人工清单查看完整打印版。脚本不代替盲审脱敏、学术判断、查重或格式审批。
5. verify 检查发行文件是否改变或混入多余文件。分发时只分享干净的技能包，严禁附带私人工作目录、检查报告或对话记录。

## 验收

交付可直接使用的文件和简短变更说明。清楚区分已检查事项、待用户核实事项与不能自动确认的项目。不要代签、代选原创性或人工智能使用声明。没有完整论文时，不从题录推算别人的章节篇幅。
