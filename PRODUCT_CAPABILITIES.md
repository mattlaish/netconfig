# PARITY-04 ADP-16 Hyper-V local read-only snapshot handoff — 2026-12-11 (Taipei)

Development only. Sole exact 823-file VCenter-ReadOnly-Resources parent
SHA-256 `3c652da6b7c0099c48a5241e57d9de7887598bab1a70f8227cecdad28dff88d2`.
Original 160 requirements / 15 groups / 11 stages and R8 freeze retained.
ADP-16 original assignment is PARITY-10; owner-directed early implementation
does not move it. PARITY-04 PARTIAL, PARITY-05 NOT_STARTED; do not treat every
remaining Adapter or Native Qualification as a universal prerequisite.
Production NO-GO / IMPLEMENTED_TESTING_DEFERRED. scope_complete=false,
full_regression_green=false, installation_approved=false, release_eligible=false.
No new product version, stage, acceptance gate, schema migration, dependency,
installer, Git operation or deployment.

## ADP-16 partial implementation
Distinct `virtualization.hyperv_resource` (not VMware compatibility).
`tools/hyperv-readonly-snapshot.ps1` provides fixed Windows-local Get-VM by
exact GUID, Get-VMHost plus local Win32_ComputerSystem, and local
Get-ClusterNode by exact local name. No remote PowerShell, management,
discovery, arbitrary script, credential or upload interface. VM state,
reported running CPU usage, vCPU count and assigned memory; host query
success, logical processor count and physical memory; local cluster node
state. Host Available is only query evidence, VM Running is not guest
service health, and node Up is not quorum or whole-cluster health.
Unsupported or missing state/identity/measurements fail closed to Unknown.
Windows script checks query duration <=10 s and wall/monotonic agreement;
an independent Windows process supervisor is still needed to enforce a
hard native query timeout. PowerShell/Hyper-V/cluster cmdlets were NOT_RUN
(no Windows or pwsh in development environment).

Central SQLite System Device opt-in `hyperv-read=HV1@vm@11111111-2222-3333-4444-555555555555@R1`
or `hyperv-read=HV2@host@hv-host@R1` / `hyperv-read=HV3@node@hv-host@R1`.
Device host must match lowercase Windows local name for the producer; host
and node resource must equal device host. At most 16 distinct profiles per
device and 64 OS-admin bindings. Existing Controller worker receives no
credentials or network endpoint. OS-admin environment:
`NETCONFIG_HYPERV_BINDINGS` maps alias to exactly
`{"host":"hv-host","profile":"HV1@vm@11111111-2222-3333-4444-555555555555@R1"}`;
`NETCONFIG_HYPERV_SNAPSHOT_DIR` is an absolute trusted local Linux directory.
Each publisher stdout JSON must be transferred by an independently trusted,
authorized operator workflow (UTF-8 without BOM) into ALIAS.json atomically.
Do not expose this directory as a Web upload or untrusted share. The file is
the trusted publisher authority, NOT a cryptographically authenticated
Windows attestation. Native secure transfer/automatic collection/permissions
and least privilege are open. Use trusted local filesystem and restricted
OS-admin publisher; reject untrusted ancestors, symlinks, nonregular files,
hardlinks, group/other writable paths, duplicate keys, oversize (>8192 bytes),
changed-during-read files, future or older-than-120s samples, mismatched host,
profile or type. Root-owned sticky ancestors are allowed for lab paths.
No auto-created directories or remote network connection. Change revision
when identity, publisher, clock or binding changes; same-name host replacement,
publisher rollback and cross-machine immutable identity remain open.
Snapshot receipt uses original observed_at and deterministic token; same
timestamp/content retries are idempotent, same timestamp conflicting content
refused. Existing mixed new/replayed batch refusal remains (manual batch may
need a new snapshot per configured resource). Current freshness and historical
linked observation gap capped at 120s. No restamping of snapshot as a new
acquisition. Valid delayed data predating inventory/authority or recovery
boundary is refused before raw/history/alert projection.

Existing scheduler, isolated process, Canonical Channel, cadence, SLA,
alert and notification queue, Device/Group/Sensor Stop-check reused.
Controller stops reading snapshot, not the independent Windows publisher.
HYPERV_INGEST_STOP is separately observed advisory time (10s/20s/1s
existing bounds), never STOP_CHECK exclusion credit. Existing Recovery Wait
requires a strictly newer snapshot; pre-hold and held snapshots cannot emit
new alert after resume. Baseline explicit maintenance semantics unchanged.
Notification-only postpones delivery without stopping reads. New Windows
query duration is publisher-reported, not network RTT. No direct remote
Hyper-V/WinRM/CIM, full cluster groups/quorum/topology, Site collector,
HA/PG, publisher supervision, verified time authority or Windows test.

Official fixed query references checked:
https://learn.microsoft.com/en-us/powershell/module/hyper-v/get-vm
https://learn.microsoft.com/en-us/powershell/module/hyper-v/get-vmhost
https://learn.microsoft.com/powershell/module/failoverclusters/get-clusternode

Development tests: first 25 PASS/1 FAIL (real worker startup reached 5s limit
in this environment), separate worker invocation 4.9s and valid JSON; aligned
manual hard deadline with existing 10s adapter limit. Second 26 PASS, third
29 PASS including real local file/isolated process, stale and conflicting
snapshot, held snapshot refusal, scheduler admission, notification and SLA.
No Windows cmdlet invocation or external equipment. Final selected results
in detached verification; no transfer of previous PASS counts.

Retain all prior residuals: ADP-15 VMware, DNS, NTP, SQL, ADP-16 residuals,
ADP-21 Cloud and other original Adapter gaps, full independent duration/
Recovery authority, historic SLA authority, legacy aliases, granular SNMP,
independent cross-Site service catalog, composite events, Unicode PDF and
remaining reports. Inherited test_source_label_alone_and_old_replay_not_credited
failure is not waived. Two damaged historical original ZIPs and missing early
~540 MB handover remain; recovered components and ancestor volumes are
not substitutes for lost original bytes. Native qualification 0/16 NOT_RUN;
full regression NOT_RUN; matching installer NOT_BUILT. No real device, SMTP,
SQL, VMware, Hyper-V, cloud or production changes.
Historical contents follow verbatim.

---

# PARITY-04 ADP-15 explicit vCenter resource Adapter — 2026-12-10

Development only. Sole exact 821-file SQL-Fixed-Database-Profiles parent
SHA-256 `2e3f5ce523d6088b4a1058a801daee08854acbde6f0eb329187d4d9cd3aa88df`.
Original 160 requirements / 15 groups / 11 stages and R8 freeze are retained.
PARITY-04 PARTIAL, PARITY-05 NOT_STARTED (necessary product dependencies still
open, not just native qualification). Production NO-GO, IMPLEMENTED_TESTING_DEFERRED,
scope_complete=false, full_regression_green=false, installation_approved=false,
release_eligible=false. No version, new stage, new acceptance gate, migration,
mandatory dependency, installer or R8 source change.

ADP-15 partial: explicit vCenter VM, Host and Datastore read-only observations.
Canonical `virtualization.vcenter_resource` bundle; 1..16 distinct resource
profiles per System Device, local SQLite only, no Site dispatch. VM power,
configured vCPU and memory; Host connection and power; Datastore accessibility
and reported free GiB (not used when inaccessible); API-check duration. Up is
the declared powered-on/connected-on/accessible observation, not guest health
or end-to-end service. Invalid/absent evidence is Unknown. Reuse existing central
worker, scheduler, persistence, current/context, cadence, stop/resume, observed
policy time, notification queue, SLA and UI; no second history engine.
Session secrets are not in jobs, raw evidence or UI; only matching admitted
vCenter worker receives its new session environment variable.

Configuration, default OFF: add e.g.
`vcenter-read=VC1@vm@vm-12@R1@11111111-2222-3333-4444-555555555555`
to System Device monitor_ports, or `VC2@host@host-13@R1@esx.example.test`,
`VC3@datastore@datastore-14@R1@ds1` (each with the `vcenter-read=` prefix).
OS-admin process environment `NETCONFIG_VCENTER_BINDINGS` JSON maps each alias
to exactly `{"host":"vc.example.test","profile":"VC1@vm@vm-12@R1@11111111-2222-3333-4444-555555555555"}`.
Separately provision `NETCONFIG_VCENTER_SESSION_VC1` with an existing dedicated
least-privilege session; do not put secrets in inventory, documentation or logs.
Use verified system CA trust, DNS hostname, HTTPS/443 only. No automatic login,
renewal or session issuance. A missing/expired/unauthorized session is not health
evidence. Session values are accessible to the trusted controller service UID/OS
administrators; no new vault integration, dynamic rotation or live secret setup.
Profile revision must change when its authority/resource binding changes.
VM instance UUID is checked; Host/Datastore names + MoID are operator pins,
not immutable hardware/storage identities. No redirects or unfiltered discovery;
a Host GET must return exactly one matching object. Bounded 256 KiB response,
fixed API paths, exact normalized evidence. No arbitrary commands or writes.

API contract references (checked against vendor documentation):
- https://developer.broadcom.com/xapis/vsphere-automation-api/latest/api/vcenter/vm/vm/get/
- https://developer.broadcom.com/xapis/vsphere-automation-api/latest/api/vcenter/host/get/
- https://developer.broadcom.com/xapis/vsphere-automation-api/latest/api/vcenter/datastore/datastore/get/

ADP-15 remains PARTIAL: VM/host relationship topology, direct ESXi,
actual CPU/memory utilization and datastore total capacity, expected-off policy,
full resource identity/credential lifecycle and remote Site support remain open.
ADP-16 Hyper-V/Cluster/VM, ADP-21 Cloud, other original Adapter gaps, DNS/NTP/SQL
residuals, complete independent continuous duration and Recovery authority,
historic SLA authority, legacy aliases, granular SNMP, independent cross-Site
service catalog, composite events, Unicode PDF and remaining reports remain open.
Bounded observed policy time is not continuous physical proof. Retain inherited
`test_source_label_alone_and_old_replay_not_credited` failure; no test weakening.
Historical gaps: two damaged original ZIPs and missing early ~540 MB handover;
prior recovered components and ancestor volumes are not substitutes for lost
original bytes. Preserve historical evidence and manifests. Native qualification
0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT. No external
vCenter/ESXi/Hyper-V, SQL, SMTP, Git, deployment or actual device action.
Development tests use controlled HTTPS, product SQLite and mail substitutes;
exact final selected results and immutable manifest are in detached verification.
Historical contents follow verbatim.

---

# PARITY-04 ADP-10/11 fixed database health profiles — 2026-12-10

Development only. Sole exact 820-file SQL-Server-Fixed-Health parent SHA-256
`23c4aee98f5787bd6f5e3b4306aa09a2e0c417c0f311505a49410b414a7ebf26`.
Original 160 requirements, 15 groups/11 stages, R8 freeze, prior residuals and
historical evidence remain. PARITY-04 PARTIAL, PARITY-05 NOT_STARTED because
functional dependencies remain, not merely native qualification.
Production NO-GO; scope_complete=false, full_regression_green=false,
installation_approved=false, release_eligible=false. No version, new stage,
migration, new mandatory dependency, installer or R8 source change.

ADP-10/11 adds explicit fixed `health` or `sync` profile selection for SQL
Server, PostgreSQL, MySQL and Oracle via the existing central SQLite SQL
Sensor, `application.sql_health`. Existing legacy `sql-health=NC_HEALTH_NAME`
and string-valued host binding remain unchanged. New format:
`sql-health=NC_HEALTH_NAME@postgresql@health@R1`.
The OS administrator must explicitly provision the corresponding
NETCONFIG_SQL_HEALTH_BINDINGS entry:
`{"NC_HEALTH_NAME":{"host":"192.0.2.7","engine":"postgresql","profile":"health","revision":"R1"}}`.
Allowed engines: sqlserver/postgresql/mysql/oracle. Allowed profiles: health/sync.
Revision is an explicit operator configuration identity, 1–24 uppercase
ASCII letters/digits/underscore. One configured SQL check per System Device.
The DSN, engine, profile, revision and inventory host must match exactly;
no binding fallback. Changing profile or revision changes existing job/context
identity and refuses stale scheduler results; do not reuse revision labels
after external DSN remapping. It does not prove DSN endpoint identity.

The existing fixed health view is retained; the sync profile reads a separate
operator-defined netconfig_sync_health view. Each engine uses a fixed bounded
SELECT of exactly one explicit 0/1 is_abnormal field; no arbitrary SQL, SQL
identifiers, DSN connection options or credentials supplied through Web UI.
Views must be curated by the database administrator, with exactly one row,
a dedicated SELECT-only principal and no side-effectful functions. Driver DBMS
name must match the configured engine, unknown names fail closed; Oracle-style
uppercase result labels and exact finite numeric 0/1 Decimal flags are supported
in new profiles. Driver errors, multirow/invalid results and cleanup errors
yield Unknown. No actual replication lag or automatic replication topology
inference: duration is total connection and check duration. SQL Server retains
its certificate-verification connection options; other engines require
externally configured TLS verification and trusted DSN resolution. ODBC
read-only is advisory, not proof of server grants or transport security.
Native drivers, TLS, grants, view semantics, driver naming and server-side
cancellation are NOT_RUN; optional pyodbc not installed by this change.

Reuses existing manual/background Worker, cadence, central admission, Sensor,
history, SLA, scoped Stop-check, Notification-only, post-hold fresh observation
and independent STOP_CHECK/STOP_RECOVERY_WAIT mechanisms. No additional SLA
exclusion, no remote Site dispatch, no native PostgreSQL Controller support.
Tests use fake drivers and actual local SQLite product lifecycle. Full
ADP-10/11 remain PARTIAL: general reviewed query configuration beyond the two
fixed profiles, actual native DBMS-specific synchronization/replication
semantics and metrics, remote collection and qualification remain open.
Virtualization, Cloud and other original Adapter gaps, DNS/NTP residuals, full
independent duration/Recovery and historical SLA authority, Service Catalog,
composite events and remaining report gaps remain unchanged. Native 0/16,
full regression NOT_RUN, installer NOT_BUILT.

Retain inherited `test_source_label_alone_and_old_replay_not_credited` FAIL
and the original security refusal. Do not rewrite inherited test. Preserve
two corrupt historical ZIP gaps and earlier missing ~540 MB archive. Existing
recovered components/ancestor volumes do not replace corrupt original bytes.
See detached actual verification and evidence; historical passes do not
count as current test executions.

# PARITY-04 SQL Server fixed health Adapter — 2026-12-10

Development-only, exact parent 818-file NTP-Offset-Adapter SHA-256
`653dd35e8e6beabb424168973fb3cba376c604b2d9cd9896aa0a3947d5fb9821`.
No new product version, phase, acceptance gate, migration or R8 change. All 160
original requirements and historical gaps remain. Production NO-GO, PARITY-04
PARTIAL, PARITY-05 NOT_STARTED (remaining functional dependencies).

ADP-10 partial: explicit central SQLite `application.sql_health` Sensor, configured
using the existing System Device monitor settings `sql-health=NC_HEALTH_NAME`.
An OS administrator must also supply `NETCONFIG_SQL_HEALTH_BINDINGS` as a bounded
JSON mapping of explicitly allowed DSN names to exact inventory host strings.
No binding means Unknown without driver I/O; DSN selection is not automatic.
The optional, externally provisioned `pyodbc` driver must report Microsoft SQL
Server. There is no new hard dependency or installer change. The sole query is a
fixed read of the operator-owned `dbo.netconfig_health` view with a maximum of two
rows fetched, requiring exactly one `is_abnormal` value of SQL bit / integer 0 or
1; no inference of synchronization semantics. No user-entered SQL, connection
string, or password. ODBC requests encrypted certificate-verified read-only
connection, login/query timeout 3 seconds, isolated Worker hard deadline;
rollback and close. A read-only attribute and ApplicationIntent are not a server
privilege guarantee: externally provisioned dedicated account must have SELECT
only on the curated view, no write or administrative privileges. No raw SQL
result, driver error, or credentials in the result. DSN is an operator-controlled
configuration identity, not verified host identity; DSN remapping without a
configuration revision is not detected, and driver/DSN TLS, least privilege and
server-side query cancellation remain unqualified. No external DB or driver
qualification, no real SMTP, no new dependency installation.

Normal/abnormal -> Up/Down only for an explicit flag; malformed, unavailable,
multirow or unbound observations -> Unknown; latency is total check duration,
not replication lag. Reuses existing manual/scheduled acquisition, central
admission, scoped Stop-check, cadence, fresh post-hold sample, notification-only
and canonical channels/history/SLA; independent STOP_CHECK/STOP_RECOVERY_WAIT
observations retain prior evidence semantics. Site dispatch and non-SQLite
Controller execution remain unsupported. No new SLA exclusion policy. Historical
DSN revocation or external remapping cannot retroactively prove continuous
authority. Source tests use a controlled driver and SQLite product fixtures.

ADP-10 remains PARTIAL: general reviewed read-only query configuration, native
SQL Server driver, principal, TLS and view/timeout qualification, actual
replication/synchronization semantics and Site/HA remain open. ADP-11 PostgreSQL,
MySQL, Oracle monitoring and remaining original Adapters remain open. DNS/NTP
residuals, full independent time/Recovery authority, historical SLA and all
previously documented open requirements remain. Native 0/16 NOT_RUN, full
regression NOT_RUN, installer NOT_BUILT, all release flags false.

Preserve the inherited `test_source_label_alone_and_old_replay_not_credited`
failure; do not loosen the security rejection or rewrite inherited test. Preserve
the two corrupt original historical ZIP gaps and missing early ~540 MB archive;
recovered components and exact ancestor split are not replacement originals.
See detached Verification and evidence for actual final selected regression
results and hash receipts; no earlier PASS is counted as new evidence.

# 2026-12-10 — original PARITY-04: ADP-04 central NTP/SNTP offset (PARTIAL)

Sole development parent: 816-file DNS-System-Resolver SHA-256 `057046f31c83c0e9a0ad45c57920a06f86c7afb3d94947f62d905fe793e7a26b`; exact ZIP CRC and parent manifest 816/816 verified; detached parent files 12/12. No new product version, roadmap stage, acceptance requirement, schema migration, dependency, or R8 authority.

Implemented an explicitly opted-in central NTP health observation on a configured literal unicast System-device address (existing monitor_ports marker `ntp-offset-ms=100`, allowed threshold 1..60000 ms; default off). Standard bounded client observation, fixed UDP/123, no discovery, no control request, no clock adjustment, no external campaign. Signed offset is relative to the Controller clock, not independent UTC truth. Canonical `application.ntp_sync` provides policy availability, signed offset, round-trip delay, stratum, leap indicator, and server synchronization claim. No response, malformed/ambiguous reply, invalid timestamps, clock step or refusal yields Unknown; authenticated time is not claimed. Matched server unsynchronized status is Down, exceeding absolute configured offset is Down, valid within threshold Up. Auxiliary bounded data included in raw digest, no database schema change.

Reuses existing central isolated Worker, scheduled/manual claim, current target/configuration binding, canonical Channel and raw sample transactions, cadence, device/group and scoped Sensor Stop-check, post-resume sample requirement, existing Notification-only queue, availability history and bounded independent STOP_CHECK / STOP_RECOVERY_WAIT observations. No new time exclusion authority. No Site dispatch or Site projection; SQLite only, not native PostgreSQL or HA. No rework of DNS implementation, reports, calendars, contracts, incident logic or central SNMP. Existing clock observations are not cross-process or physical continuous evidence.

