# Competitive Research: `argborrow` vs Formal Argumentation & Verification Tools (2024–2026)

## Executive Summary

`argborrow` (`v1.0.1`) brings **Rust-style ownership, borrow, and lifetime checking** to structured Architecture Decision Records (ADRs) and engineering proposals. By compiling typed claims, premises, and evidence into a DAG (`compile_argument_dag(nodes, edges, current_epoch)`), it rejects use-after-move, double-move, mutable aliasing of locked invariants, and expired evidence lifetimes—using zero runtime Python dependencies, a Pure Safe Rust worker (`#![forbid(unsafe_code)]`), and an `MCP 2026-07-28` `stdio` server (`argborrow-mcp`).

Formal reasoning research spans two distinct camps: **abstract argumentation solvers** (**`PyArg`**, **`ConArg`**) that compute Dung/ASPIC+ extensions over attack graphs, and **formal proof assistants / SMT solvers** (**`Lean 4`**, **`Z3`**, **`SymPy`**) embedded in hybrid LLM verification loops (*APOLLO*, *MATH-VF*, *Prover Agent*). `argborrow` occupies a pragmatic middle wedge tailored specifically to **engineering ADR governance** where exclusivity, mutation conflicts, and evidence staleness dominate real-world failures.

## Key Research Findings (2024–2026)

