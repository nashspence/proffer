"""Measure final-join extent and demonstrate repeated-history amplification.

All originals and predicates are inert synthetic fixtures from test_campaign.
No GitHub calls, fixture processes, persistence cache or native readers exist in
this experiment. Timing observations are advisory; exact counted extent is the
confidence check. Run after campaign.py and test_campaign.py are frozen.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import campaign
from test_campaign import Originals, evaluate, synthetic_plan, synthetic_reader


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise AssertionError(reason)


def source_hashes() -> dict[str, str]:
    directory = Path(__file__).resolve().parent
    return {name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
            for name in ("campaign.py", "test_campaign.py", "campaign_work.py")}


def final_join(suites: int, attempts: int) -> dict:
    """Review each attempt once as it arrives, then join the complete history once."""
    start, cpu = time.perf_counter(), time.process_time()
    plan = synthetic_plan(count=suites)
    originals = Originals(plan)
    jobs = tuple(originals.job(i, attempt, semantics=attempt == attempts)
                 for attempt in range(1, attempts + 1) for i in range(suites))
    preparation = {"wall_seconds": time.perf_counter() - start,
                   "cpu_seconds": time.process_time() - cpu}
    expected_ids = {job.artifact.id for job in jobs}
    expected_bytes = sum(len(raw) for raw in originals.blobs.values())
    check(len(expected_ids) == suites * attempts, "fixture did not preserve exact extent")

    # An attempt's direct owner reader supplies diagnostic/retry facts. This
    # synthetic reader does not grant authority; final assembly checks its own
    # complete provenance and reads the originals again without trusting a cache.
    tick, proc = time.perf_counter(), time.process_time()
    owner_bytes = 0
    for job in jobs:
        raw = originals.download(job.artifact)
        owner_bytes += len(raw)
        value = json.loads(raw)
        suite = plan.suites[int(job.suite.removeprefix("suite-"))]
        verdict = synthetic_reader(value["observed"], suite, job)
        check(verdict.cleanup, "synthetic retry cleanup is unresolved")
        check(verdict.semantics is (job.attempt == attempts), "unexpected owner verdict")
    check(owner_bytes == expected_bytes, "direct owner complete-byte count mismatch")
    owner_review = {"originals_read": len(originals.downloaded),
                    "raw_bytes_read": owner_bytes,
                    "wall_seconds": time.perf_counter() - tick,
                    "cpu_seconds": time.process_time() - proc}
    reviewed = len(originals.downloaded)

    tick, proc = time.perf_counter(), time.process_time()
    result = evaluate(plan, originals, jobs)
    assembly = {"wall_seconds": time.perf_counter() - tick,
                "cpu_seconds": time.process_time() - proc}
    final_downloads = originals.downloaded[reviewed:]
    check(result.complete, "complete final synthetic cohort was not accepted")
    check(len(result.selected) == suites, "required final suite omitted")
    check(all(item.attempt == attempts for item in result.selected), "old success selected")
    check(result.retained_job_ids == tuple(job.job_id for job in jobs), "prior original omitted")
    check(result.inspected_originals == suites * attempts, "final reader count mismatch")
    check(result.inspected_bytes == expected_bytes, "final complete-byte count mismatch")
    check(set(final_downloads) == expected_ids, "foreign or missing final download")
    check(len(final_downloads) == len(expected_ids), "original downloaded more than once in join")
    check(all(count == 2 for count in Counter(originals.downloaded).values()),
          "lifetime count is not one owner review plus one final join")
    assembly.update(originals_read=result.inspected_originals,
                    raw_bytes_read=result.inspected_bytes)
    return {"suites": suites, "attempts_per_suite": attempts,
            "unique_originals": len(expected_ids), "unique_raw_bytes": expected_bytes,
            "preparation": preparation, "direct_owner_reviews": owner_review,
            "single_final_join": assembly,
            "lifetime_original_reads": len(originals.downloaded),
            "lifetime_raw_bytes_read": owner_bytes + result.inspected_bytes,
            "failed_originals_retained": sum(not item.passed for item in result.retained),
            "complete": result.complete}


def repeated_join_antipattern(attempts: int) -> dict:
    """Intentionally reread every prefix; this is the rejected call pattern."""
    plan = synthetic_plan(count=1)
    originals = Originals(plan)
    jobs = []
    calls = []
    tick, proc = time.perf_counter(), time.process_time()
    for attempt in range(1, attempts + 1):
        jobs.append(originals.job(0, attempt, semantics=attempt == attempts))
        result = evaluate(plan, originals, jobs)
        check(result.complete is (attempt == attempts), "incorrect intermediate verdict")
        calls.append({"attempt": attempt, "originals_read": result.inspected_originals,
                      "raw_bytes_read": result.inspected_bytes})
    expected_reads = attempts * (attempts + 1) // 2
    expected_bytes = sum(job.artifact.bytes * (attempts - job.attempt + 1) for job in jobs)
    observed_bytes = sum(len(originals.blobs[identity]) for identity in originals.downloaded)
    check(len(originals.downloaded) == expected_reads, "triangular work count mismatch")
    check(observed_bytes == expected_bytes, "cumulative complete-byte count mismatch")
    return {"suites": 1, "attempts": attempts, "full_history_calls": len(calls),
            "unique_originals": attempts, "cumulative_original_reads": len(originals.downloaded),
            "cumulative_raw_bytes_read": observed_bytes,
            "single_final_join_original_reads": attempts,
            "calls": calls,
            "wall_seconds": time.perf_counter() - tick,
            "cpu_seconds": time.process_time() - proc,
            "disposition": "rejected integration call pattern; not a recommended scheduler"}


def report() -> dict:
    # This confirms that evaluate calls the delivered assembler, not a copied
    # model, and binds both its implementation and synthetic fixtures to results.
    check(evaluate.__globals__["assemble"] is campaign.assemble,
          "experiment helper is not using the delivered assembler")
    before = source_hashes()
    tick, proc = time.perf_counter(), time.process_time()
    final = [final_join(suites, attempts)
             for suites in (16, 128, 1024, 4096) for attempts in (1, 3)]
    repeated = [repeated_join_antipattern(attempts) for attempts in (1, 2, 4, 8)]
    after = source_hashes()
    check(before == after, "campaign experiment source changed while running")
    return {"kind": "confidence-only synthetic final-join work experiment",
            "native_qualification": False,
            "environment": {"python": sys.version, "platform": platform.platform()},
            "source_sha256_before": before, "source_sha256_after": after,
            "limitations": [
                "Tiny synthetic originals and synthetic semantic/cleanup predicates, not native evidence.",
                "Direct owner reads are modeled independently of final assembly; no cached verdict grants acceptance.",
                "One final complete join reads each original once; one prior direct review makes two reads per original.",
                "Running the full history join after every retry repeats earlier reads and is intentionally demonstrated as an antipattern.",
                "No persistent byte cache, provider pagination adapter, current-authority reuse, or native dispatcher is implemented.",
                "Integration growth evidence must account for preparation, control-plane discovery, every retry, parsing, final assembly and publication.",
                "Per-call linearity is not a complete campaign growth claim.",
            ],
            "single_final_join_observations": final,
            "repeated_join_antipattern_observations": repeated,
            "measurement": {"wall_seconds": time.perf_counter() - tick,
                            "cpu_seconds": time.process_time() - proc}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "final_join_observations": 8,
                      "antipattern_observations": 4, "native_qualification": False,
                      "source_sha256": result["source_sha256_after"]}))


if __name__ == "__main__":
    main()
