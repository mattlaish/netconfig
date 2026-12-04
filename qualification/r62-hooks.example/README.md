# R62 live PostgreSQL hooks

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2026-12-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.16 / Compact Devices and Combined Topology Corrective RPM** (`2.0.0-67.16`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.16 packages compact device cards, connected networks in Combined device details, always-visible resolved Combined next-hop lines and FortiGate VRF/static-route parser repairs. It preserves Release 67.15 seven-day detail / thirty UTC+8-calendar-day daily monitoring history and prior security, Traffic and workflow repairs. **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](../../ROADMAP.md) and [AI_HANDOFF.md](../../AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

Copy this directory outside the source tree and replace only the fixed hook bodies on the controlled qualification target. Hooks receive `NETCONFIG_R62_GATE_ID`, `NETCONFIG_R62_RESULT_PATH`, and `NETCONFIG_R62_REPO_ROOT`. Exit 0=PASS, 20=BLOCKED_ENVIRONMENT, 21=NOT_RUN, any other code=FAIL. Never place credentials in result JSON or stdout/stderr.
