"""Existing admin/CSRF-protected console for prospective Site SLA contracts."""
from datetime import datetime, timezone
import time
from .history_rollup import day_start
from urllib.parse import urlencode
from . import site_sla_contracts as service
from .web_optional import e, value, site_outage_history_html

PATH='/site-sla-contracts'
DEFAULTS={'days':'30','shifts':'09:00-17:00','weekdays':'1,2,3,4,5','holidays':'','makeup':'',
          'zone':'Asia/Taipei','required':'','target':'','coverage':'','named_services':''}


def _time(stamp):
    return datetime.fromtimestamp(stamp,timezone.utc).isoformat(timespec='seconds')


def _pct(v):
    return 'Unknown' if v is None else f'{v:.2f}%'


def _form(console,site,params=None):
    p=DEFAULTS if params is None else params
    body=f'<form method=post action="{PATH}">{console._csrf_field()}<input type=hidden name=site value="{e(site)}">'
    labels={'days':'Calendar days (1–30, including today)','shifts':'Daily shifts (1–4, comma-separated HH:MM-HH:MM)',
            'weekdays':'Weekdays (1=Monday)','holidays':'Holiday dates (comma-separated YYYY-MM-DD)',
            'makeup':'Make-up dates (comma-separated YYYY-MM-DD)','zone':'IANA time zone',
            'required':'Required service Sensor IDs (optional, comma-separated, max 8)',
            'target':'Availability target (%)','coverage':'Minimum coverage (%)',
            'named_services':'Named services (Name | Sensor IDs comma-separated | Availability % | Coverage % | optional stable ID or new)'}
    for name,label in labels.items():
        if name=='named_services':
            body+=f'<label>{e(label)}</label><textarea name="{name}" rows=4 maxlength=8192>{e(p[name])}</textarea>'
        else:
            body+=f'<label>{e(label)}</label><input name="{name}" value="{e(p[name])}">'
    return body+'<button name=action value=preview>Review prospective contract</button></form>'


def _members(obj):
    body='<p>Assigned members at review: '+e(', '.join(obj['members']))+' · Roster checkpoint '+e(obj['roster_checkpoint']['revision'])+'</p><details><summary>Historical roster identity</summary><table><tr><th>Member</th><th>Managed ID</th><th>Enabled</th><th>Member since UTC</th></tr>'
    for member in obj['roster_checkpoint']['members']:
        body+=f'<tr><td>{e(member["name"])}</td><td>{e(member["managed_id"])}</td><td>{e(member["enabled"])}</td><td>{e(_time(member["member_since"]))}</td></tr>'
    body+='</table></details><table><tr><th>Device / Sensor</th><th>Sensor ID</th><th>Frozen Sensor target / minimum coverage</th></tr>'
    for item in obj['sensors']:
        policy=item['target']; label='Not set' if policy is None else str(policy['target'])+' / '+str(policy['minimum_coverage'])+'%'
        body+=f'<tr><td>{e(item["device"])} · {e(item["sensor_type"])} · {e(item["resource"])}</td><td>{e(item["id"] or "Unmaterialized — Unknown")}</td><td>{e(label)}</td></tr>'
    body+='</table>'
    if obj.get('named_services'):
        body+='<h3>Named service definitions</h3><table><tr><th>Name / stable ID</th><th>Required Sensors</th><th>Availability / Coverage target (%)</th></tr>'
        for svc in obj['named_services']:
            body+=f'<tr><td>{e(svc["name"])} · {e(svc.get("service_id","Revision-local"))}</td><td>{e(", ".join(svc["required"]))}</td><td>{e(svc["target"])} / {e(svc["coverage"])}</td></tr>'
        body+='</table>'
    return body


def _metrics(title,r,unit):
    target=r.get('target')
    body=f'<h3>{e(title)}</h3><p>Availability: {_pct(r["availability"])} · Coverage: {_pct(r["coverage"])}'
    if target:
        body+=' · Target: '+e(target['status'])
    body+='</p><p>'+e(' · '.join(f'{k}: {v:.3f} {unit}' for k,v in r['seconds'].items()))+'</p>'
    body+=f'<p>Observed Down intervals: {r["downtime_count"]}; incomplete boundaries; max 200 shown.</p><table><tr><th>Sensor</th><th>Start UTC</th><th>End UTC</th><th>Seconds</th></tr>'
    for d in r['downtime']:
        label=' · '.join(d.get(k,'') for k in ('device','sensor_type','resource')).strip(' ·') or 'Required service'
        if d.get('revision'):
            label+=' · revision '+d['revision']
        body+=f'<tr><td>{e(label)}</td><td>{e(_time(d["start"]))}</td><td>{e(_time(d["end"]))}</td><td>{d["seconds"]:.3f}</td></tr>'
    return body+'</table>'


