"""Explicit report calendars; no saved historical calendar authority."""
from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from netconfig import site_business_calendar as cal, site_availability as site
from test_parity04_site_archive import console, _fresh, _retire
from test_site_collectors import setup


def stamp(day,h=0,m=0,zone="Asia/Taipei"):
    return datetime(2026,12,day,h,m,tzinfo=ZoneInfo(zone)).timestamp()


def test_weekday_holiday_makeup_and_overnight():
    a,b=stamp(11,20),stamp(14,8)
    result=cal.windows(a,b,"22:00","06:00",overnight=True,holidays="2026-12-12",makeup="2026-12-13")
    assert result==[(stamp(11,22),stamp(12)),(stamp(13,22),stamp(14,6))]
    assert cal.windows(stamp(12),stamp(13),"09:00","17:00",makeup="2026-12-12")==[(stamp(12,9),stamp(12,17))]
    assert cal.windows(stamp(12),stamp(12,3),"22:00","06:00",overnight=True)==[(stamp(12),stamp(12,3))]


@pytest.mark.parametrize("kwargs",[
    {"weekdays":"1,1"},{"weekdays":"0"},{"holidays":"2026-02-30"},
    {"holidays":"2026-12-12","makeup":"2026-12-12"},{"zone":"../UTC"},
    {"zone":"Unknown/Zone"},{"overnight":True},{"holidays":"2026-12-12,2026-12-12"}])
def test_invalid_calendar_rejected(kwargs):
    with pytest.raises(ValueError):
        cal.windows(stamp(11),stamp(14),"09:00","17:00",**kwargs)


def test_dst_and_timezone():
    tz=ZoneInfo("America/New_York")
    a=datetime(2026,3,8,0,tzinfo=tz).timestamp()
    b=datetime(2026,3,8,5,tzinfo=tz).timestamp()
    assert sum(y-x for x,y in cal.windows(a,b,"01:00","04:00",weekdays="7",zone="America/New_York"))==7200
    with pytest.raises(ValueError,match="nonexistent"):
        cal.windows(a,b,"02:00","04:00",weekdays="7",zone="America/New_York")
    a=datetime(2026,11,1,0,tzinfo=tz).timestamp()
    b=datetime(2026,11,1,5,tzinfo=tz).timestamp()
    with pytest.raises(ValueError,match="Ambiguous"):
        cal.windows(a,b,"01:00","04:00",weekdays="7",zone="America/New_York")


def test_clip_disjoint_and_unknown():
    assert cal.clip([(0,4,"UP"),(4,8,"UNKNOWN"),(8,12,"DOWN")],[(2,5),(7,10)])==[(2,4,"UP"),(4,5,"UNKNOWN"),(7,8,"UNKNOWN"),(8,10,"DOWN")]


def test_actual_site_projection_calendar_and_archive(console):
    m=console.m;_,ident,times=_fresh(m);a,b,c,d=times
    current=datetime.fromtimestamp(a,ZoneInfo("Asia/Taipei"))
    calendar=dict(weekdays="1,2,3,4,5,6,7",holidays="",makeup="",zone="Asia/Taipei",overnight=False)
    # Select the whole fixture interval; a 00:00–23:59 shift covers almost all days.
    # Use a UTC time zone offset chosen so the fixture lands well inside a shift.
    calendar["zone"]="UTC" if datetime.fromtimestamp(a,ZoneInfo("UTC")).hour<23 else "Asia/Taipei"
    raw=site.report(m,"branch",a,d,now=d,opening="00:00",closing="23:59",calendar=calendar)
    assert raw["business"]["seconds"]==raw["seconds"]
    assert raw["business"]["downtime_count"]==1
    assert raw["business"]["downtime"][0]["seconds"]==pytest.approx(d-c)
    _retire(m,d+8*86400)
    frozen=site.report(m,"branch",a,d,now=d+8*86400,opening="00:00",closing="23:59",calendar=calendar)
    assert frozen["business"]==raw["business"]
    calendar["holidays"]=datetime.fromtimestamp(a,ZoneInfo(calendar["zone"])).date().isoformat()
    closed=site.report(m,"branch",a,d,now=d+8*86400,opening="00:00",closing="23:59",calendar=calendar)
    assert closed["business"]["calendar_period_seconds"]==0 and closed["business"]["availability"] is None
    assert closed["business"]["downtime_count"]==0
    assert closed["seconds"]==raw["seconds"]


