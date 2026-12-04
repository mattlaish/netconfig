## PATCH-20261204-02 — 完整功能清單與交付範圍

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

## PATCH-20261204-01 — Optional features and monitor cadence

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

## PATCH-20261203-01 — Trunk / uplink MAC filtering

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

## PATCH-20261202-03 — Release 67.16 upgrade RPM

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

## PATCH-20261202-02 — Combined network details and FortiGate route identity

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

## PATCH-20261202-01 — Compact device summaries and floating details

- Scope Devices cards only: 94 px desktop / 98 px phone, denser grid, two-line
  names, saved state/address and open-alert indicator.
- Move expanded metadata and existing Collect/Credentials actions into inert
  templates cloned into one viewport-bounded modeless dialog.
- Support mouse hover, pinning, keyboard/Tab/Escape, touch and light/dark themes.
- Defer live-grid replacement while details/controls are active; recheck after
  an in-flight request and preserve existing selected-device state.
- Preserve data/freshness rules, role/CSRF boundaries, Application-only
  isolation, search/status filters and explicit collection tasks.
- 119 existing regressions and four new HTTP tests passed; ten isolated Edge
  workflow checks passed with zero page-script errors/external requests.
- Changed-file Ruff/script syntax passed. Legacy selftest ALL PASS; 11 final
  overlapping new-card/hygiene/metadata checks passed. Metadata regenerated.
- Source update after 67.15. No RPM/version bump, Git or live DB operation.

## PATCH-20261201-02 — Package 67.15 monitoring-history corrective

- Select 2.0.0-67.15.el10 for dnf upgrade from previous delivered releases.
- Include the offline history rebuild helper in both RPM payload definitions.
- Add the spec-required PostgreSQL bootstrap script to the canonical source tar.
- Update installed operator notes, source identity, manifest and SBOM.
- Verify repeated deterministic unsigned builds, payload/source identity,
  startup entry point, package version and included retention/rebuild paths.
- This package starts bounded summary-before-delete maintenance with the web
  service; it does not shrink/rebuild the live SQLite file during installation.
- No Git, live database cleanup or production qualification.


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

## PATCH-20261201-01 — Bounded monitoring history and daily summaries

- Supersede seven-day-only expiry with seven-day detail and daily summaries
  through thirty UTC+8 calendar days (today included).
- Repair inventory-wide Sensor rewrites after each individual SNMP poll.
- Add history_policy.py, history_rollup.py, history_maintenance.py and the
  additive indexed history_daily Core/PostgreSQL table.
- Compact and delete each batch atomically; retain weighted statistics,
  actual numeric counts/extrema, state counts, latest values and VPN fractions.
- Run independent bounded cleanup for all six Core histories and both optional
  PostgreSQL stores, including when collection is off. Preserve sign-in readers
  and pending shared transactions; clamp read ages and legacy settings.
- Add Device/SNMP daily history and daily NetFlow exporter totals. History
  preflight checks summary INSERT/UPDATE/SELECT/DELETE with rolled-back probes.
- Pause high-volume Sensor observations below a 2 GiB local reserve while
  preserving current state and transitions for alert generation.
- Add opt/netconfig/rebuild_history.py: offline candidate, recent raw copy,
  older daily compaction, count/content and per-series statistics verification,
  source-change/free-space refusal and explicit verified --apply replacement.
- 267 related tests passed / one real-PG skip / four deselections. Final focused
  overlapping compatibility run: 55 passed. Legacy selftest ALL PASS.
- Update docs/metadata without a Git operation, new RPM, package bump or live
  DB action. No full-suite or production qualification claim.

## PATCH-20261124-02 — Implement the approved 7+6 operator workflow

- Preserve redacted HTTP/TLS causes through monitoring storage, Sensors and Web.
  Keep inconclusive UDP observations Unknown during explicit checks.
- Add live Devices filters/check timestamps, direct status links, persistent
  navigation context, a searchable device switcher and a sticky action toolbar.
- Add owner-scoped durable collection progress, current-permission checks,
  request idempotency, failed-only retry and same-node interruption recovery.
- Add Application form tests, explicit save destinations and device copying.
  Use the copied device's new HTTP target consistently for testing and saving.
- Add selected-device review, monitoring and permission-checked tag/enable
  operations, using isolated field updates and compare-and-swap tag additions.
- Consolidate NetFlow setup/test/status, show Traffic refresh state and recovery,
  and distinguish saved restart settings from service-start overrides.
- Add unsaved-form protection and canonical Settings return paths, retaining
  existing safe draft and secret-input handling.
- Windows related regressions: 274 passed, one isolated-PostgreSQL check skipped,
  seven qualification/runner/POSIX-mode cases deselected. Not a full-suite run.
- All 17 isolated Edge workflow checks passed with no page-script errors.
  Legacy selftest is ALL PASS. Three browser-script syntax checks, changed-file
  Ruff and the two line-ending hygiene checks passed.
- Source metadata regenerated and checked after the documentation update.
- Source update after 67.14; no RPM build/version bump, Git operation or live
  deployment. Real AlmaLinux/PostgreSQL/vendor qualification remains pending.

## PATCH-20261124-01 — Record UI workflow review backlog

- Record seven planned UI workflow corrections in DEVELOPMENT.md and link the
  continuation from AI_HANDOFF.md. Prioritize HTTP/TLS failure details, Devices
  monitoring workflow and progress/results for long operations.
- Record source-review scope and the pending browser/live acceptance boundary.
- Documentation-stage update with synchronized source metadata.

## PATCH-20261123-01 — NetFlow failure verdicts and audit follow-up

- Use saved History settings and the background Vault password for the History
  test. Reject unsaved edits and verify the real NetFlow table insert, read and
  delete permissions with rolled-back probe data.
- Share actionable, secret-safe failure verdicts across the background writer,
  reads, exporter listing, cleanup and the Traffic/History status displays.
  Classify SQLSTATE and recognized libpq connection failures. Keep unknown causes
  explicit and preserve pending-record retry and the fixed 24-hour retention.
- Keep independent Operations pages and navigation available with Changes Off.
  Gate change tabs/actions and the incident-to-change workflow at their entry points.
- Distinguish concurrent Vault verification from wrong-password throttling.
- Force .gitignore to LF and cover its attributes/bytes in hygiene checks before
  regenerating the source SBOM and release manifests.
- Windows focused regressions passed 150 tests. One real-PostgreSQL integration
  check was skipped because no isolated test connection was configured. Legacy
  selftest is ALL PASS.
- Final Operations/hygiene/release-metadata checks passed 42 tests. Three
  Git/POSIX-mode checks were excluded on Windows.
- Source update after 67.14. Live PostgreSQL/AlmaLinux qualification is pending.

## PATCH-20261119-01 — Merge branch Features work into the workspace switches

- Merged `claude/test-633sv0` (Settings → Features switches for Incidents and
  security-tool intake) with main `c9d207b`. Main's On / Hidden / Off workspaces
  already cover every entry point the branch gated, so they remain the only policy:
  one `workspace_<area>` setting per area. The branch's `incidents_enabled` and
  `security_intake_enabled` keys and its duplicate command-line check are dropped.
- Kept `features.py` as a helper API over `workspaces` (no separate settings) and
  its regression file `tests/test_feature_switches.py`, rewritten for the
  three-state policy (Off returns 403 `workspace_off`; records survive; viewers
  cannot change modes; unauthenticated API callers still get 401).
- The turned-off page now explains that saved records are kept and gives
  administrators a link to Settings → Features (others: ask an administrator).
- Validation: full suite **910 passed / 15 skipped / 0 failed**; legacy selftest ALL PASS. Source metadata
  regenerated. Live devices/PostgreSQL/AlmaLinux/LIVE_RC NOT_RUN.

## PATCH-20261115-01 — Security and operator audit repairs

- Keep Vault Reveal request-local and share the Web master-password throttle.
- Keep background polling from extending the idle sign-out deadline.
- Distinguish memory-only Traffic data from real history failures and expire
  stale Device and SNMP status. Define connected topology colours.
- Apply On, Hidden and Off to each workspace. Preserve a Dashboard count for
  pending approvals and restore Hidden navigation for actionable records.
- Take release regression expectations from the RPM spec, remove the timing
  dependency from the Traffic refresh test and check source metadata in CI.
- Update the SNMP panel regression to check the current Vendor monitoring
  section and its CPU data. Use portable archive paths in support-case manifests.
- Restore LF in release baseline documents before regenerating the source SBOM.
- Windows validation passed 221 focused tests. The broader run passed 851,
  with 33 Windows/POSIX compatibility failures, 14 skips and 1 deselection.
  The Git index check and the POSIX resource benchmark were excluded locally.
- Source update after 67.14. The existing RPM is unchanged.

## PATCH-20261112-01 — Release 67.14 Devices cards, Traffic refresh and version display

- Devices shows one clickable card per device and derives availability from the
  latest saved configured port and endpoint checks. Monitoring details use the
  same target matching. Optional alerts and management actions stay available.
- Move the collection-profile entry out of the sidebar. Network device
  Collection settings and existing direct links still work.
- Refresh all Traffic views in place with the active filters. Add manual
  reverse DNS for visible destinations, a compact Throughput chart and a
  short 24-hour retention label for saved history.
- Generate the displayed package version from RPM metadata in both build paths.
  Login and the console footer show `2.0.0-67.14.el10` in the upgrade RPM.
- Focused localhost HTTP, refresh-script, selftest and disposable package
  version checks passed. Live qualification and browser visual review remain
  pending.
- Verified two identical builds of `dist/netconfig-2.0.0-67.14.el10.noarch.rpm`
  and checked sign-in, Devices and Traffic against the packaged runtime.
  RPM SHA-256 `7ad975cd901542d8b5d1f6f90d582e087608be1cd0fed5518e5afe88f92d9880`.

## PATCH-20261111-04 — Release 67.13 configured-static route proof

- Pass the already validated running configuration into L3 collection and
  normalize configured IPv4 static routes without saving raw configuration in
  the topology tables.
- Add additive route-origin, route-proof and hashed config-evidence columns for
  SQLite and PostgreSQL upgrades.
- Mark only an active route matching configured VRF/destination/next hop as
  `CONFIGURED_STATIC / CONFIRMED`; keep dynamic protocols as
  `DYNAMIC_LEARNED / OBSERVED_CURRENT` and unproved active static entries as
  `OBSERVED_STATIC / OBSERVED_CURRENT`.
- Carry route proof through graph, REST API and Web evidence. Keep peer identity
  separate so confirmed route intent is not downgraded merely because the peer
  resolved through a unique on-link inventory Host/IP.
- Focused parser/collection/schema/graph/API/Web and negative-case checks PASS;
  legacy selftest ALL PASS. Full pytest is NOT_RUN because pytest is absent.
- Advance package identity to `2.0.0-67.13.el10` so `dnf upgrade` replaces
  67.12. Offline verification remains distinct from live qualification; no Git
  operation is performed.
- Build twice with source epoch `1794384000`; both verified RPMs are
  byte-identical. Final SHA-256:
  `2badc97c4d44743fd3894effb30d6f1f1f75ec230c4ca352dff9d922dbe92f7c`;
  payload SHA-256:
  `5aea107168437fe9258a6353058d5c87adcd987f517f93e72f0c1b5fab78f907`;
  118 payload entries, 573836-byte RPM.
- Record the rejected first build truthfully: an incorrect `el10` argument
  produced release `67.13el10`; independent verification rejected it. The
  corrected `.el10` build overwrote that file and is the only delivered RPM.

## PATCH-20261111-03 — Same-subnet next-hop resolver repair

- Repair the data layer behind the 67.12 display option: when fresh peer
  interface evidence is absent, resolve a gateway from a unique Network-device
  Host/IP only when fresh same-VRF connected evidence proves it is on-link.
- Emit `INVENTORY_HOST_ON_LINK`, medium confidence and the connected-prefix
  proof through the graph and REST API. Keep exact interface-IP resolution at
  high confidence.
- Keep duplicate Host/IP, off-link, cross-VRF and stale cases fail-closed as
  ambiguous or unresolved; do not infer arbitrary devices from subnet
  membership.
- Add confidence and resolution evidence to the L3 Web table, allowing the
  shared-subnet option to display a real purple next-hop edge.
- Reproduce the original Cisco CLI collection/parser/persistence path and verify
  the graph, API and Web canvas. Seven focused assertions PASS; AST 3/3 and
  legacy selftest ALL PASS. Full pytest is NOT_RUN because pytest is absent.
- Source-only after 67.12; no version/RPM/generated metadata/SBOM/Git or live
  qualification change.

## PATCH-20261111-02 — Mandatory implementation-depth rule

- Record the user's exact rule: **修改不能只修表面, 底層邏輯要跟著修改一併同步改。**
- Require future fixes to trace and synchronize collection, normalization,
  persistence, resolution, API and UI behavior as applicable.
- Require regression evidence for the original failure and end-to-end result;
  adding only a control, label or presentation branch is not completion.
- Markdown only; no source, test, RPM, generated metadata/SBOM or Git change.

## PATCH-20261111-01 — Optional shared-subnet next-hop lines

- Add **Show next-hop lines on shared subnets** to Layer 3 and Combined topology.
- Preserve connected-subnet edges while optionally restoring the purple
  directional next-hop line, gateway IP, outgoing interface and aggregated
  route evidence.
- Keep the option off by default for display compatibility and preserve it
  across topology tabs, stale evidence, inferred FDB and unconnected-inventory
  controls.
- Add focused function and loopback HTTP regression coverage. Four direct
  assertions PASS; AST parse PASS. Full pytest is NOT_RUN because pytest is not
  installed in the current Windows Python.
- Package identity advances to `2.0.0-67.12.el10`; live AlmaLinux/device
  qualification remains deferred and no Git operation is performed.
- Two offline-helper builds using source epoch `1794355200` are byte-identical
  and pass independent RPM structure, identity, mode, dependency, scriptlet and
  source-byte verification. RPM SHA-256:
  `28ac2b937bc72bcc77cdd22a54ec5675b802396a2b56856a542ef3ccb6e3fa4f`;
  payload SHA-256:
  `0dbf362a43fbfebf34467fa75285414987fa94af0a4c89d598ac067ae60aa314`;
  118 payload entries, 569765-byte RPM.

## PATCH-20261110-01 — Operator-focused traffic, credentials, workspace, compliance and live trends