def _exports(site,**scope):
    return '<p>Download: '+ ' · '.join(
        '<a href="'+e(PATH+'?'+urlencode({'site':site,**scope,'export':fmt}))+'">'+fmt.upper()+'</a>'
        for fmt in ('csv','html','pdf'))+'</p>'


def page(console,q,sess):
    site=value(q,'site');ident=value(q,'id')
    try:
        if 'scheduled_export' in q:
            from .site_sla_schedule import download
            from .site_sla_export import content_type
            if set(q)!={'site','scheduled_export'} or len(q['site'])!=1 or q['scheduled_export']!=['1']:
                raise ValueError('Choose one Site scheduled report.')
            body,fmt=download(console.manager,site)
            return console._send(body,ctype=content_type(fmt),headers=[
                ('Cache-Control','no-store'),('Content-Disposition',f'attachment; filename="site-sla-scheduled.{fmt}"')])
        if 'export' in q:
            from .site_sla_export import render, FORMATS
            fmt=value(q,'export')
            if (fmt not in FORMATS or len(q['export'])!=1 or
                    len(q.get('site',[]))!=1 or 'policy_days' in q or
                    (('id' in q)==('history_days' in q))):
                raise ValueError('Choose one revision or history period and CSV, HTML or PDF.')
            now=time.time()
            if 'id' in q:
                if len(q['id'])!=1 or not ident:
                    raise ValueError('Choose exactly one revision.')
                result=service.report(console.manager,site,ident,now=now)
            else:
                if len(q['history_days'])!=1:
                    raise ValueError('Choose one history period.')
                days=int(value(q,'history_days'))
                if not 1<=days<=30:
                    raise ValueError('Choose 1–30 history days.')
                result=service.history(console.manager,site,day_start(now)-(days-1)*86400,now,now=now)
            content,ctype=render(site,result,ident or None,format=fmt)
            return console._send(content,ctype=ctype,headers=[
                ('Cache-Control','no-store'),
                ('Content-Disposition',f'attachment; filename="site-sla.{fmt}"')])
        rows=service.revisions(console.manager,site)
        body=f'<p><a href="/site-availability?{e(urlencode({"site":site}))}">Current Site report</a></p><h2>{e(site)} · Saved Site SLA contracts</h2>'
        body+='<p>Explicit prospective contracts only. A revision fixes the reviewed supported jobs, targets, business calendar and optional all-required service. It does not reconstruct actual past membership. A new revision supersedes the previous one; uncontracted or missing evidence is not success. No new monitoring or stop authority. Reports use the existing 30-day retention.</p>'
        body+='<h3>Stable business service identities</h3><p>Use new as the fifth field to create a stable identity; use an ID from the latest revision to continue or rename that service. Omitting an existing ID in a confirmed revision retires it permanently. Four-field definitions remain revision-local. Expiry ends SLA coverage, not identity.</p><table><tr><th>Name</th><th>Stable ID</th><th>State</th><th>Created UTC</th><th>Retired UTC</th></tr>'
        for item in service.service_catalog(console.manager,site):
            body+=f'<tr><td>{e(item["name"])}</td><td>{e(item["service_id"])}</td><td>{e(item["state"])}</td><td>{e(_time(item["created_at"]))}</td><td>{e(_time(item["retired_at"]) if item["retired_at"] is not None else "—")}</td></tr>'
        body+='</table>'
        if rows:
            body+='<h3>Manage a single stable service</h3><p>Changes only the selected service. Other services, Site scope, calendar, goals and expiry are preserved. A current, unchanged Site contract is required.</p>'
            body+=f'<form method=post action="{PATH}">{console._csrf_field()}<input type=hidden name=site value="{e(site)}"><input type=hidden name=predecessor value="{e(rows[0]["id"])}"><label>Operation</label><select name=service_operation><option value=create>Create</option><option value=update>Update</option><option value=retire>Retire permanently</option></select><label>Stable service ID (blank for create)</label><input name=service_id><label>Name (blank for retirement)</label><input name=service_name maxlength=64><label>Required Sensor IDs (comma-separated)</label><input name=service_required><label>Availability target (%)</label><input name=service_target><label>Minimum coverage (%)</label><input name=service_coverage><button name=action value=service_preview>Review single service change</button></form>'
        body+=_form(console,site)
        from .site_sla_schedule import status as schedule_status, cadence_label, WEEKDAYS
        schedule=schedule_status(console.manager,site)
        body+='<h3>Daily / weekly scheduled SLA report</h3><p>Opt-in, previous completed UTC+8 calendar days, no missed-day backfill. Weekly schedules run only on the selected weekday (UTC+8). Latest export only; existing 30-day retention. No email delivery.</p>'
        body+=f'<form method=post action="{PATH}">{console._csrf_field()}<input type=hidden name=site value="{e(site)}"><label>Completed days (1–29)</label><input type=number min=1 max=29 name=report_days value="{schedule["days"] if schedule else 7}" required><label>Format</label><select name=report_format><option value=csv{" selected" if schedule and schedule["format"]=="csv" else ""}>CSV</option><option value=html{" selected" if schedule and schedule["format"]=="html" else ""}>HTML</option><option value=pdf{" selected" if schedule and schedule["format"]=="pdf" else ""}>PDF</option></select>'
        cadence=schedule["weekday"] if schedule else -1
        body+='<label>Schedule cadence (UTC+8)</label><select name=report_weekday><option value="-1"'+(' selected' if cadence==-1 else '')+'>Daily</option>'
        for i,day in enumerate(WEEKDAYS):
            body+=f'<option value="{i}"{" selected" if cadence==i else ""}>Weekly — {day}</option>'
        body+='</select><button name=action value=report_schedule_save>Save schedule</button></form>'
        if schedule:
            body+=f'<p>Schedule: {e(schedule["status"])} · {e(schedule["format"])} · {e(cadence_label(schedule["weekday"]))} · First eligible from {_time(schedule["start_day"])} UTC</p>'
            if schedule['attempted_day'] is not None:
                body+=f'<p>Last attempted day: {e(_time(schedule["attempted_day"]))} UTC</p>'
            if schedule['available']:
                body+=f'<p>Generated: {e(_time(schedule["generated_at"]))} UTC · Period: {e(_time(schedule["report_start"]))} to {e(_time(schedule["report_end"]))} UTC</p>'
                body+=f'<p><a href="{e(PATH+"?"+urlencode({"site":site,"scheduled_export":"1"}))}">Download latest scheduled report</a> · Expires {e(_time(schedule["expires_at"]))} UTC</p>'
            body+=f'<form method=post action="{PATH}">{console._csrf_field()}<input type=hidden name=site value="{e(site)}"><button name=action value=report_schedule_remove>Remove schedule and latest report</button></form>'
        body+='<h3>Revision history</h3><table><tr><th>Effective UTC</th><th>Scheduled end UTC</th><th>Actor</th><th>Report</th></tr>'
        for r in rows:
            link=PATH+'?'+urlencode({'site':site,'id':r['id']})
            body+=f'<tr><td>{e(_time(r["effective_at"]))}</td><td>{e(_time(r["expires_at"]))}</td><td>{e(r["actor"])}</td><td><a href="{e(link)}">{e(r["id"])}</a></td></tr>'
        body+='</table>'
        body+=f'<form method=get action="{PATH}"><input type=hidden name=site value="{e(site)}"><label>Cross-revision history (UTC+8 calendar days)</label><input type=number min=1 max=30 name=history_days value=30 required><button>Historical SLA across revisions</button></form>'
        body+=f'<form method=get action="{PATH}"><input type=hidden name=site value="{e(site)}"><label>Administrative roster and target history (days)</label><input type=number min=1 max=30 name=policy_days value=30 required><button>Administrative policy history</button></form>'
        if 'policy_days' in q:
            if len(q['policy_days'])!=1 or ident or 'history_days' in q:
                raise ValueError('Choose one administrative history period.')
            days=int(value(q,'policy_days'))
            if not 1<=days<=30:
                raise ValueError('Choose 1–30 history days.')
            from .site_policy_history import report as policy_history
            now=time.time();policy=policy_history(console.manager,site,day_start(now)-(days-1)*86400,now,now=now)
            body+='<h2>Administrative policy history</h2><p>Recorded roster checkpoints and automatically captured target mutations. No retroactive contract change, no inferred targets or membership.</p>'
            for gap in policy['roster_missing']:
                body+=f'<p>Roster evidence missing: {e(_time(gap["start"]))} to {e(_time(gap["end"]))} UTC</p>'
            body+='<h3>Recorded membership</h3><table><tr><th>Checkpoint</th><th>Recorded UTC</th><th>Reason / enabled</th><th>Members (managed ID)</th></tr>'
            for row in policy['roster']:
                body+=f'<tr><td>{row["revision"]}</td><td>{e(_time(row["recorded_at"]))}</td><td>{e(row["reason"])} / {e(row["enabled"])}</td><td>{e("; ".join(x["name"]+" ("+x["managed_id"]+")" for x in row["members"]))}</td></tr>'
            body+='</table><h3>Recorded target changes</h3><table><tr><th>Effective UTC</th><th>Actor</th><th>Device / Sensor / roster</th><th>Target / coverage</th></tr>'
            for row in policy['targets']:
                scope=row['context'];goal='Cleared' if row['target'] is None else f'{row["target"]} / {row["minimum_coverage"]}%'
                body+=f'<tr><td>{e(_time(row["effective_at"]))}</td><td>{e(row["actor"])}</td><td>{e(scope["device"])} · {e(row["sensor_id"])} · {e(scope["revision"])}</td><td>{e(goal)}</td></tr>'
            body+=f'</table><p>Unbound target updates in this period (all Sites/central; not attributed here): {policy["unbound_target_updates"]}</p>'
        if 'history_days' in q:
            if len(q['history_days'])!=1 or ident:
                raise ValueError('Choose one history period without a single revision ID.')
            days=int(value(q,'history_days'))
            if not 1<=days<=30:
                raise ValueError('Choose 1–30 history days.')
            now=time.time();r=service.history(console.manager,site,day_start(now)-(days-1)*86400,now,now=now)
            body+=_exports(site,history_days=days)
            body+='<h2>Cross-revision historical SLA</h2><p>Contracted sensor-time only; uncontracted wall time is not assigned a guessed denominator. No combined target or service contract decision.</p>'
            body+=f'<p>Contract time coverage: {r["contract_time_coverage"]:.2f}% · Uncontracted: {r["uncontracted_seconds"]:.3f} s</p>'
            body+='<h3>Uncontracted intervals</h3><table><tr><th>Start UTC</th><th>End UTC</th><th>Seconds</th></tr>'
            for g in r['gaps']:
                body+=f'<tr><td>{e(_time(g["start"]))}</td><td>{e(_time(g["end"]))}</td><td>{g["seconds"]:.3f}</td></tr>'
            body+='</table>'+_metrics('Contracted Site sensor-time',r['site'],'sensor-s')+_metrics('Contracted Site business-time',r['business'],'sensor-s')
            body+='<h3>Revision-local targets and services</h3><table><tr><th>Revision</th><th>Start / end UTC</th><th>Sensors</th><th>Site availability / coverage / target</th><th>Business availability / coverage / target</th><th>Required service availability / target</th></tr>'
            for seg in r['segments']:
                link=PATH+'?'+urlencode({'site':site,'id':seg['id']})
                def label(metrics):
                    return _pct(metrics['availability'])+' / '+_pct(metrics['coverage'])+' / '+metrics['target']['status']
                sv=seg['service']; service_label=label(sv)+'; business: '+label(sv['business']) if sv else 'Not defined'
                for named in seg['named_services']:
                    service_label+='; '+named['name']+': '+label(named)+'; business: '+label(named['business'])
                body+=f'<tr><td><a href="{e(link)}">{e(seg["id"])}</a></td><td>{e(_time(seg["start"]))} / {e(_time(seg["end"]))}</td><td>{seg["sensor_count"]}</td><td>{e(label(seg["site"]))}</td><td>{e(label(seg["business"]))}</td><td>{e(service_label)}</td></tr>'
            body+='</table>'
            body+='<h3>Cross-revision linked Sensor outages</h3><p>Identical bound Sensor and contiguous saved revisions only. Detection-to-detection evidence, not physical outage duration.</p>'
            body+=site_outage_history_html(r['sensor_outage_history'])
            for item in r.get('stable_services',[]):
                body+=f'<h3>Stable service history: {e(item["name"])} · {e(item["service_id"])}</h3><p>Contracted: {item["contracted_seconds"]:.3f} s · Uncontracted: {item["uncontracted_seconds"]:.3f} s. No combined target decision.</p>'
                body+=_metrics('Contracted service time',item['service'],'s')+_metrics('Contracted service business time',item['business'],'s')
                observed=item['observed_outage_episodes']
                body+=f'<p>Composite observed Down episodes: {observed["event_count"]}; {observed["observed_down_seconds"]:.3f} observed seconds. Not confirmed detection/recovery events. Truncated: {e(observed["events_truncated"])}.</p><table><tr><th>Start UTC</th><th>End UTC</th><th>Left / right boundary</th></tr>'
                for event in observed['events']:
                    body+=f'<tr><td>{e(_time(event["start"]))}</td><td>{e(_time(event["end"]))}</td><td>{e(event["left_state"])} / {e(event["right_state"])}</td></tr>'
                body+='</table>'
        if ident:
            r=service.report(console.manager,site,ident);obj=r['definition']
            body+=_exports(site,id=ident)
            body+=f'<h2>Historical contract report</h2><p>Revision: {e(ident)} · {e(_time(r["start"]))} to {e(_time(r["end"]))} UTC · Retention clipped: {e(r["retention_clipped"])}</p><p>Stored calendar: {e(obj["calendar"])} · Frozen target: {obj["target"]}% · Minimum coverage: {obj["coverage"]}%</p>'
            body+=_members(obj)+_metrics('Site sensor-time SLA',r['site'],'sensor-s')+_metrics('Site business-time SLA',r['business'],'sensor-s')
            if r['service']:
                body+=_metrics('All-required service SLA',r['service'],'s')+_metrics('All-required service business SLA',r['service']['business'],'s')
            for named in r['named_services']:
                body+=_metrics(named['name']+' service SLA',named,'s')+_metrics(named['name']+' business SLA',named['business'],'s')
            body+=site_outage_history_html(r['sensors'])
            body+='<h3>Frozen Sensor results</h3><table><tr><th>Sensor</th><th>Availability</th><th>Coverage</th><th>Frozen target</th></tr>'
            for item in r['sensors']:
                body+=f'<tr><td>{e(item["device"])} · {e(item["resource"])}</td><td>{_pct(item["metrics"]["availability"])}</td><td>{_pct(item["metrics"]["coverage"])}</td><td>{e(item["evaluation"]["status"] if item["evaluation"] else "Not set")}</td></tr>'
            body+='</table>'
    except (ValueError,OverflowError) as exc:
        return console._send(console._page('Saved Site SLA contracts','<p class=err>'+e(exc)+'</p>',sess),400)
    return console._send(console._page('Saved Site SLA contracts',body,sess),headers=[('Cache-Control','no-store')])


