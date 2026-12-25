"""
Executive SaaS UI/UX template for SPG Multi-Business AI Growth AaaS (Linear / Stripe-inspired).
- Crisp Dark & Light themes with hairline borders, Inter + JetBrains Mono typography
- Inline Lucide-style SVG icon system (zero emoji chrome)
- Executive 4-KPI hero + compact pillar strip + 2-column analytics cards
- Human-in-the-Loop AaaS Approval Inbox (filterable, hash-bound Approve & Execute / Reject)
- Live AI Spend Cap telemetry badge in topbar
- Responsive mobile sidebar drawer + backdrop (zero horizontal overflow)
- Slide-over AI Voice & Chat Drawer + Record Detail Modal
"""
from __future__ import annotations

import html

LOGIN_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign In — Growth AaaS</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{
  margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:24px;
  font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
  background-color:#090b0f;
  background-image:
    radial-gradient(600px circle at 50% -10%, rgba(99,102,241,.22), transparent 60%),
    radial-gradient(rgba(255,255,255,.04) 1px, transparent 1px);
  background-size:100% 100%, 24px 24px;
  color:#f3f4f6;-webkit-font-smoothing:antialiased;
}
.card{
  width:100%;max-width:400px;background:rgba(19,23,32,.92);backdrop-filter:blur(20px);
  border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:34px 32px;
  box-shadow:0 24px 64px rgba(0,0,0,.55), 0 0 0 1px rgba(255,255,255,.03) inset;
}
.brand{display:flex;align-items:center;gap:12px;margin-bottom:24px}
.mark{
  width:38px;height:38px;border-radius:10px;
  background:linear-gradient(135deg,#6366f1 0%,#10b981 100%);
  display:flex;align-items:center;justify-content:center;color:#fff;flex-shrink:0;
  box-shadow:0 8px 20px rgba(99,102,241,.35);
}
.b-name{font-size:16px;font-weight:700;letter-spacing:-.02em;color:#fff}
.b-sub{font-size:11.5px;color:#8e98a8;margin-top:2px;font-family:'JetBrains Mono',monospace}
h1{margin:0 0 6px;font-size:20px;font-weight:600;letter-spacing:-.02em;color:#fff}
.desc{margin:0 0 22px;font-size:13px;color:#8e98a8;line-height:1.5}
label{display:block;font-size:12px;font-weight:500;color:#cbd5e1;margin-bottom:7px}
input[type=password]{
  width:100%;background:#0c0f15;color:#fff;border:1px solid rgba(255,255,255,.12);
  padding:11px 14px;border-radius:10px;font-size:14px;margin-bottom:16px;outline:none;
  transition:border-color .15s,box-shadow .15s;
}
input[type=password]:focus{border-color:#6366f1;box-shadow:0 0 0 3px rgba(99,102,241,.22)}
button{
  width:100%;background:#4f46e5;color:#fff;border:0;padding:11px 16px;border-radius:10px;
  font-size:13.5px;font-weight:600;cursor:pointer;transition:background .15s,transform .08s;
  display:inline-flex;align-items:center;justify-content:center;gap:8px;
}
button:hover{background:#6366f1}
button:active{transform:translateY(1px)}
.foot{
  margin-top:20px;padding-top:16px;border-top:1px solid rgba(255,255,255,.07);
  display:flex;align-items:center;justify-content:center;gap:6px;
  font-size:11.5px;color:#6b7688;
}
</style>
</head>
<body>
<form class="card" method="post" action="/login">
  <div class="brand">
    <div class="mark">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg>
    </div>
    <div>
      <div class="b-name">SPG Growth AaaS</div>
      <div class="b-sub">v3.0 &middot; Multi-Tenant OS</div>
    </div>
  </div>
  <h1>Unlock Workspace</h1>
  <p class="desc">Sign in with your Admin or tenant-scoped Collaborator access password.</p>
  <input type="hidden" name="next_url" value="__NEXT_URL__">
  <label for="pwd">Access Password</label>
  <input id="pwd" type="password" name="password" placeholder="Enter access password" autofocus required>
  <button type="submit">
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
    Sign In
  </button>
  <div class="foot">
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
    HMAC-Signed Sessions &middot; RBAC Enforced
  </div>
</form>
</body>
</html>"""


DASHBOARD_HTML = r"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__BIZ_NAME__ — Growth AaaS</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#090b0f; --bg-elev:#0e1117; --card:#131720; --card-hover:#191f2c;
  --border:rgba(255,255,255,.08); --border-strong:rgba(255,255,255,.15);
  --text:#f3f4f6; --text-2:#cbd5e1; --muted:#8691a4;
  --accent:#6366f1; --accent-soft:rgba(99,102,241,.14); --accent-2:#10b981;
  --btn-bg:#4f46e5; --btn-hover:#6366f1;
  --ok-bg:rgba(16,185,129,.14); --ok-fg:#34d399;
  --err-bg:rgba(244,63,94,.14); --err-fg:#fb7185;
  --warn-bg:rgba(245,158,11,.15); --warn-fg:#fbbf24;
  --info-bg:rgba(56,189,248,.14); --info-fg:#38bdf8;
  --shadow:0 8px 28px rgba(0,0,0,.32);
  --mono:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,monospace;
}
[data-theme="light"]{
  --bg:#f7f9fc; --bg-elev:#ffffff; --card:#ffffff; --card-hover:#f1f5f9;
  --border:#e5e9f0; --border-strong:#cbd5e1;
  --text:#0f172a; --text-2:#334155; --muted:#64748b;
  --accent:#4f46e5; --accent-soft:rgba(79,70,229,.09); --accent-2:#059669;
  --btn-bg:#4f46e5; --btn-hover:#4338ca;
  --ok-bg:#ecfdf5; --ok-fg:#059669;
  --err-bg:#fff1f2; --err-fg:#e11d48;
  --warn-bg:#fffbeb; --warn-fg:#d97706;
  --info-bg:#f0f9ff; --info-fg:#0284c7;
  --shadow:0 1px 3px rgba(15,23,42,.05), 0 4px 16px rgba(15,23,42,.04);
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;overflow-x:hidden}
body{
  font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
  background:var(--bg);color:var(--text);display:flex;min-height:100vh;font-size:13.5px;
  -webkit-font-smoothing:antialiased;
}
a{color:var(--accent);text-decoration:none} a:hover{text-decoration:underline}

/* Sidebar */
.sb-backdrop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:25;backdrop-filter:blur(2px)}
.sb-backdrop.open{display:block}
.sidebar{
  width:256px;flex-shrink:0;background:var(--bg-elev);border-right:1px solid var(--border);
  display:flex;flex-direction:column;position:sticky;top:0;height:100vh;z-index:30;transition:transform .2s ease;
}
.sb-head{padding:16px 14px 14px;border-bottom:1px solid var(--border)}
.sb-brand{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.sb-logo{
  width:32px;height:32px;border-radius:9px;background:linear-gradient(135deg,#6366f1,#10b981);
  display:flex;align-items:center;justify-content:center;color:#fff;flex-shrink:0;
}
.sb-title{font-weight:700;font-size:14px;letter-spacing:-.02em;line-height:1.2}
.sb-role{
  display:inline-flex;align-items:center;margin-top:3px;font-size:10px;font-weight:600;
  letter-spacing:.06em;padding:2px 7px;border-radius:999px;background:var(--ok-bg);color:var(--ok-fg);
  font-family:var(--mono);
}
.sb-role.collab{background:var(--info-bg);color:var(--info-fg)}
.biz-select{
  width:100%;background:var(--card);color:var(--text);border:1px solid var(--border-strong);
  border-radius:8px;padding:7px 10px;font-size:12.5px;font-weight:600;cursor:pointer;outline:none;
}
.biz-select:focus{border-color:var(--accent)}
.sb-nav{flex:1;overflow-y:auto;padding:10px 10px 16px}
.nav-group{
  font-size:10.5px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;
  color:var(--muted);padding:14px 10px 6px;
}
.nav-item{
  display:flex;align-items:center;justify-content:space-between;gap:8px;padding:7px 10px;
  border-radius:8px;color:var(--muted);cursor:pointer;font-weight:500;margin-bottom:2px;
  transition:background .12s,color .12s;font-size:13px;
}
.nav-left{display:flex;align-items:center;gap:9px;min-width:0}
.nav-left svg{flex-shrink:0;opacity:.75}
.nav-item:hover{background:var(--card-hover);color:var(--text)}
.nav-item.active{background:var(--accent-soft);color:var(--accent);font-weight:600}
.nav-item.active svg{opacity:1}
.nav-cnt{
  font-size:11px;font-family:var(--mono);padding:1px 7px;border-radius:999px;
  background:var(--card);color:var(--muted);border:1px solid var(--border);
}
.nav-item.active .nav-cnt{border-color:rgba(99,102,241,.35);color:var(--accent)}
.sb-foot{padding:12px;border-top:1px solid var(--border);display:flex;gap:8px}
.sb-foot button,.sb-foot a{
  flex:1;display:inline-flex;align-items:center;justify-content:center;gap:6px;
  padding:7px 8px;border-radius:8px;border:1px solid var(--border);background:var(--card);
  color:var(--text-2);font-size:12px;font-weight:500;cursor:pointer;transition:background .12s;
}
.sb-foot button:hover,.sb-foot a:hover{background:var(--card-hover);color:var(--text);text-decoration:none}

/* Main */
.main{flex:1;min-width:0;display:flex;flex-direction:column}
.topbar{
  position:sticky;top:0;z-index:20;background:var(--bg-elev);border-bottom:1px solid var(--border);
  padding:12px 24px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;
}
.tb-left{display:flex;align-items:center;gap:12px;min-width:0}
.menu-btn{
  display:none;background:var(--card);border:1px solid var(--border);color:var(--text);
  padding:7px 9px;border-radius:8px;cursor:pointer;align-items:center;justify-content:center;
}
.tb-left h1{margin:0;font-size:16.5px;font-weight:600;letter-spacing:-.02em}
.tb-sub{font-size:12px;color:var(--muted);margin-top:2px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.status-dot{width:7px;height:7px;border-radius:50%;background:#10b981;display:inline-block}
.tb-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.usage-pill{
  font-family:var(--mono);font-size:11.5px;padding:6px 10px;border-radius:8px;
  background:var(--card);border:1px solid var(--border);color:var(--muted);
}
.btn{
  background:var(--btn-bg);color:#fff;border:1px solid transparent;padding:7px 13px;border-radius:8px;
  font-size:12.5px;font-weight:500;cursor:pointer;display:inline-flex;align-items:center;gap:6px;
  transition:background .15s,border-color .15s;white-space:nowrap;
}
.btn:hover{background:var(--btn-hover)}
.btn-ghost{background:var(--card);color:var(--text-2);border:1px solid var(--border-strong)}
.btn-ghost:hover{background:var(--card-hover);color:var(--text)}
.btn-accent{background:linear-gradient(135deg,#4f46e5,#059669);border:0}
.btn-accent:hover{opacity:.92}

.content{padding:24px 28px 48px;max-width:1400px;width:100%}
#toast{
  display:none;margin-bottom:16px;padding:10px 14px;border-radius:10px;
  background:var(--ok-bg);color:var(--ok-fg);border:1px solid rgba(16,185,129,.3);
  font-size:13px;font-weight:500;
}

/* Executive Hero KPI Grid */
.hero-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:16px}
.kpi-hero{
  background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px 20px;
  cursor:pointer;transition:border-color .15s,transform .15s,box-shadow .15s;box-shadow:var(--shadow);
}
.kpi-hero:hover{border-color:rgba(99,102,241,.45);transform:translateY(-1px)}
.kpi-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.kpi-lbl{font-size:12px;font-weight:500;color:var(--muted)}
.kpi-icon{
  width:28px;height:28px;border-radius:8px;background:var(--accent-soft);color:var(--accent);
  display:flex;align-items:center;justify-content:center;
}
.kpi-val{
  font-size:28px;font-weight:700;font-family:var(--mono);font-variant-numeric:tabular-nums;
  letter-spacing:-.03em;color:var(--text);line-height:1.1;
}
.kpi-hint{font-size:11.5px;color:var(--muted);margin-top:8px;display:flex;align-items:center;justify-content:space-between}

/* Secondary Pillar Strip */
.pillar-strip{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:22px}
.pillar-chip{
  display:inline-flex;align-items:center;gap:8px;padding:6px 12px;border-radius:8px;
  background:var(--card);border:1px solid var(--border);color:var(--text-2);font-size:12px;
  font-weight:500;cursor:pointer;transition:border-color .12s,background .12s;
}
.pillar-chip:hover{border-color:var(--accent);background:var(--card-hover)}
.pillar-chip b{font-family:var(--mono);color:var(--text);font-size:12px}

/* Analytics Panels */
.chart-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-bottom:22px}
.panel-card{
  background:var(--card);border:1px solid var(--border);border-radius:12px;padding:20px;
  box-shadow:var(--shadow);
}
.panel-card h3{
  margin:0 0 16px;font-size:14px;font-weight:600;letter-spacing:-.01em;
  display:flex;justify-content:space-between;align-items:center;
}
.bar-row{margin-bottom:12px}
.bar-row:last-child{margin-bottom:0}
.bar-meta{display:flex;justify-content:space-between;align-items:center;font-size:12.5px;margin-bottom:5px}
.bar-meta span{color:var(--text-2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:72%}
.bar-meta b{font-family:var(--mono);font-size:12px;color:var(--text);font-weight:600}
.bar-track{height:6px;border-radius:999px;background:var(--bg);overflow:hidden;border:1px solid var(--border)}
.bar-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,#6366f1,#10b981)}

/* Approval Cards */
.filter-pills{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}
.fpill{
  padding:5px 12px;border-radius:999px;font-size:12px;font-weight:500;cursor:pointer;
  background:var(--card);border:1px solid var(--border);color:var(--muted);
}
.fpill.active,.fpill:hover{border-color:var(--accent);color:var(--accent);background:var(--accent-soft)}
.prop-card{
  background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px 20px;
  margin-bottom:12px;display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap;
  box-shadow:var(--shadow);
}
.prop-meta{font-family:var(--mono);font-size:11px;color:var(--muted);margin-top:6px}
.prop-pre{
  margin:10px 0 0;padding:10px 12px;background:var(--bg);border:1px solid var(--border);
  border-radius:8px;font-family:var(--mono);font-size:11.5px;color:var(--text-2);
  overflow:auto;max-height:150px;
}

/* Toolbar & Tables */
.toolbar{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:14px}
.tb-filters{display:flex;gap:8px;align-items:center;flex-wrap:wrap;flex:1;min-width:200px}
.search-wrap{position:relative;flex:1;min-width:200px;max-width:380px}
.search-wrap svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--muted);pointer-events:none}
.search-inp{
  width:100%;background:var(--card);color:var(--text);border:1px solid var(--border-strong);
  border-radius:8px;padding:8px 12px 8px 34px;font-size:13px;outline:none;
}
.search-inp:focus{border-color:var(--accent)}
select.flt,input.fld{
  background:var(--card);color:var(--text);border:1px solid var(--border-strong);
  border-radius:8px;padding:8px 10px;font-size:12.5px;outline:none;
}
select.flt:focus,input.fld:focus{border-color:var(--accent)}
.tbl-wrap{
  background:var(--card);border:1px solid var(--border);border-radius:12px;
  overflow:auto;max-height:70vh;box-shadow:var(--shadow);
}
table{width:100%;border-collapse:collapse;font-size:12.5px}
thead th{
  position:sticky;top:0;z-index:2;background:var(--bg-elev);color:var(--muted);
  font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;
  padding:11px 14px;border-bottom:1px solid var(--border);text-align:left;cursor:pointer;white-space:nowrap;
}
thead th:hover{color:var(--text)}
tbody td{
  padding:11px 14px;border-bottom:1px solid var(--border);vertical-align:middle;
  max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--text-2);
}
tbody tr:hover{background:var(--card-hover)}
.pill{
  display:inline-flex;align-items:center;padding:2px 8px;border-radius:999px;font-size:11px;
  font-weight:600;background:var(--info-bg);color:var(--info-fg);
}
.pill.ok{background:var(--ok-bg);color:var(--ok-fg)}
.pill.warn{background:var(--warn-bg);color:var(--warn-fg)}
.pill.err{background:var(--err-bg);color:var(--err-fg)}

/* AI Slide-Over Drawer */
.drawer-backdrop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:50;backdrop-filter:blur(2px)}
.drawer-backdrop.open{display:block}
.drawer{
  position:fixed;top:0;right:0;width:430px;max-width:100vw;height:100vh;background:var(--bg-elev);
  border-left:1px solid var(--border);z-index:60;display:flex;flex-direction:column;
  transform:translateX(100%);transition:transform .22s ease;box-shadow:-16px 0 48px rgba(0,0,0,.45);
}
.drawer.open{transform:translateX(0)}
.dr-head{padding:16px 18px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center}
.dr-chips{padding:10px 16px;display:flex;gap:6px;flex-wrap:wrap;border-bottom:1px solid var(--border)}
.chip{
  font-size:11.5px;padding:5px 10px;border-radius:999px;background:var(--card);
  border:1px solid var(--border);color:var(--muted);cursor:pointer;transition:border-color .12s,color .12s;
}
.chip:hover{border-color:var(--accent);color:var(--text)}
.dr-log{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.msg-u{
  align-self:flex-end;background:var(--btn-bg);color:#fff;padding:9px 13px;
  border-radius:12px 12px 2px 12px;max-width:85%;line-height:1.45;font-size:13px;
}
.msg-a{
  align-self:flex-start;background:var(--card);border:1px solid var(--border);color:var(--text);
  padding:10px 13px;border-radius:12px 12px 12px 2px;max-width:90%;line-height:1.5;
  white-space:pre-wrap;font-size:13px;
}
.dr-foot{padding:14px 16px;border-top:1px solid var(--border);display:flex;flex-direction:column;gap:8px}
.dr-row{display:flex;gap:8px}
.mic-btn.listening{background:#e11d48;color:#fff;border-color:#e11d48}

/* Detail Modal */
.modal-bg{display:none;position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:70;align-items:center;justify-content:center;padding:20px;backdrop-filter:blur(2px)}
.modal-bg.open{display:flex}
.modal-box{
  background:var(--bg-elev);border:1px solid var(--border-strong);border-radius:14px;width:100%;
  max-width:780px;max-height:85vh;overflow-y:auto;padding:24px 26px;box-shadow:0 24px 64px rgba(0,0,0,.55);
}
.kv-row{display:grid;grid-template-columns:150px 1fr;gap:10px;padding:9px 0;border-bottom:1px solid var(--border);font-size:13px}
.kv-row.kv-block{display:block;padding:14px 0}
.kv-row.kv-block .kv-k{margin-bottom:8px}
.kv-k{color:var(--muted);font-weight:600;text-transform:uppercase;font-size:10.5px;letter-spacing:.05em}
.kv-v{word-break:break-word;white-space:pre-wrap;color:var(--text)}
.md-doc{background:var(--bg);border:1px solid var(--border);border-radius:10px;padding:16px 18px;line-height:1.65;font-size:13.5px;color:var(--text-2);white-space:normal}
.md-doc h1{font-size:17px;font-weight:700;color:var(--text);margin:0 0 10px;letter-spacing:-.01em}
.md-doc h2{font-size:14.5px;font-weight:600;color:var(--text);margin:16px 0 8px;padding-bottom:4px;border-bottom:1px solid var(--border)}
.md-doc h3{font-size:13.5px;font-weight:600;color:var(--text);margin:12px 0 6px}
.md-doc p{margin:0 0 8px}
.md-doc ul,.md-doc ol{margin:4px 0 10px;padding-left:20px}
.md-doc li{margin-bottom:5px}
.md-doc strong{color:var(--text);font-weight:600}

/* Guide Grid */
.guide-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px;margin:16px 0 20px}
.guide-card{background:var(--bg);border:1px solid var(--border);border-radius:10px;padding:16px;line-height:1.6;font-size:13px;color:var(--text-2)}
.guide-card b{color:var(--text)}
code{font-family:var(--mono);background:var(--accent-soft);color:var(--accent);padding:1px 5px;border-radius:5px;font-size:11.5px}

@media(max-width:1100px){
  .hero-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  .chart-grid{grid-template-columns:1fr}
}
@media(max-width:900px){
  .sidebar{position:fixed;left:0;top:0;transform:translateX(-100%)}
  .sidebar.open{transform:translateX(0)}
  .menu-btn{display:inline-flex}
  .topbar{padding:12px 16px}
  .content{padding:16px 14px 36px}
  .usage-pill{display:none}
}
@media(max-width:540px){
  .hero-kpis{grid-template-columns:1fr}
  .kv-row{grid-template-columns:1fr}
}
</style>
</head>
<body>

<div class="sb-backdrop" id="sbBackdrop" onclick="toggleSidebar(false)"></div>
<aside class="sidebar" id="sidebar">
  <div class="sb-head">
    <div class="sb-brand">
      <div class="sb-logo">
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg>
      </div>
      <div>
        <div class="sb-title">Growth AaaS</div>
        <span class="sb-role __ROLE_CLASS__">__ROLE_UPPER__</span>
      </div>
    </div>
    <form method="get">
      <select class="biz-select" name="business" aria-label="Select business" onchange="this.form.submit()">__BIZ_OPTIONS__</select>
    </form>
  </div>

  <nav class="sb-nav" id="sbNav">
    <div class="nav-group">Executive &amp; AaaS</div>
    <div class="nav-item active" data-tab="overview" onclick="openSection('overview',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>Overview</span>
    </div>
    <div class="nav-item" data-tab="approvals" onclick="openSection('approvals',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>Approval Inbox</span>
      <span class="nav-cnt" id="cnt_agent_proposals">0</span>
    </div>
    <div class="nav-item" data-tab="external_events" onclick="openSection('external_events',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>External Events</span>
      <span class="nav-cnt" id="cnt_external_events">0</span>
    </div>

    <div class="nav-group">Pipeline &amp; Revenue</div>
    <div class="nav-item" data-tab="prospects" onclick="openSection('prospects',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>CRM / Prospects</span>
      <span class="nav-cnt" id="cnt_prospects">-</span>
    </div>
    <div class="nav-item" data-tab="interactions" onclick="openSection('interactions',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>Interactions</span>
      <span class="nav-cnt" id="cnt_interactions">-</span>
    </div>
    <div class="nav-item" data-tab="proposals_quotes" onclick="openSection('proposals_quotes',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>Quotes &amp; Deals</span>
      <span class="nav-cnt" id="cnt_proposals_quotes">-</span>
    </div>
    __ADMIN_PIPELINE_NAV__

    <div class="nav-group">Growth &amp; Demand</div>
    <div class="nav-item" data-tab="seo_audits" onclick="openSection('seo_audits',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>SEO &amp; GEO Audits</span>
      <span class="nav-cnt" id="cnt_seo_audits">-</span>
    </div>
    <div class="nav-item" data-tab="gsc_wins" onclick="openSection('gsc_wins',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>GSC Quick Wins</span>
      <span class="nav-cnt" id="cnt_gsc_metrics">-</span>
    </div>
    <div class="nav-item" data-tab="cro_experiments" onclick="openSection('cro_experiments',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 3h6"/><path d="M10 3v6l-4 8a2 2 0 0 0 1.8 3h8.4a2 2 0 0 0 1.8-3l-4-8V3"/></svg>CRO Experiments</span>
      <span class="nav-cnt" id="cnt_cro_experiments">-</span>
    </div>
    <div class="nav-item" data-tab="content_pipeline" onclick="openSection('content_pipeline',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>Content Pipeline</span>
      <span class="nav-cnt" id="cnt_content_pipeline">-</span>
    </div>
    <div class="nav-item" data-tab="social_posts" onclick="openSection('social_posts',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>Social Calendar</span>
      <span class="nav-cnt" id="cnt_social_posts">-</span>
    </div>
    <div class="nav-item" data-tab="market_intel" onclick="openSection('market_intel',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>Market Intel</span>
      <span class="nav-cnt" id="cnt_market_intel">-</span>
    </div>

    <div class="nav-group">System</div>
    <div class="nav-item" data-tab="guide" onclick="openSection('guide',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>Guide &amp; Rules</span>
    </div>
    <div class="nav-item" data-tab="connect" onclick="openSection('connect',this)">
      <span class="nav-left"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>Channels &amp; Keys</span>
    </div>
    __ADMIN_SYSTEM_NAV__
  </nav>

  <div class="sb-foot">
    <button onclick="toggleTheme()" id="themeBtn" type="button">Light Mode</button>
    <a href="/logout">Lock</a>
  </div>
</aside>

<div class="main">
  <header class="topbar">
    <div class="tb-left">
      <button class="menu-btn" type="button" aria-label="Toggle menu" onclick="toggleSidebar(true)">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
      </button>
      <div>
        <h1 id="pageTitle">__BIZ_NAME__ — Overview</h1>
        <div class="tb-sub">
          <span class="status-dot"></span>
          <span>__BIZ_MODEL__</span> &middot; <a href="__BIZ_WEBSITE__" target="_blank" rel="noopener">__BIZ_WEBSITE__</a>
        </div>
      </div>
    </div>
    <div class="tb-actions">
      <span class="usage-pill" id="usageBadge">AI Spend: $0.00</span>
      <button class="btn btn-ghost" type="button" onclick="runAudit()">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        Run SEO Audit
      </button>
      <button class="btn btn-accent" type="button" onclick="toggleDrawer(true)">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/></svg>
        AI Growth Agent
      </button>
    </div>
  </header>

  <main class="content">
    <div id="toast" role="status"></div>
    <div id="view">Loading workspace...</div>
  </main>
</div>

<!-- Row Detail Modal -->
<div class="modal-bg" id="rowModal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-box">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px">
      <h3 style="margin:0;font-size:15.5px;font-weight:600" id="modalTitle">Record Details</h3>
      <button class="btn btn-ghost" type="button" style="padding:5px 10px" onclick="document.getElementById('rowModal').classList.remove('open')">Close</button>
    </div>
    <div id="modalBody"></div>
  </div>
</div>

<!-- Slide-Over AI Voice & Chat Drawer -->
<div class="drawer-backdrop" id="drawerBackdrop" onclick="toggleDrawer(false)"></div>
<section class="drawer" id="aiDrawer" aria-label="AI Growth Agent">
  <div class="dr-head">
    <div>
      <div style="font-weight:600;font-size:14.5px">AI Growth Agent (__BIZ_NAME__)</div>
      <div style="font-size:11.5px;color:var(--muted)" id="callStatus">Live DB context &middot; Guardrails &amp; Spend Cap Active</div>
    </div>
    <button class="btn btn-ghost" type="button" style="padding:5px 10px" onclick="toggleDrawer(false)">Close</button>
  </div>
  <div class="dr-chips">
    <span class="chip" onclick="quickAsk('Summarize my top 5 pipeline priorities today.')">Pipeline priorities</span>
    <span class="chip" onclick="quickAsk('Which prospects need follow-up right now?')">Follow-ups due</span>
    <span class="chip" onclick="quickAsk('Give me the top SEO and CRO quick wins.')">SEO &amp; CRO wins</span>
    <span class="chip" onclick="quickAsk('Summarize upcoming scheduled social posts.')">Social schedule</span>
  </div>
  <div class="dr-log" id="chatLog">
    <div class="msg-a">Ready. Ask anything about <b>__BIZ_NAME__</b> CRM, SEO, CRO, approvals, or social calendar.</div>
  </div>
  <div class="dr-foot">
    <div class="dr-row">
      <button class="btn btn-ghost mic-btn" type="button" id="micBtn" onclick="startVoice()">Speak</button>
      <input class="fld" id="chatInput" style="flex:1" placeholder="Ask your Growth Agent..." onkeydown="if(event.key==='Enter')sendChat()">
      <button class="btn" type="button" onclick="sendChat()">Send</button>
    </div>
    <label style="font-size:12px;color:var(--muted);display:flex;align-items:center;gap:6px;cursor:pointer">
      <input type="checkbox" id="voiceReply" checked> Spoken Voice Reply (OpenAI TTS)
    </label>
  </div>
</section>

<script>
const SLUG = "__BIZ_SLUG__";
const BIZ_NAME = "__BIZ_NAME__";
const IS_ADMIN = __IS_ADMIN__;
const IS_SUPER_ADMIN = __IS_SUPER_ADMIN__;
let SUMMARY_CACHE = null;
let ANALYTICS_CACHE = null;
let TABLE_ROWS = [];
let TABLE_COLS = [];
let CURRENT_TAB = "overview";
let SORT_COL = null;
let SORT_ASC = true;
let APPROVAL_FILTER = "all";

function toggleSidebar(open){
  document.getElementById('sidebar').classList.toggle('open', open);
  document.getElementById('sbBackdrop').classList.toggle('open', open);
}

(function(){
  const saved = localStorage.getItem('growth_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  document.getElementById('themeBtn').innerText = saved === 'dark' ? 'Light Mode' : 'Dark Mode';
})();
function toggleTheme(){
  const cur = document.documentElement.getAttribute('data-theme');
  const next = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('growth_theme', next);
  document.getElementById('themeBtn').innerText = next === 'dark' ? 'Light Mode' : 'Dark Mode';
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
    a.innerText = r.reply || r.detail || 'No response.';
    box.scrollTop = box.scrollHeight;
    refreshUsage();
    const speakToggle = document.getElementById('voiceReply');
    if(speakToggle && speakToggle.checked && r.reply && !r.guardrail_blocked){
      const audioRes = await fetch(`/api/${SLUG}/tts`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message:r.reply})});
      if(audioRes.ok){ const blob = await audioRes.blob(); new Audio(URL.createObjectURL(blob)).play(); }
    }
  } catch(e){ a.innerText = 'Connection error.'; }
}

function startVoice(){
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!SR){ showToast('Voice input requires Chrome or Edge.'); return; }
  const btn = document.getElementById('micBtn');
  const rec = new SR(); rec.lang = 'en-US';
  btn.classList.add('listening'); btn.innerText = 'Listening...';
  rec.onresult = (e)=>{ btn.classList.remove('listening'); btn.innerText = 'Speak'; document.getElementById('chatInput').value = e.results[0][0].transcript; sendChat(); };
  rec.onerror = ()=>{ btn.classList.remove('listening'); btn.innerText = 'Speak'; };
  rec.onend = ()=>{ btn.classList.remove('listening'); btn.innerText = 'Speak'; };
  rec.start();
}

async function refreshCounts(){
  SUMMARY_CACHE = await fetch(`/api/${SLUG}/summary`).then(x=>x.json());
  Object.entries(SUMMARY_CACHE.counts || {}).forEach(([k,v])=>{
    const el = document.getElementById('cnt_' + k);
    if(el) el.innerText = v;
  });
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

async function runAudit(){
  showToast('Running live SEO/GEO crawl on website...');
  const r = await fetch(`/api/${SLUG}/actions/run-seo-audit`, {method:'POST'}).then(x=>x.json());
  showToast(`Audit complete: ${r.pages_checked} pages checked, ${r.new_issues_logged} new issues logged.`);
  await refreshCounts();
  if(CURRENT_TAB === 'overview' || CURRENT_TAB === 'seo_audits') openSection(CURRENT_TAB);
}

function escapeHtml(s){
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function renderBarChart(title, items){
  if(!items || !items.length){
    return `<div class="panel-card"><h3><span>${title}</span><span style="font-size:11.5px;color:var(--muted);font-weight:500">0 total</span></h3><div style="color:var(--muted);font-size:12.5px">No data recorded yet.</div></div>`;
  }
  const total = items.reduce((a,b)=>a+b.count, 0) || 1;
  const maxVal = Math.max(...items.map(i=>i.count), 1);
  return `<div class="panel-card"><h3><span>${title}</span><span style="font-size:11.5px;color:var(--muted);font-family:var(--mono);font-weight:500">${total} total</span></h3>` +
    items.map(i=>{
      const pct = Math.round((i.count / total) * 100);
      return `<div class="bar-row"><div class="bar-meta"><span>${escapeHtml(i.label || 'Unspecified')}</span><b>${i.count} <span style="color:var(--muted);font-weight:400">(${pct}%)</span></b></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, Math.round((i.count/maxVal)*100))}%"></div></div></div>`;
    }).join('') + `</div>`;
}

function pillClass(val){
  const v = String(val || '').toLowerCase();
  if(['published','verified','won','winner','responded','accepted','fixed','executed'].includes(v)) return 'pill ok';
  if(['scheduled','contacted','in progress','running','ready','drafted','negotiating','proposed'].includes(v)) return 'pill warn';
  if(['bounced','lost','declined','discarded','open','critical','rejected','uncertain'].includes(v)) return 'pill err';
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
  if((col.includes('url') || col === 'website') && s.startsWith('http')) return `<a href="${escapeHtml(s)}" target="_blank" rel="noopener">${escapeHtml(s.replace(/^https?:\/\//,''))}</a>`;
  return `<span title="${escapeHtml(s)}">${escapeHtml(s)}</span>`;
}

async function updateStatus(table, id, status){
  await fetch(`/api/${SLUG}/${table}/${id}`, {method:'PATCH', headers:{'Content-Type':'application/json'}, body:JSON.stringify({status})});
  showToast(`Updated #${id} -> ${status}`);
  refreshCounts();
}

function renderMarkdown(raw){
  const lines = escapeHtml(raw ?? '').split(/\r?\n/);
  let out = [], inUl = false, inOl = false;
  const closeLists = ()=>{
    if(inUl){ out.push('</ul>'); inUl = false; }
    if(inOl){ out.push('</ol>'); inOl = false; }
  };
  const inlineFmt = (s)=> s
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>');

  for(const line of lines){
    const t = line.trim();
    if(!t){ closeLists(); continue; }
    if(t.startsWith('### ')){ closeLists(); out.push(`<h3>${inlineFmt(t.slice(4))}</h3>`); continue; }
    if(t.startsWith('## ')){ closeLists(); out.push(`<h2>${inlineFmt(t.slice(3))}</h2>`); continue; }
    if(t.startsWith('# ')){ closeLists(); out.push(`<h1>${inlineFmt(t.slice(2))}</h1>`); continue; }
    if(/^[-*]\s+/.test(t)){
      if(inOl){ out.push('</ol>'); inOl = false; }
      if(!inUl){ out.push('<ul>'); inUl = true; }
      out.push(`<li>${inlineFmt(t.replace(/^[-*]\s+/,''))}</li>`);
      continue;
    }
    if(/^\d+\.\s+/.test(t)){
      if(inUl){ out.push('</ul>'); inUl = false; }
      if(!inOl){ out.push('<ol>'); inOl = true; }
      out.push(`<li>${inlineFmt(t.replace(/^\d+\.\s+/,''))}</li>`);
      continue;
    }
    closeLists();
    out.push(`<p>${inlineFmt(t)}</p>`);
  }
  closeLists();
  return `<div class="md-doc">${out.join('')}</div>`;
}

function openRowModal(idx){
  const row = window._LAST_FILTERED[idx];
  if(!row) return;
  document.getElementById('modalTitle').innerText = `${CURRENT_TAB.replace(/_/g,' ').toUpperCase()} #${row.id ?? idx+1}`;
  const richKeys = new Set(['summary','body','notes','copy','recommendation','hypothesis','change_summary']);
  document.getElementById('modalBody').innerHTML = Object.entries(row).map(([k,v])=>{
    const str = String(v ?? '');
    const isRich = richKeys.has(k) || str.includes('\n') || str.length > 140;
    if(isRich && str.trim()){
      return `<div class="kv-row kv-block"><div class="kv-k">${escapeHtml(k.replace(/_/g,' '))}</div>${renderMarkdown(str)}</div>`;
    }
    return `<div class="kv-row"><div class="kv-k">${escapeHtml(k.replace(/_/g,' '))}</div><div class="kv-v">${escapeHtml(str)}</div></div>`;
  }).join('');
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
  if(cntEl) cntEl.innerText = `${rows.length} / ${TABLE_ROWS.length} records`;
  const tbody = document.getElementById('tblBody');
  if(!tbody) return;
  if(!rows.length){
    tbody.innerHTML = `<tr><td colspan="${TABLE_COLS.length}" style="text-align:center;padding:28px;color:var(--muted)">No matching records.</td></tr>`;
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
  const rows = window._LAST_FILTERED || TABLE_ROWS;
  const csv = [cols.join(','), ...rows.map(r=>cols.map(c=>`"${String(r[c]??'').replace(/"/g,'""')}"`).join(','))].join('\n');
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
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast('Saved: ' + (r.saved || []).join(', '));
  openSection('connect');
}

async function saveOrgConnector(channel){
  const inputs = document.querySelectorAll(`[data-org-ch="${channel}"]`);
  const fields = {};
  inputs.forEach(el => { fields[el.dataset.orgKey] = (el.value || '').trim(); });
  const r = await fetch(`/api/${SLUG}/connectors/${encodeURIComponent(channel)}`, {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({fields})
  }).then(x=>x.json());
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast(`Saved ${channel} for ${SLUG} (encrypted).`);
  openSection('connect');
}

async function testOrgConnector(channel){
  const r = await fetch(`/api/${SLUG}/connectors/${encodeURIComponent(channel)}/test`, {method:'POST'}).then(x=>x.json());
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast(`${channel}: ${r.ok ? 'OK' : 'Failed'} — ${r.note || ''}`);
  openSection('connect');
}

async function disconnectOrgConnector(channel){
  if(!confirm(`Disconnect ${channel} from ${SLUG}?`)) return;
  const r = await fetch(`/api/${SLUG}/connectors/${encodeURIComponent(channel)}`, {method:'DELETE'}).then(x=>x.json());
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast(`Disconnected ${channel}.`);
  openSection('connect');
}

async function submitQuickProspect(){
  const company = (document.getElementById('qp_company')?.value || '').trim();
  const pid = (document.getElementById('qp_id')?.value || '').trim();
  if(!company && !pid){ showToast('Enter a Company name or existing Prospect ID.'); return; }
  const payload = {
    prospect_id: pid ? Number(pid) : null,
    company,
    country: (document.getElementById('qp_country')?.value || '').trim(),
    contact_person: (document.getElementById('qp_contact')?.value || '').trim(),
    email: (document.getElementById('qp_email')?.value || '').trim(),
    phone: (document.getElementById('qp_phone')?.value || '').trim(),
    website: (document.getElementById('qp_website')?.value || '').trim(),
    stage: document.getElementById('qp_stage')?.value || 'New',
    tier: document.getElementById('qp_tier')?.value || 'A',
    next_followup: (document.getElementById('qp_followup')?.value || '').trim(),
    notes: (document.getElementById('qp_notes')?.value || '').trim(),
  };
  const r = await fetch(`/api/${SLUG}/prospects`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)}).then(x=>x.json());
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast(`Prospect #${r.id} (${r.company}) ${r.action}!`);
  openSection('prospects');
}

async function submitQuickInteraction(){
  const channel = (document.getElementById('qi_channel')?.value || '').trim();
  const body = (document.getElementById('qi_body')?.value || '').trim();
  if(!channel || !body){ showToast('Enter both Channel and Message/Summary.'); return; }
  const pid = (document.getElementById('qi_pid')?.value || '').trim();
  const payload = {
    prospect_id: pid ? Number(pid) : null,
    company: (document.getElementById('qi_company')?.value || '').trim(),
    channel,
    direction: document.getElementById('qi_dir')?.value || 'outbound',
    subject: (document.getElementById('qi_subject')?.value || '').trim(),
    body,
    new_stage: (document.getElementById('qi_stage')?.value || '').trim(),
    next_followup: (document.getElementById('qi_followup')?.value || '').trim(),
    agent_model: 'web-ui',
  };
  const r = await fetch(`/api/${SLUG}/interactions`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)}).then(x=>x.json());
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast(`Interaction #${r.id} logged (${r.channel}).`);
  openSection('interactions');
}

async function createOrg(){
  const slug = (document.getElementById('org_slug')?.value || '').trim().toLowerCase();
  const name = (document.getElementById('org_name')?.value || '').trim();
  if(!slug || !name){ showToast('Enter both Organization Slug and Name.'); return; }
  const payload = {
    slug,
    name,
    business_model: document.getElementById('org_model')?.value || 'deeptech_consultancy_software',
    website: (document.getElementById('org_website')?.value || '').trim(),
    email: (document.getElementById('org_email')?.value || '').trim(),
    forbidden_public_terms: (document.getElementById('org_forbidden')?.value || '').split(',').map(s=>s.trim()).filter(Boolean),
    excluded_countries: (document.getElementById('org_excluded')?.value || '').split(',').map(s=>s.trim()).filter(Boolean),
    initial_account_password: (document.getElementById('org_pwd')?.value || '').trim(),
    initial_account_role: document.getElementById('org_role')?.value || 'admin',
  };
  const r = await fetch('/api/admin/organizations', {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)
  }).then(x=>x.json());
  if(r.detail){ showToast('Error: ' + r.detail); return; }
  showToast(`Organization '${r.name}' (${r.slug}) created!` + (r.account_created ? ' Tenant-locked login added.' : ''));
  setTimeout(()=>{ window.location.href = '/?business=' + encodeURIComponent(r.slug); }, 800);
}

async function approveProposal(id, hash){
  const r = await fetch(`/api/${SLUG}/agent/proposals/${id}/approve`, {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({expected_payload_hash: hash})
  }).then(x=>x.json());
  if(r.detail){ showToast('Approval failed: ' + r.detail); return; }
  showToast(`Proposal #${id} approved and executed.`);
  await refreshCounts();
  openSection('approvals');
}

async function rejectProposal(id){
  const r = await fetch(`/api/${SLUG}/agent/proposals/${id}/reject`, {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({reason: 'Rejected by admin in Approval Inbox'})
  }).then(x=>x.json());
  if(r.detail){ showToast('Rejection failed: ' + r.detail); return; }
  showToast(`Proposal #${id} rejected.`);
  await refreshCounts();
  openSection('approvals');
}

function setApprovalFilter(status){
  APPROVAL_FILTER = status;
  openSection('approvals');
}

async function openSection(tab, navEl){
  CURRENT_TAB = tab;
  SORT_COL = null;
  toggleSidebar(false);
  document.querySelectorAll('.nav-item').forEach(n=>n.classList.remove('active'));
  const targetNav = navEl || document.querySelector(`.nav-item[data-tab="${tab}"]`);
  if(targetNav) targetNav.classList.add('active');

  const labelMap = {
    overview:'Overview & Analytics', approvals:'AaaS Approval Inbox', external_events:'External Events (MCP / Webhooks)', prospects:'CRM / Prospects', interactions:'Interactions',
    proposals_quotes:'Quotes & Deals', suppliers_internal:'Suppliers (Admin)', supplier_quotes:'Supplier Quotes (Admin)',
    freight_rates:'Freight Rates (Admin)', seo_audits:'SEO & GEO Audits', gsc_wins:'GSC Quick Wins',
    cro_experiments:'CRO Experiments', content_pipeline:'Content Pipeline', social_posts:'Social Calendar',
    market_intel:'Market Intel', guide:'Guide & Compliance Rules', connect:'Channels & Keys', orgs:'Organizations & Accounts'
  };
  document.getElementById('pageTitle').innerText = `${BIZ_NAME} — ${labelMap[tab] || tab}`;
  const view = document.getElementById('view');
  view.innerHTML = '<div class="panel-card" style="color:var(--muted)">Loading...</div>';

  if(tab === 'orgs'){
    const b = await fetch('/api/businesses').then(x=>x.json());
    const list = b.businesses || [];
    const orgCards = list.map(o => `
      <div class="prop-card" style="margin-bottom:10px">
        <div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <b>${escapeHtml(o.name)}</b>
            <span class="pill">${escapeHtml(o.slug)}</span>
            <span class="pill ok">${escapeHtml(o.business_model)}</span>
          </div>
          <div class="prop-meta">${escapeHtml(o.website || 'No website set')} &middot; Modules: ${escapeHtml((o.active_modules || []).join(', '))}</div>
        </div>
        <div><a class="btn btn-ghost" href="/?business=${encodeURIComponent(o.slug)}">Open Workspace</a></div>
      </div>`).join('');
    view.innerHTML = `
      <div class="panel-card" style="margin-bottom:16px">
        <h3>Create New Organization (Admin Only)</h3>
        <div style="color:var(--muted);font-size:12.5px;margin-bottom:14px">Creates an isolated organization directory, initializes its SQLite WAL / PostgreSQL database, and optionally issues a tenant-locked client password.</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px">
          <input class="fld" id="org_slug" placeholder="Slug (e.g. acme_corp — lowercase)">
          <input class="fld" id="org_name" placeholder="Organization Name (e.g. Acme Corp)">
          <select class="flt" id="org_model">
            <option value="deeptech_consultancy_software">deeptech_consultancy_software</option>
            <option value="b2b_physical_export">b2b_physical_export</option>
            <option value="saas_product">saas_product</option>
            <option value="agency">agency</option>
          </select>
          <input class="fld" id="org_website" placeholder="Website (https://...)">
          <input class="fld" id="org_email" placeholder="Contact Email">
          <input class="fld" id="org_forbidden" placeholder="Forbidden terms (comma-separated)">
          <input class="fld" id="org_excluded" placeholder="Excluded countries (comma-separated)">
          <input class="fld" id="org_pwd" type="password" placeholder="Optional initial account password">
          <select class="flt" id="org_role">
            <option value="admin">Org Admin (can approve actions)</option>
            <option value="collaborator">Collaborator (read &amp; propose)</option>
          </select>
        </div>
        <button class="btn" type="button" style="margin-top:14px" onclick="createOrg()">Create Organization</button>
      </div>
      <div class="panel-card">
        <h3>Active Organizations (${list.length})</h3>
        ${orgCards || '<div style="color:var(--muted)">No organizations yet.</div>'}
      </div>`;
    return;
  }

  if(tab === 'approvals'){
    const r = await fetch(`/api/${SLUG}/agent/proposals`).then(x=>x.json());
    const allRows = r.rows || [];
    const rows = APPROVAL_FILTER === 'all' ? allRows : allRows.filter(p => p.status === APPROVAL_FILTER);
    const pills = ['all','proposed','executed','rejected','uncertain'].map(st=>
      `<button class="fpill ${APPROVAL_FILTER===st?'active':''}" type="button" onclick="setApprovalFilter('${st}')">${st.toUpperCase()} (${st==='all'?allRows.length:allRows.filter(x=>x.status===st).length})</button>`
    ).join('');
    const cards = rows.length ? rows.map(p => {
      const cls = pillClass(p.status);
      const actions = (IS_ADMIN && p.status === 'proposed')
        ? `<div style="display:flex;gap:8px">
             <button class="btn" type="button" onclick="approveProposal(${p.id}, '${escapeHtml(p.payload_hash)}')">Approve &amp; Execute</button>
             <button class="btn btn-ghost" type="button" onclick="rejectProposal(${p.id})">Reject</button>
           </div>`
        : `<span class="${cls}">${escapeHtml(p.status)}</span>`;
      return `<div class="prop-card">
        <div style="flex:1;min-width:240px">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <span class="${cls}">${escapeHtml(p.status)}</span>
            <b>${escapeHtml(p.tool_name)}</b>
            <span style="color:var(--muted);font-size:12.5px">${escapeHtml(p.summary || '')}</span>
          </div>
          <div class="prop-meta">key=${escapeHtml(p.idempotency_key)} &middot; hash=${escapeHtml((p.payload_hash || '').slice(0,12))} &middot; by ${escapeHtml(p.requested_by || 'agent')} &middot; ${escapeHtml(p.created_at || '')}</div>
          <pre class="prop-pre">${escapeHtml(p.payload_json || '{}')}</pre>
        </div>
        <div>${actions}</div>
      </div>`;
    }).join('') : '<div class="panel-card" style="color:var(--muted)">No matching agent proposals. External actions proposed by Growth agents appear here for human-in-the-loop approval.</div>';
    view.innerHTML = `<div class="panel-card" style="margin-bottom:14px">
      <h3>Human-in-the-Loop Approval Queue</h3>
      <div style="color:var(--muted);font-size:12.5px;margin-bottom:12px">External agent writes (outreach emails, social posts, quotes) are atomically gated by payload hash and idempotency key before execution.</div>
      <div class="filter-pills" style="margin-bottom:0">${pills}</div>
    </div>${cards}`;
    return;
  }

  if(tab === 'overview'){
    if(!SUMMARY_CACHE) await refreshCounts();
    ANALYTICS_CACHE = await fetch(`/api/${SLUG}/analytics`).then(x=>x.json());
    const c = SUMMARY_CACHE.counts || {};
    const heroSpecs = [
      { key:'prospects', label:'Active Prospects', val:c.prospects ?? 0, hint:'Inspect CRM pipeline', tab:'prospects', icon:'<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>' },
      { key:'approvals', label:'Pending Approvals', val:SUMMARY_CACHE.pending_approvals ?? 0, hint:'Human-in-the-loop queue', tab:'approvals', icon:'<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>' },
      { key:'seo', label:'Open SEO / GEO Tasks', val:SUMMARY_CACHE.open_seo_tasks ?? 0, hint:'Technical & AI search', tab:'seo_audits', icon:'<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>' },
      { key:'interactions', label:'Logged Interactions', val:c.interactions ?? 0, hint:'Email, LinkedIn & calls', tab:'interactions', icon:'<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>' }
    ];
    const heroHtml = heroSpecs.map(h=>`
      <div class="kpi-hero" onclick="openSection('${h.tab}')">
        <div class="kpi-top">
          <span class="kpi-lbl">${h.label}</span>
          <span class="kpi-icon"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${h.icon}</svg></span>
        </div>
        <div class="kpi-val">${h.val}</div>
        <div class="kpi-hint"><span>${h.hint}</span><span>&rarr;</span></div>
      </div>`).join('');

    const excludeHero = new Set(['prospects','interactions','agent_proposals']);
    const stripHtml = Object.entries(c).filter(([k])=>!excludeHero.has(k)).map(([k,v])=>{
      const target = k === 'gsc_metrics' ? 'gsc_wins' : k;
      return `<button class="pillar-chip" type="button" onclick="openSection('${target}')"><span>${escapeHtml(k.replace(/_/g,' '))}</span><b>${v}</b></button>`;
    }).join('');

    view.innerHTML = `
      <div class="hero-kpis">${heroHtml}</div>
      <div class="pillar-strip">${stripHtml}</div>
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
      <h3>__BIZ_NAME__ — Operating Guide &amp; Compliance Rules</h3>
      <div style="color:var(--muted);margin-bottom:14px">Web Dashboard, AaaS Approval Queue, Telegram Voice Bot, and mandatory confidentiality guardrails.</div>
      <div class="guide-grid">
        <div class="guide-card"><b>1. AaaS Approval Inbox</b><br>&bull; External writes (outreach emails, social posts, quotes) queue in <b>Approval Inbox</b>.<br>&bull; Approvals are atomically bound to payload hash and idempotency key so duplicates never fire.</div>
        <div class="guide-card"><b>2. Tenant-Scoped Accounts</b><br>&bull; Add <code>password:business_slug</code> under <b>Channels &amp; Keys</b> to issue an account strictly locked to one organization.<br>&bull; Sessions use HMAC-SHA256 signed HttpOnly cookies.</div>
        <div class="guide-card"><b>3. Telegram &amp; Web Voice Agent</b><br>&bull; Open <b>AI Growth Agent</b> in the top right or message your Telegram bot.<br>&bull; Spend is metered per business against the daily cap shown in the top bar.</div>
        <div class="guide-card"><b>4. Mandatory Guardrails</b><br>&bull; <b>Zero OEM / Factory Leaks:</b> Forbidden terms and internal supplier tables are blocked server-side for collaborators.<br>&bull; <b>Your Role:</b> <span class="pill ok">__ROLE_UPPER__</span></div>
      </div>
    </div>`;
    return;
  }

  if(tab === 'connect'){
    const [st, orgConn] = await Promise.all([
      fetch('/api/admin/connectors').then(x=>x.json()).catch(()=>({})),
      fetch(`/api/${SLUG}/connectors`).then(x=>x.json()).catch(()=>({connectors:[], can_edit:false})),
    ]);
    const pills = Object.entries(st.status || {}).map(([k,ok])=>`<span class="pill ${ok?'ok':'err'}" style="margin:3px">${escapeHtml(k)}: ${ok?'Connected':'Not set'}</span>`).join('');

    const canEditOrg = !!orgConn.can_edit;
    const orgCards = (orgConn.connectors || []).map(c => {
      const badgeCls = c.status === 'verified' ? 'ok' : (c.connected ? 'ok' : '');
      const badgeTxt = c.status === 'verified' ? 'Verified' : (c.connected ? 'Configured' : 'Not Connected');
      const fieldsHtml = (c.fields || []).map(f => `
        <div style="margin-bottom:6px">
          <label style="display:block;font-size:11px;color:var(--muted);margin-bottom:2px">${escapeHtml(f.label)}</label>
          <input class="fld" style="width:100%;box-sizing:border-box" data-org-ch="${escapeHtml(c.channel)}" data-org-key="${escapeHtml(f.key)}"
            type="${f.secret ? 'password' : 'text'}"
            value="${escapeHtml(f.value || '')}"
            placeholder="${f.secret && f.has_value ? 'Saved (leave blank to keep)' : escapeHtml(f.label)}"
            ${canEditOrg ? '' : 'disabled'}>
        </div>`).join('');
      const webhookHtml = c.webhook_url
        ? `<div style="font-size:11px;font-family:var(--mono);color:var(--muted);background:var(--bg);padding:6px 8px;border-radius:6px;margin:6px 0;word-break:break-all">Webhook (Observe-Only): ${escapeHtml(c.webhook_url)}</div>`
        : '';
      const noteHtml = c.last_test_note
        ? `<div style="font-size:11.5px;color:var(--muted);margin-top:4px">${escapeHtml(c.last_test_note)}</div>`
        : '';
      const actionsHtml = canEditOrg
        ? `<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap">
             <button class="btn" type="button" onclick="saveOrgConnector('${escapeHtml(c.channel)}')">Save</button>
             <button class="btn btn-ghost" type="button" onclick="testOrgConnector('${escapeHtml(c.channel)}')">Test</button>
             ${c.connected ? `<button class="btn btn-ghost" type="button" style="color:var(--err-fg)" onclick="disconnectOrgConnector('${escapeHtml(c.channel)}')">Disconnect</button>` : ''}
           </div>`
        : '';
      return `<div class="prop-card" style="flex-direction:column;align-items:stretch">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px">
          <div><b>${escapeHtml(c.label)}</b> <span style="font-size:11px;color:var(--muted)">(${escapeHtml(c.category)})</span></div>
          <span class="pill ${badgeCls}">${escapeHtml(badgeTxt)}</span>
        </div>
        ${webhookHtml}
        ${fieldsHtml}
        ${noteHtml}
        ${actionsHtml}
      </div>`;
    }).join('');

    let adminSection = `<div style="padding:12px 14px;border-radius:10px;background:var(--bg);border:1px solid var(--border);color:var(--muted);font-size:12.5px"><b>Tenant Isolation Active:</b> Global platform keys are managed by Super-Admin only. Your organization channels above are encrypted and isolated to <b>${escapeHtml(SLUG)}</b>.</div>`;
    if(IS_SUPER_ADMIN){
      const webCollabHtml = (st.web_collaborators || []).length
        ? st.web_collaborators.map((m,i)=>`<span class="pill" style="margin:3px">Web #${i+1} (${escapeHtml(m)}) <a href="#" style="color:var(--err-fg);margin-left:6px" onclick="removeCollab('web',${i});return false">&times;</a></span>`).join('')
        : '<span style="color:var(--muted)">None yet</span>';
      const tgCollabHtml = (st.telegram_collaborators || []).length
        ? st.telegram_collaborators.map((c,i)=>`<span class="pill" style="margin:3px">${escapeHtml(c)} <a href="#" style="color:var(--err-fg);margin-left:6px" onclick="removeCollab('telegram',${i});return false">&times;</a></span>`).join('')
        : '<span style="color:var(--muted)">None yet</span>';
      adminSection = `
        <h3 style="margin-top:18px">Global Platform Keys &amp; Cross-Org Accounts (Super-Admin Only)</h3>
        <div style="margin-bottom:12px">${pills}</div>
        <div style="display:flex;gap:18px;flex-wrap:wrap;background:var(--bg);padding:12px 14px;border-radius:10px;border:1px solid var(--border);margin-bottom:16px">
          <div><b>Web Collaborators:</b> ${webCollabHtml}</div>
          <div><b>Telegram Collaborators:</b> ${tgCollabHtml}</div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px">
          <input class="fld" id="k_GROWTH_COLLABORATOR_TOKEN" placeholder="Add Web Account (password or password:slug)">
          <input class="fld" id="k_TELEGRAM_ALLOWED_CHAT_IDS" placeholder="Add Telegram User (chat_id:gl or chat_id:spg)">
          <input class="fld" id="k_TELEGRAM_BOT_TOKEN" type="password" placeholder="TELEGRAM_BOT_TOKEN">
          <input class="fld" id="k_TELEGRAM_CHAT_ID" placeholder="TELEGRAM_CHAT_ID (Admin)">
          <input class="fld" id="k_LINKEDIN_ACCESS_TOKEN" type="password" placeholder="LINKEDIN_ACCESS_TOKEN">
          <input class="fld" id="k_LINKEDIN_ORG_URN" placeholder="LINKEDIN_ORG_URN">
          <input class="fld" id="k_META_PAGE_ACCESS_TOKEN" type="password" placeholder="META_PAGE_ACCESS_TOKEN">
          <input class="fld" id="k_META_IG_USER_ID" placeholder="META_IG_USER_ID">
          <input class="fld" id="k_WHATSAPP_PHONE_NUMBER_ID" placeholder="WHATSAPP_PHONE_NUMBER_ID">
          <input class="fld" id="k_WHATSAPP_CLOUD_TOKEN" type="password" placeholder="WHATSAPP_CLOUD_TOKEN">
          <input class="fld" id="k_SMTP_PASS" type="password" placeholder="SMTP_PASS">
        </div>
        <button class="btn" type="button" style="margin-top:14px" onclick="saveKeys()">Save Global Keys &amp; Accounts</button>`;
    }
    view.innerHTML = `<div class="panel-card">
      <h3>Organization Channels — ${escapeHtml(SLUG)} (Encrypted &amp; Tenant-Isolated)</h3>
      <div style="color:var(--muted);font-size:12.5px;margin-bottom:14px">Connect your organization's Social Media, WhatsApp Business, Telegram Alerts, Phone/SMS, and Email channels. All inbound webhooks and IMAP observers run in <b>strictly observe-only mode</b> (zero automatic replies).</div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;margin-bottom:20px">${orgCards}</div>
      <div class="prop-card" style="margin-bottom:16px">
        <div style="flex:1;min-width:260px">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <span class="pill ok">LIVE</span>
            <b>MCP Server (Model Context Protocol — Streamable HTTP)</b>
          </div>
          <div class="prop-meta">Endpoint: https://growth.predictim-globe.com/mcp &middot; Auth: Authorization: Bearer &lt;your-login-password&gt; or X-Growth-Token: &lt;your-login-password&gt;</div>
          <div style="font-size:12px;color:var(--muted);margin:6px 0">CRM &amp; Sync Tools: <code>upsert_prospect</code>, <code>log_interaction</code>, <code>query_table</code>, <code>report_external_activity</code>, <code>propose_external_action</code>, <code>list_external_events</code>. REST Sync: <code>POST /api/${escapeHtml(SLUG)}/prospects</code> &amp; <code>POST /api/${escapeHtml(SLUG)}/interactions</code>.</div>
          <pre class="prop-pre">{
  "mcpServers": {
    "spg-growth-aaas": {
      "url": "https://growth.predictim-globe.com/mcp",
      "headers": { "Authorization": "Bearer &lt;your-org-login-password&gt;" }
    }
  }
}</pre>
        </div>
      </div>
      ${adminSection}
    </div>`;
    return;
  }

  if(tab === 'gsc_wins'){
    const r = await fetch(`/api/${SLUG}/gsc/quick-wins`).then(x=>x.json());
    TABLE_ROWS = r.quick_wins || [];
    if(!TABLE_ROWS.length){ view.innerHTML = '<div class="panel-card" style="color:var(--muted)">No Google Search Console metrics imported yet for this business.</div>'; return; }
    TABLE_COLS = ['dimension_type','dimension_value','impressions','clicks','ctr','position'];
  } else {
    const r = await fetch(`/api/${SLUG}/${tab}?limit=1000`).then(x=>x.json());
    if(r.detail){ view.innerHTML = `<div class="panel-card"><b>Restricted:</b> ${escapeHtml(r.detail)}</div>`; return; }
    TABLE_ROWS = r.rows || [];
    if(!TABLE_ROWS.length){ view.innerHTML = `<div class="panel-card" style="color:var(--muted)">No records yet in <b>${escapeHtml(tab.replace(/_/g,' '))}</b>.</div>`; return; }
    TABLE_COLS = Object.keys(TABLE_ROWS[0]).slice(0, 9);
  }

  const filterKey = TABLE_COLS.find(c=>['stage','status','platform','channel'].includes(c));
  const filterKey2 = TABLE_COLS.find(c=>['country','language','direction','tier','impact'].includes(c) && c !== filterKey);
  const filterVals = filterKey ? [...new Set(TABLE_ROWS.map(r=>r[filterKey]).filter(Boolean))].sort() : [];
  const filterVals2 = filterKey2 ? [...new Set(TABLE_ROWS.map(r=>r[filterKey2]).filter(Boolean))].sort() : [];

  const quickFormHtml = tab === 'prospects' ? `
    <div class="panel-card" style="margin-bottom:14px">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
        <b>Add or Update Prospect (deduplicates by ID or Company Name)</b>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px">
        <input class="fld" id="qp_id" placeholder="Existing ID (optional)">
        <input class="fld" id="qp_company" placeholder="Company Name *">
        <input class="fld" id="qp_country" placeholder="Country">
        <input class="fld" id="qp_contact" placeholder="Contact Person">
        <input class="fld" id="qp_email" placeholder="Email">
        <input class="fld" id="qp_phone" placeholder="Phone / WhatsApp">
        <input class="fld" id="qp_website" placeholder="Website / IG handle">
        <select class="flt" id="qp_stage"><option>New</option><option>Contacted</option><option>Replied</option><option>Responded</option><option>Quoted</option><option>Won</option></select>
        <select class="flt" id="qp_tier"><option value="A">Tier A</option><option value="B">Tier B</option><option value="C">Tier C</option></select>
        <input class="fld" id="qp_followup" placeholder="Next Follow-Up (YYYY-MM-DD)">
        <input class="fld" id="qp_notes" placeholder="Notes (appended if updating)">
      </div>
      <button class="btn" type="button" style="margin-top:10px" onclick="submitQuickProspect()">Save Prospect</button>
    </div>` : (tab === 'interactions' ? `
    <div class="panel-card" style="margin-bottom:14px">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
        <b>Log CRM Interaction (Instagram, WhatsApp, Facebook, Email, Call)</b>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px">
        <input class="fld" id="qi_pid" placeholder="Prospect ID (optional)">
        <input class="fld" id="qi_company" placeholder="Company Name (lookup)">
        <input class="fld" id="qi_channel" placeholder="Channel * (e.g. Instagram DM)" value="Instagram DM">
        <select class="flt" id="qi_dir"><option value="outbound">outbound</option><option value="inbound">inbound</option></select>
        <input class="fld" id="qi_subject" placeholder="Subject / Summary">
        <input class="fld" id="qi_stage" placeholder="Update Stage (optional)">
        <input class="fld" id="qi_followup" placeholder="Next Follow-Up (YYYY-MM-DD)">
        <input class="fld" id="qi_body" placeholder="Message / Interaction Details *">
      </div>
      <button class="btn" type="button" style="margin-top:10px" onclick="submitQuickInteraction()">Log Interaction</button>
    </div>` : '');

  view.innerHTML = `${quickFormHtml}
    <div class="toolbar">
      <div class="tb-filters">
        <div class="search-wrap">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input class="search-inp" id="tblSearch" placeholder="Search ${TABLE_ROWS.length} rows..." oninput="renderFilteredTable()">
        </div>
        ${filterKey ? `<select class="flt" id="tblFilter" data-key="${filterKey}" onchange="renderFilteredTable()"><option value="">All ${filterKey}s</option>${filterVals.map(v=>`<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join('')}</select>` : ''}
        ${filterKey2 ? `<select class="flt" id="tblFilter2" data-key="${filterKey2}" onchange="renderFilteredTable()"><option value="">All ${filterKey2}s</option>${filterVals2.map(v=>`<option value="${escapeHtml(v)}">${escapeHtml(v)}</option>`).join('')}</select>` : ''}
        <button class="btn btn-ghost" type="button" onclick="clearFilters()">Clear</button>
      </div>
      <div style="display:flex;align-items:center;gap:10px">
        <span id="tblCount" style="font-size:12px;font-family:var(--mono);color:var(--muted)"></span>
        <button class="btn btn-ghost" type="button" onclick="exportCsv()">Export CSV</button>
      </div>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr>${TABLE_COLS.map(c=>`<th onclick="sortBy('${c}')">${escapeHtml(c.replace(/_/g,' '))}</th>`).join('')}</tr></thead>
        <tbody id="tblBody"></tbody>
      </table>
    </div>`;
  renderFilteredTable();
}

(async function init(){
  await refreshCounts();
  refreshUsage();
  openSection('overview');
})();
</script>
</body>
</html>"""


def render_login_html(next_url: str) -> str:
    return LOGIN_HTML.replace("__NEXT_URL__", html.escape(next_url, quote=True))


def render_dashboard_html(cfg, slugs: list[str], role: str, is_super_admin: bool = False) -> str:
    options = "".join(
        f'<option value="{html.escape(s, quote=True)}" {"selected" if s == cfg.slug else ""}>{html.escape(s)}</option>'
        for s in slugs
    )
    admin_pipeline_nav = ""
    admin_system_nav = ""
    if role == "admin":
        lock_svg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>'
        admin_pipeline_nav = (
            f'<div class="nav-item" data-tab="suppliers_internal" onclick="openSection(\'suppliers_internal\',this)">'
            f'<span class="nav-left">{lock_svg}Suppliers (OEM)</span><span class="nav-cnt" id="cnt_suppliers_internal">-</span></div>'
            f'<div class="nav-item" data-tab="supplier_quotes" onclick="openSection(\'supplier_quotes\',this)">'
            f'<span class="nav-left">{lock_svg}Supplier Quotes</span><span class="nav-cnt" id="cnt_supplier_quotes">-</span></div>'
            f'<div class="nav-item" data-tab="freight_rates" onclick="openSection(\'freight_rates\',this)">'
            f'<span class="nav-left">{lock_svg}Freight Rates</span><span class="nav-cnt" id="cnt_freight_rates">-</span></div>'
        )
    if is_super_admin:
        org_svg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 21h18"/><path d="M5 21V7l8-4v18"/><path d="M19 21V11l-6-4"/><path d="M9 9h.01"/><path d="M9 13h.01"/><path d="M9 17h.01"/></svg>'
        admin_system_nav = (
            f'<div class="nav-item" data-tab="orgs" onclick="openSection(\'orgs\',this)">'
            f'<span class="nav-left">{org_svg}Organizations</span></div>'
        )
    return (
        DASHBOARD_HTML
        .replace("__BIZ_NAME__", html.escape(cfg.name))
        .replace("__BIZ_SLUG__", html.escape(cfg.slug))
        .replace("__BIZ_MODEL__", html.escape(cfg.business_model))
        .replace("__BIZ_WEBSITE__", html.escape(cfg.website))
        .replace("__BIZ_OPTIONS__", options)
        .replace("__ROLE_UPPER__", "SUPER-ADMIN" if is_super_admin else ("ORG ADMIN" if role == "admin" else "COLLABORATOR"))
        .replace("__ROLE_CLASS__", "" if role == "admin" else "collab")
        .replace("__IS_ADMIN__", "true" if role == "admin" else "false")
        .replace("__IS_SUPER_ADMIN__", "true" if is_super_admin else "false")
        .replace("__ADMIN_PIPELINE_NAV__", admin_pipeline_nav)
        .replace("__ADMIN_SYSTEM_NAV__", admin_system_nav)
    )
