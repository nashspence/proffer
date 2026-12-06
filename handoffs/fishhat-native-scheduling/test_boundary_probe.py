"""Adversarial confidence controls for source-extracted profile routing."""

from __future__ import annotations

import ast
import os
from pathlib import Path
import tempfile
import unittest

from boundary_probe import Harness, compare


class BoundaryProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Missing source inputs fail instead of silently turning a test into a skip.
        cls.original = Path(os.environ["FISHHAT_ORIGINAL_FILE"])
        cls.patched = Path(os.environ["FISHHAT_PATCHED_FILE"])

    def altered(self, callback):
        parsed = ast.parse(self.patched.read_text())
        callback(parsed)
        temporary = tempfile.TemporaryDirectory(prefix="fishhat-inert-mutation-")
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "altered.py"
        ast.fix_missing_locations(parsed)
        path.write_text(ast.unparse(parsed) + "\n")
        return path

    def test_complete_routing_failure_and_cleanup_controls(self):
        result = compare(self.original, self.patched)
        self.assertEqual(len(result["failed_actions"]), 42)
        self.assertEqual(len(result["missing_cleanup"]), 13)
        self.assertFalse(result["native_execution"])
        self.assertFalse(result["native_qualification"])

    def test_missing_runtime_operation_is_detected(self):
        def change(parsed):
            for node in ast.walk(parsed):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "qualify_entrypoint":
                    node.func.id = "qualify_launcher"
        with self.assertRaisesRegex(AssertionError, "baseline routing changed"):
            compare(self.original, self.altered(change))

    def test_inspection_without_real_checkpoint_is_detected(self):
        def change(parsed):
            for node in ast.walk(parsed):
                if isinstance(node, ast.FunctionDef) and node.name == "qualify_checkpoint_experiments":
                    sink = next(item for item in node.body if isinstance(item, ast.With))
                    sink.body = sink.body[1:]
        with self.assertRaisesRegex(AssertionError, "completed checkpoint"):
            compare(self.original, self.altered(change))

    def test_shared_fixture_state_cannot_masquerade_as_runtime_cleanup(self):
        harness = Harness(self.patched)
        # The runtime path explicitly declares no storage workload. Unexpected state
        # is refused instead of being silently accepted through an optional key.
        with self.assertRaisesRegex(Exception, "guest-resources-not-removed"):
            harness.env["verify_guest_cleanup"](
                {"process_reaped": True, "temporary_resources_removed": True,
                 "endpoint": {}, "storage": {}},
                {"temporary_resources_removed": True, "base_preserved": True},
                storage_expected=False,
            )

    def test_recovery_phase_cannot_leave_capture_lifetime(self):
        harness = Harness(self.patched)
        with self.assertRaisesRegex(AssertionError, "capture lifetime"):
            harness.env["qualify_restore"](None, None, None, None, None, None, {})
        with self.assertRaisesRegex(AssertionError, "capture lifetime"):
            harness.env["qualify_restored_boot"](None, None, None, None, None, None, None, {})

    def test_unknown_profile_and_misrouted_fault_refused_before_guest(self):
        harness = Harness(self.patched)
        with self.assertRaisesRegex(Exception, "unknown-guest-profile"):
            harness.env["boot_guest"](None, {}, "0" * 64, Path("."), {}, profile="unknown")
        with self.assertRaisesRegex(Exception, "guest-fault-outside-lifecycle-profile"):
            harness.env["boot_guest"](None, {}, "0" * 64, Path("."), {}, profile="runtime", storage_failure=True)
        self.assertEqual(harness.open_scopes, [])
        self.assertEqual(harness.operations, [])


if __name__ == "__main__":
    unittest.main()
