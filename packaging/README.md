## Release 67.16 upgrade RPM — 2026-12-02

Requested package: netconfig-2.0.0-67.16.el10.noarch.rpm, newer than 67.15.
This package includes both preceding December 2 source updates: compact
Devices cards and Combined network details / FortiGate route fixes. The
source-only statements in those dated sections describe their earlier
checkpoint and are superseded by this packaging section.

Use dnf upgrade with the new RPM, then restart netconfig-web. Both sign-in
and the authenticated footer read package version 2.0.0-67.16.el10.
After upgrading, use Collect config + routes for renewed static-route proof.
Combined shows connected networks on hover/focus/tap and retains next-hop
lines across shared subnets. Layer 3 retains its subnet view and option.

Seven-day detailed monitoring / thirty-day daily-summary retention is
preserved. Installation does not rebuild, truncate or shrink inventory.db;
maintenance reuses freed pages, while an offline rebuild remains separate.
Configuration, Vault, users, inventory and state are preserved on upgrade.

Build uses the existing unsigned stdlib offline helper on Windows. Required
delivery checks: repeat builds must be byte-identical, independent payload
verification must match current source, packaged modules must compile and
a payload-based HTTP probe must show the new version and topology/card UI.
Exact SHA-256, probe results and source fingerprints belong in
dist/netconfig-2.0.0-67.16.el10.artifact.json and the matching SHA256SUMS.
Live AlmaLinux DNF/systemd/SELinux and real-device qualification are not
claimed. No Git operations or production data changes are performed.

## Release 67.15 monitoring-history upgrade RPM — 2026-12-01

The user requested a new upgrade RPM. Selected identity: 2.0.0-67.15.el10,
newer than 67.14 and the reported installed 67.13. Preserve all December 1
seven-day-detail / thirty-day-daily-summary source repairs plus November
security and operator workflow changes.

The spec and stdlib offline builder explicitly include
/opt/netconfig/rebuild_history.py. The canonical source-tar build now also
includes packaging/bootstrap-postgres-core.sh required by its spec.
Package-version generation drives both sign-in and authenticated footer.

Installing the RPM does not rebuild or truncate the Core database. When the
updated service starts, bounded background compaction summarizes days 8–30,
then deletes the same old raw rows atomically; older monitoring samples and
expired daily buckets are removed. This makes SQLite pages reusable but does
not shrink a 375 GiB DB or immediately free filesystem space. Offline rebuilding
is separate and requires enough candidate/temp space; do not assume 23 GiB fits.

Packaging uses the existing unsigned offline helper on Windows. Two identical
builds and independent artifact/source verification are required before
delivery. External build evidence belongs under dist, outside the source-SBOM
hash cycle. Live AlmaLinux DNF/systemd/SELinux, actual PostgreSQL and large-DB
migration remain unqualified; there is no production release promotion.
No Git operation or live DB action is authorized/performed.


Delivery verified: dist/netconfig-2.0.0-67.15.el10.noarch.rpm.
SHA-256: 8530d18f43c1b9922b8f586bc32e3e32a073e92f49fdbfabd43c974adf7278b1.
Two deterministic builds are byte-identical; the independent offline verifier
passes both. The payload has 130 entries, and all 111 packaged Python files
compile in memory. The rebuilt helper is present in the payload with the
required retention modules and /usr/bin/netconfig has mode 0755 and LF shebang.
The verified payload served sign-in, Devices, daily Device history and Traffic
daily over localhost, including the exact installed version 2.0.0-67.15.el10
on sign-in and footer. A fixture compaction preserved an eight-day-old sample
as a daily summary. Packaging/retention/version/hygiene tests passed 45 cases.

See dist/netconfig-2.0.0-67.15.el10.artifact.json and
dist/netconfig-2.0.0-67.15.el10.SHA256SUMS for external artifact evidence.
This is an unsigned offline-helper build, not live AlmaLinux qualification.
No live production data or Git was touched.

## Large existing SQLite DB: seven-day detail / thirty-day summary rebuild

