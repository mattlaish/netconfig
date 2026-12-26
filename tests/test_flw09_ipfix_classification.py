"""FLW-09 for IPFIX: ToS/DSCP, AS, interfaces and direction through the authorized D01 path."""
import struct
import time

import pytest

from netconfig import netflow_history as nh
from netconfig.ipfix_offline import OfflineIPFIXDecoder, IPFIXDecodeError
from netconfig.netflow import analyze_traffic
from test_d01_ipfix_integration import FIELDS, configured, ingest, manager, raw  # noqa: F401
from test_flw02_offline_ipfix import message, set_, template

CLASS = [(5, 1), (10, 4), (14, 2), (16, 4), (17, 4), (61, 1)]


def class_bytes(tos=0xB8, in_if=3, out_if=7, src_as=64512, dst_as=15169, direction=1):
    return struct.pack("!BIHIIB", tos, in_if, out_if, src_as, dst_as, direction)


def test_decoder_accepts_standard_classification_ies():
    p = OfflineIPFIXDecoder()
    rec, = p.decode(message(template(CLASS), set_(256, class_bytes()))).records
    assert dict(rec.fields) == {"ipClassOfService": 0xB8, "ingressInterface": 3, "egressInterface": 7,
                                "bgpSourceAsNumber": 64512, "bgpDestinationAsNumber": 15169, "flowDirection": 1}
    for bad in ([(5, 2)], [(61, 4)], [(16, 8)]):          # wrong widths still rejected
        with pytest.raises(IPFIXDecodeError):
            OfflineIPFIXDecoder().decode(message(template(bad)))


def test_authorized_session_carries_classification(manager):  # noqa: F811
    history = nh.FlowHistory(lambda: None)
    history._configured = True
    _, _, gate, col, key = configured(manager, history)
    now = int(time.time())
    assert ingest(col, template(FIELDS + CLASS), set_(256, raw() + class_bytes()), now=now)
    assert ingest(col, set_(256, raw() + class_bytes(tos=0, src_as=0, dst_as=0, in_if=0, out_if=0, direction=0)),
                  seq=1, now=now, clock=2)
    first, second = reversed(col.flows_for(key))
    assert (first["dscp"], first["src_as"], first["dst_as"], first["in_if"], first["out_if"], first["direction"]) == \
        (46, 64512, 15169, 3, 7, "egress")
    assert second["dscp"] == 0 and second["direction"] == "ingress"
    assert not {"src_as", "dst_as", "in_if", "out_if"} & set(second)      # 0 = unknown, dropped
    assert "dscp" not in first["ipfix_provenance"]                         # classification is not provenance
    pending = list(history._pending)
    assert pending[0]["dscp"] == 46 and pending[0]["src_as"] == 64512 and history.status()["rejected"] == 0
    c = analyze_traffic(col.flows_for(key), now=now, window_seconds=3600)["classification"]
    assert c["reported"]["dscp"] == 2 and c["reported"]["as"] == 1


def test_profiles_without_classification_still_accepted(manager):  # noqa: F811
    _, _, gate, col, key = configured(manager)
    assert ingest(col, template(FIELDS), set_(256, raw()))
    flow, = col.flows_for(key)
    assert "dscp" not in flow and gate.counts["format_rejected"] == 0
