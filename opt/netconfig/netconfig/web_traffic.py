"""FortiView-style NetFlow traffic views for the web console.

Presentation only. Data comes from ``analyze_traffic`` over PostgreSQL history
or the memory fallback; rendering never contacts devices. Every dynamic value is HTML-escaped
(reverse-DNS names and device names are untrusted text). Bars are SVG geometry
with theme classes, so no per-element style attributes are emitted.
"""
from __future__ import annotations

import csv
import html
import io
import json
import time
import urllib.parse

from .netflow import REVERSE_DNS, analyze_traffic
from .web_ui import _fmt_bps

VIEWS = (("sources", "Sources"), ("destinations", "Destinations"), ("services", "Services"),
         ("connections", "Connections"), ("classification", "QoS / AS / Apps"), ("exporters", "Exporters"),
         ("daily", "Daily history"))
WINDOWS = ((60, "Now"), (300, "5 min"), (3600, "1 hour"), (86400, "24 hours"), (604800, "7 days"))
_BUCKET = {60: 10, 300: 60, 3600: 120, 86400: 1800, 604800: 3600}
_BAR_W, _BAR_H = 140, 10

TRAFFIC_CSS = """
.nf-toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}
.nf-toolbar label{margin:0 0 4px}
.nf-toolbar .nf-q{min-width:220px}
.nf-views{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.nf-views a{padding:6px 12px;border:1px solid var(--border);border-radius:999px;color:var(--text);text-decoration:none;font-weight:600}
.nf-views a.on{background:var(--solid);border-color:var(--solid);color:#fff}
.nf-status{margin:8px 0 0}
.nf-kpis{margin-bottom:16px}
.nf-chip{display:inline-flex;gap:8px;align-items:center;padding:3px 10px;border-radius:999px;background:var(--ok10);font-weight:600}
.nf-table td.num,.nf-table th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.nf-table td.bar{white-space:nowrap}
.nf-table td.bar svg{vertical-align:middle;margin-right:8px}
.nf-sub{display:block;color:var(--grey);font-size:12px;margin-top:2px}
.nf-legend{display:flex;gap:16px;align-items:center;margin:0 0 8px;color:var(--grey);font-size:13px}
.nf-legend svg{vertical-align:middle;margin-right:6px}
.nf-sent{fill:#2a78d6}.nf-recv{fill:#247a4d}.nf-meter{fill:#7c8c82}.nf-track{fill:var(--line)}
html[data-theme="dark"] .nf-sent{fill:#3987e5}
html[data-theme="dark"] .nf-recv{fill:#3fa56f}
html[data-theme="dark"] .nf-meter{fill:#7f9488}
.nf-chart{width:100%;height:auto;display:block}
.nf-chart .nf-grid{stroke:var(--line);stroke-width:1}
.nf-chart .nf-axis{fill:var(--grey);font-size:11px}
.nf-chart .nf-line{fill:none;stroke:#247a4d;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.nf-chart .nf-area{fill:#247a4d;fill-opacity:.1}
.nf-chart .nf-cross{stroke:var(--grey);stroke-width:1}
.nf-chart .nf-dot{fill:#247a4d;stroke:var(--surface);stroke-width:2}
html[data-theme="dark"] .nf-chart .nf-line{stroke:#3fa56f}
html[data-theme="dark"] .nf-chart .nf-area,html[data-theme="dark"] .nf-chart .nf-dot{fill:#3fa56f}
.nf-chart-wrap{position:relative;max-width:960px}
.nf-lookup{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:0 0 12px}
.nf-tip{position:absolute;pointer-events:none;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:6px 10px;box-shadow:var(--shadow);font-size:13px;white-space:nowrap}
.nf-tip b{display:block;font-variant-numeric:tabular-nums}
.nf-tip[hidden]{display:none}
"""

