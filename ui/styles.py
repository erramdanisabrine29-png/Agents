"""Design system: Dark obsidian sidebar, clean light workspace, black/white/gold accents."""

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
    /* --- Global Light SaaS Workspace --- */
    .stApp {
        background: #f5f6f8;
        color: #111827;
        font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    }
    pre {
    display:none;
    }

    header[data-testid="stHeader"] {
        background: rgba(245, 246, 248, 0.85);
        backdrop-filter: blur(8px);
    }

    .block-container {
        max-width: 1320px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    /* --- Dark Obsidian Sidebar with Gold Accents --- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b0c10 0%, #14151a 100%) !important;
        border-right: 1px solid #26272f !important;
    }
    .st-emotion-cache-8bt36l{
    display:none !important;
    }

    section[data-testid="stSidebar"] * {
        color: #e5e7eb;
    }

    section[data-testid="stSidebar"] .stRadio label {
        padding: 0.48rem 0.65rem;
        border-radius: 9px;
        margin-bottom: 0.2rem;
        transition: background 0.16s ease, border-color 0.16s ease;
        border: 1px solid transparent;
    }

    section[data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(212, 175, 55, 0.10);
        border-color: rgba(212, 175, 55, 0.28);
    }

    section[data-testid="stSidebar"] div[data-testid="stSelectbox"] > div > div {
        background: #1b1d24 !important;
        border: 1px solid #30323c !important;
        color: #f9fafb !important;
    }

    section[data-testid="stSidebar"] input {
        background: #1b1d24 !important;
        border: 1px solid #30323c !important;
        color: #f9fafb !important;
    }

    .sidebar-brand {
        padding: 0.4rem 0.2rem 1rem 0.2rem;
        border-bottom: 1px solid #26272f;
        margin-bottom: 1rem;
    }

    .sidebar-brand-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.015em;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .sidebar-brand-dot {
        width: 10px;
        height: 10px;
        border-radius: 999px;
        background: linear-gradient(135deg, #f3d673 0%, #b8860b 100%);
        box-shadow: 0 0 12px rgba(212, 175, 55, 0.55);
        display: inline-block;
    }

    .sidebar-brand-sub {
        font-size: 0.74rem;
        color: #9ca3af;
        margin-top: 0.22rem;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }

    .sidebar-status-box {
        background: #16171d;
        border: 1px solid #2b2d36;
        border-left: 3px solid #c9a227;
        border-radius: 10px;
        padding: 0.72rem 0.85rem;
        margin-top: 1rem;
        font-size: 0.79rem;
    }

    /* --- Light Content Typography & Cards --- */
    .main-heading-row {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        flex-wrap: wrap;
        gap: 1rem;
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        box-shadow: 0 1px 3px rgba(17, 24, 39, 0.04), 0 6px 18px rgba(17, 24, 39, 0.03);
        margin-bottom: 1.25rem;
    }

    .page-title {
        font-size: 1.55rem;
        font-weight: 700;
        color: #111827;
        letter-spacing: -0.025em;
        margin: 0;
    }

    .page-subtitle {
        font-size: 0.9rem;
        color: #6b7280;
        margin-top: 0.22rem;
    }

    .gold-rule {
        width: 44px;
        height: 3px;
        border-radius: 999px;
        background: linear-gradient(90deg, #111827 0%, #c9a227 100%);
        margin-top: 0.55rem;
    }

    .section-heading {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1.02rem;
        font-weight: 700;
        color: #111827;
        margin: 1.35rem 0 0.7rem 0;
        letter-spacing: -0.01em;
    }

    /* --- KPI Metric Cards --- */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-radius: 13px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.04);
        height: 100%;
        transition: border-color 0.16s ease, box-shadow 0.16s ease;
    }

    .kpi-card:hover {
        border-color: #d4af37;
        box-shadow: 0 6px 18px rgba(17, 24, 39, 0.06);
    }

    .kpi-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.55rem;
    }

    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #6b7280;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    .kpi-icon-wrap {
        width: 32px;
        height: 32px;
        border-radius: 9px;
        background: #f9fafb;
        border: 1px solid #e5e7eb;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }

    .kpi-value {
        font-size: 1.7rem;
        font-weight: 700;
        color: #111827;
        letter-spacing: -0.03em;
        line-height: 1.15;
    }

    .kpi-sub {
        font-size: 0.77rem;
        color: #6b7280;
        margin-top: 0.25rem;
    }

    /* --- White Surface Cards --- */
    .saas-card {
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-radius: 13px;
        padding: 1.15rem 1.3rem;
        box-shadow: 0 1px 3px rgba(17, 24, 39, 0.04);
        margin-bottom: 0.85rem;
    }

    .saas-card-gold {
        border-top: 3px solid #c9a227;
    }

    .saas-card-dark-header {
        background: #111827;
        color: #ffffff;
        border-radius: 12px 12px 0 0;
        padding: 0.8rem 1.15rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    .saas-card-body {
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-top: none;
        border-radius: 0 0 12px 12px;
        padding: 1.1rem 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(17, 24, 39, 0.04);
    }

    /* --- Status Badges --- */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.24rem 0.68rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        letter-spacing: 0.01em;
        white-space: nowrap;
    }

    .pill-gold {
        background: #fdf8e7;
        border: 1px solid #e4c96f;
        color: #8a6404;
    }

    .pill-dark {
        background: #111827;
        border: 1px solid #111827;
        color: #f9fafb;
    }

    .pill-pass {
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #065f46;
    }

    .pill-warn {
        background: #fffbeb;
        border: 1px solid #fcd34d;
        color: #92400e;
    }

    .pill-fail {
        background: #fef2f2;
        border: 1px solid #fecaca;
        color: #991b1b;
    }

    .pill-muted {
        background: #f3f4f6;
        border: 1px solid #d1d5db;
        color: #374151;
    }

    /* --- Content Blocks --- */
    .draft-content-box {
        background: #f9fafb;
        border: 1px solid #e5e7eb;
        border-left: 3px solid #c9a227;
        border-radius: 9px;
        padding: 0.95rem 1.1rem;
        white-space: pre-wrap;
        font-size: 0.9rem;
        line-height: 1.55;
        color: #1f2937;
    }

    .meta-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 0.75rem;
    }

    .meta-item {
        background: #f9fafb;
        border: 1px solid #eaecf0;
        border-radius: 9px;
        padding: 0.65rem 0.85rem;
    }

    .meta-key {
        font-size: 0.72rem;
        font-weight: 600;
        color: #6b7280;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    .meta-val {
        font-size: 0.88rem;
        font-weight: 600;
        color: #111827;
        margin-top: 0.18rem;
        word-break: break-word;
    }

    /* --- Execution Timeline --- */
    .timeline-container {
        position: relative;
        padding-left: 1.85rem;
        margin-top: 0.4rem;
    }

    .timeline-container::before {
        content: "";
        position: absolute;
        left: 0.56rem;
        top: 0.45rem;
        bottom: 0.45rem;
        width: 2px;
        background: #e5e7eb;
    }

    .timeline-step {
        position: relative;
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-radius: 11px;
        padding: 0.78rem 1rem;
        margin-bottom: 0.65rem;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
    }

    .timeline-dot {
        position: absolute;
        left: -1.62rem;
        top: 0.9rem;
        width: 14px;
        height: 14px;
        border-radius: 999px;
        border: 2px solid #ffffff;
        box-shadow: 0 0 0 2px #d1d5db;
        background: #9ca3af;
    }

    .tl-completed .timeline-dot {
        background: #10b981;
        box-shadow: 0 0 0 2px #a7f3d0;
    }

    .tl-pending .timeline-dot {
        background: #d4af37;
        box-shadow: 0 0 0 2px #f3d673;
    }

    .tl-warning .timeline-dot {
        background: #f59e0b;
        box-shadow: 0 0 0 2px #fde68a;
    }

    .tl-failed .timeline-dot {
        background: #ef4444;
        box-shadow: 0 0 0 2px #fecaca;
    }

    /* --- Validation Cards --- */
    .val-card {
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-radius: 11px;
        padding: 0.85rem 1rem;
        height: 100%;
    }

    /* --- Discount / Policy Banners --- */
    .alert-gold {
        background: #fdf8e7;
        border: 1px solid #e4c96f;
        border-left: 4px solid #c9a227;
        border-radius: 10px;
        padding: 0.85rem 1rem;
        color: #714f04;
        font-size: 0.87rem;
        margin: 0.65rem 0;
    }

    .alert-red {
        background: #fef2f2;
        border: 1px solid #fecaca;
        border-left: 4px solid #dc2626;
        border-radius: 10px;
        padding: 0.8rem 1rem;
        color: #991b1b;
        font-size: 0.86rem;
        margin: 0.55rem 0;
    }

    .alert-info {
        background: #f9fafb;
        border: 1px solid #e5e7eb;
        border-left: 4px solid #111827;
        border-radius: 10px;
        padding: 0.78rem 1rem;
        color: #374151;
        font-size: 0.85rem;
        margin: 0.55rem 0;
    }

    /* --- Table Row Polish --- */
    .table-header-row {
        font-size: 0.73rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #6b7280;
        padding: 0.5rem 0.25rem;
        border-bottom: 1px solid #e5e7eb;
    }

    .table-cell {
        font-size: 0.85rem;
        color: #1f2937;
        padding: 0.45rem 0.15rem;
        line-height: 1.38;
    }

    /* --- Buttons & Inputs (Light Content Area) --- */
    .stMain .stButton > button {
        border-radius: 9px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        border: 1px solid #d1d5db !important;
        background: #ffffff !important;
        color: #111827 !important;
        transition: all 0.15s ease !important;
    }

    .stMain .stButton > button:hover:not(:disabled) {
        border-color: #c9a227 !important;
        background: #fdf8e7 !important;
        color: #111827 !important;
    }

    .stMain .stButton > button[kind="primary"] {
        background: #111827 !important;
        border: 1px solid #111827 !important;
        color: #f9fafb !important;
    }

    .stMain .stButton > button[kind="primary"]:hover:not(:disabled) {
        background: #1f2937 !important;
        border-color: #c9a227 !important;
        color: #f3d673 !important;
    }

    .stMain .stDownloadButton > button {
        border-radius: 9px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        border: 1px solid #c9a227 !important;
        background: #fdf8e7 !important;
        color: #714f04 !important;
    }

    .stMain div[data-testid="stTextArea"] textarea,
    .stMain div[data-testid="stTextInput"] input {
        background-color: #ffffff !important;
        color: #111827 !important;
        border: 1px solid #d1d5db !important;
        border-radius: 9px !important;
    }

    .stMain div[data-testid="stTextArea"] textarea:focus,
    .stMain div[data-testid="stTextInput"] input:focus {
        border-color: #c9a227 !important;
        box-shadow: 0 0 0 1px #c9a227 !important;
    }

    div[data-testid="stExpander"] {
        background: #ffffff;
        border: 1px solid #e6e8ec;
        border-radius: 12px;
    }

    /* Responsive tweaks */
    @media (max-width: 900px) {
        .page-title {
            font-size: 1.3rem;
        }
        .kpi-value {
            font-size: 1.4rem;
        }
    }
</style>
"""
