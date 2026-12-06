"""Reproduce the small reference checks and retain their exact source identity."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time


def hashes(paths, base):
    return {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-root", type=Path, required=True)
    parser.add_argument("--patched-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    original, patched = args.original_root.resolve(), args.patched_root.resolve()
    packet = Path(__file__).resolve().parent
    proffer = packet.parents[1]
    source_paths = sorted(packet.glob("*.py")) + sorted((packet / "patches").glob("*.patch"))
    before = hashes(source_paths, packet)
    environment = dict(os.environ)
    environment.update(
        FISHHAT_ORIGINAL_FILE=str(original / "scripts/native_linux_enrollment.py"),
        FISHHAT_PATCHED_FILE=str(patched / "scripts/native_linux_enrollment.py"),
        FISHHAT_ORIGINAL_WORKFLOW=str(original / ".github/workflows/ci.yml"),
        FISHHAT_PATCHED_WORKFLOW=str(patched / ".github/workflows/ci.yml"),
        PYTHONDONTWRITEBYTECODE="1",
    )
    rows = []
    commands = [
        ("reference controls", packet, [sys.executable, "-m", "unittest", "discover", "-p", "test_*.py", "-v"]),
        ("Proffer protocol", proffer, [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]),
        ("reference lint", packet, [str(patched / ".venv/bin/ruff"), "check", "--select", "E4,E7,E9,F", str(packet)]),
        ("changed target lint", patched, [str(patched / ".venv/bin/ruff"), "check", "scripts/native_linux_enrollment.py", "tests/test_ci_config.py", "tests/test_native_linux_enrollment.py", "tests/test_native_linux_roundtrip.py"]),
        ("changed target format", patched, [str(patched / ".venv/bin/ruff"), "format", "--check", "scripts/native_linux_enrollment.py", "tests/test_ci_config.py", "tests/test_native_linux_enrollment.py", "tests/test_native_linux_roundtrip.py"]),
        ("patch application", original, ["git", "apply", "--check", *[str(p) for p in sorted((packet / "patches").glob("*.patch"))]]),
        ("patched whitespace", patched, ["git", "diff", "--check"]),
    ]
    for label, cwd, command in commands:
        started = time.perf_counter()
        result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, text=True)
        rows.append({"name": label, "command": command, "cwd": str(cwd),
                     "returncode": result.returncode, "elapsed_seconds": time.perf_counter() - started,
                     "stdout": result.stdout, "stderr": result.stderr})
    compiled = []
    for path in source_paths:
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
            compiled.append(str(path.relative_to(packet)))
    after = hashes(source_paths, packet)
    unchanged = before == after
    baseline = subprocess.run(["git", "rev-parse", "HEAD"], cwd=original, capture_output=True, text=True, check=True).stdout.strip()
    target_diff = subprocess.run(["git", "diff", "--binary"], cwd=patched, capture_output=True, check=True).stdout
    base_clean = subprocess.run(["git", "status", "--porcelain"], cwd=original, capture_output=True, check=True).stdout == b""
    passed = unchanged and base_clean and all(r["returncode"] == 0 for r in rows)
    value = {
        "format": "native-scheduling-confidence/v1", "passed": passed,
        "environment": {"python": sys.version, "platform": platform.platform(), "machine": platform.machine()},
        "fishhat_base": baseline, "base_clean": base_clean,
        "patched_worktree_diff_sha256": hashlib.sha256(target_diff).hexdigest(),
        "source_hashes_before": before, "source_hashes_after": after,
        "source_unchanged": unchanged, "compiled": compiled, "commands": rows,
        "full_fishhat_validation": False, "native_execution": False,
        "native_qualification": False, "production_budget_qualification": False,
    }
    args.output.write_text(json.dumps(value, indent=2) + "\n")
    print(json.dumps({"passed": passed, "checks": len(rows), "source_files": len(before), "output": str(args.output)}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
