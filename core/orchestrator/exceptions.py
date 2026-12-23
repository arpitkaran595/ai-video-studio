"""
core.orchestrator.exceptions — Orchestrator & Approval Gate Exceptions

Defines typed exception taxonomy for workflow state transitions, approval verification,
and export dispatching.
"""


class OrchestratorError(Exception):
    """Base exception for all pipeline orchestrator operations."""
    pass


class InvalidStateTransitionError(OrchestratorError):
    """Raised when an illegal or unsupported job state transition is attempted."""
    pass


class ApprovalRequiredError(OrchestratorError):
    """Raised when final rendering or export is attempted without explicit user approval."""
    pass


class ApprovalInvalidatedError(OrchestratorError):
    """Raised when an approved proposal is modified, requiring re-approval."""
    pass


class JobCancelledError(OrchestratorError):
    """Raised when an operation is attempted on a cancelled job."""
    pass


class ExportDispatchError(OrchestratorError):
    """Raised when export dispatch fails or encounters invalid configuration."""
    pass


class UnsupportedExportTargetError(OrchestratorError):
    """Raised when an unknown or unsupported export target is requested."""
    pass
