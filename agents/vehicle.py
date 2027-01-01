"""Vehicle Sales Agent: vehicle and trailer sale advertisement drafts."""

from __future__ import annotations

import logging
import re

from core.llm_client import StructuredLLMClient
from core.models import ExecutionMode, PlannedTask, TaskType, VehicleAgentOutput

logger = logging.getLogger(__name__)

VEHICLE_SYSTEM_PROMPT = """You are the Vehicle Sales Agent of a French business assistant team.
Your job is to prepare clear, structured, professional vehicle or trailer sale
advertisements in French (unless the request is in English, in which case match it).

MANDATORY BUSINESS RULES:
1. Use ONLY the facts explicitly given in the request.
2. NEVER invent a price, year, mileage, engine, fuel type, transmission, condition,
   dimensions, payload/PTAC, equipment, maintenance history, or location.
3. Explicitly list every verified fact under `available_information`.
4. Explicitly list every missing detail required before publishing under `missing_information`.
   Use neutral placeholders like "[À compléter]" in the draft where essential facts are missing.
5. Always keep `external_action_performed` = false. Never claim the ad has been published.
6. Return strictly valid JSON matching the requested schema.
"""


def _extract_year(text: str) -> str | None:
    match = re.search(r"\b(19\d{2}|20[0-3]\d)\b", text)
    return match.group(1) if match else None


def _extract_mileage(text: str) -> str | None:
    match = re.search(r"\b(\d{1,3}(?:[\s.\u00a0]\d{3})+|\d{4,6})\s*km\b", text, flags=re.IGNORECASE)
    if match:
        normalized = re.sub(r"[\s.\u00a0]+", " ", match.group(1)).strip()
        return f"{normalized} km"
    return None


