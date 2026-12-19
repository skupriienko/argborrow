"""Command-line interface for argborrow (9 subcommands)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .compiler import (
    audit_decision_bundle,
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
    run_doctor,
    validate_proposal_schema,
)
from .rust_core import benchmark_backends, ping_raw


def _read_json_input(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _emit(data: Any) -> None:
    print(json.dumps(data, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="argborrow",
        description="Formal argument/ADR borrow-checker DAG compiler, precedent aliasing detector, and veto invariant evaluator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_dag = sub.add_parser("compile-dag", help="Compile an argument/ADR DAG JSON file")
    p_dag.add_argument("input_json", type=Path)
    p_dag.add_argument("--current-epoch", type=int, default=None)
    p_dag.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_alias = sub.add_parser(
        "check-aliasing", help="Check precedent aliasing against ADR ledger JSON"
    )
    p_alias.add_argument("input_json", type=Path)
    p_alias.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_veto = sub.add_parser("eval-veto", help="Evaluate veto invariants against a proposal JSON")
    p_veto.add_argument("input_json", type=Path)
    p_veto.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_bundle = sub.add_parser(
        "audit-bundle", help="Run full DAG, aliasing, and veto audit on a bundle JSON"
    )
    p_bundle.add_argument("input_json", type=Path)
    p_bundle.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_val = sub.add_parser("validate-proposal", help="Validate proposal schema fields from JSON")
    p_val.add_argument("input_json", type=Path)

    sub.add_parser("doctor", help="Check Rust worker availability and Rust/Python parity")

    p_ping = sub.add_parser("ping", help="Ping the active compiler backend")
    p_ping.add_argument("--backend", choices=("auto", "rust", "python"), default="auto")

    p_bench = sub.add_parser("benchmark", help="Benchmark Python fallback vs Pure Safe Rust worker")
    p_bench.add_argument("--iterations", type=int, default=200)

    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server (2026-07-28)")

    args = parser.parse_args(argv)

    if args.command == "compile-dag":
        payload = _read_json_input(args.input_json)
        epoch = (
            args.current_epoch
            if args.current_epoch is not None
            else int(payload.get("current_epoch", 0))
        )
        _emit(
            compile_argument_dag(
                payload.get("nodes", []),
                payload.get("edges", []),
                current_epoch=epoch,
                backend=args.backend,
            )
        )
        return 0
    if args.command == "check-aliasing":
        payload = _read_json_input(args.input_json)
        _emit(
            check_precedent_aliasing(
                payload.get("proposals", []),
                payload.get("ledger", []),
                backend=args.backend,
            )
        )
        return 0
    if args.command == "eval-veto":
        payload = _read_json_input(args.input_json)
        _emit(
            evaluate_veto_invariants(
                payload.get("proposal", {}),
                payload.get("invariants", []),
                backend=args.backend,
            )
        )
        return 0
    if args.command == "audit-bundle":
        payload = _read_json_input(args.input_json)
        _emit(audit_decision_bundle(payload, backend=args.backend))
        return 0
    if args.command == "validate-proposal":
        payload = _read_json_input(args.input_json)
        _emit(validate_proposal_schema(payload))
        return 0
    if args.command == "doctor":
        _emit(run_doctor())
        return 0
    if args.command == "ping":
        _emit(ping_raw(backend=args.backend))
        return 0
    if args.command == "benchmark":
        _emit(benchmark_backends(args.iterations))
        return 0
    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        run_stdio_server()
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
