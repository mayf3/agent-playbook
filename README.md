# Agent Playbook

[中文说明](README.zh-CN.md) · [Write your first guide](docs/guide.md) · [MIT](LICENSE)

**Which instructions apply to this task, and what is still missing before handoff?**

Imagine asking an agent to rename a note. The editor promises to keep its body.
An older save routine clears it. Both instructions sound reasonable in isolation.
Agent Playbook brings them into the same plan, shows the disagreement, and
checks whether the evidence for the fix belongs to the revision you intend to use.

The example runs offline on Python 3.10+ with the standard library. No account,
model, or service is needed.

## Try it in a minute

```sh
git clone https://github.com/mayf3/agent-playbook.git
cd agent-playbook
python3 playbook.py demo
```

```text
conflict.json   blocked   Conflict on title-edit.body (editor=keep, legacy-save=reset).
stale.json      blocked   Check 'body-unchanged' covers 'note-v6'. Rerun it for 'note-v7'.
review.json     review    Obtain the required review for this artifact.
approval.json   approval  Obtain approval for this artifact.
ready.json      ready     All required records match.
```

Each row is an independent [synthetic receipt](samples). A receipt is a record of
the task, the plan used, the artifact under consideration and the evidence supplied
for it. The example artifact is `note-v7`. Even a passing test for `note-v6`
leaves this handoff blocked.

## From instructions to a decision

1. **Find the disagreement.** Run `python3 playbook.py plan edit-title-before`.
   Both topics use the exact key `title-edit.body` with different values.
   The command shows both sources and exits with code 1.
2. **Choose a compatible implementation.** Run `python3 playbook.py plan edit-title`.
   The [guide](guide.json) selects a title-only update. The common prerequisite
   appears once, followed by the joint decision and the agent's work. The unrelated
   word counter stays out of the plan.
3. **Check a specific revision.** Supply the task and artifact you actually expect,
   independently of the receipt.

```sh
python3 playbook.py check samples/ready.json --expect-task edit-title --expect-artifact note-v7 --json
```

Try changing `note-v7` to `note-v8` in the command. The same receipt now blocks.
Without the two expectation flags, the receipt itself supplies the task and
artifact. Changing any selected instruction also invalidates the recorded plan hash.

| Decision | What to do next |
| --- | --- |
| `blocked` | Resolve rule conflicts, stale inputs, missing checks, failures or mismatched revisions. |
| `review` | Obtain the review required by this task for this exact artifact. |
| `approval` | Record the responsible person's approval for this artifact. |
| `ready` | The supplied records agree. Hand them to the person or system responsible for the next action. |

Use [the guide](docs/guide.md) to model your own task or share [the handoff checklist](docs/handoff.md)
with an agent. The CLI reads local JSON. It never runs a test described in a receipt,
verifies someone's identity, grants permission, or publishes anything. A `ready` result
is only as reliable as the supplied records.

## Verification

```sh
python3 -m unittest discover -s tests
```

If you have Lean 4.19.0 installed, run `python3 formal/compare.py`.
[The Lean model](formal/Decision.lean) proves the exact condition for `ready` and
that an artifact mismatch blocks. The comparison runs all 128 combinations of seven
Boolean inputs against the Python decision function. This covers the decision rule
only. The parser, topic selection and real-world evidence are outside the proof.

All examples are fictional. The code and documentation are available under the [MIT License](LICENSE).
