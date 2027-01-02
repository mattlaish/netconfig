# 2026-12-10 development checkpoint — PARITY-03 typed rollout and scheduled maintenance

Exact direct parent: 754-file Policy-Presets-Reviewed-Restore SHA-256 `11ceac16cb11aebf8601f76c4f38e175a03654e3507caca679be39f44961808b`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Owner-authorized original PARITY-03 continuation. Actual reviewed central Service Channel policy snapshot rollout (HIE-06/07/08), finite future/weekly group maintenance with explicit IANA zone and DST refusal (HIE-05/08 and original PAU-04 overlap), and passive managed chassis alias conflict refusal (DSC-04). See `PARITY03_TYPED_ROLLOUT_SCHEDULED_MAINTENANCE.md`. Snapshot rollout is NOT continuous inheritance; no automatic policy expansion, credentials or device authority change. No new network discovery or credential use. Original HIE-01–08/DSC residuals, PAU/SLA and all 160 capabilities/15 groups/11 stages retained, formal register byte-identical. PARITY-03 remains active PARTIAL; PAU-04 partial source progress, not formal closure or full PARITY-04 advance. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No product version/stage, Git/RPM/deployment or native migration. Source-only; no matching installer. Exact final verification is detached. Future source/deployment authorization remains explicit.

---

# 2026-12-10 current development checkpoint — PARITY-03 policy inheritance and reviewed recovery

Direct parent: exact 752-file Inheritance-Discovery `9aa906d31e37bc8c3db763f29a00f5e0d17fccba23d0c4bac8c906b29849a10c`. The previous interrupted worktree is preserved and extended; PARITY-03 remains active PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual central Link quiet-period hierarchy, reviewed fixed group maintenance, six disabled credential-free starter snapshots, reference-only credential preflight, reviewed MAC conflict refusal, field-selective policy edits and latest-revision exact-state reviewed restore. Group maintenance cancels on device identity or Site authority change. See `PARITY03_POLICY_PRESETS.md` for exact limits and residuals. Current test results are detached. Original 160/15/11, acceptance, formal register and R8 runtime/SITE04 remain unchanged. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Remaining HIE-01–08 and DSC-02/03/04/07/08/09/10: full layers/credentials, recipients/on-call, maintenance/dependency merging, typed limits, labels/monitor combinations, broader recovery, multi-protocol identities, full presets, real credential tests, periodic discovery. PARITY-01/02 residuals and PARITY-04+ retained. Native 0/16 NOT_RUN; full regression NOT_RUN; all release flags false. No actual device probes, native PostgreSQL migration, Git, RPM, deployment or version/stage change. No matching new installer. Future source/deployment authorization remains explicit.

---

# SITE-04 approved R8 local quarantine and owner storage observation — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact parent: 699-file Checkpoint-Distribution-OCF, SHA-256 `7957e898a0f38edf15e81adb188c369de6b7f854575743d61609c1305404e9c4`. All six approved R6/R8 decisions retained for source development only. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance and known defects retained. R1/R2 retained, R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 unqualified. Native gates 0/16 PASS / NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new stage, deployment or live platform action.

## Actual source

New `netconfig.r8_quarantine` explicit stale-host local lifecycle operation. Existing Manager external profile block, OCF custody-ready, transfer, publisher, reader, NX-API and all other runtime files unchanged. Trusted operator must maintain the target as a drained Pacemaker standby and exclude concurrent administrators; no competing placement engine. Requires root, absolute protected custody directory mode 0700 outside enrolled shared storage and all product restore scope, trusted ancestors, existing checkpoint and ocf-config.json, no unresolved custody operation, separately approved exact SHA-256 of canonical root-only quarantine-plan.json. Plan exact fields schema=1, node, active_owner, boot_id, checkpoint_sha256, postgres_unit (only postgresql.service or postgresql-NNN.service), vg_uuid, lv_uuid, mountpoint. Both UUIDs use LVM UUID format. Platform custodian maps this exact plan to the committed recovery target, expected storage and database identity; existing opaque identity hashes do not themselves specify LVM IDs. Requires current exact committed record and same-revision audit, matching configured owner/DB/storage/plan, current owner different from local target, real local boot identity and crm_node --name, quorate clean online explicit standby, zero resources reported and no resource placement on local node, stonith-enabled=true, no-quorum-policy=stop and maintenance-mode=false. STONITH configuration/report is NOT physical fencing evidence. Uses current protected checkpoint and read-only mTLS; no epoch changes.

Observe effective `lvm systemid` equal to local uname and Pacemaker node (narrow approved profile constraint), `lvs --foreign --reportformat json` exact VG/LV UUID, foreign VG system ID equal to committed owner, inactive LV, no corresponding device-mapper UUID even with internal-layer suffix, no enrolled mount or descendant mount in PID1 mount namespace. Requires exact PostgreSQL unit already persistently masked/inactive with no main/control PID, cgroup or pending job. Does not modify PostgreSQL, CIB, LVM, storage or fences. Missing or unfamiliar native output HOLD; no fallback. Local kernel evidence does not exclude raw block access, other namespaces/hosts or other DB processes.

