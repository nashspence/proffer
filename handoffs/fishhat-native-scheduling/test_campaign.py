"""Inert fixtures for the reference assembler, not Fishhat semantic readers."""

from __future__ import annotations

import hashlib
import json
import unittest
from dataclasses import replace

from campaign import (
    Admission, Artifact, Candidate, InvalidEvidence, Job, Plan, Snapshot, Suite, Verdict,
    assemble, encoded, original_header,
)


def synthetic_plan(mode="stage-b", count=3):
    return Plan(
        "nashspence/fishhat", "a" * 40, "b" * 40, "c" * 64, "d" * 64,
        Candidate(900, 1, 901, "a" * 40, Artifact(902, "e" * 64, 64)),
        tuple(Suite(f"suite-{i}", (f"scope-{i}",), "f" * 64) for i in range(count)),
        mode,
    )


class Originals:
    def __init__(self, plan):
        self.plan = plan
        self.plan_hash = plan.sha256()
        self.blobs = {}
        self.downloaded = []

    def job(self, index, attempt=1, *, semantics=True, cleanup=True, conclusion=None):
        suite = self.plan.suites[index]
        number = 1000 + index + attempt * len(self.plan.suites)
        job = Job(suite.name, attempt, number, True, f"guest-{number}",
                  conclusion or ("success" if semantics else "failure"), None)
        observed = {
            "scope_results": {scope: semantics for scope in suite.scopes},
            "owner": job.instance,
            "process_absent": cleanup,
            "paths_absent": cleanup,
        }
        raw = encoded({"header": original_header(self.plan, suite, job, self.plan_hash), "observed": observed})
        artifact = Artifact(number + 100_000_000, hashlib.sha256(raw).hexdigest(), len(raw))
        self.blobs[artifact.id] = raw
        return replace(job, artifact=artifact)

    def rewrite(self, job, mutate):
        record = json.loads(self.blobs[job.artifact.id])
        mutate(record)
        raw = encoded(record)
        self.blobs[job.artifact.id] = raw
        return replace(job, artifact=replace(job.artifact, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw)))

    def download(self, artifact):
        self.downloaded.append(artifact.id)
        return self.blobs[artifact.id]


def synthetic_reader(observed, suite, job):
    """Tiny synthetic predicate; never claim this interprets native originals."""
    if type(observed) is not dict or set(observed) != {"scope_results", "owner", "process_absent", "paths_absent"}:
        raise InvalidEvidence("invalid synthetic facts")
    results = observed["scope_results"]
    if type(results) is not dict or set(results) != set(suite.scopes):
        raise InvalidEvidence("incomplete synthetic case inventory")
    if any(type(v) is not bool for v in results.values()):
        raise InvalidEvidence("invalid synthetic case result")
    return Verdict(
        all(results.values()),
        observed["owner"] == job.instance and observed["process_absent"] is True
        and observed["paths_absent"] is True,
    )


def snapshot(plan, jobs, attempt=None):
    return Snapshot(plan.repository, plan.source, plan.candidate.run_id,
                    attempt or max((j.attempt for j in jobs), default=1), plan.candidate, tuple(jobs),
                    tuple(Admission(j.suite, j.attempt) for j in jobs))


def evaluate(plan, originals, jobs, *, history=None, readers=None):
    observed = snapshot(plan, jobs)
    return assemble(plan, history=history or (lambda: observed), download=originals.download,
                    readers=readers or {s.name: synthetic_reader for s in plan.suites})


