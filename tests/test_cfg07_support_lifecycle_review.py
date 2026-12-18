"""Only synthetic product support planning data; no device or external access."""
from datetime import date, datetime, timedelta, timezone

import pytest

from netconfig.support_lifecycle_review import review, MAX_BYTES, MAX_ROWS
from netconfig.web_support_lifecycle_review import PATH, MAX_REQUEST_BYTES
from test_web_ux import console

TODAY = date(2026, 12, 12)
PRODUCTS = 'vendor,model,release\nExample,Model A,1.0'
REF_HEADER = 'vendor,model,release,source,reported_date,review_until,support_end\n'


def ref(vendor='Example', model='Model A', release='1.0', source='Bulletin A',
        reported='2026-12-01', until='2026-12-31', end='2026-12-20'):
    return ','.join((vendor, model, release, source, reported, until, end))


def check(*refs, products=PRODUCTS, today=TODAY):
    return review(products, REF_HEADER+'\n'.join(refs), today)


@pytest.mark.parametrize('end,expected,days', [
    ('2026-12-11', 'Past supplied support date', -1),
    ('2026-12-12', 'On supplied last supported date', 0),
    ('2026-12-20', 'Before supplied support date', 8),
])
def test_last_supported_day_boundary(end, expected, days):
    row = check(ref(end=end))['rows'][0]
    assert row['comparison'] == expected and row['days_to_supplied_end'] == days
    assert row['actual_support'] == 'Unknown' and row['support_end'] == end


@pytest.mark.parametrize('changes', [{'vendor':'example'}, {'model':'Model B'}, {'release':'1.00'}])
def test_exact_descriptors_only(changes):
    data = check(ref(**changes)); row = data['rows'][0]
    assert row['comparison'] == 'No exact supplied reference'
    assert row['support_end'] is None and row['actual_support'] == 'Unknown'
    assert data['unmatched_reference_rows'] == 1


def test_multiple_products_and_references():
    data = check(ref(), ref(source='Bulletin B'), ref(model='Model B', end='2027-01-01'),
                 products=PRODUCTS+'\nExample,Model B,1.0\nExample,Model C,2.0')
    assert data['reference_count'] == 3 and data['unmatched_reference_rows'] == 0
    assert [len(r['references']) for r in data['rows']] == [2,1,0]
    assert data['rows'][0]['references'][1]['source'] == 'Bulletin B'
    assert all(r['actual_support']=='Unknown' for r in data['rows'])


def test_conflicting_dates_even_when_one_stale():
    row = check(ref(),ref(source='Bulletin B',until='2026-12-11',end='2027-01-01'))['rows'][0]
    assert row['comparison']=='Supplied dates disagree' and row['support_end'] is None
    assert row['days_to_supplied_end'] is None and row['references'][1]['stale']


def test_stale_current_mixed_conservative():
    row = check(ref(),ref(source='Bulletin B',until='2026-12-11'))['rows'][0]
    assert row['comparison']=='Supplied review window expired' and row['support_end'] is None


def test_review_until_inclusive_and_missing_date():
    assert check(ref(until='2026-12-12'))['rows'][0]['days_to_supplied_end']==8
    row=check(ref(),ref(source='Bulletin B',end=''))['rows'][0]
    assert row['comparison']=='Supplied support date missing' and row['days_to_supplied_end'] is None


@pytest.mark.parametrize('changes',[{'reported':'2026-12-13'},{'until':'2026-11-30'},
    {'end':'2026-02-30'},{'reported':'20261201'},{'until':'2026-W52-1'},
    {'vendor':'<script>'},{'model':' Model A'},{'release':'=1+1'},
    {'source':'https://example.invalid'},{'source':'A\x00B'},{'source':'x'*81}])
def test_invalid_reference_rejected(changes):
    with pytest.raises(ValueError):
        check(ref(**changes))


@pytest.mark.parametrize('product_input',[PRODUCTS+'\nExample,Model A,1.0',
    'vendor,model\nExample,Model A',PRODUCTS+'\n',PRODUCTS+'\n\n',
    'vendor,model,release\nExample,"Model A,1.0',
    'vendor,model,release\nExample,Model A,1.0,extra',
    'vendor,model,release\nExample,Model A,\n', 'vendor,model,release\n'])
