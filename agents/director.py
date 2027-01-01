"""Director Agent: deterministic routing layer, delegation, and output verification."""

from __future__ import annotations

import logging
import re

from core.llm_client import StructuredLLMClient
from core.models import (
    AgentName,
    CommercialAgentOutput,
    DirectorPlan,
    DirectorVerification,
    ExecutionMode,
    PlannedTask,
    TaskType,
    VehicleAgentOutput,
)

logger = logging.getLogger(__name__)

DIRECTOR_VERIFICATION_PROMPT = """You are the Director Agent reviewing a specialized agent's draft output.
Check strictly against the original customer request:
1. Ensure NO prices, technical specs, dates, warranties, or vehicle equipment were invented.
2. Ensure all critical missing information is explicitly identified.
3. If a discount was requested, verify it was NOT accepted or promised.
4. Confirm that no external message or advertisement was sent or published.
5. Keep your review concise, factual, and business-ready.
Return strictly valid JSON matching the requested schema.
"""

_MULTI_TASK_SPLIT_REGEX = re.compile(
    r"(?:(?<=[.!?])\s+(?=(?:et\s+vends?\b|et\s+vendre\b|vends?\s+aussi\b|et\s+aussi\b|and\s+sell\b|also\s+sell\b))|"
    r"\s+;\s+|"
    r",\s+(?=(?:et\s+vends?\b|vends?\s+aussi\b|and\s+sell\b)))",
    flags=re.IGNORECASE,
)

_DISCOUNT_KEYWORDS = (
    "remise",
    "réduction",
    "reduction",
    "rabais",
    "discount",
    "ristourne",
)
_TRAILER_KEYWORDS = ("remorque", "trailer")
_VEHICLE_KEYWORDS = (
    "renault",
    "trafic",
    "peugeot",
    "citroen",
    "citroën",
    "ford",
    "volkswagen",
    "mercedes",
    "voiture",
    "véhicule",
    "vehicule",
    "utilitaire",
    "fourgon",
    "camion",
    "van",
    "truck",
    "car",
)
_QUOTATION_KEYWORDS = (
    "devis",
    "panneau",
    "panneaux",
    "solaire",
    "photovoltaïque",
    "photovoltaique",
    "hangar",
    "tarif",
    "quote",
    "quotation",
    "solar",
    "installation",
    "toit",
)
_SALE_VERBS = ("vend", "vends", "vendre", "vente", "annonce", "sell", "listing", "ad")

_DISCOUNT_ACCEPTANCE_PATTERNS = (
    r"\bnous acceptons (?:la|votre) remise\b",
    r"\bremise (?:est )?accord[ée]e\b",
    r"\bremise (?:est )?accept[ée]e\b",
    r"\bc['’]est oui pour la remise\b",
    r"\bje vous accorde\b",
    r"\bwe accept (?:the|your) discount\b",
    r"\bdiscount (?:is )?approved\b",
)

_CURRENCY_AMOUNT_REGEX = re.compile(
    r"\b\d[\d\s.,\u00a0]*(?:€|(?:eur|euros?)\b)",
    flags=re.IGNORECASE,
)


def _extract_discount_percent(text: str) -> float | None:
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:%|pour\s*cent|percent)", text, flags=re.IGNORECASE)
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", "."))
        return value if 0 <= value <= 100 else None
    except ValueError:
        return None


def _has_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(kw in text for kw in keywords)


