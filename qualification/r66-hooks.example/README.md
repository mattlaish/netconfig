# R66 LIVE_SUPPORT hooks

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2026-12-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.16 / Compact Devices and Combined Topology Corrective RPM** (`2.0.0-67.16`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.16 packages compact device cards, connected networks in Combined device details, always-visible resolved Combined next-hop lines and FortiGate VRF/static-route parser repairs. It preserves Release 67.15 seven-day detail / thirty UTC+8-calendar-day daily monitoring history and prior security, Traffic and workflow repairs. **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](../../ROADMAP.md) and [AI_HANDOFF.md](../../AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

These fixed-name hooks are examples only and intentionally non-executable. A designated supportability qualification environment may copy them to a private hook directory, implement each exact drill, mark them executable, and run `packaging/r66-qualify.sh ... --live --hook-dir DIR` with `NETCONFIG_R66_LIVE_SUPPORT=1`.

Exit `0` only with real target evidence, `20` for `BLOCKED_ENVIRONMENT`, and `21` for `NOT_RUN`. Write bounded machine-readable metrics to `$NETCONFIG_R66_RESULT_PATH`. Local/SQLite/simulated evidence must never return a live PASS. Hooks must not emit credentials, bearer tokens, communities, private keys, or raw secret-bearing configuration.