Source update 2026-12-01, not yet a new RPM. Helper:
opt/netconfig/rebuild_history.py; future installed path:
/opt/netconfig/rebuild_history.py. It imports the updated adjacent policy/
compactor. Run from the complete updated source tree or an updated install;
a lone script beside an old installation is insufficient.

About 23 GiB free is NOT assurance the candidate will fit. Seven days of old
amplified samples may require much more space. Arrange sufficient destination
AND SQLite temporary space first. The tool reserves 2 GiB and refuses an
existing candidate. Reading retained old history may take hours; batch/working
progress is printed. It does not use DBSTAT, full-history COUNT or in-place
VACUUM.

Stop netconfig-web and all audit/backup DB users. Linux checks actual open
inodes, including bind aliases. Keep recovery backups. From the updated source
tree, build a candidate on a filesystem with sufficient room:

~~~sh
sudo systemctl stop netconfig-web
sudo /usr/bin/python3.12 opt/netconfig/rebuild_history.py --source /var/lib/netconfig/inventory.db --output /path/with/enough/space/inventory.compact.db
~~~

The default leaves the original unchanged. Do not run another copy concurrently.
--apply requires a new absent candidate on the SAME filesystem as the source.
It copies seven-day detail, compacts days 8–30, preserves other tables and
sequence/application metadata, verifies raw content and per-series daily
statistics, checks SQLite/FK integrity and refuses a changed/busy source.
Successful explicit --apply preserves owner/mode, handles WAL sidecars and
atomically replaces the source; it intentionally discards expired monitoring
data. Failure leaves the original in place; a partial candidate is not a backup.

A previous candidate is not blindly promoted; another explicit build/apply is
needed while the source remains idle. The tool does not restart services.
Install the updated runtime repair before restarting and verify login/8778,
collection, daily history, cleanup/queue errors and DB growth. None of these
production operations was executed during this source session.

Version 2.0.0-67.14.el10 upgrades 67.13 with Devices monitoring cards,
Traffic auto-refresh and destination lookup, and consistent package version
display on the sign-in screen and console footer.

Version 2.0.0-67.13.el10 upgrades 67.12 with confirmed configured-static route
evidence. Normal configuration collection matches configured IPv4 static
routes to the active route table, persists route proof separately from next-hop
identity, and exposes both through the L3 REST API and Web evidence table.
Existing state and configuration are preserved. Offline helper verification
does not replace live AlmaLinux DNF/systemd/SELinux qualification.

Version 2.0.0-67.12.el10 upgrades 67.11 with the optional shared-subnet
next-hop route display. Layer 3 and Combined can retain purple directional
next-hop lines alongside connected-subnet edges while showing gateway and
outgoing-interface evidence. The option is off by default. Existing state and
configuration are preserved. Offline helper verification does not replace live
AlmaLinux DNF/systemd/SELinux qualification.

Version 2.0.0-67.11.el10 upgrades 67.10 with the layered topology rework and
the current operator UI corrections: bounded Traffic time choices plus filtered
raw records, per-device one-response Vault reveal, optional Alerts/Incidents/
Changes navigation, independent Compliance widgets and saved-data monitoring
trend refresh. Existing state and configuration are preserved. Offline helper
verification does not replace live AlmaLinux DNF/systemd/SELinux qualification.

Release 62.1 uses RPM identity `netconfig-2.0.0-62.1`. It is a security/packaging hotfix on R62: RESTCONF redirects are refused, the OpenSSH target is placed after `--`, and the upstream executable-mode repair patch covers every required operational entry point. R62 PostgreSQL concurrency/recovery and `packaging/r62-qualify.sh` remain unchanged in authority; live production claims still require `LIVE_POSTGRESQL` evidence. R61 scale/performance and R60 lifecycle tooling remain available as historical qualification tracks.

Release 60 uses RPM identity `netconfig-2.0.0-60`. `packaging/r60-lifecycle-upgrade.sh` is the supported R59→R60 lifecycle wrapper for qualification/runbook use: it snapshots local state, masks services during the DNF transaction, verifies package/unit/preservation state, and performs an explicit release-59 downgrade plus state restore on failure. PostgreSQL requires a separately restored and validated rollback database before destructive upgrade execution. `packaging/r60-qualify.sh` runs the dedicated R60 evidence runner.