TRAFFIC_JS = """
(function(){
  function initCharts(root){
    root.querySelectorAll('[data-nf-chart]').forEach(function(wrap){
    var svg=wrap.querySelector('svg'), tip=wrap.querySelector('.nf-tip');
    var cross=svg.querySelector('.nf-cross'), dot=svg.querySelector('.nf-dot');
    var pts=JSON.parse(wrap.getAttribute('data-nf-chart')||'[]');
    if(!pts.length) return;
    var idx=-1;
    function show(i){
      if(i<0||i>=pts.length) return; idx=i; var p=pts[i];
      cross.setAttribute('x1',p[2]); cross.setAttribute('x2',p[2]); cross.removeAttribute('visibility');
      dot.setAttribute('cx',p[2]); dot.setAttribute('cy',p[3]); dot.removeAttribute('visibility');
      tip.textContent='';
      var v=document.createElement('b'); v.textContent=p[1]; tip.appendChild(v);
      tip.appendChild(document.createTextNode(p[0]));
      var box=svg.getBoundingClientRect(), scale=box.width/svg.viewBox.baseVal.width;
      tip.hidden=false;
      var left=p[2]*scale+12; if(left+tip.offsetWidth>box.width) left=p[2]*scale-tip.offsetWidth-12;
      tip.style.left=Math.max(0,left)+'px'; tip.style.top='8px';
    }
    function hide(){ cross.setAttribute('visibility','hidden'); dot.setAttribute('visibility','hidden'); tip.hidden=true; }
    function nearest(clientX){
      var box=svg.getBoundingClientRect(), x=(clientX-box.left)*svg.viewBox.baseVal.width/box.width;
      var best=0, d=1e9; pts.forEach(function(p,i){ var dd=Math.abs(p[2]-x); if(dd<d){d=dd;best=i;} });
      return best;
    }
    svg.addEventListener('pointermove',function(e){ show(nearest(e.clientX)); });
    svg.addEventListener('pointerleave',hide);
    svg.addEventListener('focus',function(){ show(idx<0?pts.length-1:idx); });
    svg.addEventListener('blur',hide);
    svg.addEventListener('keydown',function(e){
      if(e.key==='ArrowLeft'){ show(Math.max(0,idx-1)); e.preventDefault(); }
      if(e.key==='ArrowRight'){ show(Math.min(pts.length-1,idx+1)); e.preventDefault(); }
    });
    });
  }
  initCharts(document);
  var region=document.getElementById('traffic-content');
  if(!region) return;
  var pending=false, dirty=false, paused=false, timer, lookupMessage='', lastUpdate=new Date();
  function liveStatus(message){
    var el=region.querySelector('[data-nf-refresh-status]');
    if(el)el.textContent=message+' · last updated '+lastUpdate.toLocaleTimeString();
    var button=region.querySelector('[data-nf-pause]');
    if(button)button.textContent=paused?'Resume updates':'Pause updates';
  }
  function schedule(delay){
    clearTimeout(timer);
    if(paused)return;
    timer=setTimeout(function(){ refresh(false); }, delay || Number(region.dataset.refresh)*1000);
  }
  async function refresh(lookup){
    if(pending) return;
    if(!lookup && (paused || document.hidden || dirty || region.contains(document.activeElement))){
      liveStatus(paused?'Updates paused':dirty?'Updates paused — apply your filter changes':
                 document.hidden?'Updates paused while this tab is hidden':'Updates paused while you use the controls');
      schedule(); return;
    }
    pending=true;
    var button=region.querySelector('[data-nf-lookup]');
    if(button) button.disabled=true;
    try {
      var res=await fetch(window.location.href,{
        credentials:'same-origin',cache:'no-store',redirect:'manual',
        headers:{'X-NetConfig-Traffic':lookup?'lookup':'refresh'}
      });
      if(res.type==='opaqueredirect'){
        clearTimeout(timer);
        window.location.reload();
        return;
      }
      if(!res.ok) throw Error('Traffic refresh failed');
      var doc=new DOMParser().parseFromString(await res.text(),'text/html');
      var updated=doc.getElementById('traffic-content');
      if(!updated) throw Error('Traffic content unavailable');
      if(lookup) lookupMessage='Showing available names. Results update as lookups finish.';
      if(dirty || (region.contains(document.activeElement) && document.activeElement!==button)) return;
      if(region.querySelector('details[open]')){
        var details=updated.querySelector('details');
        if(details) details.open=true;
      }
      var message=updated.querySelector('[data-nf-lookup-status]');
      if(message) message.textContent=lookupMessage;
      region.dataset.refresh=updated.dataset.refresh;
      region.replaceChildren(...updated.childNodes);
      initCharts(region);
      lastUpdate=new Date();liveStatus(paused?'Updates paused':'Live');
    } catch(err) {
      liveStatus('Update failed — retrying; showing the last available data');
      var message=region.querySelector('[data-nf-lookup-status]');
      if(lookup && message) message.textContent='Could not look up names. Try again.';
    } finally {
      pending=false;
      if(button) button.disabled=false;
      schedule(lookup ? 3000 : undefined);
    }
  }
  region.addEventListener('input',function(e){
    if(e.target.closest('.nf-toolbar')){dirty=true;liveStatus('Updates paused — apply your filter changes');}
  });
  region.addEventListener('change',function(e){
    if(e.target.closest('.nf-toolbar')){dirty=true;liveStatus('Updates paused — apply your filter changes');}
  });
  region.addEventListener('click',function(e){
    var download=e.target.closest('[data-nf-ranking-csv]');
    if(download){
      var status=region.querySelector('[data-nf-export-status]'), url, link;
      try{
        var csv=JSON.parse(download.getAttribute('data-nf-ranking-csv'));
        if(typeof csv!=='string')throw Error('Invalid ranking export');
        url=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
        link=document.createElement('a');link.href=url;link.download='netconfig-traffic-ranking.csv';
        document.body.appendChild(link);link.click();
        status.textContent='Local CSV download requested. Review before sharing.';
      }catch(err){if(status)status.textContent='Local CSV download failed.';}
      finally{if(link)link.remove();if(url)setTimeout(function(){URL.revokeObjectURL(url);},1000);}
      return;
    }
    if(e.target.closest('[data-nf-lookup]')) refresh(true);
    if(e.target.closest('[data-nf-pause]')){
      paused=!paused;liveStatus(paused?'Updates paused':'Live');
      if(paused)clearTimeout(timer);else{e.target.closest('[data-nf-pause]').blur();refresh(false);}
    }
  });
  document.addEventListener('visibilitychange',function(){if(!document.hidden&&!paused)refresh(false);});
  liveStatus('Live');
  schedule();
})();
"""


