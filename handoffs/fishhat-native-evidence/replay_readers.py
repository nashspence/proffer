"""Replay unchanged historical observation readers on rehydrated original data.

This runs data readers, never native actors. The evidence is from one pinned old
run and cannot qualify the current source, a new lifetime, or the later journal
writer cases. The compatibility path intentionally materializes one partition's
original strings because the unchanged readers consume strings. Its memory use
is not the bounded-memory claim made for streamed representation verification.
"""

from __future__ import annotations

import argparse
import base64
import gc
import hashlib
import importlib
import json
import os
import platform
import resource
import subprocess
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from evidence_bundle import BundleReader, OriginalRef, canonical, require
from replay_original import fingerprint


SOURCE = "c1c42b7cb47c7ea2ed767808ea0075ba3b3d9a67"
ARCHIVE_SHA256 = "885eda2c1eca4f78b4b7fbc2f336ab80b09c18cabc10a133345a4a14278cf225"
DOMAINS = ("process-scope", "writer-fence", "inspection", "checkpoint", "entrypoint", "remainder")
SEMANTIC_DOMAINS = {"inspection", "checkpoint", "entrypoint"}
BINDING = {
    "source": SOURCE,
    "archive_sha256": ARCHIVE_SHA256,
    "run_id": "47604559092",
    "attempt": 1,
    "profile": "historical-report-representation-only",
    "fixture": "one-existing-report-no-new-native-lifetime",
}


def file_identity(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"bytes": path.stat().st_size, "sha256": checksum}


def software() -> dict[str, str]:
    return {
        name: file_identity(Path(__file__).with_name(name))["sha256"]
        for name in ("replay_readers.py", "replay_original.py", "evidence_bundle.py")
    }


def source_checkout(root: Path) -> tuple[list[str], dict[str, Any]]:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=root)
    require(git("rev-parse", "HEAD").decode().strip() == SOURCE, "foreign historical source")
    require(not git("status", "--porcelain", "--untracked-files=all"), "dirty historical source")
    names = sorted(os.fsdecode(name) for name in git("ls-files", "-z").split(b"\0") if name)
    return names, snapshot(root, names)


def snapshot(root: Path, names: list[str]) -> dict[str, Any]:
    rows = {}
    for name in names:
        path = root / name
        if path.is_symlink():
            rows[name] = {"symlink": os.readlink(path)}
        else:
            rows[name] = file_identity(path) | {"mode": path.stat().st_mode}
    return {"files": len(rows), "sha256": hashlib.sha256(canonical(rows)).hexdigest()}


def install_historical_imports(root: Path, tracked: list[str]) -> None:
    """Override editable current-checkout paths before importing Fishhat modules."""
    require(
        not any(name == "scripts" or name.startswith(("scripts.", "fishhat")) for name in sys.modules),
        "historical modules were imported before path selection",
    )
    roots = [root]
    for name in tracked:
        if name.endswith("pyproject.toml"):
            source = (root / name).parent / "src"
            if source.is_dir():
                roots.append(source)
    sys.path[:0] = [str(path) for path in roots]
    sys.dont_write_bytecode = True
    importlib.invalidate_caches()