def _parse_named(raw):
    if len(raw)>8192:
        raise ValueError('Named services exceed input budget.')
    services=[]
    for line in raw.splitlines():
        if not line.strip():
            continue
        fields=[x.strip() for x in line.split('|')]
        if len(fields) not in (4,5):
            raise ValueError('Use Name | Sensor IDs | Availability | Coverage | optional stable ID or new.')
        name,ids,target,coverage=fields[:4]
        item={'name':name,'required':[x.strip() for x in ids.split(',')],
              'target':float(target),'coverage':float(coverage)}
        if len(fields)==5:
            item['service_id']=fields[4]
        services.append(item)
    return services


def action(console,form,sess):
    site=value(form,'site');p={k:value(form,k) for k in DEFAULTS}
    try:
        if value(form,'action') in ('service_preview','service_save'):
            fields=('predecessor','service_operation','service_id','service_name','service_required','service_target','service_coverage')
            if any(len(form.get(k,[]))!=1 for k in ('site','action',*fields)):
                raise ValueError('Missing or duplicate service management fields.')
            v={k:value(form,k) for k in fields}
            op=v['service_operation']
            if op=='retire':
                if any(v[k] for k in ('service_name','service_required','service_target','service_coverage')):
                    raise ValueError('Retirement cannot change a service definition.')
                definition=None
            else:
                definition={'name':v['service_name'],'required':[x.strip() for x in v['service_required'].split(',')],
                            'target':float(v['service_target']),'coverage':float(v['service_coverage'])}
            args=(console.manager,site,v['predecessor'],op,v['service_id'],definition)
            if value(form,'action')=='service_preview':
                obj,digest=service.preview_service_change(*args)
                body='<h2>Review single service change</h2><p>Operation: '+e(op)+' · Selected ID: '+e(v['service_id'] or 'new')+' · Existing expiry: '+e(_time(obj['expires_at']))+' UTC. All other contract fields are preserved.</p>'
                body+=_members(obj)
                body+=f'<form method=post action="{PATH}">{console._csrf_field()}<input type=hidden name=site value="{e(site)}"><input type=hidden name=review value="{e(digest)}">'
                for k,val in v.items():
                    body+=f'<input type=hidden name="{k}" value="{e(val)}">'
                body+='<button name=action value=service_save>Confirm single service change</button></form>'
                return console._send(console._page('Review single service change',body,sess),headers=[('Cache-Control','no-store')])
            if len(form.get('review',[]))!=1:
                raise ValueError('Exactly one review digest required.')
            ident=service.save_service_change(*args,value(form,'review'),sess['username'])
            return console._redirect(PATH+'?'+urlencode({'site':site,'id':ident}))
        if value(form,'action') in ('report_schedule_save','report_schedule_remove'):
            from . import site_sla_schedule as schedule
            if any(len(form.get(k,[]))!=1 for k in ('site','action')):
                raise ValueError('Choose exactly one Site and schedule action.')
            if value(form,'action')=='report_schedule_save':
                if any(len(form.get(k,[]))!=1 for k in ('report_days','report_format')):
                    raise ValueError('Choose one report period and format.')
                cadence=form.get('report_weekday')
                if cadence is not None and (len(cadence)!=1 or cadence[0] not in ('-1','0','1','2','3','4','5','6')):
                    raise ValueError('Choose daily or a single weekday.')
                schedule.configure(console.manager,site,int(value(form,'report_days')),value(form,'report_format'),sess['username'],weekday=int(cadence[0]) if cadence is not None else None)
            else:
                schedule.remove(console.manager,site,sess['username'])
            return console._redirect(PATH+'?'+urlencode({'site':site}))
        if (any(len(form.get(k,[]))!=1 for k in (*[k for k in DEFAULTS if k!='named_services'],'site','action')) or
                len(form.get('named_services',[]))>1):
            raise ValueError('Missing or duplicate contract fields.')
        rule={k:p[k] for k in ('weekdays','holidays','makeup','zone')};rule['shifts']=p['shifts'].split(',')
        args=(console.manager,site,int(p['days']),rule,p['required'].split(',') if p['required'] else [],float(p['target']),float(p['coverage']))
        named=_parse_named(p['named_services'])
        if value(form,'action')=='preview':
            obj,digest=service.preview(*args,services=named)
            body='<h2>Review prospective contract</h2><p>Effective only on successful save; no retroactive SLA. Exact reviewed scope and previous revision must still match.</p>'
            body+=f'<p>Scheduled end: {e(_time(obj["expires_at"]))} · Calendar: {e(obj["calendar"])} · Resolved UTC windows: {len(obj["windows"])} · Target: {obj["target"]}% · Coverage: {obj["coverage"]}% · Required IDs: {e(", ".join(obj["required"]) or "none")}</p>'+_members(obj)
            kept={x.get('service_id') for x in obj.get('named_services',[])}
            retiring=[x for x in service.service_catalog(console.manager,site) if x['state']!='RETIRED' and x['service_id'] not in kept]
            if retiring:
                body+='<p>Confirming this revision permanently retires these identities: '+e('; '.join(x['name']+' · '+x['service_id'] for x in retiring))+'</p>'
            body+='<details><summary>Resolved calendar UTC windows</summary><p>Only time after successful save is eligible.</p><table><tr><th>Start UTC</th><th>End UTC</th></tr>'
            for a,b in obj['windows']:
                body+=f'<tr><td>{e(_time(a))}</td><td>{e(_time(b))}</td></tr>'
            body+='</table></details>'
            body+=f'<form method=post action="{PATH}">{console._csrf_field()}<input type=hidden name=site value="{e(site)}"><input type=hidden name=review value="{e(digest)}">'
            for k,v in p.items():
                body+=f'<input type=hidden name="{k}" value="{e(v)}">'
            body+='<button name=action value=save>Confirm and save contract</button></form>'
            return console._send(console._page('Review Site SLA contract',body,sess),headers=[('Cache-Control','no-store')])
        if value(form,'action')=='save':
            if len(form.get('review',[]))!=1:
                raise ValueError('Exactly one review digest required.')
            ident=service.save(*args,value(form,'review'),sess['username'],services=named)
            return console._redirect(PATH+'?'+urlencode({'site':site,'id':ident}))
        raise ValueError('Choose a contract action.')
    except (ValueError,OverflowError) as exc:
        return console._send(console._page('Saved Site SLA contracts','<p class=err>'+e(exc)+'</p>',sess),400)