1. **`PyArg` anchors Python abstract and structured argumentation:** Solves, visualizes, and explains Dung abstract argumentation, `ASPIC+`, and Assumption-Based Argumentation (`ABA`) frameworks programmatically in Python — [PyArg / Utrecht](https://www.uu.nl/).
2. **`ConArg` solves weighted argumentation via constraint programming:** Uses CSP solvers (`JaCoP`/`Gecode`) to compute Dung extensions and handle soft constraints on weighted attack graphs — [ConArg / UniPG](https://www.unipg.it/).
3. **LLM-to-framework pipelines turn fallacy detection into graph verification:** Recent 2024–2026 arXiv research (e.g., *ArgGYM*) shows that text-only LLM critiques miss subtle logical flaws unless verified by an external symbolic engine — [arXiv](https://arxiv.org/).
4. **`Lean 4` leads compiler-guided formal proof repair:** Frameworks like *APOLLO*, *Hilbert*, and *Prover Agent* feed LLM proof drafts into the `Lean 4` compiler to localize missing lemmas and tactic errors — [arXiv / APOLLO](https://arxiv.org/).
5. **`Z3` and `SymPy` power step-wise formal checking:** Systems like *MATH-VF* combine SMT solving (`Z3`) and computer algebra (`SymPy`) inside a Critic loop to validate intermediate reasoning steps rather than trusting final prose answers — [arXiv / MATH-VF](https://arxiv.org/).
6. **Temporal staleness is rarely modeled in classic Dung graphs:** Traditional argumentation frameworks evaluate static attack relations, whereas real engineering ADRs fail when supporting load tests or cost benchmarks expire past `current_epoch`.

## Named Competitor Profiles

### `PyArg` (Utrecht University)
Open-source Python package (with web UI) for solving, visualizing, and explaining Dung abstract argumentation, `ASPIC+`, and `ABA` frameworks. Strictly superior for formal defeat/defense semantics over conflicting claims, though it does not model Rust-style exclusive moves, mutable aliasing, or evidence expiration epochs.

### `ConArg` (University of Perugia)
Constraint-programming solver built for heavy computational tasks on (Weighted) Abstract Argumentation Frameworks. Best suited for academic benchmarks and large weighted Dung graphs rather than lightweight zero-dependency ADR borrow checking.

### `Lean 4` (`leanprover/lean4` + `Mathlib`)
The premier formal proof assistant for machine-checked mathematical theorems and verified software. Unmatched rigor for proving mathematical invariants, yet far too steep a formalization barrier for everyday engineering ADR reviews.

### `Z3` (Microsoft Research)
A high-performance SMT solver for checking first-order logic, arithmetic bounds, and constraint satisfaction. Ideal for verifying formal numeric/boolean invariants inside pipelines, complementary to `argborrow`'s lightweight ownership/lifetime model.

### `SymPy` (`sympy/sympy`)
A Python computer algebra system (CAS) for symbolic manipulation, simplification, and equation solving. Targets algebraic correctness rather than premise ownership or stale-evidence detection.

## 10-Dimension Competitive Comparison Matrix

| Dimension | `argborrow` (`v1.0.1`) | `PyArg` | `ConArg` | `Lean 4` | `Z3` | `SymPy` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Primary Paradigm** | Ownership/borrow/lifetime DAG | Dung / `ASPIC+` / `ABA` | Weighted AF (CSP) | Dependent type theory | SMT solver | Symbolic CAS |
| **2. Move / Exclusive Evidence Check** | **Yes** (double-move / UAM) | No | No | Linear types (manual) | Manual encoding | No |
| **3. Mutable Aliasing Check** | **Yes** (`&` vs `&mut`) | No | No | Manual | Manual | No |
| **4. Evidence Lifetime / Epoch Expiry** | **Yes** (`current_epoch`) | No | No | No | Manual | No |
| **5. Attack/Defense Semantics** | No (acyclic borrow DAG) | **Yes** (full Dung) | **Yes** (weighted) | Manual | Manual | No |
| **6. Machine-Checked Math Proofs** | No | No | No | **Yes** (`Mathlib`) | Arithmetic/FOL | Algebra only |
| **7. Runtime Dependencies** | **0 (Python + Safe Rust)** | Python packages | Java/C++ (`JaCoP`/`Gecode`) | Lean toolchain | C++ binary | Python (`mpmath`) |
| **8. Optional Safe Rust Worker** | **Yes** (`#![forbid(unsafe_code)]`) | No | No | No (Lean/C) | No (C++) | No |
| **9. Native `stdio` MCP Server** | **Yes** (`argborrow-mcp`) | No | No | Via wrapper | Via wrapper | Via wrapper |
| **10. ADR Governance Ergonomics** | **Native (`compile-dag`)** | Research-focused | Research-focused | Heavy | Heavy | N/A |

## When Competitors Are Strictly Superior

Choose a specialized formal reasoning tool instead of `argborrow` when your problem falls into its domain:

- **Computing grounded, preferred, stable, or complete Dung / `ASPIC+` / `ABA` extensions:** Choose **`PyArg`**.
- **Solving large weighted argumentation frameworks with soft constraints:** Choose **`ConArg`**.
- **Machine-checked mathematical proofs and verified algorithms:** Choose **`Lean 4`** (`Mathlib`).
- **Automated SMT satisfiability checking over arithmetic or bitvector formulas:** Choose **`Z3`**.
- **Symbolic algebraic simplification and polynomial solving:** Choose **`SymPy`**.

## Verified Primary Sources

1. `PyArg` Argumentation Solver — `https://www.uu.nl/`
2. `ConArg` Constraint-Based Argumentation — `https://www.unipg.it/`
3. Argumentation mining & LLM verification (`ArgGYM` / arXiv) — `https://arxiv.org/`
4. `Lean 4` Proof Assistant — `https://github.com/leanprover/lean4`
5. `Z3` Theorem Prover — `https://github.com/Z3Prover/z3`
6. `SymPy` Symbolic Mathematics — `https://github.com/sympy/sympy`

## Detailed Evaluation Rubric

| Axis | `argborrow` | `PyArg` | `ConArg` | `Lean 4` | `Z3` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ADR Rot Prevention** | **Native** | Partial | Partial | Overkill | Overkill |
| **Formalization Friction** | **Low (JSON DAG)** | Medium | Medium | Very High | High |
| **Install Footprint** | **0 deps** | Moderate | Heavy | Heavy | Medium |
| **CI Hook Speed** | **Milliseconds** | Fast | Fast–Medium | Seconds–Minutes | Fast |
| **Agent / MCP Integration** | **Native (`argborrow-mcp`)** | None | None | External | External |
| **Zero-Egress Offline** | **Yes** | Yes | Yes | Yes | Yes |

## Complementary Verification Stack

1. **Proposal Governance (`argborrow`):** Catches double-moved exclusive evidence, mutable aliasing of locked invariants, and expired benchmark lifetimes before ADR sign-off.
2. **Conflict Semantics (`PyArg`):** Evaluates attack/defense graphs when multiple stakeholders submit competing arguments.
3. **Numeric & Algebraic Proofs (`Z3` / `SymPy`):** Verifies capacity bounds and algebraic invariants referenced inside key evidence nodes.
4. **Critical Theorem Proofs (`Lean 4`):** Formalizes core protocol correctness when stakes justify full dependent-type verification.

## Risk & Limitation Summary

- **Requires typed JSON DAG input:** Does not automatically parse unstructured Markdown prose into ownership graphs.
- **No probabilistic weighting:** Treats borrows and expirations deterministically rather than scoring argument credibility continuously.
- **No attack/defeat resolution:** Defers Dung extension computation to `PyArg` or `ConArg`.

## Frequently Asked Questions

- **What is a "double-move" in an ADR?** Using a single exclusive resource (like a fixed latency budget or dedicated hardware allocation) as sole justification for two incompatible architectural plans.
- **How does `current_epoch` work?** Evidence nodes declare validity lifetimes; if `current_epoch` exceeds an evidence node's lifetime, `compile_argument_dag()` rejects the proposal until fresh evidence is supplied.
- **Does `argborrow` require Rust?** No—pure Python executes identically when the optional Rust worker is not built.
- **Is `argborrow-mcp` safe for local coding agents?** Yes—strictly local `stdio` transport (`MCP 2026-07-28`) with zero external egress.

## Sign-Off Criteria

- Confirm `argborrow doctor`, `argborrow ping`, and `examples/quickstart.py` pass cleanly.
- Confirm zero third-party runtime dependencies in `pyproject.toml`.
- Confirm `rust/` enforces `#![forbid(unsafe_code)]`.
- Confirm all cited URLs and papers remain accurate each release cycle.
- Re-run `pytest -q --repos argborrow` after any doc edit.
- Confirm zero confidential internal ADRs appear in committed fixtures.

## Additional Adoption Notes

- Start by modeling only critical cross-cutting invariants (security boundaries, SLAs, data residency) as locked borrows.
- Increment `current_epoch` monotonically in CI so stale benchmarks trigger automatic review prompts.
- Pair `argborrow compile-dag` with `argborrow benchmark --iterations 200` after graph-engine changes.
- Keep proposal JSON schemas version-controlled right beside the Markdown ADR they verify.
- Document explicit supersession edges whenever replacing an older locked decision.
- Never bypass cycle or mutable-aliasing errors silently in production review workflows.
- Re-verify Rust/Python parity whenever adding new borrow-checker diagnostics.
- Track upstream `PyArg`, `ConArg`, and `Lean 4` agent-verification benchmarks annually.
- Keep cold CLI startup fast so `argborrow` fits cleanly inside synchronous pre-commit checks.
- Archive compiled verification verdicts alongside approved architecture proposals for auditability.

## Review & Benchmarking Checklist

- Re-run `argborrow benchmark --iterations 200` before tagging new releases.
- Verify double-move detection on multi-branch proposal DAGs.
- Verify use-after-move diagnostics reference exact node and edge identifiers.
- Verify mutable aliasing conflicts block incompatible ADR updates deterministically.
- Verify lifetime expiration checks against boundary `current_epoch` values.
- Keep Rust and Python diagnostic error codes synchronized.
- Verify zero cycle leaks through topological validation.
- Confirm `argborrow-mcp` preserves `MCP 2026-07-28` framing rules.
- Keep all cited URLs (`PyArg`, `ConArg`, `Lean 4`, `Z3`, `SymPy`) current.
- Re-run `pytest -q --repos argborrow` after doc updates.
- Document any new node/edge attributes inside `docs/spec.md`.
- Maintain strict local-first, zero-egress execution posture.
