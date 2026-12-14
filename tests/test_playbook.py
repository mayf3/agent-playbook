"""Exercise the guide and receipt formats with synthetic notes."""

import json
import unittest
from copy import deepcopy
from itertools import product

from playbook import GUIDE, ROOT, check, decide, plan, read, unique_object


class GuideTests(unittest.TestCase):
    def setUp(self):
        self.guide = read(GUIDE)
        self.task = self.guide["tasks"]["edit-title"]
        self.topics = self.guide["topics"]

    def resolved(self):
        return plan(self.guide, "edit-title")

    def test_nested_prerequisites_before_dependents(self):
        self.topics["scope"]["needs"] = ["counter"]
        self.topics["counter"]["needs"] = []
        self.assertEqual([x["id"] for x in self.resolved()["topics"]],
                         ["counter", "scope", "editor", "save"])

    def test_conflict_is_explained_by_topic(self):
        self.assertEqual(plan(self.guide, "edit-title-before")["conflicts"], [
            {"rule": "title-edit.body", "sources": {"editor": "keep", "legacy-save": "reset"}}
        ])
        self.assertEqual(self.resolved()["conflicts"], [])

    def test_unrelated_rules_do_not_conflict(self):
        self.topics["save"]["rules"] = {"title-edit.cursor": "reset"}
        self.assertEqual(self.resolved()["conflicts"], [])

    def test_unrelated_changes_do_not_invalidate_receipts(self):
        before = self.resolved()["plan"]
        self.topics["counter"]["prompt"] = "Count lines."
        self.guide["tasks"]["count-words"]["requires_review"] = True
        self.assertEqual(before, self.resolved()["plan"])

    def test_object_order_is_insignificant_but_list_order_matters(self):
        before = self.resolved()["plan"]
        self.guide["tasks"]["edit-title"] = dict(reversed(list(self.task.items())))
        self.assertEqual(before, self.resolved()["plan"])
        self.task["topics"].reverse()
        self.assertNotEqual(before, self.resolved()["plan"])

    def test_no_unknown_task_or_missing_prerequisite(self):
        with self.assertRaisesRegex(ValueError, "unknown task"):
            plan(self.guide, "publish")
        self.topics["editor"]["needs"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "unknown topic"):
            self.resolved()

    def test_cycle_identifies_the_path(self):
        self.topics["scope"]["needs"] = ["editor"]
        with self.assertRaisesRegex(ValueError, "editor -> scope -> editor"):
            self.resolved()

    def test_bad_task_configuration(self):
        for field, value in (("topics", []), ("checks", []), ("checks", ["a", "a"]),
                             ("requires_review", 1), ("goal", " "), ("checks", "a")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                guide = deepcopy(self.guide)
                guide["tasks"]["edit-title"][field] = value
                plan(guide, "edit-title")

    def test_invalid_actor_or_rule(self):
        for field, value in (("actor", "nobody"), ("rules", {"body": False}),
                             ("rules", {"": "keep"}), ("prompt", "")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                guide = deepcopy(self.guide)
                guide["topics"]["editor"][field] = value
                plan(guide, "edit-title")

    def test_duplicate_json_fields_rejected_at_any_depth(self):
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            json.loads('{"nested":{"passed":false,"passed":true}}', object_pairs_hook=unique_object)


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.guide = read(GUIDE)
        self.receipt = read(ROOT / "samples" / "ready.json")

    def test_prerequisite_change_blocks_without_updating_receipt(self):
        original = deepcopy(self.receipt)
        self.guide["topics"]["scope"]["prompt"] = "Select the published revision."
        result = check(self.guide, self.receipt)
        self.assertEqual(result["status"], "blocked")
        self.assertNotEqual(result["plan"], original["plan"])
        self.assertEqual(self.receipt, original)

    def test_missing_or_failed_check_blocks(self):
        records = self.receipt["checks"]
        records["body-unchanged"]["passed"] = False
        self.assertEqual(check(self.guide, self.receipt)["status"], "blocked")
        del records["body-unchanged"]
        self.assertEqual(check(self.guide, self.receipt)["status"], "blocked")

    def test_invalid_pass_value_cannot_count_as_true(self):
        for value in (1, "yes", None, []):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.receipt["checks"]["title-updated"]["passed"] = value
                check(self.guide, self.receipt)

    def test_unknown_fields_and_check_names_rejected(self):
        for where in (self.receipt, self.receipt["checks"],
                      self.receipt["checks"]["title-updated"]):
            where["extra"] = True
            with self.assertRaises(ValueError):
                check(self.guide, self.receipt)
            del where["extra"]

    def test_stale_review_or_approval_blocks(self):
        for field in ("review", "approval"):
            with self.subTest(field=field):
                self.assertEqual(check(self.guide, {**self.receipt, field: "note-v5"})["status"],
                                 "blocked")

    def test_receipt_for_another_task_blocks(self):
        result = check(self.guide, self.receipt, expect_task="count-words")
        self.assertEqual(result["status"], "blocked")

    def test_approval_does_not_replace_required_review(self):
        self.receipt["review"] = None
        self.assertEqual(check(self.guide, self.receipt)["status"], "review")

    def test_optional_review_cannot_be_for_another_revision(self):
        task = "count-words"
        receipt = dict(task=task, plan=plan(self.guide, task)["plan"], artifact="count-v1",
                       checks={"count-correct": {"artifact": "count-v1", "passed": True}},
                       review=None, approval="count-v1")
        self.assertEqual(check(self.guide, receipt)["status"], "ready")
        receipt["review"] = "count-v0"
        self.assertEqual(check(self.guide, receipt)["status"], "blocked")

    def test_all_decisions_obey_the_ready_condition(self):
        for flags in product((False, True), repeat=7):
            required, reviewed, authorized = flags[4:]
            expected = all(flags[:4]) and (reviewed or not required) and authorized
            self.assertEqual(decide(*flags) == "ready", expected, flags)


if __name__ == "__main__":
    unittest.main()
