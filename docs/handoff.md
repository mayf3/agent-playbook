# A short handoff for a person and an agent

Paste the following into the task description, then fill in the brackets.
Keep the accepted scope and expected revision available outside the receipt.

> Our goal is [observable result]. Work on [input revision]. Preserve [constraint].
> Run the planner for [task] with [guide]. Tell me which decision needs a person,
> which step you can perform, and which checks will demonstrate the outcome.
> If two rules disagree, show both sources and the effect of each choice.
> After the work, identify the exact output revision and give me evidence for
> each check. Keep missing reviews and approvals empty. Report the decision
> and any remaining work. Stay within the actions I authorized.

## Worked example

| Moment | What the handoff should say |
| --- | --- |
| Before work | “The old save path clears the body. The editor requires it to survive. Can we use the title-only save path for this task?” |
| After the choice | “I will compare the body before and after saving, and verify the title separately.” |
| After a stale check | “The title check covers revision 7. The body check covers revision 6. I still need to compare the body for revision 7.” |
| After the checks | “Both checks cover revision 7. A reviewer must confirm it preserves the intended content.” |
| At handoff | “The recorded review and approval cover revision 7. Publication has not been attempted.” |

A change to the artifact calls for a new record. A change to the instructions
calls for a fresh plan. Link the earlier record when you explain what changed.

## 中文交接模板

> 目标是【可观察的结果】，从【输入版本】开始，必须保留【约束】。
> 请用【配置】查看【任务】的计划，说明哪些决定由我做，哪些步骤由你执行，以及如何验收。
> 如果规则冲突，列出双方来源和每个选择的后果。
> 工作结束后，给出准确的交付版本和每项检查的依据。
> 未取得的复核或批准留空，报告当前判断、剩余工作和下一位负责人。
> 执行范围以我已明确授权的操作为限。

例如，“标题检查覆盖了第 7 版，正文检查只覆盖第 6 版。我还要对第 7 版重跑正文比对。”
这句话能让接手的人直接判断哪里还缺证据。
