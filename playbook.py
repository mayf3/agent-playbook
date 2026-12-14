"""Resolve the instructions for one task and evaluate its evidence offline."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GUIDE = ROOT / "guide.json"


def decide(inputs_pinned, rules_consistent, checks_passed, artifact_matches,
           requires_review, reviewed, authorized):
    """This small, pure function is the entire scope of the Lean comparison."""
    if not (inputs_pinned and rules_consistent and checks_passed and artifact_matches):
        return "blocked"
    if requires_review and not reviewed:
        return "review"
    if not authorized:
        return "approval"
    return "ready"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def label(value, where):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{where} must be a nonempty string without outer whitespace")
    return value


def mapping(value, where, fields=None):
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be an object")
    if fields is not None and set(value) != set(fields.split()):
        raise ValueError(f"{where} expects exactly these fields: {fields}")
    for key in value:
        label(key, f"key in {where}")
    return value


def names(values, where, allow_empty=False):
    if not isinstance(values, list) or (not values and not allow_empty):
        raise ValueError(f"invalid list in {where}")
    for value in values:
        label(value, where)
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate entry in {where}")
    return values


def plan(guide, task):
    """Visit prerequisites once, in declared order, before their dependents."""
    mapping(guide, "guide", "tasks topics")
    tasks = mapping(guide["tasks"], "tasks")
    topics = mapping(guide["topics"], "topics")
    label(task, "task")
    if task not in tasks:
        raise ValueError(f"unknown task {task!r}")
    spec = mapping(tasks[task], task, "goal topics checks requires_review")
    label(spec["goal"], "goal")
    names(spec["checks"], "checks")
    if not isinstance(spec["requires_review"], bool):
        raise ValueError("requires_review must be a boolean")

    selected = {}
    stack = []

    def visit(key):
        if key in stack:
            raise ValueError("topic cycle: " + " -> ".join(stack + [key]))
        if key in selected:
            return
        if key not in topics:
            raise ValueError(f"unknown topic {key!r}")
        item = mapping(topics[key], key, "needs actor prompt rules")
        if item["actor"] not in ("agent", "human", "joint"):
            raise ValueError(f"invalid actor in {key}")
        label(item["prompt"], "prompt")
        for rule, value in mapping(item["rules"], "rules").items():
            label(value, rule)
        stack.append(key)
        for dependency in names(item["needs"], "needs", allow_empty=True):
            visit(dependency)
        stack.pop()
        selected[key] = item

    for key in names(spec["topics"], "topics"):
        visit(key)

    claims = {}
    for key, item in selected.items():
        for rule, value in item["rules"].items():
            claims.setdefault(rule, {})[key] = value
    conflicts = [
        {"rule": rule, "sources": sources}
        for rule, sources in sorted(claims.items()) if len(set(sources.values())) > 1
    ]
    # Pin only the relevant inputs. Preserve list order and ignore object key order.
    inputs = {"task": task, "spec": spec, "topics": selected}
    payload = json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()
    return {
        "task": task,
        "goal": spec["goal"],
        "plan": hashlib.sha256(payload).hexdigest(),
        "topics": [{"id": name, **item} for name, item in selected.items()],
        "checks": spec["checks"],
        "requires_review": spec["requires_review"],
        "conflicts": conflicts,
    }


def check(guide, receipt, expect_task=None, expect_artifact=None):
    """Evaluate supplied records. Never update them to the current plan."""
    mapping(receipt, "receipt", "task plan artifact checks review approval")
    current = plan(guide, receipt["task"])
    artifact = label(receipt["artifact"], "artifact")
    records = mapping(receipt["checks"], "checks")
    extra = records.keys() - set(current["checks"])
    if extra:
        raise ValueError(f"unknown checks: {sorted(extra)}")

    problems = []
    pinned = label(receipt["plan"], "plan") == current["plan"]
    if not pinned:
        problems.append("Plan changed. Re-evaluate the work against the current plan.")
    if expect_task is not None and expect_task != current["task"]:
        pinned = False
        problems.append(f"Expected task {expect_task!r}.")
    matches = expect_artifact is None or expect_artifact == artifact
    if not matches:
        problems.append(f"Expected artifact {expect_artifact!r}.")

    passed = True
    for name in current["checks"]:
        if name not in records:
            passed = False
            problems.append(f"Missing check {name!r}.")
            continue
        record = mapping(records[name], name, "passed artifact")
        if not isinstance(record["passed"], bool):
            raise ValueError(f"{name}.passed must be a boolean")
        if not record["passed"]:
            passed = False
            problems.append(f"Check {name!r} failed.")
        if label(record["artifact"], name) != artifact:
            matches = False
            problems.append(
                f"Check {name!r} covers {record['artifact']!r}. Rerun it for {artifact!r}."
            )

    for field in ("review", "approval"):
        value = receipt[field]
        if value is not None and label(value, field) != artifact:
            matches = False
            problems.append(f"{field.capitalize()} refers to {value!r}.")

    status = decide(pinned, not current["conflicts"], passed, matches,
                    current["requires_review"], receipt["review"] == artifact,
                    receipt["approval"] == artifact)
    if status == "review":
        problems.append("Obtain the required review for this artifact.")
    if status == "approval":
        problems.append("Obtain approval for this artifact.")
    return {"status": status, "task": current["task"], "artifact": artifact,
            "plan": current["plan"], "conflicts": current["conflicts"],
            "reasons": problems}


def explain(result):
    for conflict in result["conflicts"]:
        sources = ", ".join(f"{k}={v}" for k, v in conflict["sources"].items())
        yield f"Conflict on {conflict['rule']} ({sources})."
    yield from result.get("reasons", [])


def demo():
    guide = read(GUIDE)
    expected = {"conflict": "blocked", "stale": "blocked", "review": "review",
                "approval": "approval", "ready": "ready"}
    for name, target in expected.items():
        receipt = read(ROOT / "samples" / f"{name}.json")
        result = check(guide, receipt)
        detail = " ".join(explain(result)) or "All required records match."
        print(f"{name + '.json':<15} {result['status']:<9} {detail}")
        if result["status"] != target:
            raise ValueError(f"unexpected demo result for {name}.json")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="walk through five synthetic receipts")
    planning = commands.add_parser("plan", help="resolve one task and list rule conflicts")
    planning.add_argument("task")
    checking = commands.add_parser("check", help="compare a receipt with its plan")
    checking.add_argument("receipt", type=Path)
    checking.add_argument("--expect-task", help="require an externally chosen task")
    checking.add_argument("--expect-artifact", help="require an externally chosen revision")
    for command in (planning, checking):
        command.add_argument("--guide", type=Path, default=GUIDE)
        command.add_argument("--json", action="store_true", help="emit structured output")
    args = parser.parse_args()
    try:
        if args.command == "demo":
            return demo()
        guide = read(args.guide)
        if args.command == "plan":
            result = plan(guide, args.task)
            success = not result["conflicts"]
        else:
            result = check(guide, read(args.receipt), args.expect_task, args.expect_artifact)
            success = result["status"] == "ready"
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            if args.command == "plan":
                print(f"{result['task']} | {result['goal']}")
                for item in result["topics"]:
                    print(f"  [{item['actor']}] {item['id']} — {item['prompt']}")
                    for key, value in sorted(item["rules"].items()):
                        print(f"    {key} = {value}")
                print("Checks:", ", ".join(result["checks"]))
                print("Review:", "required" if result["requires_review"] else "optional")
            else:
                print(f"{result['status']} | {result['task']} | {result['artifact']}")
            print("Current plan:", result["plan"])
            for message in explain(result):
                print(message)
        return 0 if success else 1
    except (ValueError, OSError, RecursionError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
