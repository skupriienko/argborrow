"""arg-borrow-compiler: Formal argument/ADR borrow-checker DAG compiler & veto engine."""
from __future__ import annotations

from .compiler import (
    audit_decision_bundle,
    check_precedent_aliasing,
    compile_argument_dag,
    evaluate_veto_invariants,
    run_doctor,
    validate_proposal_schema,
)
from .models import (
    ArgumentNode,
    InferenceEdge,
    LedgerRecord,
    PrecedentProposal,
    VetoInvariant,
)
from .rust_core import (
    benchmark_backends,
    ping_raw,
    using_rust_backend,
)

__version__ = "1.0.0"

__all__ = [
    "ArgumentNode",
    "InferenceEdge",
    "LedgerRecord",
    "PrecedentProposal",
    "VetoInvariant",
    "__version__",
    "audit_decision_bundle",
    "benchmark_backends",
    "check_precedent_aliasing",
    "compile_argument_dag",
    "evaluate_veto_invariants",
    "ping_raw",
    "run_doctor",
    "using_rust_backend",
    "validate_proposal_schema",
]
