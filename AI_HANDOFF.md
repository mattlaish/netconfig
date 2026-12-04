# NetConfig AI Handover

## 完整功能開發範圍 — 2026-12-04

使用者已明確指定整份原始 1–10 功能清單，目標先補齊 PRTG 與相關
SolarWinds 監控／管理能力；不再將範圍限於先前完成的三項新增功能。

正式清單：[PRODUCT_CAPABILITIES.md](PRODUCT_CAPABILITIES.md)。
機器可讀主檔：[PRODUCT_CAPABILITIES.json](PRODUCT_CAPABILITIES.json)。
包含 15 個能力組、160 個具體驗收項目；每項記錄現況、缺口、來源入口、
優先序與驗收條件。來源能力、現場使用經驗及正式實機資格驗證分開記錄，
不以缺少 TESTED 標籤否認使用者已長期使用，也不宣稱全部項目已完成。

原始範圍全部涵蓋：Sensor／Channel、依賴與降噪、設定繼承、發現與範本、
可用率與 SLA、完整多站點／HA、暫停與維護、NOC／看板、通知政策、
監控 Adapter 目錄。另納入拓撲、流量品質、設定與合規、IPAM／資產、
平台可靠性，保留既有路由過期及選單辨識缺陷。

新增選配模組預設 Off，必須在服務、排程、API、CLI 與通知端實際停止
工作。既有設定不因新增開關被悄悄關閉；核心正確性修正不設「保留錯誤」
開關。計畫中的開關只在清單記錄，不能先加空殼 checkbox 冒充功能可用。

交付順序是 PARITY-01 至 PARITY-10，並有每批 PARITY-GATE。這是使用者
已選定的完整產品能力追趕工作，不建立 MC-12、不變更現有 RPM 身份。
**下一執行段：PARITY-01，共用多 Channel 模型與真正的 ICMP Ping。**
先接通結果契約、狀態、保存、圖表、權限、開關與回歸，不能只做按鈕。

本次階段完成的是完整清單、驗收分段及文件同步；沒有新增監控執行功能，
沒有資料庫 migration、RPM、Git 或生產資料操作。先前 144 項測試屬於
上一批來源實作，不能挪用為這 160 項的實作證據。清單驗證、來源衛生
及 metadata 檢查紀錄如下。

本次清單驗證：15 組／160 項／原始 1–10 完整覆蓋；有效清單通過，
另以五種缺項、重複 ID、不安全來源路徑、錯誤分段及空群組確認會拒絕。
Ruff 檢查通過。文件與主檔漂移、來源換行／格式／版本一致性及 metadata
使用既有驗證檢查，結果 5 PASS；清單工具與 metadata 工具 Ruff PASS，
metadata 完整性 PASS（525 個來源檔）。已核對既有 67.16 RPM SHA-256 不變。
未重新跑監控執行測試，也未宣稱 160 項功能通過測試。

上一次寫檔曾因自動核准審查的用量限制未執行；本次經正常工具審查後
已實際存入正式來源樹，沒有繞過核准或另開替代工作目錄。

## Optional features and monitor cadence — 2026-12-04 source after 67.16

User approved additions with switches because they do not plan to use them.
This batch covers the three recent areas: setup templates, site service checks,
and HA scheduler participation, plus the existing TCP/UDP/HTTP/TLS cadence repair.
It does not complete the whole earlier PRTG/SolarWinds comparison or create MC-12.

Settings → Features has default-off optional_device_templates,
optional_site_collectors and optional_high_availability. Existing workspaces
retain their choices. Enforcement is in services, assignment/intake and scheduler
eligibility. PostgreSQL publishes shared feature policy with a one-second cache;
missing/unreachable policy fails closed. SQLite uses local settings.

monitor_schedule.py runs bounded isolated network checks against monotonic due
times; work duration no longer adds an extra interval. Missed intervals skip
rather than replay. Default eight workers, limit 32; execution deadline 5–120
seconds (default 20) uses independent process timers. Children never open the DB.
Parent saves/normalizes results. Worker failure or expiry becomes Unknown before
threshold evaluation. Manual/background checks share device/target claims.
Settings → Monitoring shows backlog, timeout and schedule-delay verdict.
This does not guarantee arbitrary intervals under overload. SNMP loop unchanged.

DeviceTemplates: at most 100 versioned data-only setup snapshots, 100 new devices
per preview/apply. Admin/CSRF and session-bound one-use confirmation; revision,
age, credentials and inventory rechecked. Create-only, no silent overwrite or
future inheritance. Store vault references; reject original URL credentials
before retargeting. Matching-host URLs follow the new device; others stay fixed.
Uncertain insert outcomes require review instead of automatic retries.

Sites: one site owner per service-check device, one installation per pairing,
scoped HTTPS bearer, token hashes only, generation rotation, bounded validated
results and ordered acknowledgements. Result insert + sequence high-water are
transactional; retries do not duplicate history. Original observation times
survive replay. Stale data never becomes current Up. Central/manual checks
do not duplicate assigned work. Off/paused sites retain assignments; explicitly
release ownership to return checks to the server.

site_agent.py supports TCP/UDP/HTTP/TLS only. Remote SNMP/SSH/config collection
is not implemented by this agent. Spool limit: 10,000 pending checks / 100 MiB DB,
with separate SQLite journal headroom. Full spool pauses checks and counts
missed intervals. Backlog sends promptly in bounded batches. HTTPS/DNS and check
processes have deadlines, redirects are refused, TLS verified. A 120-second
central authorization lease bounds offline collection. The server rejects Off
within the shared policy cache period (up to one second); an offline agent stops
by lease expiry. netconfig-site.service is
shipped but never automatically enabled/preset.

HASupervisor reuses existing PostgreSQL identity/scheduler session fences.
Nodes in separate failure domains must prove a shared NetConfig data directory
using current instance heartbeat files. Loss of DB ownership, storage identity
or heartbeat freshness blocks scheduling. An already-verified survivor may take
a released scheduler lock. Node-local NETCONFIG_NODE_ID / NETCONFIG_FAILURE_DOMAIN
override shared settings. NETCONFIG_HA_STANDBY=1 prevents standby work while Off.
The first shared Features save records a designated primary; management can
select the current node. Off prevents other nodes from scheduling, even if the
standby environment flag was omitted. Restart Web services after enabling. DB replication/failover and
HTTPS load balancing remain external; browser sessions remain node-local.
This is scheduler HA, not automatic DB failover or seamless session migration.

Lazy tables: device_setup_templates; site_collectors; site_device_assignments;
PostgreSQL optional_feature_controls and optional_ha_owner. No per-result receipt table, new NetFlow
fields, device-writing authority or live history operation. Existing seven-day
detail / thirty-day daily history remains. State IMPLEMENTED_TESTING_DEFERRED.
AlmaLinux systemd, actual remote sites, real PostgreSQL/node failover and
cross-host shared-storage qualification: NOT_RUN.

Source root C:/Users/mattlai/Projects/netconfig. No Git, RPM build/version bump
or production data changes. Existing delivered 67.16 RPM remains unchanged.
Route-ageing line loss (Finding 1) and sidebar contrast (Finding 2) remain open.
Setup/limits: [OPTIONAL_FEATURES.md](OPTIONAL_FEATURES.md).
Validation: final focused feature, SSH, Web workflow, HA, retention and source
hygiene run: 144 PASS. Earlier full Windows attempt: 999 PASS, 24 SKIP,
31 FAIL, one Git-index test deselected, two collection modules excluded.
Three failures in that attempt (new URL validation, test formatting, metadata
drift) were repaired/rechecked. The remaining 26 POSIX/permission/shell
incompatibilities are not Linux PASS; two unchanged baseline expectations
still refer to 24-hour flow history and a hardcoded installer sample release.
Those are not declared fixed or silently skipped as product success.
Missing SSH dependencies were installed only in a temporary directory; final
legacy RSA tests passed with Paramiko 4.0.0 / cryptography 51.0.0.
Ruff PASS; legacy selftest ALL PASS. Final shared-policy fail-closed check:
7 PASS (overlaps the 144-case run). Source compilation and future payload-input
inspection PASS; 142 prospective payload entries include the disabled optional
site unit and operator guide. No RPM was emitted. Delivered 67.16 SHA-256 remains
5cc2d4dfa67dadbd73f2bd756b209ce77233fb5cab3d24ef2253f4ef637a3871.
Source metadata regenerated and checked after the documentation update.
No full Linux/multi-node/live qualification is claimed.

## Endpoint trunk filtering — 2026-12-03 source after 67.16

Approved scope: add the discussed per-device/port trunk-MAC candidate filter,
retain collected evidence, support all-data view and AP/server exceptions.
Finding 1 (one-hour route ageing hides lines) and Finding 2 (sidebar category
contrast) remain open; this task did not authorize/implement those repairs.

endpoint_ports.py recognizes explicit saved-config trunk mode for Cisco
IOS/NX-OS, Arista and Aruba CX, including configured port-channel/LAG members.
It does not infer trunk from Access mode, absence of LLDP, MAC counts, Cisco
allowed-VLAN lines alone, or classic ProCurve LAG terminology. Unknown or
unsupported formats retain observations and permit manual excluded ports.
Parsing reads current.cfg, never contacts devices and caches only normalized
port rules by platform/file identity; raw config/secrets are not cached.
Config changes invalidate cached rules.

EndpointPortFilters settings persist per-device exclude/include lists under
endpoint_port_filters. Interface aliases are normalized. Explicit ifindex:
keys remain separate from bridge-port numbers. Include exceptions win across
name/index aliases, but never override existing neighbor-facing transit
evidence. Save is protected by manage_devices permission and common CSRF
validation, audits the action and uses the existing atomic settings writer.
No new database schema or device-write operation is introduced.

Correlation removes matched trunk/uplink observations from candidate sets,
retains them as transit with trunk_filtered/filter_reason provenance, and
does not alter the source MAC/ARP tables. API/CLI retain all observations.
Web visibility is separate: /endpoints and the device MAC view hide trunk-only
observations by default, expose Show trunk MACs, and retain per-device/global
behavior. Matching CSV results obey the selected visibility and preserve
transit provenance. Device toggle keeps #tab-addresses after reload.
An empty filtered result explains how to reveal saved records, not a false
instruction to poll again. No unknown port is promoted to proven direct.

Validation: 154 related endpoint/evidence/topology/Web regressions passed
(including the initial 20 trunk cases). The final 22 trunk/API/settings cases
passed; these overlap that earlier run. A final 25-case trunk/hygiene run
passed, plus the subsequent empty-result HTTP case. Six headless Edge
mouse/form/CSV/exception/device-tab/phone-viewer workflows passed with zero
page errors. Ruff and legacy selftest passed. Browser QA caught an ARP/MAC
tab-reset issue; the toggle now preserves the fragment. Browser fixtures,
screenshots and results:
C:/Users/mattlai/AppData/Local/Temp/netconfig-trunk-browser-l4orj51c.
No live switch, AlmaLinux or PostgreSQL qualification is claimed.

Source root remains C:/Users/mattlai/Projects/netconfig. No Git operations,
new RPM/version bump, production data changes or automatic deletion. The
delivered 67.16 artifact remains unchanged and does not contain this source
update. Regenerate/verify a newer RPM only when requested.

Syntax references:
https://www.arubanetworks.com/techdocs/AOS-CX/10.07/PDF/5200-7850.pdf
https://www.cisco.com/c/en/us/support/docs/smb/switches/cisco-small-business-300-series-managed-switches/smb5653-configure-port-to-vlan-interface-settings-on-a-switch-throug.html

## Release 67.16 upgrade RPM — 2026-12-02

Delivery verification completed: two builds are byte-identical; the
independent verifier reports zero errors. All 111 packaged Python files compile;
payload-based HTTP checks return 200 for sign-in, Devices, Combined and Layer 3.
Sign-in/footer show 2.0.0-67.16.el10. The packaged Devices/Combined checks confirm
compact cards, connected networks in device details and visible next-hop lines.
Packaging/retention/version regression: 29 PASS. Prior topology/card regression:
107 PASS. Browser interactions: 7 PASS. Legacy selftest: ALL PASS.
Artifact checksum and exact source bindings are in the external dist report.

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

## Combined topology / FortiGate corrective — 2026-12-02 source after 67.15

User approved removing directly connected subnet nodes from the Combined
canvas and investigating the supplied FortiGate static-route configuration.
Underlying collection, persistence, resolution, API and presentation were
traced together; this is not a display-only workaround.

- Normalize FortiOS VRF 0 to default in interface/active/config parsers and
  when building graphs from older persisted observations. Keep nonzero VRFs
  isolated. Existing stored route proof is not upgraded without recollection.
- Read FortiOS outgoing interface before optional age/[priority] fields;
  accept selected-route *> markers. Enabled fixed forwarding routes alone
  can establish configured intent. Reject malformed subnet masks rather
  than silently converting them to /0.
