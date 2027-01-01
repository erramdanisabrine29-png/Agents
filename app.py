"""Multi-Agent Workflow Monitoring Admin Dashboard (Streamlit)."""

from __future__ import annotations

import html
import json

import streamlit as st

from config.settings import (
    APP_NAME,
    APP_SUBTITLE,
    MANDATORY_SCENARIOS,
    configure_logging,
    get_settings,
)
from core.models import ExecutionMode, WorkflowResult
from core.storage import WorkflowStore
from core.workflow import BusinessAssistantWorkflow
from ui import (
    ADMIN_DASHBOARD_CSS,
    lucide_icon,
    render_agent_overview_cards,
    render_execution_timeline,
    render_general_info_section,
    render_human_approval_center,
    render_kpi_cards,
    render_page_header,
    render_raw_json_viewer,
    render_task_card,
    render_validation_panel,
    render_workflows_table,
)

configure_logging()

st.set_page_config(
    page_title=f"{APP_NAME} — Admin Console",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(ADMIN_DASHBOARD_CSS, unsafe_allow_html=True)

NAV_OVERVIEW = "Workflow Overview"
NAV_DETAILS = "Workflow Details"
NAV_RUN = "Run New Request"
NAV_IMPORT = "Import JSON"

WF_TEST_CASE_ID = "wf-78acdcomf"
WF_TEST_CASE_REQUEST = (
    "Mme Durand ne veut pas être devis pour son hangar. Et vends aussi la vieille remorque."
)


def _get_store() -> WorkflowStore:
    if "workflow_store" not in st.session_state:
        st.session_state.workflow_store = WorkflowStore()
    return st.session_state.workflow_store


def _init_session_state() -> None:
    if "nav_page" not in st.session_state:
        st.session_state.nav_page = NAV_OVERVIEW
    if "selected_workflow_id" not in st.session_state:
        st.session_state.selected_workflow_id = None
    if "request_input" not in st.session_state:
        st.session_state.request_input = MANDATORY_SCENARIOS[
            "Scenario 1 — Solar Panel Quotation"
        ]["request"]
    if "reviewer_name" not in st.session_state:
        st.session_state.reviewer_name = "Admin Reviewer"
    if "user_role" not in st.session_state:
        st.session_state.user_role = "admin"


def _navigate_to_details(workflow_id: str) -> None:
    st.session_state.selected_workflow_id = workflow_id
    st.session_state.nav_page = NAV_DETAILS
    st.rerun()


def _save_and_refresh(store: WorkflowStore, updated_wf: WorkflowResult) -> None:
    store.save_workflow(updated_wf)
    st.session_state.selected_workflow_id = updated_wf.workflow_id
    st.rerun()


def _render_sidebar(
    workflow_engine: BusinessAssistantWorkflow,
    key_status: str,
) -> tuple[str, str, str]:
    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">
                    <span class="sidebar-brand-dot"></span>
                    {html.escape(APP_NAME)}
                </div>
                <div class="sidebar-brand-sub">Admin Monitoring Console</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        pages = [NAV_OVERVIEW, NAV_DETAILS, NAV_RUN, NAV_IMPORT]
        current_idx = (
            pages.index(st.session_state.nav_page)
            if st.session_state.nav_page in pages
            else 0
        )
        selected_page = st.radio(
            "Navigation",
            options=pages,
            index=current_idx,
            label_visibility="collapsed",
        )
        if selected_page != st.session_state.nav_page:
            st.session_state.nav_page = selected_page
            st.rerun()

        st.markdown(
            '<div style="border-top:1px solid #26272f;margin:1rem 0 0.8rem 0;"></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div style="font-size:0.72rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:#9ca3af;margin-bottom:0.45rem;">Access Control</div>',
            unsafe_allow_html=True,
        )
        role_choice = st.selectbox(
            "Role",
            options=["admin", "viewer"],
            format_func=lambda r: "Admin (Authorized)" if r == "admin" else "Viewer (Read-Only)",
            index=0 if st.session_state.user_role == "admin" else 1,
            key="sidebar_role_select",
        )
        st.session_state.user_role = role_choice

        reviewer_name = st.text_input(
            "Reviewer Identity",
            key="reviewer_name",
            placeholder="Recorded on audit trail",
        )

        # Hide detailed provider/config state from unauthorized Viewer role.
        if role_choice == "admin":
            mode_label = (
                "DEMO / TEST"
                if workflow_engine.mode == ExecutionMode.DEMO
                else workflow_engine.provider_label
            )
            st.markdown(
                f"""
                <div class="sidebar-status-box">
                    <div style="font-weight:700;color:#f3d673;margin-bottom:0.2rem;">{html.escape(mode_label)}</div>
                    <div style="color:#d1d5db;">Model: <code>{html.escape(workflow_engine.model_name)}</code></div>
                    <div style="color:#9ca3af;font-size:0.73rem;margin-top:0.2rem;">{html.escape(key_status)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="sidebar-status-box">
                    <div style="font-weight:700;color:#d1d5db;">Read-Only Session</div>
                    <div style="color:#9ca3af;font-size:0.73rem;margin-top:0.15rem;">
                        Approval controls and configuration details require Admin authorization.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        return st.session_state.nav_page, role_choice, reviewer_name


def _status_badge_html(workflow_engine: BusinessAssistantWorkflow) -> str:
    if workflow_engine.mode == ExecutionMode.DEMO:
        return '<span class="pill pill-muted">Test / Demo Mode</span>'
    return f'<span class="pill pill-dark">{html.escape(workflow_engine.provider_label)}</span>'


def _render_overview_page(
    store: WorkflowStore,
    workflows: list[WorkflowResult],
    workflow_engine: BusinessAssistantWorkflow,
) -> None:
    render_page_header(
        title="Workflow Overview",
        subtitle=f"{APP_SUBTITLE} — Real-time monitoring of multi-agent JSON executions.",
        right_badge_html=_status_badge_html(workflow_engine),
    )

    if workflow_engine.init_error and st.session_state.user_role == "admin":
        st.error(f"Provider configuration error: {workflow_engine.init_error}")
    elif workflow_engine.mode == ExecutionMode.DEMO:
        st.markdown(
            '<div class="alert-gold"><strong>Demo / Test Mode Active:</strong> No live API key is active '
            "(or <code>DEMO_MODE=true</code>). Newly executed workflows are clearly labeled as deterministic "
            "simulations — never live AI responses.</div>",
            unsafe_allow_html=True,
        )

    render_kpi_cards(workflows, total_agents=3)
    render_agent_overview_cards(workflows[0] if workflows else None)

    st.markdown(
        f'<div class="section-heading">{lucide_icon("layers", size=17, color="#b8860b")} Recent Workflows</div>',
        unsafe_allow_html=True,
    )
    render_workflows_table(workflows, on_view_details=_navigate_to_details)


def _render_details_page(
    store: WorkflowStore,
    workflows: list[WorkflowResult],
    user_role: str,
    reviewer_name: str,
) -> None:
    render_page_header(
        title="Workflow Details",
        subtitle="Structured inspection of task assignments, execution timeline, AI validation, approvals, and original JSON.",
    )

    if not workflows:
        st.info(
            "No workflows are stored yet. Execute a request under **Run New Request** "
            "or import an existing execution JSON under **Import JSON**."
        )
        return

    top_l, top_r = st.columns([1, 3])
    with top_l:
        if st.button("← Back to Overview", use_container_width=True):
            st.session_state.nav_page = NAV_OVERVIEW
            st.rerun()

    wf_ids = [wf.workflow_id for wf in workflows]
    default_id = st.session_state.selected_workflow_id
    default_idx = wf_ids.index(default_id) if default_id in wf_ids else 0

    with top_r:
        selected_id = st.selectbox(
            "Select Workflow",
            options=wf_ids,
            index=default_idx,
            format_func=lambda wid: f"{wid} — {next((w.original_request[:65] for w in workflows if w.workflow_id == wid), '')}",
            label_visibility="collapsed",
        )
        st.session_state.selected_workflow_id = selected_id

    workflow = store.load_workflow(selected_id)
    if workflow is None:
        st.error(f"Could not load workflow `{selected_id}` from storage.")
        return

    # A. General Information
    render_general_info_section(workflow)

    # B. Tasks & Agent Assignments
    st.markdown(
        f'<div class="section-heading">{lucide_icon("layers", size=17, color="#b8860b")} '
        f"B. Tasks & Agent Assignments ({len(workflow.tasks)})</div>",
        unsafe_allow_html=True,
    )
    if not workflow.tasks:
        st.info("No delegated tasks were completed for this workflow.")
    else:
        for task in workflow.tasks:
            render_task_card(task)

    # C. Agent Execution Timeline
    render_execution_timeline(workflow.trace)

    # D. AI Quality & Validation
    render_validation_panel(workflow)

    # E. Human Approval Center
    render_human_approval_center(
        workflow,
        user_role=user_role,
        reviewer_name=reviewer_name,
        on_workflow_updated=lambda wf: _save_and_refresh(store, wf),
    )

    # Advanced: Original Raw JSON Viewer
    st.markdown(
        f'<div class="section-heading">{lucide_icon("file-json", size=17, color="#b8860b")} Advanced — Raw JSON Viewer</div>',
        unsafe_allow_html=True,
    )
    raw_payload = store.load_raw_json(workflow.workflow_id)
    if raw_payload is None:
        raw_payload = workflow.model_dump(mode="json")
    render_raw_json_viewer(raw_payload, workflow.workflow_id)


def _render_run_page(
    store: WorkflowStore,
    workflow_engine: BusinessAssistantWorkflow,
) -> None:
    render_page_header(
        title="Run New Request",
        subtitle="Dispatch a customer request to the Director, Commercial, and Vehicle Sales agents.",
        right_badge_html=_status_badge_html(workflow_engine),
    )

    if workflow_engine.init_error:
        st.error(f"Provider configuration error: {workflow_engine.init_error}")
    elif workflow_engine.mode == ExecutionMode.DEMO:
        st.markdown(
            '<div class="alert-gold"><strong>Demo / Test Mode Active:</strong> Requests will execute with '
            "clearly labeled deterministic simulation data — not live AI API calls.</div>",
            unsafe_allow_html=True,
        )

    render_agent_overview_cards(None)

    st.markdown(
        f'<div class="section-heading">{lucide_icon("zap", size=17, color="#b8860b")} Scenario Presets</div>',
        unsafe_allow_html=True,
    )
    cols = st.columns(5)
    for col, (s_key, meta) in zip(cols[:4], MANDATORY_SCENARIOS.items()):
        with col:
            if st.button(meta["label"], key=f"preset_{s_key}", use_container_width=True):
                st.session_state.request_input = meta["request"]
                st.session_state.preset_workflow_id = None
                st.rerun()
    with cols[4]:
        if st.button("5. Test Case (wf-78acdcomf)", key="preset_wf78", use_container_width=True):
            st.session_state.request_input = WF_TEST_CASE_REQUEST
            st.session_state.preset_workflow_id = WF_TEST_CASE_ID
            st.rerun()

    request_text = st.text_area(
        "Customer Request",
        key="request_input",
        height=120,
        placeholder="Enter a customer request (quotation, vehicle/trailer sale, multi-task, or discount request)...",
    )

    c1, c2 = st.columns([1.2, 2.8])
    with c1:
        process_clicked = st.button("Process Request", type="primary", use_container_width=True)
    with c2:
        custom_wf_id = st.text_input(
            "Optional Workflow ID",
            value=st.session_state.get("preset_workflow_id") or "",
            placeholder="Auto-generated if left blank (e.g., wf-78acdcomf)",
            label_visibility="collapsed",
        )

    if process_clicked:
        if not request_text.strip():
            st.warning("Please enter a customer request before processing.")
        else:
            with st.spinner("Director Agent analyzing request and coordinating specialized agents..."):
                try:
                    result = workflow_engine.process_request(
                        request_text,
                        workflow_id=custom_wf_id.strip() or None,
                    )
                except ValueError as exc:
                    st.error(str(exc))
                    return
            store.save_workflow(result)
            st.session_state.preset_workflow_id = None
            st.session_state.selected_workflow_id = result.workflow_id
            st.session_state.nav_page = NAV_DETAILS
            st.rerun()


def _render_import_page(store: WorkflowStore, user_role: str) -> None:
    render_page_header(
        title="Import Execution JSON",
        subtitle="Load an existing agent execution JSON file verbatim for monitoring, validation, and Raw JSON inspection.",
    )

    is_admin = user_role.strip().lower() in {"admin", "administrator", "manager"}
    if not is_admin:
        st.warning("Admin authorization is required to import workflow JSON records.")
        return

    uploaded = st.file_uploader("Upload workflow JSON file", type=["json"])
    raw_input = st.text_area(
        "Or paste JSON execution payload",
        height=240,
        placeholder='{\n  "workflow_id": "wf-...",\n  ...\n}',
    )

    if st.button("Import & Inspect Workflow", type="primary"):
        payload_text = ""
        if uploaded is not None:
            payload_text = uploaded.getvalue().decode("utf-8")
        elif raw_input.strip():
            payload_text = raw_input.strip()
        else:
            st.warning("Please upload a JSON file or paste a JSON payload first.")
            return

        try:
            imported_wf = store.import_raw_json(payload_text)
        except json.JSONDecodeError as exc:
            st.error(f"Invalid JSON syntax: {exc}")
            return
        except Exception as exc:
            st.error(f"Schema validation failed: {exc}")
            return

        st.success(f"Imported workflow `{imported_wf.workflow_id}` while preserving original raw JSON.")
        st.session_state.selected_workflow_id = imported_wf.workflow_id
        st.session_state.nav_page = NAV_DETAILS
        st.rerun()


def main() -> None:
    _init_session_state()
    settings = get_settings()
    store = _get_store()
    workflow_engine = BusinessAssistantWorkflow(settings=settings, store=store)

    active_page, user_role, reviewer_name = _render_sidebar(
        workflow_engine=workflow_engine,
        key_status=settings.masked_key_status,
    )

    workflows = store.list_workflows()

    if active_page == NAV_OVERVIEW:
        _render_overview_page(store, workflows, workflow_engine)
    elif active_page == NAV_DETAILS:
        _render_details_page(store, workflows, user_role, reviewer_name)
    elif active_page == NAV_RUN:
        _render_run_page(store, workflow_engine)
    elif active_page == NAV_IMPORT:
        _render_import_page(store, user_role)


if __name__ == "__main__":
    main()
