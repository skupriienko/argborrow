"""Fuzz-style adversarial input tests for Rust/Python parity and robustness."""
from __future__ import annotations

import io
import json
import random

from arg_borrow_compiler import (
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
)
from arg_borrow_compiler.mcp_server import MAX_STDIN_LINE_BYTES, run_stdio_server


def test_fuzz_random_dags_and_aliasing() -> None:
    rng = random.Random(20260728)
    kinds = ["axiom", "premise", "claim", "evidence", ""]
    borrows = ["shared", "&", "mut", "&mut", "move", "unknown"]
    ids = ["n0", "n1", "n2", "n3", "n4", "missing"]

    for _ in range(50):
        nodes = [
            {
                "id": f"n{i}",
                "kind": rng.choice(kinds),
                "start_epoch": rng.randint(-2, 5),
                "end_epoch": rng.choice([None, rng.randint(-1, 10)]),
                "owned": rng.choice([True, False]),
                "moved": rng.choice([True, False]),
            }
            for i in range(5)
        ]
        edges = [
            {
                "from": rng.choice(ids),
                "to": rng.choice(ids),
                "borrow": rng.choice(borrows),
                "epoch": rng.randint(-2, 12),
            }
            for _ in range(rng.randint(0, 10))
        ]
        ep = rng.randint(0, 10)
        assert compile_argument_dag(nodes, edges, current_epoch=ep, backend="rust") == compile_argument_dag(
            nodes, edges, current_epoch=ep, backend="python"
        )

    for _ in range(30):
        props = [
            {
                "id": f"p{i}",
                "resource": rng.choice(["r1", "r2"]),
                "mode": rng.choice(["shared", "mut", "exclusive"]),
                "decision": rng.choice(["d1", "d2"]),
                "supersedes": [rng.choice(["l0", "l1", "none"])],
            }
            for i in range(rng.randint(0, 4))
        ]
        ledger = [
            {
                "id": f"l{i}",
                "resource": rng.choice(["r1", "r2"]),
                "mode": rng.choice(["shared", "mut"]),
                "decision": rng.choice(["d1", "d2"]),
                "status": rng.choice(["accepted", "superseded", "deprecated"]),
            }
            for i in range(rng.randint(0, 4))
        ]
        assert check_precedent_aliasing(props, ledger, backend="rust") == check_precedent_aliasing(
            props, ledger, backend="python"
        )


def test_fuzz_veto_edge_types_and_mcp_oversize_guard() -> None:
    proposal = {"a": {"b": 1}, "flag": True, "num": 1, "text": "hello-world"}
    invariants = [
        {"id": "1", "field": "a.b", "op": "eq", "value": 1, "severity": "veto"},
        {"id": "2", "field": "flag", "op": "eq", "value": 1, "severity": "veto"},
        {"id": "3", "field": "num", "op": "ne", "value": True, "severity": "veto"},
        {"id": "4", "field": "text", "op": "max_len", "value": 20, "severity": "veto"},
        {"id": "5", "field": "missing", "op": "not_in", "value": ["x"], "severity": "veto"},
    ]
    r_res = evaluate_veto_invariants(proposal, invariants, backend="rust")
    p_res = evaluate_veto_invariants(proposal, invariants, backend="python")
    assert r_res == p_res
    assert r_res["veto_count"] == 1  # flag == 1 fails because True != 1 in strict JSON typing

    oversized = "x" * (MAX_STDIN_LINE_BYTES + 16) + "\n"
    out = io.StringIO()
    run_stdio_server(io.StringIO(oversized), out)
    resp = json.loads(out.getvalue().strip())
    assert resp["error"]["code"] == -32600
