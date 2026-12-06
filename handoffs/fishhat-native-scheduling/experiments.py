"""Inert scheduling experiments. Durations are inputs, never native measurements.

This module neither runs a fixture nor admits evidence. The independent campaign
assembler owns provenance, complete coverage and cleanup decisions. The scheduler
only assigns indivisible, caller-supplied whole-fixture costs to bounded slots.
"""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import heapq
import json
from pathlib import Path
import platform
import sys
import time


@dataclass(frozen=True)
class Fixture:
    name: str
    scopes: tuple[str, ...]
    phases: tuple[tuple[str, int], ...]


def integer(value: object, name: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"invalid {name}")
    return value


def schedule(fixtures: tuple[Fixture, ...], slots: int) -> dict:
    """FIFO dispatch; a whole fixture occupies one slot through every phase.

    Work is O(P + N log S) and output storage O(P + N), for P phases, N fixtures,
    S slots. For the fixed slot counts measured here this is linear in input
    extent. No claim is made about native operation growth or provider queues.
    """
    integer(slots, "slots", minimum=1)
    available = [(0, slot) for slot in range(min(slots, len(fixtures)))]
    heapq.heapify(available)
    names: set[str] = set()
    rows = []
    work = phase_visits = 0
    for fixture in fixtures:
        if not fixture.name or fixture.name in names or not fixture.phases:
            raise ValueError("missing/duplicate fixture or missing phases")
        names.add(fixture.name)
        if not fixture.scopes or len(set(fixture.scopes)) != len(fixture.scopes):
            raise ValueError("missing/duplicate modeled scope")
        start, slot = heapq.heappop(available)
        cursor = start
        phase_rows = []
        for name, seconds in fixture.phases:
            if not name:
                raise ValueError("missing phase name")
            integer(seconds, "phase seconds")
            phase_rows.append({"phase": name, "start": cursor, "end": cursor + seconds})
            cursor += seconds
            phase_visits += 1
        if cursor == start:
            raise ValueError("zero-duration fixture")
        rows.append({"fixture": fixture.name, "scopes": fixture.scopes,
                     "slot": slot, "start": start, "end": cursor, "phases": phase_rows})
        work += cursor - start
        heapq.heappush(available, (cursor, slot))
    return {"makespan_seconds": max((row["end"] for row in rows), default=0),
            "work_seconds": work, "dispatches": rows,
            "counts": {"fixture_dispatches": len(rows), "phase_visits": phase_visits,
                       "heap_pops": len(rows), "heap_pushes": len(rows)}}


def model_fixtures(overhead: int) -> tuple[tuple[Fixture, ...], tuple[Fixture, ...]]:
    """Four hypothetical scope costs; first three currently share a controller.

    Overhead represents both fixture bootstrap and final fixture teardown. Scope
    work includes its own workload/recovery/actor cleanup. No timing below was
    inferred by dividing the failed Fishhat controller job.
    """
    integer(overhead, "overhead")
    bootstrap = overhead * 3 // 4
    teardown = overhead - bootstrap
    inner = {
        "runtime": (("complete-runtime-exercise", 18 * 60),),
        "checkpoint": (("whole-checkpoint-writer-lifetime", 30 * 60),),
        "lifecycle": (("before-loss", 3 * 60), ("cold-capture-restore-restart", 7 * 60),
                      ("independent-fault-fixtures", 2 * 60)),
        "restored-successor": (("whole-source-advance-restored-comparison", 20 * 60),),
    }

    def owned(name: str, scopes: tuple[str, ...]) -> Fixture:
        phases = (("bootstrap", bootstrap),)
        phases += tuple(phase for scope in scopes for phase in inner[scope])
        return Fixture(name, scopes, phases + (("fixture-teardown", teardown),))

    split = tuple(owned(name, (name,)) for name in inner)
    baseline = (owned("controller", tuple(inner)[:3]), split[-1])
    return baseline, split


