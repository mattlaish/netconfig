"""SITE-05: Strict allowlisted remote read-only SSH config/route collection.

Only fixed, driver-declared read-only commands are permitted. Arbitrary shell
commands, metacharacters, and unknown platforms are rejected before dispatch.
"""
from __future__ import annotations

import re

# Fixed allowlist derived strictly from read-only show/display/get commands.
ALLOWLIST: dict[str, frozenset[str]] = {
    "cisco_ios": frozenset({
        "show running-config",
        "show ip interface brief",
        "show ip route",
        "show version",
    }),
    "cisco_nxos": frozenset({
        "show running-config",
        "show ip interface brief vrf all",
        "show ip route vrf all",
        "show version",
    }),
    "arista_eos": frozenset({
        "show running-config",
        "show ip interface brief",
        "show ip route vrf all",
        "show version",
    }),
    "aruba_aoscx": frozenset({
        "show running-config",
        "show ip interface brief",
        "show ip route",
        "show version",
    }),
    "hp_comware": frozenset({
        "display current-configuration",
        "display ip interface brief",
        "display ip routing-table",
        "display version",
    }),
    "juniper_junos": frozenset({
        "show configuration",
        "show interfaces terse",
        "show route terse",
        "show version",
    }),
    "fortigate_fortios": frozenset({
        "show full-configuration",
        "get system interface",
        "get router info routing-table all",
        "get system status",
    }),
    "mikrotik_routeros": frozenset({
        "/export terse",
        "/ip/address/print detail without-paging",
        "/ip/route/print detail without-paging",
        "/system/resource/print",
    }),
}

_SHELL_META_RE = re.compile(r"[;&|`$\n\r<>]")


def _norm_platform(platform: str) -> str:
    key = str(platform or "").strip().lower()
    return {
        "fortigate": "fortigate_fortios",
        "fortios": "fortigate_fortios",
        "fortinet_fortigate": "fortigate_fortios",
        "comware": "hp_comware",
    }.get(key, key)


def allowed_commands(platform: str) -> list[str]:
    """Return sorted read-only commands permitted for a platform."""
    return sorted(ALLOWLIST.get(_norm_platform(platform), frozenset()))


def validate_command(platform: str, command: str) -> tuple[bool, str]:
    """Validate that (platform, command) matches the exact read-only allowlist."""
    plat = _norm_platform(platform)
    if plat not in ALLOWLIST:
        return False, f"unsupported_platform:{plat or 'empty'}"
    cmd = str(command or "").strip()
    if not cmd:
        return False, "empty_command"
    if cmd in ALLOWLIST[plat]:
        return True, ""
    if _SHELL_META_RE.search(cmd):
        return False, "shell_metacharacter_rejected"
    return False, f"command_not_allowlisted:{cmd}"


def collect_readonly(platform: str, command: str, *, runner=None, target: str = "") -> dict:
    """Execute one allowlisted read-only command via an explicit runner.

    When ``runner`` is omitted, returns ``status='unsupported'`` honestly
    rather than claiming live SSH collection succeeded.
    """
    plat = _norm_platform(platform)
    cmd = str(command or "").strip()
    ok, reason = validate_command(plat, cmd)
    if not ok:
        return {
            "status": "rejected",
            "platform": plat,
            "target": str(target or ""),
            "command": cmd,
            "output": "",
            "error": reason,
        }
    if runner is None:
        return {
            "status": "unsupported",
            "platform": plat,
            "target": str(target or ""),
            "command": cmd,
            "output": "",
            "error": "no_ssh_runner_configured",
        }
    try:
        output = runner(plat, cmd)
    except Exception as exc:
        return {
            "status": "error",
            "platform": plat,
            "target": str(target or ""),
            "command": cmd,
            "output": "",
            "error": f"{type(exc).__name__}:{str(exc)[:200]}",
        }
    return {
        "status": "ok",
        "platform": plat,
        "target": str(target or ""),
        "command": cmd,
        "output": str(output or ""),
        "error": "",
    }


MAX_OUTPUT = 64 * 1024


def device_runner(manager, device_name):
    """Runner for one managed device over the controller's normal SSH collection path.

    The command has already matched this platform's fixed list; ``manager.run``
    applies the common read-only rule again (no chaining, no configuration).
    Output is scrubbed of secrets and capped before anyone sees it.
    """
    from .scrub import scrub

    def run(platform, command):
        out = manager.run(device_name, command)
        text = scrub(str(out or ""))
        return text if len(text) <= MAX_OUTPUT else text[:MAX_OUTPUT] + "\n[output truncated]"
    return run


def run_on_device(manager, device_name, command):
    """Check and run one allowed read-only command on a managed device (SITE-05)."""
    dev = manager.inv.get(device_name) if device_name else None
    if dev is None:
        return {"status": "rejected", "platform": "", "target": str(device_name or ""), "command": str(command or ""),
                "output": "", "error": "unknown_device"}
    platform = _norm_platform(dev.get("platform"))
    ok, reason = validate_command(platform, command)
    if not ok:
        return {"status": "rejected", "platform": platform, "target": device_name, "command": str(command or "").strip(),
                "output": "", "error": reason}
    if hasattr(manager, "vault_ready") and not manager.vault_ready():
        return {"status": "error", "platform": platform, "target": device_name, "command": str(command).strip(),
                "output": "", "error": "vault_locked"}
    return collect_readonly(platform, command, runner=device_runner(manager, device_name), target=device_name)
