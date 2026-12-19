"""Rust-first dispatch layer with exact pure-Python fallback parity."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from . import fallback
from .worker import call_worker, find_worker_binary


def using_rust_backend() -> bool:
    return find_worker_binary() is not None


def _dispatch(op: str, payload: dict[str, Any], backend: str) -> dict[str, Any] | None:
    if backend == "python":
        return None
    if backend in ("auto", "rust"):
        res = call_worker(op, payload)
        if res is not None:
            return res
        if backend == "rust":
            raise RuntimeError("Rust worker binary 'arg-borrow-worker' is unavailable")
        return None
    raise ValueError(f"Unknown backend {backend!r}; expected 'auto', 'rust', or 'python'.")


def ping_raw(*, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("ping", {}, backend)
    return res if res is not None else fallback.ping()


def compile_argument_dag_raw(
    nodes: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    *,
    current_epoch: int = 0,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_nodes = [dict(n) for n in nodes]
    norm_edges = [dict(e) for e in edges]
    res = _dispatch(
        "compile_argument_dag",
        {"nodes": norm_nodes, "edges": norm_edges, "current_epoch": current_epoch},
        backend,
    )
    return (
        res
        if res is not None
        else fallback.compile_argument_dag(norm_nodes, norm_edges, current_epoch=current_epoch)
    )


def check_precedent_aliasing_raw(
    proposals: Sequence[Mapping[str, Any]],
    ledger: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_props = [dict(p) for p in proposals]
    norm_ledger = [dict(entry) for entry in ledger]
    res = _dispatch(
        "check_precedent_aliasing",
        {"proposals": norm_props, "ledger": norm_ledger},
        backend,
    )
    return res if res is not None else fallback.check_precedent_aliasing(norm_props, norm_ledger)


def evaluate_veto_invariants_raw(
    proposal: Mapping[str, Any],
    invariants: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_prop = dict(proposal)
    norm_inv = [dict(inv) for inv in invariants]
    res = _dispatch(
        "evaluate_veto_invariants",
        {"proposal": norm_prop, "invariants": norm_inv},
        backend,
    )
    return res if res is not None else fallback.evaluate_veto_invariants(norm_prop, norm_inv)


def benchmark_backends(iterations: int = 200) -> dict[str, Any]:
    iters = max(1, min(int(iterations), 5000))
    nodes = [
        {"id": "ax1", "kind": "axiom", "start_epoch": 0, "end_epoch": None},
        {"id": "p1", "kind": "premise", "start_epoch": 0, "end_epoch": 10},
        {"id": "c1", "kind": "claim", "start_epoch": 0, "end_epoch": None},
    ]
    edges = [
        {"from": "ax1", "to": "p1", "borrow": "shared", "epoch": 5},
        {"from": "p1", "to": "c1", "borrow": "shared", "epoch": 5},
    ]
    proposals = [
        {"id": "adr-2", "resource": "db.primary", "mode": "shared", "decision": "postgres"}
    ]
    ledger = [{"id": "adr-1", "resource": "db.primary", "mode": "shared", "decision": "postgres"}]
    proposal = {"id": "adr-2", "rollback_plan": "revert_migration", "blast_radius": 2}
    invariants = [{"id": "v1", "field": "rollback_plan", "op": "required", "severity": "veto"}]

    t0 = time.perf_counter()
    for _ in range(iters):
        fallback.compile_argument_dag(nodes, edges, current_epoch=5)
        fallback.check_precedent_aliasing(proposals, ledger)
        fallback.evaluate_veto_invariants(proposal, invariants)
    py_us = ((time.perf_counter() - t0) / iters) * 1_000_000.0

    rust_avail = using_rust_backend()
    rust_us: float | None = None
    if rust_avail:
        r_iters = min(iters, 100)
        t1 = time.perf_counter()
        for _ in range(r_iters):
            compile_argument_dag_raw(nodes, edges, current_epoch=5, backend="rust")
            check_precedent_aliasing_raw(proposals, ledger, backend="rust")
            evaluate_veto_invariants_raw(proposal, invariants, backend="rust")
        rust_us = ((time.perf_counter() - t1) / r_iters) * 1_000_000.0

    speedup = round(py_us / rust_us, 2) if (rust_us is not None and rust_us > 0) else None
    return {
        "ok": True,
        "iterations": iters,
        "rust_available": rust_avail,
        "rust_forbid_unsafe": True,
        "backend_active": "rust" if rust_avail else "python",
        "python_us_per_call": round(py_us, 2),
        "rust_us_per_call": round(rust_us, 2) if rust_us is not None else None,
        "speedup": speedup,
    }
