## 2026-12-08 — SITE-04 Identity Lifecycle & Vault Authority (development candidate, NO-GO)

Current continuation: this independent source candidate supersedes Historical-Site-Graph for development only. SITE-04 stays PARTIAL. Retained graph now compares two identity observations within the existing freshness window; matching MAC observations are not proof of continuous physical identity, changes are observed evidence not exact installation/replacement times. No historical inventory lifecycle ledger, full roster, or L3 history is claimed.

Current-view gates now cover Endpoint Correlation, ARP/MAC evidence views, search, traffic host ARP indexing (filter before newest-per-IP), CLI neighbor reads, discover-neighbor return path, trap interface labels, topology and endpoint sensors, and current system-name enrichment. Site-involved neighbors require unique typed chassis MAC, compatible names and earlier contemporaneous current identity. Stored resolution is not authoritative for those reads. Raw tables remain unchanged for forensic/transactional use. Existing central-only behavior is retained. Reads are not a single atomic snapshot across all consumers; site FDB/identity and mixed-version/all-writer fencing remain open. Unresolved site identity is Unknown in topology health, not a positive unmanaged verdict.

Automatic SITE-04 authority transfer is implemented as an opt-in controller source path (`NETCONFIG_SITE_SNMP_AUTO_FAILOVER=1`, default OFF). Requires PostgreSQL, HA/site/SNMP enabled, explicit stable `NETCONFIG_NODE_ID` (owner equals node ID), matching fresh shared-storage/Vault witness, distinct failure domains, fresh ACTIVE candidate instance, old heartbeat >=90 seconds by DB clock, old node identity transaction advisory lock acquired under the shared write fence, and proof recheck. Owner, witness and audit commit together; no automatic failback. This requires homogeneous trusted controllers, separately unlocked matching Vault and verified shared storage; no automatic Vault replication/unlock, database failover, credential recovery, load-balancer or mixed-version protection is claimed. Do not enable in production before native qualification. Existing manual transfer retained.

Selected local final source groups: 97 + 144 PASS; 14 new cases included (identity change/gap, current endpoint and stored-target isolation, simulated PG clock/lock and atomic SQLite transfer/refusal/fault). Combined 17-module run timed out without terminal receipt; not counted. Native PG/HA/AlmaLinux/physical-device/full regression/RPM qualification remains deferred by user. Prior NetFlow test and non-strict central MAC issue not addressed. Original 160 capability IDs and acceptance criteria unchanged. Remaining source work includes authoritative non-IF-MIB empty tables, historical roster/lifecycle and L3 data, unknown schema evidence, complete read/write fencing and mixed-version admission. No Git, version, RPM, production DB or deployment changes.

# NetConfig — Web Console Operator Guide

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

## Devices and Traffic — 67.14

Devices shows one card per device, with availability from its latest saved
monitoring checks. Open a Network device and select **Collection settings**
to manage its collection method. Traffic updates the current view in place.
In Destinations, use **Look up destination names (FQDN)** to request names for
the addresses shown. The sign-in screen and console footer show the installed
RPM version.

## Confirmed configured static routes — 2026-11-11 corrective RPM

The L3 evidence table now shows **Route source** and **Route proof** separately
from next-hop resolution. `CONFIGURED_STATIC / CONFIRMED` is shown only when
the collected running configuration matches the active route table on VRF,
destination and next hop. OSPF/BGP and route-table-only static routes remain
observations. This behavior is included in `2.0.0-67.13.el10`, which upgrades
67.12 and preserves existing state.

## Same-subnet gateway resolution — post-67.12 source update

Layer 3 evidence now shows whether a gateway resolved from a fresh managed
interface or from a unique on-link Network-device Host/IP. The latter is marked
`INVENTORY_HOST_ON_LINK` with medium confidence and includes the connected prefix
used as proof. Enable **Show next-hop lines on shared subnets** to draw this
directional route alongside the subnet edges. This source update is newer than
67.12.

## Shared-subnet next-hop lines — 2026-11-11

In Layer 3 or Combined topology, choose **Show next-hop lines on shared
subnets** to retain purple directional route lines alongside connected-subnet
edges. The line identifies the route direction, next-hop address and outgoing
interface. The option is off by default and is preserved while switching views.