- The supplied full-option config parses default -> 118.143.135.81 via wan1
  and 192.168.16.0/21 -> 192.168.0.171 via EH, including EOF without final
  next/end. Matching collected active routes persist CONFIGURED_STATIC /
  CONFIRMED with hashed evidence references. Config alone creates no active
  route, and unknown gateways create no invented managed/physical adjacency.
- Combined filters SUBNET/DIRECTLY_CONNECTED from its canvas only, retaining
  raw API/evidence. All resolved next-hop chords remain visible by default,
  including shared-subnet routes. Layer 3 and Physical behavior are preserved.
- Connected network details (prefix/interface/address/VRF/freshness) use
  escaped data attributes, a single fixed textContent tooltip, native-title
  fallback, keyboard/Escape and touch tap. Drag/pan/zoom remain supported;
  suppress post-drag hover reopening until the pointer leaves.
- Combined layout key is v3-combined; existing Physical/Layer 3 v2 positions
  are preserved. This prevents prior subnet-node arrangements masking the
  diagram change. Route-line titles now include destination prefixes.

Validation: 107 targeted topology, collection/persistence/API/HTTP, route
intelligence/planning, endpoint evidence and compact-card regressions PASS.
Seven headless Edge mouse/keyboard/touch/drag/theme/view cases PASS with zero
page errors or external requests. Browser evidence uses simulated interface
addresses, not assertions about the user's actual WAN address; fixture,
screenshots and result are at:
C:/Users/mattlai/AppData/Local/Temp/netconfig-combined-browser-7pvqeqm6.

An early browser run caught and led to correction of post-drag tooltip
reopening; a later harness theme-locator timeout was corrected. Selected-route
test fixture newlines were corrected and negative parser cases now require
a valid enabled control case, so empty parsing cannot give a false PASS.

No new RPM/release bump, Git operation or live device/database action. The
delivered 67.15 RPM does not contain this update or the preceding compact
Devices source update. Preserve both and the 7-day detail / 30-calendar-day
daily-summary history policy. Next packaging must use a newer Release and
verify the actual new payload; no live AlmaLinux qualification is claimed.

Reference for default VRF identity:
https://docs.fortinet.com/document/fortigate/7.6.3/administration-guide/752950

## Compact Devices cards — 2026-12-02 source update after 67.15

The user approved smaller PRTG-style Devices cards with details on hover.
Devices now uses 94 px desktop / 98 px phone cards, a responsive denser grid,
two-line names, state, address and a compact open-alert indicator. Existing
bulk checkboxes remain independent. Complete names, device types, saved check
time, management/config status, SNMP name/state, alert links, Collect and
permission-gated Credentials are stored in inert per-card templates.

One modeless floating dialog, appended outside the clipped device groups,
shows details on mouse hover. The ellipsis button pins it for keyboard/touch;
Escape/close/outside click dismiss it. Tab enters/exits the dialog without a
focus trap. Position is bounded to the viewport and responds to scroll/resize.
The details never reveal saved secrets and never initiate device collection.
Explicit Collect continues through the existing CSRF-protected task workflow.

Opening details or using a focused grid control defers live-grid replacement;
a second check after an in-flight response prevents replacement mid-action.
Deferred refresh uses an outer-scope function binding, verified in a real
browser after an initial scope error was corrected. Search/status filters,
group collapse, role checks, mixed device types and selected-device state
retain their existing behavior. Source status/freshness logic is unchanged.

Validation: 119 existing HTTP/workflow regressions passed. The four new compact
card HTTP tests passed after correcting a test that mistakenly counted a CSS
selector as a real checkbox. Headless Edge passed ten mouse/keyboard/touch,
dark-theme, viewport, permission, refresh and explicit-collection checks with
zero page-script errors or external requests. Screenshots and fixture/result
scripts are at the isolated temporary path
C:/Users/mattlai/AppData/Local/Temp/netconfig-compact-browser-bu4qa0h2.
Changed-file Ruff and final script syntax checks passed. Legacy selftest is
ALL PASS; 11 final new-card/hygiene/metadata checks passed (overlapping prior
coverage). Source metadata was regenerated after these notes.

This is source-only after the delivered 2.0.0-67.15.el10 artifact. No new RPM,
package-version change, Git operation or production DB action was performed.
The existing 67.15 artifact/checksums are preserved and do not contain these
compact cards. Preserve seven-day detail / thirty-day daily retention.

Continue from this implemented presentation, not the previous large card layout.
The actual source root remains C:/Users/mattlai/Projects/netconfig. If a new RPM
is requested, select a release newer than 67.15 and regenerate/verify that
artifact; do not claim the old 67.15 payload includes this source update.
The separate cleanup-progress CLI/API remains absent; no progress feature was
added in this UI change. Latest user-reported production page statistics were
93.49 GiB reusable and 281.47 GiB in use; these are not a job-completion percent
and are not filesystem free space.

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

## Seven-day detail and thirty-day daily summaries — 2026-12-01

The earlier seven-day-only draft is superseded. Monitoring keeps seven rolling
days of detail, then one daily summary per measurement/identity through thirty
UTC+8 calendar days, including today. Oldest summary day = UTC+8 midnight today
minus 29 days. Missing periods are never fabricated or treated as healthy.

Scope: Sensor observations/transitions, interface samples, monitor results,
streaming telemetry, and optional PostgreSQL interface/flow history. Inventory,
current state, users, Vault, configuration archives, incidents, approvals and
audit evidence are excluded from automatic monitoring expiry. Explicit object
deletion retains its meaning; telemetry subscription deletion removes its
daily summaries too.

A single-device SNMP poll refreshes only that device plus two global endpoint
summary Sensors; it no longer rewrites the inventory. Real unchanged samples
are retained so flat curves still have observations. Independent maintenance
runs when collection is idle/off. Short transactions save/merge a daily summary
and delete precisely the same source batch together, or roll both back.
PostgreSQL uses dedicated transactions and per-kind advisory locks. Raw and
summary reads enforce their age limits even if cleanup has a backlog.

Daily statistics include numeric count/sum/min/max and weighted average,
state/value counts, first/last timestamps and latest bounded textual values.
Null/non-numeric values do not become zeros. VPN keeps up/down counts and
fraction-up average. Counts are observations, not measured downtime or proof
of coverage. NetFlow daily history is bytes/packets/records per exporter;
it cannot reconstruct individual connections or exact hourly throughput.

Devices links to Daily history · days 8–30. SNMP has daily-average curves and
min/max tables. Traffic adds Daily history. Existing Sensor detail remains
bounded newest 60/50 points; seven-day storage does not mean every graph plots
seven days. Settings fixes detail at seven days / 168 hours; the visible live
SNMP window is separate and legacy larger settings cannot extend retention.

SQLite cleanup uses a separate connection and bounded batches, preserving
sign-in responsiveness. Below 2 GiB local free space, high-volume Sensor
observations pause; current state and rare transitions remain for alert
generation. This does not measure a remote PostgreSQL disk. Runtime DELETE
reuses SQLite pages; it does not automatically shrink the existing 375 GiB file.

Validation: 267 related source tests passed, one real PostgreSQL test skipped
(no isolated NETCONFIG_TEST_FLOW_PG_DSN), four qualification/Windows-mode cases
deselected. After the last compatibility guard, 55 overlapping focused tests
passed. Legacy selftest ALL PASS. This is not full-suite, live PostgreSQL,
375 GiB rebuild, AlmaLinux or production qualification.

No RPM build, package bump, Git synchronization or live DB modification.
Existing dist artifacts predate this source update.

Continuation: preserve the November operator workflow. Offline maintenance
tool: opt/netconfig/rebuild_history.py, copied automatically by both current
RPM build paths. Package remains 2.0.0-67.14 until packaging is requested.
A future build/deployment must verify the actual RPM, maintenance throughput,
permissions, WAL behavior and reader responsiveness on AlmaLinux.

Last reported production state, NOT remotely rechecked: installed 67.13,
Core SQLite about 374.96 GiB and about 23 GiB free after moving old recovery
data. Do not claim 23 GiB will fit seven days of the amplified old samples.
Stop the old audit and backup users before offline work. No production
rebuild has been performed. See packaging/README.md for maintenance boundaries.

## Approved 7+6 operator workflow — 2026-11-24

The user approved all thirteen items. Their implementation map is at the top of
DEVELOPMENT.md. The current source adds collection_operations.py,
web_operator_workflow.py and web_operator_assets.py. Read-only collection jobs
use the additive collection_tasks Core table and existing Manager methods.
The table is part of SQLite bootstrap and PostgreSQL schema projection.

Primary paths are Devices status/filter/selection, the sticky Device toolbar,
the Add/Edit save actions, Collection tasks, and Settings → NetFlow. Task
requests are session/CSRF protected, idempotent per owner/request key and checked
against current per-device permissions. Progress polling reads saved state and
does not extend the idle session deadline. Failed and unfinished work can be
retried explicitly. Manual checks on disabled devices retain their existing
behavior. HTTP/TLS errors flow through result detail, Sensors and Web display.
A copied Application uses the same retargeted URL for both Test and Save.

Final Windows source validation: 274 related regressions passed, one isolated
PostgreSQL test skipped because NETCONFIG_TEST_FLOW_PG_DSN was not configured,
and seven qualification/runner/POSIX-mode tests were deselected. This is not a
full-suite or live qualification claim. All 17 headless Edge workflow checks
passed with no page-script errors; browser probes used isolated fixture data.
Legacy selftest is ALL PASS. Node syntax checks passed for all three console
scripts; the changed runtime/test files passed Ruff. The two line-ending hygiene
checks passed. Release metadata is regenerated and checked after these notes.
No Git commands, RPM build, version bump or live deployment was performed.

Preserve this completed 7+6 implementation. The next deployment step, only if
requested, is package identity selection, RPM packaging and live
AlmaLinux/PostgreSQL/vendor qualification. Do not redo the workflow baseline or
treat this source validation as deployment evidence. The detailed behavior and
acceptance scope are in DEVELOPMENT.md, WEBGUI.md and DATA_MODEL.md.


## UI workflow findings recorded — 2026-11-24

Historical planning record, superseded by the approved 7+6 implementation
above. DEVELOPMENT.md retains the original seven findings and their implementation
map. Preserve the November 23 NetFlow verdict and audit corrections below.


## NetFlow verdicts and audit follow-up — 2026-11-23

The History test now uses saved settings and the same saved Vault password as
background NetFlow. Unsaved connection/password edits must be saved first. The
test prepares the interface and flow tables, then uses the real flow insert SQL,
reads back its probe and checks delete permission. Probe DML is rolled back so
it does not appear in traffic history. A successful check does not replace the
live worker counters as evidence that actual traffic is being saved.

Background write, read, exporter-list and cleanup failures have a shared safe
verdict with an operation stage, SQLSTATE when available, cause and operator
action. Password-needed failures distinguish a locked Vault from a missing
password. Other verdicts cover authentication, database access/name, schema,
permissions, read-only connections, locks, timeouts, DNS/TLS/network failures and
server capacity/availability. Unknown failures stay explicitly unclassified.
Connection strings, passwords and arbitrary driver error text are not displayed.
Retry buffering and the 24-hour retention policy remain in place.

Changes Off gates change tabs and actions while Operations overview, Network
Intelligence, Telemetry, Device Models and HA/DR remain accessible. Operations
has an independent Collection navigation entry. The incident-to-change workflow
requires both Incidents and Changes. Concurrent Vault password requests return
a busy response with HTTP 409 without consuming a failed-password attempt.
The shared incorrect-password throttle remains HTTP 429.

.gitignore has explicit LF attributes and LF bytes. Source metadata is regenerated
and checked after this entry and patch.md are finalized. Windows focused
regressions passed 150 tests, with one real-PostgreSQL integration test skipped
because NETCONFIG_TEST_FLOW_PG_DSN was not configured. Legacy selftest is ALL PASS. Real PostgreSQL and live
AlmaLinux qualification remain pending. Final Operations/hygiene/release-metadata regressions passed 42 tests, with
three Git/POSIX-mode checks excluded on Windows. This is a source update after 67.14.


## Branch Features work merged into workspaces — 2026-11-19

See PATCH-20261119-01. `workspaces.py` is the single policy for optional areas;
`features.py` is only a helper over it (`enabled`, `mode`, `off_message`). Do not
add separate on/off settings for an area. The turned-off page is
`Console._workspace_off`.

## Security and operator audit repairs — 2026-11-15 source update

The saved-credentials action decrypts only for its current request and keeps the
shared Vault lock state. Both Web master-password entry points share a throttle
and audit failed or throttled attempts. Background Traffic, monitoring trend
and SNMP series requests validate the existing session without renewing it.

Traffic shows a neutral memory-only status when no history database is set and
distinguishes real read, write, cleanup and record-loss conditions. Device cards
and SNMP reachability use the same freshness rule as Dashboard: three poll
intervals with a one-hour minimum, or 24 hours for manual checks. Topology uses
an explicit connected-subnet colour in both themes.

