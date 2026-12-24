"""Retry-safety classification of whole-envelope SMTP sends (no network)."""
import smtplib
import pytest
from netconfig import mailer

SETTINGS = {"smtp_host": "smtp.example.test", "smtp_port": 25, "smtp_from": "n@example.test",
            "smtp_to": "a@example.test,b@example.test", "smtp_starttls": False}


def factory(fail_at=None, exc=None, refused=None):
    class Fake:
        def __init__(self, host, port, timeout=None):
            if fail_at == "connect":
                raise exc
        def ehlo(self):
            if fail_at == "ehlo":
                raise exc
        def login(self, *a):
            pass
        def send_message(self, msg):
            if fail_at == "send":
                raise exc
            return refused or {}
        def quit(self):
            pass
    return Fake


@pytest.mark.parametrize("fail_at,exc,expected", [
    ("connect", ConnectionRefusedError("refused"), mailer.NOT_SENT),
    ("connect", TimeoutError("connect timeout"), mailer.NOT_SENT),
    ("ehlo", smtplib.SMTPHeloError(421, b"busy"), mailer.NOT_SENT),
    ("send", smtplib.SMTPSenderRefused(451, b"try later", "n@example.test"), mailer.NOT_SENT),
    ("send", smtplib.SMTPSenderRefused(550, b"no", "n@example.test"), mailer.REJECTED),
    ("send", smtplib.SMTPRecipientsRefused({"a@example.test": (450, b"later"), "b@example.test": (550, b"no")}), mailer.NOT_SENT),
    ("send", smtplib.SMTPRecipientsRefused({"a@example.test": (550, b"no"), "b@example.test": (551, b"no")}), mailer.REJECTED),
    ("send", smtplib.SMTPDataError(451, b"queue full"), mailer.NOT_SENT),
    ("send", smtplib.SMTPDataError(554, b"rejected"), mailer.REJECTED),
    ("send", smtplib.SMTPServerDisconnected("lost during data"), mailer.UNKNOWN),
    ("send", TimeoutError("timeout during data"), mailer.UNKNOWN),
])
def test_outcome_classification(fail_at, exc, expected):
    outcome, _ = mailer.send_mail_outcome(SETTINGS, "s", "b", _smtp=factory(fail_at, exc))
    assert outcome == expected


def test_accepted_partial_and_unconfigured():
    assert mailer.send_mail_outcome(SETTINGS, "s", "b", _smtp=factory())[0] == mailer.ACCEPTED
    partial = factory(refused={"b@example.test": (550, b"no")})
    assert mailer.send_mail_outcome(SETTINGS, "s", "b", _smtp=partial)[0] == mailer.PARTIAL
    assert mailer.send_mail_outcome(dict(SETTINGS, smtp_host=""), "s", "b")[0] == mailer.NOT_SENT


def test_legacy_send_mail_unchanged():
    assert mailer.send_mail(SETTINGS, "s", "b", _smtp=factory("send", smtplib.SMTPServerDisconnected("x")))[0] is False
    assert mailer.send_mail(SETTINGS, "s", "b", _smtp=factory())[0] is True
