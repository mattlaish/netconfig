# NetConfig

## 完整功能範圍與進度

[完整功能清單](PRODUCT_CAPABILITIES.md) 收錄原始全部 1–10，以及網路、
流量、設定管理、資產及可靠性：共 15 組、160 個可驗收項目。
每項明確區分已有、部分及待開發；新增選配模組預設關閉。
這是開發與驗收範圍，不代表這些功能已全部交付。

## Optional setup, site checks and scheduler HA — 2026-12-04 source

Settings → Features now offers default-off setup templates, site service checks
and high-availability participation. Templates preview new devices before adding
them. Site agents check TCP/UDP and HTTP/TLS with bounded offline storage.
HA uses PostgreSQL scheduler ownership and verified shared storage; database
failover and HTTPS load balancing remain external.
See [OPTIONAL_FEATURES.md](OPTIONAL_FEATURES.md) for setup and limits.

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

## Monitoring history — 2026-12-01 source update

Monitoring retains **7 days of detailed samples**, then **one daily summary per
measurement through day 30** (UTC+8 calendar days, today included). Summaries
preserve averages, minimums, maximums and actual sample/state counts. Missing
observations are never treated as healthy.

Open a Device's **Daily history · days 8–30**, SNMP daily monitoring, or
Traffic → **Daily history** for daily exporter totals. Connection detail is
available only within the detailed retention window.

The per-SNMP-poll write-amplification bug is repaired. These changes are
source-only: existing RPM downloads are unchanged. A large existing SQLite
file needs a verified offline rebuild to reclaim filesystem space; see
packaging/README.md. Inventory, users, Vault, config archives and audit evidence
are excluded from automatic monitoring expiry.

## Operator workflow — 2026-11-24 source update

- On **Devices**, search and filter saved status, then select devices for
  **Check selected**, **Add tags**, **Enable selected** or **Disable selected**.
  Review the selected names before applying a batch action.
- Open **Collection → Collection tasks** to follow per-device progress, return
  to a task after leaving the page, and retry failed or interrupted work.
- In a Device page, search or switch devices while retaining the current tab.
  The toolbar keeps **Check now**, collection, editing and copying within reach.
- When editing, choose **Save and return**, **Save and continue editing** or
  **Save and check now**. **Copy device settings** starts with a new name,
  address and credential selection.
- **Settings → NetFlow** connects receiving, saving status, History connection
  settings and **Test saved History + NetFlow**. Settings that need a restart
  stay visibly pending. Service-start overrides are shown separately.
- **Traffic** shows the last successful refresh, pauses for unapplied filters
  and provides explicit pause/resume and refresh-failure feedback.

Devices auto-refresh reads saved results. Device polling happens through the
configured schedules or an explicit check. This source update awaits packaging
and live deployment qualification.


## Confirmed configured static routes RPM — 2026-11-11

Normal configuration collection now compares configured IPv4 static routes
with the active route table. A matching VRF, destination and next hop is stored
as `CONFIGURED_STATIC / CONFIRMED`; OSPF/BGP and other learned routes remain
`DYNAMIC_LEARNED / OBSERVED_CURRENT`, while a static route seen only in the
route table is `OBSERVED_STATIC`. Layer 3 topology, its REST API and the Web
evidence table expose route source separately from next-hop device resolution.
This change is packaged as `2.0.0-67.13.el10` so an installed 67.12 system
can use `dnf upgrade`. Existing state is preserved.

The unsigned offline-helper RPM is
`dist/netconfig-2.0.0-67.13.el10.noarch.rpm`; SHA-256
`2badc97c4d44743fd3894effb30d6f1f1f75ec230c4ca352dff9d922dbe92f7c`.
Live AlmaLinux DNF/systemd/SELinux and representative-device qualification
remain deferred.

## Post-67.12 same-subnet gateway resolution — 2026-11-11 source update

Layer 3 next-hop resolution now falls back safely when fresh peer-interface
evidence is missing. A gateway becomes a managed `NEXT_HOP` only when it uniquely
matches another Network device's Host/IP and fresh connected-route/interface
evidence proves that the gateway is on-link from the source device in the same
VRF. The edge is marked `INVENTORY_HOST_ON_LINK` with medium confidence. Duplicate
Host/IP, off-link and cross-VRF cases remain ambiguous or unresolved. The L3 API
and Web evidence table expose the resolution source and confidence. This source
change is newer than the 67.12 RPM and is not included in that artifact.

## Shared-subnet next-hop display corrective RPM — 2026-11-11

Version `2.0.0-67.12.el10` adds **Show next-hop lines on shared subnets** to
Layer 3 and Combined topology. Operators can retain the connected-subnet diagram
and additionally show the purple directional route line with gateway IP and
outgoing interface. The option is off by default and existing state is preserved.

## Operator UI and layered topology corrective RPM — 2026-11-10

The current source streamlines four everyday workflows. Traffic now offers
Now, 5-minute, 1-hour and 24-hour summaries for Sources, Destinations, Services
and Connections; raw flow rows appear only as a separate tab after an IP/service
filter is entered. Device administrators can re-enter the Vault master password
to reveal only that device's referenced saved credential values for one response.
Alerts, Incidents and the Changes workspace are independently optional in
Settings and default hidden; Compliance is a separate always-visible group.
Compliance now opens as one summary widget per device and reveals full controls
only after selecting a device. Device Overview monitoring trends auto-update
from newly saved values without polling the device. These changes and the
layered topology rework are packaged as `2.0.0-67.11.el10`, which upgrades
67.10 while preserving existing state.

## Layered topology diagram rework — 2026-11-09

The current Windows source after 67.10 separates confirmed LLDP/CDP physical
links from FDB/MAC forwarding reachability and replaces the circular canvas with
a deterministic layered network diagram. Reciprocal observations no longer draw
duplicate lines. Physical links show both ports; Layer 3 distinguishes connected
subnets from resolved next-hop paths; Combined preserves those layers and keeps
FDB as an optional dotted overlay. Separate v2 layout keys discard stale v1
browser coordinates. This change is included in the 67.11 corrective RPM.

## Evidence-first topology corrective RPM — 2026-11-06

Version 2.0.0-67.10.el10 upgrades 67.9 and makes the topology canvas suitable for an
operator-maintained network diagram. **Physical** defaults to confirmed managed
LLDP/CDP adjacency. Learned FDB/MAC paths remain stored and available through the
API/evidence drill-down, but are drawn only after choosing **Show inferred FDB
paths** and are explicitly described as reachability rather than a direct cable.
Devices without visible evidence are hidden by default and can be restored with
**Show unconnected inventory**. Layer 3 applies the same evidence-first inventory
filter; Combined keeps FDB paths opt-in. No page view performs device I/O, and
the Web footer shows the complete installed package version.

## SNMP monitoring trends corrective RPM — 2026-11-06

Version 2.0.0-67.9.el10 groups persisted vendor SNMP measurements into
multi-series trend charts. Device Overview now shows available Network VPN/CPU/
memory trends or System CPU/memory/disk/temperature trends without polling the
device. Empty categories are omitted, Application-only isolation is preserved,
and detailed rows/history remain available under advanced disclosure. Existing
state and all 67.8 fixes are retained across upgrade.

## Enable credential precedence corrective RPM — 2026-11-05

Version 2.0.0-67.8.el10 fixes Cisco collection when a Web-managed vault record
contains distinct SSH and Enable passwords. NetConfig now sends the explicit
Enable password instead of replacing it with the SSH login password. Existing
saved credentials do not need to be re-entered. Release 67.7 legacy SSH/SHA-1
compatibility and normal-device OpenSSH isolation remain.

## Legacy RSA SHA-1 verification corrective RPM — 2026-11-05

Version 2.0.0-67.7.el10 corrects older-device SSH connections that reached the
Paramiko compatibility backend but were rejected by AlmaLinux with `sha1 is not
supported by this backend for RSA signing`. The fallback is limited to devices
with **Older-device SSH compatibility** enabled and strictly verifies the legacy
`ssh-rsa` host signature before the existing managed known_hosts check and
authentication. It does not change the host crypto policy; normal devices remain
on system OpenSSH. Existing state and prior fixes are preserved.

## RSA 512+ SSH compatibility RPM — 2026-11-04

Version 2.0.0-67.6.el10 changes the per-device **Older-device SSH
compatibility** option to an isolated Paramiko 3.5 SSHv2 backend. It covers the
legacy KEX, cipher and MAC families needed by older appliances and accepts RSA
host keys from 512 bits upward. The live host key is checked or pinned before
any password/private-key authentication. Devices without this option continue
to use system OpenSSH. The RPM requires `python3-paramiko >= 3.5` and `< 5`,
available for AlmaLinux 10 through EPEL. Existing state and prior SNMPv3,
Endpoint CSV, history/evidence/workflow fixes remain. Loopback RSA 512/1024/2048
tests pass; live Cisco/AlmaLinux upgrade qualification remains deferred.

