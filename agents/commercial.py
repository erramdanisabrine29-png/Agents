"""Commercial Agent: quotations, customer responses, and discount safeguards."""

from __future__ import annotations

import logging
import re

from core.llm_client import StructuredLLMClient
from core.models import CommercialAgentOutput, ExecutionMode, PlannedTask, TaskType

logger = logging.getLogger(__name__)

COMMERCIAL_SYSTEM_PROMPT = """You are the Commercial Agent of a French business assistant team.
Your job is to draft professional, polite, concise customer responses in French
(unless the customer writes in English, in which case match their language).

MANDATORY BUSINESS RULES:
1. NEVER invent prices, quotation amounts, delivery dates, warranties, technical specs, or company policies.
2. Explicitly list every concrete fact found in the request under `available_information`.
3. Explicitly list every missing detail required to prepare an accurate quote or answer under `missing_information`.
4. If the customer asks for a discount:
   - Set `discount_requested` to true and extract `requested_discount_percent` if specified.
   - NEVER accept, promise, or approve the discount.
   - State politely that the request has been noted and must be reviewed and validated by management/direction.
   - Add a clear warning stating human commercial authorization is required.
   - Always keep `discount_auto_approved` = false.
5. Always keep `external_action_performed` = false. You only prepare drafts for human approval.
6. Return strictly valid JSON matching the requested schema.
"""


