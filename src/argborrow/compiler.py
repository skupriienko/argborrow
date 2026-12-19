"""High-level argument/ADR borrow-checking, precedent aliasing, and veto invariant API."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .rust_core import (
    check_precedent_aliasing_raw,
    compile_argument_dag_raw,
    evaluate_veto_invariants_raw,
    ping_raw,
    using_rust_backend,
)


def compile_argument_dag(
    nodes: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    *,
    current_epoch: int = 0,
    backend: str = "auto",
) -> dict[str, Any]:
    """Compile an argument/ADR DAG using Rust borrow-checker semantics."""
    return compile_argument_dag_raw(nodes, edges, current_epoch=current_epoch, backend=backend)


def check_precedent_aliasing(
    proposals: Sequence[Mapping[str, Any]],
    ledger: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Detect mutable aliasing and contradictions against a historical ADR ledger."""
    return check_precedent_aliasing_raw(proposals, ledger, backend=backend)


def evaluate_veto_invariants(
    proposal: Mapping[str, Any],
    invariants: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Evaluate deterministic rule-veto invariants for a decision proposal."""
    return evaluate_veto_invariants_raw(proposal, invariants, backend=backend)


def validate_proposal_schema(proposal: Mapping[str, Any]) -> dict[str, Any]:
    """Validate minimal structural fields of a decision proposal."""
    required_fields = ("id", "resource", "decision", "mode")
    missing = [f for f in required_fields if not str(proposal.get(f, "")).strip()]
    mode = str(proposal.get("mode", "")).strip().lower()
    valid_mode = mode in {"shared", "mut", "&mut", "exclusive"} if mode else False
    errors: list[str] = []
    if missing:
        errors.append(f"Missing required fields: {', '.join(missing)}")
    if mode and not valid_mode:
        errors.append(f"Unsupported mode {mode!r}; expected 'shared' or 'mut'")
    return {
        "ok": len(errors) == 0,
        "valid": len(errors) == 0,
        "missing_fields": missing,
        "errors": errors,
    }


def audit_decision_bundle(
    bundle: Mapping[str, Any],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Run DAG compilation, precedent aliasing, and veto invariants on a combined bundle."""
    nodes = bundle.get("nodes") or []
    edges = bundle.get("edges") or []
    current_epoch = int(bundle.get("current_epoch", 0))
    proposals = bundle.get("proposals") or []
    ledger = bundle.get("ledger") or []
    proposal = bundle.get("proposal") or {}
    invariants = bundle.get("invariants") or []

    dag_res = compile_argument_dag(nodes, edges, current_epoch=current_epoch, backend=backend)
    alias_res = check_precedent_aliasing(proposals, ledger, backend=backend)
    veto_res = evaluate_veto_invariants(proposal, invariants, backend=backend)

    overall_ok = bool(dag_res["ok"] and alias_res["ok"] and veto_res["ok"])
    return {
        "ok": overall_ok,
        "dag": dag_res,
        "aliasing": alias_res,
        "veto": veto_res,
    }


def run_doctor() -> dict[str, Any]:
    """Verify Rust worker availability and Rust/Python parity."""
    rust_avail = using_rust_backend()
    sample_nodes = [
        {"id": "ax1", "kind": "axiom", "start_epoch": 0, "end_epoch": None},
        {"id": "p1", "kind": "premise", "start_epoch": 0, "end_epoch": 10},
        {"id": "c1", "kind": "claim", "start_epoch": 0, "end_epoch": None},
    ]
    sample_edges = [
        {"from": "ax1", "to": "p1", "borrow": "shared", "epoch": 5},
        {"from": "p1", "to": "c1", "borrow": "shared", "epoch": 5},
    ]
    py_dag = compile_argument_dag(sample_nodes, sample_edges, current_epoch=5, backend="python")
    parity_ok = True
    ping_info = ping_raw(backend="auto")
    if rust_avail:
        rs_dag = compile_argument_dag(sample_nodes, sample_edges, current_epoch=5, backend="rust")
        parity_ok = py_dag == rs_dag
    return {
        "ok": parity_ok,
        "rust_available": rust_avail,
        "forbid_unsafe": bool(ping_info.get("forbid_unsafe", True)),
        "parity_ok": parity_ok,
        "version": str(ping_info.get("version", "1.0.2")),
    }