def test_web_explicit_calendar_permissions(console):
    m=console.m;m.settings["optional_availability_reports"]=True
    setup(console)
    url="/site-availability?site=branch&calendar=1&opening=22%3A00&closing=06%3A00&overnight=1&weekdays=1%2C2%2C3%2C4%2C5&zone=Asia%2FTaipei"
    assert console.request("GET",url,token=console.session("viewer"))[0]==403
    code,_,body=console.request("GET",url,token=console.session("admin"))
    assert code==200 and "Observed downtime within selected business calendar" in body and "Explicit calendar:" in body
    assert console.request("GET",url+"&holidays=wrong",token=console.session("admin"))[0]==400


def test_required_service_partition():
    rows=site.required_service([
        [(0,2,"UP"),(2,4,"UNKNOWN"),(4,8,"UP")],
        [(0,1,"UP"),(1,3,"DOWN"),(3,5,"UP"),(5,7,"PAUSED"),(7,8,"UP")],
    ],0,8)
    assert rows==[(0,1,"UP"),(1,3,"DOWN"),(3,4,"UNKNOWN"),(4,5,"UP"),(5,7,"UNKNOWN"),(7,8,"UP")]
    svc=site.service_metrics(rows,["a","b"])
    assert svc["seconds"]=={"UP":3.0,"DOWN":2.0,"UNKNOWN":3.0,"PAUSED":0.0}
    assert svc["availability"]==60 and svc["coverage"]==62.5
    assert svc["downtime_count"]==1
    with pytest.raises(ValueError):
        site.required_service([[(0,1,"UP"),(2,8,"UP")]],0,8)


def test_selected_service_and_target_actual_projection(console):
    m=console.m;_,ident,times=_fresh(m);a,b,c,d=times
    calendar=dict(weekdays="1,2,3,4,5,6,7",holidays="",makeup="",zone="UTC",overnight=False)
    if datetime.fromtimestamp(a,ZoneInfo("UTC")).hour==23:
        calendar["zone"]="Asia/Taipei"
    raw=site.report(m,"branch",a,d,now=d,required_sensors=[ident],report_target=99,report_coverage=1,opening="00:00",closing="23:59",calendar=calendar)
    svc=raw["required_service"]
    assert svc["seconds"]==raw["seconds"]
    assert svc["target"]==raw["report_target"]
    assert svc["downtime_count"]==1 and svc["business"]["downtime_count"]==1
    assert svc["target"]["status"]=="NOT_MET"
    with pytest.raises(ValueError):
        site.report(m,"branch",a,d,now=d,required_sensors=["not-a-member"])
    with pytest.raises(ValueError):
        site.report(m,"branch",a,d,now=d,required_sensors=[ident,ident])
    with pytest.raises(ValueError):
        site.report(m,"branch",a,d,now=d,report_target=99)
    _retire(m,d+8*86400)
    frozen=site.report(m,"branch",a,d,now=d+8*86400,required_sensors=[ident],report_target=99,report_coverage=1,opening="00:00",closing="23:59",calendar=calendar)
    assert frozen["required_service"]==svc
    from urllib.parse import urlencode
    url="/site-availability?"+urlencode(dict(site="branch",required_sensors=ident,report_target="99",report_coverage="1"))
    code,_,body=console.request("GET",url,token=console.session("admin"))
    assert code==200 and "Selected all-required service SLA" in body and "Selected service target:" in body
    assert console.request("GET",url,token=console.session("viewer"))[0]==403
