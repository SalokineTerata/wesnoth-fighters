// Wesnoth Fighters Studio — Cockpit Visuel Live & Cartographie Agentique
const STORAGE_KEY = "wf_cockpit_state";
const LEGACY_STORAGE_KEY = "wf2_cockpit_state";
const VALID_TABS = ["org", "flows", "qa", "veille", "qcd", "governance"];
const LIVE_POLL_INTERVAL_MS = 5000;

let SNAPSHOT = null;
let SELECTED_AGENT = null;
let MODEL_FILTER = "all";
let POLE_FILTER = null;
let PAG_FILTER = "ALL";
let QA_STAGE_FILTER = "ALL";
let ACTIVE_TAB = "org";
let ACTIVE_ANCHOR = "org";
let LAST_SNAPSHOT_DIGEST = null;
let IS_REFRESHING = false;
let LIVE_POLL_TIMER = null;
let SCROLL_SAVE_TIMER = null;

if ("scrollRestoration" in history) {
  history.scrollRestoration = "manual";
}

function loadState() {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY) || sessionStorage.getItem(LEGACY_STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch (_) {
    return {};
  }
}

function formatStudioVersion(rawVer) {
  return String(rawVer || "").replace(/^Org-/i, "");
}

function extractProductEpoch(verStr, stateMap) {
  const m = /^v(\d+)\./i.exec(String(verStr || "").trim());
  if (m) return parseInt(m[1], 10);
  if (stateMap && stateMap.active_epoch && /^\d+$/.test(String(stateMap.active_epoch))) {
    return parseInt(stateMap.active_epoch, 10);
  }
  return 1;
}

function saveState(overrides = {}) {
  const searchEl = document.getElementById("agent-search");
  const state = {
    tab: ACTIVE_TAB,
    anchor: ACTIVE_ANCHOR || ACTIVE_TAB,
    hash: window.location.hash || `#${ACTIVE_TAB}`,
    scrollY: typeof overrides.scrollY === "number" ? overrides.scrollY : Math.round(window.scrollY || 0),
    selectedAgent: SELECTED_AGENT,
    poleFilter: POLE_FILTER,
    modelFilter: MODEL_FILTER,
    pagFilter: PAG_FILTER,
    qaStageFilter: QA_STAGE_FILTER,
    searchQuery: searchEl ? searchEl.value : "",
    ...overrides,
  };
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (_) {}
}

function syncHash(targetHash) {
  if (!targetHash) return;
  const normalized = targetHash.startsWith("#") ? targetHash : `#${targetHash}`;
  if (window.location.hash !== normalized) {
    history.replaceState(null, "", normalized);
  }
}

