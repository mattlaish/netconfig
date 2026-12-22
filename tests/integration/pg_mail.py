"""Test helper: route PostgreSQL delivery's classified send through send_mail.

Native tests fake SMTP by patching mailer.send_mail. PostgreSQL delivery calls
mailer.send_mail_outcome; this maps a faked (ok, msg) to ACCEPTED/UNKNOWN,
looking send_mail up at call time so later patches still apply.
"""
from netconfig import mailer


def route_outcome_through_send_mail(monkeypatch):
    def outcome(*args, **kwargs):
        ok, msg = mailer.send_mail(*args, **kwargs)
        return (mailer.ACCEPTED if ok else mailer.UNKNOWN), msg
    monkeypatch.setattr(mailer, 'send_mail_outcome', outcome)
