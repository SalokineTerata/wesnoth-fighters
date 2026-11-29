#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Serveur HTTP Live du Cockpit Visuel — Wesnoth Fighters Studio v2.0 (Port 8090).
Sert l'interface SPA cockpit/, expose l'API temps réel /api/snapshot (SQLite + .agents/),
sert les preuves visuelles /evidence/... et génère les pages complètes de rapport QA /qa-report?id=<review_id>.
"""

import html
import importlib
import json
import os
import re
import sqlite3
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

STUDIO_ROOT = Path(__file__).resolve().parents[2]
COCKPIT_DIR = STUDIO_ROOT / "cockpit"
EVIDENCE_DIR = STUDIO_ROOT / "studio" / "qa" / "evidence"
PIPELINE_DIR = STUDIO_ROOT / "assets_pipeline"
REPORTS_DIR = STUDIO_ROOT / "studio" / "qa" / "reports"
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
SCRIPTS_DIR = STUDIO_ROOT / "studio" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import org_introspector

ALLOWED_IMG_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
QA_REPORT_CSP = (
    "default-src 'none'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "base-uri 'none'; "
    "form-action 'none'; "
    "frame-ancestors 'none'"
)


def _format_inline_md(raw_text: str) -> str:
    """Échappe le HTML puis applique le formatage inline Markdown sécurisé."""
    escaped = html.escape(str(raw_text or ""), quote=True)
    # Code inline `...`
    code_tokens = []
    link_tokens = []

    def _save_code(m):
        idx = len(code_tokens)
        code_tokens.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{idx}\x00"

    escaped = re.sub(r"`([^`]+)`", _save_code, escaped)
    # Liens Markdown [label](url) -> si url pointe vers une preuve locale .png, rediriger vers /evidence/
    def _render_link(m):
        label, url = m.group(1), m.group(2)
        clean_url = html.unescape(url).strip()
        href = None
        if clean_url.startswith(("http://", "https://", "/evidence/", "/qa-report")):
            href = html.escape(clean_url, quote=True)
        elif "studio/qa/evidence/" in clean_url.replace("\\", "/"):
            rel_part = clean_url.replace("\\", "/").split("studio/qa/evidence/", 1)[1].split("#")[0]
            href = f"/evidence/{quote(rel_part)}"
        elif "assets_pipeline/" in clean_url.replace("\\", "/") and clean_url.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            rel_part = clean_url.replace("\\", "/").split("assets_pipeline/", 1)[1].split("#")[0]
            href = f"/evidence/_pipeline/{quote(rel_part)}"
        if href:
            rendered = f'<a href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
        else:
            rendered = f'<span class="file-ref" title="{html.escape(clean_url, quote=True)}">{label}</span>'
        idx = len(link_tokens)
        link_tokens.append(rendered)
        return f"\x00LINK{idx}\x00"

    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _render_link, escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", escaped)
    escaped = escaped.replace(r"$\rightarrow$", "➔").replace(r"\rightarrow", "➔")
    for idx, tok in enumerate(link_tokens):
        escaped = escaped.replace(f"\x00LINK{idx}\x00", tok)
    for idx, tok in enumerate(code_tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", tok)
    return escaped


def render_markdown_to_safe_html(md_text: str) -> str:
    """Convertit un rapport Markdown GFM en HTML sombre sécurisé (0 XSS, 0 dépendance externe)."""
    if not md_text:
        return ""
    lines = md_text.splitlines()
    out = []
    in_code = False
    code_buf = []
    in_ul = False
    in_ol = False
    table_buf = []

    def _flush_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def _flush_table():
        nonlocal table_buf
        if not table_buf:
            return
        rows = []
        for idx, tline in enumerate(table_buf):
            cells = [c.strip() for c in tline.strip().strip("|").split("|")]
            if idx == 1 and all(re.match(r"^:?-{2,}:?$", c or "---") for c in cells):
                continue
            rows.append((idx == 0, cells))
        if rows:
            out.append('<div class="md-table-wrap"><table>')
            head_done = False
            for is_hdr, cells in rows:
                if is_hdr and not head_done:
                    out.append("<thead><tr>" + "".join(f"<th>{_format_inline_md(c)}</th>" for c in cells) + "</tr></thead><tbody>")
                    head_done = True
                else:
                    if not head_done:
                        out.append("<tbody>")
                        head_done = True
                    out.append("<tr>" + "".join(f"<td>{_format_inline_md(c)}</td>" for c in cells) + "</tr>")
            out.append("</tbody></table></div>")
        table_buf = []

    for raw_line in lines:
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            _flush_lists()
            _flush_table()
            if in_code:
                out.append(f"<pre><code>{html.escape(chr(10).join(code_buf))}</code></pre>")
                code_buf = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_buf.append(raw_line)
            continue

        if stripped.startswith("|") and stripped.endswith("|") and "|" in stripped[1:-1]:
            _flush_lists()
            table_buf.append(stripped)
            continue
        else:
            _flush_table()

        if not stripped:
            _flush_lists()
            continue

        if re.match(r"^-{3,}$", stripped):
            _flush_lists()
            out.append("<hr />")
            continue

        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            _flush_lists()
            lvl = len(m_h.group(1))
            out.append(f"<h{lvl}>{_format_inline_md(m_h.group(2))}</h{lvl}>")
            continue

        if stripped.startswith(">"):
            _flush_lists()
            q_txt = stripped.lstrip(">").strip()
            out.append(f"<blockquote>{_format_inline_md(q_txt)}</blockquote>")
            continue

        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        if m_ul:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_format_inline_md(m_ul.group(1))}</li>")
            continue

        m_ol = re.match(r"^\d+\.\s+(.*)$", stripped)
        if m_ol:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{_format_inline_md(m_ol.group(1))}</li>")
            continue

        _flush_lists()
        out.append(f"<p>{_format_inline_md(stripped)}</p>")

    _flush_lists()
    _flush_table()
    if in_code and code_buf:
        out.append(f"<pre><code>{html.escape(chr(10).join(code_buf))}</code></pre>")
    return "\n".join(out)


def _find_associated_markdown_report(version: str, domain: str, build_stage: int):
    """Recherche le fichier Markdown studio/qa/reports/QA_*.md correspondant à la recette QA."""
    if not REPORTS_DIR.exists():
        return None, None
    ver_tag = re.sub(r"[^A-Za-z0-9]+", "_", str(version or "")).strip("_").upper()
    dom_tag = re.sub(r"[^A-Za-z0-9]+", "_", str(domain or "")).strip("_").upper()
    candidates = [
        REPORTS_DIR / f"QA_{dom_tag}_{ver_tag}_S{build_stage}.md",
        REPORTS_DIR / f"QA_{dom_tag}_{ver_tag}.md",
    ]
    for c in candidates:
        if c.is_file():
            return c.name, c.read_text(encoding="utf-8", errors="replace")

    for p in sorted(REPORTS_DIR.glob("QA_*.md")):
        up = p.stem.upper()
        if dom_tag in up and ver_tag in up:
            return p.name, p.read_text(encoding="utf-8", errors="replace")

    return None, None


def _evidence_path_to_url(ep: str):
    """Mappe un chemin de preuve issu de SQLite vers l'URL sécurisée /evidence/..."""
    norm = str(ep or "").replace("\\", "/").lstrip("/")
    if norm.startswith("studio/qa/evidence/"):
        rel = norm[len("studio/qa/evidence/"):]
        full = (EVIDENCE_DIR / rel).resolve()
        if full.is_relative_to(EVIDENCE_DIR.resolve()) and full.is_file():
            return f"/evidence/{quote(rel)}", Path(rel).name, True
        return f"/evidence/{quote(rel)}", Path(rel).name, False
    if norm.startswith("assets_pipeline/"):
        rel = norm[len("assets_pipeline/"):]
        full = (PIPELINE_DIR / rel).resolve()
        if full.is_relative_to(PIPELINE_DIR.resolve()) and full.is_file() and full.suffix.lower() in ALLOWED_IMG_SUFFIXES:
            return f"/evidence/_pipeline/{quote(rel)}", Path(rel).name, True
        return None, Path(rel).name, False
    full = (EVIDENCE_DIR / norm).resolve()
    if full.is_relative_to(EVIDENCE_DIR.resolve()) and full.is_file():
        return f"/evidence/{quote(norm)}", Path(norm).name, True
    return None, Path(norm).name if norm else "preuve", False