def retries(fixtures: tuple[Fixture, ...], failed: tuple[str, ...], slots: int) -> dict:
    """Cost of retries authorized elsewhere, starting after the first cohort.

    A failed result has been retained and its cleanup independently established
    in this scenario. The simulator does not establish either precondition.
    Retry completion does not erase the failed attempt or qualify anything.
    """
    names = {fixture.name for fixture in fixtures}
    if not failed or len(set(failed)) != len(failed) or set(failed) - names:
        raise ValueError("invalid failed fixture selection")
    first = schedule(fixtures, slots)
    selected = schedule(tuple(fixture for fixture in fixtures if fixture.name in failed), slots)
    return {"failed_fixture_names": failed,
            "first_cohort": first,
            "selective_retry": selected,
            "full_retry_total_seconds": 2 * first["makespan_seconds"],
            "selective_retry_total_seconds": first["makespan_seconds"] + selected["makespan_seconds"],
            "full_retry_work_seconds": 2 * first["work_seconds"],
            "selective_retry_work_seconds": first["work_seconds"] + selected["work_seconds"]}


def arrivals_model(arrivals: tuple[tuple[str, int], ...], duration: int, policy: str) -> dict:
    """Model three one-worker policies, with explicit discarded identities.

    `cancel-running` assumes instantaneous cancellation solely for arithmetic;
    real cancellation/timeout cannot establish actor absence or cleanup.
    `replace-pending` models the default one-pending-slot policy, not every
    GitHub concurrency configuration. `fifo` is a finite no-loss illustration,
    not an implementation of a durable queue or an unbounded queue promise.
    """
    integer(duration, "duration", minimum=1)
    if policy not in {"cancel-running", "replace-pending", "fifo"}:
        raise ValueError("unknown policy")
    pending: deque[str] = deque()
    active: tuple[str, int, int] | None = None
    completed, cancelled, replaced = [], [], []
    seen: set[str] = set()
    previous = -1
    for candidate, arrived in arrivals:
        integer(arrived, "arrival")
        if not candidate or candidate in seen or arrived < previous:
            raise ValueError("invalid or unordered candidate arrivals")
        seen.add(candidate)
        previous = arrived
        while active is not None and active[2] <= arrived:
            completed.append({"candidate": active[0], "start": active[1], "end": active[2]})
            active = (pending.popleft(), active[2], active[2] + duration) if pending else None
        if active is None:
            active = (candidate, arrived, arrived + duration)
        elif policy == "cancel-running":
            cancelled.append({"candidate": active[0], "start": active[1], "end": arrived})
            active = (candidate, arrived, arrived + duration)
        elif policy == "replace-pending":
            if pending:
                replaced.append(pending.popleft())
            pending.append(candidate)
        else:
            pending.append(candidate)
    while active is not None:
        completed.append({"candidate": active[0], "start": active[1], "end": active[2]})
        active = (pending.popleft(), active[2], active[2] + duration) if pending else None
    return {"policy": policy, "completed": completed, "cancelled": cancelled,
            "replaced_pending": replaced,
            "modelled_cancelled_work_seconds": sum(row["end"] - row["start"] for row in cancelled),
            "makespan_seconds": max((row["end"] for row in completed), default=0)}