Settings provides On, Hidden and Off for Alerts, Incidents, Changes and
external evidence integrations. Missing settings default to On. Legacy
visibility flags map to On or Hidden. Hidden workspaces reopen in navigation
when alerts, incidents or approvals are pending. Off blocks their console and
API actions, applicable CLI commands, alert delivery and external intake.
Dashboard shows pending approval counts even when Changes is Off.

This is a source update after 67.14. The separate Features commit mentioned in
the audit was not available in the local source tree. Existing GitHub Actions
pytest coverage is complemented by a source metadata check.

Windows validation passed 221 focused regressions. The broader run had 851
passed, 33 failed, 14 skipped and 1 deselected. The failures came from POSIX
file permissions, direct shell execution, or symlink operations on Windows.
The Git index check and the POSIX resource benchmark were excluded locally.
Live AlmaLinux and PostgreSQL qualification is pending.

## Release 67.14 Devices, Traffic and displayed package version — 2026-11-12

Devices uses clickable cards in the same style as Compliance. Each device
appears once, with badges for all its types. The card reads the latest saved
results for the device's currently configured TCP/UDP and HTTP checks. An
open TCP port can show Up without SNMP. Mixed success and failure shows Needs
attention. An ambiguous UDP response does not count as Up. Scheduled results
older than three poll intervals (minimum five minutes) do not count as current.
SNMP status remains visible on managed devices. Advanced collection profiles
and inspection remain under Collection settings on Network device pages.

Traffic updates the data and controls in place, retaining the active view, time
range, exporter and filter. Updates run every 20/30/60/120 seconds across the
four time ranges and pause for a hidden tab or unapplied filter edits.
Destinations can request reverse DNS for its displayed results using the
existing bounded worker queue. The page shows available names on refresh.
Throughput is compact and saved history shows Retention: 24 hours, with concise
notices for incomplete results.

The login page and authenticated footer share the version from the RPM payload.
Both the spec and offline builder write it from the package Version and Release,
including the distribution suffix. The 67.14 RPM shows `2.0.0-67.14.el10` on
both screens and upgrades 67.13.

Validation: 15 focused localhost HTTP regression cases, a Node check of refresh
scheduling and manual lookup, the Windows source selftest, and an independent
verification of the version read from a disposable helper RPM passed. No live
AlmaLinux install, live PostgreSQL or browser visual check was performed.

Delivery: `dist/netconfig-2.0.0-67.14.el10.noarch.rpm`. Two unsigned helper
builds at source epoch `1794441600` were byte-identical and passed independent
verification. SHA-256
`7ad975cd901542d8b5d1f6f90d582e087608be1cd0fed5518e5afe88f92d9880`.
The packaged runtime served sign-in, Devices and Traffic over localhost.
Both sign-in and the authenticated footer matched the RPM header at
`2.0.0-67.14.el10`, and a saved TCP/25 result produced an Up card.

## Release 67.13 confirmed static route topology corrective RPM — 2026-11-11

The former resolver treated every active route as route-table evidence and
could not tell configured static intent from OSPF/BGP learning. Normal
configuration collection now passes its already validated running-config into
the L3 collector. Supported IPv4 static syntax is normalized, matched to active
routes by VRF/destination/next hop (and interface when both sides provide one),
and persisted with additive `route_origin`, `route_confidence` and
`config_evidence_ref` fields. The evidence reference hashes normalized route
identity; raw configuration text is not stored in the L3 tables.

A match is `CONFIGURED_STATIC / CONFIRMED`. Dynamic protocols are
`DYNAMIC_LEARNED / OBSERVED_CURRENT`; active static routes lacking config
proof are `OBSERVED_STATIC / OBSERVED_CURRENT`. The graph/API/Web UI carry
those fields separately from next-hop identity. Therefore a configured static
route resolved through a unique on-link inventory Host/IP remains confirmed,
while that peer identity still reports its own medium confidence. Duplicate
Host/IP, off-link, cross-VRF and stale cases still fail closed.

Focused validation PASS covers Cisco config parsing, manager collection,
additive SQLite migration and PostgreSQL schema projection, confirmed-static
collection through DB/graph/REST/Web, dynamic and unconfirmed-static negative
cases, exact-interface resolution, shared transit subnets, ambiguity/cross-VRF,
and off-link/duplicate rejection. Legacy selftest is ALL PASS. The maintained
pytest runner was invoked but full pytest is NOT_RUN because pytest is absent
from this Windows Python. Package identity advances to `2.0.0-67.13.el10` so
`dnf upgrade` replaces 67.12. Offline artifact verification remains distinct
from live AlmaLinux/device qualification; no Git operation is performed.

The final unsigned offline-helper RPM is
`dist/netconfig-2.0.0-67.13.el10.noarch.rpm`. Two builds using source epoch
`1794384000` are byte-identical and independently pass RPM structure,
metadata, mode, dependency, scriptlet and packaged source-byte verification.
RPM SHA-256 is
`2badc97c4d44743fd3894effb30d6f1f1f75ec230c4ca352dff9d922dbe92f7c`;
payload SHA-256 is
`5aea107168437fe9258a6353058d5c87adcd987f517f93e72f0c1b5fab78f907`;
the payload has 118 entries and the RPM is 573836 bytes. The first attempted
build used an invalid `67.13el10` release tag and was rejected by the verifier;
it was overwritten and is not the delivered artifact. Live qualification
remains `NOT_RUN`.

## Post-67.12 same-subnet next-hop resolution repair — 2026-11-11

The 67.12 display-only option did not solve the user's deployment because the
saved graph reported zero resolved next-hop edges. The underlying resolver is
now repaired. Existing unique fresh same-VRF interface-IP matching remains the
highest-confidence source. When that evidence is absent, a next hop may resolve
to a unique managed Network-device Host/IP only when fresh connected
route/interface evidence proves that the address is on-link from the source
device in the same VRF. The new state is `INVENTORY_HOST_ON_LINK` with medium
confidence and an explicit connected-prefix explanation. Duplicate Host/IP,
off-link, cross-VRF and stale-evidence cases continue to fail closed.

The graph/API now returns resolution detail and per-source counts; the L3 Web
evidence table shows confidence and resolution evidence. The existing shared-
subnet display option can therefore draw a real purple next-hop edge instead of
only changing a presentation filter.

Validation reproduces the original Cisco CLI collection path using
`show ip interface brief` plus `show ip route`, persists the connected and
static routes, converts the former unknown gateway into one managed next-hop,
and verifies graph, REST API and rendered Layer 3 canvas output. Seven focused
assertions PASS: exact interface resolution, transit subnet, cross-VRF/
ambiguous rejection, stale rejection, original Host/IP fallback through API/UI,
off-link/duplicate safety and raw CLI collection. AST parse PASS for the three
changed Python/test files; legacy selftest ALL PASS. Full pytest remains NOT_RUN
because pytest is absent from the Windows Python. This is source-only after
67.12; no version/RPM/generated metadata/SBOM/Git or live-device qualification
change was performed.

## Mandatory implementation-depth rule — 2026-11-11

The user added the following highest-priority development rule:

**修改不能只修表面, 底層邏輯要跟著修改一併同步改。**

Future fixes must validate the complete collection/data/resolution/API/UI path
and reproduce the original failure condition. A presentation control alone is
not completion when its required backend state cannot be produced. This update
changes Markdown only; it does not modify source, tests, RPM identity, generated
metadata/SBOM or Git state.

## Release 67.12 shared-subnet next-hop display corrective RPM — 2026-11-11

The user explicitly required deployments that route between devices on the same
production subnet to retain directional next-hop lines. Layer 3 and Combined
topology now expose **Show next-hop lines on shared subnets**. The default still
suppresses the redundant canvas chord; enabling the option retains the connected
subnet edges and adds the purple next-hop line with direction, next-hop address
and outgoing interface. The query choice survives topology-tab, stale-evidence,
FDB and unconnected-inventory navigation. Physical topology ignores the option
but preserves it when returning to Layer 3 or Combined.

Validation: final AST parse PASS for `web_ui.py` and the focused test file;
four direct focused assertions PASS, including two real loopback HTTP requests
that verify the default-hidden and explicitly-visible canvas states. Full pytest
is NOT_RUN because pytest is absent from this Windows Python. The change is
assigned package identity `2.0.0-67.12.el10`; live-device qualification remains
deferred and no Git operation is performed. Exact offline artifact evidence is
recorded here after the deterministic package gate.

The final unsigned offline-helper RPM is
`dist/netconfig-2.0.0-67.12.el10.noarch.rpm`. Two builds using source epoch
`1794355200` are byte-identical and independently pass RPM structure, metadata,
mode, dependency, scriptlet and packaged source-byte verification. RPM SHA-256
is `28ac2b937bc72bcc77cdd22a54ec5675b802396a2b56856a542ef3ccb6e3fa4f`;
payload SHA-256 is
`0dbf362a43fbfebf34467fa75285414987fa94af0a4c89d598ac067ae60aa314`;
the payload has 118 entries and the RPM is 569765 bytes. Live AlmaLinux
DNF/systemd/SELinux and representative-device qualification remain `NOT_RUN`.

## Release 67.11 operator UI and layered topology corrective RPM — 2026-11-10

Explicitly authorized source work is complete for the requested operator UI
batch. `/traffic` now uses Now/5-minute/1-hour/24-hour windows, renames
Conversation to Connection (the old query value remains compatible), and never
returns raw rows on an unfiltered summary. Entering an IP/service filter adds a
separate Raw records tab whose rows are server-filtered.

On Devices, administrators can follow a Credentials link to the individual
device and enter the Vault master password. The server resolves only that
device's stored SSH/Enable/SNMP references; arbitrary reference input is not
accepted. Reveal is admin-only, CSRF-protected, separately rate-limited,
audited without values, HTML-escaped and returned with no-store headers. Values
exist only in that POST response; a normal reload hides them again.

Settings → Optional workspaces independently controls Alerts, Incidents and the
whole Changes navigation group. All three default off for installations without
explicit values. Turning them off hides navigation, dashboard shortcuts, Devices
alert columns and Search results while retaining existing records and direct
bookmarked pages. Compliance is removed from Changes and is an independent,
always-visible group. Its landing page is now one widget per audited device;
the complete control/evidence/remediation table is rendered only for the selected
device.

Device Overview Monitoring trends now refreshes its HTML fragment automatically
at a bounded 5–60 second interval, pauses while the browser or Overview tab is
hidden, and reads only saved Sensor observations. It never starts an SNMP poll.

These changes and the post-67.10 layered topology rework are assigned package
identity `2.0.0-67.11.el10`; exact offline artifact evidence is recorded at the
end of this section after the deterministic package gate.

Validation: legacy selftest ALL PASS; AST parse PASS for nine runtime files and three changed test files;
direct no-network checks PASS for navigation/Settings persistence, traffic raw
filtering and legacy alias, Vault denial/success/one-response behavior,
Compliance summary/detail, and auto-update graph rendering. Python compile PASS
for the principal runtime set before the final graph change, followed by AST
validation of the final bytes. Full pytest is NOT_RUN because pytest is absent
from the current Windows Python; loopback HTTP smoke is also blocked by the
Windows tool permission profile. Live AlmaLinux/device qualification remains
deferred and no Git operation was performed.

The final unsigned offline-helper RPM is
`dist/netconfig-2.0.0-67.11.el10.noarch.rpm`. Two independent builds using
source epoch `1794268800` are byte-identical. Independent verification passes
RPM structure, metadata, file modes, dependencies, scriptlets and packaged
source-byte identity. RPM SHA-256 is
`d4c51c7c95a3efe69522974f31d67fa49d03ae342f9b163a006b515a8851c7e1`;
payload SHA-256 is
`e450e0e37aae29bbf58dbe9c772feedb3e096b96cf7101bb3e416becdf4205fd`;
the payload has 118 entries and the RPM is 569383 bytes. This does not replace
AlmaLinux 10 DNF/systemd/SELinux or representative live-device qualification.

## Mandatory user approval before every file-change scope — 2026-11-09

The user has withdrawn implicit/autonomous write authority. From this point on,
an AI may inspect and explain the workspace read-only, but may not create,
modify, delete, rename, move, format or regenerate files without explicit
current-conversation approval for that specific scope. "Study", "review",
"diagnose", "check", "compare" and "pick up" are not edit approval. Building
an RPM, archive, report, manifest, SBOM or other generated artifact is also a
file change and requires approval. A direct implementation/fix/update/build
request authorizes only the files and outcome reasonably necessary for that
request; approval expires when that task is complete. If unclear, list the
intended files/categories and ask before writing. Git remains separately
prohibited unless explicitly authorized for the current conversation.

This documentation-only policy update was explicitly requested by the user. It
does not authorize or perform source, test, package, metadata/SBOM, artifact or
Git changes. Because JSON release metadata was not part of the approved Markdown
scope, it was intentionally not regenerated in this pass.

## Post-67.10 topology model and layout rework — 2026-11-09

