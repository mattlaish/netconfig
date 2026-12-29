"""INV-02 hardware inventory: model, serial, revisions and modules as reported by each device."""
import csv
import io
from html import escape as _e
from urllib.parse import quote as _q

from .hardware_mib import hardware_inventory
from .web_ui import _fmt_ts

SOURCE = "ENTITY-MIB (SNMP)"


def _rows(manager, device):
    return manager.db.conn.execute(
        "SELECT oid, value, ts FROM mib_values WHERE device=? AND oid LIKE ? ORDER BY oid",
        (device, "1.3.6.1.2.1.47.1.1.1.1.%")).fetchall()


def device_inventory(manager, device):
    return hardware_inventory([dict(r) for r in _rows(manager, device)])


def _cell(value):
    return _e(value) if value else '<span class="muted">not reported</span>'


def panel(manager, device):
    if getattr(manager.db, "conn", None) is None:
        return ""        # minimal stores (legacy self-test) have no saved MIB rows
    items = device_inventory(manager, device)
    facts = manager.inv.get_facts(device) or {}
    sysdescr = str(facts.get("sysdescr") or "").strip()
    descr = (f'<p class="muted">sysDescr (as reported, not parsed): <code>{_e(sysdescr[:300])}</code></p>'
             if sysdescr else "")
    if not items:
        return ('<div class="panel"><h2>Hardware inventory</h2>' + descr
                + '<p class="muted">The device has not reported ENTITY-MIB components (model, serial, modules). '
                  'Some devices do not implement ENTITY-MIB; nothing is guessed from sysDescr.</p></div>')
    body = "".join(
        f'<tr><td>{_e(i["class"])}</td><td>{_cell(i["name"] or i["descr"])}</td><td>{_cell(i["model"])}</td>'
        f'<td>{_cell(i["serial"])}</td><td>{_e(" / ".join(x for x in (i["hw_rev"], i["fw_rev"], i["sw_rev"]) if x) or "—")}</td>'
        f'<td class="muted">{_fmt_ts(i["observed_at"]) if i["observed_at"] else "—"}</td></tr>'
        for i in items)
    return ('<div class="panel"><h2>Hardware inventory</h2>' + descr
            + f'<p class="muted">Source: {SOURCE}, from the last vendor/hardware poll. Empty fields were not reported '
              'by the device and are not guessed.</p>'
            '<table><tr><th>Class</th><th>Name</th><th>Model</th><th>Serial</th><th>HW / FW / SW revision</th>'
            '<th>Observed</th></tr>' + body + '</table></div>')


FIELDS = ("device", "host", "class", "index", "name", "description", "model", "serial",
          "hardware_rev", "firmware_rev", "software_rev", "sysdescr", "source", "observed_utc")


def export_rows(manager):
    import datetime as dt
    for dev in manager.inv.all():
        if not dev.get("snmp_version"):
            continue
        facts = manager.inv.get_facts(dev["name"]) or {}
        for i in device_inventory(manager, dev["name"]):
            seen = (dt.datetime.fromtimestamp(i["observed_at"], dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    if i["observed_at"] else "")
            yield {"device": dev["name"], "host": dev["host"], "class": i["class"], "index": i["index"],
                   "name": i["name"], "description": i["descr"], "model": i["model"], "serial": i["serial"],
                   "hardware_rev": i["hw_rev"], "firmware_rev": i["fw_rev"], "software_rev": i["sw_rev"],
                   "sysdescr": str(facts.get("sysdescr") or "")[:300], "source": SOURCE, "observed_utc": seen}


def _csv_safe(value):
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def page(handler, query, sess):
    rows = list(export_rows(handler.manager))
    if (query.get("format") or [""])[0] == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _csv_safe(v) for k, v in row.items()})
        return handler._send(buf.getvalue(), 200, "text/csv; charset=utf-8",
                             headers=[("Content-Disposition", 'attachment; filename="netconfig-hardware-inventory.csv"'),
                                      ("Cache-Control", "no-store")])
    chassis = [r for r in rows if r["class"] in ("chassis", "stack")]
    body = "".join(
        f'<tr><td><a href="/device?name={_q(r["device"], safe="")}">{_e(r["device"])}</a></td><td>{_e(r["class"])}</td>'
        f'<td>{_cell(r["model"])}</td><td>{_cell(r["serial"])}</td><td>{_cell(r["software_rev"])}</td>'
        f'<td class="muted">{_e(r["observed_utc"] or "—")}</td></tr>' for r in chassis)
    snmp = sum(1 for d in handler.manager.inv.all() if d.get("snmp_version"))
    reported = len({r["device"] for r in rows})
    inner = ('<div class="panel"><h2>Hardware inventory</h2>'
             f'<p>{reported} of {snmp} SNMP devices reported ENTITY-MIB components · {len(rows)} components.</p>'
             '<p><a class="btn ghost" href="/hardware-inventory?format=csv">Export CSV</a> '
             '<span class="muted">All components (chassis, modules, power supplies, fans, stack members) with '
             'source and observation time.</span></p>'
             '<p class="muted">Model, serial and revisions are exactly what each device reports in ENTITY-MIB. '
             'Devices that do not implement it are not listed, and nothing is guessed from sysDescr.</p></div>'
             '<div class="panel"><div class="table-wrap"><table><tr><th>Device</th><th>Unit</th><th>Model</th>'
             '<th>Serial</th><th>Software</th><th>Observed (UTC)</th></tr>'
             + (body or '<tr><td colspan=6 class=muted>No chassis reported yet. Run an SNMP poll.</td></tr>')
             + '</table></div></div>')
    return handler._send(handler._page("Hardware inventory", inner, sess))