## Q2 qualification tooling

Q2 production qualification executes against the frozen R59 product with `packaging/q2-qualify.sh`. The Q2 harness is not packaged as product runtime and does not replace canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux evidence. Destructive gates require explicit authorization; missing qualification infrastructure is `BLOCKED_ENVIRONMENT`, never PASS.

# NetConfig RPM build and installation (AlmaLinux 10)

## Evidence-first topology corrective RPM — 2026-11-06

Version 2.0.0-67.10.el10 upgrades 67.9 and makes Physical topology default to
confirmed managed LLDP/CDP adjacency. FDB/MAC reachability and evidence-free
inventory remain available as explicit overlays instead of filling the default
diagram with inferred yellow lines and isolated nodes. Layer 3 and Combined use
the same evidence-first canvas policy. The Web footer shows the full installed
package version. Stored evidence, collection behavior, configuration and existing
state are preserved.

## SNMP monitoring trends corrective RPM — 2026-11-06

Version 2.0.0-67.9.el10 upgrades 67.8 with grouped SNMP trend charts and
evidence-driven Network/System Device Overview monitoring. It reads persisted
Sensor history only; opening the page does not poll devices. Application-only
isolation and existing state remain unchanged.

## Enable credential precedence corrective RPM — 2026-11-05

Version 2.0.0-67.8.el10 upgrades the live 67.7 test. It corrects selection of
the already-saved Cisco Enable password when one Web vault record also holds the
SSH login password. No credential reset or device-side AAA change is required.

## Legacy RSA SHA-1 verification corrective RPM — 2026-11-05

Version 2.0.0-67.7.el10 is the upgrade package for a live 67.6 installation.
It handles AlmaLinux crypto-backend rejection of a valid legacy `ssh-rsa` host
signature only inside the per-device Older-device SSH compatibility transport.
Strict PKCS#1 v1.5 verification, managed known_hosts, the RSA 512-bit minimum
and normal-device OpenSSH isolation remain enforced. Existing configuration and
state are retained; live Cisco/AlmaLinux qualification is still required.

## RSA 512+ SSH compatibility RPM — 2026-11-04

Version 2.0.0-67.6.el10 uses an isolated Paramiko 3.5 SSHv2 backend only for
devices with **Older-device SSH compatibility** enabled. It supports legacy
KEX/cipher/MAC and RSA host keys from 512 bits while verifying the host key
before authentication. Normal devices continue to use OpenSSH. The RPM requires
`python3-paramiko >= 3.5` and `< 5` from EPEL 10. Enable EPEL before the upgrade
if it is not already configured. Existing NetConfig state is retained.

Windows delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.6

## Endpoint CSV RPM — 2026-11-03

The 2.0.0-67.4.el10 package includes **Endpoints → Export CSV** for matching
IP/MAC and likely switch/port, including IPv6 and uncertainty. Use dnf upgrade
from 67.3, then restart netconfig-web. Earlier source-only notes below are
historical; this feature is included in 67.4. The separate large-database startup
delay remains under investigation; wait for current initialization to finish
before upgrading. No manual SQL is required. Offline verification is not live
AlmaLinux installation/runtime qualification.

Windows delivery folder: `C:\Users\mattlai\Downloads\netconfig-20261103-67.4`.

## Current delivery — 2026-11-03

The corrective binary is 2.0.0-67.3.el10, raised from the confirmed installed
67.2 so dnf upgrade applies the repairs. Delivery is in the dated folder
`C:\Users\mattlai\Downloads\netconfig-20261103` with SHA256SUMS and an external
build report. The old project-root RPM stays unchanged. Restart netconfig-web
after upgrade. Preliminary same-version test builds are not delivered.