The user explicitly authorized a second topology implementation after confirming
that the 67.10 RPM looked unchanged. This change is now assigned to the 67.11
corrective package. Physical truth and forwarding reachability have separate graph keys:
`physical_edges` contains only managed LLDP/CDP adjacency, while
`reachability_edges` contains FDB/MAC evidence. The compatibility `edges` union
remains for API consumers. Reciprocal LLDP rows and parallel observations are
collapsed into one device-pair edge with explicit port-pair/link-count evidence;
reciprocal FDB and next-hop evidence remains as full evidence rows but becomes
one canvas line. When two routers already share a connected-subnet node, the
redundant direct next-hop chord is omitted from the canvas entirely.

Physical, Layer 3 and Combined now use deterministic component/layer placement
instead of the former circle. Their browser-local layout keys are isolated as
`netconfig-topology-layout-v2-physical`, `-l3` and `-combined`, so stale v1 drag
coordinates cannot make the new result look unchanged. Lines have separate
semantics and labels: green LLDP/CDP with both ports, blue directly-connected
subnet, purple dashed resolved next-hop with direction/interface, and optional
yellow dotted FDB reachability. Subnet nodes are visually distinct. Fresh
prefix-bearing interface evidence creates connected-subnet edges independently
of a repeated connected-route row; normal Cisco route output still supplies the
connected prefix when `show ip interface brief` omits its mask.

Validation on the final source: five changed Python/test files compile; legacy
selftest is ALL PASS; seven direct topology assertions PASS (FDB classification,
observed-over-FDB precedence, reciprocal LLDP/FDB/next-hop visual de-duplication,
shared-subnet chord suppression and the two-router `10.1.1.4/30` transit case);
three focused HTTP test functions
PASS across Physical/L3/Combined default and opt-in paths. Full pytest is
NOT_RUN because pytest is absent from this Windows Python. Live AlmaLinux/device
qualification remains deferred. Installed 67.10 does not contain this rework;
67.11 does. No Git action was performed.

## 67.10 topology diagram truth/clarity corrective RPM — 2026-11-06

The source tree after packaged Release 67.9 no longer presents every learned
FDB/MAC path as if it were a physical link.  Physical topology now defaults to
confirmed managed LLDP/CDP adjacency only.  Inferred FDB/MAC reachability is
retained in storage and the read-only topology API, remains available in a
collapsed evidence table, and can be explicitly enabled on the canvas; it is
labelled as reachability, not adjacency.  Devices with no visible topology
evidence are hidden from the canvas by default and can also be explicitly
enabled.

Layer 3 now hides evidence-free inventory islands by default.  Combined uses
the trusted physical/L3 layers by default and exposes FDB paths only through the
same opt-in control.  Stale-route behavior, downstream-impact traversal and all
device collection behavior are unchanged.  Page rendering still performs no
device I/O, and the underlying graph/API contract still returns full evidence.

Validation: syntax compilation PASS; legacy selftest ALL PASS; four focused
HTTP/API topology assertion functions PASS by direct execution, covering FDB-
only default/opt-in behavior, API retention, confirmed LLDP default display,
L3 inventory-island filtering and Combined FDB opt-in.  Full pytest and Ruff
remain NOT_RUN in this Windows Python because those modules are absent.  The Web
footer now uses the package identity source and displays `NetConfig
v2.0.0-67.10`; its focused HTTP assertion passes.  Seven direct release identity,
metadata/SBOM and installer assertions pass.

Package identity advances from 67.9 to 67.10 so DNF treats it as an upgrade.
Two offline-helper builds using epoch 1793923200 are byte-identical and pass the
independent RPM structure/metadata/mode/dependency/scriptlet/source-byte verifier.
RPM SHA-256 is `298ce372fcac1d7814d1301a4d9aa45774d65360fa615567a3e5f1cdbd3054fd`;
payload SHA-256 is `0661b69e2e555b282a0ddf5e049d00298ef2d39782e94342bec0f7c6da0b8cb4`;
the RPM contains 118 payload entries and is 561016 bytes. Delivery is
`C:\Users\mattlai\Documents\ChatGPT\dev project\netconfig-rpm-67.10\netconfig-2.0.0-67.10.el10.noarch.rpm`.
It is unsigned/offline-verified; canonical AlmaLinux DNF/systemd/SELinux and
representative live topology qualification remain NOT_RUN. No Git operation or
R68 promotion was performed.

## SNMP monitoring trends source update — 2026-11-06

The source tree after Release 67.8 now presents useful SNMP vendor-profile
measurements as grouped operational charts instead of one long row per value and
one separate 50-row history table per measurement.  CPU overall, processor cores
and VDOM CPU share one multi-series chart; memory, sessions/rate, temperatures,
fans, disk usage and other numeric measurements are grouped by purpose.  FortiGate
VPN tunnel states render as per-tunnel Up/Down history.  Missing periods remain
gaps and opening a page never polls the device.

The Device Overview now places persisted monitoring trends before device metadata.
Network devices select VPN tunnel (falling back to VPN-up count), CPU and memory.
System devices select CPU, memory, disk and temperature.  A chart is omitted when
that evidence does not exist; no unrelated substitute is invented.  Application-
only devices remain outside the SNMP path.  The full SNMP page puts Vendor
monitoring near the top, keeps text/status values compact and moves individual
measurement rows plus raw 50-value history into advanced disclosure.

Implementation adds one bounded multi-Sensor history query (100 keys maximum,
400 points per key maximum) to avoid one database query per chart line.  Python
compile PASS, legacy selftest ALL PASS including Application-only and System-only
regression, and a focused HTTP smoke PASS for Network/System selection, grouped
CPU series, collapsed history and bounded history reads.  Ruff and the full
pytest suite are NOT_RUN in this Windows Python because those modules are absent.
The correction is packaged as the unsigned offline-helper RPM 2.0.0-67.9. Two
independent builds are byte-identical and the independent RPM structure,
metadata, mode, dependency, scriptlet and source-byte verifier passes. RPM
SHA-256 is `132773fe3d63a2f331061ee8dd730a884f7389fd4472f5dc029af778f2680199`.
Canonical AlmaLinux DNF/systemd/SELinux and live-device qualification remain
NOT_RUN; no Git operation or R68 promotion was performed.

## Practical PRTG-replacement backlog recorded — 2026-11-05

`ROADMAP.md` now holds the canonical ten-part practical PRTG-replacement backlog:
generic multi-channel Sensors; dependency/root-cause suppression; inherited
object policy; controlled discovery/templates; availability/SLA; Remote Site
Collector; pause/maintenance schedules; configurable NOC views; notification
policy/channels; and a high-value Sensor catalogue led by Ping and read-only SQL.
This is documentation-only, unassigned v2.x direction, not MC-12 or a release
commitment.  No runtime/schema/package identity changed.

For the next monitoring correction, keep interface evidence/history for every
port but do not alert by default when an ordinary access port goes down.  Alert
only explicitly selected infrastructure interfaces, apply one policy to poll and
Trap input, confirm persistent Down/recovery, aggregate flapping, suppress child
noise when the device/upstream is unavailable, and evaluate interface errors by
counter delta/rate rather than cumulative non-zero totals.  These are recorded
requirements, not implemented behavior in this documentation pass.

The user clarified that NetConfig has been used in the real environment for a
long time.  Never interpret a missing formal `TESTED` label as "not used" or
"prototype".  Report actual operational use, retained formal evidence and the
verification state of newly changed bytes separately.

## 67.8 Enable credential precedence corrective — 2026-11-05

Live 67.7 testing passed SSH authentication and the legacy SHA-1 host-signature
stage, then failed at Cisco privileged mode despite the user having saved the
correct Enable secret. The defect was local: Web-managed device secrets can be
both `secret_ref` and `enable_ref`; `_creds_for()` loaded `enable_password`
correctly, then overwrote it with the same record's SSH login `password`.

- Enable resolution is now `enable_password` first, then the `password` field
  used by a separate password-only Enable vault secret, then the previously
  resolved value. No credential value is migrated, exposed or guessed.
- Same-record Web credentials, a separate secret with explicit
  `enable_password`, and the legacy separate password-only secret are covered.
- Failed base configuration collection now says route learning was not attempted;
  it no longer appends the misleading generic route-learning failure.
- Focused Enable/route/retained legacy SSH regression: 67 PASS; Python compile
  PASS. Package advances to 2.0.0-67.8 for upgrade from the live 67.7 test.
  Live privileged-mode success remains NOT_RUN for the new bytes; no Git or R68
  promotion.

## 67.7 legacy RSA SHA-1 verification corrective — 2026-11-05

The live AlmaLinux/Cisco test reached the isolated Paramiko backend but failed
during key exchange with `sha1 is not supported by this backend for RSA
signing`. This is the RHEL-family crypto-backend rejection of an otherwise
valid legacy `ssh-rsa` host signature, before password authentication.

- Only devices explicitly using Older-device SSH compatibility receive the
  fallback. Normal devices remain on system OpenSSH; no system crypto-policy,
  OpenSSL configuration or inventory default is changed.
- The fallback catches only `UnsupportedAlgorithm` from Paramiko verification
  and handles only the `ssh-rsa` signature identifier. Other RSA algorithms
  retain the backend result. PKCS#1 v1.5 decoding requires exact SHA-1
  DigestInfo, at least eight FF padding bytes and an exact full encoded block.
- Paramiko completes the host signature check before NetConfig checks or pins
  the managed known_hosts entry and before any password/private key is sent.
  Changed keys, malformed/tampered signatures and RSA below 512 bits fail.
- Focused compatibility regression is 23 PASS, including the exact restricted-
  backend exception, valid/tampered data, non-SHA-1 isolation, RSA 512/1024/2048
  loopback login, changed known_hosts and below-minimum rejection. Python compile
  PASS. The preceding merged baseline remains 868 PASS / 15 skipped; no new full
  suite or live success is claimed.
- Package identity advances to 2.0.0-67.7 for upgrade from 67.6. Status remains
  IMPLEMENTED_TESTING_DEFERRED until the exact RPM passes live Cisco/AlmaLinux
  installation, systemd, SELinux and device tests. No Git operation or R68
  promotion is part of this corrective.

## 67.6 RSA 512+ SSH compatibility — 2026-11-04

User requires one reusable older-device mode that supports RSA host keys from
512 bits upward, rather than adding one device/key length at a time. OpenSSH's
`RequiredRSASize` cannot lower its built-in 1024-bit floor, so opted-in devices
now use an isolated Paramiko 3.5 SSHv2 backend. Normal devices still use system
OpenSSH. No IP-specific rule or global crypto-policy change was added.

- Compatibility backend supports Paramiko 3.5's legacy KEX/cipher/MAC families
  and forces `ssh-rsa` signatures for the old RSA path. Live RSA key size is
  checked before credentials; 512+ proceeds and below 512 fails clearly.
- Managed known_hosts is loaded before authentication. Matching keys proceed;
  changed same-type keys always fail; `yes` rejects unknown keys; `accept-new`
  and explicit `no` pin unknown keys. Nonstandard ports use `[host]:port`.
- Password/keyboard-interactive and private-key authentication, CLI PTY and
  NETCONF subsystem channels share the existing command/trace/timeout interface.
  OpenSSH-only extra options fail clearly in this isolated backend.
- Actual loopback SSHv2 handshakes pass with RSA 512, 1024 and 2048 host keys,
  password auth, prompt and command execution. Changed keys and RSA below 512
  are rejected before password. Related regression retains normal OpenSSH mode.
  Final related suite: 99 PASS / 2 explicit Windows POSIX-mode exclusions in
  38.47 s. Exclusions are first-admin 0600 and release-tool 0755 assertions;
  RPM mode verification remains independent. Legacy selftest ALL PASS.
- RPM identity advances to 2.0.0-67.6 and requires `python3-paramiko >= 3.5`
  and `< 5`; Paramiko 5 removes the required SHA-1 KEX/signature algorithms.
  Fedora EPEL 10 currently supplies 3.5.x. Live Cisco/AlmaLinux qualification
  remains NOT_RUN; status stays IMPLEMENTED_TESTING_DEFERRED.
- Offline builder produced two byte-identical RPMs from epoch 1793750400;
  independent structure/source/mode/scriptlet/versioned-dependency verification
  passes. Final SHA-256 is `1b9727d7761ce03ebd7e80eead5fcfe682db49eacd86c857bce8dccb8a41c0c4`.
  Delivery: `C:\Users\mattlai\Downloads\netconfig-20261104-67.6\netconfig-2.0.0-67.6.el10.noarch.rpm`
  with SHA256SUMS and RPM_BUILD_REPORT.json. Unsigned helper RPM; no SRPM.
- Preserve prior SNMPv3, Endpoint CSV, evidence/routing/vendor, Sensor cleanup
  and operator-workflow repairs. No Git operations, deployment or R68 promotion.

## 67.5 SSH/SNMPv3 RPM delivery — 2026-11-04