## Operator UI and layered topology — 2026-11-10

Version 2.0.0-67.11.el10 adds the layered, evidence-separated topology layout;
Traffic Now/5-minute/1-hour/24-hour summaries and filtered Raw records tab;
admin-only one-response device credential reveal; optional Alerts, Incidents
and Changes navigation; independent per-device Compliance widgets; and Device
Overview trends that refresh from saved data without device polling.

## Evidence-first topology — 2026-11-06

Version 2.0.0-67.10.el10 makes **Topology → Physical** show confirmed managed
LLDP/CDP links by default. Use **Show inferred FDB paths** to investigate optional
MAC reachability evidence and **Show unconnected inventory** to include devices
without visible evidence. Layer 3 and Combined follow the same evidence-first
display rule. The footer shows `NetConfig v2.0.0-67.10`; opening these views uses
saved data and does not poll devices.

## SNMP monitoring trends — 2026-11-06

Version 2.0.0-67.9.el10 presents useful persisted vendor SNMP measurements as
grouped heartbeat-style charts. Network Overview selects available VPN tunnel,
CPU and memory data; System Overview selects CPU, memory, disk and temperature.
Multiple processor cores share one chart, VPN tunnel names become individual
Up/Down lines, empty categories are omitted, and raw rows/history are available
under advanced disclosure. Page loading does not poll the device.

## RSA 512+ SSH compatibility RPM — 2026-11-04

Version 2.0.0-67.6.el10 changes **Older-device SSH compatibility** into an
isolated SSHv2 backend for legacy KEX/cipher/MAC and RSA host keys from 512 bits.
It keeps managed host-key verification before authentication. Devices without
the checkbox continue to use OpenSSH. The RPM requires Paramiko 3.5 from EPEL 10.

Windows delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.6

## Older Cisco SSH connections — 2026-11-04 source update

Use Edit device → Older-device SSH compatibility when an SSHv2 device offers only
older algorithms; save and retry. Delivered 67.4 calls the option legacy algorithms.
This source update uses only older algorithms supported by the local SSH client
and explains failures. The local system policy may still block a connection.
It is newer than the previously delivered RPM and needs later packaging.

## SNMPv3 connection tests — 2026-11-04 source update

Manual connection tests apply edited values and reuse this device's saved passwords
for blank fields. Saved-secret mode uses the selected SNMP entry. Enter a username
and the password required by the authentication protocol; password spaces are
preserved. Missing fields get clear errors. These fixes are newer than delivered
67.4 and need later packaging. On 67.4, save corrected credentials then Poll now.

## Endpoint CSV RPM — 2026-11-03

The 2.0.0-67.4.el10 package includes **Endpoints → Export CSV** for matching
IP/MAC and likely switch/port, including IPv6 and uncertainty. Use dnf upgrade
from 67.3, then restart netconfig-web. Earlier source-only notes below are
historical; this feature is included in 67.4. The separate large-database startup
delay remains under investigation; wait for current initialization to finish
before upgrading. No manual SQL is required. Offline verification is not live
AlmaLinux installation/runtime qualification.

Windows delivery folder: `C:\Users\mattlai\Downloads\netconfig-20261103-67.4`.

## Export Endpoints — 2026-11-03 source update

In **Endpoints**, select **Export CSV** after setting the search/device filters.
It exports matching IP, MAC and likely switch/port with VLAN, result/confidence
and separate candidate/transit/outdated observations. One row per IPv4/IPv6;
MAC-only observations remain. No unique location is guessed for ambiguous data.
Export is available to signed-in viewers and uses stored evidence, with no poll.
This feature follows the 67.3 RPM delivered earlier today and needs later packaging.

## NetFlow history — 2026-10-22

**Settings → NetFlow → Save flow history for 24 hours** reuses the History
PostgreSQL connection/password from Database settings. It has a separate table
and fixed 24-hour retention, independent of SNMP interface-history settings.
Restart after changing NetFlow settings. New received records become available
in Traffic (up to 24-hour selection) and device Traffic, including after a
restart. The interface-history connection test is not a NetFlow write test;
check NetFlow status for pending/saved records and errors.