Remaining implementation: ADP-04 remote Site NTP, authenticated/independent trusted time, native IPv6 and server variants, uncertainty and clock-source health, and any original full Adapter requirements remain OPEN/PARTIAL; ADP-03 DNS specified server and remote support, other adapters (SQL/virtualization/cloud/Windows/Linux etc.), granular SNMP and legacy aliases, complete duration/Recovery authority, complete historic SLA, independent cross-Site service catalog, composite events, Unicode PDF and remaining reports remain open. PARITY-05 NOT_STARTED because product dependencies are not complete, not solely due to qualification. The known inherited `test_source_label_alone_and_old_replay_not_credited` failure is retained (Parent 814 reproducer in historical evidence; do not change the assertion or security gate).

Historical delivery integrity: 9/10 previous delivery hashes matched; the previous 248,877,263-byte Paired-Site-Stop-Service-Identity complete ZIP was observed in this runtime as 200,294,400 bytes, SHA-256 `615bfc6aebd6b888923aba6f8a807df303e800ec978143c1012ff17fd8b6bd30`, expected `6e3628256ad6dc7d1601d0459b932b0c357cfe0da6d15a24f0b75595d8816050`, not a readable ZIP. Original Cross-Revision-Named-Services complete ZIP also fails checksum/ZIP. Separate historical component recovery is delivery-only; no alternative development baseline. Early missing ~540 MB remains a missing historical record.

Status: PARITY-04 PARTIAL / IMPLEMENTED_TESTING_DEFERRED, PARITY-05 NOT_STARTED, R8 FROZEN, Production NO-GO, all four release flags false, Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. Preserve original 160 requirements / 15 groups / 11 stages, all historic evidence and gaps; no Git, device modification, deployment, native PostgreSQL or real external SMTP. Test receipts are detached and candidate-specific.

---

# 2026-12-10 — original PARITY-04: ADP-03 central DNS expected-answer adapter (PARTIAL)

Sole parent: 814-file Typed-Notification-Site-Time SHA-256 `da6f5f9092dbc1bc4f7989f867e35d95eea97339e062d7aa4aead5c06e2f2ea4`. Original PARITY-04, no new product version, roadmap stage, acceptance criterion, migration, or R8 admission change.

Actual implementation: optional DNS A/AAAA expected-answer health check for an explicitly configured System device with a qualified inventory hostname. Existing monitor_ports field accepts one literal expected address per family (`dns-a=192.0.2.7`, `dns-aaaa=2001:db8::7` as documentation examples). No marker means no DNS job. Invalid/duplicate markers fail closed and are never reinterpreted as TCP/UDP ports; Web inventory validation uses the existing permission-checked save path. The central resolver resolves the exact absolute configured name and selected family through OS getaddrinfo, and records match/mismatch/no-name-or-address/unknown and latency. Resolver/NSS/cache/hosts responses do not establish wire DNS server identity or authoritative DNS answer; this is not a selectable custom DNS server. No arbitrary packet, query-type expansion, target discovery, or external SMTP/probe campaign.

Use existing bounded isolated worker, central scheduled/manual claim and Stop-check, retained raw sample identity/transaction, canonical application.dns_answer Sensor/Channel state and threshold/alert lifecycle, source/context and expected-answer binding, reviewed cadence and scoped or device/group pause, post-hold new sample gate, existing linked availability and independent bounded Stop-check/Recovery Wait observations, and exact typed notification pause/queue authority. No second history, notification engine, or report format. Existing generic port, HTTP, TLS, Ping and SNMP paths remain in place. DNS is deliberately limited to the local SQLite central Controller; Site job lists retain previous types and remote DNS projections are refused. No new Site dispatch or R8 authority. Existing SQLite-only stop/recovery proof limitations apply: no continuous physical or cross-process/HA guarantee.

Original ADP-03 remains PARTIAL: selectable DNS server, additional required record types if applicable, native resolver and Site lifecycle remain open. NTP, SQL, virtualization/cloud and other unimplemented original adapters, scalar aliases, granular SNMP acquisition, complete independent continuous time/Recovery and historical SLA, independent cross-Site Service Catalog, composite event authority, Unicode PDF and remaining original report scopes remain open/partial. PARITY-05 NOT_STARTED because functional dependencies remain incomplete, not solely native verification. Original 160 requirements, 15 groups, 11 stages and immutable PRODUCT_CAPABILITIES.json retained; no waiver. R8 FROZEN. Production NO-GO, IMPLEMENTED_TESTING_DEFERRED, PARITY-04 PARTIAL, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. Missing early ~540 MB history remains missing. No live device, external DNS or SMTP traffic, Git, deployment, native PostgreSQL, or release action in this development.

Testing evidence is external to prevent self-referential archive hashes. Local SQLite and resolver/SMTP/worker fixtures, with existing adjacent regression tests; see exact source and independent extraction receipts in Verification.md/Evidence.zip. Historical PASS is not transferred.

## Preserved parent document (verbatim)

# 2026-12-10 — original PARITY-04 continuation (PARTIAL)

Sole direct parent: 783-file Site-Archive-Observed-Policy-Time SHA-256 `5e1f829def73a033dbbe324d7477d202f38179ca916479ec5d91111b784c1a8d`. No product version, new roadmap phase or acceptance change.

New executable product functionality: explicit current report calendar for Site availability with selected weekdays, one daily shift, optional overnight carry, IANA time zone, explicit holiday and make-up dates. Holidays close their whole local date including carry-in; ambiguous/nonexistent DST boundaries refuse. Maximum 64 dates per exception list. Uses existing interval retention and authority; no retroactive policy or historical timezone authority. Business calendar downtime intervals are clipped from observed Down spans, with incomplete boundaries, not reconstructed incidents. Existing fixed UTC+8 weekday report remains available.

Site sensor-time report can evaluate explicit per-report availability and coverage thresholds. Optional selected all-required service for 1–8 existing materialized Sensor IDs in current configured Site scope, including Unknown for absent evidence: any observed Down is Down, all Up is Up, otherwise Unknown (including Paused). Full-period and optional business-time availability/coverage/target and observed downtime. These are per-report selections, not saved business-service definitions, historical contracts, historical roster or targets. Existing 30-day retention, current pairing/roster identity and raw/archive budgets remain unchanged. No changes to source projection, capture, archives or remote stop authority.

Local observed policy time records paired observations for existing dependency recovery Wait and maintenance recovery Wait separately, following existing gate and rule state, without changing alert state or authority. These are observational estimates only and are not excluded from SLA; existing Stop-check and Dependency exclusions and baseline remain unchanged. Existing 20-second bounded consecutive observations, 1-second wall/monotonic tolerance and 30-day retention preserved. Wait observation has separate 64-entry budget and 64-device candidate cap; no credit beyond evidence. Grace is not physical quiescence, and no retroactive reconstruction. 

Open: remote Site timed Stop-check and authenticated drain/acknowledgement; distributed/native and all-adapter coverage; independent continuous stop/dependency/wait proof; historical Site members, targets, saved business service definitions and historical calendar contracts; full multi-shift/calendar policies and full historical Site/business-service SLA; complete incident reconstruction and original report export/scheduling requirements. PARITY-05 NOT_STARTED because prerequisites remain open. No actual remote action, device contact, deployment, SMTP, Git, installer or migration execution. Missing early ~540 MB history remains missing. All original 160 requirements/15 groups/11 stages and acceptance retained; PRODUCT_CAPABILITIES.json byte-identical. R8 frozen; R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Work-source selected regression 87 PASS; detached receipts authoritative, clean-extract result recorded separately.

---

## Previous contents preserved verbatim

# 2026-12-10 development checkpoint — original PARITY-04 scoped Stop-check and Site availability

Sole exact direct parent: 774-file Central-Stop-Check SHA-256 `5b9c79bcd6565666ecc5ce3f374745c7bb2a09af14b676b4f563944e7ce5db32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed exact acquisition Sensor/Group local SQLite Stop-check, existing Device hold preserved, paired HTTP/TLS, independent scheduled jobs, shared claim/drain, explicit batch cancellation/expiry, current Paused/fresh-after-hold and continuity break. Fresh canonical Site projection captures separate authenticated-path Site SLA evidence pinned to existing pending sample/roster/pairing, bounded agreeing-pair seven-day current-scope HTML availability/coverage and per-Sensor targets, optional UTC+8 weekday business hours. No prior-source credit, no silent history reconstruction, no new remote authority. See `PARITY04_SCOPED_STOP_SITE_AVAILABILITY.md` for exact limits and actual changes. New scope is exact acquisition snapshot (128 jobs); all-Service manual path conservatively refuses held acquisition. Site report is current materialized Sensor scope, 32 Sensors/24,000 rows, not full Site denominator/historical roster/business-service SLA. No independent pause/dependency exclusion, no remote/distributed Stop-check closure, no new Site archive/calendar/target or PARITY-05 expansion. All original 160/15/11 requirements, formal register, historical sections, prior residuals and acceptance retained. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual device, SMTP, native PostgreSQL, live deployment, Git, product version, new stage or RPM. Matching installer NOT_BUILT. Exact current source/clean-extract receipts detached; historical counts not new credit. Preserve prior missing early ~540 MB archive flag.

---

# 2026-12-10 development checkpoint — PARITY-04 notification-only pause and interval reporting

Exact sole 766-file Reliability-Continuity-Group-Delivery parent `0f84c536d999113ef228907a3bad0ba7a174aa5c605ef61e01385bae1a67feca`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed central Sensor/Device/Group Notification-only holds (5/60/1440 minutes, explicit resume, expiry, reason, operator and recorded history), existing CAS delivery deferral, observed dependency phase audit, optional daily state interval evidence, current UTC+8 weekday business-hour evaluation and incomplete observed Down list. See `PARITY04_PAUSE_INTERVAL_REPORTING.md` and `CURRENT-STATUS.md`. No full Stop-check, independent pause/dependency SLA exclusion, Site/business-service SLA, historical group/calendar/target contracts or scheduled report closure. PARITY-05 independent policies, escalation, on-call and actual delivery remain not started except existing prerequisites. Original 160/15/11 requirements, register, historical sections, all prior residuals and acceptance retained; R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Selected worktree 101 PASS (10 new); exact clean-extract evidence detached. Native 0/16 NOT_RUN, full regression NOT_RUN; all four release flags false. No real equipment, SMTP, native migration, Git, deployment, product version, new stage or RPM. No matching installer.

---

# 2026-12-10 development checkpoint — PARITY-04 long-period reliability and delivery hold

Exact sole 763-file Daily-Availability-Recovery parent `f58be1d7ea8a411db76aec21a314d7e88ea9300869889ad17a8a45b5b5a20d32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual bounded daily identity-linked fragments and 30-calendar-day detection-based MTTR/MTBF across archive/raw boundaries; legacy days not reconstructed, 7/30 retention unchanged. Current ordinary-group central Sensor-seconds overview (not historical membership/business SLA), and maintenance-aware pending alert delivery deferral without consuming SMTP attempts. See `PARITY04_RELIABILITY_CONTINUITY_GROUP_DELIVERY.md` for exact semantics and residuals. PARITY-04 active PARTIAL, PARITY-05 delivery prerequisite only, no full notification policy/on-call/escalation, stop-check/manual pause timeline, business-time or Site SLA. Original 160/15/11, acceptance and formal register unchanged; prior residuals retained, R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, all release flags false. No live actions, native PG migration, deployment, RPM, Git, product version or stage change. Exact selected evidence detached; no matching installer. Future authorization explicit.

---

# 2026-12-10 development checkpoint — PARITY-04 daily availability and recovery wait

Exact sole 760-file Availability-Service-Cadence parent `b365dbc1a9c1820aae85f497d46bc6000ace0a24d7153af3d5ff6ad268084154`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual SLA daily evidence preservation before raw retirement (online and offline), 30 UTC+8 calendar-day HTML/CSV, current per-Sensor SLA/Coverage targets, retained-detail bracketed MTTR/MTBF, historical maintenance intervals and named-central-device opt-in recovery wait with new valid observation. See `PARITY04_DAILY_AVAILABILITY_RECOVERY.md` for exact semantics and residuals. Seven-day raw/30-day aggregate retention unchanged; Unknown missing evidence, no fabricated SLA or archived episode reconstruction. No full manual pause/dependency timeline, stop-check, group/site/business SLA, long-term reliability or scheduled reports. PARITY-04 active PARTIAL, PARITY-05 not started by this checkpoint; prior HIE/DSC and all other residuals retained. Original 160/15/11, acceptance and formal register unchanged; R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live actions, native PG migration, deployment, RPM, Git, product version or stage change. Exact selected test results detached; no matching installer. Future source/deployment authorization remains explicit.

---

# 2026-12-10 development checkpoint — PARITY-04 evidence-bounded availability and Service cadence

Exact direct parent: 756-file Typed-Rollout-Calendar SHA-256 `f9d209e9dc55d2245536335db8e38d3e92ad8cd05e7e517e1cb9afa26615ee6a`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Owner-authorized original PARITY-04 SLA-01/02/03 actual conservative time-weighted central availability, coverage and incomplete downtime intervals from linked agreeing retained samples; Unknown and identity-bound maintenance preserved, no historical count extrapolation. HIE-02/08 reviewed per-Service cadence override in actual scheduler, HIE-07/DSC-06/07/08 disabled Ping template snapshot, DSC-05/10 explicit retained discovery dismissal. See `PARITY04_AVAILABILITY_CADENCE.md` for precise scope, schema, limits and all remaining functional requirements. PARITY-03 remains PARTIAL; PARITY-04 source active PARTIAL, no formal acceptance promotion. All original 160/15/11 and requirements retained; register byte-identical, R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. No new probes/credential authority, no product version or stage change. Native 0/16 NOT_RUN, full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual equipment, PG migration, deployment, Git or RPM. Exact final selected tests detached; no matching installer. Future source/deployment authorization remains explicit.

---

## 2026-12-10 — PARITY-02 explicit Sensor dependencies and independent Ping observers

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact owner-authorized 742-file Link-Policy-Bounded-Persistence parent `236da1322ec92c02a5ddc43e98b4cf27d124d74182f003e64770d8adff9c1d2d`. `PARITY02_SENSOR_DEPENDENCIES_PING_OBSERVERS.md`: actual persistent same-scope Sensor UUID rules, confirmed Down/Unknown/Paused, AND/OR, cycle/depth/budget and exact edit revision, recovery dwell with fresh child acquisition, event/alert admission; selected pure Poll transition-based suppression/clear and non-notifying bounded flap summaries; independently granted HTTPS observer Ping jobs and separate noncanonical history with pairing/target/profile/owner revocation; Site raw receipt retained and strict derived projection/clear atomic with stale service target refusal. Additive core schema; no product version or phase change. Original register byte-identical, 160/15/11 and all acceptance retained. PARITY-01 and PARITY-02 PARTIAL; ADP-02 actual observer-only source path but native multi-site not qualified. Direct same-scope rules only; no extra polls, no continuous unchanged-Down suppression renewal, no complete flap noise collapse; all Adapter/fleet budget and remaining topology/metrics acceptance open. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live actions, native PG migration, RPM, deployment or Git. Exact final tests detached. Historical contents below retained verbatim.

---

## 2026-12-10 — PARITY-02 selected link alarm policy and bounded central persistence

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole 740-file Atomic-Monitor-Persistence parent `d39dc85e90a978a6ecd5c19791a0c082dec1491d511266bd42a4224ec44bba69`. Owner-authorized PARITY-01 remaining integration and entry into original PARITY-02. `PARITY02_LINK_POLICY_BOUNDED_PERSISTENCE.md` records eight terminal save attempts per scheduler tick; central raw interface/topology transaction, derived strict projection rollback, once-per-round endpoint Sensor aggregate; default collect-only link status, operator-selected existing Channel policy, wire trap evidence plus fresh confirmed poll before downstream suppression, fresh bounded topology and expiry re-evaluation; missing/malformed central MAC and collected route freshness correction. PARITY-01 and ADP-02 remain PARTIAL, simultaneous multi-site observations NOT_IMPLEMENTED; explicit master Sensor AND/OR and recovery wait, full Adapter/budget integration remain open. PARITY-02 source work started, formal register byte-identical; original 160/15/11 and acceptance unchanged. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new product version or stage, live actions, RPM, deployment or Git. Actual exact-tree tests in detached verification. Historical contents below retained verbatim.

---

## 2026-12-10 — PARITY-01 central atomic monitor persistence and shared presentation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole 737-file Shared-Contract parent `49fb83233aca777a64d3791c057e713302150bff903a6addba06374d498ee2f7`; owner-authorized original PARITY-01 continuation. `PARITY01_MONITOR_PERSISTENCE.md` records actual retained raw service sample identity, additive nullable SQLite/PG DDL, target-batch atomic persistence through the existing transaction fence, target-scoped alert reconciliation, delivery-time current primary, bounded vendor decimal conversion, shared Ping validation and grouped chart point inspection. Original Ping degraded-history/current-state contract retained. No universal adapter, permanent deduplication or fleet write-budget claim. SEN-01/03/04/05/07/08/09/10 and ADP-02 remain PARTIAL; PARITY-02 not started by this continuation. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED; 160 capabilities/15 groups/11 stages and original acceptance unchanged, formal register byte-identical. No new product version or roadmap phase. Selected final evidence is detached; native loopback ICMP permission failure inherited and excluded from PASS. Native 0/16 NOT_RUN; full-product regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live migration, equipment collection, deployment, RPM or Git. Historical contents below retained verbatim.

---

## 2026-12-10 — PARITY-01 shared Sensor/Channel functional continuation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-approved return to existing PARITY-01 from frozen exact 735-file Stale-Deprovision parent `1bac04e60fe02d04df68e6e1d2a05bb6ed503071860d2b35513874eab2492f76`. No new product version or roadmap stage. `PARITY01_SHARED_CONTRACT.md` records actual shared-contract changes: typed sample replay identity/conflict refusal, selected current primary view with stale-policy Unknown, strict typed values/counter parsing/rollup, target-batch Channel transaction and transactional legacy scalar history rekey on explicit inventory rename. SEN-01/03/04/05/08/09/10 remain PARTIAL; notification-wide primary, complete adapter/schema migration, raw poll persistence budget and native qualification remain open. SEN-07 and ADP-02 then PARITY-02 only after required shared dependencies. R8 frozen, no R8/SITE-04 implementation mutation, R6/R8 OPEN and SITE-05 NOT_STARTED retained. Original capability register and all 160/15/11 requirements and acceptance preserved. Exact final test evidence detached; parent native loopback ICMP fails in restricted environment, no PASS credit. 0/16 native gates; full-product regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live deployment, Git, RPM or actual native service operation. Prior complete historical contents follow verbatim.

---

