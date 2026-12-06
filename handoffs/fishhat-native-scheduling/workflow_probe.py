"""Inspect actual reference workflow patches without executing any job.

The small expression interpreter only supports the comparison/boolean/context
subset used here. It is a confidence control, not the GitHub Actions engine.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import json
from pathlib import Path
import re
import sys

import yaml


def expression(text, contexts):
    node = ast.parse(text.strip().replace("&&", " and ").replace("||", " or "), mode="eval").body
    def visit(value):
        if isinstance(value, ast.Constant) and type(value.value) in (str, int, bool):
            return value.value
        if isinstance(value, ast.Name):
            return contexts[value.id]
        if isinstance(value, ast.Attribute):
            return visit(value.value)[value.attr]
        if isinstance(value, ast.Compare) and len(value.ops) == len(value.comparators) == 1:
            left, right = visit(value.left), visit(value.comparators[0])
            if type(value.ops[0]) is ast.Eq:
                return left == right
            if type(value.ops[0]) is ast.NotEq:
                return left != right
        if isinstance(value, ast.BoolOp):
            result = visit(value.values[0])
            for operand in value.values[1:]:
                if isinstance(value.op, ast.And) and result:
                    result = visit(operand)
                elif isinstance(value.op, ast.Or) and not result:
                    result = visit(operand)
            return result
        raise ValueError("unsupported expression")
    return visit(node)


def expand(text, contexts):
    return re.sub(r"\$\{\{(.*?)\}\}", lambda m: str(expression(m.group(1), contexts)), text)


def policy(workflow, event, ref, run_id):
    context = {"github": {"workflow": "CI", "event_name": event, "ref": ref, "run_id": run_id}}
    raw = workflow["concurrency"]["cancel-in-progress"]
    cancel = raw == "true" if raw in ("true", "false") else expression(raw[3:-2], context)
    return {"group": expand(workflow["concurrency"]["group"], context), "cancel": cancel}


def check(original, patched):
    old_jobs, jobs = original["jobs"], patched["jobs"]
    assert set(jobs) == set(old_jobs), "required job family removed or added"
    assert patched["on"] == original["on"], "triggers changed"
    assert patched["permissions"] == original["permissions"], "permission boundary changed"
    for name in set(jobs) - {"native-controller", "native-prerequisites", "native-restored-successor"}:
        assert jobs[name] == old_jobs[name], "unrelated gate changed: " + name
    main = policy(patched, "push", "refs/heads/main", "100")
    newer = policy(patched, "push", "refs/heads/main", "101")
    selected = policy(patched, "workflow_dispatch", "refs/heads/main", "102")
    other_selected = policy(patched, "workflow_dispatch", "refs/heads/main", "103")
    assert main["group"] == newer["group"] and main["cancel"], "automatic main scheduling changed"
    assert selected["group"] != main["group"] and selected["group"] != other_selected["group"], "selected candidate can collide with a newer run"
    assert selected["cancel"] is False and other_selected["cancel"] is False, "selected candidate remains cancellable by concurrency"
    assert policy(patched, "pull_request", "refs/pull/1/merge", "104") == policy(patched, "pull_request", "refs/pull/1/merge", "105"), "same PR no longer coalesces"
    assert policy(patched, "pull_request", "refs/pull/1/merge", "104")["group"] != policy(patched, "pull_request", "refs/pull/2/merge", "106")["group"], "different PRs collide"
    assert policy(patched, "pull_request", "refs/pull/1/merge", "104")["cancel"], "PR cancellation changed"
    assert policy(original, "workflow_dispatch", "refs/heads/main", "102")["group"] == policy(original, "push", "refs/heads/main", "101")["group"], "baseline counterexample unavailable"

    controller = jobs["native-controller"]
    assert controller["needs"] == old_jobs["native-controller"]["needs"], "candidate producer dependencies changed"
    assert controller["if"] == old_jobs["native-controller"]["if"], "native event boundary changed"
    strategy = controller["strategy"]
    assert strategy["fail-fast"] == "false" and strategy["max-parallel"] == "2", "unsafe matrix scheduling"
    profiles = strategy["matrix"]["include"]
    assert [v["profile"] for v in profiles] == ["runtime", "checkpoint", "lifecycle"], "missing or foreign complete profile"
    assert all("no native owner qualification" in v["scope"] for v in profiles), "profile claim strengthened"
    assert controller["env"]["CHECK_SCOPE"] == "${{ matrix.scope }}", "scope declaration not profile owned"
    for name in ("native-controller", "native-prerequisites", "native-restored-successor"):
        job = jobs[name]
        assert job.get("continue-on-error", "false") == "false", "required job failure masked"
        for key in ("if", "needs", "timeout-minutes", "runs-on"):
            assert job[key] == old_jobs[name][key], "native guards or watchdog changed"
        for step in job["steps"]:
            assert step.get("continue-on-error", "false") == "false", "required step failure masked"
            if "actions/checkout@" in step.get("uses", ""):
                assert step["with"].get("ref") in (None, "${{ github.sha }}"), "moving checkout source"
            if "upload-artifact@" in step.get("uses", ""):
                assert "${{ github.run_attempt }}" in step["with"]["name"], "retry overwrites original name"
                assert step["with"].get("overwrite", "false") == "false", "failed original deletion enabled"
                assert step["with"]["if-no-files-found"] == "error", "missing original concealed"
    downloads = [s for s in controller["steps"] if "download-artifact@" in s.get("uses", "")]
    assert downloads == [s for s in old_jobs["native-controller"]["steps"] if "download-artifact@" in s.get("uses", "")], "same-run candidate route changed"
    commands = "\n".join(s.get("run", "") for s in controller["steps"])
    assert "--profile ${{ matrix.profile }}" in commands and "${{ matrix.profile }}.json" in commands, "matrix does not route complete profile"
    return {"automatic_main": main, "selected_dispatch": selected,
            "profiles": [v["profile"] for v in profiles], "max_parallel": 2,
            "unchanged_job_families": len(jobs) - 3}


def probe(original_root, patched_root):
    paths = [original_root / ".github/workflows/ci.yml", patched_root / ".github/workflows/ci.yml"]
    raw = [p.read_bytes() for p in paths]
    parsed = [yaml.load(v, Loader=yaml.BaseLoader) for v in raw]
    result = check(*parsed)
    # These are pure policy modules, inspected in the pinned original checkout.
    # No job, shell script, or native module is imported or executed.
    sys.path.insert(0, str(original_root))
    planner = importlib.import_module("scripts.validation_workflows")
    guards = importlib.import_module("scripts.validation_watchdogs")
    scales = []
    for scale in ("1", "4"):
        before = planner.plan(parsed[0], {"FISHHAT_VALIDATION_TIMEOUT_SCALE": scale})
        after = planner.plan(parsed[1], {"FISHHAT_VALIDATION_TIMEOUT_SCALE": scale})
        assert before == after, "actual timeout planner changed"
        scales.append({"scale": scale, "native_minutes": after["budgets"]["native-controller"]})
    assert guards.workflow_errors(raw[1].decode(), ".github/workflows/ci.yml") == [], "maintained watchdog guard rejects patch"
    assert [p.read_bytes() for p in paths] == raw, "workflow changed during inspection"
    return {
        "format": "workflow-confidence/v1", "native_execution": False,
        "github_workflow_execution": False, "checks": result,
        "original_sha256": hashlib.sha256(raw[0]).hexdigest(),
        "patched_sha256": hashlib.sha256(raw[1]).hexdigest(),
        "actual_watchdog_plans": scales,
        "actual_watchdog_guard": "passed",
        "policy_source_hashes": {
            name: hashlib.sha256((original_root / "scripts" / name).read_bytes()).hexdigest()
            for name in ("validation_workflows.py", "validation_watchdogs.py", "validation_timeouts.py")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-root", type=Path, required=True)
    parser.add_argument("--patched-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    def deny_actor(event, args):
        if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "os.fork", "socket.connect", "socket.bind"}:
            raise RuntimeError("actor execution unavailable in workflow probe")
    sys.addaudithook(deny_actor)
    result = probe(args.original_root.resolve(), args.patched_root.resolve())
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"checks": "passed", "native_execution": False, "output": str(args.output)}))


if __name__ == "__main__":
    main()
