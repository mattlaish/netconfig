"""Persistable per-channel confirmation; never advances on a read or missing data."""

RANK = {"OK": 0, "UNKNOWN": 1, "WARNING": 2, "CRITICAL": 3}
THRESHOLDS = ("warning_above", "warning_below", "critical_above", "critical_below")


def advance(definitions, values, limits, raw_states, previous, now, max_gap, base_states=None):
    previous = previous or {}
    last = previous.get("last_ts")
    continuous = last is not None and 0 <= now - last <= max_gap
    old_channels = previous.get("channels", {})
    channels, states, candidates, pending = {}, {}, {}, {}
    for definition in definitions:
        key = definition["id"]
        rules = limits.get(key, {})
        old = old_channels.get(key, {})
        confirmed = old.get("confirmed", "UNKNOWN")
        # An expired healthy baseline cannot be presented as current health
        # while a newly observed breach is still awaiting confirmation.
        if not continuous and confirmed == "OK":
            confirmed = "UNKNOWN"
        # Recovery margins belong to confirmed alarms, not to brief spikes
        # still awaiting their trigger time.
        latches = {
            k: v
            for k, v in old.get("latches", {}).items()
            if RANK[confirmed] >= (RANK["CRITICAL"] if k.startswith("critical") else RANK["WARNING"])
        }
        confirmed_latches = dict(latches)
        value = values[key]
        candidate = raw_states[key]
        if candidate != "UNKNOWN" and definition["type"] == "number":
            active = {}
            hysteresis = rules.get("hysteresis", 0)
            for threshold in THRESHOLDS:
                if threshold not in rules:
                    continue
                bound = rules[threshold]
                latched = latches.get(threshold, False)
                if threshold.endswith("_above"):
                    active[threshold] = value > (bound - hysteresis if latched else bound)
                else:
                    active[threshold] = value < (bound + hysteresis if latched else bound)
            latches = active
            candidate = (
                "CRITICAL"
                if any(v for k, v in active.items() if k.startswith("critical"))
                else ("WARNING" if any(active.values()) else "OK")
            )
            # Numeric lookup severity is separate from threshold hysteresis.
            # Recomputing thresholds alone must not turn a mapped fault OK.
            if definition.get("lookup"):
                mapped = definition["lookup"].get(str(value), "UNKNOWN")
                candidate = max((candidate, mapped), key=RANK.get)
        if candidate!="UNKNOWN" and base_states:
            candidate=max((candidate,base_states.get(key,"OK")),key=RANK.get)
        candidates[key] = candidate
        state = dict(confirmed=confirmed, latches=latches)
        if candidate == "UNKNOWN":
            # A missing check interrupts both timers, but cannot clear an alarm
            # latch or satisfy its recovery condition.
            states[key] = "UNKNOWN"
            if confirmed == "OK":
                state["confirmed"] = "UNKNOWN"
        elif candidate == confirmed:
            state["confirmed"] = candidate
            states[key] = candidate
        else:
            improving = candidate == "OK" or (confirmed != "UNKNOWN" and RANK[candidate] < RANK[confirmed])
            seconds = rules.get("recovery_seconds" if improving else "trigger_seconds", 0)
            same = continuous and old.get("pending_status") == candidate
            since = old["pending_since"] if same else now
            count = old.get("pending_count", 0) + (now != last) if same else 1
            elapsed = max(0, now - since)
            if seconds == 0 or (count >= 2 and elapsed >= seconds):
                state["confirmed"] = candidate
                states[key] = candidate
            else:
                state.update(pending_status=candidate, pending_since=since, pending_count=count)
                # Do not release a confirmed recovery margin until recovery
                # itself is confirmed. Leaving the safe band cancels the wait.
                state["latches"] = confirmed_latches
                states[key] = confirmed
                pending[key] = dict(
                    status=candidate,
                    since=since,
                    observed_seconds=elapsed,
                    required_seconds=seconds,
                    samples=count,
                )
        channels[key] = state
    return dict(
        last_ts=now,
        channels=channels,
        states=states,
        candidates=candidates,
        raw_states=raw_states,
        pending=pending,
    )