The writer queue is volatile; long DB outages/hard shutdown can lose records.
Memory fallback and incomplete query results are labelled. One analysis reads
at most 200,000 saved records plus pending rows; shorten the period or select
one exporter when warned. No earlier discarded traffic can be restored.

## Operator-facing wording refresh — 2026-10-17

The console remains in English. Labels now describe what you can do:

- **Incident Workflow**: investigate an incident, review a change, request
  approval and check the results.
- **Path & Change Planning**: review collected network information and plan
  a change; planning alone does not change devices.
- **Device Models**: manage the device definitions used by change workflows.
- **NetConfig Service Status**: view service information and create support
  bundles if your account has permission.
- Monitoring settings explain repeat-event filtering, collection delays,
  alert suppression and retries without internal development terminology.

Existing bookmarks and saved settings continue to work. Network terms such as
SNMP, VRF and TLS, and raw technical details used for troubleshooting, are kept.
Approval, permissions, signature trust and data-retention warnings remain explicit.

Validation: **119 PASS** (including **18 new console-copy page checks**); legacy
selftest **ALL PASS**; **14 changed/new Python files compile**; **10 runtime
modules retain identical non-text AST and machine-facing fields**. Ruff adds
**0 new findings**; 10 existing findings remain. Three qualification/platform
cases were deliberately deselected, not counted as PASS. No Git operations,
RPM build/install, browser visual acceptance or LIVE_RC execution were performed.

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

## Current device and SNMP operator behavior — 2026-10-13

- `/snmp` shows loaded Vendor Profiles and validation errors. Operators with `manage_devices` can upload/validate JSON profiles, reload the registry and remove runtime-installed profiles. Built-in profiles are read-only; mutations require CSRF protection.
- Device SNMP telemetry uses persisted canonical Sensors; raw vendor OIDs remain under Advanced. Opening the view does not itself launch an extra vendor walk.
- Application-only entries hide Platform/SSH/SNMP management fields and management panels, including Current raw, Current configuration, SNMP facts and Config backups. Saving discards stale management values and stores `generic`; System and Network types retain management controls, and mixed types retain the applicable panels.
- Device NetFlow diagnostics explain exporter-IP mismatch (and link to `/traffic`), datagrams without decoded records (v9 template/IPFIX limitation), or nothing received. Global `/traffic` aggregates across exporters. IPFIX/v10 is not decoded.
- Managed console sessions expire after 30 minutes idle or 12 hours absolute; account/auth/role state is revalidated.

Browser/operator acceptance for the newly frozen candidate remains a required LIVE_RC gate. Source inspection in this documentation pass is not browser acceptance evidence.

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
## Recorded UX direction — baselines, MIB sensor summaries, and collection

Future user-facing wording should describe `Configuration Baselines` as **Configuration Baselines / Templates & Drift**. The intent is to make clear that a baseline can act as a reusable configuration template and that the system can compare observed/current state against that baseline for drift before any remediation is considered.

Keep Structured Changes, Campaigns, Automation Requests, Device Collection/Protocols, and the MIB Library available for now. The existing approval capability also remains, but this documentation decision does **not** expand approval orchestration.

For MIB/SNMP data, normal operator views should emphasize feature-oriented sensor cards and health indicators derived from existing collected evidence—for example `Loop Protection: enabled ports / loop detected / last event`—rather than presenting raw OID rows as the primary experience. Raw MIB/OID detail remains in Advanced/troubleshooting views. UI visualization should reuse DB/cache evidence by default and must not create higher-frequency polling or broader device walks merely to draw cards or status lights.


> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

This guide documents **every page and every control** in the console: what each
button, field, and option does, and what value it expects. Controls you can't see
are hidden because your role doesn't grant them (see **Users & roles**) or because
a prerequisite isn't met (e.g. monitor sections appear only for the matching device
type). Where a control's label is terse, the "what it does" description below is the
authoritative meaning.

The console renders `WEBGUI.md` (this file) on the **Help** page, so it always
matches the installed version.

---

## Navigation

The top nav exposes: **Devices**, **Groups**, **Automation**, **Change Requests**,
**Compliance**, **Alerts**, **SNMP**, **MIB**, plus (for admins) **Vault**,
**Users**, **Settings**, and always **Audit**, **Run Log**, **Help**. The top-right
shows the vault lock state, your username, your role, and **Sign out**.

---

