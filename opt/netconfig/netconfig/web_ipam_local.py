"""Admin-only local IPAM console, using existing session/CSRF and core audit."""
import html
from datetime import datetime, timezone
from urllib.parse import urlencode

from .ipam_local import LocalIPAM, record_state, supported, MAX_SUBNETS, MAX_RECORDS


def e(value):
    return html.escape(str(value), quote=True)


def _use_text(info, address):
    from .ipam_observed import use_text
    return use_text(info, address)


def stamp(value):
    if value is None:
        return '—'
    return e(datetime.fromtimestamp(value, timezone.utc).isoformat(timespec='seconds'))


class WebIPAMLocalMixin:
    def _ipam_error(self, sess, message, status):
        return self._send(self._page('Local IPAM', f'<p class="err">{e(message)}</p><p><a href="/ipam">Return to local IPAM</a></p>', sess), status, headers=[('Cache-Control','no-store')])

    def _ipam_allowed(self, sess):
        if sess.get('role') != 'admin':
            self._ipam_error(sess, 'Administrator required.', 403)
            return False
        from . import optional_features
        if not optional_features.enabled(self.manager, 'ipam'):
            self._ipam_error(sess, 'Local IP address management is off. Turn it on in Settings → Features.', 403)
            return False
        if not supported(self.manager.db):
            self._ipam_error(sess, 'Local IPAM requires SQLite or PostgreSQL.', 403)
            return False
        return True

    def _ipam_form(self, action, fields, controls, button):
        hidden=''.join(f'<input type="hidden" name="{e(k)}" value="{e(v)}">' for k,v in fields.items())
        return f'<form method="post" action="/ipam">{self._csrf_field()}<input type="hidden" name="action" value="{e(action)}">{hidden}{controls}<button>{e(button)}</button></form>'

    def _ipam_page(self, q, sess):
        if not self._ipam_allowed(sess):
            return
        try:
            if set(q)-{'subnet','page','address'} or any(len(v)!=1 for v in q.values()):
                raise ValueError('Invalid filter.')
            sid=(q.get('subnet') or [''])[0]
            page=int((q.get('page') or ['1'])[0])
            data=LocalIPAM(self.manager.db).snapshot(sess['username'],sid,page,(q.get('address') or [''])[0])
        except PermissionError:
            return self._ipam_error(sess,'Administrator required.',403)
        except (ValueError, OverflowError):
            return self._ipam_error(sess,'Invalid or unavailable subnet/page.',400)
        body=('<div class="panel"><p>Local administrative records. No address assignment, scanning, DHCP or DNS changes. '
              'Actual use comes only from polled router ARP tables (last 7 days); an address not seen there is not proof it is free. '
              'An absent, expired or cancelled record does not establish availability. '
              'The local namespace does not model sites, VRFs or overlapping networks. Archived subnets still block overlap.</p>'
              f'<p>Limits: {MAX_SUBNETS} subnets and {MAX_RECORDS} records including history. No automatic purge or release. Do not enter credentials.</p>'
              +self._ipam_form('subnet-create',{},'<label>Subnet CIDR<input name="cidr" required maxlength="80" placeholder="192.0.2.0/24"></label><label>Label<input name="label" required maxlength="100"></label>','Create local subnet')+'</div>')
        body+='<div class="panel"><h2>Subnets</h2><table><tr><th>CIDR</th><th>Label</th><th>Status</th></tr>'
        for row in data['subnets']:
            url='/ipam?'+urlencode({'subnet':row['id']})
            body+=f'<tr><td><a href="{e(url)}">{e(row["cidr"])}</a></td><td>{e(row["label"])}</td><td>{"Archived" if row["archived"] is not None else "Active"}</td></tr>'
        body+='</table></div>'
        sub=data['selected']
        info=None
        if sub:
            try:
                from .ipam_observed import observed
                info=observed(self.manager.db,sub['cidr'],subnet_id=sub['id'])
            except Exception:
                info=None
            fields={'subnet':sub['id'],'revision':sub['revision']}
            body+=f'<div class="panel"><h2>{e(sub["cidr"])}</h2><p>{e(sub["label"])}</p>'
            body+=self._ipam_observed_panel(info)
            if sub['archived'] is None:
                body+=self._ipam_form('record-create',fields,'<label>IP address<input name="address" required maxlength="64"></label><label>Administrative record type<select name="kind"><option value="reservation">Reservation</option><option value="reported_use">Recorded use (administrative)</option></select></label><label>Label / purpose<input name="label" required maxlength="100"></label><label>Valid for days (1–365)<input type="number" name="days" min="1" max="365" required value="30"></label>','Record address (no assignment)')
                body+=self._ipam_form('subnet-archive',fields,'<p>Archive only after all current records are explicitly cancelled.</p>','Archive subnet')
                body+=('<h3>Offline DHCP / DNS review</h3><p>Paste normalized records from an authorized offline source. No external access, saved import, update or live evidence. Do not include secrets. The source label and UTC time are administrator-reported, not verified.</p>'
                       +self._ipam_form('offline-review',fields,'<label>Source label<input name="source" required maxlength="80"></label><label>Reported capture UTC<input name="captured" required maxlength="20" placeholder="2026-12-12T08:00:00Z"></label><label>CSV (kind,address,hostname; DHCP / A / AAAA; maximum 100 rows)<textarea name="records" required maxlength="16384" rows="6" placeholder="kind,address,hostname"></textarea></label>','Review supplied records only'))
            else:
                body+=self._ipam_form('subnet-restore',fields,'','Restore archived subnet')
            body+=('<h3>Administrative asset history / duplicate record review</h3><p>Review an exact address in this subnet. Only saved local records and exact literal configured addresses are considered; no live endpoint observations.</p>'
                   +self._ipam_form('asset-review',fields,'<label>Exact address<input name="address" required maxlength="64"></label>','Review local records'))
            body+=f'<form method="get" action="/ipam"><input type="hidden" name="subnet" value="{e(sid)}"><label>Find an exact local IP address<input name="address" value="{e(data["address"])}" maxlength="64"></label><button>Find local record</button></form>'
            if data['address']:
                current=record_state(data['current'],data['now']) if data['current'] else 'Unknown (no current local record)'
                from .ipam_observed import use_text
                body+=f'<p>{e(data["address"])} — {e(current)}. Actual network use: {e(use_text(info,data["address"]))}.</p>'
            body+='</div><div class="panel"><h2>Local record history</h2><p>All timestamps below are UTC. Actual use is from polled ARP tables.</p><table><tr><th>Address / label</th><th>Administrative state</th><th>Actual network use</th><th>Created / expiry / cancelled UTC</th><th>Actor / lineage</th><th>Actions</th></tr>'
            for row in data['records']:
                controls=''
                fields={'record':row['id'],'revision':row['revision']}
                if sub['archived'] is None:
                    if row['cancelled'] is None:
                        controls=self._ipam_form('record-cancel',fields,'','Cancel record')
                        if row['kind']=='reservation':
                            controls+=self._ipam_form('record-renew',fields,
                                '<p>Extend this local reservation from now, preserving the previous record. No network assignment.</p>'
                                '<label>New validity in days (1–365)<input type="number" name="days" min="1" max="365" value="30" required></label>',
                                'Renew reservation as new record')
                    else:
                        controls=self._ipam_form('record-restore',fields,'<label>New validity in days<input type="number" name="days" min="1" max="365" value="30" required></label>','Restore as new record')
                body+=f'<tr><td>{e(row["address"])}<br>{e(row["label"])}</td><td>{e(record_state(row,data["now"]))}</td><td>{e(_use_text(info,row["address"]))}</td><td>{stamp(row["created"])}<br>{stamp(row["expires"])}<br>{stamp(row["cancelled"])}</td><td>{e(row["actor"])}<br><code>{e(row["id"])}</code><br>Cancelled by: {e(row["cancelled_by"] or "—")}<br>Restored from: {e(row["restored_from"] or "—")}</td><td>{controls}</td></tr>'
            body+='</table>'
            for p,label in ((page-1,'Previous'),(page+1,'Next')):
                if (p<page and page>1) or (p>page and data['has_more']):
                    body+=f'<a class="btn" href="{e("/ipam?"+urlencode({"subnet":sid,"page":p,"address":data["address"]}))}">{label}</a> '
            body+='</div>'
        return self._send(self._page('Local IPAM',body,sess),headers=[('Cache-Control','no-store')])

    def _ipam_observed_panel(self, info):
        if info is None:
            return '<h3>Observed use</h3><p>Unknown: ARP history unavailable.</p>'
        util='Unknown' if info['utilization'] is None else f"{info['utilization']:.1f}%"
        rows=''.join(f'<tr><td>{e(ip)}</td><td>{stamp(x["last_seen"])}</td><td>{e(", ".join(x["macs"][:3]))}</td><td>{e(", ".join(x["devices"][:3]))}</td></tr>'
                     for ip,x in list(info['addresses'].items())[:256])
        more=f'<p class="muted">Showing 256 of {info["seen_count"]} seen addresses.</p>' if info['seen_count']>256 else ''
        if info['free_listed']:
            free=(', '.join(e(x) for x in info['free']) or 'none')+(' …' if info['free_truncated'] else '')
            free_html=(f'<p>Free candidates (not seen in {info["window_days"]} days, no current local record): {free}</p>'
                       '<p class="muted">Candidates only: a host that never talks to a polled router, another VRF or a polling gap leaves no ARP entry. Check before assigning.</p>')
        else:
            free_html='<p class="muted">Free candidates are listed for IPv4 subnets up to /16 only.</p>'
        return (f'<h3>Observed use (polled ARP, last {info["window_days"]} days)</h3>'
                f'<p>{info["seen_count"]} of {info["usable"]:,} usable addresses seen · utilization {util}</p>'
                + free_html + more
                + '<table><tr><th>Address</th><th>Last seen UTC</th><th>MAC</th><th>Seen by</th></tr>'
                + (rows or '<tr><td colspan=4 class=muted>No address in this subnet was seen in polled ARP tables.</td></tr>') + '</table>')

    def _ipam_action(self, form, sess):
        if not self._ipam_allowed(sess):
            return
        try:
            allowed={
                'asset-review':{'subnet','revision','address'}, 'asset-review-save':{'subnet','revision','address','token','decision','reason'},
                'offline-review':{'subnet','revision','source','captured','records'}, 'subnet-create':{'cidr','label'}, 'subnet-archive':{'subnet','revision'}, 'subnet-restore':{'subnet','revision'},
                'record-create':{'subnet','revision','address','kind','label','days'}, 'record-cancel':{'record','revision'},
                'record-restore':{'record','revision','days'}, 'record-renew':{'record','revision','days'},
            }
            if any(len(v)!=1 for v in form.values()):
                raise ValueError('Duplicate field.')
            val={k:v[0] for k,v in form.items()}
            action=val.get('action','')
            if action not in allowed or set(val)!=(allowed[action]|{'csrf','action'}):
                raise ValueError('Invalid action or fields.')
            svc=LocalIPAM(self.manager.db); actor=sess['username']
            if action=='asset-review':
                result=svc.asset_review(actor,val['subnet'],val['revision'],val['address'])
                return self._ipam_asset_result(sess,result)
            if action=='asset-review-save':
                result=svc.save_asset_review(actor,val['subnet'],val['revision'],val['address'],val['token'],val['decision'],val['reason'])
                return self._ipam_asset_result(sess,result)
            if action=='offline-review':
                result=svc.offline_review(actor,val['subnet'],val['revision'],val['records'],val['captured'],val['source'])
                return self._ipam_review_result(sess, val['subnet'], result)
            if action=='subnet-create':
                sid=svc.add_subnet(actor,val['cidr'],val['label'])
            elif action.startswith('subnet-'):
                sid=svc.subnet_lifecycle(actor,val['subnet'],val['revision'],action=='subnet-archive')
            elif action=='record-create':
                sid=val['subnet'];svc.add_record(actor,sid,val['revision'],val['address'],val['kind'],val['label'],val['days'])
            elif action=='record-cancel':
                sid=svc.cancel_record(actor,val['record'],val['revision'])
            elif action=='record-renew':
                sid=svc.renew_reservation(actor,val['record'],val['revision'],val['days'])
            else:
                sid=svc.restore_record(actor,val['record'],val['revision'],val['days'])
        except PermissionError:
            return self._ipam_error(sess,'Administrator required.',403)
        except ValueError as exc:
            return self._ipam_error(sess,str(exc),400)
        return self._redirect('/ipam?'+urlencode({'subnet':sid}),headers=[('Cache-Control','no-store')])

    def _ipam_review_result(self, sess, sid, data):
        body=('<div class="panel"><h2>Offline DHCP / DNS review</h2>'
              f'<p>Selected subnet: {e(data["subnet"])}. Reported source: {e(data["source"])}. Reported capture UTC: {e(data["captured"])} (unverified).</p>'
              '<p>Only supplied rows are compared with current local administrative records. No lease validity, DNS freshness, actual use, address availability or authoritative conflict is established. Input and results are not saved by this feature. No updates or external access.</p>'
              '<table><tr><th>Address</th><th>Supplied DHCP names</th><th>Supplied DNS names</th><th>Comparison</th><th>Local administrative state</th><th>Actual use</th></tr>')
        for row in data['rows']:
            body+=f'<tr><td>{e(row["address"])}</td><td>{e(", ".join(row["dhcp"]) or "Unknown")}</td><td>{e(", ".join(row["dns"]) or "Unknown")}</td><td>{e(row["relationship"])}</td><td>{e(row["local_state"])}</td><td>Unknown</td></tr>'
        body+='</table><p><a href="'+e('/ipam?'+urlencode({'subnet':sid}))+'">Return to local IPAM</a></p></div>'
        return self._send(self._page('Offline DHCP / DNS review',body,sess),headers=[('Cache-Control','no-store')])

    def _ipam_arp_conflict(self, address):
        """INV-05 observation result from polled ARP; not part of the saved review basis."""
        from . import ip_conflicts
        try:
            seen=self.manager.db.conn.execute('SELECT COUNT(*) AS n FROM ip_mac_history WHERE ip=?',(address,)).fetchone()['n']
            found=ip_conflicts.for_address(self.manager.db,address)
        except Exception:
            return '<p>Actual network conflict: Unknown (ARP history unavailable).</p>'
        if not seen:
            return '<p>Actual network conflict: Unknown — this address was not seen in polled ARP tables in the last 7 days.</p>'
        worst=found[0]['kind'] if found else None
        link='<a href="/ip-conflicts?all=1">IP conflicts</a>'
        if worst=='conflict':
            return f'<p class="err">Actual network conflict: observed — the MAC for this address keeps alternating on {e(found[0]["device"])}. See {link}.</p>'
        if worst=='suspected':
            return f'<p>Actual network conflict: suspected — the MAC for this address returned to an earlier MAC once on {e(found[0]["device"])}. See {link}.</p>'
        return ('<p>Actual network conflict: none observed in polled ARP tables in the last 24 hours'
                +(' (the MAC changed once; see '+link+')' if worst=='changed' else '')
                +'. Polling can miss a conflict between polls.</p>')

    def _ipam_asset_result(self, sess, data):
        sub=data['subnet']; address=data['address']
        body=('<div class="panel"><h2>Administrative asset history / duplicate record review</h2>'
              f'<p>Local subnet: {e(sub["cidr"])}. Exact address: {e(address)}.</p>'
              '<p>Saved administrative records below. Actual use: Unknown. Endpoint movement: Unknown.</p>'
              + self._ipam_arp_conflict(address) +
              '<p>Configured matches are exact canonical address strings only, including disabled records. Other spellings, DNS names and site namespaces are not reconciled. A duplicate configured address is not proof of an IP conflict; no match does not mean free.</p>'
              f'<p>Configured matches: {len(data["configured"])}. '+('Multiple configured records — administrative review required.' if data['configured_duplicate'] else 'No duplicate in this limited view; network conflict remains Unknown.')+'</p>'
              '<table><tr><th>Configured name</th><th>Type / enabled</th><th>Inventory created / updated UTC</th></tr>')
        for item in data['configured']:
            body+=f'<tr><td>{e(item["name"])}</td><td>{e(item["device_type"])} / {"Enabled" if item["enabled"] else "Disabled"}</td><td>{stamp(item["created"])}<br>{stamp(item["updated"])}</td></tr>'
        body+=('</table><h3>Retained local administrative history</h3>'
               f'<p>Records: {data["record_count"]}. Earliest / latest retained creation UTC: {stamp(data["first_recorded"])} / {stamp(data["last_recorded"])}. These are record creation times, not first/last network observation.</p>'
               '<table><tr><th>Record / purpose</th><th>Administrative state</th><th>Created / expiry / cancelled UTC</th><th>Restored from</th></tr>')
        for item in data['records']:
            body+=f'<tr><td>{e(item["id"])}<br>{e(item["label"])}</td><td>{e(item["administrative_state"])}</td><td>{stamp(item["created"])}<br>{stamp(item["expires"])}<br>{stamp(item["cancelled"])}</td><td>{e(item["restored_from"] or "—")}</td></tr>'
        body+='</table><p>Showing up to 50 latest retained address records. <a href="'+e('/ipam?'+urlencode({'subnet':sub['id'],'address':address}))+'">Browse existing local record history</a></p><h3>Administrative review history</h3>'
        if data['review_history']:
            body+='<p>'+('Latest review matches the current saved-data digest; not network verification.' if data['latest_matches'] else 'Saved data changed since the latest retained review; review again.')+'</p>'
        else:
            body+='<p>No retained review. No prior review or completeness is inferred.</p>'
        body+='<table><tr><th>Recorded UTC / actor</th><th>Disposition / reason</th><th>Counts at review (configured / local)</th><th>Saved-data digest</th></tr>'
        for item in data['review_history']:
            body+=f'<tr><td>{stamp(item["ts"])}<br>{e(item["actor"])}</td><td>{"Follow-up needed" if item["decision"]=="follow_up" else "Administratively reviewed"}<br>{e(item["reason"])}</td><td>{item["configured_count"]} / {item["record_count"]}</td><td><code>{e(item["basis"])}</code></td></tr>'
        body+='</table><p>Showing up to 20 retained review audit records. Audit is not independent proof or a complete historical inventory snapshot; older records may exist.</p>'
        if sub['archived'] is None:
            body+=self._ipam_form('asset-review-save',{'subnet':sub['id'],'revision':sub['revision'],'address':address,'token':data['token']},'<label>Administrative disposition<select name="decision"><option value="follow_up">Follow-up needed</option><option value="reviewed">Administratively reviewed (not conflict resolution)</option></select></label><label>Reason (no secrets)<input name="reason" required maxlength="100"></label>','Save administrative review only')
        body+='<p>Saving appends an existing audit record only. It does not change inventory, IPAM, device state or address assignment.</p><p><a href="'+e('/ipam?'+urlencode({'subnet':sub['id']}))+'">Return to local IPAM</a></p></div>'
        return self._send(self._page('Administrative asset review',body,sess),headers=[('Cache-Control','no-store')])
