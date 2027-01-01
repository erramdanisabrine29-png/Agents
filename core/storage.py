"""JSON workflow repository preserving original execution records safely."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from config.settings import BASE_DIR
from core.models import WorkflowResult

logger = logging.getLogger(__name__)

DEFAULT_STORAGE_DIR = BASE_DIR / "data" / "workflows"
_SAFE_ID_REGEX = re.compile(r"^[A-Za-z0-9._-]+$")


def _sanitize_workflow_id(workflow_id: str) -> str:
    cleaned = workflow_id.strip()
    if not cleaned or not _SAFE_ID_REGEX.match(cleaned) or ".." in cleaned:
        raise ValueError(f"Invalid workflow_id: {workflow_id!r}")
    return cleaned


class WorkflowStore:
    """File-backed JSON repository storing workflows and original raw JSON payloads.

    Every workflow persists:
    - ``<workflow_id>.json`` — latest validated ``WorkflowResult`` state (including approvals).
    - ``<workflow_id>.raw.json`` — immutable original JSON captured at execution/import time
      so no fields are ever modified or lost.
    """

    def __init__(self, storage_dir: Path | None = None) -> None:
        self._dir = Path(storage_dir) if storage_dir is not None else DEFAULT_STORAGE_DIR
        self._dir.mkdir(parents=True, exist_ok=True)

    @property
    def storage_dir(self) -> Path:
        return self._dir

    def _state_path(self, workflow_id: str) -> Path:
        return self._dir / f"{_sanitize_workflow_id(workflow_id)}.json"

    def _raw_path(self, workflow_id: str) -> Path:
        return self._dir / f"{_sanitize_workflow_id(workflow_id)}.raw.json"

    @staticmethod
    def _atomic_write_json(path: Path, payload: Any) -> None:
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )
        tmp_path.replace(path)

    def save_workflow(
        self,
        workflow: WorkflowResult,
        *,
        raw_payload: dict[str, Any] | None = None,
        overwrite_raw: bool = False,
    ) -> Path:
        """Persist validated workflow state and capture original raw JSON once."""
        state_path = self._state_path(workflow.workflow_id)
        serialized = workflow.model_dump(mode="json")
        self._atomic_write_json(state_path, serialized)

        raw_path = self._raw_path(workflow.workflow_id)
        if overwrite_raw or not raw_path.exists():
            self._atomic_write_json(
                raw_path,
                raw_payload if raw_payload is not None else serialized,
            )

        logger.info("Persisted workflow JSON: %s", state_path.name)
        return state_path

    def load_workflow(self, workflow_id: str) -> WorkflowResult | None:
        """Load one workflow state by ID, or return None if missing/invalid."""
        path = self._state_path(workflow_id)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return WorkflowResult.model_validate(payload)
        except Exception as exc:
            logger.error("Failed to load workflow %s: %s", workflow_id, exc)
            return None

    def load_raw_json(self, workflow_id: str) -> dict[str, Any] | list[Any] | None:
        """Return the original unmodified JSON execution record for a workflow."""
        raw_path = self._raw_path(workflow_id)
        target = raw_path if raw_path.exists() else self._state_path(workflow_id)
        if not target.exists():
            return None
        try:
            return json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            logger.error("Invalid raw JSON for workflow %s: %s", workflow_id, exc)
            return None

    @staticmethod
    def _filter_known_fields(payload: dict[str, Any], model_cls: Any) -> dict[str, Any]:
        """Keep only fields declared on ``model_cls`` without mutating the original payload."""
        allowed = set(model_cls.model_fields.keys())
        return {k: v for k, v in payload.items() if k in allowed}

    def import_raw_json(self, raw_text: str) -> WorkflowResult:
        """Import and persist an external execution JSON while preserving it verbatim."""
        payload = json.loads(raw_text)
        if not isinstance(payload, dict):
            raise ValueError("Imported JSON must be a JSON object representing a workflow.")
        sanitized = self._filter_known_fields(payload, WorkflowResult)
        if isinstance(sanitized.get("tasks"), list):
            from core.models import ApprovalRecord, DirectorVerification, TaskResult

            cleaned_tasks = []
            for raw_task in sanitized["tasks"]:
                if isinstance(raw_task, dict):
                    t_copy = self._filter_known_fields(raw_task, TaskResult)
                    if isinstance(t_copy.get("director_verification"), dict):
                        t_copy["director_verification"] = self._filter_known_fields(
                            t_copy["director_verification"], DirectorVerification
                        )
                    if isinstance(t_copy.get("approval"), dict):
                        t_copy["approval"] = self._filter_known_fields(
                            t_copy["approval"], ApprovalRecord
                        )
                    cleaned_tasks.append(t_copy)
            sanitized["tasks"] = cleaned_tasks
        if isinstance(sanitized.get("trace"), list):
            from core.models import WorkflowStepTrace

            sanitized["trace"] = [
                self._filter_known_fields(s, WorkflowStepTrace)
                for s in sanitized["trace"]
                if isinstance(s, dict)
            ]

        workflow = WorkflowResult.model_validate(sanitized)
        self.save_workflow(workflow, raw_payload=payload, overwrite_raw=True)
        return workflow

    def list_workflows(self) -> list[WorkflowResult]:
        """Return all persisted workflows sorted newest-first."""
        items: list[WorkflowResult] = []
        for path in self._dir.glob("*.json"):
            if path.name.endswith(".raw.json") or path.name.endswith(".tmp"):
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                items.append(WorkflowResult.model_validate(payload))
            except Exception as exc:
                logger.warning("Skipping unreadable workflow file %s: %s", path.name, exc)
        items.sort(key=lambda wf: wf.created_at, reverse=True)
        return items

    def delete_workflow(self, workflow_id: str) -> bool:
        """Remove a workflow and its raw JSON backup if present."""
        removed = False
        for path in (self._state_path(workflow_id), self._raw_path(workflow_id)):
            if path.exists():
                path.unlink()
                removed = True
        return removed
