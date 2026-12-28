# `argborrow` Architecture (`v1.0.1`)

`argborrow` applies **Rust-style ownership, borrow, and lifetime checking** to structured Architecture Decision Records (ADRs) and engineering proposals. It compiles claims, premises, and evidence into a typed directed acyclic graph (DAG) via `compile_argument_dag(nodes, edges, current_epoch)` and rejects use-after-move, double-move, mutable aliasing, and expired evidence lifetimes before review—backed by a Pure Safe Rust worker (`#![forbid(unsafe_code)]`), zero runtime Python dependencies, and an `MCP 2026-07-28` `stdio` server (`argborrow-mcp`).

## 1. Argument DAG Borrow-Checking Pipeline

```text
  Proposal JSON (nodes: claims/premises/evidence, edges: supports/moves/mutates, current_epoch)
        |
        v  1. Structural DAG Validation (acyclic check + typed node validation)
  Typed Argument Graph
        |
        v  2. Borrow & Lifetime Analyzer (Pure Safe Rust worker OR Python fallback)
  +-------------------------------------------------------------------+
  |  - Move Checker:     reject double-move & use-after-move          |
  |  - Alias Checker:    reject conflicting mutable borrows           |
  |  - Lifetime Checker: reject evidence with expires_at < epoch      |
  +-------------------------------------------------------------------+
        |
        v  3. Diagnostic Report (PASS | FAIL with exact node/edge error)
  argborrow CLI (`compile-dag`, `doctor`, `ping`, `benchmark`)
  Python API (`compile_argument_dag`, `run_doctor`)
  argborrow-mcp (`stdio`, MCP 2026-07-28)
```

## 2. Core Components & Real API Surface

| Surface | Symbol / Command | Purpose | Invariant |
| :--- | :--- | :--- | :--- |
| **DAG Compiler** | `argborrow.compile_argument_dag(nodes, edges, current_epoch)` | Checks moves, borrows, aliasing, and lifetimes | Deterministic pass/fail report |
| **Health Check** | `argborrow.run_doctor()` | Verifies Rust worker & runtime environment | Reports active backend cleanly |
| **CLI Compile** | `argborrow compile-dag proposal.json` | CI/CD gate for ADR / proposal JSON | Non-zero exit on borrow error |
| **CLI Health** | `argborrow doctor` / `argborrow ping` | Smoke checks CLI & worker bridge | Fast local execution |
| **CLI Bench** | `argborrow benchmark --iterations 200` | Measures DAG compilation throughput | Deterministic iteration timing |
| **Rust Core** | `rust/Cargo.toml` (`#![forbid(unsafe_code)]`) | Pure Safe Rust borrow-checker worker | Zero `unsafe`, zero external crates |
| **MCP Server** | `argborrow-mcp` (`stdio`) | Exposes argument-DAG checks (`MCP 2026-07-28`) | Local-only zero-egress |

## 3. Mapping Rust Ownership Rules to Engineering Arguments

1. **Double-Move / Use-After-Move:** A single exclusive evidence artifact (e.g., a dedicated capacity budget or one-time benchmark allocation) cannot be consumed as exclusive justification by two mutually incompatible plans.
2. **Mutable Aliasing (`&mut` conflict):** A new ADR may not silently mutate a locked invariant while another active ADR holds a shared immutable reference (`&`) assuming that invariant stays fixed.
3. **Expired Lifetimes (`'a`):** Evidence nodes carry validity epochs; referencing a load-test benchmark from two quarters ago past `current_epoch` fails compilation instead of silently anchoring a stale decision.

## 4. AIAG-VDA FMEA Controls

| Failure Mode | Potential Effect | Severity | Detection / Control | Mitigation |
| :--- | :--- | :-: | :--- | :--- |
| Double-move of exclusive evidence | Two plans claim same budget/resource | High | Move checker in `compile_argument_dag()` | Reject second consuming edge |
| Use-after-move premise citation | Broken downstream ADR justification | High | Ownership state tracking | Emit exact node/edge error |
| Mutable aliasing of locked invariant | Silent architectural contradiction | Critical | Shared vs mutable borrow check | Require explicit ADR supersession |
| Expired evidence lifetime | Decision built on stale benchmark | High | Epoch comparison vs `current_epoch` | Flag expired evidence node |
| Cycle in argument DAG | Circular reasoning / infinite loop | High | Acyclic topological check | Fail closed on cycle edge |
| Missing Rust worker binary | Aborted CLI/MCP call | Low | Automatic Python stdlib fallback | Zero-dependency execution |
| Unvalidated external proposal data | Malformed node/edge crash | Medium | Strict schema validation pre-check | Return explicit diagnostic error |
| External leakage of internal ADRs | Confidential design exposure | High | 100% local offline execution | Zero network egress |