Windows delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.6

## Older-device SSH compatibility — 2026-11-04 historical 67.5 note

SSH version 2 devices remain supported. If an older switch reports incompatible
SSH key exchange, open Edit device and enable **Older-device SSH compatibility**
(called **legacy algorithms** in delivered 67.4), then save/test that device.
The first 67.5 repair filtered the algorithms passed to local OpenSSH. Release
67.6 supersedes that implementation for opted-in devices because OpenSSH cannot
lower its RSA host-key minimum below 1024 bits. Other devices keep OpenSSH.

## SNMPv3 credential feedback — 2026-11-04 historical 67.5 note

Missing SNMPv3 usernames/passwords now produce a clear field error. Test connection
uses manual edits and keeps saved device passwords when their fields are blank;
saved-secret mode uses the selected secret. Password spaces are preserved. For
the currently installed 67.4 package, save corrected SNMP credentials before Poll
now. This correction was packaged in 67.5 and remains in 67.6.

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

Endpoints now has **Export CSV** for the current search/device filter. The file
contains IP, MAC, likely switch/port, VLAN and the result/confidence, with separate
candidate, transit and outdated observations. Each IP gets a row; MAC-only results
remain. An uncertain location stays uncertain. This source update is not included
in the earlier 67.3 RPM already delivered today; it needs a later package build.

## Corrective RPM — 2026-11-03

The 2.0.0-67.3.el10 RPM now includes the November 2 Sign-in fix,
November 1 network evidence/vendor measurements and October workflow repairs.
Windows delivery folder: `C:\Users\mattlai\Downloads\netconfig-20261103`.
Use the RPM and adjacent checksums from that folder; the older project-root RPM
does not include these repairs. Use `dnf upgrade` to update an existing
installation, including 67.2, then restart netconfig-web. No manual SQL is required. First startup
may need extra time for index creation. This unsigned offline-verified package
still needs real AlmaLinux installation and runtime verification.

## Sign-in responsiveness — 2026-11-02 source update

Sensor history cleanup now uses small batches and a separate SQLite connection
so it can run without occupying the connection lock needed by Sign in. A busy
cleanup waits for a later retry; newly saved monitoring history is retained.
Time indexes are added automatically at startup; a large existing database may
take extra time on its first updated startup. No manual SQL is needed. Sensor
retention stays 30 days for observations and 180 days for status changes; physical
deletion may lag during backlog or inactivity. NetFlow retention is unchanged.

Local regression includes HTTP Sign in while cleanup SQL is paused. The existing
RPM does not contain this source fix; installation and real-host timing remain
unverified. Version stays 2.0.0-67.2.

## Clearer network evidence and MIB health — 2026-11-01 source update

- MAC locations distinguish known transit paths from candidates. A unique learned
  port does not prove a directly attached host; candidate locations no longer
  authorize automatic endpoint-IP path selection. Choose managed devices explicitly.
- Open **Inventory → Routing topology** for learned Layer 3 routes, collection
  errors and outdated-data explanations. **Collect config + routes** uses the
  configured CLI credentials and saves a configuration snapshot too. SNMP Poll
  does not refresh these routes; opening the graph performs no device collection.
- SNMP vendor measurements show units, health rules and saved history. Bundled
  FortiGate CPU policy warns at 80%, critical at 95%; memory warns at 80%, critical
  at 90%. These are adjustable product defaults. Invalid values or missing CPU/
  memory health rules are Unknown, not healthy. Re-poll to apply updated rules.
- A MIB alone does not define complete monitoring. Unmatched devices explain the
  missing profile rather than implying all raw OIDs have meaningful health rules.

This is source work, not a new RPM or live AlmaLinux/device qualification.

## Safer everyday workflows — 2026-10-24 source update

- Editing credentials for one device now creates separate credentials rather
  than changing a shared login. Blank password fields keep that device's
  previous passwords. Editing a shared secret in Vault still changes it for
  every device using it.
- Device changes are checked before renaming or saving credentials. Errors
  return to the form with safe fields retained; secret fields must be re-entered.
- Settings reject invalid numbers and ranges. New email/OAuth/History secrets
  require an unlocked vault; failed saves no longer report success.
- Collect and Poll SNMP return to the same device and the relevant tab, with
  a result message. Unlocking the vault can return to the previous task.
- Traffic's exporter selector lists all known senders, independently of its
  top-12 ranking, including saved 24-hour senders after a restart.
- Incident Workflow shows the next step, current status, devices to change and
  readable setting/value summaries. Technical records are under Advanced
  details. Approvals, safety checks and administrator recovery remain required.

Source validation: 204 related tests passed; legacy selftest ALL PASS. Browser
checks used isolated fake data in light/dark themes, including unlock/return.
This is not live device, PostgreSQL or AlmaLinux upgrade qualification. Version
remains `2.0.0-67.2`; the existing RPM does not include this source update.

## Flow history — 2026-10-22 source update

NetFlow can now save received flow records to PostgreSQL for a rolling 24 hours.
In **Settings → NetFlow**, enable **Save flow history for 24 hours** (default on)
and restart NetConfig after changing collector settings. It uses the existing
History PostgreSQL connection/password in **Settings → Database**, separately
from interface-rate history. The Traffic page and each device's Traffic view
read saved history, including after a restart. Collection starts with newly
received records; previously discarded traffic cannot be recovered.

Database failures, unsaved/dropped records and incomplete query results are
shown explicitly. A single analysis is capped at 200,000 saved records; use a
shorter period or one exporter if warned. The database still retains older
records within 24 hours. Source/local validation does not establish production
qualification. The previously delivered RPM does **not** contain this update.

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

Release identity stays `2.0.0-67.2`, state `IMPLEMENTED_TESTING_DEFERRED`. The
current source bytes changed: earlier candidate hashes/manifests/SBOM do not
qualify this update. Regenerate them at the next user-approved candidate freeze
and run the required LIVE_RC gates; no new feature phase or release is declared.

## Development source location — 2026-10-16

The active Windows source root is `C:\Users\mattlai\Projects\netconfig`, not the
chat's shared launch folder under `Documents\ChatGPT\dev project`. Use this tree's
`AGENTS.md`, `AI_HANDOFF.md` and `patch.md`; historical RPM/ZIP and staging copies
must not replace it. [Workspace reconciliation](WORKSPACE_AUDIT_2026-10-16.md)
records the verified timeline and recovery evidence. Windows local testing uses
`tools/run_windows_source_tests.py`; see [TESTING.md](TESTING.md).

## Web UI control coverage corrective — 2026-10-16

The R67.2-based working tree now closes five console coverage gaps. Status remains `IMPLEMENTED_TESTING_DEFERRED`; package identity remains `2.0.0-67.2` pending the user's release decision.

- **Users:** admins can enable, disable and delete accounts from `/users`. Console changes protect the current account and the last enabled admin; SQLite transactions and a PostgreSQL transaction advisory lock serialize access changes. Existing managed sessions reject deleted/disabled accounts on their next request. Password-reset inputs are masked.
- **Device Collection:** approvers/admins can remove a saved protocol profile; inventory and vault secrets are retained and default collection is restored. Operators and above can explicitly run Capabilities, Read state and bounded gNMI Subscribe once. Collection now checks the existing `collect` capability. Page loads do not initiate protocol I/O.
- **Diagnostics:** admins can create full or per-device captures, request a signature, verify archive signature/trust, view effective signing status and clean up older managed bundles with a minimum keep count of one. Signature validity and trusted-signer status are displayed separately. Device captures create their missing security subdirectory; cleanup uses file modification time across full/device archive prefixes.
- **Settings → Evidence signing:** admin-only policy controls for `evidence_signing_required` and `evidence_trusted_fingerprints`; validated/normalized SHA-256 pins are saved only after all inputs pass. Environment policy overrides remain visible and environment-added pins are not copied into settings. Private keys remain outside the Web UI.
- **Protocol Traces:** standalone `/traces` navigation, device/status filters, session detail and bounded event view. Operators and above can start/stop captures with TTL/event/byte budgets and optional Incident linkage. Viewers can read but cannot capture.

All new console POST routes use session authentication, existing role checks and CSRF protection. Network configuration writes remain behind the existing approval chain; no schema or public bearer-REST contract changes are introduced. `web_feature_controls.py` holds the additional controls and preserves the PH-1 `web.py` structural limits.

