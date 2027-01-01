"""Mandatory Human-in-the-Loop approval engine and Admin RBAC safeguards."""

from __future__ import annotations

import logging

from core.models import (
    AdminAuditEntry,
    ApprovalRecord,
    ApprovalStatus,
    DiscountAuthorizationStatus,
    TaskResult,
    WorkflowResult,
    utc_now,
)

logger = logging.getLogger(__name__)

AUTHORIZED_ADMIN_ROLES: frozenset[str] = frozenset({"admin", "administrator", "manager"})


class ExternalActionBlockedError(PermissionError):
    """Raised whenever code attempts to send or publish without full human clearance."""


class UnauthorizedAdminActionError(PermissionError):
    """Raised when a non-authorized user attempts an approval or review mutation."""


def _require_admin_role(role: str) -> str:
    normalized = role.strip().lower()
    if normalized not in AUTHORIZED_ADMIN_ROLES:
        raise UnauthorizedAdminActionError(
            f"Role '{role}' is not authorized to perform approval actions. "
            "Admin authorization is required."
        )
    return normalized


class ApprovalManager:
    """Manages approval transitions while enforcing strict business rules.

    Key guarantees:
    1. Every task starts as ``Pending Approval``.
    2. Only authorized Admin roles can approve, reject, request edits, or decide discounts.
    3. Approving a draft response NEVER authorizes a commercial discount.
    4. Approving or rejecting NEVER sends a message or publishes an ad externally.
    5. Every decision records a UTC timestamp, reviewer identity, role, and audit entry.
    """

    @staticmethod
    def create_pending_record(
        requires_discount_authorization: bool = False,
    ) -> ApprovalRecord:
        discount_status = (
            DiscountAuthorizationStatus.PENDING
            if requires_discount_authorization
            else DiscountAuthorizationStatus.NOT_APPLICABLE
        )
        return ApprovalRecord(
            status=ApprovalStatus.PENDING,
            discount_authorization_status=discount_status,
        )

    @staticmethod
    def _append_audit(
        approval: ApprovalRecord,
        *,
        action: str,
        actor: str,
        role: str,
        comment: str | None = None,
    ) -> list[AdminAuditEntry]:
        entries = list(approval.audit_log)
        entries.append(
            AdminAuditEntry(
                action=action,
                actor=actor,
                role=role,
                comment=comment,
                timestamp=utc_now(),
            )
        )
        return entries

    @staticmethod
    def approve_task(
        task: TaskResult,
        reviewer: str = "Human Reviewer",
        comment: str | None = None,
        *,
        role: str = "admin",
    ) -> TaskResult:
        """Mark the generated draft as Approved without triggering external actions.

        Explicitly keeps ``discount_authorization_status`` unchanged so that
        approving the draft message never implies approving a discount.
        """
        normalized_role = _require_admin_role(role)
        actor = reviewer.strip() or "Human Reviewer"
        clean_comment = comment.strip() if comment and comment.strip() else None
        now = utc_now()
        updated_approval = task.approval.model_copy(
            update={
                "status": ApprovalStatus.APPROVED,
                "decided_at": now,
                "decided_by": actor,
                "comment": clean_comment if clean_comment is not None else task.approval.comment,
                "audit_log": ApprovalManager._append_audit(
                    task.approval,
                    action="APPROVED_DRAFT",
                    actor=actor,
                    role=normalized_role,
                    comment=clean_comment,
                ),
            }
        )
        updated_task = task.model_copy(update={"approval": updated_approval})
        logger.info(
            "Task %s (%s) DRAFT APPROVED by %s at %s | discount_status=%s | external_action_blocked=True",
            updated_task.task_id,
            updated_task.assigned_agent.value,
            actor,
            now.isoformat(),
            updated_approval.discount_authorization_status.value,
        )
        return updated_task

    @staticmethod
    def reject_task(
        task: TaskResult,
        reviewer: str = "Human Reviewer",
        comment: str | None = None,
        *,
        role: str = "admin",
    ) -> TaskResult:
        """Mark the generated draft as Rejected and keep external dispatch blocked."""
        normalized_role = _require_admin_role(role)
        actor = reviewer.strip() or "Human Reviewer"
        clean_comment = comment.strip() if comment and comment.strip() else None
        now = utc_now()
        updated_approval = task.approval.model_copy(
            update={
                "status": ApprovalStatus.REJECTED,
                "decided_at": now,
                "decided_by": actor,
                "comment": clean_comment if clean_comment is not None else task.approval.comment,
                "discount_authorization_status": task.approval.discount_authorization_status,
                "audit_log": ApprovalManager._append_audit(
                    task.approval,
                    action="REJECTED_DRAFT",
                    actor=actor,
                    role=normalized_role,
                    comment=clean_comment,
                ),
            }
        )
        updated_task = task.model_copy(update={"approval": updated_approval})
        logger.info(
            "Task %s (%s) DRAFT REJECTED by %s at %s",
            updated_task.task_id,
            updated_task.assigned_agent.value,
            actor,
            now.isoformat(),
        )
        return updated_task

    @staticmethod
    def request_modification(
        task: TaskResult,
        reviewer: str = "Human Reviewer",
        comment: str = "",
        *,
        role: str = "admin",
    ) -> TaskResult:
        """Request edits to a draft with a mandatory review comment."""
        normalized_role = _require_admin_role(role)
        clean_comment = comment.strip()
        if not clean_comment:
            raise ValueError(
                "A review comment is required when requesting modifications."
            )
        actor = reviewer.strip() or "Human Reviewer"
        now = utc_now()
        updated_approval = task.approval.model_copy(
            update={
                "status": ApprovalStatus.MODIFICATION_REQUESTED,
                "decided_at": now,
                "decided_by": actor,
                "comment": clean_comment,
                "audit_log": ApprovalManager._append_audit(
                    task.approval,
                    action="MODIFICATION_REQUESTED",
                    actor=actor,
                    role=normalized_role,
                    comment=clean_comment,
                ),
            }
        )
        updated_task = task.model_copy(update={"approval": updated_approval})
        logger.info(
            "Task %s (%s) MODIFICATION REQUESTED by %s at %s",
            updated_task.task_id,
            updated_task.assigned_agent.value,
            actor,
            now.isoformat(),
        )
        return updated_task

    @staticmethod
    def add_comment(
        task: TaskResult,
        reviewer: str = "Human Reviewer",
        comment: str = "",
        *,
        role: str = "admin",
    ) -> TaskResult:
        """Attach a timestamped review comment without changing approval status."""
        normalized_role = _require_admin_role(role)
        clean_comment = comment.strip()
        if not clean_comment:
            raise ValueError("Review comment cannot be empty.")
        actor = reviewer.strip() or "Human Reviewer"
        updated_approval = task.approval.model_copy(
            update={
                "comment": clean_comment,
                "audit_log": ApprovalManager._append_audit(
                    task.approval,
                    action="COMMENT_ADDED",
                    actor=actor,
                    role=normalized_role,
                    comment=clean_comment,
                ),
            }
        )
        return task.model_copy(update={"approval": updated_approval})

    @staticmethod
    def approve_workflow(
        workflow: WorkflowResult,
        reviewer: str = "Admin Reviewer",
        comment: str | None = None,
        *,
        role: str = "admin",
    ) -> WorkflowResult:
        """Approve all task drafts in a workflow without authorizing discounts or dispatch."""
        _require_admin_role(role)
        if workflow.error:
            raise ValueError("Cannot approve a failed workflow.")
        updated_tasks = [
            ApprovalManager.approve_task(t, reviewer=reviewer, comment=comment, role=role)
            for t in workflow.tasks
        ]
        return workflow.model_copy(
            update={
                "tasks": updated_tasks,
                "workflow_approval_status": ApprovalStatus.APPROVED,
            }
        )

    @staticmethod
    def reject_workflow(
        workflow: WorkflowResult,
        reviewer: str = "Admin Reviewer",
        comment: str | None = None,
        *,
        role: str = "admin",
    ) -> WorkflowResult:
        """Reject all task drafts in a workflow and keep external actions blocked."""
        _require_admin_role(role)
        updated_tasks = [
            ApprovalManager.reject_task(t, reviewer=reviewer, comment=comment, role=role)
            for t in workflow.tasks
        ]
        return workflow.model_copy(
            update={
                "tasks": updated_tasks,
                "workflow_approval_status": ApprovalStatus.REJECTED,
            }
        )

    @staticmethod
    def decide_discount_authorization(
        task: TaskResult,
        authorized: bool,
        reviewer: str = "Commercial Manager",
        *,
        role: str = "admin",
    ) -> TaskResult:
        """Explicitly authorize or deny a requested commercial discount.

        This action is intentionally decoupled from ``approve_task`` so that
        approving a customer email never grants a discount implicitly.
        """
        normalized_role = _require_admin_role(role)
        if not task.discount_requested:
            raise ValueError(
                f"Task {task.task_id} does not include a discount request."
            )

        actor = reviewer.strip() or "Commercial Manager"
        new_status = (
            DiscountAuthorizationStatus.AUTHORIZED
            if authorized
            else DiscountAuthorizationStatus.DENIED
        )
        now = utc_now()
        updated_approval = task.approval.model_copy(
            update={
                "discount_authorization_status": new_status,
                "discount_decided_at": now,
                "discount_decided_by": actor,
                "audit_log": ApprovalManager._append_audit(
                    task.approval,
                    action=(
                        "DISCOUNT_AUTHORIZED" if authorized else "DISCOUNT_DENIED"
                    ),
                    actor=actor,
                    role=normalized_role,
                ),
            }
        )
        updated_task = task.model_copy(update={"approval": updated_approval})
        logger.info(
            "Task %s DISCOUNT %s by %s at %s | draft_status=%s",
            updated_task.task_id,
            new_status.value,
            actor,
            now.isoformat(),
            updated_approval.status.value,
        )
        return updated_task

    @staticmethod
    def assert_external_dispatch_allowed(task: TaskResult) -> None:
        """Guardrail ensuring no automated sending or publishing can ever execute."""
        if task.approval.status != ApprovalStatus.APPROVED:
            raise ExternalActionBlockedError(
                f"Task '{task.task_id}' cannot be dispatched: current status is "
                f"'{task.approval.status.value}'. Human approval is mandatory."
            )
        if (
            task.discount_requested
            and task.approval.discount_authorization_status
            != DiscountAuthorizationStatus.AUTHORIZED
        ):
            raise ExternalActionBlockedError(
                f"Task '{task.task_id}' contains a discount request that has NOT been "
                f"separately authorized by a human "
                f"(status: '{task.approval.discount_authorization_status.value}')."
            )
        raise ExternalActionBlockedError(
            "Automated sending and publishing are disabled by policy. "
            "A human operator must manually copy and dispatch the approved content."
        )

    @staticmethod
    def is_ready_for_manual_dispatch(task: TaskResult) -> bool:
        """Return True only if draft is approved and any discount is resolved."""
        if task.approval.status != ApprovalStatus.APPROVED:
            return False
        if task.discount_requested and (
            task.approval.discount_authorization_status
            == DiscountAuthorizationStatus.PENDING
        ):
            return False
        return True
