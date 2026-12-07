"""Property-based tests (Hypothesis) verifying Rust/Python parity and invariants."""
from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from arg_borrow_compiler import (
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
)

_NODE_ID = st.sampled_from(["ax1", "p1", "p2", "c1", "c2"])
_KIND = st.sampled_from(["axiom", "premise", "claim", "evidence"])
_BORROW = st.sampled_from(["shared", "mut", "move"])


@given(
    node_specs=st.lists(
        st.tuples(
            _NODE_ID,
            _KIND,
            st.integers(min_value=0, max_value=10),
            st.one_of(st.none(), st.integers(min_value=0, max_value=15)),
            st.booleans(),
            st.booleans(),
        ),
        min_size=1,
        max_size=6,
    ),
    edge_specs=st.lists(
        st.tuples(
            _NODE_ID,
            _NODE_ID,
            _BORROW,
            st.integers(min_value=0, max_value=15),
        ),
        min_size=0,
        max_size=8,
    ),
    current_epoch=st.integers(min_value=0, max_value=15),
)
@settings(max_examples=40, deadline=None)
def test_property_dag_rust_python_parity(
    node_specs: list[tuple[str, str, int, int | None, bool, bool]],
    edge_specs: list[tuple[str, str, str, int]],
    current_epoch: int,
) -> None:
    nodes = [
        {
            "id": nid,
            "kind": kind,
            "start_epoch": start_ep,
            "end_epoch": end_ep,
            "owned": owned,
            "moved": moved,
        }
        for nid, kind, start_ep, end_ep, owned, moved in node_specs
    ]
    edges = [
        {"from": f, "to": t, "borrow": b, "epoch": ep}
        for f, t, b, ep in edge_specs
    ]
    r_res = compile_argument_dag(nodes, edges, current_epoch=current_epoch, backend="rust")
    p_res = compile_argument_dag(nodes, edges, current_epoch=current_epoch, backend="python")
    assert r_res == p_res
    assert r_res["ok"] == (r_res["error_count"] == 0)


@given(
    proposals=st.lists(
        st.fixed_dictionaries(
            {
                "id": st.sampled_from(["p1", "p2", "p3"]),
                "resource": st.sampled_from(["db", "auth", "cache"]),
                "mode": st.sampled_from(["shared", "mut"]),
                "decision": st.sampled_from(["a", "b"]),
            }
        ),
        min_size=0,
        max_size=4,
    ),
    ledger=st.lists(
        st.fixed_dictionaries(
            {
                "id": st.sampled_from(["l1", "l2"]),
                "resource": st.sampled_from(["db", "auth", "cache"]),
                "mode": st.sampled_from(["shared", "mut"]),
                "decision": st.sampled_from(["a", "b"]),
                "status": st.sampled_from(["accepted", "deprecated"]),
            }
        ),
        min_size=0,
        max_size=4,
    ),
)
@settings(max_examples=40, deadline=None)
def test_property_aliasing_rust_python_parity(
    proposals: list[dict[str, str]],
    ledger: list[dict[str, str]],
) -> None:
    r_res = check_precedent_aliasing(proposals, ledger, backend="rust")
    p_res = check_precedent_aliasing(proposals, ledger, backend="python")
    assert r_res == p_res
    assert r_res["ok"] == (r_res["conflict_count"] == 0)


@given(
    blast=st.integers(min_value=0, max_value=20),
    limit=st.integers(min_value=0, max_value=20),
)
@settings(max_examples=30, deadline=None)
def test_property_veto_rust_python_parity(blast: int, limit: int) -> None:
    proposal = {"id": "prop-1", "blast_radius": blast}
    invariants = [{"id": "v1", "field": "blast_radius", "op": "lte", "value": limit, "severity": "veto"}]
    r_res = evaluate_veto_invariants(proposal, invariants, backend="rust")
    p_res = evaluate_veto_invariants(proposal, invariants, backend="python")
    assert r_res == p_res
    assert r_res["vetoed"] is (blast > limit)
