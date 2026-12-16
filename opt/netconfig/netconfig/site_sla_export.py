"""Read-only Site SLA report export; no new calculation or retention authority."""
import csv
import io
from datetime import datetime, timezone
from html import escape

MAX_ROWS = 12000
MAX_BYTES = 4 * 1024 * 1024
FORMATS = ('csv', 'html', 'pdf')


def content_type(fmt):
    if fmt not in FORMATS:
        raise ValueError('Choose CSV, HTML or PDF.')
    return 'application/pdf' if fmt == 'pdf' else 'text/'+fmt+'; charset=utf-8'

COLUMNS = (
    'row_type','site','revision','scope','service_id','label','start_utc','end_utc','unit',
    'up_seconds','down_seconds','unknown_seconds','paused_seconds','availability_pct','coverage_pct',
    'availability_target_pct','minimum_coverage_pct','target_status','observed_down_count',
    'down_list_truncated','interval_seconds','incomplete','start_clipped','end_clipped','contract_time_coverage_pct',
    'retention_clipped',
)


def _utc(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat() if value is not None else ''


def rows(site, report, revision=None):
    """Use the existing bounded result exactly; never infer a missing interval."""
    output = []
    def emit(kind, scope, start, end, *, rev='', label='', service_id='', unit='', **fields):
        if len(output)>=MAX_ROWS:
            raise ValueError('Export row budget exceeded; choose a smaller report period.')
        output.append(dict(row_type=kind, site=site, revision=rev, scope=scope,
                           label=label, service_id=service_id, start_utc=_utc(start),
                           end_utc=_utc(end), unit=unit, **fields))

    def metrics(scope, result, start, end, *, rev='', label='', service_id='', unit='s'):
        policy = result.get('target') or {}
        emit('metrics', scope, start, end, rev=rev, label=label, service_id=service_id,
             unit=unit, **{state.lower()+'_seconds':result['seconds'][state]
                          for state in ('UP','DOWN','UNKNOWN','PAUSED')},
             availability_pct=result['availability'], coverage_pct=result['coverage'],
             availability_target_pct=policy.get('availability_target'),
             minimum_coverage_pct=policy.get('minimum_coverage'),
             target_status=policy.get('status'),
             observed_down_count=result['downtime_count'],
             down_list_truncated=result['downtime_truncated'])
        for d in result['downtime']:
            detail = ' · '.join(str(d[k]) for k in ('device','sensor_type','resource') if d.get(k))
            emit('observed_down',scope,d['start'],d['end'],rev=d.get('revision',rev),
                 label=label+(' · '+detail if detail else ''),service_id=service_id,unit='s',
                 interval_seconds=d['seconds'], incomplete=True,
                 start_clipped=d.get('start_clipped'),end_clipped=d.get('end_clipped'))

    def scopes(data,start,end,rev=''):
        metrics('site',data['site'],start,end,rev=rev,unit='sensor-s')
        metrics('site_business',data['business'],start,end,rev=rev,unit='sensor-s')
        if data.get('service'):
            metrics('required_service',data['service'],start,end,rev=rev)
            metrics('required_service_business',data['service']['business'],start,end,rev=rev)
        for s in data.get('named_services',[]):
            kwargs=dict(rev=rev,label=s['name'],service_id=s.get('service_id',''))
            metrics('named_service',s,start,end,**kwargs)
            metrics('named_service_business',s['business'],start,end,**kwargs)

    start,end=report['start'],report['end']
    emit('period','report',start,end,rev=revision or '',
         contract_time_coverage_pct=report.get('contract_time_coverage'),
         retention_clipped=report.get('retention_clipped'))
    scopes(report,start,end,revision or '')
    if revision:
        for sensor in report['sensors']:
            label=' · '.join(str(sensor[k]) for k in ('device','sensor_type','resource'))
            metrics('sensor',{**sensor['metrics'],'target':sensor['evaluation']},start,end,
                    rev=revision,label=label)
            metrics('sensor_business',sensor['business'],start,end,rev=revision,label=label)
    else:
        for gap in report['gaps']:
            emit('uncontracted','site',gap['start'],gap['end'],unit='s',
                 interval_seconds=gap['seconds'])
        for segment in report['segments']:
            scopes(segment,segment['start'],segment['end'],segment['id'])
        for s in report.get('stable_services',[]):
            kwargs=dict(label=s['name'],service_id=s['service_id'])
            metrics('stable_service',s['service'],start,end,**kwargs)
            metrics('stable_service_business',s['business'],start,end,**kwargs)
            emit('uncontracted_total','stable_service',start,end,unit='s',
                 interval_seconds=s['uncontracted_seconds'],**kwargs)
    return output


def _cell(value):
    if value is None:
        return ''
    # Spreadsheet formula injection, including whitespace before a formula.
    if isinstance(value,str) and (value.lstrip().startswith(('=','+','-','@')) or
                                  value.startswith(('\t','\r','\n'))):
        return "'"+value
    return value



def _report_notes(data):
    """Describe only flags in the exact exported rows, not a new SLA verdict.

    Counts are row counts, not unique intervals or new time denominators. CSV
    retains the original columns and raw flags for machine consumers.
    """
    period = next((row for row in data if row['row_type'] == 'period'), {})
    clipped = period.get('retention_clipped')
    retention = 'True' if clipped is True else 'False' if clipped is False else 'Not reported'
    return (
        'Retention clipped: '+retention+'.',
        'Metric rows reporting unknown seconds: '+str(sum(
            row['row_type'] == 'metrics' and (row.get('unknown_seconds') or 0)>0 for row in data))+'.',
        'Metric rows with truncated Down lists: '+str(sum(
            row.get('down_list_truncated') is True for row in data))+'.',
        'Incomplete observed Down rows: '+str(sum(
            row['row_type'] == 'observed_down' and row.get('incomplete') is True for row in data))+'.',
        'Uncontracted interval rows: '+str(sum(row['row_type'] == 'uncontracted' for row in data))+'.',
        'These are exported row flags and counts, not a complete-history or target verdict.',
    )


def render(site,report,revision=None,*,format='csv'):
    data=rows(site,report,revision)
    if format=='csv':
        stream=io.StringIO(newline='')
        writer=csv.writer(stream,lineterminator='\r\n')
        writer.writerow(COLUMNS)
        for row in data:
            writer.writerow([_cell(row.get(k)) for k in COLUMNS])
        content=stream.getvalue()
        if len(content.encode('utf-8'))>MAX_BYTES:
            raise ValueError('Export byte budget exceeded; choose a smaller report period.')
        return content, 'text/csv; charset=utf-8'
    if format=='html':
        # Standalone, script-free, no external assets or current-session data.
        head=''.join('<th>'+escape(k)+'</th>' for k in COLUMNS)
        body=''.join('<tr>'+''.join('<td>'+escape(str(row[k]) if row.get(k) is not None else '')+
                                    '</td>' for k in COLUMNS)+'</tr>' for row in data)
        content=('<!doctype html><html lang="en"><meta charset="utf-8"><title>Site SLA report</title>'
                '<h1>Site SLA report</h1><p>Blank values are not available; missing evidence is not success. '
                'Observed Down intervals have incomplete boundaries and may be truncated. '
                'Uncontracted time has no guessed sensor-time denominator. No combined target decision.</p>'
                '<ul>'+''.join('<li>'+escape(note)+'</li>' for note in _report_notes(data))+'</ul>'
                '<table border="1"><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></html>')
        if len(content.encode('utf-8'))>MAX_BYTES:
            raise ValueError('Export byte budget exceeded; choose a smaller report period.')
        return content, 'text/html; charset=utf-8'
    if format=='pdf':
        from .site_sla_pdf import render_rows
        return render_rows(data, COLUMNS, MAX_BYTES, notes=_report_notes(data)), content_type(format)
    raise ValueError('Choose CSV, HTML or PDF.')