## 1. Sign in / Sign out

- **Username / Password** → your NetConfig account (PBKDF2-hashed; not a device
  credential). **Sign in** starts a session cookie.
- **Sign out** (top-right) ends the session. It does **not** lock the vault.

## 2. Unlock the vault

The vault holds device credentials and secrets (SMTP password, O365 client secret),
encrypted with PBKDF2 + ChaCha20-Poly1305. It is **locked** after every restart.

- **Create vault** (first run only) → **Master password**: sets the master. It is
  never stored and cannot be recovered — lose it and the secrets are unreadable.
- **Unlock** → **Vault master password**: decrypts secrets for this run. Collection,
  runs, SNMP polling, and alert email all need the vault unlocked.
- To auto-unlock on start, set `NETCONFIG_MASTER` in `/etc/default/netconfig`
  (less secure — the master then lives in a file).

---

## 3. Devices (dashboard)

Lists inventory: **Name**, **Host:port**, **Type** (badges), **Platform**,
enabled/disabled. Click a name to open the device.

- **+ Add device** → opens the device form (below).
- **Collect all enabled** → SSHes to every enabled device and archives its config
  now (see Collect).

### Device form (Add / Edit)

- **Name** → unique inventory key (read-only when editing).
- **Host / IP** → address NetConfig connects to.
- **SSH port** → TCP port for SSH (default 22).
- **Device type** → **checkboxes, pick one or more**: **System**, **Network**,
  **Application**. Type controls which monitor sections appear and which compliance
  and collection logic applies. A box running an app can be both System **and**
  Application.
- **Platform** → CLI driver (cisco_ios, nxos, eos, junos, comware, mikrotik,
  generic…). Determines the commands used to fetch config.
- **Tags** → comma-separated labels for targeting bulk jobs/change requests.
- **SSH vault secret** → name of a Vault secret holding the SSH username/password/
  key for this device. This is a **reference to a Vault entry, not the password
  itself**. Leave the inline fields blank if you use this.
- **Enable vault secret (optional)** → Vault secret holding the enable password.
- Inline credential fields (under "Advanced / manual entry"): **SSH username**,
  **SSH password**, **SSH private key path**, **Enable password** — use these to set
  credentials directly on the device instead of via a Vault secret.
- **SNMP version** → none / v2c / v3. Enables the SNMP facts, interface stats, and
  (for Network devices) ARP/MAC collection.
- **SNMPv3 username** → the SNMP USM user (often differs from the SSH login).
- **SNMP vault secret** → Vault entry holding SNMP community (v2c) or v3 auth/priv
  material.
- **SNMP port** → default 161.

Monitor sections (appear by device type):

- **TCP / UDP ports** (System) — **Ports to monitor**: list like
  `tcp/22, tcp/443, udp/53` (bare numbers default to TCP). Checked live on the
  device page and by the background poller.
- **REST API / HTTPS** (Application) — **Endpoints to monitor**: one URL per line,
  optional expected status code, e.g. `https://host/api/health 200`. HTTPS URLs are
  also checked for certificate validity and days-to-expiry.
- **NetFlow** (Network) — enables matching received NetFlow records to this device by
  source IP (collector is enabled in Settings).

Other device-form controls:

- **Notes** → free text.
- **Enabled** → include in "Collect all", bulk jobs, and background polling.
- **Save changes / Add device** → writes the inventory entry.
- **Danger zone → Delete device** → removes the inventory entry. Archived configs on
  disk are **kept**.

### Device page sections

- **Collect now** → SSH in and archive the current config immediately. A new version
  is saved **only if it differs** from the last; the difference is shown under
  **Changes in last backup** (green added / red removed).
- **Run command** (operator+) → run one read-only command and show output. Audited.
- **Baselines & drift**:
  - **Set current as baseline** → saves **this device's most recently collected
    configuration** as its **drift baseline** — the known-good reference that future
    collections are compared against. (It does not fetch a new config; collect first
    if you want the latest.)
  - **Clear baseline** → removes the baseline, disabling drift detection for the
    device.
  - **Drift from baseline** → shows how the current config differs from the baseline;
    **Submit remediation request** opens a change request to push it back.
- **Compare versions** → pick **Older** and **Newer** archived snapshots, **Diff**
  shows a line-by-line colour diff.