def _split_request_segments(request_text: str) -> list[str]:
    """Split compound requests containing independent tasks while keeping follow-ups attached."""
    cleaned = request_text.strip()
    if not cleaned:
        return []

    raw_parts = [p.strip() for p in _MULTI_TASK_SPLIT_REGEX.split(cleaned) if p and p.strip()]
    if len(raw_parts) > 1:
        return raw_parts

    # Secondary check: sentence contains BOTH a quotation request and a trailer/vehicle sale
    lowered = cleaned.lower()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
    if len(sentences) >= 2:
        has_quote_sent = any(_has_any(s.lower(), _QUOTATION_KEYWORDS) for s in sentences)
        has_asset_sale_sent = any(
            (_has_any(s.lower(), _TRAILER_KEYWORDS) or _has_any(s.lower(), _VEHICLE_KEYWORDS))
            and _has_any(s.lower(), _SALE_VERBS)
            for s in sentences
        )
        if has_quote_sent and has_asset_sale_sent and not _has_any(lowered, _DISCOUNT_KEYWORDS):
            grouped: list[str] = []
            for sent in sentences:
                s_low = sent.lower()
                is_sale = (
                    _has_any(s_low, _TRAILER_KEYWORDS) or _has_any(s_low, _VEHICLE_KEYWORDS)
                ) and _has_any(s_low, _SALE_VERBS)
                is_quote = _has_any(s_low, _QUOTATION_KEYWORDS)
                if is_sale or is_quote or not grouped:
                    grouped.append(sent)
                else:
                    grouped[-1] = f"{grouped[-1]} {sent}"
            if len(grouped) > 1:
                return grouped

    return [cleaned]


