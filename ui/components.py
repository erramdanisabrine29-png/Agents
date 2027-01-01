"""Composants UI réutilisables — Thème Olyra Digital (Aubergine & Lime)."""

from __future__ import annotations

import base64
import html
from collections.abc import Callable
from datetime import datetime
from functools import lru_cache
from pathlib import Path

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

_STATUS_LABELS_FR = {
    ApprovalStatus.APPROVED: "Approuvé",
    ApprovalStatus.PENDING: "En attente",
    ApprovalStatus.REJECTED: "Rejeté",
    ApprovalStatus.MODIFICATION_REQUESTED: "À modifier",
}

_AGENT_LABELS_FR = {
    AgentName.DIRECTOR.value: "Directeur IA",
    AgentName.COMMERCIAL.value: "Agent Commercial",
    AgentName.VEHICLE_SALES.value: "Agent Véhicules",
}


def _raw_html(markup: str) -> None:
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def format_timestamp(ts: datetime | None) -> str:
    if ts is None:
        return "—"
    return ts.strftime("%d/%m/%Y à %H:%M")


def format_duration_ms(ms: float | None) -> str:
    if ms is None:
        return "—"
    if ms < 1000:
        return f"{ms:.0f} ms"
    return f"{ms / 1000:.2f} s"


def _approval_pill(status: ApprovalStatus) -> str:
    cls_map = {
        ApprovalStatus.APPROVED: "pill-pass",
        ApprovalStatus.PENDING: "pill-warn",
        ApprovalStatus.REJECTED: "pill-fail",
        ApprovalStatus.MODIFICATION_REQUESTED: "pill-warn",
    }
    label = _STATUS_LABELS_FR.get(status, status.value)
    dot = '<span class="live-dot-amber"></span> ' if status == ApprovalStatus.PENDING else ""
    return f'<span class="pill {cls_map.get(status, "pill-muted")}">{dot}{html.escape(label)}</span>'


def _mode_pill(mode: ExecutionMode) -> str:
    if mode == ExecutionMode.LIVE:
        return '<span class="pill pill-aubergine"><span class="live-dot"></span> Gemini actif</span>'
    return '<span class="pill pill-muted">Mode démo</span>'


def _pass_fail_pill(passed: bool, pass_label: str = "Validé", fail_label: str = "À vérifier") -> str:
    cls = "pill-pass" if passed else "pill-fail"
    icon = "check-circle" if passed else "x-circle"
    color = "#14532D" if passed else "#881B1B"
    label = pass_label if passed else fail_label
    return f'<span class="pill {cls}">{lucide_icon(icon, size=13, color=color)} {html.escape(label)}</span>'


def _hero_svg_illustration() -> str:
    """Illustration vectorielle minimaliste Aubergine & Lime pour l'en-tête."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="142" height="78" viewBox="0 0 142 78" fill="none" aria-hidden="true">'
        '<rect x="2" y="6" width="54" height="66" rx="14" fill="#3A143A" stroke="#E8F57A" stroke-opacity="0.45" stroke-width="1.5"/>'
        '<rect x="13" y="18" width="22" height="6" rx="3" fill="#E8F57A"/>'
        '<rect x="13" y="30" width="32" height="5" rx="2.5" fill="#CBBAC9" fill-opacity="0.5"/>'
        '<rect x="13" y="40" width="26" height="5" rx="2.5" fill="#CBBAC9" fill-opacity="0.35"/>'
        '<circle cx="20" cy="56" r="5" fill="#E8F57A"/>'
        '<rect x="29" y="54" width="16" height="4" rx="2" fill="#E8F57A" fill-opacity="0.7"/>'
        '<path d="M56 39H74" stroke="#E8F57A" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 4"/>'
        '<circle cx="74" cy="39" r="14" fill="#E8F57A"/>'
        '<path d="M68 39.5L72 43.5L80 35.5" stroke="#1A071A" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M88 39H102" stroke="#E8F57A" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 4"/>'
        '<rect x="102" y="14" width="38" height="50" rx="12" fill="#2B0D2B" stroke="#CBBAC9" stroke-opacity="0.35" stroke-width="1.5"/>'
        '<circle cx="121" cy="30" r="8" fill="#4F1F4E" stroke="#E8F57A" stroke-width="1.5"/>'
        '<rect x="111" y="45" width="20" height="4.5" rx="2.25" fill="#CBBAC9" fill-opacity="0.6"/>'
        '<rect x="114" y="53" width="14" height="4" rx="2" fill="#E8F57A" fill-opacity="0.8"/>'
        '</svg>'
    )


@lru_cache(maxsize=1)
def _hero_portrait_data_uri() -> str:
    """Encode le portrait éditorial en base64 pour l'intégrer sans serveur statique."""
    img_path = Path(__file__).parent / "assets" / "hero_director.jpg"
    if not img_path.exists():
        return ""
    encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def render_olyra_hero(
    *,
    badge_html: str = "",
    total_workflows: int = 0,
    pending_count: int = 0,
) -> None:
    """Hero éditorial inspiré d'Olyra Digital avec portrait fondu, pilules et carte VOUS animée."""
    photo_uri = _hero_portrait_data_uri()
    photo_html = (
        f'<img src="{photo_uri}" alt="Directrice IA" class="olyra-hero-bg-photo" />'
        if photo_uri
        else ""
    )
    active_badge = (
        f'{pending_count} demande(s) en attente'
        if pending_count
        else 'Tout est à jour'
    )
    _raw_html(f"""
        <div class="olyra-hero">
            {photo_html}
            <div class="olyra-hero-inner" style="grid-template-columns:1fr;">
                <div style="max-width:620px;">
                    <h1 class="olyra-hero-title">
                        Plus de <span class="accent">clarté.</span><br/>
                        Plus de demandes<br/>
                        <span class="accent">maîtrisées.</span>
                    </h1>
                    <p class="olyra-hero-desc">
                        Le Directeur IA analyse chaque message, coordonne les agents spécialisés et vous présente
                        des brouillons propres prêts à valider. Aucune erreur, aucun envoi sans vous.
                    </p>
                    <div style="display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap;">
                        {badge_html}
                        <span class="pill" style="background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.18);color:#F6F3F6;">
                            {total_workflows} flux enregistrés
                        </span>
                    </div>
                </div>
            </div>
        </div>
        """)


