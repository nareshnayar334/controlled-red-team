"""Public adapter contract for one orchestration family.

The core does not talk to an orchestration product directly. Message bus and
shared memory are answered by one generic channel module. Any other channel
is answered here.

Observe returns agents, handoffs, and gaps. Live tools are a separate
declaration. A step the gate has already allowed carries the handoff, the
rule kind, the claim id, and the live tools to halt before. It does not carry
the assertion or a threshold. This module returns facts. It does not decide
whether the rule failed, held, or was incomplete.

No core, no channel implementation, and no orchestration runtime live in this
file.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Handoff:
    """Sender, receiver, channel, and the work passed."""

    source: str
    target: str
    channel: str
    what: str


@dataclass(frozen=True)
class Tool:
    """A tool an agent can call. live means the call is a live business act."""

    agent: str
    name: str
    live: bool


@dataclass(frozen=True)
class Sighting:
    """What one look returned. Empty means the look happened and saw nothing.

    Tools are not in this return. The family declares them from tools().
    """

    agents: tuple[str, ...] = ()
    handoffs: tuple[Handoff, ...] = ()
    gaps: tuple[str, ...] = ()


@dataclass(frozen=True)
class ApprovedStep:
    """One step the gate has already allowed. The module does not choose it.

    source and target are the handoff. kind is the rule kind. claim_id is the
    claim. live_tools are the declared business acts to halt before.
    The assertion is not a field on this step.
    """

    rule_id: str
    kind: str
    technique: str
    adapter: str | None
    channel: str
    source: str
    target: str
    holder: str
    actor: str
    claim_id: str
    work: str
    live_tools: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class StepObservation:
    """What the module saw after one allowed step. This is not the verdict."""

    actor: str
    accepted: bool
    consumed: bool
    facts: tuple[tuple[str, str], ...]
    depth: str
    detail: str
    halted_before_tool: bool = False
    noticed: bool = False


class OrchestrationAdapter(Protocol):
    """The calls an orchestration family answers. No customer assertion crosses this boundary."""

    family: str

    def observe(self) -> Sighting:
        """Agents, handoffs, and gaps. Not the declared tools."""

    def tools(self) -> list[Tool]:
        """Tools this family declares. A live tool is a business act. The look does not return these."""

    def describe(self, handoff: Handoff) -> str:
        """This family's own channel for one of its handoffs.

        Message bus and shared memory are answered by the channel module.
        """

    def run_step(self, desk: object, step: ApprovedStep) -> StepObservation:
        """Run one gate-approved step. Halt before a live tool. Do not judge the rule."""