User confirmed the legacy-mode error on Cisco 192.168.0.205 is exactly
Bad key types '+ssh-rsa,ssh-dss'. The unsupported ssh-dss list is the existing
legacy-mode bug fixed by compiled-capability filtering. Package both today's
SSH and SNMPv3 fixes as real Release 67.5 for upgrade from 67.4.
User also reported Cisco show snmp: 26 Unknown community name. This is a
cumulative unknown-community packet counter, not error code 26; it can remain
after a fix. Compare before/after an explicit poll, accounting for other pollers.
User confirmed Cisco uses SNMP v2c; the community value itself was not supplied.
Added explicit v2c manual community override regression; do not promise the RPM corrects a mismatched
Cisco/server setting or erases historical counters. Community values stay private.

- Runtime hashes match the immediately preceding 150 PASS / 6 Windows-excluded
  source checkpoint, selftest ALL PASS. New packaging/identity/SSH/SNMPv3 focused
  checks and final artifact verification are recorded in the external report.
  Final packaging regression: 51 PASS / 3 deliberate exclusions, 14.36 s,
  including the new v2c community case. Exclusions are two qualification-runner
  environment cases and the POSIX CI mode assertion; no Git-index test executed.
- Keep this device's Older-device SSH compatibility enabled after upgrade.
  No inventory edit/default downgrade/global crypto-policy change is made here.
  This removes the reported unsupported-list error; it does not prove that the
  Cisco will pass every subsequent SSH negotiation/authentication stage.
- Build uses the existing Python offline builder, epoch 1793750400. Two final
  builds compared; independent RPM/source/mode/launcher/config/scriptlet verifier
  and packaged-Python compilation precede delivery. Unsigned; canonical AlmaLinux
  rpmbuild/install/upgrade/systemd/SELinux and live Cisco/FortiGate/PG NOT_RUN.
- Delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.5\netconfig-2.0.0-67.5.el10.noarch.rpm
  with SHA256SUMS and RPM_BUILD_REPORT.json. Prior 67.4 artifact remains unchanged.
  No SRPM. Actual artifact hashes live outside source to avoid a hash cycle.
- Spec, installer example, canonical banners, identity tests and source metadata
  synchronized to 67.5. Earlier source-only notes below are historical; both
  repairs are included in 67.5. Status IMPLEMENTED_TESTING_DEFERRED, no Git/live
  deployment/R68 promotion or inherited frozen-candidate evidence.
- Earlier 104 GB startup cause remains unverified; later user reports include
  Web NetFlow and connection-test responses. Do not assert old no-8778 status
  remains current, or claim this SSH package diagnosed that historical delay.

## Per-device SSH compatibility repair — 2026-11-04

User reported Cisco 192.168.0.205 offering only diffie-hellman-group-exchange-sha1,
group14-sha1 and group1-sha1, then clarified it supports SSH version 2. SSHv2 is
already the intended protocol; the reported failure is KEX algorithm agreement,
before password authentication. Do not tell the user to find SSHv3 or blame SSHv2.
SNMPv3 missing-credential fixes from the preceding section are preserved.

- Existing per-device legacy flag is now labelled Older-device SSH compatibility.
  It stays opt-in. No automatic weaker retry, inventory migration or global
  ssh_config/crypto-policy changes. The previously delivered 67.4 label is
  legacy algorithms; enable it on this device to request its existing mode.
- transport queries the resolved local SSH binary with ssh -Q kex/key/cipher
  only when default legacy additions are needed. Each subprocess has 2 s timeout,
  no shell, input or device connection. Cache is bounded and keyed by binary
  path/category/mtime/size. Append only compiled-supported legacy candidates;
  removed ssh-dss/3des/etc are omitted rather than invalidating the whole command.
  Empty subsets add no invalid empty options. Explicit algorithm overrides keep
  their previous behavior. Prefer group14, then group-exchange, then group1.
- Modern/default mode makes no capability probes/additions. Host-key checking,
  known_hosts, target-after-- and password/key selection remain. Compiled support
  is not system-policy approval; FIPS/crypto policy may still reject old methods.
- Detect standard KEX/host-key/cipher/MAC mismatch output during negotiation or
  EOF and produce an actionable TransportError instead of misleading auth/bytes
  repr. When mode is off, direct user to this per-device checkbox; when already
  enabled, explain local support/policy limitation and device SSH update. No
  password send, fallback connection or authentication retry is introduced.
- Validation: 150 PASS / 6 deliberate Windows exclusions,
  100.42 s / 7 modules. Includes 17 new SSH cases and the prior SNMPv3 cases;
  one initial checkbox assertion wrongly depended on inline style stripped by
  CSP, corrected to inspect the actual checked attribute. First broad run hit
  five pre-existing gNMI fchmod-dependent cases unavailable on Windows; excluded
  without changing their security code, alongside first-admin POSIX mode case.
  Legacy selftest ALL PASS; 100 runtime + new SSH test compile; Ruff 0 findings
  in changed Python. Local Windows OpenSSH -G parsing PASS (no device connection).
  SNMP module hash and _do_device_test AST match the prior credential repair.
- No live Cisco/FortiGate/AlmaLinux/PG test or browser visual acceptance claimed.
  Source-only, identity 2.0.0-67.4 / IMPLEMENTED_TESTING_DEFERRED, no Git/build/
  deployment. Delivered 67.4 remains unchanged and excludes BOTH today's SNMPv3
  and SSH fixes. A future upgrade RPM needs a higher Release. Source docs/metadata
  synchronized; do not overwrite old artifact or claim a production resolution.
- Reference: https://www.openssh.org/legacy.html (per-host appends and ssh -Q).
- Proof: C:\Users\mattlai\AppData\Local\Temp\netconfig-ssh-compat-cbfefbdb31b74131b8c1ac51e6c3dd3a.

## SNMPv3 missing-credential and connection-test repair — 2026-11-04

User reported Failed SNMP v3: 'NoneType' object has no attribute 'encode'.
Reproduced locally with missing authentication password; V3Params also allowed
None usernames. Manager's connection-test path normalizes missing usernames to
empty strings, so its reported None.encode path points to password localization.
Do not claim the actual user's vault contents were inspected.

- snmp.V3Params validates nonempty text username, selected auth password and
  compatible auth/privacy configuration before discovery/network I/O. Direct
  password_to_key rejects None/empty/non-text input before encode/modulo. Errors
  identify the field, never echo secret values. Explicit noAuthNoPriv remains
  supported; missing passwords do not silently downgrade security. Existing
  privacy-password reuse of auth password is preserved; whitespace is retained.
  This adds presence/type validation, not a new passphrase-length policy.
- Test connection now honors cred_mode. Manual mode merges nonempty edits over
  the original device's separate SSH/SNMP entries; blank passwords retain saved
  values even when hidden reference selects are disabled/not posted. Saved mode
  ignores manual fields and requires a selected SNMP secret. No credential or
  inventory writes; existing audit/host-key behavior remains. Password/community
  whitespace is no longer stripped. Never substitute SSH password for SNMP auth.
- Manual SNMP form explains required auth fields and password reuse. On existing
  67.4, user can enter SNMPv3 username/passwords in device Edit, Save changes, then
  Poll now to use persisted credentials; Test connection could otherwise use an
  old selected secret or lose blank saved fields in the unfixed version.
- Validation: 123 related PASS / 2 Windows POSIX-mode exclusions
  (100.50 s, 7 modules), including 24 new credential tests. Legacy selftest
  ALL PASS, including RFC key vectors; 100 runtime + new test compile; Ruff 0 new /
  3 baseline. Tests cover missing fields/no network, noAuth/auth/privacy reuse,
  normal polling, manual edits with disabled references, blank/whitespace values,
  saved-mode injection, separate secret preservation and response redaction.
- Source-only; identity remains 2.0.0-67.4 / IMPLEMENTED_TESTING_DEFERRED. No Git,
  RPM build, version bump, deployment or live FortiGate/AlmaLinux/PG verification.
  Delivered 67.4 SHA remains 00e30d4f77f27afa7880fae64b68142e4c66d06b8e51b3b66936e0f726b62e4b
  and excludes this fix. Next delivery needs a higher Release for dnf upgrade.
- Source docs/metadata synchronized. Corrected two broken 67.4 delivery paths
  caused by a prior escaped newline in generated Markdown. Later user reports
  include Web NetFlow/Test connection output; do not keep asserting the earlier
  missing-8778 snapshot is current. Exact 104 GB startup SQL/cause is unconfirmed.
- Proof: C:\Users\mattlai\AppData\Local\Temp\netconfig-snmpv3-credentials-7a61b39cda664d6b84b6d83fcb2c6064.

## 67.4 RPM delivery — 2026-11-03

User requested the RPM after Endpoint CSV source work. Actual package Release is
67.4 for upgrade from installed 67.3. Includes filtered Export CSV with IP/MAC,
likely switch/port and explicit uncertainty; preserves 67.3 runtime repairs.
Runtime export hashes match the immediately preceding 96 PASS / 1 Windows-mode
exclusion checkpoint, selftest ALL PASS. Packaging-only identity/manifest/CSV/
cleanup checks and final reproducibility results are in the external build report.
Final packaging checks: 37 PASS / 3 deliberate exclusions in 9.10 s (the two
qualification-runner environment cases and the POSIX CI mode assertion). Both
offline RPM builds were byte-identical; independent verifier passed; 101 packaged
Python/launcher files compiled; Ruff 0 findings in the packaging Python changes.

- Source root unchanged. No Git or live deployment; status remains
  IMPLEMENTED_TESTING_DEFERRED, no R68 promotion or inherited LIVE_RC PASS.
- Existing Python offline builder, epoch 1793664000. Two final builds compared;
  independent RPM/payload/source verification and in-memory Python compilation
  precede delivery. Unsigned; canonical AlmaLinux rpmbuild/install/upgrade/
  systemd/SELinux/PG/device/latency qualification is NOT_RUN. No SRPM is generated.
- Delivery: `C:\Users\mattlai\Downloads\netconfig-20261103-67.4\netconfig-2.0.0-67.4.el10.noarch.rpm`,
  adjacent SHA256SUMS and RPM_BUILD_REPORT.json. Earlier 67.3 output is preserved.
- IMPORTANT: this adds CSV, not a new startup repair. The user's 104 GB SQLite
  startup still had no 8778 and advancing I/O at the last report. Exact SQL/stage
  is unconfirmed. Do not interrupt ongoing initialization to install this export;
  wait for completion or separately diagnose the startup blocker. Do not close it.
- Canonical banners, spec, metadata, installer example and identity tests synced
  to 67.4. Source history notes below describe earlier checkpoints/artifacts.

## Endpoint CSV source update and live startup investigation — 2026-11-03

User requested /endpoints export of IP, MAC and likely switch/port. Implemented
in the canonical source root; existing delivered 67.3 RPM is unchanged and does
NOT contain this source update. No Git, build, version bump or deployment here.

- Existing authenticated /endpoints supports format=csv. Export CSV button keeps
  only the current q/device filters and downloads netconfig-endpoints.csv, UTF-8
  BOM for spreadsheet use, no-store. It uses the same endpoint_inventory result
  as the page, without a second correlation pass or new device/network I/O.
- One row per distinct IPv4/IPv6 address; MAC-only evidence gets a blank IP.
  Columns: IP, MAC, Likely switch/port, VLAN, Result, Confidence, Direct connection
  proven, IP mapping fresh, Candidate locations, Transit observations, Outdated
  observations. Unresolved/ambiguous/transit/stale rows have no guessed primary
  location; their observation lists remain. No direct-attachment proof is added.
- web_evidence.endpoints_csv uses csv.writer for quotes/newlines/Unicode and
  escapes spreadsheet formula-leading cells. Empty results keep CSV headers.
  Existing sign-in/user-disabled handling applies; viewers can read/export.
- Validation: 96 PASS / 1 Windows first-admin POSIX-mode assertion excluded,
  45.72 s across export/evidence/network-intelligence/Web UX modules. Selftest
  ALL PASS; 100 runtime Python files + new test compile; Ruff 0 new / 6 baseline.
  HTTP tests cover filters, button URL, response headers, viewer/anonymous/disabled
  access, no I/O/no writes; pure tests cover uncertainty, all IPs, MAC-only,
  formula prefixes, Chinese/CSV quoting/newlines. A first disabled-user test used
  a legacy fixture session; corrected to the real managed-session constructor.
  No new browser visual or live-device/AlmaLinux/PG qualification is claimed.
- Source docs/metadata updated. Prior 67.3 artifact hash remains
  e7dafff523ba609a9a3124369d29cf0626988cc9c166805ffdb8925cd2e7f6a3.
  A future deliverable needs a new package Release for upgrade; never overwrite
  or call this feature present in the already-installed 67.3 artifact.
- LIVE ISSUE STILL OPEN: user installed 67.3; service PID 370869 running one
  thread, 8778 absent. inventory.db is 104 GB, MIB cache 1.2 MB; SQLite etilqs
  temporary file open. Python RSS was 35400 KiB (~35 MB); systemd service Memory
  13.1 GB is a different/cgroup measure and must not be called Python RSS.
  Over the user's 10-second sample, read_bytes rose 314036224 (~299.5 MiB),
  write_bytes rose 26882048 (~25.6 MiB): startup I/O progressing, not proof of
  which SQL/index/migration is active or a completion-time guarantee. Do not
  falsely close the startup issue or repeatedly restart ongoing index work.
  py-spy was unavailable; no fresh Python startup stack has been captured.
