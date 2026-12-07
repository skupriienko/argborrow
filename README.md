# arg-borrow-compiler

[![CI](https://github.com/skupriienko/arg-borrow-compiler/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/arg-borrow-compiler/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Safe Rust](https://img.shields.io/badge/rust-forbid(unsafe__code)-orange.svg)
![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)
![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg)
![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-green.svg)
[![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

> Zero-dependency formal argument and ADR borrow-checker DAG compiler, precedent aliasing detector, and deterministic veto invariant evaluator with Pure Safe Rust core.

## Why It Exists

Architecture Decision Records (ADRs) and complex technical proposals often hide logical contradictions: premises are consumed twice, evidence expires before the decision horizon, or mutable assumptions are aliased across conflicting claims. `arg-borrow-compiler` applies Rust-style ownership and lifetime rules to formal argument DAGs.

## First-Principles Architecture

- **`compiler.py` & `models.py`**:
  - `compile_argument_dag` — Models premises, evidence, axioms, and claims with validity epoch bounds `[start_epoch, end_epoch]` and `shared` (`&`), `mut` (`&mut`), or `move` inferences; flags use-after-move, double-move, mutable aliasing conflicts, expired evidence, and orphan claims.
  - `check_precedent_aliasing` — Detects conflicting precedent bindings across proposals.
  - `evaluate_veto_invariants` & `audit_decision_bundle` — Enforces hard policy veto gates on ADR bundles.
- **`rust_core/` & `rust/`**: `#![forbid(unsafe_code)]` Pure Safe Rust worker with pure-Python fallback parity.
- **`cli.py` & `mcp_server.py`**: 9 CLI subcommands (`compile-dag`, `check-aliasing`, `eval-veto`, `audit-bundle`, `validate-proposal`, `doctor`, `ping`, `benchmark`, `mcp`) and 8 MCP tools.

## Installation

```bash
pip install "git+https://github.com/skupriienko/arg-borrow-compiler.git"

# Optional: build the Pure Safe Rust worker core
cargo build --release --manifest-path rust/Cargo.toml
```

## CLI Quickstart

```bash
arg-borrow-compiler doctor
arg-borrow-compiler ping
arg-borrow-compiler compile-dag proposal.json
arg-borrow-compiler benchmark --iterations 200
```

## Python API Quickstart

```python
from arg_borrow_compiler import compile_argument_dag, run_doctor

status = run_doctor()
report = compile_argument_dag(nodes=[...], edges=[...], current_epoch=100)
```

## MCP Server Configuration

Add `arg-borrow-compiler-mcp` (`protocolVersion: 2026-07-28`) to any stdio-compatible MCP client:

```json
{
  "mcpServers": {
    "arg-borrow-compiler": {
      "command": "arg-borrow-compiler-mcp",
      "args": []
    }
  }
}
```

## License

Released under the **Apache-2.0** License. See [`LICENSE`](LICENSE) for full terms.