- **Config backups** → every archived version with its SHA-256; open any one.
- **SNMP facts** → sysName, sysDescr, **Model (sysObjectID)** (always resolved
  through the MIB automap — a full vendor name if the MIB is loaded, otherwise a
  partial name with a hint, or the raw OID), uptime, location, last polled.
- **Interfaces** / **Live interface throughput** → per-interface status/speed/
  counters and a live in/out bps graph. **+ Add interface** adds another interface to
  the graph.
- **MAC address → port** (Network devices, **last section**) → the switch's layer-2
  forwarding table: which **MAC** is learned on which **port** (interface name),
  cross-referenced with the **IP** from the ARP table. Collected automatically on
  SNMP poll; empty on non-switches (no bridge forwarding table).

---

## 4. Groups

Named sets of devices for bulk targeting.

- **Group name**, **Members** (multi-select), **Save group** → create/update.
- **delete** → remove the group (devices are untouched).

## 5. Automation

- **Run now (ad-hoc)** (approver/admin) → **Target type** (device / group / tag /
  all), **Target value**, **Mode** (command = read-only, config = push), **Commands**
  → runs concurrently and shows per-device results. Config mode pushes immediately —
  the reviewed path is Change Requests.
- **Script library** → **Save a script** (**Name**, **Description**, **Commands**)
  for reuse; saved scripts are listed with **delete**.

## 6. Change Requests (approval workflow)

- **New change request** → **Title**, **Target type/value**, **Commands**,
  **Submit for approval**. Creates a `CR#` in "submitted" state.
- On a request: **Approve** / **Reject** (approver/admin), then **Execute now** to
  push to the targets. Every state change (requested / approved / executed / devices
  affected) is audited.

## 7. Compliance

- **Standard** → ISO 27001 / PCI-DSS (or all).
- **Run compliance audit** → evaluates each device by type: Network = config-policy
  checks (telnet disabled, banner, password encryption); System = live port posture
  (telnet/ftp/smb/rdp not exposed, ssh reachable); Application = TLS valid, cert not
  expiring < 30 days, TLS 1.2+, HTTPS-only, endpoints healthy. Report shows pass/fail
  per check with remediation text.

## 8. Alerts

- **Firing alerts** → currently breaching rules (severity, device, detail, age).
- **New alert rule** → build a rule from **what you can monitor**:
  - **Name** — label for the rule.
  - **Device** — a specific device or **all devices**.
  - **Monitor** — the metric: **Port state** (system), **HTTP status**,
    **Response time ms**, **TLS days to expiry**, **TLS certificate valid**
    (application).
  - **Condition** — operator; the choices auto-adjust to the metric
    (`is`/`is_not` for states; `== != > < >= <=` for HTTP status; `> <` for response
    time; `< <=` for TLS expiry).
  - **Threshold** — the value to compare against (e.g. `closed`, `200`, `14`).
  - **Target** — the specific port/URL, or blank for any target of that kind.
  - **Severity** — high / medium / low.
  - **Create rule** — saves it. The background poller opens an alert when a rule
    starts breaching (and emails it if SMTP is on), and resolves it on recovery.
- **Alert rules** list → each rule with **delete**. **Recently resolved** shows the
  last cleared alerts.

## 9. SNMP

Fleet SNMP view: every SNMP-enabled device with reachability, model, uptime,
interface count, and last-polled.

- **Poll** (one device) / **Poll all** → refresh SNMP facts + interface stats now.
  For Network devices this also collects the ARP and MAC tables.
- Background polling is enabled by **SNMP background poll interval** in Settings.

## 10. MIB

- **Upload MIB** → upload one or more `.mib`/`.txt` MIB files. On upload they are
  compiled into the **global automap index** (OID ↔ name).
- **Automap index** → shows how many OIDs/named objects are indexed and a
  **look-up box**: paste a numeric OID to get its name, or a name to get its OID.
  This index resolves names automatically across SNMP views — there is **no
  per-device MIB selection**.
- **MIB library** → uploaded files with **delete** (deleting rebuilds the index).

## 11. Vault (admin)

- **Stored secrets** → names and which fields are set (values are never shown).
  **edit** / **delete** per secret.
