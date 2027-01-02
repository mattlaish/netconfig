"""NOC-08 Compare page: several interfaces' saved traffic on one chart (read-only GET)."""
from datetime import datetime, timedelta, timezone
from html import escape as _e

from .series_compare import MAX_SERIES, WINDOWS, choices, compare, parse_series
from .web_ui import _fmt_bps

_COLORS = ("#2a7de1", "#d9480f", "#2f9e44", "#9c36b5", "#e8590c", "#0c8599")
_W, _H, _PAD_L, _PAD_B, _PAD_T = 860, 300, 70, 28, 10
_ZONE = timezone(timedelta(hours=8))


def _clock(ts, window):
    when = datetime.fromtimestamp(ts, _ZONE)
    return when.strftime("%m-%d %H:%M" if window > 86400 else "%H:%M")


def chart(result):
    grid, series = result["grid"], result["series"]
    peak = max((v for s in series for v in s["values"] if v is not None), default=0.0)
    top = peak * 1.1 or 1.0
    span = max(len(grid) - 1, 1)

    def x(i):
        return _PAD_L + (_W - _PAD_L - 10) * i / span

    def y(v):
        return _PAD_T + (_H - _PAD_T - _PAD_B) * (1 - v / top)
    parts = [f'<svg viewBox="0 0 {_W} {_H}" role="img" aria-label="Compared interface traffic" '
             'style="width:100%;height:auto;max-width:100%">']
    for k in range(5):
        v = top * k / 4
        parts.append(f'<line x1="{_PAD_L}" x2="{_W - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="currentColor" opacity=".12"/>'
                     f'<text x="{_PAD_L - 6}" y="{y(v) + 4:.1f}" font-size="11" text-anchor="end" fill="currentColor">{_e(_fmt_bps(v))}</text>')
    for k in range(5):
        i = round(span * k / 4)
        anchor = "start" if k == 0 else "end" if k == 4 else "middle"
        parts.append(f'<text x="{x(i):.1f}" y="{_H - 8}" font-size="11" text-anchor="{anchor}" fill="currentColor">'
                     f'{_e(_clock(grid[i], result["window"]))}</text>')
    for n, s in enumerate(series):
        color = _COLORS[n % len(_COLORS)]
        run = []
        # A missing bucket ends the line; the next sample starts a new one.
        for i, v in enumerate(s["values"] + [None]):
            if v is not None:
                run.append(f"{x(i):.1f},{y(v):.1f}")
                continue
            if len(run) == 1:
                cx, cy = run[0].split(",")
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="2.5" fill="{color}"/>')
            elif run:
                parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{" ".join(run)}"/>')
            run = []
    parts.append('</svg>')
    return "".join(parts)


def _stat(value):
    return "—" if value is None else _fmt_bps(value)


def page(handler, q, sess):
    m = handler.manager
    window = (q.get("window") or ["24h"])[0]
    picks = list(zip(q.get("s") or [], q.get("d") or [], strict=False))
    options = choices(m)
    rows = []
    for n in range(MAX_SERIES):
        chosen, direction = picks[n] if n < len(picks) else ("", "in")
        opts = '<option value="">—</option>' + "".join(
            f'<option value="{_e(v)}"{" selected" if v == chosen else ""}>{_e(label)}</option>' for v, label in options)
        rows.append(f'<div class="row"><div><label>Series {n + 1}</label><select name=s>{opts}</select></div>'
                    f'<div><label>Direction</label><select name=d>'
                    + "".join(f'<option value="{d}"{" selected" if d == direction else ""}>{label}</option>'
                              for d, label in (("in", "Incoming"), ("out", "Outgoing")))
                    + '</select></div></div>')
    windows = "".join(f'<option value="{k}"{" selected" if k == window else ""}>{k}</option>' for k in WINDOWS)
    form = ('<div class="panel"><h2>Compare interface traffic</h2>'
            '<p class="muted">Up to six interfaces from any devices on one time axis (UTC+8). Values are averages per '
            'interval from saved samples; an interval with no sample is a gap, not zero.</p>'
            '<form method=get action="/compare">' + "".join(rows)
            + f'<div class="row"><div><label>Window</label><select name=window>{windows}</select></div>'
            '<div><button>Compare</button></div></div></form></div>')
    if not any(s for s, _ in picks):
        return handler._send(handler._page("Compare", form, sess))
    try:
        result = compare(m, parse_series(f"{s}|{d}" for s, d in picks if s), window)
    except ValueError as exc:
        return handler._send(handler._page("Compare", form + f'<div class="err">{_e(str(exc))}</div>', sess), 400)
    except Exception:
        return handler._send(handler._page("Compare", form + '<div class="err">Saved history could not be read.</div>', sess), 503)
    legend = "".join(
        f'<tr><td><span style="display:inline-block;width:12px;height:12px;background:{_COLORS[n % len(_COLORS)]}"></span> '
        f'{_e(s["label"])}</td><td>{_stat(s["min"])}</td><td>{_stat(s["avg"])}</td><td>{_stat(s["max"])}</td>'
        f'<td>{_stat(s["last"])}</td><td>{s["coverage"] * 100:.0f}%</td></tr>'
        for n, s in enumerate(result["series"]))
    note = (f'<p class="muted">Source: {_e(", ".join(result["sources"]))}. Interval: {result["bucket"] // 60} min. '
            'Coverage is the share of intervals with at least one sample.</p>')
    body = (form + '<div class="panel">' + chart(result) + note
            + '<table><tr><th>Series</th><th>Min</th><th>Average</th><th>Max</th><th>Latest</th><th>Coverage</th></tr>'
            + legend + '</table></div>')
    return handler._send(handler._page("Compare", body, sess))
