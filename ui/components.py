"""Reusable SaaS Admin Dashboard components for multi-agent workflow monitoring."""

from __future__ import annotations

import html
from collections.abc import Callable
from datetime import datetime

import streamlit as st

from core.approval import ApprovalManager, UnauthorizedAdminActionError
from core.models import (
    AgentName,
    ApprovalStatus,
    ExecutionMode,
    TaskResult,
    WorkflowResult,
    WorkflowStepTrace,
)
from ui.styles import lucide_icon


def format_timestamp(ts: datetime | None) -> str:
    if ts is None:
        return "—"
    return ts.strftime("%Y-%m-%d %H:%M:%S UTC")


def format_duration_ms(ms: float | None) -> str:
    if ms is None:
        return "—"
    if ms < 1000:
        return f"{ms:.0f} ms"
    return f"{ms / 1000:.2f} s"


def _approval_pill(status: ApprovalStatus) -> str:
    cls_map = {
        ApprovalStatus.APPROVED: "pill-pass",
        ApprovalStatus.PENDING: "pill-gold",
        ApprovalStatus.REJECTED: "pill-fail",
        ApprovalStatus.MODIFICATION_REQUESTED: "pill-warn",
    }
    return f'<span class="pill {cls_map.get(status, "pill-muted")}">{html.escape(status.value)}</span>'


def _mode_pill(mode: ExecutionMode) -> str:
    if mode == ExecutionMode.LIVE:
        return '<span class="pill pill-dark">Live</span>'
    return '<span class="pill pill-muted">Test / Demo</span>'


def _pass_fail_pill(passed: bool, pass_label: str = "PASS", fail_label: str = "FAIL") -> str:
    cls = "pill-pass" if passed else "pill-fail"
    icon = "check-circle" if passed else "x-circle"
    color = "#065f46" if passed else "#991b1b"
    label = pass_label if passed else fail_label
    return f'<span class="pill {cls}">{lucide_icon(icon, size=13, color=color)} {html.escape(label)}</span>'


