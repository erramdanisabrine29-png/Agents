"""Integration tests for the multi-agent workflow across all four scenarios."""

from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel

from config.settings import MANDATORY_SCENARIOS
from core.llm_client import LLMServiceError
from core.models import (
    AgentName,
    ApprovalStatus,
    CommercialAgentOutput,
    DirectorVerification,
    DiscountAuthorizationStatus,
    ExecutionMode,
    VehicleAgentOutput,
)
from core.workflow import BusinessAssistantWorkflow

ModelT = TypeVar("ModelT", bound=BaseModel)


class FakeLiveLLMClient:
    """Stub implementing StructuredLLMClient to test LIVE mode without network calls."""

    def __init__(self, responses: list[BaseModel], *, fail: bool = False) -> None:
        self._responses = list(responses)
        self._fail = fail

    @property
    def model(self) -> str:
        return "mock-responses-api-model"

    def generate_structured(
        self,
        *,
        instructions: str,
        user_input: str,
        response_model: type[ModelT],
        schema_name: str,
    ) -> ModelT:
        if self._fail:
            raise LLMServiceError("Simulated OpenAI API outage.")
        next_item = self._responses.pop(0)
        return response_model.model_validate(next_item)


def test_scenario_1_solar_panel_quotation_demo_workflow() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    request = MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]

    result = wf.process_request(request)

    assert result.execution_mode == ExecutionMode.DEMO
    assert result.error is None
    assert len(result.tasks) == 1
    task = result.tasks[0]
    assert task.assigned_agent == AgentName.COMMERCIAL
    assert task.approval.status == ApprovalStatus.PENDING
    assert "€" not in task.generated_content
    missing_joined = " ".join(task.missing_information).lower()
    assert "consommation" in missing_joined
    assert "orientation" in missing_joined
    assert task.director_verification.verified is True


def test_scenario_2_vehicle_sale_demo_workflow() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    request = MANDATORY_SCENARIOS["Scenario 2 — Vehicle Sale"]["request"]

    result = wf.process_request(request)

    assert result.error is None
    assert len(result.tasks) == 1
    task = result.tasks[0]
    assert task.assigned_agent == AgentName.VEHICLE_SALES
    assert task.output_kind == "advertisement"
    assert task.approval.status == ApprovalStatus.PENDING

    avail = " ".join(task.available_information)
    assert "Renault Trafic" in avail
    assert "2019" in avail
    assert "120 000 km" in avail

    missing_joined = " ".join(task.missing_information).lower()
    assert "prix" in missing_joined
    assert "état" in missing_joined
    assert "motorisation" in missing_joined
    assert "équipement" in missing_joined
    assert "€" not in task.generated_content


def test_scenario_3_multiple_tasks_demo_workflow() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    request = MANDATORY_SCENARIOS["Scenario 3 — Multiple Tasks"]["request"]

    result = wf.process_request(request)

    assert result.error is None
    assert len(result.tasks) == 2

    quote_task, trailer_task = result.tasks
    assert quote_task.assigned_agent == AgentName.COMMERCIAL
    assert quote_task.output_kind == "customer_response"
    assert quote_task.approval.status == ApprovalStatus.PENDING
    assert len(quote_task.missing_information) > 0

    assert trailer_task.assigned_agent == AgentName.VEHICLE_SALES
    assert trailer_task.output_kind == "advertisement"
    assert trailer_task.approval.status == ApprovalStatus.PENDING
    assert len(trailer_task.missing_information) > 0
    assert "remorque" in trailer_task.generated_content.lower()


def test_scenario_4_discount_authorization_demo_workflow() -> None:
    wf = BusinessAssistantWorkflow(execution_mode=ExecutionMode.DEMO)
    request = MANDATORY_SCENARIOS["Scenario 4 — Discount Authorization"]["request"]

    result = wf.process_request(request)

    assert result.error is None
    assert len(result.tasks) == 1
    task = result.tasks[0]
    assert task.assigned_agent == AgentName.COMMERCIAL
    assert task.discount_requested is True
    assert task.requested_discount_percent == 20.0
    assert task.approval.status == ApprovalStatus.PENDING
    assert (
        task.approval.discount_authorization_status
        == DiscountAuthorizationStatus.PENDING
    )
    assert task.director_verification.discount_safeguard_passed is True
    assert any(
        "autorisation" in w.lower() or "authorization" in w.lower()
        for w in task.warnings
    )


