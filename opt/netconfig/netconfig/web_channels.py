"""Saved multi-channel Sensor views and permission-checked Ping controls."""

import html
import json
import math
import time
import urllib.parse

from .optional_features import enabled
from .users import can
from datetime import UTC


def _previous_gap_notices(previous,current):
    # The most recent closed gap is already shown in the current summary.
    # Earlier rows are target-key history, not independent duration evidence.
    return "".join(f"<p class=muted>Earlier history gap: {e(stamp(g['start_ts']))} — {e(stamp(g['end_ts']))}; {e(g['skipped'])} samples skipped.</p>"
                   for g in previous if g['start_ts']!=current.get('gap_start'))


def e(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def field(form, key, default=""):
    return (form.get(key) or [default])[0]


def stamp(value):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(value)) if value else "Not checked"


def recorded_device_maintenance(rows, target, now):
    """Same first 200 records as Maintenance; name/scope only, not enforcement."""
    body = ('<h3>Recorded maintenance · same device name / all devices</h3>'
            '<p>Saved Maintenance records are separate from Notification-only pause and Stop-check. '
            'Name and recorded scope only; not proof of current device identity, effective policy, '
            'recovery completion or suppression. No group, Sensor or Site expansion. '
            'Matches within the first 200 records of the existing Maintenance list.</p>'
            '<p><a href="/alerts?view=maintenance">Open Maintenance list</a></p>'
            '<table><tr><th>ID / name</th><th>Recorded scope / source</th><th>Start</th><th>End</th>'
            '<th>Actor / reason</th><th>Cancellation</th><th>Recorded window state</th></tr>')
    matches = 0
    for row in rows[:200]:
        device = row.get('device')
        if device not in ('', target):
            continue
        matches += 1
        source = 'All devices' if device == '' else 'Named device: ' + device
        if row.get('policy_group'):
            source += ' · Reviewed group: ' + row['policy_group']
        cancelled = row.get('cancelled_ts')
        state = ('Cancelled' if cancelled is not None else
                 'Scheduled' if now < row['start_ts'] else
                 'Window elapsed' if now >= row['end_ts'] else 'Within recorded window')
        cancellation = (stamp(cancelled) + ' · ' + str(row.get('cancelled_by') or '—')
                        if cancelled is not None else '—')
        body += (f'<tr><td>#{e(row["id"])} · {e(row["name"])}</td><td>{e(source)}</td>'
                 f'<td>{e(stamp(row["start_ts"]))}</td><td>{e(stamp(row["end_ts"]))}</td>'
                 f'<td>{e(row.get("created_by") or "—")} · {e(row.get("reason") or "—")}</td>'
                 f'<td>{e(cancellation)}</td><td>{e(state)}</td></tr>')
    if not matches:
        body += '<tr><td colspan=7>No matching records in the displayed subset.</td></tr>'
    body += '</table>'
    if len(rows) > 200:
        body += '<p>Older records are outside this displayed subset; absence is not proof of no maintenance.</p>'
    return body


def interface_policy_evidence(item, view):
    """Present saved policy selection separately from current measurements.

    No evaluation, historical attribution, policy changes or collection here.
    """
    from .sensor_channels import numeric
    limits = item["limits"]
    groups = (
        ("Link-state", ("oper",)),
        ("Throughput / utilization", ("in_bps", "out_bps", "in_utilization", "out_utilization")),
        ("Error rate", ("in_errors_ps", "out_errors_ps")),
        ("Discard rate", ("in_discards_ps", "out_discards_ps")),
    )
    numeric_keys = {"warning_above", "warning_below", "critical_above", "critical_below"}
    modes = []
    for label, keys in groups:
        selected = ("oper" in limits if keys == ("oper",) else
                    any(numeric_keys.intersection(limits.get(key, {})) for key in keys))
        modes.append(f'<li>{e(label)}: {"Selected" if selected else "Collect only"}</li>')
    current = (view.get("availability") in {"up", "down"}
               and item.get("result_revision") == item.get("revision"))
    rates = []
    for label, key in (("Incoming errors", "in_errors_ps"), ("Outgoing errors", "out_errors_ps"),
                       ("Incoming discards", "in_discards_ps"), ("Outgoing discards", "out_discards_ps")):
        value = item["values"].get(key)
        display = f"{value:g} /s" if current and numeric(value) else "Unknown"
        rates.append(f'<li>{e(label)}: {e(display)}</li>')
    return ('<section class="interface-policy-evidence"><h3>Current configured interface policy</h3>'
            '<p>Selection is not a current alarm or historical policy receipt. '
            'The confirmed Poll condition owns link alerts; wire traps are observations.</p><ul>'
            + ''.join(modes) + '</ul><h3>Current error and discard rates</h3><ul>'
            + ''.join(rates) + '</ul><p>Unknown is not zero. Cumulative counts are not rates. '
            'A changed policy requires a new valid observation.</p></section>')



def interface_link_policy_review(items):
    """Review the existing bounded device Sensor list, not physical interfaces."""
    subset = items[:500]
    ports = [item for item in subset if item["sensor_type"] == "interface.status"]
    selected = sum("oper" in item["limits"] for item in ports)
    rows = []
    for item in ports:
        link = "/sensor-channels?" + urllib.parse.urlencode({"id": item["id"]})
        mode = "Selected" if "oper" in item["limits"] else "Collect only"
        rows.append(f'<tr><td>{e(item["resource"])}</td><td>{e(mode)}</td>'
                    f'<td><code>{e(item["revision"])}</code></td>'
                    f'<td><a href="{e(link)}">Review Sensor policy</a></td></tr>')
    return ('<details class="panel" open><summary>Saved interface link policy review</summary>'
            '<p>Saved Sensor resources for this device, from the first 500 entries of the existing '
            'device Sensor list (all Sensor types). Not an inventory of current physical interfaces, '
            'a recommendation, an active alert or a historical policy receipt. '
            'A missing Sensor is not a collect-only decision. No selection changes here.</p>'
            f'<p>Displayed link policies: {len(ports)}; Selected: {selected}; '
            f'Collect only: {len(ports)-selected}.</p>'
            + ('<p>List limit reached; additional Sensors may exist outside this subset.</p>'
               if len(subset) == 500 else '')
            + ('<div style="overflow:auto"><table><tr><th>Saved resource (ifIndex)</th>'
               '<th>Link-state selection</th><th>Saved policy revision</th><th>Existing policy</th></tr>'
               + ''.join(rows) + '</table></div>' if rows else
               '<p>No saved interface policy in this subset.</p>')
            + '</details>')


