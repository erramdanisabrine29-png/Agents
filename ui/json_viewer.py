"""Interactive read-only Raw JSON Viewer with syntax highlighting, search, and tree folding."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st


def _build_json_viewer_html(json_text: str, element_id: str) -> str:
    """Build a self-contained HTML/CSS/JS collapsible, searchable JSON viewer."""
    # Prevent closing </script> tags inside raw JSON strings from breaking the embed.
    safe_js_literal = json.dumps(json_text).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: "Inter", "Segoe UI", system-ui, sans-serif;
    background: transparent;
    color: #111827;
  }}
  .viewer-shell {{
    border: 1px solid #3A143A;
    border-radius: 16px;
    overflow: hidden;
    background: #180517;
    color: #F6F3F6;
    box-shadow: 0 10px 28px rgba(35, 9, 34, 0.16);
  }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 12px 16px;
    background: #230922;
    border-bottom: 1px solid rgba(232, 245, 122, 0.16);
  }}
  .toolbar-left, .toolbar-right {{
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .search-input {{
    background: #0b0c10;
    border: 1px solid #30323c;
    color: #f9fafb;
    border-radius: 7px;
    padding: 6px 10px;
    font-size: 12.5px;
    width: 220px;
    outline: none;
  }}
  .search-input:focus {{
    border-color: #d4af37;
  }}
  .btn {{
    background: #1e2028;
    border: 1px solid #343642;
    color: #f3f4f6;
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.14s ease;
  }}
  .btn:hover {{
    border-color: #d4af37;
    color: #f3d673;
  }}
  .btn-gold {{
    background: #E8F57A;
    border-color: #E8F57A;
    color: #1A071A;
  }}
  .btn-gold:hover {{
    background: #E6FA70;
    color: #1A071A;
  }}
  .badge-ro {{
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 3px 8px;
    border-radius: 999px;
    background: #1f2027;
    border: 1px solid #3b3d49;
    color: #9ca3af;
  }}
  .match-info {{
    font-size: 11.5px;
    color: #d4af37;
    min-width: 72px;
  }}
  .tree-viewport {{
    padding: 14px 16px;
    max-height: 500px;
    overflow: auto;
    font-family: "JetBrains Mono", "Cascadia Code", "Consolas", ui-monospace, monospace;
    font-size: 12.5px;
    line-height: 1.55;
  }}
  .node-row {{
    padding-left: 18px;
  }}
  .toggle-line {{
    cursor: pointer;
    user-select: none;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    border-radius: 4px;
    padding: 0 3px;
  }}
  .toggle-line:hover {{
    background: rgba(212, 175, 55, 0.12);
  }}
  .caret {{
    display: inline-block;
    width: 12px;
    color: #9ca3af;
    font-size: 10px;
    transition: transform 0.12s ease;
  }}
  .collapsed > .children {{
    display: none;
  }}
  .collapsed > .toggle-line .caret {{
    transform: rotate(-90deg);
  }}
  .collapsed > .close-brace {{
    display: none;
  }}
  .summary {{
    color: #6b7280;
    font-size: 11.5px;
    margin-left: 4px;
  }}
  .k {{ color: #e6c66a; }}
  .s {{ color: #6ee7b7; }}
  .n {{ color: #93c5fd; }}
  .b {{ color: #fbbf24; font-weight: 600; }}
  .nl {{ color: #9ca3af; font-style: italic; }}
  .p {{ color: #9ca3af; }}
  mark.hl {{
    background: rgba(212, 175, 55, 0.35);
    color: #fef08a;
    border-radius: 3px;
    padding: 0 2px;
  }}
</style>
</head>
<body>
<div class="viewer-shell" id="{element_id}">
  <div class="toolbar">
    <div class="toolbar-left">
      <span class="badge-ro">Lecture seule</span>
      <input id="search-{element_id}" class="search-input" type="text" placeholder="Rechercher clé ou valeur…" />
      <span id="match-{element_id}" class="match-info"></span>
    </div>
    <div class="toolbar-right">
      <button class="btn" id="expand-{element_id}" type="button">Tout déplier</button>
      <button class="btn" id="collapse-{element_id}" type="button">Tout replier</button>
      <button class="btn btn-gold" id="copy-{element_id}" type="button">Copier</button>
    </div>
  </div>
  <div class="tree-viewport" id="tree-{element_id}"></div>
</div>
<script>
(function() {{
  const rawText = {safe_js_literal};
  let data;
  try {{
    data = JSON.parse(rawText);
  }} catch (e) {{
    data = {{ parse_error: String(e), raw: rawText }};
  }}

  const treeRoot = document.getElementById("tree-{element_id}");
  const searchInput = document.getElementById("search-{element_id}");
  const matchInfo = document.getElementById("match-{element_id}");
  const copyBtn = document.getElementById("copy-{element_id}");

  function appendHighlighted(parent, text, query) {{
    if (!query) {{
      parent.appendChild(document.createTextNode(text));
      return 0;
    }}
    const lower = text.toLowerCase();
    const q = query.toLowerCase();
    let idx = 0;
    let count = 0;
    while (true) {{
      const found = lower.indexOf(q, idx);
      if (found === -1) {{
        parent.appendChild(document.createTextNode(text.slice(idx)));
        break;
      }}
      if (found > idx) {{
        parent.appendChild(document.createTextNode(text.slice(idx, found)));
      }}
      const mark = document.createElement("mark");
      mark.className = "hl";
      mark.textContent = text.slice(found, found + q.length);
      parent.appendChild(mark);
      count++;
      idx = found + q.length;
    }}
    return count;
  }}

  function buildNode(key, value, isLast, depth, query) {{
    const container = document.createElement("div");
    if (depth > 0) container.className = "node-row";

    const isArray = Array.isArray(value);
    const isObject = value !== null && typeof value === "object" && !isArray;
    let matches = 0;

    if (isArray || isObject) {{
      const entries = isArray ? value.map((v, i) => [String(i), v]) : Object.entries(value);
      const wrap = document.createElement("div");
      const shouldCollapse = !query && depth >= 2 && entries.length > 0;
      wrap.className = shouldCollapse ? "collapsed" : "";

      const header = document.createElement("span");
      header.className = "toggle-line";

      const caret = document.createElement("span");
      caret.className = "caret";
      caret.textContent = "▼";
      header.appendChild(caret);

      if (key !== null) {{
        const keyEl = document.createElement("span");
        keyEl.className = "k";
        keyEl.appendChild(document.createTextNode('"'));
        matches += appendHighlighted(keyEl, key, query);
        keyEl.appendChild(document.createTextNode('"'));
        header.appendChild(keyEl);

        const colon = document.createElement("span");
        colon.className = "p";
        colon.textContent = ": ";
        header.appendChild(colon);
      }}

      const openBrace = document.createElement("span");
      openBrace.className = "p";
      openBrace.textContent = isArray ? "[" : "{{";
      header.appendChild(openBrace);

      const summary = document.createElement("span");
      summary.className = "summary";
      summary.textContent = isArray
        ? `${{entries.length}} item${{entries.length === 1 ? "" : "s"}}`
        : `${{entries.length}} key${{entries.length === 1 ? "" : "s"}}`;
      header.appendChild(summary);

      const children = document.createElement("div");
      children.className = "children";

      let childMatches = 0;
      entries.forEach(([k, v], i) => {{
        const built = buildNode(isArray ? null : k, v, i === entries.length - 1, depth + 1, query);
        children.appendChild(built.el);
        childMatches += built.matches;
      }});
      matches += childMatches;

      if (query && childMatches > 0) {{
        wrap.classList.remove("collapsed");
      }}

      header.addEventListener("click", () => {{
        wrap.classList.toggle("collapsed");
      }});

      const closeBrace = document.createElement("span");
      closeBrace.className = "p close-brace";
      closeBrace.textContent = (isArray ? "]" : "}}") + (isLast ? "" : ",");

      wrap.appendChild(header);
      wrap.appendChild(children);
      wrap.appendChild(closeBrace);
      container.appendChild(wrap);
      return {{ el: container, matches }};
    }}

    if (key !== null) {{
      const keyEl = document.createElement("span");
      keyEl.className = "k";
      keyEl.appendChild(document.createTextNode('"'));
      matches += appendHighlighted(keyEl, key, query);
      keyEl.appendChild(document.createTextNode('"'));
      container.appendChild(keyEl);

      const colon = document.createElement("span");
      colon.className = "p";
      colon.textContent = ": ";
      container.appendChild(colon);
    }}

    const valEl = document.createElement("span");
    if (value === null) {{
      valEl.className = "nl";
      matches += appendHighlighted(valEl, "null", query);
    }} else if (typeof value === "string") {{
      valEl.className = "s";
      valEl.appendChild(document.createTextNode('"'));
      matches += appendHighlighted(valEl, value, query);
      valEl.appendChild(document.createTextNode('"'));
    }} else if (typeof value === "number") {{
      valEl.className = "n";
      matches += appendHighlighted(valEl, String(value), query);
    }} else if (typeof value === "boolean") {{
      valEl.className = "b";
      matches += appendHighlighted(valEl, String(value), query);
    }} else {{
      matches += appendHighlighted(valEl, String(value), query);
    }}
    container.appendChild(valEl);

    if (!isLast) {{
      const comma = document.createElement("span");
      comma.className = "p";
      comma.textContent = ",";
      container.appendChild(comma);
    }}
    return {{ el: container, matches }};
  }}

  function render(query) {{
    treeRoot.innerHTML = "";
    const built = buildNode(null, data, true, 0, query.trim());
    treeRoot.appendChild(built.el);
    if (query.trim()) {{
      matchInfo.textContent = `${{built.matches}} match${{built.matches === 1 ? "" : "es"}}`;
    }} else {{
      matchInfo.textContent = "";
    }}
  }}

  render("");

  searchInput.addEventListener("input", () => render(searchInput.value));

  document.getElementById("expand-{element_id}").addEventListener("click", () => {{
    treeRoot.querySelectorAll(".collapsed").forEach(el => el.classList.remove("collapsed"));
  }});

  document.getElementById("collapse-{element_id}").addEventListener("click", () => {{
    treeRoot.querySelectorAll(".children").forEach(ch => {{
      const parent = ch.parentElement;
      if (parent && parent.parentElement && parent.parentElement !== treeRoot) {{
        parent.classList.add("collapsed");
      }}
    }});
  }});

  copyBtn.addEventListener("click", async () => {{
    try {{
      await navigator.clipboard.writeText(rawText);
      copyBtn.textContent = "Copied!";
    }} catch (_err) {{
      const ta = document.createElement("textarea");
      ta.value = rawText;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      copyBtn.textContent = "Copied!";
    }}
    setTimeout(() => {{ copyBtn.textContent = "Copy JSON"; }}, 1400);
  }});
}})();
</script>
</body>
</html>
"""


def render_raw_json_viewer(
    raw_data: dict[str, Any] | list[Any],
    workflow_id: str,
) -> None:
    """Render an interactive read-only Raw JSON Viewer with Download button."""
    pretty_json = json.dumps(raw_data, indent=2, ensure_ascii=False)
    safe_dom_id = "".join(ch if ch.isalnum() else "_" for ch in workflow_id)

    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.caption(
            f"Données JSON d’origine pour `{workflow_id}` "
            f"({len(pretty_json):,} caractères · lecture seule)."
        )
    with top_right:
        st.download_button(
            label="Télécharger JSON",
            data=pretty_json.encode("utf-8"),
            file_name=f"{workflow_id}.json",
            mime="application/json",
            key=f"dl_json_{safe_dom_id}",
            use_container_width=True,
        )

    st.iframe(
        _build_json_viewer_html(pretty_json, f"json_{safe_dom_id}"),
        height=560,
    )
