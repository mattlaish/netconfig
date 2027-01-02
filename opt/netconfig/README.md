# NetConfig

## Optional setup, site checks and scheduler HA — 2026-12-04 source

Settings → Features now offers default-off setup templates, site service checks
and high-availability participation. Templates preview new devices before adding
them. Site agents check TCP/UDP and HTTP/TLS with bounded offline storage.
HA uses PostgreSQL scheduler ownership and verified shared storage; database
failover and HTTPS load balancing remain external.
Use the Settings → Features management links for setup and limits.

Existing service monitoring uses per-target due times, bounded workers and
Unknown for expired checks. Settings → Monitoring shows limits and schedule lag.
SNMP scheduling is separate. This source is newer than the unchanged delivered
67.16 RPM. Live multi-site/multi-node/AlmaLinux qualification has not been run.

## Trunk MAC filtering — 2026-12-03 source update

Endpoints and each device's ARP / MAC view hide MAC observations on filtered
trunk / switch-uplink ports by default. Select Show trunk MACs to review them;
the original MAC and ARP records remain saved. A MAC filtered on Core can
still have a candidate location on Edge. Other ports remain possible
locations, never proven direct physical connections.

In Endpoints, choose an evidence device and open Port filtering. Explicit
trunk settings in the last saved Cisco IOS/NX-OS, Arista or Aruba CX config
are recognized automatically, including configured trunk LAG members.
If no usable saved config exists, collect configuration or specify ports
manually. No additional SSH/SNMP request is made when opening these pages.

Administrators can add ports to exclude, including Access-mode switch
uplinks, or keep AP/server ports as exceptions. Use interface names as shown
in the MAC table, or ifindex:48 for an SNMP interface index. Exceptions
override trunk rules; known neighbor-facing observations remain transit.
Clear both lists to remove manual overrides. Rules take effect immediately
and persist across restart. These controls do not change device configuration.

CSV exports respect the selected result view while retaining the evidence
chain for included results. The API/CLI keep all observations and report the
same candidate/transit classification; this is not global MAC deletion.

This source update is newer than the delivered 67.16 RPM. No new RPM or
release-number change was requested or made for this task.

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

## Combined topology — 2026-12-02 source update

In Topology > Combined, connected networks appear in a device detail window
instead of separate circles on the diagram. Point to a device, focus it with
the keyboard, or tap it on a touch screen to see its connected networks,
interface addresses, interface names and routing table. Escape or pointing
away closes the details. Dragging still arranges devices.

Combined keeps next-hop lines even when two devices share a subnet. Physical
links keep their own style; MAC learning remains an optional overlay. Layer 3
keeps its subnet circles and the existing shared-subnet next-hop option.
Pointing to a route line also shows its destination networks.

FortiGate collection now recognizes VRF 0 as the default routing table and
reads the outgoing interface correctly before route age/priority fields.
Configured static routes are confirmed when they match collected active
routes. Disabled, blackhole and dynamic-gateway entries do not prove fixed
forwarding routes. An unknown gateway does not become an invented device.

After installing a future package containing this source update, use
Collect config + routes to refresh static-route proof. Opening the graph or
polling SNMP does not run that CLI collection. This source update is newer
than the delivered 67.15 RPM; no new package has been built.

## Compact device view — 2026-12-02 source update

Devices uses smaller cards showing the device name, saved availability and
address. An alert badge remains visible when an area is enabled and has open
alerts. Point to a card for its full details, or select the ellipsis button
to keep them open on a phone or with the keyboard.

The detail window includes the full name, last check/collection times, device
type, platform/config and SNMP status where applicable, and your permitted
Collect/Credentials actions. Hovering does not collect data or reveal passwords.
Press Escape, select Close, or click outside to dismiss. Tab moves into and
out of the detail controls. Live replacement pauses while you use the detail
window or a focused card control; selected devices remain selected on refresh.

This source update is newer than the delivered 67.15 RPM.

## Monitoring history — version 2.0.0-67.15.el10

Detailed monitoring samples last seven days. Older samples become one daily
summary per measurement through thirty UTC+8 calendar days (today included);
expired monitoring history is removed. Device Daily history, SNMP daily curves
and Traffic Daily history read these saved summaries. Missing periods remain
unknown. NetFlow daily totals are per exporter, not individual connections.