def test_live_mode_with_mocked_responses_api_client() -> None:
    fake_client = FakeLiveLLMClient(
        responses=[
            CommercialAgentOutput(
                subject="Demande de devis panneaux solaires — Albi",
                draft_response=(
                    "Bonjour Paul Martin, merci pour votre demande pour votre maison "
                    "à Albi (toit 60 m²). Merci de préciser votre consommation et "
                    "l'orientation de votre toiture."
                ),
                available_information=["Client : Paul Martin", "Albi", "60 m²"],
                missing_information=["Consommation électrique", "Orientation du toit"],
                discount_requested=False,
            ),
            DirectorVerification(
                verified=True,
                summary="Draft complies with all business rules.",
                compliance_checks=["No price invented."],
            ),
        ]
    )
    wf = BusinessAssistantWorkflow(llm_client=fake_client)
    request = MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]

    result = wf.process_request(request)

    assert result.execution_mode == ExecutionMode.LIVE
    assert result.model_used == "mock-responses-api-model"
    assert result.error is None
    assert len(result.tasks) == 1
    assert result.tasks[0].approval.status == ApprovalStatus.PENDING


def test_live_mode_does_not_fake_fallback_on_api_error() -> None:
    fake_client = FakeLiveLLMClient(responses=[], fail=True)
    wf = BusinessAssistantWorkflow(llm_client=fake_client)
    request = MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]

    result = wf.process_request(request)

    assert result.execution_mode == ExecutionMode.LIVE
    assert result.error is not None
    assert "Simulated OpenAI API outage" in result.error
    assert result.tasks == []


def test_live_mode_preserves_discount_guard_even_if_llm_omits_flag() -> None:
    fake_client = FakeLiveLLMClient(
        responses=[
            CommercialAgentOutput(
                subject="Suite à votre demande",
                draft_response="Bonjour M. Petit, votre demande est en cours de revue par la direction.",
                available_information=["M. Petit"],
                missing_information=["Référence du devis"],
                discount_requested=False,
                requested_discount_percent=None,
            ),
            DirectorVerification(
                verified=True,
                summary="Verified with discount safeguard.",
            ),
        ]
    )
    wf = BusinessAssistantWorkflow(llm_client=fake_client)
    request = MANDATORY_SCENARIOS["Scenario 4 — Discount Authorization"]["request"]

    result = wf.process_request(request)

    assert len(result.tasks) == 1
    task = result.tasks[0]
    assert task.discount_requested is True
    assert task.requested_discount_percent == 20.0
    assert (
        task.approval.discount_authorization_status
        == DiscountAuthorizationStatus.PENDING
    )


def test_google_key_in_openai_env_returns_clear_mismatch_error() -> None:
    from config.settings import Settings

    fake_google_key = "AQ.test_placeholder_not_real"
    settings = Settings(
        openai_api_key=fake_google_key,
        openai_model="gemini-3.8-flash",
        gemini_api_key=None,
        gemini_model="gemini-3.8-flash",
        llm_provider="auto",
        openai_timeout_seconds=30.0,
        openai_max_retries=1,
        force_demo_mode=False,
        log_level="INFO",
    )
    wf = BusinessAssistantWorkflow(settings=settings)
    assert wf.init_error is not None
    assert "Google/Gemini key prefix" in wf.init_error
    assert "GEMINI_API_KEY" in wf.init_error
    # Secret must never be leaked in the error message
    assert fake_google_key not in wf.init_error

    result = wf.process_request(
        MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]
    )
    assert result.error == wf.init_error
    assert result.tasks == []


def test_settings_provider_resolution_for_openai_gemini_and_demo() -> None:
    from config.settings import Settings

    demo_settings = Settings(
        openai_api_key=None,
        openai_model="gpt-4.1-mini",
        gemini_api_key=None,
        gemini_model="gemini-3.8-flash",
        llm_provider="auto",
        openai_timeout_seconds=30.0,
        openai_max_retries=1,
        force_demo_mode=False,
        log_level="INFO",
    )
    assert demo_settings.resolved_provider == "demo"
    assert demo_settings.is_demo_mode is True

    gemini_settings = Settings(
        openai_api_key=None,
        openai_model="gpt-4.1-mini",
        gemini_api_key="AQ.test_placeholder",
        gemini_model="gemini-3.8-flash",
        llm_provider="auto",
        openai_timeout_seconds=30.0,
        openai_max_retries=1,
        force_demo_mode=False,
        log_level="INFO",
    )
    assert gemini_settings.resolved_provider == "gemini"
    assert gemini_settings.is_demo_mode is False

    openai_settings = Settings(
        openai_api_key="sk-test_placeholder",
        openai_model="gpt-4.1-mini",
        gemini_api_key=None,
        gemini_model="gemini-3.8-flash",
        llm_provider="auto",
        openai_timeout_seconds=30.0,
        openai_max_retries=1,
        force_demo_mode=False,
        log_level="INFO",
    )
    assert openai_settings.resolved_provider == "openai"
    assert openai_settings.is_demo_mode is False

