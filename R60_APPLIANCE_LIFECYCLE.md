## 2026-12-09 — SITE-04 R8 retired-source PostgreSQL cutover (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO)

Sole direct parent SHA-256 `a236f57ee49e099dc6601142032af40914d39f0302d9a90f501d09c91c8da4ee`, 681 files, verified before modification. Original capability register (160 capabilities / 15 groups / 11 phases including gate), acceptance and known defects retained. No new roadmap stage, schema, version, RPM, deployment or production mutation. R1/R2 retained; R3/R4/R5/R7 remain PARTIAL and unchanged in this continuation; R6/R8 remain OPEN; PARITY-07 PARTIAL. SITE-05 NOT_STARTED due to unresolved original source dependencies. SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; SITE-05 「固定允許命令，不變成任意遠端 shell。」 retained.

### Implemented bounded R8 contract

Existing offline `lifecycle switch-postgres-rollback` gains explicit opt-in `--verify-source-fence` (existing confirmations and exclusive recovery lock still required). Preconditions: trusted DBA has retired the old database on the same verified PostgreSQL endpoint/cluster and pre-restored/validated the distinct target; source disallows connections and has zero sessions and prepared transactions, target allows connections and is writable, not a template or recovery server, with zero other sessions and prepared transactions at admission. Probe uses TLS verify-full, explicit single host/user/password, GSS disabled, bounded catalog queries; requires suitable catalog privileges and a valid CA configuration. No automatic database disabling, session termination, or changes to a live server. Under local recovery lock, unchanged settings and the catalog witness must pass before pending epoch publication. Persist source/target names and OIDs, system identifier, endpoint and exact local epoch in existing settings; fsync and ready publication follow existing recovery contract. Recheck record and ready epoch at application construction and explicit database preflight, and recheck source closure, zero source sessions/prepared transactions, target and cluster identity on every new core database connection before application SQL. Close refused connections; no SQLite fallback with custody record. Existing online core settings mutation and chained/legacy switch or local snapshot restore cannot discard custody. Existing HA refusal and rejoin restrictions remain. `pg_restore` now requests `--single-transaction` with existing `--exit-on-error`; target names that could be interpreted as libpq connection strings are rejected.

This is a same-cluster retired-source admission contract, not independent-primary or cross-host fencing. Requires continuing trusted DBA custody; system identifier is shared by physical replicas, not unique primary authority. Does not prove all writers use the new software, exclude already-open target sessions after admission, recheck each statement, or authorize independent-primary failover/HA rejoin. Old mixed-version behavior is unqualified. Failed catalog preflight does not modify settings or recovery epoch (lock creation possible); failures after settings publication may leave pending recovery, requiring external recovery. No automatic chained cutover or custody reset. Atomic restore may have higher lock/transaction cost; no nontransactional fallback. Native PostgreSQL, driver and TLS unavailable; simulated catalogs, local settings/epoch, local HTTP and mocked pg_restore only. Focused affected tests 131 PASS including 57 new tests; final exact candidate regression reported separately. No live equipment/DB touched.

R6 trusted authenticated per-prefix ASIC-installed forwarding and leaked-prefix acquisition remains OPEN. Existing offline decoders or RIB/CEF/aggregate evidence cannot establish it; no device-specific trusted live transport is established within SITE-04. Do not pull SITE-05 SSH transport into this scope. Remaining R3–R5/R7 obligations and all previously recorded defects remain unchanged. R8 independent cross-host custody, all-writer fencing and controlled rejoin remain OPEN. Native PostgreSQL/site 0/16 PASS, NOT_RUN; real isolated subnet, devices, TLS, multi-host, mixed-version, scale, browser, RPM and full-product qualification outstanding. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.

Specification references (not operational evidence): https://www.postgresql.org/docs/17/sql-alterdatabase.html ; https://www.postgresql.org/docs/17/view-pg-prepared-xacts.html ; https://www.postgresql.org/docs/17/monitoring-stats.html ; https://www.postgresql.org/docs/17/functions-info.html ; https://www.postgresql.org/docs/17/catalog-pg-database.html ; https://www.postgresql.org/docs/17/app-pgrestore.html .

All preceding historical text retained verbatim below.

---

## SITE-04 continuation — Offline Restore & Rollback Credential Epoch Fence (2026-12-08)

**Current development baseline: Offline-Restore-Epoch-Fence; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent Vault-Credential-Epoch SHA-256 `2744f23afdd2b0c46800f092df727a19ca416a55793074841b5cb7a8419b5c05`; six detached checks and 595 parent archive manifest size/hash/mode entries verified. Prior sections are historical. Preserve all original 160 capabilities, 15 groups, 11 phases/gate, acceptance conditions and unresolved defects. No product version, new schema, RPM, Git, deployment or release promotion.

The existing offline lifecycle restore and PostgreSQL rollback-settings switch now require explicit all-writers-stopped confirmation. A protected external sibling epoch is durably pending before replacement and becomes ready only after successful operation; interrupted or failed operations leave recovery blocked (publication ambiguity requires operator review). Local concurrent recovery and active current Vault lock contention are refused. Known HA configurations, cross-home restoration and nested snapshots are refused. Full local SQLite+Vault rollback cannot revive old Site tokens with the external marker intact; fresh re-pairing is required, old pending projection is blocked, SNMP live evidence becomes Unknown, historical evidence is retained. Epoch binds existing opaque job HMAC and HA witness. No agent wire or DB schema change. Exact V6→V7 coordinated PostgreSQL guard transition required; direct older hop refused. No instant disconnected lease recall; no external marker deletion/raw host rollback/old binary or multi-host guarantee. See `SITE04_OFFLINE_RESTORE_FENCE.md` for exact operator trust boundary and limitations. Native PostgreSQL, HA, shared custody, power-loss durability, actual devices, AlmaLinux, RPM and full product regression remain unqualified. SITE-04 remains PARTIAL and SITE-05 not started. Detached reports describe actual selected test receipts; earlier test counts are not carried forward as new evidence.

