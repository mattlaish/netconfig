"""Presentation helpers and static console assets for NetConfig.

PH-1 extracts presentation-only code from the HTTP dispatcher so routing,
security policy, and rendering can be tested independently.
"""

import hashlib
import html
import os
import re
import time
import urllib.parse

from . import __package_version__

from .users import can as _can

_CSS = """
:root{
  --cg-font-sans:"Noto Sans","Noto Sans TC","Segoe UI","Microsoft JhengHei","PingFang TC",Arial,sans-serif;
  --cg-font-mono:"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
  --cg-text:#17211c;
  --cg-text-muted:#617067;
  --cg-background:#f6f9f7;
  --cg-surface:#ffffff;
  --cg-border:#dce6e0;
  --cg-green:#247a4d;
  --cg-green-dark:#185c39;
  --cg-green-light:#eaf5ef;
  --cg-danger:#b42318;
  --cg-danger-light:#fdecea;
  --cg-warning:#8a5a00;
  --cg-warning-light:#fff6e5;
  --cg-info:#356b50;
  --cg-info-light:#edf5f0;
  --accent:#2762a3;
  --radius:10px;
  --shadow:0 10px 28px rgba(20, 48, 32, .07);
  --solid:var(--cg-green); --solid-hover:var(--cg-green-dark); --surface:var(--cg-surface);
  --text:var(--cg-text); --row-alt:#f8fbf9; --line:#e7efea; --red:var(--cg-danger);
  --red10:var(--cg-danger-light); --grey:var(--cg-text-muted); --border:var(--cg-border);
  --bg:var(--cg-background); --warn:var(--cg-warning); --warn10:var(--cg-warning-light);
  --ok:var(--cg-green); --ok10:var(--cg-green-light); --navy:var(--cg-green-dark);
  --navy90:var(--cg-info); --navy10:var(--cg-green-light); --font:var(--cg-font-sans); --mono:var(--cg-font-mono);
}
html[data-theme="dark"]{
  color-scheme:dark;
  --accent:#79acf0;
  --cg-text:#e8f2ec; --cg-text-muted:#aebdb3; --cg-background:#0f1712; --cg-surface:#18231d;
  --cg-border:#294035; --cg-green:#4bb57a; --cg-green-dark:#7dd39f; --cg-green-light:#1e3127;
  --cg-danger:#ff8c7d; --cg-danger-light:#432722; --cg-warning:#f0c36a; --cg-warning-light:#44361a;
  --cg-info:#6fb28d; --cg-info-light:#20342a; --shadow:none;
  --solid:#214f35; --solid-hover:#2c6946; --surface:var(--cg-surface); --text:var(--cg-text);
  --row-alt:#15201a; --line:#2a3d33; --red:var(--cg-danger); --red10:var(--cg-danger-light);
  --grey:var(--cg-text-muted); --border:var(--cg-border); --bg:var(--cg-background); --warn:var(--cg-warning);
  --warn10:var(--cg-warning-light); --ok:var(--cg-green-dark); --ok10:var(--cg-green-light);
  --navy:var(--cg-green-dark); --navy90:var(--cg-info); --navy10:var(--cg-green-light);
}
*{box-sizing:border-box;margin:0}
html,body{min-height:100vh}
body{background:var(--bg);color:var(--text);font-family:var(--font);font-size:15px;line-height:1.5;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:var(--navy);text-decoration:none}a:hover{text-decoration:underline}
button,input,select,textarea{font:inherit}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:2px solid var(--cg-green);outline-offset:2px}
::selection{background:var(--cg-green-light);color:var(--cg-green-dark)}
[hidden]{display:none!important}
/* topbar */
header{display:flex;justify-content:space-between;align-items:center;gap:18px;background:var(--surface);border-bottom:1px solid var(--border);padding:14px 22px;position:sticky;top:0;z-index:30}
.brand{display:flex;align-items:center;gap:14px;color:var(--navy);font-weight:700;font-size:16px}
.brand .logo{display:inline-flex;align-items:center;justify-content:center;width:38px;height:38px;background:var(--solid);color:#fff;border-radius:10px;font-weight:800;font-size:14px;letter-spacing:.04em;box-shadow:var(--shadow)}
.brand .appname{border-left:1px solid var(--border);padding-left:14px}
.brand span{color:var(--navy)}
.top-right{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-left:auto}
.who{color:var(--grey);font-size:13px;display:inline-flex;align-items:center;gap:6px;text-decoration:none}
.who b{color:var(--navy)}
.role{background:var(--navy10);color:var(--navy);border-radius:999px;padding:2px 8px;font-size:11px;font-weight:700;text-transform:uppercase}
.inline-form{display:inline;margin:0}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 18px}.tab{display:inline-block;padding:8px 12px;border:1px solid var(--border);border-radius:999px;background:var(--surface);font-weight:700}.tab.active{background:var(--solid);color:#fff;border-color:var(--solid)}progress{width:110px;max-width:100%;accent-color:var(--cg-green)}
/* app shell */
.app-shell{display:grid;grid-template-columns:260px minmax(0,1fr);min-height:calc(100vh - 72px)}
.sidebar{background:var(--surface);border-right:1px solid var(--border);padding:18px 16px;position:sticky;top:69px;height:calc(100vh - 69px);overflow:auto}
.sidebar-section-title{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--grey);margin:4px 8px 10px}
.nav-sidebar{display:flex;flex-direction:column;gap:4px}
.nav-sidebar a{display:block;padding:10px 12px;border-radius:10px;color:var(--cg-text);font-size:14px;font-weight:600;border:1px solid transparent}
.nav-sidebar a:hover{background:var(--cg-green-light);color:var(--cg-green-dark);text-decoration:none}
.nav-sidebar a.active{background:var(--solid);color:#fff;box-shadow:var(--shadow)}
.content-shell{min-width:0;display:flex;flex-direction:column}
main{flex:1;max-width:none;margin:0;padding:24px 26px}
h1{color:var(--navy);font-size:28px;margin:0 0 18px;font-weight:800;letter-spacing:-.02em}
h2{color:var(--navy);font-size:15px;margin:0 0 10px;font-weight:700}
h3{color:var(--navy);font-size:14px;font-weight:700;margin:10px 0 6px}
.panel{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:18px;margin-bottom:18px;box-shadow:var(--shadow)}
.sensor-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-top:12px}
.sensor-card{background:var(--surface);border:1px solid var(--border);border-left:4px solid var(--grey);border-radius:10px;padding:14px;min-height:116px}
a.sensor-card{display:block;color:inherit;text-decoration:none}a.sensor-card:hover{border-color:var(--solid)}
.sensor-card.ok{border-left-color:var(--ok)}.sensor-card.warn{border-left-color:var(--warn)}.sensor-card.bad{border-left-color:var(--red)}.sensor-card.dim{border-left-color:var(--grey)}
.sensor-head{display:flex;align-items:center;gap:8px;color:var(--navy);font-weight:700;font-size:13px;margin-bottom:8px}
.sensor-dot{width:10px;height:10px;border-radius:50%;background:var(--grey);box-shadow:0 0 0 3px rgba(97,112,103,.12);flex:0 0 auto}
.sensor-card.ok .sensor-dot{background:var(--ok);box-shadow:0 0 0 3px var(--ok10)}.sensor-card.warn .sensor-dot{background:var(--warn);box-shadow:0 0 0 3px var(--warn10)}.sensor-card.bad .sensor-dot{background:var(--red);box-shadow:0 0 0 3px var(--red10)}
.sensor-value{font-size:20px;font-weight:800;color:var(--text);line-height:1.2;margin-bottom:6px}.sensor-detail{font-size:12.5px;color:var(--grey)}
.ops-actions{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}.ops-card{border:1px solid var(--border);border-radius:10px;padding:14px;background:var(--surface)}
.ops-card h3{margin-top:0}.ops-card p{margin:6px 0}.ops-advanced{margin-top:12px}
/* tables */
table{width:100%;border-collapse:separate;border-spacing:0;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);overflow:hidden;font-size:14px;box-shadow:var(--shadow)}
th,td{text-align:left;padding:9px 12px;vertical-align:top}
th{background:var(--solid);color:#fff;font-weight:600;font-size:13px}
td{border-top:1px solid var(--line)}
tbody tr:nth-child(even) td{background:var(--row-alt)}
/* badges */
.badge{display:inline-block;border-radius:999px;padding:2px 9px;font-size:11.5px;font-weight:700;background:var(--navy10);color:var(--navy);white-space:nowrap}
.b-ok{background:var(--ok10);color:var(--ok)}
.b-bad{background:var(--red10);color:var(--red)}
.b-chg{background:var(--warn10);color:var(--warn)}
.b-dim{background:var(--row-alt);color:var(--grey)}
.b-brass{background:var(--solid);color:#fff}
/* buttons */
button,.btn{display:inline-block;background:var(--solid);color:#fff;border:1px solid var(--solid);border-radius:10px;padding:8px 14px;font-family:var(--font);font-size:14px;font-weight:700;cursor:pointer;text-decoration:none}
button:hover,.btn:hover{background:var(--solid-hover);text-decoration:none}
button.ghost,.btn.ghost{background:var(--surface);border-color:var(--border);color:var(--grey)}
button.ghost:hover,.btn.ghost:hover{background:var(--navy10);color:var(--navy)}
button.danger{background:var(--surface);border-color:var(--red);color:var(--red)}
button.danger:hover{background:var(--red10)}
button:disabled{opacity:.5;cursor:not-allowed}
/* code / diff */
pre{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:14px;overflow:auto;font:12.5px/1.5 var(--mono);color:var(--text);max-height:70vh}
code{background:var(--navy10);padding:1px 6px;border-radius:6px;font-size:.92em}
pre.diff .add{color:var(--ok);background:var(--ok10)}
pre.diff .del{color:var(--red);background:var(--red10)}
pre.diff .hdr{color:var(--navy);font-weight:700}
/* forms */
input,select,textarea{width:100%;background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:10px 12px;color:var(--text);font-size:14px;margin-bottom:12px;font-family:var(--font)}
input[type="checkbox"],input[type="radio"]{width:auto;margin:0 6px 0 0;padding:0;vertical-align:middle}
textarea{font-family:var(--mono);font-size:13px;min-height:120px}
input:focus,select:focus,textarea:focus{outline:2px solid var(--cg-green);outline-offset:1px;border-color:var(--cg-green)}
label{display:block;font-size:13px;color:var(--navy);font-weight:700;margin-bottom:4px}
/* notes */
.err{background:var(--red10);border:1px solid var(--red);padding:10px 12px;border-radius:10px;margin-bottom:12px;font-size:14px;color:var(--red)}
.muted{color:var(--grey);font-size:13px}
.right{text-align:right}
.row{display:flex;gap:16px;flex-wrap:wrap}.row>*{flex:1;min-width:220px}
.settings-shell{display:grid;grid-template-columns:220px minmax(0,1fr);gap:18px;align-items:start}
.settings-menu{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:8px;position:sticky;top:12px;box-shadow:var(--shadow)}
.settings-menu a{display:block;padding:10px 12px;border-radius:10px;color:var(--grey);font-size:14px;font-weight:600;margin:2px 0}
.settings-menu a:hover{background:var(--navy10);color:var(--navy);text-decoration:none}
.settings-menu a.active{background:var(--solid);color:#fff}
.settings-content .panel{margin-bottom:0}
.flash{background:var(--navy10);border:1px solid var(--border);padding:10px 14px;border-radius:10px;margin-bottom:14px;color:var(--navy);font-size:14px}
.vault-lock{background:var(--red10);border:1px solid var(--red);padding:6px 12px;border-radius:999px;color:var(--red);font-size:12px}
.vault-open{background:var(--ok10);border:1px solid var(--border);padding:6px 12px;border-radius:999px;color:var(--ok);font-size:12px;font-weight:700}
.pill{font-size:11px;padding:2px 8px;border-radius:10px;background:var(--navy10);color:var(--navy)}
.sev-high{color:var(--red)}.sev-medium{color:var(--warn)}.sev-low{color:var(--grey)}
/* login */
.login-wrap{min-height:100vh;display:flex;align-items:center;justify-content:center;background:var(--bg);padding:24px}
.login{width:420px;max-width:92vw;background:var(--surface);border:1px solid var(--border);border-top:4px solid var(--solid);border-radius:14px;padding:34px 38px;box-shadow:var(--shadow)}
.login .brand{display:flex;justify-content:center;color:var(--navy);font-size:18px;margin-bottom:4px}
.login .sub{text-align:center;color:var(--grey);font-size:12px;margin-bottom:22px;letter-spacing:.04em}
/* footer */
.footer{margin:0;padding:14px 26px;color:var(--grey);font-size:12px;border-top:1px solid var(--border);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
html[data-theme="dark"] [data-idx],html[data-theme="dark"] [data-idx] svg{background:var(--surface)!important}
html[data-theme="dark"] [data-idx] svg text{fill:var(--grey)!important}
html[data-theme="dark"] [data-idx] svg line{stroke:var(--border)!important}
.theme-toggle{white-space:nowrap}
details>summary{cursor:pointer;color:var(--navy);padding:4px 0}
details[open]>summary{margin-bottom:8px}
#charts{display:grid;grid-template-columns:repeat(2,max-content);gap:12px;justify-content:start;align-items:start}
.graph-card{border:1px solid var(--border);border-radius:10px;padding:10px;background:var(--surface)}
.graph-head{display:flex;align-items:center;gap:12px;margin-bottom:6px}
.graph-title{color:var(--navy)}
.graph-in{color:var(--ok)}
.graph-out{color:var(--warn)}
.graph-in-line{stroke:var(--ok)}.graph-out-line{stroke:var(--warn)}
.graph-remove{margin-left:auto;padding:2px 10px}
.graph-svg{width:380px;height:200px;background:var(--surface);border:1px solid var(--border);border-radius:10px}
.telemetry-panel-head{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-bottom:10px}
.telemetry-panel-head h2{margin-bottom:3px}.telemetry-panel-head .btn{white-space:nowrap}
.telemetry-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:10px 0 16px}
.telemetry-chart-card{min-width:0;border:1px solid var(--border);border-left:4px solid var(--grey);border-radius:10px;padding:12px;background:var(--surface)}
.telemetry-chart-card.ok{border-left-color:var(--ok)}.telemetry-chart-card.warn{border-left-color:var(--warn)}.telemetry-chart-card.bad{border-left-color:var(--red)}
.telemetry-chart-head{display:flex;align-items:flex-start;justify-content:space-between;gap:10px;margin-bottom:6px}
.telemetry-chart-head h3{margin:0;color:var(--navy);font-size:14px}.telemetry-chart-head p{color:var(--grey);font-size:11.5px;margin-top:2px}
.telemetry-svg{display:block;width:100%;height:auto;min-height:170px;background:var(--row-alt);border:1px solid var(--border);border-radius:8px}
.telemetry-grid-line{stroke:var(--border);stroke-width:1;vector-effect:non-scaling-stroke}.telemetry-axis{fill:var(--grey);font-family:var(--font);font-size:10px}
.telemetry-line{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke;pointer-events:none}
.telemetry-point:focus{outline:none;stroke:currentColor;stroke-width:3;vector-effect:non-scaling-stroke}
.telemetry-point-label{visibility:hidden;pointer-events:none;font-size:11px;fill:var(--text);paint-order:stroke;stroke:var(--row-alt);stroke-width:3px;stroke-linejoin:round}
.telemetry-point:hover+.telemetry-point-label,.telemetry-point:focus+.telemetry-point-label{visibility:visible}
.telemetry-legend{display:flex;gap:6px 14px;flex-wrap:wrap;margin-top:8px;color:var(--grey);font-size:11.5px}.telemetry-legend span{display:inline-flex;align-items:center;gap:5px}.telemetry-legend b{color:var(--text);font-weight:700}.telemetry-legend .badge{font-size:9px;padding:1px 5px}
.telemetry-swatch{display:inline-block;width:10px;height:10px;border-radius:50%;flex:0 0 auto}.telemetry-status-grid{grid-template-columns:repeat(auto-fit,minmax(180px,1fr));margin-bottom:14px}.telemetry-status-grid .sensor-card{min-height:96px}.telemetry-status-grid .sensor-value{font-size:16px;overflow-wrap:anywhere}
.telemetry-details{margin-top:14px}.telemetry-details>summary{border-top:1px solid var(--border);padding-top:12px}.telemetry-details .table-wrap{margin-top:10px;overflow-x:auto}
.telemetry-stroke-0{stroke:#2f9e62}.telemetry-fill-0{fill:#2f9e62}.telemetry-stroke-1{stroke:#4c8bf5}.telemetry-fill-1{fill:#4c8bf5}
.telemetry-stroke-2{stroke:#e8a23a}.telemetry-fill-2{fill:#e8a23a}.telemetry-stroke-3{stroke:#d75c91}.telemetry-fill-3{fill:#d75c91}
.telemetry-stroke-4{stroke:#7b61d1}.telemetry-fill-4{fill:#7b61d1}.telemetry-stroke-5{stroke:#24a4a8}.telemetry-fill-5{fill:#24a4a8}
.telemetry-stroke-6{stroke:#cf6f39}.telemetry-fill-6{fill:#cf6f39}.telemetry-stroke-7{stroke:#6f9d3c}.telemetry-fill-7{fill:#6f9d3c}
.telemetry-stroke-8{stroke:#ad6bd2}.telemetry-fill-8{fill:#ad6bd2}.telemetry-stroke-9{stroke:#3f78a8}.telemetry-fill-9{fill:#3f78a8}
.telemetry-stroke-10{stroke:#d14c45}.telemetry-fill-10{fill:#d14c45}.telemetry-stroke-11{stroke:#8b7b34}.telemetry-fill-11{fill:#8b7b34}
.telemetry-stroke-12{stroke:#3a9b82}.telemetry-fill-12{fill:#3a9b82}.telemetry-stroke-13{stroke:#b45d6b}.telemetry-fill-13{fill:#b45d6b}

/* interactive topology */

.topology-device-details{position:fixed;z-index:120;box-sizing:border-box;max-width:min(560px,calc(100vw - 16px));max-height:60vh;overflow:auto;padding:12px 14px;border:1px solid var(--accent);border-radius:8px;background:var(--surface);color:var(--text);box-shadow:0 6px 24px rgba(0,0,0,.25)}
.topology-device-details[hidden]{display:none}
.topology-device-details pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.65 system-ui,sans-serif}

.topology-shell{position:relative;min-height:560px;border:1px solid var(--border);border-radius:12px;background:var(--surface);overflow:hidden;touch-action:none}
.topology-toolbar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.topology-toolbar .topology-actions{display:flex;gap:8px;flex-wrap:wrap}.topology-toolbar .topology-actions button{width:auto;margin:0}
#topology-canvas{display:block;width:100%;height:560px;min-height:420px;cursor:grab;user-select:none;touch-action:none;background:radial-gradient(circle at 1px 1px,var(--line) 1px,transparent 1px);background-size:22px 22px}
#topology-canvas.is-panning{cursor:grabbing}.topology-node{cursor:grab}.topology-node.dragging{cursor:grabbing}
.topology-node circle{fill:var(--surface);stroke:var(--grey);stroke-width:2.5;vector-effect:non-scaling-stroke}
.topology-node.kind-subnet circle{fill:var(--surface);stroke:var(--accent);stroke-dasharray:5 4}
.topology-node.state-observed circle{stroke:var(--ok)}.topology-node.state-inferred circle{stroke:var(--warn)}.topology-node.state-unknown circle{stroke:var(--grey);stroke-dasharray:5 4}
.topology-node text{fill:var(--text);font-family:var(--font);pointer-events:none}.topology-node .topology-node-name{font-size:13px;font-weight:800}.topology-node .topology-node-sub{font-size:10px;fill:var(--grey)}
.topology-edge{vector-effect:non-scaling-stroke;stroke-width:2}.topology-edge.observed,.topology-edge.physical{stroke:var(--ok);opacity:.82}.topology-edge.l3-connected{stroke:var(--accent);opacity:.82}.topology-edge.routing{stroke:#9b7cff;opacity:.82;stroke-dasharray:8 5}.topology-edge.inferred,.topology-edge.reachability{stroke:var(--warn);opacity:.55;stroke-dasharray:3 6}
.topology-edge.freshness-stale,.topology-edge.freshness-mixed,.topology-edge.freshness-unknown{stroke:var(--warn);stroke-dasharray:3 6;opacity:.72}
.topology-edge-label{fill:var(--text);font-family:var(--font);font-size:10px;font-weight:700;paint-order:stroke;stroke:var(--surface);stroke-width:4px;stroke-linejoin:round;pointer-events:none}
.topology-legend{display:flex;align-items:center;gap:14px;flex-wrap:wrap;color:var(--grey);font-size:12px}.topology-legend span{display:inline-flex;align-items:center;gap:6px}.topology-swatch{display:inline-block;width:24px;border-top:2px solid var(--ok)}.topology-swatch.connected{border-top-color:var(--accent)}.topology-swatch.routing{border-top-color:#9b7cff;border-top-style:dashed}.topology-swatch.inferred{border-top-color:var(--warn);border-top-style:dotted}.topology-swatch.unknown{width:12px;height:12px;border:2px dashed var(--grey);border-radius:50%}
.topology-note{margin-top:8px;color:var(--grey);font-size:12px}.topology-evidence-table .badge{min-width:72px;text-align:center}
/* A user-initiated paper view of the existing diagram, not a new evidence export. */
.topology-print-caption{display:none}
@media print{
  html.topology-print-mode{background:#fff;color-scheme:light;min-height:0}
  html.topology-print-mode body{--surface:#fff;--bg:#fff;--text:#17211c;--grey:#526158;--border:#a9b7ae;--ok:#247a4d;--warn:#8a5a00;--accent:#2762a3;--line:#e7efea;--shadow:none;color-scheme:light;background:#fff;color:var(--text);min-height:0;print-color-adjust:exact;-webkit-print-color-adjust:exact}
  html.topology-print-mode body > :not(.app-shell),html.topology-print-mode body .sidebar,html.topology-print-mode body .footer,html.topology-print-mode body #main-content > :not(.topology-print-panel){display:none!important}
  html.topology-print-mode body .app-shell,html.topology-print-mode body .content-shell,html.topology-print-mode body #main-content{display:block!important;min-height:0!important;height:auto!important;width:auto!important;max-width:none!important;padding:0!important;margin:0!important;overflow:visible!important}
  html.topology-print-mode body .topology-print-panel{margin:0;padding:6px;box-shadow:none;break-inside:avoid;overflow:visible}
  html.topology-print-mode body .topology-print-caption{display:block;margin:0 0 8px;color:var(--text);font-size:11pt}
  html.topology-print-mode body .topology-toolbar,html.topology-print-mode body .topology-note{display:none!important}
  html.topology-print-mode body .topology-shell{min-height:0;height:auto;overflow:hidden;background:#fff}
  html.topology-print-mode body #topology-canvas{width:100%;height:auto;min-height:0;max-height:150mm;background:#fff;overflow:hidden}
}

@media(max-width:980px){
  .app-shell{grid-template-columns:1fr}
  .sidebar{position:static;height:auto;border-right:none;border-bottom:1px solid var(--border);padding:16px}
  .nav-sidebar{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:6px}
  main{padding:20px 16px}.footer{padding:14px 16px}
  .settings-shell{grid-template-columns:1fr}.settings-menu{position:static;display:flex;gap:4px;overflow-x:auto}.settings-menu a{white-space:nowrap}
}
@media(max-width:760px){
  header{padding:12px 16px;flex-wrap:wrap}
  .brand{min-width:0}.brand .appname{overflow-wrap:anywhere}
  .top-right{width:100%}
  .brand .appname{border-left:none;padding-left:0}
  h1{font-size:24px}
  table{display:block;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}
  .help code{white-space:normal!important;overflow-wrap:anywhere;word-break:break-word}
  #charts{grid-template-columns:1fr}.graph-svg{width:100%}
  .telemetry-grid{grid-template-columns:1fr}.telemetry-svg{min-height:150px}
}
@media (prefers-reduced-motion: reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important;animation-duration:0.01ms!important;animation-iteration-count:1!important}}
"""