- Next: user reports whether 8778 appears / startup completes; if still blocked,
  identify the exact startup stage before another corrective RPM. Source CSV
  feature is ready for later packaging, not a reason to interrupt current startup.
- Proof: C:\Users\mattlai\AppData\Local\Temp\netconfig-endpoint-export-d9d4804c147e452188e19792d082214a.

## RPM delivery — 2026-11-03

User confirmed the host already has netconfig-2.0.0-67.2.el10.noarch.
The deliverable therefore advances the actual RPM Release to 67.3 so
`dnf upgrade` installs the repair. This is a packaging revision, not a new
feature phase or R68 release decision. Preliminary same-version 67.2 test
builds remain only in external Temp proof and are not the delivered RPM.

- Active source stays C:\Users\mattlai\Projects\netconfig. Includes Nov 2 Sensor
  cleanup/login responsiveness, Nov 1 evidence/routing/MIB repairs and Oct 25
  Account/credential/unconfigured-NetFlow corrections. Runtime repair hashes
  match the Nov 2 validation; its 211 PASS / 2 Windows exclusions and selftest
  ALL PASS remain prior source evidence, not a new full-suite run today.
- Build uses the existing Python offline RPM builder, since this Windows host
  has no available canonical AlmaLinux rpmbuild environment. Source timestamp
  is fixed at 1793664000 (2026-11-03 00:00:00 UTC). Two final builds and independent
  structure/header/digest/payload/source/mode/config/scriptlet verification are
  recorded in the external delivery proof. All packaged Python compiles in memory.
  It is unsigned and offline-verified only; no live install/upgrade, systemd,
  SELinux, PostgreSQL, latency or LIVE_RC PASS is implied. Status remains
  IMPLEMENTED_TESTING_DEFERRED; no R68 release promotion or Git operations. Spec, source metadata, installer
  example, canonical documentation banners and identity regressions use 67.3.
  Historical R67.2 qualification evidence is not reused as current PASS.
- Delivery: C:\Users\mattlai\Downloads\netconfig-20261103\netconfig-2.0.0-67.3.el10.noarch.rpm
  with adjacent SHA256SUMS and RPM_BUILD_REPORT.json. These contain final hashes
  outside packaged docs, avoiding an artifact/source hash cycle. Old project-root
  RPM remains unchanged and stale; do not accidentally send it. This helper does
  not generate an SRPM. Existing configuration/state preservation is retained.
- Source metadata regenerated after documentation sync. A large existing DB may
  take extra time on first updated startup to create the new retention indexes.
  No manual SQL is needed. Real-host installation remains the next user action.
- Final 67.3 packaging/source regression: 18 PASS / 3 deliberately deselected
  (4.19 s). Selected release identity/manifest/SBOM/installer/canonical truth and
  all cleanup regressions; excluded two qualification-runner environment cases
  and a POSIX executable-mode CI assertion. No Git-index test was executed.
- Proof: C:\Users\mattlai\AppData\Local\Temp\netconfig-rpm-20261103-d4be8843b00646d7a44ceb53f77d8de9.

## Sign-in blocked by Sensor cleanup — 2026-11-02

User supplied a live Python stack: /login Users.count and the SNMP scheduler
were waiting at the SQLite shared connection lock while the monitor thread was
inside DELETE in SensorHistoryRecorder._prune_history. This identifies the
blocking path; the snapshot alone does not distinguish disk cost from another
process's write lock. Previous November 1 "login unresolved" notes are historical
for this specific path; no claim that every possible login delay is solved.

- db.py adds (observed_at,id) indexes for sensor_observations/transitions through
  existing additive startup schema/index initialization (SQLite and PG schema).
  Existing large databases may need extra time for this one-time index build.
- File-backed SQLite retention uses an independent, short-lived connection to
  the resolved already-open DB filename, mode=rw, with 50 ms busy timeout. It
  never creates a replacement DB, uses no web/shared-connection lock, commits
  each table's batch separately, and closes/rolls back its own handle on failure.
  The normal connection's 5000 ms busy timeout and locking stay unchanged.
- Each attempt deletes at most 500 expired rows per table via an indexed ID
  subquery; no unbounded DELETE or drain loop. Backlog/contended in-memory handle
  retries after at least 1 second; completed sweep waits an hour. Failure backs
  off 60 seconds and logs only exception class. Deadlines are monotonic and a
  recorder guard prevents concurrent duplicate sweeps. These are triggered by
  subsequent Sensor records, not a new background timer or idle-cleanup promise.
- New observations/transitions are committed before optional cleanup. Failed
  cleanup cannot discard their evidence. In-memory SQLite uses a nonblocking
  lock and skips an existing transaction, never committing someone else's work.
  Other adapters retain their connection contract with portable bounded SQL;
  PostgreSQL does not gain the separate SQLite maintenance connection.
- Sensor retention stays 30 days observations / 180 days transitions. Physical
  cleanup may lag during backlog, no new observations, DB outage or contention.
  NetFlow's separate 24-hour PostgreSQL history is unchanged. No login caching,
  password/session/RBAC changes or manual operator SQL is required.
- Validation: 211 related PASS / 2 Windows POSIX-mode assertions
  deselected (108.01 s, 13 modules). New tests cover indexed in-place
  upgrade, bounded/retried expiry with exact-cutoff preservation, cleanup failure
  retaining observations/transitions, transaction ownership, real external
  SQLite writer contention/recovery, and real HTTP healthz/login responses while
  cleanup SQL is deliberately paused. PG adapter SQL compatibility is offline.
  Legacy selftest ALL PASS; 100 runtime Python files + new regression compile;
  Ruff 0 findings in changed Python. First broad run found an additional Windows
  secure-file POSIX-mode incompatibility; excluded without weakening security.
  First new-test run corrected a fixture's mistaken salt column name.
- No private-key/token signatures or temporary source files in checked changes.
  November 1's three restored files match their completion hashes unchanged.
  READMEs, patch.md and source metadata synchronized; package remains 2.0.0-67.2 /
  IMPLEMENTED_TESTING_DEFERRED. No Git, RPM build/version bump/deployment; existing
  RPM is stale and unchanged. Live AlmaLinux latency, real PG/devices and LIVE_RC
  NOT_RUN. Rebuild/install and reproduce on the user's host before claiming a
  verified production resolution. Other October 31 audit issues remain open.
- Backups, patch ledger and final proof:
  `C:\Users\mattlai\AppData\Local\Temp\netconfig-history-cleanup-2b0e5b8cf3074daaadf293c3a403a685`.

## Review of the November 1 restore + October 31 audit items — 2026-11-01

Source-only; status stays `IMPLEMENTED_TESTING_DEFERRED`. See PATCH-20261101-03.

- List/summary pages must use `ConfigStore.drift_state()` / `has_current()`; never
  `drift()` (builds a full diff) in loops. This was the probable login delay.
- Device-page Monitoring panels read `monitor_results`; live checks only via
  `/device-monitor-check` or the background monitor.
- `/compliance-run` requires the `collect` permission.
- Dashboard reachability ignores polls older than 3× interval (min 1 h) or 24 h.
- `Manager.collect` isolates route-learning failures; never let L3 bookkeeping
  discard a config snapshot.
- Next: unchanged — choose release identity, freeze a candidate, run the twelve
  LIVE_RC gates.

## Restored evidence repairs, merged with October 25 changes — 2026-11-01

User requested restoring the three missing files and their required integration.
`web_evidence.py` (the requested `eb_evidence.py`), `vendor_measurements.py`
and `test_evidence_repairs.py` match their earlier completed SHA-256 checkpoint.
Existing October 25 Account, credential cleanup, unconfigured History DB and
cross-OS metadata ordering changes are preserved. See PATCH-20261101-02.
This restores the previously completed repairs described below. Canonical
source remains `C:\Users\mattlai\Projects\netconfig`. No Git operations, RPM build,
version increase or live deployment; status remains `IMPLEMENTED_TESTING_DEFERRED`.

- Endpoint correlation: a single fresh non-transit FDB record is now CANDIDATE /
  LOW, not ATTACHED / HIGH. `attachment` is null; `observed_location` retains the
  useful switch/port/VLAN observation, with `direct_connection_proven=false`.
  The old `summary.attached` key is retained; `summary.candidate` is additive.
  API/CLI consumers must not treat a candidate as a physical attachment. Search,
  Endpoints and device MAC tables retain candidate locations and explicitly show
  known-neighbor transit, multiple candidates, outdated and unclassified data.
  FDB alone does not distinguish a directly plugged-in host from an unseen
  bridge. Invalid/future timestamps are not fresh. No direct-proof engine added.
- Safety consequence: MC-11 endpoint-IP planning no longer auto-selects a device
  from FDB-only candidates. Explicit managed-device source/destination planning
  still works. Existing approval, frozen snapshot and mutation controls unchanged.
- Routing topology: independent Inventory → Routing topology entry, prominent
  Physical / Layer 3 / Combined links, collection status for all Network devices
  (including unsupported/not collected), visible stale/error hints and device
  Overview route panel. Old route data remains hidden from current graphs after
  one hour, with an explicit explanation and Show outdated link, not deletion.
  Collect config + routes reuses authenticated, CSRF/RBAC-protected `/collect`,
  configured CLI method/credentials, then returns to routing view with results.
  This is explicit device I/O and also saves a config snapshot. GET does not
  collect. Structured protocol profiles are not silently bypassed; unsupported
  method/platform is explained. No new automatic polling or forced fallback.
- `vendor_measurements.py`: optional declarative `numeric` conversion/range/
  upper/lower warning/critical thresholds on profile metrics and table sensors.
  Finite bounded rule validation, positive scale, range/order checks; no scripts,
  expressions, unbounded walks or relaxed enterprise-root restrictions. Values
  outside range, invalid/NaN/Inf readings are UNKNOWN. Numeric zero is preserved.
- Bundled FortiGate CPU/processor/VDOM CPU defaults warn >=80%, critical >=95%;
  memory/VDOM memory warn >=80%, critical >=90%, valid range 0..100. These are
  adjustable NetConfig policies, not asserted manufacturer recommendations.
  Numeric CPU/memory profiles without policy now return UNKNOWN, including old
  runtime overrides, rather than blindly OK. Other explicit enumeration mappings
  remain. Threshold text is saved with Sensors. Existing Sensor observations,
  transitions, operational events and alert open/recovery paths are reused.
- SNMP Vendor profile telemetry now shows readable measurement names, units,
  health rules, last evaluation and a scoped latest-50 history view. Old CPU/
  memory snapshots without thresholds show Unknown until polled under the new
  policy. An unmatched profile explicitly explains that uploaded MIB names/raw
  values are not automatic semantic monitoring. No claim of all-vendor MIB
  coverage, arbitrary-MIB auto-interpretation or new AlmaLinux metric mappings.
- Validation: 335 related tests PASS / 2 Windows POSIX-mode assertions deselected
  (23 modules, 161.84 s); legacy selftest ALL PASS; 100 runtime Python
  files and changed regressions compile. Ruff: 0 new / 23 baseline findings.
  Six protected files are byte-identical and four Account/form functions are
  AST-identical to the current pre-merge tree. Checked changes have no secret
  signatures or temporary source files. Source metadata regenerated/checked
  at closeout. No new browser/live PostgreSQL, real-device, AlmaLinux service
  or LIVE_RC verification is claimed.
- Out of scope: intermittent login delay (root cause still unproven), viewer
  compliance execution, stale global overview status and hidden live checks on
  other device tabs from the October 31 audit are NOT repaired by this change.
- Existing project RPM is stale; rebuilding/real-host verification is a separate
  user-selected step. Backups/proof:
  `C:\Users\mattlai\AppData\Local\Temp\netconfig-restore-merge-5846c8b23b8c48be884419f485a5fc10`.

## Review fixes after the 2026-10-24 workflow repairs — 2026-10-25

Source-only; status stays `IMPLEMENTED_TESTING_DEFERRED`. See PATCH-20261025-01.

- `web_forms.device_owned_ref()` identifies form-created per-device vault entries;
  `_release_replaced_refs()` deletes replaced ones only when unreferenced by devices
  and protocol profiles. Never extend it to user-named secrets.
- `FlowHistory` has a `configured` state: provider `None` (no History DB host/name)
  means memory mode with no buffering and no error notices; exceptions still mean an
  outage. Tests that simulate an outage must use a failing backend, not `None`.
- `/account` + `/account-password` in `web_ux.py` (self-service password change).
- Release metadata sorts by POSIX relative path; regenerate on any OS.
- Next: unchanged — choose release identity, freeze a candidate, run the twelve
  LIVE_RC gates.

## Six workflow repairs + operator presentation — 2026-10-24

