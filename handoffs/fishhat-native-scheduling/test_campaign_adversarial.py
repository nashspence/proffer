"""Independent adverse controls for the inert campaign-selection prototype.

The synthetic readers below are test doubles, not native semantic or cleanup
readers. Histories are local values, not authenticated GitHub observations.
"""

from __future__ import annotations

import hashlib
import json
import unittest
from dataclasses import replace

from campaign import (
    Admission, Artifact, Candidate, InvalidEvidence, Job, Plan, Snapshot, Suite, Verdict,
    assemble, encoded, original_header,
)


class Rig:
    def __init__(self, mode="stage-b"):
        self.candidate = Candidate(100, 1, 101, "a" * 40, Artifact(102, "b" * 64, 7))
        self.suites = tuple(
            Suite(name, (name + "-first", name + "-last"), digit * 64)
            for name, digit in (("alpha", "1"), ("beta", "2"), ("gamma", "3"))
        )
        self.plan = Plan(
            "nashspence/fishhat", "a" * 40, "c" * 40, "d" * 64, "e" * 64,
            self.candidate, self.suites, mode,
        )
        self.originals = {}
        self.calls = []

    def original(self, suite, attempt=1, number=None, *, conclusion="success",
                 semantics=True, cleanup=True, mutate=None, raw_transform=None,
                 instance=None):
        ordinal = next(i for i, s in enumerate(self.suites) if s.name == suite)
        number = number or 1000 + attempt * 10 + ordinal
        definition = self.suites[ordinal]
        job = Job(suite, attempt, number, True, instance or f"fixture-{number}", conclusion, None)
        record = {
            "header": original_header(self.plan, definition, job),
            "observed": {
                "executed": list(definition.scopes) if semantics else [],
                "closed_fixture": job.instance if cleanup else "unknown",
            },
        }
        if mutate is not None:
            mutate(record)
        raw = encoded(record)
        if raw_transform is not None:
            raw = raw_transform(raw)
        artifact = Artifact(number + 10000, hashlib.sha256(raw).hexdigest(), len(raw))
        self.originals[artifact.id] = raw
        return replace(job, artifact=artifact)

    def jobs(self):
        return tuple(self.original(s.name) for s in self.suites)

    def snapshot(self, jobs, attempt=None, admissions=None, **changes):
        # Test data convenience only. A real adapter must record independent
        # scheduling intent before dispatch, never infer intent from job rows.
        if admissions is None:
            admissions = tuple(Admission(*key) for key in dict.fromkeys((j.suite, j.attempt) for j in jobs))
        result = Snapshot(
            self.plan.repository, self.plan.source, self.candidate.run_id,
            attempt or max((j.attempt for j in jobs), default=1), self.candidate, tuple(jobs),
            admissions,
        )
        return replace(result, **changes)

    def reader(self, observed, suite, job):
        self.calls.append(job.job_id)
        return Verdict(
            type(observed) is dict and observed.get("executed") == list(suite.scopes),
            type(observed) is dict and observed.get("closed_fixture") == job.instance,
        )

    def evaluate(self, jobs=None, *, snapshot=None, history=None, download=None, readers=None):
        snapshot = snapshot or self.snapshot(self.jobs() if jobs is None else jobs)
        return assemble(
            self.plan,
            history=history or (lambda: snapshot),
            download=download or (lambda a: self.originals[a.id]),
            readers=readers or {s.name: self.reader for s in self.suites},
        )