After upgrade/restart, maintenance works in bounded background transactions.
It does not immediately shrink an existing SQLite database. The separately run
/opt/netconfig/rebuild_history.py helper creates a verified compact candidate;
it needs enough free destination and temporary space. Do not start a rebuild
without stopping the service and other DB users. No automatic rebuild runs
during RPM installation. Configuration archives, users, Vault and audit
evidence are outside monitoring-history expiry.

## Confirmed static-route intent corrective RPM — 2026-11-11

Configuration collection now matches configured IPv4 static routes against the
active route table. Matching VRF, destination and next hop is persisted as
`CONFIGURED_STATIC / CONFIRMED`; dynamic protocols remain
`DYNAMIC_LEARNED / OBSERVED_CURRENT`, and unmatched active static routes are
`OBSERVED_STATIC`. The L3 graph/API/Web table expose both route proof and
next-hop identity evidence. Version `2.0.0-67.13.el10` upgrades 67.12 while
preserving existing state.

## Same-subnet gateway resolution — post-67.12 source update

When peer interface evidence is unavailable, Layer 3 may resolve a gateway from
a unique managed Network-device Host/IP only if fresh same-VRF connected
evidence proves that it is on-link. The result is marked
`INVENTORY_HOST_ON_LINK` with medium confidence; duplicate, off-link and
cross-VRF matches fail closed. This source update is newer than 67.12.

## Shared-subnet next-hop display corrective RPM — 2026-11-11

Version 2.0.0-67.12.el10 adds an optional Layer 3/Combined topology control that
keeps purple directional next-hop lines visible between devices sharing a
connected subnet. It preserves the subnet edges and shows gateway and outgoing
interface evidence without changing the default display or existing state.

## Operator UI and layered topology corrective RPM — 2026-11-10

Version 2.0.0-67.11.el10 packages the evidence-separated layered topology
rework plus the current operator UI changes. Traffic uses Now/5-minute/1-hour/
24-hour summaries and shows filtered raw rows only in a separate tab. Admins can
re-enter the Vault master password to reveal one device's referenced saved
values for one response. Alerts, Incidents and Changes are optional console
workspaces; Compliance is independent and opens with one widget per device.
Device Overview trends auto-update from saved data without polling the device.
Existing `/var/lib/netconfig` state is preserved across upgrade.

## Evidence-first topology corrective RPM — 2026-11-06

Version 2.0.0-67.10.el10 defaults Physical topology to confirmed managed
LLDP/CDP adjacency. FDB/MAC reachability and inventory without visible evidence
remain available as explicit overlays instead of appearing as physical links or
default canvas islands. Layer 3 and Combined use the same evidence-first display
policy, and the Web footer shows the full package version. Stored evidence, API
output, collection behavior and existing state are preserved across upgrade.

## SNMP monitoring trends corrective RPM — 2026-11-06

Version 2.0.0-67.9.el10 groups persisted vendor SNMP measurements into
multi-series trend charts. Network Device Overview selects available VPN tunnel,
CPU and memory trends; System selects CPU, memory, disk and temperature. Opening
these pages does not poll devices. Existing state and 67.8 fixes are retained.

## Release 60 lifecycle hardening

Release 60 adds appliance lifecycle preservation/recovery without changing MC-11 network-change authority. Local lifecycle CLI operations are available under `netconfig lifecycle`. Production upgrade/rollback orchestration is supplied by the release packaging runbook and remains subject to live AlmaLinux/PostgreSQL qualification.

## RSA 512+ SSH compatibility RPM — 2026-11-04

Version 2.0.0-67.6.el10 uses an isolated Paramiko 3.5 SSHv2 backend only when
**Older-device SSH compatibility** is enabled on a device. It supports legacy
KEX/cipher/MAC and RSA host keys from 512 bits, and verifies or pins the live
host key before authentication. Normal devices continue to use OpenSSH. The RPM
requires `python3-paramiko >= 3.5` and `< 5` from EPEL 10. Existing state and
prior monitoring/workflow corrections are retained.

Windows delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.6

## Older-device SSH compatibility — 2026-11-04 historical 67.5 note

For an older SSHv2 switch, enable Older-device SSH compatibility on that device
if SSH reports an algorithm mismatch. Release 67.6 supersedes the earlier local
OpenSSH filtering with the isolated compatibility backend described above.
System crypto policy can still affect algorithms that the compatibility backend
or its installed cryptography provider does not expose.

