"""Run only extracted orchestration AST against inert native-operation doubles.

No Fishhat module is imported. Every executable native dependency is replaced.
This establishes routing and simulated unwinding, never native independence.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
from typing import Any


EXTRACTED = (
    "captured_guest_checks",
    "qualify_checkpoint_experiments",
    "boot_guest",
    "verify_restored_boot_cleanup",
    "mark_checkpoint_resources_destroyed",
    "verify_guest_cleanup",
    "main",
)
RUNTIME = (
    "qualify_inputs", "qualify_python", "qualify_state", "qualify_wheels",
    "qualify_bootstrap", "qualify_launcher", "qualify_entrypoint",
)
CHECKPOINT = ("qualify_checkpoint", "qualify_inspection")
RECOVERY = (
    "qualify_reboot", "qualify_storage", "qualify_process_kill",
    "qualify_transport_loss", "qualify_exhaustion", "qualify_release_reuse",
    "qualify_allocation_cleanup", "qualify_partial_quota", "host_custody",
    "qualify_capture", "qualify_restore", "qualify_restored_boot", "qualify_restart",
)
COMMON = ("enroll", "provision", "probe_controller", "provision_tools")
FAULTS = ("controller_faults", "guest_storage_faults", "guest_reboot_faults")


class BootError(RuntimeError):
    def __init__(self, reason: str) -> None:
        self.stage, self.reason = "inert-guest", reason
        super().__init__(reason)


class EnrollmentError(BootError):
    def __init__(self, stage: str, reason: str) -> None:
        super().__init__(reason)
        self.stage = stage


class Stats:
    def finish(self) -> dict[str, Any]:
        return {"inert": True}


class Harness:
    def __init__(self, source: Path, *, fail: str | None = None,
                 cleanup_missing: str | None = None) -> None:
        self.raw = source.read_bytes()
        parsed = ast.parse(self.raw, filename=str(source))
        selected = []
        for name in EXTRACTED:
            found = [n for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name == name]
            if len(found) != 1:
                raise ValueError(f"missing or repeated orchestration function: {name}")
            if any(isinstance(item, (ast.Import, ast.ImportFrom)) for item in ast.walk(found[0])):
                raise ValueError(f"orchestration extraction gained an import: {name}")
            found[0].decorator_list = []
            selected.append(found[0])
        self.functions = {
            item.name: hashlib.sha256(ast.dump(item, include_attributes=False).encode()).hexdigest()
            for item in selected
        }
        self.operations: list[str] = []
        self.events: list[str] = []
        self.open_scopes: list[str] = []
        self.fail = fail
        self.cleanup_missing = cleanup_missing
        self.observation_disk = False
        self.output: dict[str, Any] = {}
        self.context = Path("/nonexistent-inert-fixture")
        self.env = self._environment()
        module = ast.Module(
            body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), *selected],
            type_ignores=[],
        )
        ast.fix_missing_locations(module)
        exec(compile(module, str(source) + ":inert-extraction", "exec"), self.env)

    def action(self, name: str) -> None:
        self.operations.append(name)
        self.events.append("action:" + name)
        if self.fail == name:
            raise BootError("injected:" + name)

    @contextlib.contextmanager
    def scope(self, name: str):
        self.open_scopes.append(name)
        self.events.append("enter:" + name)
        try:
            yield
        finally:
            if self.open_scopes.pop() != name:
                raise AssertionError("scope exit order changed")
            self.events.append("exit:" + name)

    @contextlib.contextmanager
    def inputs(self, enrollment, temporary, command, progress, report):
        with self.scope("inputs"):
            try:
                yield SimpleNamespace(enrollment=enrollment)
            finally:
                report.update(temporary_resources_removed=True, base_preserved=True)
                if self.cleanup_missing == "base":
                    report["base_preserved"] = False

    @contextlib.contextmanager
    def guest_session(self, inputs, temporary, command, tools, qemu, report,
                      *, observe_checkpoint=False):
        self.observation_disk = observe_checkpoint
        with self.scope("guest"):
            guest = SimpleNamespace(
                report=report, enrollment=inputs.enrollment,
                observed={"boot_id": "inert-boot"}, verify_process=lambda _: None,
                ready=lambda _: self.action("ready"),
                refusals=lambda: self.action("refusals"),
            )
            report.update(status="passed", boot_verified=True,
                          endpoint={"owned_listener": True, "address": "127.0.0.1", "port": 12345})
            if observe_checkpoint:
                report["observation_storage"] = {
                    "writer_absence_verified": True,
                    "temporary_resources_removed": True,
                    "directory": str(self.context / "absent-observation"),
                    "image": {"path": str(self.context / "absent-image")},
                }
            try:
                yield guest
            finally:
                report.update(process_reaped=True, temporary_resources_removed=True)
                if self.cleanup_missing == "process":
                    report["process_reaped"] = False
                if self.cleanup_missing == "directory":
                    report["temporary_resources_removed"] = False
                if self.cleanup_missing == "observation" and observe_checkpoint:
                    report["observation_storage"]["writer_absence_verified"] = False

    @contextlib.contextmanager
    def controller(self, guest, checksum, temporary):
        with self.scope("controller"):
            yield self.context / "inert-endpoint"

    @contextlib.contextmanager
    def sink(self, guest, filesystems, report):
        if set(filesystems) != {"root", "control", "data"}:
            raise AssertionError("real storage result must precede observation sink")
        with self.scope("observation-sink"):
            yield {"inert_sink": True}

    def qualify(self, name: str, report_index: int):
        def invoke(*args, **kwargs):
            self.action(name)
            if name in CHECKPOINT:
                if "observation-sink" not in self.open_scopes:
                    raise AssertionError("checkpoint called without owned observation sink")
                if args[4].get("status") != "passed":
                    raise AssertionError("checkpoint called without successful storage setup")
                if name == "qualify_inspection" and args[5].get("status") != "passed":
                    raise AssertionError("inspection called without completed checkpoint")
            report = args[report_index]
            report.update(status="passed")
            if name == "qualify_storage":
                report.update(permissions_verified=True, filesystems={k: {} for k in ("root", "control", "data")})
            elif name == "qualify_restore":
                if "capture" not in self.open_scopes:
                    raise AssertionError("restore left the capture lifetime")
                report["temporary_resources_removed"] = True
            elif name == "qualify_restored_boot":
                if "capture" not in self.open_scopes:
                    raise AssertionError("restored boot left the capture lifetime")
                report.update(restored_boot_verified=True,
                              private_inputs={"temporary_resources_removed": True},
                              writable_inputs={"writer_absence_verified": True},
                              controller_custody={"endpoint": {"listener_owned": True}})
            elif name == "qualify_restart":
                if "capture" in self.open_scopes or "controller" in self.open_scopes:
                    raise AssertionError("restart before capture and original controller closed")
                report["controller_custody"] = {}
        return invoke

    def capture(self, guest, custody, temporary, progress, report, *, consume):
        self.action("qualify_capture")
        if "controller" in self.open_scopes:
            raise AssertionError("cold capture while original controller still owned")
        with self.scope("capture"):
            report["status"] = "passed"
            consume(SimpleNamespace())

    def faults(self, name):
        def invoke(*args):
            self.action(name)
            args[-1].append({"inert_complete_fixture": name})
        return invoke

    def successor(self, tools, checksum, temporary, report, *, restored_successor):
        self.action("qualify_source_successor")
        if not restored_successor:
            raise AssertionError("restored successor comparison missing")
        report.update(status="passed", observed_successor_verified=True,
                      original_guest={"boot_verified": True},
                      restored_successor={"status": "passed", "comparison_verified": True,
                                          "resources_destroyed_with_guest": True},
                      partial_restore={"status": "passed", "interruption_verified": True,
                                       "no_writer_admitted": True, "resources_destroyed_with_guest": True})

    def endpoint_closed(self, value):
        self.events.append("check:endpoint-closed")
        if self.cleanup_missing == "endpoint":
            raise BootError("inert-endpoint-still-open")

    def _environment(self):
        def result_action(name, result):
            def invoke(*args, **kwargs):
                self.action(name)
                return result
            return invoke

        import sys
        import uuid
        env = {
            "__builtins__": __builtins__, "argparse": argparse, "Path": Path,
            "json": json, "os": os, "sys": sys, "uuid": uuid,
            "EnrollmentError": EnrollmentError, "GuestBootError": BootError,
            "GuestInputError": BootError, "GuestStorageError": BootError,
            "GuestRebootError": BootError, "PackageCommandError": type("PackageError", (Exception,), {}),
            "ImageDownloadCommandError": type("DownloadError", (Exception,), {}),
            "GuestCommandError": type("CommandError", (Exception,), {}),
            "RunStats": Stats, "valid_stats": lambda value: value == {"inert": True},
            "source_identity": lambda: {"clean": True, "commit": "3676b1f76f1c809f87840a1a6b593e6d92c3f765"},
            "current": lambda: SimpleNamespace(report=lambda: {"inert": True}),
            "Deadline": SimpleNamespace(after=lambda value: value),
            "stage": lambda name: self.scope("stage:" + name),
            "guest_inputs": self.inputs, "guest_session": self.guest_session,
            "admitted_guest_controller": self.controller, "checkpoint_sink": self.sink,
            "run": None, "root_run": None, "QEMU": self.context / "never-executed",
            "enroll": result_action("enroll", {"inert": True}),
            "provision": result_action("provision", {"binary_sha256": "0" * 64}),
            "provision_tools": result_action("provision_tools", {}),
            "probe_controller": result_action("probe_controller", {}),
            "host_custody": result_action("host_custody", {"inert": True}),
            "qualify_capture": self.capture, "qualify_source_successor": self.successor,
            "endpoint_closed": self.endpoint_closed,
            "observe_removed_resources": lambda *args, **kwargs: {"inert": True},
            "require": lambda condition, reason: None if condition else (_ for _ in ()).throw(BootError(reason)),
        }
        indexes = {
            "qualify_inputs": 1, "qualify_python": 3, "qualify_state": 1,
            "qualify_wheels": 3, "qualify_bootstrap": 3, "qualify_launcher": 3,
            "qualify_entrypoint": 3, "qualify_reboot": 4, "qualify_storage": 2,
            "qualify_checkpoint": 3, "qualify_inspection": 3,
            "qualify_process_kill": 3, "qualify_transport_loss": 3,
            "qualify_exhaustion": 3, "qualify_release_reuse": 3,
            "qualify_allocation_cleanup": 3, "qualify_partial_quota": 3,
            "qualify_restore": 6, "qualify_restored_boot": 7, "qualify_restart": 5,
        }
        env.update({name: self.qualify(name, index) for name, index in indexes.items()})
        env.update({name: self.faults(name) for name in FAULTS})
        return env

    def execute(self, profile: str) -> int:
        with tempfile.TemporaryDirectory(prefix="fishhat-inert-routing-") as directory:
            self.context = Path(directory)
            path = self.context / "result.json"
            # The extracted main only uses RUNNER_TEMP; restoring it avoids host coupling.
            old = os.environ.get("RUNNER_TEMP")
            os.environ["RUNNER_TEMP"] = directory
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = self.env["main"](["--github-hosted-only", "--profile", profile, "--output", str(path)])
                self.output = json.loads(path.read_text())
            finally:
                if old is None:
                    os.environ.pop("RUNNER_TEMP", None)
                else:
                    os.environ["RUNNER_TEMP"] = old
        if self.open_scopes:
            raise AssertionError("inert owned scopes were not unwound")
        return code


def compare(original: Path, patched: Path) -> dict[str, Any]:
    started = time.perf_counter()
    baseline = Harness(original)
    if baseline.execute("baseline") != 0:
        raise AssertionError("original baseline inert routing failed")
    retained = Harness(patched)
    if retained.execute("baseline") != 0 or retained.operations != baseline.operations:
        raise AssertionError("reference baseline routing changed")
    for name in set(EXTRACTED) - {"boot_guest", "verify_guest_cleanup", "main"}:
        if retained.functions[name] != baseline.functions[name]:
            raise AssertionError("shared helper AST changed: " + name)
    profiles = {}
    for name in ("runtime", "checkpoint", "lifecycle", "restored-successor"):
        harness = Harness(patched)
        if harness.execute(name) != 0:
            raise AssertionError("profile failed: " + name)
        profiles[name] = harness
    original_successor = Harness(original)
    if original_successor.execute("restored-successor") != 0:
        raise AssertionError("original restored successor routing failed")
    if original_successor.operations != profiles["restored-successor"].operations:
        raise AssertionError("existing restored successor routing changed")
    old_owned = set(baseline.operations) - set(COMMON) - {"ready", "refusals"}
    new_owned = set().union(*(set(profiles[n].operations) for n in ("runtime", "checkpoint", "lifecycle")))
    new_owned -= set(COMMON) | {"ready", "refusals"}
    if old_owned != new_owned:
        raise AssertionError("baseline operation ownership lost or invented")
    for name, expected in (("runtime", RUNTIME), ("checkpoint", ("qualify_reboot", "qualify_storage", *CHECKPOINT)),
                           ("lifecycle", RECOVERY)):
        actual = tuple(op for op in profiles[name].operations if op in set(RUNTIME + CHECKPOINT + RECOVERY))
        if actual != expected:
            raise AssertionError(f"profile operation order differs: {name}: {actual}")
    if profiles["runtime"].observation_disk or profiles["lifecycle"].observation_disk:
        raise AssertionError("unneeded observation disk requested")
    if not profiles["checkpoint"].observation_disk:
        raise AssertionError("checkpoint observation disk omitted")
    failures = []
    for name in ("runtime", "checkpoint", "lifecycle"):
        # Every routed native action is independently failed at its first occurrence.
        for operation in dict.fromkeys(profiles[name].operations):
            if operation == "enroll":
                continue  # Preflight's different exception contract is not fixture teardown.
            harness = Harness(patched, fail=operation)
            if harness.execute(name) != 1 or harness.output.get("status") != "failed":
                raise AssertionError("injected native action promoted: " + operation)
            if harness.output.get("production_qualified") is not False:
                raise AssertionError("inert execution promoted to production qualification")
            failures.append({"profile": name, "operation": operation, "status": "rejected", "open_scopes": []})
    cleanup_cases = []
    for name in ("runtime", "checkpoint", "lifecycle"):
        for missing in ("base", "process", "directory", "endpoint") + (("observation",) if name == "checkpoint" else ()):
            harness = Harness(patched, cleanup_missing=missing)
            if harness.execute(name) != 1:
                raise AssertionError("missing simulated cleanup accepted")
            cleanup_cases.append({"profile": name, "missing": missing, "status": "rejected"})
    return {
        "kind": "inert-orchestration-confidence",
        "native_execution": False,
        "native_qualification": False,
        "original_sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
        "patched_sha256": hashlib.sha256(patched.read_bytes()).hexdigest(),
        "extracted_ast_sha256": {"original": baseline.functions, "patched": retained.functions},
        "baseline_order_unchanged": True,
        "existing_restored_successor_order_unchanged": True,
        "baseline_owned_operations": sorted(old_owned),
        "covered_owned_operations": sorted(new_owned),
        "repeated_setup": ["qualify_reboot", "qualify_storage"],
        "profiles": {name: {"operations": item.operations, "events": item.events,
                             "observation_disk": item.observation_disk, "status": item.output["status"]}
                     for name, item in profiles.items()},
        "failed_actions": failures,
        "missing_cleanup": cleanup_cases,
        "elapsed_seconds": time.perf_counter() - started,
        "limitations": [
            "Native operations are inert doubles; real setup, cleanup, native semantics and performance are unqualified.",
            "The inspection composite is one unchanged helper, not separately replayed journal cases.",
            "Controller, storage and reboot fault helpers remain atomic unchanged calls, not simulated internal faults.",
            "Legacy baseline remains diagnostic in this reference patch; production acceptance needs a hard-cut profile inventory.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--patched", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.original, args.patched)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"passed": True, "failed_action_controls": len(result["failed_actions"]),
                      "cleanup_controls": len(result["missing_cleanup"]), "elapsed_seconds": result["elapsed_seconds"]}))


if __name__ == "__main__":
    main()
