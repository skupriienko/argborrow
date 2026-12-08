# argborrow Specification

## Purpose

`argborrow` models Architecture Decision Records (ADRs) and technical proposals as typed directed acyclic graphs (DAGs) and checks them under Rust-inspired ownership, borrowing, and lifetime rules.

## Core Data Model

- **Nodes (`ArgumentNode`)**: `id`, `kind` (`axiom`, `premise`, `evidence`, `claim`), `start_epoch`, optional `end_epoch`.
- **Edges (`InferenceEdge`)**: `from`, `to`, `borrow` (`shared` / `&`, `mut` / `&mut`, `move`), `epoch`.
- **Precedent Proposals & Ledger (`PrecedentProposal`, `LedgerRecord`)**: `id`, `resource`, `decision`, `mode` (`shared` or `mut`).
- **Veto Invariants (`VetoInvariant`)**: deterministic policy rules evaluated against proposal fields.

## Borrow & Lifetime Invariants

1. **Lifetime validity**: Evidence or premises referenced past `end_epoch` (or before `start_epoch`) fail compilation.
2. **Move exclusivity**: A node consumed via `move` cannot be moved or borrowed again (catches double-move and use-after-move).
3. **Mutable aliasing**: A resource or node cannot hold concurrent `mut` and `shared`/`mut` borrows.
4. **Graph acyclicity & grounding**: Cycles and ungrounded orphan claims are rejected.

## Execution Backends

- **Pure Safe Rust worker (`arg-borrow-worker`)**: `#![forbid(unsafe_code)]`, line-delimited JSON over stdio.
- **Pure-Python fallback (`argborrow.rust_core.fallback`)**: deterministic parity implementation when the compiled Rust binary is absent.
- **CLI & MCP**: 9 CLI subcommands (`compile-dag`, `check-aliasing`, `eval-veto`, `audit-bundle`, `validate-proposal`, `doctor`, `ping`, `benchmark`, `mcp`) and stdio JSON-RPC 2.0 MCP server (`argborrow-mcp`).
