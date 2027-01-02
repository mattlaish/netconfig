# R67 LIVE_RC hook contract

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) and adds the R67.17 qualification runner; no 67.17 RPM has been built. Release 67.16 remains the last packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](../../ROADMAP.md) and [AI_HANDOFF.md](../../AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

These fixed-name hooks are examples only. They deliberately return `20` (`BLOCKED_ENVIRONMENT`) until an independent operator replaces each body with a bounded test for the named production gate. R67 accepts live execution only with `NETCONFIG_R67_LIVE_RC=1`; exit `0` means PASS, `20` means BLOCKED_ENVIRONMENT, `21` means NOT_RUN, and any other non-zero exit means FAIL.

Every hook receives `NETCONFIG_R67_GATE_ID`, `NETCONFIG_R67_RESULT_PATH`, `NETCONFIG_R67_REPO_ROOT`, and `NETCONFIG_R67_CANDIDATE_SHA256`. Evidence is valid only for that exact candidate fingerprint. Any source/package change invalidates prior R67 live evidence.
