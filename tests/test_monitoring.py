"""Tests for JSON persistence, RBAC approval controls, and test case wf-78acdcomf."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.approval import (
    ApprovalManager,
    ExternalActionBlockedError,
    UnauthorizedAdminActionError,
)
from core.models import AgentName, ApprovalStatus, ExecutionMode, TaskType
from core.storage import WorkflowStore
from core.workflow import BusinessAssistantWorkflow

WF_78_ID = "wf-78acdcomf"
WF_78_REQUEST = (
    "Mme Durand ne veut pas être devis pour son hangar. Et vends aussi la vieille remorque."
)


def test_wf_78acdcomf_splits_tasks_persists_json_and_tracks_duration(
    tmp_path: Path,
) -> None:
    store = WorkflowStore(storage_dir=tmp_path)
    engine = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO, store=store)

    result = engine.process_request(WF_78_REQUEST, workflow_id=WF_78_ID)

    assert result.workflow_id == WF_78_ID
    assert result.error is None
    assert result.execution_duration_ms is not None
    assert result.execution_duration_ms >= 0
    assert len(result.tasks) == 2

    quote_task, trailer_task = result.tasks
    assert quote_task.assigned_agent == AgentName.COMMERCIAL
    assert quote_task.task_type == TaskType.QUOTATION
    assert trailer_task.assigned_agent == AgentName.VEHICLE_SALES
    assert trailer_task.task_type == TaskType.TRAILER_SALE
    assert len(quote_task.missing_information) > 0
    assert len(trailer_task.missing_information) > 0
    # Ambiguous/negated wording must be flagged for human attention
    assert any("negated" in w.lower() or "ambiguous" in w.lower() for w in quote_task.warnings)

    # Confirm persisted on disk & listed cleanly
    persisted = store.list_workflows()
    assert len(persisted) == 1
    assert persisted[0].workflow_id == WF_78_ID


def test_raw_json_preserved_verbatim_with_nulls_and_extra_fields(
    tmp_path: Path,
) -> None:
    store = WorkflowStore(storage_dir=tmp_path)
    engine = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO, store=store)
    original = engine.process_request(WF_78_REQUEST, workflow_id=WF_78_ID)

    raw_dict = original.model_dump(mode="json")
    raw_dict["custom_metadata"] = {"source": "crm", "nullable_field": None, "tags": ["a", "b"]}
    store.import_raw_json(json.dumps(raw_dict, ensure_ascii=False))

    # Even after an Admin approves a task, the raw JSON snapshot stays unmodified
    loaded = store.load_workflow(WF_78_ID)
    assert loaded is not None
    updated = ApprovalManager.approve_task(loaded.tasks[0], reviewer="Lead Admin", role="admin")
    updated_wf = loaded.model_copy(update={"tasks": [updated, loaded.tasks[1]]})
    store.save_workflow(updated_wf)

    raw_after = store.load_raw_json(WF_78_ID)
    assert isinstance(raw_after, dict)
    assert raw_after["custom_metadata"] == {"source": "crm", "nullable_field": None, "tags": ["a", "b"]}
    assert raw_after["tasks"][0]["approval"]["status"] == ApprovalStatus.PENDING.value


def test_viewer_role_blocked_on_all_approval_mutations(tmp_path: Path) -> None:
    store = WorkflowStore(storage_dir=tmp_path)
    engine = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO, store=store)
    wf = engine.process_request(WF_78_REQUEST, workflow_id=WF_78_ID)
    task = wf.tasks[0]

    with pytest.raises(UnauthorizedAdminActionError):
        ApprovalManager.approve_task(task, reviewer="Guest", role="viewer")

    with pytest.raises(UnauthorizedAdminActionError):
        ApprovalManager.reject_task(task, reviewer="Guest", role="viewer")

    with pytest.raises(UnauthorizedAdminActionError):
        ApprovalManager.request_modification(task, reviewer="Guest", comment="Fix", role="viewer")

    with pytest.raises(UnauthorizedAdminActionError):
        ApprovalManager.approve_workflow(wf, reviewer="Guest", role="viewer")

    with pytest.raises(UnauthorizedAdminActionError):
        ApprovalManager.reject_workflow(wf, reviewer="Guest", role="viewer")


def test_request_modification_and_workflow_approval_keep_dispatch_blocked(
    tmp_path: Path,
) -> None:
    store = WorkflowStore(storage_dir=tmp_path)
    engine = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO, store=store)
    wf = engine.process_request(WF_78_REQUEST, workflow_id=WF_78_ID)

    # Empty comment rejected
    with pytest.raises(ValueError, match="comment is required"):
        ApprovalManager.request_modification(wf.tasks[0], reviewer="Admin", comment="  ", role="admin")

    mod_task = ApprovalManager.request_modification(
        wf.tasks[0],
        reviewer="Admin",
        comment="Confirm whether Mme Durand actually declined a quote.",
        role="admin",
    )
    assert mod_task.approval.status == ApprovalStatus.MODIFICATION_REQUESTED
    assert len(mod_task.approval.audit_log) == 1
    assert mod_task.approval.audit_log[0].action == "MODIFICATION_REQUESTED"

    wf_after_mod = wf.model_copy(update={"tasks": [mod_task, wf.tasks[1]]})
    assert wf_after_mod.overall_approval_status == ApprovalStatus.MODIFICATION_REQUESTED
    assert wf_after_mod.has_pending_approvals is True

    # Approve complete workflow
    approved_wf = ApprovalManager.approve_workflow(
        wf_after_mod,
        reviewer="Admin",
        comment="Validated both drafts for manual handling.",
        role="admin",
    )
    assert approved_wf.overall_approval_status == ApprovalStatus.APPROVED
    assert all(t.approval.status == ApprovalStatus.APPROVED for t in approved_wf.tasks)
    assert all(t.approval.external_action_blocked is True for t in approved_wf.tasks)

    # Automatic external action remains strictly blocked
    for t in approved_wf.tasks:
        with pytest.raises(ExternalActionBlockedError, match="disabled by policy"):
            ApprovalManager.assert_external_dispatch_allowed(t)


def test_storage_rejects_path_traversal_workflow_id(tmp_path: Path) -> None:
    store = WorkflowStore(storage_dir=tmp_path)
    with pytest.raises(ValueError, match="Invalid workflow_id"):
        store.load_workflow("../secrets")