class CampaignControls(unittest.TestCase):
    def test_complete_stage_a_requires_every_suite_and_original(self):
        plan = synthetic_plan("stage-a")
        originals = Originals(plan)
        jobs = [originals.job(i) for i in range(3)]
        result = evaluate(plan, originals, jobs)
        self.assertTrue(result.complete)
        self.assertEqual(result.inspected_originals, 3)
        self.assertEqual(set(originals.downloaded), {j.artifact.id for j in jobs})
        self.assertEqual(result.retry_suites, ())
        self.assertEqual(len(result.history_sha256), 64)
        self.assertEqual(result.retained_job_ids, tuple(j.job_id for j in jobs))

    def test_stage_b_preserves_old_failure_and_uses_whole_successor(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        first = [originals.job(0), originals.job(1, semantics=False), originals.job(2)]
        self.assertEqual(evaluate(plan, originals, first).retry_suites, ("suite-1",))
        last = originals.job(1, 2)
        result = evaluate(plan, originals, [*first, last])
        self.assertTrue(result.complete)
        self.assertEqual([j.attempt for j in result.selected], [1, 2, 1])
        self.assertEqual(result.retained[1].artifact, first[1].artifact)
        self.assertFalse(result.retained[1].passed)
        self.assertEqual(result.selected[1].instance, last.instance)

    def test_stage_a_cannot_accept_that_mixed_attempt_selection(self):
        plan = synthetic_plan("stage-a")
        originals = Originals(plan)
        jobs = [originals.job(i) for i in range(3)] + [originals.job(1, 2)]
        result = evaluate(plan, originals, jobs)
        self.assertFalse(result.complete)
        self.assertIn("stage-a forbids mixed native attempts", result.reasons)
        self.assertEqual(result.retry_suites, tuple(s.name for s in plan.suites))

    def test_targeted_diagnostic_is_not_complete(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        result = evaluate(plan, originals, [originals.job(1)])
        self.assertFalse(result.complete)
        self.assertEqual(result.missing_suites, ("suite-0", "suite-2"))
        self.assertEqual(result.retry_suites, result.missing_suites)

    def test_latest_failure_cannot_fall_back_to_old_green(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        old = [originals.job(i) for i in range(3)]
        new = originals.job(0, 2, semantics=False)
        result = evaluate(plan, originals, [*old, new])
        self.assertFalse(result.complete)
        self.assertEqual(result.selected[0].job_id, new.job_id)
        self.assertEqual(result.retry_suites, ("suite-0",))

    def test_old_uncertain_cleanup_blocks_new_guest_pass(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        failed = originals.job(0, cleanup=False, semantics=False)
        jobs = [failed, originals.job(1), originals.job(2), originals.job(0, 2)]
        result = evaluate(plan, originals, jobs)
        self.assertFalse(result.complete)
        self.assertEqual(result.unresolved_cleanup, (failed.job_id,))
        self.assertNotIn("suite-0", result.retry_suites)

    def test_missing_original_preserves_unresolved_started_lifetime(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        lost = replace(originals.job(0), artifact=None, conclusion="timed_out")
        result = evaluate(plan, originals, [lost, originals.job(1), originals.job(2)])
        self.assertFalse(result.complete)
        self.assertEqual(result.unresolved_cleanup, (lost.job_id,))
        self.assertNotIn("suite-0", result.retry_suites)

    def test_skipped_before_execution_can_be_scheduled_without_fake_cleanup(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        skipped = Job("suite-0", 1, 1100, False, None, "skipped", None)
        result = evaluate(plan, originals, [skipped, originals.job(1), originals.job(2)])
        self.assertFalse(result.complete)
        self.assertEqual(result.retry_suites, ("suite-0",))
        self.assertEqual(result.unresolved_cleanup, ())

    def test_running_or_queued_jobs_do_not_trigger_duplicate_dispatch(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        queued = Job("suite-0", 1, 1100, False, None, "queued", None)
        running = Job("suite-1", 1, 1101, True, "guest-live", "running", None)
        result = evaluate(plan, originals, [queued, running, originals.job(2)])
        self.assertFalse(result.complete)
        self.assertEqual(result.waiting_suites, ("suite-0", "suite-1"))
        self.assertEqual(result.retry_suites, ())

    def test_native_job_failure_is_not_rescued_by_passed_payload(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        jobs = [originals.job(0, conclusion="failure"), originals.job(1), originals.job(2)]
        self.assertFalse(evaluate(plan, originals, jobs).complete)

    def test_missing_semantic_case_rejected_even_with_complete_header(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        jobs = [originals.job(i) for i in range(3)]
        jobs[0] = originals.rewrite(jobs[0], lambda r: r["observed"]["scope_results"].clear())
        with self.assertRaises(InvalidEvidence):
            evaluate(plan, originals, jobs)

    def test_header_key_order_is_irrelevant(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        jobs = [originals.job(i) for i in range(3)]
        for i in range(3):
            jobs[i] = originals.rewrite(jobs[i], lambda r: r.update(header=dict(reversed(list(r["header"].items())))))
        self.assertTrue(evaluate(plan, originals, jobs).complete)

    def test_reader_exceptions_fail_closed(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        def broken(*args):
            raise RuntimeError("reader unavailable")
        with self.assertRaisesRegex(RuntimeError, "reader unavailable"):
            evaluate(plan, originals, [originals.job(i) for i in range(3)],
                     readers={s.name: broken for s in plan.suites})

    def test_history_receipt_changes_with_old_failed_original(self):
        plan = synthetic_plan()
        originals = Originals(plan)
        failed = originals.job(0, semantics=False)
        jobs = [failed, originals.job(1), originals.job(2), originals.job(0, 2)]
        before = evaluate(plan, originals, jobs)
        changed = originals.rewrite(failed, lambda r: r["observed"]["scope_results"].update({"scope-0": True}))
        after = evaluate(plan, originals, [changed, *jobs[1:]])
        self.assertTrue(before.complete and after.complete)
        self.assertNotEqual(before.history_sha256, after.history_sha256)

    def test_no_runtime_count_cap(self):
        plan = synthetic_plan(count=257)
        originals = Originals(plan)
        jobs = [originals.job(i) for i in range(257)]
        result = evaluate(plan, originals, jobs)
        self.assertTrue(result.complete)
        self.assertEqual(result.inspected_originals, 257)
        self.assertEqual(result.inspected_bytes, sum(len(v) for v in originals.blobs.values()))


if __name__ == "__main__":
    unittest.main()