def charts(item, history, daily=False):
    """Small charts with per-observation hover values; unknowns break the line."""
    from .sensor_channels import numeric
    groups = {}
    for channel in item["channels"]:
        if channel["type"] == "number":
            groups.setdefault(channel.get("unit", ""), []).append(channel)
    samples = history["samples"]
    if daily:
        samples = [
            {
                "observed_at": r["day"],
                "values": {k[8:]: v["avg"] for k, v in r["metrics"].items() if k.startswith("channel:")},
            }
            for r in reversed(history["daily"])
        ]
    cards = []
    colors = ["#2784ce", "#229d78", "#ce5b83", "#b87820", "#8861bf", "#138b9a"]
    for unit, channels in groups.items():
        nums = [
            s["values"].get(c["id"])
            for c in channels
            for s in samples
            if numeric(s["values"].get(c["id"]))
        ]
        if not nums or not samples:
            continue
        lo, hi = (0.0, 100.0) if unit == "%" else (min(0.0, min(nums)), max(1.0, max(nums) * 1.1))
        start, end = samples[0]["observed_at"], samples[-1]["observed_at"]
        if start == end:
            start, end = start - 30, end + 30

        def xy(ts, value, start=start, end=end, lo=lo, hi=hi):
            return 42 + (ts - start) / (end - start) * 478, 105 - (value - lo) / (hi - lo) * 90

        paths, legend = [], []
        for index, c in enumerate(channels):
            color = colors[index % len(colors)]
            segment = []
            previous = None
            for sample in samples:
                ts = sample["observed_at"]
                value = sample["values"].get(c["id"])
                if not numeric(value) or (previous is not None and ts - previous > (129600 if daily else 300)):
                    if segment:
                        paths.append(
                            f'<path d="{" ".join(segment)}" fill="none" stroke="{color}" stroke-width="1.8"/>'
                        )
                    segment = []
                previous = ts
                if not numeric(value):
                    continue
                x, y = xy(ts, float(value))
                segment.append(("M" if not segment else "L") + f"{x:.1f},{y:.1f}")
                tip = f"{c['label']}: {value:g} {unit} · {stamp(ts)}"
                paths.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}" fill-opacity=".7" tabindex="0" aria-label="{e(tip)}">'
                    f"<title>{e(tip)}</title></circle>"
                )
            if segment:
                paths.append(
                    f'<path d="{" ".join(segment)}" fill="none" stroke="{color}" stroke-width="1.8" pointer-events="none"/>'
                )
            legend.append(f'<span style="color:{color}">{e(c["label"])}</span>')
        title = ("Daily averages · " if daily else "") + (
            ("Ping delay" if item["sensor_type"] == "network.ping" else "Response time")
            if unit == "ms"
            else ("Packet loss / down at check" if item["sensor_type"] == "network.ping" else "Measurements · %")
            if unit == "%"
            else "Certificate days remaining"
            if unit == "days"
            else unit or "Values"
        )
        if item["sensor_type"]=="interface.status":
            title=("Daily averages · " if daily else "")+{"bps":"Throughput","%":"Utilization","/s":"Errors and discards"}.get(unit,unit or "Values")
        cards.append(
            f'<article class="channel-chart"><h3>{e(title)}</h3>'
            f'<svg viewBox="0 0 540 140" role="img" aria-label="{e(title)}">'
            f'<text x="2" y="20" fill="currentColor" font-size="11">{hi:g} {e(unit)}</text>'
            '<path d="M42 15V105H520" fill="none" stroke="currentColor" opacity=".2"/>'
            + "".join(paths)
            + f'<text x="42" y="130" fill="currentColor" font-size="11">{e(stamp(start))}</text>'
            f'<text x="520" y="130" text-anchor="end" fill="currentColor" font-size="11">{e(stamp(end))}</text>'
            f'</svg><div class="channel-legend">{" · ".join(legend)}</div></article>'
        )
    return (
        '<div class="channel-trends">' + "".join(cards) + "</div>"
        if cards
        else "<p class=muted>No saved numeric results in this period.</p>"
    )


STYLE = """<style>.channel-trends{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px}
.channel-chart{max-width:620px;border:1px solid var(--border);border-radius:8px;padding:10px}
.channel-chart h3{font-size:14px;margin:0 0 4px;overflow-wrap:anywhere}.channel-chart svg{width:100%;max-height:170px;display:block}
.channel-legend{font-size:11px}.channel-values{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0}
.channel-values span{font-size:13px}.channel-limits input{min-width:70px;width:100%}</style>"""
REFRESH = """<script>(function(){
if(window.netconfigChannelRefresh)return;window.netconfigChannelRefresh=true;
const timer=setInterval(async()=>{
if(document.hidden)return;
for(const box of document.querySelectorAll('[data-channel-live]')){
if(box.offsetParent===null||box.dataset.busy)continue;box.dataset.busy='1';
const ctl=new AbortController(),timeout=setTimeout(()=>ctl.abort(),5000);
try{const r=await fetch(box.dataset.channelLive,{credentials:'same-origin',cache:'no-store',signal:ctl.signal});
if(r.redirected||r.status===401||r.status===403){clearInterval(timer);continue;}
if(r.ok){const opened=new Set(Array.from(box.querySelectorAll('details[data-channel-id][open]'),x=>x.dataset.channelId));
box.innerHTML=await r.text();for(const detail of box.querySelectorAll('details[data-channel-id]'))detail.open=opened.has(detail.dataset.channelId);}
}catch(e){}finally{clearTimeout(timeout);delete box.dataset.busy;}
}},15000);
})();</script>"""