function resolveTargetFromHash(rawHash) {
  const clean = decodeURIComponent(String(rawHash || "").replace(/^#/, "")).trim();
  if (!clean) return { tab: null, anchorId: null };
  if (VALID_TABS.includes(clean)) return { tab: clean, anchorId: null };
  if (clean.startsWith("tab-") && VALID_TABS.includes(clean.slice(4))) {
    return { tab: clean.slice(4), anchorId: null };
  }
  if (clean.startsWith("panel-") && VALID_TABS.includes(clean.slice(6))) {
    return { tab: clean.slice(6), anchorId: null };
  }
  const el = document.getElementById(clean);
  if (el) {
    const panel = el.closest(".tab-panel");
    if (panel && panel.id && panel.id.startsWith("panel-")) {
      const tab = panel.id.slice(6);
      if (VALID_TABS.includes(tab)) return { tab, anchorId: clean };
    }
    return { tab: null, anchorId: clean };
  }
  if (/^phase-\d+$/i.test(clean) || /^dra-step-\d+$/i.test(clean) || clean === "dra-evolutions" || clean === "org-history") {
    return { tab: "flows", anchorId: clean };
  }
  return { tab: null, anchorId: null };
}

function activateTab(tabName, options = {}) {
  const tab = VALID_TABS.includes(tabName) ? tabName : "org";
  const { anchorId = null, updateHash = true, persist = true } = options;
  ACTIVE_TAB = tab;
  ACTIVE_ANCHOR = anchorId || tab;

  document.querySelectorAll("#main-tabs .tab").forEach(b => {
    b.classList.toggle("active", b.dataset.tab === tab);
  });
  document.querySelectorAll(".tab-panel").forEach(p => {
    p.classList.toggle("active", p.id === `panel-${tab}`);
  });

  if (updateHash) syncHash(`#${ACTIVE_ANCHOR}`);
  if (persist) saveState();
}

function syncFilterUI() {
  document.querySelectorAll("#model-filters .pill").forEach(p => {
    p.classList.toggle("active", p.dataset.model === MODEL_FILTER);
  });
  document.querySelectorAll("#pag-filters .pill").forEach(p => {
    p.classList.toggle("active", p.dataset.status === PAG_FILTER);
  });
}

function extractPhaseIndex(phaseId) {
  const m = /^PHASE_(\d+)/i.exec(String(phaseId || "").trim());
  return m ? parseInt(m[1], 10) : -1;
}

function extractDraIndex(phaseId) {
  const m = /^DRA_(\d+)/i.exec(String(phaseId || "").trim());
  return m ? parseInt(m[1], 10) : -1;
}

function computeSnapshotDigest(s) {
  if (!s) return "";
  const quotaStable = s.quota ? { ...s.quota, daemon_age_seconds: undefined } : undefined;
  return JSON.stringify({ ...s, generated_at_utc: undefined, quota: quotaStable });
}

function esc(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderQaReportButton(reviewId, titleText = "Ouvrir le rapport QA complet") {
  if (reviewId === null || reviewId === undefined || reviewId === "") return "";
  const idClean = encodeURIComponent(String(reviewId));
  return `<a class="qa-report-btn" href="/qa-report?id=${idClean}" target="_blank" rel="noopener noreferrer" title="${esc(titleText)} (#${esc(reviewId)})">📄</a>`;
}

function getModelBadgeMeta(recommendedModel) {
  const m = String(recommendedModel || "flash").toLowerCase();
  if (m === "carbon") {
    return {
      cls: "gold",
      shortLabel: "★ CARBON (DRA)",
      longLabel: "★ CARBON (DRA) — Gemini 4 Carbon High (gemini-4-carbon-high)",
    };
  }
  if (m === "pro") {
    return {
      cls: "purple",
      shortLabel: "★ NEON (Pro)",
      longLabel: "★ NEON (Pro) — Gemini 4 Neon (gemini-4-neon-xhigh)",
    };
  }
  return {
    cls: "blue",
    shortLabel: "⚡ HYDROGEN (Exécution)",
    longLabel: "⚡ HYDROGEN (Exécution) — Gemini 4 Hydrogen (gemini-4-hydrogen-high)",
  };
}

async function fetchSnapshot() {
  try {
    const resp = await fetch("/api/snapshot", { cache: "no-store" });
    if (resp.ok) return await resp.json();
  } catch (_) {}
  const fallback = await fetch("./data/studio_snapshot.json", { cache: "no-store" });
  return await fallback.json();
}

function formatDaemonFreshness(ageSec) {
  if (ageSec === null || ageSec === undefined || Number.isNaN(Number(ageSec))) {
    return "Jamais vérifié";
  }
  const sec = Math.max(0, Math.round(Number(ageSec)));
  if (sec < 60) return `il y a ${sec}s`;
  const mins = Math.floor(sec / 60);
  if (mins < 60) return `il y a ${mins}m ${sec % 60}s`;
  const hrs = Math.floor(mins / 60);
  return `il y a ${hrs}h ${mins % 60}m`;
}

function renderTopbar(s) {
  const st = s.db.state || {};
  const k = s.summary_kpis || {};
  const q = s.quota || {};
  const activeStage = st.active_build_stage || k.active_build_stage || "1";
  const qStatus = q.status || st.quota_status || "UNKNOWN_NO_TELEMETRY";
  const pctDisp = q.quota_pct_display || (st.quota_gemini_pct && st.quota_gemini_pct !== "UNKNOWN" ? `${Math.round(Number(st.quota_gemini_pct))}%` : "UNKNOWN");
  const qSrc = q.quota_source || st.quota_source || "no_recent_telemetry";
  const resetsUtc = q.gemini_resets_utc || st.quota_resets_utc || "";
  const intervalSec = q.check_interval_seconds || st.quota_check_interval_sec || 30;
  const freshnessTxt = formatDaemonFreshness(q.daemon_age_seconds);
  const daemonAlive = Boolean(q.daemon_alive);
  const pauseScopeInfo = q.pause_scope_info || "Pause déterministe : verrou studio_paused.lock bloque Hooks PreToolUse & mutations MCP ; reprise chat client requise après levée.";
  const isPaused = Boolean(q.paused) || qStatus === "PAUSED_QUOTA_GEMINI" || String(st.studio_status || "").startsWith("PAUSED");

  const resetSegment = resetsUtc ? ` • resets_utc: ${resetsUtc}` : "";
  const modelTitle = `${q.reason || st.quota_reason || ""} — ${pauseScopeInfo}`.trim();

  let modelBadge;
  if (isPaused) {
    modelBadge = `<span class="badge red" title="${esc(modelTitle)}">⏸️ STUDIO EN PAUSE • ${esc(pctDisp)} • src:${esc(qSrc)}${esc(resetSegment)}</span>`;
  } else if (qStatus === "UNKNOWN_NO_TELEMETRY" || pctDisp === "UNKNOWN") {
    modelBadge = `<span class="badge amber" title="${esc(modelTitle)}">❓ Quota Gemini : UNKNOWN • src:${esc(qSrc)}</span>`;
  } else {
    modelBadge = `<span class="badge cyan" title="${esc(modelTitle)}">💎 Quota Gemini : ${esc(pctDisp)} • src:${esc(qSrc)}${esc(resetSegment)}</span>`;
  }

  const daemonBadge = `<span class="badge ${daemonAlive ? "green" : "amber"}" title="${esc(pauseScopeInfo)}">🛰️ Daemon ${esc(intervalSec)}s : ${daemonAlive ? "LIVE" : "STALE"} (${esc(freshnessTxt)})</span>`;
  const scopeBadge = isPaused
    ? `<span class="badge red" title="${esc(pauseScopeInfo)}">🔒 Hooks/MCP bloqués (reprise client requise après reset)</span>`
    : `<span class="badge" title="${esc(pauseScopeInfo)}">🛡️ Périmètre Pause : Hooks/MCP (hors req. LLM en vol)</span>`;

  const prodVer = st.active_version || k.product_version || "v1.1";
  const prodEpoch = k.product_epoch !== undefined ? k.product_epoch : extractProductEpoch(prodVer, st);
  const prodStageNum = k.product_stage !== undefined ? Number(k.product_stage) : Number(activeStage || 0);
  const prodStageTxt = prodStageNum > 0 ? `Stage #${prodStageNum}` : "En préparation";
  const studioVer = formatStudioVersion(k.studio_version || (s.org_meta && s.org_meta.org_version) || st.org_version || "v2.1.1");

  const badges = [
    `<span class="badge blue">🚀 Wesnoth Fighters : ${esc(prodVer)} (Époque ${esc(prodEpoch)} • ${esc(prodStageTxt)})</span>`,
    `<span class="badge purple">🧬 Studio : ${esc(studioVer)}</span>`,
    `<span class="badge green">📍 Phase : ${esc(st.active_phase || "PHASE_0_PREFLIGHT")}</span>`,
    modelBadge,
    daemonBadge,
    scopeBadge,
  ];
  document.getElementById("topbar-badges").innerHTML = badges.join("");

  const tabOrgEl = document.getElementById("tab-org");
  if (tabOrgEl && k.agents) {
    tabOrgEl.textContent = `🗺️ Organigramme Agentique (${k.agents})`;
  }
  const skillsTitleEl = document.getElementById("skills-catalog-title");
  if (skillsTitleEl && k.skills) {
    skillsTitleEl.innerHTML = `📚 Catalogue des ${esc(k.skills)} Skills Métier SOTA 2026 <a class="anchor-link" href="#skills-section" title="Ancre directe">#</a>`;
  }
  const mf = document.getElementById("model-filters");
  if (mf) {
    const cCount = k.carbon_agents !== undefined ? k.carbon_agents : 1;
    const pCount = k.pro_agents !== undefined ? k.pro_agents : 7;
    const fCount = k.flash_agents !== undefined ? k.flash_agents : 20;
    const labels = {
      all: `Tous modèles (${k.agents || (cCount + pCount + fCount)})`,
      carbon: `★ CARBON (DRA) (${cCount})`,
      pro: `★ NEON (Pro) (${pCount})`,
      flash: `⚡ HYDROGEN (Exécution) (${fCount})`,
    };
    mf.querySelectorAll(".pill").forEach(btn => {
      const mKey = btn.dataset.model;
      if (labels[mKey]) btn.textContent = labels[mKey];
    });
  }
}

function renderKpis(s) {
  const k = s.summary_kpis;
  const st = s.db.state || {};
  const q = s.quota || {};
  const activeStage = st.active_build_stage || k.active_build_stage || "1";
  const cCount = k.carbon_agents !== undefined ? k.carbon_agents : 1;
  const pctDisp = q.quota_pct_display || "UNKNOWN";
  const qSrc = q.quota_source || "no_recent_telemetry";
  const isPaused = Boolean(q.paused) || st.quota_status === "PAUSED_QUOTA_GEMINI" || String(st.studio_status || "").startsWith("PAUSED");
  const kpiSub = isPaused
    ? `EN PAUSE (${pctDisp}, src=${qSrc}) — Hooks/MCP bloqués`
    : `Quota ${pctDisp} (${qSrc}) • ★ CARBON • ★ NEON • ⚡ HYDROGEN`;
  const prodVer = st.active_version || k.product_version || "v1.1";
  const prodEpoch = k.product_epoch !== undefined ? k.product_epoch : extractProductEpoch(prodVer, st);
  const prodStageNum = k.product_stage !== undefined ? Number(k.product_stage) : Number(activeStage || 0);
  const prodStageTxt = prodStageNum > 0 ? `Stage #${prodStageNum}` : "En préparation";
  const studioVer = formatStudioVersion(k.studio_version || (s.org_meta && s.org_meta.org_version) || st.org_version || "v2.1.1");
  const items = [
    { label: "Wesnoth Fighters", val: `${prodVer} (Époque ${prodEpoch})`, sub: `${prodStageTxt} • ${k.stages_count || 0} stage(s) tracé(s)` },
    { label: "Studio (DRA)", val: studioVer, sub: `${k.poles} Pôles • ${k.agents} agents` },
    { label: "Allocation Gemini 4", val: `${cCount} Carbon • ${k.pro_agents} Neon • ${k.flash_agents} Hydrogen`, sub: kpiSub },
    { label: "Skills & Rules", val: `${k.skills} Skills`, sub: `${k.rules} Rules (< 24 KB)` },
    { label: "Verrous Déterministes", val: `${k.hooks} Hooks • ${k.mcp_tools} MCP`, sub: "Anti-primitives, Secrets, QA" },
    { label: "Plan d'Action Global", val: `${k.open_tasks} Ouvertes`, sub: `${k.done_tasks} livrées` },
    { label: "Tribunal QA", val: `${k.qa_reviews_count} Recettes`, sub: `Stage #${activeStage} actif • ${k.qa_vetos_count} veto(s) hist.` },
  ];
  document.getElementById("kpi-strip").innerHTML = items.map(it => `
    <div class="kpi-box">
      <div class="kpi-label">${esc(it.label)}</div>
      <div class="kpi-value">${esc(it.val)}</div>
      <div class="kpi-sub">${esc(it.sub)}</div>
    </div>
  `).join("");
}

function renderArchSvg(s) {
  const counts = {};
  s.poles.forEach(p => counts[p.id] = p.count);
  const svg = `
  <svg viewBox="0 0 1180 310" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrowBlue" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8 Z" fill="#38bdf8" />
      </marker>
      <marker id="arrowRed" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8 Z" fill="#f43f5e" />
      </marker>
      <marker id="arrowPurple" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
        <path d="M0,0 L8,4 L0,8 Z" fill="#c084fc" />
      </marker>
    </defs>

    <!-- ZONE DUAL TRACK TOP -->
    <g class="svg-node" data-pole="pole-0-delivery" style="cursor:pointer">
      <rect x="20" y="14" width="540" height="58" rx="12" fill="rgba(56,189,248,0.14)" stroke="#38bdf8" stroke-width="1.6"/>
      <text x="40" y="38" fill="#7dd3fc" font-size="13" font-weight="800">PÔLE 0A — COORDINATION OPÉRATIONNELLE (FAST-TRACK DELIVERY)</text>
      <text x="40" y="57" fill="#cbd5e1" font-size="11.5">studio-ops-coordinator (${counts["pole-0-delivery"] || 1}) • ★ NEON • 0 code direct • Pilote Builds &amp; Releases</text>
    </g>

    <g class="svg-node" data-pole="pole-0-dra" style="cursor:pointer">
      <rect x="610" y="14" width="550" height="58" rx="12" fill="rgba(192,132,252,0.14)" stroke="#facc15" stroke-width="1.6"/>
      <text x="630" y="38" fill="#fef08a" font-size="13" font-weight="800">PÔLE 0B — DRA (AMÉLIORATION CONTINUE ORG — ★ CARBON)</text>
      <text x="630" y="57" fill="#cbd5e1" font-size="11.5">studio-dra-architect (${counts["pole-0-dra"] || 1}) • Gemini 4 Carbon • 0 code jeu • Fait évoluer .agents/</text>
    </g>

    <!-- CHAÎNE OPÉRATIONNELLE CENTRALE -->
    <g class="svg-node" data-pole="pole-1-veille" style="cursor:pointer">
      <rect x="20" y="112" width="320" height="84" rx="12" fill="rgba(245,158,11,0.13)" stroke="#f59e0b" stroke-width="1.6"/>
      <text x="38" y="138" fill="#fde68a" font-size="13" font-weight="800">PÔLE 1 — VEILLE &amp; AUTORITÉ (${counts["pole-1-veille"] || 4})</text>
      <text x="38" y="157" fill="#e2e8f0" font-size="11">3D/Mixamo/IA-3D • Moteurs • IA Agentique • FGC</text>
      <text x="38" y="176" fill="#94a3b8" font-size="10.5">ADR First-Principles + Coresponsabilité Veto QA</text>
    </g>

    <g class="svg-node" data-pole="pole-2-prod" style="cursor:pointer">
      <rect x="400" y="112" width="380" height="84" rx="12" fill="rgba(16,185,129,0.13)" stroke="#10b981" stroke-width="1.6"/>
      <text x="418" y="138" fill="#6ee7b7" font-size="13" font-weight="800">PÔLE 2 — PRODUCTION SPÉCIALISÉE (${counts["pole-2-prod"] || 10})</text>
      <text x="418" y="157" fill="#e2e8f0" font-size="11">Lore • Concept • Character • Env • Rig/Anim</text>
      <text x="418" y="176" fill="#e2e8f0" font-size="11">Gameplay • Shaders/VFX • Audio • UI/HUD • Build</text>
    </g>

    <g class="svg-node" data-pole="pole-3-qa" style="cursor:pointer">
      <rect x="840" y="112" width="320" height="84" rx="12" fill="rgba(244,63,94,0.14)" stroke="#f43f5e" stroke-width="1.6"/>
      <text x="858" y="138" fill="#fda4af" font-size="13" font-weight="800">PÔLE 3 — QA RED TEAM (${counts["pole-3-qa"] || 5})</text>
      <text x="858" y="157" fill="#e2e8f0" font-size="11">Visual Critic • Anim • Gameplay • Tech • Audio/UX</text>
      <text x="858" y="176" fill="#fda4af" font-size="10.5">Facteur Limitant Serveur • Inspection read_file PNG</text>
    </g>

    <!-- FLÈCHES FLUX -->
    <line x1="340" y1="154" x2="396" y2="154" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#arrowBlue)" />
    <line x1="780" y1="154" x2="836" y2="154" stroke="#38bdf8" stroke-width="2.2" marker-end="url(#arrowBlue)" />

    <!-- REBOUCLAGE ROUGE VETO QA -> PÔLE VEILLE -->
    <path d="M 1000 112 L 1000 92 L 180 92 L 180 108" fill="none" stroke="#f43f5e" stroke-width="1.8" stroke-dasharray="6,4" marker-end="url(#arrowRed)" />
    <text x="465" y="87" fill="#fda4af" font-size="10.5" font-weight="700">VETO QA ARTISTIQUE / ANIMATION ➔ REBOUCLAGE OBLIGATOIRE PÔLE VEILLE (INVARIANT 5)</text>

    <!-- SOCLE TRANSVERSE BAS -->
    <g class="svg-node" data-pole="pole-4-ops" style="cursor:pointer">
      <rect x="20" y="226" width="1140" height="66" rx="12" fill="rgba(129,140,248,0.13)" stroke="#818cf8" stroke-width="1.6"/>
      <text x="40" y="252" fill="#c7d2fe" font-size="13" font-weight="800">PÔLE 4 — SOCLE TRANSVERSE, CYBERSÉCURITÉ, VITRINE WEB, QCD &amp; BI (${counts["pole-4-ops"] || 7})</text>
      <text x="40" y="274" fill="#cbd5e1" font-size="11">ops-qcd-finops-auditor • ops-infra-provisioning • ops-secops-compliance • ops-cybersec-auditor (Gate Public) • ops-devops-git-release • ops-web-showcase • ops-cockpit-bi-architect</text>
    </g>

    <!-- FLÈCHE QCD -> DRA -->
    <path d="M 1110 226 L 1110 206 L 1170 206 L 1170 43 L 1164 43" fill="none" stroke="#c084fc" stroke-width="1.8" stroke-dasharray="5,3" marker-end="url(#arrowPurple)" />
  </svg>`;
  const container = document.getElementById("arch-svg-container");
  container.innerHTML = svg;
  container.querySelectorAll(".svg-node").forEach(node => {
    node.addEventListener("click", () => {
      const pid = node.getAttribute("data-pole");
      POLE_FILTER = (POLE_FILTER === pid) ? null : pid;
      renderPolesGrid(SNAPSHOT);
      saveState();
    });
  });
}

function renderPolesGrid(s) {
  const q = (document.getElementById("agent-search").value || "").trim().toLowerCase();
  const container = document.getElementById("poles-grid");
  let html = "";
  if (POLE_FILTER) {
    html += `<div style="margin-bottom:10px;"><span class="badge blue">Filtre Pôle actif</span> <button class="pill" id="clear-pole-btn">✕ Afficher tous les pôles</button></div>`;
  }
  s.poles.forEach(pole => {
    if (POLE_FILTER && pole.id !== POLE_FILTER) return;
    const filtered = pole.agents.filter(a => {
      if (MODEL_FILTER !== "all" && a.recommended_model !== MODEL_FILTER) return false;
      if (!q) return true;
      const hay = `${a.name} ${a.role_title} ${a.description} ${a.skills.join(" ")} ${a.mcp_tools.join(" ")} ${a.recommended_model}`.toLowerCase();
      return hay.includes(q);
    });
    if (!filtered.length) return;
    html += `
      <div class="pole-block" id="${esc(pole.id)}">
        <div class="pole-header">
          <div class="pole-title">
            <span class="pole-dot" style="background:${esc(pole.color)}"></span>
            <span>${esc(pole.label)} <a class="anchor-link" href="#${esc(pole.id)}" title="Ancre directe">#</a></span>
          </div>
          <span class="badge">${filtered.length} agent(s)</span>
        </div>
        <div class="agents-grid">
          ${filtered.map(a => {
            const mMeta = getModelBadgeMeta(a.recommended_model);
            return `
            <div class="agent-card ${SELECTED_AGENT === a.name ? "selected" : ""}" data-agent="${esc(a.name)}">
              <div class="agent-card-top">
                <span class="agent-name">${esc(a.name)}</span>
                <span class="badge ${mMeta.cls}" style="font-size:0.68rem;padding:2px 7px;">
                  ${esc(mMeta.shortLabel)}
                </span>
              </div>
              <div class="agent-role">${esc(a.role_title)}</div>
              <div class="agent-mini-tags">
                <span class="mini-tag">📚 ${a.skills.length} skills</span>
                <span class="mini-tag">🔌 ${a.mcp_tools.length} MCP</span>
                <span class="mini-tag">🛠️ ${a.tools.length} tools</span>
              </div>
            </div>
          `;
          }).join("")}
        </div>
      </div>
    `;
  });
  container.innerHTML = html || `<div class="card muted">Aucun agent ne correspond au filtre courant.</div>`;
  const clearBtn = document.getElementById("clear-pole-btn");
  if (clearBtn) clearBtn.onclick = () => { POLE_FILTER = null; renderPolesGrid(SNAPSHOT); saveState(); };
  container.querySelectorAll(".agent-card").forEach(card => {
    card.addEventListener("click", () => {
      SELECTED_AGENT = card.getAttribute("data-agent");
      renderPolesGrid(SNAPSHOT);
      renderInspector(SNAPSHOT, SELECTED_AGENT);
      saveState();
    });
  });
}

function renderInspector(s, agentName) {
  const a = s.agents.find(x => x.name === agentName);
  const el = document.getElementById("agent-inspector");
  if (!a) return;
  const mMeta = getModelBadgeMeta(a.recommended_model);
  const extraTools = (a.tools || []).filter(t => t !== "read_file");
  const hasExplicitRead = (a.tools || []).includes("read_file");
  el.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;">
      <span class="badge ${mMeta.cls}">
        ${esc(mMeta.longLabel)}
      </span>
      <span class="muted" style="font-size:0.74rem;">${(a.bytes / 1024).toFixed(1)} KB</span>
    </div>
    <h3 style="margin:4px 0 2px;font-size:1.05rem;">${esc(a.role_title)}</h3>
    <div style="margin-bottom:10px;"><code>${esc(a.name)}</code></div>
    <div class="muted" style="font-size:0.82rem;line-height:1.5;">${esc(a.description)}</div>

    <div class="insp-section">
      <h4>🏛️ Rattachement</h4>
      <div class="badge">${esc(a.pole)}</div>
    </div>

    <div class="insp-section">
      <h4>🛠️ Outils Natifs Autorisés (Moindre Privilège)</h4>
      <div class="chip-list">
        <span class="chip">${hasExplicitRead ? "read_file (explicite)" : "read_file (natif)"}</span>
        ${extraTools.map(t => `<span class="chip">${esc(t)}</span>`).join("")}
      </div>
    </div>

    <div class="insp-section">
      <h4>📚 Skills Dédiés (${a.skills.length})</h4>
      <div class="chip-list">
        ${a.skills.length ? a.skills.map(sk => `<span class="chip skill">${esc(sk)}</span>`).join("") : '<span class="muted">Aucun</span>'}
      </div>
    </div>

    <div class="insp-section">
      <h4>🔌 Outils MCP Autorisés (${a.mcp_tools.length})</h4>
      <div class="chip-list">
        ${a.mcp_tools.length ? a.mcp_tools.map(m => `<span class="chip mcp">${esc(m)}</span>`).join("") : '<span class="muted">Aucun</span>'}
      </div>
    </div>

    <div class="insp-section">
      <h4>🪝 Hooks Déterministes Actifs</h4>
      <div class="chip-list">
        ${a.hooks.map(h => `<span class="chip hook">${esc(h)}</span>`).join("")}
      </div>
    </div>

    <div class="insp-section">
      <h4>📄 Fichier Source</h4>
      <code>${esc(a.file_path)}</code>
    </div>
  `;
}

function renderFlows(s) {
  const stMap = s.db.state || {};
  const activePhase = String(stMap.active_phase || "").trim();
  const activeVer = stMap.active_version || "v1.1";
  const activeStage = stMap.active_build_stage || (s.summary_kpis && s.summary_kpis.active_build_stage) || "1";
  const isPhaseMode = /^PHASE_/i.test(activePhase);
  const isDraMode = /^DRA_/i.test(activePhase);
  const activePhaseIdx = extractPhaseIndex(activePhase);
  const activeDraIdx = extractDraIndex(activePhase);
  const qaEvo = (s.db && s.db.qa_evolution) || { stages: [] };
  const activeStageVerdict = (s.summary_kpis && s.summary_kpis.active_stage_verdict) || "";

  const stagesTrailHtml = (qaEvo.stages || []).map(stg => {
    const isCur = String(stg.build_stage) === String(activeStage);
    let bCls = "amber";
    let bTxt = `⏳ Stage #${stg.build_stage} EN COURS`;
    if (stg.stage_verdict === "REJET_VETO") {
      bCls = "red";
      bTxt = `🔴 Stage #${stg.build_stage} : REJET VETO (${stg.global_limiting_score !== null ? Number(stg.global_limiting_score).toFixed(2) : "—"}/20)`;
    } else if (stg.stage_verdict === "HOMOLOGUE") {
      bCls = "green";
      bTxt = `🟢 Stage #${stg.build_stage} : HOMOLOGUÉ (${stg.global_limiting_score !== null ? Number(stg.global_limiting_score).toFixed(2) : "—"}/20)`;
    } else if (isCur) {
      bCls = "blue";
      bTxt = `● Stage #${stg.build_stage} : ACTIF (${activePhase})`;
    }
    return `<span class="badge ${bCls}">${esc(bTxt)}</span>`;
  }).join(' <span class="muted">➔</span> ');

  const modeBannerBadge = isDraMode
    ? `<span class="badge gold">🧬 SLOW-TRACK DRA ACTIF À FROID (${esc(activePhase)})</span>`
    : `<span class="badge blue">Stage #${esc(activeStage)}</span>`;

  const stageHeaderHtml = `
    <div style="margin-bottom:12px;padding:10px 12px;border-radius:10px;background:rgba(56,189,248,0.08);border:1px solid rgba(56,189,248,0.3);">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <strong>🔄 Cycle ${esc(activeVer)} — État Flux : ${modeBannerBadge}</strong>
        <span class="muted" style="font-size:0.78rem;">Statut : <code>${esc(stMap.studio_status || "ACTIVE")}</code></span>
      </div>
      <div style="margin-top:8px;display:flex;align-items:center;flex-wrap:wrap;gap:6px;">
        ${stagesTrailHtml || `<span class="badge blue">Stage #${esc(activeStage)} en cours</span>`}
      </div>
    </div>
  `;

  document.getElementById("flow-operational").innerHTML = stageHeaderHtml + s.workflows.operational_fast_track.map((st, idx) => {
    const stepIdx = extractPhaseIndex(st.id);
    const effectiveIdx = stepIdx >= 0 ? stepIdx : idx;
    const isActive = isPhaseMode && ((st.id === activePhase) || (activePhaseIdx >= 0 && effectiveIdx === activePhaseIdx));
    const isCycleCompletedInDra = isDraMode && activeStageVerdict === "HOMOLOGUE";
    const isDone = (!isActive && isPhaseMode && activePhaseIdx >= 0 && effectiveIdx >= 0 && effectiveIdx < activePhaseIdx) || isCycleCompletedInDra;
    const stepClass = isActive ? "active-phase" : (isDone ? "done-phase" : "");
    const statusBadge = isActive
      ? `<span class="badge green">● EN COURS (Stage #${esc(activeStage)})</span>`
      : (isCycleCompletedInDra
          ? `<span class="badge blue">✓ CYCLE ${esc(activeVer)} LIVRÉ (Pause DRA à froid)</span>`
          : (isDone
              ? `<span class="badge blue">✓ TERMINÉE (Stage #${esc(activeStage)})</span>`
              : `<span class="muted">À VENIR (${esc(st.id)})</span>`));
    const anchorId = `phase-${effectiveIdx}`;
    return `
      <div class="flow-step ${stepClass}" id="${anchorId}">
        <div class="flow-step-title">
          <span>${esc(st.label)} <a class="anchor-link" href="#${anchorId}" title="Ancre directe">#</a></span>
          ${statusBadge}
        </div>
        <div class="chip-list">${st.actors.map(a => `<span class="chip">${esc(a)}</span>`).join("")}</div>
      </div>
    `;
  }).join("");

  document.getElementById("flow-dra").innerHTML = s.workflows.dra_slow_track.map((st, idx) => {
    const draStepNum = extractDraIndex(st.id);
    const effectiveDraIdx = draStepNum >= 0 ? draStepNum : (idx + 1);
    const isDraStepActive = isDraMode && ((st.id === activePhase) || (activeDraIdx >= 0 && effectiveDraIdx === activeDraIdx));
    const isDraStepDone = !isDraStepActive && isDraMode && activeDraIdx >= 0 && effectiveDraIdx < activeDraIdx;
    const draStepClass = isDraStepActive ? "active-phase" : (isDraStepDone ? "done-phase" : "");
    const draBadge = isDraStepActive
      ? `<span class="badge gold">● EN COURS (${esc(st.id)})</span>`
      : (isDraStepDone
          ? `<span class="badge purple">✓ TERMINÉE (${esc(st.id)})</span>`
          : `<span class="muted">${isPhaseMode ? `Hors cycle actif (${esc(st.id)})` : esc(st.id)}</span>`);
    const anchorId = `dra-step-${effectiveDraIdx}`;
    return `
      <div class="flow-step dra-step ${draStepClass}" id="${anchorId}">
        <div class="flow-step-title">
          <span>${esc(st.label)} <a class="anchor-link" href="#${anchorId}" title="Ancre directe">#</a></span>
          ${draBadge}
        </div>
        <div class="chip-list">${st.actors.map(a => `<span class="chip mcp">${esc(a)}</span>`).join("")}</div>
      </div>
    `;
  }).join("");

  const evos = s.db.dra_evolutions || [];
  document.getElementById("dra-evolutions-list").innerHTML = evos.length
    ? `<table><thead><tr><th>Réf</th><th>Zone</th><th>Titre</th><th>Statut</th></tr></thead><tbody>${evos.map(e => `
        <tr><td><code>${esc(e.ref)}</code></td><td>${esc(e.target_area)}</td><td>${esc(e.title)}</td><td><span class="badge ${e.status === "PROMOTED" || e.status === "DONE" ? "green" : "purple"}">${esc(e.status)}</span></td></tr>
      `).join("")}</tbody></table>`
    : `<p class="muted">Aucune proposition DRA enregistrée.</p>`;

  const hist = (s.org_meta && s.org_meta.history) || [];
  document.getElementById("org-history-list").innerHTML = hist.map(h => `
    <div style="padding:8px 0;border-bottom:1px solid var(--border);font-size:0.82rem;">
      <span class="badge purple">${esc(formatStudioVersion(h.version))}</span>
      <span class="muted" style="margin-left:8px;">${esc(h.timestamp)}</span>
      <div style="margin-top:4px;">${esc(h.reason)}</div>
    </div>
  `).join("");
}

