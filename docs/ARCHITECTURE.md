# `argborrow` Architecture

## Overview

`argborrow` is a deterministic, local-first engineering tool designed to run offline with zero mandatory runtime dependencies. It separates its public CLI / Python SDK / stdio MCP interface from pure evaluation logic so outputs remain reproducible in CI/CD pipelines, interactive agent harnesses, and air-gapped environments.

## System Context & Dual-Plane Pipeline

```text
  Caller (CLI | Python SDK | Stdio MCP JSON-RPC 2.0)
                          |
                          v
  +--------------------------------------------------+
  |               Input Validation Layer              |
  |  (schema checks, bounds, safe path confinement)   |
  +-------------------------+------------------------+
                            |
                            v
  +--------------------------------------------------+
  |              Deterministic Core Engine            |
  |   (pure functions, repeatable scoring / gating)   |
  +-------------------------+------------------------+
                            |
            +---------------+---------------+
            v                               v
   [Structured JSON / Exit Code]   [Human Markdown Report]
```

## Module Responsibilities

| Layer | Responsibility | Invariant |
| :--- | :--- | :--- |
| CLI Entrypoint | Argument parsing, exit codes, `--json` output | Deterministic exit `0` (pass) / non-zero (fail) |
| Python Public API | Typed immutable inputs & structured result objects | Pure functions with no hidden network calls |
| Core Engine | Domain-specific analysis, gating, or scoring | Reproducible results for identical inputs |
| MCP Server (where enabled) | Bounded stdio JSON-RPC 2.0 tool exposure | `shell=False`, no ambient remote egress |

## Design Invariants

1. **Zero-Egress Default:** All checks run locally without uploading user payloads to external SaaS APIs.
2. **Fail-Closed Validation:** Malformed or incomplete inputs emit explicit diagnostic messages and non-zero exit codes rather than silent passes.
3. **Deterministic Serialization:** JSON outputs are stable and diff-friendly for automated regression suites.
4. **Minimal Dependency Surface:** Relying on the standard library eliminates transitive supply-chain churn and keeps cold-start latency negligible.
5. **Clear Scope Boundaries:** Non-goals and alternatives are documented explicitly in `README.md` under `When NOT to Use`.

## Data Flow & Error Handling

1. **Ingest:** Accept structured CLI flags, file paths, or JSON payloads from caller or MCP client.
2. **Validate:** Reject invalid types, out-of-range thresholds, or unsafe paths before running domain logic.
3. **Evaluate:** Execute deterministic rules/heuristics and record per-check pass/fail evidence.
4. **Emit:** Return structured JSON for automation or concise Markdown/text for human review.

## AIAG-VDA Style FMEA Table

| Failure Mode | Potential Effect | Severity | Cause | Occurrence | Detection | Mitigation |
| :--- | :--- | :---: | :--- | :---: | :--- | :--- |
| Malformed input payload | Runtime crash or ambiguous result | 6 | Unvalidated user/agent JSON | 4 | Input schema guard | Fail closed with actionable error message |
| Nondeterministic output | Flaky CI/CD gates | 7 | Unsorted sets or clock/random drift | 3 | Snapshot/repeatability tests | Sort keys/outputs; avoid hidden randomness |
| Over-scoped automation | Unwanted side effects on repo | 8 | Missing dry-run / read-only boundary | 2 | Automated test suite | Keep core pure and side-effect free |
| Silent false negative | Defect escapes pre-flight gate | 8 | Weak threshold or skipped rule | 3 | Negative-case unit tests | Assert explicit failure cases in tests |
| External dependency outage | Tool unusable offline | 5 | Network-bound library calls | 2 | Offline execution check | Zero runtime network dependencies |

## Verification & Quality Gates

- Unit and integration tests executed locally via `pytest`.
- Static linting and formatting checks via `ruff check .` / `ruff format --check .`.
- Strict documentation and contract checks verified via CI drift gates.
- End-to-end CLI smoke test confirming deterministic exit codes and clean JSON output.

## Operational Notes

- Intended for local developer workstations, CI/CD runners, and stdio MCP agent clients.
- Requires no background daemon, external database, or cloud account to execute core workflows.
- When scaling to multi-tenant distributed telemetry or live production traffic switching, pair `argborrow` with dedicated infrastructure services rather than stretching a local-first gate.

## Security & Threat Model

- **Path Confinement:** File inputs are validated against explicit caller-supplied paths without shell interpolation.
- **No Ambient Network Calls:** Core evaluation executes offline with zero outbound telemetry or hidden API requests.
- **Bounded Resource Usage:** Deterministic single-pass algorithms prevent unbounded memory or CPU spikes.
- **Safe Subprocess Handling:** Where optional workers exist, invocations use `shell=False` and structured JSON-over-stdio.

## Compatibility & Runtime Matrix

| Environment | Support | Notes |
| :--- | :--- | :--- |
| Python 3.10+ / 3.11+ | Primary | Standard library only for core execution |
| Linux / macOS / Windows | Supported | Pure Python CLI and stdio MCP protocol |
| CI/CD (GitHub Actions / GitLab) | Supported | Deterministic exit codes and `--json` output |
| Air-gapped / Offline | Supported | Zero runtime network dependencies |
