"""Unit tests for argborrow."""

from __future__ import annotations

from argborrow import (
    ArgumentNode,
    InferenceEdge,
    LedgerRecord,
    PrecedentProposal,
    VetoInvariant,
    audit_decision_bundle,
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
    ping_raw,
    run_doctor,
    using_rust_backend,
    validate_proposal_schema,
)


def test_rust_backend_and_dag_parity() -> None:
    assert using_rust_backend()
    ping_res = ping_raw(backend="rust")
    assert ping_res["pong"] is True
    assert ping_res["forbid_unsafe"] is True

    nodes = [
        ArgumentNode(id="ax1", kind="axiom", start_epoch=0, end_epoch=None).to_dict(),
        ArgumentNode(id="p1", kind="premise", start_epoch=0, end_epoch=10).to_dict(),
        ArgumentNode(id="c1", kind="claim", start_epoch=0, end_epoch=None).to_dict(),
    ]
    edges = [
        InferenceEdge(source="ax1", target="p1", borrow="shared", epoch=5).to_dict(),
        InferenceEdge(source="p1", target="c1", borrow="shared", epoch=5).to_dict(),
    ]
    r_res = compile_argument_dag(nodes, edges, current_epoch=5, backend="rust")
    p_res = compile_argument_dag(nodes, edges, current_epoch=5, backend="python")
    assert r_res == p_res
    assert r_res["ok"] is True
    assert r_res["error_count"] == 0


def test_dag_borrow_checker_errors_parity() -> None:
    nodes = [
        {"id": "ax1", "kind": "axiom", "start_epoch": 0, "end_epoch": None},
        {"id": "p_exp", "kind": "premise", "start_epoch": 1, "end_epoch": 3},
        {"id": "p_moved", "kind": "premise", "start_epoch": 0, "end_epoch": 20, "moved": True},
        {"id": "c_orphan", "kind": "claim", "start_epoch": 0, "end_epoch": None},
        {"id": "c_cyc_a", "kind": "claim", "start_epoch": 0, "end_epoch": None},
        {"id": "c_cyc_b", "kind": "claim", "start_epoch": 0, "end_epoch": None},
    ]
    edges = [
        {"from": "p_exp", "to": "c_cyc_a", "borrow": "mut", "epoch": 5},
        {"from": "p_exp", "to": "c_cyc_b", "borrow": "shared", "epoch": 5},
        {"from": "p_moved", "to": "c_cyc_a", "borrow": "shared", "epoch": 5},
        {"from": "missing_src", "to": "c_cyc_a", "borrow": "shared", "epoch": 5},
        {"from": "c_cyc_a", "to": "c_cyc_b", "borrow": "shared", "epoch": 5},
        {"from": "c_cyc_b", "to": "c_cyc_a", "borrow": "shared", "epoch": 5},
    ]
    r_res = compile_argument_dag(nodes, edges, current_epoch=5, backend="rust")
    p_res = compile_argument_dag(nodes, edges, current_epoch=5, backend="python")
    assert r_res == p_res
    assert r_res["ok"] is False
    assert len(r_res["dangling_premises"]) >= 2
    assert len(r_res["expired_lifetimes"]) >= 1
    assert len(r_res["borrow_conflicts"]) == 1
    assert "c_orphan" in r_res["orphan_claims"]
    assert ["c_cyc_a", "c_cyc_b"] in r_res["cycles"]


def test_precedent_aliasing_and_supersedes_parity() -> None:
    proposals = [
        PrecedentProposal(
            id="adr-10", resource="db.primary", decision="postgres", mode="mut"
        ).to_dict(),
        PrecedentProposal(
            id="adr-11",
            resource="cache.tier",
            decision="redis",
            mode="mut",
            supersedes=("adr-2",),
        ).to_dict(),
    ]
    ledger = [
        LedgerRecord(id="adr-1", resource="db.primary", decision="sqlite", mode="shared").to_dict(),
        LedgerRecord(
            id="adr-2", resource="cache.tier", decision="memcached", mode="shared"
        ).to_dict(),
    ]
    r_res = check_precedent_aliasing(proposals, ledger, backend="rust")
    p_res = check_precedent_aliasing(proposals, ledger, backend="python")
    assert r_res == p_res
    assert r_res["ok"] is False
    assert len(r_res["aliasing_conflicts"]) == 1
    assert len(r_res["contradictions"]) == 1
    assert r_res["aliasing_conflicts"][0]["proposal_id"] == "adr-10"


def test_veto_invariants_and_bundle_parity() -> None:
    proposal = {
        "id": "adr-12",
        "resource": "auth.tokens",
        "decision": "ed25519",
        "mode": "shared",
        "blast_radius": 3,
        "meta": {"owner": "sec-team"},
        "approvers": ["alice", "bob"],
    }
    invariants = [
        VetoInvariant(id="v1", field="meta.owner", op="required", severity="veto").to_dict(),
        VetoInvariant(id="v2", field="blast_radius", op="lte", value=5, severity="veto").to_dict(),
        VetoInvariant(id="v3", field="approvers", op="min_len", value=2, severity="veto").to_dict(),
        VetoInvariant(id="w1", field="rollback_plan", op="required", severity="warn").to_dict(),
    ]
    r_res = evaluate_veto_invariants(proposal, invariants, backend="rust")
    p_res = evaluate_veto_invariants(proposal, invariants, backend="python")
    assert r_res == p_res
    assert r_res["ok"] is True
    assert r_res["vetoed"] is False
    assert r_res["warning_count"] == 1

    assert validate_proposal_schema(proposal)["valid"] is True
    assert validate_proposal_schema({"id": "x"})["valid"] is False
    assert run_doctor()["parity_ok"] is True

    bundle = {
        "nodes": [
            {"id": "ax1", "kind": "axiom"},
            {"id": "c1", "kind": "claim"},
        ],
        "edges": [{"from": "ax1", "to": "c1", "borrow": "shared", "epoch": 1}],
        "current_epoch": 1,
        "proposals": [proposal],
        "ledger": [],
        "proposal": proposal,
        "invariants": invariants,
    }
    assert audit_decision_bundle(bundle, backend="rust") == audit_decision_bundle(
        bundle, backend="python"
    )