def test_product_csv_strictness(product_input):
    # An ordinary final line ending is legal CSV; empty physical rows are not.
    if product_input==PRODUCTS+'\n':
        assert len(check(ref(),products=product_input)['rows'])==1
    else:
        with pytest.raises(ValueError):
            check(ref(),products=product_input)


def test_duplicate_reference_rejected_bom_and_crlf_supported():
    with pytest.raises(ValueError,match='Duplicate'):
        check(ref(),ref())
    assert review('\ufeff'+PRODUCTS.replace('\n','\r\n'),REF_HEADER+ref(),TODAY)['rows'][0]['days_to_supplied_end']==8


def test_input_limits():
    with pytest.raises(ValueError,match='size'):
        check(ref(),products='x'*(MAX_BYTES+1))
    with pytest.raises(ValueError,match='100'):
        check(ref(),products='vendor,model,release\n'+'\n'.join(f'Example,Model {i},1.0' for i in range(MAX_ROWS+1)))
    with pytest.raises(ValueError,match='100'):
        check(*(ref(source=f'Bulletin {i}') for i in range(MAX_ROWS+1)))


def web_form():
    today=datetime.now(timezone.utc).date()
    refs=REF_HEADER+ref(reported=today.isoformat(),until=(today+timedelta(days=10)).isoformat(),end=(today+timedelta(days=1)).isoformat())
    return {'csrf':'ux-csrf','products':PRODUCTS,'references':refs}


def test_web_admin_navigation_read_only_result(console,monkeypatch):
    def forbid(*a,**kw):
        pytest.fail('Unexpected device access or operation')
    monkeypatch.setattr(console.m,'_connect',forbid)
    token=console.session()
    assert PATH in console.request('GET','/compliance',token=token)[2]
    code,headers,body=console.request('GET',PATH,token=token)
    assert code==200 and headers.get('Cache-Control')=='no-store' and 'Products CSV' in body
    before=console.m.db.conn.total_changes
    audit=console.m.db.recent_audit()
    code,headers,body=console.request('POST',PATH,web_form(),token=token)
    assert code==200 and headers.get('Cache-Control')=='no-store'
    assert 'Before supplied support date' in body and 'Bulletin A' in body and '<td>Unknown</td>' in body
    assert 'Days to supplied end: 1' in body and console.m.db.conn.total_changes==before
    assert console.m.db.recent_audit()==audit


def test_web_auth_role_csrf_rejections(console):
    assert console.request('GET',PATH)[0]==303
    assert console.request('POST',PATH,web_form())[0]==303
    token=console.session('viewer','tester')
    assert PATH not in console.request('GET','/compliance',token=token)[2]
    assert console.request('GET',PATH,token=token)[0]==403
    assert console.request('POST',PATH,web_form(),token=token)[0]==403
    token=console.session()
    assert console.request('POST',PATH,dict(web_form(),csrf='bad'),token=token)[0]==403
    console.m.users.set_role('tester','viewer')
    assert console.request('GET',PATH,token=token)[0]==403
    assert console.request('POST',PATH,web_form(),token=token)[0]==403
    console.m.users.set_role('tester','admin');console.m.users.set_disabled('tester',True)
    assert console.request('POST',PATH,web_form(),token=token)[0]==403


def test_web_invalid_fields_query_and_input_size(console):
    token=console.session();form=web_form()
    assert console.request('GET',PATH+'?filter=bad',token=token)[0]==400
    assert console.request('POST',PATH+'?unexpected=1',form,token=token)[0]==400
    assert console.request('POST',PATH,dict(form,extra='x'),token=token)[0]==400
    assert console.request('POST',PATH,dict(form,products=[PRODUCTS,PRODUCTS]),token=token)[0]==400
    code,headers,body=console.request('POST',PATH,dict(form,products='private-marker<script>'),token=token)
    assert code==400 and 'private-marker' not in body and headers.get('Cache-Control')=='no-store'
    assert console.request('POST',PATH,dict(form,products='x'*(MAX_BYTES+1)),token=token)[0]==400
    assert console.request('POST',PATH,dict(form,products='x'*(MAX_REQUEST_BYTES+1)),token=token)[0]==413


def test_no_reference_available_never_infers_support():
    data=review(PRODUCTS,REF_HEADER,TODAY)
    assert data['reference_count']==0 and data['unmatched_reference_rows']==0
    assert data['rows'][0]['comparison']=='No exact supplied reference'
    assert data['rows'][0]['actual_support']=='Unknown'