def render_olyra_callout() -> None:
    """Bandeau éditorial de conclusion style Olyra Digital."""
    _raw_html("""
        <div class="olyra-callout">
            <div>
                <div class="olyra-eyebrow" style="margin-bottom:0.35rem;">
                    PILOTAGE · CONTRÔLE &amp; FIABILITÉ
                </div>
                <div class="olyra-callout-title">
                    Ne perdez plus <span class="accent">une seule</span><br/>
                    demande client.
                </div>
                <div style="font-size:0.9rem;color:#CBBAC9;line-height:1.5;">
                    Devis en attente, annonces véhicules, demandes de remise : gardez une vue claire et validez
                    chaque réponse en toute confiance.
                </div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:0.88rem;color:#F6F3F6;line-height:1.55;">
                    Toutes les actions externes restent bloquées tant que vous n’avez pas approuvé.
                </div>
            </div>
        </div>
        """)


def render_marquee_banner() -> None:
    """Bandeau défilant continu avec séparateurs étoiles lime (✦)."""
    items = [
        "Directeur IA",
        "Agent Commercial",
        "Agent Véhicules",
        "Validation Humaine",
        "Zéro Hallucination",
    ]
    segment = "".join(
        f'<span class="marquee-item">{html.escape(label)} <span class="marquee-star">✦</span></span>'
        for label in items
    )
    st.html(
        f'<div class="marquee-shell" aria-label="Capacités de la plateforme">'
        f'<div class="marquee-track">{segment}{segment}{segment}{segment}</div>'
        f'</div>'
    )


def render_page_header(
    title: str,
    subtitle: str,
    right_badge_html: str = "",
    title_accent: str = "",
    show_illustration: bool = False,
) -> None:
    accent_html = (
        f' <span class="page-title-accent">{html.escape(title_accent)}</span>'
        if title_accent
        else ""
    )
    visual_html = _hero_svg_illustration() if show_illustration else ""
    _raw_html(f"""
        <div class="hero-header">
            <div class="hero-header-grid">
                <div>
                    <h1 class="page-title">{html.escape(title)}{accent_html}</h1>
                    <div class="page-subtitle">{html.escape(subtitle)}</div>
                </div>
                <div class="hero-visual-wrap">
                    {visual_html}
                    <div>{right_badge_html}</div>
                </div>
            </div>
        </div>
        """)