- **New / edit secret** → **Secret name**, then **SSH** (Username, Password, Enable
  password, Private key path, Key passphrase) and **SNMP** (v2c community, SNMP port,
  v3 auth proto/pass, v3 priv proto/pass, SNMPv3 username). On edit, blank fields
  keep their current value — you can rotate one field without re-entering the rest.

## 12. Users & roles (admin)

- **Add user** → **Username**, **Full name**, **Password**, **Role**, **Create
  user**. Roles are cumulative:
  - **viewer** — read-only.
  - **operator** — + collect, run read-only commands, submit change requests, manage
    scripts.
  - **approver** — + approve/execute changes, ad-hoc runs, unlock vault.
  - **admin** — + manage users and settings, alert rules, SMTP/O365 config.

## 13. Settings (admin)

Stored in `settings.json` in the data directory. Bind/port and collector changes
take effect on next console restart.

- **Console bind address / port** → where the console listens (127.0.0.1 recommended;
  front with the WAF for TLS).
- **Config versions to keep**, **SSH connect/command timeouts**, **Bulk concurrent
  workers**, **Host key policy** (accept-new / yes / no), **Session recording** +
  **scrub secrets**.
- **SNMP**: default port, **SNMP background poll interval (s)** (0 = off; e.g. 15
  enables live graphs), **Live-graph history window (s)**.
- **NetFlow collector**: enable, UDP port, recent flows kept per device.
- **Monitoring & alerts**: **Monitor poll interval (s)** (0 = off; runs port/HTTP/TLS
  checks in the background, records history, evaluates alert rules), **Monitor history
  retention (days)**.
- **SMTP (alert email)**: **Send alert email** (enable), **SMTP host/port**,
  **STARTTLS**, **From**, **To** (comma-separated), **SMTP username**, **SMTP
  password** (kept in the vault, never in settings.json). **Send test email** sends a
  test now.
- **Microsoft 365 OAuth (Entra ID)** → alternative to a password: **Use O365 OAuth
  for email** authenticates to `smtp.office365.com` with an OAuth token (XOAUTH2)
  using tenant/client ID and **Client secret** (secret held in the vault).
  **Test O365 sign-in** validates the token flow.
- **Save settings** → writes `settings.json`.

## 14. Audit & Run Log

- **Audit** → every action (who / what / target / when): logins, device changes,
  collects, runs, approvals, alert firing/resolution, settings changes.
- **Run Log** → history of collection/automation jobs and their per-device results.

---

## Automatic weekly backups

A systemd timer (`netconfig-backup.timer`, Sundays 02:00) exports a backup and keeps
the last few. Requires `NETCONFIG_MASTER` set so the unattended run can read the vault.

## Troubleshooting

- **"Vault locked"** → Unlock in the console, or set `NETCONFIG_MASTER`. The vault
  re-locks on every restart.
- **A monitor/section is missing** → it's gated by device type (System→ports,
  Application→REST/HTTPS, Network→NetFlow + MAC/ARP) or by your role.
- **sysObjectID shows a partial name** → upload that vendor's MIB on the MIB page to
  fully resolve it.
- **No MAC/ARP data** → the device needs SNMP configured and must be a switch
  (routers/hosts have no bridge forwarding table).
- **500 / blank after upgrade** → restart the service and re-unlock the vault; check
  for a `/etc/default/netconfig.rpmnew` after big upgrades.

---

## Console hardening additions

The console now exposes `/healthz`, `/readyz`, and Prometheus-text `/metrics`, emits structured JSON access/authentication events, throttles repeated failed logins by peer IP + username, and sends additional browser security headers. PH-1 enforces per-response nonce-based script/style CSP, denies script/style attributes, and removes legacy inline event handlers.

Optional built-in TLS is available without a new runtime dependency:

```bash
netconfig web --bind 0.0.0.0 --port 8778 \
  --tls-cert /etc/netconfig/tls/server.crt \
  --tls-key /etc/netconfig/tls/server.key
```

Managed Console sessions enforce a 30-minute idle expiry and 12-hour absolute expiry, with authoritative user disable/delete/password/role revalidation on every request (implemented in R64).

## Topology, event-driven collection, and API

