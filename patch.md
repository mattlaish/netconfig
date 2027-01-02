## PATCH-20270102-05 — One-person controls only

- Why: owner instruction — no control that needs more than one person.
- Applied as supplied (`netconfig-main-r67.17-single-approver-20270102.zip`):
  `firmware.REQUIRED_APPROVALS = 1`; the plan creator may approve their own plan;
  one admin or approver approves alone. Kept: stored approval row, role check,
  readiness check at approval and again at execution, no double approval by the
  same person, audit. Tests (unit, web and PostgreSQL) updated in the zip.
- Searched the rest of the product for second-person rules:
  - change requests (`workflow.approve`, web, API, CLI): role only — an
    approver/admin may approve their own request; nothing to remove;
  - R8 `custodian` checks (`r8_fence_observation`, `r8_cluster_*`): they require
    distinct machines/boot IDs for cluster fencing, not distinct people; R8 is
    frozen; unchanged.
- Parked design `INV06_DNS_DHCP_RECORD_CHANGES_DESIGN.md`: removed the
  different-person approval rule, emergency self-approval and its review queue;
  one approver (who may be the requester) approves.
- Source changed, so the R67.17 candidate is re-frozen and the RPM rebuilt.

## PATCH-20270102-04 — Merge owner's v10–v12 zip into R67.17; real two-person firmware approval

- Why: the owner's merged zip (`netconfig-main-r67.17-merged-20270102.zip`)
  contains the v10–v12 part of PATCH-20270101-01 that the v9 application had
  left out. Compared file by file with the branch: 9 source files, 3 tests and
  `PATCH-20270101-01.md` differ; the zip keeps every branch change except one
  lint fix in `web_firmware.py`, restored here.
- Merged as supplied: CFG-07 `deduplicate_advisories()` / `normalize_csv_feed()`
  and the `/advisories` CSV conversion preview; INV-06 `build_change_draft()` /
  `record_change_draft()` and the `/dns-check` draft (proposals only, never
  applied, audited); DSC-10 `last_rescan_status()`; SITE-05/DSC-09
  `parse_route_summary()`, `collect_bundle()`, `check_ssh_credential()` and
  NET-09 `poll_controller()` — injectable adapters that return `unsupported`
  without a runner/fetcher (the real SSH login check and device command path
  from PATCH-20270101-02 remain the wired paths). Register entries from the zip.
- Fixed — CFG-08 approval: the zip's "dual-person" approval took the second
  approver as a typed name (one person could approve alone), stored nothing,
  and `execute_plan()` trusted a caller-supplied dict. Now:
  - new shared table `firmware_plan_approvals` (one row per approver per plan,
    UNIQUE(plan_id, approver); PostgreSQL sequence list updated);
  - `approve_plan()` records one sign-off by the signed-in user (admin/approver,
    not the plan creator, not twice); approved only with two different people;
  - `execute_plan(manager, plan_id)` re-reads approvals from the database and
    re-runs readiness, refusing if either fails; still `unsupported` without a
    live transport; a transport run is audited;
  - `/firmware` shows `n/2` sign-offs and offers Approve only to eligible users.
- Fixed — `tests/test_v12_webui_wiring.py` replaced `netconfig.web_ui` in
  `sys.modules` at import (a Python 3.11 workaround) and broke later tests; removed.
- Tests: zip tests adapted to stored, per-session approvals (creator refused,
  same person twice refused, one approval cannot execute, readiness re-checked).
  The PostgreSQL native firmware test now covers stored approvals (PG tier 123 passed).
- Source changed, so the R67.17 candidate is re-frozen and the 67.17 RPM rebuilt.

## PATCH-20270102-03 — R67.17 candidate freeze and offline 67.17 RPM