def _extract_customer_name(text: str) -> str | None:
    """Best-effort extraction of common French/English customer names from request text."""
    patterns = [
        r"\b(M\.\s*[A-ZÀ-ÖØ-Ý][a-zà-öø-ÿ]+)",
        r"\b(Mme\.?\s*[A-ZÀ-ÖØ-Ý][a-zà-öø-ÿ]+)",
        r"\b(Paul\s+Martin)\b",
        r"(?:Cordialement[,\s]+|[.\n]\s*)([A-ZÀ-ÖØ-Ý][a-zà-öø-ÿ]+\s+[A-ZÀ-ÖØ-Ý][a-zà-öø-ÿ]+)\s*$",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip()
    return None


def _extract_surface_m2(text: str) -> str | None:
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*m(?:²|2)\b", text, flags=re.IGNORECASE)
    if match:
        return f"{match.group(1)} m²"
    return None


def _extract_location(text: str) -> str | None:
    match = re.search(r"\b(?:à|a|in)\s+([A-ZÀ-ÖØ-Ý][a-zà-öø-ÿ-]+)\b", text)
    if match:
        return match.group(1).strip()
    return None


class CommercialAgent:
    """Handles customer inquiries, quotation requests, and discount drafts."""

    def __init__(self, llm_client: StructuredLLMClient | None = None) -> None:
        self._llm_client = llm_client

    def run(
        self,
        task: PlannedTask,
        original_request: str,
        mode: ExecutionMode,
    ) -> CommercialAgentOutput:
        """Process a commercial task using OpenAI Responses API or labeled Demo Mode."""
        logger.info(
            "CommercialAgent executing task %s | type=%s | mode=%s",
            task.task_id,
            task.task_type.value,
            mode.value,
        )

        if mode == ExecutionMode.LIVE:
            if self._llm_client is None:
                raise RuntimeError(
                    "CommercialAgent requires an OpenAI client in LIVE mode."
                )
            prompt = (
                f"Original customer request:\n{original_request}\n\n"
                f"Assigned task segment:\n{task.extracted_request_segment}\n\n"
                f"Task type: {task.task_type.value}\n"
                f"Discount authorization required (from Director): "
                f"{task.requires_discount_authorization}\n"
                f"Requested discount percent (from Director): "
                f"{task.requested_discount_percent}\n"
            )
            output = self._llm_client.generate_structured(
                instructions=COMMERCIAL_SYSTEM_PROMPT,
                user_input=prompt,
                response_model=CommercialAgentOutput,
                schema_name="commercial_agent_output",
            )
            return self._enforce_hard_guards(output, task)

        return self._run_demo(task, original_request)

    @staticmethod
    def _enforce_hard_guards(
        output: CommercialAgentOutput,
        task: PlannedTask,
    ) -> CommercialAgentOutput:
        """Guarantee deterministic business flags can never be cleared by LLM output."""
        warnings = list(output.warnings)
        discount_requested = (
            output.discount_requested or task.requires_discount_authorization
        )
        requested_pct = (
            output.requested_discount_percent
            if output.requested_discount_percent is not None
            else task.requested_discount_percent
        )

        if discount_requested:
            pct_label = f"{requested_pct:g} %" if requested_pct is not None else "requested"
            warning_msg = (
                f"Commercial discount ({pct_label}) requires explicit human authorization. "
                "Approving this draft response does NOT authorize the discount."
            )
            if not any("authorization" in w.lower() or "autorisation" in w.lower() for w in warnings):
                warnings.append(warning_msg)

        return output.model_copy(
            update={
                "discount_requested": discount_requested,
                "requested_discount_percent": requested_pct,
                "discount_auto_approved": False,
                "external_action_performed": False,
                "warnings": warnings,
            }
        )

    def _run_demo(
        self,
        task: PlannedTask,
        original_request: str,
    ) -> CommercialAgentOutput:
        """Deterministic labeled Demo Mode generator (used ONLY when no API key is set)."""
        text = task.extracted_request_segment or original_request
        lowered = text.lower()
        name = _extract_customer_name(text) or _extract_customer_name(original_request)
        salutation = f"Bonjour {name}," if name else "Bonjour,"

        # Scenario 4 / Discount requests
        if task.task_type == TaskType.DISCOUNT or task.requires_discount_authorization:
            pct = task.requested_discount_percent
            pct_str = f"{pct:g} %" if pct is not None else "commerciale"
            available = []
            if name:
                available.append(f"Client : {name}")
            available.append(f"Demande de remise : {pct_str}")
            if "devis" in lowered:
                available.append("Objet concerné : devis en cours (référence non précisée)")

            missing = [
                "Numéro ou référence exacte du devis concerné",
                "Montant initial HT/TTC du devis",
                "Justification commerciale de la remise demandée",
                "Décision écrite de la direction commerciale",
            ]
            warnings = [
                f"[DEMO] Remise de {pct_str} détectée : aucune acceptation automatique n'est autorisée.",
                "L'approbation de ce projet de réponse NE VAUT PAS autorisation d'accorder la remise.",
            ]
            draft = (
                f"{salutation}\n\n"
                f"Nous accusons bonne réception de votre demande de remise de {pct_str} "
                "concernant votre devis.\n\n"
                "À ce stade, je ne peux pas confirmer ni accepter cette remise immédiatement, "
                "car toute remise exceptionnelle doit être étudiée et validée par la direction.\n\n"
                "Afin de faciliter le traitement de votre dossier, pourriez-vous nous confirmer "
                "la référence du devis concerné ? Nous reviendrons vers vous dès que la décision "
                "aura été prise.\n\n"
                "Cordialement,\n"
                "Le service commercial\n"
                "[Brouillon généré en Mode Démo — en attente de validation humaine]"
            )
            return CommercialAgentOutput(
                subject=f"Votre demande de remise de {pct_str} — en cours d'examen",
                draft_response=draft,
                available_information=available,
                missing_information=missing,
                warnings=warnings,
                discount_requested=True,
                requested_discount_percent=pct,
                discount_auto_approved=False,
                external_action_performed=False,
            )

        # Scenario 1 / Solar panel quotation
        if "solaire" in lowered or "panneau" in lowered or "solar" in lowered:
            surface = _extract_surface_m2(text) or _extract_surface_m2(original_request)
            location = _extract_location(text) or _extract_location(original_request)
            available = ["Projet : devis pour panneaux solaires"]
            if name:
                available.append(f"Client : {name}")
            if location:
                available.append(f"Localisation : {location}")
            if "maison" in lowered:
                available.append("Type de bâtiment : maison")
            if surface:
                available.append(f"Surface de toiture annoncée : {surface}")

            missing = [
                "Consommation électrique annuelle (kWh) ou factures récentes",
                "Orientation et inclinaison de la toiture",
                "Type de couverture (tuiles, ardoise, bac acier...) et état général",
                "Présence éventuelle d'ombrages (arbres, bâtiments voisins)",
                "Type de raccordement souhaité (autoconsommation, revente du surplus, batterie)",
                "Adresse complète et coordonnées de contact (email / téléphone)",
            ]
            draft = (
                f"{salutation}\n\n"
                "Nous vous remercions pour votre demande de devis concernant l'installation "
                "de panneaux solaires"
                + (f" pour votre maison située à {location}" if location else "")
                + (f" (surface de toiture indiquée : {surface})" if surface else "")
                + ".\n\n"
                "Aucun tarif ne peut être communiqué à ce stade sans étude technique préalable. "
                "Afin d'établir une proposition précise et adaptée, pourriez-vous nous transmettre "
                "les informations suivantes :\n"
                "- Votre consommation électrique annuelle (en kWh ou copie de vos dernières factures) ;\n"
                "- L'orientation et l'inclinaison de votre toiture ;\n"
                "- Le matériau de couverture et la présence éventuelle de zones d'ombre ;\n"
                "- Votre objectif (autoconsommation, revente du surplus, stockage par batterie) ;\n"
                "- Vos coordonnées complètes pour organiser une étude.\n\n"
                "Dès réception de ces éléments, notre équipe préparera votre devis détaillé.\n\n"
                "Cordialement,\n"
                "Le service commercial\n"
                "[Brouillon généré en Mode Démo — en attente de validation humaine]"
            )
            return CommercialAgentOutput(
                subject="Demande de devis panneaux solaires — informations complémentaires",
                draft_response=draft,
                available_information=available,
                missing_information=missing,
                warnings=[
                    "[DEMO] Réponse simulée sans appel API OpenAI. Aucun prix n'a été inventé."
                ],
                discount_requested=False,
                discount_auto_approved=False,
                external_action_performed=False,
            )

        # Scenario 3 (part 1) / Hangar quotation
        if "hangar" in lowered:
            available = ["Projet : demande de devis pour un hangar"]
            if name:
                available.append(f"Client : {name}")
            missing = [
                "Localisation exacte du site",
                "Dimensions et surface du hangar (longueur, largeur, hauteur)",
                "Nature exacte des travaux demandés (construction, rénovation, toiture, photovoltaïque, etc.)",
                "Usage prévu du hangar et contraintes d'accès chantier",
                "Délai souhaité et budget indicatif (facultatif)",
                "Coordonnées de contact (téléphone / email)",
            ]
            draft = (
                f"{salutation}\n\n"
                "Nous avons bien pris note de votre demande de devis concernant votre hangar.\n\n"
                "Afin de préparer une estimation fiable et sans approximation tarifaire, "
                "pourriez-vous nous préciser :\n"
                "- L'adresse ou la commune du site ;\n"
                "- La nature exacte des travaux envisagés (construction, couverture, aménagement, solaire, etc.) ;\n"
                "- Les dimensions estimées du hangar et son usage principal ;\n"
                "- Vos délais souhaités ainsi que vos coordonnées complètes.\n\n"
                "Nous reviendrons vers vous rapidement après analyse de ces éléments.\n\n"
                "Cordialement,\n"
                "Le service commercial\n"
                "[Brouillon généré en Mode Démo — en attente de validation humaine]"
            )
            return CommercialAgentOutput(
                subject="Votre demande de devis pour votre hangar",
                draft_response=draft,
                available_information=available,
                missing_information=missing,
                warnings=[
                    "[DEMO] Réponse simulée sans appel API OpenAI. Aucun prix n'a été inventé."
                ],
                discount_requested=False,
                discount_auto_approved=False,
                external_action_performed=False,
            )

        # Generic commercial / quotation fallback (demo mode)
        available = [f"Demande reçue : {text.strip()}"]
        if name:
            available.insert(0, f"Client : {name}")
        missing = [
            "Précisions techniques sur le besoin",
            "Localisation et délai souhaité",
            "Coordonnées complètes du client",
        ]
        draft = (
            f"{salutation}\n\n"
            "Nous vous remercions pour votre message et confirmons la bonne réception "
            "de votre demande.\n\n"
            "Pour vous apporter une réponse précise sans avancer de tarif non vérifié, "
            "pourriez-vous nous transmettre davantage de détails sur votre projet, "
            "sa localisation et les délais envisagés ?\n\n"
            "Cordialement,\n"
            "Le service commercial\n"
            "[Brouillon généré en Mode Démo — en attente de validation humaine]"
        )
        return CommercialAgentOutput(
            subject="Suivi de votre demande commerciale",
            draft_response=draft,
            available_information=available,
            missing_information=missing,
            warnings=[
                "[DEMO] Réponse simulée sans appel API OpenAI. Aucune information inventée."
            ],
            discount_requested=False,
            discount_auto_approved=False,
            external_action_performed=False,
        )