> **2026-12-09 SITE-04 authorized remaining functional development (existing R3–R8; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent R1-R2-Diagnostic-Corrective SHA-256 `42f86e958d54132502564758bd87ea2734dfb39ce358914d2a04c07d1c4a57d7`. R3 negotiated positive large-route sample (32 status successors; full 128 row cap unchanged), optional 16 mapped contexts (default 8). R4 AOS-CX CPU/memory profile. R5 negotiated typed legacy scoped IPv4 neighbor explicit invalidation, exact history only. R7 bounded nonadjacent applied IP/FDB return when every disjoint intervening completed receipt retained. R3/R4/R5/R7 partial; R6 trusted ASIC/leaked-prefix acquisition and R8 multi-host custody remain open. Existing R1/R2, V10 Guard, schema, product version and all original acceptance, defects and qualification requirements retained. No new phase, SITE-05 NOT_STARTED (source integration incomplete), original acceptance NOT_QUALIFIED; scope_complete=false; installation_approved=false; release_eligible=false; full_regression_green=false. See `SITE04_REMAINING_SOURCE_DEVELOPMENT.md` and detached actual verification. Historical content below retained in full.

> **2026-12-09 SITE-04 authorized R1/R2 corrective (existing SITE-04 only; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Historical-Inventory-Reconstruction SHA-256 `e1b619eac5140a1a8d0be6038b8695843e61efff50357aacb94e13b8286623e0`. Final Source Functional Closure Review R1/R2: response-local aggregate non-secret `snmp_assignment` reason counts on authenticated existing assignment API; exact receipt-local IF/IF-X omission reasons in null-valued historical samples, mixed known vendor root failures, matching mixed route resource hints in historical/archive and durable readers, existing channel history page shows saved Unknown reason. Existing HMAC jobs, admission, resource/row/job limits, wire observation validation, V10 guard, schema, feature flags, product version and all mutation/negative/forwarding authority unchanged. No new phase or SITE-05. R3–R8 and all 160 capabilities/15 groups/11 phases and gate, original acceptance requirements, defects and qualification obligations retained. Original acceptance NOT_QUALIFIED; scope_complete=false; installation_approved=false; release_eligible=false; full_regression_green=false. See `SITE04_R1_R2_DIAGNOSTIC_CORRECTIVE.md` and detached actual verification for the tested subset and remaining limits. Historical content below is retained in full.

> **2026-12-09 SITE-04 — Historical Inventory Reconstruction & Remaining Source Gap Consolidation (bounded PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole direct parent Forwarding-Historical-Topology-Corrective `a4c74da0ea27fbd3da4cadb679ce510c5a6e988d846cd10d59c5096e3c7ff71c`. Admin read-only observation-cutoff query separates retained archive graph and exact admitted LLDP/CDP/ENTITY reports, latest retained durable checkpoints (no rewind; historical and current admission), and cutoff-filtered paginated long-term lifecycle receipts. No synthetic state, physical topology, forwarding, removal, new schema, V10 Guard, wire, flags, product version or deployment. Original 160 capabilities/15 groups/11 phases/gate, acceptance criteria and defects retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; scope_complete=false; installation_approved=false; release_eligible=false; full_regression_green=false. See `SITE04_HISTORICAL_INVENTORY_RECONSTRUCTION.md` and detached exact-candidate evidence. Original content below intact.

> **2026-12-09 SITE-04 Forwarding Authority & Historical Topology Functional Closure (bounded PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Vendor-Adapter-Coverage `b7886bf4cad70495a635301cbd897b14661cc7b841e9d462fe5344347fd712d9`. Exact retained receipt provenance and time-skew review per candidate, same-receipt CEF/RT policy evidence, and two-cutoff reported route/edge comparison under one read snapshot. No actual hardware/ECMP/route leak/packet forwarding or physical deletion authority. Existing V10/schema/wire/version and original scope preserved; SITE-04 PARTIAL; SITE-05 NOT_STARTED; scope_complete=false; installation_approved=false; release_eligible=false; full_regression_green=false. See `SITE04_FORWARDING_HISTORICAL_AUTHORITY.md` and detached actual evidence. Original text below retained.

> **2026-12-09 SITE-04 — Vendor Adapter Completion & MIB Coverage Closure (bounded PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent `2453b58ee533eb24e4ee407ca50bf216913a2a498806c11271689422e971095d`. ArubaOS Controller WLSX CPU/memory/processor and metadata profile; FortiGate 1.1.0 existing interface/VLAN roots project typed VDOM, bandwidth and VLAN fields; strict profile OID/index/dependency checks, exact prefix selection, independent typed omitted-measurement Unknown and historical UI. No Aruba/Fortinet hardware FIB, full arbitrary MIB coverage, physical identity or forwarding proof. V10/schema/wire/product version unchanged. All 160 capabilities/15 groups/11 phases/gate, original acceptance and defects retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; scope_complete=false; installation_approved=false; release_eligible=false; original/native qualification and full regression open. See `SITE04_VENDOR_ADAPTER_COMPLETION.md` and detached actual evidence. Historical content below intact.

> **2026-12-09 SITE-04 — Remaining Functional Gap Closure (bounded PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Consolidated-Resource-Lifecycle `e5dd7fe95d176790a7dae4ffb70759a91d5ea796737abe73544e14412d7ae9a9`. Existing mapped RT/CEF/aggregate FIB explicit coverage must agree with normalized evidence; conflicting positive CEF/aggregate sysObjectID refused, collector isolates both as unstable_snapshot. Same-receipt exact RIB prefix/next-hop/ifIndex tuple comparison in historical CEF display only, ambiguous or incomparable stays unselected; no ASIC/ECMP/route leak/path proof or new canonical authority. Parent already isolated TimeoutError via OSError; no redundant change. No verified Aruba/Fortinet FIB adapter, full arbitrary MIB coverage, original isolated subnet/device credential acceptance or native qualification yet. Original 160 capabilities/15 groups/11 phases/gate, all defects and acceptance obligations retained. No schema/V10/protocol/flag/version/RPM/deployment change. SITE-04 PARTIAL, SITE-05 NOT_STARTED, `installation_approved=false`, `release_eligible=false`. See `SITE04_REMAINING_FUNCTIONAL_GAPS.md` and detached actual evidence. Historical content below intact.

> **2026-12-09 SITE-04 continuation — Consolidated Resource Lifecycle & Original Acceptance Gap Review (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Permanent-Resource-Ledger SHA-256 `65c41af63ad8b21e2dcae9e9b794c7fbc513f0a971afd551a1536c20accaa2e1`. Existing default-off V10 historical ledger now captures exact prior positive provenance for applied IP/FDB removals and narrow adjacent-sequence exact mapping returns after raw archive eviction; ENTITY same-qualified-slot reported identity A→B→A can link retained durable receipts. No arbitrary tombstone replay, physical identity/removal, new canonical authority, flag/schema/contract/version or deployment. Original SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 remains unqualified on real isolated subnet/device/TLS. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance, inherited defects and qualification obligations retained. See `SITE04_CONSOLIDATED_LIFECYCLE_ACCEPTANCE.md` and detached actual evidence. SITE-04 PARTIAL; SITE-05 NOT_STARTED; scope_complete=false; installation_approved=false; release_eligible=false; full_regression_green=false. Historical content below remains intact.

> **2026-12-09 SITE-04 continuation — Permanent Resource Tombstone Ledger & Cross-Resource Lifecycle Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent PostgreSQL-Durable-Components SHA-256 `bdd97d5250c2cdd7d42ed4b77f5dbca636d5fbdf5631690b01d50b9d2f729ca2`. Default-off long-term application-append-only historical receipt batches reuse existing applied IP/FDB and admitted route/neighbor/component evidence; no expiry or automatic eviction, bounded capacity failure rolls back event-bearing projection, no backfill or canonical authority expansion. Qualified three-receipt reobservation for route/scoped-neighbor/LLDP/CDP can survive raw capacity eviction, not arbitrary historical replay. SQLite and V10 guarded PostgreSQL source, new table in existing transaction, V6–V9 coordinated upgrade; native qualification remains open. No permanent hardware identity or tamper-proof guarantee, production retention policy unapproved. See `SITE04_PERMANENT_RESOURCE_LEDGER.md` and detached actual verification. All original 160 capabilities, 15 groups, 11 phases/gate, acceptance criteria, defects and qualification obligations remain intact. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. Historical content below remains intact.

> **2026-12-08 SITE-04 continuation — PostgreSQL Durable Component Inventory & Unified Transactional Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Durable-Adjacency-ENTITY SHA-256 `cc0a5ff3e7fd3584ae460b5188f7c7b8caf3a216f2eb4f11454cef3307f6e062`. Existing default-off component inventory is source-extended to exact V9 PostgreSQL guard (`site04-unified-durable-inventory-v9`) with the same 27 guarded tables; coordinated V8 upgrade preserves inventory table/data, V6/V7 paths retained, no mixed old writers. Component-only issued jobs now record independent admission; common transaction fence and READ COMMITTED before roster/checkpoint/cap reads, database clock for durable retention, existing primary/pair/Vault/epoch authority and historical no-store views. Shared bounded 30-day candidate policy remains unapproved. No schema change, permanent ledger, canonical deletion, physical disappearance, installation or release authority. Native PG qualification NOT_RUN; all 160 capabilities, 15 groups, 11 phases/gate, original criteria, defects and qualification obligations retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; scope_complete=false; installation_approved=false; release_eligible=false; full_regression_green=false. See `SITE04_POSTGRES_DURABLE_COMPONENTS.md` and detached actual verification. Historical content below remains intact.

> **2026-12-08 SITE-04 checkpoint — Durable Adjacency & ENTITY Resource Inventory Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Entity-Component-Lifecycle SHA-256 `ae2790916b6abcbe4e9e25b4aa122d86abd21e0538e37502da72928e10a1d806`. Default-off SQLite-only `NETCONFIG_SITE04_DURABLE_ADJACENCY_ENTITY=1` reuses existing route inventory table, shared caps and candidate TTL, tracks actual issued component job admission, independent last-positive resource clocks, complete-proof anchor and ENTITY content/LastChange watermark, current membership/pair/Vault/assignment and historical admin-only no-store view. No backfill, partial positive refresh, permanent identity/ledger, canonical deletion, physical disappearance or forwarding authority. PostgreSQL component expansion blocked pending a coordinated compatible writer contract and native qualification; existing route V8 unchanged. See `SITE04_DURABLE_ADJACENCY_ENTITY.md` and detached actual evidence. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria and unresolved defects retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false, release_eligible=false, scope_complete=false, full_regression_green=false. Historical content below remains intact.

> **2026-12-08 SITE-04 checkpoint — Entity-Component-Lifecycle (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent Scoped-Adjacency-Lifecycle SHA-256 `cb34d8669459d24c27261353fdb5f92cd7ca86bea8b5eb49f6fff1d506df808a`. Default-off authenticated SNMPv3 ENTITY component report binds nine typed columns, two complete visible column scans, exact hierarchy, engine/boot/uptime and stable entLastChangeTime; administrator history compares unique reported identities and anchored parent slots only across adjacent eligible receipts. No permanent identity, physical replacement/removal, authoritative empty, canonical deletion or new schema/phase/release authority. See `SITE04_ENTITY_COMPONENT_LIFECYCLE.md` and detached actual verification. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria and unresolved defects retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false, release_eligible=false. Historical content below remains intact.

> **2026-12-08 SITE-04 continuation — LLDP/CDP Scoped Disappearance & Adjacency Lifecycle Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Scoped-Neighbor-Negative SHA-256 `cdf74283109cc9c13928b2f29dd23c84f6e9f42e42dfae763c49229e57741ab4`. Default-off `NETCONFIG_SITE04_ADJACENCY_LIFECYCLE=1` with positive-network resources, authenticated SNMPv3, explicit Collector capability and HMAC assignment. Two strict typed complete accessible protocol-cache scans with explicit whole-table GETNEXT boundaries and repeated local port/identity/administrative-mode observations, authenticated epoch and uptime bracket. Exact immediate same-job archived live receipt comparisons distinguish scoped non-reobservation, disabled/changed discovery, identity/movement/reindex, and three-receipt reobservation after a visible gap; no aggregate-counter, TTL, physical disappearance, canonical deletion or forwarding authority. Existing seven-day archive and admin no-store history UI reused, no durable adjacency inventory, permanent tombstone, schema, V8 contract, product version or deployment change. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance criteria and all unresolved defects and qualification requirements retained. SITE-05 NOT_STARTED; scope_complete=false, installation_approved=false, release_eligible=false, full_regression_green=false. Native PostgreSQL, SNMPv3 device, HA, mixed-version, browser, scale, RPM and all inherited gates remain open. See `SITE04_ADJACENCY_LIFECYCLE.md` and detached actual verification. Earlier checkpoint statements below are historical.

> **2026-12-08 SITE-04 continuation — Routing Neighbor Negative Authority & Scoped Empty Neighbor Table (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Complete-Scoped-Route SHA-256 `e2860bc28fdb3c420304674d5c55c5728055a4be4610764b7a89e082cd6c46f3`. Default-off `NETCONFIG_SITE04_ROUTE_NEIGHBOR_NEGATIVE=1` negotiated and HMAC-bound to mapped authenticated positive neighbor assignments. Repeated exact modern IP-MIB invalid(2) mapping reads with same interface/IP/MAC and authenticated epoch may attach historical cache invalidation only to an immediately prior exact anchored positive receipt. Two sweeps of explicit modern/legacy MIB GETNEXT boundaries support historical accessible empty view only; no independent neighbor count, hidden-view, atomicity, physical disappearance, canonical deletion, adjacency, FIB or forwarding authority. Durable receipt, independent last-positive times, admission/epoch/retention fences and administrator no-store view reuse existing V8 schema. Legacy positive/Unknown fallback retained. Native PostgreSQL, device, HA and all inherited qualification remain open; no version, schema or deployment change. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria and defects preserved. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_NEIGHBOR_NEGATIVE.md` and detached actual evidence. Previous complete content retained below.

> **2026-12-08 SITE-04 continuation — Authoritative Empty Route Table & Complete Scoped Observation Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Scoped-Route-Withdrawal SHA-256 `083868e7bd4cd8bc1761b75f147336eec1c5770dbd7f8ef906c9ffc63a75d4f7`. Default-off `NETCONFIG_SITE04_ROUTE_COMPLETE_SCOPE=1` is explicitly negotiated, HMAC-bound to mapped authenticated positive/withdrawal route assignments. Stable count/engine/boot/uptime, explicit non-exception GETNEXT outside-table boundary sweeps for zero and second equal complete core scan for nonzero establish narrow historical exposed MIB-view completeness only. Durable scope receipt preserves retained last-positive values/times and separate optional metric authority; subsequent Unknown removes latest completeness marker. No canonical delete/path/forwarding, hidden-view/atomicity claim, schema, version, deployment or release promotion. All 160 capabilities, 15 groups, 11 phases/gate, original criteria, inherited defects and qualification remain. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_COMPLETE_ROUTE_SCOPE.md` and detached exact-source evidence. All historical text below retained.

> **2026-12-08 SITE-04 continuation — Scoped Negative Route Authority & Explicit Resource Withdrawal (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole parent PostgreSQL-Durable-Inventory SHA-256 `b0f051b31772fb46f9b9d79732e2c14d3eb76d2fa00ea5dc4dc97c654beb4197`. Default-off `NETCONFIG_SITE04_ROUTE_WITHDRAWAL=1` requires explicitly negotiated HMAC-bound mapped authenticated SNMPv3 positive routes. Exact repeated notInService(2) core reads, count and engine/boot/uptime brackets; only immediately prior admitted anchored active index/core with <=120-second continuity and receipt age may attach historical withdrawal evidence in existing transactional durable inventory. Retained last-positive resource and Metric timestamps unchanged; no canonical deletion, authoritative empty, routing-neighbor negative, path or forwarding authority. Admin historical receipt separate from raw evidence. V8 and schema unchanged; native PostgreSQL, actual equipment and all original qualification remain open. All 160 capabilities, 15 groups, 11 phases/gate, acceptance criteria, defects retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_SCOPED_ROUTE_WITHDRAWAL.md` and detached actual verification. Previous complete text retained below.

> **2026-12-08 SITE-04 continuation — PostgreSQL Durable Inventory & Transactional Retention Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Durable-Route-Inventory SHA-256 `46e7add76721daf93d8dd656904c3a754a60b7827297649bfa30026fca0138f1`. Source-implemented default-off PostgreSQL durable route/neighbor inventory reuses the SQLite checkpoint and retention rules. V8 contract `site04-durable-route-inventory-v8` adds the new table to the exact statement-trigger barrier; explicit coordinated V7/V6 upgrade, transactional DDL and Controller registration, no old writer coexistence or downgrade. Shared write fence precedes capacity reads; READ COMMITTED mutation required; database clock governs PG durable evidence TTL; compatible primary and external pairing fence the historical view. No new routing/negative/empty authority, wire protocol, product version or deployment. Native PG/HA, recovery and all other inherited qualification remain NOT_RUN; source/adapter checks are not native evidence. 160 capabilities, 15 groups, 11 phases/gate, original criteria and defects unchanged. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_POSTGRES_DURABLE_INVENTORY.md` and detached exact-candidate evidence. All previous text retained below.

> **2026-12-08 SITE-04 continuation — Durable Per-Resource Inventory & Historical Retention Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Route-Optional-Metrics SHA-256 `cfc69575eb4094b5923b6635b7ce31410cbc1f9c35c24686ccd9c453dfaa3157`. Default-off `NETCONFIG_SITE04_DURABLE_ROUTE_INVENTORY=1` plus positive route resources enables a bounded SQLite-only additive `site04_route_inventory` checkpoint, atomically captured with admitted route/neighbor raw history, independent last-positive row and Metric timestamps/sequence/body SHA-256, exact roster/assignment/pair scope, conservative late/uptime/legacy boundaries, and separate admin no-store retained-Unknown view. No backfill, current path/negative/empty authority or other category durable inventory. Candidate 30-day original-observation TTL, independent of raw seven-day archive; explicit bounded capacity refusal; no production retention or clear policy approval. PostgreSQL V7 unchanged and this store unsupported there; old writers, native scale/HA/qualification remain open. All 160 capabilities, 15 groups, 11 phases/gate, original criteria, historical defects and qualification requirements retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_DURABLE_ROUTE_INVENTORY.md` and detached actual evidence. All previous text retained below.

> **2026-12-08 SITE-04 continuation — Per-Resource Optional Metrics & Independent Unknown Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Route-Continuity-Freshness SHA-256 `25faa21eb8fc258085acf9d831615d756def0d1e2c8826eca83e5984305071c9`. New default-off `NETCONFIG_SITE04_ROUTE_METRIC_RESOURCES=1` additionally requires positive route resources and explicit worker capability; HMAC binds the mode. Five optional IP-FORWARD-MIB metric cells per full route index have separate typed evidence and last-positive provenance. Valid partial cells are observed independently; unavailable cells never refresh old timestamps; malformed optional columns are refused independently; deadline, budget, required-route and final count/uptime guards remain fail-closed. Bounded replay stops at original scope/assignment/uptime boundaries and at intervening changed core fields for metric retention. No composite current vector, canonical path/ECMP/FIB/negative/empty authority, schema, runtime version or installation change. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria, unresolved defects and qualification requirements remain. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_ROUTE_OPTIONAL_METRICS.md` and detached exact-candidate evidence. All prior text retained below.

> **2026-12-08 SITE-04 continuation — Route Continuity & Typed Freshness (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Route-Resource-Projection SHA-256 `55964f4e084978645c44e038a9fc5db7e890c0d1c702a8c2e96ce84a1cc92087`. Bounded archive replay now stops at an observed route uptime discontinuity; equal/increasing uptime does not prove boot or hardware identity. The latest admitted receipt fences freshness; retained resource values retain the last positive timestamp and sequence, with exact matching table/index diagnostics and later same-slot neighbor mapping evidence where available. New route-gap validation rejects malformed or contradictory indexes and count overflow. Admin graph links to existing immutable archived receipts; no negative, empty, canonical routing, adjacency, FIB or forwarding authority. Existing default-off negotiation, assignment/epoch/roster/restore fences, bounds, wire schema, database schema, product version, original 160 capabilities / 15 groups / 11 phases including gate and all historical requirements remain. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false; release_eligible=false. See `SITE04_ROUTE_CONTINUITY.md` and detached exact-candidate evidence. All historical content below retained.

> **2026-12-08 SITE-04 checkpoint — Route / Routing Neighbor Per-Resource Projection & Freshness Authority (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Vendor-Identity-Projection SHA-256 `8685d0bcf3b600abf116490948c48d1ce2ac3378c04f0db8935d7ca83850aa26`. Default-off `NETCONFIG_SITE04_POSITIVE_ROUTE_RESOURCES=1` uses explicitly negotiated HMAC-bound assignments, bounded positive per-index observations and archive-backed per-resource timestamps. Omitted resources retain their original timestamp and Unknown freshness, not deletion or authoritative zero. Positive route and scoped neighbor observations never enter canonical SSH routing, adjacency or path inference; independent RT/FIB diagnostics retain separate authority. No new schema, product version, RPM, deployment or release approval. All original 160 capabilities, 15 groups, 11 phases/gate, acceptance criteria, unresolved defects and qualification requirements retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false, release_eligible=false. See `SITE04_ROUTE_RESOURCE_PROJECTION.md` and detached exact-source evidence. Historical content below remains intact.

> **2026-12-08 SITE-04 checkpoint -- Vendor-Identity-Projection (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Extended-Negative-Tombstone-Ledger SHA-256 `59b9b12d2efbbc46228ef4bb499043f9e4021421d841c8084e98af663a7768cb`. Default-off explicitly assigned positive vendor/identity mode supports per-OID upserts, retained Unknown freshness fencing, typed omission history and conservative coherent chassis replacement; incomplete identity is raw-only and never grants joined chassis authority. Admin current/history resource views are bounded and archive-backed. No schema, product version, negative authority, new phase or release promotion. See `SITE04_VENDOR_IDENTITY_PROJECTION.md` and detached actual verification. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria, unresolved defects and qualification requirements retained. SITE-04 PARTIAL; SITE-05 NOT_STARTED; installation_approved=false, release_eligible=false. Historical content below remains intact.

> **2026-12-08 SITE-04 checkpoint — Extended-Negative-Tombstone-Ledger (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact sole parent Scoped-Resource-Disappearance SHA-256 `254b06ab00345b4d1e2d93379cd7b25c4c217beb84c4821ae1e4580f62bfb4e0`. Default-off extended negative authority uses explicit RFC 4363 Q-BRIDGE-MIB per-FDB-ID/MAC invalid(2) status, repeated exact reads, existing authenticated engine/boot/bridge epoch and exact immediately prior live projection fences. Controller-generated resource lifecycle ledger is stored separately from immutable raw data in an additive `site_snmp_history.resource_ledger` column; actual applied IP/FDB removals and bounded same-assignment authenticated re-observations are recorded atomically, never inferred from legacy receipts. History byte/age/row limits include the ledger; admin-only filtered timeline and detail show mapping keys, reason and prior receipt. No new phase, product version, V7 contract change or release promotion. LLDP/CDP absence and counters still do not grant deletion authority. See `SITE04_EXTENDED_NEGATIVE_TOMBSTONE_LEDGER.md` for limits and external exact-source test receipts. All original 160 capabilities, 15 groups, 11 phases/gate, acceptance criteria, historical defects and native qualification remain; SITE-04 PARTIAL, SITE-05 NOT_STARTED; installation_approved=false, release_eligible=false. The historical content below remains intact.

> **2026-12-08 SITE-04 checkpoint — Scoped-Resource-Disappearance (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Exact parent Positive-Network-Resource-Projection SHA-256 `4e81716917f01dc9990d7eaf4e7c76c47d20e58af21d0bc140e61ca1e0381bac`. New source-only, default-off `NETCONFIG_SITE04_SCOPED_DISAPPEARANCE=1` requires `NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES=1` and authenticated SNMPv3 with explicit assignment negotiation. RFC 4293 exact invalidated IP mapping and RFC 4363 scoped Q-BRIDGE dynamic-zero evidence can reconcile only the immediately prior, recent, exactly matched live positive resource keys, with authenticated engine/boot and uptime continuity, bridge identity for FDB, existing HMAC/Vault/roster/restore/projection authority and atomic removal/archive. All other gaps remain Unknown; no whole-table non-IF clearing or physical disappearance proof. No schema, V7, product version or release-gate change. See `SITE04_SCOPED_RESOURCE_DISAPPEARANCE.md` for exact boundaries; external exact-source verification report and evidence are authoritative for test results. All original criteria, defects and native qualification requirements retained; SITE-04 PARTIAL, SITE-05 NOT_STARTED; installation_approved=false, release_eligible=false. The historical text below remains intact.

## SITE-04 continuation — IP Neighbor / FDB / LLDP / CDP Per-Resource Projection (2026-12-08)

**Current development baseline: Positive-Network-Resource-Projection; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent Resource-Projection-Freshness SHA-256 `e48a2801744a570971aa2df41af31a059f2e1c2d7b67ec3cdc47706ebaf8c423`; exact 606-file byte/size/mode manifest verified before implementation. All original 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria, inherited defects and qualification requirements remain. SITE-05 NOT_STARTED; `installation_approved=false`, `release_eligible=false`. Earlier sections are historical.

Default-off `NETCONFIG_SITE04_POSITIVE_NETWORK_RESOURCES=1` adds explicit HMAC-bound assignment and positive-only result mode for unscoped IP neighbors, FDB, LLDP and CDP. Completed bounded walks isolate individually invalid rows; indexed address consistency, FDB mapping, remote identities and conflicting keys are checked. Only independently validated returned rows upsert existing canonical keys; omitted rows keep timestamps and cannot become current through sibling updates or ownership removal. Legacy lossy ARP/MAC mirrors refuse conflicting or retained alternate scopes, no automatic deletion or eviction; 4096 retained keys per device/table/protocol capacity fence. Existing lower-fidelity category guard and prior Interface mode remain. Current topology/endpoint readers and history/HTML/CSV distinguish positive evidence from absent/Unknown coverage; missing adjacency cannot grant a non-transit inference and bridge port zero cannot grant forwarding evidence. No new negative authority, schema, version, RPM, deployment or release promotion. Other resource types, complete per-resource disappearance, non-IF authoritative empties, permanent identity, cross-source merge, mixed-version and native qualifications remain open. See `SITE04_POSITIVE_NETWORK_PROJECTION.md` and detached exact-candidate verification for actual test evidence and detailed limits.

---

## SITE-04 continuation — Per-Resource Projection & Freshness Authority (2026-12-08)

**Current development baseline: Resource-Projection-Freshness; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole parent Resource-Identity-Continuity SHA-256 `e552ffd05501dde0ab69a5438856f12eb291bdddcf0f2610dbcd42d0cbfe512c`; exact 604-file manifest verified before implementation. All original 160 capabilities, 15 groups, 11 roadmap phases/gate, acceptance criteria, defects and mandatory qualifications remain. SITE-05 NOT_STARTED, `installation_approved=false`, `release_eligible=false`. Historical sections below remain historical.

New **interface-only**, explicitly opt-in positive projection (`NETCONFIG_SITE04_POSITIVE_INTERFACES=1`, default off) binds a new assignment flag into the existing HMAC and requires a new `positive_only` result flag. Both peers must support the contract; no mixed-version production approval. A bounded successful strict walk may retain validated core IF rows despite orphan or incomplete sibling rows. Only returned rows update canonical statistics/counter state/topology identity; omitted rows retain timestamps, become Unknown and cannot regain currentness through removal of site ownership. Rates require the immediate compatible predecessor; omissions, missing/conflicting history or resource capacity refusal break continuity. First known omissions can write history-only null-valued Unknown samples, not alerts. Current Channel and topology readers, SNMP WebUI/CLI and historical graph distinguish current positives from retained evidence; counts do not prove full inventory. Existing scoped IF zero proof unchanged. No automatic deletion/eviction, new DB schema, product version, RPM or deployment. Retained union over 4096 refused fail-closed. Other resource categories, full positive completeness, non-IF empties, all earlier defects and native/HA/equipment/browser/performance/AlmaLinux/RPM/full regression qualifications remain open. See `SITE04_RESOURCE_PROJECTION_FRESHNESS.md` and detached actual verification.

---

## SITE-04 continuation — Resource-Level Typed Unknown & Identity Continuity (2026-12-08)

**Current development baseline: Resource-Identity-Continuity; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent Row-Coverage-Mapping-Fence SHA-256 `0ac54d8536ba21202a6743d1d5a61bb80e9b8a621737c7a273f27fd86e80bfcf`; 602/602 manifest entries and six detached delivery checks verified. Preserve all original 160 capabilities, 15 groups, 11 phases/gate, original acceptance criteria, unresolved defects and mandatory qualifications; old sections remain historical. SITE-05 NOT_STARTED; `release_eligible=false`, `installation_approved=false`.

New bounded `SITE04_RESOURCES_V1:` diagnostic reuses `detail` and the existing table-state/reason contract, adds numeric raw table index and fixed gap reason only, at most 12 hints / existing 1500-character budget with explicit omission marker. IF/IF-X join checks reject IF-X-only orphan rows and incomplete base IF-MIB rows before canonical replacement, so missing base counters cannot become legacy stored zero for new strict collections. Complete core IF rows with absent optional IF-X data remain observed, with per-row/whole-table Unknown hints; do not merge stale optional values. LLDP/CDP unparseable identities and IP-neighbor/FDB malformed or unjoined rows report their known raw indexes where available. Critical gaps preserve the prior whole category, not a partial resource merge; availability remains Unknown. Existing Controller assignment/epoch/roster/restore/admission/history guards and admin history page reused. Site current and history-only counter derivation now compares a digest of full normalized ifIndex, name, description, physical address and ifType, including field absence; changed/missing exact identity or legacy persisted state without digest requires a fresh baseline. Central counter behavior unchanged; historical source/job/age constraints unchanged. A digest is not proof of permanent hardware identity. No new schema/wire field, version, RPM, deployment or count/clearance authority. See `SITE04_RESOURCE_IDENTITY_CONTINUITY.md` and detached actual verification for limits. Full non-IF empty-table authority, complete resource enumeration, mixed-version/native qualification and all other inherited defects remain open.

---

## SITE-04 continuation — Row Coverage, Mapping Dependency & Unreturned Evidence (2026-12-08)

**Current development baseline: Row-Coverage-Mapping-Fence; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent Remaining-Table-Coverage SHA-256 `8f202ec2666d65d652d18768fbf4ccfa605b0329aaa3a116cc44f69861d6c3e1`, 600/600 detached manifest entries verified before edits. All 160 capabilities, 15 groups, 11 roadmap phases/gate, original acceptance criteria and outstanding defects remain. Historical sections below are not current candidate attestations. SITE-05 NOT_STARTED; `release_eligible=false`, `installation_approved=false`.

Existing SITE04_TABLES_V1 now detects gaps across returned row indexes, not merely presence of columns anywhere. New Site worker classifies unparseable LLDP/CDP as typed Unknown before admission using the existing controller normalization guard; explicitly tagged observed unparseable reports are refused. Strict Site FDB collection checks each positive bridge-port join and each Q-BRIDGE FDB-ID mapping without coercing malformed raw scalar types; a missing dependency yields Unknown, not canonical replacement. Shared FDB VLAN ambiguity and legitimate zero-port semantics remain, subject to prior guards. Central collection behavior and legacy untagged controller admission are preserved. Missing worker receipt/early failure now supplies assigned table names as `not_collected` (no returned table receipt, not proof no device I/O occurred) and an independent aggregate reason. UI explains row gaps and unreturned receipt semantics. No new count/empty/forwarding authority, schema, wire field, credential, deployment, RPM or product-version change. V7/26-table guard, default-off, epoch/roster/restore fences unchanged. See `SITE04_ROW_COVERAGE_MAPPING_FENCE.md` for limits and exact detached verification for actual tests. Full remaining authoritative empties, resource identity coverage, all inherited defects, native device/PG/HA/AlmaLinux/browser/performance/RPM/full regression remain open.

---

## SITE-04 continuation — Remaining Authoritative Empty Tables & Per-Table Unknown Coverage (2026-12-08)

**Current development baseline: Remaining-Table-Coverage; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent Offline-Restore-Epoch-Fence SHA-256 `6bc8dc53e16ee1d72f1063759a0366bc22f69d79bb1bf498284311291141bb64`, 598/598 detached manifest entries verified before edits. All 160 capabilities, 15 groups, 11 roadmap phases/gate, original acceptance conditions and open defects are retained. Earlier sections remain historical. No new DB schema, Collector envelope fields, guard migration, product version, RPM, deployment or release promotion. PostgreSQL guard remains `site04-offline-restore-v7` (26-table guard). SITE-05 not started.

Bounded `SITE04_TABLES_V1:` detail carries fixed per-table reasons on existing Unknown/observed results, preserving legacy detail compatibility and existing admission/history/freshness/epoch fences. No diagnostic grants clearance or forwarding authority. Authenticated SNMPv3 zero bridge-port count with stable bridge identity, bracketed uptime and a bounded repeat port-map walk adds a scoped RFC4188 report only; full FDB remains Unknown and canonical data is retained. Raw walk presence is not proof of complete normalized data. New worker treats missing whole required identity/mapping/vendor-root evidence conservatively; older collectors retain legacy behavior. Independent route metric/RT/FIB/resource failures have bounded table reasons, not fabricated zero. Default-off unchanged. See `SITE04_REMAINING_TABLE_COVERAGE.md` for scope, compatibility and remaining gaps; use detached verification for actual selected test receipts. All earlier unresolved defects and qualifications remain open. `release_eligible=false`, `installation_approved=false`.

---

## SITE-04 continuation — Offline Restore & Rollback Credential Epoch Fence (2026-12-08)

**Current development baseline: Offline-Restore-Epoch-Fence; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent Vault-Credential-Epoch SHA-256 `2744f23afdd2b0c46800f092df727a19ca416a55793074841b5cb7a8419b5c05`; six detached checks and 595 parent archive manifest size/hash/mode entries verified. Prior sections are historical. Preserve all original 160 capabilities, 15 groups, 11 phases/gate, acceptance conditions and unresolved defects. No product version, new schema, RPM, Git, deployment or release promotion.

The existing offline lifecycle restore and PostgreSQL rollback-settings switch now require explicit all-writers-stopped confirmation. A protected external sibling epoch is durably pending before replacement and becomes ready only after successful operation; interrupted or failed operations leave recovery blocked (publication ambiguity requires operator review). Local concurrent recovery and active current Vault lock contention are refused. Known HA configurations, cross-home restoration and nested snapshots are refused. Full local SQLite+Vault rollback cannot revive old Site tokens with the external marker intact; fresh re-pairing is required, old pending projection is blocked, SNMP live evidence becomes Unknown, historical evidence is retained. Epoch binds existing opaque job HMAC and HA witness. No agent wire or DB schema change. Exact V6→V7 coordinated PostgreSQL guard transition required; direct older hop refused. No instant disconnected lease recall; no external marker deletion/raw host rollback/old binary or multi-host guarantee. See `SITE04_OFFLINE_RESTORE_FENCE.md` for exact operator trust boundary and limitations. Native PostgreSQL, HA, shared custody, power-loss durability, actual devices, AlmaLinux, RPM and full product regression remain unqualified. SITE-04 remains PARTIAL and SITE-05 not started. Detached reports describe actual selected test receipts; earlier test counts are not carried forward as new evidence.

---

## SITE-04 continuation — Vault All-Writer & Credential Lifecycle Isolation (2026-12-08)

**Current development baseline: Vault-Credential-Epoch; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Empty-Authority-Typed-Unknown SHA-256 `6b33d7f6c847fbfe7cdfb81902fbd65746e1b66dd2df6238306d621157125c91`; six detached checks and 593 parent manifest hash/size/mode entries verified. Earlier sections remain historical. Preserve original 160 capabilities, 15 groups, 11 phases/gate, acceptance conditions and open issues. No version increment, new DB schema, RPM build, Git, deployment or release promotion.

The existing Vault APIs now coordinate local supported readers/writers with a bounded stable sibling file lock plus a per-instance reentrant thread lock; verify exact file identity and authenticate refresh, fail closed on changed master/corrupt/missing file; publish private temporary files atomically with file and directory fsync. Existing Web/CLI merge writers read current state under lock; settings compensation and web credential fork/reference publication use the same lock. Per-reference encrypted random epoch changes each explicit save/recreation, is incorporated in existing opaque job HMAC, and does not leak into DB or result fields. Hold the lock through existing assignment/admission/projection/authority transaction commit when Site SNMP is enabled; obsolete job results cannot be promoted to current observations or assembled across epochs, completed pending evidence archived as retired; legitimate prior history retained. Lock failure is retryable, no SNMP ACK. Default-off controller flow unchanged. Legacy job identities are retired on the new version; disconnected leases still last up to 120 seconds and device-side credential rotation remains required. PostgreSQL `site04-vault-epoch-v6` requires the exact V5 coordinated transition, stop/drain old writers, no trigger removal or new schema.

See `SITE04_VAULT_EPOCH.md` for limits and detached tests. Offline full-home restore/rollback can replace both lock inode and encrypted epoch state, is not covered by online lock, and requires independently verified shutdown/re-pair/revocation before reopening Site SNMP; that workflow is not implemented here. Shared-storage lock behavior and native PostgreSQL/HA/AlmaLinux/device/browser/scale/RPM/full regression remain unqualified. Existing NetFlow and central MAC issues, wider channel test timeout/native loopback Ping environment failure, non-IF full-table coverage and trusted hardware/leaked-prefix/forwarding evidence remain open. SITE-04 remains PARTIAL, SITE-05 not started.

---

## SITE-04 continuation — Non-IF-MIB Authoritative Empty Tables & Typed Unknown History (2026-12-08)

**Current development baseline: Empty-Authority-Typed-Unknown; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Leak-History-Comparison SHA-256 `1b2a70ddfb3fd82ddb40ad890868e0cd1919217d4df73f1d5940ae0c72505079`; six detached checks and 590 parent archive manifest entries verified. Prior sections remain historical. Preserve original 160 capabilities, 15 groups and 11 phases/gate, all acceptance criteria, and existing unresolved issues. No version increment, schema, RPM build, Git, deployment, or release promotion.

New bounded `SITE04_QUALITY_V1:` canonical diagnostic in existing Unknown `detail`, validated on admission, retained in the existing history body, and exposed in detail and graph; old generic details remain legacy_unclassified. No authority change or new wire fields. V5 retained. Known exact-job interface/vendor history samples carry null values and optional `unknown_reason`; no resource inference when ambiguous or absent, no current health or alert changes from history-only replay. Graph distinguishes unavailable/stale/conflict from positively counted zero; UI does not render unmeasured category counts as zero. Non-IF IP-FORWARD-MIB zero proof retained and its count failure/budget/instability typed. Authenticated SNMPv3 empty FDB collection may perform two bounded RFC 4363 dynamic count reads (max 16 FDB IDs) around a second FDB poll and bracket uptime. Zero is a collector-reported scoped observation only, not full-table empty; canonical FDB remains unchanged. No newly guessed OIDs, arbitrary execution, or unverified destructive clearance. Extra read is under existing optional Site SNMP gate (no separate switch); real-device cost and access remain unqualified.

See `SITE04_EMPTY_AUTHORITY_UNKNOWN.md` and detached verification for test scopes. Unproven non-IF full-table empties, per-subtable Unknown granularity, complete typed resource coverage and Vault all-writer lifecycle isolation remain open. Trusted hardware/leaked-prefix/forwarding and additional Vendor adapters remain open; SITE-05 not started. Prior NetFlow and central MAC defects untouched. Native PostgreSQL/HA/AlmaLinux/device/browser/scale/RPM/full regression remain NOT_RUN or incomplete. The wider channel regression did not finish; isolated native loopback Ping failure reproduced in the exact parent, direct ping reports socket Operation not permitted. Do not treat source packaging or selected tests as production approval.

---

## SITE-04 continuation — VRF Leaked Prefix Evidence & Cross-VRF Historical Path Reconstruction (2026-12-08)

**Current development baseline: VRF-Leak-History-Comparison; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Per-Prefix-Hardware-FIB-Offline SHA-256 `a4fa40136a3deff7669e066805d4f8200f0ec911409367d549a82529bdf8f1f9`; six detached parent checks and 587 parent manifest entries verified. Prior sections remain historical. Original 160 capabilities, 15 groups and 11 phases/gate retained unchanged. No version increase, schema, RPM, Git, deployment or release promotion.

Existing administrator-only historical L3 page now supports an explicit distinct peer context comparison on the same archived device. Requires observed, exact longest-prefix match and at most 60 seconds sample skew; separate candidate paths, not a stitched packet path. The new `site_vrf_leak.py` decodes bounded unauthenticated NX-OS IPv4 BGP next-hop VRF report text. Offline explicit binding and exact-prefix/hop comparison can evaluate hypothetical peer-context next-hop lookups only; native-name binding, report identity/time, original exporter, RT import, ASIC and packet forwarding remain unverified. No inferred mapping or auto-admission, no remote command, no new database/schema/Collector/REST contract; V5 remains. See `SITE04_VRF_LEAK_HISTORY.md`. Preserve open SITE-04 issues, trusted cross-VRF evidence, other vendors, native PostgreSQL/HA/AlmaLinux/device/RPM/full regression; SITE-05 not started. Earlier NetFlow and MAC defects remain untouched.

---

## SITE-04 continuation — Per-Prefix Hardware FIB Offline Evidence (2026-12-08)

**Current development baseline: Per-Prefix-Hardware-FIB-Offline; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Hardware-FIB-MultiVendor SHA-256 `da6d454cfa738bba30b82ca202a76fc5ae9bc8bce51df0d80ed21049d6ebf988`; six detached parent checks and 584/584 parent manifest hash/size/mode verified. Prior sections are historical. Original 160 capabilities and their statuses/acceptance criteria, 15 groups and existing 11 phases/gate preserved. No product version, RPM, Git, deployment or release promotion.

A bounded, offline Cisco NX-OS IPv4 line-card report decoder is implemented in `opt/netconfig/netconfig/site_prefix_hardware.py`. It parses the documented `show forwarding route` report format, exact requested Prefix and VRF, per-slot positive rows and explicit Ethernet paths. Input is unauthenticated; no device identity/time, all-slot coverage, negative evidence, ASIC proof, ECMP packet forwarding or real route leaking is asserted. The offline result has `hardware_fib=unverified`, `packet_forwarding=unverified`, `source_authentication=not_verified`. No live job, Collector protocol, API, history storage, GUI or authorization changes; no remote command execution or SITE-05 SSH. Existing V5 guard and coordinated V4-to-V5 requirement remain unchanged; no V6 or new schema. See `SITE04_PER_PREFIX_HARDWARE_OFFLINE.md` for usage and remaining gates.

No functional status promotion: 19 source_present, 90 partial, 49 planned, 2 review_required. Per-prefix trusted device evidence remains incomplete.

---

## SITE-04 continuation — Hardware FIB Evidence & Multi-Vendor Adapter Expansion (2026-12-08)

**Current development baseline: Hardware-FIB-MultiVendor; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Vendor-FIB-Cisco-CEF SHA-256 `4c5305f5ed852c36586089fc62c92597b8730b7f51c70fb6ae61d538e7841608`; all six detached parent checks and 582/582 parent manifest size/hash/mode verified. All prior sections below are historical. No version increment, schema migration, Git, RPM build, deployment or release approval. Historical embedded RPM and release manifests remain unchanged; detached candidate manifests govern this source.

New default-off `NETCONFIG_SITE04_FIB_RESOURCES=1` enables vendor-bound `route_fib_resources` in existing mapped authenticated SNMPv3 route jobs after `snmp_fib_resources=1` capability negotiation. Cached sysObjectID selects Cisco or Arista; live sysObjectID must agree with assigned vendor. Fixed read-only columns, no arbitrary commands, no credential fields. Old agents receive ordinary route assignments. The HMAC assignment identity binds configured adapter; disabling/changing it retires old evidence after the next admitted dispatch. Existing independent Cisco CEF switch remains supported. Cisco TCAM and Arista FIB summary/hardware capacity are aggregate observations, **not per-prefix hardware-install or actual ECMP evidence**. Hardware resource context identifies observed SNMP view only, not VRF attribution. No summation or inferred association to RIB or leaked prefixes. Other vendors, including Aruba/Fortinet, remain deferred. SITE-04 remains PARTIAL. Do not start SITE-05. Preserve all 160 capabilities, 15 groups, 11 phases/gate and original acceptance criteria. Native PG, actual equipment, scale, HA, AlmaLinux, full regression, RPM build/upgrade remain NOT_RUN. Prior NetFlow and central MAC defects not retested.

SITE-04 remains partial. Cisco CEF plus Cisco TCAM and Arista FIB/resource observations do not satisfy full SITE-04. JSON byte-identical; 19 source_present, 90 partial, 49 planned, 2 review_required. Counts are inventory distribution, not engineering completion percentages.

---

## SITE-04 continuation — Vendor FIB Adapter (Cisco CEF), 2026-12-08

**Current development baseline: Vendor-FIB-Cisco-CEF; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent PGVRF-Metrics-RT-Policy SHA-256 `850f351dcd36dbc00d7b51635de03abc8f70db4de7267f4afe067f77eec5033a`. Parent ZIP verified; detached parent per-file manifest not provided. Historical release metadata and bundled historical RPM are unchanged and are not this candidate. The current detached candidate manifest and SHA256SUMS govern this development source. No version increment, Git, RPM build, deployment, new schema or release approval.

Original capability JSON unchanged: 160 IDs, 19 source_present, 90 partial, 49 planned, 2 review_required; 15 groups and 11 phases/gate. Vendor FIB adapter begins bounded Cisco CEF observation only. SITE-04 remains PARTIAL. Hardware installation proof, actual ECMP, other vendor FIB adapters, leaked prefixes and cross-VRF historical paths remain incomplete; no change to acceptance criteria or feature counts.

---

## SITE-04 continuation — PostgreSQL VRF Admission, Route Metrics & RT Policy (2026-12-08)

**Current development baseline: PGVRF-Metrics-RT-Policy; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Lifecycle-Recursive-Candidates SHA-256 `260313c5c77389fbce18f27792cf54b2ddc532289d1f77cb3986030a118e6181`. Historical records below remain historical; no product version/RPM promotion. Original 160 capability items, acceptance criteria, 15 groups and 11 phases including gate remain unchanged.

SITE-04 remains PARTIAL, 19 source_present / 90 partial / 49 planned / 2 review_required. PostgreSQL issued-scope history, raw route metrics, conservative ECMP candidates and positive RT import/export policy evidence added. Actual FIB installation, ECMP traffic selection and leaked prefix/forwarding not implemented/proven. Original JSON remains byte-identical, with no deleted scope or relaxed acceptance.

---

## SITE-04 continuation — VRF Configuration Lifecycle, Recursive Candidates and Interface Identity (2026-12-08)

**Development baseline: VRF-Lifecycle-Recursive-Candidates; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent MultiVRF-Path-ContractV2 SHA-256 `441388814c5cf7ea6bce3a5f6625371426ea2879c68f48195f4ed40aada4b2c3`. The prior release/RPM identities and all historical entries below remain historical, not release promotion.

- Vault mapping save/delete operations now retain bounded, encrypted metadata-only before/after events (max 1,024 events / 2 MiB, 50 per page), atomically with the existing encrypted file replacement. No credentials in events. No pre-upgrade reconstruction, complete older-writer coverage, or concurrent multi-process Vault serialization claim. Authorized `/vault?route_history=1` displays metadata, including deletion and pagination.
- SQLite route-capable dispatch records issued route/scoped-neighbor assignments in existing administrative roster checkpoints. Continuity tracks the opaque job key, context, label and admission start. Changed/removed/re-added scopes suppress prior evidence after the checkpoint. This is an issued-scope record, not a full device configuration ledger or a new Collector lease authority. No PostgreSQL issued-scope checkpoint until version isolation is extended; V2 wire/database contract unchanged. Older history without a checkpoint remains explicitly archive-only. No additional schema.
- History-only next-hop resolution can use validated contemporary interface MAC evidence, with unique device candidate and explicit remote interface candidate/ambiguity. It never uses current inventory, future/stale/Unknown interface evidence, or unscoped neighbor data for named VRFs. A known adjacent address with unresolved identity is not replaced with a recursive guess.
- Same-view recursive longest-prefix candidate resolution (8 recursive levels, 32 recursive decisions and 16 alternatives per root), egress ifIndex consistency, loop/ambiguity/budget checks. Equal-prefix alternatives at either the destination or recursive stage are enumerated (32 paths, 256 decisions, 16 device hops). Exceeded candidate budgets refuse the candidate set. These are candidate control-plane paths, not proven ECMP or packet forwarding. No metric/FIB/flow hash or route leaking authority.
- `/site-snmp-history` shows issued-scope history, candidate paths, recursive chain and interface evidence. Existing single-path summary preserves explicit ambiguity/refusal. Original 160 items and acceptance conditions unchanged; SITE-04 remains PARTIAL (19 source_present / 90 partial / 49 planned / 2 review_required). No Git, RPM, live DB or deployment authorization; native PostgreSQL, HA, devices, AlmaLinux, full regression and upgrade NOT_RUN.
- Remaining: coordinated PostgreSQL admission history, all-writer Vault history/lease epochs, metric/FIB-proven ECMP and cross-VRF route leaking, non-IF-MIB authoritative empty proofs, full typed Unknown coverage and all-reader/writer qualification. Do not advance SITE-05 or claim SITE-04 complete. See detached candidate verification for exact tests and hashes.

---

## 2026-12-08 SITE-04 — Multi-VRF Historical Path & Contract V2 (development candidate, NO-GO)

Exact parent: `NetConfig_SITE-04_2026-12-08_Route-Context-Unknown_PARTIAL_NO-GO.zip` SHA-256 `8df43247d5523d23eb2dec42c113d69e014f6a049b3f511c61d88a50b22816f0`. SITE-04 remains PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Original 160 capability IDs, 15 groups, 11 phases/Gate and acceptance criteria preserved. No Git, package release increment, RPM build, deployment or production DB changes.

- PostgreSQL route admission now requires exact `site04-route-context-v2` controller/node/instance agreement and all 26 existing ENABLE ALWAYS statement guards matching the new function body. A v1 guard is not sufficient. An explicit maintenance upgrade (`NETCONFIG_SITE04_DB_FENCE_UPGRADE=1`, stopped/drained peers, peer identity-lock checks, 5-second table lock timeout, exclusive guarded-table locks, exact v1 catalog recheck, transactional CREATE OR REPLACE and v2 recheck) is integrated before contract registration. Never automatically drop/disable guards; rollback on failure. Fresh guard installation still uses `NETCONFIG_SITE04_DB_FENCE=1`. Both require native qualification before operational use. Existing v1 guard refuses startup without approved coordinated transition. Not a protection against a DBA or all legacy write paths. Auto-failover remains default-off.
- Vault accepts bounded replacement JSON `snmp_route_contexts`: one to eight unique `{context_name,vrf_label}` mappings, authenticated SNMPv3 only. Single mapping remains compatible; list and legacy pair are mutually exclusive; empty/invalid/duplicate entries do not authorize route jobs. All base checks unaffected. Each context has its own HMAC job key and evidence/Unknown. New Collector advertises `snmp_route_neighbors=1` along with `snmp_routes=1`; only negotiated route-neighbor jobs collect IP neighbors inside the exact mapped authenticated context. Scoped neighbors are history-only, never write canonical ARP/FDB or alert state. Older agents keep route-only jobs. Optional route jobs never displace base jobs; scoped neighbor jobs never displace route jobs; total 500 jobs/site. Empty scoped neighbor tables are Unknown, not proof of absence.
- Historical graph groups retained route and scoped neighbor evidence by device and context, keeping latest observation per view, refusing equal-time conflicts and preventing one context's Unknown/empty/retired record from clearing another. Historic scope labels are observations, not a complete or continuous history of mapping configuration. Existing 7-day/4096-row/64 MiB archive per site and 8 MiB graph read budget remain. Route rows bounded to 128 per view; graph refuses excess rather than truncate. Historical path inspection accepts source device, destination IPv4/IPv6, exact context. Longest-prefix lookup refuses ambiguous equal-prefix candidates, limits path to 16 hops, detects loops, distinguishes connected/reject/discard/no-route/Unknown. Next hop requires prior fresh matching interface and reachable modern dynamic/static IP neighbor evidence and unique contemporaneous chassis MAC. Named VRF never uses unscoped neighbor data; same VRF label on remote device is an operator-declared candidate, not forwarding proof or proof of shared VRF. No route discovery, ECMP resolution, recursive next-hop resolution, cross-VRF leaking, interface-MAC identity coverage, or actual traffic-trace claim. Route and neighbor evidence remain separate snapshots, not atomic device state.
- Four selected distinct final source groups: 70 + 41 + 99 + 21 = 231 PASS, 0 FAIL/0 SKIP. 21 new cases in dedicated test module plus expanded generic worker parametrization. SQLite archive, HTTP forms, synthetic SNMP worker and v3 context tests; PostgreSQL guard migration/catalog/authority policy uses test doubles, not native DB. A larger combined run did not conclude and is not counted. Native PostgreSQL/HA/device/AlmaLinux/browser visual/full regression/RPM upgrade qualification deferred. Existing NetFlow failure and central MAC defect not retested. Remaining SITE-04 work: unsupported authoritative empty tables, incomplete typed Unknown, historical mapping lifecycle and complete forwarding evidence, all-writer/reader coverage, native qualification. Do not advance SITE-05 or mark SITE-04 complete.

---

## 2026-12-08 SITE-04 — Route Context & Unknown Evidence (development candidate, NO-GO)

Exact parent: `NetConfig_SITE-04_2026-12-08_Roster-Atomic-Fence_PARTIAL_NO-GO.zip` SHA-256 `14df76b9c032a183f86377e47bb7c2c9f69cc4472cba5c5326fe51b55321dfef`. SITE-04 remains PARTIAL; source implementation and verification are separate. SITE-03 is unchanged; original 160 capability IDs, 15 groups, 11 phases/Gate and all acceptance criteria remain. Real-environment qualification is deferred by the owner. No Git, RPM build, version promotion or production changes.

- Adds negotiated read-only `routes` collection (GET query `snmp_routes=1`, HTTPS and existing default-off Site SNMP gate). RFC 4292 `inetCidrRouteTable` (IPv4/IPv6 unzoned addresses) with fixed ifIndex, type, protocol, active status columns and retained policy OID/index. Count (`inetCidrRouteNumber`) and uptime before/after the walks must match/nondecrease, and column key sets/counts must agree; at most 128 rows. Missing, inactive, partial, malformed, over-budget or unsupported evidence is Unknown. Zero count and empty columns are an observed empty **exposed SNMP view** only, not proof of all device VRFs or atomic network state. No inference of VRF from policy OID. No deletion of current SSH routes or other canonical topology, no inferred physical route link, no changes to alerts. Existing 7-day/4,096-record/64 MiB site retention and bounded chunking/ACK apply; historical graph maximum selected rows increases to 1,600 (8 categories, two observations per device), with the existing 8 MiB and 2,048 route-row/edge separate limits.
- Optional named scope: in the existing Vault entry set BOTH `snmp_route_context` (1–32 safe ASCII characters) and `snmp_route_vrf` (1–64 safe ASCII characters). This is an operator mapping to one authenticated SNMPv3 context, not discovery or proof of VRF identity. Only route assignments use that context; strict request/reply checks include exact contextName and engine identity, HMAC and privacy as configured. Label/context are bound to the job key, retained in observed and scoped Unknown history, and changed configuration invalidates earlier assignments. Unmapped v2c/v3 route evidence is marked unidentified. Invalid or unauthenticated mapping suppresses only the route job. The Vault form supports explicit removal. Named zones/proxy engines, multiple contexts per device, vendor-specific VRF discovery and legacy route table fallback are not implemented.
- Old agents that omit `snmp_routes=1` receive their original job categories. New SQLite assignments reserve one extra SNMP job per eligible device; at a legacy 500-check capacity, the entire optional route-job group is withheld rather than displacing base checks. Negotiated assignment exposes a route_history status/count. **PostgreSQL new route jobs are intentionally not admitted**: the parent version barrier does not distinguish this category contract from an older controller that might ACK/drop it. A coordinated version-barrier transition is required. Existing PostgreSQL SNMP categories remain available under the parent rules; no new DB migration or guard installation.
- The existing history page now includes bounded historical L3 route rows separate from LLDP/FDB edges and an explicit all-SNMP collections timeline (including system/vendor Unknown). An observed empty view shows zero rows; Unknown, conflict, stale or missing observations do not revive prior routes. Raw admitted Unknown persists when no trustworthy resource/schema is available; typed replay refuses a same-time ambiguous prior resource or system basis. No fake resource, zero or current-state inference. LLDP/CDP/FDB/IP neighbor empty tables still cannot establish authority to erase topology without a trustworthy count/completeness contract; previous conservative behavior is preserved.
- Selected source regression groups: 109 + 40 + 47 + 57 + 20 = 273 PASS / 0 FAIL / 0 SKIP. 27 focused new cases plus one expanded existing route-worker parametrization. Real loopback UDP v2c worker with synthetic responder, authenticated/encrypted v3 synthetic wire context checks, SQLite archive and HTTP Vault/history tests. Two combined runs timed out and are not counted. Not full regression or native device/PG/HA qualification. Existing NetFlow test failure and central MAC parsing issue remain open and were not rerun here.

Next: coordinated PostgreSQL route-category contract admission, multiple authenticated VRF contexts and historical L3 identity/path semantics, explicit evidence-backed non-IF-MIB completeness where supported, remaining all-writer compatibility and native qualification. Preserve PARITY-01..10 and PARITY-GATE, do not advance SITE-05 or mark SITE-04 complete from this bounded candidate.

---

## 2026-12-08 — SITE-04 Roster, Atomic Snapshot & Version Fence (development candidate, NO-GO)

Current continuation supersedes Identity-Lifecycle-Authority for development only (parent SHA-256 `1202d789c165d2b43197370c737b3b3daa8235ef99c03a04d5e05836783ab5d0`). **PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO / release_eligible=false.** Historical sections below remain intact.

- Persistent administrative managed UUID survives rename; delete/recreate receives a distinct UUID. Site assignment changes and inventory create/update/rename/delete capture complete site roster checkpoints in the owning transaction. Baseline starts at first supported initialization, not retroactive. Bounded to 100 members, 256 KiB/checkpoint, 4096 checkpoints and 64 MiB/site; retains latest checkpoint. History as-of page separates administrative roster from SNMP identity evidence. Old observations cannot become current observations of a new membership. This is not a physical equipment installation/removal ledger, actor-attributed audit or global inventory history. Legacy service/Ping and other central history are not globally rebound to the administrative UUID.
- SITE-04 job keys and projection markers bind administrative identity and membership start. Old jobs/markers cannot positively establish new membership evidence. Historical graph filters evidence by roster epoch; no reconstruction before retained baseline and no current inventory backfill. Existing Sensor/Channel identities retained. Clock regression or unrepresentable roster refuses unsafe mutation.
- SQLite read_transaction uses actual query-only deferred WAL snapshot; two real connections verify concurrent commit does not change the reader's snapshot and writes are refused. PostgreSQL outer read snapshot uses REPEATABLE READ READ ONLY; existing nested transaction reused at its existing isolation. Major physical/L3/combined/downstream/endpoint/identity and selected web/trap/traffic consumers share snapshot contexts. Not a global transaction covering every UI request, external files, settings, wall time or all raw readers.
- PostgreSQL controller contract `site04-roster-snapshot-v1` binds node/instance, refuses incompatible or unregistered non-drained peers and gates manual/automatic authority transfer. Explicit opt-in `NETCONFIG_SITE04_DB_FENCE=1` installs 26 statement-level ENABLE ALWAYS triggers guarding selected inventory, SNMP, assignment, projection, roster and authority tables against missing transaction-local contract marker or common advisory lock. New SITE-04 PG admission refuses absent/altered guard. Existing installed guards persist when env switch is turned off. Stop old writers before activation; native qualification, backup/upgrade/recovery and explicit approval required. No protection from malicious same-role SQL or DB owner, no all-table/all-writer mixed-version or global HA claim. SQLite assumes trusted homogeneous application. Auto-failover remains opt-in OFF.
- 13 new local test cases. Final selected distinct source groups 65 + 112 + 95 PASS, 1 native PostgreSQL SKIP; broader combined run timed out, not counted. Native PostgreSQL trigger, transaction, multi-node HA, real SNMP/AlmaLinux, browser visual, full regression and RPM qualification not run. Prior NetFlow failure and central non-strict MAC defect not retested or changed. Roadmap remains 160 IDs, 15 groups, 11 phases including gate; 19 source_present / 90 partial / 49 planned / 2 review_required; SITE-04 remains PARTIAL. Remaining authoritative non-IF-MIB empty tables, schema-less Unknown, historical L3/VRF, physical lifecycle, residual reader/writer coverage and native qualification. No Git, RPM, version, deployment or production DB changes.

---

## 2026-12-08 — SITE-04 Identity Lifecycle & Vault Authority (development candidate, NO-GO)

Current continuation: this independent source candidate supersedes Historical-Site-Graph for development only. SITE-04 stays PARTIAL. Retained graph now compares two identity observations within the existing freshness window; matching MAC observations are not proof of continuous physical identity, changes are observed evidence not exact installation/replacement times. No historical inventory lifecycle ledger, full roster, or L3 history is claimed.

Current-view gates now cover Endpoint Correlation, ARP/MAC evidence views, search, traffic host ARP indexing (filter before newest-per-IP), CLI neighbor reads, discover-neighbor return path, trap interface labels, topology and endpoint sensors, and current system-name enrichment. Site-involved neighbors require unique typed chassis MAC, compatible names and earlier contemporaneous current identity. Stored resolution is not authoritative for those reads. Raw tables remain unchanged for forensic/transactional use. Existing central-only behavior is retained. Reads are not a single atomic snapshot across all consumers; site FDB/identity and mixed-version/all-writer fencing remain open. Unresolved site identity is Unknown in topology health, not a positive unmanaged verdict.

Automatic SITE-04 authority transfer is implemented as an opt-in controller source path (`NETCONFIG_SITE_SNMP_AUTO_FAILOVER=1`, default OFF). Requires PostgreSQL, HA/site/SNMP enabled, explicit stable `NETCONFIG_NODE_ID` (owner equals node ID), matching fresh shared-storage/Vault witness, distinct failure domains, fresh ACTIVE candidate instance, old heartbeat >=90 seconds by DB clock, old node identity transaction advisory lock acquired under the shared write fence, and proof recheck. Owner, witness and audit commit together; no automatic failback. This requires homogeneous trusted controllers, separately unlocked matching Vault and verified shared storage; no automatic Vault replication/unlock, database failover, credential recovery, load-balancer or mixed-version protection is claimed. Do not enable in production before native qualification. Existing manual transfer retained.

Selected local final source groups: 97 + 144 PASS; 14 new cases included (identity change/gap, current endpoint and stored-target isolation, simulated PG clock/lock and atomic SQLite transfer/refusal/fault). Combined 17-module run timed out without terminal receipt; not counted. Native PG/HA/AlmaLinux/physical-device/full regression/RPM qualification remains deferred by user. Prior NetFlow test and non-strict central MAC issue not addressed. Original 160 capability IDs and acceptance criteria unchanged. Remaining source work includes authoritative non-IF-MIB empty tables, historical roster/lifecycle and L3 data, unknown schema evidence, complete read/write fencing and mixed-version admission. No Git, version, RPM, production DB or deployment changes.

## SITE-04 — Historical Site Graph（2026-12-08，最新獨立候選）

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO / release_eligible=false。** 精確父候選 Topology-Evidence SHA-256 `055eb6a9df50527e2a5d2d4837b4f25c922199d85a48ef5e96b1628de959781f`。以下歷史紀錄全部保留。

- `/site-snmp-history?site=<id>&view=graph` 為既有 admin、雙選配開關、no-store 唯讀頁新增的實際多設備 SVG 歷史圖及證據表。可選 UTC 原觀測截止時間與 60–3600 秒證據新鮮度（預設 900）；七天保留與容量淘汰不變。單一 SQL statement 選定該站最近保留觀測的唯一 generation/instance，依裝置及類別取最新兩筆；同時刻世代衝突或最新 retired 不畫圖。每一類顯示 missing/unavailable/conflicting/stale/unparseable/observed、原時間及值數量。最大 100 個觀測裝置、1400 選定列、8 MiB body、2048 directed evidence rows；超限拒絕整圖，不默默截斷。System、Identity、IF-MIB、LLDP、CDP、IP 鄰居、FDB 均有 coverage；非權威空表不視為有效清除。
- 歷史身份只使用同站同來源世代歸檔、且不晚於邊觀測時間的新鮮身份。唯一有效 unicast typed LLDP chassis MAC 且名稱不衝突才解析成已解析有向 LLDP 觀測；重複 MAC/name、self、時間衝突不解析。CDP 或僅名稱相符為候選，不畫確認線。FDB 對已知 chassis MAC 的關係另標 INFERRED、虛線，非直接鄰接。歷史 IP 表提供 coverage/原證據而非直接連線。沒有歷史 roster、持久實體 ID 或 L3 route history，故不聲稱所有當時設備完整覆蓋、連續可用或跨站圖；目前 inventory/host/name 不作歷史回退。既有單筆歷史 adjacency 同樣加入預設 900 秒限制。
- Current topology manager 的 physical/combined graph、identity view、neighbor list/API 及 downstream impact 讀取套用分站 source/epoch/latest projected observation 與 age fence（3 × 現行 SNMP interval、60–3600 秒）。Unknown、過期、撤銷、關閉後匹配的舊分站 evidence 不當目前資料；原始 DB 保留。中央非分站證據的歷史相容行為保留。此為來源新鮮度過濾，不是全 current readers 原子 snapshot；已保存的 neighbor target 解析、endpoint correlation/legacy raw CLI 及其他消費者仍須完整治理。沒有新增 REST endpoint、DB schema、dependency、寫入權限或 feature flag。
- 新增 9 個選定測試案例；最終來源六個模組 151 PASS（包括既有 SITE-04/SITE-03、拓撲與 Network Intelligence）；原生 PostgreSQL、HA/設備、AlmaLinux、容量、瀏覽器視覺與 RPM/升級、full regression 暫緩。父版已知 NetFlow FAIL 和中央 non-strict MAC None 缺陷未重測/修正。
- 保留 160 IDs／15 分類／11 phases 含 gate、全部父版驗收條件、19 已／90 部分／49 待／2 核對，SITE-04/PARITY-07 仍 partial。剩餘非 IF-MIB 權威空表、無歷史型別 Unknown、超保留期歷史、完整歷史 roster/身份與 L3、所有消費者 freshness、Vault 自動權威接管及 mixed-version/all-writer fence。原有其他 Roadmap 及 SITE-07 長離線自治不變。未執行 Git、RPM、部署、正式 DB 修改；不取代 Windows canonical tree。

---

## SITE-04 — Topology Evidence Integrity（2026-12-08，最新獨立候選）

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO / release_eligible=false。** 精確父候選 Semantics-Authority SHA-256 `57d112117ad7d1bd72ed7cf8aaec080ccc343c02a6a9982c4c42a1ed13cf13ec`。以下歷史章節完整保留。

- SITE-04 strict SNMP walk 的 IP-MIB、legacy ARP、Q-BRIDGE 與 BRIDGE FDB 遇到不能完整解析的必要 row/MAC/index/port 時整批 Unknown；不默默丟棄列後宣稱完整表。中央非 strict 相容路徑不變。未證明 LLDP/CDP/FDB/IP/Vendor 空表的可存取性時仍不得清除舊證據。
- Controller 在既有較高資訊量的 IP-MIB/Q-BRIDGE canonical rows 存在時，拒絕用 legacy ARP/BRIDGE fallback 替換；raw 歸檔 disposition=lower_fidelity、projected=-1、pending 正常移除，舊 rows/時間戳保留，不建立新的 freshness marker。LLDP/CDP 所有回傳 row indexes 都必須有可解析鄰居身份及有效 local port，否則同樣保留舊證據，disposition=unparseable。仍不能證明 VACM 隱藏的欄位或不存在的列；目前 topology/legacy readers 仍可能展示保留的舊證據，須讀原時間戳，完整 UI freshness 一致性未結案。
- `/site-snmp-history` detail 額外呈現同站／device／generation／instance 在選取原觀測時間或以前最近保留的 LLDP/CDP directed evidence；每協定最多查兩筆、相同時間多筆保守標記 conflicting；Unknown、未投影、退休、無法解析或缺測不顯示推斷鄰接。以原始 local port/遠端名稱/chassis/port 顯示，不用當前 inventory 解析過去；每協定原觀測時間保留。不宣稱時間連續性、全站圖重建或 transaction-consistent multi-protocol read。仍為 admin、兩開關控制、no-store 的既有唯讀頁；不新增 REST/權限或 schema。
- 新增 10 個案例（4 worker、5 controller、1 HTTP）；最終來源選定 5 個模組 142 PASS，初始 2 個 worker fixture 斷言失敗揭露既有非 strict MAC 字串 `None` 行為，測試修正為驗證實際既有中央相容行為，strict 路徑則拒絕無效 MAC。已知中央缺陷保留，不列為已修正。父版 NetFlow FAIL 未重測。詳見外部 verification 與 raw logs。
- 剩餘：非 IF-MIB 空表正面證據、完整多設備歷史圖/歷史身份與讀取一致性、缺乏早期 schema 的 Unknown、任意順序/超保留期歷史、Vault 自動權威接管、混合版本/所有 writer fence。原生 PostgreSQL、多節點、AlmaLinux/SELinux、設備、完整回歸、容量及 RPM 升級均未執行，依使用者要求延後資格驗收。SITE-07 長離線自治不變。
- 160 IDs／15 分類／11 phases 含 gate、原驗收條件與狀態保持不變（19 已、90 部分、49 待、2 核對），SITE-04/PARITY-07 仍 partial。保留既有問題、預設 Off 開關與 RPM 67.16。未執行 Git、RPM、部署、正式 DB 變更；不取代 Windows canonical tree。

---

## SITE-04 — Semantics-Authority（2026-12-08，最新獨立候選）

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO / release_eligible=false。** 精確父候選 PG-Atomic-History SHA-256 `593b10991c140233584aaae1bb8bc625d7329713f4f083873950378f4bbec88b`。本節是目前開發位置；以下舊章節保留為歷史紀錄。

- IF-MIB 空表僅在完整空 walk、重查仍空、前後 ifNumber=0 且 uptime 未倒退的證據下清除目前介面資料及相關介面身份；不清除其他協定證據。單純空回覆、不支援、權限問題及不一致證據不得視為已證明空表。
- 歷史 Unknown 依同站、世代、instance、device、job、category 較早已知證據的 Channel 型別寫入缺測；沒有足夠證據只保留 raw。亂序介面歷史修正下一筆同來源、仍保留且僅歷史用途的速率；Unknown 或衝突時間切斷連續性，不改寫 live 樣本、目前告警或狀態。修正、歸檔及 pending 退休同一交易。
- `/site-snmp-history` 為既有管理員、選配開關控制的唯讀 Web 查閱（非 REST）：固定六類拓撲相關快照、50 筆 keyset 分頁、站點／裝置／類別及來源世代、精確原始時間、單筆原始證據。只查詢保留期間的資料，不重建完整歷史網路圖，不推斷當時身份。
- PostgreSQL 指定 Vault 權威節點的派工見證與手動 primary 選擇使用共同交易 fence；須有新鮮 HA 共享儲存證據、已解鎖 Vault、與既有權威一致的穩定加密檔版本證明；不符拒絕切換。Channel 告警政策寫入也使用 fence。不是自動 Vault failover；混合版本及外部寫入者、共享儲存失效、全部跨節點競態尚未資格驗證。
- 尚缺其他協定的可證明空表／拓撲清除、超出保留範圍或無歷史 schema 的回填、完整歷史圖重建、自動 Vault failover、全 writer/mixed-version fence、實際 PostgreSQL／HA／設備／AlmaLinux／SELinux／容量／升級驗收。SITE-07 長離線授權不變。測試數據見外部報告；替身與 SQLite 不算原生 PG PASS。
- 原 160 IDs／15 分類／11 phases 含 gate、驗收條件不縮減，19 已／90 部分／49 待／2 核對。SITE-04 仍 partial，PARITY-07 仍 partial，其他階段未取代。保留全部原有問題、功能開關及 RPM 67.16。未執行 Git、RPM、部署或正式 DB 變更；不取代 Windows canonical tree。

---

## SITE-04 — PG-Atomic-History（2026-12-08，最新獨立候選）

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO / release_eligible=false。**
父候選 SHA-256 `fbab3e293115182376652a902baacd975ef9114bbfe3a125afa075bd38890b82`。本節為目前接續位置；後方舊章節（含 SQLite-only 禁用說明）為歷史紀錄，不再是最新功能限制。

- PostgreSQL 後端路徑：共同 transaction-level advisory fence 協調配對、指派、入庫、中央 SNMP 寫入、裝置身份及選配政策。所有 controller 須使用同版；SNMP 派工/入庫以既有指定 primary node 的解鎖 Vault 為權威。非權威或 Vault 暫時不可用時拒絕新 SNMP 結果、不推進 ACK；不宣稱 Vault 自動容錯。雙開關預設 Off；不新增 REST endpoint。
- Durable admission ACK 與快照投影為兩個交易邊界：ACK 對應已驗證且持久 staging；每個快照的 canonical 資料、Channel、Sensor 歷史、告警事件／通知佇列、原始歷史及 pending 移除屬同一 core DB 交易。SQLite 根交易與 savepoint；PG 連線遺失不在交易內重連／重播。磁碟 reserve 不足時保留 pending。外部通知實際投遞不屬此 DB 交易。
- 離線：超過 120 秒或早於目前證據的快照不推進 live 狀態／確認／告警；在相同來源世代、job 及可辨識歷史語意內，以原始時間補入 Vendor／介面 Channel。Counter64 整數保留，Unknown 打斷速率連續性。Vendor mapping 語意納入 job HMAC；舊候選 vendor assignment 不可沿用，須重新取得 job。其他類別與 Unknown 保留 raw，而非推斷歷史拓撲或捏造數值。
- 新增 site_snmp_history、site_snmp_history_stats；每站 raw 最長七日、4096 筆／64 MiB（任一先到），超額可觀測 capacity_evicted；既有 pending 上限不變。維護清理過期 raw、pending、assembly 與舊 latest body，保留 freshness marker；這不是無限離線或全部原始資料的 30 日彙總。
- SQLite 真實故障注入、重試、去重、歷史/當前隔離、容量、撤銷等測試；PG adapter 斷線替身測試。新增 opt-in 原生雙節點測試 tests/integration/test_site_snmp_postgres_live.py，未執行服務測試。詳細完成的測試以外部驗證報告為準；不得把中間結果、替身或未完測試當成實機 PASS。

**尚未完成：** 原生 PG SQL/交易/多節點驗收、所有寫入者及混合版本的隔離、Vault 自動故障接管、任意順序歷史速率重算、全部歷史拓撲與 Unknown typed samples、空表清除語意、全容量/實際設備/HTTPS/AlmaLinux/SELinux/升級驗收。長時間授權屬 SITE-07；本次不變更短 lease。SITE-04 保持 partial；原始 160 IDs、15 分類、11 phases/GATE、原驗收條件及既有已知問題保持。19 已、90 部分、49 待、2 核對，不算總完成百分比。未執行 Git、RPM 建置、部署或正式 DB 改動。獨立候選不取代 Windows canonical tree。

---

## SITE-04 — SQLite 中央派工與完整快照投影（2026-12-08，後續獨立候選）

**PARTIAL / Production NO-GO / release_eligible=false。** 精確父 ZIP SHA-256
`0b46076833ba4cfabac8ace39b947c75e93033ca9d8ecc6e3f86344de99f7924`。
以下為當前候選範圍；後方收集端-only 章節保留為歷史記錄，不再代表最新狀態。

- SQLite controller 透過既有 Site assignment/ACK/lease 提供分站 SNMP v2c/v3；
  僅對指定設備、已解鎖 Vault 的明確 SNMP reference 派工，無預設 public community。
  HTTP handler 僅於原生 HTTPS 且支援 snmp_chunks=1 時傳遞 SNMP job。
  憑證限定欄位、只在指派與執行記憶體中使用，不納入結果 spool；v2c 設備端不加密。
- 完整快照最多 512 KiB，9,000-byte 分段、SHA-256、連續序號、generation/instance/
  job-key 驗證及持久 staging。每站最多 500 待投影快照／64 MiB。既有本地 spool 上限保留。
  缺段、篡改、撤銷與過期結果不得改寫目前資料；拒絕過大快照，不截斷當成完整表。
- 透過原有 DB / Inventory / Sensor authority 投影 System、IF-MIB、Vendor/MIB、
  IP 鄰居、VLAN FDB、LLDP、CDP、ENTITY/LLDP identity。保留觀測時間、來源世代、
  Counter64 與原有 Channel/告警；Unknown 不改寫成 Up 或 Down。原有中央執行路徑保持。
- Settings → Features 的 Site SNMP collection (`optional_site_snmp`) 預設 Off；
  另須啟用 Site collectors。SQLite 上指派的有明確 SNMP 憑證設備由分站負責，
  撤銷/停用分站不會默默改由中央探測；關閉 SNMP 功能後中央可恢復工作。
- 本次新增 SQLite 專用 staging/projection tables；不新增 REST endpoint，未變更 runtime 版號。
  PostgreSQL 功能啟用明確拒絕，跨節點所有權/寫入隔離未完成。

**仍有缺口：** 不是所有 canonical table/Channel/alert 的單一原子交易；待投影記錄保留供重試，
不能宣稱所有 crash point 的 exactly-once。120 秒以外的離線 SNMP 快照不提升為目前狀態；
未提供全部離線原始快照的長期歷史保存或回填，最新原始資料的跨站點/設備 churn 清理仍待完善。
空或無法辨識的表保守保留舊證據，完整空表清除語意尚未驗收；真實拓撲與設備互通未驗收。
完整實機 HTTPS/分站、AlmaLinux/SELinux、PostgreSQL、多節點、容量、完整 regression、RPM、
升級、部署均未驗收；使用者要求先完成產品來源功能，現場驗收暫緩。此候選不等於 SITE-04 全部完成。
160 項清單維持 19 已實作、90 部分、49 待實作、2 待核對，不計算總百分比。

# NetConfig 完整功能覆蓋與開發清單

更新：2026-12-08。由 PRODUCT_CAPABILITIES.json 產生。

原始 1–10 全部，加上網路、流量、設定、IPAM 與平台能力；是正式開發範圍，不限最近三項。

**這是已批准的完整開發範圍與現況清單，不是宣稱 160 項都已完成。**

對照目標是 PRTG 的監控流程，以及 SolarWinds NPM／NTA／NCM、相關 SAM／虛擬化／IPAM／UDT 能力。各產品與版本並非單一相同功能包；正式文件用來核對範圍，本表的驗收條件由 NetConfig 需求制定。

SITE-03 已有來源功能；SITE-04 已有分站 SNMP、中央派工、分段、交易投影、PG 後端、有限離線歷史、IF-MIB 明確空表、唯讀拓撲歷史與受控手動權威接管。來源實作與實機資格分開；SITE-04 保持 PARTIAL / Production NO-GO。

新增選配模組預設 Off，保留既有設定；core 正確性修正不提供保留錯誤的開關。

目前實作的五個新增選配是 ICMP Ping、Device templates、Site collectors、Site SNMP collection 及 HA，皆預設 Off；未實作的開關不增加空殼。

## 現況分布

數量不是成熟度或追平百分比；一個來源功能也可能仍缺廠牌、規模或實機驗收。

| 狀態 | 項目數 | 定義 |
| --- | ---: | --- |
| 已有來源功能 | 19 | 已有來源功能，不等於全廠牌或實機資格驗證完成 |
| 部分實作 | 90 | 已有部分能力或基礎，本列完整驗收尚未達成 |
| 待實作 | 49 | 待實作，不是已提供功能 |
| 待核對 | 2 | 須重新核對來源，未認定完成 |

## 分段交付

PARITY-01：SITE-03 已有來源功能。PARITY-07：SITE-04 Semantics-Authority 仍部分實作，已加入有限空表證明、亂序歷史修正、型別化 Unknown、歷史證據頁及受控手動 Vault 權威接管。原生 PostgreSQL／HA 尚未執行。下一步仍為 SITE-04 剩餘語意及來源隔離缺口；不取代 PARITY-02～06。67.16 RPM 未重建。 現有資料庫增長、介面噪音、路由過期和 UI 缺陷也在清單中，不能用新增功能取代修正。

| 分段 | 可操作結果 | 範圍 | 進度 |
| --- | --- | --- | --- |
| PARITY-01 | Sensor／Channel 與 ICMP Ping | SEN, ADP | 中央 Ping、服務、SNMP/Vendor、介面 Channel 與分站 IPv4/IPv6 Ping 已有來源實作；SITE-03 針對性回歸通過。仍待真實分站網路、AlmaLinux ICMP 權限、PostgreSQL、完整裝置覆蓋及平台資格驗證，整段維持 partial。 |
| PARITY-02 | 依賴、低噪介面告警與現有拓撲缺陷 | DEP, NET | planned |
| PARITY-03 | 繼承、發現與完整範本 | HIE, DSC | planned |
| PARITY-04 | 可用率、SLA、暫停與維護 | SLA, PAU | planned |
| PARITY-05 | 通知政策、升級、值班與送達 | NTF | planned |
| PARITY-06 | DNS／NTP／SQL／HTTP／Windows／Linux | ADP | planned |
| PARITY-07 | 完整分站與 HA 實機驗證 | SITE | SITE-03 已有來源功能；SITE-04 部分實作，已加入 PG 後端、有限空表／歷史語意、唯讀歷史證據及受控手動 Vault 權威接管；其餘語意及原生驗收仍開放。SITE-05 及其他 SITE 項目未提升。 |
| PARITY-08 | NOC、地圖與實測路徑 | NOC, NET | planned |
| PARITY-09 | 流量品質、IPAM 與設定生命週期 | FLW, INV, CFG | planned |
| PARITY-10 | 虛擬化、雲端、硬體與監控目錄 | ADP | planned |
| PARITY-GATE | 每批平台可靠性與整體功能覆蓋驗收 | SEN, DEP, HIE, DSC, SLA, SITE, PAU, NOC, NTF, ADP, NET, FLW, CFG, INV, OPS | planned |

## 共通完成條件

1. 設定、收集、正規化、狀態、持久化、查詢、Web/API、權限、關閉及回歸測試均要接通。
2. 高基數資料先定量、速率、空間與清理預算，保留七天明細及三十天每日彙總。
3. 按鈕、JSON 入口或假資料展示不足以標完成；計畫開關不能冒充已有功能。
4. 實際執行必需的廠牌與環境測試後才登記 live PASS，使用經驗與資格標籤分開。
5. 外部 DB 容錯、負載平衡及 SIEM 必須有整合／部署驗收，不能列成已內建。
6. 修改不能只修表面，底層與 API、Web、通知結果必須同步。

## 每項功能與驗收條件

### SEN · Sensor／Channel 共用模型

原始清單第 1 項 · P0 · 啟用方式／規劃：core

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| SEN-01 | 穩定 Sensor 身份 | 部分實作 | 重啟、重新命名及升級後仍可追溯同一監控，不產生重複採樣。 |
| SEN-02 | 單一 Sensor 多 Channel | 已有來源功能 | Ping 的延遲、最小、最大、丟包及抖動共用同一 Sensor。 |
| SEN-03 | 主 Channel | 部分實作 | 卡片、清單、API 及通知使用同一選定主值。 |
| SEN-04 | 數值、布林、文字對照與單位 | 部分實作 | 缺值與未知不能當成 0 或正常，狀態與單位一致。 |
| SEN-05 | 縮放、計數器差值與速率 | 部分實作 | 處理 counter wrap、設備重啟及不規則間隔。 |
| SEN-06 | 每 Channel 上下限、遲滯與持續時間 | 已有來源功能 | 各通道可分別觸發 Warning/Critical 並定義恢復條件。 |
| SEN-07 | 多 CPU／磁碟／VPN 分組心跳圖 | 部分實作 | 同類項目合併小圖，滑鼠和鍵盤都能查時間與通道值。 |
| SEN-08 | 每輪寫入預算與批次保存 | 部分實作 | 按本次收集目標更新，不按全庫設備數重複改寫。 |
| SEN-09 | 舊資料與身份遷移 | 部分實作 | 可重入、保留既有歷史和告警身份，無聲資料遺失不算成功。 |
| SEN-10 | 共用 Adapter 結果契約 | 部分實作 | 新增協定不再另造一套歷史、狀態、通知和圖表。 |

已核對的來源入口：[channel_conditions.py](opt/netconfig/netconfig/channel_conditions.py)、[icmp.py](opt/netconfig/netconfig/icmp.py)、[interface_channels.py](opt/netconfig/netconfig/interface_channels.py)、[interface_counters.py](opt/netconfig/netconfig/interface_counters.py)、[ping_monitor.py](opt/netconfig/netconfig/ping_monitor.py)、[sensor.py](opt/netconfig/netconfig/sensor.py)、[sensor_channels.py](opt/netconfig/netconfig/sensor_channels.py)、[service_channels.py](opt/netconfig/netconfig/service_channels.py)、[snmp_channels.py](opt/netconfig/netconfig/snmp_channels.py)、[vendor_measurements.py](opt/netconfig/netconfig/vendor_measurements.py)、[web_channels.py](opt/netconfig/netconfig/web_channels.py)、[web_history.py](opt/netconfig/netconfig/web_history.py)、[test_channel_conditions.py](tests/test_channel_conditions.py)、[test_interface_channels.py](tests/test_interface_channels.py)、[test_sensor_channels_ping.py](tests/test_sensor_channels_ping.py)、[test_service_channels.py](tests/test_service_channels.py)、[test_snmp_channels.py](tests/test_snmp_channels.py)。

### DEP · 依賴暫停及介面告警降噪

原始清單第 2 項 · P0 · 啟用方式／規劃：optional_dependency_pause

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| DEP-01 | 設定主 Sensor 及下游依賴 | 部分實作 | 使用者明確指定主監控，能查誰依賴誰。 |
| DEP-02 | 上游故障時暫停／抑制子監控 | 部分實作 | 保留證據與原因，避免一個上游故障發出整批重複告警。 |
| DEP-03 | Unknown、過期與手動暫停分開 | 待實作 | 沒有採樣或主監控被手動暫停，不得推定上游 Down。 |
| DEP-04 | 循環、深度及範圍保護 | 部分實作 | 拒絕自循環，跨站及遍歷有界。 |
| DEP-05 | 多主監控 AND／OR 規則 | 待實作 | 多上游的條件有明確設定，不用同時故障猜因果。 |
| DEP-06 | 上游恢復後延遲重查 | 待實作 | 恢復等待期內不重發全部告警。 |
| DEP-07 | 介面預設收集而非全面告警 | 部分實作 | 一般電腦開關不會預設觸發營運警報。 |
| DEP-08 | 人工選定基礎設施告警介面 | 待實作 | WAN、LAG、LLDP/CDP 等可提建議，但不自行採納。 |
| DEP-09 | Poll 與 Trap 共用介面政策 | 部分實作 | 同一介面的抑制、嚴重性及恢復條件一致。 |
| DEP-10 | Down／Up 確認及 flap 彙總 | 部分實作 | 連續失敗和恢復可設定，反覆震盪能彙成一件事件。 |
| DEP-11 | errors／discards 使用差值或速率 | 部分實作 | 歷史累計值非零不能永久告警，首次採樣缺前值應顯示未知。 |

已核對的來源入口：[dependencies.py](opt/netconfig/netconfig/dependencies.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[operational_events.py](opt/netconfig/netconfig/operational_events.py)、[sensor.py](opt/netconfig/netconfig/sensor.py)。

### HIE · Site／Group／Device／Sensor 繼承

原始清單第 3 項 · P1 · 啟用方式／規劃：optional_policy_inheritance

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| HIE-01 | 站點與巢狀群組樹 | 部分實作 | 按 Site/Group 管理，不因多重分類重複輪詢同設備。 |
| HIE-02 | 各層掃描間隔 | 待實作 | 可覆寫且可查有效值來自哪一層。 |
| HIE-03 | 憑證參照繼承 | 部分實作 | 只繼承 vault 參照，不散播明文。 |
| HIE-04 | 通知與值班繼承 | 待實作 | 收件人、停用及子層覆寫來源可查。 |
| HIE-05 | 維護與依賴繼承 | 待實作 | 合併規則明確，不靜默取消限制。 |
| HIE-06 | Channel 限值及單位繼承 | 待實作 | 不同類型不得誤用單位及門檻。 |
| HIE-07 | 標籤、模板與監控組合 | 部分實作 | 快照新增與持續繼承分開呈現。 |
| HIE-08 | 批次預覽、衝突及回復 | 部分實作 | 一百台變更先看影響數與差異，不能改未選欄位。 |

已核對的來源入口：[config.py](opt/netconfig/netconfig/config.py)、[device_templates.py](opt/netconfig/netconfig/device_templates.py)、[inventory.py](opt/netconfig/netconfig/inventory.py)。

### DSC · 受控發現與設備範本

原始清單第 4 項 · P1 · 啟用方式／規劃：optional_discovery_enrollment

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| DSC-01 | 核准 IP／CIDR 發現範圍 | 待核對 | 限制主機數、速率、並行數與排除網段，不自行擴大掃描。 |
| DSC-02 | Ping／ARP／SNMP 辨識 | 部分實作 | ICMP 被擋不等於設備不存在，身份需來源證據。 |
| DSC-03 | sysObjectID／Vendor Profile 配對 | 部分實作 | 預覽廠牌與建議監控，未知不猜測。 |
| DSC-04 | 名稱、IP、MAC、序號去重 | 部分實作 | 同設備多個位址可人工合併，避免重複負載。 |
| DSC-05 | 發現後審查再納管 | 部分實作 | 未確認設備不能自行長期輪詢。 |
| DSC-06 | 設定快照範本批次新增（optional_device_templates） | 已有來源功能 | 現有範本預覽後 create-only 加入，不覆蓋舊設備。 |
| DSC-07 | Router／Switch／Firewall 範本包 | 部分實作 | CPU、Memory、介面、VPN、硬體與告警介面可選。 |
| DSC-08 | Linux／Windows／Application 範本包 | 部分實作 | 按能力選資源、服務和網址，分類欄位不串用。 |
| DSC-09 | 憑證與權限預先測試 | 部分實作 | 測試未儲存值，區分認證、權限、協定與不支援。 |
| DSC-10 | 定期發現與待審清單 | 待實作 | 重掃不重複建立，新出現和消失設備有待辦。 |

已核對的來源入口：[device_templates.py](opt/netconfig/netconfig/device_templates.py)、[manager.py](opt/netconfig/netconfig/manager.py)、[web_optional.py](opt/netconfig/netconfig/web_optional.py)、[web_ux.py](opt/netconfig/netconfig/web_ux.py)。

### SLA · 可用率、歷史與 SLA

原始清單第 5 項 · P1 · 啟用方式／規劃：optional_availability_reports

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| SLA-01 | Up／Down／Unknown／Paused 時間模型 | 部分實作 | 按時間計算，沒有資料不能補成 Up。 |
| SLA-02 | 可用率與 Coverage | 待實作 | 分子、分母、未知及有效覆蓋明確呈現。 |
| SLA-03 | 停機起訖、時間與清單 | 部分實作 | 跨重啟和報表邊界仍可追蹤，標示不完整事件。 |
| SLA-04 | MTTR／MTBF | 待實作 | 依明確故障定義計算，維護和缺值不能混入。 |
| SLA-05 | 維護與依賴時間排除 | 待實作 | 報表列出排除時間，政策修改不靜默改寫舊結果。 |
| SLA-06 | 七天明細、第三十天內每日彙總 | 已有來源功能 | 保留現有 7/30 天政策，彙總有筆數及缺口。 |
| SLA-07 | 時間加權每日 SLA | 待實作 | 壓縮前保存各狀態秒數，不能用日均值冒充精確可用率。 |
| SLA-08 | 站點、群組、業務服務 SLA | 待實作 | 可定目標及工作時段，下鑽造成違約的監控。 |
| SLA-09 | 排程 HTML／CSV／PDF 報表 | 部分實作 | 期間超過保留範圍時標不完整，不私自延長保存。 |

已核對的來源入口：[history_policy.py](opt/netconfig/netconfig/history_policy.py)、[history_rollup.py](opt/netconfig/netconfig/history_rollup.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[sensor.py](opt/netconfig/netconfig/sensor.py)。

### SITE · 完整分站 Collector 與 HA

原始清單第 6 項 · P1 · 啟用方式／規劃：optional_site_collectors

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| SITE-01 | 分站向外配對、認證與撤銷 | 已有來源功能 | HTTPS、站點 token 範圍、單一安裝身份與世代切換已接通。 |
| SITE-02 | 遠端 TCP／UDP／HTTP／TLS | 已有來源功能 | 中央不重複檢查，保留原時間並回到同一歷史。 |
| SITE-03 | 遠端 ICMP 與 Channel | 已有來源功能 | 分站 Collector 執行 IPv4/IPv6 ICMP；驗證完整多值結果，沿用 network.ping Sensor/Channel、原始觀測時間、來源世代／安裝身份、既有告警與歷史；離線重播去重且不得把過期結果當成目前 Up。 |
| SITE-04 | 遠端 SNMP／Vendor／介面／鄰居 | 部分實作 | 隔離子網可收集，憑證限站點與設備範圍。 |
| SITE-05 | 遠端唯讀 SSH 設定及路由 | 待實作 | 固定允許命令，不變成任意遠端 shell。 |
| SITE-06 | 有界暫存、重送及去重 | 已有來源功能 | 已有 100 MiB/10,000 結果上限和有序確認。 |
| SITE-07 | 長時間離線收集授權 | 部分實作 | 目前 120 秒到期會停，完整探針需可設定、可撤銷離線政策。 |
| SITE-08 | 分站本地健康、告警及狀態頁 | 待實作 | 中央失聯仍可看狀態，恢復後不重複通知。 |
| SITE-09 | 時鐘、容量、延遲與遺失判定 | 部分實作 | 區分設備故障、站點失聯、緩存滿、時鐘與拒收。 |
| SITE-10 | Collector 轉移與故障接管 | 部分實作 | 撤銷舊擁有權後轉派，不重複收集或告警。 |
| SITE-11 | PostgreSQL 排程接管（optional_high_availability） | 部分實作 | 已有程式與本機測試，多主機、分割及共享儲存故障尚須實測。 |
| SITE-12 | Web、Session 與憑證容錯（optional_high_availability） | 部分實作 | 入口、同步及重登入行為完整列出，不能只靠排程鎖宣稱完整 HA。 |
| SITE-13 | 資料庫容錯與災難恢復（optional_high_availability） | 部分實作 | 外部 PostgreSQL 容錯需受支援部署、健康檢查、還原及實機演練。 |
| SITE-14 | Agent 相容、升級及退役 | 待實作 | 識別版本、拒絕不相容資料，明確處理未送結果。 |

已核對的來源入口：[ha.py](opt/netconfig/netconfig/ha.py)、[ha_runtime.py](opt/netconfig/netconfig/ha_runtime.py)、[icmp.py](opt/netconfig/netconfig/icmp.py)、[monitor.py](opt/netconfig/netconfig/monitor.py)、[monitor_schedule.py](opt/netconfig/netconfig/monitor_schedule.py)、[monitor_worker.py](opt/netconfig/netconfig/monitor_worker.py)、[ping_monitor.py](opt/netconfig/netconfig/ping_monitor.py)、[postgres_core.py](opt/netconfig/netconfig/postgres_core.py)、[sensor_channels.py](opt/netconfig/netconfig/sensor_channels.py)、[site_agent.py](opt/netconfig/netconfig/site_agent.py)、[site_collectors.py](opt/netconfig/netconfig/site_collectors.py)、[site_snmp.py](opt/netconfig/netconfig/site_snmp.py)、[site_snmp_controller.py](opt/netconfig/netconfig/site_snmp_controller.py)、[snmp.py](opt/netconfig/netconfig/snmp.py)、[vault.py](opt/netconfig/netconfig/vault.py)、[web.py](opt/netconfig/netconfig/web.py)、[web_channels.py](opt/netconfig/netconfig/web_channels.py)、[web_optional.py](opt/netconfig/netconfig/web_optional.py)、[test_site_snmp_postgres_live.py](tests/integration/test_site_snmp_postgres_live.py)、[test_r62_postgres_hardening.py](tests/test_r62_postgres_hardening.py)、[test_sensor_channels_ping.py](tests/test_sensor_channels_ping.py)、[test_site_collectors.py](tests/test_site_collectors.py)、[test_site_snmp.py](tests/test_site_snmp.py)、[test_site_snmp_controller.py](tests/test_site_snmp_controller.py)。

### PAU · 暫停、維護與排程

原始清單第 7 項 · P1 · 啟用方式／規劃：optional_monitoring_schedules

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| PAU-01 | Sensor／Device／Group 暫停恢復 | 部分實作 | 可從物件頁操作，狀態與恢復時間一致。 |
| PAU-02 | 5／60 分鐘及 24 小時快速暫停 | 部分實作 | 到期自動恢復，重啟不遺失。 |
| PAU-03 | 一次性維護視窗 | 已有來源功能 | 已有原因、維護紀錄與取消，抑制告警仍保留事件。 |
| PAU-04 | 週期、跨日與時區排程 | 待實作 | 可預覽下次時間，夏令時間不重複套用。 |
| PAU-05 | 停止檢查與只停通知 | 部分實作 | 資料、歷史及通知語義明確，Paused 不能寫成 Up。 |
| PAU-06 | 維護結束後恢復等待 | 待實作 | 服務啟動期間不立刻洗出整批故障。 |
| PAU-07 | 原因、操作者、期限及稽核 | 部分實作 | 能查目前政策及設定者，不只顯示 Paused。 |

已核對的來源入口：[monitor_schedule.py](opt/netconfig/netconfig/monitor_schedule.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[web_operator_workflow.py](opt/netconfig/netconfig/web_operator_workflow.py)。

### NOC · 自訂 Dashboard、地圖與 NOC

原始清單第 8 項 · P2 · 啟用方式／規劃：optional_noc_views

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| NOC-01 | 站點與群組健康總覽 | 部分實作 | 下鑽故障設備及監控，過期結果不能顯示目前 Up。 |
| NOC-02 | Widget 選擇、排序與保存 | 待實作 | 使用者能存不同站點和值班看板。 |
| NOC-03 | 小型心跳圖與多 Channel | 部分實作 | 同頁看 CPU、Memory、VPN、磁碟，滑鼠和鍵盤可查值。 |
| NOC-04 | 延遲、丟包與流量 Top | 部分實作 | 範圍、單位與新鮮度一致。 |
| NOC-05 | 告警、待辦、SLA、維護 Widget | 部分實作 | 必要審批待辦不因隱藏區域消失，遵守權限。 |
| NOC-06 | 全螢幕自動刷新 | 部分實作 | 不重置篩選與滾動，也不延長閒置登入。 |
| NOC-07 | 拓撲、站點及服務地圖 | 部分實作 | 讀保存證據，GET 不偷偷啟動掃描。 |
| NOC-08 | 多時間序列對照 | 待實作 | 可比較不同設備同時間資料，缺口不畫成 0。 |
| NOC-09 | 分享範圍與撤銷 | 部分實作 | 不能用可重用管理員 token 建公開看板。 |

已核對的來源入口：[operations_correlation.py](opt/netconfig/netconfig/operations_correlation.py)、[web_mc9.py](opt/netconfig/netconfig/web_mc9.py)、[web_traffic.py](opt/netconfig/netconfig/web_traffic.py)、[web_ui.py](opt/netconfig/netconfig/web_ui.py)。

### NTF · 通知、升級與送達政策

原始清單第 9 項 · P1 · 啟用方式／規劃：optional_notification_policies

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| NTF-01 | Down、Recovery 與確認 | 部分實作 | 同故障持續存在不能每輪建立新告警。 |
| NTF-02 | 延遲 Down 與持續門檻 | 待實作 | 持續達時限才通知，恢復條件另設。 |
| NTF-03 | 重複提醒與未確認升級 | 待實作 | 重複間隔、升級及停止條件可設定。 |
| NTF-04 | 分層通知繼承 | 待實作 | 能查每群組、設備、Sensor 的有效收件政策。 |
| NTF-05 | 值班、時段及假日路由 | 待實作 | 按時區選人，沒有匹配值班時有可見處置。 |
| NTF-06 | 去重、摘要、維護抑制 | 部分實作 | 不洗信，原始事件仍可追查。 |
| NTF-07 | SMTP／Microsoft 365 Email | 已有來源功能 | 已有 SMTP/OAuth 與憑證參照、有限重試及紀錄。 |
| NTF-08 | Webhook／Teams／Slack | 待實作 | vault 憑證、連線與重試有界，Off 停止送出。 |
| NTF-09 | 預覽、測試與送達歷程 | 部分實作 | 區分排隊、送出、拒收及重試耗盡。 |
| NTF-10 | 精簡通知與 Web 處理連結 | 部分實作 | 原因、值、時間及連結優先，不強制寄 2/30 天大圖。 |
| NTF-11 | 短效可撤銷 Email 操作 | 待實作 | 確認或暫停連結要有角色、期限、重放保護和稽核。 |

已核對的來源入口：[mailer.py](opt/netconfig/netconfig/mailer.py)、[oauth.py](opt/netconfig/netconfig/oauth.py)、[operational_alerts.py](opt/netconfig/netconfig/operational_alerts.py)、[workspaces.py](opt/netconfig/netconfig/workspaces.py)。

### ADP · 監控類型完整擴充目錄

原始清單第 10 項 · P1 · 啟用方式／規劃：per_adapter_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| ADP-01 | ICMP Ping 多值檢查 | 已有來源功能 | IPv4/IPv6，封包數、超時、平均/最小/最大/丟包；權限錯誤不能當 Down。 |
| ADP-02 | Ping jitter 與多站觀測 | 部分實作 | 抖動定義、樣本數及觀測來源可查。 |
| ADP-03 | DNS 與期望答案 | 待實作 | 選 DNS server、類型、期望答案及延遲。 |
| ADP-04 | NTP／SNTP offset | 待實作 | 顯示偏差、延遲和同步品質，不只測 UDP/123。 |
| ADP-05 | TCP 連線與延遲 | 已有來源功能 | 既有 open/closed、保存、告警及顯示。 |
| ADP-06 | UDP 協定層測試 | 部分實作 | 無回覆只能未知，要有 DNS/NTP 等協定回應才能確認。 |
| ADP-07 | HTTP／HTTPS 狀態及延遲 | 已有來源功能 | URL、期望狀態、診斷及 TLS 資料可保存。 |
| ADP-08 | HTTP 內容、JSON 與登入流程 | 部分實作 | 有界擷取指定數值，認證不進日誌。 |
| ADP-09 | TLS chain／主機名／期限／OCSP | 部分實作 | 已有部分驗證，鏈缺漏、信任與撤銷狀態需分開。 |
| ADP-10 | SQL Server 只讀查詢與同步判定 | 待實作 | 低權限、限時限列，is_abnormal 等欄位轉 Channel，不自動猜同步語義。 |
| ADP-11 | PostgreSQL／MySQL／Oracle 查詢 | 待實作 | 各驅動有只讀限制和驗證，不開放任意管理 SQL。 |
| ADP-12 | Linux CPU／Memory／Filesystem／I/O | 部分實作 | SNMP/Vendor 基礎已有，核心、掛載點及缺值須正確分組。 |
| ADP-13 | Linux systemd／process／load | 部分實作 | 要有獨立服務與程序 Sensor，不用備份設定代替監控。 |
| ADP-14 | Windows service／process／disk／performance | 部分實作 | 現有系統基礎不等於完整 WMI/WinRM/PerfCounter Adapter。 |
| ADP-15 | VMware vCenter／ESXi／VM／Datastore | 待實作 | 低權限 API，資源、主機/VM 關係可分組。 |
| ADP-16 | Hyper-V／Cluster／VM | 待實作 | 固定只讀查詢與權限、超時，不假裝 VMware Adapter 兼容。 |
| ADP-17 | DHCP／LDAP／RADIUS | 待實作 | 測協定與驗證語義，不只看 port open。 |
| ADP-18 | SMTP／IMAP／POP／郵件往返 | 待實作 | 服務檢查和可選測試寄信分開，只有明確啟用才送測試信。 |
| ADP-19 | UPS／Storage／RAID／PSU／Fan／Temp | 部分實作 | Vendor MIB 基礎已有，硬體狀態、單位與限值仍須對應。 |
| ADP-20 | FortiGate VPN／HA／Session／資源 | 部分實作 | 轉為分組 Sensor 和心跳圖，不只堆原始 OID 列。 |
| ADP-21 | AWS／Azure／Microsoft 365 | 待實作 | 最小權限 API、請求預算、受控範本及 vault 憑證。 |
| ADP-22 | Container／Kubernetes | 待實作 | 節點、容器、工作負載及資源，限制高基數標籤。 |
| ADP-23 | 自訂 SNMP／REST／JSON Sensor | 部分實作 | 統一 Channel 對應、縮放、門檻和預覽。 |
| ADP-24 | 受控自訂程式 Sensor | 待實作 | 只允許管理員登記程式，限輸出、時間、資源與權限。 |

已核對的來源入口：[appmon.py](opt/netconfig/netconfig/appmon.py)、[icmp.py](opt/netconfig/netconfig/icmp.py)、[ping_monitor.py](opt/netconfig/netconfig/ping_monitor.py)、[portmon.py](opt/netconfig/netconfig/portmon.py)、[sensor_channels.py](opt/netconfig/netconfig/sensor_channels.py)、[snmp.py](opt/netconfig/netconfig/snmp.py)、[structured_protocols.py](opt/netconfig/netconfig/structured_protocols.py)、[vendor_profiles.py](opt/netconfig/netconfig/vendor_profiles.py)、[web_channels.py](opt/netconfig/netconfig/web_channels.py)、[test_sensor_channels_ping.py](tests/test_sensor_channels_ping.py)。

### NET · 網路拓撲、路徑與品質

補充產品能力 · P0 · 啟用方式／規劃：existing_and_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| NET-01 | LLDP／CDP 實體鄰居 | 部分實作 | 學到 MAC 不足以證明實體直連。 |
| NET-02 | L2／L3／Combined 分層 | 部分實作 | 實體、路由和推論分開模型與圖例。 |
| NET-03 | Static／VRF／next-hop | 部分實作 | 同網段 next-hop 不消失，不同 VRF 不混用。 |
| NET-04 | 過期路由可見及更新 | 部分實作 | 最後已知路徑標過期並可更新，一小時後不能無聲消失。 |
| NET-05 | ARP／FDB／Trunk 端點關聯 | 部分實作 | 保留原始證據，可過濾與例外，不把未知 Access 當必然端點。 |
| NET-06 | IP→MAC→switch/port 查找匯出 | 已有來源功能 | 已有線索與匯出；不充分證據標 likely/歧義。 |
| NET-07 | 主動逐跳探測與歷史 | 待實作 | 區分保存路由模擬與實測路徑，探測有範圍和負載限制。 |
| NET-08 | WAN loss／latency／jitter／QoS | 待實作 | 量測或 IPSLA 指標有來源，未知不能猜。 |
| NET-09 | Wireless AP／client／radio | 待實作 | 控制器、AP 及漫遊訊號有正確來源。 |
| NET-10 | BGP／OSPF／路由鄰居 | 待實作 | 監控 session 和路由變化，不用靜態表代替協定健康。 |
| NET-11 | 版面、圖例、標籤及 diagram 匯出 | 部分實作 | 保存位置與網路證據分開，匯出能實際用作網路圖。 |

已核對的來源入口：[l3.py](opt/netconfig/netconfig/analytics/l3.py)、[endpoint_ports.py](opt/netconfig/netconfig/endpoint_ports.py)、[l3topology.py](opt/netconfig/netconfig/l3topology.py)、[topology.py](opt/netconfig/netconfig/topology.py)、[web_ui.py](opt/netconfig/netconfig/web_ui.py)。

### FLW · 流量分析與接收品質

補充產品能力 · P1 · 啟用方式／規劃：existing_and_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| FLW-01 | NetFlow v5／v9 | 已有來源功能 | 既有 parser/collector，v9 options/缺模板限制需宣告。 |
| FLW-02 | IPFIX／sFlow／其他方言 | 待實作 | 各協定有封包驗證，不因 UDP listener 存在就算支援。 |
| FLW-03 | exporter 身份與別名 | 部分實作 | 來源 IP、Host/IP 和 observation domain 可查與設定。 |
| FLW-04 | 來源／目的／服務／Connection 排名 | 已有來源功能 | 已有時段、篩選、圖與匯出。 |
| FLW-05 | DB 聚合、索引與查詢上限 | 部分實作 | 只讀最新 200,000 筆不能冒充完整長時間結果。 |
| FLW-06 | 採樣比例與 exporter 時間 | 待實作 | 吞吐率與總量要有正確採樣和時間語義。 |
| FLW-07 | sequence gap／UDP drop／模板期限 | 部分實作 | 區分沒收到、解不了、排隊滿及 DB 寫失敗。 |
| FLW-08 | 背壓與有界磁碟暫存 | 部分實作 | 不靠無上限 RAM 或資料庫掩飾寫入速度不足。 |
| FLW-09 | 方向、AS、QoS 與應用識別 | 部分實作 | port 猜服務不能冒充 DPI/NBAR，資料來源要宣告。 |
| FLW-10 | 7 天明細／30 天每日總量 | 已有來源功能 | 保留目前政策，缺口和彙總範圍可查。 |
| FLW-11 | 流量、健康、SLA 與拓撲聯動 | 部分實作 | 由繁忙介面下鑽來源目的，對照同時間健康。 |

已核對的來源入口：[netflow.py](opt/netconfig/netconfig/netflow.py)、[netflow_history.py](opt/netconfig/netconfig/netflow_history.py)、[web_traffic.py](opt/netconfig/netconfig/web_traffic.py)。

### CFG · 設定、合規與變更管理

補充產品能力 · P1 · 啟用方式／規劃：existing_and_opt_in

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| CFG-01 | 備份、版本、Diff 及保留 | 已有來源功能 | 已有收集和 baseline，命令失敗不能存成正常設定。 |
| CFG-02 | Config Archive 全文搜尋 | 待實作 | 按內容、設備和日期找，結果受權限及脫敏限制。 |
| CFG-03 | 合規卡片、規則及修復說明 | 部分實作 | 三種設備用適當證據，沒資料不能 Pass。 |
| CFG-04 | 標準設定、範本與 Drift | 部分實作 | 例外、基準來源、差異和影響可查。 |
| CFG-05 | 審批、RBAC、分批套用及驗證 | 部分實作 | 沿用既有核准，不因分站繞過權限。 |
| CFG-06 | Rollback 與不確定結果恢復 | 部分實作 | 安全重試與待人工恢復分開。 |
| CFG-07 | 韌體／EOS／CVE 對照 | 待核對 | 先核對來源與型號對應，資料過期及適用性可查。 |
| CFG-08 | 受控韌體更新工作流程 | 待實作 | 映像校驗、備份、審批、維護、重啟及復原整體驗收。 |

已核對的來源入口：[campaigns.py](opt/netconfig/netconfig/campaigns.py)、[compliance.py](opt/netconfig/netconfig/compliance.py)、[store.py](opt/netconfig/netconfig/store.py)、[structured_changes.py](opt/netconfig/netconfig/structured_changes.py)、[workflow.py](opt/netconfig/netconfig/workflow.py)。

### INV · 資產、IPAM 與端點

補充產品能力 · P2 · 啟用方式／規劃：optional_ipam

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| INV-01 | 設備分類、群組、標籤及匯入 | 已有來源功能 | 既有清單及驗證，三類設備行為一致。 |
| INV-02 | 序號、型號、OS、模組 | 部分實作 | 欄位有來源和時間，缺資料不猜型號。 |
| INV-03 | 端點首次／末次及移動 | 部分實作 | 有界保留，學習路徑和真正移動分開。 |
| INV-04 | Subnet／IP 使用與保留 | 待實作 | 使用、保留、未知、到期分開，一次 Ping 沒回不等於空閒。 |
| INV-05 | IP 衝突及重複位址 | 待實作 | 多個一致觀測支持，可追到 MAC、介面和時間。 |
| INV-06 | DHCP／DNS 對照與更新 | 待實作 | 唯讀同步和寫入管理分開；寫入另走權限及稽核。 |
| INV-07 | CMDB 介接與欄位匯出 | 部分實作 | 可選欄位和範圍，不匯出明文憑證。 |

已核對的來源入口：[inventory.py](opt/netconfig/netconfig/inventory.py)、[network_intelligence.py](opt/netconfig/netconfig/network_intelligence.py)、[web_evidence.py](opt/netconfig/netconfig/web_evidence.py)。

### OPS · 可靠性、安全、API 與操作完成度

補充產品能力 · P0 · 啟用方式／規劃：core

| ID | 功能 | 現況 | 完整驗收要達到的結果 |
| --- | --- | --- | --- |
| OPS-01 | 保留期限、容量與清理進度 | 部分實作 | 7/30 天政策有界，清楚區分 SQLite 可重用頁面與 OS 空間。 |
| OPS-02 | 自己的延遲、佇列與失敗原因 | 部分實作 | 區分收集、排程、寫入及過期問題，提供可操作判定。 |
| OPS-03 | 所有 Adapter 排程與期限 | 部分實作 | Port/HTTP 已改，SNMP 及新增 Adapter 仍須逐項接通。 |
| OPS-04 | Off 真正停止工作及通知 | 部分實作 | 新模組要測 Web/API/CLI/排程，不僅藏選單。 |
| OPS-05 | RBAC、登入期限、Vault 及稽核 | 部分實作 | 保留既有安全修正，新入口不能延長閒置登入或全域解鎖。 |
| OPS-06 | 設定、測試連線及操作回饋 | 部分實作 | 不用使用者手寫 SQL 才能操作功能，錯誤能指向處理方法。 |
| OPS-07 | 選單分類、命名、手機及鍵盤 | 部分實作 | 分類辨識、深淺色與長名稱可用，文案不塞內部工程代號。 |
| OPS-08 | REST API／SIEM／ITSM 整合 | 部分實作 | 新入口有穩定契約與權限，沿用現有 SIEM 介接而非重造 SIEM。 |
| OPS-09 | 升級、回復、備份與版本顯示 | 部分實作 | 核對完整性、保留既有資料與設定，不覆寫已交付 RPM。 |
| OPS-10 | 真實環境及規模驗證 | 部分實作 | Linux、PostgreSQL、廠牌和規模證據分開，不用模擬冒充實機 PASS。 |

已核對的來源入口：[history_maintenance.py](opt/netconfig/netconfig/history_maintenance.py)、[optional_features.py](opt/netconfig/netconfig/optional_features.py)、[supportability.py](opt/netconfig/netconfig/supportability.py)、[web_security_runtime.py](opt/netconfig/netconfig/web_security_runtime.py)、[workspaces.py](opt/netconfig/netconfig/workspaces.py)。

## 官方對照來源

核對日期：2026-12-04。這些連結不代表每一家都提供本表所有細項。

- [PRTG Channel](https://manuals.paessler.com/sensor_channels_settings.htm)
- [PRTG Dependencies](https://manuals.paessler.com/dependencies.htm)
- [PRTG Inheritance](https://manuals.paessler.com/device_settings.htm)
- [PRTG Probes](https://manuals.paessler.com/remote_probes_and_multiple_probes.htm)
- [PRTG Notifications](https://manuals.paessler.com/notifications.htm)
- [PRTG Reports](https://manuals.paessler.com/reports.htm)
- [PRTG Sensor catalogue](https://www.paessler.com/manuals/prtg/list_of_available_sensor_types)
- [SolarWinds NPM](https://www.solarwinds.com/network-performance-monitor)
- [SolarWinds NetPath](https://documentation.solarwinds.com/en/success_center/npm/content/npm-discover-your-network-paths.htm)
- [SolarWinds NTA](https://www.solarwinds.com/netflow-traffic-analyzer)
- [SolarWinds NCM](https://www.solarwinds.com/network-configuration-manager)
- [SolarWinds SAM](https://www.solarwinds.com/server-application-monitor)
- [SolarWinds UDT](https://www.solarwinds.com/user-device-tracker)
- [SolarWinds IPAM](https://www.solarwinds.com/ip-address-manager)

## 版本與驗證界線

2026-12-08 SITE-04 Semantics-Authority；測試以獨立驗證報告為準。未執行原生 PostgreSQL、HA、RPM 或部署，不宣稱全回歸／平台資格。
