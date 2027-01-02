# R64 — Security Hardening & Independent Abuse Testing

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

Status: **IMPLEMENTED_TESTING_DEFERRED**.

R64 hardens existing NetConfig boundaries without adding device-write authority or a new Monitoring / Correlation / Change-Planning slice. MC-11 remains final and its candidate what-if path remains read-only.

Implemented local hardening includes bounded login-throttle identity cardinality; bounded/expiring web sessions with authoritative per-request user-role, disable, and password-reset revalidation; strict request framing and body limits; bounded multipart MIB uploads; generic external 500 responses; public-Microsoft-cloud OAuth authority pinning, tenant validation, redirect refusal and response limits; and streaming signed-archive verification that rejects non-file/non-directory members before dangerous archive materialization.

The fixed-hook R64 campaign separates `LOCAL_REGRESSION`, `LOCAL_ABUSE`, and `LIVE_ABUSE`. Local evidence is not an independent production security assessment. `production_security_claim` can become true only when every required `LIVE_ABUSE` gate passes on the designated target environment. The runner never promotes the release to TESTED or RELEASED.

## Historical R64 verification evidence

Source-tree regression: **498 collected / 484 PASS / 14 SKIP / 0 FAIL**. R64 focused: **21/21 PASS**. MC-11 focused: **12/12 PASS**. Security/compatibility focused set: **102 PASS / 1 expected no-.git SKIP / 0 FAIL**. Initial selected R64 campaign: **6 local PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_ABUSE PASS**; `production_security_claim=false`. The runner all-local nested full-regression invocation exceeded the surrounding execution envelope, so the full regression was executed separately with the same deterministic five-group partition and recorded in the evidence bundle; this does not change its `LOCAL_REGRESSION` class.
