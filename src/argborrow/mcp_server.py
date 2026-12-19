"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server (protocolVersion 2026-07-28) for argborrow."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .compiler import (
    audit_decision_bundle,
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
    run_doctor,
    validate_proposal_schema,
)
from .rust_core import benchmark_backends, ping_raw

SERVER_NAME = "argborrow-mcp"
SERVER_VERSION = "1.0.2"
PROTOCOL_VERSION = "2026-07-28"
MAX_STDIN_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "arg_compile_dag",
        "description": "Compile a formal argument/ADR DAG using Rust borrow-checker lifetime and ownership semantics.",
        "inputSchema": {
            "type": "object",
            "required": ["nodes", "edges"],
            "properties": {
                "nodes": {"type": "array"},
                "edges": {"type": "array"},
                "current_epoch": {"type": "integer"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "arg_check_precedent_aliasing",
        "description": "Detect mutable aliasing and contradictions between proposals and historical ADR ledger.",
        "inputSchema": {
            "type": "object",
            "required": ["proposals", "ledger"],
            "properties": {
                "proposals": {"type": "array"},
                "ledger": {"type": "array"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "arg_evaluate_veto_invariants",
        "description": "Evaluate deterministic rule-veto invariants against a decision proposal.",
        "inputSchema": {
            "type": "object",
            "required": ["proposal", "invariants"],
            "properties": {
                "proposal": {"type": "object"},
                "invariants": {"type": "array"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "arg_audit_bundle",
        "description": "Run full DAG compilation, precedent aliasing, and veto invariant checks on a decision bundle.",
        "inputSchema": {
            "type": "object",
            "required": ["bundle"],
            "properties": {
                "bundle": {"type": "object"},
                "backend": {"type": "string"},
            },
        },
    },
    {
        "name": "arg_validate_proposal",
        "description": "Validate required schema fields and borrow mode of a decision proposal.",
        "inputSchema": {
            "type": "object",
            "required": ["proposal"],
            "properties": {"proposal": {"type": "object"}},
        },
    },
    {
        "name": "arg_doctor",
        "description": "Verify Pure Safe Rust worker availability and Rust/Python parity.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "arg_ping",
        "description": "Ping the active Rust or Python backend.",
        "inputSchema": {"type": "object", "properties": {"backend": {"type": "string"}}},
    },
    {
        "name": "arg_benchmark",
        "description": "Benchmark Python fallback vs Pure Safe Rust worker.",
        "inputSchema": {"type": "object", "properties": {"iterations": {"type": "integer"}}},
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    backend = str(args.get("backend", "auto"))
    if name == "arg_compile_dag":
        return compile_argument_dag(
            args["nodes"],
            args["edges"],
            current_epoch=int(args.get("current_epoch", 0)),
            backend=backend,
        )
    if name == "arg_check_precedent_aliasing":
        return check_precedent_aliasing(args["proposals"], args["ledger"], backend=backend)
    if name == "arg_evaluate_veto_invariants":
        return evaluate_veto_invariants(args["proposal"], args["invariants"], backend=backend)
    if name == "arg_audit_bundle":
        return audit_decision_bundle(args["bundle"], backend=backend)
    if name == "arg_validate_proposal":
        return validate_proposal_schema(args["proposal"])
    if name == "arg_doctor":
        return run_doctor()
    if name == "arg_ping":
        return ping_raw(backend=backend)
    if name == "arg_benchmark":
        return benchmark_backends(int(args.get("iterations", 200)))
    raise KeyError(f"Unknown tool {name!r}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        try:
            payload = _call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "isError": False,
                },
            }
        except (KeyError, TypeError, ValueError, OSError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        if len(line.encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request line exceeds 4 MiB guard"},
            }
        else:
            raw = line.strip()
            if not raw:
                continue
            try:
                req = json.loads(raw)
                resp = handle_rpc_request(req)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": str(exc)},
                }
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
