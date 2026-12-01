"""Finite same-input Native confidence comparison; no timing qualification."""

from __future__ import annotations

import argparse
import hashlib
import json
from contextlib import ExitStack
from functools import wraps
from pathlib import Path
from unittest.mock import patch

from riverhog_canonical_json import canonical_json_bytes
from riverhog_client.canonical_production import ProducerAttribution, build_member_journal
from riverhog_protocol import ArtifactMemberIdentityDocument
from riverhog_protocol.collection_production_provenance import collection_production_contract
from riverhog_provenance import BoundedSourceObserver, BytesSource, JournalValidationSession
from riverhog_provenance import iter_journal_frames, validate_journal
from riverhog_provenance._entry_replay import EntryReplay
from riverhog_provenance._journal_prefix import JournalPrefix
from riverhog_provenance._session_checkpoint import ValidationLedger
from riverhog_provenance_contracts import ContractCatalog


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("create", "measure"))
    parser.add_argument("fixture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    counts = {}

    def counted(owner, name):
        original = getattr(owner, name)
        label = owner.__name__ + "." + name
        counts[label] = 0

        @wraps(original)
        def wrapped(*positional, **keywords):
            counts[label] += 1
            return original(*positional, **keywords)

        return patch.object(owner, name, wrapped)

    with ExitStack() as stack:
        for owner, name in (
            (EntryReplay, "advance"),
            (ValidationLedger, "_publish"),
            (JournalValidationSession, "advance"),
            (JournalPrefix, "prepare"),
        ):
            stack.enter_context(counted(owner, name))
        if args.mode == "create":
            content = b"one exact primary source, useful Native batches\x00\xff"
            produced = build_member_journal(
                member=ArtifactMemberIdentityDocument.model_validate(
                    {
                        "artifact_id": "b7" * 32,
                        "bytes": str(len(content)),
                        "sha256": hashlib.sha256(content).hexdigest(),
                    }
                ),
                observation=BoundedSourceObserver().observe(BytesSource(content)),
                delivery_context_id="urn:uuid:ba123103-fd14-4813-b2d9-b83859e36f31",
                attribution=ProducerAttribution(
                    "reference-producer", "reference", "v1", "event-1", "reference",
                    {"purpose": "bounded native confidence"}, "f2" * 32,
                ),
                materialization_hint=("reference.bin",),
            )
            args.fixture.write_bytes(produced.content)
            summary_hash = None
        else:
            with validate_journal(
                args.fixture.read_bytes(), catalog=ContractCatalog((collection_production_contract(),))
            ) as summary:
                summary_hash = hashlib.sha256(canonical_json_bytes(summary.materialize())).hexdigest()
    raw = args.fixture.read_bytes()
    result = {
        "scope": args.mode,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "input_bytes": len(raw),
        "frames": len(tuple(iter_journal_frames((raw,)))),
        "materialized_summary_sha256": summary_hash,
        "counts": counts,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