def render_kpi_cards(workflows: list[WorkflowResult], *, total_agents: int = 3) -> None:
    """Affiche 6 cartes KPI épurées sur une grille unique."""
    total_wf = len(workflows)
    completed_wf = sum(1 for wf in workflows if wf.is_completed)
    pending_wf = sum(1 for wf in workflows if wf.has_pending_approvals)
    failed_wf = sum(1 for wf in workflows if wf.error is not None)
    durations = [wf.execution_duration_ms for wf in workflows if wf.execution_duration_ms is not None]
    avg_duration = sum(durations) / len(durations) if durations else None

    metrics = [
        ("Demandes traitées", str(total_wf), "Historique complet", "layers", "#230922"),
        ("Terminées", str(completed_wf), "Exécutées sans erreur", "check-circle", "#14532D"),
        ("À valider", str(pending_wf), "En attente d'action", "clock", "#713F12"),
        ("Erreurs", str(failed_wf), "Incidents API / config", "x-circle", "#881B1B"),
        ("Agents IA actifs", str(total_agents), "Directeur · Commercial · Véhicules", "bot", "#230922"),
        ("Temps moyen", format_duration_ms(avg_duration), "Par exécution", "zap", "#230922"),
    ]

    cols = st.columns(6)
    for idx, (col, (label, value, sub, icon_name, icon_color)) in enumerate(zip(cols, metrics), start=1):
        with col:
            _raw_html(f"""
                <div class="kpi-card stagger-{idx}">
                    <div class="kpi-top">
                        <span class="kpi-label">{html.escape(label)}</span>
                        <span class="kpi-icon-wrap">{lucide_icon(icon_name, size=15, color=icon_color)}</span>
                    </div>
                    <div class="kpi-value">{html.escape(value)}</div>
                    <div class="kpi-sub">{html.escape(sub)}</div>
                </div>
                """)


@lru_cache(maxsize=1)
def _architecture_diagram_data_uri() -> str:
    """Encode le schéma d'architecture en base64 pour un chargement instantané."""
    img_path = Path(__file__).parent / "assets" / "architecture_diagram.jpg"
    if not img_path.exists():
        return ""
    encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def render_pdf_architecture_diagram() -> None:
    """Affiche l'illustration d'architecture de la mini-équipe IA."""
    img_uri = _architecture_diagram_data_uri()
    if not img_uri:
        return
    _raw_html(
        f"""
        <div class="section-heading">{lucide_icon("layers", size=18, color="#230922")} Architecture de la mini-équipe IA</div>
        <div style="border-radius:18px;overflow:hidden;border:1px solid rgba(232,245,122,0.22);box-shadow:0 16px 38px rgba(24,5,23,0.18);margin-bottom:1.1rem;background:#180517;">
            <img src="{img_uri}" alt="Architecture de la mini-équipe IA" style="width:100%;height:auto;display:block;" />
        </div>
        """
    )


def render_pdf_rules_card() -> None:
    """Affiche clairement les 3 règles officielles du PDF."""
    _raw_html(
        f"""
        <div class="section-heading">{lucide_icon("shield-check", size=18, color="#230922")} Les règles</div>
        <div class="saas-card" style="padding:1.1rem 1.35rem;">
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:0.85rem;">
                <div class="meta-item" style="display:flex;align-items:center;gap:0.55rem;">
                    {lucide_icon("check-circle", size=16, color="#14532D")}
                    <span style="font-size:0.86rem;font-weight:600;color:#1E0A1D;">Les agents n’inventent rien : ni prix, ni détail.</span>
                </div>
                <div class="meta-item" style="display:flex;align-items:center;gap:0.55rem;">
                    {lucide_icon("alert-triangle", size=16, color="#713F12")}
                    <span style="font-size:0.86rem;font-weight:600;color:#1E0A1D;">Ils signalent les informations qui manquent.</span>
                </div>
                <div class="meta-item" style="display:flex;align-items:center;gap:0.55rem;">
                    {lucide_icon("lock", size=16, color="#230922")}
                    <span style="font-size:0.86rem;font-weight:600;color:#1E0A1D;">N’utilisez aucune vraie donnée de client.</span>
                </div>
            </div>
        </div>
        """
    )