class DirectorAgent:
    """Central orchestrator responsible for routing, delegation, and verification."""

    def __init__(self, llm_client: StructuredLLMClient | None = None) -> None:
        self._llm_client = llm_client

    def plan(self, request_text: str) -> DirectorPlan:
        """Deterministically analyze intent, split independent tasks, and route agents."""
        cleaned = request_text.strip()
        if not cleaned:
            raise ValueError("Customer request cannot be empty.")

        segments = _split_request_segments(cleaned)
        tasks: list[PlannedTask] = []
        global_warnings: list[str] = []

        for idx, segment in enumerate(segments, start=1):
            task = self._classify_segment(task_index=idx, segment=segment)
            tasks.append(task)
            if task.requires_discount_authorization:
                pct = (
                    f"{task.requested_discount_percent:g} %"
                    if task.requested_discount_percent is not None
                    else "a"
                )
                global_warnings.append(
                    f"Discount request detected ({pct}): mandatory human authorization required. "
                    "No automatic discount acceptance is allowed."
                )

        if len(tasks) > 1:
            intent_summary = (
                f"Multi-task request detected: {len(tasks)} independent tasks "
                f"routed to {', '.join(t.assigned_agent.value for t in tasks)}."
            )
        else:
            t = tasks[0]
            intent_summary = (
                f"Single task classified as '{t.task_type.value}' and routed to "
                f"{t.assigned_agent.value}."
            )

        logger.info(
            "DirectorAgent plan created | tasks=%d | routing=deterministic | agents=%s",
            len(tasks),
            [t.assigned_agent.value for t in tasks],
        )
        return DirectorPlan(
            intent_summary=intent_summary,
            tasks=tasks,
            global_warnings=global_warnings,
            routing_source="deterministic",
        )

    @staticmethod
    def _classify_segment(task_index: int, segment: str) -> PlannedTask:
        lowered = segment.lower()
        task_id = f"task-{task_index}"

        # Priority 1: Discount requests MUST always trigger authorization safeguard
        if _has_any(lowered, _DISCOUNT_KEYWORDS):
            pct = _extract_discount_percent(segment)
            pct_label = f" ({pct:g}%)" if pct is not None else ""
            return PlannedTask(
                task_id=task_id,
                task_type=TaskType.DISCOUNT,
                assigned_agent=AgentName.COMMERCIAL,
                title=f"Discount Authorization Request{pct_label}",
                extracted_request_segment=segment,
                reasoning=(
                    "Detected commercial discount keywords; routed to Commercial Agent "
                    "with mandatory human discount authorization safeguard."
                ),
                requires_discount_authorization=True,
                requested_discount_percent=pct,
            )

        # Priority 2: Trailer sale advertisement
        if _has_any(lowered, _TRAILER_KEYWORDS):
            return PlannedTask(
                task_id=task_id,
                task_type=TaskType.TRAILER_SALE,
                assigned_agent=AgentName.VEHICLE_SALES,
                title="Trailer Sale Advertisement",
                extracted_request_segment=segment,
                reasoning=(
                    "Detected trailer sale request; routed to Vehicle Sales Agent "
                    "to draft an advertisement without inventing missing details."
                ),
            )

        # Priority 3: Vehicle sale advertisement
        has_km = bool(re.search(r"\b\d[\d\s.]*\s*km\b", lowered))
        if _has_any(lowered, _VEHICLE_KEYWORDS) or (has_km and _has_any(lowered, _SALE_VERBS)):
            return PlannedTask(
                task_id=task_id,
                task_type=TaskType.VEHICLE_SALE,
                assigned_agent=AgentName.VEHICLE_SALES,
                title="Vehicle Sale Advertisement",
                extracted_request_segment=segment,
                reasoning=(
                    "Detected vehicle sale request; routed to Vehicle Sales Agent "
                    "to draft an advertisement using only verified facts."
                ),
            )

        # Priority 4: Quotation request
        if _has_any(lowered, _QUOTATION_KEYWORDS):
            return PlannedTask(
                task_id=task_id,
                task_type=TaskType.QUOTATION,
                assigned_agent=AgentName.COMMERCIAL,
                title="Customer Quotation Response",
                extracted_request_segment=segment,
                reasoning=(
                    "Detected quotation keywords; routed to Commercial Agent "
                    "to request missing details without inventing prices."
                ),
            )

        # Default fallback: safe commercial handling
        return PlannedTask(
            task_id=task_id,
            task_type=TaskType.GENERAL_COMMERCIAL,
            assigned_agent=AgentName.COMMERCIAL,
            title="General Customer Response",
            extracted_request_segment=segment,
            reasoning=(
                "No specialized vehicle/discount pattern matched; routed to "
                "Commercial Agent for safe human-reviewed drafting."
            ),
        )

    def verify(
        self,
        *,
        task: PlannedTask,
        output: CommercialAgentOutput | VehicleAgentOutput,
        original_request: str,
        mode: ExecutionMode,
    ) -> DirectorVerification:
        """Verify specialized agent output against strict business rules."""
        deterministic = self._deterministic_verify(
            task=task,
            output=output,
            original_request=original_request,
        )

        if mode == ExecutionMode.LIVE and self._llm_client is not None:
            ai_prompt = (
                f"Original customer request:\n{original_request}\n\n"
                f"Task segment:\n{task.extracted_request_segment}\n"
                f"Assigned agent: {task.assigned_agent.value}\n"
                f"Requires discount authorization: {task.requires_discount_authorization}\n\n"
                f"Agent structured output (JSON):\n{output.model_dump_json(indent=2)}\n"
            )
            ai_review = self._llm_client.generate_structured(
                instructions=DIRECTOR_VERIFICATION_PROMPT,
                user_input=ai_prompt,
                response_model=DirectorVerification,
                schema_name="director_verification",
            )
            # Deterministic hard checks always override AI optimism
            merged_warnings = list(
                dict.fromkeys([*deterministic.warnings, *ai_review.warnings])
            )
            merged_checks = list(
                dict.fromkeys(
                    [*deterministic.compliance_checks, *ai_review.compliance_checks]
                )
            )
            merged_missing = list(
                dict.fromkeys(
                    [
                        *deterministic.additional_missing_information,
                        *ai_review.additional_missing_information,
                    ]
                )
            )
            return DirectorVerification(
                verified=deterministic.verified and ai_review.verified,
                summary=ai_review.summary if deterministic.verified else deterministic.summary,
                compliance_checks=merged_checks,
                additional_missing_information=merged_missing,
                warnings=merged_warnings,
                no_hallucination_check_passed=(
                    deterministic.no_hallucination_check_passed
                    and ai_review.no_hallucination_check_passed
                ),
                discount_safeguard_passed=(
                    deterministic.discount_safeguard_passed
                    and ai_review.discount_safeguard_passed
                ),
                requires_human_attention=True,
            )

        return deterministic

    @staticmethod
    def _deterministic_verify(
        *,
        task: PlannedTask,
        output: CommercialAgentOutput | VehicleAgentOutput,
        original_request: str,
    ) -> DirectorVerification:
        checks: list[str] = []
        warnings: list[str] = []
        extra_missing: list[str] = []
        no_hallucination_ok = True
        discount_ok = True

        # 1. External action lock
        if output.external_action_performed is False:
            checks.append("PASS — No external message sent or advertisement published.")
        else:
            warnings.append("FAIL — External action flag violated.")

        # 2. Price hallucination check
        generated_text = (
            output.draft_response
            if isinstance(output, CommercialAgentOutput)
            else output.ad_content
        )
        request_prices = set(_CURRENCY_AMOUNT_REGEX.findall(original_request))
        generated_prices = set(_CURRENCY_AMOUNT_REGEX.findall(generated_text))
        invented_prices = generated_prices - request_prices
        if invented_prices:
            no_hallucination_ok = False
            warnings.append(
                f"Potential invented price(s) detected: {', '.join(sorted(invented_prices))}."
            )
        else:
            checks.append("PASS — No invented currency prices detected.")

        # 3. Missing information check
        if output.missing_information:
            checks.append(
                f"PASS — {len(output.missing_information)} missing information item(s) flagged."
            )
        else:
            warnings.append(
                "Review carefully: no missing information items were reported."
            )

        # 4. Discount safeguard check
        if task.requires_discount_authorization:
            lowered_gen = generated_text.lower()
            accepted_match = any(
                re.search(pat, lowered_gen) for pat in _DISCOUNT_ACCEPTANCE_PATTERNS
            )
            if isinstance(output, CommercialAgentOutput) and output.discount_auto_approved:
                discount_ok = False
            if accepted_match:
                discount_ok = False
                warnings.append(
                    "CRITICAL — Draft text appears to accept a discount without human authorization!"
                )
            else:
                checks.append(
                    "PASS — Discount was NOT automatically accepted; human authorization required."
                )
            warnings.append(
                "Reminder: approving the draft message does NOT authorize granting the discount."
            )

        # 5. Domain-specific missing info completeness nudge & ambiguity check
        lowered_req = task.extracted_request_segment.lower()
        if re.search(r"\bne\s+(?:veut|souhaite|demande)\s+pas\b|\bnot\s+want\b", lowered_req):
            warnings.append(
                "Ambiguous or negated wording detected in request segment — confirm customer intent manually before approving."
            )
        existing_missing_text = " ".join(output.missing_information).lower()
        if "solaire" in lowered_req or "panneau" in lowered_req:
            if "consommation" not in existing_missing_text and "consumption" not in existing_missing_text:
                extra_missing.append("Consommation électrique annuelle (kWh)")
            if "orientation" not in existing_missing_text:
                extra_missing.append("Orientation et inclinaison de la toiture")
        if task.task_type == TaskType.VEHICLE_SALE:
            if "prix" not in existing_missing_text and "price" not in existing_missing_text:
                extra_missing.append("Prix de vente souhaité")
            if "état" not in existing_missing_text and "etat" not in existing_missing_text and "condition" not in existing_missing_text:
                extra_missing.append("État général du véhicule")

        verified = no_hallucination_ok and discount_ok
        summary = (
            "Director verification passed. Ready for mandatory human approval."
            if verified
            else "Director verification flagged compliance warnings requiring immediate human review."
        )

        return DirectorVerification(
            verified=verified,
            summary=summary,
            compliance_checks=checks,
            additional_missing_information=extra_missing,
            warnings=warnings,
            no_hallucination_check_passed=no_hallucination_ok,
            discount_safeguard_passed=discount_ok,
            requires_human_attention=True,
        )