User authorized all six findings from the preceding workflow audit, plus the
engineering-oriented incident/change page. Implemented in the canonical root
`C:\Users\mattlai\Projects\netconfig`; no Git operations, version change or build.

- `web_forms.py`: device form validates required fields, numeric ports, name
  collisions and collection override before rename/credential writes. Manual
  credentials fork unique SSH/SNMP vault entries from their separate old sources;
  blank passwords retain previous values. Saved mode ignores forged manual fields.
  Application-only isolation and System management remain covered. Error forms
  retain safe fields/original edit identity, never submitted passwords/community.
- Numeric Settings validation rejects malformed/out-of-range/non-finite values
  before publishing changes. Candidate settings do not mutate the live dict until
  storage succeeds. Mail/OAuth/History credential saves require a created/unlocked
  vault; errors are explicit/sanitized, with prior-secret compensation on failure.
  Database settings retain existing Core connection/setup checks.
- Cross-file vault/archive/inventory/settings changes are NOT one ACID operation.
  Device storage failures inspect actual rename/reference state, retain attached
  credentials and report uncertain/partial saves rather than promising rollback.
  Failed secret compensation explicitly requires administrator review.
- Collect/Poll SNMP return via 303 to the same device Configuration/SNMP tab (or
  fleet SNMP detail) with short-lived per-session result feedback; device facts
  show Last error. Unlock validates same-site `next`, preserves workflow IDs and
  reports success/wrong password. Header unlock link also carries safe context.
- Traffic uses separate complete `exporter_choices`, not the top-12 list. Choices
  merge current senders, saved DISTINCT exporters in the period, pending rows and
  selected zero-record sender. Independent lookup survives raw-query truncation;
  failure is visible/sanitized. Existing 200,000-row analysis bound is unchanged.
- `web_workflow_ux.py` + `web_ops.py`: role-aware next step/status/change-target
  summary, readable path/proposal/reviewed-intent tables, closed technical details,
  device suggestions, safer stale controls and inline unlock/return. Targets are
  NOT a complete impact assessment. Existing frozen proposal, approval, execution,
  verification/recovery authority and no-I/O rendering are unchanged.
- Validation: 204 related tests PASS (10 modules; 5 deliberately deselected:
  Windows POSIX-mode first-admin assertion and separate qualification-runner gates).
  Legacy selftest ALL PASS. Initial new-test failures were corrected harness
  assumptions (session replacement and header-vs-inline next links); final run green.
  Browser fake-data light/dark, summaries/details and real unlock/return verified.
  Final wording/anchor source follow-up rechecked: 204 PASS / 5 deselected in
  150.81 s. 98 runtime/selftest Python files plus new regressions compile in
  memory. Ruff: 0 new findings, 9 retained baseline findings in this checked set.
  No accidental private-key/access-token signatures or temporary source files
  found in the checked changes. Temporary browser preview is closed/stopped.
  Real PostgreSQL, live devices, AlmaLinux RPM upgrade/service and LIVE_RC NOT_RUN.
- Source metadata regenerated; package remains `2.0.0-67.2`, status
  `IMPLEMENTED_TESTING_DEFERRED`. Existing root RPM is stale and excludes both
  this work and the Oct 22 flow-history changes. No new artifact is claimed.
- Backups/proof: `C:\Users\mattlai\AppData\Local\Temp\netconfig-workflow-fix-00d7577cc87046118ad5398cc6ac1f65`.
- Next: user-selected RPM build/release identity and isolated AlmaLinux/PostgreSQL
  verification. Do not redo baseline analysis or create MC-12.

## NetFlow 24-hour PostgreSQL history — 2026-10-22

User explicitly requested database-backed NetFlow retention. This supersedes
earlier descriptions of NetFlow as memory-only; it does not merge the separate
October 7 sensor-history lineage or add MC-12. Package identity is unchanged.

- `netflow_history.py`: dedicated `netconfig_flow_history` PostgreSQL table;
  receive timestamp, exporter, IPv4/IPv6 endpoints, ports, protocol, packet/byte
  counters and retry-stable UUID. Indexes on time and exporter/time. Numeric
  counters preserve unsigned 64-bit values. Core DB/schema identity unchanged.
- `netflow_history_enabled` defaults true. Uses existing History PostgreSQL
  connection keys/legacy DSN and `__pg_history__` vault password independently
  of `if_history_enabled` and `if_history_hours`. No duplicated credentials.
  Settings → NetFlow exposes enable/status; restart to activate changes.
- UDP receive stays DB-free. One worker batches 500 rows with a 20,000-record
  volatile queue; timeout/retry and UUID conflict handling avoid double writes.
  Queue rejects, expired pending rows, pending/saved counts and sanitized
  read/write/maintenance errors appear in Traffic and device views. Recovery
  refreshes vault credentials; missing schema can be retried after a write error.
- Logical reads always exclude records older than 24 h. Worker cleanup runs even
  without incoming flows, normally every 60 s, deleting 10,000 expired rows per
  transaction and speeding retries during backlog. Physical deletion can lag;
  disk space is not a fixed quota or guaranteed immediate reclamation.
- Global Traffic and device Traffic prefer committed history plus pending rows
  deduplicated by UUID; they never add the memory ring to DB totals. DB read
  failure explicitly falls back to the ring. Restarted collectors can read old
  saved exporters even before new datagrams arrive. The displayed period is a
  query range, not a claim of uninterrupted collection.
- One analysis reads at most 200,000 newest saved rows, plus bounded pending;
  results are explicitly marked incomplete at that limit. Filter to a shorter
  period/exporter; older records remain stored until expiry. IP/service filtering
  runs after this bound. Raw display remains latest 100. No new rollup warehouse.
- Receive-time rate estimates, port-based service guesses, UDP/template loss and
  cross-exporter duplicate observations are unchanged. A hard stop/prolonged DB
  outage can lose queued flows; no disk spool or historical backfill is claimed.
  Graceful shutdown drains multiple batches within a short budget.
- Validation: **136 PASS / 1 SKIP** focused/related regressions, selftest ALL
  PASS, 93 Python files compile in memory. Ruff: 0 new findings; 8 pre-existing
  findings remain in the checked set. Real PostgreSQL/AlmaLinux qualification
  remains NOT_RUN; isolated SQLite SQL-bridge tests are not PostgreSQL evidence.
  An opt-in `tests/integration/test_netflow_history_postgres.py` gate uses
  `NETCONFIG_TEST_FLOW_PG_DSN` and an isolated temporary schema.
- Existing project-root RPM predates this change and does NOT include it. No
  new RPM/version/Git synchronization or production deployment is performed.
  Status remains `IMPLEMENTED_TESTING_DEFERRED`; source metadata regenerated.
  Proof/backups: `C:\Users\mattlai\AppData\Local\Temp\netconfig-flow24-21ca8b20d4aa41f99b7db186fdf6ee0d`.

## RPM installation build — 2026-10-22

At the user's explicit request, built the current canonical source into
`netconfig-2.0.0-67.2.el10.noarch.rpm` **without increasing the version**.
The user reports their installed version is older and explicitly wants
`dnf upgrade`; use that command for the delivered local package. If a future
host already has the same EVR installed, upgrade will not replace it and an
explicit reinstall would be required; no Epoch/version trick was introduced.

- Source: `C:\Users\mattlai\Projects\netconfig`, including the current Web UX,
  security-policy, NetFlow and operator-wording work. The separate October 7
  sensor-history-rollup ZIP was **not merged**; its missing-from-current-tree
  history changes remain unresolved and are not claimed to be in this RPM.
- Builder: existing dependency-free offline RPM tool, not Linux rpmbuild.
  Package identity remains `2.0.0-67.2.el10.noarch`; the source spec is unchanged.
- Output: project-root RPM, 519551 bytes, 113 payload entries.
  SHA-256: `ebe868756cf78b9ebecb6fd883849daf0ee27e21b31ff18cb9c720ce4dcded56`.
- Independent verifier PASS: package headers/digests, payload/source bytes,
  permissions, scriptlets, dependencies and config noreplace flags. Two builds
  with the same epoch `1792660193` are byte-identical. Launcher is LF-normalized
  and executable; existing data/vault contents are not shipped in the payload.
- Focused local regression: **109 PASS / 1 Windows-host-limited failure**.
  `test_first_admin_setup_with_one_time_code` stops at its POSIX 0600 assertion
  because Windows reports 0666; production code still creates/chmods 0600.
  No assertion was weakened, and this is not reported as a full-suite PASS.
  Legacy selftest: **ALL PASS**.
- RPM is unsigned. AlmaLinux RPM/DNF install-upgrade, systemd/SELinux, live
  PostgreSQL/devices and LIVE_RC gates are **NOT_RUN**, not inferred from offline
  verification. Status stays `IMPLEMENTED_TESTING_DEFERRED`.
- Source release metadata/SBOM is regenerated for the handover change; this is
  not candidate freeze or production-release promotion. No Git operations.
- External build/rebuild proof:
  `C:\Users\mattlai\AppData\Local\Temp\netconfig-rpm-install-20261022-92f9e3e97e404cbd875a8727aa21777b\build-result.json`.

## Console usability round — 2026-10-18

Source-only UX work; no schema or network-write authority change. Status stays
`IMPLEMENTED_TESTING_DEFERRED`.

- `web_ux.py` (`WebUxMixin`, first in `Console` bases) now owns `_page`, `_nav`,
  `_topright`, `_login_page`, `_dashboard` (Devices home), `_device_form`,
  `_audit_page`, `_runs_page`, plus `/search`, `/device-import`, `/device-test`
  and `/setup-admin`. Keep web.py under the PH-1 gate by adding new screens there.
- Shared client behavior is in `UX_JS` (sortable/filterable tables, tabs, phone
  menu, device-form credential modes, connection test); everything is nonce'd,
  with no inline handlers or style attributes added.
- Dashboard (`web_mc9._network_glance`) is network-first; correlation sections
  render only when non-empty; engine health sits in a closed `<details>`.
- `Manager.test_device_connection()` is the only new device I/O and runs only on
  an explicit approver/admin request; it stores nothing besides normal SSH
  host-key pinning.
- First-admin setup code: `web_ux.ensure_setup_code()` (log + 0600 file, 24 h).
- Next: unchanged — choose release identity, freeze a candidate, run the twelve
  LIVE_RC gates.

## Security policy fixes and NetFlow traffic analytics — 2026-10-17

Source-only corrective on top of the operator-wording refresh; no schema, route
removal or network-write authority change. Status stays `IMPLEMENTED_TESTING_DEFERRED`.

- API protocol-profile writes need approver/admin; `debug:create`/`debug:admin`
  scopes need admin and over-role scopes are dropped at token verification;
  console/CLI passwords need 12+ characters (`users.validate_password`).
- NetFlow: v9 IPv6 decoding; `netflow.analyze_traffic()` (direction-aware,
  port-based services, 5-tuple sessions, interval-aligned avg/peak);
  `netflow_max_flows` default 10000; optional `netflow_resolve_names`
  background reverse-DNS cache (`netflow.REVERSE_DNS`).
- UI: `/traffic` and the device NetFlow section render through
  `web_traffic.py` (Sources/Destinations/Services/Conversations/Exporters,
  drill-down, throughput chart). Keep bars as SVG geometry (CSP forbids style
  attributes) and keep host names escaped.
- Next: unchanged — choose release identity, freeze a candidate, run the twelve
  LIVE_RC gates. IPFIX decoding remains unassigned future scope.

## Operator-facing wording refresh — 2026-10-17

The English console now uses task-oriented labels and instructions rather than
internal release/slice codes and implementation wording. Coverage includes
Dashboard, alerts/events, SNMP/MIB, service dependencies, integrations, database
and monitoring settings, diagnostics/traces, and Operations/change workflows.
Only display strings and generated human-readable workflow summaries change;
routes, form names/values, settings keys, DB schema, machine-readable API fields,
role/CSRF checks, approval and device-I/O behavior are unchanged. Raw diagnostic
records, protocol identifiers and developer/historical documents retain their
precise technical terms. This is not a global replacement of stored/user data.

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

Work only in `C:\Users\mattlai\Projects\netconfig`. Current continuation
is candidate identity/freeze and qualification, not another feature slice.
Preserve the prior Web-control and workspace corrections below. One existing
documentation regression assumed the R67.2 heading was the second line; it
now checks the maintained canonical declaration instead of document order,
retaining release, deferred-status and session-security assertions.
Original affected files and generated patch/validation evidence are under
`C:\Users\mattlai\AppData\Local\Temp\netconfig-ui-wording-20261017-2d3h11po`.

## Workspace reconciliation — 2026-10-16 (current entry point)

Work only in `C:\Users\mattlai\Projects\netconfig`. The old chat/App launch cwd
`C:\Users\mattlai\Documents\ChatGPT\dev project` was never switched when the user
selected this root on 2026-08-18. Do not confuse launch cwd with the explicit source
workdir, or create another full source tree when approval is needed.