_THEME_JS = """<script>
(function(){
  var key='netconfig-theme', root=document.documentElement;
  function preferred(){
    var saved=localStorage.getItem(key);
    if(saved==='dark'||saved==='light') return saved;
    return window.matchMedia&&window.matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';
  }
  function paint(theme){
    root.setAttribute('data-theme',theme);
    var b=document.getElementById('theme-toggle');
    if(b){b.textContent=theme==='dark'?'Light theme':'Dark theme';
      b.setAttribute('aria-pressed',theme==='dark'?'true':'false');}
  }
  function toggleTheme(){
    var next=root.getAttribute('data-theme')==='dark'?'light':'dark';
    localStorage.setItem(key,next); paint(next);
  }
  window.netconfigToggleTheme=toggleTheme;
  paint(preferred());
  document.addEventListener('DOMContentLoaded',function(){
    paint(root.getAttribute('data-theme')||preferred());
    var b=document.getElementById('theme-toggle');
    if(b) b.addEventListener('click',toggleTheme);
    document.addEventListener('submit',function(ev){
      var form=ev.target&&ev.target.closest?ev.target.closest('form[data-confirm]'):null;
      if(form&&!window.confirm(form.getAttribute('data-confirm')||'Confirm this action?')) ev.preventDefault();
    });
  });
})();
</script>"""

_TOPOLOGY_JS = r"""<script>
(function(){
  var svg=document.getElementById('topology-canvas');
  if(!svg) return;
  var viewport=document.getElementById('topology-viewport');
  var nodeEls=[].slice.call(svg.querySelectorAll('.topology-node'));
  var edgeEls=[].slice.call(svg.querySelectorAll('.topology-edge'));
  var edgeLabelEls=[].slice.call(svg.querySelectorAll('.topology-edge-label'));
  var key=svg.dataset.layoutKey||'netconfig-topology-layout-v2';
  var tip=document.createElement('div'),tipText=document.createElement('pre'),tipNode=null,tipTimer=null,dismissedHover=null;
  tip.id='topology-device-details';tip.className='topology-device-details';tip.hidden=true;
  tip.setAttribute('role','tooltip');tip.appendChild(tipText);document.body.appendChild(tip);
  function hideDetails(){clearTimeout(tipTimer);tip.hidden=true;if(tipNode)tipNode.removeAttribute('aria-describedby');tipNode=null;}
  function positionDetails(n){
    var r=n.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;
    tip.style.left=Math.max(8,Math.min(window.innerWidth-w-8,r.right+12))+'px';
    tip.style.top=Math.max(8,Math.min(window.innerHeight-h-8,r.top))+'px';
  }
  function showDetails(n){
    if(!n.dataset.topologyDetails||drag||pan)return;
    hideDetails();tipNode=n;tipText.textContent=n.dataset.topologyDetails;
    tip.hidden=false;n.setAttribute('aria-describedby',tip.id);positionDetails(n);
  }
  function delayHide(){clearTimeout(tipTimer);tipTimer=setTimeout(hideDetails,180);}
  tip.addEventListener('pointerenter',function(){clearTimeout(tipTimer);});
  tip.addEventListener('pointerleave',delayHide);
  document.addEventListener('keydown',function(ev){if(ev.key==='Escape')hideDetails();});
  document.addEventListener('pointerdown',function(ev){if(!tip.contains(ev.target)&&!ev.target.closest('[data-topology-details]'))hideDetails();});
  window.addEventListener('resize',hideDetails);
  window.addEventListener('scroll',function(ev){if(!tip.contains(ev.target))hideDetails();},true);

  var panX=0, panY=0, zoom=1, drag=null, pan=null;
  function saved(){try{return JSON.parse(localStorage.getItem(key)||'{}')||{};}catch(e){return {};}}
  var layout=saved();
  function pos(el){return {x:parseFloat(el.dataset.x||el.dataset.defaultX||'0'),y:parseFloat(el.dataset.y||el.dataset.defaultY||'0')};}
  function setPos(el,x,y,remember){
    el.dataset.x=String(x); el.dataset.y=String(y);
    el.setAttribute('transform','translate('+x+' '+y+')');
    if(remember){layout[el.dataset.node]={x:x,y:y};try{localStorage.setItem(key,JSON.stringify(layout));}catch(e){}}
  }
  function updateEdges(){
    var by={}; nodeEls.forEach(function(n){by[n.dataset.node]=pos(n);});
    edgeEls.forEach(function(e){var a=by[e.dataset.from],b=by[e.dataset.to];if(!a||!b)return;e.setAttribute('x1',a.x);e.setAttribute('y1',a.y);e.setAttribute('x2',b.x);e.setAttribute('y2',b.y);});
    edgeLabelEls.forEach(function(e){var a=by[e.dataset.from],b=by[e.dataset.to];if(!a||!b)return;e.setAttribute('x',(a.x+b.x)/2);e.setAttribute('y',(a.y+b.y)/2-7);});
  }
  function setViewport(){viewport.setAttribute('transform','translate('+panX+' '+panY+') scale('+zoom+')');}
  function worldPoint(ev){var pt=svg.createSVGPoint();pt.x=ev.clientX;pt.y=ev.clientY;var ctm=viewport.getScreenCTM();return ctm?pt.matrixTransform(ctm.inverse()):pt;}
  nodeEls.forEach(function(n){
    if(n.dataset.topologyDetails){var title=n.querySelector('title');if(title)title.remove();}
    var st=layout[n.dataset.node];
    var x=st&&isFinite(st.x)?st.x:parseFloat(n.dataset.defaultX||'0');
    var y=st&&isFinite(st.y)?st.y:parseFloat(n.dataset.defaultY||'0');
    setPos(n,x,y,false);
    n.addEventListener('pointerenter',function(ev){if(ev.pointerType==='mouse'&&dismissedHover!==n)showDetails(n);});
    n.addEventListener('pointerleave',function(){if(dismissedHover===n)dismissedHover=null;delayHide();});
    n.addEventListener('focus',function(){dismissedHover=null;showDetails(n);});
    n.addEventListener('blur',hideDetails);
    n.addEventListener('pointerdown',function(ev){hideDetails();ev.preventDefault();ev.stopPropagation();var p=worldPoint(ev),q=pos(n);drag={el:n,dx:q.x-p.x,dy:q.y-p.y,id:ev.pointerId,startX:ev.clientX,startY:ev.clientY,moved:false,touch:ev.pointerType==='touch'};n.classList.add('dragging');svg.setPointerCapture(ev.pointerId);});
  });
  svg.addEventListener('pointerdown',function(ev){
    if(ev.target.closest&&ev.target.closest('.topology-node')) return;
    hideDetails();ev.preventDefault();pan={id:ev.pointerId,x:ev.clientX,y:ev.clientY,px:panX,py:panY};svg.classList.add('is-panning');svg.setPointerCapture(ev.pointerId);
  });
  svg.addEventListener('pointermove',function(ev){
    if(drag&&drag.id===ev.pointerId){if(Math.hypot(ev.clientX-drag.startX,ev.clientY-drag.startY)>5)drag.moved=true;var p=worldPoint(ev);setPos(drag.el,p.x+drag.dx,p.y+drag.dy,false);updateEdges();return;}
    if(pan&&pan.id===ev.pointerId){panX=pan.px+(ev.clientX-pan.x);panY=pan.py+(ev.clientY-pan.y);setViewport();}
  });
  function finish(ev){
    if(drag&&drag.id===ev.pointerId){var d=drag,q=pos(d.el);setPos(d.el,q.x,q.y,true);d.el.classList.remove('dragging');drag=null;if(d.moved)dismissedHover=d.el;updateEdges();if(d.touch&&!d.moved&&ev.type==='pointerup')showDetails(d.el);}
    if(pan&&pan.id===ev.pointerId){pan=null;svg.classList.remove('is-panning');}
    try{svg.releasePointerCapture(ev.pointerId);}catch(e){}
  }
  svg.addEventListener('pointerup',finish);svg.addEventListener('pointercancel',finish);
  svg.addEventListener('wheel',function(ev){hideDetails();ev.preventDefault();var next=Math.max(.45,Math.min(2.5,zoom*(ev.deltaY<0?1.12:.89)));zoom=next;setViewport();},{passive:false});
  var reset=document.getElementById('topology-reset');if(reset)reset.addEventListener('click',function(){hideDetails();layout={};try{localStorage.removeItem(key);}catch(e){}nodeEls.forEach(function(n){setPos(n,parseFloat(n.dataset.defaultX||'0'),parseFloat(n.dataset.defaultY||'0'),false);});panX=0;panY=0;zoom=1;setViewport();updateEdges();});
  var fit=document.getElementById('topology-fit');if(fit)fit.addEventListener('click',function(){hideDetails();panX=0;panY=0;zoom=1;setViewport();});
  var printButton=document.getElementById('topology-print');
  if(printButton){
    function finishPrint(){document.documentElement.classList.remove('topology-print-mode');}
    window.addEventListener('afterprint',finishPrint);
    printButton.addEventListener('click',function(){
      if(document.documentElement.classList.contains('topology-print-mode'))return;
      hideDetails();document.documentElement.classList.add('topology-print-mode');
      try{window.print();}catch(e){finishPrint();}
    });
  }

  var exportButton=document.getElementById('topology-export-svg');
  if(exportButton){
    exportButton.addEventListener('click',function(){
      var status=document.getElementById('topology-export-status'),url=null,link=null;
      status.textContent='';
      try{
        // Construct a new, inert document. Never serialize the interactive DOM,
        // titles/tooltips, data attributes, links, event handlers or page styles.
        var ns='http://www.w3.org/2000/svg',maxItems=10000,maxBytes=4*1024*1024;
        function elem(tag,attrs,parent,text){
          var e=document.createElementNS(ns,tag);
          Object.keys(attrs).forEach(function(k){e.setAttribute(k,String(attrs[k]));});
          if(text!==undefined)e.textContent=text;
          if(parent)parent.appendChild(e);
          return e;
        }
        function number(v){
          if(v===null||String(v).trim()==='')throw Error('missing geometry');
          var n=Number(v);if(!Number.isFinite(n)||Math.abs(n)>1000000)throw Error('invalid geometry');return n;
        }
        function geom(source,keys){var a={};keys.forEach(function(k){a[k]=number(source.getAttribute(k));});return a;}
        function classes(source,allowed){return allowed.filter(function(c){return source.classList.contains(c);}).join(' ');}
        var legend=Array.from(svg.closest('.topology-print-panel').querySelectorAll('.topology-legend > span'));
        if(viewport.children.length>maxItems||legend.length>16)throw Error('diagram too large');
        var bounds=viewport.getBBox(),x=number(bounds.x),y=number(bounds.y),bw=number(bounds.width),bh=number(bounds.height);
        var pad=40,header=112+legend.length*24,w=Math.ceil(Math.max(780,bw+pad*2)),h=Math.ceil(header+Math.max(80,bh)+pad*2);
        if(w>100000||h>100000||bw<0||bh<0)throw Error('diagram too large');
        var out=elem('svg',{viewBox:'0 0 '+w+' '+h,width:w,height:h,role:'img'});
        elem('title',{},out,'NetConfig saved-evidence diagram');
        elem('desc',{},out,'Current selected diagram with browser-local layout; not live network proof or a complete evidence archive.');
        elem('style',{},out,
          'text{font-family:system-ui,sans-serif;fill:#17211c}.caption{font-size:13px}.heading{font-size:19px;font-weight:700}'+
          '.topology-node circle{fill:#fff;stroke:#526158;stroke-width:2.5}.topology-node.kind-subnet circle{stroke:#2762a3;stroke-dasharray:5 4}'+
          '.topology-node.state-observed circle{stroke:#247a4d}.topology-node.state-inferred circle{stroke:#8a5a00}.topology-node.state-unknown circle{stroke:#526158;stroke-dasharray:5 4}'+
          '.topology-node-name{font-size:13px;font-weight:800}.topology-node-sub{font-size:10px;fill:#526158}'+
          '.topology-edge{stroke:#526158;stroke-width:2}.topology-edge.observed,.topology-edge.physical{stroke:#247a4d;opacity:.82}'+
          '.topology-edge.l3-connected{stroke:#2762a3;opacity:.82}.topology-edge.routing{stroke:#7654d5;opacity:.82;stroke-dasharray:8 5}'+
          '.topology-edge.inferred,.topology-edge.reachability{stroke:#8a5a00;opacity:.7;stroke-dasharray:3 6}'+
          '.topology-edge.freshness-stale,.topology-edge.freshness-mixed,.topology-edge.freshness-unknown{stroke:#8a5a00;stroke-dasharray:3 6;opacity:.82}'+
          '.topology-edge-label{font-size:10px;font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}');
        elem('rect',{width:w,height:h,fill:'#fff'},out);
        var caption=svg.closest('.topology-print-panel').querySelector('.topology-print-caption b');
        elem('text',{x:pad,y:30,class:'heading'},out,caption.textContent);
        elem('text',{x:pad,y:54,class:'caption'},out,'Selected diagram only; local layout, not live network or forwarding proof.');
        elem('text',{x:pad,y:76,class:'caption'},out,'Labels may contain sensitive network information. Hidden evidence and tooltips excluded.');
        legend.forEach(function(item,i){
          var yy=100+i*24,swatch=item.querySelector('i'),kind='';
          if(swatch){
            if(swatch.classList.contains('unknown'))elem('circle',{cx:pad+12,cy:yy-4,r:6,fill:'none',stroke:'#526158','stroke-dasharray':'3 2'},out);
            else{
              kind=swatch.classList.contains('connected')?'l3-connected':swatch.classList.contains('routing')?'routing':swatch.classList.contains('inferred')?'inferred':'observed';
              elem('line',{x1:pad,x2:pad+24,y1:yy-4,y2:yy-4,class:'topology-edge '+kind},out);
            }
          }else elem('line',{x1:pad,x2:pad+24,y1:yy-4,y2:yy-4,class:'topology-edge freshness-unknown'},out);
          elem('text',{x:pad+34,y:yy,class:'caption'},out,item.textContent.trim());
        });
        var graph=elem('g',{transform:'translate('+(pad-x)+' '+(header+pad-y)+')'},out);
        if(!viewport.children.length)elem('text',{x:pad,y:header+pad+20,class:'caption'},out,'No elements in the selected diagram; not proof of no network links.');
        Array.from(viewport.children).forEach(function(source){
          if(source.localName==='line'&&source.classList.contains('topology-edge')){
            var a=geom(source,['x1','y1','x2','y2']);
            a.class=classes(source,['topology-edge','observed','physical','l3-connected','routing','inferred','reachability','freshness-stale','freshness-mixed','freshness-unknown']);elem('line',a,graph);
          }else if(source.localName==='text'&&source.classList.contains('topology-edge-label')){
            var a=geom(source,['x','y']);a.class='topology-edge-label';a['text-anchor']='middle';elem('text',a,graph,source.textContent);
          }else if(source.localName==='g'&&source.classList.contains('topology-node')){
            var q=pos(source),g=elem('g',{class:classes(source,['topology-node','kind-subnet','state-observed','state-inferred','state-unknown']),transform:'translate('+number(q.x)+' '+number(q.y)+')'},graph);
            var circles=Array.from(source.children).filter(function(e){return e.localName==='circle';});
            if(circles.length!==1)throw Error('unexpected node geometry');
            var r=number(circles[0].getAttribute('r'));if(r<=0)throw Error('invalid radius');elem('circle',{r:r},g);
            ['topology-node-name','topology-node-sub'].forEach(function(cls){
              var labels=Array.from(source.children).filter(function(e){return e.localName==='text'&&e.classList.contains(cls);});
              if(labels.length!==1)throw Error('unexpected label geometry');
              elem('text',{class:cls,'text-anchor':'middle',y:number(labels[0].getAttribute('y'))},g,labels[0].textContent);
            });
          }else throw Error('unexpected diagram geometry');
        });
        var xml=new XMLSerializer().serializeToString(out),blob=new Blob([xml],{type:'image/svg+xml;charset=utf-8'});
        if(blob.size>maxBytes||new DOMParser().parseFromString(xml,'image/svg+xml').querySelector('parsererror'))throw Error('invalid or oversized SVG');
        url=URL.createObjectURL(blob);link=document.createElement('a');link.href=url;link.download='netconfig-selected-topology.svg';document.body.appendChild(link);link.click();
        status.textContent='SVG download requested.';
      }catch(e){status.textContent='SVG export unavailable for this diagram. No partial file was produced.';}
      finally{if(link)link.remove();if(url)setTimeout(function(){URL.revokeObjectURL(url);},1000);}
    });
  }
  setViewport();updateEdges();
})();
</script>"""