Validation on the Windows development host: **131 PASS** across **45 new HTTP/role/CSRF/access-lifecycle cases** and **86 related existing regressions**. Three pre-existing POSIX/qualification-runner cases were reproduced against the unmodified working folder and excluded from this compatible run; they require the appropriate runtime. Ten existing OpenSSL signing cases were skipped in the earlier expanded run because OpenSSL was not exposed to that runner. The Windows test harness supplies only a fail-closed `pty` import shim; any real POSIX SSH attempt raises rather than simulating success. This is source/local HTTP evidence, not live AlmaLinux, PostgreSQL concurrency, device interoperability, browser acceptance or cryptographic-signing qualification.

Generated manifests, SBOM and artifact hashes remain pending regeneration for the next frozen candidate. Earlier candidate fingerprints do not qualify these changed bytes. No new version, MC slice or production release is declared. Git remains user-managed.

Additional completed local checks: legacy selftest **ALL PASS** (including Application-only isolation and System-only regression), six changed runtime modules compile, and the existing canonical-state, compound-statement and PH-1 structure checks **3/3 PASS**. Selftest uses the same fail-closed Windows PTY import harness; this is not live SSH evidence.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2026-12-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.16 / Compact Devices and Combined Topology Corrective RPM** (`2.0.0-67.16`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.16 packages compact device cards, connected networks in Combined device details, always-visible resolved Combined next-hop lines and FortiGate VRF/static-route parser repairs. It preserves Release 67.15 seven-day detail / thirty UTC+8-calendar-day daily monitoring history and prior security, Traffic and workflow repairs. **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Current corrective scope and release work — 2026-10-13

Current source includes JSON SNMP Vendor Profiles, persisted vendor Sensor summaries, `/snmp` profile management (upload/validate/reload/remove with role and CSRF checks), indexed host lookups and bulk topology facts joins. Device NetFlow diagnostics distinguish exporter-IP mismatch, received datagrams without decoded records/templates, and no traffic. IPFIX/v10 decoding remains unsupported.

Application-only devices are endpoint monitors: saved platform is neutral `generic`; Current raw, Current configuration, SNMP facts and Config backups are omitted. System/Network types retain their management surfaces. Session expiry is already implemented by R64 (30 minutes idle, 12 hours absolute).

The next work is release identity selection, a newly frozen candidate and the twelve mandatory LIVE_RC gates, followed by R68 review. No feature slice is assigned. Detailed open qualification and unassigned future scope are maintained in `ROADMAP.md`; historical release/test counts below apply only to their recorded source version.

## Current baseline — R67.2 corrective RC

> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.

**Recorded 2026-09-29 vendor-profile source evidence:** **556 collected / 542 PASS / 14 SKIP / 0 FAIL** across 12 bounded groups; focused Vendor Profile framework coverage is **8 PASS / 0 FAIL**; `compileall`, actual launcher `py_compile`, packaging/tool/qualification shell syntax, release-metadata check, and legacy selftest are PASS. The 14 skips remain explicit live PostgreSQL/protocol-service prerequisites plus the expected source-archive Git-metadata prerequisite. These are local/source gates only and do not promote the working tree beyond `IMPLEMENTED_TESTING_DEFERRED`.

R67.2 supersedes R67.1 as the active corrective candidate after fresh-install and live-rescue findings. It restores fresh login, fixes additive migration/index ordering, fails closed before persisting a Core PostgreSQL switch, separates Core and Interface History PostgreSQL configuration, and adds a resumable fresh PostgreSQL Core bootstrap. See `R67_2_FRESH_DATABASE_BOOTSTRAP_HARDENING.md`.

Historical release sections below preserve implementation/evidence lineage; they are not current-state declarations.

## Release 59 — MC-11 Topology-Aware Change Planning

Release 59 closes the Monitoring & Correlation functional roadmap with a persisted, fail-closed planning layer. Operators can resolve source/destination devices or uniquely attached endpoints, evaluate forward and return NI-7 L3/VRF paths, combine MC-6 service/dependency context with ACL/firewall/NAT/PBR/routing-policy evidence, identify explicit configuration gaps and exact evidence-backed change points, inspect `Why here?`, run candidate-state what-if, and produce schema-bounded Structured Change proposals. Planning does **not** call device collection or execution paths; `what-if` never executes; every proposed change remains subject to the existing Structured Change validation/approval authority.

**Target release truth:** `2.0.0-59` / `mc11-topology-change-planning-1` / `IMPLEMENTED_TESTING_DEFERRED`. The final source/clean-extract/package evidence is recorded after the frozen artifact gate. No MC-12 is planned; the next mainline is Q2 Production Qualification Campaign.

**Release 59 source-tree qualification:** **372 passed / 8 skipped / 0 failed** across **380 collected tests**. MC-11 focused is **12/12 PASS**. Selected compatibility coverage across MC-3→MC-11 plus NI-7 and ImpactSimulator is **112/112 PASS**. The eight skips are three live PostgreSQL tests, one PostgreSQL backup/restore test, three protocol-service integration tests, and the expected archive Git-index executable-mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The dependency-free helper RPM rebuild is deterministic and independently verified; canonical AlmaLinux 10 `rpmbuild`/DNF/systemd/SELinux qualification is `BLOCKED_ENVIRONMENT` on the current Debian 13 runner (qualification script exit 20), not PASS. Final clean-extract and frozen-artifact evidence is recorded in `ARTIFACT_MANIFEST.json` and the external artifact-gate evidence.


## Release 58 — MC-10 Correlation Production Hardening & Qualification

Release 58 hardens the MC-7 correlation engine and MC-9 operations console without changing their authority boundary. Each correlation/replay execution now has durable `correlation_runs` telemetry with deterministic input/result fingerprints, replay lineage, latency, truncation and late/out-of-order/future-clock-skew evidence. Abandoned `RUNNING` executions are recovered as `INTERRUPTED / ProcessRestart`; same-incident execution is serialized locally and the PostgreSQL path additionally uses a bounded advisory lock. Read-only replay preview is bounded to seven days and never mutates active hypotheses. Runtime retention prunes only completed run metadata, never incident evidence or hypotheses.

The self-monitoring surface reports correlation throughput/state, p50/p95/max latency, queue/inflight depth, truncation/skew counters, incident/alert/sensor/external-event rates, duplicate/reject counters and connector lag. `netconfig qualify --correlation` and the qualification API expose local checks plus explicit deferred live gates; they cannot self-promote the release. Hard bounds include 500 correlation facts, 2,000 timeline scan entries, 25 hypotheses, dependency depth 4 / 250 nodes / 1,000 edges, a 30-minute rule window, and a seven-day replay ceiling. Correlation remains non-causal and DB/evidence-only.

## Release 57 — MC-9 Operations Correlation Console

Release 57 turns the MC-4 through MC-8 evidence/correlation foundations into the primary operator-facing SOC/NOC workflow. `/dashboard` summarizes active incidents, impacted services, critical alerts, changes used by active hypotheses, unhealthy dependency evidence, and external-source health without polling devices. Incident pages surface the current hypothesis with explicit supporting and contradicting evidence and preserve the non-causal wording. `/traffic` provides global time-windowed FortiView-style top sources/destinations/protocols/ports/conversations/exporters and bucketed traffic trend over the existing bounded NetFlow ring, with endpoint attachment enrichment where available. Raw flow/evidence records remain drill-down surfaces. No database schema change is required; `mc8-external-evidence-connectors-1` remains the schema revision.

**Release 57 source-tree qualification:** **349 passed / 8 skipped / 0 failed** across **357 collected tests**, including **8/8 MC-9 focused PASS** and **83/83 MC-4 through MC-9 / Incident / Web / CSS compatibility PASS**. The eight skips are seven explicit PostgreSQL/backup/protocol-service live prerequisites plus the expected archive Git-index executable-mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The unsigned offline helper RPM is `netconfig-2.0.0-57.el10.noarch.rpm`, SHA-256 `92eb370f9d0a5b47043c526df9960e2520dee16a454ececdff0fbd0cdf53e98e`, with **96 payload files**; two independent source-tree builds are byte-identical and the independent offline verifier passes. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux, live PostgreSQL/protocol services, representative browser/load qualification, and production-scale correlation/traffic qualification remain `NOT_RUN / DEFERRED`.

**Release 57 clean-extract artifact qualification:** **349 passed / 8 skipped / 0 failed** across **357 collected tests**, with MC-9 focused **8/8 PASS**. ZIP structural verification is **223 entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **223/223 source↔ZIP↔system-unzip extract byte+mode parity**, **209/209 source payload manifest**, **222/222 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Two helper-RPM rebuilds from the clean extract are byte-identical to each other and to the source-tree RPM and pass the independent RPM verifier.

**Release 58 source-tree qualification:** **360 passed / 8 skipped / 0 failed** across **368 collected tests**, executed as five mutually exclusive non-live groups plus the explicit live-integration inventory. MC-10 focused is **11/11 PASS**; the earlier selected MC-3→MC-10 compatibility run is **83/83 PASS**. The eight skips are three live PostgreSQL tests, one PostgreSQL backup/restore test, three protocol-service integration tests, and the expected archive Git-index executable-mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. A real R57→R58 SQLite additive upgrade preserved the seeded Incident, External Event, and two MC-7 hypotheses while advancing the schema to `mc10-correlation-hardening-1` and creating `correlation_runs`. This is SQLite migration evidence only, not live PostgreSQL qualification. The unsigned offline helper RPM is `netconfig-2.0.0-58.el10.noarch.rpm`, SHA-256 `29ba4491d19cfe48aaf9601d6eb196f29e29b3daed3aa47f3421116f0e81a9ae`, with **97 payload files**; two independent source-tree builds are byte-identical and the independent verifier passes. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux and the MC-10 live PostgreSQL/external-product/production-scale/clock-skew/HA gates remain `NOT_RUN / DEFERRED`.

**Release 58 clean-extract artifact qualification:** provisional clean-extract verification completed with **360 passed / 8 skipped / 0 failed** across **368 collected tests**, MC-10 focused included in the full run, **226 ZIP entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **226/226 source↔ZIP↔system-unzip extract byte+mode parity**, **211/211 source payload manifest**, **225/225 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Two helper-RPM rebuilds from that clean extract are byte-identical to each other and to the source-tree helper RPM and pass the independent verifier. These results are re-run once more against the frozen final ZIP before delivery; the ZIP is not promoted to `TESTED` or `RELEASED`.

## Release 56 — MC-8 External Evidence Ingestion & Connectors

Release 56 adds a source-bound normalized inbound evidence plane for NDR, WAF, SIEM, EDR, APM, database, storage, virtualization and cloud monitoring evidence. External sources are registered with a unique hashed bearer token carrying `external:ingest`; source management is admin-only via `external:manage`, while `external:read` exposes health and sanitized evidence. Schema v1 is bounded and validates source-event/idempotency identity, source time, severity/domain/entity context, metadata/payload objects and clock metadata. Duplicate replay is deterministic; conflicting replay fails closed. Connector health exposes authentication failures, rate limits, schema rejections, rejected/received/duplicate counts and last-event state. Secret-looking fields are recursively redacted before persistence.

The Settings/Integrations view is evidence-only and stores no plaintext connector credential. Sanitized external payloads appear only as Advanced Incident evidence. MC-8 does not grant authority to reconfigure WAF/SIEM/EDR/APM/database/storage/cloud/network systems, execute response actions, run arbitrary commands, or bypass Structured Changes. Vendor-specific live adapters/products and production-scale ingestion qualification remain deferred.

**Release 56 source-tree qualification:** **341 passed / 8 skipped / 0 failed** across **349 collected tests**, including **12/12 MC-8 focused PASS**. The eight skips are seven explicit PostgreSQL/backup/protocol-service live prerequisites plus the expected archive Git-index mode gate. R55→R56 additive SQLite upgrade preservation, `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The unsigned offline helper RPM is `netconfig-2.0.0-56.el10.noarch.rpm`, SHA-256 `0fa3f4e877d5a6c69d56d1138341c32834f977e741ab492b63b76750611d3242`, with **94 payload files**; two independent builds are byte-identical and the independent offline verifier passes. These are local/offline qualifications only; live PostgreSQL, canonical AlmaLinux DNF/systemd/SELinux, real external products/connectors, and production-scale ingest/concurrency/restart qualification remain `NOT_RUN / DEFERRED`.

**Release 56 clean-extract artifact qualification:** **341 passed / 8 skipped / 0 failed** across **349 collected tests**, with MC-8 focused **12/12 PASS**. The clean-extract ZIP structure gate is **219 entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **219/219 source↔ZIP↔extract byte+mode parity**, **206/206 source payload manifest**, **218/218 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax and legacy selftest pass from the extracted artifact. Rebuilding the helper RPM from the clean extract is byte-identical to the source-tree RPM and passes the independent verifier.

## Release 55 — MC-7 Deterministic Correlation & Hypothesis Engine

Release 55 adds a bounded, deterministic correlation layer over the durable Incident evidence introduced by MC-5 and the trusted dependency context introduced by MC-6. `netconfig/correlation.py` evaluates incident-linked `sensor_transition`, `operational_event`, `operational_alert`, `change_event`, `analytics_insight`, and `external_event` references using versioned rules. Time proximity alone never establishes a relationship: evidence must share an entity or be connected through active `CONFIGURED` or fresh `DISCOVERED` MC-6 dependency evidence. `INFERRED`, `UNKNOWN`, stale, ambiguous, or untrusted dependency evidence is excluded from normal correlation.

The first deterministic rule families are `RECENT_CONFIGURATION_CHANGE`, `NETWORK_PATH_DEGRADATION`, and `RELATED_ENTITY_DEGRADATION`. Every persisted hypothesis records its rule/version, deterministic evidence fingerprint, initiating evidence, affected entities, supporting evidence, contradicting evidence, score breakdown, confidence, and evidence time range. Healthy/recovery evidence is preserved as contradiction and lowers confidence instead of being discarded. Replaying the same evidence set with the same rule version is idempotent and does not create or rewrite a hypothesis merely because correlation was run again.

Correlation remains decision support rather than configuration or root-cause authority. Hypothesis wording is deliberately non-causal (`consistent with`, `evidence supports`, `causation is not established`); the Incident investigation surface keeps `root_cause` unset and reports `NOT_CONFIRMED` when hypotheses exist. Correlation performs no SNMP/SSH/device polling, connector action, remediation, Structured Change execution, or arbitrary infrastructure write.

The Incident API adds `POST /api/v1/incidents/{ref}/correlate` for operator-or-higher users with `incident:write` and `GET /api/v1/incidents/{ref}/hypotheses` under `incident:read`. `GET /api/v1/incidents/{ref}/investigation` includes active hypotheses and a current hypothesis without converting either into a confirmed root cause. The Incident Web view shows the same evidence-backed hypothesis state and exposes **Run correlation** only to authorized writers.

**Release 55 source-tree qualification:** **329 passed / 8 skipped / 0 failed** across **337 collected tests**, including **8/8 MC-7 focused PASS**. The eight skips remain seven explicit PostgreSQL/backup/protocol-service live prerequisites plus the expected archive Git-index mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The unsigned offline helper RPM is `netconfig-2.0.0-55.el10.noarch.rpm`, SHA-256 `f52b87b73c41051a5db60cf9f0efa3b524de27490afae048efc6b0ed55fdff0e`, with **92 payload files**; two independent builds are byte-identical and the independent offline verifier passes. These are local/offline qualifications only; live PostgreSQL/service, canonical AlmaLinux DNF/systemd/SELinux, representative vendor/device, and production-scale correlation qualification remain `NOT_RUN / DEFERRED`.

**Release 55 clean-extract artifact qualification:** **329 passed / 8 skipped / 0 failed** across **337 collected tests**, with MC-7 focused **8/8 PASS**. ZIP structural verification is **215 entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **215/215 source↔ZIP↔extract byte+mode parity**, **203/203 source payload manifest**, **214/214 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Rebuilding the helper RPM from the clean extract is byte-identical to the source-tree build and passes the independent RPM verifier.


## Release 54.1 — MC-6 L3 Routing Topology follow-up

Release 54.1 is an additive MC-6 follow-up on the complete Release 54 service/dependency baseline. Normal CLI configuration collection reuses the authenticated session to collect driver-declared read-only interface and route evidence, publishes successful evidence generations atomically, and keeps the previous successful generation when the L3 refresh fails. Layer-3 next-hop resolution is same-VRF, freshness-aware, and fail-closed: only one fresh managed-interface match may become a managed-device edge; stale, ambiguous, cross-VRF, unresolved, and unmanaged next hops remain evidence rather than invented topology. The Topology workspace adds Physical, Layer 3, and Combined views, all rendered from persisted evidence without page-triggered polling. MC-7 correlation and R59/MC-11 topology-aware change planning remain outside this follow-up.

**Release 54.1 source-tree qualification:** **321 passed / 8 skipped / 0 failed** across **329 collected tests**. The L3 Routing Topology follow-up focused coverage is **9/9 PASS**. The eight skips are seven explicit PostgreSQL/backup/protocol-service integration prerequisites and the expected Git-index executable-mode gate because archive-derived source has no `.git`. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The unsigned offline helper RPM is `netconfig-2.0.0-54.1.el10.noarch.rpm`, SHA-256 `8e8b5acc38335026906f797a4163ff40e0679d0b8143448bdbdd39ef11cd2134`, with **91 payload files**; two independent builds are byte-identical and the independent offline verifier passes. Live AlmaLinux RPM/systemd/SELinux, PostgreSQL service-backed, protocol-service, representative vendor/device route-output, and production-scale topology qualification remain `NOT_RUN / DEFERRED`.

**Release 54.1 clean-extract artifact qualification:** **321 passed / 8 skipped / 0 failed** across **329 collected tests**, with L3 follow-up focused **9/9 PASS**. ZIP structural verification is **212 entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **212/212 source↔ZIP↔extract byte+mode parity**, **201/201 source payload manifest**, **211/211 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Rebuilding the helper RPM from the clean extract is byte-identical to the source-tree build and passes the independent RPM verifier.

## Release 54 — MC-6 Service & Dependency Graph

Release 54 extends NetConfig from physical/network evidence into an explicit service dependency model without treating temporal proximity as proof of production dependency. The durable model adds `service_entities` for `SERVICE`, `APPLICATION`, `DATABASE`, `STORAGE`, `LOAD_BALANCER`, `DNS`, `VM`, and `HYPERVISOR`, plus typed `service_dependencies` for `DEPENDS_ON`, `RUNS_ON`, `ROUTES_THROUGH`, `USES_DNS`, `USES_DATABASE`, `USES_STORAGE`, and `PROTECTED_BY`. Every stored dependency carries provenance, evidence state, evidence reference where applicable, observation time, freshness policy, and active state.

Dependency evidence is explicitly classified as `CONFIGURED`, `DISCOVERED`, `INFERRED`, or `UNKNOWN`. Default traversal follows configured and fresh discovered evidence only. Inferred candidates require explicit opt-in; stale discovered evidence and unknown evidence remain visible but are not traversed by default. `UNKNOWN` means insufficient evidence, not failure. Graph traversal is deterministic, cycle-safe, and bounded to hard limits of depth 8, 250 nodes, and 1,000 evidence edges.

MC-6 reuses rather than replaces existing analytics. Service dependency impact is evaluated through the existing `ImpactSimulator` while preserving service entity types/relationship names. Read-only network overlays reuse the NI-7 L3 analyzer over persisted route observations, retain VRF/destination scope, fail closed on ECMP/ambiguous/incomplete paths, and never promote next-hop IP addresses into managed devices. Rendering `/dependencies` or querying graph APIs performs no SNMP/SSH/device polling.

The REST surface uses existing `analytics:read` / role-gated `analytics:write` boundaries. The Web Console adds **Dependencies** with operator configuration forms, evidence/freshness labels, bounded traversal, and optional read-only network-path overlay. MC-6 adds no MC-7 causal hypothesis engine, no connector/action authority, and no direct infrastructure configuration path; network/application changes remain in the existing Structured Changes / Desired State / Campaign workflows.

**Release 54 source-tree qualification:** **312 passed / 8 skipped / 0 failed** across **320 collected tests**. MC-6 focused coverage is **9/9 PASS**. The eight skips are seven explicit PostgreSQL/backup/protocol-service integration prerequisites and the expected Git-index executable-mode gate because archive-derived source has no `.git`. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. Live AlmaLinux RPM/systemd/SELinux, PostgreSQL service-backed, protocol-service, representative vendor/device, and production-scale graph qualification remain `NOT_RUN / DEFERRED`.

## Release 53 — MC-5 Incident Evidence & Unified Timeline

Release 53 evolves the existing Incident object into the durable cross-domain investigation container required by the monitoring/correlation roadmap. Incidents can now link typed, validated references to `sensor_transition`, `operational_event`, `operational_alert`, `change_event`, `analytics_insight`, and `external_event` evidence in addition to the existing audit/syslog/collection/compliance/drift/protocol-trace evidence. Links snapshot source time, receive time, and bounded source-clock metadata so late-arriving evidence can be placed deterministically without copying the underlying raw payload.

A normalized durable `change_events` stream records request/approval/execution lifecycle summaries without copying configuration command bodies. A bounded `external_events` store establishes normalized MC-5 evidence semantics and source-event idempotency, but does **not** expose the MC-8 connector/ingestion plane or grant external systems configuration authority. `GET /api/v1/incidents/{ref}/investigation` and the Incident Web view group Impact, Unified Timeline, Related Alerts, Related Changes, Network Evidence, Security Evidence, Infrastructure Evidence, and Raw/Advanced Evidence. Missing retained source rows remain visible as unavailable evidence at their original timeline position. MC-5 intentionally returns no automatic root-cause verdict; service dependency reasoning remains MC-6 and deterministic hypotheses remain MC-7.

**Release 53 source-tree qualification:** **303 passed / 8 skipped / 0 failed** across 311 collected tests. The eight skips are seven explicit PostgreSQL/backup/protocol-service integration prerequisites and the expected Git-index executable-mode gate because archive-derived source has no `.git`. MC-5 focused coverage is **8/8 PASS**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. Live AlmaLinux RPM/systemd/SELinux, PostgreSQL service-backed, protocol-service, and representative vendor/device qualification remain `NOT_RUN / DEFERRED`.


## Release 52 — MC-4 Unified Alert Plane

Release 52 makes the normalized operational alert lifecycle the source of truth for new monitoring alerts. HTTP/port/TLS checks now normalize into Sensors, meaningful changes become Operational Events, and one correlated `operational_alerts` lifecycle follows escalation and recovery. Existing legacy alert rows and compatibility URLs remain readable; legacy monitor rules continue to define thresholds, but the monitor poller no longer creates a second legacy alert row for the same condition.

Operator feedback is included in the same source baseline. Device Add/Edit shows the platform's effective config collection command and accepts one optional bounded read-only alternative command for devices such as firewalls whose config command differs from the generic driver. `/endpoints` now supports direct IP/MAC search and joins L3 ARP/IP-neighbor evidence to switch FDB/MAC evidence across devices before filtering, with an explicit evidence chain and no guessed port when multiple candidates remain. NetFlow is presented as traffic summaries/top talkers/destinations/protocols/ports/conversations plus deterministic observations, while raw flow records remain an Advanced drill-down. These views reuse existing evidence and do not add device I/O.

MC-4 correctness repair: R51/early-R52 alert rows with an empty `correlation_key` are backfilled from their durable Operational Event before new alert correlation runs; manually resolved alerts reopen on the next DB-only Sensor refresh if the condition is still `WARNING`/`CRITICAL`; maintenance-covered persistent Sensor evidence is re-evaluated after the window expires without fabricating a Sensor transition. Config collection now fails closed on empty/known CLI-error output instead of archiving it as configuration. `fortigate_fortios` is a native driver (aliases `fortigate`, `fortios`, `fortinet_fortigate`) using `show full-configuration` without mutating FortiGate console paging configuration. RouterOS override safety permits exact `/export` only. Endpoint combined confidence is downgraded to `PARTIAL` when matching ARP/IP-neighbor evidence exists but is stale.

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

**Release 45 qualification on the archive-derived workspace:** repository tests executed in four bounded groups total **221 passed / 8 skipped / 0 failed**; the eight skips are seven live/service prerequisites plus the expected Git-index mode skip because `.git` is absent. Focused Web Console regressions cover the Operations overview, single-surface Network Intelligence navigation, Automation Requests HTTP rendering, Device Collection guidance, and MIB purpose/advanced-library presentation. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution remains **NOT_RUN** because the executable is unavailable. The offline RPM builder emitted `netconfig-2.0.0-45.el10.noarch.rpm` twice byte-identically; independent verification passed and SHA-256 is `91cfea8b74a4c9b65472bafd59852513bf30a1adb9d87f5c6be3023e4a246efd`. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux remains `NOT_RUN`.
## 2026-09-18 design decisions — site resilience, operator UX, and MIB summaries

These are recorded design decisions for future work. They do **not** create a new implementation phase, do not change the Release 45 runtime, and do not promote the project beyond `IMPLEMENTED_TESTING_DEFERRED`.

- **Distributed collection is justified by site survivability, not only scale.** A site must continue observing local network state even when its WAN/uplink path to the central NetConfig controller is lost. This addresses the failure mode where a central monitor can detect a fault but cannot deliver the alert because the same path needed for notification has failed.
- **Central Controller responsibilities:** global inventory, global topology/correlation, aggregated analytics, cross-site visibility, central audit, and configuration/change-control workflows.
- **Site Edge / Collector responsibilities:** read-only device polling, local cache/spool, local health evaluation, local alert generation/history, local UI, store-and-forward telemetry, and an independent heartbeat to the controller. Site isolation must be represented explicitly rather than treated as generic collector failure.
- **Collectors are read-only by default.** Allowed collection operations include SNMP GET/WALK, NETCONF GET/read, RESTCONF GET/read, and gNMI subscribe/read. Configuration push and arbitrary SSH are prohibited by default. Future distributed write execution must use a separate **Execution Node** or an explicitly authorized execution role with the existing change-control safety boundaries.
- **Alert-path resilience:** local alerts must be persisted when the controller/primary notification path is unreachable and replayed/synchronized after connectivity returns. Future optional fallback notification channels may include a local relay, secondary WAN, LTE/5G, SMS, or other out-of-band paths; none are claimed implemented by this documentation decision.
- **Configuration terminology:** user-facing `Configuration Baselines` should be described as **Configuration Baselines / Templates & Drift** so the baseline/template/drift use case is immediately understandable.
- **Approval scope:** retain the existing approval/request functionality for compatibility and safety, but do not expand the approval model now. Future integration may delegate/bridge approval authority to systems such as ServiceNow/SOAR while preserving NetConfig execution-time validation and fail-closed safety checks.
- **MIB UX direction:** raw MIB/OID data remains available for advanced troubleshooting, but normal operator views should summarize collected evidence into feature-oriented sensor cards/health indicators such as **Loop Protection — enabled ports / loop detected / last event**, PoE, STP, LACP, port errors, thermal/fan/PSU state, FDB/ARP coverage, and similar operational meaning.
- **I/O rule for visualization:** sensor cards should reuse already-collected DB/cache evidence by default. Visualization alone must not shorten poll intervals or add new device walks. New OIDs, higher-frequency polling, or additional collection breadth require a separate explicit design/qualification decision.


## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.

Release 44 source-tree qualification on the archive-derived workspace is **219 passed / 8 skipped / 0 failed** with `PYTHONPATH=.`. The eight skips are the seven live/service prerequisites plus the expected Git-index executable-mode skip because `.git` is absent. Focused HTTP regression for `/operations?tab=intents` passes. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution remains **NOT_RUN** because no Ruff executable is available. The Release 44 offline helper RPM was built twice byte-identically and independently verified; SHA-256 is `446b0cb5ce6d8912bc7813af46b6a05761704a7a84970ca135ff4007237ced91`. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux qualification remains `NOT_RUN`.


## Historical roadmap position

NI-7 is the current feature baseline. The post-NI-7 roadmap review is complete and no new development phase is assigned. Q-1 remains open for production/service qualification; future NI-8/Q-2 or other feature work requires an explicit roadmap decision.

## Historical Release 43 — Console Sidebar Theme Refresh

Release 43 reworks the user-visible console chrome only: it converts the crowded top navigation into a persistent left sidebar, applies the supplied green theme variables and interaction styling, and removes organization-specific branding from the visible UI. There is **no schema or API change** in this refresh. Release 42's deterministic offline RPM builder/verifier remains available under `tools/rpm-builder/` with the same `SOURCE_DATE_EPOCH=1789689600` default, and production qualification still depends on canonical AlmaLinux 10 `rpmbuild`, DNF install/upgrade, systemd restart/reboot, SELinux behavior, and the remaining Q-1 live gates.

Focused regression for this refresh covers compileall plus the UI web-console tests, including a new assertion for sidebar rendering and neutral branding.

> **Release 43 RPM status:** source identity now targets `netconfig-2.0.0-43.el10.noarch.rpm`. The offline helper remains available for unsigned structural verification, but canonical AlmaLinux `rpmbuild` production packaging and DNF/systemd/SELinux qualification remain deferred.

## Release 41 — Corrective REST + Git/Ruff Hardening

Release 41 is a corrective hardening release on top of the Release 40 NI-7 baseline. It fixes the dead `POST /api/v1/campaigns/{id}/retry` route by reading the form-encoded `wave` value through the same list-valued `form` contract used by sibling branches, and adds HTTP regression coverage for retry with and without an explicit wave. It also adds a Git-index executable-mode regression so clean-clone mode truth is checked as `100755`, not inferred from ZIP metadata, and removes the identified Ruff F821/B018/B905/B007/F401/F841-style debt without broadening the lint ignore set.

Current repository regression is **213 passed / 7 skipped / 0 failed**. The seven skips remain the existing PostgreSQL backup/live and OpenSSH/Net-SNMP service-backed gates. Ruff `0.16.7` remains **NOT_RUN on this isolated runner** because the executable cannot be downloaded or installed here; source-side rule-family inventory is supporting evidence only and is not recorded as Ruff PASS. Q-1 live PostgreSQL/protocol/vendor/device/AlmaLinux gates remain deferred.


Documentation truth map: see `DOCUMENTATION_STATUS.md` for the current-vs-historical file index and qualification interpretation.

## Historical Release 40 — NI-7 L3/VRF Path & Route Dependency Intelligence

Release 40 resumes product development while explicitly leaving Q-1 live qualification deferred. NI-7 adds durable `l3_route_observations`, deterministic VRF-scoped route traversal, `L3_PATH` and `ROUTE_DEPENDENCY` insights, scoped REST endpoints, and Network Intelligence operator workflows. Traversal never crosses VRFs, never infers a managed next device from a next-hop IP, is bounded/cycle-safe, and stops on missing, unmanaged, mixed-terminal, or multipath-ambiguous evidence. Route-dependency results are explicitly **candidates**, not outage claims; observed alternate route evidence is surfaced without guessing ECMP/FIB forwarding choice. No NI-7 API or UI path can execute device configuration; configuration actions remain behind the existing approved Structured Changes / Desired State / Campaign workflow.

Recorded source regression after NI-7 implementation was **211 passed / 7 skipped / 0 failed**. The seven skips remain the existing PostgreSQL backup/live and OpenSSH/Net-SNMP service-backed gates. Q-1 live qualification remains deferred and does not block this feature baseline.

## Release 39 Q-1 Production Qualification Hardening

Release 39 is a qualification/packaging hardening release, not a new product feature slice. Q-1 found and fixes a guarded-installer defect in Release 38 where `install-rpm.sh` displayed Release 38 but still compared the package release against `37`. Release 39 advances the RPM identity to `2.0.0-39`, pins both Ruff `0.16.7` and mypy `2.3.1`, pins GitHub Actions checkout/setup-python to immutable Node-24-compatible revisions, and adds an AlmaLinux 10 RPM build/static qualification job.

Historical Release 39 evidence recorded **206 passed / 7 skipped / 0 failed**, Q-1 focused **12 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell/YAML checks **PASS**, Git index executable modes **8/8 = 100755**, and staged systemd unit verification **PASS**. This is historical evidence only: the R62.1 review found the current external/upstream Git index had regressed required entry points to `100644`, so Release 39 evidence must not be used as proof of current clone modes. The current isolated runner does not contain Ruff/mypy/PostgreSQL/OpenSSH/Net-SNMP/RPM tooling and cannot download packages. `netconfig qualify` therefore correctly fails this host's runtime readiness on the required SSH client. Ruff/mypy, PostgreSQL, protocol-service and AlmaLinux target gates remain `NOT_RUN` here; GitHub CI and disposable target environments must provide actual service-backed evidence before promotion. See `Q1_PRODUCTION_QUALIFICATION.md`.

## Historical Release 38 Git reproducibility baseline

Release 38 historically recorded a closure of the difference between ZIP/file-system executable bits and Git checkout truth. That historical baseline reported eight launcher/packaging entry points as Git mode `100755`, with CI verifying the index mode before Ruff or tests. The R62.1 review later found the current external/upstream Git index had regressed executable modes, so this paragraph is provenance rather than current-state proof. The historical fresh-clone run reproduced all eight executable bits and passed `204 passed / 7 skipped / 0 failed`, legacy selftest `ALL PASS`, compileall, launcher `py_compile`, and packaging shell syntax. Ruff is pinned to `0.16.7` in `requirements-quality.txt` and CI; this runner still records Ruff as **NOT_RUN** because the executable cannot be installed/downloaded here. Ruff and mypy are **NOT_RUN** in the current isolated runner because those tools are unavailable; this is not a PASS claim. See `GIT_REPRODUCIBILITY.md`.

## NI-6 Enterprise Operations & Qualification Hardening

The NI-6 analytics foundation is now a product surface rather than a library-only layer. `Manager.analytics` owns the durable analytics boundary, `network_insights` and `analytics_jobs` persist operator-visible evidence and execution history, bearer API scopes `analytics:read` / `analytics:write` protect the REST surface, and the Web Console exposes an Operations → **Network Intelligence** dashboard.

The console supports durable insight lifecycle (`NEW`, `ACKNOWLEDGED`, `RESOLVED`, `EXPIRED`), type/state/object/search filters, evidence and affected-object drill-down, explicit managed-topology impact simulation, Capacity/Failure Risk/Health refresh, and links to topology, endpoint, event and telemetry evidence. The product boundary is intentionally non-remediating: analytics output contains no device command path. Any change action continues through Structured Changes, Desired State or Campaign approval.

Impact simulation now treats existing resolved managed L2 adjacency as authoritative and directional. Unmanaged/unresolved topology is not traversed. Health supports `UNKNOWN` when there is no evidence.

Source-tree verification before packaging: **202 passed / 7 skipped / 0 failed**, selftest **ALL PASS**, compileall and launcher/package shell syntax **PASS**. `web.py` remains **239,648 bytes / 3,850 lines**, preserving the PH-1 size boundary.

## Installation

Production packaging targets **AlmaLinux 10** with RPM identity `netconfig-2.0.0-48.el10.noarch`.

```bash
sudo dnf install ./netconfig-2.0.0-48.el10.noarch.rpm
sudo -u netconfig /usr/bin/netconfig user add admin \
  --role admin --fullname "NetConfig Administrator"
sudo systemctl enable --now netconfig-web.service netconfig-backup.timer
```

The web console binds to `127.0.0.1:8778` by default; use an SSH tunnel or TLS reverse proxy/WAF for remote administration. Existing upgrades retain `/var/lib/netconfig`, and `/etc/default/netconfig` is installed as `%config(noreplace)`. See `opt/netconfig/INSTALL.md` for the full fresh-install, upgrade, secrets, PostgreSQL, verification, and recovery procedure; use `packaging/build-rpm.sh`, `packaging/inspect-rpm.sh`, and `packaging/install-rpm.sh` for the RPM lifecycle.

## Release 34 — UI-1 Unified Automation & Operations Console

UI-1 adds a single `/operations` Web Console for the Release 33 automation plane without creating a second execution path. The console covers PH-4 structured transaction review/recovery, NI-5 telemetry lifecycle and time-series summaries, VM-1 model packs and device bindings, NA-1 desired-state revision/plan/drift/run evidence, NA-2 fleet campaign waves/retry/abort/approval, and HA-1 node lifecycle/recovery-drill evidence.

All network mutation requests continue through the existing durable `change_requests` workflow: submit intent → freeze model/device/resource snapshot and SHA-256 → independent approval → revalidate current snapshot → execute → verify → audit/recovery evidence. The UI cannot supply caller-declared approval, arbitrary RPC XML, arbitrary REST bodies, protobuf requests, or shell/CLI tunnels. Admin-only recovery/model/HA controls remain admin-only in the Web layer and the underlying service/API boundaries.

Release 34 also adds an audited telemetry subscription edit contract; device rebinding is intentionally not supported in-place. Delete/recreate is required to preserve unambiguous device history.

Offline source verification after UI-1 implementation: UI-1 focused **7 passed**; combined UI-1/automation/PH-1/PH-2/PH-3/Q-1 focused **73 passed**; full repository **175 passed / 7 skipped**; legacy selftest **ALL PASS**; compileall, launcher `py_compile`, and packaging shell syntax **PASS**. Ruff/mypy and live/service-backed gates remain `NOT_RUN`/deferred where the required tooling or environment is unavailable.


## Release 33 structured automation expansion

Release 33 builds on PH-3/Q-1 without replacing their safety boundaries. Structured network writes now flow through a single typed transaction plane: submit a durable change request, freeze the resolved device/model/resource plan, obtain separate approval, then execute with pre-read/change/post-read verification and rollback/recovery evidence. Caller-supplied arbitrary RPC XML, REST URLs/bodies, protobuf requests, shell/CLI tunnelling, and caller-declared approval remain prohibited.

The same transaction plane is used by desired-state runs and fleet campaigns. NI-5 adds bounded gNMI telemetry collection and time-series normalization; VM-1 owns model/resource mappings; HA-1 adds drain/readiness/recovery evidence on the PH-2 distributed core. These capabilities are source-complete but remain `IMPLEMENTED_TESTING_DEFERRED` until consolidated and live qualification evidence is recorded.

NetConfig is a network configuration, diagnostics, topology/intelligence, alerting, and controlled-change platform. SQLite remains the default development/single-node backend; PostgreSQL is an explicit fail-closed distributed-core option.

## Q-1 production runtime qualification

Q-1 adds production-readiness controls without changing PH-3 protocol behavior:

- `netconfig qualify` emits a secret-free, configuration-aware runtime preflight. PostgreSQL client tools are required when the PostgreSQL core is active; `gnmic` is required only when an enabled gNMI profile exists.
- `netconfig storage backup-postgres --output FILE` creates an atomic custom-format core backup plus SHA-256 sidecar using `pg_dump`.
- `netconfig storage restore-postgres --input FILE --target-dbname DRILL --confirm RESTORE_DATABASE` verifies integrity and restores only to a separate drill/standby database; it refuses to overwrite the active configured core database.
- PostgreSQL client authentication uses a short-lived mode-0600 `PGPASSFILE`; secrets never appear in command argv.
- `packaging/q1-source-gates.sh`, `packaging/q1-qualify-postgres.sh`, and `packaging/q1-qualify-almalinux.sh` provide fail-closed source, real-PostgreSQL, and AlmaLinux/RPM qualification entry points.
- The real PostgreSQL integration tier covers concurrent `SKIP LOCKED` claims, advisory-lock leadership/session-loss release, node heartbeats, SQLite migration sequence repair, and pg_dump/pg_restore recovery drill.

Q-1 remains `IMPLEMENTED_TESTING_DEFERRED` until the applicable live gates are executed. This environment does not contain PostgreSQL client/server tooling, Ruff/mypy, or AlmaLinux 10, so those gates are recorded as `NOT_RUN`, never as passing.

## PH-3 structured adapters

PH-3 adds bounded structured southbound support without creating generic remote execution:

- **NETCONF:** SSH subsystem transport, server hello/capability negotiation, fixed `<get>` and `<get-config>` reads, running/candidate/startup awareness from advertised capabilities, confirmed-commit/rollback capability reporting, hard response limits, timeout enforcement, and DTD/entity-rejecting XML parsing. Base-1.1-only chunked peers remain deferred.
- **RESTCONF:** HTTPS discovery, strict host/path/query validation, TLS verification by default, optional CA bundle and vault-resolved mTLS material, bounded JSON/XML reads, and an internal approval-gated JSON subtree replace primitive with pre-read, post-read verification, and best-effort pre-image rollback. Generic URL/method/body forwarding is not exposed by Web/API/CLI.
- **gNMI:** allow-resolved `gnmic`, Capabilities, Get, bounded ONCE Subscribe, typed path validation, TLS/mTLS-capable runtime configuration, deadlines, response-size limits, mode-0600 ephemeral credential files, and secret-free argv. gNMI Set is not exposed.

Structured collection remains fail-closed. CLI fallback occurs only when a device profile explicitly enables it. Protocol trace evidence is metadata-only. Credentials are resolved from the encrypted vault at execution time.

## Development and verification

Use Python 3.12. The source tree is directly testable without installing the package:

```bash
PYTHONPATH=opt/netconfig pytest -q
PYTHONPATH=opt/netconfig pytest -q tests/test_qualification_q1.py
PYTHONPATH=opt/netconfig pytest -q tests/test_platform_hardening_ph3.py
PYTHONPATH=opt/netconfig python opt/netconfig/selftest.py
python -m compileall -q opt/netconfig
```

See `DEVELOPMENT.md`, `ROADMAP.md`, `SECURITY.md`, `API.md`, `TESTING.md`, and `TESTING_RESULT_2026-09-12.md` for implementation and qualification truth. Do not promote Q-1 or PH-3 to `TESTED` or `RELEASED` from offline/fake-driver evidence alone.

## NI-6.4 Failure Risk Foundation

NI-6.4 adds deterministic, evidence-backed operational failure-risk analysis in `netconfig.analytics.failure_risk`. The analyzer accepts only normalized allow-listed signals, preserves tenant and evidence references, and emits `FAILURE_RISK` insight data. It does not expose device execution, shutdown, configuration, remediation, or approval-bypass behavior.

Current offline evidence for this delivery: focused NI-6.3/NI-6.4 analytics **9 passed**; full repository **192 passed / 7 skipped**; legacy selftest **ALL PASS**; analytics/source `compileall` **PASS**. The seven skips remain existing live/service-backed PostgreSQL and protocol gates. Q-1/Ruff remains `NOT_RUN` by explicit deferral and is not counted as PASS.



NI-6.6 Health Dashboard: IMPLEMENTED_TESTING_DEFERRED

## Documentation truth sync

All maintained Markdown is indexed by `DOCUMENTATION_STATUS.md`. Historical release files retain their original measured evidence but are explicitly labeled so they cannot be mistaken for the current Release 43 state. The documentation-only sync does not change runtime/schema/API behavior.
## Release 50 MC-2 — Sensor history

Release 50 adds durable Sensor observations and meaningful state transitions, bounded retention, read-only history/transition APIs, and a recent-transition timeline on the device health page. History consumes persisted Sensor/evidence state only; it does not add device polling.

## Release 51 MC-3 — Normalized Operational Evidence

Release 51 establishes the cross-domain evidence envelope used by later correlation slices. `operational_events` now preserves legacy NI-3 fields while adding `domain`, `entity_type`, `entity_id`, `resource`, `status`, `observed_at`, and `evidence_ref`; every new event is normalized at the event-storage boundary into one of the defined operational domains. Existing SNMP trap and syslog collectors remain compatible and are not rewritten.

MC-3 bridges only **durable Sensor state transitions** into events. The manager captures a Sensor-transition high-water mark before its existing DB-only Sensor refresh and publishes only newly persisted transitions afterwards. Unchanged Sensor observations do not create events. Recovery transitions are represented explicitly, and a transition to `UNKNOWN` is informational evidence loss rather than an automatic critical event. Sensor-derived event references use `sensor-transition:<id>` so a durable transition can be correlated back to MC-2 history and re-bridging is idempotent.

The Events API supports normalized filtering and event detail reads, and the Events WebUI shows domain, provenance/source, affected entity/resource, evidence reference, event time, and the current related Sensor state when one can be resolved. No MC-3 path adds device polling or new device I/O.

## Release 51 pre-MC4 compatibility hotfix

The current Release 51 source includes a pre-MC4 compatibility patch while retaining `2.0.0-51` and `IMPLEMENTED_TESTING_DEFERRED` status. SNMPv3 standard AES-192/AES-256 now use Net-SNMP-compatible Blumenthal key extension; Cisco/Reeder AES-192/AES-256 are explicit compatibility choices (`aes192c` / `aes256c`).

The original hotfix kept every inventory device visible and could add a clearly
labelled `INFERRED` FDB/MAC path when a managed MAC identity matched uniquely.
The current post-67.9 Web source keeps that evidence and API contract but hides
inferred paths and evidence-free inventory from the default canvas. Operators can
enable either overlay explicitly. Inferred paths remain non-adjacent and are not
used by downstream-impact traversal. `/topology` remains a dependency-free
draggable/pannable/zoomable SVG canvas whose layout is browser-local only, and
`GET /api/v1/topology/graph` still exposes the complete read-only graph. These
features reuse persisted evidence and do not increase polling/device I/O.


## Release 61 — Scale & Performance Qualification

R61 adds a repeatable qualification framework rather than a new product feature slice. `qualification/r61_benchmark.py` provides isolated local synthetic comparison across inventory, endpoint/L2 data, NI-7 routes, syslog, traps, external evidence, incidents, correlation, HTTP API/dashboard and NetFlow v5 parsing. `qualification/r61_runner.py` separates `LOCAL_REGRESSION`, `LOCAL_SYNTHETIC`, and `LIVE_PRODUCTION` evidence and requires fixed hooks for production claims. MC-10 bounds remain unchanged and are explicitly probed beyond the incident timeline scan limit. Local results are not sizing guidance.

**R61 clean-extract qualification (2026-09-24):** the provisional source artifact was extracted with system `unzip` and reproduced **435 collected / 427 passed / 8 skipped / 0 failed** across the deterministic five-way bounded partition; R61 focused coverage is **17/17 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/R61 `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The clean extract rebuilt the offline helper RPM twice byte-identically; both builds are byte-identical to the source-tree RPM and pass the independent verifier. RPM SHA-256 remains `c1458d97a19ce0390f0c6f42384c652eed1704c47f57f41e11f0c95a11d2ed5b`. This is local/offline artifact evidence only and does not establish production capacity.


## Release 62.1 security and packaging hotfix

R62.1 closes the reviewed RESTCONF redirect SSRF/TLS-downgrade path by refusing all redirects before a second request, adds `--` before the OpenSSH `user@host` target, removes the reviewed dead code, and expands the upstream Git-mode repair patch to all 24 executable paths in the current CI contract. Full source regression is **458 collected / 447 passed / 11 skipped / 0 failed**; focused security/compatibility is **82 passed / 1 skipped / 0 failed**. The offline helper RPM is `2.0.0-62.1`, SHA-256 `84caef15419b339e10f3b22a8c22c9ae80b25da910bbeceea4389b566043d042`. Clean-clone Git-index `100755` is intentionally **not** claimed from an archive-only workspace; the upstream mode patch must be committed and verified from Git metadata.

## Release 62 PostgreSQL hardening

R62 adds bounded PostgreSQL concurrency/recovery controls and a live qualification matrix. Unknown-outcome writes are never replayed after connection loss; only database-only deadlock/serialization transactions are eligible for bounded retry. Production PostgreSQL claims require `LIVE_POSTGRESQL` evidence.

### R62 source/offline qualification truth — 2026-09-24

- Repository: **453 collected / 442 PASS / 11 SKIP / 0 FAIL**.
- R62 focused: **15/15 PASS**. MC-11 authority regression: **12/12 PASS**.
- Compileall, launcher/R62 py_compile, packaging/hook shell syntax, and legacy selftest: **PASS**.
- Initial R62 campaign on this runner: **3 LOCAL_REGRESSION PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_POSTGRESQL PASS**. Production PostgreSQL claim remains false.
- Offline helper RPM: **99 payload files**, two source-tree rebuilds byte-identical, independent verifier PASS, SHA-256 `c47c4a7a1a8e2c26e86d7f5135965df3beced8fa38e593c7de8df457721edc1b`. This is not canonical live PostgreSQL/AlmaLinux evidence.
- Initial evidence bundle SHA-256: `b723e441bc309bdee8a142071f5e13271ce39c50cfd739728b7e2dccd2e60f4a`.

### R62 verified clean-extract truth

Provisional system-unzip clean extraction reproduced **453 collected / 442 PASS / 11 SKIP / 0 FAIL**; R62 focused **15/15 PASS**, MC-11 focused **12/12 PASS**, compileall/py_compile/shell/selftest PASS. Two clean-extract helper RPM rebuilds were byte-identical to the source-tree helper RPM and independently verified. Final frozen-artifact revalidation is performed after this documentation sync.

## Release 63 HA / failure-domain hardening

R63 makes control-plane coordination fail closed across PostgreSQL session loss and worker/node turnover. Advisory ownership is tied to PostgreSQL session generation, node identity is fenced, singleton schedulers revalidate leadership each pass so standbys can take over, and distributed work uses token/generation/lease fencing. Expired partial jobs move to `RECOVERY_REQUIRED`; only work explicitly marked `replay_safe` can be requeued. PostgreSQL primary election/promotion is not implemented by NetConfig and remains an external platform responsibility. Production HA is not claimed until the fixed live R63 qualification hooks pass on a real multi-node deployment spanning at least two declared failure domains.

## R63 verified clean-extract truth — 2026-09-24

The provisional source archive was extracted with system `unzip` and reproduced **477 collected / 463 passed / 14 skipped / 0 failed**. R63 focused coverage is **16/16 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/qualification `py_compile`, packaging/qualification/tool shell syntax, and legacy selftest are PASS. The provisional structural gate is **348 entries / 0 duplicates / 0 unsafe paths / 0 symlinks / CRC PASS / 348/348 byte+mode parity / 346/346 R63 source manifest / 347/347 whole-tree SHA256SUMS / 26/26 executable modes**. Two clean-extract helper RPM rebuilds are byte-identical to each other and to the source-tree RPM; independent verification passes. RPM SHA-256 is `1e2a40476c212d2ffe410d51ef1cd9b2fac3051fc96bf30789539be5bca4b60d`. This is local/offline artifact evidence only; live HA remains deferred.

## Release 65 — Operator Workflow Completion

R65 composes the existing persisted authorities into one operator journey: Incident → investigation/evidence → NI-7/MC-11 path plan → exact persisted proposal → existing Automation Request approval → Structured Change execution/verification/recovery/rollback → Incident-linked post-change evidence. It adds no parallel execution engine, no page-triggered polling, no arbitrary command authority, and no MC-12. Source regression is **508 collected / 494 PASS / 14 SKIP / 0 FAIL**; R65 focused **10/10 PASS**; MC-11 **12/12 PASS**. Initial campaign is **4 local PASS / 0 FAIL / 10 BLOCKED_ENVIRONMENT / 0 LIVE_OPERATOR PASS**, so production operator acceptance remains unclaimed.

## R67 release-candidate qualification

Release 67 freezes product authority and performs full artifact/release-candidate qualification. The source tree includes a deterministic SPDX 2.3 source SBOM and synchronized release manifest. Local/offline PASS establishes artifact consistency only; all fixed `LIVE_RC` gates remain required before the exact candidate can be described as RC-qualified. R67 itself never promotes the product to `RELEASED`.