Persist exclusive root-only fsynced epoch-specific intent with exact approved plan before masking. Fixed shipped writer units only: netconfig-backup.timer first, netconfig-backup.service, netconfig-web.service, netconfig-site.service. Fixed absolute systemctl command `mask --now`, no shell and no ambient CIB/LVM/systemd environment overrides. Exact reported unit identity/properties and no pending job required; unexpected targets HOLD. Before each mask recheck current custody, standby, storage and PostgreSQL conditions. After each mask verify persistent masked/inactive state, no reported cgroup/pending job and zero service PIDs. Final re-observation and fresh remote custody validation before durable write-once local receipt. Exact retry can finish partial mask operation, skipping already verified masks. No automatic undo, unmask, start, rejoin, credential rotation, service registration, CIB edit or fencing. Prior exact receipt alone does not substitute for fresh observations. Return local_quarantine_observed, all_writer_exclusion=false, writer_admission=false, fencing_verified=false, ha_rejoin_authorized=false. Command failures, partial changes, conflicting/corrupt intent/receipt or timeout HOLD. Intent/receipt per epoch/boot; another plan same epoch is refused, manual independent reconciliation required. No automatic recovery of corrupt evidence. Application profile remains disabled; local NetConfig units masking is not all-writer exclusion. Only the named PostgreSQL unit and four shipped units are measured; direct clients, older/unmanaged binaries, other DB instances and remote device credentials remain separate obligations.

`--observe-owner` read-only companion obtains canonical owner-observation-plan.json using same schema and independent exact digest, requires matching current owner and boot, local non-standby clean quorate member with positive reported resource count; verifies observed VG system ID and exact active LV UUID, LVM kernel major/minor, exact kernel device-mapper UUID, a single full-root writable XFS mount of the enrolled device (no alias/child/stacked mount), and stat device identity. Repeats custody, local role and storage observation; changed readings HOLD. Returns local_owner_storage_observed, all authority flags false. No claim that resource count proves actual Pacemaker group placement, that the named database is running/qualified, that another host cannot write, or that custody record's opaque storage identity is self-derived. Evidence is local and point-in-time, not independent physical attestation. Custodian mapping and independent fencing remain mandatory. Do not use either observation as automatic writer admission or rejoin authorization.

CLI source-only contract: `python -m netconfig.r8_quarantine --state <protected-dir> --confirm-plan-sha256 <exact-approved-digest>` changes only the four local shipped units when all prerequisites hold. `--observe-owner` is read-only. These are not deployment instructions or permission to invoke on any real host. No live invocation performed. Fixed executable paths /usr/sbin/crm_node, crm_mon, lvs, lvm and /usr/bin/systemctl; each command 10s timeout; CLI 180s alarm, not a guarantee against uninterruptible OS I/O or outstanding systemd jobs after client timeout. Captured trusted local command output checked against 1 MiB per stream after execution (not a streaming memory cap). Conservative exact parsers may refuse native variations, nonmatching node/hostname/system IDs, unavailable foreign LV metadata, or inactive/masked unit state formats. Native EL/Pacemaker/systemd/LVM compatibility NOT_RUN; actual fencing, independent physical storage exclusivity, cluster-managed service start/stop ordering, application/database writer admission, remote credential exclusion, controlled stale-host rejoin, and independent-primary recovery remain OPEN. No automatic failback. Existing protected checkpoint infrastructure and external operational custody prerequisites unchanged.

Specifications (not native evidence): Pacemaker XML status examples and schema: https://bugzilla.redhat.com/show_bug.cgi?id=1985981 ; systemd properties and mask semantics: https://www.freedesktop.org/software/systemd/man/256/systemctl.html and https://www.freedesktop.org/software/systemd/man/252/org.freedesktop.systemd1.html ; LVM system IDs: https://man7.org/linux/man-pages/man7/lvmsystemid.7.html ; HA-LVM and XFS: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/configuring_and_managing_high_availability_clusters/managing-cluster-resources ; LVM field semantics: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/7/html/logical_volume_manager_administration/selection_fields ; Linux mountinfo: https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html ; LVM-activate reference systemid query: https://github.com/ClusterLabs/resource-agents/blob/main/heartbeat/LVM-activate .

## Verification and remaining work