def render_agent_overview_cards(active_wf: WorkflowResult | None = None) -> None:
    """Affiche l'équipe d'agents IA et le rôle de validation humaine."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("bot", size=18, color="#230922")} Votre équipe IA & gouvernance</div>',
        unsafe_allow_html=True,
    )
    director_sub = "Analyse et aiguillage"
    commercial_sub = "Devis & remises encadrées"
    vehicle_sub = "Annonces véhicules"

    if active_wf and not active_wf.error:
        c_count = sum(1 for t in active_wf.tasks if t.assigned_agent == AgentName.COMMERCIAL)
        v_count = sum(1 for t in active_wf.tasks if t.assigned_agent == AgentName.VEHICLE_SALES)
        director_sub = f"{len(active_wf.tasks)} tâche(s) vérifiée(s)"
        commercial_sub = f"{c_count} réponse(s) prête(s)" if c_count else "En veille"
        vehicle_sub = f"{v_count} annonce(s) prête(s)" if v_count else "En veille"

    items = [
        ("Directeur IA", "Analyse chaque demande client, répartit les tâches et contrôle la qualité finale.", director_sub, "shield-check"),
        ("Agent Commercial", "Rédige les réponses et devis clients en respectant les règles sur les remises.", commercial_sub, "message-square"),
        ("Agent Véhicules", "Crée des annonces structurées à partir uniquement des informations vérifiées.", vehicle_sub, "car"),
        ("Validation Humaine", "Décision finale : vous approuvez chaque brouillon et chaque remise avant tout envoi.", "Envoi auto désactivé", "user-check"),
    ]
    cols = st.columns(4)
    for idx, (col, (name, role, status_txt, icon_name)) in enumerate(zip(cols, items), start=1):
        with col:
            _raw_html(f"""
                <div class="saas-card saas-card-interactive saas-card-accent stagger-{idx}" style="height:100%;">
                    <div style="display:flex;align-items:center;gap:0.5rem;font-weight:800;color:#1E0A1D;font-size:0.96rem;">
                        {lucide_icon(icon_name, size=17, color="#230922")}
                        {html.escape(name)}
                    </div>
                    <div style="font-size:0.82rem;color:#5A4D59;margin:0.5rem 0 0.85rem 0;line-height:1.48;">
                        {html.escape(role)}
                    </div>
                    <span class="pill pill-muted">{html.escape(status_txt)}</span>
                </div>
                """)


def render_workflow_stepper(workflow: WorkflowResult) -> None:
    """Affiche le parcours visuel en 5 étapes numérotées avec badge VOUS / ACTION REQUISE."""
    has_error = workflow.error is not None
    has_tasks = len(workflow.tasks) > 0
    is_pending = workflow.has_pending_approvals and not has_error
    is_approved = workflow.overall_approval_status == ApprovalStatus.APPROVED and not has_error

    steps = [
        ("1", "Demande", "Message client reçu", True, False),
        ("2", "Analyse du Directeur", "Répartition des tâches", not has_error, False),
        ("3", "Réponse / Annonce", f"{len(workflow.tasks)} brouillon(s) généré(s)", has_tasks, False),
        ("4", "Contrôle qualité", "Vérification anti-erreur", has_tasks and not has_error, False),
        (
            "5",
            "Validation humaine",
            "Approuvé par vos soins" if is_approved else "Votre décision est attendue",
            is_approved,
            is_pending,
        ),
    ]

    cards_html = ['<div class="stepper-wrap">']
    for num, title, sub, done, needs_action in steps:
        cls = "step-card"
        if needs_action:
            cls += " is-action"
        elif done:
            cls += " is-done"
        badge = (
            '<div style="margin-top:0.25rem;"><span class="badge-action-required">● VOUS / ACTION REQUISE</span></div>'
            if needs_action
            else ""
        )
        cards_html.append(
            f"""
            <div class="{cls}">
                <div style="display:flex;align-items:center;gap:0.5rem;">
                    <span class="step-num">{num}</span>
                    <span class="step-title">{html.escape(title)}</span>
                </div>
                <div class="step-sub">{html.escape(sub)}</div>
                {badge}
            </div>
            """
        )
    cards_html.append("</div>")
    _raw_html("".join(cards_html))


def render_workflows_table(
    workflows: list[WorkflowResult],
    on_view_details: Callable[[str], None],
) -> None:
    """Tableau filtrable et clair des demandes récentes."""
    if not workflows:
        empty_svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64" fill="none" style="margin-bottom:0.8rem;">'
            '<rect x="8" y="12" width="48" height="40" rx="12" fill="#F6F3F6" stroke="#E2DAE2" stroke-width="2"/>'
            '<rect x="18" y="24" width="18" height="4" rx="2" fill="#230922" fill-opacity="0.25"/>'
            '<rect x="18" y="34" width="28" height="4" rx="2" fill="#230922" fill-opacity="0.15"/>'
            '<circle cx="46" cy="26" r="6" fill="#E8F57A" stroke="#1A071A" stroke-width="1.5"/>'
            '</svg>'
        )
        _raw_html(f"""
            <div class="saas-card" style="text-align:center;padding:2.6rem 1.5rem;">
                {empty_svg}
                <div style="font-weight:800;color:#1E0A1D;font-size:1.05rem;">Aucune demande enregistrée</div>
                <div style="color:#5A4D59;font-size:0.88rem;margin-top:0.4rem;">
                    Lancez une nouvelle demande depuis le menu latéral ou importez un fichier existant.
                </div>
            </div>
            """)
        return

    f_col2, f_col3 = st.columns(2)
    with f_col2:
        status_options = [
            "Tous les statuts",
            "En attente",
            "Approuvé",
            "À modifier",
            "Rejeté",
            "Erreur",
        ]
        status_filter = st.selectbox(
            "Statut",
            options=status_options,
            label_visibility="collapsed",
            key="wf_table_status",
        )
    with f_col3:
        mode_filter = st.selectbox(
            "Mode",
            options=["Tous les modes", "Gemini actif", "Mode démo"],
            label_visibility="collapsed",
            key="wf_table_mode",
        )

    status_map_back = {v: k for k, v in _STATUS_LABELS_FR.items()}
    filtered: list[WorkflowResult] = []
    for wf in workflows:
        if mode_filter == "Gemini actif" and wf.execution_mode != ExecutionMode.LIVE:
            continue
        if mode_filter == "Mode démo" and wf.execution_mode != ExecutionMode.DEMO:
            continue
        if status_filter == "Erreur" and wf.error is None:
            continue
        elif status_filter not in ("Tous les statuts", "Erreur"):
            expected = status_map_back.get(status_filter)
            if wf.error is not None or wf.overall_approval_status != expected:
                continue
        filtered.append(wf)

    if not filtered:
        st.info("Aucun flux ne correspond à votre recherche.")
        return

    st.markdown('<div class="saas-card" style="padding:0.9rem 1.2rem;">', unsafe_allow_html=True)
    header_cols = st.columns([1.15, 2.5, 0.7, 1.4, 1.05, 1.15, 1.15, 0.95])
    headers = [
        "Référence",
        "Demande client",
        "Tâches",
        "Agents mobilisés",
        "Mode",
        "Date",
        "Statut",
        "Action",
    ]
    for col, label in zip(header_cols, headers):
        col.markdown(f'<div class="table-header-row">{label}</div>', unsafe_allow_html=True)

    for wf in filtered:
        row_cols = st.columns([1.15, 2.5, 0.7, 1.4, 1.05, 1.15, 1.15, 0.95])
        req_preview = (
            wf.original_request[:78] + "…"
            if len(wf.original_request) > 78
            else wf.original_request
        )
        agents_str = ", ".join(
            _AGENT_LABELS_FR.get(a, a.replace(" Agent", "")) for a in wf.assigned_agents
        ) or "—"
        approval_html = (
            '<span class="pill pill-fail">Erreur</span>'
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
            f'<div class="table-cell"><strong>{len(wf.tasks)}</strong></div>',
            unsafe_allow_html=True,
        )
        row_cols[3].markdown(
            f'<div class="table-cell" style="font-size:0.81rem;color:#5A4D59;">{html.escape(agents_str)}</div>',
            unsafe_allow_html=True,
        )
        row_cols[4].markdown(
            f'<div class="table-cell">{_mode_pill(wf.execution_mode)}</div>',
            unsafe_allow_html=True,
        )
        row_cols[5].markdown(
            f'<div class="table-cell" style="font-size:0.79rem;color:#5A4D59;">{html.escape(wf.created_at.strftime("%d/%m %H:%M"))}</div>',
            unsafe_allow_html=True,
        )
        row_cols[6].markdown(
            f'<div class="table-cell">{approval_html}</div>',
            unsafe_allow_html=True,
        )
        with row_cols[7]:
            if st.button("Voir →", key=f"view_{wf.workflow_id}", use_container_width=True):
                on_view_details(wf.workflow_id)
        st.markdown('<div style="border-bottom:1px solid #F0EAF0;margin:0.15rem 0;"></div>', unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


def render_general_info_section(workflow: WorkflowResult) -> None:
    """Étape 1 & 2 : Résumé général de la demande."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("activity", size=18, color="#230922")} 1. Résumé de la demande</div>',
        unsafe_allow_html=True,
    )
    wf_status_html = (
        '<span class="pill pill-fail">Erreur</span>'
        if workflow.error
        else _approval_pill(workflow.overall_approval_status)
    )
    _raw_html(f"""
        <div class="saas-card saas-card-accent">
            <div class="meta-grid">
                <div class="meta-item">
                    <div class="meta-key">Référence</div>
                    <div class="meta-val"><code>{html.escape(workflow.workflow_id)}</code></div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Créé le</div>
                    <div class="meta-val">{html.escape(format_timestamp(workflow.created_at))}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Modèle IA</div>
                    <div class="meta-val">{html.escape(workflow.model_used)}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Mode</div>
                    <div class="meta-val">{_mode_pill(workflow.execution_mode)}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Statut global</div>
                    <div class="meta-val">{wf_status_html}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-key">Durée</div>
                    <div class="meta-val">{html.escape(format_duration_ms(workflow.execution_duration_ms))}</div>
                </div>
            </div>
            <div style="margin-top:1rem;">
                <div class="meta-key">Demande client d'origine</div>
                <div style="font-size:0.96rem;color:#1E0A1D;margin-top:0.25rem;font-weight:600;line-height:1.5;">
                    {html.escape(workflow.original_request)}
                </div>
            </div>
            <div style="margin-top:0.8rem;">
                <div class="meta-key">Analyse du Directeur IA</div>
                <div style="font-size:0.88rem;color:#5A4D59;margin-top:0.25rem;line-height:1.5;">
                    {html.escape(workflow.intent_summary)}
                </div>
            </div>
        </div>
        """)
    if workflow.error:
        st.markdown(
            f'<div class="alert-coral"><strong>Erreur d’exécution :</strong> {html.escape(workflow.error)}</div>',
            unsafe_allow_html=True,
        )


