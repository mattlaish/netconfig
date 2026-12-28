"""ADP-09: verified OCSP/CRL revocation for implicit-TLS mail and LDAPS checks."""
import shutil
import ssl

import pytest
from cryptography.hazmat.primitives import serialization

from netconfig import ldap_adapter as ldap, mail_adapter as mail
from test_adp09_tls_revocation import PKI, _pem, pki  # noqa: F401
from test_adp17_ldap_checks import done, entry, serve as ldap_serve
from test_adp18_mail_checks import serve as mail_serve

IMAP = [(None, "* OK imaps ready\r\n"), ("a2", "* BYE\r\n")]


def context(p):
    chain = p.tmp / "srv-chain.pem"
    chain.write_bytes(_pem(p.leaf) + _pem(p.inter))
    key = p.tmp / "srv-key.pem"
    key.write_bytes(p.lk.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                       serialization.NoEncryption()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(chain, key)
    return ctx


def imaps(port):
    row = mail.collect({"kind": "mail", "host": "localhost", "target": f"imaps/{port}", "expected": "imaps"})
    return row, mail.validate(row, "imaps")


def ldaps(port):
    row = ldap.collect({"kind": "ldap", "host": "localhost", "target": f"ldaps/{port}", "expected": "ldaps"})
    return row, ldap.validate(row, "ldaps")


def test_mail_good_and_revoked(pki):  # noqa: F811
    port, _ = mail_serve(IMAP, tls=context(pki))
    row, values = imaps(port)
    assert row["status"] == "ok" and row["detail"] == "starttls=n/a; tls=verified; rev=good"
    assert values["tls_verified"] is True
    pki.revoked = True
    shutil.rmtree(pki.tmp / "home", ignore_errors=True)       # drop the cached "good" answer
    port, _ = mail_serve(IMAP, tls=context(pki))
    row, values = imaps(port)
    assert row["status"] == "tls_unverified" and row["detail"] == "starttls=n/a; tls=revoked; rev=revoked"
    assert values["tls_verified"] is False and mail.availability(row["status"]) == "up"


def test_ldaps_revoked_and_unknown(pki):  # noqa: F811
    pki.revoked = True
    port, _ = ldap_serve(entry() + done(), tls=context(pki))
    row, values = ldaps(port)
    assert row["status"] == "tls_unverified" and row["detail"].endswith("tls=revoked; rev=revoked")
    assert values["tls_verified"] is False


def test_unreachable_ca_is_unknown_not_a_failure(pki):  # noqa: F811
    pki.ocsp_down = True
    pki.crl_body = b"garbage"
    port, _ = mail_serve(IMAP, tls=context(pki))
    row, _ = imaps(port)
    assert row["status"] == "ok" and row["detail"].endswith("tls=verified; rev=unknown")


@pytest.mark.parametrize("detail, status", [
    ("starttls=n/a; tls=verified; rev=revoked", "ok"),       # revoked must say tls=revoked
    ("starttls=n/a; tls=revoked", "tls_unverified"),          # and carry rev=revoked
    ("starttls=n/a; tls=revoked; rev=revoked", "ok"),         # revoked is never ok
    ("starttls=n/a; tls=unverified; rev=good", "tls_unverified"),
])
def test_validation_rejects_contradictions(detail, status):
    with pytest.raises(ValueError):
        mail.validate({"kind": "mail", "target": "imaps/993", "status": status, "value": 3.0, "detail": detail}, "imaps")


def test_old_rows_without_revocation_still_validate():
    old = {"kind": "mail", "target": "imaps/993", "status": "ok", "value": 3.0, "detail": "starttls=n/a; tls=verified"}
    assert mail.validate(old, "imaps")["tls_verified"] is True
    old_ldap = {"kind": "ldap", "target": "ldaps/636", "status": "ok", "value": 3.0,
                "detail": "result=0; versions=3; contexts=1; starttls=n/a; tls=verified"}
    assert ldap.validate(old_ldap, "ldaps")["tls_verified"] is True