Final pre-freeze combined focused 226 PASS, including 78 new cases and 148 inherited approved transport/custody/publication/distribution/OCF tests. Preliminary 56 PASS/3 FAIL due to relative synthetic TLS fixture paths; corrected fixture absolute paths, 59 PASS; extended 224 PASS, then 78 new PASS and combined 226 PASS; runs not additive. All local platform commands in new tests replaced by command doubles; local custody filesystem and prior simulated etcd integration exercised; prior actual loopback TLS tests rerun. No native commands to control services or collect real cluster/storage/fence evidence performed. Original parent initial disk-reserve failed/interrupted results and final corrected reruns retained. Final broader selected regression and packaging results in detached report. R6 exact physical FX3 ASIC readback / imported-path fixtures remain unavailable; no decoding or speculative N7K reuse. No other R3-R7 changes. Native PostgreSQL, etcd, Pacemaker/Corosync, IPMI/LVM, XFS and RPM qualification deferred; no product release or full-regression claim. Historical contents retained verbatim below.

---

# SITE-04 approved R8 checkpoint distribution and OCF custody resource — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact parent: 695-file External-Epoch-Publication, SHA-256 `00f8ebdb328b3fdffa56cd3fa575d9e8b840543b707050a28d61bf98b9ad1225`. All six R6/R8 decisions remain approved for source development only. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance and defects unchanged. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 remains unqualified. Native gates 0/16 PASS (NOT_RUN), scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new roadmap stage or deployment.

## Actual source integration

- `netconfig.r8_transfer` exports the exact completed publisher receipt only from a protected custodian directory with no pending publication/staging, and verifies the exact current committed record, nonleased write-once audit key and same transaction modification revision, followed by a second current read. Revisions cannot decrease across the three linearizable reads. Export emits canonical JSON bytes, no private key or raw evidence file. Transfer is explicitly operator-mediated; the approved SHA-256 is conveyed over a separately trusted channel. Receiver must be quarantined with already enrolled protected predecessor, not bootstrapped from the bundle. `transfer.json` is root-owned mode 0600 in an independently provisioned directory mode 0700 outside restore scope, with trusted ancestors. Import checks exact raw SHA-256, canonical strict JSON, exact schema, exact predecessor, +1 epoch, same authority cluster, successor digest, monotonic revisions, and remote committed/audit readback. Uses the existing publisher lock, durable file creation and directory fsync. Writes a distinct transfer receipt, then stages and atomically replaces only checkpoint.json. Identical retry after interrupted staging/rename revalidates remote custody; conflicting/malformed artifacts HOLD. No automatic distribution, genesis, skipped epochs, rollback, privileged etcd write or self-mint. No signature infrastructure added: independent trusted digest approval and external protected custody are required operational prerequisites. A copy of a checkpoint is not itself proof of an independently protected failure domain. A host that misses an epoch and cannot match the exact predecessor remains HOLD; a documented independent recovery procedure is still required. No independent re-enrollment on the basis of a transfer receipt. Both commands use separate read-only mTLS credentials with read permissions on committed and exact audit keys. Single pinned endpoint; no automatic failover or total deadline for transfer CLI (use external bounded execution). Remote custody may advance after the final read; no transactionally coupled local/remote exclusion. The subsequent OCF read checks fresh custody again. All authority flags remain false.
- `netconfig.r8_ocf` and optional executable source `packaging/ocf/netconfig/custody-ready`: an OCF resource lifecycle specifically for custody readiness, not NetConfig services. Implements meta-data, validate-all, start, monitor, stop; unsupported actions return 3. Resource configuration via OCF_RESKEY_state_dir and OCF_RESKEY_runtime_dir, separate preprovisioned private root-owned 0700 directories; runtime directory must be unique to the resource on the local host and volatile, never restored. The state directory contains checkpoint.json and ocf-config.json with exact keys host, port, pin, ca, cert, key, owner, database_identity, storage_identity, recovery_plan_sha256. Identity hashes are externally verified expected values, not independently observed PostgreSQL/storage identities. TLS paths absolute, root-controlled trusted ancestors, final regular single-link files, private key not group/world accessible; validate-all parses CA and key pair offline. Start/monitor verify current published epoch and audit with pinned mTLS and exact expected owner/current Linux boot/DB/storage/plan, not an asserted fencing result. Hold the checkpoint lock through readiness-marker write/comparison. Only create a volatile marker on successful start, unchanged idempotent start, monitor returns 7 when stopped, 1 on stale/invalid or unavailable authority, no auto-refresh. Stop removes marker without network access; does not stop any other resource. Metadata advertises 25-second start/monitor timeout, 18-second in-process deadline (not a guarantee against uninterruptible OS I/O), 30-second suggested monitor interval, not a qualified failover/fencing deadline. Source wrapper uses fixed installed /opt/netconfig Python path, not installed/registered by packaging. No CIB edits, resource placement, service start/stop, quorum changes, STONITH, storage activation, writer admission or rejoin. External HA profile remains blocked at Manager bootstrap. Do not use this resource as the sole prerequisite for dependent writer start. Native Pacemaker/ocf-tester, quorum, OCF ordering and failure-policy qualification remain NOT_RUN. Existing custody reader/publisher, NX-API, local cutover and standalone runtime unchanged.

### Source-only invocation contract (not deployment instructions)

