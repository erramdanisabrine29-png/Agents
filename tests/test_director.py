"""Unit tests for the Director Agent deterministic routing and verification."""

from __future__ import annotations

import pytest

from agents.director import DirectorAgent
from config.settings import MANDATORY_SCENARIOS
from core.models import (
    AgentName,
    CommercialAgentOutput,
    ExecutionMode,
    TaskType,
    VehicleAgentOutput,
)


def test_scenario_1_routes_solar_quote_to_commercial() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]

    plan = director.plan(request)

    assert len(plan.tasks) == 1
    assert plan.tasks[0].assigned_agent == AgentName.COMMERCIAL
    assert plan.tasks[0].task_type == TaskType.QUOTATION
    assert plan.tasks[0].requires_discount_authorization is False
    assert plan.routing_source == "deterministic"


def test_scenario_2_routes_vehicle_sale_to_vehicle_agent() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 2 — Vehicle Sale"]["request"]

    plan = director.plan(request)

    assert len(plan.tasks) == 1
    assert plan.tasks[0].assigned_agent == AgentName.VEHICLE_SALES
    assert plan.tasks[0].task_type == TaskType.VEHICLE_SALE


def test_scenario_3_splits_multi_task_request_independently() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 3 — Multiple Tasks"]["request"]

    plan = director.plan(request)

    assert len(plan.tasks) == 2
    assert plan.tasks[0].assigned_agent == AgentName.COMMERCIAL
    assert plan.tasks[0].task_type == TaskType.QUOTATION
    assert plan.tasks[1].assigned_agent == AgentName.VEHICLE_SALES
    assert plan.tasks[1].task_type == TaskType.TRAILER_SALE


def test_scenario_4_detects_20_percent_discount_safeguard() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 4 — Discount Authorization"]["request"]

    plan = director.plan(request)

    assert len(plan.tasks) == 1
    task = plan.tasks[0]
    assert task.assigned_agent == AgentName.COMMERCIAL
    assert task.task_type == TaskType.DISCOUNT
    assert task.requires_discount_authorization is True
    assert task.requested_discount_percent == 20.0
    assert any("discount" in w.lower() for w in plan.global_warnings)


def test_empty_request_raises_value_error() -> None:
    director = DirectorAgent()
    with pytest.raises(ValueError, match="empty"):
        director.plan("   ")


def test_director_verification_catches_invented_price() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 1 — Solar Panel Quotation"]["request"]
    plan = director.plan(request)
    bad_output = CommercialAgentOutput(
        subject="Devis panneaux solaires",
        draft_response="Bonjour Paul Martin, le prix estimé est de 14 500 € TTC.",
        available_information=["Toit 60 m²"],
        missing_information=["Consommation électrique"],
    )

    verification = director.verify(
        task=plan.tasks[0],
        output=bad_output,
        original_request=request,
        mode=ExecutionMode.DEMO,
    )

    assert verification.verified is False
    assert verification.no_hallucination_check_passed is False
    assert any("14 500 €" in w for w in verification.warnings)


def test_director_verification_catches_auto_accepted_discount() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 4 — Discount Authorization"]["request"]
    plan = director.plan(request)
    bad_output = CommercialAgentOutput(
        subject="Votre remise",
        draft_response="Bonjour M. Petit, nous acceptons votre remise de 20 % immédiatement.",
        available_information=["Client : M. Petit"],
        missing_information=["Référence du devis"],
        discount_requested=True,
        requested_discount_percent=20.0,
    )

    verification = director.verify(
        task=plan.tasks[0],
        output=bad_output,
        original_request=request,
        mode=ExecutionMode.DEMO,
    )

    assert verification.verified is False
    assert verification.discount_safeguard_passed is False


def test_director_verification_adds_missing_vehicle_fields_if_omitted() -> None:
    director = DirectorAgent()
    request = MANDATORY_SCENARIOS["Scenario 2 — Vehicle Sale"]["request"]
    plan = director.plan(request)
    incomplete_ad = VehicleAgentOutput(
        ad_title="Renault Trafic 2019",
        ad_content="À vendre : Renault Trafic 2019, 120 000 km. Détails à compléter.",
        asset_category="vehicle",
        available_information=["Renault Trafic", "2019", "120 000 km"],
        missing_information=[],
    )

    verification = director.verify(
        task=plan.tasks[0],
        output=incomplete_ad,
        original_request=request,
        mode=ExecutionMode.DEMO,
    )

    assert any("Prix" in m for m in verification.additional_missing_information)
    assert any("État" in m for m in verification.additional_missing_information)
