"""Pure-Python fallback implementation with exact Rust parity for argborrow."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Mapping, Sequence
from typing import Any

VERSION = "1.0.2"


def ping() -> dict[str, Any]:
    return {
        "pong": True,
        "forbid_unsafe": True,
        "version": VERSION,
    }


def _norm_borrow(raw: Any) -> str:
    val = str(raw if raw is not None else "shared").strip().lower()
    if val in {"mut", "&mut"}:
        return "mut"
    if val == "move":
        return "move"
    return "shared"


def _norm_mode(raw: Any) -> str:
    val = str(raw if raw is not None else "shared").strip().lower()
    if val in {"mut", "&mut", "exclusive"}:
        return "mut"
    return "shared"


def _as_int(val: Any, default: int = 0) -> int:
    if isinstance(val, bool) or val is None:
        return default
    if isinstance(val, int):
        return val
    if isinstance(val, float) and math.isfinite(val) and val.is_integer():
        return int(val)
    return default


def _as_opt_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float) and math.isfinite(val) and val.is_integer():
        return int(val)
    return None


def compile_argument_dag(
    nodes: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    current_epoch: int = 0,
) -> dict[str, Any]:
    cur_epoch = _as_int(current_epoch, 0)
    node_map: dict[str, dict[str, Any]] = {}
    for item in nodes:
        nid = str(item.get("id", "")).strip()
        if not nid:
            continue
        kind_raw = str(item.get("kind", "premise") or "premise").strip().lower()
        kind = kind_raw if kind_raw else "premise"
        start_epoch = _as_int(item.get("start_epoch"), 0)
        end_epoch = _as_opt_int(item.get("end_epoch"))
        owned_raw = item.get("owned")
        owned = owned_raw if isinstance(owned_raw, bool) else True
        moved_raw = item.get("moved")
        moved = moved_raw if isinstance(moved_raw, bool) else False
        node_map[nid] = {
            "kind": kind,
            "start_epoch": start_epoch,
            "end_epoch": end_epoch,
            "owned": owned,
            "moved": moved,
        }

    norm_edges: list[dict[str, Any]] = []
    for item in edges:
        frm = str(item.get("from", "")).strip()
        to = str(item.get("to", "")).strip()
        borrow = _norm_borrow(item.get("borrow"))
        ep = _as_int(item.get("epoch"), cur_epoch) if item.get("epoch") is not None else cur_epoch
        norm_edges.append({"from": frm, "to": to, "borrow": borrow, "epoch": ep})

    dangling_items: list[tuple[str, str, str]] = []
    expired_items: list[tuple[str, str, str, int, int, int]] = []
    outgoing_from: set[str] = set()

    for nid, node in node_map.items():
        end_ep = node["end_epoch"]
        if end_ep is not None and node["start_epoch"] > end_ep:
            expired_items.append(
                (nid, "", "start_epoch_exceeds_end_epoch", node["start_epoch"], end_ep, cur_epoch)
            )

    edges_by_from: dict[str, list[dict[str, Any]]] = {}
    borrow_counts: dict[tuple[str, int], list[int]] = {}

    for edge in norm_edges:
        frm = edge["from"]
        to = edge["to"]
        ep = edge["epoch"]
        borrow = edge["borrow"]
        if frm not in node_map:
            dangling_items.append((frm, to, "missing_source_node"))
        if to not in node_map:
            dangling_items.append((frm, to, "missing_target_node"))
        if frm in node_map:
            src = node_map[frm]
            outgoing_from.add(frm)
            if not src["owned"] or src["moved"]:
                dangling_items.append((frm, to, "use_after_move_or_unowned"))
            if ep < src["start_epoch"]:
                end_sentinel = src["end_epoch"] if src["end_epoch"] is not None else (1 << 62)
                expired_items.append(
                    (
                        frm,
                        f"{frm}->{to}",
                        "borrowed_before_start_epoch",
                        src["start_epoch"],
                        end_sentinel,
                        ep,
                    )
                )
            if src["end_epoch"] is not None and ep > src["end_epoch"]:
                expired_items.append(
                    (
                        frm,
                        f"{frm}->{to}",
                        "expired_evidence_lifetime",
                        src["start_epoch"],
                        src["end_epoch"],
                        ep,
                    )
                )
            edges_by_from.setdefault(frm, []).append(edge)
            if borrow == "mut":
                counts = borrow_counts.setdefault((frm, ep), [0, 0])
                counts[0] += 1
            elif borrow == "shared":
                counts = borrow_counts.setdefault((frm, ep), [0, 0])
                counts[1] += 1

    for frm, elist in edges_by_from.items():
        elist_sorted = sorted(elist, key=lambda e: (e["epoch"], e["to"]))
        move_indices = [i for i, e in enumerate(elist_sorted) if e["borrow"] == "move"]
        if move_indices:
            first_idx = move_indices[0]
            first_ep = elist_sorted[first_idx]["epoch"]
            for idx, e in enumerate(elist_sorted):
                if idx == first_idx:
                    continue
                if e["borrow"] == "move":
                    dangling_items.append((frm, e["to"], "double_move"))
                elif e["epoch"] >= first_ep:
                    dangling_items.append((frm, e["to"], "borrow_after_move"))

    for nid, node in node_map.items():
        if node["kind"] != "axiom" and nid in outgoing_from:
            end_ep = node["end_epoch"]
            if end_ep is not None and cur_epoch > end_ep:
                expired_items.append(
                    (
                        nid,
                        "",
                        "stale_premise_at_current_epoch",
                        node["start_epoch"],
                        end_ep,
                        cur_epoch,
                    )
                )

    borrow_conflicts_vec: list[tuple[str, int, int, int]] = []
    for (nid, ep), (mc, sc) in borrow_counts.items():
        if mc > 1 or (mc >= 1 and sc >= 1):
            borrow_conflicts_vec.append((nid, ep, mc, sc))

    adj: dict[str, set[str]] = {nid: set() for nid in node_map}
    for edge in norm_edges:
        if edge["from"] in node_map and edge["to"] in node_map:
            adj[edge["from"]].add(edge["to"])

    reachable: set[str] = set()
    queue: deque[str] = deque()
    for nid, node in sorted(node_map.items()):
        if node["kind"] == "axiom":
            reachable.add(nid)
            queue.append(nid)
    while queue:
        curr = queue.popleft()
        for nxt in sorted(adj.get(curr, set())):
            if nxt not in reachable:
                reachable.add(nxt)
                queue.append(nxt)

    orphan_claims = sorted(
        nid for nid, node in node_map.items() if node["kind"] == "claim" and nid not in reachable
    )

    color: dict[str, int] = {}
    stack: list[str] = []
    cycle_set: set[tuple[str, ...]] = set()

    def dfs_cycles(u: str) -> None:
        color[u] = 1
        stack.append(u)
        for v in sorted(adj.get(u, set())):
            c = color.get(v, 0)
            if c == 0:
                dfs_cycles(v)
            elif c == 1 and v in stack:
                pos = stack.index(v)
                raw_cyc = stack[pos:]
                if raw_cyc:
                    min_val = min(raw_cyc)
                    min_pos = raw_cyc.index(min_val)
                    norm = tuple(raw_cyc[min_pos:] + raw_cyc[:min_pos])
                    cycle_set.add(norm)
        stack.pop()
        color[u] = 2

    for nid in sorted(node_map):
        if color.get(nid, 0) == 0:
            dfs_cycles(nid)

    dangling_items.sort()
    expired_items.sort(key=lambda x: (x[0], 0 if x[1] == "" else 1, x[1], x[2], x[3], x[4], x[5]))
    borrow_conflicts_vec.sort()

    dangling_json = [{"from": f, "to": t, "reason": r} for (f, t, r) in dangling_items]
    expired_json = [
        {
            "node": n,
            "edge": e if e != "" else None,
            "reason": r,
            "start_epoch": s,
            "end_epoch": None if end_v == (1 << 62) else end_v,
            "epoch": ep,
        }
        for (n, e, r, s, end_v, ep) in expired_items
    ]
    borrow_json = [
        {
            "node": n,
            "epoch": ep,
            "mut_count": mc,
            "shared_count": sc,
            "reason": "mutable_aliasing_conflict",
        }
        for (n, ep, mc, sc) in borrow_conflicts_vec
    ]
    cycles_json = [list(cyc) for cyc in sorted(cycle_set)]

    error_count = (
        len(dangling_json)
        + len(expired_json)
        + len(orphan_claims)
        + len(cycles_json)
        + len(borrow_json)
    )
    ok = error_count == 0

    return {
        "ok": ok,
        "sound": ok,
        "current_epoch": cur_epoch,
        "node_count": len(node_map),
        "edge_count": len(norm_edges),
        "dangling_premises": dangling_json,
        "expired_lifetimes": expired_json,
        "orphan_claims": orphan_claims,
        "cycles": cycles_json,
        "borrow_conflicts": borrow_json,
        "error_count": error_count,
    }


def check_precedent_aliasing(
    proposals: Sequence[Mapping[str, Any]],
    ledger: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    norm_props: list[dict[str, Any]] = []
    for item in proposals:
        sup_raw = item.get("supersedes") or []
        supersedes = {str(s).strip() for s in sup_raw if isinstance(s, str)}
        norm_props.append(
            {
                "id": str(item.get("id", "")).strip(),
                "resource": str(item.get("resource", "")).strip(),
                "mode": _norm_mode(item.get("mode")),
                "decision": str(item.get("decision", "")).strip(),
                "supersedes": supersedes,
            }
        )

    active_ledger: list[dict[str, Any]] = []
    for item in ledger:
        status = str(item.get("status", "accepted") or "accepted").strip().lower()
        if status != "accepted":
            continue
        active_ledger.append(
            {
                "id": str(item.get("id", "")).strip(),
                "resource": str(item.get("resource", "")).strip(),
                "mode": _norm_mode(item.get("mode")),
                "decision": str(item.get("decision", "")).strip(),
            }
        )

    aliasing: list[tuple[str, str, str, str, str, str]] = []
    contradictions: list[tuple[str, str, str, str, str, str]] = []

    for p in norm_props:
        for l in active_ledger:
            if p["resource"] == l["resource"] and l["id"] not in p["supersedes"]:
                if p["mode"] == "mut" or l["mode"] == "mut":
                    aliasing.append(
                        (p["id"], l["id"], p["resource"], p["mode"], l["mode"], "ledger")
                    )
                if p["decision"] != l["decision"]:
                    contradictions.append(
                        (p["id"], l["id"], p["resource"], p["decision"], l["decision"], "ledger")
                    )

    for i in range(len(norm_props)):
        for j in range(i + 1, len(norm_props)):
            p1 = norm_props[i]
            p2 = norm_props[j]
            if p1["resource"] == p2["resource"]:
                if p1["mode"] == "mut" or p2["mode"] == "mut":
                    aliasing.append(
                        (p1["id"], p2["id"], p1["resource"], p1["mode"], p2["mode"], "batch")
                    )
                if p1["decision"] != p2["decision"]:
                    contradictions.append(
                        (
                            p1["id"],
                            p2["id"],
                            p1["resource"],
                            p1["decision"],
                            p2["decision"],
                            "batch",
                        )
                    )

    aliasing.sort()
    contradictions.sort()

    aliasing_json = [
        {
            "proposal_id": pid,
            "against_id": aid,
            "resource": res,
            "proposal_mode": pm,
            "against_mode": am,
            "scope": sc,
        }
        for (pid, aid, res, pm, am, sc) in aliasing
    ]
    contradictions_json = [
        {
            "proposal_id": pid,
            "against_id": aid,
            "resource": res,
            "proposal_decision": pd,
            "against_decision": ad,
            "scope": sc,
        }
        for (pid, aid, res, pd, ad, sc) in contradictions
    ]

    conflict_count = len(aliasing_json) + len(contradictions_json)
    return {
        "ok": conflict_count == 0,
        "proposal_count": len(norm_props),
        "active_ledger_count": len(active_ledger),
        "aliasing_conflicts": aliasing_json,
        "contradictions": contradictions_json,
        "conflict_count": conflict_count,
    }


def _lookup_field(proposal: Mapping[str, Any], field: str) -> tuple[bool, Any]:
    curr: Any = proposal
    for part in field.split("."):
        if not isinstance(curr, Mapping) or part not in curr:
            return False, None
        curr = curr[part]
    return True, curr


def _json_eq(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, Mapping) and isinstance(b, Mapping):
        return len(a) == len(b) and all(k in b and _json_eq(v, b[k]) for k, v in a.items())
    return False


def _eval_invariant_rule(
    proposal: Mapping[str, Any],
    field: str,
    op: str,
    expected: Any,
    has_expected: bool,
) -> bool:
    found, val = _lookup_field(proposal, field)
    if op == "required":
        if not found or val is None:
            return False
        if isinstance(val, (str, list, dict)):
            return len(val) > 0
        return True
    if op == "eq":
        return found and has_expected and _json_eq(val, expected)
    if op == "ne":
        if not found:
            return True
        if has_expected:
            return not _json_eq(val, expected)
        return True
    if op in {"gt", "gte", "lt", "lte"}:
        if not found or isinstance(val, bool) or not isinstance(val, (int, float)):
            return False
        if not has_expected or isinstance(expected, bool) or not isinstance(expected, (int, float)):
            return False
        fv = float(val)
        fe = float(expected)
        if op == "gt":
            return fv > fe
        if op == "gte":
            return fv >= fe
        if op == "lt":
            return fv < fe
        return fv <= fe
    if op == "in":
        if not found or not has_expected or not isinstance(expected, list):
            return False
        return any(_json_eq(val, item) for item in expected)
    if op == "not_in":
        if not found:
            return True
        if not has_expected or not isinstance(expected, list):
            return False
        return not any(_json_eq(val, item) for item in expected)
    if op == "contains":
        if not found or not has_expected:
            return False
        if isinstance(val, list):
            return any(_json_eq(item, expected) for item in val)
        if isinstance(val, str) and isinstance(expected, str):
            return expected in val
        return False
    if op == "min_len":
        if not has_expected or isinstance(expected, bool) or not isinstance(expected, (int, float)):
            return False
        if not found or not isinstance(val, (str, list, dict)):
            return False
        return len(val) >= int(expected)
    if op == "max_len":
        if not has_expected or isinstance(expected, bool) or not isinstance(expected, (int, float)):
            return False
        if not found:
            return True
        if not isinstance(val, (str, list, dict)):
            return False
        return len(val) <= int(expected)
    return False


def evaluate_veto_invariants(
    proposal: Mapping[str, Any],
    invariants: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    rules: list[tuple[str, str, str, str, str, Any, bool]] = []
    for item in invariants:
        rid = str(item.get("id", "")).strip()
        field = str(item.get("field", "")).strip()
        op = str(item.get("op", "required") or "required").strip().lower()
        sev_raw = str(item.get("severity", "veto") or "veto").strip().lower()
        severity = "warn" if sev_raw == "warn" else "veto"
        msg = str(item.get("message", ""))
        has_exp = "value" in item
        exp = item.get("value")
        rules.append((rid, field, op, severity, msg, exp, has_exp))

    rules.sort(key=lambda r: (r[0], r[1], r[2]))

    vetoes: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    passed_count = 0

    for rid, field, op, severity, msg, exp, has_exp in rules:
        if _eval_invariant_rule(proposal, field, op, exp, has_exp):
            passed_count += 1
        else:
            reason = msg if msg else f"Invariant '{rid}' failed: {field} {op}"
            entry = {"id": rid, "field": field, "op": op, "reason": reason}
            if severity == "warn":
                warnings.append(entry)
            else:
                vetoes.append(entry)

    vetoed = len(vetoes) > 0
    return {
        "ok": not vetoed,
        "vetoed": vetoed,
        "checked_count": len(rules),
        "passed_count": passed_count,
        "veto_count": len(vetoes),
        "warning_count": len(warnings),
        "vetoes": vetoes,
        "warnings": warnings,
    }
