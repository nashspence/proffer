"""Check the reference packet's integrity, not Fishhat product acceptance."""

import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parent
ISSUE = "https://github.com/nashspence/fishhat/issues/457"


def read(name):
    return json.loads((ROOT / name).read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


expected = {
    "evidence/original-proposal.pdf": "d27e92525a26210eb639d3d43c30324ef0d69f9fe811046be27ebf5a196e76e3",
    "evidence/original-research-evidence.zip": "14ad5e7e59544b2d1411cf003a1a5c03b622c2b446c6f2d2886ad4708b5dd910",
    "evidence/original-proposed-workloads.json": "08cdc0cbf38869930dd447bb0876495e6decd5cc149d3fe019be7453e0cb61a1",
    "initial-limits.json": "44279cf07bd368d86e8c46b0690b0ef55fd3f1193a8a3de86fd7e0624bfaa2d6",
}
for name, sha256 in expected.items():
    assert digest(ROOT / name) == sha256, name

approved = read("approved-workloads.json")
original = read("evidence/original-proposed-workloads.json")
assert approved["approval"]["recorded_in"] == ISSUE
assert approved["status"] == "NUMBERS_APPROVED_INTEGRATION_AND_ACTIVATION_PENDING"
for field in ("canonical_operations", "large_release_targets", "initial_limits_proposal"):
    assert approved[field] == original[field], field
assert len(approved["canonical_operations"]) == 13
assert len(approved["large_release_targets"]) == 4
assert read("initial-limits.json") == approved["initial_limits_proposal"]

inventory = read("issue-adjustment-map.json")
rows = inventory["issues"]
ids = {row["number"] for row in rows}
assert len(ids) == len(rows) == inventory["open_issue_count"] == 170
assert inventory["full_comments_read"] == 341
assert inventory["current_native_dependency_edges"] == 319
assert sum(row["body_advisory_disposition_required"] for row in rows) == 151
for row in rows:
    assert row["required_actions"] and row["reason"]
    assert len(row["snapshot_body_sha256"]) == 64
for operation in inventory["operations"]:
    assert set(operation["primary"]).issubset(ids)
    if operation["id"].startswith("checkpoint_cas16_"):
        assert operation["qualification"] == [451]

with zipfile.ZipFile(ROOT / "evidence/current-issue-audit.zip") as archive:
    assert archive.testzip() is None
    assert json.loads(archive.read("issue-adjustment-map.json")) == inventory
    audit = json.loads(archive.read("issue-audit-validation.json"))
    assert audit["dependency_cycle_found"] is False
    assert audit["all_issue_actions_and_reasons_present"] is True
    assert audit["initial_pair_has_no_unfinished_native_qualification_prerequisite"] is True
    for name, sha256 in audit["files"].items():
        assert hashlib.sha256(archive.read(name)).hexdigest() == sha256, name
with zipfile.ZipFile(ROOT / "evidence/original-research-evidence.zip") as archive:
    assert archive.testzip() is None

provenance = read("evidence/source-provenance.json")
assert provenance["owning_issue"] == ISSUE
for artifact in provenance["artifacts"]:
    path = ROOT / artifact["path"]
    assert path.stat().st_size == artifact["bytes"], artifact["path"]
    assert digest(path) == artifact["sha256"], artifact["path"]

record = json.loads((ROOT.parents[1] / ".reference/proffer.json").read_text())
assert record["issue"] == ISSUE
for name in record["artifacts"]:
    assert (ROOT.parents[1] / name).is_file(), name
assert ISSUE in (ROOT / "HANDOFF.md").read_text()

print("Reference integrity passed: unchanged approved numbers; original evidence hashes; "
      "13 canonical operations; 4 large targets; 2 initial rows; "
      "170 issue dispositions; 151 advisory dispositions; archive and record consistency.")
print("No Fishhat native performance acceptance is asserted.")
