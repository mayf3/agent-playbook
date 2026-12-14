"""Check every combination of the seven decision inputs against Lean."""

import json
import subprocess
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from playbook import decide


def main() -> int:
    try:
        output = subprocess.check_output(
            ["lean", "formal/Decision.lean"], cwd=ROOT, text=True
        )
        labels = json.loads(output)
    except subprocess.CalledProcessError as error:
        print(error.output, file=sys.stderr)
        print(f"Lean exited with code {error.returncode}.", file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not obtain the Lean decision table. {error}", file=sys.stderr)
        return 2

    if not isinstance(labels, list) or len(labels) != 128 or not all(
        label in ("blocked", "review", "approval", "ready") for label in labels
    ):
        print("Expected exactly 128 decision labels from Lean.", file=sys.stderr)
        return 2

    mismatches = 0
    for index, flags in enumerate(product([False, True], repeat=7)):
        actual = decide(*flags)
        if actual != labels[index]:
            print(
                f"Row {index} ({index:07b}) differs. "
                f"Lean returned {labels[index]!r}, Python returned {actual!r}.",
                file=sys.stderr,
            )
            mismatches += 1
    print(f"{128 - mismatches}/128 decisions match.")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