Built with the existing stdlib-only offline builder; canonical AlmaLinux
rpmbuild/install/upgrade/service/SELinux verification is still NOT_RUN. No SRPM
is emitted by this helper. Two final builds, payload/source verification and
in-memory compilation are recorded in the external report. Earlier frozen
fingerprints and release-specific examples below remain historical.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](../ROADMAP.md) and [AI_HANDOFF.md](../AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Current packaging and qualification disposition — 2026-10-13

The source/spec identity remains `2.0.0-67.2`, with unnumbered runtime and documentation correctives after the prior freeze. Release numbering awaits the user's decision. Building these sources does not reproduce the earlier frozen R67.2 artifact or inherit its qualification. Old release-specific filenames/commands below are historical examples; verify the actual build output and RPM metadata for the candidate being installed.

Packaged JSON SNMP profiles reside under `/usr/share/netconfig/snmp-profiles`; administrator/runtime overlays use `/etc/netconfig/snmp-profiles` and `$NETCONFIG_HOME/snmp-profiles`. October console administration manages runtime profiles while preserving built-in defaults. Ordinary RPM installation remains SQLite-first; fresh Core PostgreSQL requires the documented psycopg 3/bootstrap workflow.

Before candidate qualification, regenerate applicable release/source manifests, SPDX SBOM and checksums, then verify the new artifact. Packaged Markdown changes affect payload bytes. This documentation pass leaves generated JSON/SHA artifacts untouched so earlier frozen evidence is not silently rewritten. Canonical AlmaLinux build/install/upgrade/systemd/SELinux and all other LIVE_RC gates require the exact new candidate; offline helper verification alone does not qualify deployment. Git remains user-managed.

## Historical Release 58 package identity

The current helper/development package identity is `2.0.0-58`. The source package includes MC-10 correlation production hardening and qualification truth. This helper RPM remains unsigned and does not substitute for the deferred canonical AlmaLinux rpmbuild/DNF/systemd/SELinux qualification path.

## Release 48 — Sensor Model & Evidence Normalization

Release 48 promotes the sensor work from UI-only health cards into a reusable persisted normalization layer. `SensorEngine` stores `sensor_type`, `device`, `resource`, `value`, `unit`, `status`, `message`, `threshold`, `source`, and `updated_at`, with the status contract limited to `OK`, `WARNING`, `CRITICAL`, and `UNKNOWN`. It reads existing NetConfig persistence only and does **not** initiate SNMP/NETCONF/RESTCONF/gNMI/SSH device I/O or change polling frequency.

The generator now derives: device reachability/polling; endpoint FDB/MAC and ARP/IP-neighbor evidence; per-interface status, utilization, error and discard-evidence state; LLDP/CDP topology neighbor/managed/unmanaged counts; and a known semantic Loop Protection summary from mapped MIB values. Unknown raw MIB/OID values remain Advanced/troubleshooting data and do not become invented sensors. Missing ARP, topology, utilization, or discard evidence is represented as `UNKNOWN` with an empty value rather than as zero, `CRITICAL`, or fabricated data.

`GET /api/v1/sensors` is read-only and accepts `device`, `type`, `status`, and bounded `limit` filters. Access requires `analytics:read` or `inventory:read`. Release 48 does not add an Alert Engine, remediation, configuration mutation path, new approval orchestration, or distributed collector runtime.

**Release 48 source qualification (2026-09-20):** focused Sensor Model/API coverage is **14 passed / 0 failed**. The full repository regression was executed in four bounded mutually exclusive groups and totals **236 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent from this archive-derived workspace. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because their executables are unavailable. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux, PostgreSQL live/backup-restore, protocol-service and vendor/device live gates remain **NOT_RUN / DEFERRED**. Final source-artifact integrity qualification and offline RPM build occur after this source/documentation sync and do not promote the project beyond `IMPLEMENTED_TESTING_DEFERRED`.

## Release 46 — Operator Health Cards & UX Follow-through

Release 46 implements the operator feedback gathered after Release 45 without changing the NI-7 feature baseline. The user-facing **Desired State** label is now **Configuration Baselines / Templates & Drift**; the underlying desired-state API/data model is unchanged. Operations keeps Structured Changes, Campaigns, Automation Requests, Network Intelligence, telemetry, model packs, and HA/DR, but the default workspace is outcome-oriented and the more technical surfaces are grouped under Advanced operations.

Structured collection profiles are no longer an everyday top-level navigation item. They remain available as **Collection settings** from a device and are explicitly described as network-device read/collection settings for switches, routers, and firewalls. Existing approval behavior is retained as-is; Release 46 does not expand approval orchestration.

The SNMP device page now derives operator-facing health cards from **already-collected DB/cache evidence only**: reachability, polling, interface health, FDB/MAC evidence, ARP/IP-neighbor evidence, topology-neighbor evidence, Loop Protection when mapped MIB values exist, and vendor telemetry status. Opening the page does not trigger an extra poll or vendor walk. Raw SNMP/OID and vendor MIB rows remain available under Advanced/troubleshooting views. The MIB library itself is presented as supporting metadata, not as an operator feature.

The previously documented Central Controller + read-only Site Edge/Collector concept remains a **future architecture item only**. No distributed collector, local site-alert engine, store-and-forward transport, secondary WAN/LTE/SMS path, or distributed execution node is implemented in Release 46.

**Release 46 source qualification:** repository regression executed in bounded groups totals **222 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent. Focused Web Console/structural coverage is **13 passed**. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because the executables are unavailable. The dependency-free offline builder emitted `netconfig-2.0.0-46.el10.noarch.rpm` twice byte-identically; independent verification passed and SHA-256 is `5b26c9ae73ac4248171196ee3637f51bd238fed090c4ce3fa820419842f510cd`. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux and other Q-1 live/device gates remain **NOT_RUN / DEFERRED**.


> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.

## Release 45 — Operator UX Simplification

Release 45 addresses operator usability rather than adding a new Network Intelligence phase. The main navigation no longer exposes a duplicate **Network Intelligence** entry because that function already exists inside **Operations**. `/operations` now opens a task-oriented **Overview** explaining which workflow to use for one-off structured changes, desired state, campaigns, telemetry, intelligence, automation requests, model packs, and HA/DR. The repaired automation ledger is renamed **Automation Requests** to make its purpose explicit.

`/protocols` remains route-compatible but is presented as **Device Collection**: current read protocols are shown first, **Collect now** is the normal action, and NETCONF/RESTCONF/gNMI profile editing is placed under an Advanced disclosure. The MIB library now explains that MIBs are dictionaries rather than product features, surfaces only useful counts and lookup by default, and hides the raw file inventory under Advanced. Per-device SNMP pages likewise hide raw OID walks and vendor MIB values under Advanced sections; normal operational interface, ARP, and MAC/FDB views remain first-class.

There is no schema or public REST contract change. Package release advances to `2.0.0-45` because shipped web/runtime source changed. Status remains `IMPLEMENTED_TESTING_DEFERRED`; NI-7 remains the feature baseline and Q-1 remains open.

## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.


## Release 43 — Console Sidebar Theme Refresh

Release 43 keeps the existing offline builder/verifier but changes the shipped runtime source: the web console now uses a left sidebar instead of the crowded top navigation, adopts the supplied green theme palette for shared chrome, and removes organization-specific branding from the visible UI. There is no schema or REST API change in this refresh.

> **Release 43 RPM status:** `tools/rpm-builder/` can still emit and independently verify `netconfig-2.0.0-44.el10.noarch.rpm` offline. That artifact is unsigned and not production-qualified; canonical AlmaLinux `rpmbuild`, DNF install/upgrade, systemd, and SELinux qualification remain deferred.

The supported production package target is AlmaLinux 10. Release 43 source uses
RPM identity `netconfig-2.0.0-44.el10.noarch`. Older `2.0.0-34` packages are
historical UI-1 packages and do not identify the current Release 43 / NI-7 source baseline.

## Build host

Use a disposable AlmaLinux 10 build host or VM:

```bash
sudo dnf install -y rpm-build python3.12 systemd-rpm-macros
chmod 0755 packaging/*.sh
./packaging/build-rpm.sh
```

Expected outputs in the project root:

- `netconfig-2.0.0-57.el10.noarch.rpm`
- `netconfig-2.0.0-57.el10.src.rpm`

Inspect the binary RPM before installation:

```bash
./packaging/inspect-rpm.sh ./netconfig-2.0.0-57.el10.noarch.rpm
```

## Install / upgrade

The guarded helper validates AlmaLinux 10 and Release 54 package identity:

```bash
sudo ./packaging/install-rpm.sh ./netconfig-2.0.0-57.el10.noarch.rpm
```

Equivalent manual package command:

```bash
sudo dnf install ./netconfig-2.0.0-57.el10.noarch.rpm
sudo systemctl daemon-reload
```

For a **fresh installation**, create the first admin explicitly before starting
the web console:

```bash
sudo -u netconfig /usr/bin/netconfig user add admin \
  --role admin --fullname "NetConfig Administrator"
```

Then enable the local-only web console and backup timer:

```bash
sudo systemctl enable --now netconfig-web.service netconfig-backup.timer
```

The console binds to `127.0.0.1:8778` by default. Use an SSH tunnel or a TLS
reverse proxy/WAF for remote administration; do not directly expose the plain
HTTP listener.

Upgrade semantics are intentionally conservative: `/var/lib/netconfig` is
retained, `/etc/default/netconfig` is `%config(noreplace)`, and the package never
ships runtime database/vault content or a pre-created administrator password.

## Installed-runtime smoke

```bash
./packaging/smoke-installed.sh
```

The smoke checks package identity, launcher line endings, state ownership,
systemd unit hardening, selftest, and configuration-aware runtime qualification.

## Transfer bundle

`packaging/prepare-transfer.ps1` creates the Windows-to-AlmaLinux transfer bundle
using the Release number read from `netconfig.spec`. For this Release 54 baseline its default
name is:

```text
netconfig-netconfig-2.0.0-57-rpm-build-source.zip
```

A source change intended for a later distributable package must increment the RPM
Release; never reuse a published Release number for different source.

## Qualification boundary

`q1-source-gates.sh`, `q1-qualify-postgres.sh`, and `q1-qualify-almalinux.sh`
remain the fail-closed qualification entry points. Missing infrastructure is
`NOT_RUN`, not PASS. The Debian artifact runner can validate source and shell
syntax but cannot claim an AlmaLinux RPM build/install result.

## PH-2 PostgreSQL packaging note

Release `2.0.0-30` adds optional PostgreSQL core support. The base RPM remains usable in SQLite mode without psycopg. A deployment that selects `core_db_backend=postgres` must also provide a compatible psycopg 3 driver in the Python 3.12 runtime and a PostgreSQL service credential. The current execution environment has not performed an AlmaLinux RPM build/install with psycopg, so that remains a release qualification gate rather than a claimed package dependency result.


PH-3 note: NETCONF and RESTCONF use existing system/OpenSSL/Python facilities. gNMI collection requires an external `gnmic` binary when selected; the current RPM source does not bundle or claim qualification of that optional executable.


## Q-1 qualification runners

Q-1 adds three fail-closed qualification entry points. They report an unavailable prerequisite as `NOT_RUN` rather than converting it into a pass:

```bash
./packaging/q1-source-gates.sh
./packaging/q1-qualify-postgres.sh
./packaging/q1-qualify-almalinux.sh
```

`q1-source-gates.sh` requires Python 3.12+, pytest, Ruff, mypy and a psycopg-capable development environment, then runs lint/type/compile/focused/full/selftest/shell/line-ending gates. `q1-qualify-postgres.sh` requires a real PostgreSQL service plus `pg_dump`, `pg_restore`, psycopg and an explicitly supplied `NETCONFIG_TEST_PG_PASSWORD`; it executes the real concurrency, advisory-lock/session-loss, migration/sequence and backup/restore drill tests. `q1-qualify-almalinux.sh` requires AlmaLinux 10 and RPM build tooling; package installation is not performed unless both `--install` and `NETCONFIG_Q1_ALLOW_INSTALL=1` are supplied.

Historical Release 39 spec metadata was **Version 2.0.0 / Release 39**. A later source change intended for distribution must increment Release before creating another RPM.

## R63 package qualification

Current package identity is `2.0.0-67.2`. `packaging/r67_2-qualify.sh` invokes the fixed-contract R67.2 corrective-RC qualification runner; historical `r67-qualify.sh` and `r67_1-qualify.sh` remain frozen for evidence drift detection. Archive executable mode is required for all 37 operational entry points; external Git-index `100755` still requires the supplied mode-only patch to be committed and verified from a fresh clone.