- **Topology** shows persisted LLDP/CDP neighbour edges. Managed neighbours are matched against inventory name/IP and collected SNMP sysName; unmatched neighbours are explicitly flagged **UNMANAGED**. Operators can run **Discover now** to refresh the fleet.
- **Settings → Monitoring** enables the bounded syslog receiver (default udp/5514), queue size, debounce window, and scheduled compliance/drift digest interval. A syslog config-change event from a known device triggers an immediate debounced collect.
- API tokens can be created/listed/revoked by admin in **Settings → Integrations** or from the host CLI: `netconfig api-token create NAME --role viewer --scope inventory:read --scope topology:read`. Save the printed token immediately; only its hash is retained. Send it as `Authorization: Bearer <token>` to `/api/v1/inventory`, `/api/v1/topology`, `/api/v1/drift`, `/api/v1/compliance/latest`, `/api/v1/digest/latest`, or `/api/v1/audit` when the corresponding scope is granted.


---

Historical NI-1 documentation snapshot: `netconfig_network_intelligence_ni1_markdown_refresh_FULL_source_baseline_2026-09-11.zip`. That Q-1 FULL source artifact is historical; the current working-tree applicability is declared in the canonical header.


## NI-4 Ops Alerts page

`/alerts` is the canonical unified alert surface. **Reports** contains operational report schedules and **Maintenance** contains maintenance windows. Legacy `/op-alerts` is a compatibility redirect; it is not a second operator console. Viewer is read-only; operator/approver/admin can acknowledge/resolve alerts, manage maintenance windows, and create/run/enable/disable report schedules with CSRF protection.

### Platform Hardening PH-1

The built-in console now uses strict nonce-authorized script/style blocks, rejects inline HTML event/style attributes after render normalization, and separates API routing (`web_api.py`) from presentation helpers (`web_ui.py`). Existing routes, RBAC, CSRF and session behavior are unchanged.

## PH-2 Database settings

**Settings → Database** now selects the core backend (`SQLite — single node` or `PostgreSQL — distributed capable`) and shows the shared PostgreSQL host/port/database/user/SSL fields. Changing the core backend takes effect only after restart. The web password field remains for the optional long-term interface-history store; the core PostgreSQL startup password must come from the protected service credential/file described in `INSTALL.md` because the core DB opens before the NetConfig vault.


## Structured Protocols

The **Protocols** page shows each inventory device's active southbound profile. Viewer accounts can inspect profiles only. Operator/Approver/Admin accounts can set `cli_ssh`, `netconf`, `restconf`, or `gnmi`, configure the protocol port, optionally choose a different vault secret label, set the validated RESTCONF/gNMI read path and CA file, and explicitly enable CLI fallback. **Collect** triggers one configuration collection through the selected profile. The page exposes no generic configuration-write RPC/method/body surface; the internal approval-gated RESTCONF replace primitive is not directly exposed by this Web form.

## NI-6.4 Failure Risk UI boundary

NI-6.4 adds no new Web route or operator action in this delivery. Failure-risk results are an internal evidence/insight foundation only. UI surfacing is deferred; when added, it must remain read/decision oriented and must not create a direct remediation or configuration execution path.

## R67.2 Database settings split

Settings → Database separates **Core Database** from the optional **Interface History Store**. Core PostgreSQL Save is fail-closed on credential/driver/connectivity/schema preflight. History uses dedicated `if_history_pg_*` fields and its vault-backed password. Core and History test actions are distinct; `/db-test` remains a compatibility alias for the History test.
## Network evidence corrective — 2026-11-01

Inventory → Routing topology exposes learned routes, collection status and old-data
warnings. Collect config + routes is an explicit authorized CLI configuration
collection and also saves its snapshot. SNMP Poll does not update these routes.
Structured collection profiles are not silently bypassed; no GET performs collection.

MAC / Endpoints now label learned locations as candidates or transit evidence, not
proven physical directness. FDB candidates do not auto-resolve endpoint-IP plans.
SNMP Vendor profile telemetry shows readable measurements, units, thresholds and
latest-50 history. Numeric values outside valid ranges and CPU/memory profiles
without policy are Unknown. FortiGate defaults: CPU warning/critical 80/95%, memory
80/90%; these are adjustable product policies. Re-poll after a profile update.
A MIB alone does not supply complete semantic health monitoring for every vendor.