- Why: the three items left open by PATCH-20270102-02 (no RPM, no freeze,
  historical runners' identity gates). Two are done; one is intentionally not.
- Freeze: new `tools/freeze_candidate.py` writes/checks
  `R67_17_SOURCE_MANIFEST.json` (same schema as R67.2: path, mode, size,
  SHA-256 for every SBOM source file). `release_metadata.source_files()` takes
  a root and matches exclusions on repository-relative parts.
- Runner: `candidate_fingerprint()` now verifies the tree against the frozen
  manifest. On drift it reports `R67_17_SOURCE_MANIFEST_DRIFT` with the first
  differences, and every LIVE_RC gate is refused ("candidate not frozen" /
  "source drifted from the frozen candidate manifest") before any hook runs,
  so live evidence can only bind to one unchanged candidate. Any later source
  change needs a new freeze and a complete rerun.
- RPM: `netconfig-2.0.0-67.17.el10.noarch.rpm` built from the frozen tree
  with the existing unsigned stdlib builder (`tools/rpm-builder`); two builds
  compared byte-for-byte and the independent verifier run. Artifact SHA-256
  and verifier output are kept outside source in
  `dist/netconfig-2.0.0-67.17.el10.artifact.json` / `dist/SHA256SUMS` (gitignored),
  as for earlier releases, to avoid a source/artifact hash cycle. Builder
  README notes that `--dist` is the RPM dist tag, not an output directory.
- Not changed on purpose: the Q2/R60–R67.2 runners still check their own
  historical releases. Re-pointing them at 67.17 would make their evidence
  claim a release they never qualified; R67.17 is the current-release runner.
- Not possible here: the 12 LIVE_RC gates (AlmaLinux 10 DNF/systemd/SELinux,
  upgrade, backup/restore, PostgreSQL production, multi-node HA, real devices,
  scale, independent security/operator/support, MC-11 end-to-end) need a real
  environment and hooks. Status stays IMPLEMENTED_TESTING_DEFERRED, NO-GO.
- Tests: freeze drift detection (changed/added/removed/absent) and live-gate
  refusal for unfrozen and drifted candidates; hygiene and CI list the tool.

## PATCH-20270102-02 — Release identity 2.0.0-67.17 and R67.17 qualification runner

- Why: shipped source changed after the 67.16 RPM (77 commits: recorded
  capability/PARITY slices, v7/v9, DSC-09/SITE-05, harness and Q-1 repairs), so
  by the project rule the package release advances. R68 is reserved for the
  production release decision, so the corrective RC line continues at 67.17.
- Identity: `packaging/netconfig.spec` `Release: 67.17` with changelog entry;
  `tools/release_metadata.py` release, slice, authority boundary and an `r67_17`
  record (RPM not built, LIVE_RC NOT_RUN); installer usage line; regenerated
  `RELEASE_MANIFEST.json`, `RELEASE_MANIFEST_SHA256.txt`, `SBOM.spdx.json`.
- Runner: `qualification/r67_17_runner.py` and `packaging/r67_17-qualify.sh`
  (mode 100755), same fixed 12-gate LIVE_RC matrix and evidence rules as R67.2,
  bound to 67.17; upgrade hook `r67_16-r67_17-upgrade`. Its identity gate
  (R67.17-BASE-001) passes. The Q2/R60–R67.2 runners still check their own
  historical releases by design; they were not changed.
- Local run of the R67.17 runner (`--include-local`): 7/7 local gates PASS
  (identity, focused, full bounded regression, MC-11, metadata, offline RPM
  builder tests, hygiene); 12 LIVE_RC BLOCKED_ENVIRONMENT (not requested, no
  live environment).
- Tests: new `tests/test_r67_17_release_identity.py` (identity sync, runner
  matrix, local baseline PASS without release claim, live gate not a PASS,
  harness summary parsing, regression budgets, child-process source path,
  executable/CI contract). Repo hygiene lists the new executables; CI compiles
  and mode-checks them.
- Documents: the single "Canonical project state" line is replaced in the 54
  documents that carried it (tests require it in 18); ROADMAP has an R67.17
  entry. 67.16 remains the last packaged RPM.
- Not done: no RPM build (no rpmbuild here; CI builds it), no candidate freeze /
  `R67_17_SOURCE_MANIFEST.json`, no live gate; status stays
  IMPLEMENTED_TESTING_DEFERRED, production NO-GO.

## PATCH-20270102-01 — Qualification harness and Q-1 source gate repairs

- Why: running every source-level gate (Q-1, Q2 and the R60–R67.2 runners
  in local mode) showed three harness/gate problems that made them fail
  regardless of code quality.
- Full-regression gate (`qualification/run_bounded_regression.py` and all
  eleven runners):
  - groups were limited to 60–150 s; a group of the ~6,400-test suite takes
    5–7 min, so every group timed out. Default group limit is now 900 s and
    each runner's full-regression gate budget is 3,600 s (suite ≈ 35 min);
  - the summary parser expected "passed" before "failed", but pytest prints
    "3 failed, 1159 passed"; counts are now read per keyword, collection
    errors counted as failures;
  - tests that start child Python processes need the source path in the
    environment; pytest's `pythonpath` only covers the pytest process. New
    `tests/conftest.py` exports `opt/netconfig` on PYTHONPATH for the session,
    so plain `pytest` (CI's Pytest step, the harness, Q-1) behaves like a
    shell with PYTHONPATH set.
  - four test modules imported `opt.netconfig.netconfig...`, which only
    resolves when the repository root is on the path (`python -m pytest`);
    plain `pytest`, as in Q-1 and CI, failed to collect them. They now import
    `netconfig...`.
- Q-1 ruff gate (`ruff check opt/netconfig/netconfig tests`, project rules
  E/F/W/B/UP): 2,363 findings → 0. Safe and behaviour-preserving automatic
  fixes (unused imports, `datetime.UTC`, `TimeoutError`, `zip(strict=False)`,
  `capture_output=True`, f-strings); single-line compound statements split at
  ruff's colon positions; lambdas assigned to names turned into `def`s; late
  module-level imports moved to the top; loop closures bind their loop values;
  unused variables, `raise ... from`, a star import and `assert False`
  resolved. Documented per-file exceptions: tests may import pytest fixtures
  from other test modules (F401/F811), and the frozen R8 modules keep their
  `p, l, c, o` plan/layout/cluster/owner notation (E741). The automatic
  unused-import fix had removed the intentional `WRITE_FENCE` / `pg_fence`
  re-exports from `site_snmp_controller`; they are restored and marked.
- Q-1 mypy gate: mypy reported 2,102 errors, all but 10 in modules imported by
  the 16 gated modules. `follow_imports = "silent"` keeps imported modules
  analysed for types without reporting their legacy errors; the 10 real errors
  in the gated modules are fixed (annotations, a `min()` key, a `None` that
  could reach `raise`, a reused variable name). No behaviour change.
- Not changed: each runner's release-identity gate still expects its own
  release number (Q2 59 … R67.2 67.2) while the spec is 67.16 — selecting the
  release identity is an owner decision. Live gates remain NOT_RUN /
  BLOCKED_ENVIRONMENT.

## PATCH-20270101-02 — DSC-09 SSH login check; SITE-05 allowed commands run on managed devices

- DSC-09 Credential check, SSH: with a password, the check now makes a real
  SSH login with the unsaved values (`credential_preflight._run_ssh` through
  `transport.SSHTransport`). It uses the controller's own known_hosts file and
  host-key policy, so host keys are verified exactly as collection verifies
  them; the password reaches the SSH client through its prompt, never argv or
  the environment, and is not stored or echoed. Results: ok, auth_error
  (password rejected), protocol_error (network, changed host key). Without a
  password the banner check remains.
- SITE-05 read-only commands: when Target on the Site page is a managed
  device (and the user may collect), the command runs over the normal SSH
  collection path with the device's saved credentials
  (`site_readonly_ssh.run_on_device` → `manager.run`). The platform comes from
  the inventory; the command must match that platform's fixed list and then
  passes the controller's common read-only rule again; output is scrubbed of
  secrets (`scrub.scrub`) and capped at 64 KiB; locked vault and unknown
  devices are refused. Other targets are only checked, as before. The Juniper
  entry is now `show configuration` (pipes are refused everywhere, matching
  the common read-only rule). Runs are audited as before.
- Still not a Site-agent feature: commands run from the central controller,
  not from a remote Site collector.
- Tests: integration `test_credential_check_ssh_login_against_scripted_device`
  and `test_site_readonly_command_runs_on_managed_device` (CI scripted SSH
  device); `test_site_ops_runs_allowed_command_on_managed_device` (scrubbed
  output on the Site page).

## PATCH-20270101-01 — v9 applied with fixes: Windows performance, scheduled rescans, Site alert export

- Source: user-supplied archive `netconfig-main-patched-20270101-v9` applied on
  top of 59691e3 after review, with the fixes below.
- ADP-14 Windows performance (`winperf=KEY[:WARN[:CRIT]]`). v9 matched SNMP
  rows by a `name` such as `cpu_pct`, which no MIB row carries, and never
  walked a table, so every check stayed Unknown; it also accepted
  `disk_queue` / `net_kbps`, which the Windows SNMP agent does not report.
  Now: keys `cpu_pct` (average hrProcessorLoad), `mem_pct` (physical memory
  used, hrStorageRam) and `disk_pct` (fullest fixed disk, hrStorageFixedDisk),
  thresholds as percentages 0–100 with warning <= critical; other keys are
  refused on save. For devices with `winperf` only, the poll walks
  hrProcessorLoad and hrStorage columns 2–6 (`PERF_ROOTS`). The port parser
  skips `winperf=` tokens; the checks editor lists them.
- DSC-10 scheduled rescans now run: `background_pollers.start` (started with
  the Web console, replacing the direct SIEM thread start) runs the SIEM
  forwarder and, every five minutes, `run_scheduled_rescan_tick` on the
  scheduler leader. Admins set it on the Discovery page ("Scheduled rescans":
  on/off and hours per approved range, 0 = manual; audited). New settings
  `discovery_rescan_enabled`, `discovery_rescan_intervals`. At most one due
  range per pass, within the range's limits; results go to the review queue.
- SITE-08: capped unsent-alert batch export and pending/synced summary on the
  Site page (audited), from v9.
- SITE-14: v9 let an approver type any state directory and plan digest on the
  Site page and then called `r8_collector_retirement.retire()` from the Web
  console — a one-way, root-only, custody-bound action (R8 frozen). The Web
  page now refuses that and previews the plan only, naming the root command.
  `site_agent_lifecycle.apply_retirement()` stays as a library guard (refuses
  drain/export with pending results) and is not exposed on the Web.
- Tests: `tests/test_offline_gaps_v8.py` updated to the real counter semantics
  and the refusal; new end-to-end `test_winperf_walks_host_resources_only_when_configured`
  and `tests/test_dsc10_scheduled_rescan.py` (schedule form, tick starts a
  real range scan, not due again, off stops it; background loop ticks).

## PATCH-20261230-01 — v7 planned items (manual forms) with PostgreSQL fixes; Python 3.13 / OpenSSL 3.5 portability

- Source: user-supplied archive `netconfig-main-patched-20261230-v7` applied on
  top of 76d7f61 after review, with the fixes below.
- v7 adds Site operations (`/site-operations`, `web_site_ops.py`) and Wireless
  (`/wireless`, `web_wireless.py`) and moves SITE-05, SITE-08, SITE-14 and
  NET-09 from planned to partial. What they are today, plainly:
  - SITE-05 `site_readonly_ssh.py`: checks a typed command against a fixed
    per-platform read-only list; no SSH runner is attached, so valid commands
    return "unsupported". No remote collection.
  - SITE-08 `site_local_health.py`: de-duplicated alert queue and a local
    status snapshot; on the central console the snapshot is fixed ("local",
    central reachable) and alerts are entered by hand.
  - SITE-14 `site_agent_lifecycle.py`: agent version window check and an
    on-screen retirement plan; nothing is stored or connected to the Site
    agent retirement code.
  - NET-09 `wireless_inventory.py`: manual AP/radio/client observations with
    their source, and roaming detection; no controller polling.
  - Also: case-insensitive network `device_type` in L3 collection status,
    merged-into notice on the device page, alert/monitor tab order.
- Fixes to v7:
  - PostgreSQL: both features created their tables at runtime (the wireless
    DDL used SQLite `AUTOINCREMENT`, a PostgreSQL syntax error on first visit)
    and read rows with `dict(zip(keys, row))`, which returns column names for
    PostgreSQL dict rows. Tables `site_local_alert_outbox` and
    `wireless_observations` are now in the shared schema (`db.py`; wireless is
    a PostgreSQL serial table); runtime creation remains only for a standalone
    `sqlite3` connection (Site-local store, unit tests); rows are read by
    column name. Verified on native PostgreSQL.
  - Site alert queue/acknowledge actions are audited; non-numeric wireless
    channel/RSSI is a form error, not a server error.
  - `web.py` back under its 240,000-byte limit (merged-into notice moved to
    `web_device_merge.merged_banner`); one-line `def` bodies in
    `tests/test_l3topology_fixes.py` split; `PRODUCT_CAPABILITIES.md`
    regenerated.
- Portability fixes found on Python 3.13 / OpenSSL 3.5:
  - `siem_forward.Sender` sends TLS close_notify before closing, so strict
    OpenSSL 3 collectors see a clean end of stream.
  - `r8_fence_observation`: memfd seal constants fall back to the fixed Linux
    ABI values when the Python build does not export them (`F_ADD_SEALS`,
    `F_GET_SEALS`, `F_SEAL_*`).
  - `r8_precommit` / `r8_gateway_retirement`: an unreadable PID 1 network
    namespace now counts as "cannot verify" and refuses with ValueError,
    instead of escaping as PermissionError (`same_namespace_as_pid1()`).
  - Tests: TLS fixtures issue RFC 5280 certificates (key identifiers, key
    usage), which Python 3.13's strict verification requires; SIEM test
    collector keeps data received before an abrupt close; fence and precommit
    tests no longer depend on the host's fcntl build or PID 1 namespace.
- Tests: new `tests/test_planned_roadmap_db.py` (2: outbox and pages on the
  console database); native PostgreSQL
  `test_native_site_outbox_and_wireless_observations`.

## PATCH-20261228-01 — DSC-04 fixes, project-wide hygiene, and DSC-05..DSC-10 completion

- **DSC-04 fixes (`device_merge.py`, `web_device_merge.py`, `inventory.py`, `tests/test_dsc04_device_merge.py`)**:
  - Moved `merged-into:<keep>` tag update, `shared_evidence()`, active-merge check, `prior_enabled` and `group_members` reads inside `write_transaction(conn)` (eliminates partial commits and TOCTOU races).
  - Completed `undo()`: verifies duplicate still exists, clears `merged-into:` tag, restores `prior_enabled`, and removes `groups_added` from `keep` unless bound in `monitor_device_policies` (`groups_kept` audited).
  - Updated `inventory.rename()` to rewrite `merged-into:<old>` tags to `merged-into:<new>`, and `inventory.delete()` to close active `device_merges` rows (`undone_by='device deleted'`).
  - Changed `candidates()` grouping to union-find connected components; removed N+1 per-device `mib_values` queries via `_bulk_entity_serials()` and `only_devices`; added `type_mismatch` and `open_alerts` counts.
  - Fixed backwards intro copy in `web_device_merge.py`, URL-encoded `_dev(name)` with `urllib.parse.quote(..., safe="")`, added strict `action` allowlist (`merge`/`undo`), and added weak-match / type-mismatch warnings with `confirm(...)`.
- **Project-wide fixes (`inventory.py`, `web_advisories.py`, `web_dhcp_leases.py`, `web_dns_reconcile.py`, `web_firmware.py`, `web_hardware_inventory.py`, `web_siem_forward.py`)**:
  - Added `_has_table()` (SQLite/PostgreSQL compatible) to `inventory.py`.
  - Extended `inventory.rename()` to cascade 25 additional current-state/evidence tables and `inventory.delete()` to clear 23 live-state/policy/hold tables (retaining historical/audit records such as `runs`, `job_results`, `change_requests`, `alerts`, `operational_alerts`, `endpoint_sightings`, `endpoint_moves`).
  - Replaced the remaining 5 unquoted `href` query parameters (`_e()` -> `quote(..., safe="")`); static rescan confirms `0` remaining in `opt/netconfig/netconfig/`.
  - Added explicit `action` allowlist (`save`/`test`) in `web_siem_forward.py`.
- **DSC-05..DSC-10 additions (`manual_discovery.py`, `device_templates.py`, `template_catalog.py`, `credential_preflight.py`, `web_credential_preflight.py`, `web_optional.py`, `web.py`, `tests/test_dsc05_discovery_review.py`, `tests/test_dsc07_to_dsc10.py`)**:
  - **DSC-05**: `manual_discovery.review()` rejects runs older than 10 minutes (`REVIEW_WINDOW_SECONDS = 600`); added `candidate_status()` and `eligible_hosts()` (excluding already-managed, conflicting, no-evidence, expired, and shared-MAC hosts); `/discovery` shows eligibility badges, prefills eligible CSV, and marks templates `(disabled)` vs `(enabled — starts polling)`; `device_templates.preview()` exposes `enables_polling`.
  - **DSC-06**: existing `create_only=True` snapshot enrollment retained unchanged (`source_present`).
  - **DSC-07 / DSC-08**: added `device_type_for()`, `check_field_isolation()` and `describe_pack()` to `template_catalog.py` (rejects cross-family fields such as SNMP/VPN on `application` templates).
  - **DSC-09**: added `credential_preflight.py` (never stores/logs secrets; classifies `ok`, `auth_error`, `permission_error`, `protocol_error`, `unsupported`; includes zero-dep HTTP/HTTPS, SSH TCP banner, and SNMP dispatch in `live_runner()`) and wired `/credential-preflight` (`web_credential_preflight.py`, `manage_devices` + CSRF + `Cache-Control: no-store`, audits outcome metadata only).
  - **DSC-10**: added `diff_runs()`, `pending_queue()`, `due_scheduled_ranges()`, and strictly opt-in `run_due_rescans()` (off by default unless `discovery_rescan_enabled=True` and `discovery_rescan_intervals` maps `range_id` -> hours); added **Pending discovery review queue** panel to `/discovery`.
- **Verification (executed in Python 3.11.2 sandbox)**:
  - `py_compile` PASS across all modified and new files.
  - Static rescan: 0 unquoted `href` query parameters remaining in `opt/netconfig/netconfig/`.
  - Live SQLite checks PASS: `device_merge` (connected components, `type_mismatch`, atomic merge, rename tag sync, full undo, delete closeout) and `inventory.rename()` / `inventory.delete()` cascades.
  - `pytest tests/test_dsc05_discovery_review.py tests/test_dsc07_to_dsc10.py -v`: **9 passed** (includes live loopback HTTP 200/401/403 preflight and opt-in `run_due_rescans()`).
- **Still missing / unverified**:
  - Full Python 3.12+ pytest suite (`web.py` / `web_ui.py` use Python 3.12 PEP 701 f-strings and cannot be imported under this sandbox's Python 3.11.2).
  - Interactive unsaved SSH password auth and direct unsaved SNMPv2c/v3 GET helper in `snmp.py` (currently honestly report `unsupported` in `live_runner()`).
  - No unattended background scheduler loop calling `run_due_rescans()` by default (explicit opt-in trigger only).
  - `device_merge.merge()` does not auto-close pre-existing open alerts on the duplicate (open alert count is shown in candidate cards); `/device?name=...` page has no `merged-into:` banner yet.
  - PRG `303 Redirect` on `web_device_merge.py`, `web_compliance_exceptions.py`, `web_siem_forward.py` kept at `200` to preserve existing test contracts.
  - Multi-address alias model (DSC-04), the 4 `planned` items (`SITE-05`, `SITE-08`, `SITE-14`, `NET-09`), live AlmaLinux 10 / real network devices / native PostgreSQL HA qualification, and RPM rebuild remain open.
  - High-level status docs (`RELEASE_MANIFEST.json`, `CLAUDE.md`, `README.md`) still carry older dates and have not been regenerated with a new release identity.

## PATCH-20261227-05 — DSC-04 duplicate devices: candidates, manual merge, undo

- Why: the same switch or firewall added twice (SVI and loopback, in-band
  and out-of-band address) was polled, collected and alerted on twice,
  doubling load and alerts, and nothing pointed it out.
- New `device_merge.py`. Candidates are grouped by identity the devices
  report: the same chassis serial (LLDP identity or ENTITY-MIB chassis)
  or chassis MAC is a strong match; the same sysName with the same
  sysObjectID is weak. Placeholder serials (N/A, 0, unknown...) and
  zero/broadcast MACs are ignored.
- Manual merge only (manage-devices permission): the operator chooses the
  entry to keep; the merge must share at least one identity item. The
  duplicate is disabled (kept with its history), the kept device gets the
  duplicate's group memberships it lacks, the duplicate is tagged
  `merged-into:<kept>`, and the merge (evidence, groups added, reason,
  previous enabled state) is recorded in `device_merges` (SQLite and
  PostgreSQL serial table) and audited. Undo restores the previous enabled
  state. Device renames carry merge records.
- Fix: `Manager.snmp_poll_all` now skips disabled devices, as the device
  form already stated ("Disabled devices are skipped by collect-all and
  background polling"); previously SNMP polling ignored the flag.
- Page `Inventory → Duplicates` (`/device-duplicates`): candidate groups
  with evidence and merge form; merge history with undo.
- Tests: `tests/test_dsc04_device_merge.py` (3: serial/MAC/name
  candidates; merge disables, moves groups, skips SNMP polling, rename,
  undo, audit; page and permissions). `tests/test_snmp_concurrency.py`
  fake inventory takes `only_enabled` like the real one. Native
  PostgreSQL: `test_native_device_merge_and_undo`.
- Totals: unit suite 6,319 passed (4 known sandbox-only failures); PG tier
  118 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261227-04 — OPS-08 SIEM forwarding of audit and alerts

- Why: security teams watch their SIEM, not each tool's console; NetConfig's
  audit trail (logins, changes, approvals, vault use) and its operational
  alerts never reached it. OPS-08 asks to feed the existing SIEM rather
  than build one.
- New `siem_forward.py`. Audit rows and new operational alerts are sent as
  RFC 5424 syslog with structured data (`netconfig@32473`), or CEF inside
  RFC 5424, over UDP, TCP or TLS. TCP/TLS use RFC 6587 octet-counted
  framing; TLS (1.2+) verifies the collector certificate and name against
  the system trust store or a configured CA file. Severity: audit notice,
  alerts by their severity (facility local4).
- Delivery position per source is saved in `siem_forward_cursor`, so a
  restart resumes after the last event sent. On TCP/TLS the position moves
  only after the whole batch was written, so a failure resends (an event
  can arrive twice); UDP is best-effort. Forwarding starts at the events
  present when it is enabled; at most 500 events per source every 10 s;
  messages are capped at 2048 bytes; off means nothing is sent. The poller
  runs only on the scheduler leader.
- Page `Administration → SIEM forwarding` (admin only): collector host,
  port, transport, format, sources, CA file; "Send test message"; delivery
  status per source (last event sent, waiting, sent, last error). Saves and
  tests are audited. New setting `siem_forward`.
- Tests: `tests/test_ops08_siem_forward.py` (4: formatting/escaping and
  validation; TCP delivery, start position, failure without loss and
  resend, off; UDP CEF and TLS with an untrusted then trusted self-signed
  certificate; page, test message, permissions, audit). Native PostgreSQL:
  `test_native_siem_forward_cursor_and_resend`.
- Totals: unit suite 6,316 passed (4 known sandbox-only failures); PG tier
  117 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261227-03 — CFG-04 compliance exceptions

- Why: a control that cannot be fixed yet (lab device, vendor limitation,
  pending change) kept a device "needs attention" forever, with no record
  of who accepted the risk, why, or until when.
- New `compliance_exceptions.py` and table `compliance_exceptions` (SQLite
  and PostgreSQL serial table). An approver or admin accepts a control
  that the latest audit reported failing or unknown, for that device or
  for all devices, with a reason, optional compensating control and
  ticket, and 1–365 days validity. One active exception per rule and
  scope; adding and revoking are audited.
- Audit runs (live and saved-configuration) apply active exceptions: the
  result keeps its real status (`excepted_status`) but is not scored, the
  device and report totals are recounted, and the exception (id, reason,
  approver, expiry, scope, ticket) is copied into the saved report, so
  history shows what was accepted at the time. A covered control that now
  passes is flagged as no longer needing its exception. Expired or revoked
  exceptions stop applying at the next audit.
- Device rename carries exceptions; deleting a device revokes its
  exceptions so a new device with the same name does not inherit them.
- Compliance page: "Exceptions (accepted risk)" panel with state, expiry,
  approver and how many results each covered in the latest audit; add form
  listing failing controls from the latest audit; revoke. Device detail
  shows "excepted (fail)" with reason, approver and expiry.
- Tests: `tests/test_cfg04_compliance_exceptions.py` (3: validation and
  permissions; run marking, recount, saved-config mode, revoke, all-device
  scope and expiry; unneeded exception, rename and delete). Native
  PostgreSQL: `test_native_compliance_exception_applied_renamed_and_revoked`.
- `web.py` stays under its 240,000-byte structural limit: the topology export/
  layout handlers and the excepted-result rendering live in
  `topology_export.py` and `web_compliance_exceptions.py`.
- Totals: unit suite 6,312 passed (4 known sandbox-only failures); PG tier
  116 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261227-02 — NET-11 shared topology layouts and diagram export

- Why: a tidied topology layout lived only in one browser's local storage,
  and the only export was an SVG snapshot of the visible canvas, which
  drawing tools cannot edit as a network diagram.
- New `topology_export.py` and table `topology_layouts` (view, node, x, y;
  composite key, SQLite and PostgreSQL). On the Physical, Layer 3 and
  Combined views, approvers/admins can save the current positions as
  everyone's default ("Save layout for everyone") or clear them. Only
  positions are stored, never links or state; positions of nodes no longer
  drawn are ignored and new nodes keep the automatic layout; the canvas
  grows to fit. A browser's own drag positions still win until "Reset
  layout". Saves replace the whole view in one transaction and are audited.
- `/topology-export?view=physical|l3|combined&format=drawio|graphml`
  selects nodes and edges with the same rules and flags as the page
  (inferred paths, unconnected inventory, stale evidence, shared-subnet
  next hops), uses the same positions (saved or automatic) and edge labels,
  and styles evidence kinds (observed solid, inferred dashed, routes
  arrowed). The draw.io file carries a caption that it shows saved
  evidence, not live connectivity. GraphML keeps label, detail, kind and
  x/y per node.
- Tests: `tests/test_net11_diagram_export.py` (2: export node/edge sets
  equal the page's drawn sets and parse as draw.io/GraphML for all views;
  shared layout save/apply/clear, permissions, validation, audit, safe
  redirect). Native PostgreSQL:
  `test_native_topology_layout_save_apply_and_clear`.
- Totals: unit suite 6,309 passed (4 known sandbox-only failures); PG tier
  115 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261227-01 — INV-06 DHCP lease import and comparison

- Why: static addresses inside DHCP pools, managed devices on dynamic
  leases and clients that outlive their leases cause the intermittent
  conflicts INV-05 detects after the fact; the leases themselves were never
  compared with what NetConfig observes.
- New `dhcp_leases.py`. An administrator copies a lease file into
  `NETCONFIG_DHCP_DIR` or `$NETCONFIG_HOME/dhcp` and imports it under a
  source name. Formats detected from content: ISC dhcpd.leases (UTC times;
  the last block per address wins), Kea memfile CSV, dnsmasq leases and
  Windows `Get-DhcpServerv4Lease | Export-Csv` (expiry string not
  interpreted; reservations recognized). Source, format, file SHA-256 and
  mtime are recorded; the same source replaces its leases in one
  transaction; links, directories, oversize (16 MiB / 50,000 leases) and
  unknown formats are refused; import and removal are audited.
- Findings, compared with ARP history, managed device addresses and the
  latest DNS check: address used by another MAC in the last 24 h (active
  lease), in use after the lease ended, managed device on a dynamic lease,
  MAC holding several active leases (across sources), lease hostname
  differs from the PTR name.
- New tables `dhcp_lease_sources` and `dhcp_leases` (SQLite and PostgreSQL
  serial tables). Page `Inventory → DHCP leases` (`/dhcp-leases`): sources,
  findings (CSV, formula-safe), lease search by IP, MAC or hostname;
  import/removal admin only. Linked from the Endpoints page.
- NetConfig never connects to or changes a DHCP server. Write management
  remains open (INV-06 stays partial).
- Tests: `tests/test_inv06_dhcp_leases.py` (4: four formats, import
  refusals/replacement/audit, every finding kind, pages/search/CSV/
  permissions). Native PostgreSQL:
  `test_native_dhcp_lease_import_replace_and_findings`.
- Totals: unit suite 6,307 passed (4 known sandbox-only failures); PG tier
  114 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261226-18 — INV-06 read-only DNS check

- Why: wrong or missing PTR records and device names that no longer
  resolve break traceroutes, syslog and alert readability, and nothing in
  NetConfig compared DNS with what it manages.
- New `dns_reconcile.py`. Using the server's system resolver only, for
  each managed device: a device given as a name must resolve (else "device
  name does not resolve"); each address needs a PTR record ("no PTR
  record"), and the PTR name must resolve back to the same address ("PTR
  name points elsewhere" / "PTR name does not resolve"); a device given as
  an address whose PTR first label differs from the device name gets a
  note. Optionally the addresses seen in ARP within one subnet (INV-04/05
  history) are checked the same way.
- Bounded: at most 1024 devices and addresses per run, 8 lookup threads,
  30 s run deadline; an unfinished or failed lookup is "unknown", never a
  mismatch. Results sort problems first.
- New table `dns_reconcile_runs` (SQLite and PostgreSQL serial table),
  latest 20 kept; runs are audited. Page `Inventory → DNS check`
  (`/dns-check`; running needs collect permission) shows the latest run,
  changes since the previous run and a CSV export (formula-safe). Linked
  from the Endpoints page.
- Nothing is written to DNS, DHCP or the inventory. DHCP lease
  comparison and write management remain open (INV-06 stays partial).
- Tests: `tests/test_inv06_dns_reconcile.py` (5: each state, deadline,
  saved runs with pruning, changes and observed subnet, page/CSV/
  permissions, real resolver functions on localhost). Native PostgreSQL:
  `test_native_dns_reconcile_runs_and_pruning`.
- Totals: unit suite 6,303 passed (4 known sandbox-only failures); PG tier
  113 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261226-17 — DSC-01 approved discovery ranges

- Why: discovery scope was chosen per scan by whoever could run it, capped
  at 16 addresses, with no standing approval saying which networks may be
  probed, how fast, or which addresses must never be touched.
- New `discovery_ranges.py` and table `discovery_ranges` (SQLite and
  PostgreSQL serial table). An administrator approves an IPv4 prefix (/20
  or longer, ordinary unicast) with a reason, an expiry (1–365 days),
  hosts per run (1–256), probe starts per second (1–20), probes in flight
  (1–8) and never-probe addresses inside it. Active ranges cannot overlap,
  so one set of limits applies to an address. Approval and revocation are
  audited.
- `manual_discovery.plan` (now via `plan_for`): scopes inside one active
  range use its limits; mixing ranges or a range with ad hoc addresses is
  refused; ad hoc scopes outside every range keep the existing 32-address
  scope / 16-host limits. Never-probe addresses of every active range are
  removed from every scan, ad hoc ones included. Nothing widens a range.
- `manual_discovery.scan`: probes run in batches of the range's
  parallelism with starts spaced by its rate, deadline derived from the
  plan (at most 527 s at the largest limits); each probe first re-checks
  the feature switches, the run claim and that the range is still active
  with the same approval — revocation or expiry stops the scan and keeps
  what was observed (INTERRUPTED). A preview that named a revoked range
  is refused at scan time. Range scans from the Web run in the background
  (the run shows "n of N so far"); ad hoc scans keep the previous
  synchronous behaviour. No enrollment or review rule changed.
- Discovery page: approved ranges panel (limits, state, approval reason,
  revoke), admin-only approval form, range limits shown in the preview.
- DSC-01 moves from review_required to partial.
- Tests: `tests/test_dsc01_discovery_ranges.py` (4: approval limits,
  overlap, revoke and audit; plan limits, mixing refusal and global
  exclusions; background parallel scan within the parallelism limit,
  managed addresses skipped, revocation mid-scan; pages and permissions).
  Native PostgreSQL: `test_native_discovery_range_background_scan`.
- Totals: unit suite 6,298 passed (4 known sandbox-only failures); PG tier
  112 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261226-16 — CFG-07 advisory and end-of-support matching

- Why: nothing told an operator which devices run a version with a known
  vulnerability or are past (or near) end of support, and CFG-08 firmware
  planning could not say what an upgrade would fix.
- New `advisories.py`. An administrator places a `netconfig-advisories-1`
  JSON file (built from a vendor's advisory or end-of-life list) in
  `NETCONFIG_ADVISORY_DIR` or `$NETCONFIG_HOME/advisories` and imports it
  by name. The import records source, optional https URL, retrieved date
  and file SHA-256; any invalid entry refuses the whole file and names the
  entry; future retrieved dates, duplicate IDs, unknown severities and
  links or directories are refused; importing the same source again
  replaces its entries in one transaction. Removal and import are audited.
  Nothing is downloaded.
- Ranges: a version with optional `*`, or space-separated comparisons
  (`<`, `<=`, `>`, `>=`, `=`) that must all hold; any range in the list
  makes a version affected. Versions compare by numeric and letter parts
  (17.9.4 < 17.9.4a < 17.10.1; 15.2(7)E2 < E3; "v7.2.5,build1517" =
  7.2.5).
- Matching uses only the model and software version a device reports in
  ENTITY-MIB: affected / version unknown (model matches, version not
  reported; never treated as safe) / not affected; devices with no reported
  model are listed as not checked. Sources retrieved more than 90 days ago
  are marked stale on every result. Lifecycle entries show past end of
  support, ends within a year, or supported.
- New tables `advisory_sources` and `advisory_entries` (SQLite and
  PostgreSQL serial tables). Page `Compliance → Advisories & EoS`
  (`/advisories`, CSV export with formula-injection protection; import
  and removal admin only). The Firmware page gains a "Fixes" column:
  imported advisories currently affecting a matching device that the
  image's version is outside of.
- CFG-07 moves from review_required to partial (no vendor feed or
  automatic retrieval).
- Tests: `tests/test_cfg07_advisories.py` (4: version ordering and range
  grammar, whole-file validation and same-source replacement, exposure
  states with staleness, lifecycle and image fixes, pages/CSV/permissions).
  Native PostgreSQL: `test_native_advisory_import_replace_and_match`.
- Totals: unit suite 6,294 passed (4 known sandbox-only failures); PG tier
  111 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261226-15 — ADP-14 Windows service sensors over SNMP

- Why: a stopped Windows service (DHCP, print spooler, an agent, SQL
  Server) could not be alerted on without a custom program sensor. The
  Windows SNMP agent already lists started services, but in the
  LanManager MIB (enterprise 77), which vendor profiles cannot read for
  Windows (it identifies under enterprise 311).
- New `windows_services.py`. `winservice=NAME` (display name; spaces as
  %20; at most 16 per device; validated on save and kept out of the port
  list). For devices with such a check only, the vendor poll also walks
  svSvcName and svSvcOperatingState.
- Sensor `host.windows_service` per name: active = OK, paused or pending =
  warning, absent from a reported started-services table = not running
  (critical), no table reported = Unknown. Case-insensitive display-name
  match; channel with the state; removing the directive removes the
  sensor. Editor group "Windows services (SNMP)". Windows processes and
  disks are already covered by ADP-13 process checks and the existing
  HOST-RESOURCES sensors; performance counters remain open (ADP-14 stays
  partial).
- Tests: `tests/test_adp14_windows_services.py` (3: tokens with spaces,
  states and absence, poll walks only configured devices → sensor →
  stopped service critical).
- Totals: unit suite 6,290 passed (4 known sandbox-only failures); PG tier
  110 passed (2 known protocol-fake failures needing CI SSH/SNMP).

## PATCH-20261226-14 — INV-07 CMDB export

- Why: feeding a CMDB meant using the raw inventory API (every column,
  including credential reference names and notes) or copying by hand. A
  CMDB needs chosen fields, a chosen scope and no credentials.
- New `cmdb_export.py` with a fixed field catalog: name, address, type,
  platform, enabled, tags, groups, SNMP sysName/sysDescr/sysObjectID/
  location/contact, reachable, last polled, model/serial/software from the
  device's ENTITY-MIB report (INV-02), added/changed times. Credential and
  vault references, monitor markers, collection commands and notes are not
  in the catalog and are refused if requested.
- Inventory → CMDB export (`/cmdb-export`): pick fields, group or tag,
  CSV (spreadsheet formulas neutralised) or JSON; each export is audited
  with its fields and device count. API: `GET /api/v1/inventory-export`
  (`fields=a,b`, `group=`, `tag=`; scope `inventory:read`; audited).
- Tests: `tests/test_inv07_cmdb_export.py` (4: catalog excludes
  credentials, scope and hardware fields, page CSV/JSON/refusal/audit,
  API scope and refusal).
- Unit suite 6,286 passed (4 sandbox-only failures); PostgreSQL tier 110
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-13 — NTF-10 compact alert emails with links

- Why: alert emails listed ID, state, severity, device, event and message
  in that order, with no time and no way back to NetConfig. On a phone
  the reason was buried and there was nothing to tap.
- New `notification_links.py`. Alert emails (open, resolved, reminder,
  escalations) now read: the reason first; the current primary value
  ("Current primary at delivery: …", unchanged wording); device, severity
  and state; first and last seen (UTC) and event count; links to the
  active alerts and the device page; then alert number and event type.
  The subject carries the reason, trimmed to 80 characters. No charts are
  attached.
- Links use a new Settings → General "Public web address"
  (`web_public_url`, validated: http/https, host and optional port only),
  falling back to `NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE`. With neither,
  no link is written rather than guessing from the bind address.
- Tests: `tests/test_ntf10_compact_notifications.py` (20: URL validation,
  body order and times, links with and without an address, fallback,
  subject trimming, settings save and rejection).
- Unit suite 6,282 passed (4 sandbox-only failures); PostgreSQL tier 110
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-12 — INV-04 observed IP use in local IPAM

- Why: local IPAM kept only administrative records and said "Actual use:
  Unknown" everywhere, so "which addresses are really in use, and which
  look free?" still needed a manual sweep. The ARP history from INV-05
  already holds the answer for routed subnets.
- New `ipam_observed.py`: for a subnet, addresses listed in any polled
  router's ARP table in the last 7 days (ARP history retention), each with
  last seen time, MAC(s) and the router(s) that saw it; utilization = seen
  / usable hosts; free candidates = not seen and without a current local
  reservation or recorded use (first 20; IPv4 subnets up to /16).
- Local IPAM page: an "Observed use" section for the selected subnet; the
  record table's "Actual network use" column and exact-address lookup show
  "Seen <time> (MAC via router)" or "Not seen in ARP for 7 days" instead of
  Unknown. The page says plainly that a missing ARP entry is not proof an
  address is free (silent hosts, other VRFs, polling gaps). Read-only: no
  scanning, no assignment, nothing saved.
- Tests: `tests/test_inv04_observed_use.py` (3: utilization, subnet
  boundaries, reservations excluded from free candidates, ageing out,
  large/IPv6 subnets, page text); one IPAM assertion updated for the new
  wording.
- Unit suite 6,264 passed (4 sandbox-only failures); PostgreSQL tier 110
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-11 — SLA-09 scheduled group availability reports

- Why: availability could be viewed per sensor and per group on demand,
  but scheduled reports only carried the operational alert summary, so
  nobody received a regular availability report and there was no saved
  CSV or printable version to hand on.
- Report schedules can name a device group and 1–30 days
  (`report_schedules.availability_group` / `availability_days`, additive
  columns on SQLite and PostgreSQL; validated: existing group, 1–30 days).
- Each run of such a schedule adds an availability section built from the
  existing group report (current membership, UTC+8 calendar days, frozen
  daily estimates plus retained detail): overall availability and
  coverage, devices represented and excluded, and per-sensor availability,
  coverage, down and unknown seconds (at most 500 rows saved with the run).
  Unknown time is never counted as up; a run with Unknown time, too many
  sensors or a report error is saved as PARTIAL with the reason.
- Alerts → Reports: schedule form fields, an Availability column, and
  "Recent report runs" with CSV and printable HTML downloads
  (`/report-run`); the HTML is self-contained and can be printed to PDF
  from the browser (no server-side PDF). Report emails start with a
  readable availability summary (overall, lowest ten sensors) before the
  existing JSON.
- Tests: `tests/test_sla09_scheduled_availability.py` (5: validation,
  run with section and exports, errors reported, plain schedules
  unchanged, email body and web pages).
- Unit suite 6,261 passed (4 sandbox-only failures); PostgreSQL tier 110
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-10 — CFG-08 part 1: firmware catalog and upgrade readiness

- Why: CFG-08 (controlled firmware updates) was planned with nothing built.
  Any upgrade must first establish that the image is genuine and that the
  device is ready, and that part does not need to touch a device.
- New `firmware.py`, Compliance → Firmware (`/firmware`):
  - Catalog: an OS administrator places images in the firmware directory
    (`NETCONFIG_FIRMWARE_DIR`, default `$NETCONFIG_HOME/firmware`); an
    admin registers each with vendor, model pattern, version and the
    vendor-published MD5/SHA-256/SHA-512. A mismatching checksum is refused.
    Regular files only (no links, no paths), up to 4 GiB. Audited.
  - Readiness check (operators who may collect): image present and
    unchanged (SHA-256 recomputed), device model from ENTITY-MIB matches
    the pattern, running version known and different, configuration backup
    within 24 hours, a current or future maintenance window, device
    reachable at the last poll. Missing evidence is "unknown", never a
    pass; "ready" requires every check to pass. Saved as a plan with its
    evidence and audited; plans follow device renames.
- Copying, installing, rebooting and post-upgrade verification are not
  implemented: no device is contacted. CFG-08 moves from planned to
  partial (register now lists 4 planned items).
- SQLite and PostgreSQL (`firmware_images`, `firmware_plans` serial tables).
- Tests: `tests/test_cfg08_firmware_readiness.py` (5: checksum algorithms
  and refusals, all-pass plan with audit, each failure explained including
  a tampered image, stale backup, pages and permissions) and a native
  PostgreSQL test.
- Unit suite 6,256 passed (4 sandbox-only failures); PostgreSQL tier 110
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-09 — ADP-09 revocation for mail and LDAPS checks

- Why: PATCH-20261225-10 added verified OCSP/CRL revocation to HTTPS
  checks only. Mail (SMTPS, IMAPS, POP3S) and LDAPS checks still accepted a
  revoked certificate as verified.
- After a verified implicit-TLS handshake, `mail_adapter` and
  `ldap_adapter` now run the same check (`tls_revocation.socket_revocation`,
  4 s budget to fit their deadlines; same cache, same off switch).
- A revoked certificate is `tls=revoked`: status tls_unverified (the
  service still answers, the certificate is not trusted) and the TLS
  channel reads false, as for an untrusted chain. Other outcomes are
  recorded as `rev=good|unknown|not_checked` on verified results; unknown
  (CA unreachable) never fails the check.
- Validation rejects contradictions (revoked without tls=revoked, revoked
  reported as ok, revocation on an unverified session). Saved rows from
  before this change, without `rev=`, still validate.
- STARTTLS ports (not upgraded by these checks) and plain TCP TLS are not
  covered; ADP-09 stays partial.
- Tests: `tests/test_adp09_mail_ldap_revocation.py` (8, real local PKI with
  OCSP/CRL and the mail/LDAP fake servers: good, revoked, unreachable CA,
  contradictions, old rows); two existing assertions now include
  `rev=not_checked` (their test CA lists no OCSP/CRL address).
- Unit suite 6,251 passed (4 sandbox-only failures); PostgreSQL tier 109
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-08 — IPFIX classification fields (FLW-09 / FLW-02)

- Why: the IPFIX decoder is a strict subset that rejects a whole template
  containing any element outside its list. Most real exporters include
  ToS, interfaces and AS numbers in their templates, so those authorized
  IPFIX sessions were refused outright, and FLW-09 classification was
  v5/v9 only.
- `ipfix_offline` now also accepts the standard fixed-width elements
  ipClassOfService (5), ingressInterface (10), egressInterface (14),
  bgpSourceAsNumber (16), bgpDestinationAsNumber (17) and flowDirection
  (61), with their registered widths. Enterprise, variable-length and
  unknown elements are still rejected, as before.
- `ipfix_runtime._canonical` keeps the existing required field profiles and
  treats these as optional: DSCP from ToS, AS and interfaces only when
  non-zero, direction ingress/egress. They are row fields, never part of
  the audited provenance, and flow into the QoS / AS / Apps view and the
  PostgreSQL history columns added in PATCH-20261226-03.
- The application ID (variable-length IE 95) is still not supported for
  IPFIX.
- Tests: `tests/test_flw09_ipfix_classification.py` (3: decoder widths,
  authorized session → ring → history queue → analysis, profiles without
  classification unchanged); existing IPFIX/D01 suites pass unchanged.
- Unit suite 6,243 passed (4 sandbox-only failures); PostgreSQL tier 109
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-07 — ADP-13 process sensors over SNMP

- Why: there was no way to alert when a service process (nginx, sshd,
  a database, an agent) stopped on a server, short of writing a custom
  program sensor.
- New `host_processes.py`. `process=NAME` or `process=NAME:MIN` (MIN 1-1000,
  at most 16 per device) in a system device's ports/markers field. Strictly
  validated when the device is saved; the port parser skips these tokens.
- Only for devices with a process check, the vendor poll also walks the
  standard HOST-RESOURCES-MIB process table (hrSWRunName, hrSWRunStatus;
  bounded), implemented by Linux Net-SNMP and Windows SNMP agents.
- Sensor `host.process` per name: number of running/runnable processes
  (case-insensitive exact name; Linux reports at most 15 characters, Windows
  the executable name). At least MIN = OK, fewer = critical, no process
  table reported = Unknown (never "zero processes"). Channel with count and
  health; removing the directive removes the sensor. Editor group
  "Processes (SNMP)".
- systemd unit state and load averages are not covered; ADP-13 stays partial.
- Tests: `tests/test_adp13_process_sensors.py` (4: tokens and ports kept
  apart, counting and statuses, missing table, poll walks only configured
  devices → sensor → critical → removal).
- Unit suite 6,240 passed (4 sandbox-only failures); PostgreSQL tier 109
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-06 — FLW-03 exporter identity, aliases and observation domains

- Why: an exporter was linked to a device only when its source address was
  the device's configured host. Routers commonly export from a loopback or
  management interface, so their traffic showed as "not in inventory" and
  could not be filtered by device. Observation domains were invisible.
- Settings → NetFlow: "Exporter aliases" (`netflow_exporter_aliases`), one
  `ADDRESS DEVICE` per line, validated (IP address, printable name, no
  duplicates, at most 512); rejected text is redisplayed for correction.
- `operations_correlation.exporter_identities`: an alias wins; otherwise an
  address the device itself reported on an interface (L3 interface
  observations) is matched; an address reported by two devices is not
  guessed. Aliased addresses also label traffic hosts.
- The parser records observation domains per exporter (v9 source ID, v5
  engine type/ID; at most 32 each) in receiver health.
- Traffic → Exporters shows the device with how it was matched (alias,
  device address, interface address), the observation domains, and points
  to the alias setting when unmatched.
- The analysis note no longer says AS/QoS/applications are never
  established: it now points to the QoS / AS / Apps view (FLW-09).
- Tests: `tests/test_flw03_exporter_identity.py` (5: alias parsing,
  domains, identity order and ambiguity, exporters view, settings save and
  rejection).
- Unit suite 6,235 passed (4 sandbox-only failures); PostgreSQL tier 109
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-05 — INV-03 endpoint first/last seen and moves

- Why: the Endpoints page only showed where a MAC is now. "When did this
  device first appear?", "when was it last seen?" and "did it move?" had
  no answer, so tracing a moved or rogue device meant guesswork.
- New `endpoint_history.py`, a snapshot of the existing endpoint
  correlation taken after SNMP polls (throttled, `endpoint_history_interval`
  default 300 s, also across nodes via the saved time):
  - `endpoint_sightings`: per MAC first/last seen, last IP and current
    direct location (device, port, VLAN). Only fresh observations count.
  - `endpoint_moves`: recorded only when a MAC located on exactly one
    direct (non-trunk, non-neighbour-facing) port is next located on a
    different direct port. Sightings through trunks/uplinks/neighbour ports
    (the learned path) update last seen but never move it; ambiguous or
    unresolved observations do not change the location.
  - Retention 30 days, at most 50,000 MACs (oldest dropped first). Device
    rename carries over; device delete keeps the MAC history.
- Web: Endpoints table gains "First / last seen" with a move count link;
  "Endpoint moves · last 24 hours" panel; `/endpoint-moves` (30 days, or
  one MAC with its first/last seen, current location and last IP).
- SQLite and PostgreSQL (`endpoint_moves` serial table).
- Tests: `tests/test_inv03_endpoint_history.py` (6: first/last seen and a
  real move, learned path and ambiguity never move, stale not counted,
  retention and cap, throttle across nodes and rename, pages) and a native
  PostgreSQL test.
- Unit suite 6,230 passed (4 sandbox-only failures); PostgreSQL tier 109
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-04 — INV-02 hardware inventory from ENTITY-MIB

- Why: NetConfig showed no model, serial number, software version or
  module list for a device, so asset records, RMA and EoL checks needed
  manual lookups on each box.
- The standard hardware walk (ADP-19) now also reads ENTITY-MIB
  entPhysicalDescr, HardwareRev, FirmwareRev, SoftwareRev, SerialNum and
  ModelName (bounded per column, same cadence and evidence-bound save).
- `hardware_mib.hardware_inventory()` lists chassis, modules, power
  supplies, fans, stack members, CPUs and batteries (ports, sensors and
  containers excluded) with name, description, model, serial, revisions
  and observation time. Values are exactly what the device reported
  (control characters removed); empty fields stay empty and nothing is
  guessed from sysDescr, which is shown separately and unparsed.
- Web: a "Hardware inventory" panel on the device SNMP tab; a new
  Inventory → Hardware page (`/hardware-inventory`) with one row per
  chassis/stack member, coverage ("N of M SNMP devices reported"), and a
  CSV export of all components with source and UTC observation time
  (spreadsheet formulas neutralised).
- Devices without ENTITY-MIB are listed as not reporting. INV-02 stays
  partial (no change history of components on the central path yet).
- Tests: `tests/test_inv02_hardware_inventory.py` (6: reported-only
  values, control characters, roots, poll → device panel → page → CSV,
  CSV formula neutralisation, device without ENTITY-MIB).
- The panel returns nothing for minimal stores without a database
  connection (legacy self-test), as the NET-07 panel does.
- Unit suite 6,224 passed (4 sandbox-only failures); PostgreSQL tier 108
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-03 — FLW-09 NetFlow QoS, AS, direction and exporter applications

- Why: the Traffic page could only rank by addresses and port-guessed
  services. QoS marking, AS paths and the router's own application
  classification (Cisco NBAR/AVC) were already in the exports but dropped.
- Parser (`netflow.py`):
  - v5: ToS byte -> DSCP, source/destination AS, input/output ifIndex.
  - v9: SRC_TOS (5) -> DSCP, SRC_AS/DST_AS (16/17), INPUT/OUTPUT_SNMP
    (10/14), DIRECTION (61: ingress/egress), APPLICATION_ID (95).
  - Application names from the exporter's options data (APPLICATION_ID 95
    + APPLICATION_NAME 96), per exporter and source ID (at most 4096);
    unnamed IDs show as "app engine:selector". All-zero IDs, AS 0 and
    ifIndex 0 mean "not known" and are dropped, never shown as values.
- `analyze_traffic` ranks DSCP classes (RFC names), AS pairs and
  exporter-classified applications, and counts how many records carried
  each field. Search also matches exporter application names.
- Traffic page: new "QoS / AS / Apps" view with three rankings, each
  stating its source and coverage ("N of M records carried an
  application ID"; "nothing is inferred" when absent). It says plainly
  that the Services view only guesses from ports and is not application
  detection. Raw records gain a "Reported by exporter" column.
- PostgreSQL flow history: additive nullable columns dscp, src_as, dst_as,
  app (old tables upgraded in place, old rows read back without them);
  only exporter classification is stored; invalid values are rejected
  before queueing.
- IPFIX records do not map these fields yet; FLW-09 stays partial.
- Tests: `tests/test_flw09_classification.py` (5) and a native PostgreSQL
  round-trip test; the v5 shape guard test now includes `dscp`.
- Unit suite 6,218 passed (4 sandbox-only failures); PostgreSQL tier 108
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-02 — ADP-19 standard hardware health MIBs for any vendor

- Why: vendor profiles may only read below the device's own enterprise OID,
  so the standard hardware tables most devices implement (temperatures,
  fans, power supplies, UPS battery) were never collected unless a vendor
  profile happened to cover a private equivalent.
- New `hardware_mib.py`. The vendor poll (same cadence and evidence-bound
  save) now also walks fixed standard roots, bounded per root:
  ENTITY-SENSOR-MIB entPhySensorTable, entPhysicalClass/Name,
  ENTITY-STATE-MIB entStateTable, UPS-MIB battery, output and alarms.
  `snmp_standard_hardware` (default on) turns the walks off.
- Sensors (central and Site normalization, with channels and pruning like
  the existing HOST-RESOURCES sensors):
  - `hardware.temperature / fan_speed / voltage / current / power /
    humidity / frequency / airflow / optical_power` per sensor, converted
    with the row's own scale and precision; health is the device-reported
    operational status (nonoperational = critical, unavailable = unknown).
  - `hardware.power_supply` / `hardware.fan` from ENTITY-STATE: disabled =
    critical, testing = warning; administratively locked units are not a
    fault.
  - UPS: battery status (low/depleted = critical), charge, minutes
    remaining, seconds on battery, battery temperature, output source
    (battery/bypass = warning, none = critical), per-line load, alarms
    present (> 0 = warning).
- No thresholds are guessed; operators can still set channel limits.
  RAID and storage arrays still need vendor profiles; ADP-19 stays partial.
- Tests: `tests/test_adp19_hardware_mib.py` (7: scaling and status,
  PSU/fan state with admin lock, UPS-MIB, channel definitions for every
  spec, absent tables, end-to-end poll with walks/sensors/channel and the
  off switch, refresh and prune); vendor poll walk-count test updated.
- Unit suite 6,213 passed (4 sandbox-only failures); PostgreSQL tier 107
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261226-01 — ADP-06 protocol-level UDP checks

- Why: a UDP port check sent one zero byte and counted any datagram as
  "open"; with an unconnected socket Linux never reported ICMP port
  unreachable, so "closed" was effectively never detected. A UDP service
  could be down and still look fine, or look ambiguous forever.
- New `udp_probes.py`. Well-known services get a real, harmless protocol
  request and are open only on a valid reply to that request:
  DNS 53 (root NS query, matching ID, any rcode), NTP 123 (server must echo
  our transmit timestamp), SNMP 161 (SNMPv3 engine discovery, no community
  or credentials; matching msgID), TFTP 69 (read request for a random
  non-existent file; ERROR/DATA from the device's address), NetBIOS 137
  (node status), SSDP 1900 (unicast M-SEARCH), SIP 5060 (OPTIONS, Call-ID
  must be echoed). Mismatched replies are ignored while waiting for a valid
  one; a reply that never validates is "open" with "not a valid DNS/...
  response". No probe asks for amplification-prone data.
- `portmon.check_udp`: connected socket (ICMP port unreachable = closed),
  IPv6 via getaddrinfo, one resend inside the timeout, latency for
  verified replies. Other UDP ports stay open on any reply from the device;
  silence is still `open|filtered`, now with a protocol-specific note.
- The device page shows each port's detail (e.g. "NTP reply verified
  (stratum 2).") and explains the rule. Site collectors use the same check.
- Tests: `tests/test_adp06_udp_probes.py` (10, local UDP responders per
  protocol; SNMPv3 request and Report cross-checked with NetConfig's own
  BER decoder; mismatched/garbage replies, TFTP reply from a new port,
  silence with resend, ICMP closed, IPv6, worker detail).
- Unit suite 6,206 passed (4 sandbox-only failures); PostgreSQL tier 107
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-13 — ADP-08 HTTP content and JSON checks

- Why: an HTTP status code only says the web server answered. Health
  endpoints report the real state in the body ("status": "degraded",
  queue depth, a failed dependency), and that was not checked.
- New `http_content_adapter.py`, `http-check=NAME` per device (at most 8),
  defined in an OS-admin profile `/etc/netconfig/http.d/NAME.json`
  (`NETCONFIG_HTTP_CHECK_DIR` override; root-owned, not readable by others,
  no symlinks; RPM creates the directory):
  - path, scheme, port, verify_tls; optional auth as bearer token, basic
    user/password, or one named header (Host and framing headers refused).
  - expect_status (default any 2xx), contains / not_contains text, up to 8
    JSON assertions (eq, ne, lt, le, gt, ge, exists, contains) on dot paths
    with list indexes, and up to 2 numeric values extracted as channels.
    `true` never equals `1`; text never compares as a number.
- Safety: the request always goes to the device address (the profile holds
  a path, not a host), GET only, redirects never followed, body capped at
  1 MiB. The token is only in the request header; results, details, alerts
  and logs never contain it or any response content.
- Statuses: match (up), mismatch (down, with which check failed:
  status / required text #n / forbidden text #n / JSON assertion #n / not
  JSON), unreachable (down), unknown (profile unavailable, TLS certificate
  not verified, body too large). Alerts and channel messages use those
  sentences, not the encoded detail.
- Wired like the other adapters (scheduler, worker, validation, channels
  `application.http_content` with response time, status code and two
  extracted values, alerts/recovery, manual runs, pauses, reports, editor
  group, SQLite and PostgreSQL). Form/session login flows are not
  implemented; ADP-08 stays partial.
- Tests: `tests/test_adp08_http_content.py` (13, local HTTP/HTTPS server:
  assertions and extraction, auth header, mismatch per check, redirect not
  followed, TLS verified/unverified, body cap, profile rules, validation,
  comparison semantics, channels/alert/manual run); http_content added to
  the native PostgreSQL adapter contract test.
- Unit suite 6,196 passed (4 sandbox-only failures); PostgreSQL tier 107
  passed (2 need CI SSH/SNMP services). Five PARITY-04 SLA tests failed once
  when the run crossed 16:00:00 UTC (their windows are clock-aligned) and
  passed on rerun; unrelated to this change. Release metadata regenerated.

## PATCH-20261225-12 — INV-05 IP conflicts from ARP history

- Why: a duplicate IP (two hosts on one address) causes intermittent outages
  that are hard to trace, and NetConfig said "Actual network conflict:
  Unknown". The ARP data was there but only as the latest poll.
- `db.set_arp` (central and Site paths) now records ARP history before
  replacing the current table: `ip_mac_history` (MAC, interface, first/last
  seen, poll count per device+IP) and `ip_mac_changes` (every MAC change for
  an IP). Kept 7 days; same-timestamp rewrites count once. Both tables
  follow device rename and delete; `ip_mac_changes` is a PostgreSQL serial
  table.
- New `ip_conflicts.py` classifies each IP whose MAC changed in the last
  24 hours on one device:
  - Conflict: returned to a MAC it already had at least twice, and at
    least two MACs were each seen in two or more polls.
  - Suspected: one return so far.
  - Changed MAC: one-way change (new NIC, DHCP lease, moved host).
  - First-hop redundancy: a VRRP/HSRP/GLBP virtual MAC is involved; never a
    conflict.
  The same IP on different routers is not compared (separate VRFs).
- Alerts: inside the SNMP save transaction, a new conflict opens one MAJOR
  `IP_CONFLICT` alert per device+IP naming the MACs; it resolves after 4
  hours without a MAC change.
- Web: `/ip-conflicts` (Inventory menu, linked from Endpoints) with result,
  router/interface name, each MAC's polls and first/last seen, the MAC's
  switch-port candidate from endpoint evidence, and the change timeline.
  The IPAM address review shows the observed result (Unknown when the
  address was never seen in ARP); it is not part of the saved review basis.
- Tests: `tests/test_inv05_ip_conflicts.py` (10) and a native PostgreSQL
  test (durable SNMP cycle, alert, rename, delete).
- Unit suite 6,182 passed (4 sandbox-only failures); PostgreSQL tier 106
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-11 — FLW-07 NetFlow receiver health

- Why: when traffic totals looked low, nothing told the operator whether
  exports never arrived, arrived but the OS dropped them, arrived but could
  not be decoded, or were received but not saved. The Traffic page said
  those counts were "Unknown here".
- Parser (`netflow.py`) now keeps per-exporter accounting since the
  collector started:
  - Not received: v5 flow-sequence gaps (missing flows, per engine) and v9
    packet-sequence gaps (missing export packets, per source ID). A late
    packet corrects the gap it caused. Jumps over 2^20 are counter resets,
    not loss.
  - Exporter restart: sysUpTime going backwards (not the 49.7-day wrap)
    restarts the sequence without claiming loss and clears that source's v9
    templates, options and sampling, because template IDs are not stable
    across a reboot.
  - Not decoded: data sets with no current template (count and bytes);
    templates not refreshed for 2 hours expire; malformed/truncated packets
    and unsupported versions are counted.
- Fixed: a v9 packet with three or more data sets stopped decoding after
  the second (cumulative counter bug), silently losing records.
- Collector: Linux `SO_RXQ_OVFL` reports datagrams the kernel discarded
  because the socket buffer was full ("Unknown" where unsupported). Parse
  exceptions count as malformed. `status()["receiver"]` carries totals and
  per-exporter counters.
- History writer: "not admitted" is now split into invalid records and save
  queue full (total kept). During a database outage records wait in the
  queue, so a long outage shows as queue full alongside the write error.
- Traffic page: a "NetFlow receiver health" section (open when anything was
  lost) with the counters for all exporters or the selected one, and a
  list of exporters with loss. IPFIX keeps its own existing counters.
- Tests: `tests/test_flw07_receiver_health.py` (13: v5/v9 gaps, late packet,
  restart, uptime wrap, reset, template expiry, multi-data-set decode,
  malformed, parse exceptions, real socket-buffer drops, live receive loop,
  history split, page text); presentation test updated.
- Unit suite 6,172 passed (4 sandbox-only failures); PostgreSQL tier 105
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-10 — ADP-09 TLS chain diagnosis and verified revocation

- Why: a certificate the CA has revoked (key leaked, mis-issued) still passed
  the HTTPS check, because nothing asked the CA. And every trust failure read
  the same "trusted path failed", so operators could not tell a server
  missing its intermediate from a private CA the monitor doesn't trust.
- New `tls_revocation.py`. On a handshake already verified against the
  system trust store, central HTTPS checks ask the leaf's OCSP responder, then
  its CRL. Addresses and issuer come from the verified chain only (plain
  http, at most 2 each). `openssl` (already a package requirement) verifies
  every answer with the verified issuer as the only anchor: OCSP signed by the
  issuer or a delegated responder with OCSPSigning; CRL signed by the issuer.
  Stale, unsigned, wrongly signed or unreadable answers are `unknown`, never
  good and never revoked. CRL capped at 10 MB; the whole step has a 6 s
  budget inside the worker deadline.
- Revoked = certificate invalid (`TLS_CERT_REVOKED`), so the TLS channel goes
  down and the existing alert opens. Good / unknown / not checked keep the
  certificate valid and show a fixed-text note on the TLS row and in Test
  connection (e.g. "Revocation: good (OCSP).").
- Results cached per certificate under `$NETCONFIG_HOME/cache/tls-revocation`
  (0600): good until the responder's next update, max 12 h; CRL good 6 h;
  revoked 12 h; failures 15 min. Tampered entries with impossible expiry are
  ignored. `NETCONFIG_TLS_REVOCATION=off` in /etc/default/netconfig stops
  lookups for networks that cannot reach public CAs.
- Trust failures now split using the chain the server sent:
  `TLS_CHAIN_INCOMPLETE` (only the leaf sent, issuer unknown),
  `TLS_UNTRUSTED_ROOT` (chain does not reach a trusted CA),
  `TLS_SELF_SIGNED`. `TLS_TRUST_PATH_FAILED` remains when no chain is seen.
- Site collector jobs do not do revocation lookups (central only). Mail,
  LDAPS and TCP TLS checks are unchanged. ADP-09 stays partial.
- Tests: `tests/test_adp09_tls_revocation.py` (22, real local PKI, TLS server,
  OCSP responder and CRL endpoint: good/revoked, rogue signer, delegated
  responder with and without OCSPSigning, stale answer, CRL fallback, forged
  CRL, oversized CRL, cache and tampering, disabled, hung responder budget,
  missing intermediate / untrusted root / self-signed, channel and alert);
  D06 expectations updated for codes 18/19.
- Unit suite 6,159 passed (4 sandbox-only failures); PostgreSQL tier 105
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-09 — ADP-17 RADIUS health by Status-Server (RFC 5997)

- New `radius_adapter.py`, referenced per device with `radius-check=NAME`
  (at most 4). The shared secret lives in an OS-admin profile
  `/etc/netconfig/radius.d/NAME.json` (`NETCONFIG_RADIUS_DIR` override):
  secret, port, type auth|acct. Directory and file root-owned and not
  group/other writable, file not readable by others, no symlinks. The probe
  goes to the device address only. No user name or password is ever sent.
- Sends Status-Server with NAS-Identifier and the Message-Authenticator RFC
  5997 requires (3 tries, 1.5 s each). A reply counts only after its Response
  Authenticator, and Message-Authenticator when present, match the secret;
  spoofed or wrong-secret replies are ignored (then `unknown`,
  REPLY_NOT_AUTHENTIC, never healthy). Access-Accept (auth) or
  Accounting-Response (acct) = up; another authenticated code =
  unexpected_reply (down); silence or ICMP unreachable = unreachable (down).
- Requires Status-Server on the server (FreeRADIUS `status_server = yes`;
  Windows NPS does not support it).
- Wired like the other adapters (scheduler, worker, validation, Channel
  bundle `application.radius_service`, alerts/recovery, manual runs, pauses,
  reports, editor, SQLite and PostgreSQL). RPM creates root-owned
  `/etc/netconfig/radius.d` (0755).
- ADP-17 stays partial: LDAP/LDAPS and RADIUS done, DHCP still open.
- Tests: `tests/test_adp17_radius_checks.py` (8, fake RADIUS server with
  server-side cryptography: request format, auth/acct, spoofed reply ignored,
  wrong secret never healthy, reject, silence, nothing listening, profile
  rules, worker-process manual run and alerts); radius added to the native
  PostgreSQL adapter contract test.
- Unit suite 6,140 passed (4 sandbox-only failures); PostgreSQL tier 105
  passed (2 need CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-08 — ADP-22 read-only Kubernetes cluster health

- New `k8s_adapter.py`, referenced per device with `k8s-check=NAME` (at
  most 4). Access is configured by the OS administrator in a profile
  `/etc/netconfig/kubernetes.d/NAME.json` (`NETCONFIG_K8S_DIR` override):
  server (https only), bearer token, optional CA file and namespace. Directory
  and file root-owned and not group/other writable; the file must not be
  readable by others; symlinks refused; the server host must equal the device
  address. Strict device validation reports why a profile cannot be used.
- GET only, through a dedicated opener with no proxy and no redirects (a
  redirect could carry the token elsewhere). Reads nodes, Deployments and
  pods not Running/Succeeded (limit 500 each, 8 MB per response, 5 s each).
  Only counts are kept, so a large cluster cannot create unbounded sensors:
  nodes Ready/total, Deployments below desired replicas, problem pods, API
  response time, truncation flag.
- Verdict: nodes not all Ready or any unavailable Deployment = abnormal
  (down); problem pods only = degraded (up, WARNING); 401/403 = unknown
  (AUTH_FAILED); API unreachable = down. The saved verdict is re-checked
  against its counts before saving.
- Wired like the other adapters (scheduler, worker, validation, Channel
  bundle `container.kubernetes_cluster`, alerts/recovery, manual runs,
  pauses, reports, editor, SQLite and PostgreSQL). RPM creates root-owned
  `/etc/netconfig/kubernetes.d` (0755).
- Not done: per-workload drill-down, other container runtimes (Docker /
  Podman), metrics-server resource usage.
- Capability register: ADP-22 planned -> partial (19/134/5/2).
- Tests: `tests/test_adp22_k8s_checks.py` (9, fake HTTPS API: verdicts,
  GET-only with bearer, namespace scope, truncation, auth failure, redirect
  and proxy refusal, profile rules, worker-process manual run and alerts);
  k8s added to the native PostgreSQL adapter contract test. Unit suite 6,130
  passed plus the metadata check after regeneration (4 sandbox-only
  failures); PostgreSQL tier 104 passed (2 need CI SSH/SNMP services).
  Release metadata regenerated.

## PATCH-20261225-07 — ADP-24 controlled custom program sensors

- New `script_adapter.py`, referenced per device with `script-check=NAME`
  (at most 4). Registration is a file-system act by the OS administrator:
  a program counts only when it is a regular file (not a symlink) directly
  in the sensor directory (`/etc/netconfig/sensors.d`, overridable with
  `NETCONFIG_SENSOR_DIR`), and both are root-owned and not group/other
  writable. The web console can only reference a registered name; strict
  device validation reports an unregistered or unsafe program.
- Each run: no shell, minimal environment (PATH=/usr/bin:/bin, LANG=C),
  device address as the only argument, cwd "/", stdin closed, own process
  group; 10 s wall time (whole group killed), RLIMIT CPU 10 s, address space
  256 MiB, 64 files, no file writes, no core; output capped at 64 KiB. Output
  must be one JSON object {status: ok|warning|critical, value, message};
  anything else is `invalid_output` (never healthy). No credentials passed.
  Central only (never a Site assignment).
- Wired like the other adapters (scheduler, worker process, validation,
  Channel bundle `application.custom_program` with verdict, reported status
  incl. WARNING, and value; alerts/recovery, manual runs, pauses, reports,
  editor, SQLite and PostgreSQL).
- RPM: creates root-owned `/etc/netconfig/sensors.d` (0755).
- Capability register: ADP-24 planned -> partial (19/133/6/2).
- Tests: `tests/test_adp24_script_sensors.py` (16, real shell programs:
  verdicts, invalid outputs, time/output/write limits, minimal environment,
  every registration rule, worker-process manual run and alerts); script
  added to the native PostgreSQL adapter contract test. Unit suite 6,121
  passed (4 sandbox-only failures); PostgreSQL tier 103 passed (2 need CI
  SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-06 — ADP-17 directory checks: LDAP / LDAPS (RADIUS and DHCP still open)

- New `ldap_adapter.py`, opted in per device with `ldap-check=ldap:PORT` or
  `ldap-check=ldaps:PORT` (each once, at most 4). Sends one anonymous
  base-object search of the root DSE (RFC 4512) built with a small BER
  encoder, reads SearchResultEntry/SearchResultDone, then Unbind. No bind,
  no credentials, no writes. Records the LDAP result code, supported LDAP
  versions, number of naming contexts, whether StartTLS
  (1.3.6.1.4.1.1466.20037) is offered, and on LDAPS whether the certificate
  is valid for the device host (untrusted = warning, checked on a second
  unverified connection). Any valid LDAP answer, including a refused root
  DSE, means the directory service is up; non-LDAP replies and no
  connection are down. Bounded replies (64 KB), 5 s timeout, central only.
- Wired like the other adapters (scheduler, worker, validation, Channel
  bundle `application.ldap_service`, alerts/recovery, manual runs, pauses,
  reports, editor, SQLite and PostgreSQL) using the shared adapter list.
- Capability register: ADP-17 planned -> partial (19/132/7/2); RADIUS
  (needs a shared secret) and DHCP (needs privileged ports) remain.
- Tests: `tests/test_adp17_ldap_checks.py` (9, fake directory servers incl.
  split replies, refused root DSE, LDAPS with untrusted and trusted test CAs,
  worker-process manual run); ldap added to the native PostgreSQL adapter
  contract test. Unit suite 6,104 passed (4 sandbox-only failures);
  PostgreSQL tier 102 passed (2 need CI SSH/SNMP services). Release metadata
  regenerated.

## PATCH-20261225-05 — NET-07 measured hop-by-hop path with history

- New `path_probe.py`: runs the platform `tracepath -n` (iputils, already a
  package requirement; unprivileged UDP probes, no shell or raw socket) to the
  device address, at most 30 hops, 60 s and 64 KB of output. Parses hops,
  ECMP addresses (up to 4 per hop), best RTT and whether the target was
  reached; a timeout keeps the hops seen so far.
- Device page, Monitoring tab: "Measured path from this controller" with a
  "Trace path now" button (operator and above, CSRF, audited). Runs in the
  background (page refreshes while running); one trace per device per
  minute; at most two at once on the server; a failure never leaves a row
  running, and restart leftovers show as interrupted.
- History table `path_traces` (SQLite and PostgreSQL; last 50 per device,
  7 days; removed with the device, moved on rename). Hops are named when
  they are a managed device address or an observed interface address; a
  change against the previous trace is flagged per hop.
- Labelled as a measurement from the controller only, separate from the saved
  route simulation, which it never changes.
- Not done: scheduled traces, traces from Site collectors, ICMP/TCP probe
  modes, alerts on path change.
- Capability register: NET-07 planned -> partial (19/131/8/2).
- Tests: `tests/test_net07_path_probe.py` (7, incl. a real tracepath to
  localhost when installed) and one native PostgreSQL test. The panel steps
  aside on minimal page-rendering stand-ins (legacy self-test). Unit suite
  6,095 passed (4 sandbox-only failures); PostgreSQL tier 101 passed (2 need
  CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-04 — ADP-18 mail service checks (SMTP / submission / IMAP / POP3)

- Refactor first: the seven hard-coded copies of the adapter kind list in
  `monitor.py`, `monitor_worker.py`, `monitor_persistence.py` and
  `service_channels.py` now use one `adapter_kinds.ADAPTER_KINDS`
  (behaviour-neutral; adapter tests unchanged).
- New `mail_adapter.py`, opted in per device with `mail-check=PROTOCOL:PORT`
  (smtp, submission, smtps, imap, imaps, pop3, pop3s; each once, at most 8).
  Checks the protocol, not just the port: SMTP 220, IMAP `* OK`/`* PREAUTH`,
  POP3 `+OK`; plain sessions query capabilities (EHLO / CAPABILITY / CAPA)
  to record whether STARTTLS is offered; implicit-TLS ports verify the
  certificate for the device host (an untrusted certificate is reported as
  `tls_unverified`, a warning, after checking the protocol on a second
  unverified connection). Statuses: ok, tls_unverified (up); rejected,
  invalid_response, unreachable (down); unknown. No login, no credentials,
  and no message is ever sent (no test-send feature exists); sessions end
  with QUIT/LOGOUT. Bounded replies, 5 s timeout, central only.
- Wired like the other adapters: scheduler jobs, worker process, strict
  validation before save, Channel bundle `application.mail_service`
  (availability, latency, STARTTLS offered, certificate valid), alerts and
  recovery, manual "Run checks", Stop-check cadence, notification pauses,
  availability reports, editor group, SQLite and PostgreSQL.
- Capability register: ADP-18 planned -> partial (19/130/9/2).
- Tests: `tests/test_adp18_mail_checks.py` (17, local fake servers incl.
  TLS with untrusted and trusted test CAs, and a worker-process manual run);
  mail added to the native PostgreSQL adapter contract test. Unit suite
  6,088 passed (4 sandbox-only failures); PostgreSQL tier 100 passed (2 need
  CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-03 — NOC-08 compare interface traffic across devices

- New Monitor → Compare page (`/compare`, any signed-in role, read-only GET):
  up to six device interfaces (incoming or outgoing) on one time axis
  (UTC+8) for 1h / 6h / 24h / 7d windows (60 s / 5 min / 10 min / 1 h
  intervals).
- `series_compare.compare` averages every series into the same interval
  grid from the seven-day history database when configured, otherwise the
  local interface samples. An interval with no sample is a gap (the line
  breaks; isolated points are dots), never zero. Per series: min, average,
  max, latest and coverage (share of intervals with data); the page names
  the source and interval.
- Inline SVG chart, no external scripts.
- Not done: other metric types (ping latency, sensor channels), per-series
  colours chosen by the user, export.
- Capability register: NOC-08 planned -> partial (19/129/10/2).
- Tests: `tests/test_noc08_compare.py` (9). Unit suite 6,070 passed
  (4 sandbox-only failures). Release metadata regenerated.

## PATCH-20261225-02 — NET-10 BGP/OSPF neighbour session monitoring

- `snmp.poll_routing_neighbors`: walks the standard BGP4-MIB `bgpPeerTable`
  (state, admin status, remote AS, established time, transitions) and
  OSPF-MIB `ospfNbrTable` (router ID, state, events), IPv4 peers; unnumbered
  OSPF neighbours keyed `ifindex:N`; agents without these MIBs return none.
  Runs inside the existing network-table step for network devices; a failed
  walk keeps the saved view and never fails the other tables.
- New shared table `routing_neighbors` (SQLite and PostgreSQL), saved through
  the existing durable SNMP cycle as an optional part of the network-table
  payload (older staged payloads still validate), verified after writing,
  fenced against older polls, cleaned on device delete and moved on rename.
  A complete empty walk replaces the view.
- `routing_neighbors.record_transitions` runs in the same save transaction:
  a neighbour that was Established (BGP) or Full (OSPF) and leaves that
  state, or disappears (OSPF drops lost adjacencies from its table), records
  a MAJOR `ROUTING_NEIGHBOR` event that opens one alert; Established/Full
  again records a recovery that resolves it. Admin-stopped BGP peers and
  never-up neighbours (including the first poll) do not alert.
- Device page (SNMP tab): "Routing neighbors" table (protocol, neighbor,
  AS/router ID, state, up for, transitions, observed).
- Not covered: IPv6 BGP peers (BGP4V2/vendor MIBs), route-count changes,
  Site-collected devices, per-neighbour alert opt-out.
- Capability register: NET-10 planned -> partial (19/128/11/2).
- Tests: `tests/test_net10_routing_neighbors.py` (6, incl. two full polls)
  and one native PostgreSQL test (poll, save, alert, resolve). Unit suite
  6,061 passed (4 sandbox-only failures); PostgreSQL tier 99 passed (2 need
  CI SSH/SNMP services). Release metadata regenerated.

## PATCH-20261225-01 — Per-exporter NetFlow sampling rate for exporters that do not report it

- Settings → NetFlow gains "Sampling rate for exporters that do not report
  it": one `ADDRESS N` per line (`ADDRESS = N`, `ADDRESS 1:N` and `#`
  comments accepted), validated (IP address, N 2–16,777,216, no duplicates,
  at most 256) and saved as `netflow_sampling_overrides` {canonical IP: N}.
  Admin only, through the existing settings save; a rejected save keeps the
  typed text on screen.
- The collector reads the table on every packet, so a saved rate applies to
  new flows without a restart. It is used only when the exporter reports no
  rate (a reported rate always wins); such flows are scaled by N, marked
  `sampling_source` = `operator`, saved with that rate in history and labelled
  estimates on the traffic page. Malformed saved values are ignored. Saved
  history is not rewritten.
- Tests: 4 more in `tests/test_flw06_sampling_time.py` (parsing, precedence,
  v5 and v9, settings save/reject/admin-only). Unit suite 6,056 passed
  (4 sandbox-only failures). Release metadata regenerated.

## PATCH-20261224-01 — FLW-06 NetFlow sampling and exporter time

- Sampling: v5 header sampling interval, v9 sampler options (SAMPLING_INTERVAL
  34, or FLOW_SAMPLER_ID 48 + FLOW_SAMPLER_RANDOM_INTERVAL 50, kept per
  exporter and source ID) and per-record 34/48 are applied. `bytes`/`packets`
  are now estimated totals (observed x N); observed counters stay in
  `raw_bytes`/`raw_packets`, with `sampling` and `sampling_source`.
  Exporters that report no sampling are counted as unsampled.
- Exporter time: v5 record First/Last and v9 FIRST/LAST_SWITCHED (sysUptime,
  32-bit wrap safe) or flowStart/EndMilliseconds set the flow start and end.
  Trusted only when the end is within an hour before to five minutes after
  receipt and the exporter clock is set; otherwise receive time
  (`time_source`).
- Analysis spreads each flow's bytes over the intervals it ran and counts only
  the part inside the window, so a long flow exported at its active timeout no
  longer shows as one spike, and peak rates are real. Totals list the
  sampling intervals seen; the traffic page labels estimated totals and its
  footnote describes the new time and sampling semantics.
- Flow history (PostgreSQL) gains additive `start_ts` and `sampling` columns
  (added on the next schema check; older rows read as unsampled point flows).
- IPFIX (operator-attested unsampled profiles) unchanged. Not done: an
  operator override for exporters that sample without reporting it.
- Capability register: FLW-06 planned -> partial (19/127/12/2).
- Tests: `tests/test_flw06_sampling_time.py` (10), one native PostgreSQL
  history test (column upgrade and round trip); one v5 and one IPFIX
  pipeline assertion updated for the added fields. Queued (not yet written)
  history rows now have the same shape as saved rows. Unit suite 6,053 passed
  (4 sandbox-only failures); NetFlow-related set 669 passed after the last
  change; PostgreSQL tier 98 passed (2 need CI SSH/SNMP services). Release
  metadata regenerated.

## PATCH-20261223-06 — Mask saved configs in every web view for non-admins

- Security fix: `/raw`, `/diff` and the device page (stored config, "Changes
  in last backup", drift from baseline) showed saved configurations as stored
  to every signed-in role, so viewers could read passwords and keys of any
  device without per-device scrubbing. Now roles without `reveal_secrets`
  (everyone but admin) get the masked view: `config_search.viewable_text`
  (line-aligned, per-line `scrub` rules plus whole private-key blocks) and
  `viewable_diff` (masks each side, keeps +/- markers, so a changed secret
  still shows as a changed line without its value). Admins see the saved
  text unchanged. The device page says when secrets are masked.
- Redaction gap fixed in `scrub.py`: the `secret N` / `password N` rules were
  line-anchored and missed `username NAME secret 5 HASH` (and `privilege 15
  secret 9 ...`). They now match anywhere on the line. Devices with
  collection-time scrubbing will store one new masked version on their next
  changed collection.
- Not changed: the CLI (OS-level access) and drift digest email.
- Tests: `tests/test_raw_config_masking.py` (13). Unit suite 6,043 passed
  (4 sandbox-only failures). Release metadata regenerated.

## PATCH-20261223-05 — CFG-02 config archive full-text search

- New `config_search.py` + `/config-search` page (Compliance → Config search;
  also linked from the main Search results). Plain-text search (no regex)
  across saved configurations, filtered by device and saved-date range (UTC,
  inclusive), newest version per device by default or all retained versions.
- Redaction and permissions: results are always shown masked, line-aligned
  with the saved file (existing `scrub` rules per line plus whole private-key
  blocks). Roles without `reveal_secrets` match only against the masked text,
  so a search cannot confirm a secret value; admins match the saved text but
  still see masked lines. Any signed-in role may search (same as viewing
  configs today).
- Bounded: 200 result lines, 20 per file, 2,000 files, 4 MiB per file and
  64 MiB per search, with truncation and skipped files reported. Searching
  never creates archive directories. Read-only, no new storage or authority.
- Also fixed (missed in PATCH-20261223-03): the sidebar hid Local IPAM and
  duty planning on PostgreSQL.
- Capability register: CFG-02 planned → partial (19/126/13/2). Site SLA
  contracts on PostgreSQL deferred by the owner.
- Tests: `tests/test_cfg02_config_search.py` (14). Unit suite 6,030 passed
  (4 sandbox-only failures). Release metadata regenerated.

## PATCH-20261223-04 — Saved monitor-check catalog on PostgreSQL

- `monitor_checks` (Problem 6 saved-check catalog with stable configuration
  IDs) now exists on PostgreSQL. `PostgresDatabase` bootstraps it at open
  under the shared catalog contract (`local_storage.pg_initialize`, now with
  `shadow=('devices',)` so the code-derived contract can include the FK to
  `devices`, and an `on_create` backfill from existing devices for upgrades).
  A lost table with retained identity audit refuses instead of rebuilding.
- Inventory edits keep it in sync on PostgreSQL (same `_sync_config`, under
  the existing shared write fence): unchanged checks keep their IDs, renames
  cascade and are audited, deletes retire. Stored summary, the structured
  editor and its stale-editor guard work on PostgreSQL (`NOT_QUALIFIED`
  state and the SQLite-only editor gate removed).
- `migrate_sqlite_to_postgres` no longer refuses saved checks: the catalog is
  copied verbatim (IDs kept) after the devices and then proven to match every
  copied device; a damaged source catalog refuses before any target access.
  Channel batch history therefore migrates in practice too.
- Tests: 4 new native PostgreSQL 16 tests (inventory lifecycle and audit,
  cross-node stale-editor refusal, upgrade backfill and drift refusal, lost
  table with retained audit refused) and the migration test now carries the
  real catalog with identical IDs. Two Problem 6 unit tests rewritten to the
  new contract. Stale "SQLite only" texts corrected (IPAM feature text,
  drafts/vCenter docstrings, central-only adapter reason). Still SQLite-only:
  saved Site SLA contracts. SQL-recording test doubles extended for the
  catalog bootstrap/verification. Unit suite 6,016 passed (4 sandbox-only
  failures); PostgreSQL tier 97 passed (2 need CI SSH/SNMP services).
  Release metadata regenerated.

## PATCH-20261223-03 — Local administrative tools on PostgreSQL

- New `local_storage.py`: one storage contract for the local journals. SQLite
  keeps each tool's exact stored-DDL check. On PostgreSQL the contract is the
  catalog (columns, constraints, indexes, triggers, policies) the tool's own
  DDL produces: at bootstrap it is derived by creating that DDL as temporary
  tables in a rolled-back savepoint, compared with the live tables and its
  digest recorded in `storage_meta`; every later use compares the live catalog
  with that record. Drift, a missing table or a wrong marker fails closed.
- `PostgresDatabase` now bootstraps the journals at open (as SQLite already
  did) under a schema advisory lock; `PostgresConn.read_transaction()` gives a
  repeatable-read, read-only snapshot like the SQLite one. Writers take a
  per-tool `pg_advisory_xact_lock` so revision checks and capacity limits
  hold across nodes (drafts and associations share one lock).
- Converted to SQLite or PostgreSQL: Local IPAM (+ asset review save),
  duty planning, duty policy-draft review and its guarded Save, Channel batch
  history/restore and rollout recording, support lifecycle, policy drafts,
  resource associations, saved templates' grouped enrollment (and its
  discovery binding). Positional row access, `GLOB`, and `sqlite3.Error`
  catches replaced with portable forms.
- `migrate_sqlite_to_postgres` verifies every source journal before writing,
  then copies templates, drafts, associations, lifecycle, batches, duty
  planning and IPAM in insertion order with the core rows in one transaction.
  The startup and Settings refusals for local data are replaced by the same
  contract check: data now moves, a damaged journal still refuses the switch.
- Still refused: the saved monitor-check catalog (`monitor_checks`, separate
  SQLite-only subsystem), so Channel batches migrate only once that moves.
- Tests: 8 native PostgreSQL 16 tests (bootstrap, cross-node read, writer
  serialization, catalog drift, every journal used natively on two nodes,
  full SQLite migration with identical views and continued writes, damaged
  source refused, concurrent IPAM overlap). Old "requires SQLite" unit tests
  rewritten to the new contract (the "pending backend switch" fences are
  gone because the data now migrates); SQL-recording fake-driver tests skip
  the catalog bootstrap. Unit suite 6,016 passed (4 sandbox-only failures);
  PostgreSQL tier 93 passed (2 need CI SSH/SNMP services). Release metadata
  regenerated.

## PATCH-20261223-02 — Remove the old non-durable central SNMP save path

- `Manager._snmp_poll_admitted`: every `if local:` branch is now the only
  path; the per-category direct-write `else` branches (facts, topology,
  interfaces, network tables, discovery, projection and the failure
  fallback) are removed. An unsupported backend gets an explicit
  DEFERRED_AUTHORITY refusal instead of the old path.
- `_refresh_topology_identity` and `_poll_vendor_mibs.save_vendor` always use
  the bound raw-snapshot writer; their direct-write branches are removed.
  Neighbour discovery keeps its legacy fallback for non-Database callers.
- manager.py: 115 insertions, 208 deletions; unused imports removed.
- Verification: unit suite 6,018 passed (4 sandbox-only failures);
  PostgreSQL tier 85 passed (2 need CI SSH/SNMP services). Release metadata
  regenerated.

## PATCH-20261223-01 — SNMP evidence cycle stage 4: live PostgreSQL polling uses the durable cycle

- `Manager._durable_snmp()` (SQLite or PostgreSQL) now selects the durable
  central SNMP path in `_snmp_poll_admitted`, topology identity, vendor MIB
  save and neighbour discovery. A PostgreSQL poll collects all categories in
  memory and saves them with their projection in one atomic cycle; staging
  stays local-only (stage 3), so a crash forces a fresh poll.
- The old per-category direct-write branches remain in the code but are no
  longer reached on SQLite or PostgreSQL (dead-code cleanup candidate).
- Native PostgreSQL 16 tests through the real admission path: a poll saves
  facts and interfaces, projects once, leaves no pending marker and writes
  durable receipts; a raw-write or projection failure rolls back facts,
  interfaces and receipts with PERSISTENCE_FAILED. All fail on the previous
  code (the old path left partial writes).
- SNMP evidence cycle on PostgreSQL complete: stages 1-4.
- PostgreSQL tier 85 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-17 — SNMP evidence cycle stage 3: crash recovery on PostgreSQL is fresh acquisition

- Design kept: staged raw SNMP acquisitions (`monitor_snmp_staged`) are local
  acquisition custody and deliberately absent from the shared schema and
  migration (test_shared_schema_has_receipt_overflow_but_not_local_recovery_payload).
  An attempt to move the table into the shared schema for cross-node replay
  was reverted because it broke that contract.
- `snmp_recovery.stage` returns False and `apply` returns None on PostgreSQL:
  polls use the direct atomic cycle, and after a crash the stage-2 pending
  marker shows the cycle as pending until the next (fresh) poll commits. No
  raw acquisition is ever replayed across nodes; worst case one poll interval.
- Native PostgreSQL 16 tests: staging stores nothing and the staged table is
  not in the shared schema; node A dies mid-cycle, node B's fresh poll
  commits, clears the marker and its fresh facts win. The local-only test
  fails on the previous code.
- Owner option, not taken: cross-node replay of staged payloads would require
  changing the local-custody contract.
- Next: stage 4 (switch PostgreSQL SNMP polling to the durable cycle).
- PostgreSQL tier 82 passed (2 need CI SSH/SNMP services). Contract and SNMP
  recovery unit tests 46 passed. Release metadata regenerated.

## PATCH-20261222-16 — SNMP evidence cycle stage 2: in-progress markers verified on PostgreSQL

- Verification only; no product code changed (stage 1 opened the code).
  New native tests with two nodes on one PostgreSQL schema:
  1. A bundle write failure leaves no facts, receipts or pending marker; an
     exact replay is a no-op; a mixed partial replay is refused.
  2. Node A saves a cycle and its marker, then stops before projection. Node
     B sees PERSISTENCE_PENDING (no cycle id exposed); a failing projection
     rolls back and keeps the marker; a wrong cycle id is refused; replaying
     the same samples cannot stand in for the missing projection ("fresh
     acquisition"); a correct completion clears the marker; a second
     completion of the same cycle is refused.
  3. A credential change between save and completion refuses completion and
     keeps the marker.
  All fail on the pre-stage-1 code.
- Next: stage 3 (crash recovery on the cluster-wide device claim), stage 4
  (switch PostgreSQL polling over).
- PostgreSQL tier 80 passed (2 need CI SSH/SNMP services). Unit suite not
  rerun (tests only). Release metadata regenerated.

## PATCH-20261222-15 — SNMP evidence cycle stage 1: atomic full-cycle save on PostgreSQL

- `monitor_persistence.CENTRAL_SNMP_BACKENDS` = {sqlite, postgres} replaces six
  SQLite-only gates: raw-sample preparation, bundle save, cycle completion,
  full-cycle save, pending-cycle presentation and the central network
  watermark filter. On PostgreSQL the outer save holds the shared write fence
  (advisory lock) and inner saves nest as savepoints.
- Not yet switched on: live SNMP polling on PostgreSQL still uses the older
  non-durable path (`manager._snmp_poll_admitted` local branches) until
  stage 4. Rows without the new watermarks keep legacy behaviour.
- Native PostgreSQL 16 tests: full cycle commits and projects once, clears the
  pending marker; exact replays are no-ops; a never-saved older cycle is
  refused; a projection failure rolls the whole cycle back (no facts, receipts
  or pending marker) and a fresh attempt commits; a cycle with interface data
  (real poll order) saves counter state. All fail on the previous code.
- Next stages: 2 pending markers / crash forces fresh poll; 3 crash recovery
  on the cluster-wide device claim; 4 switch PostgreSQL polling over.
- PostgreSQL tier 77 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-14 — Manual "Ping now" on PostgreSQL

- `MonitorSchedule.save_manual(job, rows, claim_key)` saves a manual run under
  its own device claim instead of poller leadership; on PostgreSQL the claim
  (cluster-wide device lock plus node authority) is re-checked inside the
  owning transaction before and after writing. `PingMonitor.run_now` uses it,
  and its PostgreSQL refusal is removed. SQLite behaviour is unchanged.
- Native PostgreSQL 16 tests: "Ping now" saves an Up result with one history
  sample and releases its claim; while another node holds the device claim,
  "Ping now" is refused before any worker starts. Both fail on the previous
  code. The unit test asserting the old refusal now asserts its absence.
- Not done: the central SNMP evidence cycle (durable raw SNMP samples,
  pending markers, crash recovery) remains SQLite-only; it spans ~40 branch
  points in manager.py, monitor_persistence.py and snmp_recovery.py and its
  recovery relies on process-local claims. Needs a staged plan.
- PostgreSQL tier 74 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-13 — Site/SNMP notification pauses and observed policy time on PostgreSQL

- Notification-only pauses bind central SNMP vendor/interface sensors and
  Site ping/service/SNMP sensors on PostgreSQL (`notification_pauses._binding`).
- Observed policy time (`availability_policy_time.capture`) runs on PostgreSQL
  in the leader's scheduler (holds are only created after a cluster-wide
  drain, so the leader's claims suffice).
- Real PostgreSQL bugs fixed:
  * `inventory.set_interfaces` issued SAVEPOINT with no transaction open;
    central interface collection failed on PostgreSQL. It now opens a
    transaction first on PostgreSQL (unchanged inside one, and on SQLite).
  * Two-argument MIN() (SQLite-only) in observed policy time SNMP queries
    and in the projection-gap overflow upsert replaced by portable CASE
    expressions; the upsert is now `monitor_persistence.GAP_OVERFLOW_UPSERT`.
- Native PostgreSQL 16 tests: central vendor+interface pause and resume;
  Site sensor pause ended by re-pairing; held time recorded by the leader's
  scheduler (raw baseline untouched, adjusted shows 10 s); overflow upsert
  keeps earliest/latest times. All fail on the previous code.
- Still SQLite-only (not covered by this round): central SNMP evidence cycle,
  manual "Ping now", local duty planning and duty-policy drafts, Channel batch
  recovery, local support-lifecycle records, grouped template enrollment, and
  Local IPAM.
- PostgreSQL tier 72 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-12 — Site Stop-check on PostgreSQL

- `site_stop_checks` uses `stop_checks.central()` (SQLite or PostgreSQL) for
  preview, hold, resume, challenge issue, receipt, history, sample continuity
  and the current-state gate; the Sites web page offers the controls on both.
  The pairing check is the same `pair_current` the collector's own
  authentication already uses, so no new cross-node assumption is added.
- PostgreSQL fix in the module: three `COUNT(*)` reads used `fetchone()[0]`,
  which fails with PostgreSQL's named rows; they now read a named column.
- On PostgreSQL the Site roster checkpoint (required for a hold) is only
  written once the existing SITE-04 database fence is installed
  (`NETCONFIG_SITE04_DB_FENCE=1`), as for other Site PostgreSQL features.
- Native PostgreSQL 16 test: review, hold, no work dispatched, wrong challenge
  refused, receipt reports drain (gate Paused), rotating challenge, resume
  re-admits work, post-hold gate Unknown until a fresh sample, old receipts
  refused. Fails on the previous code. One unit test now patches `central`.
- PostgreSQL tier 68 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-11 — Central Stop-check on PostgreSQL with a cluster-wide drain

- `stop_checks.central()` (SQLite or PostgreSQL) replaces `local()` inside
  central Stop-check: preview, device and scoped holds, resume, history,
  continuity markers, recovery boundary, presentation and scheduler
  filtering. `local()` (SQLite-only) is unchanged for Site Stop-check, Site
  policy history and observed policy time.
- Drain on PostgreSQL: `pause`/`scoped_pause` take each device's cluster-wide
  monitor claim (`acquire_monitor_device`, held by every running central
  check on any node) while writing the hold; if it cannot be taken the hold
  is refused as not drained. A check admitted later re-reads holds after
  taking the claim, so it sees the hold.
- SNMP polling and neighbour discovery on PostgreSQL now go through the same
  admission (`claim_check`) instead of the old unadmitted path, so a held
  device is not polled; SNMP status presentation honours holds.
- Native PostgreSQL 16 tests: a check running on node A refuses node B's
  hold, then B's hold blocks A, resume re-admits; scheduler skips the held
  device; SNMP poll of a held device is refused; scoped sensor hold pauses
  and resumes the Channel. All fail on the previous code.
- PostgreSQL tier 67 passed (2 need CI SSH/SNMP services). Unit suite 6,017
  passed: 4 sandbox-only failures plus one parallel-shard lock contention
  (test_actual_http_and_restored_pairing_refused, passes 3/3 alone).
  Release metadata regenerated.

## PATCH-20261222-10 — HTTPS channel and email action links on PostgreSQL

- `notification_https.enabled_here` accepts SQLite and PostgreSQL, which turns
  on the HTTPS companion and independent routes and email action links on
  PostgreSQL. Email-action revoke, HTTPS reconciliation records, the
  delivery-loop independent-route checks and the notification-policy web page
  (editor, summary, HTTPS history) now also accept PostgreSQL. The HTTPS worker
  and staging lock their row (`FOR UPDATE`) on PostgreSQL.
- Real PostgreSQL bug fixed in `PostgresConn.execute`: with parameters, a
  literal '%' (e.g. LIKE 'vendor.%') was read by the driver as a placeholder
  and the query failed. Literal '%' is now escaped before qmark conversion.
  This broke notification-only pause previews on PostgreSQL.
- Notification-only pauses now bind DNS/NTP/SQL/vCenter/Hyper-V/Azure/Cloud
  sensors on PostgreSQL (same shared adapter rule). Site/SNMP/vendor pause
  bindings stay SQLite-only.
- Native PostgreSQL 16 tests: companion HTTPS sent once to two endpoints;
  HTTPS unknown never replayed; independent HTTPS route with no SMTP at all;
  email action acknowledge works once then refused, revoke works; pause link
  creates an exact 5-minute sensor pause; literal '%' with parameters. All
  fail on the previous code.
- PostgreSQL tier 63 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-09 — Per-recipient receipts on PostgreSQL

- Recipient receipts (claim, completion, terminal recovery, suppression) and
  operator reconciliation record/display now work on PostgreSQL as well as
  SQLite; `claim` and `complete` lock the delivery row (`FOR UPDATE`) on
  PostgreSQL. The earlier PostgreSQL hold on receipt-enabled policies is
  removed. HTTPS staging and email action links remain no-ops off SQLite;
  HTTPS reconciliation stays SQLite-only.
- Native PostgreSQL 16 tests (ported from the SQLite receipt suite): only the
  temporarily refused recipient is retried (accepted one never resent, full
  attempt journal, no retention block); an uncertain envelope is terminal; a
  route change never retargets a retry; a crash after the claim is never
  replayed. All four fail on the previous code.
- PostgreSQL tier 57 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-08 — Safe alert email retries on PostgreSQL

- `mailer.send_mail_outcome()` classifies a whole-envelope send by whether
  the message handover had started: NOT_SENT (failure before handover,
  sender or all recipients refused, explicit 4xx message rejection) is safe
  to retry; REJECTED (explicit 5xx) is final; UNKNOWN (failure during
  handover) and PARTIAL are never retried. `send_mail` is unchanged.
- PostgreSQL delivery uses it. `complete_legacy` records RETRY with the same
  backoff settings as SQLite for NOT_SENT while attempts remain, else FAILED;
  `claim_legacy` re-admits only a RETRY row whose last attempt is marked
  not submitted. Crash mid-send still leaves FAILED/admitted, never resent.
- Every PostgreSQL alert attempt (with or without a policy) records its route
  intent with the real attempt number, so revision cleanup stays unblocked.
- Tests: 13 classification unit cases; native PostgreSQL 16: not-submitted
  failure retried after backoff then sent (intents for attempts 1 and 2, no
  retention block), unknown outcome never retried, retries stop at the limit.
  Native tests that fake SMTP use tests/integration/pg_mail.py.
- PostgreSQL tier 53 passed (2 need CI SSH/SNMP services). Unit suite 6,018
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-07 — Queued alert email waits for the new leader's observation

- Fixes the PATCH-20261222-06 finding. On PostgreSQL, when the only reason a
  queued alert email fails the "result current" check is that the latest
  central result was saved by another node (leadership moved, no primary
  published), delivery now defers 60 s instead of suppressing permanently.
  Once this node observes the device itself the email is sent.
- Bounded: only for an enabled, non-Site device whose check is still
  configured, never for ping or Site results, and only within
  `FOREIGN_SOURCE_WAIT_SECONDS` (3600 s) of queuing; afterwards it is
  suppressed as before. SQLite (single node) is unchanged.
- Native PostgreSQL 16 tests: node B defers node A's queued email, then sends
  after its own observation; the wait expires to SUPPRESSED after the bound.
  Both fail on the previous code. Unit test: never applies on SQLite.
- PostgreSQL tier 50 passed (2 need CI SSH/SNMP services). Unit suite 6,005
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-06 — Cross-node work authority verified on native PostgreSQL

- Verification only; no product code changed. New
  tests/integration/test_cross_node_authority_postgres_live.py runs two
  managers (separate home, Vault and DB session) on one PostgreSQL schema:
  1. The published primary (`optional_ha_owner`) owns the notification sender;
     the other node cannot lead it; a second live session with the primary's
     node id is refused; the primary sends the alert email exactly once.
  2. Scheduler failover: after the leader's database session is terminated
     the other node takes leadership; the old leader's in-flight result is
     refused (no row written); the new leader re-runs and saves the check.
  3. A manual cloud intent queued under node A's Vault is cancelled on node B
     (different credential revision, same material) and never dispatched.
- Finding, not changed (owner decision): results are stamped with the writing
  node id and other nodes treat them as not current. With no primary
  published yet (fresh install before a settings save), any node can lead;
  after leadership moves, alert email queued under the old node's results is
  SUPPRESSED (terminal) by the new node rather than deferred until it
  re-observes. Proposed follow-up: defer instead of suppress when the only
  reason is another node's source, or publish the primary at startup.
- PostgreSQL tier 48 passed (2 need CI SSH/SNMP services). 5/5 repeated runs
  of the cross-node tests passed. Release metadata regenerated.

## PATCH-20261222-05 — Policy-routed alert email on PostgreSQL

- On PostgreSQL a configured notification policy is no longer treated as
  invalid: on-call/holiday/rotation routing, down and recovery delays,
  reminders and escalations apply (follow-up queuing re-enabled).
- Delivery keeps the PostgreSQL one-shot admission (committed before SMTP,
  never automatically resent). `claim_legacy` now takes the routing context:
  inside its transaction it re-reads the policy and refuses unless the exact
  revision used for routing is still current, then writes the route-intent
  audit (attempt 1, revision pin) in the same transaction. This also keeps
  revision cleanup unblocked for PostgreSQL alert history.
- Still SQLite-only (held on PostgreSQL, never a whole-batch fallback):
  per-recipient receipts, the independent HTTPS channel, email action links.
  PostgreSQL alert email is still one attempt (no SMTP retry/backoff).
- Native PostgreSQL 16 tests: on-call email, 60 s reminder, 120 s escalation,
  acknowledgement stops email, one route intent per sent row and no
  retention block; a policy change after routing prevents the send (shown
  to fail without the revision check).
- PostgreSQL tier 45 passed (2 need CI SSH/SNMP services). Unit suite 6,004
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-04 — Notification policy compare-and-save on PostgreSQL

- Web notification policy read/review/save now work on PostgreSQL (other
  backends still refused). The save stays a reviewed compare-and-save inside
  the shared write fence (PostgreSQL advisory lock).
- Revision cleanup now runs on PostgreSQL too (it previously stopped saving
  after 128 revisions). The retention check's SQLite json_* query is replaced
  by a paged, backend-neutral Python check; invalid JSON, duplicate keys,
  non-finite or non-integer attempts count as "no reference" and can only
  block cleanup, never allow it. Existing SQLite retention tests unchanged.
- Boundary kept: policy-routed alert delivery (on-call routes, reminders,
  escalation, receipts) and follow-up queuing remain SQLite-only; the
  PostgreSQL delivery worker still holds alert email under a policy.
- Native PostgreSQL 16 tests: save then same-review refusal and read-back;
  two processes saving the same review -> exactly one revision (3/3 runs);
  131 saves -> pruned to <=128 with a prune audit; policy-routed delivery on
  PostgreSQL sends nothing. New tests fail on the previous code.
- PostgreSQL tier 44 passed (2 need CI SSH/SNMP services). Unit suite 6,004
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-03 — vCenter, Hyper-V, Azure and Cloud read checks on PostgreSQL

- All seven adapter kinds are now allowed on PostgreSQL
  (`service_channels.POSTGRES_ADAPTER_KINDS = ADAPTER_KINDS`); backends other
  than SQLite/PostgreSQL are still refused. Site-assigned devices still refuse
  adapter checks.
- Cloud/Azure reservation, durable manual-intent reconciliation, pending-intent
  selection and the poller's queued-work check no longer require SQLite: the
  quota and intent rows are shared database rows under the existing write
  fence (PostgreSQL advisory lock).
- Known boundary (cross-node authority, next roadmap item): credentials come
  from the local Vault of the node holding scheduler leadership; an intent
  bound to another node's credential revision is cancelled, never replayed.
- Native PostgreSQL 16 tests: vCenter, Hyper-V (real snapshot reader) and
  Azure save/replay/down; a queued manual cloud read survives a manager
  restart, runs once, saves and clears the queue; an expired intent is
  cancelled without a sample. New tests fail on the previous code.
- PostgreSQL tier 41 passed (2 need CI SSH/SNMP services). Unit suite 6,004
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-02 — DNS, NTP and SQL health checks run and save on PostgreSQL

- One shared rule (`service_channels.ADAPTER_KINDS`, `POSTGRES_ADAPTER_KINDS`,
  `adapter_backend_allowed`) replaces seven copies of the adapter list at the
  backend gates: persist(), Channel projection, Channel current state and the
  scheduler's due-job and result filters.
- DNS, NTP and SQL health (database-free workers, no Vault or cloud quota) are
  allowed on PostgreSQL; vCenter, Hyper-V, Azure and Cloud reads remain
  SQLite-only until each is verified the same way. Site-assigned devices
  still refuse all adapter checks.
- Native PostgreSQL 16 tests: each of the three saves through the normal
  path, a replay writes nothing, a failing result turns the Channel down,
  vCenter is still refused; one scheduler round on PostgreSQL dispatches the
  DNS check and saves its result. All five fail on the previous code.
- PostgreSQL tier 36 passed (2 need CI SSH/SNMP services). Unit suite 6,004
  passed, 4 sandbox-only failures. Release metadata regenerated.

## PATCH-20261222-01 — Capability status refresh; first native PostgreSQL run and fix

- PRODUCT_CAPABILITIES.json: 35 items planned -> partial, each with code and
  test evidence (D-series work); none promoted to source_present. Now 19
  source_present / 125 partial / 14 planned / 2 review_required. Summary notes
  and the optional-switch list (9 switches) updated; Markdown regenerated and
  `tools/product_capabilities.py --check` passes. The dated D-series notes that
  sat above the generated table moved verbatim to PRODUCT_CAPABILITIES_HISTORY.md.
- Roadmap next step executed: native PostgreSQL 16.15 (disposable local
  server) + psycopg 3.3.10. The four Group 3 native cases ran for the first
  time; one real defect found: `optional_features.enabled()` queried
  optional_feature_controls before the table existed; on PostgreSQL the caught
  error aborted the caller's transaction, so monitor persistence failed. Fixed
  by checking table presence first; unit test added (fails without the fix).
- Integration tier (tests/integration, all PG switches on): 32 passed, 2 not
  runnable here (need the CI OpenSSH shell on :2222 and snmpd on :1161).
  Backup/restore drill test now compares with the current schema revision.
- Full unit suite: 6,003 passed, 4 sandbox-only failures. HA, real devices,
  AlmaLinux and RPM remain NOT_RUN; status otherwise unchanged.

## PATCH-20261218-02 — Clear D09 housekeeping test failures before merge

- Stale tests updated to current behaviour (no product change): SQL health
  results carry fixed reason codes; central SNMP neighbour polling drops rows
  without a MAC instead of storing "None"; worker/collector, HA schedule,
  template page, CLI topology and route-budget stand-ins accept current call
  signatures (two worker stubs previously crashed silently, so the deadline
  test could not catch a regression); chart test counts the focusable value
  table; malformed cloud-waiter expiry keeps the queue unchanged (matches the
  deliberate fail-closed test in test_problem3_shared_authority).
- Stop-check on a Site-assigned Sensor now gives "Choose a Sensor with a saved
  central Ping/Service job" instead of a generic alert-identity refusal.
- web.py split under its 4,000-line / 240 KB gate (now 3,433 lines, 227 KB):
  notification policy, incidents and alerts move unchanged into
  web_notification_policy.py, web_incidents.py and web_alerts.py mixins.
- 2,778 one-line compound statements in 183 files split onto their own lines
  by script; each file's syntax tree verified identical before and after.
- README/ROADMAP titles back on line 1; installer usage names the 67.16 RPM.
- Release metadata regenerated. Full suite: 6,002 passed, 18 skipped, 4
  sandbox-only failures (non-root reader needs access to the test Python;
  /proc/1/ns/net unreadable here; both pass where permitted). Legacy selftest
  ALL PASS. Live/device/PG/AlmaLinux NOT_RUN; no RPM; status unchanged.

## PATCH-20261218-01 — Merge D09 onto main and repair six review findings

- Branch `claude/test-633sv0`: main `3365be4` + D09 source imported unchanged
  (`0abdfb1`; executable bits from git, built RPMs excluded), then six fixes:
  1. HA writer HOLD refusals name `/etc/netconfig-r8-writer-hold` and the safe
     recovery; the fence stays fail-closed (deliberately not tied to settings).
  2. Skipped downstream alert suppression (stale neighbour data, depth limit,
     lookup error) is recorded in the audit log and shown on Events (24 h count).
  3. Mixed monitor batch: no defect (content-derived sample identity); test updated.
  4. Local IPAM gets optional switch `ipam`, default Off (menu hidden, page refuses).
  5. Dependencies page jargon replaced; two page tests aligned with current labels.
  6. Application-only device saves no longer take the Vault guard; legacy
     selftest stand-ins updated — selftest ALL PASS.
- Full suite on the branch: 5,972 passed, 25 failed (all pre-existing D09
  housekeeping: web.py size gate, one-line statements, stale fixtures, release
  metadata/installer, HA/site fakes), 53 skipped. Live/device/PG/AlmaLinux NOT_RUN.
  Release metadata not regenerated; no RPM; status unchanged.

**Inherited fixture correction:** broader R8 regression reproduced `test_site_tick_cancels_active_workers` failure on the exact 719-file parent. Test-only configuration/request fixture now supplies the existing Collector site identity before exercising unchanged writer HOLD cancellation and transport denial. Original failed logs retained; no runtime weakening or scope expansion.

## 2026-12-10 — SITE-04 R8 independent pre-commit exclusion and admission prerequisites

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent 719-file Cross-Host-Retirement SHA-256 `747a6187c774b76516c94b25c1fd1645fe3a11886dac31e7bd6a703baf3031df`. Explicit source/tests/docs/complete-source approval only. All six R6/R8 approvals, original 160 capabilities, 15 groups, 11 phases including gate, acceptance and known defects preserved. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Native 0/16 PASS / NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Original SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED.

- `r8_precommit` applies existing endpoint HOLD/markers and independent create-only gateway deny against exact approved successor and live protected **predecessor**, before commit. Exact per-inventory fresh receipts are required for typed publication; strict independently enrolled profile also requires existing typed BMC off observation and refuses opaque downgrade. Existing publisher CAS, pending reconciliation and transfer bind approved precommit digest, no new remote key or writer authority. Existing opaque historical publication remains supported outside strict profile. New-boot deny-only replay using durable original intent and optional source-only systemd early boot + NetworkManager startup dependency; same boot uncertainty remains read-only HOLD. Existing postcommit gateway adopts exact pre-applied deny; read-only postcommit participant checks and custodian prerequisite review bind fresh observations to exact current committed record. All authority flags false.
- See `SITE04_R8_PRECOMMIT_EXCLUSION.md` for detailed interface, limitations, trust boundary and remaining functional scope. Final new-only pre-freeze 40 PASS including actual loopback mTLS, protected filesystem and command doubles; earlier incomplete/failing logs preserved. Exact frozen source and clean-extract actual selected tests in detached verification. Native nft/packet/boot/cluster/DB/device qualification and full-product regression NOT_RUN. No claim of continuous fencing or real machine attestation, device credential revocation, full physical inventory, direct DB/storage/unmanaged writer exclusion, startup/rejoin or independent-primary recovery. Manager external-profile block unchanged. No new stage, schema, product version, dependency, live operation or deployment. Historical contents retained verbatim below.

---

## 2026-12-10 — SITE-04 R8 custody-bound cross-host retirement and gateway deny

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent 715-file Collector-Retirement SHA-256 `3bd0295020fa56a48a0e1d00a16c06f384dadc3f1733de50c901368be7e8ac51`. Explicitly authorized source, tests, synchronized documentation and complete-source packaging. All six R6/R8 approvals and original 160 capabilities, 15 groups, 11 phases/gate, acceptance and defects retained. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Native gates 0/16 PASS / NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new stage, schema, version, normal product dependency, live actions or deployment.

- `r8_retirement_distribution`: strict non-secret endpoint/gateway inventory committed by existing `writer_exclusion_sha256`; explicit operator-mediated export/install requires exact current protected checkpoint, read-only pinned mTLS committed/audit/committed, exact inventory digest and enrolled machine. Reuses existing retirement marker and directory lock, keeps older denies, v2 independently pinned enrollment holds all on missing/corrupt inventory; valid inventory is checked on every participating admission. No automatic enrollment, unretire, push orchestration, epoch write or physical attestation. Existing v1/legacy and external-profile admission block retained.
- `r8_gateway_retirement`: optional separately administered Linux L3 gateway deny-only profile. Fixed nft JSON atomic creation of digest-named table with input/forward/output exact retired interface drop rules (both directions, IPv4/IPv6); durable intent precedes mutation, exact repeated readback and fresh custody, explicit read-only reconcile only. No other table edits, no remote equipment write/AAA mutation, no automatic boot restore. All actual platform actions in new tests doubled; native nft/kernel/packet enforcement NOT_RUN. Requires separately verified dedicated interfaces/no bypass and sustained independent custody. Current committed manifest is a plan, not pre-commit fencing proof; no all-writer or startup authority.
- See `SITE04_R8_CROSS_HOST_RETIREMENT.md` for exact contract, prior history and implementation boundaries. Pre-freeze 42 new PASS, expanded 86 PASS (47 new + 39 prior); not additive. Fresh exact source and clean extraction evidence in detached report. Full-product regression and native 0/16 remain outstanding. Existing custody, cluster-stop, NOLOGIN, HOLD, R6 and original scope unchanged. Original SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED. Do not repeat local marker variants; remaining independent pre-commit fencing, full physical endpoint distribution/attestation, sustained gateway/boot and no-bypass proof, device-side credential revocation, full admission/start/rejoin and independent-primary recovery remain OPEN. Historical contents retained verbatim below.

---

## 2026-12-10 — SITE-04 R8 protected Collector retirement

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent 712-file Cluster-Stop-Interlock SHA-256 `9f13108228b069632bad13e3d5f6d912d69d72c6232d5d3ce4bb712b8778439e`. Owner explicitly authorized source, tests, synchronized Markdown and complete-source packaging. All six original R6/R8 approvals, 160 capabilities, 15 groups, 11 phases/gate, acceptance and known defects retained. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Original SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 remains unqualified. No new stage, version, schema, dependency, deployment or live mutation. Native gates 0/16 PASS / NOT_RUN; `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.

Actual one-way local per-site/ALL retirement gate outside product restore state, with independently approved exact plan, root-protected policy and write-once durable marker. Participating controller authentication, assignments, results, HTTP response, Vault dispatch, pending projection and administrative re-pair/resume/release refuse retired sites. Participating Collector agent, transport subprocess and network worker refuse/cancel under the same protected policy; preserve spool and history. Exclusive retirement refuses concurrent shared admissions; partial markers deny. Required mode and external profile refuse missing policy; no default activation, unretire or auto-enrollment. Existing R8 cluster stop, PostgreSQL NOLOGIN, custody and HOLD unchanged. See `SITE04_R8_COLLECTOR_RETIREMENT.md` for exact contract and tests. Preliminary expanded new suite 38 PASS; preliminary legacy Collector 33 PASS and SNMP controller 27 PASS; earlier heartbeat fixture failure and interrupted run preserved. Final exact-source evidence detached, not additive.

Independent-from-product-restore enforcement only, not full distributed all-writer fencing. Actual device credentials NOT revoked; independent custodian distribution/attestation, endpoint inventory, old/unmanaged writers, physical/network/device AAA exclusion, native service/SELinux/lock and cluster start/admission, stale-host rejoin and independent-primary recovery remain OPEN. All authority flags false, existing external HA activation block preserved. No actual production policy installation or device action. R6 FX3 fixtures and original residuals unchanged. Do not repeat completed mechanisms or advance SITE-05. Historical content follows unchanged.

---

## 2026-12-10 — SITE-04 R8 cluster-managed group stop and retirement interlock

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent PH2-DB-Login-Retirement, SHA-256 `c460be32e71ad7b053ff72d5cc56a24c6ccbd45031d37f4f3cb1eccbd7638a51` (709 files). Owner explicitly authorized source, tests, synchronized documentation and complete-source packaging for the remaining R8 integration. All six original R6/R8 architectural approvals remain valid for source development only. All 160 capabilities, 15 groups, 11 phases including gate, acceptance criteria and known defects retained. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Original SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 remains unqualified. No new stage, version, schema, live change, deployment or release. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.

- New `netconfig.r8_cluster_stop` executes a fixed Pacemaker-managed **stop-only** request for the exactly enrolled `netconfig-ha-central` group, not direct per-service stop or force-stop. Requires independently confirmed canonical `cluster-stop-plan.json`, exact cluster/layout/owner plan hashes, independently reviewed whole CIB configuration fingerprint, current committed owner/boot/custody, clean quorate cluster, exact resource group structure/ordering and reported placement. Non-group shipped writers must already be inactive; active enrolled storage is checked where the group reports XFS active. No arbitrary target or caller command. A protected write-once per-epoch intent and exact existing prepared-profile HOLD precede the request; fresh observations bracket it. Repeated stopped group, local units, LV, kernel and mount observation plus exact post-stop configuration and unchanged HOLD precede a durable receipt. Explicit reconciliation is read-only: no second mutation, automatic retry, start, unhold or rejoin. Unknown or interrupted state remains HOLD.
- Existing `r8_db_retire` now rejects unresolved or mismatched same-epoch cluster-stop journals before SQL. A completed compatible stop journal only clears this interlock; independent maintenance preconditions and NOLOGIN controls remain mandatory. Cluster stop also rejects existing same-epoch DB-retirement intent/receipt. Existing retirement SQL and cooperative writer guard unchanged.
- All writer-admission, fencing, all-writer-exclusion and rejoin flags remain false. The initial external HA activation block remains; this new source can request shutdown of an independently enrolled, already running group only, and is not an authorization to create/start such a group. It cannot establish sustained exclusion across hosts, revoke remote/device credentials, prevent privileged reactivation, or perform independent-primary recovery. The new operation requires trusted exclusive CIB administration; read/command/read is not atomic CAS. A stop may affect reviewed dependent resources and may trigger normal Pacemaker recovery/fencing policies; no direct fencing command is implemented or authorized. See `SITE04_R8_CLUSTER_STOP.md` for exact source contract and limits.
- Preliminary completed runs: new-only 35 PASS then 38 PASS after HOLD reuse and unmanaged-writer preflight; affected R8 plus PH-1–PH-3 450 PASS before final journal interlock; final focused interlock and DB-retirement 80 PASS. Not additive. Exact frozen work and clean-extract test evidence is detached. Native gates remain 0/16 PASS / NOT_RUN. No live cluster, PostgreSQL, device, systemd or storage actions; all platform actions in new tests are doubles. Prior 2,518 PASS per tree remains historical, not rerun as a full selected matrix in this continuation. No full-product regression or release qualification claim.

Remaining R8: independent sustained writer/remote credential exclusion, complete cluster-managed start and writer admission, controlled stale-host rejoin and independent-primary recovery, actual native cluster/storage/PostgreSQL/credential/concurrency/failure qualification. R6 exact FX3 hardware/import fixtures and original R3–R5/R7 residuals unchanged. Do not repeat already implemented mechanisms without concrete defects. Historical content follows unchanged.

---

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

Offline decoder and focused tests only; no new contract version, no live changes. Exact archive and verification in detached artifacts.

---

## SITE-04 continuation — Hardware FIB Evidence & Multi-Vendor Adapter Expansion (2026-12-08)

**Current development baseline: Hardware-FIB-MultiVendor; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Vendor-FIB-Cisco-CEF SHA-256 `4c5305f5ed852c36586089fc62c92597b8730b7f51c70fb6ae61d538e7841608`; all six detached parent checks and 582/582 parent manifest size/hash/mode verified. All prior sections below are historical. No version increment, schema migration, Git, RPM build, deployment or release approval. Historical embedded RPM and release manifests remain unchanged; detached candidate manifests govern this source.

New default-off `NETCONFIG_SITE04_FIB_RESOURCES=1` enables vendor-bound `route_fib_resources` in existing mapped authenticated SNMPv3 route jobs after `snmp_fib_resources=1` capability negotiation. Cached sysObjectID selects Cisco or Arista; live sysObjectID must agree with assigned vendor. Fixed read-only columns, no arbitrary commands, no credential fields. Old agents receive ordinary route assignments. The HMAC assignment identity binds configured adapter; disabling/changing it retires old evidence after the next admitted dispatch. Existing independent Cisco CEF switch remains supported. Cisco TCAM and Arista FIB summary/hardware capacity are aggregate observations, **not per-prefix hardware-install or actual ECMP evidence**. Hardware resource context identifies observed SNMP view only, not VRF attribution. No summation or inferred association to RIB or leaked prefixes. Other vendors, including Aruba/Fortinet, remain deferred. SITE-04 remains PARTIAL. Do not start SITE-05. Preserve all 160 capabilities, 15 groups, 11 phases/gate and original acceptance criteria. Native PG, actual equipment, scale, HA, AlmaLinux, full regression, RPM build/upgrade remain NOT_RUN. Prior NetFlow and central MAC defects not retested.

Development-only increment: three fixed MIB adapters and existing route dispatch/history integration, V5 compatibility fence, independent failure handling, separate aggregate evidence UI and new tests. No schema or RPM/version change; no per-prefix ASIC proof. Parent detached verification complete.

---

## SITE-04 continuation — Vendor FIB Adapter (Cisco CEF), 2026-12-08

**Current development baseline: Vendor-FIB-Cisco-CEF; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent PGVRF-Metrics-RT-Policy SHA-256 `850f351dcd36dbc00d7b51635de03abc8f70db4de7267f4afe067f77eec5033a`. Parent ZIP verified; detached parent per-file manifest not provided. Historical release metadata and bundled historical RPM are unchanged and are not this candidate. The current detached candidate manifest and SHA256SUMS govern this development source. No version increment, Git, RPM build, deployment, new schema or release approval.

Added Cisco CEF path adapter, optional default-off scoped dispatch and negotiated Collector extension, result validation, separate historical graph/UI, exact V3-to-V4 compatibility fence, 27 targeted tests and detached candidate verification. No arbitrary OID/profile execution, SET, inferred hardware FIB/ECMP/leaked-prefix status or schema changes. Existing source roadmap and original product-version/RPM artifacts preserved. Candidate remains PARTIAL / NO-GO.

---

## SITE-04 continuation — PostgreSQL VRF Admission, Route Metrics & RT Policy (2026-12-08)

**Current development baseline: PGVRF-Metrics-RT-Policy; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Lifecycle-Recursive-Candidates SHA-256 `260313c5c77389fbce18f27792cf54b2ddc532289d1f77cb3986030a118e6181`. Historical records below remain historical; no product version/RPM promotion. Original 160 capability items, acceptance criteria, 15 groups and 11 phases including gate remain unchanged.

V3 exact guard transition, PostgreSQL admission checkpoints, negotiated signed Metric1–5, RFC 4382 positive RT policy evidence, graph/UI classification and focused tests. No new schema, RPM/version promotion, Git or live deployment. Keep SITE-04 PARTIAL and existing qualification deferrals.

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

## SITE-04 — 分站 SNMP 收集端與回覆驗證（2026-12-08 獨立未完成候選）

**PARTIAL / Production NO-GO / release_eligible=false。** 使用者已授權以 SITE-03
候選 ZIP 建立獨立來源；已核對父 ZIP SHA-256 `e557b24e4f9008b908132039fcc99a605c2c5c592274c9fcd40b8eee666c0493`。
先前未封裝 SITE-04 工作樹及測試證據不在本執行環境，不能繼承其完成聲明。
本次從精確 SITE-03 重做，未改動原 ZIP、Windows 正式樹、RPM、Git 或生產資料庫。

已實作：`site_snmp.py` 將 System、IF-MIB、Vendor 指定 OID、IP 鄰居、VLAN FDB、
LLDP 六類收集入口接入既有 `monitor_worker.py`；`site_agent.py` 驗證 job／result、
沿用 lease、spool 和週期排程；SNMP worker 90 秒期限、14,500 bytes 結果上限，
不截斷快照，不將失敗／空快照當成 authoritative replacement。SNMP 專用暫時輸出
檔避免子程序 stdout pipe 阻塞，Counter64 保留整數。既有中央和服務路徑不切換。
`snmp.py` 增加 context-local strict mode：connected UDP (IPv4/IPv6)、request/response
ID、v2c community、v3 USM response HMAC／engine／user／security level／time window、
GETNEXT 單調前進／快照界限。strict mode 不變更既有中央 SNMP 預設路徑；既有
中央 SNMP 回覆檢核缺口因此仍待獨立安全修正。v2c 不提供加密，v3 noAuthNoPriv
不提供訊息認證。沒有新增寫入 SNMP 或任意命令入口。

**尚未接通：** `site_collectors.py` 的正式 dispatch、站點／設備 credential scope
及 TLS-only 傳送、controller-side result admission、持久化、來源世代與 lease
切換、去重／過期重送、Vendor/Channel/alert/history/topology 投影、中央 SNMP
ownership、正式 default-off UI feature switch，以及 CDP-over-SNMP／ENTITY-MIB。
未增加空殼開關；既有 controller 不會派出 SNMP job，仍拒絕 SNMP 結果，中央
SNMP 運作保持原狀。不能啟用為實際分站 SNMP 服務。結果 schema 不攜帶指派
credential 欄位；未知錯誤文字不由底層例外複製；原始設備文字依然可能含敏感資訊，
後續需限制 Vendor OID/資料範圍及證據存取。14.5 KB 上限對大型交換器不足；
完整 snapshot chunking、原子組裝及上限治理未完成。空表保守 Unknown，不能清除
舊拓撲。尚無完整 SNMP 設備互通、規模、真實分站或 PostgreSQL 驗收。

本次來源測試（各組不同模組）：61 新測試、31 SITE-03 Collector、57 SNMP／Vendor／
v3／concurrency、43 interface channels／monitor schedule，合計 192 PASS。61 項含
本地 IPv4/IPv6 UDP 合成 Agent 與真實 subprocess，不等同實際設備或分站驗收；v3
auth/authPriv 回覆為合成協定測試。實際 AlmaLinux/SELinux、PostgreSQL、正式分站、
真實 v3 設備、完整 regression、RPM、部署及回復均 NOT_RUN。下一步仍為 SITE-04
中央安全派工及完整結果投影，不應跳到 SITE-05 或標記 SITE-04 已完成。
版本化 67.16 manifest/SBOM 保留為歷史套件資料，候選 ZIP 以獨立 detached manifest
驗證。此候選未改 runtime 版號、schema 或 REST endpoints。

## PATCH-20261207-03 — SITE-03 分站 ICMP Ping／共用 Channel

依使用者本對話授權，從上傳 `netconfig.zip`（SHA-256
`c632094d33a23cb662cd53a05fdbf6fa52035f49a762af67a0815f0c92c44208`）建立獨立
SITE-03 候選工作樹；原始 ZIP 未修改，原有未提交來源變更保留。此候選不取代正式
Windows 來源樹，也不改動 2.0.0-67.16 RPM。

- Site assignment 加入 Ping job，支援 IPv4／IPv6、Ping-only device、每設備 interval，
  並重用現有 `icmp.py`／`monitor_worker.py`，無第二套 Ping adapter。
- Site agent 嚴格驗證 Ping job identity，使用依 packets／timeout 推導的 bounded deadline；
  Ping 依 profile interval 排程，既有 port／HTTP 工作仍沿用原間隔與期限。
- Site ingest 驗證完整 Channel 值及 packet／loss／RTT／jitter 語義；使用原
  `network.ping` Sensor UUID、Channel、alert lifecycle、source generation／instance、
  observer、original timestamp、assignment context 與 stable sample token。
- 既有 sequence ACK／spool／pairing／revocation 沿用；相同重送不重複歷史。
  七天內離線舊 Ping 以 history-only Unknown sample 保存，不覆蓋目前狀態、不觸發告警；
  ICMP 開關關閉時不再派工，但已佇列結果可安全 drain 成 history-only。
- 既有 `optional_icmp_checks`、`optional_site_collectors` 仍預設 Off；未新增資料庫
  migration 或 API endpoint。遠端 SNMP／SSH 仍未實作。

測試：Ping／Site Collector 67 PASS；中央排程／服務 Channel／告警確認 51 PASS；
既有 optional template／HA 13 PASS、Web UX 48 PASS，目前共 179 PASS。
真實 loopback Ping 因執行環境缺少 CAP_NET_RAW 而 NOT_RUN（`Operation not permitted`）；
八模組單次合併執行曾逾時，未計為通過；以上為四組獨立測試。AlmaLinux、PostgreSQL、
真實分站及完整 regression NOT_RUN。未執行 Git 寫入／提交（唯讀 status 檢查後已還原原 `.git/index`）；沒有 RPM、版號或生產操作。版本化 source manifest／SBOM／release manifest 保留 67.16 原狀，候選完整性由外部 manifest／SHA256SUMS 提供，非 release-ready。

## PATCH-20261207-02 — 介面 Channel／Counter 速率整合

## PARITY-01：介面 Channel 與計數器速率 — 2026-12-07

已依本批明確批准完成介面收集、速率、保存、Channel、告警、Web/API 的接通。
收集增加 ifHCIn/OutOctets、ifHighSpeed、ifCounterDiscontinuityTime 與 discards，
並沿用本次 system poll 的原始 uptime ticks。先選 64-bit，缺少時才用 32-bit。
raw Counter64 使用十進位字串保存，整數做差後才轉速率，不經浮點數捨入原計數。

32-bit 只在容量／時間能排除多次 wrap 時使用；下降還須有連續性證據才能
當成一次 wrap。重啟、counter discontinuity、介面身份／速率／來源變更、
負差、過長間隔或不可能的跳量都先重建基準，不畫假尖峰或補 0。
error／discard 告警依兩次觀測間的增量速率，不再因歷史總數永久 Warning。

每個介面一份多 Channel 樣本，保留四個 scalar Sensor／告警 correlation key：
status、utilization、errors、discards。errors/discards 的舊 value 仍是總數，
健康改依新增量；bps 門檻共用既有 utilization 告警身份，舊 value 仍為百分比。
主值、上下限、確認與恢復條件會真的進入告警；不由舊硬編碼覆蓋確認等待。
通知依各 metric 的有效確認狀態，不把「link up 但 error rate Unknown」當成可送舊告警。

新增 interface_counter_state 是每介面一列可覆寫目前資料，沒有回填巨大歷史庫。
SQLite 新建空表；PostgreSQL 同時將 interface_stats 的目前欄位擴為 BIGINT，
不改歷史表。第一次實際收集建立基準，後續有效收集才有速率。
一輪有效採樣最多一筆 bundle＋四筆既有 scalar＋一筆既有 rate history，
轉態另記；快取重讀不重複這些介面採樣。保留 7 天明細／30 UTC+8 日曆日每日彙總。
2 GiB 本機空間預留涵蓋新增 bundle 與 rate history；目前狀態及外部歷史 feed 保留。

SNMP 與 Device → SNMP 有介面選擇器、Throughput／Utilization／Errors and discards
三組小圖。滑鼠／鍵盤可讀採樣點，15 秒刷新保存資料，不探測、不延長閒置登入，
不重置選擇。改設定後返回同一介面／同一 SNMP tab。總錯誤數用中性文字呈現，
只有本次新增錯誤才特別標示；介面健康摘要也納入 discards。

驗證：前段整合 270 PASS；最後受影響子集 157 PASS（重疊不加總），selftest ALL PASS。
既有 selftest 的孤立設備及索引 0 fixture 已修正，未放寬正式關聯／索引檢查。
Edge 實際選擇、刷新、主值／門檻保存、返回原介面、390px 深色與桌面通過，
零 page-script error、無整頁水平溢出，截圖已檢視。協定回覆使用隔離 fixture，
不是實機、AlmaLinux/systemd/SELinux 或實際 PostgreSQL 資格驗證。

**PARITY-01 尚未全部完成：下一段為多站 Ping，並仍需平台／裝置資格驗證。**
本批不處理 PARITY-02 的角色／依賴降噪，access-port down 預設仍沿用原警告規則。
沒有 Git、RPM／版本提升或生產資料操作；既有 67.16 RPM 不含本批來源。
正式根為 C:/Users/mattlai/Projects/netconfig。操作與精確限制：
[INTERFACE_CHANNELS.md](INTERFACE_CHANNELS.md)；證據見 [TESTING.md](TESTING.md)。

## PATCH-20261207-01 — SNMP／Vendor 測量 Channel

## PARITY-01：SNMP／Vendor 測量 Channel 接入 — 2026-12-07

經使用者明確批准，已將已知 Vendor profile 數值、狀態、硬體告警，以及
標準 HOST-RESOURCES-MIB 的 CPU／實體記憶體／固定磁碟接入共用 Channel。
FortiGate VPN 沿用 profile 宣告的文字狀態對照；硬體讀值與 alarm 分開。
溫度／其他單位須由 profile 明確宣告，不能因名稱或看似數字便猜測。
Firmware／security database 版本等文字繼續保留舊路徑，不假裝是測量數字。

每個原測量保留 scalar Sensor 身份／值／單位／告警 correlation key。
每個真正的新測量另存一筆 bundled Channel 樣本（不是整輪只寫一筆），
不按 Channel 數量複製歷史；同一 MIB 快取批次重讀不再重複追加這些測量。
標準記憶體／磁碟包含使用率、已用 GiB、容量 GiB；CPU 核心等仍合併小圖。
Web 的 Channel settings and history 可進入主值／上下限／確認／恢復設定，
既有 profile 健康規則仍生效；REST 沿用共用權限與 revision CAS。

數據沿用真正來源時間；表格測量取必要證據最舊時間，不能在頁面刷新或
一般 SNMP poll 時改成現在。SNMP 失敗保留原 scalar ID 和 Channel UUID，
使狀態 Unknown 並中斷等待；同一舊樣本不會重啟確認，必須等實際新讀值。
部分子樹失敗也保留被漏掉的身份，將舊資料標為 Unknown。完整成功收集後
真正消失的測量則保留 Channel 歷史為 paused。改名保留目前告警身份。
設定／profile／目標變更和過期資料不能一直被當成目前健康或用來送新通知。

保存仍為 7 天明細、30 個 UTC+8 日曆日每日彙總與 2 GiB 空間預留。
沒有回填、掃描、刪除或重建生產歷史庫。宣告的 Channel schema 若變更，
不默默改寫舊歷史單位／型別／政策，保留舊資料並要求 schema review。

驗證：261 項整合回歸通過；補強失敗／部分收集後，最後受影響子集 149 PASS
（重疊不加總）。一項既有 POSIX 0640 檔案權限測試在 Windows 明確 deselect；
不是 Linux PASS。自訂 profile 最後補強後子集 112 PASS、一項 deselect（與前述重疊）。
legacy selftest ALL PASS；headless Edge 分組、政策／主值保存、
390px 深色畫面零 page-script error，截圖已檢視。不是完整套件或實機資格驗證。

**PARITY-01 仍未全部完成：介面 Channel／counter-rate 全面遷移及多站 Ping 尚待接續。**
本批是既有 SNMP 已收集測量的接入，不增加遠端 SNMP 收集器或自動推斷所有 MIB。
來源根仍 C:/Users/mattlai/Projects/netconfig；沒有 Git、RPM／版號或生產資料操作。
既有 67.16 RPM 沒有包含本批來源。操作限制見 [SNMP_CHANNELS.md](SNMP_CHANNELS.md)。

## PATCH-20261206-03 — 服務監控 Channel 整合

## PARITY-01：TCP／UDP、HTTP、TLS 共用 Channel — 2026-12-06

本批將已設定的 TCP／UDP、HTTP 與 TLS 檢查接入共用 Channel 模型，
包含中央與既有 Site collector 的服務結果。可選主 Channel、設定各通道
上下限、確認時間及恢復緩衝；Overview／Monitoring 顯示小圖，15 秒更新
保存結果並保留展開狀態，不延長登入閒置期限，也不因讀頁面發起探測。

既有 scalar Sensor 身份、值／單位、告警 correlation key 及舊歷史保留。
Channel 規則與舊 alert_rules 並用，不會因換主值便默默停用既有規則。
每筆檢查額外保存一筆包含全部 Channel 的樣本；原本 raw／scalar 寫入仍在，
不是把每個 Channel 都複製成獨立歷史，也不是只剩一筆總寫入。
維持 7 天明細、30 個 UTC+8 日曆日的每日彙總及 2 GiB 空間預留。

Site 結果沿用原始觀測時間和來源 generation／instance。重送不重複採樣；
政策改動不重新解讀已接收的同一筆樣本；來源更換須等待新結果。
停用、移除、過期或前一收集器的證據不能持續顯示 Up 或送出新通知。
中斷後重試會補回首次異常、恢復及升級告警，沿用原告警身份。

**下一步仍在 PARITY-01：SNMP／Vendor 的 Channel 遷移及多站 Ping。**
完整產品清單與本階段仍未標記完成，不建立 MC-12。
正式來源為 C:/Users/mattlai/Projects/netconfig；沒有 Git、RPM 建置、
版號變更或生產資料操作。既有 67.16 RPM 不包含本批來源。
操作、寫入預算與相容限制見 [SERVICE_CHANNELS.md](SERVICE_CHANNELS.md)；
驗證紀錄見 [TESTING.md](TESTING.md)。
本批相關回歸 280 PASS；最後觀測時間補強後的受影響子集 54 PASS（重疊不加總）。
legacy selftest ALL PASS，隔離 Edge 操作／手機顯示通過；非完整套件或實機資格驗證。

## PATCH-20261206-02 — Channel 告警確認與恢復條件

## PARITY-01：Channel 告警確認、恢復緩衝與持續時間 — 2026-12-06

本批完成 SEN-06 的來源實作，延續前一批多 Channel／單控制器 Ping。
每個 Channel 可設定 trigger_seconds、recovery_seconds；數值 Channel 另可
設定 hysteresis。預設皆為 0，保留既有立即判斷行為；只有明確設定才延遲告警。

超過上限觸發後，需回到「上限 − 緩衝」才開始恢復；低於下限觸發後，
需回到「下限 + 緩衝」。例如上限 100、緩衝 10，須降到 90 或以下，
再達到恢復確認時間。正持續時間需要至少兩筆同條件有效採樣，不會靠
讀頁面或時間經過自行變成告警／恢復。首次正常採樣若有恢復時間也需確認。

Unknown、長採樣間隔會中斷等待，過期的正常值不能當成目前健康。
既有異常的恢復緩衝仍保留，避免 Unknown 被冒充恢復。更改目標、觀測控制器、
政策 revision 或停用會重開確認，不累計舊條件；停用不製造恢復採樣。
同一控制器正常重啟可沿用有界目前狀態，超過採樣有效間隔則重新等待。

Web「Channels, limits and history → Confirm alerts and recovery」可調整三項，
並區分 Observed condition、Confirmed health 與等待原因。
REST policy 沿用 admin + analytics:write、revision CAS；參數拒絕負值、
非有限值、超過 86400 秒或不合理緩衝區間。布林／文字對照只接受確認時間。
Ping 的可達性及丟包是不同 Channel，各自確認後才參與整體健康／告警。

新增 channel_conditions 是每個 Sensor 一份可覆寫狀態，不是每秒追加歷史。
每次檢查仍一筆多 Channel 採樣，加一筆舊告警相容主值；history 保存
raw_states、確認後 states、pending 和政策 revision。既有 7 天明細、
30 天每日彙總與磁碟空間保護維持，沒有掃描或重寫既有巨大歷史表。

驗證：123 項相關回歸 PASS（含條件判斷、完整開／關告警、重啟保存、
Web/API、Ping、排程、7/30 保存、HA）；headless Edge 保存／等待狀態／
布林緩衝禁止編輯／深色切換無 page-script error，並檢視桌面與 390px 截圖。
legacy selftest ALL PASS。沒有把 Windows／SQLite 測試當成 AlmaLinux、PostgreSQL 或多站實機驗證。

**PARITY-01 仍未整段完成：** 下一步為舊收集器的 Channel 遷移及多站 Ping。
既有 67.16 RPM 沒有包含這批後續來源；本批不建立 RPM、不操作 Git、
不觸碰生產資料。操作說明見 [PING_CHANNELS.md](PING_CHANNELS.md)。

## PATCH-20261206-01 — ICMP Ping 與 Channel 核心來源實作

## PARITY-01 進行中：ICMP Ping 與多 Channel 核心 — 2026-12-06

已在正式來源樹實作單控制器 ICMP Ping；Settings → Features → ICMP Ping 預設 Off。
啟用後，到 Device → Monitoring 設定封包數、回覆超時及檢查間隔，使用
Check Ping now 或共用 Check now。Overview 有小型延遲／丟包圖，滑鼠與鍵盤
可查採樣值；每 15 秒更新已保存結果，不延長登入閒置期限。

一個穩定 Sensor 包含延遲平均／最小／最大、抖動、丟包、可達性、當次 Down、
封包數及抖動樣本對數。可選主 Channel，設定各數值通道上下限。
Jitter 是成功 RTT 相鄰值差的絕對值平均；Windows <1ms 不捏造 jitter。
Unknown 不等於 Down：工具、權限、DNS、超時及解析失敗不冒充設備故障。

每次檢查一筆多 Channel 歷史，加一筆相容既有告警的主值，沒有按 Channel
複製十份採樣，也不更新其他設備。7 天明細、日 8–30 每日 UTC+8 彙總，
併入背景清理及離線 rebuild；2 GiB 空間預留與歷史寫入失敗均保留目前狀態。
關閉功能停止派工及通知，處理在途結果並保留可讀歷史，不宣告虛假的恢復。
更改目標、停用或過期結果不再當成目前 Up。裝置改名保留新 Sensor UUID。

新增 Web、REST 與 CLI 設定／唯讀入口，沿用權限、CSRF、稽核與登入期限。
RPM spec 及離線建置器補入 iputils 相依；沒有降低 systemd 或全機加密政策。

**尚未完成整個 PARITY-01：** 所有舊收集器的 Channel 遷移、每 Channel 的
遲滯／持續時間，以及多站 Ping 尚未交付；Site collector 指派的設備會明確
拒絕啟用中央 Ping，避免從錯誤站點探測。現有站點 TCP/UDP/HTTP/TLS 保留。
其餘 PARITY-02–10 仍依完整清單繼續，不以本批冒稱全產品追平。

這是來源更新；未更動生產資料、未操作 Git、未建立或覆蓋 RPM，套件身份
仍 2.0.0-67.16。AlmaLinux/systemd/SELinux 與實際 PostgreSQL 驗證 NOT_RUN。
既有 RPM 不包含本批。詳細操作及限制見 [PING_CHANNELS.md](PING_CHANNELS.md)。

### 本批驗證紀錄

相關回歸 243 PASS；最後狀態／改名整合另有 81 PASS（有重疊，不加總）。
Windows IPv4/IPv6 loopback、真實隔離 worker、headless Edge 小圖／刷新通過；
legacy selftest ALL PASS。來源衛生、Ruff 與清單檢查通過。
不是全套測試或 AlmaLinux/PostgreSQL 上線驗證。詳細紀錄見 TESTING.md。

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
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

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
