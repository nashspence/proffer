"""Pure, confidence-only native campaign assembly; no GitHub or native executor.

Trust boundary: ``history`` must read the complete authenticated native job history
and the current installed-candidate producer, including prior attempts. It must
not be constructed by trusting producer JSON. ``readers`` independently interpret
originals. This module supplies neither adapter and grants no native authority.

Synthetic originals are immutable ``bytes`` so short-read filesystem metadata is
never mistaken for byte custody. Production readers must preserve their own
complete original-custody rules without materializing large archives here.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from typing import Any


class InvalidEvidence(ValueError):
    """The supplied input cannot establish a campaign result."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise InvalidEvidence(reason)


def positive(value: Any) -> bool:
    return type(value) is int and value > 0


def digest(value: Any, length: int = 64) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{" + str(length) + "}", value) is not None


def token(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", value) is not None


def encoded(value: Any) -> bytes:
    # Dataclass fields and explicit arrays own the order. Do not sort a growing
    # inventory at each attempt or scan all attempts once for every suite.
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


@dataclass(frozen=True)
class Artifact:
    id: int
    sha256: str
    bytes: int

    def __post_init__(self) -> None:
        require(positive(self.id) and digest(self.sha256), "invalid artifact identity")
        require(positive(self.bytes), "invalid original extent")


@dataclass(frozen=True)
class Candidate:
    run_id: int
    attempt: int
    job_id: int
    source: str
    artifact: Artifact

    def __post_init__(self) -> None:
        require(all(positive(v) for v in (self.run_id, self.attempt, self.job_id)), "invalid producer")
        require(digest(self.source, 40) and type(self.artifact) is Artifact, "invalid candidate")


@dataclass(frozen=True)
class Suite:
    name: str
    scopes: tuple[str, ...]
    inventory_sha256: str

    def __post_init__(self) -> None:
        require(token(self.name) and digest(self.inventory_sha256), "invalid suite")
        require(type(self.scopes) is tuple and bool(self.scopes), "invalid scope collection")
        require(all(token(s) for s in self.scopes), "invalid scope")
        require(len(set(self.scopes)) == len(self.scopes), "duplicate suite scope")


@dataclass(frozen=True)
class Plan:
    repository: str
    source: str
    tree: str
    conditions_sha256: str
    readers_sha256: str
    candidate: Candidate
    suites: tuple[Suite, ...]
    mode: str  # "stage-a" = one native attempt; "stage-b" = whole-fixture retries.

    def __post_init__(self) -> None:
        require(isinstance(self.repository, str) and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", self.repository) is not None, "invalid repository")
        require(digest(self.source, 40) and digest(self.tree, 40), "invalid source identity")
        require(digest(self.conditions_sha256) and digest(self.readers_sha256), "invalid conditions")
        require(type(self.candidate) is Candidate and self.candidate.source == self.source, "foreign candidate")
        require(type(self.suites) is tuple and bool(self.suites) and all(type(s) is Suite for s in self.suites), "invalid suites")
        require(len({s.name for s in self.suites}) == len(self.suites), "duplicate suite")
        scopes = [scope for suite in self.suites for scope in suite.scopes]
        require(len(set(scopes)) == len(scopes), "overlapping required scope ownership")
        require(self.mode in ("stage-a", "stage-b"), "invalid assembly policy")

    def sha256(self) -> str:
        return hashlib.sha256(encoded(asdict(self))).hexdigest()


@dataclass(frozen=True)
class Job:
    suite: str
    attempt: int
    job_id: int
    started: bool
    instance: str | None
    conclusion: str
    artifact: Artifact | None

    def __post_init__(self) -> None:
        require(token(self.suite) and positive(self.attempt) and positive(self.job_id), "invalid job")
        require(type(self.started) is bool, "invalid started state")
        require(self.conclusion in ("success", "failure", "cancelled", "timed_out", "skipped", "queued", "running"), "invalid job conclusion")
        if self.started:
            require(token(self.instance), "missing fixture instance")
            require(self.conclusion not in ("skipped", "queued"), "inconsistent started job")
        else:
            require(self.instance is None and self.artifact is None, "unstarted job owns an original")
            require(self.conclusion in ("skipped", "cancelled", "queued"), "inconsistent unstarted job")
        require(self.artifact is None or type(self.artifact) is Artifact, "invalid job original")


@dataclass(frozen=True)
class Admission:
    """A trusted scheduling intent recorded before requesting this native job.

    Jobs can appear later than the accepted rerun request. Recording that intent
    prevents an old green job list from satisfying a newly admitted retry.
    """

    suite: str
    attempt: int

    def __post_init__(self) -> None:
        require(token(self.suite) and positive(self.attempt), "invalid native admission")


@dataclass(frozen=True)
class Snapshot:
    """Authenticated complete control-plane input, not a producer assertion.

    ``candidate`` must reflect the currently selected successful upstream build.
    Every native job in the run's history, including unstarted/failed/prior rows,
    must be supplied. The integration adapter must paginate the entire history.
    """

    repository: str
    source: str
    run_id: int
    run_attempt: int
    candidate: Candidate
    jobs: tuple[Job, ...]
    admissions: tuple[Admission, ...]

    def __post_init__(self) -> None:
        require(positive(self.run_id) and positive(self.run_attempt), "invalid run identity")
        require(digest(self.source, 40) and type(self.candidate) is Candidate, "invalid history source")
        require(type(self.jobs) is tuple and all(type(j) is Job for j in self.jobs), "invalid job history")
        require(type(self.admissions) is tuple and all(type(a) is Admission for a in self.admissions), "invalid native admission history")


@dataclass(frozen=True)
class Verdict:
    """Result of independent scope semantics and whole-fixture cleanup readers."""

    semantics: bool
    cleanup: bool

    def __post_init__(self) -> None:
        require(type(self.semantics) is bool and type(self.cleanup) is bool, "invalid reader verdict")


@dataclass(frozen=True)
class Selection:
    suite: str
    attempt: int
    job_id: int
    instance: str | None
    artifact: Artifact | None
    passed: bool


@dataclass(frozen=True)
class Outcome:
    plan_sha256: str
    history_sha256: str
    observed_run_attempt: int
    complete: bool
    selected: tuple[Selection, ...]
    retained: tuple[Selection, ...]
    retained_job_ids: tuple[int, ...]
    unresolved_cleanup: tuple[int, ...]
    unmaterialized_admissions: tuple[Admission, ...]
    missing_suites: tuple[str, ...]
    waiting_suites: tuple[str, ...]
    retry_suites: tuple[str, ...]
    reasons: tuple[str, ...]
    inspected_originals: int
    inspected_bytes: int


Reader = Callable[[Any, Suite, Job], Verdict]


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _finite_number(text: str) -> float:
    import math

    value = float(text)
    require(math.isfinite(value), "nonfinite JSON number")
    return value


def _constant(text: str) -> Any:
    raise InvalidEvidence("nonfinite JSON constant")


def _typed_equal(actual: Any, expected: Any) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _typed_equal(actual[k], v) for k, v in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _typed_equal(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def original_header(plan: Plan, suite: Suite, job: Job, plan_hash: str | None = None) -> dict[str, Any]:
    return {
        "format": "native-campaign-confidence/v1",
        "plan_sha256": plan_hash or plan.sha256(),
        "repository": plan.repository,
        "source": plan.source,
        "tree": plan.tree,
        "candidate": asdict(plan.candidate),
        "suite": suite.name,
        "inventory_sha256": suite.inventory_sha256,
        "scopes": list(suite.scopes),
        "run_id": plan.candidate.run_id,
        "run_attempt": job.attempt,
        "job_id": job.job_id,
        "instance": job.instance,
    }


def assemble(
    plan: Plan,
    *,
    history: Callable[[], Snapshot],
    download: Callable[[Artifact], bytes],
    readers: Mapping[str, Reader],
) -> Outcome:
    """Evaluate one complete native history; never submit work or publish a gate.

    Missing/failed coverage returns an incomplete outcome. Invalid provenance,
    invalid originals, invalid readers, or a changing history raise. A receipt
    describes this observed generation only; a real publisher/consumer must
    recheck generation under its retry-admission rule before treating it current.
    """
    require(type(plan) is Plan, "invalid plan")
    suites = {s.name: s for s in plan.suites}
    require(set(readers) == set(suites) and all(callable(r) for r in readers.values()), "missing or foreign independent reader")
    snapshot = history()
    require(type(snapshot) is Snapshot, "invalid authenticated history")
    require((snapshot.repository, snapshot.source, snapshot.run_id, snapshot.candidate) == (plan.repository, plan.source, plan.candidate.run_id, plan.candidate), "history or upstream candidate changed")
    require(snapshot.run_attempt >= plan.candidate.attempt, "candidate comes from a future attempt")
    plan_hash = plan.sha256()
    admissions: set[tuple[str, int]] = set()
    latest_admitted: dict[str, int] = {}
    for admission in snapshot.admissions:
        require(admission.suite in suites and plan.candidate.attempt <= admission.attempt <= snapshot.run_attempt, "foreign or future admission")
        key = (admission.suite, admission.attempt)
        require(key not in admissions, "duplicate native admission")
        admissions.add(key)
        latest_admitted[admission.suite] = max(admission.attempt, latest_admitted.get(admission.suite, 0))
    latest: dict[str, Job] = {}
    job_ids: set[int] = set()
    attempt_keys: set[tuple[str, int]] = set()
    instances: set[str] = set()
    artifacts: set[int] = {plan.candidate.artifact.id}
    unresolved: list[int] = []
    cleanup_blocked: set[str] = set()
    waiting: set[str] = set()
    passed: dict[int, bool] = {}
    inspected_bytes = 0
    inspected_originals = 0

    for job in snapshot.jobs:
        require(job.suite in suites and job.attempt <= snapshot.run_attempt, "foreign or future job")
        require(job.attempt >= plan.candidate.attempt, "job precedes its candidate")
        key = (job.suite, job.attempt)
        require(key in admissions, "job lacks trusted scheduling admission")
        require(job.job_id not in job_ids and job.job_id != plan.candidate.job_id and key not in attempt_keys, "duplicate native producer")
        job_ids.add(job.job_id)
        attempt_keys.add(key)
        if job.started:
            require(job.instance not in instances, "reused fixture lifetime")
            instances.add(job.instance)
        if job.suite not in latest or job.attempt > latest[job.suite].attempt:
            latest[job.suite] = job
        if job.conclusion in ("queued", "running"):
            waiting.add(job.suite)
        if job.artifact is not None:
            require(job.artifact.id not in artifacts, "reused artifact identity")
            artifacts.add(job.artifact.id)
        if not job.started:
            passed[job.job_id] = False
            continue
        if job.artifact is None:
            unresolved.append(job.job_id)
            cleanup_blocked.add(job.suite)
            passed[job.job_id] = False
            continue

        raw = download(job.artifact)
        require(type(raw) is bytes, "original is not immutable bytes")
        require(len(raw) == job.artifact.bytes and hashlib.sha256(raw).hexdigest() == job.artifact.sha256, "original extent or digest mismatch")
        try:
            record = json.loads(raw, object_pairs_hook=_unique_object, parse_float=_finite_number, parse_constant=_constant)
        except (ValueError, UnicodeError) as exc:
            raise InvalidEvidence("invalid original JSON") from exc
        require(type(record) is dict and set(record) == {"header", "observed"}, "invalid original structure")
        # Type-aware comparison prevents True == 1 joins, without depending on
        # producer JSON key order or sorting a growing collection.
        require(_typed_equal(record["header"], original_header(plan, suites[job.suite], job, plan_hash)), "original provenance or complete scope inventory mismatch")
        verdict = readers[job.suite](record["observed"], suites[job.suite], job)
        require(type(verdict) is Verdict, "independent reader returned no verdict")
        inspected_originals += 1
        inspected_bytes += len(raw)
        passed[job.job_id] = verdict.semantics and verdict.cleanup and job.conclusion == "success"
        if not verdict.cleanup:
            unresolved.append(job.job_id)
            cleanup_blocked.add(job.suite)

    unmaterialized = tuple(a for a in snapshot.admissions if (a.suite, a.attempt) not in attempt_keys)
    waiting.update(a.suite for a in unmaterialized)
    for suite_name, attempt in latest_admitted.items():
        if suite_name not in latest or latest[suite_name].attempt != attempt:
            # The admitted job may not yet be visible through the jobs API.
            # Its predecessor remains retained, but cannot be selected instead.
            waiting.add(suite_name)
            latest.pop(suite_name, None)

    selected = tuple(
        Selection(s.name, latest[s.name].attempt, latest[s.name].job_id, latest[s.name].instance, latest[s.name].artifact, passed[latest[s.name].job_id])
        for s in plan.suites if s.name in latest
    )
    missing = tuple(s.name for s in plan.suites if s.name not in latest)
    reasons: list[str] = []
    if missing:
        reasons.append("missing required suites")
    if waiting:
        reasons.append("native jobs still queued or running")
    if unresolved:
        reasons.append("unresolved prior or current fixture cleanup")
    if any(not s.passed for s in selected):
        reasons.append("latest required fixture did not pass")
    if plan.mode == "stage-a" and len({s.attempt for s in selected}) > 1:
        reasons.append("stage-a forbids mixed native attempts")
    complete = not reasons
    retry = tuple(
        s.name for s in plan.suites
        if not complete and s.name not in cleanup_blocked and s.name not in waiting
        and (plan.mode == "stage-a" or s.name not in latest or not passed[latest[s.name].job_id])
    )
    # Compare complete immutable values, not timestamps, lengths, or cached tags.
    require(history() == snapshot, "control history changed during assembly")
    return Outcome(
        plan_hash, hashlib.sha256(encoded(asdict(snapshot))).hexdigest(),
        snapshot.run_attempt, complete, selected,
        tuple(Selection(j.suite, j.attempt, j.job_id, j.instance, j.artifact, passed[j.job_id]) for j in snapshot.jobs),
        tuple(job.job_id for job in snapshot.jobs), tuple(unresolved), unmaterialized, missing,
        tuple(s.name for s in plan.suites if s.name in waiting), retry,
        tuple(reasons), inspected_originals, inspected_bytes,
    )
