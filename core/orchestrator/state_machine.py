"""
core.orchestrator.state_machine — Explicit State Transition Rules & Safeguards

Enforces the studio workflow lifecycle:
CREATED → ANALYZING → PROPOSAL_READY → AWAITING_APPROVAL → APPROVED → RENDERING → COMPLETED
with guarded REJECTED, CANCELLED, and FAILED branches.
"""

from datetime import datetime, timezone
from typing import Dict, Set

from core.orchestrator.exceptions import InvalidStateTransitionError
from core.orchestrator.models import JobState, JobStatus

# Deterministic allowed state transition graph
VALID_TRANSITIONS: Dict[JobStatus, Set[JobStatus]] = {
    JobStatus.CREATED: {JobStatus.ANALYZING, JobStatus.CANCELLED},
    JobStatus.ANALYZING: {JobStatus.PROPOSAL_READY, JobStatus.FAILED, JobStatus.CANCELLED},
    JobStatus.PROPOSAL_READY: {JobStatus.AWAITING_APPROVAL, JobStatus.CANCELLED},
    JobStatus.AWAITING_APPROVAL: {
        JobStatus.APPROVED,
        JobStatus.REJECTED,
        JobStatus.ANALYZING,
        JobStatus.CANCELLED,
        JobStatus.AWAITING_APPROVAL,  # Revision / cut refinement of proposed edit plan
    },
    JobStatus.APPROVED: {
        JobStatus.RENDERING,
        JobStatus.AWAITING_APPROVAL,  # Triggered when proposal is updated post-approval
        JobStatus.CANCELLED,
    },
    JobStatus.RENDERING: {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED},
    JobStatus.REJECTED: {
        JobStatus.ANALYZING,
        JobStatus.AWAITING_APPROVAL,
        JobStatus.CANCELLED,
    },
    JobStatus.FAILED: {
        JobStatus.ANALYZING,
        JobStatus.RENDERING,
        JobStatus.CANCELLED,
    },
    JobStatus.COMPLETED: set(),  # Terminal state
    JobStatus.CANCELLED: set(),  # Terminal state
}


def can_transition(current: JobStatus, target: JobStatus) -> bool:
    """Return True if transitioning from current to target is allowed."""
    return target in VALID_TRANSITIONS.get(current, set())


def assert_valid_transition(current: JobStatus, target: JobStatus, job_id: str) -> None:
    """
    Validate that a state transition is legal according to lifecycle rules.

    Args:
        current: The existing JobStatus.
        target: The desired JobStatus.
        job_id: Identifier of the job for error diagnostics.

    Raises:
        InvalidStateTransitionError: If the transition is prohibited.
    """
    if not can_transition(current, target):
        raise InvalidStateTransitionError(
            f"Invalid state transition for job '{job_id}': cannot move from '{current.value}' to '{target.value}'. "
            f"Allowed next states from '{current.value}': {[s.value for s in VALID_TRANSITIONS.get(current, set())]}"
        )


def transition_state(state: JobState, target: JobStatus, **updates) -> JobState:
    """
    Validate and produce a new JobState with updated status and timestamp.

    Args:
        state: Existing immutable JobState.
        target: Target JobStatus.
        **updates: Additional field updates for the new JobState.

    Returns:
        Updated JobState.
    """
    assert_valid_transition(state.status, target, state.job_id)

    payload = {
        "status": target,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        **updates,
    }
    return state.model_copy(update=payload)