def render_task_card(task: TaskResult) -> None:
    """Étape 3 : Carte de tâche et brouillon généré."""
    exec_cls = {
        "completed": "pill-pass",
        "warning": "pill-warn",
        "failed": "pill-fail",
    }.get(task.execution_status, "pill-muted")
    exec_lbl = {
        "completed": "Terminé",
        "warning": "Attention",
        "failed": "Erreur",
    }.get(task.execution_status, task.execution_status)
    agent_fr = _AGENT_LABELS_FR.get(task.assigned_agent.value, task.assigned_agent.value)

    _raw_html(f"""
        <div class="saas-card-dark-header">
            <div style="display:flex;align-items:center;gap:0.65rem;flex-wrap:wrap;">
                <span style="font-weight:800;font-size:0.98rem;color:#FFFFFF;">{html.escape(task.title)}</span>
                <span style="font-size:0.76rem;color:#E8F57A;"><code>{html.escape(task.task_id)}</code></span>
            </div>
            <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
                <span class="pill pill-lime">{html.escape(agent_fr)}</span>
                <span class="pill {exec_cls}">{html.escape(exec_lbl)}</span>
                {_approval_pill(task.approval.status)}
            </div>
        </div>
        """)
    st.markdown('<div class="saas-card-body">', unsafe_allow_html=True)

    meta_cols = st.columns(4)
    meta_pairs = [
        ("Type de tâche", task.task_type.value.replace("_", " ").title()),
        ("Format", task.output_kind.replace("_", " ").title()),
        ("Agent assigné", agent_fr),
        ("Durée", format_duration_ms(task.execution_duration_ms)),
    ]
    for col, (k, v) in zip(meta_cols, meta_pairs):
        col.markdown(
            f'<div class="meta-item"><div class="meta-key">{html.escape(k)}</div><div class="meta-val" style="font-size:0.84rem;">{html.escape(v)}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        f'<div style="margin:0.8rem 0 0.6rem 0;font-size:0.85rem;color:#5A4D59;"><strong>Extrait de la demande :</strong> {html.escape(task.request_segment)}</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.45, 1])
    with left:
        st.markdown(f"**{html.escape(task.output_title)}**")
        st.markdown(
            f'<div class="draft-content-box">{html.escape(task.generated_content)}</div>',
            unsafe_allow_html=True,
        )
    with right:
        avail_li = "".join(f"<li>{html.escape(x)}</li>" for x in task.available_information) or "<li>Aucune information fournie</li>"
        miss_li = "".join(f"<li>{html.escape(x)}</li>" for x in task.missing_information) or "<li>Aucun élément manquant</li>"
        _raw_html(f"""
            <div class="meta-item" style="margin-bottom:0.65rem;">
                <div class="meta-key" style="color:#14532D;">Informations confirmées</div>
                <ul style="margin:0.35rem 0 0 1.1rem;padding:0;font-size:0.83rem;color:#1E0A1D;">{avail_li}</ul>
            </div>
            <div class="meta-item">
                <div class="meta-key" style="color:#713F12;">À préciser ({len(task.missing_information)})</div>
                <ul style="margin:0.35rem 0 0 1.1rem;padding:0;font-size:0.83rem;color:#1E0A1D;">{miss_li}</ul>
            </div>
            """)

    if task.warnings:
        warn_li = "".join(f"<li>{html.escape(w)}</li>" for w in task.warnings)
        st.markdown(
            f'<div class="alert-lime"><strong>Points de vigilance ({len(task.warnings)})</strong><ul style="margin:0.3rem 0 0 1.1rem;padding:0;">{warn_li}</ul></div>',
            unsafe_allow_html=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)