On the independent custodian, `python -m netconfig.r8_transfer export --state <private-custodian-dir> --host <etcd-endpoint> --port 2379 --pin <leaf-sha256> --ca <ca> --cert <reader-cert> --key <reader-key>` emits exact receipt bytes. Convey the exact bytes and separately approved digest to the quarantined receiver. With the already enrolled predecessor and `transfer.json` in its private independent directory, `python -m netconfig.r8_transfer import --state <private-receiver-dir> --host <etcd-endpoint> --port 2379 --pin <leaf-sha256> --ca <ca> --cert <reader-cert> --key <reader-key> --confirm-transfer-sha256 <approved-digest>` verifies and atomically updates checkpoint. Exit 2 on refusal or uncertainty; do not remove evidence or force retry. Retry only exact transfer under documented conditions. No live invocation authorized. OCF metadata/action interface follows ClusterLabs OCF resource semantics (https://github.com/ClusterLabs/pacemaker/blob/main/doc/sphinx/Pacemaker_Administration/agents.rst and https://github.com/ClusterLabs/resource-agents/blob/main/doc/dev-guides/ra-dev-guide.asc). Source only, not an approved deployment profile or fencing design completion.

## Verification and remaining obligations

Fresh pre-freeze focused run 148 PASS: 98 inherited transport/reader/publisher tests plus 50 new checkpoint distribution/OCF tests. Earlier 41 and 147 PASS runs retained, not additive. Tests include actual loopback TLS/mTLS and fresh subprocess OCF lifecycle; simulated etcd, scratch root-owned files, exact transfer retry after injected receipt/stage/rename/directory-sync errors, stale/conflicting/rollback/leased evidence, TLS file checks, concurrent local checkpoint lock and unchanged Manager external profile refusal. TLS test server connection-close/BrokenPipe diagnostics retained; final tests pass. Actual broader regression evidence belongs to detached report; do not infer full product green. No real cluster, native OCF invocation by Pacemaker, etcd quorum/RBAC, production storage, PostgreSQL, equipment, hardware fence or power-loss test. R8 independent operational custody protection/distribution, all-writer inventory and admission/exclusion (including old binaries/direct DB, remote collector credentials), physical fencing verification, controlled stale-host rejoin, independent-primary restore and native qualification remain open. The new resource manages custody readiness, not cluster-managed application service admission. R6 exact FX3 hardware readback and BGP import fixtures still unavailable; no qualified decoding implemented, no speculative N7K reuse. R3–R5/R7 partial scope unchanged. No new stages, no deployment, no premature SITE-05. Prior text retained verbatim below.

---

# NetConfig current development baseline — R67.2

## Active source location — 2026-10-16

The only active Windows working tree is `C:\Users\mattlai\Projects\netconfig`,
including the 2026-10-16 Web UI corrective. Use its `AI_HANDOFF.md` and `patch.md`.
The old App launch folder is not a source baseline. Every older release, ZIP,
"current artifact" or next-slice statement below describes its historical
checkpoint only; do not extract/adopt it over this working tree. See
[workspace audit](WORKSPACE_AUDIT_2026-10-16.md). Release identity/freeze and LIVE_RC
qualification remain outstanding; no release number is advanced by path repair.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Active continuation — 2026-10-13

Continue from the current working tree on R67.2 plus the 2026-09-29 Vendor Profile framework and 2026-10-09 Web UI/NetFlow corrective. No new version has been selected. Do not reuse the old candidate fingerprint or manufacture a live PASS. Resolve release identity, freeze the candidate and execute the twelve LIVE_RC gates before R68 review. No new feature-development phase is assigned; MC-11 is final.

Current source has `/snmp` profile administration, indexed host lookup, bulk topology facts joins, exporter/template diagnostics and Application-only isolation. Preserve System/Network/mixed-type management behavior. Session idle/absolute expiry is already implemented in `web_security_runtime.py` (30 minutes / 12 hours); older deferred-expiry notes are historical. IPFIX decoding, SNMPv3 traps/INFORM, NETCONF base:1.1-only framing and Site Edge/Collector are unassigned future scope.

This handover pass changes Markdown only. It does not rerun full product tests or live gates. Historical 556/542/14 source-test counts belong to the September Vendor Profile checkpoint; the October ledger records nine new focused tests and reports a green suite without an exact new aggregate. Do not combine or invent totals. Any changed packaged Markdown also changes artifact bytes and requires metadata/artifact regeneration before qualification.

Git synchronization and history remain user-managed. Do not run Git commands without explicit current-chat authorization. Completion feedback after a documentation-stage update must end with Taiwan time (UTC+8).

## Historical R60 development baseline — 2026-09-24

Use Release 60 / `2.0.0-60` as the active full-source baseline. R60 is a production-readiness/lifecycle hardening release, not MC-12. Product schema remains `mc11-topology-change-planning-1`. The supported transactional lifecycle upgrade source is R59; R60 qualification evidence is produced separately from historical Q2 evidence.

## Historical Q2 qualification baseline — 2026-09-24

Product/runtime baseline remains Release 59 / MC-11 `2.0.0-59`; Q2 adds qualification tooling and evidence only. Use `qualification/q2_runner.py`, `Q2_GATE_CATALOG.json`, and `Q2_PRODUCTION_QUALIFICATION.md` for current continuation. Do not create MC-12. Current product status remains `IMPLEMENTED_TESTING_DEFERRED`; only real `LIVE_PRODUCTION` evidence can close production gates.

# NetConfig development baseline

> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.

## Historical Release 53 baseline identity

- Parent implementation baseline: repaired Release 52 / MC-4.
- Application version: `2.0.0`; RPM Release: `53`.
- Current slice: MC-5 Incident Evidence & Unified Timeline.
- Schema revision: `mc5-incident-evidence-timeline-1`.
- Status: `IMPLEMENTED_TESTING_DEFERRED`.
- Source regression: **303 passed / 8 skipped / 0 failed** across 311 tests; MC-5 focused **8/8 PASS**.
- Next slice: MC-6 / Release 54 Service & Dependency Graph.
- Live AlmaLinux/RPM/systemd/SELinux, PostgreSQL service-backed, protocol-service, and vendor/device qualification remain deferred.


## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.


## Historical Release 43 baseline identity

- Parent feature baseline: Release 40 / NI-7 L3/VRF Path & Route Dependency Intelligence, with Release 41 corrective REST/Git hardening inherited.
- Application version: `2.0.0`.
- RPM source Release: `42`.
- Current release: Release 43 — Offline RPM Builder Integration.
- Status: `IMPLEMENTED_TESTING_DEFERRED`.
- NI-7 schema remains `ni7-l3-route-1`; Release 41 and Release 43 add no schema revision.
- Correctness fix: campaign retry REST route reads list-valued `form["wave"]` instead of undefined `body`, with HTTP regression for explicit and omitted wave.
- Git reproducibility: required launcher/package helpers are `100755` in the Git index and verified from a fresh clone.
- Final fresh-clone regression: **213 passed / 7 skipped / 0 failed**; legacy selftest/compile/package-shell/manifests PASS; post-test worktree clean.
- Ruff `0.16.7` and mypy remain `NOT_RUN` on this isolated runner; live Q-1 gates remain deferred.

## Historical Release 34 baseline identity

- Parent artifact: `netconfig_release33_FULL_source_baseline_2026-09-12.zip`
- Parent SHA-256: `ca0a8b9dc525118d7b542f03c715f6d20139e3584ada56bdca148e3d9ff0dccb`
- Current application version: `2.0.0`
- Current RPM source Release: `34`
- Current phase: UI-1 — Unified Automation & Operations Console
- Status: `IMPLEMENTED_TESTING_DEFERRED`
- Schema revision: unchanged from Release 33 (`ha1-2`)
- Primary new source: `opt/netconfig/netconfig/web_ops.py`, telemetry edit contract, Web/API route wiring, UI-1 tests and synchronized documentation.


## Release 33 baseline

Application/project Version: `2.0.0`. RPM source Release: `33`. Database schema revision: `ha1-2`.

Source includes PH-4 structured transactions, NI-5 telemetry/time-series foundation, VM-1 vendor model packs, NA-1 desired state, NA-2 fleet campaigns and HA-1 control-plane recovery/drain foundation. All are `IMPLEMENTED_TESTING_DEFERRED`; Q-1 real-service/RPM qualification remains outstanding. The source tree is the authoritative modifiable baseline; no claim is made that Release 33 RPM or real network devices have been qualified until corresponding evidence exists.

> **Historical continuation pointer:** at that checkpoint, Release 59 / MC-11 was the active full-source baseline and Q2 was next. It is superseded by the current R67.2 qualification track declared at the top.

## Historical Q-1 baseline note

At the Q-1 baseline checkpoint, **Qualification Q-1 — Production Runtime & Service-backed Qualification** was the active track, status `IMPLEMENTED_TESTING_DEFERRED`; PH-3 was then the latest feature baseline. That historical baseline used RPM source Release `32` and schema revision `ph3-1`. At that historical checkpoint, Release 33 superseded it as the active implementation source.

Q-1 source adds runtime preflight, controlled PostgreSQL backup/restore, real PostgreSQL qualification tests, AlmaLinux/RPM qualification harnesses, hardened backup systemd service, and CI coverage for PostgreSQL client recovery tooling. Current local evidence before final packaging is **147 passed / 7 skipped**, Q-1 focused **11 passed**. Ruff/mypy, real PostgreSQL, and AlmaLinux install gates are explicitly `NOT_RUN` in this environment. At this historical checkpoint Q-2 had not been assigned; the current Q2 harness is implemented.

Historical PH-3 closeout immediately preceded Q-1. Release 33 subsequently implemented PH-4/NI-5/VM-1/NA-1/NA-2/HA-1 while leaving Q-1 qualification open. Historical Slice labels are provenance only; D.5 remains the separate completed-in-source Diagnostics Track.

- Application version remains NetConfig 2.0.0; packaging spec source Release was 33 for the then-active Release 33 baseline.
- Application source: `opt/netconfig/netconfig/`.
- Tests: `tests/` plus legacy `opt/netconfig/selftest.py`.
- RPM/build integration: `packaging/`, `etc/`, and `usr/`.
- Canonical current engineering state: `DEVELOPMENT.md`, `ROADMAP.md`, `SECURITY.md`, `API.md`, `TESTING.md`, `AI_HANDOFF.md`.

This source tree is a complete modifiable development baseline, not an installed-RPM image. RPM Release 33 has **not** been built or installed in this environment because the current host is not AlmaLinux and lacks `rpmbuild`; that gate remains `NOT_RUN`. Historical RPM/handover material is provenance only and must not override current source truth.

**Historical session-policy note (superseded by R64):** Phase 4C adds bounded managed Support Case Export on top of the Phase 4B reference-only Incident Timeline. It packages Incident-owned metadata, reference indexes and selected linked diagnostic bundles without copying authoritative event/report/config payloads into Incident state. Phase 4A lifecycle and Phase 3D debug download/admin scope repair remain intact. Session idle/absolute expiry remains deliberately deferred.

Before any new implementation phase, complete consolidated Release 33 verification and execute the available deferred Q-1 service/RPM qualification gates. Then perform a new roadmap review before naming another phase.


## Phase 4C baseline note

Support-case export is implemented through `SupportCaseExporter`: durable `incident_case_exports`, managed `case-exports/`, reference-only Incident/timeline indexes, selected linked diagnostic bundles, SHA-256 manifests, CLI/API create/list/download, dedicated role-gated `incident:export`, and audit evidence. This describes the Phase 4C foundation; Phase 4D signing is now layered on top as documented below.


## Phase 4D baseline note

Evidence signing is now implemented for diagnostic bundles and support-case exports. Use external Ed25519 private-key delivery only; never add private key material to source, SQLite, settings JSON, bundles or case archives. Verification must preserve the distinction between `signature_valid` and independently `trusted`. The embedded public key alone is not an authenticity anchor.

Final Phase 4D handoff package: `netconfig_d55_phase4d_FULL_source_baseline_2026-09-11.zip`. Source-baseline/artifact gate must remain clean before using it for Phase 4E.


## Phase 4E baseline note

Protocol trace capture is implemented as bounded metadata-only evidence. `protocoltrace.py` provides durable sessions/events, Incident linkage, CLI/REST lifecycle, SSH command metadata and SNMP UDP-exchange metadata capture. Sensitive CLI commands use a constant redaction marker; raw SSH output/SNMP packets and protocol credentials are never trace payload. Historical Phase 4E note: NETCONF/RESTCONF were provider-not-implemented at that time; PH-3 supersedes that limitation with bounded metadata trace providers.

Final Phase 4E handoff package: `netconfig_d55_phase4e_FULL_source_baseline_2026-09-11.zip`.

Phase 4F adds only Web Console orchestration over existing Incident/timeline/trace/export services; no new schema was required. Viewer is read-only and browser mutations remain CSRF-protected.


## Phase 4F baseline note

Incident Web Console is implemented as a human-operator layer over the existing Incident, timeline/evidence, protocol trace, diagnostic-bundle and support-case services. Viewer remains read-only; operator/approver/admin mutations remain CSRF-protected and service-validated. Case downloads reuse integrity/signature/trust verification before chunked streaming. No Phase 4F schema migration was required.

Final Phase 4F handoff package: `netconfig_d55_phase4f_FULL_source_baseline_2026-09-11.zip`.


## D.5 closeout baseline — 2026-09-11

Current feature position: D.5 planned feature phases complete through closeout; status remains **IMPLEMENTED_TESTING_DEFERRED** because external qualification is incomplete. Offline regression is **67 passed / 3 skipped**, focused closeout **3 passed**, selftest **ALL PASS**. RPM source metadata is `2.0.0-24`; no RPM build/install qualification is claimed. Next product-development track is VLAN-aware endpoint/topology correlation.


Current closeout delivery package: `netconfig_d55_closeout_FULL_source_baseline_2026-09-11.zip` (checksum recorded in final delivery response and release manifest).

Current refreshed handoff package: `netconfig_d55_closeout_roadmap_refresh_repacked_FULL_source_baseline_2026-09-11.zip`.

## Network Intelligence NI-1 baseline — 2026-09-11

NI-1 establishes the source-of-truth evidence and conservative correlation layer for `IP -> MAC -> VLAN -> switch/port`. Modern IP-MIB and Q-BRIDGE observations are persisted separately from legacy compatibility views. VLAN, direct attachment and confidence are never guessed across ambiguous mappings/candidates. Pre-package regression: **75 passed / 3 skipped**, NI-1 focused **8 passed**. RPM source metadata is `2.0.0-25`; no RPM/live-vendor qualification is claimed.

Current NI-1 handoff artifact name: `netconfig_network_intelligence_ni1_markdown_refresh_FULL_source_baseline_2026-09-11.zip`. Use this as the sole baseline for NI-2 after its final artifact gate passes.

Current synchronized Markdown baseline artifact: `netconfig_network_intelligence_ni1_markdown_refresh_FULL_source_baseline_2026-09-11.zip`. Markdown synchronization does not change runtime/API/schema or source RPM Release 25. Workspace regression remains **75 passed / 3 skipped**, NI-1 focused **8 passed**, selftest **ALL PASS**.

## Network Intelligence NI-2 baseline — 2026-09-11

NI-2 adds normalized chassis/interface identity, fail-closed managed-neighbour resolution, and bounded observed-L2 downstream impact. Current source-workspace evidence is **83 passed / 3 skipped** with NI-2 focused **8 passed**. Source RPM metadata is `2.0.0-26`; live vendor/RPM qualification is not claimed. Intended handoff artifact: `netconfig_network_intelligence_ni2_FULL_source_baseline_2026-09-11.zip` after artifact-gate completion.

NI-2 candidate package independently passed clean-extraction artifact integrity: **104/104** complete file identity, **100/100** payload/manifest validation, exact hidden paths, executable-mode preservation and extracted regression **83 passed / 3 skipped** with NI-2 focused **8 passed**. Final handoff ZIP is rebuilt after recording this evidence.

## Network Intelligence NI-3 baseline — 2026-09-11

NI-3 adds bounded SNMP trap ingestion and a durable unified operational event stream with deduplication, targeted re-poll and NI-2 managed-L2 dependency suppression. Current source-workspace evidence is **91 passed / 3 skipped** with focused NI-3 **8 passed**. Source RPM metadata is `2.0.0-27`; live Net-SNMP/vendor/RPM qualification is not claimed. Intended handoff artifact: `netconfig_network_intelligence_ni3_FULL_source_baseline_2026-09-11.zip` after artifact-gate completion.


## Network Intelligence NI-4 baseline — 2026-09-11

NI-4 adds a durable lifecycle on top of NI-3 normalized operational events: severity-threshold promotion, `OPEN -> ACKNOWLEDGED/RESOLVED`, device/global maintenance windows that suppress alert creation without deleting event evidence, bounded SMTP delivery retry/backoff, and durable scheduled operational report runs. The legacy monitor-rule `alerts` table remains separate and compatible. Source-workspace evidence is **99 passed / 3 skipped**, focused NI-4 **8 passed**, legacy selftest **ALL PASS**. Source RPM metadata is `2.0.0-28`; live SMTP/service/RPM qualification is not claimed.

Intended complete handoff artifact: `netconfig_network_intelligence_ni4_FULL_source_baseline_2026-09-11.zip` after final artifact-gate completion.


NI-4 candidate artifact gate passed with 109/109 files, 105/105 payload manifests, exact hidden paths, preserved 0755 modes, and extracted 99/3 + focused 8 + selftest/compile/shell PASS. Final continuation must use `netconfig_network_intelligence_ni4_FULL_source_baseline_2026-09-11.zip` only after its own clean-extraction gate.

## 2026-09-11 — Historical baseline: Platform Hardening PH-1

Historical PH-1 snapshot: PH-1 decomposes the Web console without changing routes/API semantics: `web.py` delegates bearer API handling to `web_api.py` and presentation/assets to `web_ui.py`; strict per-response CSP nonces are enforced for script/style elements; HTML event/style attributes are denied after render normalization. Current source regression is **105 passed / 3 skipped**, focused PH-1 **6 passed**, legacy selftest **ALL PASS**. Source RPM metadata is `2.0.0-29`. Intended complete artifact: `netconfig_platform_hardening_ph1_FULL_source_baseline_2026-09-11.zip` after final artifact gate. Next recommended phase at that historical point: **PH-2 — PostgreSQL Core & Distributed Operation**.

### PH-1 candidate artifact evidence

Candidate `netconfig_platform_hardening_ph1_candidate_2026-09-11.zip` SHA-256 `d8590fe771cbea6ff1a521880b07d8562bde06b2de560b77cafa5e202dac2f34` passed clean system-unzip validation: **112/112** artifact files identity, **108/108** Release payload and all three SHA manifests, exact hidden paths, four executables preserved as `0755`, ZIP CRC/path-traversal/symlink/cache/CR gates passed, and **57/57** Markdown current-state checks passed. Extracted regression: **105 passed / 3 skipped**, focused PH-1 **6 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Direct `build-rpm.sh` executes and exits `2` only because `rpmbuild` is unavailable.

## Historical PH-2 baseline update — 2026-09-11

- Historical state at PH-2 completion: Platform Hardening PH-2 (`IMPLEMENTED_TESTING_DEFERRED`), next PH-3.
- RPM source metadata at that point: `2.0.0-30`.
- Offline regression at that point: 114 passed / 3 skipped; PH-2 focused 9 passed.
- Production truth boundary: PostgreSQL/live multi-node/HA/RPM qualification remains deferred.

PH-2 candidate artifact independently passed clean extraction: 114/114 source identity, 110/110 manifest payload, exact hidden paths, four 0755 executables, 19/19 Markdown current-state alignment, extracted pytest 114 passed / 3 skipped, PH-2 focused 9 passed, selftest ALL PASS and compile/shell PASS. Final baseline is rebuilt after recording this evidence.


## PH-3 baseline update — 2026-09-12

PH-3 is implemented in source and remains `IMPLEMENTED_TESTING_DEFERRED`.

The structured adapter contract now includes NETCONF hello/capability negotiation plus fixed bounded `<get>` / `<get-config>` reads; RESTCONF HTTPS discovery, strict path/content/TLS validation and an internal approval-gated verified/rollbackable JSON subtree replace; and gNMI Capabilities/Get/typed-path ONCE Subscribe with TLS/mTLS/deadline/size controls. Runtime secrets remain vault-resolved. Generic RPC/URL/body/protobuf passthrough, NETCONF edit-config, gNMI Set and shell tunnelling are not exposed.

Manager/CLI read surfaces expose capabilities, operational state and gNMI ONCE Subscribe; bearer API adds protocol capabilities/state reads. Existing profile/collect compatibility remains. Protocol traces remain metadata-only, and structured failures remain fail-closed unless explicit CLI fallback is configured.

Offline regression before final packaging: **136 passed / 3 skipped**; PH-3 focused **22 passed**. The three skips are service-backed OpenSSH, Net-SNMP and PostgreSQL integrations and remain deferred. Final selftest/compile/shell/manifest/clean-extraction evidence is recorded in `TESTING_RESULT_2026-09-12.md`.

Clean candidate `netconfig_platform_hardening_ph3_candidate_completed_2026-09-12.zip` (SHA-256 `ea4c2f56f277e76ab85f49b0647269799002d00d5ee79fedd5f6f0fa84450136`) passed system-unzip validation: **118/118** source byte identity; **114/114** entries in `RELEASE_MANIFEST.json` and each of the three SHA manifests; ZIP CRC **PASS**; traversal **0**; symlinks **0**; caches **0**; CR offenders **0**; hidden control paths **3/3 exact**; required executable modes **4/4 = 0755**; extracted focused PH-3 **22 passed**; extracted full regression **136 passed / 3 skipped**; legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**. The direct RPM helper exits `2` only because `rpmbuild` is unavailable.

Live NETCONF/RESTCONF/gNMI devices, vendor behavior, TLS/mTLS interoperability, production credential rotation, packaged `gnmic`, real PostgreSQL multi-node/HA/PITR/backup-restore, AlmaLinux RPM/systemd, Ruff/mypy, SMTP/O365 and scale/failure qualification are not run and remain release/qualification debt.

No next numbered implementation phase is assigned. Perform the roadmap / qualification review before opening another phase.

## Historical R61 baseline

Release `2.0.0-61` / Scale & Performance Qualification is the active implementation baseline. Schema remains `mc11-topology-change-planning-1`; MC-11 remains the final MC slice. Local synthetic scale numbers are non-production comparative evidence only. Current source regression: 435 collected / 427 PASS / 8 SKIP / 0 FAIL; R61 focused 17/17; MC-11 focused 12/12. Production scale remains deferred.

## Historical R63 baseline

Baseline identity: `2.0.0-63`, `IMPLEMENTED_TESTING_DEFERRED`, schema `mc11-topology-change-planning-1`. R63 is HA/failure-domain hardening only; it does not create MC-12 or a second change-execution authority. Production HA remains unqualified until real multi-node/failure-domain gates pass.


## Historical R65 baseline

Release 65 (`2.0.0-65`) implements Operator Workflow Completion on top of R64. The persisted-data-first journey binds Incident → MC-11 plan → exact persisted proposal → existing Automation Request/approval → Structured Change → verification/recovery/rollback → Incident-linked post-change evidence. It adds no MC-12, no parallel write authority, no page-triggered polling, and no schema migration. Status remains `IMPLEMENTED_TESTING_DEFERRED`; `LIVE_OPERATOR` evidence is still required for production operator-workflow claims. At that historical checkpoint the next track was R66 Observability / Supportability; R66 is now implemented with live qualification deferred.


## Historical R67 baseline

Historical R67 candidate baseline: Release 67 / `2.0.0-67`, `IMPLEMENTED_TESTING_DEFERRED`, schema `mc11-topology-change-planning-1`. It was superseded by R67.1 and then R67.2; its candidate-bound evidence is not reusable for R67.2.