function renderQa(s) {
  const revs = s.db.qa_reviews || [];
  const stMap = s.db.state || {};
  const activeVer = stMap.active_version || "v1.1";
  const activePhase = stMap.active_phase || "PHASE_0_PREFLIGHT";
  const qaEvo = (s.db && s.db.qa_evolution) || {
    active_version: activeVer,
    active_build_stage: 1,
    domains_order: ["technical", "visual", "animation", "gameplay", "audio_ux"],
    stage_numbers: [1],
    stages: [],
  };
  const activeStage = Number(qaEvo.active_build_stage || stMap.active_build_stage || 1);
  const stages = qaEvo.stages || [];
  const stageNums = qaEvo.stage_numbers || [1];

  const filtersEl = document.getElementById("qa-stage-filters");
  if (filtersEl) {
    const filterButtons = [
      `<button class="pill ${QA_STAGE_FILTER === "ALL" ? "active" : ""}" data-qastage="ALL">📊 Tous les Stages (${stageNums.length})</button>`,
      ...stages.map(stg => {
        const sNum = String(stg.build_stage);
        const isAct = Number(stg.build_stage) === activeStage;
        const vTag = stg.stage_verdict === "REJET_VETO"
          ? "🔴 VETO"
          : (stg.stage_verdict === "HOMOLOGUE" ? "🟢 HOMOLOGUÉ" : (isAct ? "● ACTIF" : "⏳"));
        return `<button class="pill ${String(QA_STAGE_FILTER) === sNum ? "active" : ""}" data-qastage="${esc(sNum)}">Stage #${esc(sNum)} (${vTag})</button>`;
      }),
    ];
    filtersEl.innerHTML = filterButtons.join("");
    filtersEl.querySelectorAll(".pill").forEach(btn => {
      btn.addEventListener("click", () => {
        QA_STAGE_FILTER = btn.getAttribute("data-qastage") || "ALL";
        renderQa(SNAPSHOT);
        saveState();
      });
    });
  }

  const banner = document.getElementById("qa-verdict-banner");
  const evoContainer = document.getElementById("qa-stage-evolution");
  if (!revs.length) {
    banner.innerHTML = `<div><strong>Statut QA Cycle ${esc(activeVer)} • Stage #${activeStage} :</strong> <span class="badge amber">EN ATTENTE DU PREMIER BUILD CANDIDAT</span></div><div class="muted">Zéro note pré-remplie • Les verdicts apparaîtront dès soumission réelle via <code>qa_submit_review</code>.</div>`;
    if (evoContainer) evoContainer.innerHTML = `<p class="muted">Aucune donnée d'évolution multi-stages disponible.</p>`;
    document.getElementById("qa-reviews-table").innerHTML = `<p class="muted">Aucune recette QA enregistrée pour le moment.</p>`;
    return;
  }

  const targetStageNum = QA_STAGE_FILTER !== "ALL" ? Number(QA_STAGE_FILTER) : activeStage;
  const targetStageObj = stages.find(x => Number(x.build_stage) === targetStageNum) || stages[stages.length - 1];
  const prevStageObj = stages.find(x => Number(x.build_stage) === targetStageNum - 1) || null;

  if (targetStageObj && targetStageObj.reviews_count === 0) {
    const prevText = prevStageObj
      ? `Rebouclage suite au Stage #${prevStageObj.build_stage} (Facteur Limitant : ${prevStageObj.global_limiting_score !== null ? Number(prevStageObj.global_limiting_score).toFixed(2) : "—"}/20, ${prevStageObj.vetos_count} Veto(s)).`
      : "En attente de la Phase 5 (QA Adversariale).";
    banner.innerHTML = `
      <div>
        <strong>Build Candidat <code>${esc(activeVer)}</code> • Stage #${targetStageObj.build_stage} (Actif) :</strong>
        <span class="badge blue" style="font-size:0.92rem;">⏳ EN PRÉPARATION (${esc(activePhase)})</span>
        <div class="muted" style="margin-top:4px;">${esc(prevText)} Les 5 juges Red Team auditeront le Stage #${targetStageObj.build_stage} dès l'entrée en <code>PHASE_5_QA_ADVERSARIAL</code>.</div>
      </div>
      <div><span class="badge amber">0 / 5 Recettes Stage #${targetStageObj.build_stage}</span></div>
    `;
  } else if (targetStageObj) {
    const vCount = targetStageObj.vetos_count;
    const minScore = targetStageObj.global_limiting_score !== null ? Number(targetStageObj.global_limiting_score).toFixed(2) : "—";
    const bannerBtn = renderQaReportButton(targetStageObj.limiting_review_id, `Rapport QA limitant du Stage #${targetStageObj.build_stage}`);
    let deltaHtml = "";
    if (prevStageObj && prevStageObj.global_limiting_score !== null && targetStageObj.global_limiting_score !== null) {
      const diff = Number(targetStageObj.global_limiting_score) - Number(prevStageObj.global_limiting_score);
      const sign = diff >= 0 ? "+" : "";
      deltaHtml = ` <span class="badge ${diff > 0 ? "green" : (diff < 0 ? "red" : "amber")}">Δ vs Stage #${prevStageObj.build_stage} : ${sign}${diff.toFixed(2)} pts</span>`;
    }
    banner.innerHTML = `
      <div>
        <strong>Verdict <code>${esc(activeVer)}</code> • Stage #${targetStageObj.build_stage} — Facteur Limitant :</strong>
        <span class="badge ${vCount ? "red" : "green"}" style="font-size:0.95rem;">${minScore} / 20.0</span>${bannerBtn}
        ${deltaHtml}
      </div>
      <div>
        <span class="badge ${vCount ? "red" : "green"}">
          ${vCount ? `🔴 STAGE #${targetStageObj.build_stage} : ${vCount} VETO(S) (${targetStageObj.reviews_count}/5 domaines)` : `🟢 STAGE #${targetStageObj.build_stage} HOMOLOGUÉ (${targetStageObj.reviews_count}/5)`}
        </span>
      </div>
    `;
  }

  const domainLabels = {
    technical: "⚙️ Filtre Technique Binaire (20/20 requis)",
    visual: "🎨 Critique Artistique & Fidélité 3D (visual)",
    animation: "🦴 Rigging, Skinning & Animation 60Hz (animation)",
    gameplay: "⚔️ Moteur de Combat FGC & Frame-Data (gameplay)",
    audio_ux: "🎮 Audio, HUD eSport & Ergonomie Xbox (audio_ux)",
  };
  const domOrder = qaEvo.domains_order || ["technical", "visual", "animation", "gameplay", "audio_ux"];

  if (evoContainer) {
    const stageColsHeader = stages.map(stg => {
      const isAct = Number(stg.build_stage) === activeStage;
      return `<th>Stage #${stg.build_stage} ${isAct ? '<span class="badge blue">ACTIF</span>' : ""}</th>`;
    }).join("");
    const hasDeltaCol = stages.length >= 2;
    const firstStg = stages[0];
    const lastStg = stages[stages.length - 1];

    const domainRowsHtml = domOrder.map(dom => {
      const cellsHtml = stages.map(stg => {
        const rev = (stg.domains || {})[dom];
        if (!rev) {
          const isAct = Number(stg.build_stage) === activeStage;
          return `<td><span class="muted">${isAct ? `⏳ En cours (${esc(activePhase)})` : "—"}</span></td>`;
        }
        const sc = Number(rev.limiting_score).toFixed(2);
        const isPass = rev.verdict === "PASS";
        const repBtn = renderQaReportButton(rev.id, `Ouvrir le rapport QA ${dom} (${activeVer} Stage #${stg.build_stage})`);
        return `
          <td>
            <div style="display:inline-flex;align-items:center;flex-wrap:wrap;gap:2px;">
              <span class="badge ${isPass ? "green" : "red"}">${sc} / 20 • ${esc(rev.verdict)}</span>${repBtn}
            </div>
            <div class="muted" style="font-size:0.75rem;margin-top:3px;">Critère limitant : <code>${esc(rev.limiting_criterion)}</code></div>
          </td>
        `;
      }).join("");

      let deltaCell = "";
      if (hasDeltaCol) {
        const r1 = (firstStg.domains || {})[dom];
        const rLast = (lastStg.domains || {})[dom];
        if (r1 && rLast) {
          const diff = Number(rLast.limiting_score) - Number(r1.limiting_score);
          const sign = diff >= 0 ? "+" : "";
          const cls = diff > 0 ? "green" : (diff < 0 ? "red" : "blue");
          const vTransition = r1.verdict !== rLast.verdict ? ` (${r1.verdict} ➔ ${rLast.verdict})` : "";
          deltaCell = `<td><span class="badge ${cls}">${sign}${diff.toFixed(2)} pts${esc(vTransition)}</span></td>`;
        } else if (r1 && !rLast) {
          const needFix = r1.verdict === "VETO";
          deltaCell = `<td><span class="badge ${needFix ? "amber" : "blue"}">${needFix ? `🎯 Cible remédiation (était ${Number(r1.limiting_score).toFixed(2)}/20 VETO)` : `⏳ Attente audit Stage #${lastStg.build_stage}`}</span></td>`;
        } else {
          deltaCell = `<td><span class="muted">—</span></td>`;
        }
      }

      return `
        <tr>
          <td><strong>${domainLabels[dom] || esc(dom)}</strong></td>
          ${cellsHtml}
          ${deltaCell}
        </tr>
      `;
    }).join("");

    const summaryCellsHtml = stages.map(stg => {
      if (stg.reviews_count === 0) {
        return `<td><span class="badge blue">⏳ Build Stage #${stg.build_stage} en cours (${esc(activePhase)})</span></td>`;
      }
      const sc = stg.global_limiting_score !== null ? Number(stg.global_limiting_score).toFixed(2) : "—";
      const isOk = stg.stage_verdict === "HOMOLOGUE";
      const sumRepBtn = renderQaReportButton(stg.limiting_review_id, `Ouvrir le rapport du critère limitant Stage #${stg.build_stage}`);
      return `
        <td>
          <div style="display:inline-flex;align-items:center;flex-wrap:wrap;gap:2px;">
            <span class="badge ${isOk ? "green" : "red"}" style="font-size:0.88rem;">
              ${sc} / 20.0 • ${esc(stg.stage_verdict)}
            </span>${sumRepBtn}
          </div>
          <div class="muted" style="font-size:0.75rem;margin-top:3px;">${stg.vetos_count} Veto(s) • Filtre Tech: ${stg.tech_gate_passed ? "20/20 PASS" : "KO"}</div>
        </td>
      `;
    }).join("");

    let summaryDeltaCell = "";
    if (hasDeltaCol) {
      if (firstStg.global_limiting_score !== null && lastStg.global_limiting_score !== null) {
        const diff = Number(lastStg.global_limiting_score) - Number(firstStg.global_limiting_score);
        const sign = diff >= 0 ? "+" : "";
        summaryDeltaCell = `<td><span class="badge ${diff > 0 ? "green" : "red"}" style="font-size:0.88rem;">Δ Global : ${sign}${diff.toFixed(2)} pts</span></td>`;
      } else {
        summaryDeltaCell = `<td><span class="badge amber">⏳ En attente verdict Stage #${lastStg.build_stage}</span></td>`;
      }
    }

    evoContainer.innerHTML = `
      <table>
        <thead>
          <tr>
            <th>Domaine Red Team QA</th>
            ${stageColsHeader}
            ${hasDeltaCol ? `<th>Évolution (Stage #${firstStg.build_stage} ➔ Stage #${lastStg.build_stage})</th>` : ""}
          </tr>
        </thead>
        <tbody>
          ${domainRowsHtml}
          <tr style="background:rgba(255,255,255,0.03);">
            <td><strong>🛡️ VERDICT CONSOLIDÉ (Loi du Facteur Limitant <code>min(axes)</code>)</strong></td>
            ${summaryCellsHtml}
            ${summaryDeltaCell}
          </tr>
        </tbody>
      </table>
    `;
  }

  const filteredRevs = QA_STAGE_FILTER === "ALL"
    ? revs
    : revs.filter(r => String(r.build_stage) === String(QA_STAGE_FILTER));

  if (!filteredRevs.length) {
    document.getElementById("qa-reviews-table").innerHTML = `
      <div class="card muted" style="padding:14px;">
        ⏳ Aucune recette QA n'a encore été soumise pour le <strong>Stage #${esc(QA_STAGE_FILTER)}</strong> (actuellement en <code>${esc(activePhase)}</code>).
        Cliquez sur <strong>Tous les Stages</strong> ou <strong>Stage #1</strong> ci-dessus pour inspecter les recettes des stages précédents.
      </div>
    `;
    return;
  }

  document.getElementById("qa-reviews-table").innerHTML = `
    <table>
      <thead><tr><th>Version &amp; Stage</th><th>Domaine</th><th>Juge QA</th><th>Facteur Limitant</th><th>Note /20</th><th>Seuil</th><th>Verdict</th><th>Ticket Veille</th></tr></thead>
      <tbody>
        ${filteredRevs.map(r => `
          <tr>
            <td><code>${esc(r.version)}</code> <span class="badge ${Number(r.build_stage) === activeStage ? "blue" : ""}">Stage #${r.build_stage}</span></td>
            <td><strong>${esc(r.domain)}</strong></td>
            <td><code>${esc(r.reviewer_agent)}</code></td>
            <td>${esc(r.limiting_criterion)}</td>
            <td><strong>${Number(r.limiting_score).toFixed(2)}</strong>${renderQaReportButton(r.id, `Ouvrir le rapport QA complet (${r.domain} ${r.version} Stage #${r.build_stage})`)}</td>
            <td>${Number(r.threshold_required).toFixed(1)}</td>
            <td><span class="badge ${r.verdict === "PASS" ? "green" : "red"}">${esc(r.verdict)}</span></td>
            <td>${r.veille_ticket_ref ? `<code>${esc(r.veille_ticket_ref)}</code>` : "—"}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function renderVeilleAndAssets(s) {
  const adrs = s.db.adrs || [];
  document.getElementById("adr-list").innerHTML = adrs.length
    ? `<table><thead><tr><th>Réf</th><th>Catégorie</th><th>Titre</th><th>Stack Retenue</th><th>Auteur</th><th>Statut</th></tr></thead><tbody>${adrs.map(a => `
        <tr>
          <td><code>${esc(a.ref)}</code></td>
          <td>${esc(a.category)}</td>
          <td><strong>${esc(a.title)}</strong><div class="muted">${esc(a.decision_summary)}</div></td>
          <td><span class="badge blue">${esc(a.chosen_stack)}</span></td>
          <td><code>${esc(a.author_agent)}</code></td>
          <td><span class="badge green">${esc(a.status)}</span></td>
        </tr>
      `).join("")}</tbody></table>`
    : `<p class="muted">En attente des ADR souverains du Pôle Veille.</p>`;

  const assets = s.db.assets || [];
  document.getElementById("assets-table").innerHTML = assets.length
    ? `<table><thead><tr><th>Code</th><th>Nom</th><th>Catégorie</th><th>Étape</th><th>Polys</th><th>Licence SecOps</th><th>Audit AST/GLB</th></tr></thead><tbody>${assets.map(a => `
        <tr>
          <td><code>${esc(a.asset_code)}</code></td>
          <td><strong>${esc(a.name)}</strong><div class="muted">${esc(a.file_path)}</div></td>
          <td>${esc(a.category)}</td>
          <td><span class="badge">${esc(a.pipeline_stage)}</span></td>
          <td>${a.polycount && Number.isFinite(Number(a.polycount)) ? esc(Number(a.polycount).toLocaleString("fr-FR")) : "—"}</td>
          <td><span class="badge ${a.license === "UNVERIFIED" ? "red" : "green"}">${esc(a.license)}</span></td>
          <td><span class="badge ${a.forensic_passed ? "green" : "amber"}">${a.forensic_passed ? "✓ PASS" : "En attente"}</span></td>
        </tr>
      `).join("")}</tbody></table>`
    : `<p class="muted">Aucun asset enregistré pour le moment.</p>`;
}

function formatDurationWallClock(totalSeconds) {
  const sec = Math.max(0, Math.round(Number(totalSeconds || 0)));
  const days = Math.floor(sec / 86400);
  const hours = Math.floor((sec % 86400) / 3600);
  const mins = Math.floor((sec % 3600) / 60);
  const remSec = sec % 60;
  const parts = [];
  if (days > 0) parts.push(`${days}j`);
  if (hours > 0 || days > 0) parts.push(`${hours}h`);
  parts.push(`${String(mins).padStart(2, "0")}m`);
  parts.push(`${String(remSec).padStart(2, "0")}s`);
  return parts.join(" ");
}

function renderQcd(s) {
  const verEvo = (s.db && s.db.qcd_versions_evolution) || [];
  const qEl = document.getElementById("qcd-evo-quality-table");
  const tEl = document.getElementById("qcd-evo-tokens-table");
  const dEl = document.getElementById("qcd-evo-duration-table");

  const verLimitingIdMap = {};
  verEvo.forEach(v => {
    if (v.version && v.limiting_review_id) {
      verLimitingIdMap[v.version] = v.limiting_review_id;
    }
  });

  if (qEl && tEl && dEl) {
    if (!verEvo.length) {
      const emptyMsg = `<p class="muted">Aucune version tracée pour le moment.</p>`;
      qEl.innerHTML = emptyMsg;
      tEl.innerHTML = emptyMsg;
      dEl.innerHTML = emptyMsg;
    } else {
      const maxQual = 20.0;
      const maxTokens = Math.max(1, ...verEvo.map(v => Number(v.total_tokens || 0)));
      const maxDur = Math.max(1, ...verEvo.map(v => Number(v.wall_clock_seconds || 0)));

      // 1. Tableau d'Évolution de la Note de Qualité (10 dernières versions) + bouton rapport QA
      qEl.innerHTML = `
        <table>
          <thead>
            <tr>
              <th>Version Produit</th>
              <th>Note Qualité (/20 Facteur Limitant)</th>
              <th>Filtre Tech 20/20</th>
              <th>Évolution Δ vs Version Précédente</th>
              <th>Progression Interne du Cycle</th>
              <th>Statut Version</th>
            </tr>
          </thead>
          <tbody>
            ${verEvo.map((v, idx) => {
              const prev = idx > 0 ? verEvo[idx - 1] : null;
              const qVal = v.quality_score !== null && v.quality_score !== undefined ? Number(v.quality_score) : null;
              const qPct = qVal !== null ? Math.min(100, Math.round((qVal / maxQual) * 100)) : 0;
              const qRepBtn = renderQaReportButton(v.limiting_review_id, `Ouvrir le rapport QA limitant de ${v.version}`);
              let deltaHtml = '<span class="muted">Réf. initiale</span>';
              if (prev && prev.quality_score !== null && qVal !== null) {
                const diff = qVal - Number(prev.quality_score);
                const sign = diff >= 0 ? "+" : "";
                deltaHtml = `<span class="badge ${diff > 0 ? "green" : (diff < 0 ? "red" : "blue")}">${sign}${diff.toFixed(2)} pts</span>`;
              }
              const rowStyle = v.is_active ? 'style="background:rgba(56,189,248,0.07);"' : "";
              const statusBadge = v.status === "HOMOLOGUE"
                ? '<span class="badge green">🟢 HOMOLOGUÉE</span>'
                : (v.is_active
                    ? `<span class="badge blue">● EN COURS (${esc(v.active_phase)})</span>`
                    : `<span class="badge amber">${esc(v.status)}</span>`);
              return `
                <tr ${rowStyle}>
                  <td>
                    <code><strong>${esc(v.version)}</strong></code>
                    ${v.is_active ? ' <span class="badge blue">VERSION EN COURS</span>' : ""}
                  </td>
                  <td style="min-width:230px;">
                    ${qVal !== null
                      ? `<div style="display:flex;align-items:center;gap:6px;">
                           <span class="badge ${qVal >= 12.0 ? "green" : "red"}"><strong>${qVal.toFixed(2)} / 20.0</strong></span>${qRepBtn}
                           <div class="bar-track" style="flex:1;"><div class="bar-fill" style="width:${qPct}%;background:${qVal >= 12.0 ? "#10b981" : "#f43f5e"}"></div></div>
                         </div>`
                      : '<span class="muted">⏳ En attente 1er verdict QA</span>'}
                  </td>
                  <td>
                    <span class="badge ${v.tech_gate_passed ? "green" : "red"}">${v.tech_gate_passed ? "20/20 PASS" : "KO / En cours"}</span>
                  </td>
                  <td>${deltaHtml}</td>
                  <td style="font-size:0.78rem;">${esc(v.stages_progression)} <span class="muted">(${esc(v.vetos_count)} veto(s))</span></td>
                  <td>${statusBadge}</td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      `;

      // 2. Tableau d'Évolution du Coût en Tokens (3 paliers Gemini 4 : Carbon / Neon / Hydrogen)
      tEl.innerHTML = `
        <table>
          <thead>
            <tr>
              <th>Version Produit</th>
              <th>Coût Total en Tokens (Input + Output)</th>
              <th>★ Carbon (DRA)</th>
              <th>★ Neon (Pro)</th>
              <th>⚡ Hydrogen (Exécution)</th>
              <th>Appels Outils</th>
              <th>Évolution Δ Tokens</th>
            </tr>
          </thead>
          <tbody>
            ${verEvo.map((v, idx) => {
              const prev = idx > 0 ? verEvo[idx - 1] : null;
              const totTok = Number(v.total_tokens || 0);
              const carbTok = Number(v.carbon_tokens || 0);
              const proTok = Number(v.pro_neon_tokens || 0);
              const hydTok = Number(v.hydrogen_tokens || 0);
              const carbCalls = Number(v.carbon_calls || 0);
              const tokPct = Math.min(100, Math.round((totTok / maxTokens) * 100));
              let deltaTokHtml = '<span class="muted">Réf. initiale</span>';
              if (prev && Number(prev.total_tokens || 0) > 0) {
                const diff = totTok - Number(prev.total_tokens);
                const pctDiff = ((diff / Number(prev.total_tokens)) * 100).toFixed(1);
                const sign = diff >= 0 ? "+" : "";
                deltaTokHtml = `<span class="badge ${diff <= 0 ? "green" : "amber"}">${sign}${diff.toLocaleString("fr-FR")} (${sign}${pctDiff}%)</span>`;
              }
              const rowStyle = v.is_active ? 'style="background:rgba(56,189,248,0.07);"' : "";
              return `
                <tr ${rowStyle}>
                  <td>
                    <code><strong>${esc(v.version)}</strong></code>
                    ${v.is_active ? ' <span class="badge blue">● LIVE</span>' : ""}
                  </td>
                  <td style="min-width:220px;">
                    <div style="display:flex;align-items:center;gap:8px;">
                      <strong>${totTok.toLocaleString("fr-FR")} tok</strong>
                      <div class="bar-track" style="flex:1;"><div class="bar-fill" style="width:${tokPct}%;background:linear-gradient(90deg,#facc15,#c084fc,#38bdf8)"></div></div>
                    </div>
                  </td>
                  <td><span class="badge gold">★ ${carbTok.toLocaleString("fr-FR")} tok</span></td>
                  <td><span class="badge purple">★ ${proTok.toLocaleString("fr-FR")} tok</span></td>
                  <td><span class="badge cyan">⚡ ${hydTok.toLocaleString("fr-FR")} tok</span></td>
                  <td><code>${esc(carbCalls)} Carb</code> • <code>${esc(Number(v.pro_calls || 0))} Neon</code> • <code>${esc(Number(v.hydrogen_calls || 0))} Hyd</code> • <strong>${esc(Number(v.total_calls || 0))}</strong></td>
                  <td>${deltaTokHtml}</td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      `;

      // 3. Tableau d'Évolution du Temps Total de Sortie de Version
      dEl.innerHTML = `
        <table>
          <thead>
            <tr>
              <th>Version Produit</th>
              <th>Horodatage Lancement Cycle (Début UTC)</th>
              <th>Horodatage Validation / Dernière Phase (Fin ou Actuel UTC)</th>
              <th>Temps Total de Sortie (Horodatage Fin − Début)</th>
              <th>Évolution Δ Délai</th>
              <th>Phase &amp; Statut</th>
            </tr>
          </thead>
          <tbody>
            ${verEvo.map((v, idx) => {
              const prev = idx > 0 ? verEvo[idx - 1] : null;
              const sec = Number(v.wall_clock_seconds || 0);
              const durPct = Math.min(100, Math.round((sec / maxDur) * 100));
              let deltaDurHtml = '<span class="muted">Réf. initiale</span>';
              if (prev && Number(prev.wall_clock_seconds || 0) > 0) {
                const diffSec = sec - Number(prev.wall_clock_seconds);
                const sign = diffSec >= 0 ? "+" : "−";
                deltaDurHtml = `<span class="badge ${diffSec <= 0 ? "green" : "amber"}">${sign}${formatDurationWallClock(Math.abs(diffSec))}</span>`;
              }
              const rowStyle = v.is_active ? 'style="background:rgba(56,189,248,0.07);"' : "";
              return `
                <tr ${rowStyle}>
                  <td>
                    <code><strong>${esc(v.version)}</strong></code>
                    ${v.is_active ? ' <span class="badge blue">● EN COURS</span>' : ""}
                  </td>
                  <td><code>${esc(v.started_at_utc)}</code></td>
                  <td>
                    <code>${esc(v.ended_at_utc)}</code>
                    ${v.is_active ? '<div class="muted" style="font-size:0.73rem;">Réactualisé en direct &amp; à chaque changement de phase</div>' : ""}
                  </td>
                  <td style="min-width:220px;">
                    <div style="display:flex;align-items:center;gap:8px;">
                      <span class="badge ${v.status === "HOMOLOGUE" ? "green" : "blue"}"><strong>⏱️ ${esc(formatDurationWallClock(sec))}</strong></span>
                      <div class="bar-track" style="flex:1;"><div class="bar-fill" style="width:${durPct}%;background:#38bdf8"></div></div>
                    </div>
                    <div class="muted" style="font-size:0.73rem;margin-top:2px;">${Math.round(sec).toLocaleString("fr-FR")} s écoulées (Fin − Début)</div>
                  </td>
                  <td>${deltaDurHtml}</td>
                  <td>
                    <span class="badge ${v.status === "HOMOLOGUE" ? "green" : "blue"}">${esc(v.active_phase)}</span>
                  </td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      `;
    }
  }

    const orgEvo = (s.db && s.db.qcd_org_evolution) || [];
    const orgQEl = document.getElementById("qcd-org-quality-table");
    const orgTEl = document.getElementById("qcd-org-tokens-table");
    const orgDEl = document.getElementById("qcd-org-duration-table");
    if (orgQEl && orgTEl && orgDEl) {
      if (!orgEvo.length) {
        const emptyOrg = `<p class="muted">Aucune version d'organisation DRA enregistrée.</p>`;
        orgQEl.innerHTML = emptyOrg;
        orgTEl.innerHTML = emptyOrg;
        orgDEl.innerHTML = emptyOrg;
      } else {
        const maxOrgTok = Math.max(1, ...orgEvo.map(o => Number(o.io_tokens || 0)));
        const maxOrgDur = Math.max(1, ...orgEvo.map(o => Number(o.wall_clock_seconds || 0)));

        // 1. Qualité Studio DRA
        orgQEl.innerHTML = `
          <table>
            <thead>
              <tr>
                <th>Version Studio</th>
                <th>Certification <code>verify_studio_v2.py</code></th>
                <th>Évolutions &amp; Tâches DRA Promues</th>
                <th>Fichiers &amp; Snapshot Rollback</th>
                <th>Impact &amp; Contexte Réel</th>
              </tr>
            </thead>
            <tbody>
              ${orgEvo.map(o => {
                const rowStyle = o.is_active ? 'style="background:rgba(192,132,252,0.08);"' : "";
                let certBadge = `<span class="badge">${esc(o.certification_status)}</span>`;
                if (o.certification_status === "CERTIFIED_PASS") {
                  const pctTxt = o.certification_rate_pct !== null && o.certification_rate_pct !== undefined ? `${Number(o.certification_rate_pct).toFixed(0)}% ` : "";
                  certBadge = `<span class="badge green">🟢 PASS ${esc(pctTxt)}(certifié à froid)</span>`;
                } else if (o.certification_status === "SOCLE_INITIAL") {
                  certBadge = `<span class="badge blue">🏛️ SOCLE INITIAL</span>`;
                }
                const filesTxt = o.files_applied !== null && o.files_applied !== undefined ? `${o.files_applied} fichier(s) appliqué(s)` : "Socle initial";
                const snapTxt = o.rollback_snapshot ? `<code>${esc(o.rollback_snapshot)}</code>` : "—";
                return `
                  <tr ${rowStyle}>
                    <td>
                      <code><strong>${esc(formatStudioVersion(o.org_version))}</strong></code>
                      ${o.is_active ? ' <span class="badge purple">STUDIO ACTIF</span>' : ""}
                    </td>
                    <td>${certBadge}</td>
                    <td><strong>${esc(o.evolutions_count)}</strong> évolution(s) DRA • <strong>${esc(o.dra_pag_done_count)}</strong> tâche(s) PAG DRA</td>
                    <td style="font-size:0.78rem;">${esc(filesTxt)}<div class="muted">${snapTxt}</div></td>
                    <td class="muted" style="font-size:0.78rem;">${esc(o.reason)}</td>
                  </tr>
                `;
              }).join("")}
            </tbody>
          </table>
        `;

        // 2. Coût Studio DRA
        orgTEl.innerHTML = `
          <table>
            <thead>
              <tr>
                <th>Version Studio</th>
                <th>Tokens I/O Réels (Input + Output)</th>
                <th>Cache Read</th>
                <th>Appels Outils DRA (Carbon / Neon / Hydrogen)</th>
                <th>Modèle(s) Constaté(s) &amp; Source</th>
                <th>Évolution Δ Tokens</th>
              </tr>
            </thead>
            <tbody>
              ${orgEvo.map((o, idx) => {
                const prev = idx > 0 ? orgEvo[idx - 1] : null;
                const ioTok = Number(o.io_tokens || 0);
                const cacheTok = Number(o.cache_read_tokens || 0);
                const tokPct = Math.min(100, Math.round((ioTok / maxOrgTok) * 100));
                const rowStyle = o.is_active ? 'style="background:rgba(192,132,252,0.08);"' : "";
                let deltaHtml = `<span class="muted">${o.token_source === "pre_telemetry_baseline" ? "Socle pré-hook" : "Réf. initiale"}</span>`;
                if (prev && Number(prev.io_tokens || 0) > 0 && ioTok > 0) {
                  const diff = ioTok - Number(prev.io_tokens);
                  const pctDiff = ((diff / Number(prev.io_tokens)) * 100).toFixed(1);
                  const sign = diff >= 0 ? "+" : "";
                  deltaHtml = `<span class="badge ${diff <= 0 ? "green" : "amber"}">${sign}${diff.toLocaleString("fr-FR")} (${sign}${pctDiff}%)</span>`;
                }
                const inOutDetail = o.input_tokens !== null && o.output_tokens !== null
                  ? `${Number(o.input_tokens).toLocaleString("fr-FR")} in + ${Number(o.output_tokens).toLocaleString("fr-FR")} out`
                  : "";
                const modelsTxt = (o.models_used && o.models_used.length) ? o.models_used.join(", ") : "—";
                return `
                  <tr ${rowStyle}>
                    <td>
                      <code><strong>${esc(formatStudioVersion(o.org_version))}</strong></code>
                      ${o.is_active ? ' <span class="badge purple">ACTIF</span>' : ""}
                    </td>
                    <td style="min-width:220px;">
                      ${o.token_source === "pre_telemetry_baseline"
                        ? '<span class="muted">0 tok (socle initial pré-télémétrie)</span>'
                        : `<div style="display:flex;align-items:center;gap:8px;">
                             <strong>${ioTok.toLocaleString("fr-FR")} tok</strong>
                             <div class="bar-track" style="flex:1;"><div class="bar-fill" style="width:${tokPct}%;background:linear-gradient(90deg,#facc15,#c084fc)"></div></div>
                           </div>
                           ${inOutDetail ? `<div class="muted" style="font-size:0.73rem;margin-top:2px;">${esc(inOutDetail)}</div>` : ""}`}
                    </td>
                    <td>${cacheTok > 0 ? `<span class="badge cyan">${cacheTok.toLocaleString("fr-FR")} tok</span>` : '<span class="muted">—</span>'}</td>
                    <td><code>${esc(o.carbon_calls)} Carb</code> • <code>${esc(o.pro_calls)} Neon</code> • <code>${esc(o.hydrogen_calls)} Hyd</code> • <strong>${esc(o.total_calls)}</strong></td>
                    <td style="font-size:0.78rem;"><code>${esc(modelsTxt)}</code><div class="muted">${esc(o.token_source)}</div></td>
                    <td>${deltaHtml}</td>
                  </tr>
                `;
              }).join("")}
            </tbody>
          </table>
        `;

        // 3. Délai Wall-Clock Studio DRA
        orgDEl.innerHTML = `
          <table>
            <thead>
              <tr>
                <th>Version Studio</th>
                <th>Début Cycle DRA (UTC)</th>
                <th>Promotion à Froid (UTC)</th>
                <th>Délai Wall-Clock Total (Fin − Début)</th>
                <th>Exécution Agent DRA</th>
                <th>Évolution Δ Délai</th>
              </tr>
            </thead>
            <tbody>
              ${orgEvo.map((o, idx) => {
                const prev = idx > 0 ? orgEvo[idx - 1] : null;
                const sec = Number(o.wall_clock_seconds || 0);
                const execSec = Number(o.dra_exec_seconds || 0);
                const durPct = Math.min(100, Math.round((sec / maxOrgDur) * 100));
                const rowStyle = o.is_active ? 'style="background:rgba(192,132,252,0.08);"' : "";
                let deltaDur = `<span class="muted">${idx === 0 ? "Socle initial" : "Réf. initiale"}</span>`;
                if (prev && Number(prev.wall_clock_seconds || 0) > 0 && sec > 0) {
                  const diffSec = sec - Number(prev.wall_clock_seconds);
                  const sign = diffSec >= 0 ? "+" : "−";
                  deltaDur = `<span class="badge ${diffSec <= 0 ? "green" : "amber"}">${sign}${formatDurationWallClock(Math.abs(diffSec))}</span>`;
                }
                return `
                  <tr ${rowStyle}>
                    <td>
                      <code><strong>${esc(formatStudioVersion(o.org_version))}</strong></code>
                      ${o.is_active ? ' <span class="badge purple">ACTIF</span>' : ""}
                    </td>
                    <td><code>${esc(o.started_at_utc)}</code></td>
                    <td><code>${esc(o.ended_at_utc)}</code></td>
                    <td style="min-width:210px;">
                      <div style="display:flex;align-items:center;gap:8px;">
                        <span class="badge purple"><strong>⏱️ ${esc(formatDurationWallClock(sec))}</strong></span>
                        <div class="bar-track" style="flex:1;"><div class="bar-fill" style="width:${durPct}%;background:#c084fc"></div></div>
                      </div>
                      <div class="muted" style="font-size:0.73rem;margin-top:2px;">${Math.round(sec).toLocaleString("fr-FR")} s (Fin − Début)</div>
                    </td>
                    <td>${execSec > 0 ? `<code>${esc(formatDurationWallClock(execSec))}</code>` : '<span class="muted">—</span>'}</td>
                    <td>${deltaDur}</td>
                  </tr>
                `;
              }).join("")}
            </tbody>
          </table>
        `;
      }
    }

  const tel = s.db.telemetry_summary || { total_calls: 0, by_tool: [], by_model: [], recent: [] };
  const maxTool = Math.max(1, ...tel.by_tool.map(x => x.count));
  document.getElementById("chart-tools").innerHTML = tel.by_tool.length
    ? tel.by_tool.map(t => `
        <div class="bar-row">
          <code>${esc(t.tool_name)}</code>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.round((t.count / maxTool) * 100)}%"></div></div>
          <span><strong>${esc(Number(t.count || 0))}</strong> ${t.errors ? `<small style="color:#f43f5e">(${esc(Number(t.errors))} err)</small>` : ""}</span>
        </div>
      `).join("")
    : `<p class="muted">Aucun événement outil encore capturé.</p>`;

  const maxMod = Math.max(1, ...tel.by_model.map(x => x.count));
  document.getElementById("chart-models").innerHTML = tel.by_model.length
    ? tel.by_model.map(m => `
        <div class="bar-row">
          <span>${esc(m.model_name)}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.round((m.count / maxMod) * 100)}%;background:linear-gradient(90deg,#facc15,#c084fc,#38bdf8)"></div></div>
          <span><strong>${esc(Number(m.count || 0))}</strong></span>
        </div>
      `).join("")
    : `<p class="muted">En attente des premières invocations Gemini.</p>`;

  const audits = s.db.qcd_audits || [];
  document.getElementById("qcd-audits-table").innerHTML = audits.length
    ? `<table><thead><tr><th>Version</th><th>Qualité /20</th><th>Filtre Tech</th><th>Vetos</th><th>Appels Neon/Hydrogen</th><th>Statut</th><th>Recommandations</th></tr></thead><tbody>${audits.map(a => `
        <tr>
          <td><code>${esc(a.version)}</code></td>
          <td><strong>${Number(a.quality_score).toFixed(2)}</strong>${renderQaReportButton(verLimitingIdMap[a.version], `Ouvrir le rapport QA de ${a.version}`)}</td>
          <td><span class="badge ${a.tech_gate_passed ? "green" : "red"}">${a.tech_gate_passed ? "20/20 PASS" : "KO"}</span></td>
          <td>${esc(Number(a.veto_count || 0))}</td>
          <td>${esc(Number(a.pro_calls || 0))} Neon / ${esc(Number(a.flash_calls || 0))} Hydrogen</td>
          <td><span class="badge ${a.status === "HOMOLOGUE" ? "green" : ""}">${esc(a.status)}</span></td>
          <td>${esc(a.recommendations)}</td>
        </tr>
      `).join("")}</tbody></table>`
    : `<p class="muted">Aucun audit QCD de fin de cycle encore consigné.</p>`;

  document.getElementById("telemetry-recent-table").innerHTML = tel.recent.length
    ? `<table><thead><tr><th>Horodatage UTC</th><th>Modèle</th><th>Outil</th><th>Statut</th></tr></thead><tbody>${tel.recent.map(r => `
        <tr><td>${esc(r.timestamp_utc)}</td><td>${esc(r.model_name)}</td><td><code>${esc(r.tool_name)}</code></td><td><span class="badge ${r.status === "OK" ? "green" : "red"}">${esc(r.status)}</span></td></tr>
      `).join("")}</tbody></table>`
    : `<p class="muted">Flux télémétrie prêt.</p>`;
}

function renderGovernance(s) {
  const tasks = (s.db.pag_tasks || []).filter(t => PAG_FILTER === "ALL" || t.status === PAG_FILTER);
  document.getElementById("pag-table").innerHTML = `
    <table>
      <thead><tr><th>Réf</th><th>Version</th><th>Priorité</th><th>Titre &amp; Spécification</th><th>Responsable</th><th>Statut</th></tr></thead>
      <tbody>
        ${tasks.map(t => `
          <tr>
            <td><code>${esc(t.ref)}</code></td>
            <td><code>${esc(t.target_version)}</code></td>
            <td><span class="badge ${t.priority === "CRITICAL" || t.priority === "NOW" ? "red" : "amber"}">${esc(t.priority)}</span></td>
            <td><strong>${esc(t.title)}</strong><div class="muted">${esc(t.description)}</div></td>
            <td><code>${esc(t.owner_agent)}</code></td>
            <td><span class="badge ${t.status === "DONE" ? "green" : (t.status === "IN_PROGRESS" ? "blue" : "amber")}">${esc(t.status)}</span></td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  document.getElementById("rules-list").innerHTML = s.rules.map(r => `
    <div style="margin-bottom:10px;">
      <div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:4px;">
        <span><code>${esc(r.file_path)}</code> <span class="muted">(${esc(r.scope)})</span></span>
        <span class="badge ${r.compliant ? "green" : "red"}">${(r.bytes / 1024).toFixed(1)} KB / 24 KB (${r.pct_budget}%)</span>
      </div>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, r.pct_budget)}%;background:${r.compliant ? "#10b981" : "#f43f5e"}"></div></div>
    </div>
  `).join("");

  document.getElementById("hooks-list").innerHTML = `
    <table>
      <thead><tr><th>Hook</th><th>Événement</th><th>Matcher</th><th>Commande</th></tr></thead>
      <tbody>
        ${s.hooks.map(h => `
          <tr>
            <td><strong>${esc(h.name)}</strong></td>
            <td><span class="badge amber">${esc(h.event)}</span></td>
            <td><code>${esc(h.matcher)}</code></td>
            <td><code>${esc(h.command)}</code></td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  document.getElementById("mcp-list").innerHTML = `
    ${s.plugins.map(p => `<div style="margin-bottom:10px;"><span class="badge purple">${esc(p.displayName)} v${esc(p.version)}</span><div class="muted" style="margin-top:4px;">${esc(p.description)}</div></div>`).join("")}
    <table>
      <thead><tr><th>Outil MCP</th><th>Rôle Déterministe</th></tr></thead>
      <tbody>
        ${s.mcp_tools.map(m => `<tr><td><code>${esc(m.name)}</code></td><td class="muted">${esc(m.description)}</td></tr>`).join("")}
      </tbody>
    </table>
  `;

  document.getElementById("skills-grid").innerHTML = s.skills.map(sk => `
    <div class="skill-card">
      <h4>📚 ${esc(sk.name)}</h4>
      <p>${esc(sk.description)}</p>
      <div style="margin-top:8px;font-size:0.72rem;color:#64748b;"><code>${esc(sk.file_path)}</code> • ${(sk.bytes / 1024).toFixed(1)} KB</div>
    </div>
  `).join("");
}

function renderAll(s) {
  SNAPSHOT = s;
  renderTopbar(s);
  renderKpis(s);
  renderArchSvg(s);
  renderPolesGrid(s);
  if (SELECTED_AGENT) renderInspector(s, SELECTED_AGENT);
  renderFlows(s);
  renderQa(s);
  renderVeilleAndAssets(s);
  renderQcd(s);
  renderGovernance(s);
  document.getElementById("footer-meta").textContent =
    `Introspection Live : ${s.generated_at_utc} • Racine : ${s.studio_root}`;
}

async function refreshSnapshot({ silent = false } = {}) {
  if (IS_REFRESHING) return;
  IS_REFRESHING = true;
  try {
    const s = await fetchSnapshot();
    const digest = computeSnapshotDigest(s);
    const prevX = window.scrollX || 0;
    const prevY = window.scrollY || 0;

    if (silent && digest === LAST_SNAPSHOT_DIGEST) {
      renderTopbar(s);
      const footerEl = document.getElementById("footer-meta");
      if (footerEl) {
        footerEl.textContent = `Introspection Live : ${s.generated_at_utc} • Racine : ${s.studio_root}`;
      }
      return;
    }

    LAST_SNAPSHOT_DIGEST = digest;
    const prevHeight = document.body.scrollHeight;
    document.body.style.minHeight = `${prevHeight}px`;
    renderAll(s);
    window.scrollTo(prevX, prevY);
    requestAnimationFrame(() => {
      window.scrollTo(prevX, prevY);
      document.body.style.minHeight = "";
    });
  } catch (err) {
    if (!silent) console.error("[Cockpit] Refresh failed:", err);
  } finally {
    IS_REFRESHING = false;
  }
}

function startLivePolling() {
  if (LIVE_POLL_TIMER) clearInterval(LIVE_POLL_TIMER);
  LIVE_POLL_TIMER = setInterval(() => {
    refreshSnapshot({ silent: true });
  }, LIVE_POLL_INTERVAL_MS);
}

async function boot() {
  const saved = loadState();
  if (saved.modelFilter) MODEL_FILTER = saved.modelFilter;
  if (saved.poleFilter !== undefined) POLE_FILTER = saved.poleFilter;
  if (saved.pagFilter) PAG_FILTER = saved.pagFilter;
  if (saved.qaStageFilter) QA_STAGE_FILTER = saved.qaStageFilter;
  if (saved.selectedAgent) SELECTED_AGENT = saved.selectedAgent;
  const searchEl = document.getElementById("agent-search");
  if (searchEl && typeof saved.searchQuery === "string") {
    searchEl.value = saved.searchQuery;
  }
  syncFilterUI();

  const s = await fetchSnapshot();
  LAST_SNAPSHOT_DIGEST = computeSnapshotDigest(s);
  renderAll(s);
  if (!SELECTED_AGENT && s.agents.length) {
    SELECTED_AGENT = s.agents[0].name;
    renderPolesGrid(s);
    renderInspector(s, SELECTED_AGENT);
  }

  const rawHash = window.location.hash;
  const fromHash = resolveTargetFromHash(rawHash);
  const targetTab = fromHash.tab || (VALID_TABS.includes(saved.tab) ? saved.tab : "org");
  const targetAnchor = fromHash.anchorId || (rawHash ? null : (saved.anchor && saved.anchor !== targetTab ? saved.anchor : null));

  activateTab(targetTab, {
    anchorId: targetAnchor || targetTab,
    updateHash: true,
    persist: false,
  });

  const sameTabAsSaved = saved.tab === targetTab;
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      if (fromHash.anchorId && (!saved.hash || saved.hash !== rawHash)) {
        const el = document.getElementById(fromHash.anchorId);
        if (el) el.scrollIntoView({ behavior: "instant", block: "start" });
      } else if (sameTabAsSaved && typeof saved.scrollY === "number") {
        window.scrollTo(0, saved.scrollY);
      } else if (targetAnchor) {
        const el = document.getElementById(targetAnchor);
        if (el) el.scrollIntoView({ behavior: "instant", block: "start" });
      } else {
        window.scrollTo(0, 0);
      }
      saveState();
    });
  });

  startLivePolling();
}

document.querySelectorAll("#main-tabs .tab").forEach(btn => {
  btn.addEventListener("click", () => {
    activateTab(btn.dataset.tab, { anchorId: btn.dataset.tab, updateHash: true, persist: false });
    window.scrollTo(0, 0);
    saveState({ scrollY: 0 });
  });
});

document.addEventListener("click", e => {
  const link = e.target.closest("a.anchor-link");
  if (!link) return;
  const href = link.getAttribute("href") || "";
  if (!href.startsWith("#")) return;
  e.preventDefault();
  const id = href.slice(1);
  const resolved = resolveTargetFromHash(href);
  const tab = resolved.tab || ACTIVE_TAB;
  activateTab(tab, { anchorId: id, updateHash: true, persist: false });
  const targetEl = document.getElementById(id);
  if (targetEl) {
    targetEl.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  setTimeout(() => saveState(), 250);
});

window.addEventListener("hashchange", () => {
  const resolved = resolveTargetFromHash(window.location.hash);
  if (resolved.tab) {
    activateTab(resolved.tab, { anchorId: resolved.anchorId || resolved.tab, updateHash: false, persist: false });
  }
  if (resolved.anchorId) {
    const el = document.getElementById(resolved.anchorId);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  saveState();
});

window.addEventListener("scroll", () => {
  if (SCROLL_SAVE_TIMER) clearTimeout(SCROLL_SAVE_TIMER);
  SCROLL_SAVE_TIMER = setTimeout(() => saveState(), 100);
}, { passive: true });

window.addEventListener("beforeunload", () => saveState());

document.getElementById("agent-search").addEventListener("input", () => {
  if (SNAPSHOT) {
    renderPolesGrid(SNAPSHOT);
    saveState();
  }
});

document.querySelectorAll("#model-filters .pill").forEach(p => {
  p.addEventListener("click", () => {
    document.querySelectorAll("#model-filters .pill").forEach(x => x.classList.remove("active"));
    p.classList.add("active");
    MODEL_FILTER = p.dataset.model;
    if (SNAPSHOT) renderPolesGrid(SNAPSHOT);
    saveState();
  });
});

document.querySelectorAll("#pag-filters .pill").forEach(p => {
  p.addEventListener("click", () => {
    document.querySelectorAll("#pag-filters .pill").forEach(x => x.classList.remove("active"));
    p.classList.add("active");
    PAG_FILTER = p.dataset.status;
    if (SNAPSHOT) renderGovernance(SNAPSHOT);
    saveState();
  });
});

document.getElementById("btn-refresh").addEventListener("click", () => refreshSnapshot({ silent: false }));
boot();