## SNMPv3 credentials — 2026-11-04 historical 67.5 note

Connection tests now honor manual credential edits and preserve existing device
passwords when blank. Missing SNMPv3 username/authentication password gets a clear
error. In saved-secret mode, select a secret containing SNMP credentials. This
The correction was packaged in 67.5 and remains in 67.6.

## Endpoint CSV RPM — 2026-11-03

The 2.0.0-67.4.el10 package includes **Endpoints → Export CSV** for matching
IP/MAC and likely switch/port, including IPv6 and uncertainty. Use dnf upgrade
from 67.3, then restart netconfig-web. Earlier source-only notes below are
historical; this feature is included in 67.4. The separate large-database startup
delay remains under investigation; wait for current initialization to finish
before upgrading. No manual SQL is required. Offline verification is not live
AlmaLinux installation/runtime qualification.

Windows delivery folder: `C:\Users\mattlai\Downloads\netconfig-20261103-67.4`.

## Endpoint export — 2026-11-03 source update

Use **Endpoints → Export CSV** to download matching IP/MAC and likely switch/port
results. Search and device filters apply. VLAN, uncertainty and other candidate,
transit or outdated observations remain visible in the file. All IPv4/IPv6 and
MAC-only results are retained. This source feature is newer than the earlier
67.3 RPM delivered today and requires a later package build.

## Corrective package — 2026-11-03

This package includes the Sign-in/history cleanup fix, restored network evidence
and vendor measurement improvements, plus the October workflow corrections.
Its RPM version is 2.0.0-67.3.el10. Use dnf upgrade to update an existing
installation, including 67.2, then restart netconfig-web. Existing configuration and data remain in their normal locations.
No manual SQL is needed. Initial index creation can extend the first startup.
Offline artifact verification does not establish real-host runtime qualification.

## Sign-in responsiveness — 2026-11-02

SQLite Sensor history cleanup uses small batches on a separate connection, keeping
the Sign in connection available. Busy cleanup is deferred; new history is saved
first. Time indexes are added on startup, which can take extra time on a large
existing database the first time. No manual database command is needed. Sensor
retention remains 30/180 days; deletion can lag during backlog or inactivity.
NetFlow retention is unchanged. This source update has local regression coverage;
the existing RPM excludes it and real-host latency is not yet verified.

## Network evidence and measurement health — 2026-11-01

Use **Routing topology** to view learned route relationships and collection status.
**Collect config + routes** performs a normal CLI configuration collection and
saves its snapshot; SNMP Poll does not refresh the route graph. Outdated routes
are explained and can be shown separately, never silently treated as fresh.
MAC-table ports are observation locations, not proof of physical directness.
Known transit paths and uncertain candidates are labelled explicitly.

SNMP vendor measurements show health rules and History. Numeric CPU/memory values
now follow declared thresholds; invalid readings or profiles without a numeric
health policy are Unknown. Bundled FortiGate thresholds are adjustable NetConfig
defaults (CPU 80/95%, memory 80/90%), not manufacturer-certified limits. Poll again
after updating a profile. Uploaded MIBs without a matching measurement profile
remain raw data; automatic all-vendor semantic coverage is not claimed.

## Everyday workflow improvements — 2026-10-24

Use **Enter credentials for this device** to save a device-only login without
overwriting a shared secret. Leave password fields blank to keep this device's
existing passwords; editing the shared entry in Vault still affects all its users.
Invalid device/settings input keeps safe form values and explains what to fix.
Secret fields are never filled back in after an error. Unlock the vault before
saving new email/OAuth/History passwords.

Collect and Poll SNMP return to the device's Configuration/SNMP tab and show the
result. The Traffic exporter selector includes all known senders, not just the
top ranking. Incident Workflow puts **Next step**, status and devices to change
first, with readable setting/value summaries and technical records in closed
Advanced details. Unlock there to return to the same approval request; applying
a change still requires approval, matching reviewed details and safety checks.
These are source changes; older RPMs do not gain them without a rebuild/upgrade.

## NetFlow history — 2026-10-22 source update

Received NetFlow v5/v9 records can now be saved for a rolling 24 hours to the
existing History PostgreSQL connection, in a separate flow table. Enable
**Save flow history for 24 hours** in Settings → NetFlow and restart the console.
History DB credentials must be available through the existing vault mechanism.
Traffic and device views prefer saved history, survive restarts, and explicitly
show DB fallback, rejected/unsaved rows and the 200,000-row analysis limit.
Older records within 24 hours remain stored when a query is truncated. No
backfill of discarded records, lossless UDP or exact exporter-time rates are
claimed. This is source work, pending live qualification; older RPMs lack it.

