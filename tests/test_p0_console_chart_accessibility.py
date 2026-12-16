"""Offline presentation checks, no new queries or device activity."""
import copy
import time
from html.parser import HTMLParser

import pytest
from netconfig.web_evidence import _render_telemetry_chart
from test_web_ux import console


class Markup(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def group(unit='%', daily=False):
    series = [{'label': '<CPU>' + 'verylongname' * 20 + str(i),
               'item': {'status': 'OK'}, 'points': [(1700000000., 0.), (1700000060., 1.)]}
              for i in range(15)]
    return {'key':'cpu', 'title':'CPU usage', 'unit':unit, 'series':series,
            'resolution':'daily' if daily else 'raw'}


def test_console_has_keyboard_skip_destination(console):
    for role in ('admin', 'viewer'):
        code, _, body = console.request('GET', '/', token=console.session(role))
        assert code == 200
        tags = Markup(body).tags
        links = [a for t,a in tags if t=='a' and a.get('class')=='skip-content']
        assert len(links)==1 and links[0]['href']=='#main-content'
        main = [(t,a) for t,a in tags if a.get('id')=='main-content']
        assert len(main)==1 and main[0][0]=='main' and main[0][1]['tabindex']=='-1'
        assert tags.index(('a',links[0])) < next(i for i,(t,a) in enumerate(tags) if t=='header')
        if role=='viewer':
            assert 'href="/users"' not in body


@pytest.mark.parametrize('unit,daily', [('%',False),('state',False),('state',True)])
def test_chart_table_contains_only_exact_plotted_series(unit,daily):
    g=group(unit,daily); before=copy.deepcopy(g)
    html=_render_telemetry_chart(g)
    assert g==before
    assert 'class="telemetry-point-data"' in html
    assert 'class="telemetry-point-data"' in html
    details=html.split('<details class="telemetry-point-data">',1)[1].split('</details>',1)[0]
    assert 'class="no-enhance"' in details
    assert details.count('<tr>')==29  # header + 14 visible series x 2 points
    assert '&lt;CPU&gt;' in details and '<CPU>' not in details
    assert ('verylongname'*20+'13') in details
    assert ('verylongname'*20+'14') not in details
    assert html.count('class="telemetry-fill-0 telemetry-point"')==2
    if daily:
        from netconfig.web_history import day_label
        assert day_label(1700000000.) in details and '0 fraction up' in details
        assert 'daily average' in details
    else:
        assert time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(1700000000.)) in details
        assert ('Down' if unit=='state' else '0 %') in details
        assert ('Up' if unit=='state' else '1 %') in details
    assert 'Showing 14 of 15 series' in html


def test_real_saved_chart_table_read_only(console, monkeypatch):
    from test_snmp_channels import setup, save, CPU
    m, _ = setup(console)
    save(m, [(CPU, 40)])
    monkeypatch.setattr('netconfig.manager._snmp.poll_system', lambda *a, **k: pytest.fail('GET must not poll'))
    tables=('sensor_channel_samples','sensor_observations','channel_sensors','sensors')
    def snapshot():
        return {t:[dict(r) for r in m.db.conn.execute('SELECT * FROM '+t)] for t in tables}
    before=snapshot()
    code, _, html=console.request('GET','/snmp?device=fg',token=console.session())
    assert code==200
    assert 'class="telemetry-point-data"' in html
    details=html.split('<details class="telemetry-point-data">',1)[1].split('</details>',1)[0]
    assert '<td>Overall</td>' in details and '<td>40 %</td>' in details
    assert snapshot()==before