# Dashboard: collapsible per-type device groups + a client-side search that
# filters rows by name / IP / tag. No external libraries; degrades to plain
# collapsed groups when JS is off.
_DASH_JS = """<style>
.devgroup{margin:10px 0;border:1px solid var(--line);border-radius:8px;overflow:hidden}
.devgroup>summary{cursor:pointer;padding:10px 14px;font-weight:600;font-size:16px;
  list-style:none;user-select:none}
.devgroup>summary::-webkit-details-marker{display:none}
.devgroup>summary::before{content:'\\25B8';display:inline-block;width:1em;
  color:var(--grey);transition:transform .15s}
.devgroup[open]>summary::before{transform:rotate(90deg)}
.device-grid{grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:8px;padding:0 10px 10px;margin-top:0}
.device-card{position:relative;box-sizing:border-box;height:94px;min-height:0;padding:8px 10px;border-radius:7px;border-left-width:3px;cursor:pointer}
.device-card[hidden]{display:none}
.device-card:hover,.device-card:focus-within{border-color:var(--solid)}
.device-card .sensor-head{height:32px;margin:0 0 4px;gap:6px;align-items:flex-start;min-width:0}
.device-card .sensor-dot{width:8px;height:8px;margin-top:4px}
.device-card input[data-select-device]{margin:2px 0 0;flex:0 0 auto}
.device-card-link{flex:1;min-width:0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:12px;line-height:16px;overflow-wrap:anywhere}
.device-card .sensor-value{font-size:13px;line-height:18px;margin:0}
.device-card-summary{display:flex;align-items:center;justify-content:space-between;gap:5px;height:20px;min-width:0}
.device-card .device-card-address{font-size:11.5px;line-height:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.device-details-trigger{flex:0 0 auto;position:relative;z-index:2;width:24px;min-height:24px;height:24px;padding:0!important;border:0;box-shadow:none;font-size:19px;line-height:20px;color:var(--grey)}
.device-details-trigger:hover,.device-details-trigger[aria-expanded=true]{color:var(--text);background:var(--navy10)}
.device-alert-count .badge{padding:1px 5px;font-size:10px}
.device-card a:focus-visible,.device-details-trigger:focus-visible{outline:2px solid var(--solid);outline-offset:2px}
.device-card-popover{position:fixed;z-index:120;width:min(340px,calc(100vw - 24px));box-sizing:border-box;border:1px solid var(--solid);border-radius:10px;background:var(--surface);color:var(--text);box-shadow:0 8px 28px rgba(0,0,0,.2);padding:14px;overflow:auto;max-height:calc(100vh - 24px);cursor:auto}
.device-card-popover[hidden]{display:none}
.device-card-popover .device-detail-name{padding-right:26px;margin:0 0 8px;font-size:14px;overflow-wrap:anywhere}
.device-card-popover .device-detail-state{font-weight:700;margin:0 0 8px}
.device-card-popover .sensor-detail{margin:4px 0;overflow-wrap:anywhere}
.device-card-popover-close{position:absolute;top:5px;right:6px;padding:0!important;min-width:30px;height:30px;font-size:20px;border:0;box-shadow:none}
.device-card-actions{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-top:10px}
@media(max-width:640px){.device-grid{grid-template-columns:repeat(auto-fill,minmax(145px,1fr))}.device-card{height:98px;padding:8px}.device-details-trigger{width:28px;min-height:28px}}

</style><script>
(function(){
  var box=document.getElementById('devsearch');
  if(!box) return;
  var groups=[].slice.call(document.querySelectorAll('.devgroup'));
  var noRes=document.getElementById('devnoresults');
  function apply(){
    var q=box.value.trim().toLowerCase();
    var terms=q.split(/\\s+/).filter(Boolean);
    var anyVisible=false;
    groups.forEach(function(g){
      var rows=[].slice.call(g.querySelectorAll('.device-card')), shown=0;
      rows.forEach(function(r){
        var hay=r.getAttribute('data-search')||'';
        var match=terms.every(function(t){return hay.indexOf(t)>=0;});
        r.hidden=!match;
        if(match) shown++;
      });
      if(terms.length===0){ g.hidden=false; g.open=true; }
      else{ g.hidden=!shown; g.open=shown>0; }
      if(shown>0) anyVisible=true;
      var c=g.querySelector('.devcount');
      if(c) c.textContent=terms.length?(shown+' / '+rows.length):
          rows.length;
    });
    if(noRes) noRes.hidden=!(terms.length&&!anyVisible);
  }
  box.addEventListener('input',apply);
  apply();
})();
</script>"""

# Vanilla-JS live line chart: polls /snmp-series and redraws an inline SVG. No
# external libraries. %s = device name (JSON string), %d = refresh seconds.
_GRAPH_JS = """
<script>
(function(){
  var DEV=__DEV__, IV=__IV__, NS='http://www.w3.org/2000/svg';
  var data={}, monitored=[], MODE='live';
  var charts=document.getElementById('charts'),
      addsel=document.getElementById('ifadd'),
      addbtn=document.getElementById('addbtn'),
      modeSel=document.getElementById('ifmode'),
      statusEl=document.getElementById('livestatus');
  var W=380,H=200,PL=54,PR=12,PT=12,PB=30;
  function fmt(v){ if(v==null) return '-'; var u=['bps','Kbps','Mbps','Gbps'],i=0;
    while(v>=1000&&i<u.length-1){v/=1000;i++;} return (i===0?v.toFixed(0):v.toFixed(1))+' '+u[i]; }
  function hms(t){ var d=new Date(t*1000); function p(n){return (n<10?'0':'')+n;}
    return p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds()); }
  function el(n,a){ var e=document.createElementNS(NS,n); for(var k in a) e.setAttribute(k,a[k]); return e; }
  function descrOf(idx){ return (data[idx]&&data[idx].descr)||idx; }
  function drawChart(idx){
    var card=document.querySelector('[data-idx="'+idx+'"]'); if(!card) return;
    var svg=card.querySelector('svg'); while(svg.firstChild) svg.removeChild(svg.firstChild);
    var d=data[idx];
    if(!d||!d.points.length){ svg.appendChild(el('text',{x:PL,y:H/2,fill:'#595959','font-size':12})).textContent='waiting for samples...'; return; }
    var p=d.points, t0=p[0][0], t1=p[p.length-1][0]; if(t1<=t0) t1=t0+1;
    var mx=1; p.forEach(function(r){ mx=Math.max(mx,r[1]||0,r[2]||0); });
    function X(t){ return PL+(t-t0)/(t1-t0)*(W-PL-PR); }
    function Y(v){ return H-PB-(v/mx)*(H-PT-PB); }
    svg.appendChild(el('line',{x1:PL,y1:PT,x2:PL,y2:H-PB,stroke:'#C9CDD6'}));
    svg.appendChild(el('line',{x1:PL,y1:H-PB,x2:W-PR,y2:H-PB,stroke:'#C9CDD6'}));
    [0,mx/2,mx].forEach(function(v){ var y=Y(v);
      svg.appendChild(el('line',{x1:PL,y1:y,x2:W-PR,y2:y,stroke:'#EEF0F4'}));
      var t=el('text',{x:PL-6,y:y+3,fill:'#595959','font-size':10,'text-anchor':'end'});
      t.textContent=fmt(v); svg.appendChild(t); });
    [0,0.5,1].forEach(function(f,i){ var tt=t0+(t1-t0)*f, x=X(tt);
      svg.appendChild(el('line',{x1:x,y1:H-PB,x2:x,y2:H-PB+4,stroke:'#C9CDD6'}));
      var tl=el('text',{x:x,y:H-PB+15,fill:'#595959','font-size':9,
        'text-anchor': i===0?'start':(i===2?'end':'middle')});
      tl.textContent=hms(tt); svg.appendChild(tl); });
    var xl=el('text',{x:(PL+W-PR)/2,y:H-3,fill:'#8892A0','font-size':9,'text-anchor':'middle'});
    xl.textContent='time'; svg.appendChild(xl);
    function poly(i2,cls){ var dd=''; p.forEach(function(r){ var v=r[i2]||0; dd+=(dd?' L':'M')+X(r[0]).toFixed(1)+' '+Y(v).toFixed(1); });
      svg.appendChild(el('path',{d:dd,fill:'none','class':cls,'stroke-width':2})); }
    poly(1,'graph-in-line'); poly(2,'graph-out-line');
    var last=p[p.length-1];
    card.querySelector('.cin').textContent=fmt(last[1]);
    card.querySelector('.cout').textContent=fmt(last[2]);
  }
  function addChart(idx){
    if(!idx||monitored.indexOf(idx)>=0) return;
    monitored.push(idx);
    var card=document.createElement('div'); card.setAttribute('data-idx',idx); card.className='graph-card';
    var head=document.createElement('div'); head.className='graph-head';
    head.innerHTML='<b class="graph-title">'+descrOf(idx)+'</b><span class="muted">in <b class="cin graph-in">-</b> \u00b7 out <b class="cout graph-out">-</b></span>';
    var rm=document.createElement('button'); rm.type='button'; rm.className='ghost'; rm.textContent='\u00d7';
    rm.classList.add('graph-remove'); rm.onclick=function(){ removeChart(idx); };
    head.appendChild(rm); card.appendChild(head);
    var svg=el('svg',{viewBox:'0 0 '+W+' '+H,width:W,height:H,'class':'graph-svg'});
    card.appendChild(svg); charts.appendChild(card);
    drawChart(idx); buildOptions();
  }
  function removeChart(idx){
    var i=monitored.indexOf(idx); if(i>=0) monitored.splice(i,1);
    var card=document.querySelector('[data-idx="'+idx+'"]'); if(card) card.remove();
    buildOptions();
  }
  function buildOptions(){
    var keys=Object.keys(data).filter(function(k){ return monitored.indexOf(k)<0; });
    addsel.innerHTML='';
    keys.forEach(function(k){ var o=document.createElement('option'); o.value=k; o.textContent=descrOf(k); addsel.appendChild(o); });
    addbtn.disabled = keys.length===0;
    document.getElementById('addrow').hidden = keys.length===0;
  }
  function drawAll(){ monitored.forEach(drawChart); }
  function refresh(){
    var url = (MODE==='history')
      ? '/snmp-history?device='+encodeURIComponent(DEV)
      : '/snmp-series?device='+encodeURIComponent(DEV);
    fetch(url).then(function(r){return r.json();}).then(function(j){
      data={}; (j.interfaces||[]).forEach(function(it){ data[it.ifindex]=it; });
      if(!monitored.length){ var k=Object.keys(data)[0]; if(k) addChart(k); }
      drawAll(); buildOptions();
      if(MODE==='history'){
        statusEl.textContent = (j.enabled===false) ? 'history backend not configured'
          : (j.error ? 'history error: '+j.error
             : (j.hours||168)+'h history \u00b7 '+new Date().toLocaleTimeString());
      } else {
        statusEl.textContent='live \u00b7 '+new Date().toLocaleTimeString();
      }
    }).catch(function(){ statusEl.textContent='(waiting for samples)'; });
  }
  addbtn.addEventListener('click',function(){ if(addsel.value) addChart(addsel.value); });
  if(modeSel){ modeSel.addEventListener('change',function(){ MODE=modeSel.value; refresh(); }); }
  var seedEl=document.getElementById('ifseed');
  if(seedEl){ try{ JSON.parse(seedEl.textContent).forEach(function(it){ data[it.ifindex]=it; });
    var k=Object.keys(data)[0]; if(k) addChart(k); }catch(e){} }
  refresh(); setInterval(function(){ if(MODE==='live') refresh(); }, Math.max(IV,3)*1000);
})();
</script>
"""


def apply_csp_nonce(document, nonce):
    """Prepare a rendered HTML document for strict CSP enforcement.

    Server-rendered ``style=`` attributes are converted to deterministic utility
    classes and emitted in one nonce-authorized style block. Every first-party
    ``script`` and ``style`` element receives the same per-response nonce. This
    lets the enforced policy reject inline event handlers and arbitrary style
    attributes while preserving the legacy console's visual output.
    """
    if not isinstance(document, str):
        return document
    safe_nonce = html.escape(str(nonce), quote=True)
    styles = {}

    def style_attr(match):
        full = match.group(0)
        style = html.unescape(match.group(1)).strip()
        if not style:
            return full.replace(match.group(0), "")
        class_name = "phs-" + hashlib.sha256(style.encode("utf-8")).hexdigest()[:12]
        styles[class_name] = style
        without = re.sub(r'\sstyle="[^"]*"', '', full, count=1, flags=re.IGNORECASE)
        quoted = re.search(r'\bclass="([^"]*)"', without, flags=re.IGNORECASE)
        if quoted:
            old = quoted.group(0)
            value = quoted.group(1).strip()
            return without.replace(old, f'class="{value} {class_name}"', 1)
        single = re.search(r"\bclass='([^']*)'", without, flags=re.IGNORECASE)
        if single:
            old = single.group(0)
            value = single.group(1).strip()
            return without.replace(old, f"class='{value} {class_name}'", 1)
        unquoted = re.search(r'\bclass=([^\s>]+)', without, flags=re.IGNORECASE)
        if unquoted:
            old = unquoted.group(0)
            value = unquoted.group(1).strip()
            return without.replace(old, f'class="{value} {class_name}"', 1)
        pos = without.rfind('>')
        return without[:pos] + f' class="{class_name}"' + without[pos:]

    # Match only actual start tags with a double-quoted style attribute. Script
    # contents do not contain literal style attributes after PH-1 JS cleanup.
    document = re.sub(r'<[^!/?][^<>]*?\sstyle="([^"]*)"[^<>]*?>', style_attr,
                      document, flags=re.IGNORECASE)
    if styles:
        css = ''.join(f'.{name}{{{decl}}}' for name, decl in sorted(styles.items()))
        block = f'<style nonce="{safe_nonce}" id="netconfig-rendered-styles">{css}</style>'
        if '</head>' in document.lower():
            document = re.sub(r'</head>', block + '</head>', document, count=1, flags=re.IGNORECASE)
        else:
            document = block + document
    document = re.sub(r'<script(?![^>]*\bnonce=)', f'<script nonce="{safe_nonce}"', document,
                      flags=re.IGNORECASE)
    document = re.sub(r'<style(?![^>]*\bnonce=)', f'<style nonce="{safe_nonce}"', document,
                      flags=re.IGNORECASE)
    return document


