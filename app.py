"""Tableau de bord de suivi des flux multi-agents (Streamlit — Thème Olyra Digital)."""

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
    render_marquee_banner,
    render_olyra_callout,
    render_olyra_hero,
    render_page_header,
    render_pdf_architecture_diagram,
    render_pdf_rules_card,
    render_raw_json_viewer,
    render_task_card,
    render_validation_panel,
    render_workflow_stepper,
    render_workflows_table,
)

configure_logging()

st.set_page_config(
    page_title=f"{APP_NAME} — Console Olyra",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(ADMIN_DASHBOARD_CSS, unsafe_allow_html=True)

NAV_OVERVIEW = "Aperçu"
NAV_DETAILS = "Détails du flux"
NAV_RUN = "Nouvelle demande"
NAV_IMPORT = "Importer JSON"

WF_TEST_CASE_ID = "wf-78acdcomf"
WF_TEST_CASE_REQUEST = (
    "Mme Durand veut un devis pour son hangar. Et vends aussi la vieille remorque."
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
        st.session_state.reviewer_name = "Responsable Olyra"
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
                <div class="sidebar-brand-sub">Pilotage IA · Olyra Digital</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sidebar-section-label">Navigation</div>', unsafe_allow_html=True)
        nav_items = [
            (NAV_OVERVIEW, "layout-dashboard", "Aperçu"),
            (NAV_DETAILS, "activity", "Détails du flux"),
            (NAV_RUN, "zap", "Nouvelle demande"),
            (NAV_IMPORT, "file-json", "Importer JSON"),
        ]
        for page_key, _icon, label in nav_items:
            is_active = st.session_state.nav_page == page_key
            display_label = f"●  {label}" if is_active else f"    {label}"
            if st.button(
                display_label,
                key=f"nav_pill_{page_key}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.nav_page = page_key
                    st.rerun()

        st.markdown(
            '<div style="border-top:1px solid rgba(203,186,201,0.16);margin:1.1rem 0 0.6rem 0;"></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="sidebar-section-label">Accès & profil</div>', unsafe_allow_html=True)
        role_choice = st.selectbox(
            "Rôle utilisateur",
            options=["admin", "viewer"],
            format_func=lambda r: "Administrateur (Complet)" if r == "admin" else "Lecteur (Lecture seule)",
            index=0 if st.session_state.user_role == "admin" else 1,
            key="sidebar_role_select",
        )
        st.session_state.user_role = role_choice

        reviewer_name = st.text_input(
            "Nom du validateur",
            key="reviewer_name",
            placeholder="Enregistré dans le journal",
        )

        if role_choice == "admin":
            mode_label = (
                "MODE DÉMO / TEST"
                if workflow_engine.mode == ExecutionMode.DEMO
                else "API Gemini active"
            )
            st.markdown(
                f"""
                <div class="sidebar-status-box">
                    <div style="font-weight:800;color:#E8F57A;margin-bottom:0.28rem;display:flex;align-items:center;gap:0.4rem;">
                        <span class="live-dot"></span>
                        {html.escape(mode_label)}
                    </div>
                    <div style="color:#FFFFFF;font-size:0.78rem;">Modèle : <code>{html.escape(workflow_engine.model_name)}</code></div>
                    <div style="color:#CBBAC9;font-size:0.72rem;margin-top:0.22rem;">{html.escape(key_status)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="sidebar-status-box">
                    <div style="font-weight:700;color:#FFFFFF;">Session lecture seule</div>
                    <div style="color:#CBBAC9;font-size:0.73rem;margin-top:0.2rem;">
                        Les validations et paramètres API nécessitent le rôle Administrateur.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        return st.session_state.nav_page, role_choice, reviewer_name


def _status_badge_html(workflow_engine: BusinessAssistantWorkflow) -> str:
    if workflow_engine.mode == ExecutionMode.DEMO:
        return '<span class="pill pill-muted">Mode démo / test</span>'
    return (
        '<span class="pill pill-lime">'
        '<span class="live-dot" style="background:#1A071A;animation:none;"></span> '
        'API Gemini active</span>'
    )


def _render_overview_page(
    store: WorkflowStore,
    workflows: list[WorkflowResult],
    workflow_engine: BusinessAssistantWorkflow,
) -> None:
    pending_count = sum(1 for wf in workflows if wf.has_pending_approvals)
    render_olyra_hero(
        badge_html=_status_badge_html(workflow_engine),
        total_workflows=len(workflows),
        pending_count=pending_count,
    )

    if workflow_engine.init_error and st.session_state.user_role == "admin":
        st.error(f"Erreur de configuration API : {workflow_engine.init_error}")
    elif workflow_engine.mode == ExecutionMode.DEMO:
        st.markdown(
            '<div class="alert-lime"><strong>Mode démo / test actif :</strong> aucune clé API active '
            "(ou <code>DEMO_MODE=true</code>). Les nouvelles exécutions utilisent des simulations "
            "déterministes clairement identifiées.</div>",
            unsafe_allow_html=True,
        )

    render_kpi_cards(workflows, total_agents=3)
    render_pdf_architecture_diagram()
    render_pdf_rules_card()
    render_agent_overview_cards(workflows[0] if workflows else None)

    st.markdown(
        f'<div class="section-heading">{lucide_icon("layers", size=18, color="#230922")} Demandes récentes</div>',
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
        title="Détails du",
        title_accent="flux de travail.",
        subtitle="Parcourez chaque étape de la demande jusqu’à votre validation humaine.",
    )

    if not workflows:
        st.info(
            "Aucun flux enregistré pour le moment. Lancez une demande depuis **Nouvelle demande** "
            "ou importez un fichier depuis **Importer JSON**."
        )
        return

    top_l, top_r = st.columns([1.05, 2.95])
    with top_l:
        if st.button("← Retour à l’aperçu", use_container_width=True):
            st.session_state.nav_page = NAV_OVERVIEW
            st.rerun()

    wf_ids = [wf.workflow_id for wf in workflows]
    default_id = st.session_state.selected_workflow_id
    default_idx = wf_ids.index(default_id) if default_id in wf_ids else 0

    with top_r:
        selected_id = st.selectbox(
            "Choisir un flux",
            options=wf_ids,
            index=default_idx,
            format_func=lambda wid: f"{wid} — {next((w.original_request[:65] for w in workflows if w.workflow_id == wid), '')}",
            label_visibility="collapsed",
        )
        st.session_state.selected_workflow_id = selected_id

    workflow = store.load_workflow(selected_id)
    if workflow is None:
        st.error(f"Impossible de charger le flux `{selected_id}`.")
        return

    # Barre de progression visuelle 1 → 5
    render_workflow_stepper(workflow)

    # 1 & 2. Résumé de la demande
    render_general_info_section(workflow)

    # 3. Réponse / Annonce
    st.markdown(
        f'<div class="section-heading">{lucide_icon("layers", size=18, color="#230922")} '
        f"3. Réponse / Annonce ({len(workflow.tasks)})</div>",
        unsafe_allow_html=True,
    )
    if not workflow.tasks:
        st.info("Aucune tâche déléguée n’a été terminée pour ce flux.")
    else:
        for task in workflow.tasks:
            render_task_card(task)

    # 4. Contrôle qualité
    render_validation_panel(workflow)

    # 5. Validation humaine
    render_human_approval_center(
        workflow,
        user_role=user_role,
        reviewer_name=reviewer_name,
        on_workflow_updated=lambda wf: _save_and_refresh(store, wf),
    )

    # Chronologie
    render_execution_timeline(workflow.trace)

    # Données techniques (fermé par défaut — zéro code brut visible)
    with st.expander("Données techniques (avancé)", expanded=False):
        raw_payload = store.load_raw_json(workflow.workflow_id)
        if raw_payload is None:
            raw_payload = workflow.model_dump(mode="json")
        render_raw_json_viewer(raw_payload, workflow.workflow_id)


def _render_run_page(
    store: WorkflowStore,
    workflow_engine: BusinessAssistantWorkflow,
) -> None:
    render_page_header(
        title="Nouvelle",
        title_accent="demande client.",
        subtitle="Soumettez un message : le Directeur IA coordonne les agents Commercial et Véhicules.",
        right_badge_html=_status_badge_html(workflow_engine),
    )

    if workflow_engine.init_error:
        st.error(f"Erreur de configuration API : {workflow_engine.init_error}")
    elif workflow_engine.mode == ExecutionMode.DEMO:
        st.markdown(
            '<div class="alert-lime"><strong>Mode démo / test actif :</strong> la demande sera exécutée '
            "avec des données simulées clairement identifiées.</div>",
            unsafe_allow_html=True,
        )

    render_agent_overview_cards(None)

    st.markdown(
        f'<div class="section-heading">{lucide_icon("zap", size=18, color="#230922")} Scénarios prêts à l’emploi</div>',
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
        if st.button("5. Cas test (wf-78acdcomf)", key="preset_wf78", use_container_width=True):
            st.session_state.request_input = WF_TEST_CASE_REQUEST
            st.session_state.preset_workflow_id = WF_TEST_CASE_ID
            st.rerun()

    request_text = st.text_area(
        "Message du client",
        key="request_input",
        height=125,
        placeholder="Saisissez la demande client (devis, vente véhicule/remorque, demande multiple ou remise)…",
    )

    c1, c2 = st.columns([1.3, 2.7])
    with c1:
        process_clicked = st.button("Exécuter la demande →", type="primary", use_container_width=True)
    with c2:
        custom_wf_id = st.text_input(
            "Référence personnalisée (facultatif)",
            value=st.session_state.get("preset_workflow_id") or "",
            placeholder="Référence auto-générée si laissée vide (ex. wf-78acdcomf)",
            label_visibility="collapsed",
        )

    if process_clicked:
        if not request_text.strip():
            st.warning("Veuillez saisir une demande client avant de lancer l’exécution.")
        else:
            with st.spinner("Le Directeur IA analyse la demande et coordonne les agents spécialisés…"):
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
        title="Importer un",
        title_accent="fichier JSON.",
        subtitle="Chargez un fichier d’exécution existant pour l’inspecter et le valider.",
    )

    is_admin = user_role.strip().lower() in {"admin", "administrator", "manager"}
    if not is_admin:
        st.warning("Le rôle Administrateur est requis pour importer des fichiers JSON.")
        return

    uploaded = st.file_uploader("Déposer un fichier JSON", type=["json"])
    raw_input = st.text_area(
        "Ou coller le contenu JSON",
        height=240,
        placeholder='{\n  "workflow_id": "wf-...",\n  ...\n}',
    )

    if st.button("Importer et inspecter →", type="primary"):
        payload_text = ""
        if uploaded is not None:
            payload_text = uploaded.getvalue().decode("utf-8")
        elif raw_input.strip():
            payload_text = raw_input.strip()
        else:
            st.warning("Veuillez déposer un fichier JSON ou coller un contenu JSON.")
            return

        try:
            imported_wf = store.import_raw_json(payload_text)
        except json.JSONDecodeError as exc:
            st.error(f"Syntaxe JSON invalide : {exc}")
            return
        except Exception as exc:
            st.error(f"Validation du schéma échouée : {exc}")
            return

        st.success(f"Flux `{imported_wf.workflow_id}` importé avec succès.")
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