def render_page_header(
    title: str,
    subtitle: str,
    right_badge_html: str = "",
) -> None:
    st.markdown(
        f"""
        <div class="main-heading-row">
            <div>
                <h1 class="page-title">{html.escape(title)}</h1>
                <div class="page-subtitle">{html.escape(subtitle)}</div>
                <div class="gold-rule"></div>
            </div>
            <div>{right_badge_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_cards(workflows: list[WorkflowResult], *, total_agents: int = 3) -> None:
    """Render 6 executive KPI cards computed dynamically from real workflow records."""
    total_wf = len(workflows)
    completed_wf = sum(1 for wf in workflows if wf.is_completed)
    pending_wf = sum(1 for wf in workflows if wf.has_pending_approvals)
    failed_wf = sum(1 for wf in workflows if wf.error is not None)
    durations = [wf.execution_duration_ms for wf in workflows if wf.execution_duration_ms is not None]
    avg_duration = sum(durations) / len(durations) if durations else None

    metrics = [
        ("Total Workflows", str(total_wf), "All recorded executions", "layers", "#111827"),
        ("Completed", str(completed_wf), "Executed without error", "check-circle", "#065f46"),
        ("Pending Approvals", str(pending_wf), "Awaiting admin decision", "clock", "#b8860b"),
        ("Failed", str(failed_wf), "Encountered API/config error", "x-circle", "#b91c1c"),
        ("Total AI Agents", str(total_agents), "Director · Commercial · Vehicle", "bot", "#111827"),
        ("Avg Execution Time", format_duration_ms(avg_duration), "From real run telemetry", "zap", "#b8860b"),
    ]

    cols = st.columns(6)
    for col, (label, value, sub, icon_name, icon_color) in zip(cols, metrics):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-top">
                        <span class="kpi-label">{html.escape(label)}</span>
                        <span class="kpi-icon-wrap">{lucide_icon(icon_name, size=15, color=icon_color)}</span>
                    </div>
                    <div class="kpi-value">{html.escape(value)}</div>
                    <div class="kpi-sub">{html.escape(sub)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_agent_overview_cards(active_wf: WorkflowResult | None = None) -> None:
    """Render the 3 specialized AI agents plus Human Reviewer summary."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("bot", size=17, color="#b8860b")} AI Team & Governance</div>',
        unsafe_allow_html=True,
    )
    director_sub = "Routing & quality verification"
    commercial_sub = "Quotations & discount safeguards"
    vehicle_sub = "Vehicle & trailer advertisements"

    if active_wf and not active_wf.error:
        c_count = sum(1 for t in active_wf.tasks if t.assigned_agent == AgentName.COMMERCIAL)
        v_count = sum(1 for t in active_wf.tasks if t.assigned_agent == AgentName.VEHICLE_SALES)
        director_sub = f"Verified {len(active_wf.tasks)} task(s) on {active_wf.workflow_id}"
        commercial_sub = f"{c_count} assigned task(s)" if c_count else "Standby"
        vehicle_sub = f"{v_count} assigned ad(s)" if v_count else "Standby"

    items = [
        ("Director Agent", "Central orchestrator: intent analysis, deterministic routing, and compliance verification.", director_sub, "shield-check"),
        ("Commercial Agent", "Drafts customer responses & quotation replies; enforces discount approval rules.", commercial_sub, "message-square"),
        ("Vehicle Sales Agent", "Generates structured vehicle & trailer advertisements strictly from verified facts.", vehicle_sub, "car"),
        ("Human Reviewer", "Final authority: approves/rejects drafts & authorizes commercial discounts separately.", "External dispatch blocked", "user-check"),
    ]
    cols = st.columns(4)
    for col, (name, role, status_txt, icon_name) in zip(cols, items):
        with col:
            st.markdown(
                f"""
                <div class="saas-card saas-card-gold" style="height:100%;">
                    <div style="display:flex;align-items:center;gap:0.45rem;font-weight:700;color:#111827;font-size:0.95rem;">
                        {lucide_icon(icon_name, size=16, color="#b8860b")}
                        {html.escape(name)}
                    </div>
                    <div style="font-size:0.81rem;color:#6b7280;margin:0.45rem 0 0.7rem 0;line-height:1.45;">
                        {html.escape(role)}
                    </div>
                    <span class="pill pill-muted">{html.escape(status_txt)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_workflows_table(
    workflows: list[WorkflowResult],
    on_view_details: Callable[[str], None],
) -> None:
    """Render searchable, filterable recent workflows table with View Details buttons."""
    if not workflows:
        st.markdown(
            """
            <div class="saas-card" style="text-align:center;padding:2.2rem 1.5rem;">
                <div style="font-weight:700;color:#111827;font-size:1rem;">No workflows recorded yet</div>
                <div style="color:#6b7280;font-size:0.87rem;margin-top:0.35rem;">
                    Run a customer request or import an existing JSON execution record from the sidebar.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    f_col1, f_col2, f_col3 = st.columns([2.2, 1.2, 1.1])
    with f_col1:
        query = st.text_input(
            "Search workflows",
            placeholder="Search by Workflow ID, client request, agent, or model...",
            label_visibility="collapsed",
            key="wf_table_search",
        ).strip().lower()
    with f_col2:
        status_filter = st.selectbox(
            "Status filter",
            options=[
                "All Statuses",
                ApprovalStatus.PENDING.value,
                ApprovalStatus.APPROVED.value,
                ApprovalStatus.MODIFICATION_REQUESTED.value,
                ApprovalStatus.REJECTED.value,
                "Failed",
            ],
            label_visibility="collapsed",
            key="wf_table_status",
        )
    with f_col3:
        mode_filter = st.selectbox(
            "Mode filter",
            options=["All Modes", "Live", "Test / Demo"],
            label_visibility="collapsed",
            key="wf_table_mode",
        )

    filtered: list[WorkflowResult] = []
    for wf in workflows:
        if mode_filter == "Live" and wf.execution_mode != ExecutionMode.LIVE:
            continue
        if mode_filter == "Test / Demo" and wf.execution_mode != ExecutionMode.DEMO:
            continue
        if status_filter == "Failed" and wf.error is None:
            continue
        elif status_filter not in ("All Statuses", "Failed"):
            if wf.error is not None or wf.overall_approval_status.value != status_filter:
                continue
        if query:
            haystack = " ".join(
                [
                    wf.workflow_id,
                    wf.original_request,
                    wf.model_used,
                    " ".join(wf.assigned_agents),
                ]
            ).lower()
            if query not in haystack:
                continue
        filtered.append(wf)

    if not filtered:
        st.info("No workflows match your current search/filters.")
        return

    st.markdown('<div class="saas-card" style="padding:0.75rem 1rem;">', unsafe_allow_html=True)
    header_cols = st.columns([1.15, 2.35, 1.25, 0.65, 1.45, 0.9, 1.15, 1.15, 0.95])
    headers = [
        "Workflow ID",
        "Client Request",
        "AI Model",
        "Tasks",
        "Assigned Agents",
        "Mode",
        "Created",
        "Approval",
        "Action",
    ]
    for col, label in zip(header_cols, headers):
        col.markdown(f'<div class="table-header-row">{label}</div>', unsafe_allow_html=True)

    for wf in filtered:
        row_cols = st.columns([1.15, 2.35, 1.25, 0.65, 1.45, 0.9, 1.15, 1.15, 0.95])
        req_preview = (
            wf.original_request[:78] + "…"
            if len(wf.original_request) > 78
            else wf.original_request
        )
        agents_str = ", ".join(
            a.replace(" Agent", "") for a in wf.assigned_agents
        ) or "—"
        approval_html = (
            '<span class="pill pill-fail">Failed</span>'
            if wf.error
            else _approval_pill(wf.overall_approval_status)
        )

        row_cols[0].markdown(
            f'<div class="table-cell"><strong><code>{html.escape(wf.workflow_id)}</code></strong></div>',
            unsafe_allow_html=True,
        )
        row_cols[1].markdown(
            f'<div class="table-cell">{html.escape(req_preview)}</div>',
            unsafe_allow_html=True,
        )
        row_cols[2].markdown(
            f'<div class="table-cell"><span style="font-size:0.8rem;color:#374151;">{html.escape(wf.model_used)}</span></div>',
            unsafe_allow_html=True,
        )
        row_cols[3].markdown(
            f'<div class="table-cell"><strong>{len(wf.tasks)}</strong></div>',
            unsafe_allow_html=True,
        )
        row_cols[4].markdown(
            f'<div class="table-cell" style="font-size:0.8rem;">{html.escape(agents_str)}</div>',
            unsafe_allow_html=True,
        )
        row_cols[5].markdown(
            f'<div class="table-cell">{_mode_pill(wf.execution_mode)}</div>',
            unsafe_allow_html=True,
        )
        row_cols[6].markdown(
            f'<div class="table-cell" style="font-size:0.78rem;color:#4b5563;">{html.escape(wf.created_at.strftime("%Y-%m-%d %H:%M"))}</div>',
            unsafe_allow_html=True,
        )
        row_cols[7].markdown(
            f'<div class="table-cell">{approval_html}</div>',
            unsafe_allow_html=True,
        )
        with row_cols[8]:
            if st.button("View Details", key=f"view_{wf.workflow_id}", use_container_width=True):
                on_view_details(wf.workflow_id)
        st.markdown('<div style="border-bottom:1px solid #f0f1f4;margin:0.15rem 0;"></div>', unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


def render_general_info_section(workflow: WorkflowResult) -> None:
    """Section A: General Information."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("activity", size=17, color="#b8860b")} A. General Information</div>',
        unsafe_allow_html=True,
    )
    wf_status_html = (
        '<span class="pill pill-fail">Failed</span>'
        if workflow.error
        else _approval_pill(workflow.overall_approval_status)
    )
    st.markdown(
        f"""
        <div class="saas-card saas-card-gold">
            <div class="meta-grid">
                <div class="meta-item">
                    <div class="meta-key">Workflow ID</div>
                    <div class="meta-val"><code>{html.escape(workflow.workflow_id)}</code></div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Created At</div>
                    <div class="meta-val">{html.escape(format_timestamp(workflow.created_at))}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">AI Model Used</div>
                    <div class="meta-val">{html.escape(workflow.model_used)}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Execution Mode</div>
                    <div class="meta-val">{_mode_pill(workflow.execution_mode)}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Workflow Status</div>
                    <div class="meta-val">{wf_status_html}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Execution Time</div>
                    <div class="meta-val">{html.escape(format_duration_ms(workflow.execution_duration_ms))}</div>
                </div>
            </div>
            <div style="margin-top:0.85rem;">
                <div class="meta-key">Original Client Request</div>
                <div style="font-size:0.93rem;color:#111827;margin-top:0.2rem;font-weight:500;">
                    {html.escape(workflow.original_request)}
                </div>
            </div>
            <div style="margin-top:0.75rem;">
                <div class="meta-key">Intent Summary</div>
                <div style="font-size:0.87rem;color:#374151;margin-top:0.2rem;">
                    {html.escape(workflow.intent_summary)}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if workflow.error:
        st.markdown(
            f'<div class="alert-red"><strong>Execution Error:</strong> {html.escape(workflow.error)}</div>',
            unsafe_allow_html=True,
        )


def render_task_card(task: TaskResult) -> None:
    """Section B: Individual Task & Agent Assignment Card."""
    exec_cls = {
        "completed": "pill-pass",
        "warning": "pill-warn",
        "failed": "pill-fail",
    }.get(task.execution_status, "pill-muted")
    st.markdown(
        f"""
        <div class="saas-card-dark-header">
            <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;">
                <span style="font-weight:700;font-size:0.95rem;color:#ffffff;">{html.escape(task.title)}</span>
                <span style="font-size:0.76rem;color:#d4af37;"><code>{html.escape(task.task_id)}</code></span>
            </div>
            <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
                <span class="pill pill-gold">{html.escape(task.assigned_agent.value)}</span>
                <span class="pill {exec_cls}">Exec: {html.escape(task.execution_status.title())}</span>
                {_approval_pill(task.approval.status)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="saas-card-body">', unsafe_allow_html=True)

    meta_cols = st.columns(4)
    meta_pairs = [
        ("Task Type", task.task_type.value.replace("_", " ").title()),
        ("Output Type", task.output_kind.replace("_", " ").title()),
        ("Assigned Agent", task.assigned_agent.value),
        ("Duration", format_duration_ms(task.execution_duration_ms)),
    ]
    for col, (k, v) in zip(meta_cols, meta_pairs):
        col.markdown(
            f'<div class="meta-item"><div class="meta-key">{html.escape(k)}</div><div class="meta-val" style="font-size:0.83rem;">{html.escape(v)}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        f'<div style="margin:0.7rem 0 0.55rem 0;font-size:0.84rem;color:#374151;"><strong>Original Request Segment:</strong> {html.escape(task.request_segment)}</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.45, 1])
    with left:
        st.markdown(f"**Generated Content — {html.escape(task.output_title)}**")
        st.markdown(
            f'<div class="draft-content-box">{html.escape(task.generated_content)}</div>',
            unsafe_allow_html=True,
        )
    with right:
        avail_li = "".join(f"<li>{html.escape(x)}</li>" for x in task.available_information) or "<li>None provided</li>"
        miss_li = "".join(f"<li>{html.escape(x)}</li>" for x in task.missing_information) or "<li>No missing details flagged</li>"
        st.markdown(
            f"""
            <div class="meta-item" style="margin-bottom:0.55rem;">
                <div class="meta-key" style="color:#065f46;">Available Information</div>
                <ul style="margin:0.35rem 0 0 1.1rem;padding:0;font-size:0.83rem;color:#1f2937;">{avail_li}</ul>
            </div>
            <div class="meta-item">
                <div class="meta-key" style="color:#92400e;">Missing Information ({len(task.missing_information)})</div>
                <ul style="margin:0.35rem 0 0 1.1rem;padding:0;font-size:0.83rem;color:#1f2937;">{miss_li}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if task.warnings:
        warn_li = "".join(f"<li>{html.escape(w)}</li>" for w in task.warnings)
        st.markdown(
            f'<div class="alert-gold"><strong>Warnings ({len(task.warnings)})</strong><ul style="margin:0.3rem 0 0 1.1rem;padding:0;">{warn_li}</ul></div>',
            unsafe_allow_html=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)


def render_execution_timeline(trace: list[WorkflowStepTrace]) -> None:
    """Section C: Agent Execution Timeline."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("clock", size=17, color="#b8860b")} C. Agent Execution Timeline</div>',
        unsafe_allow_html=True,
    )
    if not trace:
        st.info("No execution trace entries recorded for this workflow.")
        return

    badge_map = {
        "completed": "pill-pass",
        "pending": "pill-gold",
        "warning": "pill-warn",
        "failed": "pill-fail",
    }
    html_parts = ['<div class="timeline-container">']
    for idx, step in enumerate(trace, start=1):
        cls = f"tl-{step.status}" if step.status in badge_map else "tl-pending"
        pill_cls = badge_map.get(step.status, "pill-muted")
        html_parts.append(
            f"""
            <div class="timeline-step {cls}">
                <span class="timeline-dot"></span>
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.4rem;">
                    <div style="font-weight:700;font-size:0.89rem;color:#111827;">
                        {idx}. {html.escape(step.stage)}
                        <span style="font-weight:500;color:#6b7280;font-size:0.8rem;"> · {html.escape(step.actor)}</span>
                    </div>
                    <div style="display:flex;align-items:center;gap:0.5rem;">
                        <span style="font-size:0.75rem;color:#6b7280;">{html.escape(format_timestamp(step.timestamp))}</span>
                        <span class="pill {pill_cls}">{html.escape(step.status.title())}</span>
                    </div>
                </div>
                <div style="font-size:0.84rem;color:#374151;margin-top:0.28rem;">{html.escape(step.detail)}</div>
            </div>
            """
        )
    html_parts.append("</div>")
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def render_validation_panel(workflow: WorkflowResult) -> None:
    """Section D: AI Quality & Validation with explicit PASS / FAIL indicators."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("shield-check", size=17, color="#b8860b")} D. AI Quality & Validation</div>',
        unsafe_allow_html=True,
    )
    if not workflow.tasks:
        st.info("No task outputs available to validate (workflow failed before agent output).")
        return

    no_hallucination_ok = all(t.director_verification.no_hallucination_check_passed for t in workflow.tasks)
    discount_ok = all(t.director_verification.discount_safeguard_passed for t in workflow.tasks)
    missing_detected = all(len(t.missing_information) > 0 for t in workflow.tasks)
    human_attention = any(t.director_verification.requires_human_attention for t in workflow.tasks)
    external_blocked = all(t.approval.external_action_blocked for t in workflow.tasks)

    all_compliance_checks: list[str] = []
    for t in workflow.tasks:
        for c in t.director_verification.compliance_checks:
            all_compliance_checks.append(f"[{t.task_id}] {c}")

    cards = [
        ("No Hallucination Check", no_hallucination_ok, "Verified no invented prices or ungrounded specs.", "PASS", "FAIL"),
        ("Discount Safeguard", discount_ok, "No commercial discount auto-accepted by AI.", "PASS", "FAIL"),
        ("Missing Info Detection", missing_detected, f"{sum(len(t.missing_information) for t in workflow.tasks)} gap(s) flagged across tasks.", "PASS", "REVIEW"),
        ("Human Attention Required", human_attention, "Mandatory human sign-off active before use.", "REQUIRED", "OPTIONAL"),
        ("External Action Performed", external_blocked, "Zero automatic emails sent or ads published.", "PASS (FALSE)", "FAIL"),
        ("Compliance Checks", len(all_compliance_checks) > 0 and all(t.director_verification.verified for t in workflow.tasks), f"{len(all_compliance_checks)} automated rule check(s) logged.", "PASS", "FAIL"),
    ]

    for row_start in range(0, len(cards), 3):
        cols = st.columns(3)
        for col, (title, passed, desc, p_lbl, f_lbl) in zip(cols, cards[row_start : row_start + 3]):
            with col:
                pill = (
                    f'<span class="pill pill-gold">{lucide_icon("alert-triangle", size=13, color="#8a6404")} {html.escape(p_lbl)}</span>'
                    if title == "Human Attention Required" and passed
                    else _pass_fail_pill(passed, p_lbl, f_lbl)
                )
                st.markdown(
                    f"""
                    <div class="val-card" style="margin-bottom:0.65rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;margin-bottom:0.4rem;">
                            <strong style="font-size:0.86rem;color:#111827;">{html.escape(title)}</strong>
                            {pill}
                        </div>
                        <div style="font-size:0.8rem;color:#6b7280;">{html.escape(desc)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    if all_compliance_checks:
        with st.expander(f"View All Compliance Check Logs ({len(all_compliance_checks)})"):
            for item in all_compliance_checks:
                st.markdown(f"- {item}")


def render_human_approval_center(
    workflow: WorkflowResult,
    *,
    user_role: str,
    reviewer_name: str,
    on_workflow_updated: Callable[[WorkflowResult], None],
) -> None:
    """Section E: Admin-gated Human Approval Center (never triggers external dispatch)."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("user-check", size=17, color="#b8860b")} E. Human Approval Center</div>',
        unsafe_allow_html=True,
    )

    is_admin = user_role.strip().lower() in {"admin", "administrator", "manager"}
    if not is_admin:
        st.markdown(
            f'<div class="alert-info">{lucide_icon("lock", size=14, color="#111827")} '
            "<strong>Read-Only Viewer Mode:</strong> Switch to an authorized <strong>Admin</strong> role in the sidebar to approve, reject, request modifications, or add review comments.</div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="alert-info"><strong>Dispatch Safeguard:</strong> Approving drafts or workflows validates content only. '
        "No customer email/message is sent and no advertisement is published automatically.</div>",
        unsafe_allow_html=True,
    )

    if workflow.error or not workflow.tasks:
        st.warning("This workflow cannot be approved because it failed before producing validated task drafts.")
        return

    # Workflow-level approval controls
    with st.container():
        st.markdown("**Complete Workflow Decision**")
        wf_col1, wf_col2, wf_col3 = st.columns([2.2, 0.9, 0.9])
        with wf_col1:
            wf_comment = st.text_input(
                "Workflow review comment",
                placeholder="Optional comment applied to complete workflow decision...",
                key=f"wf_comment_{workflow.workflow_id}",
                disabled=not is_admin,
                label_visibility="collapsed",
            )
        with wf_col2:
            if st.button(
                "Approve Complete Workflow",
                key=f"wf_approve_{workflow.workflow_id}",
                type="primary",
                disabled=not is_admin,
                use_container_width=True,
            ):
                try:
                    updated_wf = ApprovalManager.approve_workflow(
                        workflow,
                        reviewer=reviewer_name,
                        comment=wf_comment,
                        role=user_role,
                    )
                    on_workflow_updated(updated_wf)
                except (UnauthorizedAdminActionError, ValueError) as exc:
                    st.error(str(exc))
        with wf_col3:
            if st.button(
                "Reject Complete Workflow",
                key=f"wf_reject_{workflow.workflow_id}",
                disabled=not is_admin,
                use_container_width=True,
            ):
                try:
                    updated_wf = ApprovalManager.reject_workflow(
                        workflow,
                        reviewer=reviewer_name,
                        comment=wf_comment,
                        role=user_role,
                    )
                    on_workflow_updated(updated_wf)
                except (UnauthorizedAdminActionError, ValueError) as exc:
                    st.error(str(exc))

    st.markdown('<div style="border-bottom:1px solid #e5e7eb;margin:0.9rem 0;"></div>', unsafe_allow_html=True)

    # Individual task decisions
    for idx, task in enumerate(workflow.tasks):
        key_prefix = f"{workflow.workflow_id}_{task.task_id}"
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin:0.4rem 0;">
                <div>
                    <strong style="color:#111827;">{html.escape(task.task_id)} — {html.escape(task.title)}</strong>
                    <span style="color:#6b7280;font-size:0.82rem;"> ({html.escape(task.assigned_agent.value)})</span>
                </div>
                {_approval_pill(task.approval.status)}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if task.discount_requested:
            pct = f"{task.requested_discount_percent:g} %" if task.requested_discount_percent is not None else "requested"
            st.markdown(
                f"""
                <div class="alert-gold">
                    <strong>⚠ Separate Discount Authorization Required ({html.escape(pct)}):</strong>
                    Approving the draft text below does <strong>NOT</strong> authorize the discount.<br>
                    Current Discount Authorization Status: <strong>{html.escape(task.approval.discount_authorization_status.value)}</strong>
                </div>
                """,
                unsafe_allow_html=True,
            )

        comment_key = f"comment_{key_prefix}"
        comment_text = st.text_area(
            f"Review comment for {task.task_id}",
            value="",
            placeholder="Add a review comment (required when requesting modifications)...",
            height=68,
            key=comment_key,
            disabled=not is_admin,
        )

        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button(
                "Approve Draft",
                key=f"btn_app_{key_prefix}",
                type="primary",
                disabled=not is_admin,
                use_container_width=True,
            ):
                try:
                    updated_task = ApprovalManager.approve_task(
                        task, reviewer=reviewer_name, comment=comment_text, role=user_role
                    )
                    _update_single_task(workflow, idx, updated_task, on_workflow_updated)
                except UnauthorizedAdminActionError as exc:
                    st.error(str(exc))
        with b2:
            if st.button(
                "Request Modifications",
                key=f"btn_mod_{key_prefix}",
                disabled=not is_admin,
                use_container_width=True,
            ):
                try:
                    updated_task = ApprovalManager.request_modification(
                        task, reviewer=reviewer_name, comment=comment_text, role=user_role
                    )
                    _update_single_task(workflow, idx, updated_task, on_workflow_updated)
                except (UnauthorizedAdminActionError, ValueError) as exc:
                    st.error(str(exc))
        with b3:
            if st.button(
                "Reject Draft",
                key=f"btn_rej_{key_prefix}",
                disabled=not is_admin,
                use_container_width=True,
            ):
                try:
                    updated_task = ApprovalManager.reject_task(
                        task, reviewer=reviewer_name, comment=comment_text, role=user_role
                    )
                    _update_single_task(workflow, idx, updated_task, on_workflow_updated)
                except UnauthorizedAdminActionError as exc:
                    st.error(str(exc))
        with b4:
            if st.button(
                "Save Comment",
                key=f"btn_cmt_{key_prefix}",
                disabled=not is_admin,
                use_container_width=True,
            ):
                try:
                    updated_task = ApprovalManager.add_comment(
                        task, reviewer=reviewer_name, comment=comment_text, role=user_role
                    )
                    _update_single_task(workflow, idx, updated_task, on_workflow_updated)
                except (UnauthorizedAdminActionError, ValueError) as exc:
                    st.error(str(exc))

        if task.discount_requested:
            d1, d2 = st.columns(2)
            with d1:
                if st.button(
                    "Authorize Discount (Separate Action)",
                    key=f"btn_auth_disc_{key_prefix}",
                    disabled=not is_admin,
                    use_container_width=True,
                ):
                    try:
                        updated_task = ApprovalManager.decide_discount_authorization(
                            task, authorized=True, reviewer=reviewer_name, role=user_role
                        )
                        _update_single_task(workflow, idx, updated_task, on_workflow_updated)
                    except (UnauthorizedAdminActionError, ValueError) as exc:
                        st.error(str(exc))
            with d2:
                if st.button(
                    "Deny Discount (Separate Action)",
                    key=f"btn_deny_disc_{key_prefix}",
                    disabled=not is_admin,
                    use_container_width=True,
                ):
                    try:
                        updated_task = ApprovalManager.decide_discount_authorization(
                            task, authorized=False, reviewer=reviewer_name, role=user_role
                        )
                        _update_single_task(workflow, idx, updated_task, on_workflow_updated)
                    except (UnauthorizedAdminActionError, ValueError) as exc:
                        st.error(str(exc))

        if task.approval.decided_at or task.approval.comment or task.approval.audit_log:
            meta_parts = []
            if task.approval.decided_at:
                meta_parts.append(
                    f"Last decision by <strong>{html.escape(task.approval.decided_by or '—')}</strong> "
                    f"at {html.escape(format_timestamp(task.approval.decided_at))}"
                )
            if task.approval.comment:
                meta_parts.append(f"Comment: <em>{html.escape(task.approval.comment)}</em>")
            st.markdown(
                f'<div style="font-size:0.8rem;color:#4b5563;margin:0.35rem 0;">{" · ".join(meta_parts)}</div>',
                unsafe_allow_html=True,
            )
            if task.approval.audit_log:
                with st.expander(f"Audit Trail — {task.task_id} ({len(task.approval.audit_log)} event(s))"):
                    for entry in reversed(task.approval.audit_log):
                        cmt = f" — “{entry.comment}”" if entry.comment else ""
                        st.markdown(
                            f"- `{entry.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}` · "
                            f"**{entry.action}** by *{entry.actor}* (`{entry.role}`){cmt}"
                        )

        st.markdown('<div style="border-bottom:1px solid #f0f1f4;margin:0.85rem 0;"></div>', unsafe_allow_html=True)


def _update_single_task(
    workflow: WorkflowResult,
    index: int,
    updated_task: TaskResult,
    on_workflow_updated: Callable[[WorkflowResult], None],
) -> None:
    updated_tasks = list(workflow.tasks)
    updated_tasks[index] = updated_task
    updated_wf = workflow.model_copy(
        update={
            "tasks": updated_tasks,
            "workflow_approval_status": None,  # recompute from task statuses
        }
    )
    on_workflow_updated(updated_wf)