_STATUS_BADGE = {"pending": "b-chg", "approved": "b-brass", "executed": "b-ok",
                 "rejected": "b-bad", "failed": "b-bad", "cancelled": "b-dim"}


def _fmt_ts(ts):
    if not ts:
        return "\u2014"
    if isinstance(ts, (int, float)):
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))
    s = str(ts)
    try:
        t = time.strptime(s, "%Y%m%dT%H%M%SZ")
        return time.strftime("%Y-%m-%d %H:%M UTC", t)
    except ValueError:
        return s


def _colorize_diff(diff):
    out = []
    for line in diff.splitlines():
        e = html.escape(line)
        if line.startswith(("+++", "---", "@@")):
            out.append(f'<span class="hdr">{e}</span>')
        elif line.startswith("+"):
            out.append(f'<span class="add">{e}</span>')
        elif line.startswith("-"):
            out.append(f'<span class="del">{e}</span>')
        else:
            out.append(e)
    return "\n".join(out)


def _q(s):
    return urllib.parse.quote(str(s))


def _md_inline(text):
    import re
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+|file:[^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def _render_markdown(md):
    """Tiny stdlib markdown -> HTML for the help page. Handles the subset used in
    the docs: #/##/### headers, * bullets, | tables |, ``` code ```, > notes,
    ---, and inline code/bold/links."""
    lines = md.split("\n")
    out, para, items = [], [], []
    i = 0

    def flush_para():
        if para:
            out.append("<p>" + _md_inline(html.escape(" ".join(para))) + "</p>")
            para.clear()

    def flush_list():
        if items:
            out.append("<ul>" + "".join(
                f"<li>{_md_inline(html.escape(x))}</li>" for x in items) + "</ul>")
            items.clear()

    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("```"):
            flush_para(); flush_list()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            out.append("<pre>" + html.escape("\n".join(buf)) + "</pre>")
            i += 1
            continue
        if "|" in ln and i + 1 < len(lines) and lines[i + 1].strip() and \
                set(lines[i + 1].strip()) <= set("|-: "):
            flush_para(); flush_list()
            hdr = [c.strip() for c in ln.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th = "".join(f"<th>{_md_inline(html.escape(c))}</th>" for c in hdr)
            trs = "".join("<tr>" + "".join(
                f"<td>{_md_inline(html.escape(c))}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f"<table><tr>{th}</tr>{trs}</table>")
            continue
        s = ln.strip()
        if not s:
            flush_para(); flush_list()
        elif s.startswith("### "):
            flush_para(); flush_list(); out.append(f"<h3>{_md_inline(html.escape(s[4:]))}</h3>")
        elif s.startswith("## "):
            flush_para(); flush_list()
            out.append(f'<h2 style="margin-top:20px">{_md_inline(html.escape(s[3:]))}</h2>')
        elif s.startswith("# "):
            flush_para(); flush_list(); out.append(f"<h1>{_md_inline(html.escape(s[2:]))}</h1>")
        elif s == "---":
            flush_para(); flush_list()
            out.append('<hr style="border:none;border-top:1px solid var(--line);margin:18px 0">')
        elif s.startswith("* ") or s.startswith("- "):
            flush_para(); items.append(s[2:])
        elif s.startswith("> "):
            flush_para(); flush_list()
            out.append(f'<div class="muted" style="border-left:3px solid var(--warn);'
                       f'padding-left:12px;margin:10px 0">{_md_inline(html.escape(s[2:]))}</div>')
        else:
            para.append(s)
        i += 1
    flush_para(); flush_list()
    return "\n".join(out)


def _load_doc(name):
    """Find a shipped doc (WEBGUI.md, CREDENTIALS.md) next to the install root."""
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(os.path.dirname(here), name),  # /opt/netconfig/<name>
                 os.path.join(here, name),
                 os.path.join(os.getcwd(), name)):
        try:
            with open(cand, encoding="utf-8") as f:
                return f.read()
        except OSError:
            continue
    return None


APP_VERSION = __package_version__

_DEVICE_TYPES = [("system", "System"), ("network", "Network"), ("application", "Application")]


def _dtypes(dev):
    raw = (dev.get("device_type") or "") if dev else ""
    ts = {t for t in re.split(r"[,\s]+", raw) if t in ("system", "network", "application")}
    return ts or {"network"}


def _is_managed_device(dev):
    """True when SSH/config/SNMP management applies to this inventory item."""
    return bool(_dtypes(dev) & {"system", "network"})


def _ok_badge(ok):
    return '<span class="badge b-ok">ok</span>' if ok else '<span class="badge b-bad">fail</span>'


def _fmt_bps(bps):
    if bps is None:
        return "\u2014"
    units = ["bps", "Kbps", "Mbps", "Gbps"]
    v = float(bps)
    for u in units:
        if v < 1000:
            return f"{v:.0f} {u}" if u == "bps" else f"{v:.1f} {u}"
        v /= 1000
    return f"{v:.1f} Tbps"


def _fmt_speed(bits):
    if not bits:
        return "\u2014"
    v = float(bits)
    for u in ["bps", "Kbps", "Mbps", "Gbps"]:
        if v < 1000:
            return f"{v:.0f} {u}"
        v /= 1000
    return f"{v:.0f} Tbps"


def _oper_badge(oper):
    cls = "b-ok" if oper == "up" else ("b-dim" if oper in ("down", "notPresent") else "b-chg")
    return f'<span class="badge {cls}">{html.escape(oper or "?")}</span>'



def render_sidebar_nav(links, current_path=""):
    cur = urllib.parse.urlsplit(current_path or "")
    path_only = cur.path or "/"
    tab = urllib.parse.parse_qs(cur.query).get("tab", [""])[0]

    def active(url):
        if url == "/operations?tab=intelligence":
            return path_only == "/operations" and tab == "intelligence"
        if url == "/operations":
            return path_only == "/operations" and tab != "intelligence"
        if url == "/requests":
            return path_only == "/requests" or path_only.startswith("/request")
        if url == "/vault":
            return path_only.startswith("/vault")
        return path_only == (urllib.parse.urlsplit(url).path or "/")

    # Backward compatible: flat [(url,label)] or grouped [(title,[(url,label),...])].
    grouped = bool(links and isinstance(links[0][1], (list, tuple)) and
                   (not links[0][1] or isinstance(links[0][1][0], (list, tuple))))
    groups = links if grouped else [("Navigation", links)]
    out = []
    for title, group_links in groups:
        if not group_links:
            continue
        items = [f'<a{" class=\"active\"" if active(url) else ""} href="{url}">{html.escape(label)}</a>'
                 for url, label in group_links]
        out.append(f'<div class="sidebar-section-title">{html.escape(title)}</div>'
                   '<nav class="nav-sidebar">' + "".join(items) + '</nav>')
    return "".join(out)


def _sensor_card(title, state, value, detail):
    state = state if state in {"ok", "warn", "bad", "dim"} else "dim"
    return (f'<div class="sensor-card {state}"><div class="sensor-head"><span class="sensor-dot"></span>'
            f'{html.escape(str(title))}</div><div class="sensor-value">{html.escape(str(value))}</div>'
            f'<div class="sensor-detail">{html.escape(str(detail))}</div></div>')


def _mib_truth(value):
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "enabled", "enable", "detected", "active", "on"}:
        return True
    if text in {"2", "0", "false", "no", "disabled", "disable", "clear", "normal", "off"}:
        return False
    return None


def render_snmp_health_summary(handler, device, dev, fx):
    """Render operator health from the canonical SensorEngine snapshot only."""
    # MC-1 contract: this renderer is consumption-only.  It must not refresh
    # sensors or read raw collection tables to recompute health semantics.
    from .monitor_diagnostics import public_sensor_diagnostic
    sensors = [public_sensor_diagnostic(row) for row in handler.manager.sensors.list(device=device, limit=2000)]
    by_type = {}
    for sensor in sensors:
        by_type.setdefault(sensor.get("sensor_type"), []).append(sensor)

    def first(sensor_type):
        rows = by_type.get(sensor_type, [])
        return rows[0] if rows else None

    def card_state(status):
        return {
            "OK": "ok",
            "WARNING": "warn",
            "CRITICAL": "bad",
            "UNKNOWN": "dim",
        }.get(str(status or "UNKNOWN").upper(), "dim")

    def worst_status(rows):
        rank = {"UNKNOWN": 0, "OK": 1, "WARNING": 2, "CRITICAL": 3}
        if not rows:
            return "UNKNOWN"
        return max(
            (str(row.get("status") or "UNKNOWN").upper() for row in rows),
            key=lambda value: rank.get(value, 0),
        )

    def sensor_detail(sensor, fallback=""):
        if not sensor:
            return fallback
        message = str(sensor.get("message") or "").strip()
        if message:
            return message
        updated = sensor.get("updated_at")
        return f'Updated: {_fmt_ts(updated)}' if updated else fallback

    cards = []
    from .monitor import snmp_availability
    stale = snmp_availability(fx, handler.manager.settings, manager=handler.manager, device=device) == "out of date"

    reachability = first("device.reachability")
    if stale:
        cards.append(_sensor_card("Reachability", "dim", "Out of date",
                                  f'Last SNMP poll: {_fmt_ts(fx.get("last_polled"))}'))
    elif reachability:
        value = str(reachability.get("value") or "").strip().lower()
        if value == "reachable":
            display = "Reachable"
        elif value == "unreachable":
            display = "Unreachable"
        else:
            display = "Unknown"
        cards.append(_sensor_card(
            "Reachability", card_state(reachability.get("status")), display,
            sensor_detail(reachability, "No reachability observation collected")))
    else:
        cards.append(_sensor_card(
            "Reachability", "dim", "No data", "Reachability data has not been collected yet"))

    polling = first("device.polling")
    if stale:
        cards.append(_sensor_card("SNMP polling", "dim", "Out of date",
                                  f'Last SNMP poll: {_fmt_ts(fx.get("last_polled"))}'))
    elif polling:
        value = str(polling.get("value") or "").strip().lower()
        display = "Healthy" if value == "healthy" else ("Error" if value == "error" else "Unknown")
        cards.append(_sensor_card(
            "SNMP polling", card_state(polling.get("status")), display,
            sensor_detail(polling, "No poll observation collected")))
    else:
        cards.append(_sensor_card(
            "SNMP polling", "dim", "Not polled", "SNMP polling data is not available yet"))

    interface_status = by_type.get("interface.status", [])
    interface_errors = by_type.get("interface.errors", [])
    interface_discards = by_type.get("interface.discards", [])
    interface_util = by_type.get("interface.utilization", [])
    if interface_status:
        real_rows = [row for row in interface_status if str(row.get("resource") or "")]
        rows = real_rows or interface_status
        total = len(real_rows)
        if not real_rows and len(interface_status) == 1 and interface_status[0].get("status") == "UNKNOWN":
            total = 0
        ok_count = sum(1 for row in real_rows if row.get("status") == "OK")
        warning_count = sum(1 for row in real_rows if row.get("status") == "WARNING")
        critical_count = sum(1 for row in real_rows if row.get("status") == "CRITICAL")
        unknown_count = sum(1 for row in real_rows if row.get("status") == "UNKNOWN")
        combined = interface_status + interface_errors + interface_discards + interface_util
        state = card_state(worst_status(combined))
        if total:
            value = f"{ok_count}/{total} healthy"
            detail = (f"{warning_count} warning · {critical_count} critical · "
                      f"{unknown_count} unknown")
            # Legacy cumulative counters are retained as observations, but do
            # not describe them as rate-based measurement alerts.
            counter_rows = interface_errors + interface_discards
            legacy = [r for r in counter_rows if r.get("resource") and r.get("source") != "interface_channels"]
            measurements = [r for r in counter_rows if r.get("source") == "interface_channels"] + interface_util
            affected = {r.get("resource") for r in measurements
                        if r.get("status") in {"WARNING", "CRITICAL"}}
            if affected:
                detail += f" · {len(affected)} interface(s) with measurement alerts (conditions, not delivery receipts)"
            if legacy:
                detail += f" · {len(legacy)} legacy counter observation(s); rate not established"
        else:
            value = "No data"
            detail = sensor_detail(interface_status[0], "No interface evidence collected")
        cards.append(_sensor_card("Interface health", state, value, detail))
    else:
        cards.append(_sensor_card(
            "Interface health", "dim", "No data", "Interface monitoring data has not been collected yet"))

    fdb = first("endpoint.fdb_evidence")
    if fdb:
        raw = str(fdb.get("value") or "").strip()
        value = f"{raw} MACs" if raw else "No local evidence"
        cards.append(_sensor_card(
            "FDB / MAC learning", card_state(fdb.get("status")), value,
            sensor_detail(fdb, "No forwarding evidence collected")))
    else:
        cards.append(_sensor_card(
            "FDB / MAC learning", "dim", "No data", "MAC address learning data has not been collected yet"))

    l3 = first("endpoint.arp_evidence")
    if l3:
        raw = str(l3.get("value") or "").strip()
        value = f"{raw} entries" if raw else "No local evidence"
        cards.append(_sensor_card(
            "ARP / IP neighbor", card_state(l3.get("status")), value,
            sensor_detail(l3, "No ARP/IP-neighbor evidence collected")))
    else:
        cards.append(_sensor_card(
            "ARP / IP neighbor", "dim", "No data", "IP neighbor data has not been collected yet"))

    topology = first("topology.neighbor")
    managed = first("topology.managed_neighbor_count")
    unmanaged = first("topology.unmanaged_neighbor_count")
    if topology:
        raw = str(topology.get("value") or "").strip()
        value = f"{raw} observed" if raw else "No local evidence"
        detail_bits = []
        if managed and str(managed.get("value") or "").strip():
            detail_bits.append(f'{managed.get("value")} managed')
        if unmanaged and str(unmanaged.get("value") or "").strip():
            detail_bits.append(f'{unmanaged.get("value")} unmanaged')
        detail = " · ".join(detail_bits) or sensor_detail(topology, "No LLDP/CDP evidence collected")
        cards.append(_sensor_card(
            "Topology neighbors", card_state(topology.get("status")), value, detail))
    else:
        cards.append(_sensor_card(
            "Topology neighbors", "dim", "No data", "Network neighbor data has not been collected yet"))

    loop = first("loop_protection.health")
    if loop:
        message = str(loop.get("message") or "")
        enabled_match = re.search(r"Enabled ports=([^ ]+)", message)
        detected_match = re.search(r"Loop detected=(\d+)", message)
        history_match = re.search(r"Ports with loop history=(\d+)", message)
        last_match = re.search(r"Ports with recorded last event=(\d+)", message)
        detected = int(detected_match.group(1)) if detected_match else None
        if detected is None:
            value = "Loop status available"
        elif detected:
            value = f"Loop detected: {detected}"
        else:
            value = "No loop detected"
        detail_bits = []
        if enabled_match:
            detail_bits.append(f"Enabled ports: {enabled_match.group(1)}")
        if history_match:
            detail_bits.append(f"Ports with loop history: {history_match.group(1)}")
        if last_match:
            detail_bits.append(f"Ports with recorded last event: {last_match.group(1)}")
        cards.append(_sensor_card(
            "Loop Protection", card_state(loop.get("status")), value,
            " · ".join(detail_bits) or sensor_detail(loop, "Mapped Loop Protection evidence")))
    else:
        cards.append(_sensor_card(
            "Loop Protection", "dim", "No mapped data", "No mapped Loop Protection Sensor available"))

    health_panel = ('<div class="panel"><h2>Device health</h2>'
                    '<p class="muted">Status cards show the latest collected monitoring data. Opening this page does not poll devices.</p>'
                    f'<div class="sensor-grid">{"".join(cards)}</div></div>')

    # MC-2: history is read from durable Sensor transitions only.  Rendering the
    # timeline must not trigger collection or mutate Sensor state.
    transitions = handler.manager.sensors.transitions(device=device, limit=12)
    if transitions:
        badge_class = {
            "OK": "b-ok",
            "WARNING": "b-chg",
            "CRITICAL": "b-bad",
            "UNKNOWN": "b-dim",
        }
        rows = []
        for item in transitions:
            previous = str(item.get("previous_status") or "UNKNOWN").upper()
            current = str(item.get("new_status") or "UNKNOWN").upper()
            resource = str(item.get("resource") or "").strip()
            target = html.escape(str(item.get("sensor_type") or "Sensor"))
            if resource:
                target += f' <span class="muted">· {html.escape(resource)}</span>'
            rows.append(
                '<tr>'
                f'<td>{html.escape(_fmt_ts(item.get("observed_at")))}</td>'
                f'<td>{target}</td>'
                f'<td><span class="badge {badge_class.get(previous, "b-dim")}">{html.escape(previous)}</span></td>'
                '<td>→</td>'
                f'<td><span class="badge {badge_class.get(current, "b-dim")}">{html.escape(current)}</span></td>'
                '</tr>'
            )
        history_panel = (
            '<div class="panel"><h2>Recent sensor changes</h2>'
            '<p class="muted">Recent monitoring status changes for this device. Unknown means data is unavailable, not that the device has failed.</p>'
            '<div class="table-wrap"><table><thead><tr><th>Time</th><th>Sensor / resource</th>'
            '<th>From</th><th></th><th>To</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div></div>'
        )
    else:
        history_panel = (
            '<div class="panel"><h2>Recent sensor changes</h2>'
            '<p class="muted">No monitoring status changes have been recorded for this device yet.</p></div>'
        )

    return health_panel + history_panel

def _topology_role_score(node):
    if str(node.get("kind") or "").upper() == "SUBNET":
        return -100
    text = " ".join(str(node.get(key) or "") for key in (
        "label", "device", "platform", "device_type", "sys_name"
    )).lower()
    if "core" in text:
        return 60
    if any(word in text for word in ("router", "gateway", "firewall", "fortigate")):
        return 50
    if any(word in text for word in ("switch", "aruba", "cisco_ios")):
        return 30
    if "network" in text:
        return 20
    return 0


def _topology_layered_positions(nodes, edges, id_field):
    """Return deterministic, component-aware positions for a diagram canvas."""
    node_by_id = {
        str(node.get(id_field) or ""): node for node in nodes
        if str(node.get(id_field) or "")
    }
    adjacency = {node_id: set() for node_id in node_by_id}
    for edge in edges:
        src, dst = str(edge.get("from") or ""), str(edge.get("to") or "")
        if src in adjacency and dst in adjacency and src != dst:
            adjacency[src].add(dst)
            adjacency[dst].add(src)

    unseen = set(node_by_id)
    components = []
    while unseen:
        seed = min(unseen)
        stack, component = [seed], []
        unseen.remove(seed)
        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor in sorted(adjacency[current], reverse=True):
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        components.append(component)
    components.sort(key=lambda item: (-len(item), min(item)))

    width, y_cursor = 1200, 90
    positions = {}
    isolated = []
    for component in components:
        if len(component) == 1 and not adjacency[component[0]]:
            isolated.extend(component)
            continue
        root = max(
            component,
            key=lambda node_id: (
                _topology_role_score(node_by_id[node_id]),
                len(adjacency[node_id]),
                node_id,
            ),
        )
        layers, seen, frontier = [], {root}, [root]
        while frontier:
            layer = sorted(
                frontier,
                key=lambda node_id: (-len(adjacency[node_id]), str(
                    node_by_id[node_id].get("label") or
                    node_by_id[node_id].get("device") or node_id
                ).lower()),
            )
            layers.append(layer)
            next_frontier = []
            for node_id in layer:
                for neighbor in sorted(adjacency[node_id]):
                    if neighbor in component and neighbor not in seen:
                        seen.add(neighbor)
                        next_frontier.append(neighbor)
            frontier = next_frontier
        for depth, layer in enumerate(layers):
            y = y_cursor + depth * 180
            for index, node_id in enumerate(layer):
                x = width * (index + 1) / (len(layer) + 1)
                positions[node_id] = (x, y)
        y_cursor += max(1, len(layers)) * 180 + 90

    if isolated:
        columns = min(6, len(isolated))
        for index, node_id in enumerate(sorted(isolated)):
            row, column = divmod(index, columns)
            positions[node_id] = (
                width * (column + 1) / (columns + 1),
                y_cursor + row * 150,
            )
        y_cursor += ((len(isolated) + columns - 1) // columns) * 150 + 40
    return positions, width, max(620, y_cursor)


def _topology_edge_label(edge):
    if edge.get("path_labels"):
        return " / ".join(str(value) for value in edge["path_labels"][:2])
    kind = str(edge.get("kind") or edge.get("evidence_kind") or "").upper()
    if kind in {"OBSERVED", "PHYSICAL_ADJACENCY"}:
        left = str(edge.get("local_port") or edge.get("outgoing_interface") or "")
        right = str(edge.get("remote_port") or edge.get("remote_interface") or edge.get("target_interface") or "")
        label = f"{left} ↔ {right}".strip(" ↔")
        count = int(edge.get("link_count") or 0)
        if count > 1:
            label = f"{label} · {count} links" if label else f"{count} links"
        return label
    if kind == "DIRECTLY_CONNECTED":
        interface = str(edge.get("outgoing_interface") or "")
        addresses = ", ".join(str(value) for value in edge.get("interface_addresses") or [])
        return " · ".join(value for value in (interface, addresses) if value)
    if kind == "NEXT_HOP":
        interface = str(edge.get("outgoing_interface") or "")
        next_hop = str(edge.get("next_hop") or "")
        target = str(edge.get("target_interface") or "")
        path = f"{interface} → {next_hop}".strip(" →")
        return f"{path} · {target}" if path and target else path or target
    if kind in {"INFERRED", "FDB_PATH"}:
        return "FDB reachability"
    return kind.replace("_", " ").title()


def _l3_freshness_state(edge):
    if edge.get("kind") not in {"DIRECTLY_CONNECTED", "NEXT_HOP"}:
        return "NOT_APPLICABLE"
    state = edge.get("freshness_state")
    if state in {"FRESH", "STALE", "MIXED", "UNKNOWN"}:
        return state
    # Legacy aggregate fields describe only a representative observation.
    return "UNKNOWN"


def _topology_canvas_edges(edges, *, show_shared_nexthops=False):
    """Collapse reciprocal path evidence into one visual line, not overlays."""
    result, reciprocal, reachability = [], {}, {}
    subnet_members = {}
    for edge in edges:
        if str(edge.get("kind") or "") == "DIRECTLY_CONNECTED":
            subnet_members.setdefault(str(edge.get("to") or ""), set()).add(
                str(edge.get("from") or "")
            )
    shared_subnet_pairs = set()
    for members in subnet_members.values():
        ordered = sorted(member for member in members if member)
        for left_index, left in enumerate(ordered):
            for right in ordered[left_index + 1:]:
                shared_subnet_pairs.add((left, right))
    for source_edge in edges:
        edge = dict(source_edge)
        edge_kind = str(edge.get("kind") or "")
        evidence_kind = str(edge.get("evidence_kind") or "")
        src, dst = str(edge.get("from") or ""), str(edge.get("to") or "")
        if edge_kind == "FDB_PATH" or evidence_kind == "INFERRED":
            key = tuple(sorted((src, dst)))
            current = reachability.get(key)
            if current is None:
                reachability[key] = edge
                result.append(edge)
            else:
                current["evidence_count"] = int(current.get("evidence_count") or 1) + int(
                    edge.get("evidence_count") or 1
                )
            continue
        if edge_kind != "NEXT_HOP":
            result.append(edge)
            continue
        if (not show_shared_nexthops
                and tuple(sorted((src, dst))) in shared_subnet_pairs):
            # The subnet node already shows this hop without a duplicate chord.
            # Directional route truth remains in the L3 evidence table/API.
            continue
        key = (tuple(sorted((src, dst))), str(edge.get("vrf") or "default"))
        label = (
            f'{src.replace("device:", "")}→{dst.replace("device:", "")} '
            f'via {edge.get("next_hop") or "?"}'
        )
        if edge.get("outgoing_interface"):
            label += f' ({edge["outgoing_interface"]})'
        current = reciprocal.get(key)
        if current is None:
            edge["path_labels"] = [label]
            edge["from"], edge["to"] = key[0]
            reciprocal[key] = edge
            result.append(edge)
        else:
            if label not in current["path_labels"]:
                current["path_labels"].append(label)
            left, right = _l3_freshness_state(current), _l3_freshness_state(edge)
            current["freshness_state"] = ("UNKNOWN" if "UNKNOWN" in {left, right}
                                          else left if left == right else "MIXED")
            current["route_count"] = int(current.get("route_count") or 0) + int(
                edge.get("route_count") or 0
            )
    return result


def _topology_flag(q, name):
    return str((q.get(name) or [""])[0]).lower() in {"1", "true", "yes", "on"}


def _topology_url(view, *, show_inferred=False, show_unconnected=False,
                  include_stale=False, show_shared_nexthops=False):
    params = {"view": view}
    if show_inferred:
        params["show_inferred"] = "1"
    if show_unconnected:
        params["show_unconnected"] = "1"
    if include_stale:
        params["include_stale"] = "1"
    if show_shared_nexthops:
        params["show_shared_nexthops"] = "1"
    return "/topology?" + urllib.parse.urlencode(params)


def _topology_view_tabs(active, *, show_inferred=False,
                        show_unconnected=False, include_stale=False,
                        show_shared_nexthops=False):
    items = []
    for key, label in (("physical", "Physical"), ("l3", "Layer 3"), ("combined", "Combined")):
        cls = "badge b-ok" if active == key else "badge b-dim"
        href = _topology_url(
            key, show_inferred=show_inferred,
            show_unconnected=show_unconnected,
            include_stale=(include_stale and key in {"l3", "combined"}),
            show_shared_nexthops=show_shared_nexthops,
        )
        items.append(f'<a class="{cls}" href="{html.escape(href, quote=True)}">{label}</a>')
    return ('<div class="panel"><h2>Topology view</h2><nav aria-label="Topology views">' + ' '.join(items)
            + '</nav><p>Physical defaults to observed LLDP/CDP links. Layer 3 uses saved interface and route evidence. '
            'Combined overlays those two trusted layers. Inferred FDB/MAC reachability is optional and never means physical adjacency. '
            '<a href="/topology?view=l3#route-learning">Check route learning status</a></p></div>')


def _topology_svg_export_control():
    return ('<button type="button" class="ghost" id="topology-export-svg">Download selected diagram SVG</button>'
            '<span id="topology-export-status" role="status" class="muted"></span>')


def _topology_print_caption(view):
    label = {"physical": "Physical (L2)", "l3": "Layer 3", "combined": "Combined"}[view]
    return (f'<div class="topology-print-caption"><b>NetConfig · {label}</b><br>'
            'Current visible diagram only; current pan and zoom may clip elements. '
            'Saved evidence is not live connectivity or forwarding proof. '
            'Internal — Restricted. Not a sanitized or complete evidence export.</div>')


def _render_l3_topology_page(handler, q, sess, view):
    from .web_evidence import route_learning_panel
    include_stale = _topology_flag(q, "include_stale")
    show_inferred = _topology_flag(q, "show_inferred")
    show_unconnected = _topology_flag(q, "show_unconnected")
    show_shared_nexthops = _topology_flag(q, "show_shared_nexthops")
    graph = (handler.manager.combined_topology_graph(include_stale=include_stale)
             if view == "combined" else handler.manager.l3_topology_graph(include_stale=include_stale))
    all_nodes = list(graph.get("nodes", []))
    all_edges = list(graph.get("edges", []))
    hidden_inferred = sum(1 for edge in all_edges if edge.get("kind") == "FDB_PATH")
    edges = [edge for edge in all_edges
             if show_inferred or edge.get("kind") != "FDB_PATH"]
    combined = view == "combined"
    # Connected networks remain evidence, not extra Combined diagram nodes.
    # Never suppress a next-hop chord when its subnet is no longer drawn.
    diagram_edges = ([edge for edge in edges if edge.get("kind") != "DIRECTLY_CONNECTED"]
                     if combined else edges)
    canvas_edges = _topology_canvas_edges(
        diagram_edges, show_shared_nexthops=combined or show_shared_nexthops)
    diagram_nodes = ([node for node in all_nodes if node.get("kind") == "DEVICE"]
                     if combined else all_nodes)
    subnet_nodes = {node["id"]: node for node in all_nodes if node.get("kind") == "SUBNET"}
    connected_details = {}
    for edge in edges:
        if edge.get("kind") != "DIRECTLY_CONNECTED":
            continue
        subnet = subnet_nodes.get(edge.get("to"), {})
        prefix = str(subnet.get("label") or ", ".join(edge.get("destination_prefixes") or []))
        interface = str(edge.get("outgoing_interface") or "-")
        addresses = ", ".join(str(value) for value in edge.get("interface_addresses") or [])
        detail = f'{prefix} · {interface} · VRF {edge.get("vrf") or "default"}'
        if addresses:
            detail += " · " + addresses
        freshness = _l3_freshness_state(edge)
        if freshness != "FRESH":
            detail += " · " + freshness + " freshness"
        connected_details.setdefault(edge.get("from"), []).append(detail)
    evidence_node_ids = {
        str(value) for edge in edges for value in (edge.get("from"), edge.get("to"))
        if value
    }
    for row in graph.get("unresolved_next_hops", []) + graph.get("ambiguous_next_hops", []):
        if row.get("device"):
            evidence_node_ids.add("device:" + str(row["device"]))
    for row in graph.get("collection_status", []):
        if (int(row.get("route_count") or 0) or int(row.get("interface_count") or 0)) and row.get("device"):
            evidence_node_ids.add("device:" + str(row["device"]))
    nodes = diagram_nodes if show_unconnected else [
        node for node in diagram_nodes if str(node.get("id") or "") in evidence_node_ids]
    hidden_nodes = len(diagram_nodes) - len(nodes)
    summary = graph.get("summary", {})
    positions, canvas_width, canvas_height = _topology_layered_positions(
        nodes, canvas_edges, "id"
    )
    from .topology_export import apply_saved as _apply_saved, toolbar as _diagram_toolbar
    positions, canvas_width, canvas_height = _apply_saved(handler.manager, view, positions, canvas_width, canvas_height)
    layout_key = f"netconfig-topology-layout-{'v3' if combined else 'v2'}-{view}"
    svg = [
        f'<div class="topology-shell"><svg id="topology-canvas" '
        f'data-layout-key="{layout_key}" viewBox="0 0 {canvas_width} {canvas_height}" '
        'role="img" aria-label="Layer 3 routing topology"><g id="topology-viewport">'
    ]
    for edge in canvas_edges:
        src, dst = edge.get("from", ""), edge.get("to", "")
        if src not in positions or dst not in positions:
            continue
        x1, y1 = positions[src]; x2, y2 = positions[dst]
        kind = str(edge.get("kind") or "UNKNOWN")
        css = {
            "PHYSICAL_ADJACENCY": "physical",
            "DIRECTLY_CONNECTED": "l3-connected",
            "NEXT_HOP": "routing",
            "FDB_PATH": "reachability",
        }.get(kind, "routing")
        title = (f'{kind} · VRF {edge.get("vrf") or "-"} · next-hop {edge.get("next_hop") or "-"} · '
                 f'{edge.get("route_origin") or "-"} · {edge.get("route_confidence") or "-"} · '
                 f'{edge.get("resolution_state") or "-"} · {edge.get("evidence_ref") or ""} · '
                 f'Destinations: {", ".join(edge.get("destination_prefixes") or []) or "-"}')
        freshness = _l3_freshness_state(edge)
        edge_label = _topology_edge_label(edge)
        if freshness not in {"FRESH", "NOT_APPLICABLE"}:
            css += " freshness-" + freshness.lower()
            title += " · " + freshness + " freshness"
            edge_label = (edge_label + " · " if edge_label else "") + freshness
        svg.append(
            f'<line class="topology-edge {css}" data-from="{html.escape(src, quote=True)}" '
            f'data-to="{html.escape(dst, quote=True)}" x1="{x1:.1f}" y1="{y1:.1f}" '
            f'x2="{x2:.1f}" y2="{y2:.1f}"><title>{html.escape(title)}</title></line>')
        if edge_label:
            svg.append(
                f'<text class="topology-edge-label" data-from="{html.escape(src, quote=True)}" '
                f'data-to="{html.escape(dst, quote=True)}" x="{(x1 + x2) / 2:.1f}" '
                f'y="{(y1 + y2) / 2 - 7:.1f}" text-anchor="middle">'
                f'{html.escape(edge_label)}</text>')
    for node in nodes:
        node_id = node.get("id", ""); x, y = positions[node_id]
        label = str(node.get("label") or node.get("device") or node_id)
        sub = str(node.get("vrf") or node.get("host") or node.get("kind") or "")
        node_kind = str(node.get("kind") or "UNKNOWN").lower()
        state = "observed" if node_kind == "device" else "unknown"
        radius = 40 if node_kind == "subnet" else 48
        details = label + " · " + sub
        if combined and node_kind == "device":
            networks = connected_details.get(node_id, [])
            details += "\n\nConnected networks\n" + ("\n".join(sorted(set(networks)))
                                                        if networks else "No collected connected networks")
        detail_attrs = (f' data-topology-details="{html.escape(details, quote=True)}"'
                        f' aria-label="{html.escape(details, quote=True)}"'
                        if combined and node_kind == "device" else "")
        svg.append(
            f'<g class="topology-node kind-{html.escape(node_kind)} state-{state}" tabindex="0" data-node="{html.escape(node_id, quote=True)}" '
            f'data-default-x="{x:.1f}" data-default-y="{y:.1f}" data-x="{x:.1f}" data-y="{y:.1f}"{detail_attrs} '
            f'transform="translate({x:.1f} {y:.1f})"><title>{html.escape(details)}</title>'
            f'<circle r="{radius}"></circle><text class="topology-node-name" text-anchor="middle" y="-3">{html.escape(label[:28])}</text>'
            f'<text class="topology-node-sub" text-anchor="middle" y="16">{html.escape(sub[:28])}</text></g>')
    svg.append('</g></svg></div>')

    edge_rows = ''
    for edge in edges:
        edge_rows += (
            f'<tr><td>{html.escape(str(edge.get("kind") or ""))}</td>'
            f'<td>{html.escape(str(edge.get("from") or "").replace("device:", ""))}</td>'
            f'<td>{html.escape(str(edge.get("to") or "").replace("device:", ""))}</td>'
            f'<td>{html.escape(str(edge.get("vrf") or "-"))}</td>'
            f'<td>{html.escape(str(edge.get("next_hop") or "-"))}</td>'
            f'<td>{html.escape(str(edge.get("outgoing_interface") or "-"))}</td>'
            f'<td>{html.escape(str(edge.get("evidence_state") or ""))}</td>'
            f'<td>{html.escape(_l3_freshness_state(edge))} freshness</td>' 
            f'<td>{html.escape(str(edge.get("route_origin") or ""))}</td>'
            f'<td>{html.escape(str(edge.get("route_confidence") or ""))}</td>'
            f'<td>{html.escape(str(edge.get("resolution_state") or ""))}</td>'
            f'<td>{html.escape(str(edge.get("confidence") or ""))}</td>'
            f'<td>{html.escape(str(edge.get("resolution_detail") or ""))}</td>'
            f'<td>{int(edge.get("route_count") or 0)}</td></tr>')

    issue_rows = ''
    for row in graph.get("ambiguous_next_hops", []):
        issue_rows += (f'<tr><td><span class="badge b-bad">AMBIGUOUS</span></td><td>{html.escape(row.get("device", ""))}</td>'
                       f'<td>{html.escape(row.get("vrf", ""))}</td><td>{html.escape(row.get("destination_prefix", ""))}</td>'
                       f'<td>{html.escape(row.get("next_hop", ""))}</td>'
                       f'<td>{html.escape(row.get("route_origin", ""))}</td><td>{html.escape(row.get("route_confidence", ""))}</td>'
                       f'<td>{html.escape(row.get("resolution_detail") or ", ".join(row.get("candidates") or []))}</td></tr>')
    for row in graph.get("unresolved_next_hops", []):
        issue_rows += (f'<tr><td><span class="badge b-dim">UNKNOWN</span></td><td>{html.escape(row.get("device", ""))}</td>'
                       f'<td>{html.escape(row.get("vrf", ""))}</td><td>{html.escape(row.get("destination_prefix", ""))}</td>'
                       f'<td>{html.escape(row.get("next_hop", ""))}</td>'
                       f'<td>{html.escape(row.get("route_origin", ""))}</td><td>{html.escape(row.get("route_confidence", ""))}</td>'
                       f'<td>{html.escape(row.get("resolution_detail") or "no unique managed next-hop match")}</td></tr>')

    stale_link = _topology_url(
        view, show_inferred=show_inferred,
        show_unconnected=show_unconnected, include_stale=not include_stale,
        show_shared_nexthops=show_shared_nexthops)
    inferred_link = _topology_url(
        view, show_inferred=not show_inferred,
        show_unconnected=show_unconnected, include_stale=include_stale,
        show_shared_nexthops=show_shared_nexthops)
    unconnected_link = _topology_url(
        view, show_inferred=show_inferred,
        show_unconnected=not show_unconnected, include_stale=include_stale,
        show_shared_nexthops=show_shared_nexthops)
    shared_nexthop_link = _topology_url(
        view, show_inferred=show_inferred,
        show_unconnected=show_unconnected, include_stale=include_stale,
        show_shared_nexthops=not show_shared_nexthops)
    visible_devices = sum(1 for node in nodes if node.get("kind") == "DEVICE")
    toolbar = (
        f'<div class="topology-toolbar"><div><b>{visible_devices}</b> visible devices'
        f' / {int(summary.get("managed_devices", 0))} inventory · '
        f'<b>{int(summary.get("subnets", 0))}</b> connected subnets ({int(summary.get("transit_subnets", 0))} shared) · <b>{int(summary.get("next_hop_edges", 0))}</b> resolved next-hop edges · '
        f'<b>{int(summary.get("unresolved_next_hops", 0))}</b> unknown · <b>{int(summary.get("ambiguous_next_hops", 0))}</b> ambiguous</div>'
        f'<div class="topology-actions"><a class="badge b-dim" href="{html.escape(stale_link, quote=True)}">{"Hide" if include_stale else "Show"} stale evidence</a> '
        + (f'<a class="badge {"b-chg" if show_inferred else "b-dim"}" href="{html.escape(inferred_link, quote=True)}">'
           f'{"Hide" if show_inferred else "Show"} inferred FDB paths ({hidden_inferred})</a> ' if view == "combined" else '')
        + (f'<a class="badge {"b-chg" if show_shared_nexthops else "b-dim"}" href="{html.escape(shared_nexthop_link, quote=True)}">'
           f'{"Hide" if show_shared_nexthops else "Show"} next-hop lines on shared subnets</a> ' if not combined else '')
        + f'<a class="badge {"b-chg" if show_unconnected else "b-dim"}" href="{html.escape(unconnected_link, quote=True)}">'
        f'{"Hide" if show_unconnected else "Show"} unconnected inventory ({hidden_nodes})</a> '
        f'<button type="button" class="ghost" id="topology-fit">Reset view</button><button type="button" class="ghost" id="topology-reset">Reset layout</button><button type="button" class="ghost" id="topology-print">Print visible diagram</button>{_topology_svg_export_control()}</div></div>')
    note = ('<div class="topology-legend"><span><i class="topology-swatch"></i>PHYSICAL LLDP/CDP</span>'
            + ('' if combined else '<span><i class="topology-swatch connected"></i>DIRECTLY CONNECTED SUBNET</span>')
            + '<span><i class="topology-swatch routing"></i>RESOLVED NEXT-HOP ROUTE</span>'
            + '<span>STALE / MIXED / UNKNOWN freshness: warning lines; not current forwarding proof</span>'
            + ('<span><i class="topology-swatch inferred"></i>FDB REACHABILITY</span>' if show_inferred else '')
            + ('' if combined else '<span><i class="topology-swatch unknown"></i>Subnet / unknown evidence</span>')
            + '</div>'
            '<p class="topology-note">This view uses previously collected network data. Opening it does not poll devices. '
            'A next-hop IP becomes a managed-device edge only when it uniquely matches fresh interface evidence in the same VRF. '
            'A static route is CONFIRMED only when the saved running configuration and the active route table agree on its VRF, destination and next hop. '
            'Dynamically learned routes remain current observations rather than configured intent. '
            + ('Hover or focus a device to see its connected networks; tap a device on a touch screen. '
               'Next-hop routes stay visible even when devices share a subnet. '
               if combined else
               'Interface addresses create connected subnet nodes. Use Show next-hop lines on shared subnets to keep directional routing visible alongside the subnet. ')
            + 'FDB/MAC learning is an optional reachability overlay, never a physical or routing link.</p>')
    learning = route_learning_panel(handler, sess, summary=summary, include_stale=include_stale,
                                    stale_link=stale_link)
    return (_topology_view_tabs(
                view, show_inferred=show_inferred,
                show_unconnected=show_unconnected, include_stale=include_stale,
                show_shared_nexthops=show_shared_nexthops)
            + learning + f'<div class="panel topology-print-panel">{_topology_print_caption(view)}{toolbar}{_diagram_toolbar(handler, view, sess, q)}{note}{"".join(svg)}</div>{_TOPOLOGY_JS}'
            f'<div class="panel"><h3>L3 evidence</h3><table><tr><th>Kind</th><th>From</th><th>To</th><th>VRF</th><th>Next hop</th><th>Interface</th><th>Evidence</th><th>Freshness</th><th>Route source</th><th>Route proof</th><th>Resolution</th><th>Confidence</th><th>Resolution evidence</th><th>Routes</th></tr>'
            f'{edge_rows or "<tr><td colspan=14 class=muted>No visible L3 graph evidence yet. Run normal configuration collection on supported Layer-3 devices.</td></tr>"}</table></div>'
            f'<div class="panel"><h3>Unresolved / ambiguous next hops</h3><table><tr><th>State</th><th>Device</th><th>VRF</th><th>Destination</th><th>Next hop</th><th>Route source</th><th>Route proof</th><th>Evidence</th></tr>'
            f'{issue_rows or "<tr><td colspan=8 class=muted>No unresolved or ambiguous next-hop evidence.</td></tr>"}</table></div>')


_ASSET_EXPORT_COLUMNS = ("Device", "sysName", "Chassis serial", "Chassis MAC",
                         "Chassis ID", "Reported model", "Capabilities", "Saved identity source",
                         "Identity observed (UTC)", "Saved interfaces")


def _asset_export_value(value):
    """Conservative export-only refusal of unsafe or credential-like text.

    Not a general secret detector: arbitrary mislabeled values cannot be certified
    by inspecting text. The source must already be the admitted display projection.
    """
    import unicodedata

    if not isinstance(value, str) or not value.strip():
        return "Unknown"
    normalized = unicodedata.normalize("NFKC", value)
    if (len(value) > 256 or any(c in normalized for c in "<>")
            or any(unicodedata.category(c).startswith("C") for c in value)
            or re.search(r"\b(?:password|passwd|passphrase|secret|community|token|credential|authorization)\b"
                         r"|\b(?:private|api|access)[ _-]*key\b|-----BEGIN|://", normalized, re.I)):
        return "Excluded (unsafe text)"
    return value


def _asset_csv_export_panel(rows):
    """Serialize only the fixed columns of the already displayed identity rows."""
    import csv
    import io
    import json
    import unicodedata

    from .web_evidence import _csv_cell

    if not rows:
        return '<p class="muted">Asset CSV unavailable: no displayed identity rows.</p>'

    def cell(value):
        # Use the existing CSV formula defense, including compatibility-form prefixes.
        safe = _csv_cell(value)
        if not safe.startswith("'") and unicodedata.normalize("NFKC", safe).lstrip().startswith(("=", "+", "-", "@")):
            safe = "'" + safe
        output = io.StringIO(newline="")
        csv.writer(output, quoting=csv.QUOTE_ALL).writerow([safe])
        return output.getvalue().removesuffix("\r\n")

    safe_rows = [tuple(_asset_export_value(v) for v in row) for row in rows]
    if any(len(row) != len(_ASSET_EXPORT_COLUMNS) for row in safe_rows):
        return '<p class="muted">Asset CSV unavailable: inconsistent displayed fields.</p>'
    payload = html.escape(json.dumps({"headers": [cell(v) for v in _ASSET_EXPORT_COLUMNS],
                                      "rows": [[cell(v) for v in row] for row in safe_rows]},
                                     ensure_ascii=False), quote=True)
    columns = " ".join(f'<label><input type="checkbox" data-asset-column="{i}"'
                       + (' checked' if i in (0, 7, 8) else '') + f'> {html.escape(label)}</label>'
                       for i, label in enumerate(_ASSET_EXPORT_COLUMNS))
    options = "".join(f'<option value="{i}">Row {i + 1}: {html.escape(row[0])}</option>'
                      for i, row in enumerate(safe_rows))
    return (f'<details id="asset-csv-export" data-asset-csv="{payload}">'
            '<summary>Export displayed asset evidence (CSV)</summary>'
            '<p class="muted">Local download from this loaded page only. No fresh data or session check. '
            'Choose the fields and range; review before sharing. Unsafe or credential-like text is excluded; '
            'this is not a general secret scanner. Source and UTC time describe the saved record.</p>'
            f'<fieldset><legend>Columns</legend>{columns}</fieldset>'
            '<label>Range <select data-asset-range><option value="all">All displayed rows</option>'
            f'{options}</select></label> '
            '<button type="button" data-asset-download disabled>Download CSV</button> '
            '<span role="status" data-asset-status>CSV unavailable until page script is ready.</span>'
            '</details>' + _ASSET_EXPORT_JS)


_ASSET_EXPORT_JS = r"""<script>
(function(){
  const root=document.getElementById('asset-csv-export');
  if(!root)return;
  const button=root.querySelector('[data-asset-download]');
  const range=root.querySelector('[data-asset-range]');
  const status=root.querySelector('[data-asset-status]');
  const columns=Array.from(root.querySelectorAll('[data-asset-column]'));
  let data;
  try{
    data=JSON.parse(root.getAttribute('data-asset-csv'));
    if(!Array.isArray(data.headers)||data.headers.length!==10||!Array.isArray(data.rows)||!data.rows.length||
       !data.headers.every(v=>typeof v==='string')||
       !data.rows.every(r=>Array.isArray(r)&&r.length===10&&r.every(v=>typeof v==='string')))throw Error('Invalid export data');
  }catch(e){status.textContent='CSV unavailable: invalid displayed data.';return;}
  function selection(){
    const indices=columns.filter(c=>c.checked).map(c=>Number(c.getAttribute('data-asset-column')));
    if(!indices.length||indices.some(i=>!Number.isInteger(i)||i<0||i>=data.headers.length)||
       new Set(indices).size!==indices.length)return null;
    let rows;
    if(range.value==='all')rows=data.rows;
    else if(/^(0|[1-9][0-9]*)$/.test(range.value)&&Number(range.value)<data.rows.length)rows=[data.rows[Number(range.value)]];
    else return null;
    return {indices,rows};
  }
  function update(){
    const selected=selection();
    button.disabled=!selected;
    status.textContent=selected?selected.rows.length+' row(s), '+selected.indices.length+' column(s)':'Select at least one column and a valid range.';
  }
  columns.forEach(c=>c.addEventListener('change',update));
  range.addEventListener('change',update);
  button.addEventListener('click',function(){
    const selected=selection();
    if(!selected){update();return;}
    const csv='\uFEFF'+[data.headers,...selected.rows].map(row=>selected.indices.map(i=>row[i]).join(',')).join('\r\n')+'\r\n';
    let url,link;
    try{
      url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
      link=document.createElement('a');link.href=url;link.download='netconfig-asset-evidence.csv';
      document.body.appendChild(link);link.click();
      status.textContent='Local CSV download requested. Review before sharing.';
    }catch(e){status.textContent='Local CSV download failed.';}
    finally{if(link)link.remove();if(url)setTimeout(()=>URL.revokeObjectURL(url),1000);}
  });
  update();
})();
</script>"""


def _managed_identity_table(identities):
    """Display only admitted saved identity metadata, not identity inference."""
    def value(raw):
        return raw if isinstance(raw, str) and raw.strip() else "Unknown"

    def observed_at(raw):
        if type(raw) not in (int, float) or not raw > 0:
            return "Unknown"
        try:
            return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(raw))
        except (ValueError, OverflowError, OSError):
            return "Unknown"

    rows = []
    export_rows = []
    for record in identities:
        fields = ("device", "sys_name", "chassis_serial", "chassis_mac",
                  "chassis_id", "chassis_model", "sys_cap_enabled", "source")
        display = tuple(value(record.get(key)) for key in fields) + (
            observed_at(record.get("ts")), str(len(record.get("interfaces") or [])))
        export_rows.append(display)
        cells = "".join(f'<td>{html.escape(v)}</td>' for v in display)
        rows.append(f'<tr>{cells}</tr>')
    empty = '<tr><td colspan="10" class="muted">No saved managed identity rows available.</td></tr>'
    return ('<div class="panel"><h3>Managed identity</h3>'
            '<p class="muted">Saved identity record only; source and observation time belong to that record, '
            'not independent per-field verification or current physical identity. '
            'Missing fields are Unknown. OS and module coverage are not established by this view. '
            'Interface count is the number of available saved interface rows, not a complete hardware inventory.</p>'
            '<table><tr><th>Device</th><th>sysName</th><th>Chassis serial</th><th>Chassis MAC</th>'
            '<th>Chassis ID</th><th>Reported model</th><th>Capabilities</th><th>Saved identity source</th>'
            '<th>Identity observed (UTC)</th><th>Saved interfaces</th></tr>'
            + ("".join(rows) or empty) + '</table>' + _asset_csv_export_panel(export_rows) + '</div>')


def render_topology_page(handler, q, sess):
    view = str((q.get("view") or ["physical"])[0] or "physical").lower()
    if view not in {"physical", "l3", "combined"}:
        view = "physical"
    if view in {"l3", "combined"}:
        return _render_l3_topology_page(handler, q, sess, view)
    rows, identities, graph = handler.manager.physical_topology_context()
    show_inferred = _topology_flag(q, "show_inferred")
    show_unconnected = _topology_flag(q, "show_unconnected")
    show_shared_nexthops = _topology_flag(q, "show_shared_nexthops")
    all_nodes = list(graph.get("nodes", []))
    all_edges = list(graph.get("edges", []))
    observed_edges = list(graph.get("physical_edges") or [
        edge for edge in all_edges if edge.get("evidence_kind") == "OBSERVED"
    ])
    inferred_edges = list(graph.get("reachability_edges") or [
        edge for edge in all_edges if edge.get("evidence_kind") == "INFERRED"
    ])
    graph_edges = observed_edges + (inferred_edges if show_inferred else [])
    canvas_edges = _topology_canvas_edges(graph_edges)
    connected_devices = {
        str(value) for edge in graph_edges for value in (edge.get("from"), edge.get("to"))
        if value
    }
    graph_nodes = all_nodes if show_unconnected else [
        node for node in all_nodes if str(node.get("device") or "") in connected_devices]
    hidden_nodes = len(all_nodes) - len(graph_nodes)
    summary = graph.get("summary", {})
    unmanaged = [r for r in rows if r.get("resolution_state") == "UNMANAGED" or (not r.get("managed_neighbor") and not r.get("resolution_state"))]
    ambiguous = [r for r in rows if r.get("resolution_state") == "AMBIGUOUS"]

    # Deterministic component/layer positions; browser-local drag positions
    # override these without changing topology truth or persisted network state.
    positions, canvas_width, canvas_height = _topology_layered_positions(
        graph_nodes, canvas_edges, "device"
    )
    from .topology_export import apply_saved as _apply_saved, toolbar as _diagram_toolbar
    positions, canvas_width, canvas_height = _apply_saved(handler.manager, "physical", positions, canvas_width, canvas_height)
    svg = [
        f'<div class="topology-shell"><svg id="topology-canvas" '
        f'data-layout-key="netconfig-topology-layout-v2-physical" '
        f'viewBox="0 0 {canvas_width} {canvas_height}" role="img" '
        'aria-label="Interactive managed network topology"><g id="topology-viewport">'
    ]
    for edge in canvas_edges:
        src = edge.get("from", ""); dst = edge.get("to", "")
        if src not in positions or dst not in positions:
            continue
        x1, y1 = positions[src]; x2, y2 = positions[dst]
        kind = "observed" if edge.get("evidence_kind") == "OBSERVED" else "inferred"
        title = (f'{edge.get("evidence_kind", "")} {src} {edge.get("local_port", "")} → '
                 f'{dst} {edge.get("remote_port", "")} · {edge.get("protocol", "")} · '
                 f'{edge.get("evidence", "")}')
        edge_label = _topology_edge_label(edge)
        svg.append(
            f'<line class="topology-edge {kind}" data-from="{html.escape(src, quote=True)}" '
            f'data-to="{html.escape(dst, quote=True)}" x1="{x1:.1f}" y1="{y1:.1f}" '
            f'x2="{x2:.1f}" y2="{y2:.1f}"><title>{html.escape(title)}</title></line>')
        if edge_label:
            svg.append(
                f'<text class="topology-edge-label" data-from="{html.escape(src, quote=True)}" '
                f'data-to="{html.escape(dst, quote=True)}" x="{(x1 + x2) / 2:.1f}" '
                f'y="{(y1 + y2) / 2 - 7:.1f}" text-anchor="middle">'
                f'{html.escape(edge_label)}</text>')
    for node in graph_nodes:
        name = node.get("device", ""); x, y = positions[name]
        state = str(node.get("state", "UNKNOWN")).lower()
        host = str(node.get("host", "") or "")
        sub = host or str(node.get("sys_name", "") or "") or state.upper()
        title = f'{name} · {host or "no host"} · adjacency {state.upper()}'
        svg.append(
            f'<g class="topology-node state-{html.escape(state)}" tabindex="0" '
            f'data-node="{html.escape(name, quote=True)}" data-default-x="{x:.1f}" data-default-y="{y:.1f}" '
            f'data-x="{x:.1f}" data-y="{y:.1f}" transform="translate({x:.1f} {y:.1f})">'
            f'<title>{html.escape(title)}</title><circle r="48"></circle>'
            f'<text class="topology-node-name" text-anchor="middle" y="-3">{html.escape(name)}</text>'
            f'<text class="topology-node-sub" text-anchor="middle" y="16">{html.escape(sub[:28])}</text></g>')
    svg.append('</g></svg></div>')

    def topology_evidence_row(edge):
        observed = edge.get("evidence_kind") == "OBSERVED"
        badge = '<span class="badge b-ok">OBSERVED</span>' if observed else '<span class="badge b-chg">INFERRED</span>'
        return (
            f'<tr><td>{badge}</td><td>{html.escape(edge.get("from", ""))}</td>'
            f'<td>{html.escape(edge.get("local_port", ""))}</td><td>{html.escape(edge.get("to", ""))}</td>'
            f'<td>{html.escape(edge.get("remote_port", ""))}</td><td>{html.escape(edge.get("protocol", ""))}</td>'
            f'<td>{html.escape(edge.get("confidence", ""))}</td><td class="muted">{html.escape(edge.get("evidence", ""))}</td></tr>')
    evidence_rows = ''.join(topology_evidence_row(edge) for edge in graph_edges)
    inferred_rows = ''.join(topology_evidence_row(edge) for edge in inferred_edges)

    raw_rows = ''
    for r in rows:
        if r.get("managed_neighbor"):
            state = '<span class="badge b-ok">resolved</span>'
        elif r.get("resolution_state") == "AMBIGUOUS":
            state = '<span class="badge b-bad">AMBIGUOUS</span>'
        else:
            state = '<span class="badge b-bad">UNMANAGED</span>'
        raw_rows += (f'<tr><td>{html.escape(r["device"])}</td><td>{html.escape(r.get("local_port", ""))}</td>'
                     f'<td>{html.escape(r.get("sys_name") or r.get("chassis_id") or "?")}</td>'
                     f'<td>{html.escape(r.get("port_id", ""))}</td><td>{html.escape(r.get("protocol", ""))}</td><td>{state}</td>'
                     f'<td class="muted">{html.escape(r.get("resolution_evidence", ""))}</td></tr>')
    root = (q.get("impact_device") or [""])[0].strip()
    root_port = (q.get("impact_port") or [""])[0].strip()
    impact_html = '<p class="muted">Choose a managed root device to inspect observed downstream L2 impact.</p>'
    if root:
        try:
            impact = handler.manager.downstream_impact(root, root_port or None)
            items = ''.join(f'<li>depth {int(x["depth"])} — {html.escape(x["device"])} via {html.escape(x["via"])}</li>' for x in impact["devices"])
            impact_html = (f'<p><b>{impact["device_count"]}</b> downstream managed device(s), '
                           f'<b>{impact["edge_count"]}</b> observed edge(s).</p><ul>{items or "<li>None</li>"}</ul>'
                           f'<p class="muted">Scope: observed managed L2 adjacency only; inferred FDB paths are deliberately excluded.</p>')
        except ValueError as exc:
            impact_html = f'<div class="err">{html.escape(str(exc))}</div>'
    impact_opts = ['<option value="">Select root…</option>']
    for d in handler.manager.inv.all():
        name = d.get("name", "")
        sel = " selected" if name == root else ""
        impact_opts.append(f'<option value="{html.escape(name)}"{sel}>{html.escape(name)}</option>')
    action = ''
    if _can(sess["role"], "collect"):
        action = f'<form method=post action="/topology-discover">{handler._csrf_field()}<button>Discover now</button></form>'
    inferred_link = _topology_url(
        "physical", show_inferred=not show_inferred,
        show_unconnected=show_unconnected,
        show_shared_nexthops=show_shared_nexthops)
    unconnected_link = _topology_url(
        "physical", show_inferred=show_inferred,
        show_unconnected=not show_unconnected,
        show_shared_nexthops=show_shared_nexthops)
    toolbar = (f'<div class="topology-toolbar"><div><b>{len(graph_nodes)}</b> visible devices'
               f' / {int(summary.get("managed_nodes", 0))} inventory · '
               f'<b>{int(summary.get("observed_edges", 0))}</b> observed edges · '
               f'<b>{int(summary.get("inferred_edges", 0))}</b> inferred FDB paths '
               f'{"shown" if show_inferred else "hidden by default"}</div>'
               f'<div class="topology-actions"><a class="badge {"b-chg" if show_inferred else "b-dim"}" '
               f'href="{html.escape(inferred_link, quote=True)}">{"Hide" if show_inferred else "Show"} inferred FDB paths</a>'
               f'<a class="badge {"b-chg" if show_unconnected else "b-dim"}" '
               f'href="{html.escape(unconnected_link, quote=True)}">{"Hide" if show_unconnected else "Show"} unconnected inventory ({hidden_nodes})</a>'
               f'<button type="button" class="ghost" id="topology-fit">Reset view</button>'
               f'<button type="button" class="ghost" id="topology-reset">Reset layout</button><button type="button" class="ghost" id="topology-print">Print visible diagram</button>{_topology_svg_export_control()}{action}</div></div>')
    legend = ('<div class="topology-legend"><span><i class="topology-swatch"></i>OBSERVED LLDP/CDP</span>'
              + ('<span><i class="topology-swatch inferred"></i>INFERRED FDB/MAC reachability (not adjacency)</span>' if show_inferred else '')
              + '<span><i class="topology-swatch unknown"></i>No adjacency evidence</span></div>'
              '<p class="topology-note">Physical defaults to confirmed LLDP/CDP adjacency. FDB/MAC learning paths and devices without evidence are hidden unless explicitly enabled. '
              'Drag nodes to arrange the canvas. Wheel to zoom; drag empty space to pan. Layout is stored only in this browser and never changes network truth.</p>')
    inner = (f'<div class="panel topology-print-panel">{_topology_print_caption("physical")}{toolbar}{_diagram_toolbar(handler, "physical", sess, q)}{legend}{"".join(svg)}</div>{_TOPOLOGY_JS}'
             f'<div class="panel topology-evidence-table"><h3>Visible topology evidence</h3><table><tr><th>Evidence</th><th>From</th><th>Local port</th><th>To</th><th>Remote port</th><th>Protocol</th><th>Confidence</th><th>Evidence detail</th></tr>'
             f'{evidence_rows or "<tr><td colspan=8 class=muted>No confirmed managed adjacency yet. Use Discover now, or explicitly show inferred/unconnected evidence.</td></tr>"}</table>'
             f'<p class="muted">Only LLDP/CDP OBSERVED edges are physical adjacency and are traversed by downstream-impact analysis.</p></div>'
             + (f'<details class="panel"><summary>Inferred FDB/MAC reachability evidence · {len(inferred_edges)} path(s) · not physical adjacency</summary>'
                f'<table><tr><th>Evidence</th><th>From</th><th>Local port</th><th>To</th><th>Remote port</th><th>Protocol</th><th>Confidence</th><th>Evidence detail</th></tr>'
                f'{inferred_rows or "<tr><td colspan=8 class=muted>No inferred FDB/MAC paths.</td></tr>"}</table></details>' if not show_inferred else '')
             + _managed_identity_table(identities)
             + f'<div class="panel"><h3>Downstream impact</h3><form method=get action="/topology"><select name=impact_device>{"".join(impact_opts)}</select> '
             f'<input name=impact_port value="{html.escape(root_port)}" placeholder="optional root port"> <button class="ghost">Analyze</button></form>{impact_html}</div>'
             f'<details class="panel"><summary>Raw LLDP/CDP observations · {len(rows)} rows · {len(unmanaged)} unmanaged · {len(ambiguous)} ambiguous</summary>'
             f'<table><tr><th>Device</th><th>Local port</th><th>Neighbour</th><th>Remote port</th><th>Protocol</th><th>State</th><th>Resolution evidence</th></tr>'
             f'{raw_rows or "<tr><td colspan=7 class=muted>No LLDP/CDP neighbours collected yet.</td></tr>"}</table></details>')
    return _topology_view_tabs(
        "physical", show_inferred=show_inferred,
        show_unconnected=show_unconnected,
        show_shared_nexthops=show_shared_nexthops) + inner



def _interface_event_context(event):
    """Explain the saved event without inferring its historical policy."""
    kind = str(event.get("event_type") or "")
    source = event.get("source_type")
    if not (event.get("entity_type") == "interface" or kind in {"LINK_DOWN", "LINK_UP"}):
        return ""
    notes = []
    if source == "snmp_trap" and kind in {"LINK_DOWN", "LINK_UP"}:
        from .operational_events import _json_dict
        if _json_dict(event.get("metadata")).get("protocol") == "snmp-trap":
            notes.append("Saved wire trap is observation evidence, not a confirmed link alert.")
    if source == "sensor_transition" and kind.startswith(("interface.errors.", "interface.discards.")):
        if event.get("source") == "interface_channels":
            notes.append("Saved cumulative count is not the evaluated rate.")
        elif event.get("source") == "interface_stats":
            notes.append("Legacy cumulative counter evidence; a rate is not established by this event.")
    suppression = ("Marked suppressed" if event.get("suppressed") else "Not marked suppressed")
    notes.append("Recorded suppression: " + suppression + "; not proof of notification delivery.")
    notes.append("Current related Sensor is not proof of the historical policy or interface identity.")
    return '<div class="interface-event-context">' + ''.join('<p>' + html.escape(n) + '</p>' for n in notes) + '</div>'


def render_events_page(handler, q, sess):
        device = (q.get("device") or [""])[0]
        domain = str((q.get("domain") or [""])[0] or "").upper()
        rows = handler.manager.events.list(limit=500, device=device or None, domain=domain or None)
        options = '<option value="">All devices</option>' + ''.join(
            f'<option value="{html.escape(d["name"])}"{" selected" if device==d["name"] else ""}>{html.escape(d["name"])}</option>'
            for d in handler.manager.inv.all())
        domains = ["", "NETWORK", "SECURITY", "APPLICATION", "DATABASE", "STORAGE",
                   "SYSTEM", "CONFIGURATION", "IDENTITY", "EXTERNAL"]
        domain_options = ''.join(
            f'<option value="{html.escape(x)}"{" selected" if domain==x else ""}>{html.escape(x or "All domains")}</option>'
            for x in domains)

        body_rows = ""
        for r in rows:
            sup = '<span class="badge b-dim">suppressed</span>' if r.get("suppressed") else ''
            event_id = int(r.get("id") or 0)
            entity = r.get("entity_id") or r.get("device") or r.get("source") or "-"
            resource = r.get("resource") or r.get("interface") or "-"
            body_rows += (f'<tr><td class=muted>{_fmt_ts(r.get("observed_at") or r.get("last_ts"))}</td>'
                f'<td>{html.escape(r.get("domain", ""))}</td>'
                f'<td>{html.escape(r.get("severity", ""))}</td>'
                f'<td><a href="/events?id={event_id}"><b>{html.escape(r.get("event_type", ""))}</b></a></td>'
                f'<td>{html.escape(r.get("entity_type") or "-")}:{html.escape(str(entity))}</td>'
                f'<td>{html.escape(str(resource))}</td><td>{html.escape(r.get("status") or "-")}</td>'
                f'<td>{r.get("event_count",1)}</td><td>{sup}</td></tr>')

        detail = ""
        event_id_raw = str((q.get("id") or [""])[0] or "")
        if event_id_raw.isdigit():
            event = handler.manager.events.get(int(event_id_raw))
            if event:
                related = handler.manager.events.related_sensor(event)
                from .monitor_diagnostics import public_sensor_event
                event=public_sensor_event(event)
                related_html = '<span class="muted">No related current Sensor.</span>'
                if related:
                    related_html = (
                        f'<span class="badge {{"OK":"b-ok","WARNING":"b-chg","CRITICAL":"b-bad","UNKNOWN":"b-dim"}}.get(str(related.get("status") or "UNKNOWN").upper(), "b-dim")">'
                        f'{html.escape(str(related.get("status") or "UNKNOWN"))}</span> '
                        f'{html.escape(str(related.get("sensor_type") or ""))}'
                        + (f' · {html.escape(str(related.get("resource") or ""))}' if related.get("resource") else '')
                    )
                detail = (
                    f'<div class="panel"><h2>Event #{int(event["id"])} · {html.escape(str(event.get("event_type") or ""))}</h2>'
                    '<div class="kv-grid">'
                    f'<div><span class="muted">Domain</span><b>{html.escape(str(event.get("domain") or ""))}</b></div>'
                    f'<div><span class="muted">Source</span><b>{html.escape(str(event.get("source_type") or ""))} · {html.escape(str(event.get("source") or "-"))}</b></div>'
                    f'<div><span class="muted">Affected entity</span><b>{html.escape(str(event.get("entity_type") or "unknown"))}:{html.escape(str(event.get("entity_id") or "-"))}</b></div>'
                    f'<div><span class="muted">Resource</span><b>{html.escape(str(event.get("resource") or "-"))}</b></div>'
                    f'<div><span class="muted">Status / severity</span><b>{html.escape(str(event.get("status") or "OBSERVED"))} / {html.escape(str(event.get("severity") or "INFO"))}</b></div>'
                    f'<div><span class="muted">Event time</span><b>{html.escape(_fmt_ts(event.get("observed_at") or event.get("last_ts")))}</b></div>'
                    f'<div><span class="muted">Evidence reference</span><b>{html.escape(str(event.get("evidence_ref") or "-"))}</b></div>'
                    f'<div><span class="muted">Current related Sensor</span><b>{related_html}</b></div>'
                    '</div>'
                    f'<p>{html.escape(str(event.get("message") or ""))}</p>'
                    + _interface_event_context(event) + '</div>'
                )

        suppressions = handler.manager.events.suppressions(True)
        sup_rows = ''.join(f'<tr><td>{html.escape(x.get("root_device", ""))}:{html.escape(x.get("root_port", ""))}</td><td>{html.escape(x.get("target_device", ""))}</td><td>{_fmt_ts(x.get("expires_ts"))}</td><td>{html.escape(x.get("reason", ""))}</td></tr>' for x in suppressions)
        skips = handler.manager.events.suppression_skips(time.time() - 86400)
        skip_html = ""
        if skips:
            skip_html = ('<p class="err">Downstream alerts were not suppressed '
                         f'{len(skips)} time(s) in the last 24 hours, so related devices may have alerted too. Latest: '
                         f'{html.escape(skips[0]["target"])} — {html.escape(skips[0]["detail"])} '
                         f'({_fmt_ts(skips[0]["ts"])}). Details are in the <a href="/audit">audit log</a>.</p>')
        tabs = handler._correlation_workspace_tabs("events") if hasattr(handler, "_correlation_workspace_tabs") else ""
        inner = (tabs + detail +
                 f'<div class="panel"><h2>Operational Events</h2><p class="muted">Events record changes in monitoring status across devices, systems and applications. Unknown means data is missing, not automatically a critical fault.</p>'
                 f'<form method=get action="/events"><div class="row"><select name=device>{options}</select><select name=domain>{domain_options}</select><button class=ghost>Filter</button></div></form>'
                 f'<div class="table-wrap"><table><tr><th>Observed</th><th>Domain</th><th>Severity</th><th>Event</th><th>Entity</th><th>Resource</th><th>Status</th><th>Count</th><th>State</th></tr>{body_rows or "<tr><td colspan=9 class=muted>No operational events.</td></tr>"}</table></div></div>'
                 f'<div class="panel"><h3>Active dependency suppressions</h3>{skip_html}<div class="table-wrap"><table><tr><th>Upstream</th><th>Suppressed device</th><th>Expires</th><th>Reason</th></tr>{sup_rows or "<tr><td colspan=4 class=muted>None.</td></tr>"}</table></div></div>')
        return handler._send(handler._page("Events", inner, sess))


def render_netflow_section(handler, dev, collector):
    from .web_traffic import fmt_bytes, render_device_traffic, history_notice
    m = handler.manager
    port = m.settings.get("netflow_port", 2055)
    col = collector
    if not m.settings.get("netflow_enabled"):
        status = ('<span class="badge b-dim">collector off</span> — turn it on in '
                  'Settings → NetFlow.')
    elif not col:
        status = '<span class="badge b-bad">collector not running</span>'
    else:
        st = col.status()
        status = (f'<span class="badge b-ok">listening udp/{st["port"]}</span> · '
                  f'{col.packet_count(dev["host"])} packet(s) received from this device')

    flows = col.flows_for(dev["host"], limit=max(50, int(m.settings.get("netflow_max_flows", 10000)))) if col else []
    history = getattr(col, "history", None)
    storage = {"source": "memory", "status": {"enabled": False}}
    if history is not None:
        now = time.time()
        saved = history.read_window(now - 7*86400, now, exporter=dev["host"])
        storage = saved or {"source": "memory", "status": history.status()}
        if saved is not None:
            flows = sorted(saved["flows"], key=lambda f: f["ts"], reverse=True)
    views = render_device_traffic(handler, dev, flows) if flows else ""
    raw_rows = ''.join(
        f'<tr><td class=muted>{time.strftime("%H:%M:%S", time.localtime(fl["ts"]))}</td>'
        f'<td>{html.escape(str(fl["src"]))}:{fl["sport"]}</td><td>{html.escape(str(fl["dst"]))}:{fl["dport"]}</td>'
        f'<td>{html.escape(str(fl["proto"]))}</td><td class=right>{fl["packets"]}</td><td class=right>{html.escape(fmt_bytes(fl["bytes"]))}</td></tr>'
        for fl in flows[:100])
    raw = (f'<div class="panel"><details><summary><b>Advanced: raw recent flow records</b></summary>'
           f'<div class="table-wrap"><table><tr><th>Time</th><th>Source</th><th>Destination</th><th>Proto</th><th>Packets</th><th>Bytes</th></tr>{raw_rows or "<tr><td colspan=6 class=muted>No flow records.</td></tr>"}</table></div></details></div>')
    offnote = ("" if dev.get("netflow") else
               '<p class="muted">NetFlow is not enabled for this device — edit it and tick "collect NetFlow from this device".</p>')
    # Flows are matched to a device by the exporter source IP of its UDP
    # datagrams, which must equal the device's Host/IP. When nothing matches,
    # explain WHY instead of a dead-end "no flows" note: the device may export
    # from a different source IP, or datagrams may have arrived without decoded
    # flow records yet (awaiting a v9 template; IPFIX has separate profile keys).
    empty = ""
    if col and not flows:
        exporters = {k: v for k, v in (col.exporters() or {}).items() if not str(k).startswith("ipfix:")}
        host_pkts = col.packet_count(dev["host"])
        if host_pkts:
            empty = (f'<p class="muted">{host_pkts} datagram(s) received from '
                     f'<code>{html.escape(dev["host"])}</code>, but no flow records decoded yet. '
                     f'NetFlow v9 sends a template datagram before its data records, so the first '
                     f'records appear after an appropriate template. IPFIX/v10 requires a separate authorized profile.</p>')
        elif exporters:
            other = sorted(exporters.items(), key=lambda kv: kv[1], reverse=True)
            exp_rows = "".join(
                f'<tr><td><code>{html.escape(str(ip))}</code></td>'
                f'<td class=right>{cnt} datagram(s)</td></tr>' for ip, cnt in other[:12])
            empty = (f'<p class="err">NetFlow is arriving, but no datagrams came from this device’s '
                     f'Host/IP (<code>{html.escape(dev["host"])}</code>). Flows are matched by the exporter’s '
                     f'source IP. Set this device’s Host/IP to the address it exports NetFlow from, or see all '
                     f'flows on the <a href="/traffic">Traffic</a> page.</p>'
                     f'<div class="table-wrap"><table><tr><th>Exporter currently sending</th><th>Datagrams</th></tr>'
                     f'{exp_rows}</table></div>')
        else:
            empty = (f'<p class="muted">No flows received yet. Configure this device to export NetFlow to '
                     f'this server on <code>udp/{port}</code>.</p>')
    from .web_traffic_health import link
    review = f'<p>{link(dev["name"])}</p>' if dev.get("name") else ""
    from .web_ipfix import device_links
    return (review + device_links(m, dev) + f'<div class="panel"><h2>NetFlow traffic</h2><p class="muted">Traffic exported by <b>{html.escape(dev["host"])}</b>, '
            f'for the past 7 days. {status}</p>{history_notice(storage)}{offnote}{empty}</div>' + views + raw)


def render_vendor_profile_admin(handler, sess):
    """Fleet-wide SNMP vendor-profile management, mirroring the MIB library:
    list installed declarative profiles, upload/validate a new one, reload from
    disk, and remove operator-installed (runtime) profiles. Built-in shipped
    profiles are read-only."""
    reg = handler.manager.vendor_profiles
    runtime_dir = os.path.realpath(str(reg.runtime_dir))
    can_manage = _can(sess["role"], "manage_devices")
    rows = ""
    for p in reg.list():
        try:
            is_runtime = os.path.realpath(p.source_path).startswith(runtime_dir)
        except Exception:
            is_runtime = False
        origin = ('<span class="badge b-chg">operator</span>' if is_runtime
                  else '<span class="badge b-dim">built-in</span>')
        prefixes = html.escape(", ".join(p.sysobject_prefixes[:6]))
        if len(p.sysobject_prefixes) > 6:
            prefixes += " …"
        dele = ""
        if can_manage and is_runtime:
            dele = (f'<form method=post action="/vendor-profile-delete" style="display:inline" '
                    f'data-confirm="Remove this operator-installed profile?">{handler._csrf_field()}'
                    f'<input type=hidden name=id value="{html.escape(p.id)}">'
                    f'<button class=ghost style="padding:2px 8px">remove</button></form>')
        rows += (f'<tr><td><b>{html.escape(p.id)}</b> {origin}</td>'
                 f'<td>{html.escape(p.vendor)} {html.escape(p.product)}</td>'
                 f'<td class=muted>{html.escape(p.version)}</td>'
                 f'<td class=muted><code>{prefixes}</code></td>'
                 f'<td>{len(p.collections)} branch(es), {len(p.metrics)} metric(s), {len(p.tables)} table(s)</td>'
                 f'<td class=right>{dele}</td></tr>')
    errors_html = ""
    if reg.errors:
        items = "".join(
            f'<li><code>{html.escape(os.path.basename(e.get("path","")))}</code>: '
            f'{html.escape(e.get("error",""))}</li>' for e in reg.errors[:20])
        errors_html = (f'<p class="err" style="margin-top:10px">{len(reg.errors)} profile file(s) '
                       f'failed validation and were skipped:</p><ul class="muted">{items}</ul>')
    controls = ""
    if can_manage:
        controls = (
            f'<div style="display:flex;gap:16px;flex-wrap:wrap;margin:10px 0">'
            f'<form method=post action="/vendor-profile-upload" enctype="multipart/form-data" '
            f'style="display:flex;gap:8px;align-items:center">{handler._csrf_field()}'
            f'<input type=file name=profile accept=".json">'
            f'<button>Upload profile</button></form>'
            f'<form method=post action="/vendor-profile-reload" style="display:inline">'
            f'{handler._csrf_field()}<button class=ghost>Reload from disk</button></form>'
            f'</div>')
    return (f'<div class="panel"><details><summary><b>SNMP vendor profiles · '
            f'{len(reg.profiles)} loaded</b></summary>'
            f'<p class="muted" style="margin-top:10px">Read-only SNMP monitoring '
            f'profiles identify supported devices and turn vendor SNMP values into monitoring measurements. '
            f'Upload a validated JSON profile to add coverage for a new model; operator-installed '
            f'profiles are saved by NetConfig and can be removed here. Built-in profiles are '
            f'read-only.</p>{controls}{errors_html}'
            f'<table style="margin-top:10px"><tr><th>Profile</th><th>Vendor / product</th><th>Version</th>'
            f'<th>sysObjectID prefixes</th><th>Contents</th><th></th></tr>'
            f'{rows or "<tr><td colspan=6 class=muted>No vendor profiles loaded.</td></tr>"}'
            f'</table></details></div>')


def render_protocols_page(handler, sess, q=None):
    """Task-oriented network-device collection profile presentation.

    This is an advanced per-device setting surface, not a daily operator task.
    """
    q = q or {}
    selected = str((q.get("device") or [""])[0] or "")
    rows = []
    for dev in handler.manager.inv.all():
        prof = handler.manager.protocol_profiles.get(dev["name"]) or {}
        protocol = prof.get("protocol", "cli_ssh")
        enabled = bool(prof.get("enabled"))
        collect = ""
        if sess["role"] in {"operator", "approver", "admin"}:
            collect = (f'<form method=post action="/protocol-collect">{handler._csrf_field()}'
                       f'<input type=hidden name=device value="{html.escape(dev["name"])}">'
                       '<button class=ghost>Collect now</button></form>')
            collect += (f'<a class="btn ghost" href="/protocols?device={urllib.parse.quote(dev["name"], safe="")}">'
                        'Inspect protocol</a>')
        if prof and sess["role"] in {"approver", "admin"}:
            collect += ('<form method=post action="/protocol-delete" '
                        'data-confirm="Remove this collection profile? The device stays in inventory and default collection is restored.">'
                        f'{handler._csrf_field()}<input type=hidden name=device value="{html.escape(dev["name"])}">'
                        '<button class=danger>Remove profile</button></form>')
        profile_badge = ('<span class="badge b-ok">configured</span>' if enabled
                         else '<span class="badge b-dim">default</span>')
        device_name = html.escape(dev["name"])
        if dev["name"] == selected:
            device_name = f'<b>{device_name}</b> <span class="badge b-ok">selected</span>'
        rows.append(
            f'<tr><td>{device_name}</td><td><b>{html.escape(protocol)}</b></td>'
            f'<td>{profile_badge}</td><td>{html.escape(str(prof.get("port") or "default"))}</td>'
            f'<td>{"allowed" if prof.get("allow_cli_fallback") else "no"}</td><td>{collect}</td></tr>'
        )
    intro = (
        '<div class=panel><h2>Device collection settings</h2>'
        '<p><b>You normally do not need to change this page.</b> It controls how NetConfig reads structured data from network devices such as switches, routers, and firewalls.</p>'
        '<p class=muted>Use it when onboarding a device, troubleshooting collection, or intentionally enabling NETCONF, RESTCONF, or gNMI. '
        'Normal polling and health views continue to use the configured collection methods automatically. This page does not directly push configuration.</p></div>'
    )
    table = (
        '<div class=panel><h2>Current collection profiles</h2>'
        '<table><tr><th>Network device</th><th>Read protocol</th><th>Profile</th><th>Port</th><th>CLI fallback</th><th>Action</th></tr>'
        + ''.join(rows) + '</table></div>'
    )
    if sess["role"] not in {"approver", "admin"}:
        if sess["role"] == "operator":
            table += ('<div class=panel><details><summary><b>Advanced: change a network-device collection profile</b></summary>'
                      '<p>Changing or removing profiles requires an approver or admin. You can collect and inspect protocols above.</p>'
                      '</details></div>')
        return intro + table
    opts = ''.join(
        f'<option value="{html.escape(d["name"])}"{" selected" if d["name"] == selected else ""}>{html.escape(d["name"])}</option>'
        for d in handler.manager.inv.all())
    advanced = (
        '<div class=panel><details><summary><b>Advanced: change a network-device collection profile</b></summary>'
        '<p class=muted style="margin-top:10px">Only change this when the target network device and credentials are already prepared for that protocol.</p>'
        f'<form method=post action="/protocol-save">{handler._csrf_field()}'
        f'<div class=row><div><label>Device</label><select name=device>{opts}</select></div>'
        '<div><label>Protocol</label><select name=protocol><option>cli_ssh</option><option>netconf</option><option>restconf</option><option>gnmi</option></select></div>'
        '<div><label>Port (0 = protocol default)</label><input name=port value="0"></div></div>'
        '<div class=row><div><label>Vault secret ref (blank = device secret)</label><input name=secret_ref></div>'
        '<div><label>RESTCONF / gNMI read path</label><input name=path placeholder="/restconf/data?content=config or /interfaces"></div>'
        '<div><label>CA file</label><input name=ca_file placeholder="/etc/ssl/certs/vendor-ca.pem"></div></div>'
        '<label><input type=checkbox name=tls_verify value=1 checked> Verify TLS</label>'
        '<label><input type=checkbox name=allow_cli_fallback value=1> Explicitly allow CLI fallback</label>'
        '<button>Save collection profile</button></form></details></div>'
    )
    return intro + table + advanced



def render_incident_investigation(investigation):
    """Render incident evidence plus MC-7 non-causal hypotheses without side effects."""
    hypotheses = investigation.get("hypotheses") or []
    hypothesis_rows = []
    for item in hypotheses:
        supporting = item.get("supporting_evidence") or []
        contradicting = item.get("contradicting_evidence") or []
        hypothesis_rows.append(
            f'<tr><td>{html.escape(item.get("hypothesis_type") or "")}</td>'
            f'<td><b>{int(item.get("confidence") or 0)}%</b> '
            f'<span class="badge b-dim">{html.escape(item.get("confidence_label") or "")}</span></td>'
            f'<td>{html.escape(item.get("summary") or "")}</td>'
            f'<td>{len(supporting)} / {len(contradicting)}</td>'
            f'<td><code>{html.escape(item.get("rule_version") or "")}</code></td></tr>'
        )
    current = hypotheses[0] if hypotheses else None
    current_detail = ""
    if current:
        def evidence_list(title, items, css):
            rows = []
            for item in items or []:
                if isinstance(item, dict):
                    source = item.get("source_type") or item.get("type") or "evidence"
                    ref = item.get("source_ref") or item.get("source_id") or item.get("ref") or ""
                    summary = item.get("summary") or item.get("message") or item.get("event_type") or ""
                    rows.append(f'<li><span class="badge {css}">{html.escape(str(source))}</span> <code>{html.escape(str(ref))}</code> {html.escape(str(summary))}</li>')
                else:
                    rows.append(f'<li>{html.escape(str(item))}</li>')
            return f'<div><h3>{html.escape(title)} · {len(items or [])}</h3><ul>{"".join(rows) or "<li class=muted>None.</li>"}</ul></div>'
        current_detail = (
            '<div class="panel"><h2>Current hypothesis evidence</h2>'
            '<p class=muted>Supporting and contradicting evidence remain independently visible. This is not a confirmed root cause.</p>'
            f'<p><b>{html.escape(str(current.get("hypothesis_type") or ""))}</b> · {int(current.get("confidence") or 0)}% · {html.escape(str(current.get("summary") or ""))}</p>'
            '<div class=row>'
            + evidence_list("Supporting evidence", current.get("supporting_evidence") or [], "b-ok")
            + evidence_list("Contradicting evidence", current.get("contradicting_evidence") or [], "b-chg")
            + '</div></div>')
    hypothesis_panel = (
        current_detail + f'<div class="panel"><h2>Current hypotheses · {len(hypotheses)}</h2>'
        '<p class=muted>Related records suggest possible explanations. Correlation does not confirm causation or root cause.</p>'
        '<table><tr><th>Hypothesis</th><th>Confidence</th><th>Summary</th><th>Support / contradict</th><th>Rule</th></tr>'
        f'{"".join(hypothesis_rows) or "<tr><td colspan=5 class=muted>No active hypothesis. Run correlation after linking relevant evidence.</td></tr>"}</table></div>'
    )
    correlation_runs = investigation.get("correlation_runs") or []
    run_rows = []
    for run in correlation_runs[:20]:
        state = str(run.get("state") or "")
        css = "b-ok" if state == "COMPLETED" else ("b-bad" if state in {"FAILED", "NON_DETERMINISTIC"} else "b-chg")
        run_rows.append(
            f'<tr><td>{html.escape(_fmt_ts(run.get("started_ts")))}</td>'
            f'<td><span class="badge {css}">{html.escape(state)}</span></td>'
            f'<td>{html.escape(str(run.get("mode") or ""))}</td>'
            f'<td>{int(run.get("facts_considered") or 0)}</td>'
            f'<td>{int(run.get("hypotheses_count") or 0)}</td>'
            f'<td>{float(run.get("duration_ms") or 0):.1f} ms</td>'
            f'<td>{int(run.get("late_evidence_count") or 0)} / {int(run.get("out_of_order_count") or 0)}</td>'
            f'<td>{"yes" if run.get("replay_of_id") else "no"}</td></tr>')
    run_panel = (
        f'<div class="panel"><h2>Correlation run evidence · {len(correlation_runs)}</h2>'
        '<p class=muted>Review analysis duration, repeated runs, late-arriving data and collection limits. These results do not confirm a root cause.</p>'
        '<div class="table-wrap"><table><tr><th>Started</th><th>State</th><th>Mode</th><th>Facts</th><th>Hypotheses</th><th>Latency</th><th>Late / OOO</th><th>Replay</th></tr>'
        f'{"".join(run_rows) or "<tr><td colspan=8 class=muted>No correlation run evidence yet.</td></tr>"}</table></div></div>'
    )
    timeline = investigation.get("timeline") or []
    rows = []
    for item in timeline:
        available = item.get("available", True)
        source_ts = float(item.get("source_ts") or item.get("ts") or 0)
        received_ts = float(item.get("received_ts") or 0)
        late = received_ts > source_ts + 1
        rows.append(
            f'<tr><td>{html.escape(_fmt_ts(source_ts))}</td>'
            f'<td>{html.escape(item.get("source_type") or item.get("kind") or "")}</td>'
            f'<td>{html.escape(item.get("actor") or item.get("source_system") or "")}</td>'
            f'<td>{html.escape(item.get("summary") or "")}{" <span class=muted>(late arrival)</span>" if late else ""}</td>'
            f'<td><span class="badge {"b-ok" if available else "b-bad"}">{"available" if available else "missing"}</span></td></tr>'
        )
    timeline_panel = (
        f'<div class="panel"><h2>Incident timeline · Unified · {len(timeline)}</h2>'
        '<p class=muted>Ordered by source time; receive time is retained for late-arriving evidence. '
        'Records with the same timestamp keep a consistent order.</p>'
        '<table><tr><th>Source time</th><th>Source</th><th>Actor / system</th><th>Summary</th><th>Evidence</th></tr>'
        f'{"".join(rows) or "<tr><td colspan=5 class=muted>No timeline entries.</td></tr>"}</table></div>'
    )
    impact = investigation.get("impact") or {}
    affected = impact.get("affected_entities") or []
    impact_panel = (
        '<div class="panel"><h2>Impact</h2>'
        '<p class=muted>Lists devices and services found in the linked records. It does not confirm a root cause or assume dependencies.</p>'
        f'<p><b>{len(affected)}</b> affected/related entities from <b>{impact.get("evidence_count", 0)}</b> timeline entries.</p>'
        f'<p>{html.escape(", ".join(affected[:30])) if affected else "No affected entity can be established from linked evidence."}</p></div>'
    )

    def group(title, items):
        group_rows = [
            f'<tr><td>{html.escape(_fmt_ts(item.get("source_ts") or item.get("ts")))}</td>'
            f'<td>{html.escape(item.get("source_type") or "")}</td>'
            f'<td>{html.escape(item.get("summary") or "")}</td></tr>'
            for item in items
        ]
        return (
            f'<div class="panel"><h2>{html.escape(title)} · {len(items)}</h2>'
            '<table><tr><th>Time</th><th>Type</th><th>Evidence summary</th></tr>'
            f'{"".join(group_rows) or "<tr><td colspan=3 class=muted>No linked evidence in this category.</td></tr>"}</table></div>'
        )

    groups = (
        group("Related alerts", investigation.get("related_alerts") or [])
        + group("Related changes", investigation.get("related_changes") or [])
        + group("Network evidence", investigation.get("network_evidence") or [])
        + group("Security evidence", investigation.get("security_evidence") or [])
        + group("Infrastructure evidence", investigation.get("infrastructure_evidence") or [])
        + group("Raw / advanced evidence", investigation.get("advanced_evidence") or [])
    )
    return hypothesis_panel + run_panel + impact_panel + timeline_panel + groups


def render_incident_correlation(handler, incident_key, can_write, investigation):
    """Enrich one Incident page with persisted MC-7 hypotheses and controls."""
    hypotheses = handler.manager.correlation.list(incident_key, active_only=True, limit=100)
    investigation["hypotheses"] = hypotheses
    investigation["current_hypothesis"] = hypotheses[0] if hypotheses else None
    investigation["root_cause"] = None
    investigation["root_cause_state"] = "NOT_CONFIRMED" if hypotheses else "NOT_EVALUATED"
    investigation["correlation_runs"] = handler.manager.correlation_hardening.runs(
        incident_key, limit=20)
    controls = (
        '<div class="panel"><h2>Incident workflow</h2>'
        '<p class=muted>Follow this incident through path analysis, change approval, execution checks and follow-up monitoring. Opening the workflow does not poll devices.</p>'
        f'<a class="btn ghost" href="/operations?tab=workflow&incident={_q(incident_key)}">Open Incident Workflow</a></div>'
    )
    if can_write:
        controls += (
            '<div class="panel"><h2>Correlation</h2>'
            '<p class=muted>Analyze the linked monitoring records again. '
            'This does not execute device actions or confirm root cause.</p>'
            f'<form method=post action="/incident-correlate">{handler._csrf_field()}'
            f'<input type=hidden name=ref value="{html.escape(incident_key)}">'
            '<button>Run correlation</button></form></div>'
        )
    return controls + render_incident_investigation(investigation)