def _e(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def _flow_class(flow):
    """Exporter-reported fields of one record: app, DSCP, AS, interfaces, direction."""
    from .netflow import dscp_name
    parts = []
    if flow.get("app"):
        parts.append(str(flow["app"]))
    if flow.get("dscp") is not None:
        parts.append(dscp_name(int(flow["dscp"])))
    if flow.get("src_as") or flow.get("dst_as"):
        parts.append(f'AS{flow.get("src_as") or "?"}→AS{flow.get("dst_as") or "?"}')
    if flow.get("in_if") or flow.get("out_if"):
        parts.append(f'if {flow.get("in_if") or "?"}→{flow.get("out_if") or "?"}')
    if flow.get("direction"):
        parts.append(str(flow["direction"]))
    return " · ".join(parts) or "—"


def fmt_bytes(n):
    """Decimal units, as FortiGate/FortiView report them (kB / MB / GB)."""
    n = float(n or 0)
    for unit in ("B", "kB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1000.0
    return f"{n:.2f} TB"


def _fmt_count(n):
    return f"{int(n or 0):,}"


def _fmt_span(seconds):
    seconds = int(seconds or 0)
    if seconds >= 3600:
        h, m = divmod(seconds // 60, 60)
        return f"{h} h {m} min" if m else f"{h} h"
    return f"{max(1, seconds // 60)} min"


def _seg(x, w, h, cls, round_end):
    """One bar segment; only the data-end (right) is rounded, baseline square."""
    if w <= 0:
        return ""
    if not round_end:
        return f'<rect class="{cls}" x="{x:.1f}" y="0" width="{w:.1f}" height="{h}"/>'
    r = min(4.0, h / 2.0, w)
    return (f'<path class="{cls}" d="M{x:.1f} 0H{x + w - r:.1f}A{r:.1f} {r:.1f} 0 0 1 {x + w:.1f} {r:.1f}'
            f'V{h - r:.1f}A{r:.1f} {r:.1f} 0 0 1 {x + w - r:.1f} {h}H{x:.1f}Z"/>')


def split_bar(sent, received, scale_max, title):
    """Sent | 2px surface gap | received, scaled to the table maximum."""
    total = (sent or 0) + (received or 0)
    full = _BAR_W * (total / scale_max) if scale_max else 0
    ws = full * (sent / total) if total else 0
    wr = full - ws
    gap = 2 if ws > 0 and wr > 0 else 0
    parts = _seg(0, max(0, ws - gap / 2), _BAR_H, "nf-sent", wr <= 0) + \
        _seg(ws + gap / 2, max(0, wr - gap / 2), _BAR_H, "nf-recv", True)
    return (f'<svg width="{_BAR_W}" height="{_BAR_H}" viewBox="0 0 {_BAR_W} {_BAR_H}" role="img" '
            f'aria-label="{_e(title)}"><title>{_e(title)}</title>{parts}</svg>')


def meter(value, scale_max, title):
    w = _BAR_W * (value / scale_max) if scale_max else 0
    return (f'<svg width="{_BAR_W}" height="{_BAR_H}" viewBox="0 0 {_BAR_W} {_BAR_H}" role="img" '
            f'aria-label="{_e(title)}"><title>{_e(title)}</title>'
            f'<rect class="nf-track" x="0" y="0" width="{_BAR_W}" height="{_BAR_H}" rx="4"/>'
            f'{_seg(0, w, _BAR_H, "nf-meter", True)}</svg>')


def legend():
    sw = '<svg width="12" height="10" viewBox="0 0 12 10" aria-hidden="true"><rect class="{}" width="12" height="10" rx="2"/></svg>'
    return (f'<div class="nf-legend"><span>{sw.format("nf-sent")}Sent</span>'
            f'<span>{sw.format("nf-recv")}Received</span>'
            '<span>Bars are scaled to the largest row in this table.</span></div>')


def _scope_badge(scope):
    label = {"public": "Internet", "private": "Private", "multicast": "Multicast",
             "loopback": "Loopback"}.get(scope, "Unknown")
    cls = {"public": "b-dim", "private": "b-ok", "multicast": "b-chg"}.get(scope, "b-dim")
    return f'<span class="badge {cls}">{label}</span>'


def _link(base, params, text, **override):
    query = dict(params)
    query.update({k: v for k, v in override.items() if v is not None})
    query = {k: v for k, v in query.items() if v not in ("", None)}
    return f'<a href="{_e(base + "?" + urllib.parse.urlencode(query))}">{text}</a>'


def _who(ip, ident):
    ident = ident or {}
    name = ident.get("device") or ident.get("name") or ""
    head = f'<b>{_e(name)}</b>' if name else '<span class="muted">Unknown host</span>'
    sub = []
    if ident.get("device") and ident.get("name"):
        sub.append(_e(ident["name"]))
    if ident.get("mac"):
        sub.append(f'<code>{_e(ident["mac"])}</code>'
                   + (f' · learned on {_e(ident["learned_on"])}' if ident.get("learned_on") else ""))
    if ident.get("attachment"):
        sub.append("port " + _e(ident["attachment"]))
    elif ident.get("seen_on"):
        sub.append("probably on " + _e(ident["seen_on"]))
    return head + "".join(f'<span class="nf-sub">{x}</span>' for x in sub)


def _rate_cell(bps, scale_max):
    return f'<td class="bar">{meter(bps, scale_max, "Average " + _fmt_bps(bps))}{_e(_fmt_bps(bps))}</td>'


def _sessions_cell(n, scale_max):
    return f'<td class="bar">{meter(n, scale_max, f"{n:,} sessions")}{_fmt_count(n)}</td>'


def _bytes_cell(sent, received, scale_max, sent_label="Sent", recv_label="Received"):
    title = f"{sent_label} {fmt_bytes(sent)} · {recv_label} {fmt_bytes(received)}"
    return (f'<td class="bar">{split_bar(sent, received, scale_max, title)}'
            f'{_e(fmt_bytes(sent + received))}'
            f'<span class="nf-sub">{_e(fmt_bytes(sent))} / {_e(fmt_bytes(received))}</span></td>')


def _max(rows, key):
    return max((float(r.get(key) or 0) for r in rows), default=0.0) or 1.0


def sources_table(analysis, base, params, limit=None, drill=True):
    rows = analysis["sources"][:limit] if limit else analysis["sources"][:50]
    ids = analysis.get("identities") or {}
    mb, ms, mr = _max(rows, "bytes"), _max(rows, "sessions"), _max(rows, "avg_bps")
    body = []
    for r in rows:
        ip = _e(r["ip"])
        ip_cell = _link(base, params, ip, view="destinations", q=r["ip"]) if drill else ip
        body.append(
            f'<tr><td>{ip_cell}</td><td>{_who(r["ip"], ids.get(r["ip"]))}</td>'
            + _bytes_cell(r["sent"], r["received"], mb)
            + _sessions_cell(r["sessions"], ms) + _rate_cell(r["avg_bps"], mr)
            + f'<td>{_e(", ".join(r["services"]))}</td></tr>')
    return ('<div class="table-wrap"><table class="nf-table"><tr><th>Source</th><th>Device</th>'
            '<th>Bytes (sent / received)</th><th>Sessions</th><th>Average rate</th><th>Top services</th></tr>'
            + ("".join(body) or '<tr><td colspan=6 class=muted>No local hosts in this period.</td></tr>')
            + '</table></div>')


def destinations_table(analysis, base, params, limit=None, drill=True):
    rows = analysis["destinations"][:limit] if limit else analysis["destinations"][:50]
    ids = analysis.get("identities") or {}
    mb, ms, mr = _max(rows, "bytes"), _max(rows, "sessions"), _max(rows, "avg_bps")
    body = []
    for r in rows:
        ident = ids.get(r["ip"]) or {}
        name = ident.get("device") or ident.get("name")
        label = (f'<b>{_e(name)}</b> <span class="muted">({_e(r["ip"])})</span>' if name else _e(r["ip"]))
        label = _link(base, params, label, view="sources", q=r["ip"]) if drill else label
        if ident.get("device") and ident.get("name") and ident["name"] != name:
            label += f'<span class="nf-sub">{_e(ident["name"])}</span>'
        svc = r["services"]
        svc_text = svc[0] if r["service_count"] == 1 else f'{r["service_count"]} services: {", ".join(svc)}'
        body.append(
            f'<tr><td>{label} {_scope_badge(r["scope"])}</td><td>{_e(svc_text)}</td>'
            + _bytes_cell(r["sent"], r["received"], mb, "Sent to it", "Received from it")
            + _sessions_cell(r["sessions"], ms) + _rate_cell(r["avg_bps"], mr)
            + f'<td class="num">{_fmt_count(r["peer_count"])}</td></tr>')
    return ('<div class="table-wrap"><table class="nf-table"><tr><th>Destination</th><th>Service</th>'
            '<th>Bytes (sent / received)</th><th>Sessions</th><th>Average rate</th><th class="num">Local hosts</th></tr>'
            + ("".join(body) or '<tr><td colspan=6 class=muted>No destinations in this period.</td></tr>')
            + '</table></div>')


def services_table(analysis, base, params, limit=None, drill=True):
    rows = analysis["services"][:limit] if limit else analysis["services"][:50]
    mb, ms, mr = _max(rows, "bytes"), _max(rows, "sessions"), _max(rows, "avg_bps")
    body = []
    for r in rows:
        name = _e(r["name"])
        cell = _link(base, params, f"<b>{name}</b>", view="sources", q=r["name"]) if drill else f"<b>{name}</b>"
        body.append(
            f'<tr><td>{cell}<span class="nf-sub">{_e(r["label"])}</span></td>'
            f'<td class="bar">{meter(r["bytes"], mb, fmt_bytes(r["bytes"]))}{_e(fmt_bytes(r["bytes"]))}</td>'
            + _sessions_cell(r["sessions"], ms) + _rate_cell(r["avg_bps"], mr)
            + f'<td class="num">{_fmt_count(r["source_count"])}</td>'
            f'<td class="num">{_fmt_count(r["destination_count"])}</td></tr>')
    return ('<div class="table-wrap"><table class="nf-table"><tr><th>Service</th><th>Bytes</th><th>Sessions</th>'
            '<th>Average rate</th><th class="num">Local hosts</th><th class="num">Destinations</th></tr>'
            + ("".join(body) or '<tr><td colspan=6 class=muted>No services in this period.</td></tr>')
            + '</table></div>')


def classification_tables(analysis, base, params):
    """FLW-09: DSCP, AS and exporter-classified applications, with their source stated."""
    c = analysis.get("classification") or {}
    rep = c.get("reported") or {}
    total = rep.get("records") or 0

    def coverage(key, what):
        n = rep.get(key) or 0
        return (f'<p class="muted">{_fmt_count(n)} of {_fmt_count(total)} records carried {what}.'
                + ('' if n else ' The exporter did not send this field; nothing is inferred.') + '</p>')

    def table(rows, head, cells, empty):
        mb = _max(rows, "bytes")
        body = "".join(
            '<tr>' + cells(r) + f'<td class="bar">{meter(r["bytes"], mb, fmt_bytes(r["bytes"]))}{_e(fmt_bytes(r["bytes"]))}</td>'
            f'<td class="num">{_fmt_count(r["records"])}</td><td class="num">{_e(_fmt_bps(r["avg_bps"]))}</td></tr>'
            for r in rows)
        return ('<div class="table-wrap"><table class="nf-table"><tr>' + head
                + '<th>Bytes</th><th class="num">Records</th><th class="num">Average rate</th></tr>'
                + (body or f'<tr><td colspan=6 class=muted>{_e(empty)}</td></tr>') + '</table></div>')

    apps = table(c.get("applications") or [], '<th>Application</th><th class="num">Local hosts</th>',
                 lambda r: f'<td>{_link(base, params, "<b>" + _e(r["app"]) + "</b>", view="sources", q=r["app"])}</td>'
                           f'<td class="num">{_fmt_count(r["source_count"])}</td>',
                 "No exporter-classified applications in this period.")
    qos = table(c.get("dscp") or [], '<th>DSCP class</th><th class="num">Value</th>',
                lambda r: f'<td><b>{_e(r["name"])}</b></td><td class="num">{r["dscp"]}</td>',
                "No DSCP values in this period.")
    ases = table(c.get("as_pairs") or [], '<th>Source AS</th><th>Destination AS</th>',
                 lambda r: f'<td>{_e("AS" + str(r["src_as"]) if r["src_as"] else "—")}</td>'
                           f'<td>{_e("AS" + str(r["dst_as"]) if r["dst_as"] else "—")}</td>',
                 "No AS numbers in this period.")
    return ('<h3>Applications (classified by the exporter)</h3>'
            '<p class="muted">Application IDs sent by the exporter (e.g. Cisco NBAR / AVC), named from its '
            'application table when it exports one. This is the exporter\'s classification. The Services view '
            'only guesses from port numbers and is not application detection.</p>'
            + coverage("app", "an application ID") + apps
            + '<h3>QoS (DSCP)</h3><p class="muted">The DSCP value in each flow\'s ToS field as marked when the '
            'exporter saw it; it shows how traffic is marked, not how it was queued.</p>'
            + coverage("dscp", "a ToS/DSCP value") + qos
            + '<h3>Autonomous systems</h3><p class="muted">Source and destination AS numbers as reported by the '
            'exporter (needs BGP or AS data on the exporter; 0 means unknown and is not shown).</p>'
            + coverage("as", "an AS number") + ases)


def connections_table(analysis, base, params):
    rows = analysis["conversations"][:50]
    ids = analysis.get("identities") or {}
    mb, ms = _max(rows, "bytes"), _max(rows, "sessions")
    body = []
    for r in rows:
        li, ri = ids.get(r["local"]) or {}, ids.get(r["remote"]) or {}
        ln = li.get("device") or li.get("name")
        rn = ri.get("device") or ri.get("name")
        local = _link(base, params, _e(r["local"]), view="destinations", q=r["local"])
        remote = _link(base, params, _e(r["remote"]), view="sources", q=r["remote"])
        body.append(
            f'<tr><td>{local}{f"<span class=nf-sub>{_e(ln)}</span>" if ln else ""}</td>'
            f'<td>{remote}{f"<span class=nf-sub>{_e(rn)}</span>" if rn else ""}</td>'
            f'<td>{_e(r["service"])}</td>'
            + _bytes_cell(r["sent"], r["received"], mb) + _sessions_cell(r["sessions"], ms) + '</tr>')
    return ('<div class="table-wrap"><table class="nf-table"><tr><th>Local host</th><th>Remote host</th>'
            '<th>Service</th><th>Bytes (sent / received)</th><th>Sessions</th></tr>'
            + ("".join(body) or '<tr><td colspan=5 class=muted>No connections in this period.</td></tr>')
            + '</table></div>')


def exporters_table(data, base, params):
    rows = data.get("exporters") or []
    full = set((data.get("analysis") or {}).get("ring_full_exporters") or ())
    mb = _max(rows, "bytes")
    body = []
    for r in rows:
        exp = r["exporter"]
        state = ('<span class="badge b-chg">Incomplete</span>' if exp in full
                 else '<span class="badge b-ok">Available</span>')
        basis = r.get("device_basis") or ""
        identity = ('<span class="muted">Versioned IPFIX scope (see raw provenance)</span>'
                    if str(exp).startswith('ipfix:') else
                    (_e(r.get("device") or "") + (f'<span class="nf-sub">by {_e(basis)}</span>' if basis else ""))
                    if r.get("device") else "<span class=muted>not in inventory · add an exporter alias in "
                    "Settings → NetFlow</span>")
        domains = ", ".join(r.get("domains") or []) or "—"
        body.append(
            f'<tr><td>{_link(base, params, _e(exp), exporter=exp, view="sources")}</td>'
            f'<td>{identity}</td><td class="muted">{_e(domains)}</td>'
            f'<td class="bar">{meter(r["bytes"], mb, fmt_bytes(r["bytes"]))}{_e(fmt_bytes(r["bytes"]))}</td>'
            f'<td class="num">{_fmt_count(r["flows"])}</td><td class="num">{_fmt_count(r["packet_datagrams"])}</td>'
            f'<td>{state}</td></tr>')
    return ('<div class="table-wrap"><table class="nf-table"><tr><th>Exporter</th><th>Device</th>'
            '<th>Observation domains</th><th>Bytes</th>'
            '<th class="num">Traffic records</th><th class="num">Reports received</th><th>Coverage</th></tr>'
            + ("".join(body) or '<tr><td colspan=7 class=muted>No exporter sent flows in this period.</td></tr>')
            + '</table></div>')


def _analysis_basis():
    """Describe existing aggregate semantics, not new evidence or calculations."""
    return ('<p class="muted nf-status">Rankings and totals describe available records only. '
            'Source/destination roles and sent/received direction are inferred from address locality '
            'and service-port rules, not verified interface ingress/egress. Service labels use protocol/port '
            'heuristics, not DPI or NBAR; DSCP, AS numbers and exporter-classified applications appear only in the '
            'QoS / AS / Apps view, exactly as the exporter reported them. '
            'Sessions are distinct inferred tuples, not verified connections or exporter-unique counts. '
            'Rates use the existing interval grid; empty buckets represent no available matching records, '
            'not proof of zero network traffic. Flows are placed by exporter time when the exporter clock is '
            'within an hour before to five minutes after receipt (otherwise receive time) and spread over the '
            'intervals they ran; sampled exports (1:N from the header, sampler options or the record) are scaled '
            'by N, so their totals are estimates; exporters that do not report sampling use the rate an administrator '
            'entered in Settings → NetFlow, or are counted as unsampled; '
            'multiple observation points are not unique network traffic. IPFIX profiles have distinct versioned exporter keys '
            'and operator-attested unsampled semantics, not independently verified capture.</p>')


def kpi_tiles(analysis, compact=False):
    t = analysis["totals"]
    tiles = [
        ("Total traffic", fmt_bytes(t["bytes"]), f'{_fmt_count(t["packets"])} packets'
         + (" · estimated from sampled flows (" + ", ".join(f"1:{n}" for n in t.get("sampling", []) if n > 1) + ")"
            if any(n > 1 for n in t.get("sampling", [])) else "")),
        ("Average throughput", _fmt_bps(t["avg_bps"]),
         f'over {int(analysis["coverage_seconds"]):,} s interval grid'),
        ("Peak throughput", _fmt_bps(t["peak_bps"]), f'busiest {_fmt_span(analysis["bucket_seconds"])} interval'),
        ("Sessions", _fmt_count(t["sessions"]), f'{_fmt_count(t["records"])} flow records'),
    ]
    if not compact:
        tiles.append(("Hosts", f'{_fmt_count(t["sources"])} local',
                      f'{_fmt_count(t["destinations"])} remote · {_fmt_count(t["services"])} services'))
    return ('<div class="sensor-grid nf-kpis">' + "".join(
        f'<div class="sensor-card ok"><div class="sensor-head"><span class="sensor-dot"></span>{_e(a)}</div>'
        f'<div class="sensor-value">{_e(b)}</div><div class="sensor-detail">{_e(c)}</div></div>'
        for a, b, c in tiles) + '</div>')


def throughput_chart(analysis, now):
    """Single-series line + 10% area wash; crosshair tooltip; table fallback."""
    bucket = analysis["bucket_seconds"]
    if analysis.get("first_bucket_ts") is None:
        return ('<div class="panel"><h2>Throughput</h2>'
                '<p class="muted">No matching traffic records are available in this period.</p></div>')
    start = int(analysis["first_bucket_ts"])
    end = int(now // bucket) * bucket
    by_ts = {r["ts"]: r["bps"] for r in analysis["trend"]}
    series = [(ts, by_ts.get(ts, 0.0)) for ts in range(start, end + bucket, bucket)]
    if len(series) < 2:
        return ('<div class="panel"><h2>Throughput</h2>'
                f'<p class="muted">All recorded traffic so far falls in the current {_e(_fmt_span(bucket))} '
                'interval; the chart appears once a second interval has data.</p></div>')
    W, H, L, R, T, B = 960, 148, 76, 44, 14, 26
    peak = max(v for _, v in series) or 1.0
    # clean round top tick: 1/2/5 x 10^n
    mag = 10 ** (len(str(int(peak))) - 1)
    top = next(m * mag for m in (1, 2, 5, 10) if m * mag >= peak)
    pw, ph = W - L - R, H - T - B

    def xy(i, v):
        return L + pw * i / (len(series) - 1), T + ph * (1 - v / top)

    pts = [xy(i, v) for i, (_ts, v) in enumerate(series)]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = line + f" L{pts[-1][0]:.1f} {T + ph:.1f} L{pts[0][0]:.1f} {T + ph:.1f} Z"
    grid = "".join(
        f'<line class="nf-grid" x1="{L}" x2="{W - R}" y1="{T + ph * (1 - f):.1f}" y2="{T + ph * (1 - f):.1f}"/>'
        f'<text class="nf-axis" x="{L - 8}" y="{T + ph * (1 - f) + 4:.1f}" text-anchor="end">{_e(_fmt_bps(top * f))}</text>'
        for f in (0, .5, 1))
    step = max(1, len(series) // 6)
    xlabels = "".join(
        f'<text class="nf-axis" x="{pts[i][0]:.1f}" y="{H - 6}" text-anchor="middle">'
        f'{time.strftime("%H:%M", time.localtime(series[i][0]))}</text>'
        for i in range(0, len(series), step))
    data = [[time.strftime("%H:%M", time.localtime(ts)) + f" · {_fmt_span(bucket)} average",
             _fmt_bps(v), round(x, 1), round(y, 1)] for (ts, v), (x, y) in zip(series, pts, strict=True)]
    table = "".join(f'<tr><td>{time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))}</td>'
                    f'<td class="num">{_e(_fmt_bps(v))}</td></tr>' for ts, v in series if v)
    return (f'<div class="panel"><h2>Throughput</h2>'
            f'<div class="nf-chart-wrap" data-nf-chart="{_e(json.dumps(data))}">'
            f'<svg class="nf-chart" viewBox="0 0 {W} {H}" tabindex="0" role="img" '
            f'aria-label="Available-record throughput over {int(analysis["coverage_seconds"]):,} seconds of interval grid">'
            f'{grid}{xlabels}<path class="nf-area" d="{area}"/><path class="nf-line" d="{line}"/>'
            f'<line class="nf-cross" x1="0" x2="0" y1="{T}" y2="{T + ph}" visibility="hidden"/>'
            f'<circle class="nf-dot" r="4" cx="0" cy="0" visibility="hidden"/></svg>'
            f'<div class="nf-tip" hidden></div></div>'
            f'<details><summary>Show as table</summary><div class="table-wrap"><table class="nf-table">'
            f'<tr><th>Interval start</th><th class="num">Average rate</th></tr>{table}</table></div></details></div>')


def _toolbar(params, exporters, view):
    window = int(params.get("window") or 60)
    wopts = "".join(f'<option value="{w}"{" selected" if w == window else ""}>{_e(t)}</option>' for w, t in WINDOWS)
    eopts = '<option value="">All exporters</option>' + "".join(
        f'<option value="{_e(x["exporter"])}"{" selected" if x["exporter"] == params.get("exporter") else ""}>'
        f'{_e(x["exporter"])}{(" · " + _e(x["device"])) if x.get("device") else ""}</option>' for x in exporters)
    views = list(VIEWS)
    if params.get("q"):
        views.append(("raw", "Raw records"))
    tabs = "".join(
        f'<a href="/traffic?{_e(urllib.parse.urlencode({**{k: v for k, v in params.items() if v}, "view": key}))}"'
        f'{" class=on" if key == view else ""}>{_e(label)}</a>' for key, label in views)
    return (f'<div class="nf-views">{tabs}</div>'
            '<form method=get action="/traffic" class="nf-toolbar">'
            f'<input type=hidden name=view value="{_e(view)}">'
            f'<div><label>Time range</label><select name=window>{wopts}</select></div>'
            f'<div><label>Exporter</label><select name=exporter>{eopts}</select></div>'
            f'<div class="nf-q"><label>Filter by IP address or service</label>'
            f'<input name=q value="{_e(params.get("q") or "")}" placeholder="e.g. 192.168.2.34 or BitTorrent"></div>'
            '<div><button>Apply</button></div></form>')


# Export only the four existing bounded ranked views. No raw records, identity
# enrichment, database reads, additional permissions or remote publishing.
_RANK_FIELDS = {
    "sources": ("sources", ("ip", "sent", "received", "sessions", "avg_bps", "services")),
    "destinations": ("destinations", ("ip", "scope", "services", "service_count", "sent", "received", "sessions", "avg_bps", "peer_count")),
    "services": ("services", ("name", "label", "bytes", "sessions", "avg_bps", "source_count", "destination_count")),
    "connections": ("conversations", ("local", "remote", "service", "sent", "received", "sessions")),
}


def ranking_csv(data, params, now):
    """Exact current ranking values and scope; no completeness assertion.

    A scope-only row distinguishes no returned ranks from measured zero.
    All integer quantities remain decimal text rather than JS numbers.
    """
    from .web_evidence import _csv_cell
    key, fields = _RANK_FIELDS[params["view"]]
    analysis = data["analysis"]
    rows = analysis[key][:50]
    storage = data.get("storage") or {"source": "memory"}
    status = storage.get("status") or {}
    actual = int(data.get("window_seconds") or analysis["window_seconds"])
    issues = [name for name in ("read_error", "write_error", "maintenance_error", "exporter_error") if status.get(name)]
    scope = [params["view"], params["q"], params["exporter"], params["window"], actual,
             now - actual, now, analysis.get("coverage_seconds"), storage.get("source", "unknown"),
             "yes" if storage.get("truncated") else "not reported", storage.get("query_limit"),
             "yes" if analysis.get("ring_full_exporters") else "not reported", "; ".join(issues),
             "yes" if actual != int(params["window"]) else "no", len(rows), 50,
             "Unknown: available records only; retention is not proof of complete capture",
             "Receive-time observed counters; no cross-observation deduplication. Address/service roles and direction are inferred, not interface ingress/egress or DPI"]
    headers = ["view", "filter", "exporter_filter", "requested_seconds", "analyzed_seconds",
               "window_start_epoch", "window_end_epoch", "rate_grid_seconds", "storage_source",
               "saved_query_truncated", "saved_query_limit", "memory_ring_incomplete", "history_issue_flags",
               "window_limited", "rank_rows", "rank_limit", "capture_completeness", "role_basis"]
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["row_kind", "rank", *headers, *fields])
    if not rows:
        writer.writerow([_csv_cell(v) for v in ["scope_only", "", *scope, *([None] * len(fields))]])
    for rank, row in enumerate(rows, 1):
        values = [", ".join(row[field]) if field == "services" else row.get(field) for field in fields]
        writer.writerow([_csv_cell(v) for v in ["rank", rank, *scope, *values]])
    return stream.getvalue()


def _ranking_export(data, params, now):
    payload = _e(json.dumps(ranking_csv(data, params, now), ensure_ascii=True))
    return ('<p class="muted">Download the displayed ranking and its scope as CSV. '
            'The file contains available ranked records only (up to 50), not complete traffic history. '
            'Import large integer columns as text to preserve exact digits.</p>'
            f'<button type="button" class="ghost" data-nf-ranking-csv="{payload}">Download ranking CSV</button> '
            '<span class="muted" role="status" data-nf-export-status></span>')


def render_traffic_body(handler, q, *, lookup_destinations=False):
    """Body for /traffic (the caller adds the workspace tabs and page shell)."""
    def arg(name, default=""):
        return str((q.get(name) or [default])[0]).strip()
    view = arg("view", "sources")
    if view == "conversations":
        view = "connections"
    try:
        window = int(arg("window", "60"))
    except ValueError:
        window = 60
    window = window if window in dict(WINDOWS) else 60
    query = arg("q")[:120]
    allowed_views = dict(VIEWS) | ({"raw": "Raw records"} if query else {})
    view = view if view in allowed_views else "sources"
    params = {"view": view, "window": str(window), "q": query, "exporter": arg("exporter")[:64]}
    if view == "daily":
        from .web_history import traffic_daily
        return traffic_daily(handler, params["exporter"])
    collector = getattr(handler, "netflow", None)
    now = time.time()
    data = handler.manager.operations_console.traffic(
        collector, window_seconds=window, bucket_seconds=_BUCKET[window], now=now,
        query=params["q"], exporter=params["exporter"] or None, view_limit=50)
    all_exporters = data.get("exporter_choices", data.get("exporters") or [])
    if params["exporter"] and "exporter_choices" not in data:
        unfiltered = handler.manager.operations_console.traffic(
            collector, window_seconds=window, bucket_seconds=_BUCKET[window], now=now, view_limit=1)
        all_exporters = unfiltered.get("exporters") or all_exporters
    a = data["analysis"]
    settings = handler.manager.settings
    st = data.get("collector_status") or {}
    notes = []
    if st.get("ipfix"):
        from .web_ipfix import status_text
        notes.append(status_text(st["ipfix"]))
    if st.get("receiver"):
        notes.append(receiver_health(st["receiver"], params["exporter"] or None))
    storage = data.get("storage") or {"source": "memory"}
    if storage.get("source") == "postgres":
        notes.append('<p class="muted nf-status">Retention: 7 days detail · daily totals through 30 days</p>')
    else:
        notes.append('<p class="muted nf-status">Records are held in memory until NetConfig restarts.</p>')
    actual_window = int(data.get("window_seconds") or a["window_seconds"])
    notes.append(f'<p class="muted nf-status">Requested range: {window:,} s · '
                 f'Analyzed range: {actual_window:,} s. Retention is not proof of complete coverage.</p>')
    if actual_window != window:
        notes.append('<p class="err">Requested range is limited by the existing analysis window.</p>')
    if storage.get("truncated"):
        cap = storage.get("query_limit")
        cap_text = f" (limit {cap:,} saved records)" if isinstance(cap, int) and cap > 0 else ""
        notes.append(f'<p class="err">Saved-record query was truncated{cap_text}; pending records may also be included.</p>')
    if a.get("ring_full_exporters"):
        notes.append('<p class="err">The existing memory ring does not cover the requested analysis window.</p>')
    if storage.get("truncated") or a.get("ring_full_exporters"):
        notes.append('<p class="err">Results are incomplete. Choose a shorter time range or one exporter.</p>')
    storage_status = storage.get("status") or {}
    if storage_status.get("enabled") and storage_status.get("configured") is not False:
        problems = (
            ("read_error", "Saved traffic could not be read. Showing recent traffic only."),
            ("write_error", "History reports a write problem; pending records may remain buffered. Check the history connection."),
            ("maintenance_error", "Expired traffic could not be removed."),
            ("exporter_error", "Some saved exporters could not be listed."),
        )
        for key, message in problems:
            if storage_status.get(key) and storage_status[key] != "Waiting for database connection.":
                verdict = storage_status.get(key.replace("_error", "_verdict"))
                if verdict:
                    from .history_diagnostics import verdict_text
                    message += f' {verdict_text(verdict)}'
                notes.append(f'<p class="err">{_e(message)}</p>')
        notes.append(_history_completeness(storage_status))
    else:
        notes.append('<p class="muted">History writer counters unavailable here; completeness is Unknown.</p>')
    if not settings.get("netflow_enabled"):
        notes.append('<p class="err">The NetFlow collector is off. Turn it on in '
                     '<a href="/settings?section=netflow">Settings → NetFlow</a> and restart NetConfig.</p>')
    elif not st.get("running"):
        notes.append('<p class="err">The NetFlow collector is not running. Check the port in Settings → NetFlow.</p>')
    chip = ""
    if params["q"] or params["exporter"]:
        what = " · ".join(x for x in (params["q"] and f'matching “{params["q"]}”',
                                       params["exporter"] and f'exporter {params["exporter"]}') if x)
        chip = (f'<p><span class="nf-chip">Filtered: {_e(what)} '
                f'<a href="/traffic?{_e(urllib.parse.urlencode({"view": view, "window": window}))}">clear</a></span></p>')
    base = "/traffic"
    if view == "sources":
        table = legend() + sources_table(a, base, params)
        title = "Top sources (local hosts)"
    elif view == "destinations":
        identities = a.setdefault("identities", {})
        lookup = REVERSE_DNS.name if lookup_destinations else REVERSE_DNS.cached_name
        for row in a["destinations"]:
            ip = row["ip"]
            ident = identities.setdefault(ip, {})
            name = lookup(ip, now=now)
            if name:
                ident["name"] = name
        lookup_controls = ('<div class="nf-lookup"><button type="button" class="ghost" data-nf-lookup>'
                           'Look up destination names (FQDN)</button>'
                           '<span class="muted" role="status" data-nf-lookup-status></span></div>'
                           if a["destinations"] else "")
        table = lookup_controls + legend() + destinations_table(a, base, params)
        title = "Top destinations"
    elif view == "services":
        table = services_table(a, base, params)
        title = "Services"
    elif view == "connections":
        table = legend() + connections_table(a, base, params)
        title = "Top connections"
    elif view == "classification":
        table = classification_tables(a, base, params)
        title = "QoS, AS and applications"
    elif view == "raw":
        table = ""
        title = "Raw records"
    else:
        table = exporters_table(data, base, params)
        title = "Exporters"
    hint = {"sources": "Select an address to see where it connects.",
            "destinations": "Select a destination to see which local hosts use it.",
            "services": "Select a service to see which local hosts use it."}.get(view, "")
    raw_limit = 100  # existing display cap; upstream returns at most 200 matches
    raw_records = data["raw_flows"]
    from .web_ipfix import raw_provenance
    raw = "".join(
        f'<tr><td>{_e(time.strftime("%H:%M:%S", time.localtime(float(x.get("ts") or 0))))}</td>'
        f'<td>{_e(x.get("exporter"))}{raw_provenance(x)}</td><td>{_e(x.get("src"))}:{int(x.get("sport") or 0)}</td>'
        f'<td>{_e(x.get("dst"))}:{int(x.get("dport") or 0)}</td><td>{_e(x.get("proto"))}</td>'
        f'<td>{_e(_flow_class(x))}</td>'
        f'<td class="num">{_e(fmt_bytes(x.get("bytes")))}</td></tr>' for x in raw_records[:raw_limit])
    if view == "raw":
        main = (f'<div class="panel"><h2>Raw records · up to {raw_limit} latest matches</h2>'
                f'<p class="muted">Showing {min(len(raw_records), raw_limit):,} of {len(raw_records):,} returned matches '
                '(upstream list capped at 200; total matching records may be larger). '
                'Raw records appear only after an IP address or service filter is applied.</p>'
                '<div class="table-wrap"><table class="nf-table"><tr><th>Time</th><th>Exporter</th><th>Source</th>'
                '<th>Destination</th><th>Protocol</th><th>Reported by exporter</th><th class="num">Bytes</th></tr>'
                + (raw or '<tr><td colspan=7 class=muted>No matching flow records in this period.</td></tr>')
                + '</table></div></div>')
    else:
        if view == "exporters":
            table = ('<p class="muted">Exporter totals use the available time/exporter scope, before the IP/service filter. '
                     'The ranking and KPI scopes may differ; only the returned top exporters are shown.</p>' + table)
        else:
            table = '<p class="muted">Ranking shows up to 50 entries, not the complete population.</p>' + table
        export = _ranking_export(data, params, now) if view in _RANK_FIELDS else ""
        main = (_analysis_basis() + kpi_tiles(a) + throughput_chart(a, now)
                + f'<div class="panel"><h2>{_e(title)}</h2>'
                + (f'<p class="muted">{_e(hint)}</p>' if hint else "") + table + export
                + '</div>')
    interval = {60: 20, 300: 30, 3600: 60, 86400: 120, 604800: 300}[window]
    refresh_controls = ('<div class="bulk-controls"><span data-nf-refresh-status role=status>Live</span>'
                        '<button type=button class=ghost data-nf-pause>Pause updates</button></div>')
    return (f'<div id="traffic-content" data-refresh="{interval}">'
            f'<div class="panel">{refresh_controls}{_toolbar(params, all_exporters, view)}{"".join(notes)}{chip}</div>'
            + main + '</div>')


def _count_text(value):
    return f"{value:,}" if type(value) is int and value >= 0 and value.bit_length() <= 1023 else "Unknown"


def _history_completeness(status):
    """Writer-instance counters: what was received but not saved, and why."""
    def count(key):
        return _count_text(status.get(key))

    dropped, expired = count("dropped"), count("expired")
    lost = any(v not in ("0", "Unknown") for v in (dropped, expired))
    incomplete = ('<p class="err">History is incomplete: records were rejected or expired before saving.</p>'
                  if lost else '')
    split = (f' (invalid records: {count("rejected")} · save queue full: {count("queue_full")})'
             if "rejected" in status or "queue_full" in status else '')
    return (incomplete + '<p class="muted">History writer: pending now: '
            f'{count("pending")} · Saved this run: {count("written")} · '
            f'Not admitted to save queue: {dropped}{split} · Expired before saving: {expired}. '
            'Saved/rejected/expired counters cover this writer instance, not the selected time range or exporter. '
            'While the database cannot be written, records wait in the queue; a long outage fills the queue '
            'and then counts as "save queue full". '
            'Write errors are status, not a count of lost records. Zero counters do not establish complete coverage.</p>')


_LOSS_ROWS = (
    ("missing_flows", "Flows never received (v5 sequence gaps)"),
    ("missing_packets", "Export packets never received (v9 sequence gaps)"),
    ("late_packets", "Late packets (arrived out of order)"),
    ("exporter_restarts", "Exporter restarts (sequence restarted, templates cleared)"),
    ("sequence_resets", "Sequence counter jumps (not counted as loss)"),
    ("no_template_flowsets", "Data sets not decoded: no current template"),
    ("templates_expired", "Templates expired (not refreshed)"),
    ("malformed", "Malformed or truncated packets"),
    ("unsupported_version", "Packets in an unsupported version"),
)


def receiver_health(receiver, exporter=None):
    """NetFlow v5/v9 receiver accounting since the collector started.

    Separates traffic that never arrived (sequence gaps), arrived but the OS
    discarded (socket buffer full), and arrived but could not be decoded.
    """
    if not isinstance(receiver, dict):
        return ""
    exporters = receiver.get("exporters") if isinstance(receiver.get("exporters"), dict) else {}
    counters = exporters.get(exporter) if exporter else receiver.get("totals")
    if exporter and counters is None:
        return ""
    counters = counters if isinstance(counters, dict) else {}
    drops = receiver.get("socket_drops")
    drop_text = (f"{_count_text(drops)} datagrams discarded by the OS before NetConfig read them (all exporters)"
                 if drops is not None else "Unknown on this system")
    rows = "".join(f"<tr><td>{_e(label)}</td><td>{_count_text(counters.get(key, 0))}</td></tr>"
                   for key, label in _LOSS_ROWS)
    lossy = [(e, h) for e, h in exporters.items() if isinstance(h, dict)
             and any(h.get(k) for k in ("missing_flows", "missing_packets", "no_template_flowsets", "malformed"))]
    lossy.sort(key=lambda item: -(item[1].get("missing_flows", 0) + item[1].get("missing_packets", 0)
                                  + item[1].get("no_template_flowsets", 0) + item[1].get("malformed", 0)))
    per = ""
    if lossy and not exporter:
        per = ("<details><summary>Exporters with loss</summary><table><tr><th>Exporter</th><th>Flows missing (v5)</th>"
               "<th>Packets missing (v9)</th><th>No template</th><th>Malformed</th></tr>"
               + "".join(f"<tr><td>{_e(e)}</td><td>{_count_text(h.get('missing_flows', 0))}</td>"
                         f"<td>{_count_text(h.get('missing_packets', 0))}</td>"
                         f"<td>{_count_text(h.get('no_template_flowsets', 0))}</td>"
                         f"<td>{_count_text(h.get('malformed', 0))}</td></tr>" for e, h in lossy[:20])
               + "</table></details>")
    missing = counters.get("missing_flows", 0) or counters.get("missing_packets", 0)
    undecoded = counters.get("no_template_flowsets", 0) or counters.get("malformed", 0)
    warn = ""
    if missing or (drops or 0) or undecoded:
        warn = ('<p class="err">Traffic totals are incomplete: '
                + " · ".join(t for t, on in (("exports were lost before reaching NetConfig", missing),
                                             ("the OS discarded datagrams", drops),
                                             ("some data could not be decoded", undecoded)) if on)
                + '.</p>')
    scope = f"exporter {exporter}" if exporter else "all exporters"
    return (f'<details class="nf-status"{" open" if warn else ""}><summary>NetFlow receiver health ({_e(scope)}, '
            f'since the collector started)</summary>{warn}<p class="muted">OS socket buffer: {_e(drop_text)}. '
            'Sequence gaps mean exports were sent but never arrived (network or exporter loss); '
            'OS discards mean they arrived faster than NetConfig read them; '
            'undecoded data arrived but its template was missing or expired. IPFIX is counted separately.</p>'
            f'<table>{rows}</table>{per}</details>')


def history_notice(storage):
    """Shared English operator status; never expose connection strings/secrets."""
    st = storage.get("status") or {}
    text = ('PostgreSQL flow history · retention 7 days · includes pending writes.'
            if storage.get("source") == "postgres" else
            'Records are held in memory and cleared when NetConfig restarts.')
    notes = [f'<p class=muted>{_e(text)}</p>']
    if st.get("enabled") and st.get("configured") is False:
        return "".join(notes) + ('<p class=muted>7-day flow history is not saved: no History PostgreSQL '
                                 'database is set. Add one in <a href="/settings?section=db">Database settings</a> '
                                 'to keep seven days.</p>')
    for key in ("write_error", "read_error", "maintenance_error", "exporter_error"):
        if st.get(key):
            notes.append(f'<p class=err>{_e(st[key])}</p>')
    if st.get("enabled"):
        notes.append(_history_completeness(st))
    if storage.get("truncated"):
        notes.append(f'<p class=err>Results are incomplete: only the newest '
                     f'{int(storage.get("query_limit") or 0)} saved records are included. '
                     'Select a shorter period or one exporter. Older records may remain stored, subject to retention; '
                     'pending records may also be included.</p>')
    return "".join(notes)


def render_device_traffic(handler, dev, flows, now=None, identities=None):
    """Compact per-exporter view for the device page (top 8 of each view)."""
    now = time.time() if now is None else now
    m = handler.manager
    flows = [f for f in flows if now - 604800 <= float(f.get("ts") or 0) <= now]
    local_ips, host_to_device, arp = set(), {}, {}
    try:
        from .operations_correlation import traffic_host_context, traffic_identities
        host_to_device, arp = traffic_host_context(m)
        local_ips = set(host_to_device) | set(arp)
    except Exception:
        traffic_identities = None
    a = analyze_traffic(flows, window_seconds=604800, now=now, bucket_seconds=3600,
                        local_ips=local_ips, limit=8)
    if traffic_identities is not None:
        a["identities"] = traffic_identities(
            a, host_to_device, arp, resolve_names=bool(m.settings.get("netflow_resolve_names")), now=now)
    base = "/traffic"
    params = {"exporter": dev.get("host") or "", "window": "3600"}
    full = (f'<a class="btn ghost" href="/traffic?{_e(urllib.parse.urlencode({"exporter": dev.get("host") or ""}))}">'
            'Open in Traffic Analytics</a>')
    return (f'<style>{TRAFFIC_CSS}</style>'
            + '<p class="muted">Device analysis uses available records within seven days; '
              'rankings show up to eight entries per category. Full seven-day coverage is not established.</p>'
            + _analysis_basis() + kpi_tiles(a, compact=True)
            + f'<div class="panel"><h3>Top sources</h3>{legend()}{sources_table(a, base, params, limit=8)}'
            + f'<h3>Top destinations</h3>{destinations_table(a, base, params, limit=8)}'
            + f'<h3>Services</h3>{services_table(a, base, params, limit=8)}<p>{full}</p></div>')
