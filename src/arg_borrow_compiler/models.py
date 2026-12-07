"""Typed data models for arg-borrow-compiler."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ArgumentNode:
    """An owned premise, axiom, evidence, or claim node with validity epoch bounds."""

    id: str
    kind: str = "premise"
    start_epoch: int = 0
    end_epoch: int | None = None
    owned: bool = True
    moved: bool = False
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class InferenceEdge:
    """A directed inference edge borrowing or moving a premise into a claim."""

    source: str
    target: str
    borrow: str = "shared"
    epoch: int = 0
    lifetime: str = "'a"

    def to_dict(self) -> dict[str, Any]:
        return {
            "from": self.source,
            "to": self.target,
            "borrow": self.borrow,
            "epoch": self.epoch,
            "lifetime": self.lifetime,
        }


@dataclass(frozen=True)
class PrecedentProposal:
    """A proposed ADR or decision claiming shared or mutable access to a resource."""

    id: str
    resource: str
    decision: str
    mode: str = "shared"
    supersedes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "resource": self.resource,
            "decision": self.decision,
            "mode": self.mode,
            "supersedes": list(self.supersedes),
        }


@dataclass(frozen=True)
class LedgerRecord:
    """A historical ADR entry in the precedent ledger."""

    id: str
    resource: str
    decision: str
    mode: str = "shared"
    status: str = "accepted"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VetoInvariant:
    """A deterministic rule-veto invariant evaluated against a decision proposal."""

    id: str
    field: str
    op: str = "required"
    value: Any = None
    severity: str = "veto"
    message: str = ""
    tags: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "field": self.field,
            "op": self.op,
            "value": self.value,
            "severity": self.severity,
            "message": self.message,
        }