OBSERVED = {
    "kind": "GitHub job metadata observation, not a rerun or native original replay",
    "api_url": "https://api.github.com/repos/nashspence/fishhat/actions/runs/47675506275/jobs?filter=all&per_page=100",
    "source_commit": "3676b1f76f1c809f87840a1a6b593e6d92c3f765",
    "run_id": 47675506275,
    "run_attempt": 1,
    "retrieved_job_count": 26,
    "selected_jobs": [
        {"id": 146166138325, "name": "Disposable Linux controller prerequisites (not owner qualification)",
         "conclusion": "failure", "started_at": "2026-12-06T16:56:55Z", "completed_at": "2026-12-06T17:43:42Z",
         "seconds": 2807,
         "url": "https://github.com/nashspence/fishhat/actions/runs/47675506275/job/146166138325"},
        {"id": 146165227495, "name": "Unit shard (Python 3.12, 1)",
         "conclusion": "success", "started_at": "2026-12-06T16:54:10Z", "completed_at": "2026-12-06T17:40:49Z",
         "seconds": 2799,
         "url": "https://github.com/nashspence/fishhat/actions/runs/47675506275/job/146165227495"},
        {"id": 146165227394, "name": "Disposable Linux restored/source comparison (not owner qualification)",
         "conclusion": "success", "started_at": "2026-12-06T16:55:20Z", "completed_at": "2026-12-06T17:15:51Z",
         "seconds": 1231,
         "url": "https://github.com/nashspence/fishhat/actions/runs/47675506275/job/146165227394"},
    ],
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report() -> dict:
    start = time.perf_counter()
    cpu = time.process_time()
    source = Path(__file__).resolve()
    before = digest(source)
    for job in OBSERVED["selected_jobs"]:
        delta = datetime.fromisoformat(job["completed_at"]) - datetime.fromisoformat(job["started_at"])
        if delta.total_seconds() != job["seconds"]:
            raise ValueError("inconsistent recorded observation")
    baseline, split = model_fixtures(6 * 60)
    normal = {"current_shape_two_slots": schedule(baseline, 2)}
    for slots in (1, 2, 4):
        normal[f"split_{slots}_slots"] = schedule(split, slots)
    sensitivity = []
    for overhead in (0, 6 * 60, 15 * 60, 30 * 60):
        base, separate = model_fixtures(overhead)
        first = schedule(base, 2)
        for slots in (1, 2, 4):
            result = schedule(separate, slots)
            sensitivity.append({"fixture_overhead_seconds": overhead, "slots": slots,
                                "baseline_seconds": first["makespan_seconds"],
                                "split_seconds": result["makespan_seconds"],
                                "baseline_work_seconds": first["work_seconds"],
                                "split_work_seconds": result["work_seconds"]})
    growth = []
    for count in (16, 64, 256, 1024, 4096):
        for attempts in (1, 2, 4):
            fixture = Fixture("template", ("synthetic",), (("setup", 1), ("whole-lifetime", 3), ("cleanup", 1)))
            requests = tuple(Fixture(f"f{i}-a{attempt}", fixture.scopes, fixture.phases)
                             for attempt in range(attempts) for i in range(count))
            tick, proc = time.perf_counter(), time.process_time()
            measured = schedule(requests, 4)
            growth.append({"fixtures_per_attempt": count, "attempts": attempts,
                           "scheduled_fixture_attempts": len(requests), "slots": 4,
                           "counts": measured["counts"],
                           "wall_seconds": time.perf_counter() - tick,
                           "cpu_seconds": time.process_time() - proc})
    arrival_inputs = tuple((f"candidate-{i}", i * 10 * 60) for i in range(8))
    after = digest(source)
    if after != before:
        raise ValueError("experiment source changed during run")
    return {"kind": "confidence-only inert simulation and separate observed job metadata",
            "native_qualification": False,
            "environment": {"python": sys.version, "platform": platform.platform()},
            "source_sha256_before": before, "source_sha256_after": after,
            "observed_context": OBSERVED,
            "assumptions": [
                "All split times, overheads, failures and arrivals are hypothetical inputs.",
                "All modeled fixtures become eligible at common time zero after candidate admission.",
                "Runner slots have no queue delay or contention; more slots are not free CPU capacity.",
                "Scope execution includes its workload, recovery and owned actor cleanup; fixture overhead adds bootstrap and teardown.",
                "Independent fixture ownership and retry authorization must be established outside this arithmetic model.",
                "Retries begin after every first-cohort fixture terminates; failed originals are retained elsewhere.",
                "Continuous lifecycle and writer phases are indivisible fixture dispatches.",
                "The 2799-second unit overlay assumes a common starting point only to illustrate another critical path.",
                "Real unit/native job starts differ and other workflow dependencies remain; no end-to-end speedup is predicted.",
                "The observed controller failed; 2807 seconds is not a successful campaign baseline.",
            ],
            "hypothetical_input_fixtures": [asdict(fixture) for fixture in split],
            "normal_schedules": normal,
            "illustrative_other_gate_overlay": {
                "other_gate_seconds": 2799,
                "current_shape_seconds": max(2799, normal["current_shape_two_slots"]["makespan_seconds"]),
                "split_four_slots_seconds": max(2799, normal["split_4_slots"]["makespan_seconds"]),
            },
            "overhead_and_slot_sensitivity": sensitivity,
            "retry_cases": [retries(split, (name,), 4) for name in ("lifecycle", "checkpoint")],
            "arrival_inputs": arrival_inputs,
            "arrival_duration_seconds": 45 * 60,
            "arrival_models": [arrivals_model(arrival_inputs, 45 * 60, policy)
                               for policy in ("cancel-running", "replace-pending", "fifo")],
            "fixed_slot_growth_observations": growth,
            "measurement": {"wall_seconds": time.perf_counter() - start,
                            "cpu_seconds": time.process_time() - cpu}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "source_sha256": result["source_sha256_after"],
                      "growth_observations": len(result["fixed_slot_growth_observations"]),
                      "native_qualification": False}))


if __name__ == "__main__":
    main()