## Web UI control coverage corrective — 2026-10-16

The R67.2-based working tree now closes five console coverage gaps. Status remains `IMPLEMENTED_TESTING_DEFERRED`; package identity remains `2.0.0-67.2` pending the user's release decision.

- **Users:** admins can enable, disable and delete accounts from `/users`. Console changes protect the current account and the last enabled admin; SQLite transactions and a PostgreSQL transaction advisory lock serialize access changes. Existing managed sessions reject deleted/disabled accounts on their next request. Password-reset inputs are masked.
- **Device Collection:** approvers/admins can remove a saved protocol profile; inventory and vault secrets are retained and default collection is restored. Operators and above can explicitly run Capabilities, Read state and bounded gNMI Subscribe once. Collection now checks the existing `collect` capability. Page loads do not initiate protocol I/O.
- **Diagnostics:** admins can create full or per-device captures, request a signature, verify archive signature/trust, view effective signing status and clean up older managed bundles with a minimum keep count of one. Signature validity and trusted-signer status are displayed separately. Device captures create their missing security subdirectory; cleanup uses file modification time across full/device archive prefixes.
- **Settings → Evidence signing:** admin-only policy controls for `evidence_signing_required` and `evidence_trusted_fingerprints`; validated/normalized SHA-256 pins are saved only after all inputs pass. Environment policy overrides remain visible and environment-added pins are not copied into settings. Private keys remain outside the Web UI.
- **Protocol Traces:** standalone `/traces` navigation, device/status filters, session detail and bounded event view. Operators and above can start/stop captures with TTL/event/byte budgets and optional Incident linkage. Viewers can read but cannot capture.