---

# R60 — Appliance Reliability & Lifecycle Hardening

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

Status: `IMPLEMENTED_TESTING_DEFERRED`  
Package: `2.0.0-60`  
Schema: `mc11-topology-change-planning-1` (unchanged)

R60 is production-readiness hardening, not a new MC feature slice. MC-11 remains final and all device changes still require the existing Automation Request / Structured Change authority.

**R60 local/offline and clean-extract qualification (2026-09-24):** repository regression is **418 collected / 410 passed / 8 skipped / 0 failed**; R60 focused lifecycle/qualification coverage is **24/24 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/Q2/R60 `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The dependency-free helper RPM contains **99 payload files**; two source-tree builds and two clean-extract builds are byte-identical and independently verified, SHA-256 `901142aab3041272d0929360bee1d555f5e5600fa428fd771bcbdceff75469ad`. The initial R60 campaign on the current non-AlmaLinux runner records **3 LOCAL_REGRESSION PASS / 0 FAIL / 0 BLOCKED_ENVIRONMENT / 10 NOT_RUN / 0 LIVE_PRODUCTION PASS** because destructive appliance hooks were not authorized/executed in this runner. These results do not promote R60 beyond `IMPLEMENTED_TESTING_DEFERRED`; live AlmaLinux R59→R60 upgrade/rollback, systemd/SELinux/reboot/crash/disk-pressure and PostgreSQL rollback-database gates remain separate live evidence.

## Lifecycle invariants

1. Only a supported R59 appliance is accepted by the transactional R60 upgrade wrapper.
2. Before package replacement, local NetConfig state and `/etc/default/netconfig` are snapshotted with SHA-256 evidence and a free-space reserve.
3. Symlinked/non-regular local state fails closed.
4. External vault-master, PostgreSQL-password, evidence-signing and configured TLS files are fingerprinted but not copied into qualification evidence.
5. NetConfig units are stopped and runtime-masked during DNF package replacement so scriptlets cannot silently restart the application mid-transaction.
6. Package identity, CLI smoke, systemd-unit validation and preservation checks must pass before the prior service state is restored.
7. Any upgrade/smoke/preservation failure enters deterministic rollback. Failure to prove downgrade or local-state restore becomes `RECOVERY_REQUIRED`.
8. SQLite rollback restores the complete pre-upgrade local state after package downgrade.
9. PostgreSQL rollback never hot-restores over the active database. A checksummed pre-upgrade dump must be restored into a separate rollback database and validated before destructive upgrade testing; after package/local-state rollback, NetConfig can be explicitly repointed to that database.
10. Snapshot retention is explicit; operators may list oldest snapshots beyond a bounded keep count but deletion is not automatic in the lifecycle helper.

## Commands

Local state operations (offline-safe; they do not initialize the Manager/database before restore):

```text
netconfig lifecycle snapshot --output /secure/netconfig-r60/pre-upgrade
netconfig lifecycle verify /secure/netconfig-r60/pre-upgrade
netconfig lifecycle verify-live /secure/netconfig-r60/pre-upgrade
netconfig lifecycle restore-local /secure/netconfig-r60/pre-upgrade --confirm RESTORE_LOCAL_STATE --offline-confirm ALL_NETCONFIG_WRITERS_STOPPED
netconfig lifecycle retention-candidates --root /secure/netconfig-r60 --keep 3
netconfig lifecycle switch-postgres-rollback --target-dbname netconfig_r60_rollback --confirm SWITCH_POSTGRES_ROLLBACK --offline-confirm ALL_NETCONFIG_WRITERS_STOPPED
```

Controlled R59→R60 package transition:

```text
sudo ./packaging/r60-lifecycle-upgrade.sh \
  --target-rpm ./netconfig-2.0.0-60.el10.noarch.rpm \
  --rollback-rpm ./netconfig-2.0.0-59.el10.noarch.rpm \
  --allow-destructive --offline-confirm ALL_NETCONFIG_WRITERS_STOPPED
```

PostgreSQL deployments additionally supply `--postgres-rollback-db` and a root-only readiness marker proving that a checksum-bound pre-upgrade backup has been restored and validated in the named separate database.

## Disk, log, retention and maintenance truth

The lifecycle snapshot performs a free-space preflight before copying state and refuses insufficient capacity. NetConfig application logs are emitted to stderr/stdout and managed by systemd/journald rather than an unbounded product-owned log file; R60 live qualification therefore validates journal/log retention at the appliance layer. Existing bounded product-retention mechanisms remain authoritative for telemetry, correlation runs, diagnostics, monitor history and configuration versions. PostgreSQL maintenance/recovery remains a live qualification concern and is not inferred from SQLite tests.

## Qualification

Run local and live R60 gates with:

```text
./packaging/r60-qualify.sh --output-dir /secure/evidence/r60-local --include-local
sudo ./packaging/r60-qualify.sh --output-dir /secure/evidence/r60-live \
  --live --allow-destructive --hook-dir /secure/netconfig-r60-hooks
```

Gate states are only `PASS`, `FAIL`, `BLOCKED_ENVIRONMENT`, or `NOT_RUN`. A local snapshot/rollback simulation is never a live AlmaLinux, PostgreSQL, reboot or disk-pressure PASS.
