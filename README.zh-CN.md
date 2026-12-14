# Agent Playbook

[English](README.md) · [配置指南](docs/guide.md) · [交接清单](docs/handoff.md) · [MIT 许可](LICENSE)

**让人和 Agent 在动手前看清规则冲突，交付时核对同一份成果。**

假设你请 Agent 给笔记改标题。编辑器要求保留正文，旧保存逻辑却会清空正文。
单看每份说明都讲得通，放到同一个任务里才看出矛盾。
这套工具会把相关说明按依赖顺序列出来，指出分歧来自哪里，再核对修复后交来的检查记录。

## 一分钟试用

只需 Python 3.10 或更高版本。示例在本机运行，不需要安装依赖、登录或调用大模型。

```sh
git clone https://github.com/mayf3/agent-playbook.git
cd agent-playbook
python3 playbook.py demo
```

五份[虚构的交付记录](samples)分别展示同一个任务可能遇到的五种情况。

| 示例 | 结果 | 发生了什么 |
| --- | --- | --- |
| `conflict.json` | `blocked` | 编辑器要保留正文，旧保存逻辑却要重置正文。 |
| `stale.json` | `blocked` | 目标是第 7 版，正文检查通过的却是第 6 版。 |
| `review.json` | `review` | 检查已通过，任务要求的复核仍然缺失。 |
| `approval.json` | `approval` | 已复核，还缺负责人对该版本的批准。 |
| `ready.json` | `ready` | 所需记录都指向目标版本，且满足当前规则。 |

## 看一次具体的交接

运行 `python3 playbook.py plan edit-title-before`，可以看到 `editor` 和 `legacy-save`
对同一个键 `title-edit.body` 分别要求 `keep` 和 `reset`。这条命令会按预期返回退出码 1。

运行 `python3 playbook.py plan edit-title`，可以看到[配置](guide.json)改选了只修改标题的保存方式。
共同的前置步骤只出现一次，字数统计等无关说明不会混进来。

| 谁负责 | 要完成什么 |
| --- | --- |
| 人 | 指明目标笔记和起始版本。 |
| 人与 Agent | 确认新标题，列出必须保留的字段。 |
| Agent | 只改标题，并比对保存前后的正文。 |

用你自己确定的任务与交付版本核对记录。

```sh
python3 playbook.py check samples/ready.json --expect-task edit-title --expect-artifact note-v7 --json
```

把命令中的 `note-v7` 改为 `note-v8` 再运行，原来的记录就会被拦下。
省略两个预期参数时，工具只按记录自报的任务与版本核对。
如果改动了任务实际用到的规则，计划摘要也会变化。应重新核查受影响的工作，保留原记录。

## 用在自己的项目里

1. 将 `guide.json` 复制到项目里。先挑一个高频任务，写明目标、所需主题、检查项和是否需要复核。
2. 给每个主题标出负责人、前置主题、操作提示和规则。需要比较的要求应使用完全相同的规则键。工具不会从自然语言推断冲突。
3. 运行 `python3 playbook.py plan edit-title --guide guide.json --json` 查看计划和摘要。
4. 在实际项目中完成工作，收集检查、复核和批准记录。参照 [ready.json](samples/ready.json) 填写独立记录，用 `check` 指定同一份配置及预期交付版本。

工具只检查提供的记录是否一致。它不会代跑检查、验证签署人身份、授予权限或执行发布。
示例中用短名称方便阅读，实际交付建议使用不可变的内容摘要或完整提交号。

## 验证实现

```sh
python3 -m unittest discover -s tests
```

已经安装 Lean 4.19.0 时，可以运行 `python3 formal/compare.py`。
[Lean 模型](formal/Decision.lean)证明了进入 `ready` 的充要条件，以及交付版本不匹配必定被拦下。
比对脚本覆盖七个布尔输入的全部 128 种组合。证明只覆盖决策函数，输入解析、选材过程和现实中证据的真实性另需验证。

代码与文档采用 [MIT 许可](LICENSE)。