class VehicleSalesAgent:
    """Drafts structured vehicle and trailer sale advertisements without fabricating data."""

    def __init__(self, llm_client: StructuredLLMClient | None = None) -> None:
        self._llm_client = llm_client

    def run(
        self,
        task: PlannedTask,
        original_request: str,
        mode: ExecutionMode,
    ) -> VehicleAgentOutput:
        """Generate an advertisement draft using OpenAI Responses API or Demo Mode."""
        logger.info(
            "VehicleSalesAgent executing task %s | type=%s | mode=%s",
            task.task_id,
            task.task_type.value,
            mode.value,
        )

        if mode == ExecutionMode.LIVE:
            if self._llm_client is None:
                raise RuntimeError(
                    "VehicleSalesAgent requires an OpenAI client in LIVE mode."
                )
            prompt = (
                f"Original request:\n{original_request}\n\n"
                f"Assigned task segment:\n{task.extracted_request_segment}\n\n"
                f"Task type: {task.task_type.value}\n"
            )
            output = self._llm_client.generate_structured(
                instructions=VEHICLE_SYSTEM_PROMPT,
                user_input=prompt,
                response_model=VehicleAgentOutput,
                schema_name="vehicle_agent_output",
            )
            return output.model_copy(update={"external_action_performed": False})

        return self._run_demo(task, original_request)

    def _run_demo(
        self,
        task: PlannedTask,
        original_request: str,
    ) -> VehicleAgentOutput:
        """Deterministic labeled Demo Mode ad generator (used ONLY when no API key is set)."""
        text = task.extracted_request_segment or original_request
        lowered = text.lower()

        # Scenario 3 (part 2) / Trailer advertisement
        if task.task_type == TaskType.TRAILER_SALE or "remorque" in lowered or "trailer" in lowered:
            available = ["Type de bien : remorque"]
            if "vieille" in lowered or "ancienne" in lowered or "old" in lowered:
                available.append("Indication générale : décrite comme « vieille » (état exact à préciser)")
            year = _extract_year(text)
            if year:
                available.append(f"Année : {year}")

            missing = [
                "Prix de vente souhaité (HT/TTC)",
                "Marque et modèle",
                "Année de mise en circulation",
                "Dimensions utiles et PTAC / charge utile",
                "Nombre d'essieux et état général (plancher, châssis, pneus, feux, freins)",
                "Documents disponibles (carte grise, facture si applicable)",
                "Localisation de visibilité et photos",
                "Coordonnées de contact pour les acheteurs",
            ]
            ad_content = (
                "Annonce à compléter avant publication :\n\n"
                "À vendre : remorque d'occasion (décrite comme ancienne — état détaillé à confirmer).\n\n"
                "Caractéristiques connues :\n"
                "- Type : Remorque\n"
                + (f"- Année : {year}\n" if year else "")
                + "\nInformations à compléter impérativement avant publication :\n"
                "- Prix de vente : [À compléter]\n"
                "- Marque / modèle : [À compléter]\n"
                "- Dimensions / PTAC : [À compléter]\n"
                "- État général (pneus, châssis, éclairage, freinage) : [À compléter]\n"
                "- Carte grise / documents : [À compléter]\n"
                "- Localisation et contact : [À compléter]\n"
                "- Photos : [À ajouter]\n\n"
                "[Brouillon généré en Mode Démo — NON publié]"
            )
            return VehicleAgentOutput(
                ad_title="À vendre — Remorque d'occasion [Détails et prix à compléter]",
                ad_content=ad_content,
                asset_category="trailer",
                available_information=available,
                missing_information=missing,
                warnings=[
                    "[DEMO] Annonce simulée sans appel API OpenAI. Aucune caractéristique ni prix inventé."
                ],
                external_action_performed=False,
            )

        # Scenario 2 / Vehicle sale (e.g., Renault Trafic 2019, 120 000 km)
        available = []
        vehicle_label = "Véhicule"
        if "renault trafic" in lowered:
            vehicle_label = "Renault Trafic"
            available.append("Véhicule : Renault Trafic")
        else:
            available.append(f"Demande source : {text.strip()}")

        year = _extract_year(text) or _extract_year(original_request)
        mileage = _extract_mileage(text) or _extract_mileage(original_request)
        if year:
            available.append(f"Année : {year}")
        if mileage:
            available.append(f"Kilométrage : {mileage}")

        missing = [
            "Prix de vente souhaité (HT/TTC)",
            "État général (carrosserie, intérieur, mécanique)",
            "Motorisation et type de carburant (diesel, essence, puissance)",
            "Boîte de vitesse et version / longueur (L1H1, L2H1, etc.)",
            "Équipements et options",
            "Date du dernier contrôle technique et historique d'entretien",
            "Localisation du véhicule, photos et coordonnées de contact",
        ]

        title_parts = [vehicle_label]
        if year:
            title_parts.append(year)
        if mileage:
            title_parts.append(mileage)
        ad_title = f"À vendre — {' — '.join(title_parts)}"

        facts_lines = [f"- Véhicule : {vehicle_label}"]
        if year:
            facts_lines.append(f"- Année : {year}")
        if mileage:
            facts_lines.append(f"- Kilométrage : {mileage}")

        ad_content = (
            f"À vendre : {vehicle_label}"
            + (f" ({year})" if year else "")
            + ".\n\n"
            "Informations disponibles :\n"
            + "\n".join(facts_lines)
            + "\n\nInformations à compléter avant publication :\n"
            "- Prix de vente : [À compléter]\n"
            "- Motorisation / carburant / boîte de vitesse : [À compléter]\n"
            "- État général : [À compléter]\n"
            "- Équipements et options : [À compléter]\n"
            "- Contrôle technique et entretien : [À compléter]\n"
            "- Localisation, photos et contact : [À compléter]\n\n"
            "[Brouillon généré en Mode Démo — NON publié]"
        )

        return VehicleAgentOutput(
            ad_title=ad_title,
            ad_content=ad_content,
            asset_category="vehicle",
            available_information=available,
            missing_information=missing,
            warnings=[
                "[DEMO] Annonce simulée sans appel API OpenAI. Aucune caractéristique ni prix inventé."
            ],
            external_action_performed=False,
        )
