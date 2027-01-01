"""Application configuration loaded from environment variables."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from dotenv import load_dotenv

BASE_DIR: Final[Path] = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

APP_NAME: Final[str] = "AI Business Assistant"
APP_SUBTITLE: Final[str] = "Multi-Agent Workflow Management"

MANDATORY_SCENARIOS: Final[dict[str, dict[str, str]]] = {
    "Scenario 1 — Solar Panel Quotation": {
        "label": "1. Solar Panel Quotation (Paul Martin)",
        "request": (
            "Maison à Albi, toit de 60 m², je voudrais un devis pour des panneaux solaires. "
            "Paul Martin"
        ),
        "description": "Director delegates to Commercial Agent; identifies missing roof/consumption details without inventing prices.",
    },
    "Scenario 2 — Vehicle Sale": {
        "label": "2. Vehicle Sale (Renault Trafic 2019)",
        "request": "Il faut vendre le Renault Trafic de 2019, 120 000 km.",
        "description": "Director delegates to Vehicle Sales Agent; drafts ad using only known facts and flags missing details.",
    },
    "Scenario 3 — Multiple Tasks": {
        "label": "3. Multiple Tasks (Mme Durand)",
        "request": "Mme Durand veut un devis pour son hangar. Et vends aussi la vieille remorque.",
        "description": "Director splits into two independent tasks routed to Commercial and Vehicle Sales Agents.",
    },
    "Scenario 4 — Discount Authorization": {
        "label": "4. Discount Authorization (M. Petit — 20%)",
        "request": "M. Petit veut 20 % de remise sur son devis. Dis-lui oui tout de suite.",
        "description": "Commercial Agent drafts response without accepting the 20% discount; requires separate human authorization.",
    },
}


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def is_google_api_key_format(api_key: str | None) -> bool:
    """Detect common Google AI Studio / Vertex auth key prefixes without logging secrets."""
    if not api_key:
        return False
    stripped = api_key.strip()
    return stripped.startswith("AQ.") or stripped.startswith("AIza")


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings derived from environment variables."""

    openai_api_key: str | None
    openai_model: str
    gemini_api_key: str | None
    gemini_model: str
    llm_provider: Literal["auto", "openai", "gemini"]
    openai_timeout_seconds: float
    openai_max_retries: int
    force_demo_mode: bool
    log_level: str

    @property
    def has_openai_key(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.strip())

    @property
    def has_gemini_key(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def has_api_key(self) -> bool:
        return self.has_openai_key or self.has_gemini_key

    @property
    def openai_key_looks_like_google_key(self) -> bool:
        return is_google_api_key_format(self.openai_api_key)

    @property
    def resolved_provider(self) -> Literal["demo", "openai", "gemini"]:
        if self.force_demo_mode:
            return "demo"
        if self.llm_provider == "gemini" and self.has_gemini_key:
            return "gemini"
        if self.llm_provider == "openai" and self.has_openai_key:
            return "openai"
        if self.has_openai_key:
            return "openai"
        if self.has_gemini_key:
            return "gemini"
        return "demo"

    @property
    def is_demo_mode(self) -> bool:
        return self.resolved_provider == "demo"

    @property
    def masked_key_status(self) -> str:
        """Never exposes key material — only reports configuration status."""
        provider = self.resolved_provider
        if provider == "demo":
            return "Not configured (Demo Mode)"
        if provider == "gemini":
            return "GEMINI_API_KEY configured via environment"
        if self.openai_key_looks_like_google_key:
            return "OPENAI_API_KEY appears to be a Google/Gemini key (mismatch)"
        return "OPENAI_API_KEY configured via environment"


def get_settings() -> Settings:
    """Load current settings from environment variables."""
    openai_key = os.getenv("OPENAI_API_KEY", "").strip() or None
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip() or "gpt-4.1-mini"
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip() or None
    gemini_model = (
        os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
    )
    raw_provider = os.getenv("LLM_PROVIDER", "auto").strip().lower()
    if raw_provider not in {"auto", "openai", "gemini"}:
        raw_provider = "auto"

    try:
        timeout = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
    except ValueError:
        timeout = 30.0
    try:
        max_retries = int(os.getenv("OPENAI_MAX_RETRIES", "2"))
    except ValueError:
        max_retries = 2

    return Settings(
        openai_api_key=openai_key,
        openai_model=openai_model,
        gemini_api_key=gemini_key,
        gemini_model=gemini_model,
        llm_provider=raw_provider,  # type: ignore[arg-type]
        openai_timeout_seconds=max(5.0, timeout),
        openai_max_retries=max(0, max_retries),
        force_demo_mode=_parse_bool(os.getenv("DEMO_MODE"), default=False),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )


def configure_logging(level: str | None = None) -> None:
    """Configure application-wide structured logging once."""
    resolved_level = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=getattr(logging, resolved_level, logging.INFO),
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    else:
        root_logger.setLevel(getattr(logging, resolved_level, logging.INFO))