class CampaignAdversarialTests(unittest.TestCase):
    def test_stage_a_complete_control(self):
        rig = Rig("stage-a")
        result = rig.evaluate()
        self.assertTrue(result.complete)
        self.assertEqual(result.inspected_originals, 3)
        self.assertEqual(result.retry_suites, ())

    def test_whole_fixture_retry_retains_failed_original_and_uses_every_reader(self):
        rig = Rig()
        failed = rig.original("alpha", conclusion="failure", semantics=False)
        jobs = (failed, rig.original("beta"), rig.original("gamma"), rig.original("alpha", 2))
        result = rig.evaluate(jobs)
        self.assertTrue(result.complete)
        self.assertEqual(result.retained_job_ids, tuple(j.job_id for j in jobs))
        self.assertEqual(result.inspected_originals, 4)
        self.assertEqual(rig.calls, list(result.retained_job_ids))
        self.assertEqual(result.selected[0].attempt, 2)
        self.assertFalse(result.retained[0].passed)
        self.assertEqual(result.retained[0].artifact, failed.artifact)

    def test_latest_failure_never_rolls_back_to_old_pass(self):
        rig = Rig()
        old = rig.jobs()
        latest = rig.original("alpha", 2, conclusion="failure", semantics=False)
        result = rig.evaluate((latest, *old))  # History order is not selection authority.
        self.assertFalse(result.complete)
        self.assertEqual(result.selected[0].job_id, latest.job_id)
        self.assertEqual(result.retry_suites, ("alpha",))

    def test_started_missing_latest_original_blocks_aggregate_and_own_retry(self):
        rig = Rig()
        latest = Job("alpha", 2, 2020, True, "new-lifetime", "cancelled", None)
        result = rig.evaluate((*rig.jobs(), latest))
        self.assertFalse(result.complete)
        self.assertEqual(result.unresolved_cleanup, (latest.job_id,))
        self.assertEqual(result.retry_suites, ())

    def test_missing_historical_original_is_not_erased_by_later_pass(self):
        rig = Rig()
        old = Job("alpha", 1, 2020, True, "lost-lifetime", "failure", None)
        result = rig.evaluate((old, rig.original("alpha", 2), rig.original("beta"), rig.original("gamma")))
        self.assertFalse(result.complete)
        self.assertEqual(result.unresolved_cleanup, (old.job_id,))
        self.assertEqual(result.retry_suites, ())

    def test_uncertain_historical_cleanup_survives_successful_retry(self):
        rig = Rig()
        old = rig.original("alpha", conclusion="failure", semantics=False, cleanup=False)
        result = rig.evaluate((old, rig.original("alpha", 2), rig.original("beta"), rig.original("gamma")))
        self.assertFalse(result.complete)
        self.assertEqual(result.unresolved_cleanup, (old.job_id,))
        self.assertNotIn("alpha", result.retry_suites)

    def test_unstarted_skip_can_retry_without_inventing_a_cleanup_observation(self):
        rig = Rig()
        skipped = Job("alpha", 1, 2020, False, None, "skipped", None)
        jobs = (skipped, rig.original("beta"), rig.original("gamma"))
        result = rig.evaluate(jobs)
        self.assertFalse(result.complete)
        self.assertEqual(result.unresolved_cleanup, ())
        self.assertEqual(result.retry_suites, ("alpha",))
        result = rig.evaluate((*jobs, rig.original("alpha", 2)))
        self.assertTrue(result.complete)
        self.assertIn(skipped.job_id, result.retained_job_ids)

    def test_stage_a_rejects_mixed_native_attempts(self):
        rig = Rig("stage-a")
        result = rig.evaluate((rig.original("alpha", 2), rig.original("beta"), rig.original("gamma")))
        self.assertFalse(result.complete)
        self.assertIn("stage-a forbids mixed native attempts", result.reasons)
        self.assertEqual(result.retry_suites, ("alpha", "beta", "gamma"))

    def test_unique_fixture_lifetime_required(self):
        rig = Rig()
        jobs = (rig.original("alpha", instance="same"), rig.original("beta", instance="same"))
        with self.assertRaisesRegex(InvalidEvidence, "reused fixture lifetime"):
            rig.evaluate(jobs)

    def test_artifact_id_aliases_rejected_even_with_different_scope_metadata(self):
        rig = Rig()
        alpha, beta, gamma = rig.jobs()
        with self.assertRaisesRegex(InvalidEvidence, "reused artifact identity"):
            rig.evaluate((alpha, replace(beta, artifact=alpha.artifact), gamma))
        with self.assertRaisesRegex(InvalidEvidence, "reused artifact identity"):
            rig.evaluate((replace(alpha, artifact=rig.candidate.artifact), beta, gamma))

    def test_job_ids_and_per_suite_attempts_are_unique(self):
        for kind in ("candidate", "duplicate", "same-attempt"):
            with self.subTest(kind=kind):
                rig = Rig()
                alpha, beta, gamma = rig.jobs()
                if kind == "candidate":
                    jobs = (replace(alpha, job_id=rig.candidate.job_id), beta, gamma)
                elif kind == "duplicate":
                    jobs = (alpha, replace(beta, job_id=alpha.job_id), gamma)
                else:
                    jobs = (alpha, beta, gamma, rig.original("alpha", number=7777))
                with self.assertRaises(InvalidEvidence):
                    rig.evaluate(jobs)

    def test_unknown_suite_or_future_job_rejected(self):
        rig = Rig()
        jobs = rig.jobs()
        for job in (replace(jobs[0], suite="alien"), replace(jobs[0], attempt=2)):
            with self.subTest(job=job):
                snapshot = rig.snapshot((job, *jobs[1:]), attempt=1)
                with self.assertRaises(InvalidEvidence):
                    rig.evaluate(snapshot=snapshot)

    def test_control_plane_candidate_and_source_must_match_plan_exactly(self):
        rig = Rig()
        snapshot = rig.snapshot(rig.jobs())
        alterations = (
            {"repository": "foreign/fishhat"}, {"source": "f" * 40}, {"run_id": 999},
            {"candidate": replace(rig.candidate, attempt=2)},
            {"candidate": replace(rig.candidate, job_id=999)},
            {"candidate": replace(rig.candidate, artifact=Artifact(999, "b" * 64, 7))},
            {"candidate": replace(rig.candidate, artifact=Artifact(102, "f" * 64, 7))},
        )
        for alteration in alterations:
            with self.subTest(alteration=alteration), self.assertRaises(InvalidEvidence):
                rig.evaluate(snapshot=replace(snapshot, **alteration))

    def test_new_candidate_attempt_cannot_consume_older_fixture(self):
        rig = Rig()
        rig.candidate = replace(rig.candidate, attempt=2)
        rig.plan = replace(rig.plan, candidate=rig.candidate)
        with self.assertRaisesRegex(InvalidEvidence, "job precedes its candidate"):
            rig.evaluate(snapshot=rig.snapshot(rig.jobs(), attempt=2, admissions=tuple(Admission(s.name, 2) for s in rig.suites)))

    def test_complete_original_bytes_are_verified_before_reader(self):
        for kind in ("changed", "truncated", "bytearray", "extent", "digest"):
            with self.subTest(kind=kind):
                rig = Rig()
                jobs = rig.jobs()
                raw = rig.originals[jobs[0].artifact.id]
                if kind == "changed":
                    rig.originals[jobs[0].artifact.id] = raw[:-1] + b"!"
                elif kind == "truncated":
                    rig.originals[jobs[0].artifact.id] = raw[:-1]
                elif kind == "bytearray":
                    rig.originals[jobs[0].artifact.id] = bytearray(raw)
                else:
                    artifact = replace(jobs[0].artifact, **({"bytes": len(raw) + 1} if kind == "extent" else {"sha256": "f" * 64}))
                    jobs = (replace(jobs[0], artifact=artifact), *jobs[1:])
                with self.assertRaises(InvalidEvidence):
                    rig.evaluate(jobs)
                self.assertEqual(rig.calls, [])

    def test_producer_headers_cannot_change_pinned_identities(self):
        changes = {
            "repository": "foreign/fishhat", "source": "f" * 40, "tree": "f" * 40,
            "plan_sha256": "f" * 64, "run_id": 999, "run_attempt": 2, "job_id": 999,
            "instance": "foreign", "suite": "beta", "inventory_sha256": "f" * 64,
        }
        for field, value in changes.items():
            with self.subTest(field=field):
                rig = Rig()
                job = rig.original("alpha", mutate=lambda r: r["header"].__setitem__(field, value))
                with self.assertRaisesRegex(InvalidEvidence, "provenance"):
                    rig.evaluate((job,))

    def test_boolean_one_cannot_impersonate_attempt_or_candidate_attempt(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                rig = Rig()
                def mutate(record):
                    header = record["header"]
                    (header["candidate"] if nested else header)["attempt" if nested else "run_attempt"] = True
                with self.assertRaisesRegex(InvalidEvidence, "provenance"):
                    rig.evaluate((rig.original("alpha", mutate=mutate),))

    def test_complete_scope_inventory_cannot_be_reduced_reordered_or_extended(self):
        for scopes in ([], ["alpha-first"], ["alpha-last", "alpha-first"], ["alpha-first", "alpha-first"], ["alpha-first", "alpha-last", "alien"]):
            with self.subTest(scopes=scopes):
                rig = Rig()
                job = rig.original("alpha", mutate=lambda r: r["header"].__setitem__("scopes", scopes))
                with self.assertRaises(InvalidEvidence):
                    rig.evaluate((job,))

    def test_header_object_order_does_not_replace_identity(self):
        rig = Rig()
        job = rig.original("alpha", raw_transform=lambda raw: json.dumps(json.loads(raw), sort_keys=True).encode())
        result = rig.evaluate((job, rig.original("beta"), rig.original("gamma")))
        self.assertTrue(result.complete)

    def test_duplicate_json_keys_and_nonfinite_values_rejected_with_matching_digest(self):
        transforms = (
            lambda b: b.replace(b'"run_attempt":1', b'"run_attempt":1,"run_attempt":1', 1),
            lambda b: b.replace(b'"observed":{', b'"observed":{"unexpected":NaN,', 1),
            lambda b: b.replace(b'"observed":{', b'"observed":{"unexpected":Infinity,', 1),
            lambda b: b.replace(b'"observed":{', b'"observed":{"unexpected":1e999,', 1),
        )
        for index, transform in enumerate(transforms):
            with self.subTest(index=index):
                rig = Rig()
                with self.assertRaises(InvalidEvidence):
                    rig.evaluate((rig.original("alpha", raw_transform=transform),))
                self.assertEqual(rig.calls, [])

    def test_independent_reader_must_return_typed_verdict(self):
        for verdict in (None, False, True, {"semantics": True, "cleanup": True}):
            with self.subTest(verdict=verdict):
                rig = Rig()
                readers = {s.name: (lambda *_: verdict) for s in rig.suites}
                with self.assertRaises(InvalidEvidence):
                    rig.evaluate(readers=readers)

    def test_reader_exception_is_never_reclassified_as_success(self):
        rig = Rig()
        def broken(*_):
            raise RuntimeError("independent reader failed")
        with self.assertRaisesRegex(RuntimeError, "independent reader failed"):
            rig.evaluate(readers={s.name: broken for s in rig.suites})

    def test_missing_and_foreign_readers_fail_closed(self):
        rig = Rig()
        jobs = rig.jobs()
        snapshot = rig.snapshot(jobs)
        for readers in ({}, {"alpha": rig.reader}, {**{s.name: rig.reader for s in rig.suites}, "alien": rig.reader}):
            with self.subTest(readers=list(readers)), self.assertRaises(InvalidEvidence):
                assemble(rig.plan, history=lambda: snapshot, download=lambda a: rig.originals[a.id], readers=readers)

    def test_semantics_and_process_success_are_separate_requirements(self):
        for conclusion, semantic in (("success", False), ("failure", True), ("cancelled", True), ("timed_out", True)):
            with self.subTest(conclusion=conclusion, semantic=semantic):
                rig = Rig()
                result = rig.evaluate((rig.original("alpha", conclusion=conclusion, semantics=semantic), rig.original("beta"), rig.original("gamma")))
                self.assertFalse(result.complete)
                self.assertEqual(result.retry_suites, ("alpha",))

    def test_in_progress_job_is_not_evidence_of_finished_cleanup(self):
        rig = Rig()
        running = rig.original("alpha", conclusion="running")
        result = rig.evaluate((running, rig.original("beta"), rig.original("gamma")))
        self.assertFalse(result.complete)
        self.assertEqual(result.waiting_suites, ("alpha",))
        self.assertEqual(result.retry_suites, ())

    def test_changing_control_history_during_reader_execution_rejects_receipt(self):
        rig = Rig()
        first = rig.snapshot(rig.jobs())
        second = rig.snapshot((*first.jobs, rig.original("alpha", 2, conclusion="failure", semantics=False)))
        snapshots = iter((first, second))
        with self.assertRaisesRegex(InvalidEvidence, "control history changed"):
            rig.evaluate(history=lambda: next(snapshots))

    def test_same_attempt_new_artifact_is_detected_as_history_change(self):
        rig = Rig()
        first = rig.snapshot(rig.jobs())
        changed_job = replace(first.jobs[0], artifact=Artifact(90909, "f" * 64, 99))
        second = replace(first, jobs=(changed_job, *first.jobs[1:]))
        snapshots = iter((first, second))
        with self.assertRaisesRegex(InvalidEvidence, "control history changed"):
            rig.evaluate(history=lambda: next(snapshots))

    def test_new_retry_intent_blocks_old_green_before_api_job_rows_exist(self):
        rig = Rig()
        old = rig.snapshot(rig.jobs(), attempt=2)
        intent = Admission("alpha", 2)
        snapshot = replace(old, admissions=(*old.admissions, intent))
        result = rig.evaluate(snapshot=snapshot)
        self.assertFalse(result.complete)
        self.assertEqual(result.unmaterialized_admissions, (intent,))
        self.assertEqual(result.waiting_suites, ("alpha",))
        self.assertEqual(result.retry_suites, ())
        self.assertEqual(tuple(s.suite for s in result.selected), ("beta", "gamma"))
        self.assertEqual(result.retained_job_ids, tuple(j.job_id for j in old.jobs))

    def test_old_unmaterialized_intent_cannot_disappear_behind_later_pass(self):
        rig = Rig()
        snapshot = rig.snapshot((rig.original("alpha", 2), rig.original("beta"), rig.original("gamma")))
        missing = Admission("alpha", 1)
        snapshot = replace(snapshot, admissions=(missing, *snapshot.admissions))
        result = rig.evaluate(snapshot=snapshot)
        self.assertFalse(result.complete)
        self.assertEqual(result.unmaterialized_admissions, (missing,))
        self.assertEqual(result.waiting_suites, ("alpha",))
        self.assertEqual(result.retry_suites, ())

    def test_each_job_needs_independent_scheduling_intent(self):
        rig = Rig()
        snapshot = rig.snapshot(rig.jobs())
        with self.assertRaisesRegex(InvalidEvidence, "lacks trusted scheduling admission"):
            rig.evaluate(snapshot=replace(snapshot, admissions=snapshot.admissions[1:]))

    def test_duplicate_foreign_future_and_pre_candidate_intents_are_rejected(self):
        rig = Rig()
        snapshot = rig.snapshot(rig.jobs())
        for extra in (Admission("alpha", 1), Admission("foreign", 1), Admission("alpha", 2)):
            with self.subTest(extra=extra), self.assertRaises(InvalidEvidence):
                rig.evaluate(snapshot=replace(snapshot, admissions=(*snapshot.admissions, extra)))
        rig.candidate = replace(rig.candidate, attempt=2)
        rig.plan = replace(rig.plan, candidate=rig.candidate)
        snapshot = rig.snapshot((), attempt=2, admissions=(Admission("alpha", 1),))
        with self.assertRaisesRegex(InvalidEvidence, "foreign or future admission"):
            rig.evaluate(snapshot=snapshot)

    def test_intent_change_alone_invalidates_generation_while_reading(self):
        rig = Rig()
        first = rig.snapshot(rig.jobs(), attempt=2)
        second = replace(first, admissions=(*first.admissions, Admission("alpha", 2)))
        snapshots = iter((first, second))
        with self.assertRaisesRegex(InvalidEvidence, "control history changed"):
            rig.evaluate(history=lambda: next(snapshots))

    def test_history_fingerprint_binds_retained_failed_original(self):
        rig = Rig()
        old = rig.original("alpha", conclusion="failure", semantics=False)
        rest = (rig.original("alpha", 2), rig.original("beta"), rig.original("gamma"))
        first = rig.evaluate((old, *rest))
        replacement = rig.original("alpha", conclusion="failure", semantics=False,
                                   mutate=lambda r: r["observed"].__setitem__("extra", "diagnostic"))
        second = rig.evaluate((replacement, *rest))
        self.assertTrue(first.complete and second.complete)
        self.assertEqual(first.observed_run_attempt, second.observed_run_attempt)
        self.assertEqual(first.retained_job_ids, second.retained_job_ids)
        self.assertNotEqual(first.history_sha256, second.history_sha256)

    def test_invalid_old_original_is_not_hidden_by_passing_replacement(self):
        rig = Rig()
        old = rig.original("alpha", conclusion="failure", semantics=False,
                           mutate=lambda r: r["header"].__setitem__("source", "f" * 40))
        with self.assertRaises(InvalidEvidence):
            rig.evaluate((old, rig.original("alpha", 2), rig.original("beta"), rig.original("gamma")))

    def test_missing_required_suite_stays_partial(self):
        rig = Rig()
        result = rig.evaluate((rig.original("alpha"), rig.original("beta")))
        self.assertFalse(result.complete)
        self.assertEqual(result.missing_suites, ("gamma",))
        self.assertEqual(result.retry_suites, ("gamma",))

    def test_plan_scope_alias_and_boolean_numeric_identity_rejected(self):
        rig = Rig()
        constructors = (
            lambda: Artifact(True, "a" * 64, 1),
            lambda: Artifact(1, "a" * 64, True),
            lambda: replace(rig.candidate, attempt=True),
            lambda: Job("alpha", True, 1, False, None, "queued", None),
            lambda: Job("alpha", 1, 1, 1, None, "queued", None),
            lambda: Admission("alpha", True),
            lambda: Verdict(1, True),
            lambda: Suite("alpha", "ab", "a" * 64),
            lambda: Suite("alpha", ("a", "a"), "a" * 64),
            lambda: replace(rig.plan, suites=(rig.suites[0], rig.suites[0])),
            lambda: replace(rig.plan, suites=(rig.suites[0], replace(rig.suites[1], scopes=rig.suites[0].scopes))),
        )
        for index, constructor in enumerate(constructors):
            with self.subTest(index=index), self.assertRaises(InvalidEvidence):
                constructor()


if __name__ == "__main__":
    unittest.main()
