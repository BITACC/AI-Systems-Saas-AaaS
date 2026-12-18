"""
Executive SaaS UI/UX template for SPG Multi-Business AI Growth OS.
- Sidebar navigation + Mobile responsive drawer
- Dark / Light theme toggle (saved in localStorage)
- Visual SVG/CSS analytics charts on Overview
- Live search, filter, column sort & 1-click CSV export on every table (up to 1,000 rows)
- Always-available Slide-Over AI Voice & Chat Drawer
- Admin-only Collaborator Manager (append + 1-click remove) & Connectors Guide
"""
from __future__ import annotations
import html

LOGIN_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign In — AI Business Growth OS</title>
<style>
*{box-sizing:border-box}
body{font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:radial-gradient(circle at 20% 20%,#16263d 0%,#090f19 60%);color:#e6eef8;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;padding:20px}
.box{background:rgba(17,28,45,.92);backdrop-filter:blur(16px);border:1px solid #223652;border-radius:16px;padding:36px 32px;width:100%;max-width:380px;box-shadow:0 24px 60px rgba(0,0,0,.5)}
.brand{display:flex;align-items:center;gap:10px;margin-bottom:20px}
.dot{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#2dd4bf,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:800;color:#06101b;font-size:15px}
h2{margin:0;font-size:19px;font-weight:700;color:#fff}
.sub{margin:4px 0 22px;color:#8da4c2;font-size:13px;line-height:1.45}
label{display:block;font-size:12px;font-weight:600;color:#9fb6d4;margin-bottom:6px}
input{width:100%;background:#0a1220;color:#fff;border:1px solid #2b4263;padding:11px 14px;border-radius:10px;font-size:14px;margin-bottom:16px;outline:none;transition:border-color .15s}
input:focus{border-color:#2dd4bf}
button{width:100%;background:linear-gradient(135deg,#0ea5e9,#2563eb);color:#fff;border:0;padding:11px;border-radius:10px;font-size:14px;font-weight:600;cursor:pointer;transition:opacity .15s}
button:hover{opacity:.92}
.foot{margin-top:16px;font-size:11.5px;color:#647c99;text-align:center}
</style></head>
<body>
<form class="box" method="post" action="/login">
  <div class="brand"><div class="dot">AI</div><div><h2>Business Growth OS</h2></div></div>
  <p class="sub">Sign in with your Admin or Collaborator access password.</p>
  <input type="hidden" name="next_url" value="__NEXT_URL__">
  <label for="pwd">Access Password</label>
  <input id="pwd" type="password" name="password" placeholder="Enter password" autofocus required>
  <button type="submit">Unlock Workspace</button>
  <div class="foot">Protected by Role-Based Access Control (Admin &amp; Collaborator)</div>
</form>
</body></html>"""


DASHBOARD_HTML = """<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__BIZ_NAME__ — AI Business Growth OS</title>
<style>
:root{
  --bg:#0b0d11; --bg-elev:#111318; --card:#151820; --card-hover:#1b1f27;
  --border:#232834; --text:#f3f4f6; --muted:#8e98a8; --accent:#6366f1;
  --accent-2:#34d399; --btn-bg:#4f46e5; --btn-hover:#6366f1;
  --ok-bg:#06281e; --ok-fg:#34d399; --err-bg:#2f0e16; --err-fg:#fb7185;
  --warn-bg:#2c1d07; --warn-fg:#fbbf24; --shadow:0 4px 20px rgba(0,0,0,.28);
}
[data-theme="light"]{
  --bg:#f8f9fb; --bg-elev:#ffffff; --card:#ffffff; --card-hover:#f1f3f7;
  --border:#e4e7ec; --text:#111318; --muted:#667085; --accent:#4f46e5;
  --accent-2:#059669; --btn-bg:#4f46e5; --btn-hover:#4338ca;
  --ok-bg:#ecfdf5; --ok-fg:#059669; --err-bg:#fff1f2; --err-fg:#e11d48;
  --warn-bg:#fffbeb; --warn-fg:#d97706; --shadow:0 2px 10px rgba(17,19,24,.05);
}
*{box-sizing:border-box}
body{margin:0;font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:var(--bg);color:var(--text);display:flex;min-height:100vh;font-size:13.5px}
a{color:var(--accent-2);text-decoration:none} a:hover{text-decoration:underline}

/* Sidebar */
.sidebar{width:252px;flex-shrink:0;background:var(--bg-elev);border-right:1px solid var(--border);display:flex;flex-direction:column;position:sticky;top:0;height:100vh;z-index:30;transition:transform .2s}
.sb-head{padding:18px 16px 14px;border-bottom:1px solid var(--border)}
.sb-brand{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.sb-logo{width:32px;height:32px;border-radius:9px;background:linear-gradient(135deg,#2dd4bf,#2563eb);display:flex;align-items:center;justify-content:center;font-weight:800;color:#06101b;font-size:13px;flex-shrink:0}
.sb-title{font-weight:700;font-size:14.5px;line-height:1.2}
.sb-role{display:inline-block;margin-top:3px;font-size:10px;font-weight:700;letter-spacing:.06em;padding:2px 7px;border-radius:999px;background:var(--ok-bg);color:var(--ok-fg)}
.sb-role.collab{background:#1e3a5f;color:#93c5fd}
.biz-select{width:100%;background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:7px 10px;font-size:12.5px;font-weight:600;cursor:pointer;outline:none}
.sb-nav{flex:1;overflow-y:auto;padding:12px 10px}
.nav-group{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);padding:12px 10px 5px}
.nav-item{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 11px;border-radius:8px;color:var(--muted);cursor:pointer;font-weight:500;margin-bottom:2px;transition:background .12s,color .12s}
.nav-item:hover{background:var(--card-hover);color:var(--text)}
.nav-item.active{background:rgba(45,212,191,.13);color:var(--accent);font-weight:600}
.nav-cnt{font-size:11px;padding:1px 7px;border-radius:999px;background:var(--card);color:var(--muted);border:1px solid var(--border)}
.sb-foot{padding:12px;border-top:1px solid var(--border);display:flex;gap:8px}
.sb-foot button,.sb-foot a{flex:1;text-align:center;padding:7px 8px;border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--text);font-size:12px;font-weight:600;cursor:pointer}
.sb-foot button:hover,.sb-foot a:hover{background:var(--card-hover);text-decoration:none}

/* Main */
.main{flex:1;min-width:0;display:flex;flex-direction:column}
.topbar{position:sticky;top:0;z-index:20;background:var(--bg-elev);border-bottom:1px solid var(--border);padding:14px 24px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.tb-left{display:flex;align-items:center;gap:12px}
.menu-btn{display:none;background:var(--card);border:1px solid var(--border);color:var(--text);padding:7px 10px;border-radius:8px;cursor:pointer;font-size:15px}
.tb-left h1{margin:0;font-size:18px;font-weight:700}
.tb-sub{font-size:12px;color:var(--muted);margin-top:2px}
.tb-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.btn{background:var(--btn-bg);color:#fff;border:0;padding:8px 14px;border-radius:8px;font-size:12.5px;font-weight:600;cursor:pointer;display:inline-flex;align-items:center;gap:6px;transition:background .15s}
.btn:hover{background:var(--btn-hover)}
.btn-ghost{background:var(--card);color:var(--text);border:1px solid var(--border)}
.btn-ghost:hover{background:var(--card-hover)}
.btn-teal{background:linear-gradient(135deg,#0d9488,#0284c7)}
.btn-teal:hover{opacity:.92}

.content{padding:22px 24px 40px;max-width:1440px;width:100%}
#toast{display:none;margin-bottom:14px;padding:10px 14px;border-radius:10px;background:var(--ok-bg);color:var(--ok-fg);border:1px solid rgba(45,212,191,.3);font-size:13px;font-weight:500}

/* KPI Grid */
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px;margin-bottom:22px}
.kpi{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:14px 16px;cursor:pointer;transition:transform .15s,border-color .15s,box-shadow .15s}
.kpi:hover{transform:translateY(-2px);border-color:var(--accent);box-shadow:var(--shadow)}
.kpi-lbl{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
.kpi-val{font-size:26px;font-weight:700;font-family:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,monospace;font-variant-numeric:tabular-nums;color:var(--text);margin-top:6px;line-height:1}
.usage-pill{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:11.5px;padding:6px 10px;border-radius:8px;background:var(--card);border:1px solid var(--border);color:var(--muted)}
.prop-card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:16px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap}
.prop-meta{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:11px;color:var(--muted);margin-top:4px}
.kpi-hint{font-size:11px;color:var(--muted);margin-top:6px}

/* Charts */
.chart-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin-bottom:22px}
.panel-card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px;box-shadow:var(--shadow)}
.panel-card h3{margin:0 0 14px;font-size:14.5px;font-weight:700;display:flex;justify-content:space-between;align-items:center}
.bar-row{margin-bottom:10px}
.bar-meta{display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px}
.bar-track{height:8px;border-radius:999px;background:var(--bg);overflow:hidden;border:1px solid var(--border)}
.bar-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,var(--accent),var(--accent-2))}

/* Toolbar & Tables */
.toolbar{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:14px}
.tb-filters{display:flex;gap:8px;align-items:center;flex-wrap:wrap;flex:1}
.search-inp{background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:13px;min-width:240px;flex:1;max-width:420px;outline:none}
.search-inp:focus{border-color:var(--accent)}
select.flt,input.fld{background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:8px;padding:8px 10px;font-size:12.5px;outline:none}
select.flt:focus,input.fld:focus{border-color:var(--accent)}
.tbl-wrap{background:var(--card);border:1px solid var(--border);border-radius:12px;overflow:auto;max-height:70vh;box-shadow:var(--shadow)}
table{width:100%;border-collapse:collapse;font-size:12.5px}
thead th{position:sticky;top:0;z-index:2;background:var(--bg-elev);color:var(--muted);font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;padding:11px 12px;border-bottom:1px solid var(--border);text-align:left;cursor:pointer;white-space:nowrap;user-select:none}
thead th:hover{color:var(--accent)}
tbody td{padding:10px 12px;border-bottom:1px solid var(--border);vertical-align:top;max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
tbody tr:hover{background:var(--card-hover)}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:600;background:rgba(56,189,248,.14);color:var(--accent-2)}
.pill.ok{background:var(--ok-bg);color:var(--ok-fg)}
.pill.warn{background:var(--warn-bg);color:var(--warn-fg)}
.pill.err{background:var(--err-bg);color:var(--err-fg)}

/* AI Slide-over Drawer */
.drawer-backdrop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:50}
.drawer-backdrop.open{display:block}
.drawer{position:fixed;top:0;right:0;width:440px;max-width:100vw;height:100vh;background:var(--bg-elev);border-left:1px solid var(--border);z-index:60;display:flex;flex-direction:column;transform:translateX(100%);transition:transform .22s ease;box-shadow:-16px 0 40px rgba(0,0,0,.45)}
.drawer.open{transform:translateX(0)}
.dr-head{padding:16px 18px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center}
.dr-chips{padding:10px 16px;display:flex;gap:6px;flex-wrap:wrap;border-bottom:1px solid var(--border)}
.chip{font-size:11.5px;padding:5px 10px;border-radius:999px;background:var(--card);border:1px solid var(--border);color:var(--muted);cursor:pointer}
.chip:hover{border-color:var(--accent);color:var(--text)}
.dr-log{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.msg-u{align-self:flex-end;background:var(--btn-bg);color:#fff;padding:9px 13px;border-radius:12px 12px 2px 12px;max-width:85%;line-height:1.45}
.msg-a{align-self:flex-start;background:var(--card);border:1px solid var(--border);color:var(--text);padding:10px 13px;border-radius:12px 12px 12px 2px;max-width:90%;line-height:1.5;white-space:pre-wrap}
.dr-foot{padding:12px 16px;border-top:1px solid var(--border);display:flex;flex-direction:column;gap:8px}
.dr-row{display:flex;gap:8px}
.mic-btn.listening{background:#dc2626;animation:pulse 1s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.6}}

/* Detail Modal */
.modal-bg{display:none;position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:70;align-items:center;justify-content:center;padding:20px}
.modal-bg.open{display:flex}
.modal-box{background:var(--bg-elev);border:1px solid var(--border);border-radius:14px;width:100%;max-width:640px;max-height:82vh;overflow-y:auto;padding:22px;box-shadow:0 24px 60px rgba(0,0,0,.5)}
.kv-row{display:grid;grid-template-columns:150px 1fr;gap:10px;padding:8px 0;border-bottom:1px solid var(--border);font-size:13px}
.kv-k{color:var(--muted);font-weight:600;text-transform:uppercase;font-size:11px;letter-spacing:.04em}
.kv-v{word-break:break-word;white-space:pre-wrap}

/* Guide Grid */
.guide-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin:16px 0 20px}
.guide-card{background:var(--bg-elev);border:1px solid var(--border);border-radius:10px;padding:14px 16px;line-height:1.6}
code{background:rgba(148,163,184,.16);padding:1px 5px;border-radius:5px;font-size:12px}

@media(max-width:900px){
  .sidebar{position:fixed;left:0;top:0;transform:translateX(-100%)}
  .sidebar.open{transform:translateX(0)}
  .menu-btn{display:inline-flex}
  .topbar{padding:12px 16px}
  .content{padding:16px}
}
</style>
</head>
<body>

<aside class="sidebar" id="sidebar">
  <div class="sb-head">
    <div class="sb-brand">
      <div class="sb-logo">AI</div>
      <div>
        <div class="sb-title">Growth OS</div>
        <span class="sb-role __ROLE_CLASS__">__ROLE_UPPER__</span>
      </div>
    </div>
    <form method="get">
      <select class="biz-select" name="business" onchange="this.form.submit()">__BIZ_OPTIONS__</select>
    </form>
  </div>
  <nav class="sb-nav" id="sbNav">
    <div class="nav-group">Executive &amp; AaaS</div>
    <div class="nav-item active" data-tab="overview" onclick="openSection('overview',this)"><span>Overview &amp; Analytics</span></div>
    <div class="nav-item" data-tab="approvals" onclick="openSection('approvals',this)"><span>Approval Inbox</span><span class="nav-cnt" id="cnt_agent_proposals">-</span></div>

    <div class="nav-group">Pipeline &amp; Revenue</div>
    <div class="nav-item" data-tab="prospects" onclick="openSection('prospects',this)"><span>CRM / Prospects</span><span class="nav-cnt" id="cnt_prospects">-</span></div>
    <div class="nav-item" data-tab="interactions" onclick="openSection('interactions',this)"><span>Interactions</span><span class="nav-cnt" id="cnt_interactions">-</span></div>
    <div class="nav-item" data-tab="proposals_quotes" onclick="openSection('proposals_quotes',this)"><span>Quotes &amp; Deals</span><span class="nav-cnt" id="cnt_proposals_quotes">-</span></div>
    __ADMIN_PIPELINE_NAV__

    <div class="nav-group">Growth &amp; Demand</div>
    <div class="nav-item" data-tab="seo_audits" onclick="openSection('seo_audits',this)"><span>SEO &amp; GEO Audits</span><span class="nav-cnt" id="cnt_seo_audits">-</span></div>
    <div class="nav-item" data-tab="gsc_wins" onclick="openSection('gsc_wins',this)"><span>GSC Quick Wins</span><span class="nav-cnt" id="cnt_gsc_metrics">-</span></div>
    <div class="nav-item" data-tab="cro_experiments" onclick="openSection('cro_experiments',this)"><span>CRO Experiments</span><span class="nav-cnt" id="cnt_cro_experiments">-</span></div>
    <div class="nav-item" data-tab="content_pipeline" onclick="openSection('content_pipeline',this)"><span>Content Pipeline</span><span class="nav-cnt" id="cnt_content_pipeline">-</span></div>
    <div class="nav-item" data-tab="social_posts" onclick="openSection('social_posts',this)"><span>Social Calendar</span><span class="nav-cnt" id="cnt_social_posts">-</span></div>
    <div class="nav-item" data-tab="market_intel" onclick="openSection('market_intel',this)"><span>Market Intel</span><span class="nav-cnt" id="cnt_market_intel">-</span></div>

    <div class="nav-group">Help &amp; Integrations</div>
    <div class="nav-item" data-tab="guide" onclick="openSection('guide',this)"><span>User Guide &amp; Rules</span></div>
    <div class="nav-item" data-tab="connect" onclick="openSection('connect',this)"><span>Channels &amp; Integrations</span></div>

    __ADMIN_SYSTEM_NAV__
  </nav>
  <div class="sb-foot">
    <button onclick="toggleTheme()" id="themeBtn">☀ Light</button>
    <a href="/logout">🔒 Lock</a>
  </div>
</aside>

<div class="main">
  <header class="topbar">
    <div class="tb-left">
      <button class="menu-btn" onclick="document.getElementById('sidebar').classList.toggle('open')">☰</button>
      <div>
        <h1 id="pageTitle">__BIZ_NAME__ — Overview</h1>
        <div class="tb-sub">__BIZ_MODEL__ &middot; <a href="__BIZ_WEBSITE__" target="_blank">__BIZ_WEBSITE__</a></div>
      </div>
    </div>
    <div class="tb-actions">
      <span class="usage-pill" id="usageBadge">Spend: —</span>
      <button class="btn btn-ghost" onclick="runAudit()">Run SEO/GEO Audit</button>
      <button class="btn btn-teal" onclick="toggleDrawer(true)">AI Voice Agent</button>
    </div>
  </header>

  <main class="content">
    <div id="toast"></div>
    <div id="view">Loading workspace...</div>
  </main>
</div>

<!-- Row Detail Modal -->
<div class="modal-bg" id="rowModal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-box">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px">
      <h3 style="margin:0;font-size:16px" id="modalTitle">Record Details</h3>
      <button class="btn btn-ghost" style="padding:5px 10px" onclick="document.getElementById('rowModal').classList.remove('open')">✕</button>
    </div>
    <div id="modalBody"></div>
  </div>
</div>

<!-- Slide-Over AI Voice & Chat Drawer -->
<div class="drawer-backdrop" id="drawerBackdrop" onclick="toggleDrawer(false)"></div>
<section class="drawer" id="aiDrawer">
  <div class="dr-head">
    <div>
      <div style="font-weight:700;font-size:15px">AI Growth Agent (__BIZ_NAME__)</div>
      <div style="font-size:11.5px;color:var(--muted)" id="callStatus">Live DB context &middot; 2-Way Voice (~1¢/min)</div>
    </div>
    <div style="display:flex;gap:6px;align-items:center">
      <button class="btn btn-ghost" style="padding:5px 10px" onclick="toggleDrawer(false)">✕</button>
    </div>
  </div>
  <div class="dr-chips">
    <span class="chip" onclick="quickAsk('Summarize my top 5 pipeline priorities today.')">Pipeline priorities</span>
    <span class="chip" onclick="quickAsk('Which prospects need follow-up right now?')">Follow-ups due</span>
    <span class="chip" onclick="quickAsk('Give me the top SEO and CRO quick wins.')">SEO &amp; CRO wins</span>
    <span class="chip" onclick="quickAsk('Summarize upcoming scheduled social posts.')">Social schedule</span>
  </div>
  <div class="dr-log" id="chatLog">
    <div class="msg-a">Ready. Ask anything about <b>__BIZ_NAME__</b> CRM, SEO, CRO, or social calendar — by typing or clicking Speak.</div>
  </div>
  <div class="dr-foot">
    <div class="dr-row">
      <button class="btn btn-ghost mic-btn" id="micBtn" onclick="startVoice()">🎤 Speak</button>
      <input class="fld" id="chatInput" style="flex:1" placeholder="Ask your Growth Agent..." onkeydown="if(event.key==='Enter')sendChat()">
      <button class="btn" onclick="sendChat()">Send</button>
    </div>
    <label style="font-size:12px;color:var(--muted);display:flex;align-items:center;gap:6px;cursor:pointer">
      <input type="checkbox" id="voiceReply" checked> 🔊 Spoken Voice Reply (OpenAI TTS)
    </label>
  </div>
</section>

<script>
const SLUG = "__BIZ_SLUG__";
const BIZ_NAME = "__BIZ_NAME__";
const IS_ADMIN = __IS_ADMIN__;
let SUMMARY_CACHE = null;
let ANALYTICS_CACHE = null;
let TABLE_ROWS = [];
let TABLE_COLS = [];
let CURRENT_TAB = "overview";
let SORT_COL = null;
let SORT_ASC = true;

// Theme init
(function(){
  const saved = localStorage.getItem('growth_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  document.getElementById('themeBtn').innerText = saved === 'dark' ? '☀ Light' : '🌙 Dark';
})();
function toggleTheme(){
  const cur = document.documentElement.getAttribute('data-theme');
  const next = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('growth_theme', next);
  document.getElementById('themeBtn').innerText = next === 'dark' ? '☀ Light' : '🌙 Dark';
}

function showToast(text){
  const t = document.getElementById('toast');
  t.innerText = text; t.style.display = 'block';
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(()=>{ t.style.display = 'none'; }, 4500);
}

function toggleDrawer(open){
  document.getElementById('aiDrawer').classList.toggle('open', open);
  document.getElementById('drawerBackdrop').classList.toggle('open', open);
  if(open) setTimeout(()=>document.getElementById('chatInput').focus(), 180);
}

function quickAsk(q){ document.getElementById('chatInput').value = q; sendChat(); }

async function sendChat(){
  const inp = document.getElementById('chatInput');
  const box = document.getElementById('chatLog');
  const msg = inp.value.trim(); if(!msg) return;
  const u = document.createElement('div'); u.className = 'msg-u'; u.innerText = msg; box.appendChild(u);
  inp.value = '';
  const a = document.createElement('div'); a.className = 'msg-a'; a.innerText = 'Thinking...'; box.appendChild(a);
  box.scrollTop = box.scrollHeight;
  try {
    const r = await fetch(`/api/${SLUG}/chat`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message:msg})}).then(x=>x.json());
    a.innerText = r.reply || 'No response.';
    box.scrollTop = box.scrollHeight;
    const speakToggle = document.getElementById('voiceReply');
    if(speakToggle && speakToggle.checked && r.reply){
      const audioRes = await fetch(`/api/${SLUG}/tts`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message:r.reply})});
      if(audioRes.ok){ const blob = await audioRes.blob(); new Audio(URL.createObjectURL(blob)).play(); }
    }
  } catch(e){ a.innerText = 'Connection error.'; }
}

function startVoice(){
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!SR){ alert('Voice input requires Chrome or Edge.'); return; }
  const btn = document.getElementById('micBtn');
  const rec = new SR(); rec.lang = 'en-US';
  btn.classList.add('listening'); btn.innerText = '🔴 Listening...';
  rec.onresult = (e)=>{ btn.classList.remove('listening'); btn.innerText = '🎤 Speak'; document.getElementById('chatInput').value = e.results[0][0].transcript; sendChat(); };
  rec.onerror = ()=>{ btn.classList.remove('listening'); btn.innerText = '🎤 Speak'; };
  rec.onend = ()=>{ btn.classList.remove('listening'); btn.innerText = '🎤 Speak'; };
  rec.start();
}

// True Real-Time WebRTC Voice Call (gpt-4o-mini-realtime-preview + 2-min silence auto-hangup)
let RT_PC = null, RT_STREAM = null, RT_AUDIO = null, RT_SILENCE_TIMER = null, RT_MAX_TIMER = null;
function stopLiveCall(reason){
  clearTimeout(RT_SILENCE_TIMER); clearTimeout(RT_MAX_TIMER);
  if(RT_PC){ try{ RT_PC.close(); }catch(e){} RT_PC = null; }
  if(RT_STREAM){ RT_STREAM.getTracks().forEach(t=>t.stop()); RT_STREAM = null; }
  if(RT_AUDIO){ RT_AUDIO.srcObject = null; RT_AUDIO = null; }
  const btn = document.getElementById('liveCallBtn');
  const st = document.getElementById('callStatus');
  if(btn){ btn.innerText = '📞 Live Call'; btn.classList.remove('listening'); }
  if(st) st.innerText = reason || 'Turn-by-turn (~1¢/min) or Live Call (~5¢/min)';
}
function resetSilenceTimer(){
  clearTimeout(RT_SILENCE_TIMER);
  RT_SILENCE_TIMER = setTimeout(()=>stopLiveCall('Call ended automatically (2m silence — credits protected)'), 120000);
}
async function toggleLiveCall(){
  if(RT_PC){ stopLiveCall('Live call ended.'); return; }
  const btn = document.getElementById('liveCallBtn');
  const st = document.getElementById('callStatus');
  btn.innerText = '⏳ Connecting...';
  st.innerText = 'Starting gpt-4o-mini-realtime session...';
  try {
    const sess = await fetch(`/api/${SLUG}/realtime-session`, {method:'POST'}).then(x=>x.json());
    if(!sess.client_secret) throw new Error(sess.detail || 'Could not start realtime session');
    const pc = new RTCPeerConnection();
    RT_PC = pc;
    RT_AUDIO = document.createElement('audio'); RT_AUDIO.autoplay = true;
    pc.ontrack = (e)=>{ RT_AUDIO.srcObject = e.streams[0]; };
    RT_STREAM = await navigator.mediaDevices.getUserMedia({audio:true});
    pc.addTrack(RT_STREAM.getTracks()[0]);
    const dc = pc.createDataChannel('oai-events');
    dc.onmessage = (ev)=>{
      resetSilenceTimer();
      try {
        const evt = JSON.parse(ev.data);
        if(evt.type === 'response.audio_transcript.done' && evt.transcript){
          const box = document.getElementById('chatLog');
          const d = document.createElement('div'); d.className = 'msg-a'; d.innerText = '📞 ' + evt.transcript;
          box.appendChild(d); box.scrollTop = box.scrollHeight;
        }
      } catch(e){}
    };
    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    const sdpRes = await fetch(`https://api.openai.com/v1/realtime/calls`, {
      method:'POST',
      body: offer.sdp,
      headers:{ 'Authorization': `Bearer ${sess.client_secret}`, 'Content-Type': 'application/sdp' }
    });
    if(!sdpRes.ok) throw new Error('WebRTC handshake failed (' + sdpRes.status + ')');
    await pc.setRemoteDescription({type:'answer', sdp: await sdpRes.text()});
    btn.innerText = '🔴 End Call'; btn.classList.add('listening');
    st.innerText = 'Live call active · Auto-hangup after 2m silence';
    resetSilenceTimer();
    RT_MAX_TIMER = setTimeout(()=>stopLiveCall('Call reached 10m safety limit — credits protected'), 600000);
  } catch(err){
    stopLiveCall('Error: ' + err.message);
  }
}

async function refreshCounts(){
  SUMMARY_CACHE = await fetch(`/api/${SLUG}/summary`).then(x=>x.json());
  Object.entries(SUMMARY_CACHE.counts || {}).forEach(([k,v])=>{
    const el = document.getElementById('cnt_' + k);
    if(el) el.innerText = v;
  });
}

async function runAudit(){
  showToast('Running live SEO/GEO crawl on website...');
  const r = await fetch(`/api/${SLUG}/actions/run-seo-audit`, {method:'POST'}).then(x=>x.json());
  showToast(`Audit complete: ${r.pages_checked} pages checked, ${r.new_issues_logged} new issues logged.`);
  await refreshCounts();
  if(CURRENT_TAB === 'overview' || CURRENT_TAB === 'seo_audits') openSection(CURRENT_TAB);
}

function renderBarChart(title, items){
  if(!items || !items.length) return `<div class="panel-card"><h3>${title}</h3><div style="color:var(--muted);font-size:12.5px">No data yet.</div></div>`;
  const maxVal = Math.max(...items.map(i=>i.count), 1);
  return `<div class="panel-card"><h3><span>${title}</span><span style="font-size:11.5px;color:var(--muted);font-weight:500">${items.reduce((a,b)=>a+b.count,0)} total</span></h3>` +
    items.map(i=>`<div class="bar-row"><div class="bar-meta"><span>${escapeHtml(i.label || 'Unspecified')}</span><b>${i.count}</b></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, Math.round((i.count/maxVal)*100))}%"></div></div></div>`).join('') + `</div>`;
}

function escapeHtml(s){
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function pillClass(val){
  const v = String(val || '').toLowerCase();
  if(['published','verified','won','winner','responded','accepted','fixed'].includes(v)) return 'pill ok';
  if(['scheduled','contacted','in progress','running','ready','drafted','negotiating'].includes(v)) return 'pill warn';
  if(['bounced','lost','declined','discarded','open','critical'].includes(v)) return 'pill err';
  return 'pill';
}

function formatCell(col, val, rowId, tab){
  if(col === 'status' && ['seo_audits','cro_experiments','content_pipeline','social_posts'].includes(tab)){
    const statuses = tab==='seo_audits'?['Open','In Progress','Fixed','Verified']:tab==='cro_experiments'?['Planned','Running','Winner','Discarded']:tab==='social_posts'?['Planned','Ready','Scheduled','Published']:['Idea','Briefed','Drafted','Review','Published'];
    return `<select class="flt" style="padding:4px 7px;font-size:12px" onchange="updateStatus('${tab}',${rowId},this.value)">${statuses.map(s=>`<option ${s===val?'selected':''}>${s}</option>`).join('')}</select>`;
  }
  const s = String(val ?? '');
  if(['stage','status','tier','impact','platform','channel'].includes(col) && s) return `<span class="${pillClass(s)}">${escapeHtml(s)}</span>`;
  if(col === 'email' && s.includes('@')) return `<a href="mailto:${escapeHtml(s)}">${escapeHtml(s)}</a>`;
  if((col.includes('url') || col === 'website') && s.startsWith('http')) return `<a href="${escapeHtml(s)}" target="_blank">${escapeHtml(s.replace(/^https?:\/\//,''))}</a>`;
  return `<span title="${escapeHtml(s)}">${escapeHtml(s)}</span>`;
}

async function updateStatus(table, id, status){
  await fetch(`/api/${SLUG}/${table}/${id}`, {method:'PATCH', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status})});
  showToast(`Updated #${id} → ${status}`);
  refreshCounts();
}

function openRowModal(idx){
  const row = window._LAST_FILTERED[idx];
  if(!row) return;
  document.getElementById('modalTitle').innerText = `${CURRENT_TAB.replace(/_/g,' ').toUpperCase()} #${row.id ?? idx+1}`;
  document.getElementById('modalBody').innerHTML = Object.entries(row).map(([k,v])=>
    `<div class="kv-row"><div class="kv-k">${escapeHtml(k.replace(/_/g,' '))}</div><div class="kv-v">${escapeHtml(v ?? '')}</div></div>`
  ).join('');
  document.getElementById('rowModal').classList.add('open');
}

function clearFilters(){
  if(document.getElementById('tblSearch')) document.getElementById('tblSearch').value = '';
  if(document.getElementById('tblFilter')) document.getElementById('tblFilter').value = '';
  if(document.getElementById('tblFilter2')) document.getElementById('tblFilter2').value = '';
  SORT_COL = null;
  renderFilteredTable();
}

function renderFilteredTable(){
  const q = (document.getElementById('tblSearch')?.value || '').toLowerCase().trim();
  const flt = (document.getElementById('tblFilter')?.value || '').toLowerCase();
  const flt2 = (document.getElementById('tblFilter2')?.value || '').toLowerCase();
  const fltKey = document.getElementById('tblFilter')?.dataset.key || '';
  const fltKey2 = document.getElementById('tblFilter2')?.dataset.key || '';
  let rows = TABLE_ROWS.filter(r=>{
    if(flt && fltKey && String(r[fltKey] ?? '').toLowerCase() !== flt) return false;
    if(flt2 && fltKey2 && String(r[fltKey2] ?? '').toLowerCase() !== flt2) return false;
    if(!q) return true;
    return Object.values(r).some(v=>String(v ?? '').toLowerCase().includes(q));
  });
  if(SORT_COL){
    rows = [...rows].sort((a,b)=>{
      const va = a[SORT_COL] ?? '', vb = b[SORT_COL] ?? '';
      if(typeof va === 'number' && typeof vb === 'number') return SORT_ASC ? va - vb : vb - va;
      return SORT_ASC ? String(va).localeCompare(String(vb)) : String(vb).localeCompare(String(va));
    });
  }
  window._LAST_FILTERED = rows;
  const cntEl = document.getElementById('tblCount');
  if(cntEl) cntEl.innerText = `Showing ${rows.length} of ${TABLE_ROWS.length} records`;
  const tbody = document.getElementById('tblBody');
  if(!tbody) return;
  if(!rows.length){
    tbody.innerHTML = `<tr><td colspan="${TABLE_COLS.length}" style="text-align:center;padding:24px;color:var(--muted)">No matching records.</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map((row,idx)=>`<tr style="cursor:pointer" onclick="if(event.target.tagName!=='SELECT'&&event.target.tagName!=='A')openRowModal(${idx})">${TABLE_COLS.map(c=>`<td>${formatCell(c, row[c], row.id, CURRENT_TAB)}</td>`).join('')}</tr>`).join('');
}

function sortBy(col){
  if(SORT_COL === col) SORT_ASC = !SORT_ASC;
  else { SORT_COL = col; SORT_ASC = true; }
  renderFilteredTable();
}

function exportCsv(){
  if(!TABLE_ROWS.length) return;
  const cols = Object.keys(TABLE_ROWS[0]);
  const q = (document.getElementById('tblSearch')?.value || '').toLowerCase().trim();
  const flt = (document.getElementById('tblFilter')?.value || '').toLowerCase();
  const rows = TABLE_ROWS.filter(r=>{
    if(flt && String(r.stage || r.status || r.platform || r.channel || '').toLowerCase() !== flt) return false;
    if(!q) return true;
    return Object.values(r).some(v=>String(v ?? '').toLowerCase().includes(q));
  });
  const csv = [cols.join(','), ...rows.map(r=>cols.map(c=>`"${String(r[c]??'').replace(/"/g,'""')}"`).join(','))].join('\\n');
  const blob = new Blob([csv], {type:'text/csv'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${SLUG}_${CURRENT_TAB}.csv`; a.click();
}

async function removeCollab(kind, index){
  await fetch('/api/admin/collaborators/remove', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({kind, index})});
  showToast('Removed ' + kind + ' collaborator.');
  openSection('connect');
}

async function saveKeys(){
  const fields = ['TELEGRAM_BOT_TOKEN','TELEGRAM_CHAT_ID','TELEGRAM_ALLOWED_CHAT_IDS','LINKEDIN_ACCESS_TOKEN','LINKEDIN_ORG_URN','META_PAGE_ACCESS_TOKEN','META_IG_USER_ID','WHATSAPP_PHONE_NUMBER_ID','WHATSAPP_CLOUD_TOKEN','SMTP_PASS','GROWTH_COLLABORATOR_TOKEN'];
  const keys = {};
  fields.forEach(k=>{ const el=document.getElementById('k_'+k); if(el && el.value.trim()) keys[k]=el.value.trim(); });
  if(!Object.keys(keys).length){ showToast('Enter at least one key or collaborator value to save.'); return; }
  const r = await fetch('/api/admin/keys', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({keys})}).then(x=>x.json());
  showToast('Saved: ' + (r.saved || []).join(', '));
  openSection('connect');
}

async function openSection(tab, navEl){
  CURRENT_TAB = tab;
  SORT_COL = null;
  document.getElementById('sidebar').classList.remove('open');
  document.querySelectorAll('.nav-item').forEach(n=>{
    n.classList.toggle('active', n.getAttribute('data-tab') === tab);
  });
  const labelMap = {
    overview:'Overview & Analytics', approvals:'AaaS Approval Inbox', prospects:'CRM / Prospects', interactions:'Interactions',
    proposals_quotes:'Quotes & Deals', suppliers_internal:'Suppliers (Admin)', supplier_quotes:'Supplier Quotes (Admin)',
    freight_rates:'Freight Rates (Admin)', seo_audits:'SEO & GEO Audits', gsc_wins:'GSC Quick Wins',
    cro_experiments:'CRO Experiments', content_pipeline:'Content Pipeline', social_posts:'Social Calendar',
    market_intel:'Market Intel', guide:'User Guide & Bot Access', connect:'Connect Channels & Keys'
  };
  document.getElementById('pageTitle').innerText = `${BIZ_NAME} — ${labelMap[tab] || tab}`;
  const view = document.getElementById('view');
  view.innerHTML = '<div class="panel-card" style="color:var(--muted)">Loading...</div>';

  if(tab === 'approvals'){
    const r = await fetch(`/api/${SLUG}/agent/proposals`).then(x=>x.json());
    const rows = r.rows || [];
    const cards = rows.length ? rows.map(p => {
      const cls = p.status === 'executed' ? 'ok' : (p.status === 'proposed' ? 'warn' : (p.status === 'rejected' || p.status === 'uncertain' ? 'err' : ''));
      const actions = (IS_ADMIN && p.status === 'proposed')
        ? `<div style="display:flex;gap:8px">
             <button class="btn" onclick="approveProposal(${p.id}, '${escapeHtml(p.payload_hash)}')">Approve &amp; Execute</button>
             <button class="btn btn-ghost" onclick="rejectProposal(${p.id})">Reject</button>
           </div>`
        : `<span class="pill ${cls}">${escapeHtml(p.status)}</span>`;
      return `<div class="prop-card">
        <div style="flex:1;min-width:260px">
          <div style="display:flex;align-items:center;gap:8px">
            <span class="pill ${cls}">${escapeHtml(p.status)}</span>
            <b>${escapeHtml(p.tool_name)}</b>
            <span style="color:var(--muted);font-size:12px">${escapeHtml(p.summary || '')}</span>
          </div>
          <div class="prop-meta">key=${escapeHtml(p.idempotency_key)} &middot; hash=${escapeHtml((p.payload_hash || '').slice(0,12))} &middot; by ${escapeHtml(p.requested_by || 'agent')} &middot; ${escapeHtml(p.created_at || '')}</div>
          <pre style="margin:8px 0 0;padding:8px 10px;background:var(--bg);border:1px solid var(--border);border-radius:8px;font-size:11.5px;overflow:auto;max-height:140px">${escapeHtml(p.payload_json || '{}')}</pre>
        </div>
        <div>${actions}</div>
      </div>`;
    }).join('') : '<div class="panel-card" style="color:var(--muted)">No agent action proposals yet. External actions proposed by Growth agents will appear here for human-in-the-loop approval.</div>';
    view.innerHTML = `<div class="panel-card" style="margin-bottom:14px">
      <h3>Human-in-the-Loop Approval Queue</h3>
      <div style="color:var(--muted);font-size:12.5px">All external agent writes (outreach emails, social posts, quotes) are atomically gated by payload hash and idempotency key before execution.</div>
    </div>${cards}`;
    return;
  }

  if(tab === 'overview'){
    if(!SUMMARY_CACHE) await refreshCounts();
    ANALYTICS_CACHE = await fetch(`/api/${SLUG}/analytics`).then(x=>x.json());
    const cards = Object.entries(SUMMARY_CACHE.counts || {}).map(([k,v])=>{
      const target = k === 'gsc_metrics' ? 'gsc_wins' : k;
      return `<div class="kpi" onclick="openSection('${target}')"><div class="kpi-lbl">${k.replace(/_/g,' ')}</div><div class="kpi-val">${v}</div><div class="kpi-hint">Click to inspect →</div></div>`;
    }).join('');
    view.innerHTML = `
      <div class="kpi-grid">${cards}</div>
      <div class="chart-grid">
        ${renderBarChart('Prospects by Stage', ANALYTICS_CACHE.prospects_by_stage)}
        ${renderBarChart('Top Target Countries', ANALYTICS_CACHE.prospects_by_country)}
        ${renderBarChart('Interactions by Channel', ANALYTICS_CACHE.interactions_by_channel)}
        ${renderBarChart('Social Calendar Status', ANALYTICS_CACHE.social_by_status)}
      </div>`;
    return;
  }

  if(tab === 'guide'){
    view.innerHTML = `<div class="panel-card">
      <h3>Welcome to __BIZ_NAME__ — User Guide &amp; Channel Access</h3>
      <div style="color:var(--muted);margin-bottom:16px">Everything you need to use the Web Dashboard, Telegram Voice Bot, WhatsApp workflow, and Team Guidelines.</div>
      <div class="guide-grid">
        <div class="guide-card">
          <b style="color:var(--accent)">1. Telegram Bot (2-Way Text &amp; Voice)</b><br>
          &bull; Open <b>Telegram</b> (mobile or desktop) &rarr; open your company Growth Bot &rarr; tap <b>Start</b>.<br>
          &bull; <b>Collaborators:</b> The bot stays locked until approved and shows your Chat ID while notifying the Admin automatically. Once approved, you can chat immediately.<br>
          &bull; <b>Admin (first time):</b> Send <code>/start &lt;admin_password&gt;</code> to lock in Admin access.<br>
          &bull; <b>Voice Chat:</b> Hold the mic in Telegram to send a voice note (English, French, Arabic, Russian, Persian). The bot transcribes it and replies with both text &amp; a spoken voice note.<br>
          &bull; <b>Commands:</b> <code>/gl</code> (Golden Leopard), <code>/spg</code> (Predictim Globe), <code>/voice on|off</code>, <code>/help</code>.
        </div>
        <div class="guide-card">
          <b style="color:var(--accent)">2. Web App Voice &amp; AI Assistant</b><br>
          &bull; Click <b>🎙 AI Voice Agent</b> in the top-right corner from any screen.<br>
          &bull; Click <b>🎤 Speak</b> (Chrome or Edge) and keep <b>🔊 Spoken Voice Reply</b> checked for instant 2-way voice.<br>
          &bull; Use the quick-prompt chips to ask for daily pipeline priorities, follow-ups due, SEO/CRO wins, or upcoming social posts.
        </div>
        <div class="guide-card">
          <b style="color:var(--accent)">3. WhatsApp Business &amp; Outreach Workflow</b><br>
          &bull; Official Golden Leopard WhatsApp Business: <code>+44 7460 184040</code> &middot; Email: <code>contact@goldenleopard.fr</code>.<br>
          &bull; <b>Before contacting any lead:</b> Always search the company in <b>CRM / Prospects</b> and <b>Interactions</b> first to avoid duplicate messages.<br>
          &bull; When WhatsApp Cloud API is enabled by Admin, incoming/outgoing messages sync directly into <b>Interactions</b>.
        </div>
        <div class="guide-card">
          <b style="color:var(--accent)">4. Mandatory Business &amp; Compliance Rules</b><br>
          &bull; <b>Zero OEM / Factory Leaks:</b> Never mention internal factory or supplier names to buyers, and never share buyer names with suppliers.<br>
          &bull; <b>Geographic Rules:</b> Strictly exclude Europe &amp; Israel from Golden Leopard outbound targeting.<br>
          &bull; <b>Social Rules:</b> Never mention <i>France</i> or <i>Villeneuve d'Ascq</i> on LinkedIn posts (Instagram is fine); publish videos to YouTube first and share the link in the first comment.
        </div>
        <div class="guide-card">
          <b style="color:var(--accent)">5. Searching, Filtering &amp; Exporting Data</b><br>
          &bull; On <b>Overview</b>, click any KPI card to jump directly into its full table (up to 1,000 records).<br>
          &bull; Use the <b>Search bar</b> + <b>Stage / Country / Channel filters</b> together, click any column header to sort, and click <b>⬇ Export CSV</b> to download your filtered view.<br>
          &bull; <b>Click any row</b> to open the full Record Details popup (complete emails, notes, and quotes).
        </div>
        <div class="guide-card">
          <b style="color:var(--accent)">6. Roles &amp; Security</b><br>
          &bull; <b>Your Role:</b> <span class="pill ok">__ROLE_UPPER__</span><br>
          &bull; <b>Collaborators:</b> Full access to CRM, Interactions, Quotes, SEO/GEO, CRO, Content, Social Calendar, Market Intel, and AI Voice Agent.<br>
          &bull; <b>Admin Only:</b> Internal Suppliers (OEM), Supplier Quotes, Freight Rates, API Keys, and User Approvals.
        </div>
      </div>
    </div>`;
    return;
  }

  if(tab === 'connect'){
    const st = await fetch('/api/admin/connectors').then(x=>x.json());
    if(st.detail){ view.innerHTML = `<div class="panel-card"><b>Access Restricted:</b> ${escapeHtml(st.detail)}</div>`; return; }
    const pills = Object.entries(st.status).map(([k,ok])=>`<span class="pill ${ok?'ok':'err'}" style="margin:3px">${k}: ${ok?'Connected':'Not set'}</span>`).join('');
    let adminSection = `<div style="padding:12px 14px;border-radius:10px;background:var(--bg-elev);border:1px solid var(--border);color:var(--muted);font-size:12.5px">🔒 <b>Read-Only View (Collaborator):</b> You can review all channel status indicators and integration guidelines above. Only the <b>Admin</b> can add or modify API keys and team access.</div>`;
    if(IS_ADMIN){
      const webCollabHtml = (st.web_collaborators || []).length
        ? st.web_collaborators.map((m,i)=>`<span class="pill" style="margin:3px">Web #${i+1} (${escapeHtml(m)}) <a href="#" style="color:var(--err-fg);margin-left:6px" onclick="removeCollab('web',${i});return false">×</a></span>`).join('')
        : '<span style="color:var(--muted)">None yet</span>';
      const tgCollabHtml = (st.telegram_collaborators || []).length
        ? st.telegram_collaborators.map((c,i)=>`<span class="pill" style="margin:3px">${escapeHtml(c)} <a href="#" style="color:var(--err-fg);margin-left:6px" onclick="removeCollab('telegram',${i});return false">×</a></span>`).join('')
        : '<span style="color:var(--muted)">None yet</span>';
      adminSection = `
        <div style="display:flex;gap:18px;flex-wrap:wrap;background:var(--bg-elev);padding:12px 14px;border-radius:10px;border:1px solid var(--border);margin-bottom:16px">
          <div><b>Web Collaborators:</b> ${webCollabHtml}</div>
          <div><b>Telegram Collaborators:</b> ${tgCollabHtml}</div>
        </div>
        <h3 style="margin-top:8px">Save API Keys &amp; Add Collaborators (Admin Only)</h3>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px">
          <input class="fld" id="k_TELEGRAM_BOT_TOKEN" type="password" placeholder="TELEGRAM_BOT_TOKEN (from @BotFather)">
          <input class="fld" id="k_TELEGRAM_CHAT_ID" placeholder="TELEGRAM_CHAT_ID (Admin Telegram ID)">
          <input class="fld" id="k_TELEGRAM_ALLOWED_CHAT_IDS" placeholder="Add Telegram Collaborator (e.g. 123456:gl — appends)">
          <input class="fld" id="k_GROWTH_COLLABORATOR_TOKEN" placeholder="Add Web Collaborator Password (appends safely)">
          <input class="fld" id="k_LINKEDIN_ACCESS_TOKEN" type="password" placeholder="LINKEDIN_ACCESS_TOKEN">
          <input class="fld" id="k_LINKEDIN_ORG_URN" placeholder="LINKEDIN_ORG_URN (urn:li:organization:146558912)">
          <input class="fld" id="k_META_PAGE_ACCESS_TOKEN" type="password" placeholder="META_PAGE_ACCESS_TOKEN">
          <input class="fld" id="k_META_IG_USER_ID" placeholder="META_IG_USER_ID">
          <input class="fld" id="k_WHATSAPP_PHONE_NUMBER_ID" placeholder="WHATSAPP_PHONE_NUMBER_ID">
          <input class="fld" id="k_WHATSAPP_CLOUD_TOKEN" type="password" placeholder="WHATSAPP_CLOUD_TOKEN">
          <input class="fld" id="k_SMTP_PASS" type="password" placeholder="SMTP_PASS (contact@goldenleopard.fr)">
        </div>
        <button class="btn" style="margin-top:14px" onclick="saveKeys()">💾 Save Keys &amp; Collaborators</button>`;
    }
    view.innerHTML = `<div class="panel-card">
      <h3>Connection Status &amp; All Integration Guides</h3>
      <div style="margin-bottom:14px">${pills}</div>
      <div class="guide-grid">
        <div class="guide-card"><b style="color:var(--accent)">1. Telegram Bot (2-Way Text &amp; Voice)</b><br>&bull; Open Telegram → <code>@BotFather</code> → <code>/newbot</code> → Admin saves token below.<br>&bull; <b>Claim Admin:</b> Send <code>/start &lt;admin_password&gt;</code> to your bot.<br>&bull; Hold the mic to send a voice note (EN/FR/AR/RU/FA) — Whisper transcribes it and replies with text + voice.<br>&bull; Commands: <code>/gl</code>, <code>/spg</code>, <code>/voice on|off</code>, <code>/users</code>.</div>
        <div class="guide-card"><b style="color:var(--accent)">2. Multi-User Access (1 Admin + Collaborators)</b><br>&bull; <b>Telegram:</b> Collaborators tap <b>Start</b> → Admin replies <code>/approve &lt;chat_id&gt; gl</code> (or <code>spg</code>/<code>both</code>), or adds below (appends safely).<br>&bull; <b>Web App:</b> Admin adds a unique collaborator password below (appends safely — never overwrites existing). Collaborators cannot modify keys or see Suppliers/OEM costs.</div>
        <div class="guide-card"><b style="color:var(--accent)">3. Browser Voice &amp; REST API</b><br>&bull; Click <b>🎙 AI Voice Agent</b> in the top right from any screen.<br>&bull; Base URL: <code>https://growth.predictim-globe.com</code><br>&bull; Header: <code>X-Growth-Token: &lt;password&gt;</code><br>&bull; Chat: <code>POST /api/${SLUG}/chat</code> &middot; TTS: <code>POST /api/${SLUG}/tts</code></div>
        <div class="guide-card"><b style="color:var(--accent)">4. WhatsApp Cloud API &amp; Meta</b><br>&bull; At <code>developers.facebook.com/apps</code>, create a Business App, enable WhatsApp &amp; Instagram Graph API, and Admin saves Phone Number ID + System User Token.</div>
        <div class="guide-card"><b style="color:var(--accent)">5. LinkedIn Company Page API (Free)</b><br>&bull; At <code>linkedin.com/developers/apps</code>, create a clean app with ONLY <b>Community Management API</b> (Org URN: <code>urn:li:organization:146558912</code>).</div>
        <div class="guide-card"><b style="color:var(--accent)">6. Hostinger SMTP Outreach</b><br>&bull; Admin saves <code>SMTP_PASS</code> for <code>contact@goldenleopard.fr</code> to enable automated VPS outreach.</div>
      </div>
      ${adminSection}
    </div>`;
    return;
  }

  if(tab === 'gsc_wins'){
    const r = await fetch(`/api/${SLUG}/gsc/quick-wins`).then(x=>x.json());
    TABLE_ROWS = r.quick_wins || [];
    if(!TABLE_ROWS.length){ view.innerHTML = '<div class="panel-card">No Google Search Console metrics imported yet for this business.</div>'; return; }
    TABLE_COLS = ['dimension_type','dimension_value','impressions','clicks','ctr','position'];
  } else {
    const r = await fetch(`/api/${SLUG}/${tab}?limit=1000`).then(x=>x.json());
    if(r.detail){ view.innerHTML = `<div class="panel-card"><b>Restricted:</b> ${escapeHtml(r.detail)}</div>`; return; }
    TABLE_ROWS = r.rows || [];
    if(!TABLE_ROWS.length){ view.innerHTML = `<div class="panel-card">No records yet in <b>${tab.replace(/_/g,' ')}</b>.</div>`; return; }
    TABLE_COLS = Object.keys(TABLE_ROWS[0]).slice(0, 9);
  }

  const filterKey = TABLE_COLS.find(c=>['stage','status','platform','channel'].includes(c));
  const filterKey2 = TABLE_COLS.find(c=>['country','language','direction','tier','impact'].includes(c) && c !== filterKey);
  const filterVals = filterKey ? [...new Set(TABLE_ROWS.map(r=>r[filterKey]).filter(Boolean))].sort() : [];
  const filterVals2 = filterKey2 ? [...new Set(TABLE_ROWS.map(r=>r[filterKey2]).filter(Boolean))].sort() : [];

  view.innerHTML = `
    <div class="toolbar">
      <div class="tb-filters">
        <input class="search-inp" id="tblSearch" placeholder="Search across all ${TABLE_ROWS.length} rows..." oninput="renderFilteredTable()">
        ${filterKey ? `<select class="flt" id="tblFilter" data-key="${filterKey}" onchange="renderFilteredTable()"><option value="">All ${filterKey}s</option>${filterVals.map(v=>`<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join('')}</select>` : ''}
        ${filterKey2 ? `<select class="flt" id="tblFilter2" data-key="${filterKey2}" onchange="renderFilteredTable()"><option value="">All ${filterKey2}s</option>${filterVals2.map(v=>`<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join('')}</select>` : ''}
        <button class="btn btn-ghost" style="padding:7px 10px" onclick="clearFilters()">Clear</button>
      </div>
      <div style="display:flex;align-items:center;gap:10px">
        <span id="tblCount" style="font-size:12px;color:var(--muted)"></span>
        <button class="btn btn-ghost" onclick="exportCsv()">⬇ Export CSV</button>
      </div>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr>${TABLE_COLS.map(c=>`<th onclick="sortBy('${c}')">${c.replace(/_/g,' ')} ⇅</th>`).join('')}</tr></thead>
        <tbody id="tblBody"></tbody>
      </table>
    </div>`;
  renderFilteredTable();
}

async function refreshUsage(){
  try {
    const u = await fetch(`/api/${SLUG}/agent/usage`).then(x=>x.json());
    const el = document.getElementById('usageBadge');
    if(el && typeof u.spent_usd === 'number'){
      el.textContent = `AI Spend: $${u.spent_usd.toFixed(2)} / $${u.daily_cap_usd.toFixed(2)}`;
    }
  } catch(e){}
}

async function approveProposal(id, hash){
  const r = await fetch(`/api/${SLUG}/agent/proposals/${id}/approve`, {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({expected_payload_hash: hash})
  }).then(x=>x.json());
  if(r.detail){ toast('Approval failed: ' + r.detail); return; }
  toast(`Proposal #${id} approved and executed.`);
  await refreshCounts();
  openSection('approvals');
}

async function rejectProposal(id){
  const r = await fetch(`/api/${SLUG}/agent/proposals/${id}/reject`, {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({reason: 'Rejected by admin in Approval Inbox'})
  }).then(x=>x.json());
  if(r.detail){ toast('Rejection failed: ' + r.detail); return; }
  toast(`Proposal #${id} rejected.`);
  await refreshCounts();
  openSection('approvals');
}

(async function init(){
  await refreshCounts();
  refreshUsage();
  openSection('overview');
})();
</script>
</body></html>"""


def render_login_html(next_url: str) -> str:
    return LOGIN_HTML.replace("__NEXT_URL__", html.escape(next_url, quote=True))


def render_dashboard_html(cfg, slugs: list[str], role: str) -> str:
    options = "".join(f'<option value="{s}" {"selected" if s == cfg.slug else ""}>{s}</option>' for s in slugs)
    admin_pipeline_nav = ""
    admin_system_nav = ""
    if role == "admin":
        admin_pipeline_nav = (
            '<div class="nav-item" data-tab="suppliers_internal" onclick="openSection(\'suppliers_internal\',this)">'
            '<span>Suppliers (OEM)</span><span class="nav-cnt" id="cnt_suppliers_internal">-</span></div>'
            '<div class="nav-item" data-tab="supplier_quotes" onclick="openSection(\'supplier_quotes\',this)">'
            '<span>Supplier Quotes</span><span class="nav-cnt" id="cnt_supplier_quotes">-</span></div>'
            '<div class="nav-item" data-tab="freight_rates" onclick="openSection(\'freight_rates\',this)">'
            '<span>Freight Rates</span><span class="nav-cnt" id="cnt_freight_rates">-</span></div>'
        )
        admin_system_nav = ""
    return (
        DASHBOARD_HTML
        .replace("__BIZ_NAME__", cfg.name)
        .replace("__BIZ_SLUG__", cfg.slug)
        .replace("__BIZ_MODEL__", cfg.business_model)
        .replace("__BIZ_WEBSITE__", cfg.website)
        .replace("__BIZ_OPTIONS__", options)
        .replace("__ROLE_UPPER__", role.upper())
        .replace("__ROLE_CLASS__", "" if role == "admin" else "collab")
        .replace("__IS_ADMIN__", "true" if role == "admin" else "false")
        .replace("__ADMIN_PIPELINE_NAV__", admin_pipeline_nav)
        .replace("__ADMIN_SYSTEM_NAV__", admin_system_nav)
    )
