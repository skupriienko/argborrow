# argborrow

![Version](https://img.shields.io/badge/version-1.0.1-blue.svg) [![CI](https://github.com/skupriienko/argborrow/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/argborrow/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Safe Rust](https://img.shields.io/badge/rust-forbid(unsafe__code)-orange.svg)
![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)
![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg)
![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-green.svg)
[![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

> Stop shipping ADRs with hidden premise contradictions, expired evidence, or conflicting mutable assumptions — compile argument DAGs with Rust-style borrow & lifetime checks.

## The Problem
Architecture Decision Records (ADRs) and design proposals routinely rot in three ways: a single benchmark is cited as exclusive justification for two mutually incompatible plans, stale load-test evidence from two quarters ago is treated as still valid, or a new ADR silently mutates an invariant that an older ADR locked down. `argborrow` models claims, premises, and evidence as a typed DAG and rejects use-after-move, double-move, mutable aliasing, and expired lifetimes before review.

## Installation

```bash
pip install "git+https://github.com/skupriienko/argborrow.git"

# Optional: build the Pure Safe Rust worker core
cargo build --release --manifest-path rust/Cargo.toml
```

## Quickstart

See below for `argborrow` details and runnable verification examples.


### CLI Quickstart

```bash
argborrow doctor
argborrow ping
argborrow compile-dag proposal.json
argborrow benchmark --iterations 200
```

## Python API Quickstart

```python
from argborrow import compile_argument_dag, run_doctor

status = run_doctor()
report = compile_argument_dag(nodes=[...], edges=[...], current_epoch=100)
```

See [`examples/quickstart.py`](examples/quickstart.py) for a runnable end-to-end example and [`docs/spec.md`](docs/spec.md) for the full specification.

## MCP Server Configuration

Add `argborrow-mcp` (`protocolVersion: 2026-07-28`) to any stdio-compatible MCP client:

```json
{
  "mcpServers": {
    "argborrow": {
      "command": "argborrow-mcp",
      "args": []
    }
  }
}
```

## Technical Architecture & Specialist Reference

- **`compiler.py` & `models.py`**:
  - `compile_argument_dag` — Models premises, evidence, axioms, and claims with validity epoch bounds `[start_epoch, end_epoch]` and `shared` (`&`), `mut` (`&mut`), or `move` inferences; flags use-after-move, double-move, mutable aliasing conflicts, expired evidence, and orphan claims.
  - `check_precedent_aliasing` — Detects conflicting precedent bindings across proposals and a historical ADR ledger.
  - `evaluate_veto_invariants` & `audit_decision_bundle` — Enforces deterministic hard policy veto gates on ADR bundles.
- **`rust_core/` & `rust/`**: `#![forbid(unsafe_code)]` Pure Safe Rust worker (`arg-borrow-worker`) with pure-Python fallback parity.
- **`cli.py` & `mcp_server.py`**: 9 CLI subcommands (`compile-dag`, `check-aliasing`, `eval-veto`, `audit-bundle`, `validate-proposal`, `doctor`, `ping`, `benchmark`, `mcp`) and 8 MCP tools.
- See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/COMPETITIVE_RESEARCH.md`](docs/COMPETITIVE_RESEARCH.md).

## Competitive Comparison Matrix

| Capability | `argborrow` | Manual ADR Reviews | LLM Judges |
| :--- | :---: | :---: | :---: |
| Rust-style borrow & lifetime checks on DAGs | Yes | No | Non-deterministic |
| Expired evidence & mutable aliasing detection | Yes | Manual | Unreliable |
| Zero-dep Python + Safe Rust worker | Yes | N/A | No (API/GPU) |

## When NOT to Use

- Free-form prose linting or grammar checking — `argborrow` requires structured JSON nodes/edges or proposal records, not raw Markdown.
- Probabilistic or LLM-based argument scoring — every check is deterministic and rule-based.
- Informal brainstorming notes where contradictions are expected and not yet ready for a formal decision gate.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Released under the **Apache-2.0** License. See [`LICENSE`](LICENSE) for full terms.
