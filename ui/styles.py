"""Design system — Thème Olyra Digital (Aubergine & Lime)."""

from __future__ import annotations

_LUCIDE_PATHS: dict[str, str] = {
    "layout-dashboard": '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "check-circle": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "x-circle": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "bot": '<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/>',
    "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    "shield-check": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "user-check": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><polyline points="16 11 18 13 22 9"/>',
    "file-json": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 12a1 1 0 0 0-1 1v1a1 1 0 0 1-1 1 1 1 0 0 1 1 1v1a1 1 0 0 0 1 1"/><path d="M14 18a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1 1 1 0 0 1-1-1v-1a1 1 0 0 0-1-1"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "layers": '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "message-square": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "car": '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/>',
}


def lucide_icon(name: str, *, size: int = 16, color: str = "currentColor") -> str:
    """Return an inline Lucide SVG icon string."""
    paths = _LUCIDE_PATHS.get(name, _LUCIDE_PATHS["activity"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.9" '
        f'stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;flex-shrink:0;">'
        f"{paths}</svg>"
    )


ADMIN_DASHBOARD_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

    :root {
        --olyra-aubergine: #230922;
        --olyra-aubergine-mid: #2B0D2B;
        --olyra-aubergine-deep: #180517;
        --olyra-lime: #E8F57A;
        --olyra-lime-bright: #E6FA70;
        --olyra-ink: #1E0A1D;
        --olyra-ink-dark: #1A071A;
        --olyra-muted: #5A4D59;
        --olyra-lavender: #CBBAC9;
        --olyra-surface: #FFFFFF;
        --olyra-surface-soft: #F6F3F6;
        --olyra-border: #E2DAE2;
        --olyra-ease: cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* --- Animations subtiles --- */
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(14px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @keyframes pulseDot {
        0%, 100% {
            transform: scale(1);
            opacity: 1;
            box-shadow: 0 0 0 0 rgba(232, 245, 122, 0.65);
        }
        50% {
            transform: scale(1.12);
            opacity: 0.9;
            box-shadow: 0 0 0 6px rgba(232, 245, 122, 0);
        }
    }

    @keyframes pulseAmber {
        0%, 100% {
            transform: scale(1);
            opacity: 1;
            box-shadow: 0 0 0 0 rgba(217, 119, 6, 0.55);
        }
        50% {
            transform: scale(1.15);
            opacity: 0.85;
            box-shadow: 0 0 0 5px rgba(217, 119, 6, 0);
        }
    }

    .stagger-1 { animation-delay: 0.04s; }
    .stagger-2 { animation-delay: 0.09s; }
    .stagger-3 { animation-delay: 0.14s; }
    .stagger-4 { animation-delay: 0.19s; }
    .stagger-5 { animation-delay: 0.24s; }
    .stagger-6 { animation-delay: 0.29s; }

    /* --- Masquer les éléments Streamlit par défaut --- */
    #MainMenu,
    header[data-testid="stHeader"],
    footer,
    div[data-testid="stToolbar"],
    div[data-testid="stDecoration"],
    div[data-testid="stStatusWidget"] {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
    }

    /* --- Workspace Global --- */
    .stApp {
        background: var(--olyra-surface-soft);
        color: var(--olyra-ink);
        font-family: "Plus Jakarta Sans", "DM Sans", system-ui, -apple-system, sans-serif;
    }

    .block-container {
        max-width: 1360px;
        padding-top: 1.5rem !important;
        padding-bottom: 3rem !important;
    }

    /* --- Sidebar Aubergine Profond --- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #2B0D2B 0%, #230922 52%, #180517 100%) !important;
        border-right: 1px solid rgba(232, 245, 122, 0.14) !important;
    }

    section[data-testid="stSidebar"] * {
        color: #FFFFFF;
        font-family: "Plus Jakarta Sans", "DM Sans", system-ui, sans-serif;
    }

    /* Boutons de navigation « pills » dans la sidebar */
    section[data-testid="stSidebar"] .stButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 0.62rem 0.95rem !important;
        margin-bottom: 0.2rem !important;
        border: 1px solid transparent !important;
        background: rgba(255, 255, 255, 0.04) !important;
        color: var(--olyra-lavender) !important;
        transition: all 0.25s var(--olyra-ease) !important;
    }

    section[data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(232, 245, 122, 0.12) !important;
        border-color: rgba(232, 245, 122, 0.35) !important;
        color: #FFFFFF !important;
        transform: translateX(2px);
    }

    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background: var(--olyra-lime) !important;
        border-color: var(--olyra-lime) !important;
        color: var(--olyra-ink-dark) !important;
        font-weight: 800 !important;
        box-shadow: 0 6px 18px rgba(232, 245, 122, 0.22) !important;
    }

    section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
        background: var(--olyra-lime-bright) !important;
        color: var(--olyra-ink-dark) !important;
        transform: translateX(2px);
    }

    section[data-testid="stSidebar"] div[data-testid="stSelectbox"] > div > div,
    section[data-testid="stSidebar"] input {
        background: rgba(24, 5, 23, 0.85) !important;
        border: 1px solid rgba(203, 186, 201, 0.28) !important;
        border-radius: 10px !important;
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] label {
        color: var(--olyra-lavender) !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
    }

    .sidebar-brand {
        padding: 0.35rem 0.2rem 1.05rem 0.2rem;
        border-bottom: 1px solid rgba(203, 186, 201, 0.16);
        margin-bottom: 1.05rem;
    }

    .sidebar-brand-title {
        font-size: 1.15rem;
        font-weight: 800;
        color: #FFFFFF;
        letter-spacing: -0.025em;
        display: flex;
        align-items: center;
        gap: 0.55rem;
    }

    .sidebar-brand-dot {
        width: 10px;
        height: 10px;
        border-radius: 999px;
        background: var(--olyra-lime);
        display: inline-block;
        animation: pulseDot 2.4s ease-in-out infinite;
    }

    .sidebar-brand-sub {
        font-size: 0.72rem;
        color: var(--olyra-lavender);
        margin-top: 0.28rem;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        font-weight: 600;
    }

    .sidebar-section-label {
        font-size: 0.69rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--olyra-lavender);
        opacity: 0.8;
        margin: 0.9rem 0 0.45rem 0.15rem;
    }

    .sidebar-status-box {
        background: rgba(24, 5, 23, 0.72);
        border: 1px solid rgba(232, 245, 122, 0.2);
        border-left: 3px solid var(--olyra-lime);
        border-radius: 12px;
        padding: 0.8rem 0.9rem;
        margin-top: 1rem;
        font-size: 0.79rem;
    }

    /* --- En-tête Hero Aubergine --- */
    .hero-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
        background: linear-gradient(135deg, #2B0D2B 0%, #230922 55%, #180517 100%);
        border: 1px solid rgba(232, 245, 122, 0.18);
        border-radius: 18px;
        padding: 1.55rem 1.85rem;
        box-shadow: 0 12px 30px rgba(35, 9, 34, 0.14);
        margin-bottom: 1.35rem;
        animation: fadeInUp 0.45s var(--olyra-ease) both;
    }

    .page-title {
        font-size: 1.9rem;
        font-weight: 800;
        color: #FFFFFF !important;
        letter-spacing: -0.025em;
        line-height: 1.15;
        margin: 0;
    }

    .page-title-accent {
        color: var(--olyra-lime);
    }

    .page-subtitle {
        font-size: 0.92rem;
        color: var(--olyra-lavender);
        margin-top: 0.38rem;
        line-height: 1.45;
    }

    .section-heading {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        font-size: 1.08rem;
        font-weight: 800;
        color: var(--olyra-ink);
        margin: 1.45rem 0 0.75rem 0;
        letter-spacing: -0.015em;
    }

    /* --- Cartes KPI --- */
    .kpi-card {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-radius: 16px;
        padding: 1.15rem 1.2rem;
        box-shadow: 0 2px 8px rgba(35, 9, 34, 0.04);
        height: 100%;
        transition: transform 0.25s var(--olyra-ease), border-color 0.25s var(--olyra-ease), box-shadow 0.25s var(--olyra-ease);
        animation: fadeInUp 0.5s var(--olyra-ease) both;
    }

    .kpi-card:hover {
        transform: translateY(-3px);
        border-color: var(--olyra-lime);
        box-shadow: 0 10px 24px rgba(35, 9, 34, 0.09);
    }

    .kpi-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.4rem;
        margin-bottom: 0.65rem;
    }

    .kpi-label {
        font-size: 0.73rem;
        font-weight: 700;
        color: var(--olyra-muted);
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    .kpi-icon-wrap {
        width: 32px;
        height: 32px;
        border-radius: 10px;
        background: var(--olyra-surface-soft);
        border: 1px solid var(--olyra-border);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .kpi-value {
        font-size: 1.85rem;
        font-weight: 800;
        color: var(--olyra-ink);
        letter-spacing: -0.03em;
        line-height: 1.1;
    }

    .kpi-sub {
        font-size: 0.77rem;
        color: var(--olyra-muted);
        margin-top: 0.3rem;
    }

    /* --- Cartes de contenu --- */
    .saas-card {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-radius: 16px;
        padding: 1.25rem 1.4rem;
        box-shadow: 0 2px 8px rgba(35, 9, 34, 0.04);
        margin-bottom: 0.9rem;
        animation: fadeInUp 0.5s var(--olyra-ease) both;
    }

    .saas-card-interactive {
        transition: transform 0.25s var(--olyra-ease), border-color 0.25s var(--olyra-ease), box-shadow 0.25s var(--olyra-ease);
    }

    .saas-card-interactive:hover {
        transform: translateY(-3px);
        border-color: var(--olyra-lime);
        box-shadow: 0 12px 26px rgba(35, 9, 34, 0.09);
    }

    .saas-card-accent {
        border-top: 3px solid var(--olyra-aubergine);
    }

    .saas-card-dark-header {
        background: linear-gradient(135deg, #2B0D2B 0%, #230922 100%);
        color: #FFFFFF;
        border-radius: 16px 16px 0 0;
        padding: 0.95rem 1.3rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.6rem;
    }

    .saas-card-body {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-top: none;
        border-radius: 0 0 16px 16px;
        padding: 1.2rem 1.35rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(35, 9, 34, 0.04);
    }

    /* --- Stepper visuel 5 étapes --- */
    .stepper-wrap {
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 0.7rem;
        margin: 0.85rem 0 1.2rem 0;
        animation: fadeInUp 0.45s var(--olyra-ease) both;
    }

    .step-card {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-radius: 14px;
        padding: 0.85rem 0.9rem;
        transition: transform 0.2s var(--olyra-ease), border-color 0.2s var(--olyra-ease);
    }

    .step-card.is-done {
        border-color: #BBF7D0;
        background: #F8FFF9;
    }

    .step-card.is-action {
        background: linear-gradient(135deg, #2B0D2B 0%, #230922 100%);
        border: 1.5px solid var(--olyra-lime);
        box-shadow: 0 8px 20px rgba(35, 9, 34, 0.14);
    }

    .step-num {
        width: 24px;
        height: 24px;
        border-radius: 999px;
        background: var(--olyra-surface-soft);
        border: 1px solid var(--olyra-border);
        color: var(--olyra-ink);
        font-size: 0.76rem;
        font-weight: 800;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .step-card.is-done .step-num {
        background: #DCFCE7;
        border-color: #86EFAC;
        color: #14532D;
    }

    .step-card.is-action .step-num {
        background: var(--olyra-lime);
        border-color: var(--olyra-lime);
        color: var(--olyra-ink-dark);
    }

    .step-title {
        font-size: 0.84rem;
        font-weight: 800;
        color: var(--olyra-ink);
    }

    .step-card.is-action .step-title {
        color: #FFFFFF;
    }

    .step-sub {
        font-size: 0.75rem;
        color: var(--olyra-muted);
        margin-top: 0.3rem;
        line-height: 1.35;
    }

    .step-card.is-action .step-sub {
        color: var(--olyra-lavender);
    }

    /* --- Badges & Statuts --- */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.25rem 0.72rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        white-space: nowrap;
    }

    .pill-lime {
        background: var(--olyra-lime);
        border: 1px solid var(--olyra-lime);
        color: var(--olyra-ink-dark);
    }

    .pill-aubergine {
        background: var(--olyra-aubergine);
        border: 1px solid var(--olyra-aubergine);
        color: #FFFFFF;
    }

    .pill-pass {
        background: #DCFCE7;
        border: 1px solid #86EFAC;
        color: #14532D;
    }

    .pill-warn {
        background: #FEF3C7;
        border: 1px solid #FCD34D;
        color: #713F12;
    }

    .pill-fail {
        background: #FEE2E2;
        border: 1px solid #FCA5A5;
        color: #881B1B;
    }

    .pill-muted {
        background: var(--olyra-surface-soft);
        border: 1px solid var(--olyra-border);
        color: var(--olyra-muted);
    }

    .badge-action-required {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        background: var(--olyra-lime);
        color: var(--olyra-ink-dark);
        border: 1px solid #D4E652;
        font-size: 0.69rem;
        font-weight: 800;
        letter-spacing: 0.03em;
        text-transform: uppercase;
        white-space: nowrap;
    }

    .live-dot {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: var(--olyra-lime);
        display: inline-block;
        animation: pulseDot 2s ease-in-out infinite;
    }

    .live-dot-amber {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: #D97706;
        display: inline-block;
        animation: pulseAmber 2s ease-in-out infinite;
    }

    /* --- Blocs de contenu --- */
    .draft-content-box {
        background: var(--olyra-surface-soft);
        border: 1px solid var(--olyra-border);
        border-left: 3px solid var(--olyra-aubergine);
        border-radius: 12px;
        padding: 1rem 1.15rem;
        white-space: pre-wrap;
        font-size: 0.9rem;
        line-height: 1.58;
        color: var(--olyra-ink);
    }

    .meta-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
        gap: 0.75rem;
    }

    .meta-item {
        background: var(--olyra-surface-soft);
        border: 1px solid var(--olyra-border);
        border-radius: 12px;
        padding: 0.72rem 0.9rem;
    }

    .meta-key {
        font-size: 0.7rem;
        font-weight: 700;
        color: var(--olyra-muted);
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    .meta-val {
        font-size: 0.9rem;
        font-weight: 700;
        color: var(--olyra-ink);
        margin-top: 0.2rem;
        word-break: break-word;
    }

    /* --- Timeline --- */
    .timeline-container {
        position: relative;
        padding-left: 1.85rem;
        margin-top: 0.5rem;
    }

    .timeline-container::before {
        content: "";
        position: absolute;
        left: 0.56rem;
        top: 0.45rem;
        bottom: 0.45rem;
        width: 2px;
        background: var(--olyra-border);
    }

    .timeline-step {
        position: relative;
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-radius: 14px;
        padding: 0.85rem 1.05rem;
        margin-bottom: 0.65rem;
        box-shadow: 0 2px 6px rgba(35, 9, 34, 0.03);
    }

    .timeline-dot {
        position: absolute;
        left: -1.62rem;
        top: 0.95rem;
        width: 14px;
        height: 14px;
        border-radius: 999px;
        border: 2px solid #FFFFFF;
        box-shadow: 0 0 0 2px var(--olyra-border);
        background: var(--olyra-muted);
    }

    .tl-completed .timeline-dot {
        background: #16A34A;
        box-shadow: 0 0 0 2px #86EFAC;
    }

    .tl-pending .timeline-dot {
        background: #D97706;
        box-shadow: 0 0 0 2px #FCD34D;
    }

    .tl-warning .timeline-dot {
        background: #EAB308;
        box-shadow: 0 0 0 2px #FDE047;
    }

    .tl-failed .timeline-dot {
        background: #DC2626;
        box-shadow: 0 0 0 2px #FCA5A5;
    }

    /* --- Cartes de validation --- */
    .val-card {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-radius: 14px;
        padding: 0.95rem 1.05rem;
        height: 100%;
        transition: border-color 0.2s var(--olyra-ease), transform 0.2s var(--olyra-ease);
    }

    .val-card:hover {
        border-color: var(--olyra-lime);
        transform: translateY(-2px);
    }

    /* --- Alertes --- */
    .alert-lime {
        background: #FBFFE0;
        border: 1px solid #D9EA5F;
        border-left: 4px solid var(--olyra-aubergine);
        border-radius: 12px;
        padding: 0.85rem 1rem;
        color: var(--olyra-ink-dark);
        font-size: 0.87rem;
        margin: 0.7rem 0;
    }

    .alert-coral {
        background: #FEE2E2;
        border: 1px solid #FCA5A5;
        border-left: 4px solid #DC2626;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        color: #881B1B;
        font-size: 0.86rem;
        margin: 0.65rem 0;
    }

    .alert-info {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-left: 4px solid var(--olyra-aubergine);
        border-radius: 12px;
        padding: 0.82rem 1rem;
        color: var(--olyra-muted);
        font-size: 0.85rem;
        margin: 0.6rem 0;
    }

    /* --- Tableau --- */
    .table-header-row {
        font-size: 0.71rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: var(--olyra-muted);
        padding: 0.55rem 0.2rem;
        border-bottom: 1.5px solid var(--olyra-border);
    }

    .table-cell {
        font-size: 0.85rem;
        color: var(--olyra-ink);
        padding: 0.48rem 0.15rem;
        line-height: 1.38;
    }

    /* --- Boutons de la zone principale --- */
    .stMain .stButton > button {
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 0.85rem !important;
        border: 1.5px solid var(--olyra-border) !important;
        background: var(--olyra-surface) !important;
        color: var(--olyra-ink) !important;
        transition: all 0.25s var(--olyra-ease) !important;
    }

    .stMain .stButton > button:hover:not(:disabled) {
        border-color: var(--olyra-aubergine) !important;
        background: var(--olyra-surface-soft) !important;
        color: var(--olyra-ink) !important;
        transform: translateY(-1px);
    }

    .stMain .stButton > button[kind="primary"] {
        background: var(--olyra-lime) !important;
        border: 1.5px solid var(--olyra-lime) !important;
        color: var(--olyra-ink-dark) !important;
        box-shadow: 0 4px 14px rgba(232, 245, 122, 0.45) !important;
    }

    .stMain .stButton > button[kind="primary"]:hover:not(:disabled) {
        background: var(--olyra-lime-bright) !important;
        border-color: var(--olyra-aubergine) !important;
        color: var(--olyra-ink-dark) !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(35, 9, 34, 0.12) !important;
    }

    .stMain .stDownloadButton > button {
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 0.84rem !important;
        border: 1.5px solid var(--olyra-aubergine) !important;
        background: var(--olyra-surface) !important;
        color: var(--olyra-aubergine) !important;
        transition: all 0.25s var(--olyra-ease) !important;
    }

    .stMain .stDownloadButton > button:hover {
        background: var(--olyra-lime) !important;
        border-color: var(--olyra-lime) !important;
        color: var(--olyra-ink-dark) !important;
    }

    .stMain div[data-testid="stTextArea"] textarea,
    .stMain div[data-testid="stTextInput"] input {
        background-color: var(--olyra-surface) !important;
        color: var(--olyra-ink) !important;
        border: 1.5px solid var(--olyra-border) !important;
        border-radius: 10px !important;
    }

    .stMain div[data-testid="stTextArea"] textarea:focus,
    .stMain div[data-testid="stTextInput"] input:focus {
        border-color: var(--olyra-aubergine) !important;
        box-shadow: 0 0 0 2px rgba(232, 245, 122, 0.55) !important;
    }

    div[data-testid="stExpander"] {
        background: var(--olyra-surface);
        border: 1px solid var(--olyra-border);
        border-radius: 14px;
    }

    /* Responsive */
    @media (max-width: 1100px) {
        .stepper-wrap {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }

    @media (max-width: 720px) {
        .page-title {
            font-size: 1.45rem;
        }
        .kpi-value {
            font-size: 1.5rem;
        }
        .stepper-wrap {
            grid-template-columns: 1fr;
        }
    }
</style>
"""