- Change Traffic summary windows to Now, 5 minutes, 1 hour and 24 hours. Rename
  Conversations to Connections while accepting the old query value. Remove raw
  flow rows from all unfiltered summary pages; expose a separate Raw records tab
  only after an IP/service filter and return only matching rows.
- Add admin-only, per-device Vault re-authentication and one-response display of
  that device's referenced SSH/Enable/SNMP saved values. Resolve references from
  inventory server-side; add CSRF, separate retry limiting, no-store responses,
  escaped values and value-free audit events.
- Add Settings → Optional workspaces for Alerts, Incidents and the complete
  Changes group. Default them hidden, remove their navigation/dashboard/search
  shortcuts when off, retain data and bookmarked direct pages, and move
  Compliance into its own always-visible navigation group.
- Replace the long Compliance fleet report with per-device summary widgets and a
  selected-device detail page containing the full control, evidence, result and
  remediation table. Audit execution and rule evaluation are unchanged.
- Auto-refresh Device Overview Monitoring trends from saved Sensor observations
  at a bounded interval. Pause while the browser/Overview tab is hidden; never
  start SNMP/device I/O from the refresh endpoint.
- Add focused regression coverage for the new Traffic, Vault, workspace,
  Compliance and trend-refresh contracts. Final AST parse PASS for nine runtime
  and three test files; legacy selftest ALL PASS; direct no-network functional checks PASS. Full pytest
  NOT_RUN because pytest is absent; loopback HTTP is blocked in this Windows
  permission profile. Packaged with the layered topology rework as
  `2.0.0-67.11.el10`; live AlmaLinux qualification remains deferred and no Git
  operation is performed.
- Build the unsigned offline-helper RPM twice with source epoch `1794268800`;
  both files are byte-identical. Independent RPM structure, identity, mode,
  dependency, scriptlet and source-byte verification passes. Final RPM SHA-256:
  `d4c51c7c95a3efe69522974f31d67fa49d03ae342f9b163a006b515a8851c7e1`;
  payload SHA-256:
  `e450e0e37aae29bbf58dbe9c772feedb3e096b96cf7101bb3e416becdf4205fd`;
  118 payload entries, 569383-byte RPM. Live AlmaLinux installation remains
  `NOT_RUN`.

## PATCH-20261109-02 — Topology model separation and usable layered diagrams

- Keep the public compatibility graph union, but expose explicit
  `physical_edges` (managed LLDP/CDP only) and `reachability_edges` (FDB/MAC
  forwarding evidence only).
- Collapse reciprocal LLDP rows into one physical device-pair edge and retain
  the exact port pairs/link count. Aggregate FDB evidence by managed path; keep
  reciprocal route/FDB evidence in the evidence tables while drawing at most one
  canvas line per relationship. Omit a next-hop chord when a shared connected
  subnet already expresses that hop.
- Replace circular placement with deterministic component/layer placement.
  Physical, L3 and Combined use separate v2 browser layout keys so stale saved
  v1 coordinates cannot mask the change.
- Label the canvas itself: LLDP/CDP shows both interfaces; connected subnets show
  interface/prefix evidence when available; next-hop lines show direction,
  next-hop and outgoing interface. Give physical, connected-subnet, routing and
  optional FDB reachability four distinct styles.
- Build directly-connected subnet edges from fresh prefix-bearing interface
  observations as well as route observations. Verify the two-router
  `10.1.1.5/30` + `10.1.1.6/30` case through one `10.1.1.4/30` subnet.
- Final source validation: compile PASS for five changed Python/test files;
  legacy selftest ALL PASS; seven direct topology assertions PASS; three focused
  HTTP test functions PASS across Physical/L3/Combined. Full pytest NOT_RUN
  because pytest is absent. Included in `2.0.0-67.11.el10`; live-device
  qualification remains deferred and no Git operation is performed.

## PATCH-20261109-01 — Mandatory user approval before AI file changes

- Add a highest-priority approval gate to `AGENTS.md`: no AI may create, edit,
  delete, rename, move, format or regenerate files without explicit approval for
  that specific scope in the current conversation.
- Clarify that read-only study/review/diagnosis is allowed, while "pick up" and
  similar continuation wording is not edit permission.
- Treat tests with generated output, metadata/SBOM refreshes, archives, RPMs and
  other build artifacts as writes requiring approval.
- Make approval task-scoped and non-transferable to later work; writable access,
  full-access mode and earlier edits do not create standing authority.
- Preserve the separate rule that Git operations require explicit current-chat
  authorization.
- Documentation only, explicitly requested by the user. No source, test, JSON
  metadata/SBOM, package, artifact or Git change is included.

## PATCH-20261106-02 — Release 67.10 topology diagram truth and canvas filtering

- Make **Physical** default to confirmed managed LLDP/CDP adjacency.  Retain
  FDB/MAC reachability evidence and API output, but do not draw it as a physical
  link unless the operator explicitly enables **Show inferred FDB paths**.
- Hide devices with no visible topology evidence from the default canvas and
  provide **Show unconnected inventory** for deliberate inventory review.
- Apply the same evidence-first canvas rule to Layer 3.  Combined defaults to
  physical/L3 evidence and keeps FDB paths opt-in, avoiding the previous
  near-full-mesh yellow-line presentation.
- Preserve stored evidence, topology API compatibility, downstream-impact rules,
  stale-route handling and DB-only page rendering.  No collection or device-I/O
  behavior changed.
- Replace the historical Web `v1.0` label with the full package identity in the
  shared footer: `NetConfig v2.0.0-67.10`.
- Validation: syntax compile PASS; legacy selftest ALL PASS; four focused direct
  topology HTTP/API assertions, one footer HTTP assertion and seven direct
  release identity/metadata assertions PASS. Full pytest/Ruff NOT_RUN because
  the current Windows Python lacks those modules.
- Advance the upgrade identity from 67.9 to 67.10. Two offline-helper builds are
  byte-identical and independently verified (118 payload entries, 561016 bytes).
  RPM SHA-256 `298ce372fcac1d7814d1301a4d9aa45774d65360fa615567a3e5f1cdbd3054fd`;
  payload SHA-256 `0661b69e2e555b282a0ddf5e049d00298ef2d39782e94342bec0f7c6da0b8cb4`.
  Unsigned/offline verified only; live AlmaLinux/DNF/systemd/SELinux/topology
  qualification remains NOT_RUN. No Git action or R68 claim.

## PATCH-20261106-01 — Grouped SNMP monitoring trends and Overview heartbeat charts

- Replace the default per-measurement row/history wall with server-rendered,
  multi-series SVG trend charts backed only by saved Sensor observations.  CPU
  overall/core/VDOM channels share one chart; other useful numeric readings are
  grouped by operational purpose.  VPN tunnel text states become per-tunnel
  Up/Down history.  Missing periods are left as gaps.
- Put Vendor monitoring near the top of the device SNMP page.  Keep current text
  status compact; place individual measurement rows and explicitly requested raw
  history under advanced disclosure.
- Add Device Overview monitoring before metadata.  Network selects VPN tunnel
  (or VPN-up count), CPU and memory.  System selects CPU, memory, disk and
  temperature.  Empty categories are omitted and Application-only devices do not
  enter the SNMP data path.
- Add one bounded multi-key history query to avoid N+1 database reads: at most
  100 Sensor keys and 400 observations per key.
- Validation: Python compile PASS; legacy selftest ALL PASS; focused HTTP smoke
  PASS for SNMP full page, Network Overview, System Overview and multi-key
  history. Full pytest and Ruff NOT_RUN because the current Windows Python lacks
  those modules. Package identity advances from 67.8 to 67.9. Two offline-helper
  builds are byte-identical; independent RPM verification PASS; SHA-256
  `132773fe3d63a2f331061ee8dd730a884f7389fd4472f5dc029af778f2680199`.
  Live AlmaLinux/DNF/systemd/SELinux/device qualification remains NOT_RUN; no
  Git or R68 action.

## PATCH-20261105-04 — Practical PRTG-replacement roadmap

- Add a canonical unassigned ten-part v2.x backlog to `ROADMAP.md`: generic
  Sensor/Channel architecture, dependency suppression, inherited object policy,
  controlled discovery/templates, availability/SLA, Remote Site Collector,
  pause/maintenance schedules, NOC views, notification policy/channels and a
  prioritized Sensor catalogue led by Ping and read-only SQL.
- Record the next interface-alert requirement: retain all port observations but
  do not alert for ordinary access-port endpoint shutdown; use explicit monitored
  infrastructure interfaces, shared Poll/Trap policy, Down/recovery confirmation,
  flap aggregation, upstream suppression and error-counter deltas/rates.
- Correct documentation interpretation: long-running real-environment use is not
  negated by the absence of a formal `TESTED` label.  Operational use, formal
  evidence and verification of new bytes are separate facts.
- Documentation only.  No runtime, schema, test result, RPM identity, release
  status, MC-12 assignment or Git operation.

## PATCH-20261105-03 — Enable secret precedence and route-status corrective RPM

- Fix Web-managed Cisco credentials where the same vault record is both SSH and
  Enable reference: prefer its explicit `enable_password`; do not overwrite it
  with the SSH login `password`. Preserve separate explicit/password-only Enable
  secret compatibility and all credential redaction/storage boundaries.
- When configuration collection fails before route commands, state that route
  learning was not attempted instead of adding a misleading generic failure.
- Regression: 67 PASS across three Enable storage forms, route feedback and the
  retained 67.7 legacy SSH/SHA-1 suite; compile PASS. Advance to 2.0.0-67.8 for
  dnf upgrade from 67.7. Live device result remains deferred; no Git/R68 action.

## PATCH-20261105-02 — Legacy ssh-rsa SHA-1 verification corrective RPM

- Live 67.6 testing reached Paramiko 3.5 but AlmaLinux rejected Cisco's valid
  `ssh-rsa` host signature with `sha1 is not supported by this backend for RSA
  signing`. Add a per-Transport verifier only for explicitly opted-in older
  devices; do not lower global crypto policy or change normal OpenSSH traffic.
- Strictly verify the PKCS#1 v1.5 SHA-1 DigestInfo block, then retain managed
  known_hosts matching/pinning before authentication. Reject tampering, changed
  host keys, RSA below 512 bits and every non-`ssh-rsa` backend rejection.
- Focused SSH/compatibility regression 23 PASS; Python compile PASS. Prior merged
  full-suite result remains 868 PASS / 15 skipped and is not relabelled as a new
  full run. Live Cisco/AlmaLinux success remains NOT_RUN for the new bytes.
- Advance RPM identity to 2.0.0-67.7 for dnf upgrade from 67.6. Preserve prior
  SNMPv3, Endpoint CSV, login responsiveness, evidence/routing/vendor and
  operator-workflow changes. No Git operation or R68 promotion.

## PATCH-20261105-01 — Merge November 1 review fixes into the 67.6 main line

- Merged branch `claude/test-633sv0` (PATCH-20261101-03: light drift checks on list
  pages, saved monitoring results with Check now, compliance-run RBAC, dashboard
  poll freshness, route-learning isolation) onto the user's 67.6 main
  (`f95187d`). Code merged without conflicts; ledgers kept both sides in date order.
- `tests/test_ssh_rsa512_backend.py` imported `cryptography` before its Paramiko
  skip guard, so the whole suite stopped on machines without the optional backend;
  both are now `importorskip`.
- Nine historical release tests (R60–R67.1) still required package release 67.2;
  they now check the current 67.6, as `test_r67_release_candidate.py` already did.
- Validation: full suite **868 passed / 15 skipped / 0 failed** (Paramiko 4.0 installed, so the RSA 512+
  loopback tests ran); legacy selftest ALL PASS. Release metadata regenerated for
  2.0.0-67.6. Live devices/PostgreSQL/AlmaLinux/LIVE_RC NOT_RUN.

## PATCH-20261104-04 — RSA 512+ older-device SSH backend

- Replace the runtime path behind the per-device Older-device SSH compatibility
  checkbox with an isolated Paramiko 3.5 SSHv2 backend. It covers legacy KEX,
  cipher and MAC plus RSA host keys from 512 bits; normal devices retain OpenSSH.
- Verify/pin the live host key before password/private-key authentication.
  Reject changed keys and RSA below 512. Preserve CLI PTY, NETCONF subsystem,
  prompt/command handling, timeouts, trace callbacks and credential separation.
- Add real loopback handshakes for RSA 512/1024/2048, changed-key rejection and
  below-minimum rejection before auth. No IP-specific exception/global policy.
  Final related regression: 99 PASS / 2 explicit Windows POSIX-mode exclusions,
  38.47 s; selftest ALL PASS. Excluded 0600/0755 checks remain verified by the
  RPM structure/mode gate rather than simulated on Windows.
- Advance package identity to 2.0.0-67.6. Require `python3-paramiko >= 3.5` and
  `< 5` with correct RPM comparison flags; EPEL 10 supplies 3.5.x. Two offline
  builds are byte-identical and independent verification passes. Final RPM
  SHA-256 `1b9727d7761ce03ebd7e80eead5fcfe682db49eacd86c857bce8dccb8a41c0c4`;
  delivery folder `C:\Users\mattlai\Downloads\netconfig-20261104-67.6`.
  Live Cisco/AlmaLinux install/systemd/SELinux qualification remains NOT_RUN.
- Preserve prior SNMPv3, Endpoint CSV, history/evidence/workflow corrections.
  No Git/deployment/R68 promotion; status IMPLEMENTED_TESTING_DEFERRED.

## PATCH-20261104-03 — Deliver SSH/SNMPv3 fixes as 67.5

- Additional user report: Cisco Unknown community name counter 26. Explained
  cumulative semantics and before/after poll check; added a v2c manual-community
  override regression. No runtime change/counter reset/assumed credential value.
  User confirmed v2c. Final packaging checks: 51 PASS / 3 deliberate exclusions,
  14.36 s; no Git-index test run. Actual community must still match device config.

- User's new error confirms legacy mode supplied unsupported ssh-dss. Package
  existing compiled-capability filtering and SNMPv3 credential/test fixes as real
  Release 67.5, preserving SSHv2, host-key checks and per-device opt-in semantics.
- Runtime unchanged from 150 PASS / 6 Windows exclusions + selftest ALL PASS.
  Packaging-focused checks, two identical builds and independent verifier are
  recorded externally. This fixes the reported parameter error, not a promise
  that later real Cisco handshake/authentication stages have passed.
- Delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.5\netconfig-2.0.0-67.5.el10.noarch.rpm
  with SHA256SUMS/report. Preserve prior 67.4 output; unsigned offline helper RPM,
  no SRPM/canonical AlmaLinux or live device qualification. No Git/deployment/R68
  promotion. Identity/docs/installer/metadata/tests synced; status stays deferred.

## PATCH-20261104-02 — Opt-in SSH compatibility for older Cisco algorithms

- Keep SSHv2. Existing per-device legacy option now says Older-device SSH
  compatibility. Filter default KEX/key/cipher additions using local ssh -Q,
  bounded/cached by executable identity; omit removed algorithms such as ssh-dss.
  Explicit overrides keep their meaning. No global policy edits/automatic retry.
- Parse negotiation failures into clear action text instead of an auth/bytes
  error. Detect during read or EOF; preserve host-key verification, target-after--,
  normal auth handling and modern defaults. Compiled support cannot guarantee
  system-policy approval; no real Cisco login is claimed.
- 150 related PASS / 6 Windows exclusions, 100.42 s / 7 modules;
  17 new SSH cases, SNMPv3 regressions retained. Exclusions: first-admin POSIX
  mode plus five existing gNMI os.fchmod cases, not changed or simulated. Initial
  checkbox/CSP test assumption corrected. Selftest ALL PASS; compile PASS; Ruff
  clean in checked changes; local OpenSSH -G parsing PASS without network I/O.
- SNMPv3 code and connection-test merge fix preserved. Docs/metadata synced.
  No Git/build/version bump/deployment. Existing 67.4 RPM unchanged and excludes
  both new repairs; next package must increase Release for upgrade.

## PATCH-20261104-01 — SNMPv3 missing credentials and Test connection selection

- Fix reproduced None.encode from missing SNMPv3 authentication password; reject
  missing username/passwords with field-specific SNMPError before I/O, including
  direct key localization. Preserve explicit noAuth, privacy/auth password reuse
  and credential whitespace; never downgrade authentication to hide missing data.
- Test connection honors manual/saved mode. Manual edits override their separate
  original SSH/SNMP bases; blank fields retain stored passwords even when hidden
  selects are not submitted. Saved mode ignores forged manual fields. No secret/
  inventory changes; existing audit/host-key behavior retained. Form help updated.
- 123 related PASS / 2 Windows exclusions, 100.50 s / 7 modules;
  24 new regressions. Selftest ALL PASS, compile PASS, Ruff 0 new / 3 baseline;
  checked changes have no private-key/token signatures. Docs/metadata synced.
- No Git/build/deployment/version bump. Source identity 2.0.0-67.4, delivered RPM
  unchanged and does not include the fix. Next RPM needs higher Release; live
  FortiGate/AlmaLinux/PG not verified. Fixed prior malformed delivery-path Markdown.
- User's later Web reports supersede the old no-8778 snapshot as a current claim;
  the large-database startup's exact cause was never established.

## PATCH-20261103-03 — Package Endpoint CSV as 67.4

- User requested a new RPM. Advance the real Release from 67.3 to 67.4, with spec,
  canonical banners, installer example, release metadata and identity tests synced.
- Includes filtered Endpoint CSV and prior fixes; runtime code is unchanged from
  the 96 PASS / 1 Windows exclusion export checkpoint (selftest ALL PASS). Final
  packaging checks, two identical builds and independent verifier are recorded
  externally, avoiding source/artifact checksum cycles.
- Final packaging/source/CSV/cleanup tests: 37 PASS / 3 deliberate exclusions,
  9.10 s. Two identical RPM builds, verifier PASS, 101 packaged Python/launcher
  files compile; Ruff clean in changed packaging Python. No Git-index test run.
- Deliver `C:\Users\mattlai\Downloads\netconfig-20261103-67.4\netconfig-2.0.0-67.4.el10.noarch.rpm`
  with SHA256SUMS/report; preserve 67.3. Unsigned offline helper RPM, no SRPM.
- Startup issue remains OPEN: 104 GB DB, no 8778 at last report, progressing I/O;
  exact stage unknown. This CSV package is not its fix; do not interrupt current
  initialization merely to install it. No Git/deployment/live qualification/R68
  promotion; status IMPLEMENTED_TESTING_DEFERRED. Source metadata regenerated.

## PATCH-20261103-02 — Export matching Endpoints to CSV

- Source-only: add authenticated Export CSV to /endpoints, preserving q/device
  filters and the existing correlation/uncertainty contract. No extra collection
  or DB mutation. CSV includes IP, MAC, likely switch/port, VLAN, result/confidence,
  direct-proof/IP-freshness flags and separate candidate/transit/outdated lists.
- One row per distinct IPv4/IPv6; MAC-only rows retained. Empty export has headers.
  UTF-8 BOM, csv.writer quoting and spreadsheet formula-prefix escaping. Existing
  viewer access and anonymous/disabled-user rejection apply; no-store response.
- Validation: 96 PASS / 1 Windows POSIX first-admin exclusion, 45.72 s; selftest
  ALL PASS; runtime + new regression compile; Ruff 0 new / 6 baseline. Initial
  legacy-session fixture issue corrected using the real managed session.
- Docs and source metadata synchronized. No Git/build/version bump/deployment;
  source identity still 2.0.0-67.3 / IMPLEMENTED_TESTING_DEFERRED. Delivered 67.3
  RPM unchanged and does not include this export. Later upgrade needs new Release.
- User's separate 104 GB SQLite startup investigation remains OPEN: read/write
  counters advance, 8778 absent; exact SQL/stage unconfirmed. Python RSS ~35 MB,
  not the 13.1 GB service/cgroup accounting. No live resolution is claimed.

## PATCH-20261103-01 — Deliver current corrective source as an offline RPM

- User confirmed installed 2.0.0-67.2.el10. Advance actual RPM Release to
  67.3 for dnf upgrade, with synchronized source identity/metadata/installer
  example/canonical banners and identity tests. Preliminary 67.2 same-version
  test builds are external proof only, never the delivered artifact. Old
  project-root RPM remains unchanged. No new feature phase or R68 promotion.
- Includes the Nov 2 SQLite history cleanup fix, Nov 1 evidence/routing/vendor
  measurements and Oct 25 Account/credential/flow-history corrections. Current
  runtime repair hashes match the prior 211 PASS / 2 Windows exclusion checkpoint;
  no full-suite rerun is asserted for this documentation/packaging-only task.
- Existing Python offline builder; fixed epoch 1793664000. Final two-build byte
  comparison, independent verifier, packaged Python compilation and component
  presence checks recorded outside source in the delivery report/SHA256SUMS.
- Output: C:\Users\mattlai\Downloads\netconfig-20261103\netconfig-2.0.0-67.3.el10.noarch.rpm.
  Unsigned, offline-verified only; no SRPM or canonical rpmbuild/live AlmaLinux
  install-upgrade/systemd/SELinux/latency/PostgreSQL qualification is claimed.
  No Git/R68 promotion; status IMPLEMENTED_TESTING_DEFERRED.
- READMEs, AI_HANDOFF and source metadata synchronized. Existing config/state
  preservation remains. First updated start may take longer to create indexes.
- Final 67.3 identity/source/cleanup regression: 18 PASS / 3 deliberate exclusions
  in 4.19 s (qualification-runner environment cases and POSIX CI mode assertion).
  Git-index checks were not run. Final artifact hashes are external to source.

## PATCH-20261102-01 — Keep SQLite sign-in responsive during Sensor history cleanup

- User's live stack located /login and SNMP waiting for the shared SQLite lock
  held by monitor-driven Sensor retention. Added time/ID indexes, and moved
  file-backed SQLite cleanup to an independent mode=rw connection with a 50 ms
  writer-busy timeout. It releases no shared web locks because it takes none.
- Portable indexed ID subquery limits each table to 500 rows per attempt and
  commits each batch. Backlog retries on subsequent records after >=1 s; a
  completed sweep waits 1 h; failed cleanup backs off 60 s with sanitized logging.
  No unbounded drain loop, new idle timer, or unlimited deletion statement.
- Save new observations/transitions before cleanup. Failure cannot discard them.
  In-memory maintenance skips a busy lock or pre-existing transaction. Existing
  adapters/security and 30/180-day Sensor retention unchanged; physical expiry
  may lag during backlog/idle/outage. Separate NetFlow history unchanged.
- Validation: 211 PASS / 2 Windows POSIX permission assertions excluded,
  13 modules / 108.01 s; selftest ALL PASS; 100 runtime + new test file
  compile; Ruff clean on changed Python. HTTP healthz/login remain responsive
  while real cleanup SQL is paused. Busy external writer defers safely and later
  recovers. Index upgrade, bounded expiry, boundary preservation, failure evidence,
  transaction ownership and offline PG SQL compatibility covered.
- Initial harness error (salt vs pw_salt/iters) corrected; broad-run Windows
  secure-file POSIX-mode failure excluded without relaxing product safeguards.
  Existing November 1 files preserved byte-for-byte. Checked changes have no
  temporary files/private-key/token signatures. Source metadata regenerated.
- Canonical root only. No Git/RPM/version bump/deployment; package 2.0.0-67.2 /
  IMPLEMENTED_TESTING_DEFERRED. Existing RPM unchanged and excludes this fix.
  Live AlmaLinux latency, real PostgreSQL/devices and LIVE_RC NOT_RUN; one-time
  index creation on existing large databases may add startup time.

## PATCH-20261101-03 — Review of PATCH-20261101-02: four October 31 audit items fixed, collection robustness

- Status: Ready for integration (source/local validation only). Package stays
  `2.0.0-67.2` / `IMPLEMENTED_TESTING_DEFERRED`; no schema change.
- **Login delay (probable root cause):** the landing page after sign-in (Devices
  home) built a full unified diff of baseline vs current config for every device
  just to show a drift badge, and also read each full config to test that it
  exists. Measured locally: 40 drifted devices with 9,000-line configs took 22.8 s
  vs 0.05 s with the new `ConfigStore.drift_state()` hash check (identical
  answers). It was intermittent because cost appears only when configs drift. The
  dashboard's drift count uses the same light check. Full diffs remain on the device
  page and the drift API.
- **Hidden live checks on device tabs:** rendering a System/Application device page
  ran live TCP/UDP port checks (1.5 s timeout each) and HTTP/TLS checks (5 s each),
  even when the Monitoring tab was never opened. The panels now show the latest
  saved results (same table background monitoring and alert rules use) with the
  check time, and an explicit **Check now** button (`/device-monitor-check`,
  operator/approver/admin, audited). Background checks are off by default; the
  panel links to Settings → Monitoring.
- **Viewer compliance execution:** `/compliance-run` had no role check; any
  signed-in user could start a fleet audit that writes results. Now operator or
  higher (the `collect` permission); viewers still read results and see no button.
- **Stale overview status:** the dashboard counted a device as reachable from its
  last SNMP poll however old. Only polls within 3× the poll interval (minimum 1 h),
  or 24 h when the poller is off, now count; older ones show as "not polled in the
  last …".
- **Route learning can no longer fail config collection:** the new UNSUPPORTED
  branch in `collect_from_session` ran outside error handling (and read
  `driver.name` directly). It is now guarded, and `Manager.collect` isolates any
  route-learning exception so the config snapshot is always saved, as its comment
  promises. The device-page "Collect config + routes" button now returns to that
  device instead of the routing topology page.
- **Possible location wording kept consistent:** Traffic host labels used only the
  old `attachment` field, which is now always empty for single FDB observations;
  they show "probably on <switch port>" from `observed_location`. The vendor
  telemetry panel quotes the FortiGate CPU/memory defaults only for the FortiGate
  profile.
- Tests: three `test_mc4` endpoint tests updated to the PATCH-20261101-02 rule (a
  single FDB port is CANDIDATE / LOW, `attachment` None, `observed_location` set);
  new tests for light drift checks, saved monitoring results without device I/O,
  Check now RBAC/audit, viewer compliance 403, dashboard poll freshness, route
  collection isolation, device-page return, and the Traffic location label.
- Validation: full suite **794 passed / 15 skipped / 0 failed**; legacy selftest ALL PASS; ruff adds no
  findings. Release metadata regenerated (not a candidate freeze). Live
  PG/devices/LIVE_RC NOT_RUN.

## PATCH-20261101-02 — Restore evidence files without reverting October 25 changes

- Restored `web_evidence.py`, `vendor_measurements.py`, `test_evidence_repairs.py`
  from the prior completed checkpoint, plus required runtime/UI/profile/CLI/test
  integration. All three new files match that checkpoint's exact SHA-256 hashes.
- Single FDB locations remain CANDIDATE / LOW with `attachment=null` and a useful
  `observed_location`; they do not prove direct attachment or auto-select an
  endpoint-IP planning target. Known transit, ambiguity and old data are explicit.
- Routing topology navigation, per-device collection status and explicit config +
  route collection restored. Collection saves a config snapshot; opening pages
  does not collect. Existing methods, expiry and RBAC/CSRF remain enforced.
- Declarative numeric measurements, range/threshold checks and scoped history
  restored. FortiGate CPU defaults 80/95%, memory 80/90%, valid range 0..100.
  Defaults are adjustable product policy; invalid readings/missing CPU-memory
  policy are Unknown. Uploaded MIBs alone do not supply all-vendor health rules.
- Preserved October 25 Account/password, per-device credential cleanup, quiet
  unconfigured NetFlow history and POSIX metadata sorting. Six protected files
  are byte-identical; four protected Account/form functions are AST-identical.
- Validation: 335 PASS / 2 Windows POSIX-mode assertions deselected, 23 modules,
  161.84 s; legacy selftest ALL PASS; 100 runtime files + changed regressions
  compile; Ruff 0 new / 23 baseline. No secret signatures/temporary files
  found in checked changes. Existing RPM hash unchanged.
- READMEs, Web guides and AI_HANDOFF synchronized; source metadata regenerated
  and checked at closeout. Package stays `2.0.0-67.2` / IMPLEMENTED_TESTING_DEFERRED.
  No Git, RPM build, new visual review, live device/PostgreSQL/AlmaLinux or LIVE_RC
  claim. Login delay and unrelated October 31 audit issues remain unresolved.