def build_qa_report_html(review_row: dict) -> str:
    rid = int(review_row["id"])
    version = str(review_row.get("version") or "v1.1")
    build_stage = int(review_row.get("build_stage") or 1)
    domain = str(review_row.get("domain") or "unknown")
    reviewer = str(review_row.get("reviewer_agent") or "unknown")
    verdict = str(review_row.get("verdict") or "VETO")
    lim_crit = str(review_row.get("limiting_criterion") or "—")
    lim_score = float(review_row.get("limiting_score") or 0.0)
    threshold = float(review_row.get("threshold_required") or (20.0 if domain == "technical" else 12.0))
    summary = str(review_row.get("summary") or "")
    veille_ref = str(review_row.get("veille_ticket_ref") or "")
    created_at = str(review_row.get("created_at") or "")

    try:
        criteria = json.loads(review_row.get("criteria_json") or "{}")
        if not isinstance(criteria, dict):
            criteria = {}
    except Exception:
        criteria = {}

    try:
        evidence_list = json.loads(review_row.get("evidence_paths_json") or "[]")
        if not isinstance(evidence_list, list):
            evidence_list = []
    except Exception:
        evidence_list = []

    is_pass = verdict == "PASS"
    verdict_cls = "green" if is_pass else "red"
    verdict_icon = "🟢 PASS" if is_pass else "🔴 VETO"

    sorted_criteria = sorted(criteria.items(), key=lambda kv: float(kv[1]))
    criteria_rows_html = ""
    for crit_name, raw_val in sorted_criteria:
        sc = float(raw_val)
        pct = max(0, min(100, int(round((sc / 20.0) * 100))))
        crit_ok = sc >= threshold
        is_lim = (crit_name == lim_crit)
        row_hl = ' style="background:rgba(244,63,94,0.09);"' if (is_lim and not crit_ok) else (
            ' style="background:rgba(56,189,248,0.07);"' if is_lim else ""
        )
        lim_tag = ' <span class="badge amber">FACTEUR LIMITANT</span>' if is_lim else ""
        st_badge = f'<span class="badge {"green" if crit_ok else "red"}">{"CONFORME" if crit_ok else "SOUS SEUIL"}</span>'
        bar_color = "#10b981" if crit_ok else "#f43f5e"
        criteria_rows_html += f"""
        <tr{row_hl}>
          <td><code>{html.escape(crit_name)}</code>{lim_tag}</td>
          <td><strong>{sc:.2f} / 20.0</strong></td>
          <td style="min-width:220px;">
            <div class="bar-track"><div class="bar-fill" style="width:{pct}%;background:{bar_color};"></div></div>
          </td>
          <td>{threshold:.1f} / 20</td>
          <td>{st_badge}</td>
        </tr>
        """
    if not criteria_rows_html:
        criteria_rows_html = '<tr><td colspan="5" class="muted">Aucun critère détaillé enregistré.</td></tr>'

    evidence_cards_html = ""
    for ep in evidence_list:
        url, label, exists = _evidence_path_to_url(ep)
        esc_ep = html.escape(str(ep), quote=True)
        esc_label = html.escape(label)
        if url and exists:
            evidence_cards_html += f"""
            <a class="ev-card" href="{url}" target="_blank" rel="noopener noreferrer" title="{esc_ep}">
              <img src="{url}" alt="{esc_label}" loading="lazy" />
              <div class="ev-caption"><code>{esc_label}</code></div>
            </a>
            """
        else:
            evidence_cards_html += f"""
            <div class="ev-card ev-missing" title="{esc_ep}">
              <div class="ev-placeholder">Fichier hors cache web<br/><small>{esc_ep}</small></div>
              <div class="ev-caption"><code>{esc_label}</code></div>
            </div>
            """
    if not evidence_cards_html:
        evidence_cards_html = '<p class="muted">Aucune capture attachée à cette recette (domaine non-visuel ou boîte noire).</p>'

    md_filename, md_content = _find_associated_markdown_report(version, domain, build_stage)
    if md_filename and md_content:
        md_section_html = f"""
        <section class="card">
          <div class="card-header">
            <h2>📑 Rapport Red Team Détaillé Associé (<code>studio/qa/reports/{html.escape(md_filename)}</code>)</h2>
            <span class="badge purple">Archive Markdown Complète</span>
          </div>
          <div class="md-body">
            {render_markdown_to_safe_html(md_content)}
          </div>
        </section>
        """
    else:
        other_reports = []
        if REPORTS_DIR.exists():
            ver_tag = re.sub(r"[^A-Za-z0-9]+", "_", version).strip("_").upper()
            other_reports = [p.name for p in sorted(REPORTS_DIR.glob(f"QA_*{ver_tag}*.md"))]
        hint_other = (
            f" Rapports narratifs disponibles pour ce cycle : <code>{html.escape(', '.join(other_reports))}</code>."
            if other_reports else ""
        )
        md_section_html = f"""
        <section class="card">
          <div class="card-header">
            <h2>📑 Rapport Markdown Associé</h2>
            <span class="badge blue">Synthèse SQLite Intégrale</span>
          </div>
          <p class="muted">
            Aucun fichier <code>studio/qa/reports/QA_{html.escape(domain.upper())}_*.md</code> distinct n'est requis pour le domaine
            <code>{html.escape(domain)}</code> : l'intégralité de la grille de critères et du diagnostic Red Team est consignée ci-dessus depuis <code>studio_v2.db</code>.{hint_other}
          </p>
        </section>
        """

    veille_badge = (
        f'<span class="badge amber">🔁 Ticket Veille : {html.escape(veille_ref)}</span>'
        if veille_ref else ""
    )

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Rapport QA #{rid} — {html.escape(domain)} ({html.escape(version)} Stage #{build_stage}) | Wesnoth Fighters Studio</title>
  <link rel="stylesheet" href="/styles.css" />
  <style>
    .report-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 10px; margin: 14px 0; }}
    .summary-box {{
      background: rgba(11, 18, 34, 0.92); border: 1px solid var(--border-strong);
      border-left: 4px solid {"#10b981" if is_pass else "#f43f5e"};
      border-radius: 10px; padding: 14px 16px; line-height: 1.6; font-size: 0.92rem; white-space: pre-wrap;
    }}
    .ev-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 12px; margin-top: 10px; }}
    .ev-card {{
      display: flex; flex-direction: column; text-decoration: none; color: var(--text);
      background: rgba(11, 18, 34, 0.92); border: 1px solid var(--border);
      border-radius: 10px; overflow: hidden; transition: transform 0.15s ease, border-color 0.15s ease;
    }}
    .ev-card:hover {{ transform: translateY(-2px); border-color: var(--blue); }}
    .ev-card img {{ width: 100%; height: 155px; object-fit: cover; background: #020617; display: block; }}
    .ev-caption {{ padding: 8px 10px; font-size: 0.76rem; border-top: 1px solid var(--border); word-break: break-all; }}
    .ev-placeholder {{ height: 155px; display: grid; place-items: center; text-align: center; padding: 10px; color: var(--muted); font-size: 0.78rem; }}
    .md-body {{ line-height: 1.62; font-size: 0.9rem; color: var(--text); }}
    .md-body h1, .md-body h2, .md-body h3, .md-body h4 {{ color: #f8fafc; margin-top: 18px; margin-bottom: 8px; }}
    .md-body h2 {{ border-bottom: 1px solid var(--border); padding-bottom: 6px; font-size: 1.05rem; }}
    .md-body blockquote {{
      margin: 10px 0; padding: 10px 14px; background: rgba(56, 189, 248, 0.08);
      border-left: 3px solid var(--blue); border-radius: 6px; color: #cbd5e1;
    }}
    .md-body pre {{
      background: #050811; border: 1px solid var(--border); border-radius: 8px;
      padding: 12px; overflow-x: auto;
    }}
    .md-body a {{ color: var(--blue); }}
    .md-body hr {{ border: none; border-top: 1px solid var(--border); margin: 16px 0; }}
    .md-table-wrap {{ overflow-x: auto; margin: 10px 0; }}
    .file-ref {{ color: #93c5fd; font-family: Consolas, monospace; font-size: 0.86em; }}
  </style>
</head>
<body>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">
        <div class="brand-logo">QA</div>
        <div>
          <h1>Rapport QA Red Team <span class="accent">#{rid}</span> — <code>{html.escape(domain)}</code></h1>
          <p class="subtitle">Inspection Déterministe SQLite &amp; Preuves Visuelles • Loi du Facteur Limitant (Invariant 6)</p>
        </div>
      </div>
      <div class="topbar-badges">
        <span class="badge blue">🚀 Version : {html.escape(version)} • Stage #{build_stage}</span>
        <span class="badge purple">⚖️ Juge : {html.escape(reviewer)}</span>
        <span class="badge {verdict_cls}">{verdict_icon} ({lim_score:.2f} / 20.0)</span>
        {veille_badge}
      </div>
      <div class="topbar-actions">
        <a href="/#qa" class="btn-primary" style="text-decoration:none;display:inline-block;">← Retour au Cockpit</a>
      </div>
    </header>

    <section class="report-grid">
      <div class="kpi-box">
        <div class="kpi-label">Verdict Serveur MCP</div>
        <div class="kpi-value" style="color:{"#10b981" if is_pass else "#f43f5e"};">{html.escape(verdict)}</div>
        <div class="kpi-sub">Horodatage : {html.escape(created_at)}</div>
      </div>
      <div class="kpi-box">
        <div class="kpi-label">Note Finale (min strict)</div>
        <div class="kpi-value">{lim_score:.2f} / 20.0</div>
        <div class="kpi-sub">Seuil exigé : {threshold:.1f} / 20.0</div>
      </div>
      <div class="kpi-box">
        <div class="kpi-label">Critère Limitant</div>
        <div class="kpi-value" style="font-size:1.05rem;"><code>{html.escape(lim_crit)}</code></div>
        <div class="kpi-sub">{len(criteria)} axe(s) évalué(s) sans dilution</div>
      </div>
      <div class="kpi-box">
        <div class="kpi-label">Domaine &amp; Juge</div>
        <div class="kpi-value" style="font-size:1.05rem;">{html.escape(domain)}</div>
        <div class="kpi-sub"><code>{html.escape(reviewer)}</code></div>
      </div>
    </section>

    <section class="card">
      <div class="card-header">
        <h2>📝 Synthèse Officielle du Juge QA (Recette #{rid})</h2>
        <span class="badge {verdict_cls}">{verdict_icon}</span>
      </div>
      <div class="summary-box">{html.escape(summary)}</div>
    </section>

    <section class="card">
      <div class="card-header">
        <h2>📊 Grille Complète des Critères Évalués (<code>criteria_json</code>)</h2>
        <span class="badge cyan">Note Finale = min(axes) = {lim_score:.2f} / 20.0</span>
      </div>
      <table>
        <thead>
          <tr>
            <th>Critère Évalué</th>
            <th>Note / 20</th>
            <th>Jauge Qualité</th>
            <th>Seuil Requis</th>
            <th>Statut Axe</th>
          </tr>
        </thead>
        <tbody>
          {criteria_rows_html}
        </tbody>
      </table>
    </section>

    <section class="card">
      <div class="card-header">
        <h2>🖼️ Preuves Visuelles Certifiées sur Disque ({len(evidence_list)})</h2>
        <span class="hint">Cliquez sur une miniature pour inspecter la capture pleine résolution dans un nouvel onglet.</span>
      </div>
      <div class="ev-grid">
        {evidence_cards_html}
      </div>
    </section>

    {md_section_html}

    <footer class="footer">
      <span>Wesnoth Fighters Studio v2.0 • Rapport QA #{rid} ({html.escape(version)} • Stage #{build_stage})</span>
      <span>Source de vérité : <code>studio/data/studio_v2.db</code></span>
    </footer>
  </div>
</body>
</html>"""


class CockpitHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(COCKPIT_DIR), **kwargs)

    def _get_allowed_cors_origin(self) -> str | None:
        origin = (self.headers.get("Origin") or "").strip() if hasattr(self, "headers") and self.headers else ""
        if not origin:
            return None
        server_port = getattr(self.server, "server_port", 8090) if hasattr(self, "server") and self.server else 8090
        allowed_origins = {
            "http://127.0.0.1:8090",
            "http://localhost:8090",
            f"http://127.0.0.1:{server_port}",
            f"http://localhost:{server_port}",
        }
        return origin if origin in allowed_origins else None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Vary", "Origin")
        allowed_origin = self._get_allowed_cors_origin()
        if allowed_origin:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
        super().end_headers()

    def _send_html(self, status_code: int, html_str: str, csp: str | None = None):
        body = html_str.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if csp:
            self.send_header("Content-Security-Policy", csp)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/snapshot":
            importlib.reload(org_introspector)
            snap = org_introspector.build_snapshot(write_file=False)
            body = json.dumps(snap, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/health":
            body = json.dumps({"status": "ok", "studio": "Wesnoth Fighters Studio v2.0"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/qa-report":
            qs = parse_qs(parsed.query)
            raw_id = (qs.get("id") or [""])[0].strip()
            if not (raw_id.isascii() and raw_id.isdigit()):
                self._send_html(400, "<!DOCTYPE html><html><body style='background:#070b14;color:#fda4af;font-family:sans-serif;padding:24px;'><h1>400 — Paramètre id invalide</h1><p>Attendu : <code>/qa-report?id=&lt;review_id&gt;</code></p></body></html>", csp=QA_REPORT_CSP)
                return
            if not DB_PATH.exists():
                self._send_html(404, "<!DOCTYPE html><html><body style='background:#070b14;color:#fda4af;font-family:sans-serif;padding:24px;'><h1>404 — Base studio_v2.db introuvable</h1></body></html>", csp=QA_REPORT_CSP)
                return
            conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
            conn.row_factory = sqlite3.Row
            try:
                row = conn.execute("SELECT * FROM qa_reviews WHERE id = ?", (int(raw_id),)).fetchone()
            finally:
                conn.close()
            if not row:
                self._send_html(404, f"<!DOCTYPE html><html><body style='background:#070b14;color:#fda4af;font-family:sans-serif;padding:24px;'><h1>404 — Recette QA #{html.escape(raw_id)} introuvable</h1><p><a href='/#qa' style='color:#38bdf8;'>Retour au Cockpit</a></p></body></html>", csp=QA_REPORT_CSP)
                return
            page = build_qa_report_html(dict(row))
            self._send_html(200, page, csp=QA_REPORT_CSP)
            return

        if parsed.path.startswith("/evidence/"):
            from urllib.parse import unquote
            rel = unquote(parsed.path[len("/evidence/"):]).lstrip("/")
            if rel.startswith("_pipeline/"):
                sub_rel = rel[len("_pipeline/"):].lstrip("/")
                base_dir = PIPELINE_DIR.resolve()
                target = (PIPELINE_DIR / sub_rel).resolve()
            else:
                base_dir = EVIDENCE_DIR.resolve()
                target = (EVIDENCE_DIR / rel).resolve()

            if target.is_relative_to(base_dir) and target.is_file() and target.suffix.lower() in ALLOWED_IMG_SUFFIXES:
                data = target.read_bytes()
                ext = target.suffix.lower()
                ctype = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404, "Evidence file not found")
            return

        super().do_GET()

    def log_message(self, fmt, *args):
        pass


def main():
    port = int(os.environ.get("WESNOTH_COCKPIT_PORT", "8090"))
    org_introspector.build_snapshot(write_file=True)
    server = ThreadingHTTPServer(("127.0.0.1", port), CockpitHandler)
    print(f"[Cockpit v2.0] Serveur Live démarré sur http://127.0.0.1:{port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