def imported_sources(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for name, module in list(sys.modules.items()):
        if module is None:
            continue
        selected = name == "scripts" or name.startswith(("scripts.", "fishhat"))
        location = getattr(module, "__file__", None)
        if location:
            path = Path(location).resolve()
            inside = path.is_relative_to(root)
            require(not selected or inside, "current or foreign Fishhat import: " + name)
            if inside and path.is_file():
                found[str(path.relative_to(root))] = file_identity(path)["sha256"]
        elif selected:
            paths = list(getattr(module, "__path__", []))
            require(paths and all(Path(path).resolve().is_relative_to(root) for path in paths), "foreign namespace: " + name)
    return dict(sorted(found.items()))


def deny_actor_operations() -> list[str]:
    attempts: list[str] = []
    forbidden = {
        "subprocess.Popen", "os.system", "os.fork", "os.forkpty", "os.posix_spawn",
        "os.exec", "socket.connect", "socket.connect_ex", "socket.bind",
    }
    def audit(event: str, args: Any) -> None:
        if event in forbidden:
            attempts.append(event)
            raise RuntimeError("offline replay forbids actor or network operation: " + event)
    sys.addaudithook(audit)
    return attempts


def hydrate(value: Any, reader: BundleReader) -> Any:
    if isinstance(value, OriginalRef):
        return reader.read_text(value)
    if isinstance(value, dict):
        for key in value:
            value[key] = hydrate(value[key], reader)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            value[index] = hydrate(child, reader)
    return value


def metrics(started: float, cpu: float) -> dict[str, Any]:
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return {
        "elapsed_seconds": time.monotonic() - started,
        "cpu_seconds": time.process_time() - cpu,
        "maxrss_bytes": usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        "maxrss_scope": "current-process-lifetime-high-water-not-phase-delta-excludes-children",
    }


def record_value(reader: BundleReader, domain: str) -> dict[str, Any]:
    row = reader.record(domain)
    require(set(row) == {"value"} and isinstance(row["value"], dict), "partition record shape")
    return row["value"]


def entrypoint_context(value: dict[str, Any], reader: BundleReader, identity: Any) -> dict[str, Any]:
    """Recover only fields consumed by the unchanged readers, with explicit joins."""
    checkpoint = record_value(reader, "checkpoint")["configuration"]
    original_guest = record_value(reader, "remainder")["guest"]
    observed = original_guest["identity"]
    before_reboot = original_guest["reboot"]["before_identity"]
    after_reboot = original_guest["reboot"]["after_identity"]
    configuration = value["inputs"]["configuration"]
    original = value["original_observation"]
    require(
        original["enrollment"] == checkpoint["enrollment"] == observed["enrollment"]
        == configuration["enrollment"] == before_reboot["enrollment"] == after_reboot["enrollment"],
        "entrypoint context does not join the same original guest",
    )
    require(
        original["boot_id"] == configuration["boot_id"] == before_reboot["boot_id"]
        and checkpoint["boot_id"] == observed["boot_id"] == after_reboot["boot_id"]
        and before_reboot["boot_id"] != after_reboot["boot_id"],
        "entrypoint and checkpoint phases do not join their original boot identities",
    )
    require(before_reboot["accounts"] == after_reboot["accounts"] == observed["accounts"], "account identities changed across recorded reboot")
    peer = checkpoint["peer_account"]
    require(
        observed["accounts"][peer] == {"uid": checkpoint["peer_uid"], "gid": checkpoint["peer_gid"]},
        "recorded peer identity changed",
    )
    return {
        **{key: checkpoint[key] for key in ("enrollment", "boot_id", "peer_account", "peer_uid", "peer_gid")},
        "boot_id": before_reboot["boot_id"],
        "identity_owner": identity.fixture_owner(checkpoint["enrollment"]),
        "identity_trace_filter": identity.TRACE_FILTER,
        "inputs": value["inputs"],
    }


def restore_renderer_order(inputs: dict[str, Any], inspection: Any) -> dict[str, Any]:
    """Restore source-defined mapping order for historical repr-based renderers.

    The original enrollment report itself used sorted JSON object keys. Two
    unchanged renderers use dict repr, so their original in-memory key order
    must be reconstructed from the pinned producer source. Values are unchanged,
    and every regenerated program must match the complete retained source bytes.
    """
    before = canonical(inputs)
    context = inputs["context"]
    scope_order = ("root", "boot_id", "launcher", "launcher_sha256", "contact_seconds", "uid", "gid")
    require(set(context["process_scope"]) == set(scope_order), "scope binding fields changed")
    context["process_scope"] = {key: context["process_scope"][key] for key in scope_order}
    fence_order = (
        "endpoint", "authority", "journal", "tool", "owner_id", "epoch", "journal_id",
        "uid", "gid", "contact_timeout_seconds", "fence", "boot_id", "scope",
    )
    for name, binding in context["writer_fence_contexts"].items():
        require(set(binding) == set(fence_order), "fence binding fields changed")
        context["writer_fence_contexts"][name] = {key: binding[key] for key in fence_order}
    require(canonical(inputs) == before, "source-order reconstruction changed a value")
    library = Path(context["library"])
    scope_raw = base64.b64decode(inputs["programs"]["scope-custodian"]["base64"], validate=True)
    require(
        scope_raw == inspection.custodian_program(library, context["process_scope"]),
        "reconstructed custodian program differs from original bytes",
    )
    hashes = {"scope-custodian": hashlib.sha256(scope_raw).hexdigest()}
    for name, binding in context["writer_fence_contexts"].items():
        raw = base64.b64decode(inputs["programs"]["writer-fence-" + name]["base64"], validate=True)
        require(raw == inspection.writer_fence_program(library, binding), "reconstructed fence program differs from original bytes")
        hashes["writer-fence-" + name] = hashlib.sha256(raw).hexdigest()
    return {
        "reason": "original sorted JSON loses dict insertion order consumed by two repr-based historical renderers",
        "all_keys_and_values_unchanged": True,
        "complete_original_program_bytes_matched": hashes,
        "source": "scripts/native_linux_owner_checkpoint_inspection.py:fixture_context and _prepare_inputs",
    }


def checked_call(function: Any, value: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Replay one unchanged reader, including one cheap refusal control."""
    selected = value["scope"]
    value["scope"] = "foreign-replay-control"
    try:
        try:
            function(value, context)
        except Exception as error:
            refusal = {"type": type(error).__name__, "message": str(error)}
        else:
            raise ValueError("unchanged reader did not reject foreign scope")
    finally:
        value["scope"] = selected
    started, cpu = time.monotonic(), time.process_time()
    require(function(value, context) is None, "reader returned an unexpected result")
    return {
        "function": function.__module__ + "." + function.__name__,
        "result": "passed",
        "foreign_scope_control": {"result": "rejected", **refusal},
        "measurement": metrics(started, cpu),
    }


def replay(args: argparse.Namespace) -> dict[str, Any]:
    started, cpu = time.monotonic(), time.process_time()
    environment_platform = platform.platform()
    initial_software = software()
    metadata_path = args.directory / "pack.json"
    pack_identity = file_identity(metadata_path)
    pack = json.loads(metadata_path.read_bytes())
    require(pack["binding"] == BINDING and tuple(pack["domains"]) == DOMAINS, "foreign historical pack")
    require(pack["source_commit"] == SOURCE and pack["source_artifact_id"] == "15971374275", "foreign original provenance")
    require(pack["source_archive"] == {"bytes": 145643179, "sha256": ARCHIVE_SHA256}, "foreign source archive")
    require(
        pack["software_sha256"] == {name: initial_software[name] for name in ("evidence_bundle.py", "replay_original.py")},
        "producer and replay software differ; use a freshly packed matching cohort",
    )
    root = args.source.resolve()
    names, original_source = source_checkout(root)
    install_historical_imports(root, names)
    attempts = deny_actor_operations()
    entrypoint = importlib.import_module("scripts.native_linux_owner_entrypoint")
    checkpoint = importlib.import_module("scripts.native_checkpoint_observation")
    inspection = importlib.import_module("scripts.native_checkpoint_inspection_observation")
    identity = importlib.import_module("scripts.native_linux_owner_identity")
    imported_sources(root)
    domains: dict[str, Any] = {}
    fingerprints: dict[str, str] = {}
    admission_started = time.monotonic()
    with BundleReader(
        args.directory / "originals.bundle.zip",
        expected_binding=BINDING,
        expected_domains=DOMAINS,
        expected_sha256=pack["bundle"]["sha256"],
        expected_bytes=pack["bundle"]["bytes"],
    ) as reader:
        admission = time.monotonic() - admission_started

        def domain_reader(domain: str):
            def check(record: dict[str, Any], data: BundleReader) -> None:
                require(set(record) == {"value"}, "partition shape")
                fingerprints[domain] = fingerprint(record["value"], data)
                require(fingerprints[domain] == pack["typed_value_sha256"][domain], "original values changed")
                if domain not in SEMANTIC_DOMAINS:
                    return
                print("Replaying unchanged historical reader: " + domain, file=sys.stderr, flush=True)
                phase_started, phase_cpu = time.monotonic(), time.process_time()
                value = hydrate(record["value"], data)
                require(value["status"] == "passed", "historical producer did not pass this scope")
                if domain == "inspection":
                    observation = value["original_observation"]
                    require(observation["process_scope"] is None and observation["writer_fence"] is None, "partition cut changed")
                    observation["process_scope"] = hydrate(record_value(data, "process-scope"), data)
                    observation["writer_fence"] = hydrate(record_value(data, "writer-fence"), data)
                    # The original producer sent a projection to the guest,
                    # retained the complete inputs separately, and called its
                    # reader with c | {"inputs": inputs}. Reproduce that join.
                    inputs = value["inputs"]
                    projected = {
                        key: inputs[key]
                        for key in ("context", "input_members", "runtime_executable_sha256", "bindings")
                    } | {
                        "programs": {
                            name: {key: row[key] for key in ("path", "sha256")}
                            for name, row in inputs["programs"].items()
                        }
                    }
                    require(value["configuration"]["inputs"] == projected, "recorded inspection input projection differs")
                    order_reconstruction = restore_renderer_order(inputs, inspection)
                    context = value["configuration"] | {"inputs": inputs}
                    checked = checked_call(inspection.verify_observation, observation, context)
                    checked["renderer_context_reconstruction"] = order_reconstruction
                    checked["included_unchanged_subreaders"] = [
                        "scripts.native_checkpoint_publication_observation.verify_publication",
                        "scripts.native_process_scope_observation.verify_process_scope",
                        "scripts.native_writer_fence_observation.verify_writer_fence",
                    ]
                    context_kind = "retained-configuration-plus-complete-inputs-as-original-call-with-process-and-fence-partitions-reattached"
                elif domain == "checkpoint":
                    original_identity = record_value(data, "remainder")["guest"]["identity"]
                    require(
                        all(original_identity[key] == value["configuration"][key] for key in ("enrollment", "boot_id")),
                        "checkpoint context does not join its recorded original guest",
                    )
                    # Original qualify_checkpoint passes the account inventory
                    # in addition to the retained configuration and inputs.
                    context = value["configuration"] | {
                        "inputs": value["inputs"],
                        "accounts": original_identity["accounts"],
                    }
                    checked = checked_call(checkpoint.verify_observation, value["original_observation"], context)
                    context_kind = "retained-configuration-plus-complete-inputs-and-same-boot-recorded-account-inventory-as-original-call"
                else:
                    context = entrypoint_context(value, data, identity)
                    checked = checked_call(entrypoint.verify_observation, value["original_observation"], context)
                    identity_started, identity_cpu = time.monotonic(), time.process_time()
                    require(identity.verify_observation(value["original_observation"], context) is None, "identity reader returned an unexpected result")
                    checked["paired_identity_reader"] = {
                        "function": "scripts.native_linux_owner_identity.verify_observation",
                        "result": "passed",
                        "measurement": metrics(identity_started, identity_cpu),
                    }
                    context_kind = "reconstructed-consumed-fields-from-same-guest-originals-and-pinned-source-constants"
                domains[domain] = {
                    "historical_producer_status": value["status"],
                    "context": context_kind,
                    "reader": checked,
                    "hydrate_and_read_measurement": metrics(phase_started, phase_cpu),
                }
                del value, context
                gc.collect()
            return check

        def common(record: dict[str, Any], _: BundleReader) -> None:
            require(canonical(record) == canonical(pack["common"]), "representation completion changed")
            require(record["no_native_acceptance"] is True, "representation record claims native acceptance")

        representation = reader.verify_with(
            producer_returncode=0,
            readers={domain: domain_reader(domain) for domain in DOMAINS},
            common_reader=common,
        )
    imports = imported_sources(root)
    require(snapshot(root, names) == original_source, "historical source changed during replay")
    require(software() == initial_software, "replay software changed")
    require(file_identity(metadata_path) == pack_identity, "pack metadata changed")
    require(not attempts, "offline replay attempted an actor or network operation")
    require(set(domains) == SEMANTIC_DOMAINS, "required unchanged readers missing")
    return {
        "scope": "offline-unchanged-historical-observation-readers-only",
        "native_qualified": False,
        "fresh_native_actors_executed": False,
        "source_commit": SOURCE,
        "source_run": "47604559092",
        "source_artifact_id": "15971374275",
        "source_archive": pack["source_archive"],
        "bundle": pack["bundle"],
        "pack_metadata": pack_identity,
        "software_sha256": initial_software,
        "historical_source_snapshot_before_and_after": original_source,
        "historical_imported_files_sha256": imports,
        "python": sys.version,
        "platform": environment_platform,
        "all_partition_fingerprints_match": fingerprints == pack["typed_value_sha256"],
        "all_three_unchanged_observation_readers_passed": True,
        "domains": domains,
        "representation_verdict": representation,
        "bundle_admission_seconds": admission,
        "total_measurement": metrics(started, cpu),
        "blocked_operation_attempts": attempts,
        "limitations": [
            "These are unchanged source-level data readers applied to historical originals, not fresh native observations or a complete independent acceptance campaign.",
            "The old accepted source predates the 71 journal-writer cases; those cases are absent and are not qualified by this replay.",
            "Entrypoint did not retain its complete original reader configuration; consumed fields are reconstructed and joined from same-guest originals and pinned source constants.",
            "Two historical inspection renderers embed Python dict repr; their source-defined insertion order is reconstructed after the original sorted JSON serialization, with unchanged values and exact retained-program byte comparisons.",
            "Unchanged legacy readers require materialized original strings. This semantic compatibility replay makes no bounded-memory claim.",
            "Recorded cleanup is checked as historical data; no current actor, resource absence, authority or continuous custody is established.",
            "The historical producer recorded passed scopes; this run reproduces those reader outcomes from the new representation, without a second monolithic-original reader run.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = replay(args)
    except Exception as error:
        result = {
            "scope": "offline-unchanged-historical-observation-readers-only",
            "native_qualified": False,
            "all_three_unchanged_observation_readers_passed": False,
            "error": {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()},
            "software_sha256": software(),
        }
        exit_status = 1
    else:
        exit_status = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical(result) + b"\n")
    print(json.dumps({
        "output": str(args.output),
        "all_three_unchanged_observation_readers_passed": result["all_three_unchanged_observation_readers_passed"],
        "error": result.get("error"),
    }, sort_keys=True), flush=True)
    return exit_status


if __name__ == "__main__":
    raise SystemExit(main())