- External proof: `C:\Users\mattlai\AppData\Local\Temp\netconfig-restore-merge-5846c8b23b8c48be884419f485a5fc10`.

## PATCH-20261025-01 — Review of the 2026-10-24 changes: credential cleanup, quiet unconfigured flow history, Account page

- Status: Ready for integration (source/local validation only). Package stays
  `2.0.0-67.2` / `IMPLEMENTED_TESTING_DEFERRED`; no schema change.
- **Device credentials no longer pile up in the vault.** The PATCH-20261024-01 form
  created a new `<device>-ssh-<id>` / `<device>-snmp-<id>` entry on every save in
  "Enter credentials for this device" mode (the username field is prefilled, and the
  SNMPv3 protocol selects always post), and never removed the previous one. Now an
  unchanged own entry is kept as is; a replaced own entry is deleted after the device
  is saved, but only if no device or protocol profile still refers to it. Shared
  (user-named) secrets are never deleted. A device whose credentials are its own
  entries reopens in "Enter credentials" mode instead of showing the generated name.
- **NetFlow history stays quiet when no History database is set.** The 24-hour
  history switch is on by default; on installs without a History PostgreSQL
  database the receiver buffered 20,000 flows it could never save, and Traffic pages
  showed permanent red "write error" / "History is incomplete" messages. A missing
  database is now "not configured": nothing is buffered or counted as lost, and a
  muted note links to Database settings. An unreachable configured database still
  buffers and reports errors exactly as before. Picks up a newly set database within
  about 5 seconds.
- **Account page** (`/account`, `/account-password`): every signed-in user can see
  their role and change their own password (current password required, password
  policy, failed attempts throttled with the sign-in limiter and audited). Other
  sessions of that user end; this browser gets a fresh session. The header user name
  links to it. Previously only administrators could change passwords in the UI.
- **Release metadata order is OS-independent.** `tools/release_metadata.py` sorted
  `Path` objects, which compare case-insensitively on Windows, so Windows-generated
  SBOMs failed `--check` on Linux. Files are now sorted by POSIX relative path.
- Test fixes: `test_netflow_summary_is_aggregated_and_raw_rows_are_advanced` used 1970
  timestamps that the new 24-hour device window correctly drops (was failing on the
  pulled tree); two history tests that modelled an outage with "no database" now use
  an unreachable database. New tests: 3 credential-cleanup, 2 unconfigured-history,
  2 account.
- Validation: full suite **748 passed / 15 skipped / 0 failed**; legacy selftest ALL PASS; ruff clean on changed files. Release
  metadata regenerated (not a candidate freeze). Live PG/devices/LIVE_RC NOT_RUN.

## PATCH-20261024-01 — Six workflow repairs and operator-first change guidance

- Source-only corrective; no Git, version increase, RPM or deployment. Package
  remains `2.0.0-67.2` / `IMPLEMENTED_TESTING_DEFERRED`.
- Fixed device-only credentials overwriting shared secrets; manual SSH/SNMP now
  use unique entries, preserve previous blank passwords and ignore manual inputs
  in saved mode. Validation precedes rename/credential writes and errors retain
  safe form fields, not secrets.
- Fixed silently ignored Settings numbers and invalid ranges; explicit errors,
  candidate-before-publish saves, created/unlocked-vault requirement and visible
  email/OAuth/History credential storage failures. Prior credentials restored on
  failure where possible; failed recovery is not hidden.
- Fixed Collect/SNMP/unlock context loss with same-device tabs, per-session result
  feedback, Last error and safe same-site return paths including workflow IDs.
- Fixed exporter selection using a top-12 ranking: complete independent choices
  include DB-only senders after restart, pending/current and selected empty sender;
  DB lookup failure is visible. Raw analysis remains bounded at 200,000 DB rows.
- Incident Workflow now presents next step, status, reviewed targets, readable
  path/setting/value summaries and closed Advanced details; inline unlock retains
  context. Approval, frozen snapshots, verification/recovery and RBAC/CSRF remain.
- Honest partial-save reporting preserves possibly attached credentials; no
  cross-file atomic-transaction guarantee or automatic device rollback is claimed.
- Validation: 204 related PASS / 5 deliberate deselections; selftest ALL PASS;
  isolated browser light/dark and unlock/return checked. Final wording/anchor
  follow-up: 204 PASS / 5 deselected in 150.81 s; 98 Python files + new regressions
  compile; Ruff 0 new / 9 baseline findings. No temporary source files or
  private-key/access-token signatures found in checked changes.
  Live PG/devices/AlmaLinux/LIVE_RC NOT_RUN.
- README, packaged README, R65 guide, AI_HANDOFF and source metadata synchronized.
  Existing RPM is stale; rebuild and live qualification remain separate tasks.

## PATCH-20261022-02 — NetFlow 24-hour PostgreSQL history

- Status: Ready for integration (source/local validation only).
- Target release: unchanged `2.0.0-67.2`; `IMPLEMENTED_TESTING_DEFERRED`.
- Scope: dedicated raw-flow PostgreSQL table, bounded asynchronous batch writer,
  UUID-idempotent retry, fixed rolling 24-hour reads/idle retention maintenance,
  database-first global/device Traffic, visible fallback/drop/truncation status,
  NetFlow settings, offline tests and opt-in real PostgreSQL qualification.
- Credentials: reuse the existing History PostgreSQL connection and vault
  password; independent of SNMP History enable/retention. No private credentials
  are duplicated into configuration or status. No Core DB migration.
- Limits: queue 20,000; batch 500; newest 200,000 DB rows per analysis plus
  bounded pending, with explicit incomplete-results warning. No disk spool,
  exporter-time/sampling correction, IPFIX or cross-exporter deduplication.
- Retention: reads exclude >24 h immediately; cleanup normally every minute,
  bounded deletion transactions, faster while backlog remains. Physical cleanup
  can lag and requires an active collector/database connection.
- Validation: **136 PASS / 1 SKIP** focused/related regressions; selftest ALL
  PASS; 93 Python files compile in memory; Ruff 0 new findings (8 pre-existing).
  Real PostgreSQL, Linux service,
  actual upgrade, sustained-load and LIVE_RC tests are not inferred from fakes.
- Packaging: existing RPM is stale relative to these sources. No new package
  build, version change or Git synchronization. Source metadata regenerated.
- Initial test harness/case-placement errors were corrected; one interrupted
  expanded run is not counted as PASS. Final evidence is the completed 136/1 run.
- Rollback: disable Save flow history and restart; receiver retains its original
  memory mode. Dedicated history table is left intact; no destructive rollback.
- Next: complete local checks, qualify on isolated PostgreSQL/AlmaLinux, then
  rebuild an explicitly selected package. Existing expired data cannot be restored.

## PATCH-20261022-01 — Same-version RPM for installed-host upgrade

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

## PATCH-20261018-01 — Console usability round

- Status: Ready for integration (source/local validation only).

Everyday-use improvements across the web console. No schema change, no new
network-write authority; rendering still never contacts devices. The page shell,
navigation, sign-in, Devices home, Add/Edit Device form, CSV import, search and
paged Audit / Run Log now live in `web_ux.py` (`WebUxMixin`); `web.py` shrinks to
~207 KB, well under the structural-split gate.

- **Navigation:** collapsible sidebar groups (state remembered per browser) so
  Settings/Users/Help are reachable without scrolling; change pages grouped under
  **Changes** (Change requests, Change workspace, Scripts & quick runs, Compliance
  & drift); on phones the menu collapses behind a **Menu** button so page content
  comes first; header search box.
- **Sign-in:** a signed-out GET is sent to `/login?next=…` and returns to that page
  after sign-in; `safe_next_path` accepts only same-site paths (no `//host`,
  schemes, backslashes, `/login`, `/logout`, `/api/`).
- **First admin from the browser:** with no users, a one-time setup code (hash kept
  in memory, 24 h) is written to the service log and a 0600 file
  `first-admin-setup-code` in the data directory; `/setup-admin` needs the code,
  enforces the password policy, is throttled, serialized, closes once a user exists,
  and deletes the code. `netconfig user add` still works.
- **Devices home:** groups open by default; new **Alerts** column (open/acknowledged
  count, critical in red); **Import CSV** next to Add device.
- **Dashboard:** network-first tiles (devices reachable, config changes 24 h,
  compliance, waiting for approval, critical alerts + incidents), a **Needs
  attention** list (unreachable devices, approvals, critical alerts, drift, failed
  collections), recent configuration changes and top traffic; empty correlation
  tables collapse to one line; analysis-engine stats move to a closed section.
- **Add/Edit Device:** choose *saved vault secret* or *enter credentials* (the unused
  set is disabled, so typed values can no longer merge into a shared secret by
  accident); SNMP fields appear only for the selected version; options explained;
  **Test connection** (`/device-test`, approver/admin, audited) signs in over SSH and
  reads the SNMP system group without saving anything (the first SSH test pins the
  host key, as the first collection would).
- **CSV import** (`/device-import`): paste or choose a file, per-row validation and
  preview, then create; credentials by vault secret name only; existing names are
  never changed; template download; 1 MB / 2,000-row limits.
- **Tables:** click-to-sort headers (keyboard accessible) and a row filter on tables
  with 10+ rows, site-wide; Audit and Run Log page by 100 instead of truncating.
- **Device page:** tabs (Overview, Configuration, SNMP, Traffic, Monitoring, ARP / MAC).
- **Search** (`/search`): devices, IP/MAC (endpoints + ARP), alerts, incidents,
  groups; saved records only.
- **Small fixes:** footer shows the server time zone; duplicate Settings heading removed.

Tests: new `tests/test_web_ux.py` (30); updated `test_css_regression_review.py`
(reads `web_ux.py` too), `test_mc9_operations_correlation_console.py` (new dashboard
heading). Legacy selftest ALL PASS. Full suite: **677 passed / 14 skipped /
0 failed**; ruff adds no new findings. SBOM / release manifest regenerated (not a
candidate freeze). Release stays `2.0.0-67.2`, `IMPLEMENTED_TESTING_DEFERRED`;
LIVE_RC gates remain mandatory.

## PATCH-20261017-02 — Security policy fixes and NetFlow traffic analytics

- Status: Ready for integration (source/local validation only).

**Security policy fixes.** `POST /api/v1/protocol-profiles` now requires an
approver/admin token, matching the console's `manage_devices` rule (operators keep
`/api/v1/protocol-collect/`). `debug:create` and `debug:admin` token scopes now
require the admin role; `debug:read`/`debug:download` stay delegable by design
(support-bundle tokens). Token verification drops any stored scope above the
token's role, so tokens issued before a minimum role was raised lose it.
Operator-facing passwords (console create/update, CLI `user add`/`user passwd`)
need 12–1024 characters and must differ from the username; `/user-update`
validates before changing the role. Model primitives stay permissive.

**NetFlow parser and analytics.** NetFlow v9 IPv6 addresses (fields 27/28) are
decoded instead of being dropped as empty strings. New direction-aware
`analyze_traffic()`: local vs remote hosts (private/CGNAT/ULA/link-local or known
inventory/ARP host), per-host sent/received bytes, port-based service names that
ignore ephemeral reply ports, sessions as unique client/server 5-tuples (both
directions and repeated records count once), average and peak rate on one
interval grid (average can never exceed peak). `netflow_max_flows` default rises
from 500 to 10000 per exporter; an existing saved value still applies.

**Traffic views.** `/traffic` is rebuilt FortiView-style in `web_traffic.py`:
Sources / Destinations / Services / Conversations / Exporters views, time-range
and exporter filters, address/service drill-down, KPI tiles, an SVG throughput
chart with keyboard-accessible crosshair tooltip and table fallback, sent/received
split bars and session/rate meters (palette validated for light and dark), host
identity from inventory names, ARP MAC/learning device and endpoint attachment,
and a warning when the flow memory limits coverage. Optional reverse-DNS names
(`netflow_resolve_names`, default off, Settings → NetFlow) come from a bounded
background cache and never block rendering; names are escaped as untrusted text.
The device page NetFlow section reuses the same tables and keeps the exporter
diagnostics. Rendering still never contacts devices.

