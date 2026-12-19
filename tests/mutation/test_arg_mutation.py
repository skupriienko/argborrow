"""Mutation-sensitivity tests ensuring semantic perturbations are caught."""

from __future__ import annotations

from argborrow import (
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
)


def test_mutation_dag_clean_to_mutated_fails() -> None:
    base_nodes = [
        {"id": "ax1", "kind": "axiom", "start_epoch": 0, "end_epoch": None},
        {"id": "p1", "kind": "premise", "start_epoch": 0, "end_epoch": 10},
        {"id": "c1", "kind": "claim", "start_epoch": 0, "end_epoch": None},
    ]
    base_edges = [
        {"from": "ax1", "to": "p1", "borrow": "shared", "epoch": 5},
        {"from": "p1", "to": "c1", "borrow": "shared", "epoch": 5},
    ]
    assert compile_argument_dag(base_nodes, base_edges, current_epoch=5)["ok"] is True

    # Mutate epoch past end_epoch
    assert compile_argument_dag(base_nodes, base_edges, current_epoch=11)["ok"] is False

    # Mutate edge to move + add second borrow
    moved_edges = [
        {"from": "ax1", "to": "p1", "borrow": "shared", "epoch": 5},
        {"from": "p1", "to": "c1", "borrow": "move", "epoch": 5},
        {"from": "p1", "to": "c1", "borrow": "shared", "epoch": 6},
    ]
    res_move = compile_argument_dag(base_nodes, moved_edges, current_epoch=6)
    assert res_move["ok"] is False
    assert any(d["reason"] == "borrow_after_move" for d in res_move["dangling_premises"])


def test_mutation_aliasing_mode_and_decision() -> None:
    ledger = [
        {
            "id": "adr-1",
            "resource": "api.v2",
            "mode": "shared",
            "decision": "rest",
            "status": "accepted",
        }
    ]
    clean = [{"id": "adr-2", "resource": "api.v2", "mode": "shared", "decision": "rest"}]
    assert check_precedent_aliasing(clean, ledger)["ok"] is True

    mut_mode = [{"id": "adr-2", "resource": "api.v2", "mode": "mut", "decision": "rest"}]
    assert check_precedent_aliasing(mut_mode, ledger)["ok"] is False

    mut_dec = [{"id": "adr-2", "resource": "api.v2", "mode": "shared", "decision": "graphql"}]
    assert check_precedent_aliasing(mut_dec, ledger)["ok"] is False


def test_mutation_veto_operators() -> None:
    proposal = {"id": "p1", "env": "prod", "tags": ["sec", "db"], "score": 10}
    invariants = [
        {"id": "i1", "field": "env", "op": "in", "value": ["staging", "prod"], "severity": "veto"},
        {"id": "i2", "field": "tags", "op": "contains", "value": "sec", "severity": "veto"},
        {"id": "i3", "field": "score", "op": "gt", "value": 5, "severity": "veto"},
    ]
    assert evaluate_veto_invariants(proposal, invariants)["ok"] is True

    mutated = {"id": "p1", "env": "dev", "tags": ["db"], "score": 5}
    res = evaluate_veto_invariants(mutated, invariants)
    assert res["vetoed"] is True
    assert res["veto_count"] == 3
