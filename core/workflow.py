"""End-to-end multi-agent workflow orchestrator."""

from __future__ import annotations

import logging
import time
from uuid import uuid4

from agents.commercial import CommercialAgent
from agents.director import DirectorAgent
from agents.vehicle import VehicleSalesAgent
from config.settings import Settings, get_settings
from core.approval import ApprovalManager
from core.llm_client import LLMServiceError, StructuredLLMClient, create_llm_client
from core.models import (
    AgentName,
    CommercialAgentOutput,
    ExecutionMode,
    TaskResult,
    VehicleAgentOutput,
    WorkflowResult,
    WorkflowStepTrace,
)
from core.storage import WorkflowStore

logger = logging.getLogger(__name__)


class BusinessAssistantWorkflow:
    """Coordinates Customer Request -> Director -> Agents -> Verification -> Human Approval."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        llm_client: StructuredLLMClient | None = None,
        execution_mode: ExecutionMode | None = None,
        store: WorkflowStore | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._store = store

        if execution_mode is not None:
            self._mode = execution_mode
        elif llm_client is not None:
            self._mode = ExecutionMode.LIVE
        else:
            self._mode = (
                ExecutionMode.DEMO
                if self._settings.is_demo_mode
                else ExecutionMode.LIVE
            )

        self._llm_client: StructuredLLMClient | None = llm_client
        self._init_error: str | None = None
        if self._mode == ExecutionMode.LIVE and self._llm_client is None:
            try:
                self._llm_client = create_llm_client(self._settings)
            except LLMServiceError as exc:
                self._init_error = str(exc)

        self._director = DirectorAgent(llm_client=self._llm_client)
        self._commercial = CommercialAgent(llm_client=self._llm_client)
        self._vehicle = VehicleSalesAgent(llm_client=self._llm_client)

    @property
    def mode(self) -> ExecutionMode:
        return self._mode

    @property
    def provider_label(self) -> str:
        if self._mode == ExecutionMode.DEMO:
            return "DEMO MODE"
        if self._llm_client is not None:
            return getattr(self._llm_client, "provider_label", "LIVE AI API")
        if self._settings.resolved_provider == "gemini":
            return "GOOGLE GEMINI API"
        return "OPENAI RESPONSES API"

    @property
    def init_error(self) -> str | None:
        return self._init_error

    @property
    def model_name(self) -> str:
        if self._mode == ExecutionMode.DEMO:
            return "demo-deterministic-engine"
        if self._llm_client is not None:
            return self._llm_client.model
        if self._settings.resolved_provider == "gemini":
            return self._settings.gemini_model
        return self._settings.openai_model

    def process_request(
        self,
        customer_request: str,
        *,
        workflow_id: str | None = None,
    ) -> WorkflowResult:
        """Execute the full multi-agent pipeline for a customer request."""
        cleaned_request = customer_request.strip()
        if not cleaned_request:
            raise ValueError("Please enter a customer request before processing.")

        started_at = time.perf_counter()
        resolved_wf_id = (workflow_id or f"wf-{uuid4().hex[:8]}").strip()
        if self._init_error:
            result = WorkflowResult(
                workflow_id=resolved_wf_id,
                original_request=cleaned_request,
                execution_mode=self._mode,
                model_used=self.model_name,
                intent_summary="Configuration check failed before agent execution.",
                tasks=[],
                trace=[
                    WorkflowStepTrace(
                        stage="Provider Configuration",
                        actor="System",
                        status="failed",
                        detail=self._init_error,
                    )
                ],
                warnings=[],
                error=self._init_error,
                execution_duration_ms=round((time.perf_counter() - started_at) * 1000, 2),
            )
            if self._store is not None:
                self._store.save_workflow(result)
            return result
        trace: list[WorkflowStepTrace] = []
        warnings: list[str] = []

        if self._mode == ExecutionMode.DEMO:
            warnings.append(
                "DEMO MODE ACTIVE: No OpenAI API key is configured. Outputs below are "
                "deterministic simulations for UI and workflow testing — not real AI calls."
            )

        trace.append(
            WorkflowStepTrace(
                stage="Customer Request",
                actor="Customer",
                status="completed",
                detail=f"Received request ({len(cleaned_request)} characters).",
            )
        )

        # Step 1: Director analysis and deterministic task routing
        plan = self._director.plan(cleaned_request)
        warnings.extend(plan.global_warnings)
        trace.append(
            WorkflowStepTrace(
                stage="Director Analysis & Routing",
                actor=AgentName.DIRECTOR.value,
                status="completed",
                detail=plan.intent_summary,
            )
        )

        task_results: list[TaskResult] = []
        for planned_task in plan.tasks:
            task_started_at = time.perf_counter()
            # Step 2: Execute specialized agent
            try:
                if planned_task.assigned_agent == AgentName.COMMERCIAL:
                    raw_output: CommercialAgentOutput | VehicleAgentOutput = (
                        self._commercial.run(
                            planned_task,
                            cleaned_request,
                            self._mode,
                        )
                    )
                    output_kind = "customer_response"
                    output_title = raw_output.subject
                    generated_content = raw_output.draft_response
                    discount_requested = raw_output.discount_requested
                    discount_pct = raw_output.requested_discount_percent
                else:
                    raw_output = self._vehicle.run(
                        planned_task,
                        cleaned_request,
                        self._mode,
                    )
                    output_kind = "advertisement"
                    output_title = raw_output.ad_title
                    generated_content = raw_output.ad_content
                    discount_requested = False
                    discount_pct = None
            except LLMServiceError as exc:
                logger.error(
                    "Workflow %s failed during task %s: %s",
                    resolved_wf_id,
                    planned_task.task_id,
                    exc,
                )
                trace.append(
                    WorkflowStepTrace(
                        stage=f"Specialized Agent ({planned_task.task_id})",
                        actor=planned_task.assigned_agent.value,
                        status="failed",
                        detail=str(exc),
                    )
                )
                failed_result = WorkflowResult(
                    workflow_id=resolved_wf_id,
                    original_request=cleaned_request,
                    execution_mode=self._mode,
                    model_used=self.model_name,
                    intent_summary=plan.intent_summary,
                    tasks=task_results,
                    trace=trace,
                    warnings=warnings,
                    error=str(exc),
                    execution_duration_ms=round((time.perf_counter() - started_at) * 1000, 2),
                )
                if self._store is not None:
                    self._store.save_workflow(failed_result)
                return failed_result

            trace.append(
                WorkflowStepTrace(
                    stage=f"Specialized Agent ({planned_task.task_id})",
                    actor=planned_task.assigned_agent.value,
                    status="warning" if discount_requested else "completed",
                    detail=(
                        f"Generated {output_kind.replace('_', ' ')} "
                        f"('{planned_task.title}')."
                    ),
                )
            )

            # Step 3: Director verification
            try:
                verification = self._director.verify(
                    task=planned_task,
                    output=raw_output,
                    original_request=cleaned_request,
                    mode=self._mode,
                )
            except LLMServiceError as exc:
                logger.error(
                    "Workflow %s failed during director verification %s: %s",
                    resolved_wf_id,
                    planned_task.task_id,
                    exc,
                )
                trace.append(
                    WorkflowStepTrace(
                        stage=f"Director Review ({planned_task.task_id})",
                        actor=AgentName.DIRECTOR.value,
                        status="failed",
                        detail=str(exc),
                    )
                )
                failed_result = WorkflowResult(
                    workflow_id=resolved_wf_id,
                    original_request=cleaned_request,
                    execution_mode=self._mode,
                    model_used=self.model_name,
                    intent_summary=plan.intent_summary,
                    tasks=task_results,
                    trace=trace,
                    warnings=warnings,
                    error=str(exc),
                    execution_duration_ms=round((time.perf_counter() - started_at) * 1000, 2),
                )
                if self._store is not None:
                    self._store.save_workflow(failed_result)
                return failed_result
            trace.append(
                WorkflowStepTrace(
                    stage=f"Director Review ({planned_task.task_id})",
                    actor=AgentName.DIRECTOR.value,
                    status="completed" if verification.verified else "warning",
                    detail=verification.summary,
                )
            )

            merged_missing = list(
                dict.fromkeys(
                    [
                        *raw_output.missing_information,
                        *verification.additional_missing_information,
                    ]
                )
            )
            merged_warnings = list(
                dict.fromkeys([*raw_output.warnings, *verification.warnings])
            )

            # Step 4: Initialize mandatory Human-in-the-Loop approval record
            approval = ApprovalManager.create_pending_record(
                requires_discount_authorization=discount_requested
            )
            task_duration_ms = round((time.perf_counter() - task_started_at) * 1000, 2)
            task_exec_status = (
                "warning"
                if (not verification.verified or merged_warnings)
                else "completed"
            )

            task_results.append(
                TaskResult(
                    task_id=planned_task.task_id,
                    original_request=cleaned_request,
                    request_segment=planned_task.extracted_request_segment,
                    task_type=planned_task.task_type,
                    title=planned_task.title,
                    assigned_agent=planned_task.assigned_agent,
                    output_kind=output_kind,
                    output_title=output_title,
                    generated_content=generated_content,
                    available_information=list(raw_output.available_information),
                    missing_information=merged_missing,
                    warnings=merged_warnings,
                    director_verification=verification,
                    approval=approval,
                    discount_requested=discount_requested,
                    requested_discount_percent=discount_pct,
                    execution_mode=self._mode,
                    execution_status=task_exec_status,
                    execution_duration_ms=task_duration_ms,
                    raw_structured_output=raw_output.model_dump(mode="json"),
                )
            )

        trace.append(
            WorkflowStepTrace(
                stage="Human Approval",
                actor="Human Reviewer",
                status="pending",
                detail=(
                    f"{len(task_results)} task(s) awaiting mandatory human approval. "
                    "Nothing has been sent or published."
                ),
            )
        )

        total_duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        logger.info(
            "Workflow %s completed in %.1fms | mode=%s | tasks=%d | awaiting_human_approval=True",
            resolved_wf_id,
            total_duration_ms,
            self._mode.value,
            len(task_results),
        )

        result = WorkflowResult(
            workflow_id=resolved_wf_id,
            original_request=cleaned_request,
            execution_mode=self._mode,
            model_used=self.model_name,
            intent_summary=plan.intent_summary,
            tasks=task_results,
            trace=trace,
            warnings=warnings,
            execution_duration_ms=total_duration_ms,
        )
        if self._store is not None:
            self._store.save_workflow(result)
        return result
