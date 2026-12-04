# Q2 live hook examples

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2026-12-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.16 / Compact Devices and Combined Topology Corrective RPM** (`2.0.0-67.16`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.16 packages compact device cards, connected networks in Combined device details, always-visible resolved Combined next-hop lines and FortiGate VRF/static-route parser repairs. It preserves Release 67.15 seven-day detail / thirty UTC+8-calendar-day daily monitoring history and prior security, Traffic and workflow repairs. **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](../../ROADMAP.md) and [AI_HANDOFF.md](../../AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

Copy only the hooks you intend to execute into a separate qualification-host hook directory, make them executable, and replace the fail-closed placeholder with environment-specific validation. Do not point the runner at this example directory as production evidence.

A hook receives:

- `NETCONFIG_Q2_GATE_ID`
- `NETCONFIG_Q2_REPO_ROOT`
- `NETCONFIG_Q2_RESULT_PATH`

Write only non-secret metrics to `NETCONFIG_Q2_RESULT_PATH`. Exit `0` for PASS, `20` for BLOCKED_ENVIRONMENT, `21` for NOT_RUN, and any other non-zero code for FAIL.