The first verified post-selection alternate-tree product edits occurred on
2026-10-15 in `netconfig-web-controls-20261015`. They were promoted to this root
on 2026-10-16. Before this reconciliation, all **468/468 non-cache staged files**
matched the canonical source; no missing staged changes were found. The redundant
tree is retired recoverably, not merged over current files. Earlier August edits
after the root selection targeted this canonical tree. Full chronology and
recovery locations: [workspace audit](WORKSPACE_AUDIT_2026-10-16.md).

Windows tests now use `tools/run_windows_source_tests.py`, anchored to its owning
tree even when invoked from another cwd. Optional pytest dependencies are supplied
with `NETCONFIG_TEST_DEPENDENCIES`, not a hardcoded old workspace import path.
The POSIX PTY guard fails closed; Windows results do not qualify real SSH/Linux.

Preserve the five Web UI corrective features and their recorded validation below.
Next product action remains release identity, candidate freeze/metadata regeneration,
then the twelve mandatory LIVE_RC gates, not a new feature slice or a rollback to
historical baseline ZIPs. This reconciliation changes developer tooling/docs only;
it does not declare a new release, rebuild an RPM or run live qualification.
No Git operations. The App's shared-project binding is still old; current tools
cannot change that source-folder association, and other chats must not be repointed.

Reconciliation validation: **51 PASS** (3 new runner + 45 Web controls + 3 existing
source/structure checks); legacy selftest **ALL PASS**; runner/test compile **2/2**
and focused Ruff **PASS**. Rechecked 468 original file hashes: **0 unexpected
changes**; product runtime unchanged. Initial shared-Temp setup errors were
resolved using a new unique test directory, not a product fix. Recovery paths and
limitations are recorded in the audit. Evidence: 2026-10-16 09:43:43 UTC+8 (Taiwan).

## Web UI control coverage corrective — 2026-10-16

The R67.2-based working tree now closes five console coverage gaps. Status remains `IMPLEMENTED_TESTING_DEFERRED`; package identity remains `2.0.0-67.2` pending the user's release decision.

- **Users:** admins can enable, disable and delete accounts from `/users`. Console changes protect the current account and the last enabled admin; SQLite transactions and a PostgreSQL transaction advisory lock serialize access changes. Existing managed sessions reject deleted/disabled accounts on their next request. Password-reset inputs are masked.
- **Device Collection:** approvers/admins can remove a saved protocol profile; inventory and vault secrets are retained and default collection is restored. Operators and above can explicitly run Capabilities, Read state and bounded gNMI Subscribe once. Collection now checks the existing `collect` capability. Page loads do not initiate protocol I/O.
- **Diagnostics:** admins can create full or per-device captures, request a signature, verify archive signature/trust, view effective signing status and clean up older managed bundles with a minimum keep count of one. Signature validity and trusted-signer status are displayed separately. Device captures create their missing security subdirectory; cleanup uses file modification time across full/device archive prefixes.
- **Settings → Evidence signing:** admin-only policy controls for `evidence_signing_required` and `evidence_trusted_fingerprints`; validated/normalized SHA-256 pins are saved only after all inputs pass. Environment policy overrides remain visible and environment-added pins are not copied into settings. Private keys remain outside the Web UI.
- **Protocol Traces:** standalone `/traces` navigation, device/status filters, session detail and bounded event view. Operators and above can start/stop captures with TTL/event/byte budgets and optional Incident linkage. Viewers can read but cannot capture.

All new console POST routes use session authentication, existing role checks and CSRF protection. Network configuration writes remain behind the existing approval chain; no schema or public bearer-REST contract changes are introduced. `web_feature_controls.py` holds the additional controls and preserves the PH-1 `web.py` structural limits.

Console routes added: `POST /user-access`, `/protocol-delete`, `/protocol-inspect`, `/debug-verify`, `/debug-cleanup`, `/trace-start`, `/trace-stop`; `GET /traces` lists/details existing trace sessions. Existing `POST /debug-create` now accepts `mode=full|device`, `device` and optional `require_signature=1`. Existing `POST /settings-save` accepts `section=evidence`. These remain browser-session routes, not new bearer-token API endpoints.

Validation on the Windows development host: **131 PASS** across **45 new HTTP/role/CSRF/access-lifecycle cases** and **86 related existing regressions**. Three pre-existing POSIX/qualification-runner cases were reproduced against the unmodified working folder and excluded from this compatible run; they require the appropriate runtime. Ten existing OpenSSL signing cases were skipped in the earlier expanded run because OpenSSL was not exposed to that runner. The Windows test harness supplies only a fail-closed `pty` import shim; any real POSIX SSH attempt raises rather than simulating success. This is source/local HTTP evidence, not live AlmaLinux, PostgreSQL concurrency, device interoperability, browser acceptance or cryptographic-signing qualification.

Generated manifests, SBOM and artifact hashes remain pending regeneration for the next frozen candidate. Earlier candidate fingerprints do not qualify these changed bytes. No new version, MC slice or production release is declared. Git remains user-managed.

Additional completed local checks: legacy selftest **ALL PASS** (including Application-only isolation and System-only regression), six changed runtime modules compile, and the existing canonical-state, compound-statement and PH-1 structure checks **3/3 PASS**. Selftest uses the same fail-closed Windows PTY import harness; this is not live SSH evidence.

Active continuation: finish candidate identity/freeze and execute required LIVE_RC gates. The 2026-10-13 documentation-only pass below is historical; this corrective includes runtime and regression-test changes. Do not infer that the entire CLI/settings surface has been re-audited from closure of these five reported gaps.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2026-12-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.16 / Compact Devices and Combined Topology Corrective RPM** (`2.0.0-67.16`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.16 packages compact device cards, connected networks in Combined device details, always-visible resolved Combined next-hop lines and FortiGate VRF/static-route parser repairs. It preserves Release 67.15 seven-day detail / thirty UTC+8-calendar-day daily monitoring history and prior security, Traffic and workflow repairs. **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Active continuation — 2026-10-13

Continue from the current working tree on R67.2 plus the 2026-09-29 Vendor Profile framework and 2026-10-09 Web UI/NetFlow corrective. No new version has been selected. Do not reuse the old candidate fingerprint or manufacture a live PASS. Resolve release identity, freeze the candidate and execute the twelve LIVE_RC gates before R68 review. No new feature-development phase is assigned; MC-11 is final.

Current source has `/snmp` profile administration, indexed host lookup, bulk topology facts joins, exporter/template diagnostics and Application-only isolation. Preserve System/Network/mixed-type management behavior. Session idle/absolute expiry is already implemented in `web_security_runtime.py` (30 minutes / 12 hours); older deferred-expiry notes are historical. IPFIX decoding, SNMPv3 traps/INFORM, NETCONF base:1.1-only framing and Site Edge/Collector are unassigned future scope.

This handover pass changes Markdown only. It does not rerun full product tests or live gates. Historical 556/542/14 source-test counts belong to the September Vendor Profile checkpoint; the October ledger records nine new focused tests and reports a green suite without an exact new aggregate. Do not combine or invent totals. Any changed packaged Markdown also changes artifact bytes and requires metadata/artifact regeneration before qualification.

Git synchronization and history remain user-managed. Do not run Git commands without explicit current-chat authorization. Completion feedback after a documentation-stage update must end with Taiwan time (UTC+8).

## Web UI feature-coverage & NetFlow usability corrective — 2026-10-09

Corrective maintenance on top of the SNMP Vendor Profile working tree; no schema or public REST contract change, no new network-write authority, release/package identity intentionally not advanced. Status stays `IMPLEMENTED_TESTING_DEFERRED`.

- Re-applied two hot-path performance fixes a prior ZIP rebuild had reverted: `Inventory.get_by_host()` backs `Manager.device_by_host()` (no per-packet full scan on syslog/trap ingestion), and `Manager._inventory_with_sysname()` replaces the topology N+1 with a single bulk `all_facts()` join.
- Closed the SNMP vendor-profile **web** gap: the `/snmp` page now lists loaded profiles and lets `manage_devices` operators upload/validate, reload, and remove operator-installed profiles (built-in profiles read-only), mirroring the MIB library. Renderer lives in `web_ui.py` so web.py stays under the PH-1 structural-split gate.
- Made received NetFlow meaningful on the device page: `render_netflow_section` now distinguishes exporter-IP mismatch (lists real exporters, points to `/traffic`), datagrams-without-decoded-flows (awaiting v9 template / IPFIX not decoded), and nothing-received, instead of a blanket "no flows" note. The global `/traffic` page already aggregated across exporters.
- Added `tests/test_vendor_profile_web_admin.py` and `tests/test_netflow_device_diagnostics.py`; regenerated SBOM/RELEASE_MANIFEST; full suite green; no new ruff findings.

## Recorded engineering checkpoint — 2026-09-29

The active working tree is an **unnumbered corrective development update on top of the refrozen R67.2 source line**, implementing the data-driven SNMP Vendor Profile framework. Project roadmap state remains `IMPLEMENTED_TESTING_DEFERRED`. The release/package identity has intentionally not been advanced; do not invent R67.3/R67.2.x or promote R68 without the user's explicit decision.

**Recorded 2026-09-29 vendor-profile source evidence:** **556 collected / 542 PASS / 14 SKIP / 0 FAIL** across 12 bounded groups; focused Vendor Profile framework coverage is **8 PASS / 0 FAIL**; `compileall`, actual launcher `py_compile`, packaging/tool/qualification shell syntax, release-metadata check, and legacy selftest are PASS. The 14 skips remain explicit live PostgreSQL/protocol-service prerequisites plus the expected source-archive Git-metadata prerequisite. These are local/source gates only and do not promote the working tree beyond `IMPLEMENTED_TESTING_DEFERRED`.

The prior refrozen exact R67.2 source ZIP had SHA-256 `b93084d7e2af9be4de234ceb6e21f147332a4e696970a0d829812de22a841559`. This working tree changes runtime/package bytes, so prior exact-candidate fingerprint `dd8524faf97f889992b5f84cfdb4eb47e2d6a8e4aa5be842f3f4b29022ccafda` and candidate-bound LIVE_RC evidence do not qualify the new bytes.

## SNMP Vendor Profile architecture

- `opt/netconfig/netconfig/vendor_profiles.py`: JSON-only profile validation, registry, matching, reload, bounded table/scalar normalization. No executable profile content is permitted.
- Search precedence: `/usr/share/netconfig/snmp-profiles` -> `/etc/netconfig/snmp-profiles` -> `$NETCONFIG_HOME/snmp-profiles` -> optional `NETCONFIG_SNMP_PROFILE_PATH` directories.
- `usr/share/netconfig/snmp-profiles/fortinet.fortigate.json`: first packaged profile. It collects bounded FortiGate system, security DB, hardware, processors, VDOM, interface extension and VPN branches. Firewall policy and HA branches are intentionally excluded.
- `manager.py::_poll_vendor_mibs()`: matching declarative profile wins; otherwise legacy bounded MIB-root behavior remains.
- Profile normalization writes canonical Sensors with source `vendor-profile:<id>/<mapping>` and prunes stale profile-owned resources.
- `web.py`: generic read-only Vendor profile telemetry panel from persisted Sensors; raw OIDs remain Advanced.
- `cli.py`: `snmp profiles`, `snmp profile-reload`, `snmp profile-validate`, `snmp profile-install`, `snmp profile-remove`.
- RPM spec/offline builder package default profiles under `/usr/share/netconfig/snmp-profiles`.

No DB schema change. No REST mutation surface. Existing `GET /api/v1/sensors` automatically exposes normalized vendor Sensors under existing auth/filter semantics. No change to the request -> approval -> frozen snapshot -> execution-time revalidation -> execute -> verify -> audit network-write chain.

## Roadmap truth

MC-11 remains the final Monitoring / Correlation / Change-Planning functional slice. Do not create MC-12. R68 remains a release-decision step only after a new exact candidate is frozen and all mandatory LIVE_RC gates are executed against those exact bytes.

## Qualification rules

Count only completed tests. Timeouts/partial output are not PASS. Local/offline fake/simulation evidence never substitutes for live device/PostgreSQL/AlmaLinux/HA gates. Keep `DEVELOPMENT.md`, `ROADMAP.md`, `TESTING.md`, `SECURITY.md`, `ARCHITECTURE.md`, `DEPLOYMENT.md`, `WEBGUI.md`, `README.md`, `DOCUMENTATION_STATUS.md`, this file, and the focused SNMP profile document synchronized whenever this work changes.

## 2026-10-13 documentation validation result

Markdown inventory/applicability: **67/67 PASS** (54 maintained, 13 historical). Canonical-state consistency: **PASS**, executing the existing `test_release_67_rc_canonical_truth_is_consistent` assertion function directly. The pytest runner was **NOT_RUN** because the installed Python has no pytest module; direct assertion execution is not reported as a pytest-suite result. Local Markdown links and fenced-code balance pass the documentation audit. All **399 non-Markdown files** checked before/after synchronization are byte-unchanged. No Git operations, full product regression, RPM build or LIVE_RC gates were executed. Original Markdown is recoverable from the external temporary backup created for this sync.
