"""Daily history views. Actual stored summaries only; no device polling."""
from datetime import datetime, timedelta, timezone
import html
import urllib.parse

from .history_rollup import read_daily

def esc(value):
    return html.escape(str(value), quote=True)

def day_label(ts):
    return datetime.fromtimestamp(float(ts),timezone(timedelta(hours=8))).strftime("%Y-%m-%d")

def render_rows(rows, title):
    if not rows:
        return f'<div class="panel"><h2>{esc(title)}</h2><p>No daily summaries yet. Samples become daily history after seven days.</p></div>'
    body=[]
    for row in rows:
        identity=row["identity"]
        label=" · ".join(str(identity[k]) for k in ("sensor_type","resource","ifindex","kind","target","path","value_path","exporter") if identity.get(k) not in (None,""))
        states=", ".join(f"{key}: {count}" for key,count in (row.get("values") or row["statuses"]).items())
        metrics=row["metrics"] or {"—":{}}
        for name,metric in metrics.items():
            cells=[day_label(row["day"]),label,name,metric.get("avg","—"),metric.get("min","—"),
                   metric.get("max","—"),row["count"],metric.get("count",0),row.get("last_value") or "—",states]
            body.append("<tr>"+"".join("<td>"+esc(x)+"</td>" for x in cells)+"</tr>")
    return (f'<div class="panel"><h2>{esc(title)}</h2><div class="table-wrap"><table><tr>'
            '<th>Day (UTC+8)</th><th>Measurement</th><th>Metric</th><th>Average</th>'
            '<th>Minimum</th><th>Maximum</th><th>Samples</th><th>Numeric samples</th><th>Latest saved value</th><th>States</th>'
            '</tr>'+"".join(body)+'</table>'+('<p>Showing the newest 4,000 daily totals. Choose one exporter to narrow the results.</p>' if len(rows)>=4000 else '')+'</div></div>')

def device_history(handler, device, kind="sensor_observations"):
    labels={"sensor_observations":"Measurements","sensor_transitions":"Status changes",
            "interface_samples":"Interface traffic","monitor_results":"Service checks",
            "telemetry_points":"Streaming measurements","telemetry_samples":"Streaming sample counts"}
    kind=kind if kind in labels else "sensor_observations"
    rows=read_daily(handler.manager.db.conn,kind,device=device,limit=4000)
    notice=""
    if kind=="interface_samples":
        from .ifhistory import build_backend
        try:
            backend=build_backend(handler.manager.settings,password=handler.manager._pg_password())
            saved=backend.daily(device) if backend is not None else []
            if saved:
                rows=saved
        except Exception:
            notice='<p class="err">Saved interface history could not be read; showing available local summaries. Check the History connection.</p>'
    tabs="".join(f'<a class="btn ghost" href="/device-history?{esc(urllib.parse.urlencode({"name":device,"kind":key}))}">{esc(label)}</a> '
                 for key,label in labels.items())
    back="/device?"+urllib.parse.urlencode({"name":device})
    chart=""
    if kind=="sensor_observations":
        from .web_evidence import daily_measurement_panel
        sensors=handler.manager.sensors.list(device=device,limit=2000)
        chart=daily_measurement_panel(handler.manager,device,sensors)
    return (f'<p><a href="{esc(back)}">Back to device</a></p><p>{tabs}</p>'
            '<p>Detailed samples: 7 days. Daily summaries: days 8–30. Days use UTC+8. '
            'Missing periods remain unknown. State counts are observations, not measured downtime.</p>'
            +notice+chart+render_rows(rows,labels[kind])+
            ('<p>Showing the newest 4,000 summaries. Choose a measurement category to narrow the results.</p>' if len(rows)>=4000 else ""))

def traffic_daily(handler, exporter=""):
    from .netflow_history import backend_for
    base=('<div id="traffic-content" data-refresh="300"><div class="panel">'
          '<div class="bulk-controls"><span data-nf-refresh-status role=status>Live</span>'
          '<button type=button class=ghost data-nf-pause>Pause updates</button></div>'
          '<h2>Daily traffic · days 8–30</h2>')
    back='<p><a href="/traffic">Back to detailed traffic</a></p>'
    try:
        backend=backend_for(handler.manager)
        if backend is None:
            return base+back+'<p>Set a History database to save traffic history.</p></div></div>'
        rows=backend.daily(exporter or None)
    except Exception:
        return base+back+'<p class="err">Daily traffic history could not be read. Check the saved History connection and service log.</p></div></div>'
    options='<option value="">All exporters</option>'+"".join(
        '<option value="'+esc(name)+'"'+(' selected' if name==exporter else '')+'>'+esc(name)+'</option>'
        for name in sorted({row["identity"].get("exporter","") for row in rows}|({exporter} if exporter else set())))
    form='<form method=get action="/traffic" class="nf-toolbar"><input type=hidden name=view value=daily><label>Exporter</label><select name=exporter>'+options+'</select><button>Apply</button></form>'
    items=[]
    for row in rows:
        metrics=row["metrics"]
        cells=[day_label(row["day"]),row["identity"].get("exporter",""),metrics.get("bytes",{}).get("sum",0),
               metrics.get("packets",{}).get("sum",0),row["count"]]
        items.append("<tr>"+"".join("<td>"+esc(x)+"</td>" for x in cells)+"</tr>")
    return (base+back+form+'<p>Detail: 7 days · daily totals: days 8–30. '
            'One summary per exporter and day (UTC+8). Daily totals cannot reconstruct individual connections '
            'or exact hourly throughput. Missing days are not filled in.</p>'
            '<table><tr><th>Day</th><th>Exporter</th><th>Bytes</th><th>Packets</th><th>Flow records</th></tr>'+
            ("".join(items) or '<tr><td colspan=5>No daily totals yet. They appear after seven days.</td></tr>')+
            '</table>'+('<p>Showing the newest 4,000 daily totals. Choose one exporter to narrow the results.</p>' if len(rows)>=4000 else '')+'</div></div>')