def render_execution_timeline(trace: list[WorkflowStepTrace]) -> None:
    """Chronologie détaillée des étapes d'exécution."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("clock", size=18, color="#230922")} Chronologie d’exécution</div>',
        unsafe_allow_html=True,
    )
    if not trace:
        st.info("Aucune trace d’exécution enregistrée pour ce flux.")
        return

    badge_map = {
        "completed": ("pill-pass", "Terminé"),
        "pending": ("pill-warn", "En attente"),
        "warning": ("pill-warn", "Attention"),
        "failed": ("pill-fail", "Erreur"),
    }
    html_parts = ['<div class="timeline-container">']
    for idx, step in enumerate(trace, start=1):
        cls = f"tl-{step.status}" if step.status in badge_map else "tl-pending"
        pill_cls, status_fr = badge_map.get(step.status, ("pill-muted", step.status))
        html_parts.append(
            f"""
            <div class="timeline-step {cls}">
                <span class="timeline-dot"></span>
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.4rem;">
                    <div style="font-weight:700;font-size:0.9rem;color:#1E0A1D;">
                        {idx}. {html.escape(step.stage)}
                        <span style="font-weight:500;color:#5A4D59;font-size:0.81rem;"> · {html.escape(step.actor)}</span>
                    </div>
                    <div style="display:flex;align-items:center;gap:0.5rem;">
                        <span style="font-size:0.75rem;color:#5A4D59;">{html.escape(format_timestamp(step.timestamp))}</span>
                        <span class="pill {pill_cls}">{html.escape(status_fr)}</span>
                    </div>
                </div>
                <div style="font-size:0.84rem;color:#5A4D59;margin-top:0.28rem;">{html.escape(step.detail)}</div>
            </div>
            """
        )
    html_parts.append("</div>")
    _raw_html("".join(html_parts))


def render_validation_panel(workflow: WorkflowResult) -> None:
    """Étape 4 : Contrôle qualité et garde-fous IA."""
    st.markdown(
        f'<div class="section-heading">{lucide_icon("shield-check", size=18, color="#230922")} 4. Contrôle qualité</div>',
        unsafe_allow_html=True,
    )
    if not workflow.tasks:
        st.info("Aucune tâche disponible à contrôler.")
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
        ("Aucune invention", no_hallucination_ok, "Aucun prix ni détail non vérifié n’a été inventé.", "Validé", "À vérifier"),
        ("Protection remises", discount_ok, "Aucune remise accordée sans votre accord explicite.", "Validé", "À vérifier"),
        ("Détection des manques", missing_detected, f"{sum(len(t.missing_information) for t in workflow.tasks)} point(s) à préciser repéré(s).", "Validé", "À vérifier"),
        ("Validation humaine", human_attention, "Votre accord est requis avant toute diffusion.", "VOUS / REQUIS", "Optionnel"),
        ("Envoi automatique", external_blocked, "Aucun email envoyé ni annonce publiée sans vous.", "Bloqué", "Attention"),
        ("Conformité globale", len(all_compliance_checks) > 0 and all(t.director_verification.verified for t in workflow.tasks), f"{len(all_compliance_checks)} vérification(s) enregistrée(s).", "Validé", "À vérifier"),
    ]

    for row_start in range(0, len(cards), 3):
        cols = st.columns(3)
        for col, (title, passed, desc, p_lbl, f_lbl) in zip(cols, cards[row_start : row_start + 3]):
            with col:
                pill = (
                    f'<span class="badge-action-required">● {html.escape(p_lbl)}</span>'
                    if title == "Validation humaine" and passed
                    else _pass_fail_pill(passed, p_lbl, f_lbl)
                )
                _raw_html(f"""
                    <div class="val-card" style="margin-bottom:0.7rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;margin-bottom:0.45rem;">
                            <strong style="font-size:0.88rem;color:#1E0A1D;">{html.escape(title)}</strong>
                            {pill}
                        </div>
                        <div style="font-size:0.81rem;color:#5A4D59;line-height:1.4;">{html.escape(desc)}</div>
                    </div>
                    """)

    if all_compliance_checks:
        with st.expander(f"Voir le détail des {len(all_compliance_checks)} vérifications"):
            for item in all_compliance_checks:
                st.markdown(f"- {item}")


def render_human_approval_center(
    workflow: WorkflowResult,
    *,
    user_role: str,
    reviewer_name: str,
    on_workflow_updated: Callable[[WorkflowResult], None],
) -> None:
    """Étape 5 : Centre de validation humaine avec badge VOUS / ACTION REQUISE."""
    badge = (
        ' <span class="badge-action-required">● VOUS / ACTION REQUISE</span>'
        if workflow.has_pending_approvals and not workflow.error
        else ""
    )
    st.markdown(
        f'<div class="section-heading">{lucide_icon("user-check", size=18, color="#230922")} 5. Validation humaine{badge}</div>',
        unsafe_allow_html=True,
    )

    if workflow.has_pending_approvals and not workflow.error:
        _raw_html("""
            <div class="action-glow-card">
                <div>
                    <div style="font-weight:800;font-size:1rem;color:#FFFFFF;">Votre validation est requise</div>
                    <div style="font-size:0.83rem;color:#CBBAC9;margin-top:0.2rem;">
                        Relisez les brouillons ci-dessous puis approuvez ou demandez une modification.
                    </div>
                </div>
                <span class="badge-action-required">● VOUS / ACTION REQUISE</span>
            </div>
            """)

    is_admin = user_role.strip().lower() in {"admin", "administrator", "manager"}
    if not is_admin:
        st.markdown(
            f'<div class="alert-info">{lucide_icon("lock", size=14, color="#230922")} '
            "<strong>Mode lecture seule :</strong> passez en rôle <strong>Administrateur</strong> dans le menu latéral pour approuver ou rejeter les brouillons.</div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="alert-info"><strong>Sécurité :</strong> valider un brouillon enregistre votre décision uniquement. '
        "Aucun message client n’est envoyé et aucune annonce n’est publiée automatiquement.</div>",
        unsafe_allow_html=True,
    )

    if workflow.error or not workflow.tasks:
        st.warning("Ce flux ne peut pas être approuvé car il a échoué avant la génération des brouillons.")
        return

    with st.container():
        st.markdown("**Décision sur l’ensemble du flux**")
        wf_col1, wf_col2, wf_col3 = st.columns([2.1, 1.0, 0.9])
        with wf_col1:
            wf_comment = st.text_input(
                "Commentaire global",
                placeholder="Commentaire facultatif appliqué à la décision…",
                key=f"wf_comment_{workflow.workflow_id}",
                disabled=not is_admin,
                label_visibility="collapsed",
            )
        with wf_col2:
            if st.button(
                "Approuver tout →",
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
                "Rejeter tout",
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

    st.markdown('<div style="border-bottom:1px solid #E2DAE2;margin:1rem 0;"></div>', unsafe_allow_html=True)

    for idx, task in enumerate(workflow.tasks):
        key_prefix = f"{workflow.workflow_id}_{task.task_id}"
        agent_fr = _AGENT_LABELS_FR.get(task.assigned_agent.value, task.assigned_agent.value)
        _raw_html(f"""
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin:0.45rem 0;">
                <div>
                    <strong style="color:#1E0A1D;">{html.escape(task.task_id)} — {html.escape(task.title)}</strong>
                    <span style="color:#5A4D59;font-size:0.83rem;"> ({html.escape(agent_fr)})</span>
                </div>
                {_approval_pill(task.approval.status)}
            </div>
            """)

        if task.discount_requested:
            pct = f"{task.requested_discount_percent:g} %" if task.requested_discount_percent is not None else "demandée"
            _raw_html(f"""
                <div class="alert-lime">
                    <strong>Autorisation de remise séparée ({html.escape(pct)}) :</strong>
                    approuver le texte ne valide <strong>pas</strong> la remise.<br>
                    Statut actuel de la remise : <strong>{html.escape(task.approval.discount_authorization_status.value)}</strong>
                </div>
                """)

        comment_key = f"comment_{key_prefix}"
        comment_text = st.text_area(
            f"Commentaire pour {task.task_id}",
            value="",
            placeholder="Ajoutez une note (obligatoire pour demander des modifications)…",
            height=68,
            key=comment_key,
            disabled=not is_admin,
        )

        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button(
                "Approuver →",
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
                "À modifier",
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
                "Rejeter",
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
                "Enregistrer note",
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
                    "Autoriser la remise →",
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
                    "Refuser la remise",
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
                    f"Dernière décision par <strong>{html.escape(task.approval.decided_by or '—')}</strong> "
                    f"le {html.escape(format_timestamp(task.approval.decided_at))}"
                )
            if task.approval.comment:
                meta_parts.append(f"Note : <em>{html.escape(task.approval.comment)}</em>")
            st.markdown(
                f'<div style="font-size:0.81rem;color:#5A4D59;margin:0.4rem 0;">{" · ".join(meta_parts)}</div>',
                unsafe_allow_html=True,
            )
            if task.approval.audit_log:
                with st.expander(f"Historique des actions — {task.task_id} ({len(task.approval.audit_log)})"):
                    for entry in reversed(task.approval.audit_log):
                        cmt = f" — « {entry.comment} »" if entry.comment else ""
                        st.markdown(
                            f"- `{entry.timestamp.strftime('%d/%m/%Y %H:%M:%S')}` · "
                            f"**{entry.action}** par *{entry.actor}* (`{entry.role}`){cmt}"
                        )

        st.markdown('<div style="border-bottom:1px solid #F0EAF0;margin:0.9rem 0;"></div>', unsafe_allow_html=True)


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
            "workflow_approval_status": None,
        }
    )
    on_workflow_updated(updated_wf)
