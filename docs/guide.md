# Write your first guide

Start with one task that recurs often enough to justify a checklist. Give it a
concrete outcome, such as changing a title while preserving the body. Use the
[example guide](../guide.json) as a reference.

## Start small

The complete guide below describes a fictional documentation change. Save it
as `.local/guide.json` after creating the `.local` directory in your checkout.
That directory is ignored by Git.

```json
{
  "tasks": {
    "fix-link": {
      "goal": "Repair a broken internal link without changing its label.",
      "topics": ["links"],
      "checks": ["target-exists", "label-unchanged"],
      "requires_review": false
    }
  },
  "topics": {
    "links": {
      "needs": [],
      "actor": "agent",
      "prompt": "Check the destination in the built site and compare the label.",
      "rules": {"link.label": "preserve"}
    }
  }
}
```

```sh
python3 playbook.py plan fix-link --guide .local/guide.json --json
```

Copy the `plan` value from this output into **a new record** when you begin the
work. Keep the original record if the plan changes. Use an immutable artifact ID
for the finished work. Gather real evidence separately from this summary.

## How selection works

- A task lists its direct topics. Each topic's `needs` lists prerequisites.
  The planner visits these depth first in the given order, listing each topic
  once. Missing references and cycles in this selection are errors.
- `human` means a person supplies a decision, `agent` means the agent carries
  out the step, and `joint` means they agree on the constraint together. These
  labels guide the conversation. They do not enforce access control.
- Rule keys represent exact questions. Two answers to `link.label` must match
  character for character. Use different keys for genuinely different scopes.
  Empty rule objects are fine. Prose is never parsed for hidden contradictions.
- Conflicts require a decision. Keep the original instructions visible, ask the
  responsible person to resolve the incompatible constraint, and revise the
  selected plan. The CLI gives no topic automatic precedence.
- The plan hash covers the task ID, its full definition and every selected topic.
  The input object has keys `task`, `spec` and `topics`, where `topics` maps
  topic IDs to definitions. It is serialized with Python's
  `json.dumps(inputs, sort_keys=True, separators=(",", ":"))`, encoded as UTF-8,
  and hashed with SHA-256. Object order and formatting do not matter. Array order
  does matter. An unrelated topic can change without invalidating this plan.

## Make a record

For a practice run, save the following as `.local/receipt.json`. Replace the
placeholder with the hash from your own plan. In this fictional example the checks
have already passed for `docs-v2`. The owner has yet to approve the change.

```json
{
  "task": "fix-link",
  "plan": "REPLACE_WITH_PLAN_HASH",
  "artifact": "docs-v2",
  "checks": {
    "target-exists": {"artifact": "docs-v2", "passed": true},
    "label-unchanged": {"artifact": "docs-v2", "passed": true}
  },
  "review": null,
  "approval": null
}
```

```sh
python3 playbook.py check .local/receipt.json --guide .local/guide.json --expect-task fix-link --expect-artifact docs-v2
```

Expect `approval` and exit code 1. After obtaining approval for that exact revision,
record `"approval": "docs-v2"` and check again. The result should be `ready`.
For a task that requires review, `review` must independently name the same revision.
Even an optional review blocks if it points to a different revision.

## Format and exit codes

Write UTF-8 JSON with the fields shown above. Use unique keys, nonempty strings
without outer whitespace and actual JSON booleans. Tasks need at least one topic
and one check. Names may not repeat in a list. Use `null` for absent review or
approval. Extra fields, unknown check names and non-boolean test results are input
errors. A required check can be absent from the record, in which case the decision
is `blocked`. The planner validates the selected task and its dependencies.
To validate every task, run `plan` on each one.

| Exit | `plan` | `check` |
| --- | --- | --- |
| 0 | Consistent selection | `ready` |
| 1 | Conflicting rules | `blocked`, `review` or `approval` |
| 2 | Invalid request or input | Invalid request or input |

With `--json`, successful evaluations and decisions with code 1 go to standard
output. Input errors go to standard error. `check` returns the **current** plan
hash, even for a stale record. Never overwrite the original hash to force a pass.
`demo` exits 0 when all five sample decisions match their expected outcomes.

## Where the tool stops

Use independently supplied `--expect-task` and `--expect-artifact` when the
caller knows the target. A record is an unsigned summary. It cannot prove the
identity, timing or authority of a reviewer, the integrity of a test result, or
what happened after a handoff. Keep the underlying evidence with the system
that produced it. A release or deployment needs its own process.
