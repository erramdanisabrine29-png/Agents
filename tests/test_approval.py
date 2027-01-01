"""Unit tests for the mandatory Human-in-the-Loop approval system."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from config.settings import MANDATORY_SCENARIOS
from core.approval import ApprovalManager, ExternalActionBlockedError
from core.models import (
    ApprovalStatus,
    CommercialAgentOutput,
    DiscountAuthorizationStatus,
    ExecutionMode,
)
from core.workflow import BusinessAssistantWorkflow


def test_approve_and_reject_record_status_and_timestamp() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    result = wf.process_request(
        MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]
    )
    task = result.tasks[0]
    assert task.approval.status == ApprovalStatus.PENDING
    assert task.approval.decided_at is None

    approved = ApprovalManager.approve_task(task, reviewer="Alice")
    assert approved.approval.status == ApprovalStatus.APPROVED
    assert approved.approval.decided_by == "Alice"
    assert approved.approval.decided_at is not None
    assert approved.approval.external_action_blocked is True

    rejected = ApprovalManager.reject_task(approved, reviewer="Bob", comment="Needs edit")
    assert rejected.approval.status == ApprovalStatus.REJECTED
    assert rejected.approval.decided_by == "Bob"
    assert rejected.approval.comment == "Needs edit"
    assert rejected.approval.decided_at is not None


def test_approving_draft_never_authorizes_discount() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    result = wf.process_request(
        MANDATORY_SCENARIOS["Scenario 4 — Discount Authorization"]["request"]
    )
    task = result.tasks[0]

    approved_draft = ApprovalManager.approve_task(task, reviewer="Support Lead")
    assert approved_draft.approval.status == ApprovalStatus.APPROVED
    assert (
        approved_draft.approval.discount_authorization_status
        == DiscountAuthorizationStatus.PENDING
    )
    assert ApprovalManager.is_ready_for_manual_dispatch(approved_draft) is False

    with pytest.raises(ExternalActionBlockedError, match="separately authorized"):
        ApprovalManager.assert_external_dispatch_allowed(approved_draft)

    authorized = ApprovalManager.decide_discount_authorization(
        approved_draft,
        authorized=True,
        reviewer="Commercial Director",
    )
    assert (
        authorized.approval.discount_authorization_status
        == DiscountAuthorizationStatus.AUTHORIZED
    )
    assert authorized.approval.discount_decided_by == "Commercial Director"
    assert authorized.approval.discount_decided_at is not None
    assert ApprovalManager.is_ready_for_manual_dispatch(authorized) is True

    # Even after both approvals, automated external dispatch remains blocked by policy
    with pytest.raises(ExternalActionBlockedError, match="disabled by policy"):
        ApprovalManager.assert_external_dispatch_allowed(authorized)


def test_pending_task_blocks_external_dispatch() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    result = wf.process_request(
        MANDATORY_SCENARIOS["Scenario 2 — Vehicle Sale"]["request"]
    )
    task = result.tasks[0]

    with pytest.raises(ExternalActionBlockedError, match="Pending Approval"):
        ApprovalManager.assert_external_dispatch_allowed(task)


def test_schema_forbids_auto_approved_discount_or_external_action() -> None:
    with pytest.raises(ValidationError):
        CommercialAgentOutput(
            subject="Test",
            draft_response="Valid draft response body.",
            discount_auto_approved=True,  # type: ignore[arg-type]
        )

    with pytest.raises(ValidationError):
        CommercialAgentOutput(
            subject="Test",
            draft_response="Valid draft response body.",
            external_action_performed=True,  # type: ignore[arg-type]
        )


def test_cannot_decide_discount_on_non_discount_task() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    result = wf.process_request(
        MANDATORY_SCENARIOS["Scenario 2 — Vehicle Sale"]["request"]
    )
    with pytest.raises(ValueError, match="does not include a discount request"):
        ApprovalManager.decide_discount_authorization(result.tasks[0], authorized=False)