**Tests.** 11 tests that asserted pre-rewrite console wording or the operator
profile-save form were updated to the current wording carrying the same
guarantee (one dashboard assertion on release-qualification wording was replaced
with the page's no-device-change statement). New:
`tests/test_security_policy_fixes.py` (10) and
`tests/test_netflow_traffic_analytics.py` (21). `tools/release_metadata.py` now excludes `.ruff_cache` (it previously listed lint-cache files in the
SBOM, so running ruff broke the drift check; also added to `.gitignore`), with
`tests/test_release_metadata_excludes_caches.py`. Full suite: **647 passed /
14 skipped / 0 failed**; ruff adds no new findings. SBOM / release manifest were
regenerated to match current source; this is not a candidate freeze and assigns
no release identity. Release stays `2.0.0-67.2`, `IMPLEMENTED_TESTING_DEFERRED`;
all LIVE_RC gates remain mandatory.

## PATCH-20261017-01 — Operator-facing console wording

- Status: Ready for integration (source/local validation only).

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

## PATCH-20261016-02 — Working-folder reconciliation

Pinned the active Windows source root to `C:\Users\mattlai\Projects\netconfig`
in agent instructions, current handoff, baseline, continuation prompt and README.
Added a NetConfig-only routing guard to the old shared launch folder without
changing unrelated projects. Historical source ZIP/RPM pointers cannot override
the active tree. Added a root-anchored Windows test runner and compatibility
forwarder; no hardcoded old test-dependency import path remains in the runner.

Audit reviewed all 133 accessible prior turns and verified **468/468** staged
non-cache files already matched the canonical tree before this maintenance.
Root selection was 2026-08-18; the first verified later alternate-tree product
editing was 2026-10-15. Those changes were already promoted on 2026-10-16; no
missing staged changes were found. Redundant staging is retired recoverably.
See `WORKSPACE_AUDIT_2026-10-16.md` for the timeline, recovery and validation.

This changes tooling/docs, not product runtime, release identity or Git history.
The App's shared-project binding cannot be changed through available tools and
remains explicitly distinct from the source workdir. Candidate metadata/freezing
and LIVE_RC qualification remain outstanding.

Completed validation: **51 PASS** (3 path-runner, 45 Web controls, 3 existing
canonical/structure checks); legacy selftest **ALL PASS**; compile **2/2 PASS**;
focused Ruff **PASS**. Original 468-file hash check has **0 unexpected changes**.
Evidence: 2026-10-16 09:43:43 UTC+8 (Taiwan). See the workspace audit for the
initial environment-only Temp errors and recoverable archive paths.

## Web UI feature-coverage & NetFlow usability corrective — 2026-10-09

Corrective maintenance on the R67.2 baseline; no schema or public REST contract change, and no new network-write authority. All additions stay within the existing read-only/approval-gated boundaries.

- **Re-applied two hot-path performance fixes** that a prior ZIP-based rebuild had reverted: `Inventory.get_by_host()` (single indexed lookup) now backs `Manager.device_by_host()` on the syslog/SNMP-trap ingestion path instead of a per-packet full inventory scan; `Manager._inventory_with_sysname()` does one bulk `all_facts()` join for `topology_identities`, `topology_graph`, and neighbor analysis instead of an N+1 `get_facts()` call per device.
- **Closed the SNMP vendor-profile web gap.** The declarative vendor-profile framework was manageable only from the CLI. The `/snmp` fleet page now renders a management section (`render_vendor_profile_admin` in `web_ui.py`) listing loaded profiles (built-in vs operator-installed) and surfacing validation errors; operators with `manage_devices` can upload/validate a JSON profile (`/vendor-profile-upload`), reload from disk (`/vendor-profile-reload`), and remove operator-installed profiles (`/vendor-profile-delete`), mirroring the MIB library. Built-in profiles remain read-only. CSRF-protected and role-gated.
- **Made received NetFlow meaningful on the device page.** `render_netflow_section` previously showed a dead-end "no flows received" note whenever a device's flows did not match. Flows are matched by the exporter's UDP source IP (which must equal the device Host/IP); the section now distinguishes three real cases: (1) datagrams arriving from a different source IP — lists the actual exporters and points to `/traffic`; (2) datagrams received from this host but no decoded flow records yet (awaiting a NetFlow v9 template; IPFIX/v10 not decoded); (3) nothing received — keeps the export-configuration hint. The global `/traffic` page already aggregated across all exporters and is unchanged.
- **Kept the PH-1 structural split gate green** by placing the new vendor-profile renderer in `web_ui.py` (web.py stays under the 240 KB / 4000-line limits).
- **Tests:** added `tests/test_vendor_profile_web_admin.py` (5) and `tests/test_netflow_device_diagnostics.py` (4). Regenerated SBOM/RELEASE_MANIFEST. Full suite green; `ruff` introduces no new findings.

## R60 Appliance Reliability & Lifecycle Hardening — 2026-09-24

Added release-60 appliance lifecycle hardening: offline-safe checksummed local-state snapshot/verify/restore, external secret/certificate preservation fingerprints, explicit PostgreSQL rollback DB switching, R59→R60 fail-closed upgrade/downgrade wrapper with runtime service masking and service-state restoration, disk-space preflight, lifecycle retention candidates, fixed-name live qualification hooks, and an R60 evidence runner. No MC-12 or new device execution authority is introduced.

## Q2 qualification harness — 2026-09-24

Added a non-product-runtime production qualification harness: `qualification/q2_runner.py`, bounded regression runner, machine-readable Q2 gate catalog, fixed-name live-hook contract, Q2 wrapper/source gates, focused tests, evidence bundle checksums/redaction, and synchronized roadmap/handover/testing/security documentation. Product RPM release remains 59 and MC-11 authority is unchanged.

# NetConfig Patch Ledger

## PATCH-20261016-01 — Web UI control coverage corrective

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

## PATCH-20261013-01 — Roadmap and all-Markdown truth synchronization

- Status: documentation complete; product remains `IMPLEMENTED_TESTING_DEFERRED`.
- Scope: reconcile all discovered Markdown files, refresh the complete documentation inventory, synchronize current canonical state and next action, and preserve historical release/test evidence with explicit chronology markers.
- Current corrective scope: Vendor Profile framework and Web administration, restored indexed source lookup/bulk topology facts, NetFlow exporter/template diagnostics and current-source Application-only isolation.
- Corrected stale debt: R64 already implements 30-minute idle and 12-hour absolute session expiry. IPFIX decoding, SNMPv3 Trap/INFORM and NETCONF base:1.1-only framing remain unsupported/unassigned; Site Edge/Collector remains future scope.
- Next: explicit release identity, fresh candidate freeze, all twelve LIVE_RC gates, R68 release review. No new feature phase or MC-12.
- Verification: Markdown inventory/canonical-state/local-doc-link and Markdown-only-change audit; focused existing canonical-state test when available. No new full-suite, RPM or live qualification result is asserted.
- Artifact boundary: generated JSON/SHA metadata remains unchanged; rebuild/regenerate applicable manifests, SBOM and checksums before candidate qualification because packaged Markdown changes payload bytes.
- Git: no operations performed. Historical numbers and hashes retain their original release applicability.

## PATCH-20260924-01 — Release 57 / MC-9 Operations Correlation Console

- **Status:** `IMPLEMENTED_TESTING_DEFERRED`.
- **Target release:** `2.0.0-57`; schema remains `mc8-external-evidence-connectors-1`.
- **Scope:** read-only SOC/NOC Operations Correlation Console over existing MC-4 through MC-8 durable evidence, hypotheses, dependencies, connector health, and bounded NetFlow ring.
- **Files changed:** `opt/netconfig/netconfig/operations_correlation.py`, `opt/netconfig/netconfig/web_mc9.py`, Manager/Web/Incident presentation wiring, focused tests, Release 57 packaging guards, and canonical documentation/manifests.
- **User-visible behavior:** `/dashboard`, `/traffic`, converged Alerts/Events/Incidents/Maintenance workspace navigation, and Incident supporting/contradicting evidence detail.
- **Data/schema impact:** no database migration; no persistent flow warehouse.
- **Security/authority:** rendering is DB/ring-read-only; no implicit SNMP/SSH/config collection, connector response action, root-cause promotion, arbitrary network command, or approval bypass. Untrusted hypothesis/incident content is HTML-escaped.
- **Validation completed:** source tree **357 collected / 349 passed / 8 skipped / 0 failed**; MC-9 focused **8/8 PASS**; MC-4 through MC-9 / Incident / Web / CSS compatibility **83/83 PASS**; compileall, launcher py_compile, shell syntax, and legacy selftest PASS. Release 57 helper RPM built twice byte-identically, independent verifier PASS, **96 payload files**, SHA-256 `92eb370f9d0a5b47043c526df9960e2520dee16a454ececdff0fbd0cdf53e98e`.
- **Artifact qualification:** clean-extract **357 collected / 349 passed / 8 skipped / 0 failed**; MC-9 focused **8/8 PASS**; structure **223 entries**, **0 duplicate/unsafe/symlink**, **223/223 byte+mode parity**, **209/209 source manifest**, **222/222 SHA256SUMS**, **12/12 executable modes 0755**; compile/selftest/shell PASS; clean-extract RPM rebuilds byte-identical to source-tree RPM and verifier PASS.
- **Validation outstanding:** canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux, live PostgreSQL/backup/protocol services, representative live browser/load/flow qualification, and production-scale correlation/traffic qualification remain `NOT_RUN / DEFERRED`.
- **Known limitation:** traffic analytics are bounded by the existing in-memory NetFlow ring and are not a persistent flow warehouse.
- **Recommended next step:** R58 / MC-10 Correlation Production Hardening & Qualification.

## PATCH-20260923-02 — Release 52 / MC-4 Unified Alert Plane

- **Alert authority:** new service/application monitoring writes only the normalized Sensor -> Event -> `operational_alerts` lifecycle; legacy alert rows remain readable compatibility history.
- **Lifecycle:** stable Sensor correlation prevents duplicate active alerts across escalation and auto-resolves on recovery.
- **Config collection:** Add/Edit and device detail expose effective collection command; optional override is restricted to one bounded read-only `show`/`display`/`get`/`/export` command.
- **Endpoints:** global ARP/IP-neighbor ↔ FDB/MAC join before device filtering; IP/MAC search and evidence-chain UI/API.
- **NetFlow:** operator-oriented aggregations/analysis from already-received flows; raw rows Advanced.
- **Verification:** 289 passed / 8 skipped / 0 failed source truth; selftest/compile/shell PASS; live/vendor/service gates deferred; no formal RPM built.


> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.


## PATCH-20260918-02 — Release 43 — All-Markdown Roadmap / Truth Sync

- **Scope:** documentation only; all 40 Markdown files updated. No runtime/schema/API behavior change and no RPM Release bump.
- **Roadmap:** post-NI-7 review closed with no new development phase assigned; NI-7 remains the feature baseline; Q-1 remains an open qualification track.
- **Ownership:** `Q1_PRODUCTION_QUALIFICATION.md` is current/maintained rather than historical-only.
- **Stale-pointer cleanup:** current handoff/baseline/progress/packaging language updated to Release 43; retained historical `NEXT`/`PLANNED` material explicitly marked as chronology.
- **Qualification boundary:** Ruff `0.16.7`, mypy and Q-1 live gates remain `NOT_RUN`/deferred unless actually executed.

## PATCH-20260917-01 — Release 41 — Corrective REST + Git/Ruff Hardening

- **Parent:** Release 40 NI-7 L3/VRF Path & Route Dependency Intelligence.
- **Target:** `2.0.0-41`; no schema revision.
- **Correctness:** fixed `POST /api/v1/campaigns/{id}/retry` to read `wave` from list-valued `form`; added HTTP route tests for explicit and omitted wave.
- **Reproducibility:** Git-index regression requires all eight launcher/packaging executables at `100755`; archive modes are independently checked at `0755`.
- **Lint hardening:** corrected identified F821/B018/B905/B007/F401/F841-style findings without widening ignores; actual Ruff `0.16.7` execution remains `NOT_RUN`.
- **Verification:** final Git fresh clone / bundle **213 passed / 7 skipped / 0 failed**; full-source and RPM-build-source archives **212 passed / 8 skipped / 0 failed** because archives omit `.git`.
- **Deferred:** upstream external-repository mode patch application, Release 41 binary RPM build/install, Ruff/mypy actual execution, and Q-1 live service/vendor/AlmaLinux gates.

## PATCH-20260913-01 — Release 34 — UI-1 Unified Automation & Operations Console

- **Parent:** Release 33 FULL source baseline, SHA-256 `ca0a8b9dc525118d7b542f03c715f6d20139e3584ada56bdca148e3d9ff0dccb`.
- **Target release:** `2.0.0-34`; no schema migration.
- **Scope:** Web Console operations coverage for PH-4/NI-5/VM-1/NA-1/NA-2/HA-1, frozen automation CR rendering, telemetry edit service/API, focused Web/RBAC/CSRF/CSP tests, documentation/lineage/artifact evidence.
**Historical session-policy note (superseded by R64):** - **Security:** no new direct network-write path; structured recovery/model/HA admin controls retain backend authorization; session expiry remains deferred.
- **Source evidence:** UI-1 **7 passed**, combined focused **73 passed**, full repository **175 passed / 7 skipped**, selftest **ALL PASS**, compile/launcher/shell **PASS**, source hygiene clean after cache removal. Ruff/mypy `NOT_RUN` because binaries are unavailable.
- **Candidate artifact:** Candidate artifact evidence: `netconfig_ui1_release34_candidate_2026-09-13.zip` (SHA-256 `760cb9d411e54b991cc1c285e09fdd276c2364d8e4a497da6bd2d6d756e70d2a`) passed clean-extraction verification: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0** before testing; text CR offenders **0**; source/extracted byte identity **138/138 PASS**; payload and each of the three SHA manifests **133/133 PASS**; required executable modes **7/7 = 0755**. From that clean extraction, UI-1 focused **7 passed**, combined UI-1/automation/PH-1/PH-2/PH-3/Q-1 focused **73 passed**, full repository **175 passed / 7 skipped**, legacy selftest **ALL PASS**, and compileall/launcher `py_compile`/packaging shell syntax **PASS**. Ruff, mypy, `rpmbuild`, and PostgreSQL `pg_dump`/`pg_restore` remained **NOT_RUN** because those binaries are unavailable in this environment; none are counted as passing.


## PATCH-20260912-02 — Release 33 — Structured automation expansion

- **Status:** `IMPLEMENTED_TESTING_DEFERRED`.
- **Target release:** `2.0.0-33`; schema revision `ha1-2`.
- **PH-4:** typed structured transaction ledger, change-request-backed approval, plan/hash freeze, device/advisory serialization, idempotency, verification, rollback and recovery-required reconciliation.
- **NI-5:** durable telemetry subscriptions, bounded stream windows, scheduler/retention, scalar point normalization and summary/read APIs.
- **VM-1:** validated built-in/custom model packs, device binding and immutable model-pack hash provenance.
- **NA-1:** revisioned desired-state model, deterministic plan/evaluate/apply evidence and compensating rollback.
- **NA-2:** canary/wave campaign orchestration, stable retry identities, pause/resume/retry/abort and frozen-plan/model drift protection.
- **HA-1:** durable node drain/activate lifecycle, drain-aware leadership/admission, readiness and recovery-drill evidence; no automatic DB failover claim.
- **Security:** network writes cannot be authorized by a caller-provided boolean. Execution requires an approved durable `change_requests` record whose frozen automation snapshot still matches at approval and execute time.
- **Quality/packaging:** raw-source executable-mode checks are enforced in CI/source gates; mypy boundary expanded to Release 33 core modules; Release bumped to 33. Consolidated source evidence: automation/hygiene focused **23 passed**, PH-2 **9**, PH-3 **22**, Q-1 **11**, repository **168 passed / 7 skipped**, selftest **ALL PASS**, compile/launcher/shell **PASS**, source CR/cache/symlink offenders **0**, required executable modes **7/7 = 0755**. Ruff/mypy remain `NOT_RUN` because their binaries cannot be obtained in this isolated environment; no false PASS is recorded.
- **Artifact candidate:** Clean Release 33 candidate `netconfig_release33_candidate_2026-09-12.zip` (SHA-256 `d03720a411b796458747f7d8976a8fa01f4f40859b5e51341ef031aaa343f538`) passed the artifact gate: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0**; text CR offenders **0**; source/extracted byte identity **132/132 PASS**; payload plus each SHA/release manifest **128/128 PASS**; required executable modes **7/7 = 0755**. From the clean extraction: Release 33 focused **23 passed**, PH-2 **9 passed**, PH-3 **22 passed**, Q-1 **11 passed**, full repository **168 passed / 7 skipped** in the isolated full-suite rerun, legacy selftest **ALL PASS**, and compileall/launcher py_compile/packaging shell syntax **PASS**. A first command that chained all suites hit the execution-tool timeout after full pytest reached ~82%; that interrupted run is not counted as PASS. The same candidate full suite was then rerun alone and completed cleanly (**168 passed / 7 skipped in 22.90s**).
- **Deferred:** session idle/absolute expiry remains explicit security debt; Q-1 live service/RPM/vendor qualification remains outstanding.

> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

## PATCH-20260912-01 — Release 32 — Qualification Q-1

- **Status:** `IMPLEMENTED_TESTING_DEFERRED`.
- **Target release:** `2.0.0-32`.
- **Scope:** production runtime/service-backed qualification foundation.
- **Runtime:** added configuration-aware `netconfig qualify`; controlled PostgreSQL core backup/restore with checksum, atomic mode-0600 artifacts, short-lived mode-0600 `PGPASSFILE`, SSL-mode propagation, non-interactive execution, destructive confirmation, active-database restore refusal, and recovery-safe restore path.
- **Testing:** added Q-1 offline security/CLI/unit tests and real PostgreSQL integration tests for `SKIP LOCKED`, advisory leadership/session loss, heartbeat, migration/sequence repair and pg_dump/pg_restore recovery. CI now installs PostgreSQL client tools and enables the backup/restore integration tier.
- **Packaging:** reconciled `pyproject.toml` to Version 2.0.0, bumped RPM Release 32, separated RPM build from installed smoke, added source/PostgreSQL/AlmaLinux qualification harnesses, extended RPM inspection, and hardened the backup systemd unit.
- **Offline evidence before final artifact gate:** Q-1 focused **11 passed**; repository **147 passed / 7 skipped**. Ruff/mypy `NOT_RUN` because tools/network are unavailable; PostgreSQL qualification `NOT_RUN` because pg tools/service are unavailable; AlmaLinux qualification `NOT_RUN` because the current host is Debian 13.
- **Artifact gate:** Clean Q-1 candidate `netconfig_qualification_q1_candidate_2026-09-12.zip` (SHA-256 `185039eadf8e8e63a8dad358df35f759a7a1f099d5fa6a3456a50e023920a2b1`) passed the artifact gate: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0**; CR offenders **0**; source/extracted byte identity **125/125 PASS**; payload plus each SHA manifest **121/121 PASS**; required executable modes **7/7 = 0755**; extracted Q-1 focused **11 passed**; extracted full regression **147 passed / 7 skipped**; legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**.
- **Schema/API:** no database schema revision and no new REST endpoint/scope.
- **Deferred:** all applicable real service/RPM gates must remain `NOT_RUN` until actually executed; Q-2 had not been assigned at that historical checkpoint; the current Q2 harness is implemented.

This file is the chronological implementation ledger for AI handover and
release/version control. It records what changed in each development batch,
independently of Git history. `AI_HANDOFF.md` remains the overall architecture,
current-state, and next-task handoff; this file is the authoritative delta log.

## 2026-09-12 — Release 31 — Platform Hardening PH-3 structured adapters

- Expanded the initial read-only structured-protocol MVP into the handover-defined bounded adapter contract while preserving existing profile/collection compatibility.
- NETCONF now negotiates server hello/capabilities, provides fixed bounded `<get>` and `<get-config>` reads, understands advertised datastore/candidate/startup and confirmed-commit/rollback capability evidence, and rejects unsafe/oversized XML; no arbitrary RPC/edit-config surface is exposed.
- RESTCONF now performs HTTPS discovery, strict host/path/query/content validation, production TLS/CA and vault-resolved mTLS handling, bounded JSON/XML, and an internal approval-gated verified JSON subtree replace with best-effort pre-image rollback. Generic URL/method/body passthrough is not exposed.
- gNMI now supports Capabilities, Get and bounded ONCE Subscribe with typed paths, deadlines, response-size limits, TLS/mTLS, mode-0600 ephemeral secret configuration and secret-free argv; gNMI Set is not exposed.
- Added manager/CLI capability/state/Subscribe read surfaces and bearer API capabilities/state reads; preserved RBAC/CSRF and explicit-only CLI fallback.
- Added direct PH-3 regression coverage for capability negotiation, malformed/oversized parsing, TLS fail-closed policy, timeout/deadline handling, path allow-lists, secret redaction, unsupported capabilities, pre/post verification, rollback and Web/API/CLI RBAC.
- Source regression before final artifact packaging: **136 passed / 3 skipped**; focused PH-3 **22 passed**. The three skips remain service-backed OpenSSH, Net-SNMP and PostgreSQL integration gates.
- RPM source metadata remains `2.0.0-31`; live vendor/RPM/service-backed qualification remains deferred. No next numbered phase is assigned; perform roadmap/qualification review first.

Clean candidate `netconfig_platform_hardening_ph3_candidate_completed_2026-09-12.zip` (SHA-256 `ea4c2f56f277e76ab85f49b0647269799002d00d5ee79fedd5f6f0fa84450136`) passed system-unzip validation: **118/118** source byte identity; **114/114** entries in `RELEASE_MANIFEST.json` and each of the three SHA manifests; ZIP CRC **PASS**; traversal **0**; symlinks **0**; caches **0**; CR offenders **0**; hidden control paths **3/3 exact**; required executable modes **4/4 = 0755**; extracted focused PH-3 **22 passed**; extracted full regression **136 passed / 3 skipped**; legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**. The direct RPM helper exits `2` only because `rpmbuild` is unavailable.

## Maintenance Rules

- Read `AGENTS.md`, `AI_HANDOFF.md`, and this file before modifying the project.
- Add or update a patch entry whenever code, tests, packaging, schema, service
  integration, security behavior, or user-visible documentation changes.
- Put the newest patch entry first.
- Use IDs in the form `PATCH-YYYYMMDD-NN`; never reuse an ID.
- Keep an entry `In progress` while work is incomplete, then record the actual
  validation result before changing it to `Ready for integration`.
- State explicitly when Linux/RPM/live-device validation remains outstanding.
- Never record credentials, community strings, private keys, tokens, or customer
  secrets. Use placeholders only.
- Do not infer that a patch was committed, pushed, signed, built, or installed.
  Record only actions that were actually completed.
- After a completed stage or an update to README/handover/version documents,
  the user-facing final feedback must end with the current Taiwan timestamp in
  the exact format `YYYY-MM-DD HH:MM:SS UTC+8 (Taiwan)`.
- The repository owner performs Git synchronization manually. Do not run Git
  operations unless the user explicitly changes that instruction.

## Entry Template

```text
## PATCH-YYYYMMDD-NN — Short title

- Status:
- Target release:
- Scope:
- Files changed:
- User-visible behavior:
- Data/schema impact:
- Packaging/upgrade impact:
- Security impact:
- Validation completed:
- Validation outstanding:
- Known risks/limitations:
- Rollback notes:
- Recommended next step:
```

## PATCH-20260911-07 — NI-1 all-Markdown canonical-state synchronization

- **Status:** Ready for integration.
- **Target release:** Source RPM Release remains `2.0.0-25`; documentation-only synchronization, no runtime/package-spec release bump.
- **Scope:** Synchronize every Markdown file to the canonical NI-1 current state while retaining dated/changelog material as explicitly historical provenance.
- **Files changed:** All `*.md` files in the source baseline.
- **User-visible behavior:** None; documentation/handover consistency only.
- **Data/schema impact:** None.
- **Packaging/upgrade impact:** Rebuild the FULL source-baseline ZIP and manifests; runtime/RPM payload code is unchanged.
- **Security impact:** None to runtime. Documentation now consistently preserves the deferred session-lifetime and external qualification truth boundaries.
- **Validation completed:** Workspace validation: Full repository pytest **75 passed / 3 skipped**; focused `tests/test_network_intelligence.py` **8 passed**; legacy selftest **ALL PASS**; compileall/launcher/package-shell syntax **PASS**; UTF-8 CR offenders **0**. Final extracted-artifact gate is recorded in `TESTING.md` / `TESTING_RESULT_2026-09-11.md` after packaging.
- **Validation outstanding:** Ruff/mypy, service-backed integration, RPM install/runtime, and representative live-vendor qualification remain deferred unless actually run.
- **Known risks/limitations:** Historical entries intentionally retain the state/version/test counts that were true when recorded.
- **Rollback notes:** Revert Markdown-only changes and regenerate manifests/package.
- **Recommended next step:** Network Intelligence NI-2 — Topology Identity & Downstream Impact.


## PATCH-20260827-01 — Pure Application device isolation

- **Status:** Ready for integration.
- **Target release:** Planned `netconfig-2.0.0-17.el10`; the RPM spec release
  bump is intentionally not part of this focused application patch and remains
  outstanding before the next package build.
- **Scope:** Prevents Application-only inventory entries from inheriting or
  displaying network-device platform, SSH, configuration archive, and SNMP
  behavior.
- **Files changed:** `opt/netconfig/netconfig/web.py`,
  `opt/netconfig/netconfig/manager.py`, `opt/netconfig/selftest.py`,
  `AI_HANDOFF.md`, and `patch.md`.
- **User-visible behavior:** A pure Application device shows its primary
  hostname, type, and application endpoint status only. Platform, Auth, SNMP
  facts, Collect/Current raw, Run command, Current configuration, drift/diff,
  and Config backups are omitted. Dashboard rows likewise omit stale platform,
  SSH port, config, SNMP, and per-device collect controls. Mixed Application +
  System/Network entries retain the normal management UI.
- **Data/schema impact:** No schema change. Saving a pure Application device
  normalizes its inventory row to platform `generic`, internal placeholder port
  22, empty SSH/enable/SNMP references, disabled SSH/archive/NetFlow flags, and
  empty system-port monitoring while preserving application URLs, notes, tags,
  and enabled state.
- **Packaging/upgrade impact:** Application code changes require a rebuilt RPM.
  Because `-16` build material already exists and newer functionality has since
  landed, the next package should bump the embedded spec Release to `-17`
  before rebuilding; renaming an RPM file is not sufficient.
- **Security impact:** Hidden browser controls are now disabled and, critically,
  the server independently rejects forged management values for Application-only
  saves. Bulk SSH config collection skips endpoint-only devices.
- **Validation completed:** Windows Python 3.12.13 `compileall` passed and the
  full offline self-test reports `RESULT: ALL PASS`. New tests cover hostile
  hidden-field submission, detail-page isolation without config/SNMP reads,
  dashboard suppression of stale management data, and client-side disabling of
  hidden controls. Reverse-regression tests confirm a System-only device still
  preserves platform, SSH/SNMP references, port and archive options when saved;
  renders all management sections on its detail page; and retains platform,
  address/port, stored-config, SNMP, and Collect indicators on the dashboard.
- **Validation outstanding:** Browser verification and installed RPM testing on
  AlmaLinux 10.2; mixed-type and live application endpoint regression checks.
- **Known risks/limitations:** Existing inventory rows are not migrated
  destructively. Their old platform/secret/SNMP references remain stored but
  ignored and hidden until the operator edits and saves the pure Application
  entry. Existing config archives and vault secrets are deliberately retained.
- **Rollback notes:** Revert the five files listed above. No database rollback
  is required; inventory normalization occurs only when a device is saved.
- **Recommended next step:** Verify one existing and one newly created pure
  Application device in the browser, then bump the spec to release `-17`, build
  the RPM on AlmaLinux, and run the installed smoke/self-tests.

## PATCH-20260824-01 — Post-merge handoff reconciliation

- **Status:** Ready for integration.
- **Target release:** Development-process documentation for
  `netconfig-2.0.0-16.el10`; no application release change.
- **Scope:** Reconciles `AI_HANDOFF.md` after the user merged the GitHub Claude
  handoff changes with the newer local development record.
- **Files changed:** `AI_HANDOFF.md` and `patch.md`.
- **User-visible behavior:** None; this is handoff/version-ledger maintenance.
- **Data/schema impact:** None.
- **Packaging/upgrade impact:** None. The handoff now distinguishes the original
  reconstructed `-14` RPM from the current `-16.el10` packaging target.
- **Security impact:** The planned full-text-search design now requires a shared
  validated snapshot-path helper before line-by-line archive access, preserving
  the existing traversal protection without loading whole snapshots into memory.
- **Validation completed:** Confirmed that no merge-conflict markers remain;
  verified the `-16.el10` target against `packaging/netconfig.spec`; confirmed
  the documented 27 package modules; and confirmed the merged `cookie_secure`,
  `Secure` session-cookie, and `import sys` changes are present in application
  code. No Git command was run.
- **Validation outstanding:** Application tests were not rerun because this
  patch changes documentation only. AlmaLinux RPM and live-device validation
  remain outstanding as recorded below.
- **Known risks/limitations:** Repository commit/branch state is deliberately
  not asserted because Git synchronization is controlled by the user.
- **Rollback notes:** Revert this ledger entry and the three corresponding
  handoff wording corrections; there is no runtime or data rollback.
- **Recommended next step:** Let the user complete the current Git merge, then
  implement the bounded config archive full-text search described in the
  handoff or perform the pending AlmaLinux `-16` packaging validation.

## PATCH-20260820-02 — Taiwan-time completion feedback rule

- **Status:** Complete.
- **Target release:** Development-process documentation; no application release
  change.
- **Scope:** Makes a Taiwan UTC+8 timestamp mandatory at the end of user-facing
  feedback after a completed development stage or README/handover/version-file
  update.
- **Files changed:** `AGENTS.md`, `CLAUDE.md`, `AI_HANDOFF.md`, and `patch.md`.
- **User-visible behavior:** Qualifying final responses end with
  `YYYY-MM-DD HH:MM:SS UTC+8 (Taiwan)` as their final line.
- **Data/schema impact:** None.
- **Packaging/upgrade impact:** None.
- **Security impact:** None; the timestamp contains no sensitive information.
- **Validation completed:** Confirmed that all four AI instruction/handover files
  contain the exact timestamp format and final-line requirement.
- **Validation outstanding:** None.
- **Known risks/limitations:** The timestamp depends on the executing
  environment clock being correct.
- **Rollback notes:** Remove the timestamp rule and this ledger entry.
- **Recommended next step:** Apply this format to every qualifying final
  feedback from this point onward.

## PATCH-20260820-01 — Consolidated 2.0.0-16 development patch

- **Status:** Ready for AlmaLinux integration testing; not built, installed,
  committed, or pushed by the AI.
- **Target release:** `netconfig-2.0.0-16.el10`
- **Scope:** Consolidates all workspace changes made after reconstruction of the
  original `netconfig-2.0.0-14.noarch.rpm` and the failed `-15` CRLF build.
- **Files changed:** Application modules under `opt/netconfig/netconfig/`,
  `opt/netconfig/selftest.py`, installation/development documentation, system
  launcher, `.gitignore`, RPM engineering under `packaging/`, `AI_HANDOFF.md`,
  and this ledger.
- **User-visible behavior:**
  - Settings uses a left-side topic menu with shorter subpages.
  - Pure Application devices use hostname/FQDN-oriented fields and hide SSH-only
    controls; mixed Network/System devices retain management controls.
  - SNMP pages expose persisted facts, interfaces, ARP, MAC/bridge information,
    raw/resolved OIDs, MIB mapping source, and per-file MIB diagnostics.
  - Uploaded MIB `OBJECT-TYPE` definitions drive bounded extended collection.
    Net-SNMP Linux devices map enterprise 8072 to Net-SNMP 8072, UCD-SNMP 2021,
    and HOST-RESOURCES `.1.3.6.1.2.1.25` collection trees.
  - System/Application compliance supports `unknown` and `not_applicable`;
    application operational health is displayed but not compliance-scored.
    Application checks include certificate validation/expiry, active TLS 1.0
    and 1.1 rejection, cipher strength, HSTS, nosniff, and CSP evidence.
  - The authenticated top bar includes a persisted Light/Dark theme toggle.
- **Data/schema impact:** Additive SQLite tables persist extended MIB values and
  poll status. Existing database initialization/migrations remain idempotent; no
  destructive migration is introduced.
- **Packaging/upgrade impact:** Reconstructed EL10 spec/build/inspection/smoke
  tooling targets release `-16`. Source and build flow normalize Windows CRLF;
  `/usr/bin/netconfig` is LF-only with a Python 3.12 shebang. The release bump is
  required so `dnf upgrade` replaces the broken `-15` launcher installation.
- **Security impact:** SNMPv3 engine discovery and RFC 3414 localized keys are
  cached per poll, removing repeated CPU-intensive derivation. Compliance probe
  errors no longer produce false passes. No credentials or secrets were added.
  `.gitignore` excludes local databases, vaults, MIB indexes, environment files,
  keys, certificates, logs, caches, and RPM build outputs.
- **Validation completed:** Windows Python 3.12 `compileall` passed; bundled
  offline self-test completed with `RESULT: ALL PASS`; packaging/version/payload
  static checks passed; 50-file artifact, private-key/certificate, high-confidence
  secret, and large-file scans passed. Launcher and packaging scripts were
  checked for Linux LF endings.
- **Validation outstanding:** AlmaLinux Bash syntax check; actual RPM/SRPM build;
  RPM inspection; `-15` to `-16` upgrade; installed smoke test; systemd/SELinux;
  live SSH, SNMP/MIB, TLS/HTTP, compliance, NetFlow, and device integration.
- **Known risks/limitations:** Windows cannot validate RPM macros, executable
  modes, systemd sandbox behavior, or Unix-only `pty` transport. Extended MIB
  collection remains deliberately bounded. Current ARP collection does not yet
  provide modern cross-device IP-to-MAC-to-switch-port correlation.
- **Rollback notes:** Retain a known-good RPM and database/config backup before
  upgrading. Application schema changes are additive, but package downgrade and
  restored application code should be tested on a copy of production data.
- **Recommended next step:** Build and inspect `-16` on AlmaLinux 10.2, perform
  the installed smoke test and live regression checks, then begin Slice 1:
  modern `ipNetToPhysicalTable` neighbor collection.

## Planned Delivery Slices

The current canonical development sequence is maintained in `ROADMAP.md`. The 2026-09-07 handover
reconciled the old list after LLDP/CDP topology, syslog-triggered collection, read-only API and scheduled
digest were implemented. Do not use an older numbered list from historical patch entries as current truth.

## PATCH-20260902-01 — Topology, event-driven collection, API and digest

- **Status:** Implemented; live device/event integration testing deferred.
- **Scope:** LLDP/CDP fleet topology and unmanaged-neighbour detection, bounded syslog-triggered immediate config collection, scoped read-only bearer API, and scheduled compliance/drift email digest.
- **Data/schema impact:** Additive SQLite tables `l2_neighbors`, `syslog_events`, `api_tokens`, and `digest_runs`; no destructive migration.
**Historical session-policy note (superseded by R64):** - **Security impact:** API tokens are random and hash-only at rest with explicit read scopes; syslog receiver is disabled by default and bounded, and source correlation fails closed to exact inventory peer IP. No write API was added. Session expiry remains deferred unchanged.
- **Validation completed:** pytest 19 passed / 3 existing service-gated integration skips; legacy selftest `RESULT: ALL PASS`; compileall passed.
- **Validation outstanding:** representative real-device LLDP/CDP, production syslog forwarding/relay model, and full GitHub CI (Ruff/mypy/protocol services).
- **Recommended next step:** add SNMP traps and richer topology identity/VLAN correlation after live validation of this slice.


## PATCH-20260907-01 — New-chat handover and roadmap reconciliation

- **Status:** Complete documentation/packaging-hygiene handover; no runtime feature change intended.
- **Target release:** Source handover only. Current RPM spec remains `2.0.0-17`; decide/bump the next
  Release before building a new distributable RPM because significant development landed after the
  historical `-17` changelog entry.
- **Scope:** Prepare a self-contained next-chat handover, current testing evidence, prioritized roadmap
  and reusable handover prompt; reconcile stale Git and packaging references.
- **Files changed:** `HANDOVER_2026-09-07.md`, `TESTING_RESULT_2026-09-07.md`, `HANDOVER_PROMPT.md`,
  `ROADMAP.md`, `DEVELOPMENT.md`, `AI_HANDOFF.md`, `AGENTS.md`, `patch.md`, packaging/install docs and
  the release-agnostic artifact listing in `packaging/build-rpm.sh`.
- **User-visible behavior:** None.
- **Data/schema impact:** None.
- **Packaging/upgrade impact:** Documentation examples now match spec Release 17; `build-rpm.sh` no
  longer hardcodes Release 16 when listing generated RPMs. No RPM was built or installed.
- **Security impact:** No runtime security behavior changed. Session lifetime remains deliberately deferred.
- **Validation completed:** pytest 19 passed / 3 skipped; legacy selftest `RESULT: ALL PASS`; compileall
  passed; repository text CR scan found 0 offenders; packaging shell syntax is checked in the final
  handover packaging pass.
- **Validation outstanding:** Ruff/mypy in Python 3.12 CI, service-backed protocol integration, AlmaLinux
  RPM build/install, real-device remediation/LLDP/CDP, and production syslog relay qualification.
- **Known risks/limitations:** Historical sections still describe older releases for chronology; use
  `HANDOVER_2026-09-07.md`, `TESTING_RESULT_2026-09-07.md`, and the current `ROADMAP.md` as present truth.
- **Rollback notes:** Documentation/packaging-reference changes only; no database/runtime rollback required.
- **Recommended next step:** Begin Roadmap Slice A — qualification and release gate closure.


## 2026-09-11 — D.5 Phase 4A

- Added incident lifecycle source/model/schema/CLI/API foundation and bundle linkage.
- Added `incident:read` / role-gated `incident:write`.
- Repaired missing Phase 3D `debug:download` / `debug:admin` token scope registration.
- Added incident and additive-schema regression tests.
- No console session lifetime change.


## 2026-09-11 — D.5 Phase 4B

- Added `incident_evidence_links` additive schema and reference-only incident evidence model.
- Added audit/syslog/collection/compliance evidence linking plus immutable archived drift references.
- Added unified incident timeline, missing-source markers, CLI operations and scoped REST endpoints.
- Updated complete source baseline documentation and packaging spec source Release to 19.
- Repository verification before packaging: 33 passed / 3 skipped; incident tests 14 passed; selftest ALL PASS; compileall PASS.


## PATCH-20260911-03 — Roadmap track normalization

- **Status:** Complete documentation-only reconciliation; no runtime/API/schema change.
- **Scope:** Promote `ROADMAP.md` Current/Next and track-based planning as canonical. Demote the 2026-09-07 Slice A-G sequence to historical provenance only.
- **Current/next:** CURRENT is D.5 Phase 4B Incident Timeline; NEXT is D.5 Phase 4C Support Case Export.
- **Tracks:** Diagnostics; Network Intelligence; Platform Hardening. Historical A-G work is mapped into those tracks rather than deleted.
- **Handoff impact:** New chats must follow the current `ROADMAP.md` NEXT item, not older patch/handover text that says Slice A is next.
**Historical session-policy note (superseded by R64):** - **Runtime impact:** None. Session idle/absolute expiry remains deliberately deferred and unchanged.
- **Artifact gate:** Roadmap-refresh candidate passed 101/101 source/extracted identity, 97/97 manifest payload, ZIP CRC, traversal/symlink/CR checks, extracted 67/3 pytest, closeout-focused 3/3, selftest and compileall/package syntax.
- **Recommended next step:** D.5 Phase 4C — Support Case Export.


## 2026-09-11 — D.5 Phase 4C Support Case Export

- Added managed support-case export source (`caseexport.py`) and additive `incident_case_exports` metadata.
- Added bounded reference-only case archives with selected linked diagnostic bundles, SHA-256 file/archive integrity metadata and credential-assignment redaction for free-text case metadata.
- Added role-gated `incident:export`, CLI `incident export-case|exports`, and REST create/list/download with audit evidence.
- Case download now verifies durable size/SHA-256 and fails closed/audits on tampering; case/debug HTTP downloads stream files in bounded chunks instead of whole-file memory buffering.
- Preserved authoritative evidence boundaries: external syslog/audit/compliance/config bodies are not copied into Incident case indexes; linked bundles are embedded byte-for-byte.
- Advanced RPM source spec Release to 20; RPM build/install remains unclaimed.
- Repository verification before final packaging: 39 passed / 3 skipped; incident/case tests 20 passed; selftest ALL PASS; compileall PASS.
- Current/next: CURRENT is D.5 Phase 4C Support Case Export; NEXT is D.5 Phase 4D Evidence / Manifest Signing.


## 2026-09-11 — D.5 Phase 4D Evidence / Manifest Signing

- Added `evidence_signing.py`: fixed OpenSSL/Ed25519 signer and extraction-free verifier.
- External private-key boundary: systemd credential first, protected file fallback; no private key in source/state/export.
- Added signed diagnostic/support-case manifests, embedded public key/signature metadata, independent fingerprint trust pins and signing-required policy.
- Added additive case-export signature metadata, CLI/API verification, signing-status and verification audit.
- RPM source Release bumped to `2.0.0-21` and `/usr/bin/openssl` added as runtime requirement.
- Current/next: CURRENT is D.5 Phase 4D; NEXT is D.5 Phase 4E Protocol Trace Capture.


## 2026-09-11 — D.5 Phase 4E Protocol Trace Capture

- Added bounded metadata-only `ProtocolTraceStore` and additive trace session/event tables.
- Added CLI/OpenSSH command metadata and context-local SNMP UDP-exchange metadata capture with strict redaction/no raw payloads.
- Added Incident `protocol_trace` evidence, case/debug export inclusion, `trace:read`/`trace:capture`, CLI and REST lifecycle.
- NETCONF/RESTCONF use the future-ready schema but fail closed until providers exist.
- Current/next: CURRENT is D.5 Phase 4E; NEXT is D.5 Phase 4F Incident Web Console.


## 2026-09-11 — D.5 Phase 4F Incident Web Console

- Added `/incidents` register/filter and `/incident` detail console surfaces.
- Unified lifecycle, timeline, evidence, bounded trace, diagnostic-bundle and signed support-case workflows.
- Preserved viewer read-only, operator+ mutation, CSRF, evidence-reference, trace redaction/bounds and case verification boundaries.
- Added focused web security/regression tests; repository result is 64 passed / 3 skipped before packaging.
- Current/next: CURRENT is D.5 Phase 4F; NEXT is D.5 Closeout / Diagnostic Qualification Review.


## D.5 Closeout / Diagnostic Qualification Review — 2026-09-11

- Added opt-in bounded diagnostic retention scheduler and one-shot CLI maintenance.
- Added support-bundle count retention, case-export archive age retention with durable metadata preservation, and unlinked inactive protocol-trace age retention.
- Added Monitoring settings for the closeout maintenance policy.
- Kept automatic maintenance disabled by default and protected Incident-linked trace evidence from generic pruning.
- Offline regression: 67 passed / 3 skipped; focused closeout 3 passed; selftest ALL PASS.
- D.5 remains IMPLEMENTED_TESTING_DEFERRED pending external CI/service/RPM/live-device qualification.

## PATCH-20260911-04 — Post-closeout roadmap naming clarification

- **Status:** Complete documentation-only reconciliation; no runtime/API/schema change.
- **Clarification:** D.5 is a standalone Diagnostics track inserted historically between Slice D and Slice E; it is **not Slice E**.
- **Current/next:** CURRENT is D.5 Closeout / Diagnostic Qualification Review (`IMPLEMENTED_TESTING_DEFERRED`); NEXT is Network Intelligence Track -> VLAN-aware endpoint and topology correlation.
- **Historical mapping:** The NEXT Network Intelligence item maps to old Slice B. Old Slice E remains Platform Hardening -> Web-console structural hardening.
- **Metadata repair:** Updated stale Phase 4F/D.5-closeout handoff wording and stale RPM source-release references to the current `2.0.0-24` source spec.
**Historical session-policy note (superseded by R64):** - **Runtime impact:** None. Session idle/absolute expiry remains deliberately deferred and unchanged.

## PATCH-20260911-05 — Source baseline executable-mode / RPM-doc repair

- **Scope:** Packaging/documentation only; no runtime/API/schema behavior change.
- **Executable mode:** Preserve `0755` in the FULL source ZIP for `usr/bin/netconfig` and the three RPM helper shell scripts.
- **Documentation:** Active RPM build/install examples now reference source Release `2.0.0-24`; historical changelog/patch provenance is retained.
- **Gate:** Re-run complete regression plus extracted-artifact CRC/path/symlink/checksum/mode/direct-execution checks before publication.


## 2026-09-11 — Network Intelligence NI-1

Implemented VLAN-aware endpoint attachment correlation: IP-MIB `ipNetToPhysicalTable`, Q-BRIDGE FDB/VLAN evidence, additive neighbour/FDB tables, LLDP/CDP transit suppression, explicit ambiguity/staleness, `endpoint:read` API, CLI `endpoints`, Web Endpoints page, metrics and tests. Source RPM Release: `2.0.0-25`. Live vendor/RPM qualification remains deferred.

## 2026-09-11 — Network Intelligence NI-2

Implemented normalized LLDP/ENTITY-MIB chassis and IF-MIB interface identity, unique-evidence managed-neighbour resolution with explicit ambiguity, bounded cycle-safe downstream impact, CLI/API/Web exposure, additive persistence and focused tests. Full source-workspace regression: **83 passed / 3 skipped**; NI-2 focused **8 passed**. RPM source Release: `2.0.0-26`. Live vendor/RPM qualification remains deferred.

NI-2 candidate artifact integrity passed: 104/104 stage/extracted files, 100/100 payload/manifests, exact hidden paths, 0755 executable modes, archive-security checks and extracted regression 83 passed / 3 skipped with focused NI-2 8 passed.

## 2026-09-11 — Network Intelligence NI-3

Implemented bounded SNMP v1/v2c Trap ingestion, normalized/durable operational events, event deduplication, targeted SNMP re-poll, NI-2 dependency-aware suppression, unified syslog/SNMP reachability events, CLI/API/Web exposure and settings. Full source-workspace regression: **91 passed / 3 skipped**; NI-3 focused **8 passed**. RPM source Release: `2.0.0-27`. SNMPv3 trap authentication, INFORM acknowledgement, live Net-SNMP/vendor and RPM qualification remain deferred.

NI-3 candidate source-baseline gate passed: 107/107 identity, 103/103 manifests, 0755 preserved, extracted 91/3 + focused 8 + selftest/compile/shell PASS. Final FULL source baseline rebuilt afterward.


## 2026-09-11 — Network Intelligence NI-4

Implemented operational event-to-alert promotion, audited acknowledge/resolve lifecycle, maintenance windows, bounded durable SMTP retry/backoff, scheduled operational reports, `alerts:read/write` and `reports:read/write`, CLI/API/Web surfaces, and opt-in lifecycle scheduling. Full source-workspace regression: **99 passed / 3 skipped**; focused NI-4 **8 passed**; legacy selftest **ALL PASS**. RPM source Release: `2.0.0-28`. Live SMTP/service/RPM/vendor qualification remains deferred.


### NI-4 candidate artifact evidence

Candidate `netconfig_network_intelligence_ni4_candidate_2026-09-11.zip` SHA-256 `17ed1297a863eaca2eeb4a92f5bddcf3ab120804d2526c63339bda79ae1569e3` passed clean system-unzip validation: **109/109** artifact files present, **105/105** Release payload entries and each of the three SHA manifests verified, exact hidden paths retained, four executable files preserved as `0755`, ZIP CRC/path-traversal/symlink/cache/CR gates passed, and all **19/19** Markdown files carried the NI-4/PH-1/Release-28 current-state pointer. Extracted regression: **99 passed / 3 skipped**, focused NI-4 **8 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Direct `build-rpm.sh` executes and exits `2` only because `rpmbuild` is unavailable.

## 2026-09-11 — Platform Hardening PH-1

Implemented Web-console structural/CSP hardening: extracted `web_api.py` and `web_ui.py`, reduced `web.py` below 4,000 lines / 240 KB, enforced per-response script/style nonces with script/style attribute denial, removed inline HTML event handlers, normalized server-rendered style attributes to generated nonce-authorized classes, and added script-context/XSS regression coverage. Source regression **105 passed / 3 skipped**; focused PH-1 **6 passed**; selftest **ALL PASS**. RPM source Release: `2.0.0-29`.

### PH-1 candidate artifact evidence

Candidate `netconfig_platform_hardening_ph1_candidate_2026-09-11.zip` SHA-256 `d8590fe771cbea6ff1a521880b07d8562bde06b2de560b77cafa5e202dac2f34` passed clean system-unzip validation: **112/112** artifact files identity, **108/108** Release payload and all three SHA manifests, exact hidden paths, four executables preserved as `0755`, ZIP CRC/path-traversal/symlink/cache/CR gates passed, and **57/57** Markdown current-state checks passed. Extracted regression: **105 passed / 3 skipped**, focused PH-1 **6 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Direct `build-rpm.sh` executes and exits `2` only because `rpmbuild` is unavailable.

## PATCH-20260911-30 — Platform Hardening PH-2 PostgreSQL Core / Distributed Operation

Status: Ready for integration (source implementation; live PostgreSQL/RPM qualification deferred).

- Added opt-in PostgreSQL core storage with cross-dialect schema bootstrap and fail-closed startup.
- Added storage schema revision/readiness, protected pre-vault DB credential sourcing, and systemd credential guidance.
- Added cluster heartbeat, PostgreSQL advisory-lock scheduler leadership, and `FOR UPDATE SKIP LOCKED` distributed task claiming.
- Added local storage CLI and fail-closed SQLite→PostgreSQL migration with serial-sequence repair.
- Offline verification: PH-2 focused 9 passed; full repository 114 passed / 3 skipped.

PH-2 candidate packaging integrity: `6dfd6e554b08883c51a6f268bbe604bf95cc7819dad8f4bda6f023d688807d21`; 114/114 files, 110/110 manifests, hidden paths/modes/security gates PASS, extracted repository 114/3 and PH-2 9/9 PASS. Final artifact rebuilt afterward.

## PATCH-20260916-RPM37 — Release 37 RPM installation hardening

- **Target package:** `2.0.0-37`.
- Bump `packaging/netconfig.spec` Release from 34 to 37 for the current NI-6 source baseline.
- Add guarded AlmaLinux 10 `packaging/install-rpm.sh` with explicit fresh-install administrator bootstrap and safe upgrade preservation.
- Rewrite current RPM installation/build documentation and add root `INSTALL_RPM.md`.
- Preserve `IMPLEMENTED_TESTING_DEFERRED`: source/offline checks pass; real AlmaLinux RPM build/install gate remains `NOT_RUN` on the Debian artifact runner.

## PATCH-20260917-NI7 — Release 40 — L3/VRF Path & Route Dependency Intelligence

- **Parent:** Release 39 Q-1 Production Qualification Hardening v5.
- **Target RPM release:** `2.0.0-40`; schema revision `ni7-l3-route-1`.
- **Scope:** durable route observations; same-VRF bounded path simulation; route dependency candidates; `L3_PATH`/`ROUTE_DEPENDENCY` insights; API/UI integration.
- **Safety:** no next-hop identity inference, no VRF crossing, no arbitrary ECMP selection, no direct remediation/configuration execution.
- **Verification before packaging:** NI-7 focused **5 passed**; full repository **211 passed / 7 skipped / 0 failed**. Q-1 live gates remain deferred.

## 2026-09-23 — Release 50 MC-2 completion patch

- fixed missing `SensorEngine.history` initialization in the MC-2.2 working source;
- completed durable observation/transition recording and threshold-aware severity normalization;
- preserved previous active Sensor rows through generator refresh so transitions are detectable;
- added restart-safe unchanged-state suppression and UNKNOWN evidence semantics;
- added bounded 30d/180d history retention and supporting indexes;
- added read-only history/transition APIs and device transition timeline;
- added MC-2 focused/API/WebUI/retention/index tests.

## PATCH-20260923-R51-HF1 — Pre-MC4 SNMPv3 + Topology compatibility hotfix

- **Parent:** Release 51 / MC-3 Normalized Operational Evidence (`2.0.0-51`).
- **Historical status at patch time:** `IMPLEMENTED_TESTING_DEFERRED`; MC-4 / Release 52 was then `PLANNED` and is now superseded by the implemented Release 52 baseline.
- **SNMPv3:** generic AES-192/AES-256 uses Blumenthal key extension compatible with Net-SNMP; Cisco/Reeder is explicit `aes192c` / `aes256c`.
- **Topology CLI:** `--discover` unlocks the Vault in-process before credentialed discovery.
- **Topology truth:** every managed inventory device appears as a node; LLDP/CDP is `OBSERVED`; unique persisted FDB/MAC correlation may add non-direct `INFERRED` paths; inferred paths are excluded from downstream-impact traversal.
- **Web/API:** interactive dependency-free drag/pan/zoom topology canvas with browser-local layout only; added read-only `GET /api/v1/topology/graph`.
- **Device I/O:** none added; graph/UI/API consume already-persisted evidence.
- **Verification:** hotfix focused 8 passed; combined topology/Web/PH-1/legacy 40 passed; bounded repository aggregate 278 passed / 8 skipped / 0 failed; legacy selftest ALL PASS; compileall/launcher/shell syntax PASS; Ruff/mypy NOT_RUN.
- **Deferred:** live FortiGate SHA1+AES256 confirmation, real vendor topology/FDB behavior, live PostgreSQL/backup/protocol services, formal RPM qualification.


## R61 changes

Added scale/performance qualification runner, isolated synthetic benchmark, fixed live hooks/templates, capacity/load profiles, percentile/resource measurement, MC-10 bounded overload probe, Release 61 packaging identity, tests and synchronized documentation. No persisted schema change and no network/configuration authority expansion.

## Release 62

Added PostgreSQL fail-closed connection recovery, bounded retry-safe DB-only transactions, transaction concurrency budget, same-identity MC-11 planning and external-evidence concurrency serialization, R62 qualification runner/hooks, tests, packaging identity `2.0.0-62`, and synchronized release documentation.


## R62.1 security/package patch

Closed RESTCONF redirect SSRF/TLS-downgrade exposure, hardened SSH argv target parsing, removed reviewed dead code, expanded the upstream Git mode repair patch to all current required executables, and assigned distinct package Release `62.1`.

## R63 patch summary

Release 63 adds session-generation-aware PostgreSQL advisory fencing, node identity/failure-domain metadata, scheduler revalidation/takeover, fenced distributed-task ownership and explicit partial-job recovery, plus fixed-hook HA qualification tooling. Package release advances to 63; persisted schema identity remains MC-11.

## R63 verified clean-extract truth — 2026-09-24

The provisional source archive was extracted with system `unzip` and reproduced **477 collected / 463 passed / 14 skipped / 0 failed**. R63 focused coverage is **16/16 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/qualification `py_compile`, packaging/qualification/tool shell syntax, and legacy selftest are PASS. The provisional structural gate is **348 entries / 0 duplicates / 0 unsafe paths / 0 symlinks / CRC PASS / 348/348 byte+mode parity / 346/346 R63 source manifest / 347/347 whole-tree SHA256SUMS / 26/26 executable modes**. Two clean-extract helper RPM rebuilds are byte-identical to each other and to the source-tree RPM; independent verification passes. RPM SHA-256 is `1e2a40476c212d2ffe410d51ef1cd9b2fac3051fc96bf30789539be5bca4b60d`. This is local/offline artifact evidence only; live HA remains deferred.


## R65 change summary

Release 65 (`2.0.0-65`) implements Operator Workflow Completion on top of R64. The persisted-data-first journey binds Incident → MC-11 plan → exact persisted proposal → existing Automation Request/approval → Structured Change → verification/recovery/rollback → Incident-linked post-change evidence. It adds no MC-12, no parallel write authority, no page-triggered polling, and no schema migration. Status remains `IMPLEMENTED_TESTING_DEFERRED`; `LIVE_OPERATOR` evidence is still required for production operator-workflow claims. At that historical checkpoint the next track was R66 Observability / Supportability; R66 is now implemented with live qualification deferred.

## PATCH-20260929-01 — R67.2 development update — Data-Driven SNMP Vendor Profiles

- **Status:** `IMPLEMENTED_TESTING_DEFERRED`; release identity intentionally not advanced pending explicit user decision.
- **Parent:** refrozen R67.2 source SHA-256 `b93084d7e2af9be4de234ceb6e21f147332a4e696970a0d829812de22a841559`.
- **Scope:** JSON-only hot-reloadable SNMP Vendor Profile registry, fail-closed validation, bounded profile-owned collection roots, declarative scalar/table Sensor normalization, runtime profile install/remove/reload/validate CLI, generic read-only Web telemetry, and first packaged `fortinet.fortigate` profile.
- **FortiGate scope:** system, security DB versions, hardware sensors, processors, VDOM, interface/VLAN extensions, VPN. Firewall-policy and HA branches are intentionally excluded for the current deployment scope.
- **Compatibility:** devices without a matching profile retain the legacy uploaded-MIB bounded vendor collector.
- **Authority:** profiles are data only and may not contain Python, shell, command, URL, eval/exec, subprocess, or arbitrary expression/action fields. No network-write authority, DB migration, REST mutation surface, or MC-12 is added.
- **Packaging:** packaged profiles live under `/usr/share/netconfig/snmp-profiles`; administrator/runtime overlays use `/etc/netconfig/snmp-profiles`, `$NETCONFIG_HOME/snmp-profiles`, and optional `NETCONFIG_SNMP_PROFILE_PATH`.
- **Qualification:** final source/artifact evidence is recorded in `TESTING.md` and `R67_2_SNMP_VENDOR_PROFILE_FRAMEWORK.md`; prior candidate-bound LIVE_RC evidence does not qualify these changed bytes.

## 2026-10-13 documentation validation result

Markdown inventory/applicability: **67/67 PASS** (54 maintained, 13 historical). Canonical-state consistency: **PASS**, executing the existing `test_release_67_rc_canonical_truth_is_consistent` assertion function directly. The pytest runner was **NOT_RUN** because the installed Python has no pytest module; direct assertion execution is not reported as a pytest-suite result. Local Markdown links and fenced-code balance pass the documentation audit. All **399 non-Markdown files** checked before/after synchronization are byte-unchanged. No Git operations, full product regression, RPM build or LIVE_RC gates were executed. Original Markdown is recoverable from the external temporary backup created for this sync.
