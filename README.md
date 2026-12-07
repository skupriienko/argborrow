# arg-borrow-compiler

Zero-dependency formal argument and Architecture Decision Record (ADR) borrow-checker DAG compiler, precedent aliasing detector, and deterministic veto invariant evaluator with a Pure Safe Rust (`#![forbid(unsafe_code)]`) worker core, 9-command CLI, and 8-tool MCP server (`protocolVersion 2026-07-28`).

## Features

1. **Borrow-Checker Argument DAG Compiler (`compile_argument_dag`)**
   - Models premises, evidence, axioms, and claims as owned values with validity epoch bounds `[start_epoch, end_epoch]`.
   - Models inferences as `shared` (`&`), `mut` (`&mut`), or `move` borrows.
   - Flags dangling premises (missing nodes, use-after-move, double-move, borrow-after-move), mutable aliasing borrow conflicts, expired evidence lifetime `'a` errors, orphan claims lacking root axioms, and circular reasoning cycles.

2. **Precedent Aliasing Detector (`check_precedent_aliasing`)**
   - Detects mutable aliasing (`mut` vs `shared`/`mut`) and decision contradictions between proposed ADRs and an active historical ADR ledger (with explicit `supersedes` support), as well as intra-batch conflicts.

3. **Deterministic Veto Invariant Evaluator (`evaluate_veto_invariants`)**
   - Evaluates rule-veto invariants (`required`, `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `contains`, `min_len`, `max_len`, including nested dot-path lookup) with `veto` and `warn` severities.

## Architecture

- **Pure Safe Rust Core** (`rust/`): `arg_borrow_core` + `arg-borrow-worker` binary with `#![forbid(unsafe_code)]` and zero external crates (custom zero-dep JSON parser/serializer).
- **Exact Python Fallback Parity** (`src/arg_borrow_compiler/rust_core/fallback.py`): identical semantics and output schemas when the Rust worker is absent or `ARG_DISABLE_RUST=1` is set.

## CLI (9 Subcommands)

```bash
arg-borrow-compiler compile-dag dag.json
arg-borrow-compiler check-aliasing aliasing.json
arg-borrow-compiler eval-veto veto.json
arg-borrow-compiler audit-bundle bundle.json
arg-borrow-compiler validate-proposal proposal.json
arg-borrow-compiler doctor
arg-borrow-compiler ping
arg-borrow-compiler benchmark --iterations 200
arg-borrow-compiler mcp
```

## MCP Server (8 Tools)

Protocol version `2026-07-28`, stdio JSON-RPC 2.0 with a 4 MiB per-line stdin guard:
- `arg_compile_dag`
- `arg_check_precedent_aliasing`
- `arg_evaluate_veto_invariants`
- `arg_audit_bundle`
- `arg_validate_proposal`
- `arg_doctor`
- `arg_ping`
- `arg_benchmark`

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
