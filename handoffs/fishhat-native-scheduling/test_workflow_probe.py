from __future__ import annotations

import copy
import os
from pathlib import Path
import unittest

import yaml

from workflow_probe import check, expression


class WorkflowControls(unittest.TestCase):
    def setUp(self):
        self.original = yaml.load(Path(os.environ["FISHHAT_ORIGINAL_WORKFLOW"]).read_text(), Loader=yaml.BaseLoader)
        self.patched = yaml.load(Path(os.environ["FISHHAT_PATCHED_WORKFLOW"]).read_text(), Loader=yaml.BaseLoader)

    def test_real_patch_and_unsupported_expression(self):
        self.assertEqual(check(self.original, self.patched)["max_parallel"], 2)
        with self.assertRaises(ValueError):
            expression("dangerous()", {})

    def test_branch_key_would_cancel_selected_candidate(self):
        self.patched["concurrency"] = copy.deepcopy(self.original["concurrency"])
        with self.assertRaises(AssertionError):
            check(self.original, self.patched)

    def test_missing_profile_and_fail_fast_rejected(self):
        for mutation in (lambda j: j["strategy"]["matrix"]["include"].pop(),
                         lambda j: j["strategy"].update({"fail-fast": "true"})):
            changed = copy.deepcopy(self.patched)
            mutation(changed["jobs"]["native-controller"])
            with self.assertRaises(AssertionError):
                check(self.original, changed)

    def test_moving_checkout_or_foreign_candidate_rejected(self):
        for key, value, action in (("ref", "main", "checkout@"), ("run-id", "999", "download-artifact@")):
            changed = copy.deepcopy(self.patched)
            step = next(s for s in changed["jobs"]["native-controller"]["steps"] if action in s.get("uses", ""))
            step["with"][key] = value
            with self.assertRaises(AssertionError):
                check(self.original, changed)

    def test_failed_original_overwrite_and_false_green_rejected(self):
        for key, value in (("overwrite", "true"), ("name", "last-result")):
            changed = copy.deepcopy(self.patched)
            step = next(s for s in changed["jobs"]["native-controller"]["steps"] if "upload-artifact@" in s.get("uses", ""))
            step["with"][key] = value
            with self.assertRaises(AssertionError):
                check(self.original, changed)
        self.patched["jobs"]["native-controller"]["continue-on-error"] = "true"
        with self.assertRaises(AssertionError):
            check(self.original, self.patched)

    def test_unit_attempt_rules_and_permissions_unchanged(self):
        self.patched["jobs"]["unit-shards"]["strategy"]["fail-fast"] = "true"
        with self.assertRaises(AssertionError):
            check(self.original, self.patched)


if __name__ == "__main__":
    unittest.main()
