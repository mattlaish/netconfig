"""SITE-14: Site agent version compatibility, payload admission, and retirement."""
from __future__ import annotations

import re

_SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
_VALID_DISPOSITIONS = frozenset({"drain", "export", "discard_with_audit"})
_BLOCKED_STATES = frozenset({"RETIRED", "DECOMMISSIONED"})


def parse_version(version: str) -> tuple[int, int, int] | None:
    """Parse strict ``major.minor.patch`` (optional leading ``v``) version string."""
    m = _SEMVER_RE.match(str(version or "").strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def check_compatibility(agent_version: str, min_version: str, max_version: str) -> dict:
    """Evaluate agent version against an inclusive [min_version, max_version] window."""
    parsed = parse_version(agent_version)
    if parsed is None:
        return {"compatible": False, "reason": "INVALID_VERSION", "version": str(agent_version or "")}
    min_v = parse_version(min_version)
    max_v = parse_version(max_version)
    if min_v is None or max_v is None or min_v > max_v:
        return {"compatible": False, "reason": "INVALID_POLICY_WINDOW", "version": str(agent_version)}
    if parsed < min_v:
        return {"compatible": False, "reason": "TOO_OLD", "version": str(agent_version)}
    if parsed > max_v:
        return {"compatible": False, "reason": "TOO_NEW", "version": str(agent_version)}
    return {"compatible": True, "reason": "COMPATIBLE", "version": str(agent_version)}


def admit_agent_payload(
    agent_id: str,
    agent_version: str,
    payload: dict,
    *,
    min_version: str = "1.0.0",
    max_version: str = "2.99.99",
    state: str = "ACTIVE",
) -> dict:
    """Reject payloads from retired/decommissioned or incompatible agent versions."""
    st = str(state or "ACTIVE").upper()
    if st in _BLOCKED_STATES:
        return {
            "accepted": False,
            "agent_id": str(agent_id),
            "reason": f"AGENT_{st}",
            "payload_schema": str((payload or {}).get("schema") or ""),
        }
    compat = check_compatibility(agent_version, min_version, max_version)
    if not compat["compatible"]:
        return {
            "accepted": False,
            "agent_id": str(agent_id),
            "reason": compat["reason"],
            "payload_schema": str((payload or {}).get("schema") or ""),
        }
    if not isinstance(payload, dict) or not payload.get("schema"):
        return {
            "accepted": False,
            "agent_id": str(agent_id),
            "reason": "MISSING_SCHEMA",
            "payload_schema": "",
        }
    return {
        "accepted": True,
        "agent_id": str(agent_id),
        "reason": "ACCEPTED",
        "payload_schema": str(payload.get("schema")),
    }


def plan_retirement(agent_id: str, pending_results: list[dict], *, disposition: str) -> dict:
    """Plan agent retirement with explicit handling of unsent results.

    Refuses to proceed unless ``disposition`` is one of ``drain``, ``export``,
    or ``discard_with_audit`` so unsent evidence is never silently dropped.
    """
    disp = str(disposition or "").strip().lower()
    if disp not in _VALID_DISPOSITIONS:
        raise ValueError(f"Invalid unsent-result disposition: {disposition!r}")
    pending = list(pending_results or [])
    return {
        "agent_id": str(agent_id),
        "next_state": "RETIRED",
        "disposition": disp,
        "pending_count": len(pending),
        "requires_audit": disp == "discard_with_audit" or len(pending) > 0,
        "pending_ids": [str(r.get("id") or "") for r in pending if isinstance(r, dict)],
    }


def apply_retirement(
    state: str,
    confirm_plan_sha256: str,
    agent_id: str,
    pending_results: list[dict],
    *,
    disposition: str,
    retire_fn=None,
) -> dict:
    """Validate retirement disposition and delegate to ``r8_collector_retirement.retire``.

    Blocks ``drain`` or ``export`` while unsent results are still pending so data
    is never abandoned; only ``discard_with_audit`` may proceed with pending items.
    """
    plan = plan_retirement(agent_id, pending_results, disposition=disposition)
    if plan["pending_count"] > 0 and plan["disposition"] in {"drain", "export"}:
        raise ValueError(
            f"Cannot retire {agent_id} with {plan['pending_count']} pending result(s) "
            f"under disposition={plan['disposition']!r}; finish {plan['disposition']} or use 'discard_with_audit'."
        )
    if retire_fn is None:
        from . import r8_collector_retirement
        retire_fn = r8_collector_retirement.retire
    outcome = retire_fn(state, confirm_plan_sha256)
    return {"plan": plan, "outcome": outcome, "applied": True}