class WebChannelsMixin:
    def _channel_live(self, name):
        current = self.manager.ping.current(name)
        item = current["item"]
        if not item:
            return "<h3>ICMP Ping</h3><p>No Ping results yet.</p>"
        status = item["status"] if current["state"] in {"up", "down"} else current["state"].title()
        from .sensor_channels import primary_result
        primary = primary_result(item, current=current["state"] in {"up", "down"})
        primary_value = primary["value"]
        chips = [
            f"<span><b>Primary · {e(primary['label'])}:</b> {e(primary_value if primary_value is not None else '—')} {e(primary.get('unit', ''))}</span>"
        ]
        for c in item["channels"]:
            value = item["values"].get(c["id"])
            shown = (
                "—"
                if value is None
                else ("Yes" if value else "No")
                if isinstance(value, bool)
                else f"{value:g}"
                if isinstance(value, (int, float))
                else str(value)
            )
            chips.append(f"<span><b>{e(c['label'])}:</b> {e(shown)} {e(c.get('unit', ''))}</span>")
        history = self.manager.channels.history(item["id"], limit=240)
        gap=""
        row=self.manager.db.latest_monitor_results(name,[("ping","icmp")]).get(("ping","icmp"),{})
        if row.get("ts")==item["observed_at"] and row.get("source")==item.get("source_key") and row.get("gap_start") is not None:
            end="history saving paused" if row.get("history_paused") else stamp(row.get("gap_end"))
            gap=f"<p class=muted>Ping history gap: {e(stamp(row['gap_start']))} — {e(end)}; {e(row['gap_skipped'])} samples skipped.</p>"
            previous=self.manager.db.recent_monitor_history_gaps(name,"ping","icmp")
            gap+=_previous_gap_notices(previous,row)
        if row.get("ts")==item["observed_at"] and row.get("source")==item.get("source_key") and row.get("reason_code"):
            gap+=f"<p class=muted>{e(row['reason_code'])} · {e(row['reason_summary'])}</p>"
        return (
            f"<h3>ICMP Ping · {e(status)}</h3><p class=muted>Last checked {e(stamp(item['observed_at']))}. "
            "Saved results; this page does not run a check.</p>"
            f"<p>{e(item['message'])} Observed by: {e(item['observer'])}</p><div class=channel-values>{''.join(chips)}</div>"
            + "<p class=muted>Latest 240 saved checks · hover or focus a point for its value. Gaps are not filled.</p>"
            + gap + charts(item, history)
            + f'<a href="/sensor-channels?id={e(item["id"])}">Channels, limits and history</a>'
        )

    def _ping_panel(self, dev, sess, *, compact=False):
        name = dev["name"]
        if not enabled(self.manager, "icmp_checks"):
            return ""
        profile = self.manager.ping.config(name)
        from .site_collectors import assigned_devices

        remote = name in assigned_devices(self.manager)
        if compact and not profile["enabled"]:
            return ""
        address = "/ping-fragment?" + urllib.parse.urlencode({"name": name})
        content = (
            STYLE + f'<div class=panel><div data-channel-live="{e(address)}">{self._channel_live(name)}</div>'
        )
        if not compact and can(sess["role"], "manage_devices"):
            origin = (
                "Checks run from the assigned site collector. Both Site collectors and ICMP Ping must be enabled."
                if remote
                else "Checks run from this controller using ICMP. A URL uses its host name."
            )
            content += (
                f"<details{' open' if not profile['enabled'] else ''}><summary>Ping settings</summary>"
                f"<p>{e(origin)} Missing tools, permissions or name resolution give Unknown.</p>"
                f'<form method=post action="/ping-action">{self._csrf_field()}'
                f'<input type=hidden name=device value="{e(name)}">'
                f"<label><input type=checkbox name=enabled value=1{' checked' if profile['enabled'] else ''}> Enable Ping</label>"
                f'<label>Packets per check (1–10)</label><input type=number name=packets min=1 max=10 value="{profile["packets"]}" required>'
                f'<label>Check every (seconds)</label><input type=number name=interval min=10 max=86400 value="{profile["interval_seconds"]}" required>'
                f'<label>Reply timeout (milliseconds)</label><input type=number name=timeout_ms min=100 max=5000 value="{profile["timeout_ms"]}" required>'
                "<button name=action value=save>Save Ping settings</button></form></details>"
            )
        if not compact and profile["enabled"] and can(sess["role"], "collect") and not remote:
            content += (
                f'<form method=post action="/ping-action">{self._csrf_field()}'
                f'<input type=hidden name=device value="{e(name)}">'
                "<button name=action value=check>Check Ping now</button></form>"
            )
        elif not compact and profile["enabled"] and remote:
            content += '<p class=muted>Ping is scheduled by the site collector; on-demand checks run only at the assigned site.</p>'
        return content + "</div>" + REFRESH

    def _ping_fragment(self, query, sess):
        name = field(query, "name")
        if not self.manager.inv.get(name):
            return self._send("Device not found", 404, "text/plain")
        body = self._channel_live(name) if enabled(self.manager, "icmp_checks") else "<p>Ping is off.</p>"
        return self._send(body, headers=[("Cache-Control", "no-store")])

    def _ping_action(self, form, sess):
        action = field(form, "action")
        permission = "manage_devices" if action == "save" else "collect"
        if not can(sess["role"], permission):
            return self._send("Not permitted", 403, "text/plain")
        try:
            name = field(form, "device")
            if action == "save":
                self.manager.ping.configure(
                    name,
                    enabled=bool(form.get("enabled")),
                    packets=int(field(form, "packets", "4")),
                    interval_seconds=int(field(form, "interval", "60")),
                    timeout_ms=int(field(form, "timeout_ms", "1000")),
                    actor=sess["username"],
                )
            elif action == "check":
                self.manager.ping.run_now(name)
                self.manager.db.audit(sess["username"], "ping.check", name, "On-demand ICMP check")
            else:
                raise ValueError("Unknown Ping action")
        except ValueError as exc:
            return self._send(self._page("Ping settings", f"<p class=err>{e(exc)}</p>", sess), 400)
        return self._redirect("/device?" + urllib.parse.urlencode({"name": name}) + "#tab-monitoring")

    def _service_fragment_content(self, name, compact=False):
        from .service_channels import LABELS

        from .monitor import saved_check_targets
        dev=self.manager.inv.get(name)
        targets=saved_check_targets(dev) if dev else {}
        current=self.manager.db.latest_monitor_results(name, [*targets, *(("tls",target) for kind,target in targets if kind=="http")]) if targets else {}
        notices=[]
        for (kind,target),row in current.items():
            if row.get("history_paused"):
                notices.append(f"<p class=muted>{e(target)}: Current result saved; history saving paused since {e(stamp(row['gap_start']))}; {e(row['gap_skipped'])} samples skipped.</p>")
            elif row.get("gap_end"):
                notices.append(f"<p class=muted>{e(target)}: Last history gap {e(stamp(row['gap_start']))} — {e(stamp(row['gap_end']))}; {e(row['gap_skipped'])} samples skipped.</p>")
            if row.get("gap_start") is not None and getattr(self.manager.db,"dialect","sqlite")=="sqlite":
                previous=self.manager.db.recent_monitor_history_gaps(name,kind,target)
                old=_previous_gap_notices(previous,row)
                if old:
                    notices.append(f"<p class=muted>{e(target)}: Earlier retained gaps</p>"+old)
            if row.get("retry_at"):
                notices.append(f"<p class=muted>{e(target)}: Provider retry deadline {e(stamp(row['retry_at']))}.</p>")
            if row.get("reason_code"):
                notices.append(f"<p class=muted>{e(target)}: {e(row['reason_code'])} · {e(row['reason_summary'])}</p>")
        waiting=list((getattr(self.manager,"monitor_schedule_status",None) or {}).get("quota_waiting",{}).values())
        for item in waiting:
            if item.get("device")!=name:
                continue
            target=item["target"]
            row=next((r for (kind,t),r in current.items() if t==target and kind in {"cloud_read","azure_health"}),{})
            buckets=", ".join(item.get("buckets",[])) or "provider"
            if item.get("reason_code")=="DEFERRED_VAULT":
                notices.append(f"<p class=muted>{e(target)}: DEFERRED_VAULT · Waiting for Vault unlock; not executed. Earliest retry {e(stamp(item['retry_at']))}; last valid collection {e(stamp(row.get('last_valid_ts')))}.</p>")
            else:
                notices.append(f"<p class=muted>{e(target)}: Waiting for cloud quota ({e(buckets)}); not executed. Earliest retry {e(stamp(item['retry_at']))}; last valid collection {e(stamp(row.get('last_valid_ts')))}.</p>")
        errors=(getattr(self.manager,"monitor_schedule_status",None) or {}).get("errors",{})
        if name in errors:
            notices.append(f"<p class=muted>Collector diagnostic: {e(errors[name]['message'])}</p>")
        notice_html="".join(notices)
        items = [x for x in self.manager.channels.list(name) if x["sensor_type"] in LABELS]
        if not items:
            return notice_html
        items.sort(key=lambda x: x["observed_at"], reverse=True)
        active = [x for x in items if self.manager.channels.presentation(x).get("availability") != "paused"]
        items = active if compact else active + [x for x in items if x not in active]
        shown = items[: 4 if compact else 30]
        blocks = []
        for item in shown:
            view = self.manager.channels.presentation(item)
            primary = view["primary_result"]
            value = primary["value"]
            header = LABELS[item["sensor_type"]] + " · " + item["resource"]
            history = self.manager.channels.history(item["id"], limit=120)
            content = (
                f"<p>{e(primary['label'])}: {e(value if value is not None else '—')} {e(primary.get('unit', ''))} "
                f"· {e(view.get('availability', 'unknown'))} · health {e(view['status'])}</p>"
                f"<p class=muted>Last checked {e(stamp(item['observed_at']))} · {e(item['observer'])}</p>"
                f"<p>{e(item['message'])}</p>"
                + charts(item, history)
                + f'<a href="/sensor-channels?id={e(item["id"])}">Channels, limits and history</a>'
            )
            if compact:
                blocks.append(f'<div class="channel-chart"><h3>{e(header)}</h3>{content}</div>')
            else:
                blocks.append(
                    f'<details data-channel-id="{e(item["id"])}"><summary>{e(header)} · {e(view["status"])}</summary>{content}</details>'
                )
        if not shown:
            return notice_html
        content = (
            "".join(blocks) if not compact else '<div class="channel-trends">' + "".join(blocks) + "</div>"
        )
        return (
            "<h3>Service monitoring trends</h3><p class=muted>Saved checks; no devices are contacted by this page.</p>"
            + notice_html + content
            + (f"<p>Showing {len(shown)} of {len(items)} services.</p>" if len(shown) < len(items) else "")
        )

    def _services_panel(self, name, compact=False):
        content = self._service_fragment_content(name, compact)
        if not content:
            return ""
        address = "/service-channel-fragment?" + urllib.parse.urlencode(
            {"name": name, "compact": int(compact)}
        )
        return STYLE + f'<div class=panel data-channel-live="{e(address)}">{content}</div>' + REFRESH

    def _services_fragment(self, query, sess):
        name = field(query, "name")
        if not self.manager.inv.get(name):
            return self._send("Device not found", 404, "text/plain")
        return self._send(
            self._service_fragment_content(name, field(query, "compact") == "1"),
            headers=[("Cache-Control", "no-store")],
        )

    def _interface_content(self,device,selected):
        row=next((r for r in self.manager.inv.get_interfaces(device) if r["ifindex"]==selected),None)
        item=self.manager.channels.for_device(device,"interface.status",selected)
        if not item:
            return "<p>No Channel results for this interface yet. Run a successful SNMP poll.</p>"
        view=self.manager.channels.presentation(item)
        primary = view["primary_result"]
        value = primary["value"]
        return (f"<h3>{e((row or {}).get('descr') or selected)} · {e(view['status'])}</h3>"
            f"<p>Primary · {e(primary['label'])}: {e(value if value is not None else '—')} {e(primary['unit'])}</p>"
            f"<p>Last observation {e(stamp(item['observed_at']))} · {e(view.get('availability','unknown'))}</p>"
            f"<p>{e(item['message'])}</p>"
            + (f"<p>{e(view['freshness_reason'])}</p>" if view.get("freshness_reason") else "")
            + interface_policy_evidence(item, view)
            + charts(item,self.manager.channels.history(item["id"],limit=120))
            + f'<a href="/sensor-channels?id={e(item["id"])}">Channels, limits and history</a>')

    def _interface_channel_panel(self,device):
        if not hasattr(self.manager,"interface_channels"):
            return ""
        rows=self.manager.inv.get_interfaces(device)
        if not rows or not any(r.get("counter_state") for r in rows):
            return ""
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        selected=field(query,"interface",str(rows[0]["ifindex"]))
        options=rows
        match=next((r for r in rows if r["ifindex"]==selected),None)
        if match and match not in options:
            options=options+[match]
        opts="".join(f'<option value="{e(r["ifindex"])}"{" selected" if r["ifindex"]==selected else ""}>'
            f'{e(r["descr"] or r["ifindex"])}</option>' for r in options)
        path=urllib.parse.urlsplit(self.path).path
        target="name" if path=="/device" else "device"
        action=path+"#tab-snmp" if path=="/device" else path
        refresh="/interface-channel-fragment?"+urllib.parse.urlencode({"device":device,"interface":selected})
        return (STYLE+'<div class=panel><h2>Interface monitoring</h2>'
            +f'<form method=get action="{e(action)}"><input type=hidden name="{target}" value="{e(device)}">'
            +'<label>Interface</label><select name=interface>'+opts+'</select><button>Show interface</button></form>'
            +f'<div data-channel-live="{e(refresh)}">'+self._interface_content(device,selected)+'</div></div>'+REFRESH)

    def _interface_fragment(self,query,sess):
        device=field(query,"device")
        if not self.manager.inv.get(device):
            return self._send("Device not found",404,"text/plain")
        return self._send(self._interface_content(device,field(query,"interface")),
            headers=[("Cache-Control","no-store")])

    def _channels_page(self, query, sess, error="", status=200):
        item = self.manager.channels.get(field(query, "id"))
        if not item:
            return self._send("Sensor not found", 404, "text/plain")
        if field(query, "view") == "availability":
            return self._availability_page(query, sess, item)
        if field(query, "view") == "cadence":
            return self._cadence_page(query, sess, item)
        history = self.manager.channels.history(item["id"])
        back_tab="snmp" if item["sensor_type"]=="interface.status" or str(item.get("source_key") or "").startswith("snmp:") else "monitoring"
        back_query={"name":item["device"]}
        if item["sensor_type"]=="interface.status":
            back_query["interface"]=item["resource"]
        presentation = self.manager.channels.presentation(item)
        state = presentation.get("availability", item["status"])
        primary = presentation["primary_result"]
        body = (
            STYLE
            + f'<p><a href="/device?{e(urllib.parse.urlencode(back_query))}#tab-{back_tab}">Back to device</a></p>'
        )
        if error:
            body += f"<p class=err>{e(error)}</p>"
        note = (
            "Down at this check is a single observation, not an uptime percentage."
            if item["sensor_type"] == "network.ping"
            else "Channel history starts with new checks. Earlier scalar results remain available on the device monitoring pages."
        )
        body += (
            f"<div class=panel><h2>{e(item['device'])} · {e(item['sensor_type'])}</h2>"
            f"<p>Current availability: {e(state)} · last checked {e(stamp(item['observed_at']))}</p>"
            f"<p>Primary · {e(primary['label'])}: {e(primary['value'] if primary['value'] is not None else '—')} {e(primary['unit'])}</p>"
            + (f"<p>{e(presentation['freshness_reason'])}</p>" if presentation.get("freshness_reason") else "")
            +
            "<p>Detail: 7 days · daily summaries: days 8–30. Missing periods are not filled. "
            + e(note)
            + "</p>"
            + charts(item, history)
            + charts(item, history, daily=True)
            + "</div>"
        )
        from .service_cadence import KINDS
        if item['sensor_type'] in KINDS and sess['role']=='admin' and enabled(self.manager,'policy_inheritance'):
            body += '<p><a class="btn" href="/sensor-channels?'+e(urllib.parse.urlencode({'id':item['id'],'view':'cadence'}))+'">Service cadence policy</a></p>'
        from .availability_reports import SUPPORTED
        if item["sensor_type"] in SUPPORTED and enabled(self.manager, "availability_reports"):
            body += '<p><a class="btn" href="/sensor-channels?'+e(urllib.parse.urlencode({"id":item["id"],"view":"availability"}))+'">Availability and coverage</a></p>'
        if item['sensor_type'] in SUPPORTED or item['sensor_type']=='interface.status' or item['sensor_type'].startswith(('vendor.','snmp.host.')):
            from .workspaces import enabled as workspace_enabled
            if workspace_enabled(self.manager.settings,'alerts'):
                body+='<p><a href="/notification-pause?'+e(urllib.parse.urlencode({'scope':'sensor','target':item['id']}))+'">Notification-only pause / Stop-check</a></p>'
        if item["sensor_type"] == "interface.status":
            body += '<div class=panel>' + interface_policy_evidence(item, presentation) + "</div>"
        evaluation = item["evaluation"]
        rows = []
        for c in item["channels"]:
            key = c["id"]
            pending = evaluation.get("pending", {}).get(key)
            note = (
                f"Waiting for {pending['status']}: {pending['observed_seconds']:g} / {pending['required_seconds']:g}s observed"
                if pending
                else "Recovery margin not yet reached"
                if evaluation.get("candidates", {}).get(key) != evaluation.get("raw_states", {}).get(key)
                else ""
            )
            rows.append(
                f"<tr><td>{e(c['label'])}</td><td>{e(item['values'].get(key))} {e(c.get('unit', ''))}</td>"
                f"<td>{e(evaluation.get('raw_states', {}).get(key, '—'))}</td>"
                f"<td>{e(evaluation.get('states', {}).get(key, '—'))}</td><td>{e(note)}</td></tr>"
            )
        body += (
            '<div class=panel><h2>Channels · last saved values</h2><div style="overflow:auto"><table>'
            "<tr><th>Channel</th><th>Value</th><th>Observed condition</th><th>Confirmed health</th><th>Confirmation</th></tr>"
            + "".join(rows)
            + "</table></div></div>"
        )
        if can(sess["role"], "manage_devices"):
            opts = "".join(
                f'<option value="{e(c["id"])}"{" selected" if c["id"] == item["primary_channel"] else ""}>{e(c["label"])}</option>'
                for c in item["channels"]
            )
            limits = []
            timing = []
            for c in item["channels"]:
                key = c["id"]
                rules = item["limits"].get(key, {})
                cells = []
                for setting in ("trigger_seconds", "recovery_seconds", "hysteresis"):
                    valid = c["type"] == "number" or setting != "hysteresis"
                    cells.append(
                        "<td><input type=number step=any min=0 "
                        + ("max=86400 " if setting != "hysteresis" else "")
                        + f'name="{e(key + "." + setting)}" value="{e(rules.get(setting, ""))}" '
                        + f'aria-label="{e(c["label"] + " " + setting)}"'
                        + (">" if valid else " disabled>")
                    )
                timing.append(f"<tr><td>{e(c['label'])}</td>{''.join(cells)}</tr>")
                if c["type"] != "number":
                    continue
                cells = []
                for key in ("warning_below", "warning_above", "critical_below", "critical_above"):
                    cells.append(
                        f'<td><input type=number step=any name="{e(c["id"])}.{key}" value="{e(item["limits"].get(c["id"], {}).get(key, ""))}" aria-label="{e(c["label"] + " " + key)}"></td>'
                    )
                limits.append(f"<tr><td>{e(c['label'])}</td>{''.join(cells)}</tr>")
            help_text = (
                "No replies is a Critical reachability condition; each channel uses its own confirmation time. Packet loss limits can also trigger an alert."
                if item["sensor_type"] == "network.ping"
                else "Existing profile health rules and alert rules remain active. Channel limits add conditions; they do not silently remove those rules."
            )
            body += (
                "<div class=panel><h2>Channel settings</h2><p>Applies on the next check. Upper limits trigger above the value; "
                "lower limits trigger below it. Blank means no numeric limit. "
                + e(help_text)
                + "</p>"
                + f'<form method=post action="/channel-policy">{self._csrf_field()}'
                f'<input type=hidden name=id value="{e(item["id"])}"><input type=hidden name=revision value="{e(item["revision"])}">'
                f"<label>Primary channel</label><select name=primary>{opts}</select>"
                + (('<label><input type="checkbox" name="link_alert" value="1"'
                    + (' checked' if 'oper' in item['limits'] else '')
                    + '> Enable operational link-state alerts for this interface</label>'
                    '<p>Unselected ports retain link evidence without opening link-state alerts. '
                    'New interfaces collect rate and counter measurements without thresholds. Existing saved thresholds are retained; set numeric limits below to select utilization, errors or discards independently. Wire traps request a poll; '
                    'the confirmed poll condition owns the alert.</p>')
                   if item['sensor_type'] == 'interface.status' else '')
                + '<details><summary>Warning and critical limits</summary><div style="overflow:auto"><table class=channel-limits>'
                "<tr><th>Channel</th><th>Warn below</th><th>Warn above</th><th>Critical below</th><th>Critical above</th></tr>"
                + "".join(limits)
                + "</table></div></details>"
                + "<details><summary>Confirm alerts and recovery</summary><p>Times are seconds; blank or 0 applies immediately. "
                "A positive time needs at least two matching saved checks. Unknown or a long gap restarts the wait. "
                "Recovery margin uses the channel unit: with an upper limit of 100 and margin 10, recovery requires 90 or lower. "
                "For a lower limit of 20 and margin 5, recovery requires 25 or higher. "
                "The first healthy result also waits when a recovery time is set. Each channel is confirmed independently.</p>"
                '<div style="overflow:auto"><table class=channel-limits><tr><th>Channel</th><th>Confirm issue (s)</th>'
                "<th>Confirm recovery (s)</th><th>Recovery margin</th></tr>"
                + "".join(timing)
                + "</table></div></details><button>Save channel settings</button></form></div>"
            )
        rows = "".join(
            f"<tr><td>{e(stamp(s['observed_at']))}</td><td>{e(s['status'])}</td><td>{e(json.dumps(s['values']))}</td>"
            f"<td>{e(s.get('unknown_reason') or '—')}</td></tr>"
            for s in reversed(history["samples"][-20:])
        )
        body += f"<details class=panel><summary>Latest 20 saved checks</summary><table><tr><th>Checked</th><th>Health</th><th>Values</th><th>Unknown reason</th></tr>{rows}</table></details>"
        return self._send(self._page("Sensor channels", body, sess), status)

    def _cadence_page(self, query, sess, item, approved=None, error='', status=200):
        from . import service_cadence as cadence
        import secrets
        if sess['role']!='admin' or not enabled(self.manager,'policy_inheritance'):
            return self._send("Not permitted",403,"text/plain")
        try:
            current=cadence.preview(self.manager,item['id'],None)
            effective=cadence.effective_target(self.manager,item['device'],current['kind'],item['resource'])
        except ValueError as exc:
            return self._send(self._page('Service cadence',f'<p class=err>{e(exc)}</p>',sess),409)
        back='/sensor-channels?'+urllib.parse.urlencode({'id':item['id']})
        body=f'<p><a href="{e(back)}">Back to Sensor</a></p><div class=panel><h2>Service cadence policy</h2><p>{e(item["device"])} · {e(item["resource"])}</p><p>Effective: {e(effective["seconds"])} seconds · {e(effective["source"])}. Global off takes precedence; TLS follows its existing HTTP job.</p>'
        if error:
            body+=f'<p class=err>{e(error)}</p>'
        stored=current['previous']['interval_seconds'] if current['previous'] else ''
        body+=f'<form method=post action="/service-cadence">{self._csrf_field()}<input type=hidden name=id value="{e(item["id"])}"><label>Seconds (10–86400; blank inherits)</label><input type=number name=seconds min=10 max=86400 value="{e(stored)}"><button name=action value=preview>Preview cadence change</button></form>'
        if approved is not None:
            token=secrets.token_urlsafe(24)
            sess['service_cadence_preview']={'token':token,'created':time.time(),'approved':approved}
            body+=f'<h3>Confirm exact reviewed target</h3><p>Requested override: {e(approved["seconds"] if approved["seconds"] is not None else "inherit")} · inherited {e(approved["inherited"]["seconds"])} seconds. No additional target is created.</p><form method=post action="/service-cadence">{self._csrf_field()}<input type=hidden name=id value="{e(item["id"])}"><input type=hidden name=token value="{e(token)}"><button name=action value=apply>Apply reviewed cadence</button></form>'
        return self._send(self._page('Service cadence',body+'</div>',sess),status)

    def _cadence_action(self, form, sess):
        from . import service_cadence as cadence
        import secrets
        if sess['role']!='admin' or not enabled(self.manager,'policy_inheritance'):
            return self._send("Not permitted",403,"text/plain")
        ident=field(form,'id');item=self.manager.channels.get(ident)
        if not item:
            return self._send('Sensor not found',404,'text/plain')
        try:
            action=field(form,'action')
            if action=='preview':
                raw=field(form,'seconds').strip()
                return self._cadence_page({},sess,item,approved=cadence.preview(self.manager,ident,int(raw) if raw else None))
            if action!='apply':
                raise ValueError('Unknown cadence action.')
            pending=sess.pop('service_cadence_preview',None)
            if (not pending or pending['approved']['id']!=ident or not 0<=time.time()-pending['created']<=600
                    or not secrets.compare_digest(pending['token'],field(form,'token'))):
                raise ValueError('Preview cadence again before applying.')
            cadence.apply(self.manager,pending['approved'],sess['username'])
        except ValueError as exc:
            return self._cadence_page({},sess,item,error=str(exc),status=409)
        return self._redirect('/sensor-channels?'+urllib.parse.urlencode({'id':ident,'view':'cadence'}))

    def _notification_pause_page(self, query, sess, error='', status=200):
        from . import notification_pauses as pauses
        import secrets
        scope,target=field(query,'scope'),field(query,'target')
        from .workspaces import enabled as workspace_enabled
        if not workspace_enabled(self.manager.settings,'alerts'):
            return self._send('Alerts workspace is off.',403,'text/plain')
        if scope not in ('sensor','device','group','site') or not target or len(target)>255:
            return self._send('Invalid scope.',400,'text/plain')
        body='<div class=panel><h2>Pause / resume · '+e(scope)+' '+e(target)+'</h2><p>Checks, alert lifecycle and SLA continue. Only delivery of reviewed, existing supported typed Sensor alerts is held (Ping, Service, Interface status, and typed SNMP host/vendor). Site scope uses current pairing and membership evidence. No future members, legacy scalar aliases or non-Sensor alerts are included. Inventory or bound acquisition identity changes invalidate affected holds. A scheduled hold is not proof of actual SMTP deferral.</p>'
        if error:
            body+='<p class=err>'+e(error)+'</p>'
        if scope == 'device' and can(sess.get('role'), 'view'):
            try:
                body += recorded_device_maintenance(self.manager.alert_lifecycle.maintenance(False), target, time.time())
            except Exception:
                # An unavailable supplemental view must not replace existing pause evidence.
                body += ('<h3>Recorded maintenance</h3><p>Maintenance evidence unavailable. '
                         'No conclusion about maintenance can be drawn. '
                         '<a href="/alerts?view=maintenance">Open Maintenance list</a></p>')
        try:
            approved=pauses.preview(self.manager,scope,target)
            body+='<h3>Exact current eligible members</h3><table><tr><th>Sensor UUID</th><th>Alert identity</th></tr>'+''.join('<tr><td>'+e(m['id'])+'</td><td>'+e(m['key'])+'</td></tr>' for m in approved['members'])+'</table>'
            if sess['role']=='admin':
                token=secrets.token_urlsafe(24);sess['notification_pause_preview']={'token':token,'approved':approved,'created':time.time()}
                body+=f'<form method=post action="/notification-pause">{self._csrf_field()}<input type=hidden name=scope value="{e(scope)}"><input type=hidden name=target value="{e(target)}"><input type=hidden name=token value="{e(token)}"><label>Reason</label><input name=reason maxlength=500 required><label>Quick duration</label><select name=minutes><option value=5>5 minutes</option><option value=60>60 minutes</option><option value=1440>24 hours</option></select><button name=action value=pause>Pause reviewed notifications</button></form>'
        except ValueError as exc:
            body+='<p class=err>'+e(exc)+'</p>'
        body+='<h3>Recorded pause timeline (active batches first, up to 100)</h3><table><tr><th>Start</th><th>Scheduled end</th><th>Cancellation</th><th>Actor / reason</th><th>Members</th><th>Action</th></tr>'
        history=pauses.history(self.manager,scope,target)
        for r in history[:100]:
            action=''
            if sess['role']=='admin' and r['cancelled_ts'] is None and r['end_ts']>time.time():
                action=f'<form method=post action="/notification-pause">{self._csrf_field()}<input type=hidden name=scope value="{e(scope)}"><input type=hidden name=target value="{e(target)}"><input type=hidden name=batch value="{e(r["batch"])}"><button name=action value=resume>Resume batch</button></form>'
            body+=f'<tr><td>{e(stamp(r["start_ts"]))}</td><td>{e(stamp(r["end_ts"]))}</td><td>{e(stamp(r["cancelled_ts"]) if r["cancelled_ts"] else "—")} {e(r["cancelled_by"])}</td><td>{e(r["actor"])} · {e(r["reason"])}</td><td>{e(r["members"])}</td><td>{action}</td></tr>'
        body+='</table>'
        if len(history)>100:
            body+='<p>More recorded batches exist; only the first 100 are shown.</p>'
        if sess['role']=='admin':
            body+=f'<form method=post action="/notification-pause">{self._csrf_field()}<input type=hidden name=scope value="{e(scope)}"><input type=hidden name=target value="{e(target)}"><label>Batch UUID (from audit)</label><input name=batch maxlength=32 required><button name=action value=resume>Resume exact batch</button></form>'
        if scope in ('device','sensor','group'):
            from . import stop_checks
            body+='<h3>Central monitoring Stop-check</h3><p>Local SQLite admission hold: affected existing checks must finish before activation. Covered Ping/Service jobs and the shared SNMP poll are refused; no remote or cross-process guarantee. SNMP System/Interface/Vendor and derived topology collection share a bundle; individual SNMP Sensor stops are not offered. A hold is not proven SLA exclusion. A replacement host or new device incarnation does not inherit the hold; Device scope remains device-wide. Sensor/Group scope holds only reviewed saved acquisition keys and inventory bindings; HTTP/TLS share one job. The all-Service manual check is refused if any covered job is held.</p>'
            try:
                reviewed=stop_checks.preview(self.manager,target) if scope=='device' else stop_checks.scoped_preview(self.manager,scope,target)
                body+=f'<p>{len(reviewed["jobs"])} current saved monitoring job(s); HTTP/TLS and SNMP bundles are indivisible acquisitions. Review the affected jobs below.</p>'
                body+='<ul>'+''.join('<li>'+e(j.get('device',target))+' · '+e(j['kind'])+' · '+e(j['target'])+'</li>' for j in reviewed['jobs'])+'</ul>'
                if sess['role']=='admin':
                    token=secrets.token_urlsafe(24)
                    sess['stop_check_preview']={'token':token,'approved':reviewed,'created':time.time()}
                    body+=f'<form method=post action="/notification-pause">{self._csrf_field()}<input type=hidden name=scope value="{e(scope)}"><input type=hidden name=target value="{e(target)}"><input type=hidden name=token value="{e(token)}"><label>Reason</label><input name=reason maxlength=500 required><label>Quick duration</label><select name=minutes><option value=5>5 minutes</option><option value=60>60 minutes</option><option value=1440>24 hours</option></select><button name=action value=stop>Stop reviewed {e(scope)} checks</button></form>'
            except ValueError as exc:
                body+='<p>'+e(exc)+'</p>'
            records=stop_checks.history(self.manager,target) if scope=='device' else stop_checks.scoped_history(self.manager,scope,target)
            body+='<h4>Recorded Stop-check timeline (scheduled, not proven continuous)</h4><table><tr><th>Batch</th><th>Start</th><th>Scheduled end</th><th>Cancellation</th><th>Actor / reason</th><th>Action</th></tr>'
            for r in records[:100]:
                action=''
                if sess['role']=='admin' and r['cancelled_ts'] is None and r['end_ts']>time.time():
                    action=f'<form method=post action="/notification-pause">{self._csrf_field()}<input type=hidden name=scope value="{e(scope)}"><input type=hidden name=target value="{e(target)}"><input type=hidden name=batch value="{e(r["batch"])}"><button name=action value=stop_resume>Resume checks</button></form>'
                body+=f'<tr><td>{e(r["batch"])}</td><td>{e(stamp(r["start_ts"]))}</td><td>{e(stamp(r["end_ts"]))}</td><td>{e(stamp(r["cancelled_ts"]) if r["cancelled_ts"] else "—")} {e(r["cancelled_by"])}</td><td>{e(r["actor"])} · {e(r["reason"])}</td><td>{action}</td></tr>'
            body+='</table>'
            if len(records)>100:
                body+='<p>More records exist; only the first 100 are shown.</p>'
        return self._send(self._page('Notification-only pause',body+'</div>',sess),status,headers=[('Cache-Control','no-store')])

    def _notification_pause_action(self, form, sess):
        from . import notification_pauses as pauses
        from .workspaces import enabled as workspace_enabled
        import secrets
        if sess['role']!='admin' or not workspace_enabled(self.manager.settings,'alerts'):
            return self._send('Not permitted.',403,'text/plain')
        scope,target=field(form,'scope'),field(form,'target')
        try:
            if field(form,'action')=='pause':
                pending=sess.pop('notification_pause_preview',None)
                if not pending or not 0<=time.time()-pending['created']<=600 or not secrets.compare_digest(pending['token'],field(form,'token')) or (pending['approved']['scope'],pending['approved']['target'])!=(scope,target):
                    raise ValueError('Review exact members again.')
                pauses.pause(self.manager,pending['approved'],int(field(form,'minutes')),field(form,'reason'),sess['username'])
            elif field(form,'action')=='resume':
                batch=field(form,'batch')
                pauses.resume(self.manager,batch,sess['username'],scope=scope,target=target)
            elif field(form,'action')=='stop':
                from . import stop_checks
                pending=sess.pop('stop_check_preview',None)
                if (not pending or not 0<=time.time()-pending['created']<=600 or
                        not secrets.compare_digest(pending['token'],field(form,'token'))):
                    raise ValueError('Review the Stop-check scope again.')
                approved=pending['approved']
                if scope=='device' and approved.get('device')==target:
                    stop_checks.pause(self.manager,approved,int(field(form,'minutes')),field(form,'reason'),sess['username'])
                elif scope in ('sensor','group') and (approved.get('scope'),approved.get('target'))==(scope,target):
                    stop_checks.scoped_pause(self.manager,approved,int(field(form,'minutes')),field(form,'reason'),sess['username'])
                else:
                    raise ValueError('Review the exact Stop-check scope again.')
            elif field(form,'action')=='stop_resume':
                from . import stop_checks
                if scope=='device':
                    stop_checks.resume(self.manager,target,field(form,'batch'),sess['username'])
                elif scope in ('sensor','group'):
                    stop_checks.scoped_resume(self.manager,scope,target,field(form,'batch'),sess['username'])
                else:
                    raise ValueError('Choose the exact scope.')
            else:
                raise ValueError('Unknown pause action.')
        except ValueError as exc:
            return self._notification_pause_page(form,sess,error=str(exc),status=409)
        return self._redirect('/notification-pause?'+urllib.parse.urlencode({'scope':scope,'target':target}))

    def _availability_page(self, query, sess, item):
        from .availability_reports import report
        from . import availability_daily as daily
        from datetime import datetime, timezone, timedelta
        if not enabled(self.manager, "availability_reports"):
            return self._send(self._page("Availability", "<p>Availability reports are off.</p>", sess),403)
        now=time.time()
        def utc(ts):
            return datetime.fromtimestamp(ts,UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
        def pct(value):
            return "Unknown" if value is None else f"{value:.2f}%"
        def secs(value):
            return f"{value:.3f} s"
        back='/sensor-channels?'+urllib.parse.urlencode({'id':item['id']})
        body=f'<p><a href="{e(back)}">Back to Sensor</a></p><div class=panel><h2>{e(item["device"])} · Availability and coverage</h2>'
        body+=f'<form method=get action="/sensor-channels"><input type=hidden name=id value="{e(item["id"])}"><input type=hidden name=view value=availability><label>Lookback hours (1–168)</label><input type=number name=hours min=1 max=168 value="{e(field(query,"hours","24"))}"><p>Or choose both fixed UTC bounds (ignores lookback).</p><label>Start (UTC)</label><input type=datetime-local name=start value="{e(field(query,"start"))}"><label>End (UTC)</label><input type=datetime-local name=end value="{e(field(query,"end"))}"><button>Report</button></form>'
        body+=f'<form method=get action="/sensor-channels"><input type=hidden name=id value="{e(item["id"])}"><input type=hidden name=view value=availability><label>Daily report (UTC+8 calendar days including today)</label><input type=number name=days min=1 max=30 value="{e(field(query,"days","30"))}"><button>Daily report</button></form>'
        policy=daily.saved_target(self.manager,item['id'])
        if sess['role']=='admin':
            body+=f'<form method=post action="/availability-target">{self._csrf_field()}<input type=hidden name=id value="{e(item["id"])}"><label>Availability target (%)</label><input type=number name=target min=0.001 max=100 step=any value="{e(policy["target"] if policy else "")}"><label>Minimum coverage (%)</label><input type=number name=coverage min=0.001 max=100 step=any value="{e(policy["minimum_coverage"] if policy else "")}"><button>Save current evaluation targets (both blank clears)</button></form>'
        if policy:
            body+=f'<p>Current Sensor targets: {e(policy["target"])}% availability, {e(policy["minimum_coverage"])}% minimum coverage. Set by {e(policy["actor"])} at {e(utc(policy["updated_at"]))}; not a historical SLA contract.</p>'
        try:
            if field(query,'days'):
                if field(query,'start') or field(query,'end'):
                    raise ValueError('Use either daily or fixed detail bounds.')
                result=daily.report(self.manager,item['id'],int(field(query,'days')),now=now)
                if field(query,'format')=='csv':
                    return self._send(daily.csv_report(result),ctype='text/csv; charset=utf-8',headers=[('Cache-Control','no-store'),('Content-Disposition','attachment; filename="availability-daily.csv"')])
                export='/sensor-channels?'+urllib.parse.urlencode({'id':item['id'],'view':'availability','days':int(field(query,'days')),'format':'csv'})
                body+=f'<p><a class=btn href="{e(export)}">Download daily CSV</a></p>'
                body+='<p>UTC+8 calendar days including today. Frozen daily estimates and retained detail are not added twice; missing days and over-budget days remain Unknown.</p>'
                body+=f'<p>Availability: <strong>{e(pct(result["availability"]))}</strong> · Coverage: <strong>{e(pct(result["coverage"]))}</strong></p>'
                body+='<p>'+e(' · '.join(k+': '+secs(v) for k,v in result['seconds'].items()))+'</p>'
                if result['target']:
                    body+='<p>Current target assessment: <strong>'+e(result['target']['status'])+'</strong></p>'
                body+='<table><tr><th>Day (UTC+8)</th><th>UP (s)</th><th>DOWN (s)</th><th>UNKNOWN (s)</th><th>PAUSED (s)</th><th>Samples</th><th>Evidence</th></tr>'
                for row in result['daily']:
                    date=datetime.fromtimestamp(row['day'],timezone(timedelta(hours=8))).strftime('%Y-%m-%d')
                    body+='<tr><td>'+e(date)+'</td>'+''.join(f'<td>{e(secs(row["seconds"][state]))}</td>' for state in daily.STATES)+f'<td>{e(row["sample_count"] if row["sample_count"] is not None else "Unknown")}</td><td>{e(row["reason"])}</td></tr>'
                body+='</table>'
                observed=result['observed_policy_adjusted']
                body+='<h3>Observed policy-adjusted SLA (separate estimate)</h3><p>Base availability and coverage above are unchanged. Only consecutive matching local scheduler observations qualify; configured holds alone, notification-only, indeterminate master conditions, gaps and restarts do not confer credit. No continuous physical proof or remote/distributed guarantee.</p>'
                if observed is None:
                    body+='<p class=err>Observed policy evidence invalid; adjusted SLA unavailable.</p>'
                else:
                    body+=f'<p>Availability: {e(pct(observed["availability"]))} · Coverage: {e(pct(observed["coverage"]))} · Eligible seconds: {e(secs(observed["eligible_seconds"]))}</p>'
                    body+='<p>'+e(' · '.join(k+': '+secs(v) for k,v in observed['excluded'].items()))+' · Missing base interval days: '+e(observed['missing_base_interval_days'])+'</p>'
                    body+='<p>Observed recovery wait (not SLA exclusion): '+e(' · '.join(k+': '+secs(v) for k,v in observed['recovery_wait_observed'].items()))+'</p>'
                    if observed['daily']:
                        body+='<table><tr><th>Day (UTC+8)</th><th>Stop-check excluded</th><th>Dependency excluded</th><th>Dependency recovery wait observed</th><th>Maintenance recovery wait observed</th></tr>'
                        for d in observed['daily']:
                            body+='<tr><td>'+e(datetime.fromtimestamp(d['day'],timezone(timedelta(hours=8))).strftime('%Y-%m-%d'))+'</td><td>'+e(secs(d['excluded']['STOP_CHECK']))+'</td><td>'+e(secs(d['excluded']['DEPENDENCY']))+'</td><td>'+e(secs(d['recovery_wait_observed']['DEPENDENCY_WAIT']))+'</td><td>'+e(secs(d['recovery_wait_observed']['MAINTENANCE_WAIT']))+'</td></tr>'
                        body+='</table>'
                from .availability_windows import business_report, down_intervals
                opening=field(query,'business_open','09:00'); closing=field(query,'business_close','17:00')
                business=business_report(result,opening,closing)
                body+=f'<h3>Business hours (Monday–Friday, UTC+8)</h3><form method=get action="/sensor-channels"><input type=hidden name=id value="{e(item["id"])}"><input type=hidden name=view value=availability><input type=hidden name=days value="{e(field(query,"days"))}"><label>Open</label><input type=time name=business_open value="{e(opening)}" required><label>Close</label><input type=time name=business_close value="{e(closing)}" required><button>Evaluate business hours</button></form>'
                body+=f'<p>Availability: <strong>{e(pct(business["availability"]))}</strong> · Coverage: <strong>{e(pct(business["coverage"]))}</strong> · Missing interval days: {e(business["missing_interval_days"])}</p>'
                body+='<p>'+e(' · '.join(k+': '+secs(v) for k,v in business['seconds'].items()))+'</p><p>Current report selection only; no holidays or historical contract. Legacy daily totals are not prorated.</p>'
                if policy:
                    verdict=daily.target_result(business['availability'],business['coverage'],policy['target'],policy['minimum_coverage'])
                    body+='<p>Current target assessment for selected hours: '+e(verdict['status'])+'</p>'
                outages=down_intervals(result)
                body+='<h3>Long-period observed Down intervals</h3><p>Contiguous observed Down time, not a proven single incident or exact onset/recovery. Incomplete boundaries; missing interval days: '+e(outages['missing_interval_days'])+'. No reconstruction from legacy totals.</p><table><tr><th>Start</th><th>End</th><th>Duration</th></tr>'
                for row in outages['intervals'][:200]:
                    body+=f'<tr><td>{e(utc(row["start"]))}</td><td>{e(utc(row["end"]))}</td><td>{e(secs(row["seconds"]))}</td></tr>'
                body+='</table>'
                if len(outages['intervals'])>200:
                    body+='<p>Showing first 200 of '+e(len(outages['intervals']))+' intervals.</p>'
                metrics=result['reliability']
                body+='<h3>Period reliability estimates</h3><p>Completed failures: '+e(metrics['completed_failures'])+' · MTTR: '+e(secs(metrics['mttr_seconds']) if metrics['mttr_seconds'] is not None else 'Unknown')+' · Completed operating intervals: '+e(metrics['completed_operating_intervals'])+' · MTBF: '+e(secs(metrics['mtbf_seconds']) if metrics['mtbf_seconds'] is not None else 'Unknown')+'</p>'
                body+='<p>Missing reliability fragment days: '+e(metrics['missing_fragment_days'])+' of '+e(len(result['daily']))+'. Legacy summaries, missing evidence and interrupted chains cannot reconstruct episodes. Only linked fully bracketed detection-to-detection estimates are counted; not exact downtime boundaries.</p>'
                return self._send(self._page('Availability',body+'</div>',sess),headers=[('Cache-Control','no-store')])
            start_text,end_text=field(query,'start'),field(query,'end')
            if start_text or end_text:
                if not start_text or not end_text:
                    raise ValueError('Provide both fixed UTC bounds.')
                start,end=(datetime.strptime(v,'%Y-%m-%dT%H:%M').replace(tzinfo=UTC).timestamp() for v in (start_text,end_text))
            else:
                hours=int(field(query,"hours","24"))
                if not 1<=hours<=168:
                    raise ValueError("Choose 1–168 hours.")
                start,end=now-hours*3600,now
            result=report(self.manager,item['id'],start,end,now=now)
        except ValueError as exc:
            return self._send(self._page("Availability",body+f'<p class=err>{e(exc)}</p></div>',sess),400)
        totals=result['seconds']
        body+=f'<p>{e(utc(result["start"]))} – {e(utc(result["end"]))}</p><p>Central Ping / configured Service only. Time-weighted estimate from linked agreeing observations; no extrapolation after the last check. Legacy, remote, conflicting, changed and unobserved intervals remain Unknown. Paused means explicitly saved maintenance within linked central evidence; uncovered maintenance stays Unknown, not proof that collection stopped.</p>'
        body+='<table><tr><th>State</th><th>Time</th></tr>'+''.join(f'<tr><td>{e(k)}</td><td>{e(secs(v))}</td></tr>' for k,v in totals.items())+'</table>'
        body+=f'<p>Availability: <strong>{e(pct(result["availability"]))}</strong> (Up / observed Up + Down; {e(secs(result["known_seconds"]))} denominator).</p><p>Coverage: <strong>{e(pct(result["coverage"]))}</strong> (observed Up + Down / period minus Paused; {e(secs(result["eligible_seconds"]))} denominator).</p>'
        if policy:
            verdict=daily.target_result(result['availability'],result['coverage'],policy['target'],policy['minimum_coverage'])
            body+='<p>Current target assessment: <strong>'+e(verdict['status'])+'</strong></p>'
        metrics=result['reliability']
        body+='<h3>Detection-based reliability estimates</h3><p>Completed failures: '+e(metrics['completed_failures'])+' · MTTR: '+e(secs(metrics['mttr_seconds']) if metrics['mttr_seconds'] is not None else 'Unknown')+' · Completed operating intervals: '+e(metrics['completed_operating_intervals'])+' · MTBF: '+e(secs(metrics['mtbf_seconds']) if metrics['mtbf_seconds'] is not None else 'Unknown')+'</p><p>Only fully bracketed linked observations, excluding maintenance and discontinuities. MTBF estimates operating time between observed recovery and next detected failure; exact outage boundaries are not asserted.</p>'
        body+='<h3>Observed Down intervals (incomplete boundaries)</h3><p>Every interval is an estimate; exact outage onset/recovery is not asserted. Adjacent Unknown or Paused intervals break an outage.</p><table><tr><th>Start</th><th>End</th><th>Duration</th><th>Boundary</th></tr>'
        outages=result['downtime']
        body+=''.join(f'<tr><td>{e(utc(r["start"]))}</td><td>{e(utc(r["end"]))}</td><td>{e(secs(r["seconds"]))}</td><td>Incomplete{e(" · clipped" if r["start_clipped"] or r["end_clipped"] else "")}</td></tr>' for r in outages[:200])
        body+=('</table><p>Showing first 200 intervals; totals include all retained intervals.</p>' if len(outages)>200 else '</table>')
        excluded=[x for x in result['intervals'] if x['state']=='PAUSED']
        body+='<h3>Excluded maintenance intervals</h3><p>Only evidence-bound, explicitly saved maintenance is excluded; recovery wait is not additional excluded time.</p><table><tr><th>Start</th><th>End</th><th>Duration</th></tr>'
        body+=''.join(f'<tr><td>{e(utc(r["start"]))}</td><td>{e(utc(r["end"]))}</td><td>{e(secs(r["end"]-r["start"]))}</td></tr>' for r in excluded[:200])
        body+='</table>'+('<p>Showing first 200 excluded intervals; totals include all.</p>' if len(excluded)>200 else '')
        return self._send(self._page("Availability",body+'</div>',sess),headers=[("Cache-Control","no-store")])

    def _group_availability_page(self, query, sess):
        from .availability_daily import group_report
        if not enabled(self.manager,'availability_reports'):
            return self._send('Availability reports are off.',403,'text/plain')
        group=field(query,'availability_group')
        try:
            result=group_report(self.manager,group,int(field(query,'days','30')))
        except ValueError as exc:
            return self._send(self._page('Group availability','<p><a href="/groups">Back to Groups</a></p><p class=err>'+e(exc)+'</p>',sess),400)
        def pct(v):
            return 'Unknown' if v is None else f'{v:.2f}%'
        body='<p><a href="/groups">Back to Groups</a></p><div class=panel><h2>'+e(group)+' · Availability overview</h2>'
        body+=f'<form method=get action="/groups"><input type=hidden name=availability_group value="{e(group)}"><label>Calendar days (1–30)</label><input type=number min=1 max=30 name=days value="{result["days"]}"><button>Report</button></form>'
        body+='<p>Current ordinary-group membership; supported enabled central Sensors only. Sensor-seconds, not wall-clock business-service uptime or historical membership. Remote, disabled and no-supported-Sensor members are not represented; unsupported Sensor types are excluded.</p>'
        body+=f'<p>Members: {result["member_count"]} · Represented: {result["represented_devices"]} · Not represented: {result["excluded_members"]}</p>'
        body+=f'<p>Availability: <strong>{e(pct(result["availability"]))}</strong> · Coverage: <strong>{e(pct(result["coverage"]))}</strong></p>'
        body+='<p>'+e(' · '.join(k+': '+f'{v:.3f} sensor-s' for k,v in result['seconds'].items()))+'</p>'
        body+='<table><tr><th>Sensor</th><th>Availability</th><th>Coverage</th><th>Current Sensor target</th></tr>'
        for row in result['sensors']:
            url='/sensor-channels?'+urllib.parse.urlencode({'id':row['id'],'view':'availability','days':result['days']})
            body+=f'<tr><td><a href="{e(url)}">{e(row["device"])} · {e(row["sensor_type"])} · {e(row["resource"])}</a></td><td>{e(pct(row["availability"]))}</td><td>{e(pct(row["coverage"]))}</td><td>{e(row["target"]["status"] if row["target"] else "Not set")}</td></tr>'
        return self._send(self._page('Group availability',body+'</table></div>',sess),headers=[('Cache-Control','no-store')])

    def _availability_target_action(self, form, sess):
        from .availability_daily import save_target
        if sess['role']!='admin' or not enabled(self.manager,'availability_reports'):
            return self._send('Not permitted',403,'text/plain')
        ident=field(form,'id')
        try:
            a,b=field(form,'target').strip(),field(form,'coverage').strip()
            save_target(self.manager,ident,float(a) if a else None,float(b) if b else None,sess['username'])
        except (ValueError,OverflowError) as exc:
            return self._send(self._page('Availability','<p class=err>'+e(exc)+'</p>',sess),400)
        return self._redirect('/sensor-channels?'+urllib.parse.urlencode({'id':ident,'view':'availability','days':30}))

    def _channel_policy(self, form, sess):
        if not can(sess["role"], "manage_devices"):
            return self._send("Not permitted", 403, "text/plain")
        ident = field(form, "id")
        try:
            item = self.manager.channels.get(ident)
            if not item:
                raise ValueError("Sensor not found")
            limits = {}
            for c in item["channels"]:
                rules = {}
                numeric_keys = (
                    ("warning_below", "warning_above", "critical_below", "critical_above", "hysteresis")
                    if c["type"] == "number"
                    else ()
                )
                for key in (*numeric_keys, "trigger_seconds", "recovery_seconds"):
                    raw = field(form, c["id"] + "." + key).strip()
                    if raw:
                        number = float(raw)
                        if not math.isfinite(number):
                            raise ValueError("Limits must be finite numbers")
                        rules[key] = number
                if rules:
                    limits[c["id"]] = rules
            if item["sensor_type"] == "interface.status":
                if field(form, "link_alert") == "1":
                    limits.setdefault("oper", {})
                else:
                    limits.pop("oper", None)
            self.manager.channels.save_policy(
                ident, field(form, "revision"), field(form, "primary"), limits, sess["username"]
            )
        except ValueError as exc:
            return self._channels_page({"id": [ident]}, sess, error=str(exc), status=409)
        return self._redirect("/sensor-channels?" + urllib.parse.urlencode({"id": ident}))