All new console POST routes use session authentication, existing role checks and CSRF protection. Network configuration writes remain behind the existing approval chain; no schema or public bearer-REST contract changes are introduced. `web_feature_controls.py` holds the additional controls and preserves the PH-1 `web.py` structural limits.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](../../ROADMAP.md) and [AI_HANDOFF.md](../../AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Current corrective scope and release work — 2026-10-13

Current source includes JSON SNMP Vendor Profiles, persisted vendor Sensor summaries, `/snmp` profile management (upload/validate/reload/remove with role and CSRF checks), indexed host lookups and bulk topology facts joins. Device NetFlow diagnostics distinguish exporter-IP mismatch, received datagrams without decoded records/templates, and no traffic. IPFIX/v10 decoding remains unsupported.

Application-only devices are endpoint monitors: saved platform is neutral `generic`; Current raw, Current configuration, SNMP facts and Config backups are omitted. System/Network types retain their management surfaces. Session expiry is already implemented by R64 (30 minutes idle, 12 hours absolute).

The next work is release identity selection, a newly frozen candidate and the twelve mandatory LIVE_RC gates, followed by R68 review. No feature slice is assigned. Detailed open qualification and unassigned future scope are maintained in `ROADMAP.md`; historical release/test counts below apply only to their recorded source version.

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

**Release 46 source qualification:** repository regression executed in bounded groups totals **222 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent. Focused Web Console/structural coverage is **13 passed**. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because the executables are unavailable. The dependency-free offline RPM builder is covered by Release 46 reproducibility and independent-verifier gates; the exact delivered RPM SHA-256 is recorded in the top-level release evidence rather than in packaged runtime documentation. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux and other Q-1 live/device gates remain **NOT_RUN / DEFERRED**.


> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.

> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

A self-hosted network configuration manager. The default SQLite deployment is zero-dependency; optional PH-2 PostgreSQL core mode adds a psycopg runtime dependency. It logs into your
network devices over SSH, runs CLI commands, archives versioned text copies of
their configurations, pushes changes through an approval workflow, audits them
against security standards, and enriches inventory over SNMP — a compact,
air-gapped alternative to RANCID/Oxidized plus a slice of a change-management
and compliance tool.

**Default SQLite mode uses only the Python standard library.** No pip packages are required unless PostgreSQL core/history is selected. The baseline non-Python dependency is the system `ssh` binary (stdlib has no SSH client — NetConfig
drives OpenSSH through a pty rather than reimplementing SSH or taking a
third-party library). SNMP, AES, and everything else are implemented in stdlib.


## Qualification Q-1 runtime preflight

`netconfig qualify` emits a secret-free production-runtime readiness report. PostgreSQL core deployments fail readiness when psycopg, `pg_dump` or `pg_restore` is unavailable; gNMI requires `gnmic` only when an enabled gNMI profile exists. Q-1 also adds checksum-verified PostgreSQL core backup and recovery-to-separate-database operations. These mechanisms do not by themselves constitute live AlmaLinux/PostgreSQL/vendor qualification.

## Highlights

### Collect & archive (v1)
- **SSH via system OpenSSH**, driven expect-style over a stdlib pty. Password,
  SSH-key, and key-passphrase auth. `--legacy` for old gear that needs
  group14-sha1 / ssh-rsa / CBC.
- **Per-platform drivers** (Cisco IOS/NX-OS/ASA, Arista EOS, Juniper JunOS,
  HP Comware, MikroTik, generic): paging disable, enable-mode entry, config dump.
- **Encrypted credential vault** — PBKDF2 + a pure-Python ChaCha20-Poly1305 AEAD
  (validated against RFC 8439). The inventory DB holds no secrets.
- **Versioned archive** — text snapshots written only when content changes, with
  unified diffs and per-device retention. Optional secret scrubbing and full
  session transcript recording.

### Manage & control (v2)
- **Bulk automation** — write a CLI script, target a device/group/tag/all, and
  NetConfig runs it over many concurrent SSH sessions with per-device results.
  Dynamic variables (`${NodeName}`, `${IP_Address}`, `${Platform}`, …) let each
  device fill its own parameters; an unresolved variable fails at review, not on
  the switch.
- **Line-by-line color diff** between *any* two saved versions (green added / red
  deleted), in the console and CLI.
- **Baseline & drift** — designate a golden version; NetConfig flags when a device
  drifts and can submit a guarded semantic remediation request that computes vendor-aware additions/removals and verifies fresh live state.

- **LLDP/CDP topology** — LLDP-MIB discovery with read-only CDP fallback, persisted fleet edges, and managed/unmanaged-neighbour detection. The console Topology page renders an offline SVG map and flags unmanaged devices on managed switch ports.
- **VLAN-aware endpoint intelligence (NI-1)** — modern IP-MIB IPv4/IPv6 neighbour evidence plus Q-BRIDGE VLAN-aware forwarding data is correlated into conservative `IP → MAC → VLAN → switch/port` attachments. LLDP/CDP-facing ports are treated as transit, stale evidence is marked, and ambiguous mappings remain explicit. Available via Endpoints Web UI, `netconfig endpoints`, and scoped `endpoint:read` API.
- **Event-driven collection** — optional bounded UDP syslog receiver recognizes common configuration-change events and triggers a debounced immediate archive for the source device.
- **Scoped JSON API** — bearer tokens are hashed at rest and expose read-only fleet data plus narrowly-scoped diagnostic/incident operations under `/api/v1/`. Incident writes require both `incident:write` and an operator-or-higher token role.
- **Scheduled compliance & drift digest** — periodic sweep reuses the compliance engine, baselines and SMTP/O365 delivery to email drift/failure summaries without an operator login.
- **Incident timeline (D.5/4B)** — durable `INC-YYYY-NNNNNN` incidents now correlate existing audit, syslog, configuration-collection, compliance, drift-snapshot, and diagnostic-bundle evidence through reference-only links. Timeline reads dereference authoritative stores instead of copying evidence; case export/signing, bounded protocol trace and the Incident Web Console are now implemented D.5 layers.
- **Compliance auditing** — ISO 27001 / PCI-DSS starter rule packs check configs
  (Telnet disabled, login banner, password encryption, SSHv2, logging, NTP, no
  default communities, session timeout) and produce one-click pass/fail reports
  with remediation steps.
- **Change-approval workflow** — a junior submits a change request; a senior
  reviews the *resolved* per-device commands and approves or rejects; only then
  can it execute. Every step (who requested / approved / executed / which devices
  affected) lands in an append-only audit trail.
- **Full web console** — everything the CLI does, in the browser: add/edit/delete
  devices, manage vault credentials, run ad-hoc commands and save scripts, review and
  approve changes, audit, and edit settings — all role-gated, CSRF-protected, dark theme.
- **Users & RBAC** — viewer / operator / approver / admin, PBKDF2 passwords.
  Authentication (who you are) is separate from the vault (device secrets).
- **SNMP** — pure-stdlib v2c and full **v3 (USM)**: engine discovery, RFC 3414
  key localization, HMAC-MD5/SHA auth, and **AES-128 privacy (authPriv)** using a
  from-scratch AES validated against FIPS-197. Enriches inventory with
  sysName/Descr/uptime/contact/location and reachability. Prefer v3 authPriv on a
  production network; v2c (cleartext community) remains as a fallback.

## Quick start

```bash
netconfig init
netconfig user add admin --role admin          # first console user
netconfig vault create
netconfig vault set core --username admin --ask-password --ask-enable
netconfig device add sw1 --host 10.0.0.11 --platform cisco_ios --secret core
netconfig collect sw1
netconfig diff sw1
netconfig baseline set sw1
netconfig compliance --verbose
netconfig web        # http://127.0.0.1:8778
```

Bulk + approval, from the CLI:

```bash
netconfig group add core --member sw1 --member sw2
netconfig request submit --title "Add NTP" --target group:core \
    --mode config --command "ntp server 10.0.0.254"    # junior submits
netconfig request approve 1                              # senior approves
netconfig request execute 1 --save                       # runs, records job
```

Support-case export (D.5/4C) packages Incident-owned metadata, reference-only timeline/evidence indexes and selected already-linked diagnostic bundles into a bounded managed archive with SHA-256 manifests. Raw authoritative event/config bodies are not copied into case indexes; Phase 4D signing and Phase 4E sanitized protocol-trace evidence are layered on top.

Example:

```bash
netconfig incident export-case INC-2026-000001 --reason "vendor escalation"
netconfig incident exports INC-2026-000001
```

Incident timeline example:

```bash
netconfig incident create --title "Core switch investigation" --severity HIGH
netconfig incident link-evidence INC-2026-000001 syslog 42 --note "config change"
netconfig incident link-drift INC-2026-000001 sw1
netconfig incident timeline INC-2026-000001
```

SNMP v3 (authPriv):

```bash
netconfig vault set sw1-snmp --username netops \
    --snmp-auth-pass --snmp-auth-proto sha \
    --snmp-priv-pass --snmp-priv-proto aes
netconfig device add sw1 --host 10.0.0.11 --platform cisco_ios \
    --secret core --snmp-version v3 --snmp-secret sw1-snmp
netconfig snmp poll sw1
```

See `INSTALL.md` for full setup, roles, the vault-vs-login model, scheduling,
and honest limits.

## Layout

```
netconfig/
  aead.py        pure-Python ChaCha20-Poly1305 (RFC 8439)
  aes.py         pure-Python AES-128/192/256 (FIPS-197) for SNMPv3 privacy
  snmp.py        SNMP v2c + v3 USM (BER codec, key localization, auth+priv)
  vault.py       encrypted credential store
  transport.py   SSH-over-pty expect engine
  drivers.py     per-platform CLI behaviour incl. config push
  db.py          shared SQLite schema + migrations
  inventory.py   devices, groups, target resolution, SNMP facts
  users.py       user accounts + RBAC
  automation.py  variable substitution + script parsing
  workflow.py    change requests, approvals, jobs, audit
  compliance.py  ISO 27001 / PCI-DSS rule engine
  store.py       versioned config archive, diffs, baseline/drift
  scrub.py       secret masking
  session.py     transcript recording
  config.py      paths & settings
  manager.py     orchestration (collect, bulk, remediate, SNMP)
  cli.py         command-line interface
  web.py         web console (RBAC, all v2 features)
bin/netconfig    entry point
selftest.py      offline vectors + round-trips (run: python3 selftest.py)
```

## Status / limits (honest)

- **Config push & remediation write to live devices.** They were tested against a
  fake Cisco device and a local sshd, **not** against real production gear — verify
  on your platforms first and watch `sessions/`.
- **Remediation is semantic and guarded.** Execution fetches fresh live state, computes vendor-aware additions/removals, arms an automatic rollback guard on supported platforms, applies the plan, re-fetches and verifies before confirming the change. Unsupported rollback platforms fail closed.
  remediation is gated behind approval + explicit opt-in.
- **Compliance packs are Cisco-IOS-shaped starters**, meant to be extended for
  your estate — passing them is necessary hygiene, not a signed certification.
- **SNMP** was validated against net-snmp 5.9 (v2c + v3 authPriv/authNoPriv/
  noAuthNoPriv) and the RFC 3414 key-localization vector; real vendor v3 agents
  vary. Pure-Python AES is slow but fine for small SNMP PDUs.
- The console speaks plain HTTP — bind 127.0.0.1 and front with the WAF for TLS.

## Credentials, vault & SNMP

See **CREDENTIALS.md** for the vault model, adding SSH/SNMP devices (with the Aruba SNMPv3 mapping), `sudo`/`NETCONFIG_HOME` notes, and troubleshooting.

## Operating the web console

See **WEBGUI.md** for the full browser walkthrough (sign in, unlock, add devices, collect, diffs/baseline, SNMP live graph, change-approval workflow, compliance, users, settings).

### 2026-08 hardening notes

- Bulk SNMP polling now uses a bounded worker pool (`snmp_workers`, default 8).
- Remediation computes a fresh semantic plan and vendor negations instead of blindly replaying baseline text; guarded rollback and post-change verification are required.
- Scrubbed baselines are evidence-only and cannot be used for remediation.
- The web console supports optional built-in TLS, login throttling/auditing, JSON logs, and health/readiness/metrics endpoints.
- Unattended vault unlock should use systemd credentials or a protected credential file rather than a plaintext environment variable.
**Historical session-policy note (superseded by R64):** - Console session expiry remains explicitly deferred; see `SECURITY.md`.


### Evidence manifest signing (D.5 Phase 4D)

Diagnostic bundles and Incident support-case exports can be signed with an external Ed25519 private key. NetConfig does not generate or store that private key. Under systemd, deliver it as `$CREDENTIALS_DIRECTORY/evidence-signing-key.pem`; for manual/non-systemd execution, set `NETCONFIG_EVIDENCE_SIGNING_KEY_FILE` to a mode-0600 (or stricter) regular PEM key. A configured invalid/insecure key causes signing to fail rather than silently downgrading.

Create a key outside NetConfig state, for example with `umask 077` and `openssl genpkey -algorithm ED25519 -out <protected-path>`. Use `netconfig debug signing-status` to see the public fingerprint. To require signing for a specific operation, use `netconfig debug collect --require-signature` or `netconfig incident export-case <INC-ID> --require-signature`. Verify with `netconfig debug verify <bundle> --trusted-fingerprint SHA256:<hex>` or `netconfig incident verify-export <INC-ID> <CEX-ID> --trusted-fingerprint SHA256:<hex>`.

The public key embedded in an archive proves only that the signature matches that key. Authenticity requires an independently obtained SHA-256 SPKI fingerprint. `NETCONFIG_EVIDENCE_TRUSTED_FINGERPRINTS` may contain comma-separated pins; overlap old/new pins during key rotation. Set `NETCONFIG_EVIDENCE_SIGNING_REQUIRED=1` when unsigned creation must fail closed globally.


### Protocol trace capture (D.5 Phase 4E)

Use `netconfig trace start <device> --protocol cli_ssh|snmp [--incident INC-...]` to enable explicit bounded metadata-only capture. Inspect with `netconfig trace list`, `trace show`, `trace events`, and end early with `trace stop`. TTL/event/metadata-byte limits stop capture automatically. SSH traces record operation/status/duration/byte counts without terminal output; secret-bearing commands are replaced with a fixed redaction marker. SNMP traces record UDP exchange target/status/latency/byte counts without packet bodies or community/v3 secrets. Linked trace evidence can be included in signed diagnostic/support-case archives.


### Incident Web Console (D.5 Phase 4F)

The authenticated console now includes **Incidents**. Viewer accounts may inspect Incident metadata, the unified timeline, evidence references, sanitized protocol traces, linked diagnostic bundles and support-case export metadata. Operator/approver/admin accounts may also create/update Incidents, perform valid lifecycle transitions, link evidence/bundles, start/stop bounded traces, and create/verify/download support-case exports. Browser mutations remain CSRF-protected and support-case downloads reuse integrity/signature verification before streaming.


### Diagnostic retention maintenance

D.5 closeout adds opt-in retention maintenance. It is disabled by default (`diagnostic_maintenance_interval=0`). Configure support-bundle count retention and optional case-export/unlinked-trace age retention under Settings -> Monitoring, or run one pass with `netconfig debug maintenance`. Case-export metadata is preserved after archive expiry and Incident-linked protocol traces are never auto-pruned by this generic worker.


---

Historical NI-1 documentation snapshot: `netconfig_network_intelligence_ni1_markdown_refresh_FULL_source_baseline_2026-09-11.zip`. That Q-1 FULL source artifact is historical; the current working-tree applicability is declared in the canonical header.

### Network Intelligence NI-2

Topology now includes normalized managed-device identity (LLDP local chassis/system identity, ENTITY-MIB chassis serial/model, and IF-MIB interface identity), explicit managed-neighbour resolution evidence, and bounded downstream impact over resolved observed L2 adjacency. Use `netconfig topology --identities`, `netconfig topology --impact DEVICE [--port PORT]`, or the Topology Web/API views. Ambiguous identity is never guessed or traversed.

### Network Intelligence NI-3

NI-3 adds an opt-in bounded SNMP Trap receiver and a unified operational event stream. Enable `snmp_trap_enabled` and use the default non-privileged UDP/5162 listener (forward UDP/162 externally if required). View events with `netconfig events`, `/events`, or `GET /api/v1/events` using `events:read`. v1/v2c Trap is supported; SNMPv3 Trap and INFORM fail closed until authenticated/acknowledged receive paths are implemented. Raw packets and community strings are never persisted.


### Network Intelligence NI-4

NI-4 promotes unsuppressed NI-3 events into a durable operational-alert lifecycle with acknowledge/resolve, maintenance windows, bounded notification retry/backoff and scheduled aggregate reports. Use `netconfig alerts ...`, the `/op-alerts` console, or the scoped `/api/v1/operational-alerts`, `/maintenance-windows` and `/operational-reports` APIs. Automatic report/delivery processing is opt-in with `operational_lifecycle_interval`; SMTP notifications are separately opt-in.

### Platform Hardening PH-1

The built-in console now uses strict nonce-authorized script/style blocks, rejects inline HTML event/style attributes after render normalization, and separates API routing (`web_api.py`) from presentation helpers (`web_ui.py`). Existing routes, RBAC, CSRF and session behavior are unchanged.

## PH-2 core database modes

The default SQLite mode remains stdlib-only and is intended for single-node deployment/development. PH-2 adds an explicit PostgreSQL core mode for distributed-capable deployments. PostgreSQL mode requires the optional `psycopg` driver and a reachable PostgreSQL server; selecting it is fail-closed and never silently falls back to SQLite.

Configure `core_db_backend=postgres` plus the existing `pg_host`, `pg_port`, `pg_dbname`, `pg_user`, and `pg_sslmode` settings. Supply the core database password before process startup through a systemd `postgres-core-password` credential or a protected `NETCONFIG_DB_PASSWORD_FILE`. Use `netconfig storage status` to inspect non-secret readiness and cluster-node state.


## PH-3 structured protocol adapters

Per-device protocol profiles can select `cli_ssh`, `netconf`, `restconf`, or `gnmi`. NETCONF performs server hello/capability negotiation and fixed bounded `<get>` / `<get-config>` reads; RESTCONF performs HTTPS discovery plus bounded configuration/operational reads; gNMI supports Capabilities, Get and bounded ONCE Subscribe with typed paths. Credentials remain vault-backed and production HTTPS/gRPC certificate verification is fail-closed by default.

Use `netconfig protocol set DEVICE PROTOCOL ...`, `netconfig protocol list`, `netconfig protocol collect DEVICE`, `netconfig protocol capabilities DEVICE`, and `netconfig protocol state DEVICE`; gNMI also supports `netconfig protocol subscribe-once DEVICE`. Structured failures do not silently fall back to CLI unless `--allow-cli-fallback` is explicitly configured. gNMI requires an external `gnmic` executable discoverable on PATH or through `NETCONFIG_GNMIC`; that optional binary is not bundled by the current RPM source.

PH-3 does **not** expose arbitrary NETCONF RPC, arbitrary RESTCONF URL/method/body forwarding, shell tunnelling, or gNMI Set. An internal approval-gated RESTCONF JSON subtree replacement primitive exists for controlled change integration and performs pre-read, post-read verification and best-effort pre-image rollback, but no generic structured-write Web/API/CLI endpoint is exposed.