## 5. Design Trade-Offs

- **Why borrow checking instead of full Dung AF or Lean 4?** Full proof assistants (`Lean 4`) demand formalizing natural language into dependent type theory, while Dung frameworks (`PyArg`/`ConArg`) focus on attack graphs. Ownership/lifetime checking maps intuitively to engineering ADR rot (exclusivity, mutation conflicts, stale benchmarks) with minimal schema overhead.
- **Why pure Python + `#![forbid(unsafe_code)]` Rust?** Keeps installation friction at zero while delivering fast compiled DAG verification in CI pipelines.
- **Why explicit `current_epoch`?** Makes lifetime expiration deterministic and testable inside unit tests without flaky wall-clock dependencies.

## 6. Operational Checklist

- Run `argborrow doctor` and `argborrow ping` after installing or rebuilding `rust/Cargo.toml`.
- Pass an explicit monotonic `current_epoch` (e.g., sprint number or UTC day index) in CI checks.
- Validate proposal JSONs via `argborrow compile-dag proposal.json` before architectural review meetings.
- Run `argborrow benchmark --iterations 200` to verify performance after modifying graph checks.
- Keep `argborrow-mcp` strictly on local `stdio` transport.
- Model superseded ADRs explicitly by ending old borrows rather than mutating locked invariants in place.
- Never embed confidential credentials or private customer names inside example proposals.
- Re-verify Rust/Python parity whenever adding new borrow or lifetime diagnostics.

## 7. Packaging & Verification Layout

- `pyproject.toml`: Python `>= 3.11` package configuration and `argborrow` / `argborrow-mcp` entrypoints.
- `rust/Cargo.toml`: Optional `#![forbid(unsafe_code)]` Pure Safe Rust worker crate.
- `examples/quickstart.py`: Runnable end-to-end argument-DAG compilation example.
- `docs/spec.md`: Formal node/edge schema and borrow-checker semantics.
- `tests/`: Automated unit, integration, and parity tests.

## 8. Related Documentation

- [README.md](../README.md) — Quickstart, CLI, Python API, and MCP config.
- [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md) — Comparison vs `PyArg`, `ConArg`, `Lean 4`, `Z3`, and `SymPy`.

## 9. Extension Boundaries

- Do **not** expand `argborrow` into a general-purpose theorem prover; escalate formal mathematical proofs to `Lean 4` or `Z3`.
- Do **not** use `argborrow` to parse unconstrained prose automatically without explicit node/edge typing.
- Keep all ownership, borrow, and lifetime rules deterministic for identical `(nodes, edges, current_epoch)` inputs.
- Maintain zero third-party runtime dependencies in `pyproject.toml`.
- Keep `rust/` strictly `#![forbid(unsafe_code)]`.
- Preserve `MCP 2026-07-28` compliance inside `argborrow-mcp`.
- Keep cold CLI startup fast for synchronous ADR review hooks.
- Never add hidden network calls or telemetry.
- Document any new diagnostic error codes cleanly inside `docs/spec.md`.
- Verify all unit and parity tests pass before tagging releases.
- Treat any cycle, double-move, mutable alias conflict, or expired lifetime as a fail-closed error.
- Keep `current_epoch` explicit to avoid non-deterministic wall-clock test failures.

## Additional Verification Notes

- Confirm `compile_argument_dag` rejects self-loops and multi-node cycles deterministically.
- Confirm shared immutable borrows (`&`) coexist cleanly when no mutable borrow (`&mut`) exists.
- Confirm mutable borrows fail immediately if any active shared or mutable borrow overlaps.
- Confirm double-move errors pinpoint both the consuming and conflicting edge IDs.
- Confirm expired evidence nodes fail whenever `expires_at < current_epoch`.
- Confirm `run_doctor()` reports the active backend (`rust` or `python`) accurately.
- Maintain zero external crates in `rust/Cargo.toml` and zero PyPI runtime deps.
- Run `argborrow benchmark --iterations 200` after modifying borrow-checker passes.
- Keep `argborrow-mcp` schemas strictly aligned with Python API signatures.
- Confirm zero telemetry or network sockets are opened at runtime.
- Preserve strict Apache-2.0 licensing across source and documentation.
