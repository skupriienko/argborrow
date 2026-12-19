"""Runnable quickstart for argborrow: catch ADR borrow conflicts and expired evidence."""

from __future__ import annotations

import json

from argborrow import (
    audit_decision_bundle,
    compile_argument_dag,
    run_doctor,
)


def main() -> None:
    doctor = run_doctor()
    print("Doctor:", json.dumps(doctor, indent=2))

    # 1. Valid ADR DAG: axiom -> premise -> claim within epoch bounds
    valid_nodes = [
        {"id": "ax-sla", "kind": "axiom", "start_epoch": 0, "end_epoch": None},
        {"id": "p-bench", "kind": "premise", "start_epoch": 1, "end_epoch": 200},
        {"id": "c-shard", "kind": "claim", "start_epoch": 1, "end_epoch": None},
    ]
    valid_edges = [
        {"from": "ax-sla", "to": "p-bench", "borrow": "shared", "epoch": 100},
        {"from": "p-bench", "to": "c-shard", "borrow": "shared", "epoch": 100},
    ]
    ok_report = compile_argument_dag(valid_nodes, valid_edges, current_epoch=100)
    print("Valid DAG ok:", ok_report["ok"], "sound:", ok_report["sound"])

    # 2. Broken ADR DAG: double-move of the same premise + expired evidence
    broken_nodes = [
        {"id": "ev-2023", "kind": "evidence", "start_epoch": 0, "end_epoch": 50},
        {"id": "c-a", "kind": "claim", "start_epoch": 0, "end_epoch": None},
        {"id": "c-b", "kind": "claim", "start_epoch": 0, "end_epoch": None},
    ]
    broken_edges = [
        {"from": "ev-2023", "to": "c-a", "borrow": "move", "epoch": 80},
        {"from": "ev-2023", "to": "c-b", "borrow": "move", "epoch": 80},
    ]
    bad_report = compile_argument_dag(broken_nodes, broken_edges, current_epoch=80)
    print("Broken DAG ok:", bad_report["ok"], "expired_lifetimes:", bad_report["expired_lifetimes"])

    # 3. Full bundle audit (DAG + precedent aliasing + veto invariants)
    bundle = {
        "nodes": valid_nodes,
        "edges": valid_edges,
        "current_epoch": 100,
        "proposals": [
            {"id": "adr-42", "resource": "billing-db", "decision": "split-shards", "mode": "mut"}
        ],
        "ledger": [
            {"id": "adr-17", "resource": "billing-db", "decision": "single-writer", "mode": "mut"}
        ],
        "proposal": {
            "id": "adr-42",
            "resource": "billing-db",
            "decision": "split-shards",
            "mode": "mut",
        },
        "invariants": [{"id": "inv-1", "field": "resource", "forbidden": "root-ca"}],
    }
    audit = audit_decision_bundle(bundle)
    print("Bundle audit ok:", audit["ok"])


if __name__ == "__main__":
    main()
