# 2027-01-02 — Release identity 2.0.0-67.17 (IMPLEMENTED_TESTING_DEFERRED / NO-GO)

See `patch.md` `PATCH-20270102-02`. All source after the 67.16 RPM now carries
release 67.17; `qualification/r67_17_runner.py` is the current-release runner
(identity gate PASS). Candidate frozen in `R67_17_SOURCE_MANIFEST.json`;
unsigned offline 67.17 RPM built and verified (PATCH-20270102-03). All 12
LIVE_RC gates NOT_RUN.

# 2026-12-28 — DSC-04 fixes, inventory/web hygiene & DSC-05..DSC-10 (PARTIAL / NO-GO)

See `patch.md` `PATCH-20261228-01` and `AI_HANDOFF.md` top entry.

- **Done & verified in source**: DSC-04 transactional merge/full undo/connected components/N+1 removal/delete+rename sync/UI fixes; `inventory.rename()` (+25 tables) & `inventory.delete()` (+23 live-state tables, history retained); 0 remaining unquoted `href` query links in `opt/netconfig/netconfig/`; `web_siem_forward.py` action allowlist; DSC-05 review window/badges/prefill/template polling notice; DSC-07/08 `template_catalog` isolation helpers; DSC-09 `credential_preflight.py` + `/credential-preflight` web form (`live_runner()` tested with loopback HTTP 200/401/403); DSC-10 `diff_runs()`, `pending_queue()`, `due_scheduled_ranges()`, opt-in `run_due_rescans()`, and `/discovery` queue panel. `pytest tests/test_dsc05_discovery_review.py tests/test_dsc07_to_dsc10.py` **9/9 PASS**.
- **Still missing / open**: full pytest on Python 3.12+ (sandbox is 3.11.2); direct unsaved SNMP GET helper & interactive unsaved SSH password auth (return `unsupported`); default-off background scheduler hook for `run_due_rescans()`; `/device` merged-into banner & open-alert closeout on merge; PRG `303` redirects; DSC-04 multi-address alias; `SITE-05/08/14` & `NET-09`; live AlmaLinux/device/PG/HA qualification & RPM rebuild; aligning older header dates in `RELEASE_MANIFEST.json` / `CLAUDE.md` / `README.md`.

---

# 2026-12-13 — D07 INV-04 atomic administrative reservation renewal (PARTIAL / NO-GO)

Exact sole parent: 948-file D06-TLS-Verification-Evidence SHA-256 `acb303388d2221277ba861922c57e14f2d7c71a79d22f9d3a0aa1cbd5896624b`. Owner pauses D06 residuals and authorizes existing NET/INV authority only. INV-04: add explicit renewal to existing admin-only `/ipam` POST and LocalIPAM; compose existing cancellation and restoration in one SQLite transaction, exact record/revision, same address/subnet/kind/label, new expiry 1–365 days from current clock and strictly later than original expiry, no automatic expiry action or clock rollback before creation. Current (including expired) reservation only; reported use/cancelled/stale records rejected. Prior record retained with new revision/cancellation; replacement linked by existing restored_from; validate registry and paired existing audit receipts before commit. No new schema, service, query endpoint, acquisition, assignment, provider sync, inference, alert or authority. Existing caps apply including retained history. Renewal is represented by the existing cancel/restore lineage and audit pair, not a separate historical event category. Explicitly administrative, actual network use remains Unknown. Existing review tokens change because local record history changes; no rewrite of saved reviews. Existing port evidence and topology unchanged.

D07 remains PARTIAL. NET01–06/11 existing saved evidence and exports preserved; remaining source/identity/physical truth, NET07–10 measurement/protocol coverage not added. INV01/02 native and provenance coverage, INV04 native/other backends, INV06 real provider sync, INV07 real CMDB integration remain open. INV03/05 true observation and NOC09 DEFERRED_OWNER; CFG02/R03 deferred, R06 OPEN, R8 FROZEN, P0 and Problems 1+2+5/3/4+6 stop-refactoring; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. All original evidence preserved. New tests cover renewal/expiry, exact revision, auth, audit and capacity rollback, competing writers, existing review integration, admin HTTP/CSRF/backend fence. Exact test outcomes in detached evidence after sealing; full regression NOT_RUN, PostgreSQL BLOCKED_ENVIRONMENT carried forward, formal native 0/16, all four release flags false; Production NO-GO. No live access, deployment, install, Git, RPM or capacity research. D08 not authorized by this work.

---

## 2026-12-13 — D06 ADP-09 existing TLS verification evidence (development-only)

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent 947-file D05-Reconciliation-Integrity `bba4afb380cc1806e351360675e5a2653c3c6aaa0ba69cd1b8e1e8b1ec39105b`. Owner pauses D05 residuals and authorizes D06 within existing acquisition and execution authority only. Original ADP01–24 catalog reviewed. ADP-09 now classifies the already-performed certificate verification failure using a closed OpenSSL verification-code map: endpoint name mismatch, certificate in path expired or not yet valid, trust path failure (does not distinguish missing intermediate from local CA), observed revocation failure, and generic fallback. Central existing worker saves the bounded reason in the existing monitor result and diagnostic view, retains INVALID verdict, no fabricated expiry on failure, and unchanged alert/recovery identity. No new TLS connection, request, probe, credential, collection, remote dispatch, destination, alert authority, or schema. Site legacy wire path and verdict unchanged; other adapters continue generic TLS failures. No OCSP/CRL acquisition or positive revocation coverage claim, no new chain validation. Tests authored with synthetic verification exceptions and existing SQLite lifecycle; exact results in detached evidence. Other ADP residuals include resolver selection, content/login extraction, native Ping/UDP/TLS verification, platform/DB/vendor coverage, mail/auth protocols, cloud/virtualization, containers, custom code and cross-site authority; no new authority inferred, no complete 24-item behavioral audit or full regression. No capacity study, live service, installation, deployment or Git. D01 PostgreSQL BLOCKED_ENVIRONMENT; D02–D05 residuals paused; original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. INV03/05 observation residual and NOC09 DEFERRED_OWNER, CFG02/R03 deferred, R06 OPEN, R8 FROZEN, P0 and Problems 1+2+5/3/4+6 stop-refactoring; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. Native 0/16, full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. No production eligibility. Prior history follows unchanged.

---

# 2026-12-13 — D05 NTF-09 existing notification reconciliation integrity (PARTIAL / NO-GO)

Sole direct parent 946-file D04-Weekly-SLA-Schedule SHA-256 `ed8873fdcfe93de8a40616add8b9bb4782e93482409dd7b830a86dbaee45c1b2`. D05 uses only existing local SQLite administrator reconciliation and audit authority. Independent HTTPS observations now explicitly select incomplete-claim versus completed-UNKNOWN evidence at review and submission. The existing transactional current-attempt/alias/marker/parent/receipt checks additionally bind the selected completion phase; stale forms refuse and require fresh review. Existing completed HTTPS action remains supported; older incomplete forms must be refreshed. Incomplete direct internal callers explicitly select incomplete=True. Display uses the same eligibility predicate as submission, preserving historical observations and avoiding offers on ineligible attempts. Both SMTP and HTTPS observations require exact single audit actor/detail readback within the existing transaction before confirming publication; missing or changed write refuses and rolls back. Operator reports remain unverified annotations, never endpoint or mailbox receipts. No changes to notification state, attempts, retry, escalation, settings, recipient/alias scope, credentials, scheduling, execution or transport. No new tables, endpoints, external destination, authority, or real external sends. Existing SMTP action/phase contract remains unchanged. The two existing HTTPS test callers are updated only to explicitly choose the phase; existing outcome/authorization/no-replay assertions retained. Added local synthetic tests for phase change, two separate annotations, no receipt mutation and failed audit publication. Final exact-candidate evidence recorded in detached verification; do not infer results from this pre-test text.

NTF-01/02/03/04/05/06/07/08/10/11 existing implementations retained; actual cross-source delivery, lifecycle and recipient/endpoint authority, device and native qualification remain open, not a complete behavioral audit of all NTF requirements. NTF-09 original partial classification remains. No NTF03 route-preview repetition or expansion. D05 remains PARTIAL; D04 paused residuals retained. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. INV03/05 true observation residual and NOC09 DEFERRED_OWNER; CFG02/R03 deferred; R06 OPEN; R8 FROZEN; P0 and Problems 1+2+5/3/4+6 stop-refactoring retained. Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. PostgreSQL BLOCKED_ENVIRONMENT, native 0/16, full regression NOT_RUN. scope_complete/full_regression_green/installation_approved/release_eligible false; Production NO-GO. All historical FAIL/SKIP/NOT_RUN, missing/damaged evidence retained. No new version, deployment, RPM, installation, live service change or capacity study. No automatic approval of later work.

# 2026-12-13 — D04 SLA-09 local weekly scheduling (PARTIAL / NO-GO)

Direct sole parent: 945-file D03-Reviewed-Grouped-Enrollment SHA-256 `478c5f3ace77176f789fbbb785c5249214647f8580f54ff89265a12339d7821a`. Owner pauses D03 residuals and authorizes concentrated D04 implementation only within existing authority. D01/D02/D03 residuals retained. Parent 945/945 byte/size/mode, CRC, 6/6 external hashes, 50/50 Evidence hashes and 31 matching historical selected test IDs per tree verified. Original 160/15/11 and I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged.

SLA-09: add explicit daily or single weekly weekday cadence to the existing opt-in local Site SLA schedule. Same admin/CSRF, existing one schedule per Site, same current leader, stop and R8 HOLD checks, max 16 schedules and 2 per tick, same report source/render/transaction/audit, one attempt per eligible UTC+8 day, no missed-day replay, no immediate run on reconfiguration, same 1–29 completed days and existing 30-day retention. Weekly cadence is a subset of the old daily execution times, not new execution authority. Filter eligible rows before applying tick limit and recheck cadence under existing write transaction. The latest artifact is still removed when reconfigured or expires; no extra preservation until next weekly run. Existing schedule rows gain an additive weekday column default -1 (daily) via existing schema/migration mechanism; legacy callers/forms without an explicit cadence cannot convert an existing weekly schedule into daily. Explicit administrator choice can select existing daily cadence. No report semantic/contract/collector/notification change. Native PostgreSQL remains BLOCKED; shared portable schema declaration is not a PostgreSQL qualification. Downgrade to older source ignores weekday; remove weekly schedules using current authorized UI and verify before any future authorized downgrade; no downgrade authorized here. The admin UI currently shows UTC timestamps and explicit UTC+8 weekday. No external delivery or new scheduler/worker. New tests and exact-source receipts are detached; prior PASS not transferred.

D04 remains PARTIAL. NOC-01/02/04/05/06/07 prior functionality remains unchanged; no new data/identity/status authority and no repeated presentation-only changes. SLA-01–08/NOC-03/08 remain Gemini BLOCKED_ENVIRONMENT, NOC-09 DEFERRED_OWNER; do not take over these tasks. Other SLA-09 scopes, delivery, complete evidence and native acceptance open. INV03/05 residual, CFG02/R03 deferred, R06 OPEN, R8 FROZEN, P0/Problems 1+2+5/3/4+6 stop-refactoring unchanged. Native 0/16, full regression NOT_RUN, scope_complete/full_regression_green/installation_approved/release_eligible false. Production NO-GO. No real devices, deployment, installation, capacity study, version change, or new probe/dispatch authority. Historical failed/interrupted/missing/damaged evidence retained. Final test results will be recorded in detached Evidence rather than change sealed source.

---

# 2026-12-13 — D03 reviewed grouped enrollment (PARTIAL / NO-GO)

Owner-approved concentrated D03 implementation within existing administrative authority only. Sole direct parent: 944-file D02-Existing-Evidence-Integration SHA-256 `8f1e92e5567609e45621cae1e5e0eb5e52c4e6fd6a475ebd46c1cb9f091a86d4`. The latest D02 residual-boundary detached review (SHA-256 `8e04241e087b1c2daaaafe1dcd4a6d7354f09c1090ffe2f5c01e1590fe25e3c5`) is incorporated verbatim into the five complete canonical development documents; D02 residuals remain paused, not closed. Parent manifest 944/944, external sums 6/6, Evidence 75/75, detached review 13/13 and all five full parent-document prefixes verified.

Actual consolidated HIE/DSC integration: the existing device-template and reviewed-discovery enrollment workflows now accept an optional administrator-selected **existing classification group** on local SQLite, only for explicitly disabled setup snapshots. The same preview identifies the selected group and number of existing members; identity/creation evidence, description and sorted membership digest are checked again inside the existing owned write transaction. No new group is created. The existing 1–100 device bound remains; group review refuses above 2,000 total members (existing local review budget, not a capacity result). Existing members remain untouched. New devices and explicit memberships are committed atomically with the existing Audit and a group-application Audit linking template revision, group review digest and created device names. New devices remain disabled; group membership is ordinary classification, not a selected inheritance parent, policy application, template propagation, Site assignment or activation. No credential selection or new acquisition/dispatch/claim/takeover authority. Existing ungrouped enrollment semantics remain; malformed CSV rows with missing/extra columns are now rejected rather than silently discarded.

Local reviewed-discovery enrollment binds the retained reviewed run digest into the confirmation and rechecks existing positive/unconflicted/fresh eligibility and saved evidence within the write transaction; a changed or dismissed run is refused, not silently rebound. A successful bound enrollment adds same-transaction Audit linking the existing run ID, review digest, template revision and created device names. No new discovery, probe, identity inference, target expansion or automatic enrollment. Digest is cooperative saved-state consistency, not tamper-proof or physical identity proof. Non-local existing ungrouped workflow remains; no new PostgreSQL grouped enrollment. Legacy internal unbound discovery callers retain existing revalidation without the new bound Audit; grouped discovery refuses unbound confirmation. Web uses existing admin/session/CSRF/one-use preview gates; grouped apply additionally checks current enabled admin account. Ordinary classification can affect existing group-scoped behavior if the device is separately enabled later; this change does not authorize enablement.

D03 tracking: HIE-01/07/08 and DSC-05/06/07/08 gain the combined explicit create-only classification and reviewed evidence workflow; original requirements/classifications unchanged, not complete. SITE isolation is checked against existing saved assignment, no SITE runtime/source changes or expanded ownership. HIE-02–06/continuous hierarchy, full monitor-pack activation, complete rollback after successful commit, vendor/physical identity, multi-protocol/periodic discovery, actual credential tests, cross-Site assignment and native PostgreSQL/HA remain open or subject to existing freezes/authority; do not mark them complete or repeat UI-only increments. No change to scheduler, policy resolver, Site/R8, collectors or adapters. Initial preseal 8 PASS/2 FAIL from missing Site fixture table, second preseal 8 PASS/2 FAIL from invalid fixture device type; corrected fixture uses existing system device with saved service and inactive local synthetic Site, 10/10 preseal PASS. Original logs retained; final exact-source results detached and not inferred.

Original 160 requirements/15 groups/11 phases, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 remain unchanged. INV03/05 actual-observation residual and NOC09 DEFERRED_OWNER; CFG02/R03 deferred, R06 OPEN, R8 FROZEN, P0 and Problems 1+2+5/3/4+6 stop-refactoring, Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. D01 PostgreSQL BLOCKED_ENVIRONMENT, formal native 0/16, full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. Production NO-GO. No live equipment, real scan, deployment, installation, Git, version change, capacity study, freeze lift or RPM. Historical failed/interrupted/missing/damaged evidence retained.

---

# 2026-12-13 D02 existing-evidence integration — PARTIAL / NO-GO

Owner explicitly approved D02 implementation within existing lawful acquisition results and existing alert authority only (SEN-03, DEP-01/02/06–11). Sole parent 943-file DEP11-Local-Counter-Continuity SHA-256 `cfaa8eebdd035d570a22f311cda8660fdcc3710cb675f2aad93e22b064839abe`. Parent source inventory/hash/size/mode, six detached sums, CRC and 40/40 prior Evidence digests independently verified. This consolidated candidate does not add collectors, targets, jobs, inference, alert identities, cross-scope authority, new configuration fields or schema. Four product modules changed: Site history-only interface creation uses the same empty initial limits as existing live projection (no retroactive editing of saved policies); selected primary freshness is false when its measurement is missing even if bundle is current (zero and False remain measurements); typed selected Poll initial downstream hold expires on acquisition time plus existing TTL, with expired evidence refused, and a refresh must re-resolve the same exact bundle/revision/context/time as its claim; Trap follow-up uses the existing Poll resolver under existing DB write transaction with unique current source host mapping, exact port identity, confirmed state and post-Trap observation, not a second looser authority. Existing Trap record and dispatch/debounce unchanged. Existing manual policy, same-scope explicit UUID dependency rules, recovery wait, confirmation, alert and flap engine, central/Site counter arithmetic, D01, and existing frozen contracts otherwise retained. A history-created policy already in storage is not removed or automatically reclassified; administrator must review as before. First baseline/missing primary shows Unknown without fresh timestamp, not zero. Existing legacy non-typed suppression callers retain their original semantics. The new guards narrow existing authority; no new physical identity proof, new role recommendations, cross-vendor or all-source guarantee. Eight new isolated tests completed preseal (not counted in final sealed results). Initial internal seal dependency regression exposed an existing wall-clock-sensitive fixture using a previous bucket potentially older than the default hold TTL. Explicitly set its fixture TTL to 600 seconds without changing assertions or runtime protection; original FAIL and initial exact internal archive preserved. Separate new expired-observation case asserts refusal. Exact final candidate qualification evidence detached. Source review and end-to-end local synthetic evidence only, not native Site/HA/PostgreSQL or independent complete security qualification.

D02 tracking: SEN-03 shared primary missing-value correctness corrected; DEP-01 exact dependency UUID graph retained and checked with selected interface master and existing service child; DEP-02 existing same-scope suppression checked, no new alias or source authority; DEP-06 existing post-recovery acquisition requirement checked; DEP-07 history-first collect-only fixed, saved operator limits unchanged; DEP-08 existing explicit selection/identity gates reused, no new topology recommendations; DEP-09 shared existing Poll/Trap admission and acquisition-clock deadline corrected; DEP-10 existing confirmation/flap and lifecycle retained, all-source flap epoch evidence and native verification still open; DEP-11 prior full-string continuity and exact rates retained, Site history-first live counter path checked. Original IDs and historical classifications unchanged, no row marked complete. D02 remains PARTIAL; residual all-source/cross-site/legacy admission and evidence semantics must not be assumed approved. No extra authority inferred for D03–D10. D01 PG BLOCKED_ENVIRONMENT unchanged. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged; INV03/05 residual and NOC09 DEFERRED_OWNER, CFG02/R03 DEFERRED, R06 OPEN, R8 FROZEN; P0 and Problems 1+2+5/3/4+6 stop-refactoring; Gemini ten BLOCKED_ENVIRONMENT. Full regression NOT_RUN; formal native 0/16; all historical failures and unavailable evidence retained; scope_complete/full_regression_green/installation_approved/release_eligible false; Production NO-GO. No deployment, actual device collection, external notification, capacity research, or freeze lift.

---

# 2026-12-13 DEP-11 local counter continuity corrective — PARTIAL / NO-GO

Owner requested continued implementation, no new authority inferred. Sole parent 942-file D01-Publication-and-History-Corrective SHA-256 `6e16311fd585fb91e878a675dc23a2da239e2e595266ada804738f4fd25ee3e1`. Parent exact bytes/modes 942/942, six detached checks and 130/130 Evidence entries verified. This bounded D02/DEP-11 data-integrity increment is not full D02 integration authorization. Local interface counter continuity now compares a digest of the complete previously collected selected name (or description fallback) and physical-address strings, rather than relying only on display truncation. Existing bounded display strings remain, Site exact-identity branch unchanged. Changed or pre-upgrade missing digest resets baseline and increments the existing generation; no delta/rate for that observation, next comparable observation follows existing arithmetic and policy. This is evidence continuity, not independent physical identity, discovery, new acquisition, or new alert authority. Current channel/alert engines, policy selection, original data retention, database schema, D01 files and all frozen paths outside this targeted arithmetic correction remain unchanged. Five new cases (including local saved Channel/alert/recovery integration) passed preseal; final exact source tests and limits are detached in Verification/Evidence. Existing policies retained; one new baseline observation required after upgrade, no historical rewrite. Full D02 cross-source integration remains PARTIAL and separate owner authority needed; no other D02–D10 work packages approved by this change. D01 native PostgreSQL BLOCKED_ENVIRONMENT retained; no substitution with bridge tests. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged; INV03/05 residual and NOC09 DEFERRED_OWNER, CFG02/R03 DEFERRED, R06 OPEN, R8 FROZEN, P0 and Problems 1+2+5/3/4+6 stop-refactoring; Gemini ten BLOCKED_ENVIRONMENT. All historical FAIL/SKIP/NOT_RUN and evidence retained. Native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false; Production NO-GO. No deployment, live acquisition, capacity research, or native qualification.

---

# 2026-12-13 D01 publication and history corrective — PARTIAL / NO-GO

Owner authorized D01 A–D audit and defect correction only, sole 942-file parent SHA-256 fc9a752fb6d7722cbc3f8ea1351bd124a484278a7d39a4e7aa72f0d186c31f23. Parent 942/942 inventory, 6/6 detached and 134/134 Evidence verified; 115 historical PASS per tree independently reparsed, not carried forward. Corrective source requires latest paired intent and publication confirmation after file/directory sync and exact readback, no automatic adoption of pre-confirmation policies; explicit admin review/re-save and restart required. Audit and file remain separate transactions; uncertain commit needs review; no cross-process fence. Current status checks actual inventory binding and latches stale profiles; local admission rechecks existing guards at publication boundary. Cooperative local checks do not establish continuous exclusion of unrelated settings/HOLD mutations, external writer fencing or device authentication. History checks exact int/Decimal integral bounded IPFIX ports/counters at enqueue, insertion and read; no float/string coercion. Existing legacy behavior, retention, rollup and spool unchanged. No new acquisition, listener, protocol, deployment, capacity study, or formal device access. Existing template TTL/identical refresh, sequence latch and fresh session on restart remain; no cross-restart packet deduplication, sampling or capture-completeness proof. Native PG server and drivers unavailable: BLOCKED_ENVIRONMENT; SQLite bridge not substitute. Tests updated only for paired audit contract; five new corrective cases authored; initial selected six cases PASS, final sealed exact-source/clean results recorded in detached Verification/Evidence, not preclaimed here. Original 160/15/11 and I1/V19/P121/N19; A41/B76/F22/V19/Q1/I1 retained. INV03/05 residual and NOC09 DEFERRED_OWNER, CFG02/R03 deferred, R06 OPEN, R8 FROZEN, P0 and Problems 1+2+5/3/4+6 stop-refactoring, Gemini ten BLOCKED_ENVIRONMENT; native 0/16, full regression NOT_RUN, all four release flags false, Production NO-GO. All historical failures remain; no formal qualification uplift. D01 stays PARTIAL.

---

## 2026-12-13 — FLW-11 local saved same-hour interface/service comparison (PARTIAL / NO-GO)

Sole parent: 930-file FLW05-Saved-Daily-Coverage, SHA-256 `9de5aa5ce9d9125f15a184fefcfe1443d375998a557c616fbff69eddcabd1e61`. Original FLW-11 acceptance remains “由繁忙介面下鑽來源目的，對照同時間健康”. Existing flow history does not establish interface attribution. This bounded implementation adds an explicit selected existing device-name/positive numeric ifIndex/completed UTC+8 hour review via the existing authenticated device-history GET and links from existing local daily history and device traffic panel. Six ten-minute half-open bins show peak saved in/out rates and numeric sample counts, separate device-wide saved service kind/status counts and actual observed spans. Missing data unknown; no time-weighted utilization, actual SLA, simultaneous measurement, attribution, causation, physical identity or coverage claim. Uses existing SQLite root read transaction, explicit projected columns, bound queries and existing 4,000-row display bound per stream; refuses over-limit comparisons. No new storage, schema, collection, DNS, external history connection, Site or PostgreSQL read path, secrets, target/details, probes, changes or execution. R8 and other freezes unchanged. No changes to previous daily traffic report or original engine. Local names/ifIndex are saved administrative keys, not immutable identity. Original FLW-11 remains PARTIAL; interface-to-source/destination mapping, synchronized SLA/topology evidence, native and full qualification remain unproved. INV-03/05 true observations and NOC-09 DEFERRED_OWNER; existing administrative functionality retained. R03 DEFERRED, R06 OPEN, Gemini ten tasks BLOCKED_ENVIRONMENT, R8 FROZEN, native 0/16, full regression NOT_RUN and four release flags false; Production NO-GO. Final exact test results are detached evidence, not implied by authored tests.

# 2026-12-13 — FLW-05 saved daily traffic coverage and owner deferral

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent: 929-file HIE01-Fixture-Contract-Correction SHA-256 `759e4d20398654860a94105ea5b4af8787eebbdbeb9fb68c42a2e365d20ad117`. Owner defers only the remaining real endpoint first/last/movement and actual conflict observation work of INV-03/05 (DEFERRED_OWNER residual); original requirements/classifications, existing Inventory/IPAM administrative history, duplicate-address review and existing endpoint evidence presentation stay intact. NOC-09 remains DEFERRED_OWNER. No new identity, acquisition, cross-Site evidence or sharing authority. No automatic reopening.

Independent FLW-05 original acceptance “只讀最新 200,000 筆不能冒充完整長時間結果。” Original P/A classification preserved. Existing authenticated Daily traffic view previously rendered absent byte/packet totals as zero and did not identify partial numeric-record coverage or actual displayed day range. Only `web_history.py` daily traffic renderer changes: exact nonnegative integer totals (including genuine zero and >2^53 values), valid positive numeric count vs saved row count, partial subtotal labeling, Unknown on missing/invalid totals or inconsistent count, retained sum with coverage unknown when count absent, actual displayed row/day count and min/max UTC+8 date, explicit possible 4,000-row cutoff, and received-counter rather than sampling-adjusted semantics. No extrapolation, gap filling, capture-completeness claim, new query or query limit. Existing exporter filter and HTML escaping retained. Numeric coverage refers only to returned saved records, not received/exported/network completeness. Current producer normally has non-null counters; synthetic incomplete/legacy summaries demonstrate defensive read behavior, not observed production loss. No new storage, schema, collector, credentials, sampling, export time, raw-flow query, execution, report scheduling, adapter, notification, capacity or retention policy changes. Other history functions, history rollup, backend, regular flow analysis, security and authority unchanged. No change to FLW-06 or frozen SEN-04/SLA/NOC scope. Full long-range aggregation, native PG, sampling and actual capture qualification remain open. No new product stage or requirement.

Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 and historical FAIL/SKIP/NOT_RUN preserved. R03 DEFERRED, R06 OPEN, R8 FROZEN, problems 1+2+5/3/4+6 and P0 stop-refactoring retained; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not reassigned. Native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. No deployment, Git, RPM, version change. Preseal parent test-only overlay 2 PASS/12 FAIL; failed exact-text patch assertion left parent runtime unchanged and duplicate failed run retained; first candidate 13 PASS/1 FAIL (English plural mismatch), corrected 14 PASS. Final exact-source results detached, not inferred. Prior fixture correction 17 scoped PASS each is historical and not re-counted. No automatic next scope.

---

# 2026-12-13 — HIE-01 group fixture contract correction (test-only)

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent: 929-file HIE0102-Hierarchy-Source-Review SHA-256 `e6e8f26434871f2733f3b443a127e5bcb4b36da31d19d3434d43e5257ee52516`. Owner-authorized fixture correction. Exact parent reproduces `test_p1_hie01_group_view.py::test_existing_groups_page_integration` missing `db.dialect` at unchanged batch history panel. Narrow presentation fixture now declares SQLite and username, supplies an explicit empty-history service double asserting actor/manager, retains all original assertions and unexpected-SQL guard, adds viewer/feature-off history call boundaries. Separate real scratch SQLite test uses actual history service, account admission and schema checks, verifies admin/viewer/stale-role/feature-off and unchanged audit/policy/journal state without starting server or device operations. No product runtime or security condition changes; original failure and source preserved in detached evidence, final outcomes detached. Preseal focused tests 14 PASS. No new requirement, data source, policy, credential, probe or execution authority. Original 160 requirements unchanged; no new source feature selected in this bounded continuation review: INV-03/05 actual observed identity/time/coverage still lacks approved evidence contract; HIE-01/02 remaining execution/Site/individual Sensor qualification not waived and no repeat hierarchy page; dependency/notification/runtime behavior changes require separate review/authorization. NOC-09 DEFERRED_OWNER, R03 DEFERRED, R06 OPEN, R8 FROZEN, Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT. Preserve prior failure evidence and original classifications; native 0/16, formal full regression NOT_RUN, all four release flags false. No release/version/stage, RPM, Git, installation, or deployment change.

---

# 2026-12-13 — HIE-01/02 saved hierarchy source and retained revision review

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent: 926-file HIE0608-Local-Channel-Batch-Recovery, SHA-256 `551d5cfbd7cd63e203dd3ea360f99ca426d991fa0905e62ce836f0a6c4486d81`. Owner-authorized existing-data review only. HIE-01 original acceptance “按 Site/Group 管理，不因多重分類重複輪詢同設備。” HIE-02 “可覆寫且可查有效值來自哪一層。” Existing group/device inheritance, per-Service cadence, and HIE-06/08 batch recovery unchanged. Added administrator-only selected group/device source trace and retained prior-policy review on existing GET /groups, using existing policy snapshot/validation/resolvers and existing audit action. Shows configured chain, separate interval and link quiet-period sources, global off, Site exclusion, saved enabled flag, and group fallback (not a runnable target); ordinary overlapping classifications do not select parents. Current account role/disabled rechecked in read snapshot; no new role, POST, schema, audit or setting writes. No raw host/target/credential values returned. Latest whole-state digest equality is only current cooperative state match; historical after-values unavailable, no replay/restore, name equality not identity continuity, no independent tamper proof. At most 50 retained exact-name audit rows inspected (group/device filtered separately); older records not included, no retention change. Malformed selected audit or invalid hierarchy refuses review. No proof of actual poll/job cadence, sensor-specific override, Site policy unification, or no duplicate polling; no runtime change. SQLite synthetic local verification detached; PostgreSQL/native browser/full regression NOT_RUN. External settings are not atomic with database snapshot. INV-03/05 existing IPAM administrative evidence remains partial; actual endpoint first/last/movement and conflict evidence require approved trustworthy observation identity/time/coverage contract, not inferred from saved addresses. No new acquisition or source authority. NOC-09 DEFERRED_OWNER, original P/B preserved. R03 DEFERRED, R06 OPEN, R8 FROZEN; P0/P1/P2 limited convergence, Problems 1+2+5,3,4+6 stop-refactoring; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT. Original 160/15/11 and all original classifications and evidence retained; native 0/16, scope_complete/full_regression_green/installation_approved/release_eligible false. No Git, deployment, installer, RPM, version/stage change. Exact final test results detached; no automatic next scope.

---

# 2026-12-13 — HIE-06/08 Reviewed local Channel batch history and recovery (PARTIAL / NO-GO)

Sole parent: 923-file DSC0708-Persistent-Resource-Associations SHA-256 `3cb5a5496515b551c9d5543a50b4a332ea6bbeef1a719bdbbf5870d6e9bb9e6d`. Owner-approved local Channel policy write and manual recovery only. Original typed Service snapshot rollout and 1–100 changed existing Sensors bound retained; no continuous inheritance, new device selection, polling, probes, adapters, scheduling or notification dispatch authority. On SQLite, existing rollout transaction rechecks current settings-admin and exact original review, updates only primary_channel/limits_json/revision as before, and additionally appends a complete local batch record and matching Audit within the same transaction. PostgreSQL existing rollout unchanged; local history/recovery explicitly refused there. No inference from pre-feature legacy rollout audit. No changes to sensor evaluator/validation, actual device config, target selection, sample history, runtime notification or scheduler code. Local policy restoration may affect evaluation by existing monitoring on later observations; it does not trigger an observation or delivery.

New additive `local_channel_policy_batches` SQLite table: batch id, optional unique restored_from FK, actor, UTC saved_at, canonical payload (group, original source Sensor ID, full original hierarchy snapshot digest, changed targets only: device label, Sensor ID, exact configured binding digest, definition digest, before/after typed primary/limits and revision). No raw host/resource URL, credential, observations, target context or complete inventory saved. History requires matching single existing Audit digest; restore appends a new batch and per-target Audit plus parent restore-link Audit, never overwrites history. Latest 50 summaries and exact ID detail; no deletion, capacity or retention policy change. If either the journal or matching audit is missing/corrupt, that history is not eligible. Backend switch guard refuses omission of this local state. Same-store Audit is not independent tamper proof; simultaneous removal or privileged rollback to identical metadata is not excluded.

Existing Groups -> monitor inheritance admin endpoint adds explicit history, whole-batch restore preview, and separate human confirm actions. Existing Session, RBAC, CSRF and optional policy-inheritance gate reused. Preview is read-only; one same-session token expires after 600 seconds and is consumed before confirmation. Service rechecks current account, complete history and actor-bound proposal inside root existing write transaction, requires exact current original hierarchy/inventory digest, current original central enabled targets, configured Service binding, exact definitions and validated before/after primary/limits, exact current post-batch revision and content. Any mismatch refuses whole batch. No source policy replay, target creation, partial rollback, redo of restoration, or automatic retry. Restore generates new revisions for all targets (never resurrects old revision), updates only the three selected columns, appends journal and Audit atomically. Changed source policy alone need not block restoration if original target/scope evidence remains exact. Conservative global scope digest can refuse even unrelated hierarchy/settings change. External settings/session changes are not atomically coupled to SQLite; no hard transaction-completion deadline. No independent durable device-incarnation proof. No new public route/API or Core Schema Revision. Native PostgreSQL/HA, scale, native browser, crash/recovery and production installation not qualified.

Owner decision NOC-09 DEFERRED_OWNER: retain original P/B and acceptance, no share grants, URLs, journal or sharing-account lifecycle changes unless separately approved. Original HIE-06 N and HIE-08 P historical contract and classification retained, PARTIAL implementation, not complete dynamic typed inheritance or all rollback. Original 160 requirements/15 groups/11 phases and I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. R03 DEFERRED, R06 OPEN, R8 FROZEN, problems 1+2+5,3,4+6 not reopened; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not reassigned. Formal native 0/16, full regression NOT_RUN, all four release flags false, Production NO-GO. No new version/phase/requirement, deployment, installation, Git or RPM. Exact selected tests and intermediate attempt receipts in detached evidence; all historical failures and gaps retained. This is development only.

---

# 2026-12-13 — DSC-07/08 Persistent Monitoring Resource Associations (PARTIAL / NO-GO)

Sole direct parent: 920-file NTF05-PreSave-Source-Consistency SHA-256 `01b14320a965a85bb9b3d631441b098f7bb6448ba2f39ae25f0c86f03db2d83e`. Owner approved local administrative association only. Existing disabled draft journal and exact saved Channel comparison are reused. New SQLite-only additive association event journal, scoped by exact pack name and pack Revision, records explicit bind/reconfirm/replace or cancel, draft Revision, existing exact Sensor ID and Revision, digest of the permitted saved policy projection, actor and UTC time. One current association per selected comparable capability per exact pack, not a resource inventory or physical identity assertion. Different capabilities may explicitly refer to the same compatible Sensor (interface and interface-alert fields remain distinct). No automatic pairing or following replacement IDs; no adapter, sample, device or target/secret lookup. Existing comparison now shares the same pure saved-policy projection helper; no change to its valid output contract or Apply. Preview is read-only; explicit confirmation uses a deterministic digest bound to actor, pack, latest draft payload, exact proposed association and expected journal Revision, not a grant or publication credential. Revalidation and append plus existing Audit occur in a single SQLite writer transaction. Cancel retains history, including after pack deletion. Current comparisons use a single read-only SQLite snapshot; only confirmed exact latest draft and Sensor Revision/digest compare; stale, missing or incompatible entries remain visible without asserting differences; independent valid entries still compare. Unspecified draft fields do not mean zero, removal, or match. Hardware/VPN remain unresolved. No saved historical Sensor limits, only association metadata and digest. No continuous identity, runtime compatibility or effective-policy proof; raw projection formatting changes can conservatively require reconfirmation. Revision/digest cannot prove against database-owner replacement or rollback to identical metadata. No data deletion, automatic repair, new retention policy or capacity study. Existing SQLite-to-PostgreSQL guard includes retained association data; no new PostgreSQL/HA authority. Integrity check validates complete per-series history and corresponding retained Audit, not independent signatures.

Existing NTF-05 pre-Save guard, notification engine, sensor runtime, validators, Apply and original PRODUCT_CAPABILITIES.json preserved. Original DSC-07/08 P/B and PARTIAL remain, including device-specific resource identity, multi-resource-per-capability, unresolved profiles, formal setting approval/activation and native qualification. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 retained. R03 DEFERRED, R06 OPEN, R8 FROZEN; issues 1+2+5,3,4+6 not reopened; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT. Native 0/16, full regression NOT_RUN; production NO-GO, scope_complete/full_regression_green/installation_approved/release_eligible false. No new product stage/version/requirement, Git, deployment, RPM or installation. Actual exact-candidate test counts and receipts are detached evidence; historical failures, missing/damaged evidence retained.

---

# 2026-12-13 — NTF-05 duty-derived manual policy Save source consistency (PARTIAL / NO-GO)

Sole direct parent: 919-file CFG07-Persistent-Lifecycle SHA-256 `818659e38b0befc64a1d55c9c7424f39eb473172ca5dd0c0ac4768f20d081f35`. This owner-approved narrow corrective supersedes the earlier NTF-05 limitation that duty changes after handoff were not checked at manual Save. Existing explicit human handoff, independent manual Save, session token, account/CSRF gates, policy validator, revision CAS, retention and audit remain in use. Only the duty-derived review record carries the original server-owned planning revision/base, date range, explicit roster-label selections and proposal digest as a fourth tuple element bound to the same review token. Ordinary policy review remains the existing three-element record and existing Save route; a separately created ordinary review is still allowed under its existing authority. No new endpoint, schema, identity, recipient, approval or publication authority. No policy write from preview or handoff, no automatic save, no transport. No direct writes to duty planning or inventory.

At explicit duty-derived Save, consume the existing token as before; reject invalid/expired token, then own a SQLite BEGIN IMMEDIATE transaction, recheck deadline/Alerts visibility, run the existing full-history and current-admin/SQLite checks and derive exact proposal against the current duty revision/state, OS seed, delegated policy, current policy revision and approved recipient list. Require exact submitted canonical body, proposal digest and existing authority stamp; recheck deadline/visibility before calling existing policy.save within the root transaction (nested savepoint). A competing SQLite writer cannot modify the planning DB between recheck and commit. Audit failure or failure after nested Save rolls back the outer transaction. No automatic retry. A rejected consumed token requires a new review. Recheck applies only to duty-derived Save; not a continuous post-save binding or global restriction on existing manual policy management. External environment/settings and session lifecycle are not a cross-store transaction; existing external authority checks retained, no atomic guarantee against transient changes outside SQLite or revocation after the existing session admission check. Expiry checked before entering Save, not a hard completion deadline. Existing single-team/global/full-day/1–31 date and no pending-exchange/conflicting-override restrictions remain. No changes to notification_policy.py, duty planning model, recipient routing, transport, schema or R8. Source checks can extend the existing writer hold; scale/latency not qualified, R03 DEFERRED.

Original NTF-05 P/B, acceptance and PARTIAL unchanged. Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 retained. R06 OPEN, R8 FROZEN, issues 1+2+5,3,4+6 not reopened; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT. Formal native 0/16; full regression NOT_RUN; production NO-GO, four release flags false. No version/phase/requirement, deployment, installation or RPM. Actual exact-source selected tests and intermediate fixture/path errors recorded in detached evidence; no historical result promoted or discarded.

---

# 2026-12-13 — CFG-07 Local Persistent Product Lifecycle (PARTIAL / NO-GO)

Sole direct parent: 916-file NTF05-Formal-Review-Handoff SHA-256 `3775499b6bfd484de27195e9f56b1c9f39012d8d68993df7f8c3b3518bb37706`.
Owner-approved local reference authority only. Existing transient review remains available; saved reference catalog uses the existing exact descriptor/source/date validator. Additive SQLite-only revision journal, same-transaction existing Audit digest, expected revision CAS, historical comparisons and explicit restore of catalog content as a new revision, without restoring associations. Explicit administrator-selected inventory name and product confirmation bind the existing record metadata (name/created/updated/availability_epoch), product and review revision. No host, credential, actual firmware or identity inference. Catalog changes invalidate all association confirmations until manually reconfirmed. Existing inventory records are not modified. References are supplied statements, actual support remains Unknown; no advisory lookup, scanning, collection, external fetch, updates or device execution. No durable physical identity guarantee, no automatic rename/rebind; metadata equality is not proof of continuity. Existing input limits (100 rows per CSV, 16 KiB per CSV) reused; 100 active administrative associations and 256 KiB journal payload per revision bound inputs; no retention/capacity study or deletion of history. Existing backend guard blocks omission of lifecycle data; no new PostgreSQL migration authority. Full history and Audit are validated, not independently signed; simultaneous loss of all matching evidence cannot be excluded. Original CFG-07 N/A historical classification and original acceptance remain unchanged; PARTIAL. R03 DEFERRED, R06 OPEN, R8 FROZEN; problems 1+2+5,3,4+6 not reopened. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT. Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 retained. Native 0/16, full regression NOT_RUN, production NO-GO, scope_complete/full_regression_green/installation_approved/release_eligible false. No new product phase/version/requirement, installation or deployment. Selected test execution and exact final archive identity are detached evidence; no historical evidence reclassification.

---

# NTF-05 — controlled existing policy review handoff (2026-12-12 development line)

Sole owner-authorized parent: 915-file DSC0708-Persistent-Policy-Drafts SHA-256 `553561c89cc35fb13412cc0f4b873b8454f3d78eb4b7e8d624451b6b0fcf3374`. Original NTF-05 “值班、時段及假日路由”, acceptance “按時區選人，沒有匹配值班時有可見處置。” Historical P/B classification unchanged. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.

Existing local administrative duty plan and transient difference review reused. A valid changed proposal may create one short-lived, session-bound handoff ticket (300 seconds), not an approval stamp. The preview leaves the existing formal review unchanged, holds only the original explicit label selections, scope inputs and proposal digest, not the serialized policy or recipient addresses. Blocked/no-change preview has no ticket. Explicit POST to the existing duty-planning handler consumes a matching ticket once. Existing Administrator, Alerts workspace, CSRF, current account, SQLite and OS policy delegation gates retained. Recompute the exact date proposal under one root read-only SQLite snapshot, check original planning revision/state, seed, policy authority, approved recipients and proposal digest, and reuse the existing notification policy reviewer under that snapshot. Require its canonical body, revision and authority stamp to match the re-derived result; recheck non-DB authority. Use the same existing formal review page and session token contract only after explicit handoff and current session recheck. Do not overwrite an intervening formal review. No new URL or API, data table, persistent mapping, recipient identity, transport or execution authority. No policy save called by the handoff; existing save branch and policy engine unchanged. The formal confirmation page retains the pre-existing independent manual Save action; handoff is not approval or publication, and subsequent manual save is outside this feature's execution. The review is a point-in-time snapshot; changes to local planning after formal review do not invalidate an ordinary reviewed policy token; existing policy revision/authority checks govern a separate manual save. No claim of continuous freshness or downstream HTTPS/escalation effects. No delivery evaluation or live testing.

Inherited single active team, exact timezone, global unscoped policy, 1–31 full-day dates, existing approved roster labels with no name-based mapping, no conflicting overrides or pending exchanges, and no missing assignment. No expansion to multi-team/intraday/scope binding or personal consent. R03 DEFERRED, R06 OPEN, R8 FROZEN; issues 1+2+5,3,4+6 not reopened; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not reassigned. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. Native 0/16; scope_complete/full_regression_green/installation_approved/release_eligible false. No new product version, phase, requirement, deployment, RPM or native qualification. Final exact-source selected tests and intermediate fixture errors are reported in detached evidence; no historic result is promoted or deleted. No automatic further scope.

---

## DSC-07/08 — persistent disabled policy draft management (2026-12-12)

Owner-approved additive SQLite-only development candidate, sole parent NTF05-Policy-Draft-Bridge (912 files, SHA-256 `7d24b2c88784e689c98e19c3c99f2d91b74a015934d671d0b5a0d110cc1788a6`). Existing optional device templates and transient validator reused. Persistent append-only proposal revisions are keyed by exact pack name and immutable pack revision; each stores only validated family/selection and human proposal fields, actor, UTC time and restore origin. Administrator-only, existing feature/CSRF gates; expected latest revision checked inside owned SQLite transaction; same-transaction audit with payload/metadata digest and per-series continuity check. Historical versions compare and restore as new revisions, never delete/overwrite; removed/replaced pack retains read-only history. Explicit saved Channel Sensor ID comparison reads only type, definition, saved limits and revision, rejects nonexact shapes; no samples, target resources, credential access, binding or operational compatibility proof. No execution serialization, publication, Apply or activation, no change to live policies, Adapter, collection or scheduler. Existing template portability guard covers retained drafts even when the source pack was deleted. Additive schema marker is independent of core schema revision. No PostgreSQL migration support or native qualification. Existing whole-database backup/upgrade/rollback and cross-backend race qualification remain R06 OPEN. Full-history scan and retained audit dependency are not capacity qualified; R03 DEFERRED, no history purge. R8 FROZEN; original issues 1+2+5, 3, 4+6 not reopened; Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged; DSC-07/08 P/B PARTIAL / IMPLEMENTED_TESTING_DEFERRED. Existing scope, full-regression, installation and release flags false; formal native 0/16, Production NO-GO. No product version, new requirement or phase, deployment, RPM or live tests. Preseal focused test result 32/32; final exact-source results are recorded in detached verification evidence; historical results not transferred. All previous failures and missing/damaged evidence retained.

---

# Owner-approved NTF-05 local duty to policy draft (2026-12-12 Taipei)

Only source parent: 910-file DSC0708-Disabled-Policy-Draft SHA-256 `09451ca007205e7743119b6cabc2a46bca2363e53cd0351aa51dfcc7446190aa`. Original NTF-05 title “值班、時段及假日路由”, acceptance “按時區選人，沒有匹配值班時有可見處置。”, original P/B classification. This continuation is PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO, not formal acceptance.

The existing `/duty-planning` administrator/Alerts workspace/CSRF gate now offers a transient, human-readable policy date-override difference review. Current account is rechecked and current validated local duty journal and policy authority are read in the same SQLite query-only snapshot. Existing opt-in OS seed/Web delegation, current policy revision, existing policy parser and SMTP allow-list are reused. Actor, planning revision/state digest, policy authority, seed and approved recipient list are bound to a non-authorizing stale-review digest; the seed/delegation/allow-list and local backend are checked again before returning. No session approval token or full executable policy body is produced. Settings/environment are not part of the DB snapshot; later edits or restored data require a fresh review, no continuous freshness or publication safety claim.

KISS boundary: exactly one active local team, exactly matching named time zone, current local plan, global policy without scoped overrides, and explicit request-local one-to-one selections from existing approved roster labels for active people. No permanent identity link, no inference from matching names, no new recipient authority. Inclusive 1–31 dates is an input bound, not a change to R03 capacity. Each proposed date is an all-day existing `holidays` override for global non-escalation SMTP rules, not a recurring or intraday schedule; current declared rule (date override, rotation, weekly/fallback) is displayed, not actual delivery. Pending exchange, unassigned date, missing explicit selection or conflicting existing override (including an empty hold) blocks the complete proposal. Identical existing overrides stay unchanged. Approved local exchanges are reflected via current validated assignments, not personal consent. Local holiday labels do not create holds. Only new date override entries are considered; all other policy fields remain unchanged; full candidate validated by existing pure policy parser, not policy save/review token path. No downstream publication effects (including independent HTTPS behavior) evaluated. No automatic or manual publication action in this feature; existing normal policy workflow untouched.

No data storage, new schema, new API route, identity/authorization, recipient change, notification transmission, scheduling, secret lookup or equipment execution. Existing shared Web shell unchanged. No new write/audit or external connection. No-store response, not a guarantee of browser/infrastructure retention. No production, PostgreSQL/HA, native browser, installation or formal full regression. No changes to capacity policy, R03 DEFERRED, R06 OPEN, R8 FROZEN; problems 1+2+5,3,4+6 remain frozen. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT and not reassigned. All original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 and historical evidence retained. Formal native 0/16, four release flags false. Existing NTF-05 runtime remains authoritative; no multi-team/scoped mapping, durable draft, personal consent, formal publication, live recipient selection or acceptance closure. No new version/phase. Exact sealed-source test results in detached evidence; no prior test count promoted. Preserve original preseal failures; no product fixes to the unchanged policy validator. No automatic further scope.

---

# 2026-12-12 — DSC-07/08 disabled monitoring policy draft

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-authorized continuation of the existing six-family review packs; exact sole parent 907-file CFG07-Offline-Support-Lifecycle SHA-256 `9286bf0d536a428a94cdbdce6bdef8939de6c9d8e4e3874a311d098be37c7e0d`. Original DSC-07 acceptance “CPU、Memory、介面、VPN、硬體與告警介面可選。” and DSC-08 acceptance “按能力選資源、服務和網址，分類欄位不串用。” retained with original P/B, P1 classification and original register. This is unbound review, not complete operational configuration or formal acceptance.

Existing admin/feature/session/CSRF gated `/device-template-action` adds `draft_open` and `draft_review` on valid saved review packs only; current-account recheck, exact name/revision read, strict singleton/field shape and existing saved pack validation. No saved draft, apply token, write, new route, table, schema or authority. Reference channel shapes reused from existing host resource, interface, service and ICMP typed definitions. Selected compatible capabilities expose only allowlisted upper numeric limits, lower TLS expiry limits, recovery margin, integer confirmation times, or state confirmation times, with existing `validate_limits` and bounded decimal/percentage checks. No defaults silently supplied; explicit zero differs from unspecified. Baseline is saved review pack, not active device policy; human-readable per-field proposals and differences, no executable policy serialization. Source/profile/target compatibility remains Unknown; hardware and VPN require approved vendor profile, no generic limit guessed. Service refers only to existing port-state shape, not arbitrary OS service discovery. HTTP/TLS and other target-specific fields remain unbound. Existing web shell readiness checks retained (no secret value access); no probes, scheduling, acquisition, credential references, device identifiers, addresses, URLs, commands, endpoint binding, adapter execution or automatic apply. Existing `DeviceTemplates.apply` and validators unchanged. Response no-store; no persistent draft or input archive, not a guarantee about browser/infrastructure. Invalid/stale/mixed input rejected without raw values. No changes to existing R01/R02/R04/R05 safeguards, R03 deferred, R06 open, R8 FROZEN. Complete target-specific monitoring policy, real model/profile compatibility and approved binding, native browser/PG/HA, activation and formal acceptance remain open. No new product version, phase or requirement. Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged; all historical FAIL/SKIP/NOT_RUN, missing/damaged evidence retained. P0/P1/P2 limited convergence and problems 1+2+5,3,4+6 stop-refactoring retained. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not reassigned. Native 0/16, four release flags false, full regression NOT_RUN, no installation, deployment, RPM rebuild or live external operations. Detached exact-source results authoritative; preseal attempts including two failed test assertions retained. No automatic next scope.

---

# 2026-12-12 — CFG-07 offline product support lifecycle review

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole direct parent: 904-file INV0305-Administrative-Asset-Review, SHA-256 `247d0b86c1bfa532ec67909eef448f1b59f331c42152951792fa277f303f2f7b`. Original CFG-07 title “韌體／EOS／CVE 對照”, acceptance “先核對來源與型號對應，資料過期及適用性可查。”, historical N/A and P1 classifications unchanged. The original independent child gap is selected because existing Compliance and product model fields do not establish a support-reference review; the original trusted source/model applicability and full firmware/CVE work remain open. This bounded administrative helper is not original full acceptance.

Actual implementation: existing Compliance page links an Administrator-only `/compliance-lifecycle-review` HTML GET/POST helper. Existing console session, current-account role and disabled check, CSRF and request-size protection reused; no new role or API authority. Existing compliance audit execution remains unchanged. Two manually provided CSVs: `vendor,model,release` and `vendor,model,release,source,reported_date,review_until,support_end`. Exact case-sensitive product descriptors only, no live device identifiers, no saved asset joins or model/identity inference, no external URL/lookup, no provider/feed, no version range inference, no CVE/advisory or exposure matching, no firmware acquisition/update or execution. One transient request only. Source labels, dates and review windows are administrator-supplied, not independently verified; server UTC review date is not an independent time authority. Support end means the reported last supported date, not entitlement. Missing dates, absent exact reference, conflicting dates (even stale ones) or expired review windows prevent date conclusions; otherwise report signed calendar-day difference and relative position to supplied end. Actual support always Unknown. Multiple reference rows visible including stale flags, unmatched count separate; header-only reference CSV permits zero references. Strict ISO dates, duplicate/field/count and UTF-8 byte limits (100 rows/16 KiB per CSV), bounded URL-encoded request; malformed input rejects complete result; no raw submitted input echoed in errors. Bounds are input safety, not R03 capacity policy. Output escaped, no-store; no new persistent storage, table, schema, file writing, background work, audit record, notification, credential access or device operations. Existing auth and shell behavior retained; input labels are not a secret detector. Existing code does not enforce truth or authorization of manually supplied reference material; do not include secrets, hosts, addresses or vulnerability identifiers. No claimed real model or vendor support verification. No PostgreSQL/HA/browser or native qualification.

Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. INV-03/04/05/06, DSC-07/08, NTF-05 remain PARTIAL. R03 DEFERRED, R06 OPEN, R8 FROZEN. P0/P1/P2 limited convergence; problems 1+2+5,3,4+6 stop-refactoring. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT and not reassigned. All historical FAIL/SKIP/NOT_RUN, missing and damaged evidence retained. Native 0/16, scope_complete/full_regression_green/installation_approved/release_eligible false, no deployment, installer/RPM rebuild, product version or roadmap phase change. Preseal local 34 PASS followed by 35 PASS after adding zero-reference behavior, not additive. Final exact-source selected results detached; full regression NOT_RUN. No new data/operational authority or automatic next scope.

---

# 2026-12-12 — INV-03/05 administrative asset history and conflict review

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-authorized bounded local administrative work only. Sole exact direct parent: 902-file INV06-Offline-Review SHA-256 `4879f9cc7481b3e8e9262021ae78d6ca1265c32842eeeffbe85f9b5af75aac66`. Original INV-03 acceptance “有界保留，學習路徑和真正移動分開。” and INV-05 acceptance “多個一致觀測支持，可追到 MAC、介面和時間。” are unchanged. This work does not fulfill the original observation requirements.

Existing SQLite Local IPAM administrator/session/CSRF/backend gate, current-account check, selected subnet revision, registry integrity and consistent read/write transactions reused. On an explicitly selected exact address within the registered subnet, display retained IPAM administrative record creation times, current/cancelled/expired record states and recovery lineage; earliest/latest retained creation is NOT first/last observed endpoint time. Compare current saved Inventory records whose configured host string exactly equals the canonical address; select only name, type, enabled and created/updated metadata, no credential references or notes. Multiple matching configured rows (including disabled) are an administrative review hint, not a network conflict or identity; alternate address spellings, DNS names, Site/VRF and endpoint identity not reconciled. No new acquisition, discovery, resolution, inference, scheduling, equipment operation or address assignment. Actual use/conflict/movement always Unknown. No live MAC/interface trace or endpoint history reconstruction. Exact local record lookup only, no missing-address enumeration.

Administrative review appends one existing core audit record, action `ipam_local_asset_review`, bound to subnet ID, canonical address, current saved-data digest, disposition (follow_up/reviewed), reason, counts and existing actor/time. No new table, schema, route, audit authority or independent identity. Digest covers exact selected saved administrative/configuration data and time-derived record state; review form token includes latest retained review ID, rejects stale data and concurrent replay in existing write transaction. Existing audit append rolled back on failure; no inventory/IPAM mutation. Reviewed never means conflict resolved. No automatic actions, release, or identity assertion. Historical audit records remain retained; review history shows latest 20 (full existing audit retained), address history latest 50 with link to existing filtered history; exact matching configured rows bounded at 100, rejects overflow rather than truncating conclusions. Reason bounded to 100 printable characters; do not include secrets. Archive permits read-only review, not append. Malformed displayed retained review records refuse review, no automatic repair; no claim of complete audit history, reconstruction of old Inventory metadata, independent integrity or permanent identity continuity. Latest matching digest denotes current saved-data equality, not proof of uninterrupted continuity. No policy capacity change. Review uses existing local storage protection; no new PostgreSQL support or R06 qualification.

Original register 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. INV-03/05 remain partial implementation, original historical classifications retained. INV-04/06, DSC-07/08, NTF-05 remain partial. R03 capacity deferred; R06 OPEN; R8 FROZEN; P0/P1/P2 limited convergence and Problems 1+2+5,3,4+6 stop-refactoring preserved. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not reassigned. All historical FAIL/SKIP/NOT_RUN, missing and damaged evidence preserved. Native 0/16, all four release flags false, full regression NOT_RUN, no deployment, installer/RPM rebuild, real external/device access or formal native qualification. Exact final test results detached; 28 new local tests passed preseal, not counted again. No automatic further scope.

---

# 2026-12-12 — INV-06 administrator-supplied offline review

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole direct parent 900-file Local-Management-Review-Corrective, SHA-256 `f7e007c342998b266c1ca77dc2f58748df092d3eacd00ad7942faa66d2cca3ac`. Owner deferred capacity and requested implementation; selected previously evaluated independent INV-06 offline review only, not provider synchronization or writes. Original INV-06 catalog acceptance “唯讀同步和寫入管理分開；寫入另走權限及稽核。” remains unchanged, original historical classifications unchanged. This bounded implementation is not full acceptance.

Existing Local IPAM administrator/session/CSRF/backend guard, SQLite read-only transaction, current-account recheck, registry integrity and subnet revision checks reused. Selected active subnet only; normalized manually supplied CSV (`kind,address,hostname`, DHCP/A/AAAA), at most 100 rows / 16 KiB, one reported source label and UTC capture timestamp (unverified, not future); strict format, family, hostname, duplicates and selected-subnet validation. Exact supplied rows compared with local current/cancelled record states; DHCP/DNS name-set agreement, differences or one-type-only marked as review information, never actual conflict, availability, lease validity, freshness or verified identity. Administrative labels are not hostnames. No enumeration of absent addresses, provider parser, external synchronization, device/network access, new targets or writes, retained import, scheduler, new API, data table or schema. Transient POST response uses no-store; feature does not persist input/output, not a guarantee about browser or infrastructure logging. No automatic update of IPAM, no DHCP/DNS authority. Actual network use always Unknown; no claim of real DHCP/DNS synchronization. Existing R01/R02/R04/R05 local safeguards preserved. R03 long-term capacity deferred by owner, no changes; R06 formal recovery/backend consistency remains OPEN. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not reassigned. P0/P1/P2 limited convergence, Problems 1+2+5,3,4+6 stop-refactoring, R8 FROZEN. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. All historical FAIL/SKIP/NOT_RUN and missing/damaged evidence retained. Native 0/16, all four release flags false, full regression NOT_RUN. No deployment or package rebuild. Final selected local test evidence detached, no claim of native provider or browser qualification.

---

# 2026-12-12 — Local management independent-review corrective (R01/R02/R04/R05)

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact direct parent 899-file NTF05-Local-Duty-Planning SHA-256 `b499e9efb52996f3bf5f6b1ccf060a2326635b520e0ab5ff12b7fdb539e241e5`. Owner authorized only the independent review's R01, R02, R04 and R05. No new product version, original requirement, phase or acceptance. R03 capacity policy and R06 production recovery/backend consistency qualification remain separately undecided and OPEN.

R01: existing SQLite startup, portable-copy and settings-switch guards now refuse nonempty saved setup-template storage or an unrecognized schema (including missing table with retained save/preset audit); absent unaudited table and exact empty table retain the original route. No PostgreSQL migration authority added, no CLI pre-connect change, no qualified writer fence or cross-backend consistency claim. R02: review packs cannot be implicitly overwritten via device snapshot save; ordinary legacy snapshots retain overwrite semantics, with revision-qualified update and audit in existing transaction. Explicit revision-qualified deletion of a valid current snapshot and audit are atomic; invalid rows refuse deletion/preview. Existing explicit current-template deletion semantics retained; no history/audit purge, no version-history store or deleted-body restoration added. Existing Apply function unchanged; it reuses stricter preview validation. R05: malformed/non-object/duplicate-field/nonfinite/oversize JSON and invalid review-pack rows are individually isolated from list rendering and preview selection; raw invalid data retained. Incomplete legacy object metadata can still be listed under existing display semantics but incomplete/unknown-field or invalid tags are refused for preview. No new credential access, inventory collection or deployment.

R04: IPAM validates exact schema on every authorized consistent read/write, bounded records, canonical CIDRs/addresses, ranges, labels, current uniqueness, archive/cancellation state, restoration references/cycles, retained creation/cancellation audit including detail, and latest subnet lifecycle audit. Duty validates bounded contiguous revisions, all retained payloads, duplicate JSON fields, actor/action/revision audit correspondence, UTC revision timestamp, preserved identity and exchange lineage, exact historical restore projection and origin. Corrupt/unverifiable state refuses read/mutation, no automatic repair or deletion. Existing retained audit is corroboration, not cryptographic or independently trusted evidence; not a full replay of each historical operation. Full-history validation adds bounded work and can require verified backup when audit is missing; large-history performance unqualified. Existing SQLite-only local data and role boundaries unchanged. R03 capacity/retention limits unchanged. R06 production backup/restore, HA, migration race/atomic custody remain open. No changes to formal notifications, device execution or Gemini ten tasks.

Preseal selected tests and final exact-source tests reported separately in detached evidence; interrupted attempt retained and not counted as PASS. No full regression, native PG, native browser, live device, installer or production qualification. Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1, prior historical FAIL/SKIP/NOT_RUN and missing/damaged materials preserved. P0/P1/P2 limited convergence, Problems 1+2+5,3,4+6 stop-refactoring, R8 FROZEN. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT not cancelled/reassigned. INV-04, DSC-07/08, NTF-05 PARTIAL and original classifications retained. Formal native 0/16; all four release flags false; no deployment, RPM or automatic further scope.

---

# 2026-12-12 — NTF-05 Option A local duty planning

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact direct parent 896-file DSC0708-Review-Packs SHA-256 `a82e7a2b398d5a10d51fad85c8a8322ad13f77634babb03e4191e544b8b5edd3`. Owner selected Option A (administrator-only local administrative planning, no person self-service). Original NTF-05 catalog status planned, retained audit P, P1/B, acceptance “按時區選人，沒有匹配值班時有可見處置。” and inherited scope remain unchanged. No new product version, original requirement, stage or acceptance.

Implemented separate SQLite-only local duty planning under Administration, existing administrator role, Alerts workspace visibility, session and CSRF; current administrator rechecked inside read/write transactions. Independent stable local person/team IDs and printable immutable labels, one team per person; activation/deactivation with referential validation (remove current assignments before deactivation), no account or recipient binding. One daily draft assignment per active team; explicit date and named IANA timezone, month view, unassigned slot count, holiday annotations not automatic exclusions; no intraday/weekly automatic rotation. Same-team, two-date administrative exchange request, two individually recorded administrator attestations (not personal consent), explicit approval/rejection/cancellation; pending slots locked, approval changes only the draft. Full revision journal with server UTC/actor and same-transaction existing audit, stale revision rejection, prior revision read-only view, restore planning fields as new revision retaining identities and terminal exchange history; refuse restore while pending or invalid current membership. No policy publish/export-to-policy function. Monthly draft and exchange CSV via fixed columns, existing formula escaping, admin/no-store. Labels should not contain credentials/contact details; no generic secret detection. Bounded 32 teams, 128 people, 1024 slots, 366 holiday labels, 128 exchange records, 512 revisions, 256 KiB snapshot; no automatic purge. Dates 2000–2100. Local labels are not users; same admin can record both sides, no claim of participant authentication or separation of duties. Timezone fixed while dated records/exchanges exist; past snapshots retained. No true recipient selection, routing, notification dispatch, new role, self-service, integration, adapter, device or external operation. All existing notification policy/roster/transport functions unchanged. Additive independent SQLite journal and schema marker; PostgreSQL unsupported, fail-closed existing startup, backend settings and migration guards for populated or unverifiable local storage. Empty valid journal permits existing portable flow. Do not downgrade populated DB or switch backend without qualified recovery. Exact parent disposable SQLite upgrade and backup/reopen tests passed; no production restore executor or deployment.

35 new dedicated local/synthetic/HTTP tests passed preseal; final selected tests and immutable evidence detached. Native PostgreSQL, HA, browser, real notice delivery, full regression, scale, production backup/restore NOT_RUN. Gemini SLA-01–08/NOC-03/08 BLOCKED_ENVIRONMENT, not cancelled/reassigned, 891-file handover retained; no upload or integration. INV-04 and DSC-07/08 partial. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. P0/P1/P2 limited convergence, Problems 1+2+5, 3, 4+6, P0 frozen stop-refactoring, R8 FROZEN. All historical FAIL/SKIP/NOT_RUN, missing and damaged evidence preserved; formal native 0/16, all four release flags false, Production NO-GO. No RPM rebuild, production operations or automatic further scope.

---

# 2026-12-12 — DSC-07/08 bounded monitoring review packs

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact direct parent 894-file INV04-Local-IPAM SHA-256 `a4589c46ba49b4fa6b766945cf3608ec7953be0ec67c193408f17bd29605d38d`. Owner-authorized six-family template content, family compatibility, selection and validation; original DSC-07 (CPU、Memory、介面、VPN、硬體與告警介面可選。) and DSC-08 (按能力選資源、服務和網址，分類欄位不串用。) remain original P/B. Existing six credential-free disabled starter presets, snapshot storage, feature Off by default, administrator route gate, CSRF, preview TTL/revision/digest/rows revalidation, transaction and audit preserved. No new product version, original requirement, phase, or acceptance.

New offline review-pack catalog has 11 fixed review IDs across Router/Switch/Firewall/Linux/Windows/Application, with per-family allowed selection, canonical order, dependency checks for interface-alert/interface and TLS/HTTP, no duplicates or unknown IDs. Existing template page gains fixed family-specific forms and saved/preview review summaries; reuses same template JSON and action route, no new table or Schema. Review metadata version 1 is NOT a product version. Server validates strict shape and the entire exact disabled credential-free starter snapshot before preview; existing apply re-previews and checks original digest, so altered pack data cannot silently reuse a prior preview. Existing starter and copy-from-device behavior unchanged. Pack creation does not create devices; separately explicitly reviewed existing Apply still adds only disabled starter inventory records, with no selected metadata transferred into runtime configuration. No new credential references, device commands, targets, URLs, thresholds, schedules, channel definitions, alert policies, Adapter, collection or execution. Existing CSV validator still checks Vault readiness and may read existing reference metadata on unlocked Vault; no added Vault access or secret values. Existing administrator authorization applies, no new role/authority.

Capability compatibility is only category/schema/dependency validation, not actual model, OS, deployment, source, credential or monitoring eligibility. CPU/Memory/disk depend on existing resource channels; network interfaces and interface alert selections require existing reviewed interface evidence/policy; hardware and firewall VPN are conditional on matching existing vendor measurements. Service choices on System and HTTP/TLS on Application reference existing separately reviewed settings without supplying targets. Actual capability remains Unknown. No automatic monitor creation, activation, deployment, duplication of polls, or joining saved evidence. Full DSC-07/08 operational monitor packs, confirmed real-device compatibility, and native PostgreSQL/HA/browser/scale qualification remain open. No new monitoring or discovery, no adapter expansion, no change to frozen settings or execution. Parent INV04 SQLite-only IPAM, safeguards, and open actual-observation/PostgreSQL/HA gaps unchanged. Gemini SLA-01–08 and NOC-03/08 remain BLOCKED_ENVIRONMENT, not reassigned; no integration or upload loop.

Preseal initial 70 PASS / 6 FAIL on newly authored incorrect assumption that existing CSV preview never calls Vault readiness. Test-only correction preserves original status check and checks zero additional status calls/secret reads in locked-Vault fixture; initial test and failure retained. Corrected 76 PASS and three added dedicated tests passed; final sealed evidence detached. Prior 346 selected PASS per tree and detached NET06/INV01 67 receipts remain historical evidence, not added to current test results. P0/P1/P2 limited convergence, CFG02 deferred, NOC03/08 deferred from live integration, Problems 1+2+5,3,4+6/P0 stop-refactoring, R8 FROZEN. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. Preserve all prior FAIL/SKIP/NOT_RUN, 19 missing historical volumes, 2 damaged originals, approximately 540 MB potentially overlapping missing materials. Formal native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. No deployment, RPM or automatic further scope.

---

# 2026-12-12 — original INV-04 local IPAM (bounded SQLite implementation)

**PARTIAL source implementation / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact direct parent 891-file NOC01-FLW07-Saved-Status SHA-256 `7e273968a9bb364cbb01b401673f5a0299256f36a007e7c7793e6296f05a2e92`. Owner explicitly lifts only INV-04's limited defer and authorizes a separate local administrative data model, subnet, reservation, expiry, local conflict checks, RBAC, audit and recovery. Original INV-04 N/A classification and acceptance (使用、保留、未知、到期分開，一次 Ping 沒回不等於空閒。), INV-02/NET-05 dependencies and original capability registry remain unchanged. No new product version, roadmap stage or acceptance requirement.

Actual implementation: administrator-only Inventory → Local IPAM on SQLite, existing session/CSRF checks plus transactional current-user admin check; bounded single global non-overlapping IPv4/IPv6 administrative namespace (IPv4 /8 or narrower, IPv6 /32 or narrower; no IPv4-mapped aliases, scoped literals, network/broadcast hosts in ordinary IPv4 subnets). Subnet create/archive/restore, exact local IP lookup, manually recorded reservation or administrative-use statement with explicit 1–365 day validity, cancellation and single-use restore as a NEW record with preserved cancelled history. No inferred network use: actual use is always Unknown; absence, cancellation, expiry and administrative use are not proof of address availability/occupancy. Expired current records still conflict until explicit cancellation. Archived subnet still blocks overlap. No automatic release, allocation, polling, enumeration, discovery, device operation, credentials, DHCP/DNS, external sync, new API token access, site/VRF ownership or changes to Inventory authority. Limits: 128 total subnets, 2048 total records including history, 50 records/page; no automatic purge. Current revision checked on lifecycle actions, canonical address uniqueness including expired current records, atomic existing audit, UTC time from server wall clock; no new permissions/role. Free text should not contain secrets; no generic secret detector. Read snapshots are read-only. Two new SQLite tables, partial unique indexes and isolated storage_meta schema marker; initialized atomically on SQLite bootstrap, never on GET. No global schema/release version change. Existing SQLite backup custody remains external; row recovery is explicit and isolated whole-database backup/restore tested on disposable copies. No production restore executor, no installer or live migration. PostgreSQL/HA explicitly unsupported; existing startup/backend settings/portable migration refuse persisted local IPAM or unverifiable IPAM schema to avoid silent omission. No PostgreSQL DDL or new Site/R8 execution path. Empty valid registry does not prevent existing portable migration; a damaged local file can cause a conservative backend refusal. Do not downgrade or move a populated database to an older binary, PostgreSQL, or another installation without qualified recovery. Back up whole database including audit and schema using existing approved external SQLite custody (not a live file copy); no production restoration authorized. Formal actual observation/coverage, site/VRF scopes, external sync, full native migration/recovery/concurrency/scale/browser remain open. Preseal 47 dedicated + 4 existing selected local/mock tests pass; sealed results detached; no historical tests altered.

Gemini SLA-01–08 and NOC-03/08 remain BLOCKED_ENVIRONMENT, not cancelled or reassigned; original handover retained, no upload/split loop or integration. P0/P1/P2 limited convergence, CFG02 deferred, NOC03/08 deferred from live integration; Problems 1+2+5, 3, 4+6 and P0 stop-refactoring; R8 FROZEN. Original 160/15/11, I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. Prior 247 selected PASS per tree and detached NET06/INV01 67 PASS remain distinct historical receipts. All previous FAIL/SKIP/NOT_RUN, missing/damaged originals retained. Formal native 0/16, full regression NOT_RUN, scope_complete/full_regression_green/installation_approved/release_eligible false. No deployment, RPM, product version or automatic further scope.

---

# 2026-12-12 — original B NOC-01 / FLW-07 bounded saved-status presentation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole direct parent exact 890-file NOC07-Service-Evidence SHA-256 `d499695f005dfb15a02a0fec3e1246f2818405d1bb9c800d950a5d64ea85877d`. Owner approved P2 limited convergence and read-only inventory of original V19/B76, then these two concrete presentation defects only. NOC-01: Dashboard existing SNMP authority classifications shown separately (up, unreachable, not polled, out of date, unknown/other); all unavailable = Unknown and neutral, partial unknown without down = neutral, known down = bad, all configured up = green within explicit SNMP-configured scope; no configured polling = inventory count and unknown reachability. No new status decision, threshold, device scope or read. Empty attention list no longer claims all clear when SNMP coverage is not established. FLW-07: existing Traffic views and shared history notice display pending gauge and writer-instance written/dropped/expired counters; dropped combines invalid records and capacity rejection, not UDP loss or proven queue-full count. Missing/invalid counters Unknown, actual zero retained without completeness claim, write status not a loss count, unavailable writer counters not inferred. Daily view unchanged. No new acquisition, queries, collection, parser, counter, retention, scheduler, schema, API, permission, session or execution authority. No new site/group drilldown or packet/parser diagnostics. NOC-01 and FLW-07 original B/P remain unchanged; other 74 B items retain restrictions. Two existing presentation assertions updated: stale poll no longer mislabelled as not polled; empty inventory no longer called reachable. First sealed attempt retained with 64 PASS/1 FAIL in its first batch for the obsolete empty-inventory assertion; no product code changed in the correction. Both tests retained, parent originals and historical evidence retained. 22 new dedicated tests; first preseal selected 26 PASS (not additive); exact sealed-source evidence detached. No real host/device operation, full regression, native PostgreSQL/browser, scale or installer qualification; NOT_RUN. No automatic further development.

Original 160/15/11; I1/V19/P121/N19 unchanged. P0/P1/P2 limited convergence; CFG02/INV04/NOC03/08 deferred; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 stop-refactoring. All historical FAIL/SKIP/NOT_RUN, missing/damaged originals and limitations retained. Formal native 0/16; scope_complete/full_regression_green/installation_approved/release_eligible false.

---

# 2026-12-12 — original P2 NOC-07 saved service dependency evidence

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-approved presentation-only work, sole exact parent 889-file NOC020506 SHA-256 `869b9eb379b09db59d3abc5c1d40656a950ed49278567117aa77d99278a1ec36`. Original acceptance: 讀保存證據，GET 不偷偷啟動掃描。 Existing Saved dependencies, Dependency paths and Dashboard Unhealthy dependency evidence show the admitted row's provenance, saved timestamp in UTC, returned age in seconds and configured maximum age. CONFIGURED timestamps are explicitly record times, not independent observations. Unknown/invalid values stay Unknown; configured zero age limit is not applicable; actual zero age remains zero. Age displayed to milliseconds; existing freshness and console states retained, not recalculated. No new reference/metadata exposure in Dashboard; original reference and traversal presentation in paths retained. Shared presentation helper in web_dependencies.py, used by web_mc9.py. Existing record admission, limits, graph/overlay, queries, collection, schema, permissions, session and refresh authority untouched. No new graph, API, site aggregation, topology derivation or installation. Complete unified map and native qualification remain open; original NOC-07 P unchanged. NOC-03/08 explicitly deferred, original dependencies and classifications retained. No P0 reopen. Native browser/PostgreSQL, scale and full regression NOT_RUN. Exact local test evidence detached; preseal 21 PASS, not additive. Next suggested original P2 convergence review only after separate owner approval.

Original 160/15/11; I1/V19 provisional/P121/N19; P1 limited convergence; CFG02 deferred/N, INV04 deferred; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring. All prior partial items and historical FAIL/SKIP/NOT_RUN, missing volumes, damaged originals and known limitations retained. Formal native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false.

---

# 2026-12-12 — original P2 NOC-02 / 05 / 06 bounded Dashboard layout and passive refresh

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-approved concentrated work, sole exact parent 887-file NOC-04 SHA-256 `7fd076b717781da45c226e7ec2750746cf817bb9bfef485cedefe6e31d0e85f6`. Original acceptance: NOC-02 使用者能存不同站點和值班看板。 NOC-05 必要審批待辦不因隱藏區域消失，遵守權限。 NOC-06 不重置篩選與滾動，也不延長閒置登入。 Existing Dashboard reused. Five fixed optional existing-result groups (overview, changes, traffic, correlation, analysis), selection, keyboard up/down reorder, named layouts, explicit save/load/delete/reset. Per-account browser localStorage, at most 12 profiles, validated fixed identifiers, no result payload or session/credential storage. Required approval count and Needs attention (including eligible approval details) outside optional container; original Workspace On/Hidden/Off and RBAC remain authoritative. Missing optional groups are not fabricated. Existing Maintenance link retained only where permitted; no new SLA or maintenance widget data. Names are labels, not site filters, no cross-browser synchronization, storage is not a security boundary. True per-site layouts/data and full original NOC-02/05 obligations remain open; NOC-02 retains N, NOC-05/06 P.

Opt-in 30-second automatic passive refresh and manual Refresh over the same existing `/dashboard` GET, using a dedicated refresh header and the existing passive no-touch session pattern. No new API path, database query, acquisition, schema, authority, or timeout policy. Existing Dashboard result reads and traffic parameters retained. Only the content fragment replaces current results, not the shell; current account and role must match; authorization failure/redirect/missing or mismatched content stops updates, clears dashboard content and prompts sign-in. Server rechecks current session/account/Workspace on every request. Network/read failure stops automatic updates with stale-result notice. Hidden page, open layout editor, focus within data, overlapping requests and opted-out in-flight replacement guarded. Current optional order/visibility, analysis details state, page and fullscreen scroll restored; no existing Dashboard data-filter control identified, no new site filter created. Browser fullscreen controls and bounded browser local state exercised in synthetic Node DOM, not native browser. Already loaded page cannot provide instantaneous revocation before a server check, shell links are not refreshed and remain server-authorized. Existing INV-07 blocked browser history retained, not rerun. Native browser/PostgreSQL, scale, full regression NOT_RUN. No new requirements, stages, version, acceptance, installer or deployment. Exact test evidence detached; preseal 24 PASS, not additive. Next suggested NOC-03/08 bounded multi-series precondition review only after separate approval.

Original 160/15/11; I1/V19 provisional/P121/N19; P1 limited convergence; CFG02 deferred/N, INV04 deferred; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring. All prior partial items and historical FAIL/SKIP/NOT_RUN, 19 missing registered volumes, two damaged originals and approximately 540 MB potentially overlapping missing material retained. Formal native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false.

---

# 2026-12-12 — original P2 NOC-04 bounded Dashboard ranking presentation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-authorized NOC-04, sole exact parent 886-file INV-07 SHA-256 `c1c7e6abe7e99e853cdfdab9218061a5dc0cdf021d3efa0251a92300a3c40ca3`. Original acceptance: 範圍、單位與新鮮度一致。 Original prerequisites FLW-04/05, SEN-03, NOC-02. Existing top-five local-role traffic card now describes requested and returned window, UTC window start/analysis generation/latest returned record time (overall, not per-host), available memory or PostgreSQL history (may include pending records), decimal byte volume (not throughput), inferred service/host roles and existing device/name associations. Existing source order, limits, links, collector invocation and authorization unchanged. Explicit Unknown on unavailable result, missing collector or missing metadata; empty result not proof of zero, actual zero value retained. Truncation, bounded memory coverage, history problems/lost records and collector state surfaced without raw errors. Complete coverage not established even without known warnings. Disabled feature remains hidden. No new query, acquisition, ranking calculation, widget framework, identity or execution authority. Original FLW-04/05/09 semantics and backend unchanged. Independent latency/loss ranking not established in reviewed Dashboard; SEN-03 and NOC-02 incomplete; no new measurement, per-host age or cross-source freshness threshold. Local synthetic and SQLite/loopback evidence only; selected exact-source evidence detached. Native browser/PostgreSQL, performance and full regression NOT_RUN. Inherited INV07 browser block and limitations retained. NOC-04 remains PARTIAL. Next suggested NOC-02/05/06 concentrated layout/security review only with separate approval.

Original 160/15/11; I1/V19 provisional/P121/N19; P1 limited convergence; CFG02 deferred/N, INV04 deferred; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring. All prior partial items, historical FAIL/SKIP/NOT_RUN, 19 missing registered volumes, two damaged originals and approximately 540 MB potentially overlapping missing material retained. Formal native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. No new version, requirement, stage, acceptance, installer or deployment.

---

# 2026-12-12 — original P2 INV-07 bounded asset CSV export

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-authorized INV-07, sole exact parent 885-file INV-02 SHA-256 `56fe99aab35cb17ee238f49b0c0c946528a31e4a611adea6904f58170c41d548`. Original acceptance: 可選欄位和範圍，不匯出明文憑證。 Adds local CSV download controls to existing physical topology Managed identity table, fixed ten-column allowlist, selectable columns (default device/source/UTC time), all displayed rows or one selected row. Projection derived only from same displayed values; no new server request, query, API, Schema, collection, identity matching, credential access, CMDB write or execution authority. Uses existing `_csv_cell` formula protection plus compatibility-prefix handling, standard CSV quoting, UTF-8 BOM and CRLF. Missing values remain Unknown; credential-like, control, markup and overlong text excluded from export payload and labeled Excluded (unsafe text). No arbitrary Inventory object, credential/reference field, raw payload, notes or interface detail enters export data. This is bounded field exclusion and conservative text filtering, not a general secret detector: arbitrary misclassified secrets in allowed identity strings cannot be certified by text inspection. Review before sharing; local file is outside application custody. Existing page authorization and no-store remain; the download operates solely on that loaded page, without fresh session recheck after page admission. Already loaded information cannot be recalled. No new persistent browser storage. Additional sanitized serialization of same displayed table; large-page/export resource cost not qualified. No per-field verification or current physical identity, inferred OS/module inventory or external CMDB sync. Actual local Chromium navigation blocked by environment policy ERR_BLOCKED_BY_ADMINISTRATOR; no bypass. Synthetic JS download receiver is not a real browser. Exact selected evidence detached. INV-07 remains PARTIAL. Next suggested NOC-04 existing ranking presentation only after separate approval and dependency review.

Original 160/15/11; I1/V19 provisional/P121/N19; P1 limited convergence; CFG02 deferred/N, INV04 deferred; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring. INV02 and earlier partial items unchanged. Preserve all historical FAIL/SKIP/NOT_RUN, 19 missing registered volumes, 2 damaged originals and approximately 540 MB potentially overlapping missing material. Formal native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. No new product version, requirement, phase, acceptance, installer or deployment.

---

# 2026-12-12 — original P2 INV-02 saved asset evidence presentation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-authorized bounded P2 work following P1 limited-scope convergence; sole parent 884-file FLW040509 SHA-256 `8dffd45b38d6c93f9a8236752165d0eddb1371c6da1086b46ee3199448532c4a`. Original acceptance: 欄位有來源和時間，缺資料不猜型號。 Actual gap: Managed identity display combined serial/MAC/chassis ID via fallback and omitted observation time; the existing identity projection retained ts but dropped source. The existing Web physical context now opts into source metadata from the same admitted saved identity row, through an optional keyword on the existing identity view and manager projection. Default API/CLI projection remains identical. No new query, filter, evidence admission, graph, identity matching, authorization, collection, network exploration, execution, persistence, Schema or route. The existing table now separates reported serial/MAC/ID/model and shows record-level source and observation time (UTC), with missing/invalid values Unknown; no independent per-field or current physical identity claim. Interface count is saved available rows, not hardware inventory. OS/module coverage not established; no inference or additional acquisition, other pages unchanged. Full OS/module inventory and field-level provenance remain open. No changes to frozen topology behavior; only existing Web projection and display. New synthetic and local SQLite/loopback presentation tests; final exact-source results detached. Original P1 limited convergence preserves all gaps: CFG-02 deferred/N by owner, all original classifications unchanged. INV-04 deferred pending separately approved model/authority. Next recommended INV-07 limited precondition review only, no automatic implementation. P2 order is a recommendation, not a new phase.

Original 160/15/11; I1/V19 provisional/P121/N19; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring; CFG03/04/SLA09/HIE01/HIE07/DSC03/PAU07/FLW04/05/09 PARTIAL; INV-02 remains PARTIAL. Preserve all historical FAIL/SKIP/NOT_RUN, 19 missing registered volumes, 2 damaged originals and approximately 540 MB potentially overlapping missing material. Formal native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible false. No new product version, requirement, phase, acceptance, installer or deployment. Further implementation requires separate approval.

---

# 2026-12-12 — original P1 FLW-04/05/09 report scope consistency

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole direct parent 883-file PAU-07 SHA-256 `28b92a59ce33e58186a3269eb57fb336d49a578bfcd9500bd6ebd116a540bec0`. Original requirements and independent P1 conditional scope retained. FLW-04: 已有時段、篩選、圖與匯出。 FLW-05: 只讀最新 200,000 筆不能冒充完整長時間結果。 FLW-09: port 猜服務不能冒充 DPI/NBAR，資料來源要宣告。 Actual gaps: raw view displayed 100 of up to 200 returned matches while title claimed 200; global 7-day selection is clamped to 24 hours by existing operations service; exporter ranking does not apply IP/service filter while KPIs do; rate captions previously clipped existing interval-grid denominator; direction/service/session inference and missing records needed explicit limitations. Only web_traffic presentation changed: requested and analyzed seconds, storage truncation vs memory ring notices, actual raw displayed/returned counts with upstream cap, bounded rankings, exporter/KPI scope difference, exact existing interval-grid seconds, available-only zero/empty interpretation, source/port/DPI/NBAR/AS/QoS/session semantics, same compact device caveat, and retention not guaranteed. Existing 7-day selection, query arguments and backend clamp remain unchanged. No backend, collector, analysis formula, storage, DNS, routing, query authority, new export, or execution changes. Daily view already declares missing days and non-reconstructability; unchanged. Existing raw and empty-chart/retention assertion wording updated to new contract; original tests/evidence preserved in exact parent. New local presentation tests; final exact-source evidence detached. Full long-period DB aggregation/index, exporter-unique/session accuracy, AS/QoS/DPI/NBAR, export parity and native browser/PostgreSQL remain unqualified/open. Original 160/15/11; I1/V19 provisional/P121/N19; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring; CFG03/04/SLA09/HIE01/HIE07/DSC03/PAU07/FLW04/05/09 PARTIAL. Preserve all historical FAIL/SKIP/NOT_RUN, 19 missing registered volumes, 2 damaged originals, approximately 540 MB potentially overlapping missing material. Native 0/16, full regression NOT_RUN, scope_complete/full_regression_green/installation_approved/release_eligible false. No new requirement, phase, product version, acceptance, installer or deployment. Further implementation requires separate approval.

---

# 2026-12-12 — original P1 PAU-07 recorded device maintenance overview

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner-authorized existing read-only management presentation only. Sole direct parent 882-file DSC-03 Saved Profile Evidence SHA-256 `93b906548ef548dad728ab9fd87bfc7b0a5c5f5375bdd4ef079376d3570b3a7f`. Original PAU-07 acceptance: 能查目前政策及設定者，不只顯示 Paused。 Original independent P1 review condition: only concrete cross-category consultation gap in existing rights. Existing notification pause and Stop-check timelines already expose actor, reason, expiry and cancellation; Maintenance has a separate list. The existing authenticated device-scope pause page now displays matching exact-name and all-device saved Maintenance records from the same existing Maintenance list's first 200 records, with ID/name, recorded group source if present, start/end, actor/reason, cancellation actor/time and recorded time-window state. No inference of effective policy, current incarnation, recovery, suppression or group/Sensor/Site expansion. No new query implementation; reuses `alert_lifecycle.maintenance(False)` once on the device view (the inherited list reads all maintenance rows before the display cap); added read cost is not load-qualified. No new routes, credentials, collection, execution, writes, scheduling, policy evaluation or history changes. Unavailable summary is explicitly unknown and leaves existing timelines available. Existing roles, workspace-off guard, no-store and action forms retained. No cross-site unified history or comprehensive effective-policy attribution. PAU-07 remains PARTIAL. Local synthetic rendering/doubles and isolated SQLite fixture, no native browser, PostgreSQL, real equipment, deployment or installer. Exact final test/packaging evidence detached. Original 160/15/11; I1/V19 provisional/P121/N19; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring; HIE01/HIE07/DSC03/CFG03/04/SLA09 PARTIAL. Preserve all historical FAIL/SKIP/NOT_RUN, 19 missing registered volumes, 2 damaged originals and approximately 540 MB potentially overlapping earlier missing material. Formal native 0/16, full regression NOT_RUN, scope_complete/full_regression_green/installation_approved/release_eligible false. No product version, new stage, requirement or acceptance change. Further implementation requires separate authorization.

---

# 2026-12-12 — original P1 DSC-03 saved vendor profile evidence

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Explicit owner authorization limited to existing read-only management presentation. Sole direct parent: 881-file HIE-07 Template Summary SHA-256 `6c980b5098279e5a24bf6536a99be05863b9aa394f3e813db500abc553723fcd`. Original 160 requirements / 15 groups / 11 phases; I1/V19 provisional/P121/N19; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring; CFG-03/04, SLA-09, HIE-01 and HIE-07 remain PARTIAL. Formal native 0/16, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new product version, requirement, phase, schema, endpoint, acceptance or qualification gate.

Original DSC-03 acceptance unchanged: 預覽廠牌與建議監控，未知不猜測。 Original P1 independent review preserves the existing match and saved discovery hints, deferring full recommendations. Concrete gap found in the existing SNMP vendor monitoring panel: standard Host Resources fallback can display a generic monitoring profile while omitting the explicit Unknown vendor match state; missing saved sysObjectID and unmatched saved sysObjectID were not distinguished. Preserve the single existing registry match result separately from the existing display fallback. The existing panel shows matched against saved sysObjectID (not live identity verification), Unknown for missing saved OID, Unknown for unmatched saved OID, or Unknown when profile evidence is unavailable. Standard fallback is explicitly not a vendor match. No new raw identifiers, additional data queries, profile matching logic, discovery, probing, collection, credentials, enrollment, topology, writes, permissions, scheduler or monitoring execution changes. Existing overview, standard measurements, charts and history retained. No complete discovery recommendations or new monitor suggestions; DSC-03 remains PARTIAL. Existing saved evidence is not a current identity attestation.

Preseal synthetic selection: 10 DSC-03 + 10 HIE-07 + 13 HIE-01 = 33 PASS. Exact final source and independent clean-extract receipts detached. No actual browser, database service, devices, native qualification, full regression, installer, Git or deployment. Historical FAIL/SKIP/NOT_RUN, 19 unavailable volumes, two damaged originals and approximately 540 MB potentially overlapping missing material retained; historical manifests unchanged and not re-certified as current. Parent detached delivery preserved separately. Future changes require separate authorization.

---

# 2026-12-12 — original P1 HIE-07 saved-template summary continuation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner authorized limited existing management presentation only. Sole direct parent: 880-file HIE-01 Management View SHA-256 `7a4b84a89b804d8f09af4acc50c4d28ffdd532b05c171e7be7ac76910a758ed3`. Original 160 requirements / 15 groups / 11 phases; I1/V19 provisional/P121/N19; R8 FROZEN; Problems 1+2+5, 3, 4+6 and P0 PARTIAL stop-refactoring; CFG-03/04, SLA-09 and HIE-01 remain PARTIAL. Formal native 0/16, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new version, requirement, phase, schema, endpoint, acceptance or qualification gate.

Original HIE-07 acceptance unchanged: 快照新增與持續繼承分開呈現。 The original P1 independent review confirms existing template snapshot and Groups rollout/inheritance explanations; those are retained rather than reimplemented. HIE-01 separates ordinary groups, selected policy parents and Site rosters; the unified Site/Device/Sensor subtree is still incomplete. The bounded existing administrator template-list view does not depend on that missing subtree. Existing device tag edit/search/add and template save/delete/preview/apply remain unchanged. Concrete gap: saved template tags and selected monitoring fields were visible only within expanded raw JSON, not directly comparable in the list. Added read-only escaped saved tags and field-presence/category summaries for port, URL, SNMP, recorded Ping profile and saved Flow-on setting, using only the already loaded saved template record. Unknown field shapes are not echoed by the new summary; no new raw setting values, credentials, live status, count of checks or validation claims. Existing details/preview and admin/optional-feature gate remain intact. No new inventory or policy queries, data acquisition, writes, enrollment, monitor_checks changes, scheduling, policy evaluation, inheritance, assignment, authorization or execution authority. No continuous tag inheritance or complete monitoring packages; no HIE-01 completion claim. HIE-07 remains PARTIAL; do not reopen frozen scopes.

Preseal selected synthetic tests: 10 HIE-07 + 13 HIE-01 = 23 PASS, 0 FAIL/ERROR/SKIP. Exact sealed work and independent clean extraction verified by detached records; no actual database service, browser, native, full regression, installer, deployment or live device operations. Historical FAIL/SKIP/NOT_RUN, historical source manifests, missing 19 volumes, 2 damaged originals and approximately 540 MB earlier missing material retained without recovery claim. Parent detached delivery retained separately; original register and prior roadmap text unchanged. Further development requires explicit owner authorization.

---

# 2026-12-12 — original P1 HIE-01 management presentation continuation

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Owner approved bounded existing-authority management presentation only. Sole direct parent: 878-file SLA09-Unicode-Report SHA-256 `0af8d9a7046edd9abdb5aeb62613801c30c1211b9b006e7eb6dfd1888bb5551e`. Original 160 requirements / 15 groups / 11 stages; I1/V19 provisional/P121/N19; R8 FROZEN; P0 and Problems 1+2+5, 3, 4+6 PARTIAL stop-refactoring. CFG-03/04 and SLA-09 prior bounded implementations remain PARTIAL. Formal native 0/16; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new product version, schema, requirement, phase, acceptance or gate.

Confirmed parent `/groups` had ordinary membership and configured policy parents as separate flat tables. Added read-only configured-parent nested list using the same existing optional policy gate and already loaded group/device/policy records, ordinary unclassified and no-selected-parent lists separately. Invalid parent, membership, cycle, depth or duplicate policy records refuse the new tree rather than infer a hierarchy. Each device appears at most once in the policy tree including its no-parent list; ordinary group membership can still overlap. Existing tables, forms and policy evaluation remain unchanged. Existing admin-only optional `/sites` page shows linked saved members and no recorded Site assignment; absence is explicitly not proof of central ownership. Groups links to Sites only for admin with the existing Site feature enabled. No new endpoint, credentials, schema, collection, poll, scheduling, authorization, site assignment, inheritance, identity, or write path. Existing device detail links are used rather than new Sensor enumeration. No unified cross-Site Sensor subtree or complete HIE-01 acceptance claim; original acceptance remains unchanged. This is presentation of existing records, not an atomic cross-view snapshot or new runtime authority.

Selected synthetic renderer and mocked existing-page tests: final work run 13 PASS, 0 FAIL/SKIP; earlier 11 PASS and intermediate 12 PASS/1 test-fixture failure retained (the handler sends rather than returns response; corrected test double only). Exact sealed work and clean verification in detached evidence; no real browser, database service, device, native or full regression executed. No deployment, Git repository changes, installer or RPM rebuild. Historical source manifests remain historical; detached Candidate-Manifest describes exact current source. Prior detached source/evidence/roadmap/requirement files preserved separately; earlier historical FAIL/SKIP/NOT_RUN and missing historical volumes remain unchanged. Future work requires separate owner authorization.

---

# 2026-12-11 Taipei — original Problem 4+6: offline check editor

**Current continuation; older sections are historical.** Exact sole parent: 871-file Persisted-Monitor-Config SHA-256 `fae80e2d48a396c5348009ee23b47261bcfe94bdc9ce21cc58491368b0148421`. Original root, frozen Problems 1+2+5 and 3 and previous Problem 4 retention unchanged. 4+6 remain PARTIAL / IMPLEMENTED_TESTING_DEFERRED. R8 FROZEN; 160 requirements / 15 groups / 11 stages; I1/V19/P121/N19 unchanged; formal native 0/16; Production NO-GO; scope_complete=false, full_regression_green=false, release_eligible=false, installation_approved=false. No new product version, requirement, stage, acceptance gate, deployment or installation.

Actual Problem 6 product implementation: existing authorized SQLite device editor provides nine separate whole-group replacement sections (TCP/UDP, DNS, NTP, SQL health, vCenter, Hyper-V, Azure health, Cloud read, HTTP/TLS). This is configuration-only UI, using the same existing marker grammar and existing validators, not new per-field typed forms or acquisition. Inputs are write-only; unchecked groups preserve saved text and selected groups replace the entire existing group; blank selection removes explicit group entries (HTTP retains pre-existing implicit default-host semantics). Inactive or mixed fields, duplicate replacement selections, cross-group markers and unselected nonempty fields refuse. Non-selected tokens keep their relative order; when no group changes, the original string is retained. Selected group editing normalizes delimiters; legacy permissive HTTP parsing and saved-map behavior remain, not full strict validation. No additional target grammar, quota, credential authority, scheduler/worker or R8 admission. Legacy inventory remains the sole runtime authority; existing persisted catalog is still a configuration mirror. No schema/migration or Problem 4 retention changes.

Both offline preview and save use the same materialization function and pre-existing copy URL retargeting semantics; preview checks an exact local read snapshot and never writes or runs a connection/Vault operation. Structured editor request checks opaque per-session HMAC (private server-held key, not browser-visible CSRF) over inventory and catalog snapshot, with a second check under the existing local DB lock before save-side effects. Missing/deleted/stale snapshots, catalog drift, or ambiguous requests refuse. This is local stale-editor protection, not cross-process CAS, not a permission credential and not a guarantee against all concurrent rename/Vault/DB failures. Existing authorization and CSRF unchanged. The actual local HTTP test verifies existing DNS expectation edit retains all catalog IDs, increments its revision and leaves historical sample rows unchanged. Retargeted copy uses new IDs. No retrospective history UUID linkage or runtime cutover. New structured editor deliberately does not admit live connection tests or Save and check now; old legacy request paths unchanged, PostgreSQL continues existing unqualified legacy UI. This is a user-visible limitation/tradeoff, not a new execution path. Restore of equivalent native UI test workflow deferred.

Sensitive-data handling: new structured form displays only existing per-kind counts/status/revisions, not stored raw targets/expectations. Raw replacements and tokens are excluded from error drafts; generic errors and offline preview contain no raw configuration values. Existing response no-store policy remains. Private HMAC key not emitted. This is not database encryption, complete application-wide redaction or a change to existing credentials/other pages/browser memory. Existing persisted catalog and legacy inventory still hold raw config; backups are sensitive. Native browser interaction, cross-process concurrency, fully typed adapter forms, full historical ID binding, PostgreSQL config model, single authority and native qualification remain incomplete. No external acquisition or delivery executed.

Actual final local tests: 38 focus (22 new, 16 existing) +18 exact prior compatibility =56 distinct PASS, all prior 34 selected cases included; actual loopback HTTP GET/POST with no external contact. Initial 14, 30, 31 and earlier compatibility 18 PASS are retained but not double counted. Final shared JS Node syntax PASS; no browser clicks. Native PostgreSQL/full regression NOT_RUN; inherited actual parent migration evidence not rerun. All earlier FAIL/SKIP/NOT_RUN retained. Artifact checks will be independently recorded in the accompanying gate.

---

# 2026-12-11 Taipei — original Problem 4+6: persisted monitor configuration

**Current continuation; prior sections are historical.** Exact sole parent: 870-file Policy-Retention-Shared-Config SHA-256 `70b923bc03cf1c84e0320b69996389958e96cd9a4d21bc64bcae88d87ae82461`. Original root and frozen Problem 3 unchanged. Original 1+2+5 and 3 remain PARTIAL / owner-approved stop-refactoring; 4+6 remain PARTIAL / IMPLEMENTED_TESTING_DEFERRED. R8 FROZEN; 160 requirements / 15 groups / 11 stages; I1/V19/P121/N19 unchanged; formal native 0/16; Production NO-GO; scope_complete=false, full_regression_green=false, release_eligible=false, installation_approved=false; no deployment/installation/new product version or gate.

Actual Problem 6 source: SQLite-only persisted `monitor_checks` catalog with UUID ID, existing device/kind/target identity, normalized expectation JSON, host digest and configuration revision. Unique device/kind/target, foreign key rename/delete cascade. Local additive migration uses the existing transaction manager, creates table, pages legacy inventory in batches of 128, writes catalog and migration marker atomically. No change to legacy inventory fields or raw sample/history. Migration marker is checked on restart; table/marker disagreement refuses startup. Existing inventory upsert synchronizes changed host/type/port/URL configuration in the same transaction; unchanged targets retain ID; expectation-only changes increment revision; host changes or removed/recreated targets create new IDs; rename preserves catalog ID; delete cascades. Prior catalog/config mismatch rejects a changed configuration edit; unrelated edits keep existing behavior. No automatic repair of drift or retroactive history rebinding. This is a persisted configuration catalog, not the single runtime authority. Legacy fields still control existing execution. Duplicate HTTP identity continues to follow existing saved-map last-value semantics (scheduler list unchanged). Invalid legacy advanced markers are retained in legacy fields, omitted by existing permissive parser, and shown as LEGACY_INVALID. Existing permissive port/HTTP parser behavior remains; offline preview is not full strict validation. Existing raw configuration target/expectation strings are duplicated inside the same core DB (not Vault reads); operator-entered URL paths/query or marker strings may be sensitive; treat the DB and backups as sensitive. No new raw configuration display or secret fields in catalog UI.

Existing authorized device editor now shows persisted per-kind counts/revisions and status; draft offline preview posts only selected configuration fields and existing CSRF to existing /device-save, before save/Vault/manager access. Preview returns per-kind counts and expectation presence, no raw target/expectation or secret echo, no connection tests. Existing roles/CSRF checked. Browser JS behavior not natively qualified. Existing specialized editable System/HTTP sections remain; full per-adapter dedicated editable forms and single config authority not implemented. Scheduler/worker/collection/Vault admission/R8 unchanged. Existing SQLite-to-PostgreSQL copy refuses before target access when catalog contains stable IDs; PostgreSQL catalog and identity-preserving migration not qualified, do not use as a conversion path. This is a Problem 6 compatibility guard only, not reopening Problem 3. No cross-backend or actual external test/connection expansion.

Actual local tests: 15 selected Problem 6 (12 newly added, 3 existing), 19 selected existing compatibility (including previous Problem 4 retention), 34 distinct PASS worktree. Actual exact-parent SQLite DB created by unmodified 870-file source, migrated by candidate; original inventory and monitor_results equal, 3 catalog rows, reopened IDs equal. Initial 12 PASS run retained but not counted twice. Selected tests include transactional migration rollback, config insert rollback, rename/recreate/host changes, legacy invalid visibility, drift refusal, migration guard, pure preview and actual local HTTP/CSRF. No real external network checks or transmissions. Exact final source clean-extract evidence in detached Verification. Native PostgreSQL/full regression NOT_RUN; inherited BLOCKED_ENVIRONMENT, all historical FAIL/SKIP/NOT_RUN retained. Migration workload total unqualified (paged reads, one root transaction); SQLite production install/upgrade/restore, browser actions, historical identity rebinding and all per-kind editors remain unverified/incomplete. No new acceptance gates. Prior complete delivery embedded byte-for-byte in evidence; original handover volumes retained separately.

---

# 2026-12-11 Taipei — 原問題 4+6：Policy retention / shared saved configuration

**Current authoritative continuation; historical sections below are preserved, not current status.**
Owner explicitly approved Problem 3 PARTIAL stop-refactoring, retaining every unresolved functional/native boundary. Exact sole parent: 867-file Postgres-Result-Loss SHA-256 `f9a1ebd51b20ac3b21d41b5b9fb2fbdf609df67bc1b2ae33a2902b93c1a5d96e`; original 866-file root `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` unchanged. First 1+2+5 PARTIAL stop-refactor, Problem 3 PARTIAL stop-refactor; original 4+6 now PARTIAL / IMPLEMENTED_TESTING_DEFERRED. R8 FROZEN. 160 original requirements / 15 groups / 11 original stages; I=1 V=19 provisional P=121 N=19. Formal native 0/16, Production NO-GO, scope_complete=false, full_regression_green=false, release_eligible=false, installation_approved=false; installer NOT_BUILT.

Problem 4 actual local implementation: remove hard 128-save ceiling only on SQLite; retain most recent 128 revisions and every older revision referenced by explicit historical policy identity (tracked route audit, legacy intent, new independent HTTPS staging reference). Retain old save-audit lineage as evidence, not a consumer pin. Use existing transaction for save/CAS, bounded deletion (at most 32 rows per save), explicit deletion audit, and rollback on invalid/missing identity, opaque independent HTTPS/email history or incomplete historical alert attempt references. Validate exact referenced revision/body digest. Legacy intent pins exact selected revision in a transaction before the existing send path; new independent staging records exact policy revision with its existing policy proof in the same staging transaction; no transport, retry, destination, credential, public API or admission expansion. Existing PostgreSQL runtime remains closed and its internal cap unchanged. Current UI displays retained count and retention explanation. No new schema/migration. Existing immutable audit history remains required; old unresolvable records can block a subsequent save once cleanup is needed; do not infer or fabricate references. No separate audit retention, historical reconstruction, indexed reference catalog, restore/HA qualification, or production-scale reference-scan performance evidence. Deletion batch bounded, reference scan paged but total scan/pin cardinality is not bounded by a fixed cap. No physical disk reclamation claim.

Problem 6 actual local implementation: `monitor_checks.py` shares existing advanced marker validators and canonical saved-target parser between `monitor.saved_check_targets` and the existing strict device editor path (`web_forms.py`), preserving port/HTTP identity, existing default/duplicate semantics, adapter validation, and existing configuration fields. This is a shared parsing module, **not** a persisted `monitor_checks` table or new target authority. No scheduler, worker, Site/R8 or network-test path modification. Remaining: formal persisted monitor_checks model and migration, dedicated per-kind editor/preview/test and single configuration/execution path, identity continuity and complete cross-backend/native qualification. Existing scheduler remains separate; HTTP duplicate-list vs saved-map distinction deliberately retained. Do not reopen Problem 3 to accomplish this.

Actual local evidence: 14 new tests PASS (10 retention, 3 config, 1 independent staging reference); 15 selected existing compatibility tests PASS in three five-case batches. Parent diagnostic with unmodified product and new 1000-save test fails at save 129 (exit 1). Candidate actually executes 1000 reviewed saves, keeps revisions 1/12/129 plus 873..1000 (131 total), 869 audited deletions; each deletion batch <=32. Initial 13 PASS/1 FAIL was a test expectation error (revision 2 remains in newest 128 at save 129; corrected test checks after save 130); original log retained. No external Provider/SMTP/HTTPS transmission performed; fixtures/local console only. Exact ZIP clean-extract evidence reported in detached Verification. Native PostgreSQL NOT_RUN / inherited BLOCKED_ENVIRONMENT; full product regression NOT_RUN; preserve all prior FAIL/SKIP/NOT_RUN, including 11 historical unresolved FAIL and loopback Ping FAIL. No new product version, stage, requirement, acceptance gate, deployment, installation, R8 change or new runtime admission. Original PRODUCT_CAPABILITIES.json unchanged. Original three handover volumes remain separately retained; previous complete delivery retained byte-for-byte in accumulated evidence.

---

## 2026-12-11 — 原問題 3：Notification terminal recovery

唯一直接父代 867 檔 Cross-Category-Recovery `80c5cbef69985ce20740f54f109d98d64dc7111b97638971c988d3b67f5b6eb0`；原始 866 檔根基準 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` 不變。

實際修正 `notification_receipts.py` 中六個既有 recipient terminal recovery 分支（authority revoked, invalid/uncertain evidence, exhausted retry budget, fixed route drift, no known retryable recipients, previous legacy attempt）。沿用既有交易：終止決定不授權傳送，拒絕早於原 Delivery 建立/最後 Attempt 的時間；保存前核對原 Delivery 與先前讀取的 Recipient Projection；只容許原有 RETRY→SUPPRESSED/EXHAUSTED 語意；保留舊 Journal、Attempt 次數及其餘 Delivery 欄位。提交前核對實際資料列而非只信任方法回執。超出既有 32 recipients / 1024 journal 範圍拒絕保存，不截斷或重新提交；可能留待人工處理，未增設新的恢復入口。既有 suppress、正常 claim/complete、SMTP/HTTPS 傳輸/路由權威及其他程式不變。非 SQLite 的 Advanced Notification 入口仍封閉。此為已讀資料的終止保存一致性，不是跨節點資格、歷史防竄改或送達證明。

新增六個參數化本地測試：每個測試確認時鐘倒退拒絕、故障注入造成歷史或 Delivery 變更時完整 rollback、移除故障後正常終止且不產生可重送工作。未修改產品程式的精確父代另掛入相同新測試（test harness only），6 FAIL（第一個倒退時間斷言未拒絕，未進入後續故障注入斷言），本次 6 PASS。父代診斷保留，不當作候選 FAIL 或歷史正式失敗關閉。工作來源 119 主模組 + 16 相容性 = 135 distinct PASS, 0 FAIL/ERROR/SKIP, two pytest exit 0. 包含父代原 126 個案例、6 新案例及 3 既有相容性案例。初次 6 PASS 重疊不重複計數。精確 ZIP clean-extract 結果另見 Verification。原生 PostgreSQL NOT_RUN（繼承 BLOCKED_ENVIRONMENT），完整 regression NOT_RUN，未重新探測環境，非原生 SQL/HA 資格。

原 160/15/11、I1/V19/P121/N19、第一組 1+2+5 PARTIAL 停止重構、4+6 NOT_STARTED、R8 FROZEN、正式 0/16、Problem 3 PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO、所有 release flags false 保留。原有 11 歷史未解 FAIL、loopback Ping FAIL、全部 SKIP/NOT_RUN 保留。完整跨後端保存、Durable Worker 接線、Credential/Vault/Seed、共用時間及 HA 仍未完成。不再細分已完成單列/Bundle 核對；只處理具體殘餘缺陷。沒有新增需求、版本、階段、Schema、Migration、驗收或部署/安裝。

---

# NetConfig — 原問題 3 Worker Lifecycle / Recovery 續作

2026-12-11T19:42:47+08:00。**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO**。

唯一直接父代：867 檔 Work-Authority-Continuation，SHA-256 `21866dea4b2a38cabd996a01d1094cbcac7dff0f7971b1da4eb4a2e8e0de4017`，已核對 867/867 檔案 SHA/size/mode；原始 866 檔根基準 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` 不變。本次不是新產品版本、階段、需求或正式驗收門檻。160/15/11，I1/V19 provisional/P121/N19；第一組 1+2+5 PARTIAL（業主批准停止重構）；問題 3 PARTIAL；4+6 NOT_STARTED；R8 FROZEN。正式原生 0/16；scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false；installer NOT_BUILT。

## 實際功能差異（九個產品模組；十二個新增本地測試）

- `monitor.py` / `monitor_schedule.py`: 原 PostgreSQL 已准入的 Manual Port/HTTP 不再走直接同步檢查；接入現有受限 CheckProcess Worker、原設備級 session claim、deadline、等待中每 250ms 權威再核對，及取得結果前後再核對。沒有新增目標種類或 Provider 准入。真實 Manager 必須持有同一 PostgreSQL session generation 的 node identity lock，ACTIVE 且 instance_id 精確相符；publication transaction 持有 cluster node row FOR SHARE 防止 drain/instance 替換跨越提交。失去權威丟棄結果，不產生假 Unknown。Scheduled launch 保存設備 created/updated，變更則 stop/discard；提交前後再核對既有 poller 與設備 claim。
- `monitor_schedule.py`: Manual 未確認退出的 process handles 保留同一 claim；同程序下一個明確新請求僅能在所有原 handles 確認退出後退休舊 claim，不採用舊結果或自動重播。Scheduled drain 嘗試所有 slots，未退出者保留；未完成的 drain 阻止重新綁定/准入；下一 poller pass 重試 drain。已退出後解鎖例外仍清理本地 file claim，PG ambiguous session authority 保守保留。這是同程序/session 保護，不是 durable distributed monitor lease，也不能證明跨節點舊程序已停止；程序死亡/獨立 primary 後無此記憶體證據。通用 durable task queue 尚未接管每次 Manual/Scheduled/SNMP 工作；此必要缺口保持 OPEN。
- `postgres_core.py`, `cli.py`, `ha.py`: 既有 PostgreSQL generic durable task enqueue 改為 owning transaction RETURNING receipt；正常既有 CLI enqueue/claim/renew/finish/requeue 及 HA expired recovery 使用資料庫交易內 clock_timestamp()（非各操作節點 wall clock）。明確數值 timestamp 的既有 API/測試呼叫保留。拒絕非有限/非正值時間及非有限 lease；claim/recovery 增加 updated_ts monotonic 條件；expiry 仍 RECOVERY_REQUIRED、非 replay-safe 不得重排。此為 generic task time authority，非所有產品時鐘或 failover-independent clock 保證。
- `monitor_persistence.py`, `ping_monitor.py`: 既有 PG Scheduled Ping 保存鎖住 exact device row、保存前後核對 incarnation、配置、owner；transaction 內發現變更 rollback。PG Manual Ping 原路徑無有效 poller publication authority，現在在 launch 前明確拒絕，避免未經驗證執行。未宣稱 PG Ping 完整 Current/raw receipt parity。中央 SNMP 原本 guarded credential proof 現於 DB commit 前再驗證；projection 期間 credential epoch 改變則回滾資料、保留 pending cycle；Vault 變更本身非 DB rollback。既有 SNMP raw/bundle/projection SQLite-only 條件維持。未建立跨節點 Vault/credential 共用權威，也未移除任何 advanced Adapter 限制。
- `cloud_read_adapter.py`: 恢復/清理 durable waiters 前驗證整個有界佇列的 first_ts 與 now；時鐘倒退/無效時拒絕清除及 manual replay，保留確切 sequence、credential binding 與舊 expired row 清理語意。未改 provider admission；未實作真正 PG 多節點 shared Vault、DB-clock FIFO、failover Recovery。
- `notification_receipts.py`: 既有 legacy SMTP admission 拒絕無效時間及 created_ts 在未來的 row；completion 拒絕時間倒退並在原 transaction 鎖住 exact row、整份 admitted receipt 比對；不將 stale receipt 標為 SENT。UNKNOWN 仍 terminal、不自動重送。未開放 advanced policy SMTP/HTTPS PG、未建立 cross-node secret/seed authority 或完整 advanced delivery recovery。

## 本次實際證據（非原生 PG 驗收）

- Final selected disjoint batches: A 60 PASS / 0 FAIL (exit 0); B 54 PASS / 1 FAIL (exit 1); C 111 PASS / 0 FAIL (exit 0)。合計 **225 PASS / 1 FAIL / 0 ERROR / 0 SKIP，226 distinct cases**。測試包含本地 SQLite、PG protocol doubles、既有本地驗證；不代表原生 PostgreSQL。新增 12 項本地/協定替身案例均 PASS。不是 full regression。
- B 的 exact `tests.test_sensor_channels_ping::test_real_loopback_worker_normalizes_and_saves_one_check` 得到 unknown 而非 up。精確未改父代同一案例獨立重現 FAIL（exit 1），本次候選獨立重現 FAIL（exit 1）；原斷言未改、未 xfail/skip。只可說所選 226 案例內未發現新 failure identity，不能宣稱完整產品零 regression。既有 11 個歷史 unresolved FAIL 原文保留，不合併不明重疊失敗數。
- Existing four native cases: NETCONFIG_INTEGRATION=1 pytest exit 0, **0 PASS / 4 SKIP**，均缺 psycopg，test body NOT_RUN / BLOCKED_ENVIRONMENT。未以 SQLite 代替，也未重新探測/安裝環境。未執行 true PostgreSQL SQL、native HA、獨立主庫/混合版本、外部 provider/SMTP 實際送達。既有 R8 hold tests 的本地證據不構成解除 R8。
- Earlier 39/39、222 PASS/1 FAIL、225 PASS/1 FAIL interim execution、所有 raw JUnit/log/exit 及父代重現完整保留，非加總；先前全部 11 historical FAIL、SKIP/NOT_RUN、Native 0/16、全部原 acceptance boundaries 保留。Clean-extract supplement 另列，不與 source results 相加。

## 剩餘原問題 3 功能（不新增 scope）

Durable monitor lease 與每次 Manual/Scheduled Worker claim/renew/finish/recovery 的原子整合；真正 cross-node worker termination/recovery（same-process handle 不足）；完整 PG Ping/SNMP/advanced Adapter Current/raw/receipt/storage/acquisition；跨節點 Credential/Vault/OS seed 權威；Cloud PG shared clock/FIFO/expiry/failover；advanced SMTP/HTTPS delivery recovery；genuine PG/HA/mixed-version qualification。現有封閉入口不解除。沒有新部署、安裝、外部裝置操作、產品版本、階段、正式驗收要求，未改 R8 專用原始碼或產品 register。

歷史 product/release manifests 仍屬其原交付；本次 detached Candidate-Manifest 為精確來源 authority，非新 installer 或重建歷史 release artifact。完整 Roadmap/Status/Development/AI Handoff 及 160 盤點舊文不刪除。

---

# 完整前期文件（原文保留）

# NetConfig — 原問題 3 Work Authority 功能續作

2026-12-11T19:15:35+08:00。**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO**。

唯一直接父代：867 檔 Shared-Storage-Authority，SHA-256 `dd87cc041125addc9af6b284ae7e63c4edfac0dcf7616262caac8550cd82b2cc`；原始 866 檔根基準 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` 保留。不是新版本、新階段、新需求或驗收門檻。第一組 1+2+5 PARTIAL，業主已批准停止重構；問題 3 PARTIAL；4+6 NOT_STARTED；R8 FROZEN。160/15/11、I1/V19 provisional/P121/N19 不變。正式 native 0/16；full regression NOT_RUN；installer NOT_BUILT；scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false。

## 實際產品程式碼

- `postgres_core.py`: PostgreSQL Renew/Finish use exact token/generation/worker/state/unexpired/monotonic updated-time predicates, UPDATE RETURNING receipt inside an owning transaction, no postcommit reread. Renew never shortens lease. Requeue locks original recovery row, checks replay_safe=1, exact claim token/generation and timestamp, returns its own committed receipt. Nested mutation and nonfinite clocks refused. Existing claim/expiry recovery remain, no automatic replay. Caller-supplied time contract retained: cross-node trusted clock and independent fencing are NOT established. Existing generic task queue is not wired as a durable monitor execution lease.
- `postgres_core.py`, `monitor_schedule.py`, `monitor.py`: existing PG central manual service and scheduled jobs share a conservative exclusive per-device session advisory claim; same-session reentry denied, exact unique local receipt and connection generation checked, stale release cannot unlock subsequent acquisition, no reacquisition on publish. Manual service publication uses owning transaction; scheduled publication rechecks exact device claim and poller leadership; stale active worker is stopped/discarded without fabricating Unknown. Per-device serialization (rather than target concurrency) is an intentional conservative PG-only restriction. SQLite local behavior preserved. Session lock is not proof of worker termination after connection loss; no new advanced adapter, Ping manual PG, SNMP legacy, Stop-check PG, or physical HA admission. Manual Ping previously cannot publish without poller leadership and is not enabled here. Distributed task renew/finish are not connected to all manual/scheduled/SNMP execution; durable lease/drain/recovery integration remains OPEN.
- `monitor_persistence.py`: internal advanced adapter storage locks exact PostgreSQL device row before current configuration read, rechecks incarnation/configuration/ownership after projection, rolls back if changed; existing strict current/raw/Channel/alert transaction retained. Public advanced PostgreSQL adapter paths still refused. No native adapter acceptance; Ping/SNMP cross-backend receipt/credential integration remains OPEN.
- `notification_policy.py`: internal PostgreSQL CAS rejects nested save and checks exact stored latest body/revision following audit, prior seed/recipient drift checks retained; no advanced runtime activation, no change to 128 revision cap. Cross-node seed/Vault and delivery recovery remain OPEN.
- `cloud_read_adapter.py`: fixed actual undefined `own` variable when retiring invalid/stale waiter, now exact row sequence; validate bounded waiter timestamps before expiry deletion, so observed clock rewind refuses mutation. No change to provider admission. Native two-node FIFO, clock/Vault authority, failover recovery remain OPEN.
- Existing four native test identities retained, extended original budget/claim case with renew and peer device-exclusion assertions. Five new local/protocol-double cases in existing test module. No new formal acceptance gate. No R8 source or product register change.

## 實際測試證據

Final exact-source selected runs in four disjoint batches: 23 + 34 + 10 + 18 = **85 PASS / 0 FAIL / 0 ERROR / 0 SKIP**, XML + log preserved. Local SQLite and PG protocol doubles are not native PG evidence. Existing four native tests invoked with NETCONFIG_INTEGRATION=1: **0 PASS / 4 SKIP**, missing psycopg, bodies NOT_RUN / BLOCKED_ENVIRONMENT. Full product regression NOT_RUN. Earlier interim 32 PASS and 23 PASS not additive; first broad invocation timed out after progress including F, no final counts; bounded reproduction recorded 14 PASS / 1 FAIL (child ModuleNotFoundError, PYTHONPATH not exported); correct environment rerun passed; second broad invocation timed out before final report (excluded). All these logs and prior 11 historical unresolved failures, SKIP and NOT_RUN preserved. No claim of SQL correctness from native execution, no SQLite substitution, no real external provider or SMTP delivery, no deployment, Git, installer, or R8 mutation.

## 原問題 3 尚未完成（原範圍不變）

Advanced adapter acquisition/receipt including Ping and SNMP and shared credential authority; durable manual/scheduled task lifecycle and stop/drain across node/session loss; DB clock authority and actual multi-node FIFO/expiry/recovery; shared seed/Vault and advanced notification transport/receipt recovery; mixed-version migration, independent-primary and true PostgreSQL HA qualification. Preserve all runtime restrictions, first group stop-restructuring decision, problem 4+6 untouched, R8 frozen. This continuation is not full problem-3 closure. The original product artifacts/manifests in source are historical, not rebuilt or new installer claims; detached Candidate-Manifest is exact current source authority.

---

# 完整前期文件（原文保留）

# NetConfig — 原問題 3 Shared Storage / Authority 功能續作

2026-12-11T19:01:07+08:00。**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO**。

唯一直接父代：866 檔 Postgres-Shared-Storage-Quota-SMTP-Admission，SHA-256 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80`。不是新產品版本、階段、需求或驗收門檻。第一組 1+2+5 PARTIAL（業主已批准停止重構）；問題 3 PARTIAL；4+6 NOT_STARTED；R8 FROZEN。原始 160/15/11、I1/V19 provisional/P121/N19 不變。正式 native 0/16；full regression NOT_RUN；installer NOT_BUILT；scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false。

## 實際程式碼

- `monitor_persistence.py`, `monitor.py`, `service_channels.py`: internal completed-observation storage pipeline includes existing validators, exact current configuration/updated/ownership checks (including advanced-adapter legacy tokens), current/raw/retained receipt and strict Channel/scalar/alert transaction. Internal PostgreSQL advanced adapter projection requires an owning strict transaction. Public persist, scheduler, manual, public normalization and live current-read admission continue to refuse unqualified advanced PostgreSQL adapters. No new DNS/NTP/SQL/vCenter/Hyper-V/Azure/Cloud provider execution path; no Ping/SNMP completion or cross-node credential authority claim. Only DNS internal native projection check authored, not run.
- `notification_policy.py`: shared internal reviewed revision storage CAS; exact seed snapshot, recipient allow-list, current revision, canonical proposed body, generated revision receipt and audit under one shared write transaction; recheck seed/allow-list before insert and after audit, rollback on observed drift. Public read/review/save and advanced delivery stay SQLite-gated; retain 128 cap (problem 4 untouched). No shared OS seed/Vault, HTTPS/SMTP receipt recovery or mixed-version closure.
- `cloud_read_adapter.py`: existing FIFO queue ordering/expiry, exact own credential/bucket/sequence binding, bounded queue deferral and all-or-none multi-bucket reserve in one owning shared transaction. Retire stale exact waiter, never inherit old queue position; overlapping older waiter first, independent bucket can proceed. Public Cloud/Azure runtime admissions unchanged. Cross-node trusted clock, Vault credential identity, restart/failover and actual two-process FIFO still unverified.
- `postgres_core.py`: dedicated retryable transactions now use owning wrapper; claim/recovery receipts read inside locked transaction, no postcommit reread adoption; reject nested claims before durable commit; advisory side-effect SELECTs not replayed; advisory ownership serialized against reconnect. `monitor_schedule.py`: existing singleton poller binds exact session generation, cancels stale workers when generation changes, refuses stale publish inside owning transaction, no fabricated Unknown when ownership is lost. No new distributed scheduler/lease authority or independent-primary fencing; pre-existing manual PG execution remains process-local, external worker stop after network/session loss and exact lease renew/finish/requeue across nodes remain open. R8 source untouched.

## 實際驗證

- Final focused run: 67 PASS / 0 FAIL / 0 ERROR / 0 SKIP; 67 cases; exit 0. Includes local SQLite behavior and PostgreSQL protocol doubles; neither is native PG evidence.
- Existing four native integration identities retained, original assertions kept, added internal DNS/current/Channel, FIFO/claim/recovery and notification CAS checks inside existing cases. Actual final execution: 0 PASS / 4 SKIP; psycopg import absent; native bodies NOT_RUN / BLOCKED_ENVIRONMENT. No genuine SQL or transaction defect confirmed/fixed by native execution; no SQLite substitute.
- Earlier intermediate focused runs (56 and 66 PASS) are preserved separately, not additive. Earlier broad run terminated at tool timeout without final JUnit/counts; NOT_RUN_TO_COMPLETION. Final full-product regression NOT_RUN.
- Original exact parent 94 PASS/1 FAIL/4 SKIP per tree, 11 unresolved historical failures, all historical SKIP/NOT_RUN preserved in prior delivery (nested in evidence); do not credit old tests to new source. No change to prior failing assertion.
- Environment recheck: no postgres/pg_ctl/initdb/psql/psycopg; earlier package download and DNS failure evidence retained. No network provider, SMTP delivery, external DB, native migration, Git, install/deploy or R8 mutation.

## 原問題 3 剩餘

Finish all advanced-adapter genuine PostgreSQL storage/projection and authorized acquisition validation; shared credential/incarnation and clock authority; genuine two-node FIFO/expiry/recovery; exact manual/scheduled claims and cancellation/lease renewal/finish fencing; advanced policy/SMTP/HTTPS and mixed-version migration/recovery qualification. Existing activation restrictions stay in place until evidence supports change. Original 4+6, R8 and all qualification/release restrictions remain unchanged. No new requirement, version, stage or acceptance gate.

---

# 完整前期文件（原文保留）

# NetConfig — 原問題 3 PostgreSQL/HA：隔離環境實測紀錄

2026-12-11T18:13:15+08:00。本次為實際環境與證據複核，**不是新功能候選、版本、階段或驗收門檻**。

## 唯一原始碼及本次結果

- 唯一 source SHA-256 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80`，866 檔；原始碼未修改。既有完整 source ZIP 原樣交付，原始內嵌文件亦未改，以維持精確雜湊。本次 detached 完整文件附加新證據，舊內容完整保留。
- 三份交接卷內部清單 23/23、11/11、11/11，CRC PASS；19 原始交付、16,182 原始碼項目 SHA、1,212 原證據成員 SHA 比對；19 個 PRODUCT_CAPABILITIES.json 雜湊一致。當前 866/866 檔案大小、內容、權限，測試前後一致。原有完整 160/15/11，I1/V19 provisional/P121/N19 不變。舊缺失 19 歷史卷、2 損壞原件及約 540MB 缺失可能重疊，本次未追回；三個舊 evidence ZIP 無獨立內部清單的原限制仍保留。
- 重新解析原先兩份 exact JUnit，各 94 PASS/1 inherited FAIL/4 SKIP（99 唯一相同案例）；10 個既有未重跑失敗及 1 個重現失敗均保留。這些為原候選歷史證據，不是本次 PASS。
- 實際嘗試 `pip download` psycopg[binary]，Exit 1；Debian 套件來源 HEAD 測試 DNS 失敗 Exit 6；postgres/pg_ctl/initdb/psql 和 psycopg 均不存在。沒有安裝任何套件、無服務啟動或外部資料庫連線。原始四項 integration tests 啟用 NETCONFIG_INTEGRATION=1 後，pytest 真實輸出 4 SKIP（缺少 psycopg），0 PASS/0 FAIL；pytest Exit 0 僅表示跳過成功，4 個 native 測試內容 NOT_RUN / BLOCKED_ENVIRONMENT。無 SQLite 代用，無 mock 冒充。沒有新 SQL/交易實測，沒有觀察到可重現的新原生 SQL 失敗，不能聲稱已修正。

## 原問題 3 目前剩餘邊界（非新要求）

| 原有範圍 | 實際狀態／證據 |
|---|---|
| 真實 PG 四案例 | BLOCKED_ENVIRONMENT / NOT_RUN；先取得隔離 server/driver，再執行相同案例 |
| Adapter 保存 | `monitor_persistence.py` persist 仍拒絕非 SQLite 的 DNS/NTP/SQL/vCenter/Hyper-V/Azure/Cloud；`monitor.py` 等既有 admission 維持封閉；中央 Ping/SNMP 跨後端及恢復仍未閉合。NOT_RUN |
| 通知政策 CAS | `notification_policy.py`/既有 reviewed policy SQLite admission 與 runtime 限制保持；既有 legacy PG SMTP admission/terminal marker 不是完整政策 CAS 或 HTTPS/混版證明。NOT_RUN |
| Cloud 公平配額 | `cloud_read_adapter.py` 已有 DB-only reserve_budget 及 waiter helpers；非 SQLite Cloud polling 仍拒絕；跨節點 FIFO/公平性、expiry/recovery、provider authority 未驗證。NOT_RUN |
| 跨節點工作權威 | `postgres_core.py` 有既有 distributed claim/recover primitives；不等於新 Adapter/Cloud scheduler/通知 worker 權威閉合，原生競爭、過期/恢復、舊 owner 阻斷未驗證。NOT_RUN |

本次因真實 PG 不可取得，選擇保留 exact 866 檔，不猜測修補 SQL、不改動產品測試斷言，不打開任何未驗證 admission，不增加要求、版本、階段或驗收門檻。無 Git、部署、安裝、外部通知/Provider 呼叫、實際遷移或 R8 改動。第一組 1+2+5 PARTIAL（停止重構）；3 PARTIAL/IMPLEMENTED_TESTING_DEFERRED；4+6 NOT_STARTED；R8 FROZEN；native 0/16；full regression NOT_RUN；installer NOT_BUILT；scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false；Production NO-GO。

下一步依既有順序，先在可使用的隔離真實 PostgreSQL + psycopg 環境執行這四項原生測試，再依實際失敗修復，未驗證不啟用；之後才依原範圍完成 Adapter、通知政策 CAS、Cloud 公平配額及跨節點權威。不得重做 1+2+5 或提前 4+6。

原始歷史 FAIL/SKIP/NOT_RUN、原始清冊及證據完整保留，歷史卷僅供證據。詳細收據見 `evidence/current-native-result.json`、`native.xml`、`native.log`、`environment.txt`、下載/連線日誌、`independent-recheck.json`。

---

# Exact candidate verification and owner handoff — 2026-12-11

Source SHA-256 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80`; 866 files; exact sole parent `50caa54107a5762cbae64eb34d2ee2a6112d85ce162b321402c60b815957a79a`.

- 94 PASS / 1 FAIL / 4 SKIP in each of two exact trees, 99 identical test identities. 11 new local/protocol-double cases PASS; 4 native cases SKIP because psycopg absent. Real SQLite two processes contend for the same fixed provider buckets and legacy admission; this is not PG proof. Existing 18 reviewed notification policy tests and 9 PG protocol-double tests PASS.
- Inherited mixed-batch old assertion reproduced on the untouched parent (`test_mixed_new_and_previous_rolls_back`); removing a bound token with unchanged content regenerates the same ID. No existing assertion changed; prior ten failures not rerun. Full regression NOT_RUN.
- 863/863 parent bytes/hash/mode, 14/14 parent detached, 866/866 post-test exact byte/mode for both trees, CRC and deterministic rebuild PASS; 494 AST checks per tree targeting Python 3.12, actual Python 3.13.5. Delta: 838 unchanged / 25 changed / 3 added / 0 removed / 0 old mode changes. 18 earlier delivery volumes separately checked.
- Native PostgreSQL/HA BLOCKED_ENVIRONMENT: no server, pg_ctl, initdb, psql or psycopg. Native 0/16. No real PG connection, migrations, live SMTP/provider, deployment, installer or HA claims. Existing historical in-tree release/RPM manifests are not this candidate's inventory; use detached Candidate-Manifest/Source-SHA256SUMS.
- Group 1+2+5 remains PARTIAL, refactoring stopped by owner, boundaries retained. Original problem 3 source work PARTIAL. Next: run actual PG disposable isolated tests; correct genuine schema/SQL issues, then enable adapters individually under existing authority, shared worker claim/recovery, advanced notification policy CAS and transport receipts. Problem 4+6 only after problem 3. No new scope or gates. R8 FROZEN; Production NO-GO; all release flags false.

---

# 2026-12-11 — Original Problem 3 PostgreSQL/HA shared storage contract (PARTIAL)

Exact sole parent: Central-HTTP-TLS-Verdicts-Diagnostic-Read-Closure, 863 files, SHA-256 `50caa54107a5762cbae64eb34d2ee2a6112d85ce162b321402c60b815957a79a`.

Owner explicitly accepted stopping first-group central reference refactoring, carrying forward all remaining implementation boundaries, R8 frozen scope and native qualification, without declaring 1+2+5 accepted. Original problem 3 begins now; 4+6 stays after problem 3. No new requirement, version, phase, gate or deployment.

- Extracted shared write/projection transactions and table presence to `storage_transactions.py`. Existing Site controller re-exports identical helpers, advisory key and transaction-local contract setting; no change to Site/R8 ownership, wire, registration, trigger or hold behavior. Central callers no longer import the controller just for these tools (PG retains the required Site contract setting). Reuse backend transaction/savepoint behavior; no new lock namespace.
- Existing central PostgreSQL-supported Service kinds now use the same content-bound identity, exact replay/mixed/older refusal, current row, raw/compact receipt, gap and strict Channel/Sensor/alert transaction as SQLite. Shared current lookup excludes Site-owned rows. Shared receipt-overflow schema and PostgreSQL bounded expiry use existing maintenance transaction; local SNMP staged payload remains SQLite-only. PostgreSQL remote filesystem/page headroom is NOT attested. New DNS/NTP/SQL/vCenter/Hyper-V/Azure/Cloud adapter admission/projection and full notification policy remain fail-closed on PG; no R8 changes. PostgreSQL Ping/SNMP parity and cross-host work authority still open.
- DB-only provider budget now owns the same shared transaction fence across all requested fixed buckets; no provider/worker authority created. SQLite fairness and waiters retained; PG scheduler, waiters and distributed execution authority still not enabled. Replaced the touched SQLite-only scalar extrema with portable CASE; no broad SQL rewrite.
- Shared DDL includes the existing receipt-overflow summary, not the local SNMP recovery payload. PostgreSQL generated key mapping supports `revision` and `seq`; offline SQLite-to-PG copy preserves source AUTOINCREMENT high-water and existing destination sequence for those keys, including deleted highest rows. Actual upgrade/copy remains unqualified; existing offline migration only, no live merge or migration performed. Reviewed policy CAS admission and 128-revision retention policy remain unchanged (retention is problem 4).
- Legacy PostgreSQL SMTP now uses a committed, terminal FAILED/explicit UNKNOWN admission marker before transport, exact completion CAS, stale suppression cannot overwrite an admitted attempt, ambiguous results/old RETRY do not automatically replay, migrated fixed transport evidence cannot fall back to legacy. No automatic retry from a legacy ambiguous outcome. No external mail, new recipient policy, HA shared credential/destination authority, mixed-version protection or externally authenticated receipt reconciliation claimed. SQLite legacy transport and existing recipient/HTTPS modes unchanged.
- Local SQLite and protocol-double regression evidence, plus opt-in existing-tier native PostgreSQL tests authored for two actual competing processes, current/rollback, generated-sequence migration and interrupted delivery. This environment has neither PostgreSQL server nor psycopg; native cases NOT_RUN/BLOCKED_ENVIRONMENT (pytest skip, not PASS). Exact selected results are detached. All earlier failures remain unresolved; the old mixed-batch fixture that deletes a bound token without changing its observation is also inherited. No existing test assertions changed.
- Original 160/15/11 unchanged; I1/V19 provisional/P121/N19 unchanged. First group PARTIAL, central refactoring stopped by owner; problem 3 PARTIAL/IMPLEMENTED_TESTING_DEFERRED, 4+6 NOT_STARTED. R8 FROZEN; Production NO-GO; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false; native 0/16 NOT_RUN; installer NOT_BUILT. No deployment, external network collection, provider request, Git or installed service mutation.

---

# 本輪精確候選驗證 — 2026-12-11 Taipei

Source SHA-256 `50caa54107a5762cbae64eb34d2ee2a6112d85ce162b321402c60b815957a79a`；863 files；唯一父版 `946aa1f197aa107e66920bbbdd9962bf29a67c7dba22cae518ace71bae1fbb00`（862 files）。父版原始碼清冊 862/862、交付校驗 14/14、CRC PASS。最終工作目錄／獨立解壓各 60 PASS、0 FAIL、0 ERROR、0 SKIP；60 個唯一測試身份及結果一致，其中新增 11 項。Python 3.13.5 runtime；Python 3.12 AST 491/491；兩份來源 863/863 byte/mode parity after testing, no extra files；855 unchanged,7 modified,1 added,0 removed/mode changes；deterministic repack byte-identical. Original PRODUCT_CAPABILITIES.json byte-identical.

| Selected test group | Work | Clean |
|---|---:|---:|
| Core: new diagnostics + prior closure | 25 PASS | 25 PASS |
| Scheduler / Service Channel / Sensor API | 31 PASS | 31 PASS |
| Selected operator usability | 4 PASS | 4 PASS |

Preseal 8 PASS (initial), then 51 PASS / 1 FAIL with environment-provided spreadsheet startup warmup enabled. The exact unmodified parent reproduced the 5s subprocess startup timeout. Explicit test-harness setting CUA_DD_PYTHON_TOOL_WARM_SPREADSHEET_RUNTIME=false disabled this unrelated startup warmup; parent targeted case 1 PASS; candidate preseal 27 PASS; final selected 60 PASS in both trees under same environment. No product environment default, test timeout, or existing assertion modified. TLSv1/TLSv1.1 deprecation warnings are from existing probes. Final test receipts include exact JUnit and logs; preseal and parent runs are not counted in the final 60.

Previous ten known failures (6 SQL profile; ICMP; Site refusal; MC3; executable script modes) NOT_RUN in this increment and remain unresolved. Full regression NOT_RUN; formal native 0/16 NOT_RUN; installer NOT_BUILT. No production changes, real external providers, physical disk filling, native PostgreSQL or HA. Actual controlled SQLite and localhost socket/HTTP Worker evidence only.

Original 160/15/11 unchanged, 10 affected rows updated, all 160 rows current evidence refreshed; I1 / V19 provisional / P121 / N19 unchanged. Stop speculative first-group implementation; central bounded reference has implemented and tested paths, but overall 1+2+5 PARTIAL due named open/frozen boundaries. Do not promote to completion, release, or Group 3 without explicit owner acceptance of carry-forward scope. R8 FROZEN, Production NO-GO. All 17 available previous Current-Delivery volumes separately verified CRC/internal hashes.

---

# 2026-12-11 — Central HTTP/TLS verdict and ordinary diagnostic read closure

Exact sole parent: Central-Authority-Capacity-Manual-Worker-Diagnostics, 862 files, SHA-256 `946aa1f197aa107e66920bbbdd9962bf29a67c7dba22cae518ace71bae1fbb00`.

- Original 1+2+5 corrective scope, no new requirement, stage, release version or gate. No redesign of receipt/capacity, durable SNMP, cloud quota or Vault. Central acquired-set atomic storage, local claims and existing deadline remain unchanged.
- New admitted local Linux Worker HTTP/TLS verdict uses typed exceptions (including urllib wrapped exceptions), not exception text: DNS/network and timeout -> UNKNOWN, HTTP confirmed refusal -> Down, observed HTTP status retained, verified certificate failure -> Invalid, inconclusive TLS network acquisition -> Unknown. Fixed reason codes, no raw exception in this Worker result; ordinary detail for confirmed HTTP response is fixed numeric/expected status. No Site/R8 wire/verdict or unsaved/legacy nonlocal collection change.
- Ordinary source-identified `monitor_results` Sensor/event/alert projections now cover non-UNKNOWN as well as UNKNOWN. Preserve status, identity, measurement and operator notes; legacy unclassified machine messages use safe generic summary. Canonical DB rows and signed evidence remain untouched; other sources and raw DB access not claimed sanitized. New tests include synthetic typed failures, actual loopback connection refusal via admitted Worker, SQLite verdict/alert, ordinary read/CLI and legacy wire compatibility.
- Original first-group decision: central reference scope is implemented with bounded evidence from this and historical exact candidates; do not continue speculative refactoring. Remaining genuine limits include frozen Site/R8 source paths and legacy nonlocal/unsaved diagnostic collection, and unproven early-worker-death/detached/GIL-blocking native process custody. External history/native disk/device/provider/OS and full regression are qualification, not automatic new implementation scope. No claim that arbitrary target errors, all exports or all native process trees are closed. No implicit transfer to Group 3: overall 1+2+5 remains PARTIAL; owner must explicitly accept central reference handoff with named carry-forward boundaries (or identify a concrete unmet original acceptance) before Group 3 PostgreSQL/HA. Group 4+6 remains after Group 3. R8 FROZEN; Production NO-GO; native 0/16 NOT_RUN; installer NOT_BUILT; all release flags false. Original 160/15/11 and I1/V19 provisional/P121/N19 unchanged.

---

# 2026-12-11 — Central authority, capacity reporting, manual Worker and diagnostic closure review (PARTIAL)

Sole exact parent: 861 files, Bound-Receipts-Durable-SNMP-Worker-Deadline, SHA-256 `627d18b1bf2dfacd72555c8e2fed50afafd9a5fdad6dc61742e34187515b00d9`.

Original first-group acceptance reconciliation (not new gates):
- 1: Central local Service/Ping/SNMP current state, alert transitions, history suppression and explicit gap accounting already have bounded local evidence. Current writes at compact receipt saturation use bound IDs; old arbitrary IDs fail closed; real SQLITE_FULL must refuse success. No requirement for indefinite replay or arbitrary global hard quota. Current capacity reporting now exposes filesystem reserve and actual SQLite allocated/reusable/page-ceiling headroom separately. No quota change. Site path remains frozen; real filesystem ENOSPC, installed runtime and external history/native equipment qualification remain NOT_RUN.
- 2: Persistent oldest-waiter quota admission, manual/automatic fairness, deferred result without false Unknown or time refresh, duplicate cloud point handling and Vault restart continuation are existing central functions. New saved central SQLite manual TCP/HTTP uses existing claim, bounded Worker and exact result identity; no new engine. Absolute monotonic worker deadline is captured before launch, remaining time used by parent and isolated Linux worker, with application imports after watchdog admission. No claim for pre-watchdog interpreter/package startup, GIL-blocking native code, detached child or early worker death. Native process tree qualification remains open. Unsaved device-test and legacy non-SQLite paths unchanged.
- 5: New central socket error is collector Unknown (NETWORK_ERROR), not target Down; confirmed refusal still Down. Ordinary source-identified service Unknown Sensor/event/alert reads and alert CLI output use safe copies; missing source event produces generic machine message rather than inventing a cause. Notes and signed/canonical evidence unchanged. Unclassified legacy/non-Unknown and remaining raw adapter/export paths not claimed complete. Native provider and full read-surface qualification remain open.
- SNMP recovery v2 binds effective loaded Vendor Profile/MIB catalog and network-intelligence age setting, capture before acquisition, recheck at stage/commit and after projection. Old v1 stages require new authorized poll. No independent on-disk catalog anti-rollback, no new grant, original bounded 300 s/8 MiB/32 MiB/128 devices retained. No change to prior acquired-set root transaction or Legacy Azure Vault.
- First group PARTIAL: central reference contracts have selected evidence; residual source/authority/read-surface and frozen Site boundaries cannot be silently marked complete. Physical disk filling, real external adapters, native package/OS and full regression are separate qualification, not automatic reasons to redesign. No new feature/stage/version/gate. Group 3 and 4+6 not entered. R8 FROZEN; Production NO-GO; native 0/16 NOT_RUN; full regression NOT_RUN; installer NOT_BUILT. Prior nine failures unresolved, not counted as repaired. Original 160/15/11 and I1/V19 provisional/P121/N19 preserved. Two existing manual-check tests adjust worker fixture only, retain assertions. Exact selected evidence detached.

---

# 2026-12-11 — Bound Receipts / Durable SNMP Recovery / Local Worker Deadline (PARTIAL)

Exact sole parent: Atomic-SNMP-Legacy-Azure-Vault-Safe-Export, 859 files, SHA-256 `898999aac8d4755add458dacf2e5e5ef2cc1205bfd02485b818db0eedeb4729f`.

- New central local content/time/incarnation-bound sample IDs for service, Ping and SNMP. At compact receipt saturation, verified bound IDs retain current exact identity, increment a bounded controller-wide overflow summary and reject older superseded observations. Existing arbitrary IDs still fail closed; valid old receipts never evicted. An omitted older ID is not an exact historical replay receipt. Hash binding is not external authentication.
- Central SNMP uses the existing acquired-set root commit; a bounded durable SQLite stage holds validated acquired payloads for at most 300 seconds, up to 8 MiB per device, 32 MiB total and 128 devices. No raw credential or proof in the envelope. Recovery requires a current admitted local poll and revalidates device/configuration, selected SNMP settings, original flags, restore epoch, credential revision, payload identity and age. Locked Vault retains temporary stage; invalid stage discarded, fresh authorized check required. Stage deletion and canonical writes share the root transaction. Low history reserve or staging budget exhaustion use existing direct atomic path. Trusted local DB, not cryptographic anti-tamper against DB writers; not all external adapter configuration bound. Postcommit external history is best effort and not exactly-once.
- Central history admission checks filesystem 2 GiB reserve and SQLite actual page limit/free pages. No new global hard disk quota; root auto-abort on SQLite FULL is poisoned until exit, no success after rollback. Actual SQLite page-ceiling FULL tests are not physical disk filling. Existing Site/R8 untouched.
- Existing Linux FD-bound worker group receives bounded self deadline. Actual synthetic worker/child cleanup after launching Manager death. Not all native child trees, escaped process groups, GIL-blocking native code or worker death before watchdog covered.
- Ordinary source-linked device-facts alert API/UI/critical alert views use safe copies. Operator notes and canonical/signed evidence unchanged; unlinked legacy alerts and remaining adapters/exports open.
- Original 160 requirements, 15 groups, 11 stages unchanged; 1 I / 19 V provisional / 121 P / 19 N. Group 1+2+5 PARTIAL; group 3 then 4+6 not entered. R8 FROZEN; Production NO-GO; scope_complete=false; release_eligible=false; native 0/16 NOT_RUN; full regression NOT_RUN; installer NOT_BUILT. No new product stage, version or gate. Prior nine failures remain unresolved; one Interface test fixture now chooses its simulated observation time before minting the bound ID, preserving all original behavioral assertions. Exact current selected receipts and audit detached.

---

# 2026-12-11 — Atomic SNMP / Legacy Azure Vault / Safe Export (PARTIAL)

Exact sole parent: Bundle-Pending-Vault-Wait-Gap-Continuity, 858 files, SHA-256 `e2456c487acdb923a2fd548bb76979702c42a0103a29be3ccf496b409299a3af`.

- Central SQLite SNMP collects acquired categories outside the transaction, then commits the acquired System/Topology/Vendor/Interface/Neighbor/FDB/LLDP or CDP set, receipts and Sensor projection together. A failed write rolls back the acquired set; external history feed follows successful commit. Optional inconclusive acquisition is not complete-negative evidence. Interrupted precommit work is rolled back and requires fresh authorized acquisition, not durable payload replay. Pending markers bind original credential proof revision; a new proof cannot complete an older cycle. Site/R8 untouched.
- Explicit OS opt-in Legacy Azure Health Vault mapping uses existing cloud credential authority and OAuth, shared Azure and Microsoft identity buckets, exact waiter revision and locked restart handling. No fallback to legacy token for opted-in alias; unchanged non-opt-in legacy mode remains. No permanent anti-rollback across OS configuration restoration.
- Fixed controller-wide projection overflow summary continues current results when exact projection gap ledger full; counts omitted rows, not exact per-device gap intervals. Seven-day expiry; summary failure rolls back. Compact receipt exhaustion and physical ENOSPC/byte capacity remain open.
- Ordinary device_facts event API/UI/CLI exports and related Sensor reads use safe copies; signed exports and canonical historical evidence unchanged. Other sources and remaining diagnostic/export paths not fully covered.
- No new native subprocess-tree recovery beyond actual local transaction process-death rollback tests. No live providers, external SNMP/SSH, physical full disk or PostgreSQL/HA qualification. Old split-transaction and capacity test assertions adjusted to requested contracts; preserve initial failures. Exact test receipts and updated 160 audit detached to avoid circular hash.
- Original 160 requirements, 15 groups, 11 stages unchanged. 1 I / 19 V provisional / 121 P / 19 N retained. Group 1+2+5 PARTIAL; group 3 then 4+6 not entered. R8 FROZEN; Production NO-GO; scope_complete=false; release_eligible=false; native 0/16 NOT_RUN; full regression NOT_RUN; installer NOT_BUILT. No new stage, version or acceptance gate.

Remaining: durable acquisition payload/replay authority, receipt capacity, physical byte capacity, exact overflow intervals, native process-tree recovery and other safe exports; Site/R8 remains frozen. No automatic progression into PostgreSQL/HA.

---

# 2026-12-11 — first-group reliability continuation (PARTIAL, NOT RELEASED)

Sole functional parent: Network-Receipts-Authority-Projection-Gaps, 857 regular files, SHA-256 `13ae006878733e693466af088462d56f95beeeb6246c72ecbb0937d88dd1508f`.

- Group 1+2+5 only; original 160 requirements / 15 groups / 11 stages unchanged. R8 FROZEN; Production NO-GO; scope_complete=false; release_eligible=false; native qualification 0/16 NOT_RUN; full regression NOT_RUN; installer NOT_BUILT. Groups 3 then 4+6 remain subsequent, not entered.
- Central SQLite System+Topology and acquired LLDP/CDP+Topology use bounded common transactions; category receipts are exact, mixed partial replay fails closed. Network I/O precedes each transaction. Vendor, Interface, network-table and projection transactions still separate. The per-device durable pending cycle marker (System commit to projection commit) contains no credentials/payload; it survives interrupted projection, requires exact cycle/config and in-memory credential proof for completion, and supports fresh authorized acquisition, not automatic replay of lost acquisition data. Not a complete whole-cycle recovery spool.
- Cloud waiting rows bind a domain-separated digest of the authenticated credential revision. Bound explicit manual intent can survive a locked Vault and Manager restart; revalidate after unlock, without provider admission or Unknown samples while waiting. A changed/missing binding or credential revision, expiry, and legacy unbound Cloud rows cannot be silently promoted. Bound Cloud intent lifetime <=86400+120 seconds from first wait. Legacy Azure token custody not migrated. No new remote authority.
- Saturated closed-gap ledger defers history resumption for central service/Ping/Interface before appending history; retain current values and open-gap counters while receipt capacity permits. Retained identity is never evicted early; exhausted receipt/new projection-gap capacity still fails closed. Physical-disk ENOSPC, global byte capacity and complete Site gap authority remain open.
- Safe public summaries for legacy device-facts reachability/polling rows in Sensor list, history and transition HTTP API; raw archived evidence unchanged. Full Export/direct storage/other diagnostic paths remain open. Sensor storage warning distinguishes reserve or evidence capacity from a certain physical-space diagnosis.
- Source changes include additive local schema for pending cycles and waiter credential revision; no product version/stage/acceptance change. Old gap-cap test updated to the explicitly requested current-state continuity contract; original failing assertion and retake retained. Exact source/clean-extract selected test receipts and 160-row audit are detached to avoid circular hashing. Original capability definitions unchanged; audit classifications remain 1 I / 19 V (provisional) / 121 P / 19 N, 140 residual implementation/review items. No formal gate closure.

## Remaining implementation
Group 1: full SNMP all-category acquisition identity/atomic commit and durable resume, exact complete-negative semantics, remaining projection/receipt/physical capacity, Site/R8 integration not authorized. Group 2: full native child-tree/abnormal restart outcome, long-duration and distributed authority, legacy Azure credential custody. Group 5: remaining safe Export/API read paths and adapters. Do not claim PostgreSQL/HA or full qualification, or reopen R8. Preserve original 160-item audit and prior failed evidence; no live provider/device operations.

---

# 2026-12-11 — Central network receipts / credential authority / derived projection gaps

唯一功能父基準：856-file SNMP-Raw-Receipts-Capacity-Worker-Custody, SHA-256 `c62832047317f291af8aa6efcf9cbc1eed64011af03d16a67074ce60d3891f43`。本輪為原 1+2+5 PARTIAL，不新增階段、版本、需求或驗收門檻。160/15/11、I1/V19/P121/N19、R8 FROZEN、Production NO-GO、native 0/16 NOT_RUN、full regression NOT_RUN、installer NOT_BUILT 保持不變。

- Central SQLite: IP Neighbor + VLAN FDB + legacy ARP/MAC projection + raw compact receipt + watermark in one category transaction. Bound each side to 8192 rows, combined canonical payload 4 MiB. Same token/content replay no-op; conflicting or older result rejected. Empty side retains prior rows/time, current Manager views filter by new exact watermark; empty is inconclusive, not proven absence. Nonempty legacy snapshot still replaces that side; no negative completeness guarantee. LLDP/CDP separately bound to protocol, up to 512 rows, independent transactions; one empty protocol does not delete other protocol. Public local discovery shares existing SNMP bundle claim. No new remote acquisition functions or scope. Existing local network/neighbor evidence readers and endpoint inventory updated, not all API/export/direct DB readers. No independent freshness clock guarantee.
- Named SNMP and SSH/enable references: capture existing Vault epoch/restore-fence authenticated proof before collection, recheck under cooperative Vault guard through local category commit; rotation including same-value ABA rejected. Bind receipt to proof digest without storing raw proof or secrets. Named success without proof rejected; safe preflight failure may lack proof. Legacy unnamed credentials retain compatibility. This is not cross-process durable acquisition custody, host/DB/Vault rollback protection, full credential authority across every worker, or durable manual intent recovery. Cloud queued credential epoch and locked-Vault restart remain open.
- New additive SQLite-derived projection gap table (global scope or device name+incarnation), counts actual skipped scalar/Channel append decisions in existing central strict projection transaction. Recovery closes only on successful detail append with no skipped rows in that scope. Gap/current/alerts roll back on failure. SNMP page displays up to eight global/device intervals. Retention: closed gaps seven days, active gaps preserved; bounded idle cleanup 128 per type per invocation. New table admission cap 65,536 rows including active gaps; previous compact receipt cap 1,048,576 and prior closed gap cap 65,536 unchanged. Full cap may still block current result; logical row limits, not physical disk quota. Scope limited to central aggregate/SNMP derived scalar/Channel projections; not all raw, service, Site or external history; deleted-device open interval retirement and independent time remain open. No reconstructed historical/SLA samples. Shared schema DDL additive, no PG runtime expansion or qualification.
- Vendor legacy error text on SNMP page replaced by fixed safe diagnostic summary; existing historical bytes untouched. Broader legacy readers/API/export remain open.
- Remaining 1+2+5: whole SNMP acquisition/raw/derived/alert cross-category atomicity and durable recovery, legacy completeness and stale reader fences, global physical capacity and non-blocking current authority under cap exhaustion, all history gap paths, Site/R8 (freeze retained), credential authority/locked restart and complete process recovery, remaining diagnostics. PostgreSQL/HA phase 3 and 4+6 not started. No native external SNMP/SSH/cloud, production deploy, physical disk fill, or Git operations.
- Tests use local SQLite, controlled acquisition/credential fixtures, local UI; 15 new authored tests passed in pre-seal run. Exact sealed selected outcomes are detached to avoid circular hash. Prior 8 failures remain recorded; no prior test assertions modified in this increment.

---

# NetConfig 核心可靠性 1＋2＋5 — 中央 SNMP 原始收據、容量與手動 Worker（2026-12-11 Taipei）

唯一功能父基準：855 檔案 Manual-Intent-Local-Claims-SNMP-Verdicts，SHA-256 `4ab2e584cca9b6907b646e113cdc68f20248c366e11130012f991d38d4c064a3`。原始 160 需求、15 組、11 階段及 acceptance 不變；不新增產品版本、階段或驗收門檻。R8 FROZEN；PARITY-04/05/ADP-21 PARTIAL；IMPLEMENTED_TESTING_DEFERRED / Production NO-GO；scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false。Native 0/16 NOT_RUN；installer NOT_BUILT；full regression NOT_RUN。

## 本輪實作及限制

- 中央 SQLite `persist_snmp_raw`：system（含已分類收集失敗）、interfaces、vendor MIB、topology device identity 四類使用原 `monitor_skipped_receipts`（七日接受窗），將 hash-only token、摘要、觀察時間與原始保存置於既有中央 ownership/write transaction。核對設備 created/updated、host/SNMP context、enabled；精確重送 no-op，同 token 不同摘要拒絕，過期/較舊資料拒絕。Vendor 空結果仍有 mib_poll_status watermark，topology 空介面資料保守使用 device identity 時間 fence。Interface raw、counter、rate history 與 topology interface 原始寫入及收據同一交易；各類與衍生告警仍非單一交易。未回補歷史身份；token 在本機保存時產生，沒有跨程序 durable acquisition/replay inbox、憑證 revision fence 或獨立時間保證；neighbor/FDB、LLDP/CDP、其他 legacy raw paths 仍待整合，Site/R8 原權威不變。Vendor value 使用原資料庫文字表示；限制 4 MiB canonical body、8192 vendor entries、4096 interface rows（非完整記憶體/硬磁碟限制）。
- Interface rate history：既有 inventory 保存回報實際 history disposition 與略過速率列數，新增中央 `monitor_current_results` kind=snmp_raw/target=interfaces 的目前摘要及原 `monitor_history_gaps` 閉合缺口；初次無速率的略過數為0；低空間保留目前值及實際略過計數；SNMP detail 顯示目前及最近最多8個已結束缺口，Site assigned filter 保留。外部 feed 仍只含實際保存的 rate rows，外部傳輸本身不具原子保證。其他 SNMP scalar/aggregate 與 Site 缺口仍未完整覆蓋。
- 全域（單 SQLite DB）新增邏輯容量：1,048,576 compact receipts、65,536 closed gaps；原七日窗及每批128筆 expiry 清理維持。達上限時不刪仍有效收據／缺口；拒絕需要新增證據的交易並回滾，可能阻斷目前結果保存，不能稱為成功。舊版已超限資料不破壞性裁減。這是本輪工程選擇，尚未驗證大規模容量、全資料庫位元組上限、查詢成本或容量調整 UI；非 DB-wide physical quota。其他歷史及 current rows 未有全域硬上限。
- DNS/NTP/SQL/vCenter/Hyper-V 手動 adapter 經 Manager device wildcard claim 時傳遞現有 `_local_claim_fds` 到 CheckProcess（內部 launch metadata，不進 worker JSON）。既有 standalone manual(dev) 相容但不新增 claim authority；Linux file-backed SQLite 合作程序才有保護。五條 launch 路徑 fixture 驗證及 DNS 真實父程序 SIGKILL、受控孤兒子程序持鎖至退出；不宣稱所有 native adapter 子程序樹、非合作程序、跨主機、跨 DB、完整 crash recovery 或持久手動任務 exactly-once。
- Legacy SNMP fact error 於 dashboard、device detail、SNMP detail 與新產生的 polling Sensor message 只顯示已知 reason code 或固定 unclassified 安全摘要；不改寫舊 raw facts 或既有歷史 Sensor message，也不重新分類不明 legacy verdict。其他 API/export/diagnostic consumers 未全面審核。
- 專用測試含收據 rollback/replay/stale/config、capacity/expiry、interface gap UI、vendor empty/topology fence、五種 Worker FD 傳遞與真實父程序終止。原 interface pipeline fixture 將採樣時間注入移至 raw 保存入口（保留速率/目前值斷言）；dashboard legacy raw error 斷言改為要求安全摘要。精確封存後測試結果以 detached Verification/JUnit 為準；不重計開發中重複測試。

## 原 160 項與後續順序

I=1/V=19 暫定/P=121/N=19，I+V 20/160=12.5%，P+N=140；本輪無整項閉合證明。第一組仍 PARTIAL：SNMP neighbor/FDB/LLDP/CDP 及剩餘 legacy raw identity、跨類別/衍生保存與全域缺口/容量、真實磁碟滿、剩餘安全診斷與本機完整異常恢復、Site 保存（R8 不解凍）、權威失效/恢復尚未閉合。先完成 1＋2＋5，才做 3 PostgreSQL/HA 實際雙程序驗證，再做 4＋6 政策保留及正式監控設定。不得重做已完成功能，無安裝、部署、Git 操作或真實外部 provider 請求。後續完整歷史如下。

---

# NetConfig 1＋2＋5 — 明確手動意圖、本機互斥及 SNMP verdict（2026-12-11 Taipei）

唯一父基準：853 檔案 SNMP-Gaps-Manual-FIFO-Diagnostics，SHA-256 `aa89bb6413c04ad50c315066fc1f11b8bdbbb1431b2dce8fc36485094ebee845`。既有 160 需求／15 組／11 階段／原 acceptance 不變。R8 FROZEN、Production NO-GO、IMPLEMENTED_TESTING_DEFERRED，scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false；native 0/16 NOT_RUN；installer NOT_BUILT。未新增版本、階段、驗收門檻。

- 問題2：SQLite cloud_budget_waiters 新增 manual_requested（舊列預設0，不自動授予手動權）。明確手動配額等待可由既有中央 leader poller 在週期排程關閉時接續；依目前設備、設定 incarnation、OS binding、Stop-check 重新確認，失效／逾期／不再允許的週期等待移除；手動消耗核對 exact seq，舊快照不能消耗新版列。保留原共享 FIFO、重啟保序、Retry-After、配額不足不寫 Unknown。手動請求尚未執行前失去憑證權威（例如 Vault 鎖住）可能取消；不是永續任務／exactly-once dispatch，沒有額外 worker service。
- 問題2：本機 Linux、file-backed SQLite、合作程序共用 canonical DB 路徑旁固定 stripe flock，device wildcard 與個別工作互斥；最多8192個固定檔名，owner/mode/type/link檢查，碰撞保守拒絕。中央排程及手動 Cloud/Azure/Ping 子程序繼承 claim FD；本機 Stop-check 交易使用同一 guard。尚未證明所有舊手動 Adapter 的孤兒程序行為、跨主機／HA／非合作程序、檔案替換、網路 FS、完整 crash recovery；不得刪除活躍鎖檔。非Linux、記憶體DB及PostgreSQL沒有新增跨程序保證。
- 問題1：中央 SNMP 全域 aggregate 使用 strict transaction及歷史降級；部分 raw vendor/topology/neighbor/FDB 交易共用中央 ownership guard。保留目前值與必要告警，低空間不新增 aggregate 採樣歷史。各 raw 類別與衍生仍分開，SNMP完整端到端採樣身份/去重、gap ledger及全域容量未閉合；Site/R8不變。
- 問題5：中央 SNMP preflight/acquisition 失敗以固定安全 reason code、Unknown device reachability/polling、UI摘要呈現；不把認證/收集失敗直接當設備Down。保存失敗維持 PERSISTENCE_FAILED、原結果保留。仍有其他 legacy fact consumer與Adapter例外待整合。
- 新增專用測試涵蓋明確手動意圖重啟、失效等待、exact seq、真正本機獨立程序互斥、受控子程序繼承鎖、SNMP Unknown/恢復、aggregate低空間與交易回滾。既有一條停用週期排程時拒絕接續的斷言依新契約修正，初始失敗保留。精確封存後測試以 detached Verification/JUnit 為準，不宣稱全回歸通過。

## 原160項盤點及後續順序

I1/V19（暫定）/P121/N19；I+V=20/160=12.5%，P+N=140；未證明任何整項閉合。本輪更新受影響列及全部160項的來源/實測模組關聯。第一組仍PARTIAL：SNMP完整採樣/原始保存、全域容量及缺口、Site保存（不得自行解除R8）、未覆蓋的本機手動子程序與權威失效/恢復、完整安全診斷仍待處理；完成1＋2＋5後才做3 PostgreSQL/HA真實雙程序驗證，再4＋6政策保留與正式監控設定。歷史內容如下，非目前現況覆蓋。

---

# NetConfig 核心可靠性修正 1＋2＋5 — 中央 SNMP 降級、多缺口、手動 FIFO 與安全診斷（2026-12-11 Taipei）

唯一父基準：852 檔案 Durable-Waiters-Ping-Replay-Retry-After，SHA-256 `db8228c79559588ce7dc01e88d8b8be89da23e41f226c756e464111e8efb654a`。既有需求的局部開發；原 PRODUCT_CAPABILITIES.json、160/15/11、原始 acceptance 與 R8 freeze 不變。PARITY-04/05、ADP-21 PARTIAL；IMPLEMENTED_TESTING_DEFERRED / Production NO-GO；scope_complete=false、full_regression_green=false、installation_approved=false、release_eligible=false。Native 0/16 NOT_RUN；完整 regression NOT_RUN；matching installer NOT_BUILT。No new version/stage/gate; no PostgreSQL/HA promotion, installation, deployment, Git or live provider requests.

## 本次實作

- 問題1：中央 SQLite SNMP 衍生投影使用同一 strict transaction 與明確 central_history_paused，低空間略過 Channel/scalar 採樣歷史、保留目前 Sensor/告警/必要狀態轉移。`Inventory.set_interfaces` 仍更新目前速率，但回傳的外部歷史 feed 僅包含實際保存的歷史速率；低空間不再寫入外部歷史。中央 SNMP raw system 保存交易失敗、raw interface 保存失敗或 derived projection 失敗回報 ok=false 與 PERSISTENCE_FAILED，區分 raw_system_saved，保留先前結果，不把已取得結果的保存失敗偽裝成目標 Down。SNMP 網路取得、各 raw 類別與 derived 仍非一個端到端交易。非 SQLite、Site/R8、全域 SNMP aggregate 及其餘 raw 路徑未整合。
- 問題1：中央正常 Ping 也使用既有 monitor_skipped_receipts compact hash receipts（舊表名保留），7 日接受窗；不回補父版正常 Ping 舊 token。新增 monitor_history_gaps：中央服務/Ping 每段恢復保存時同交易寫入一列已閉合缺口（target-key、起訖、略過數），目前開啟缺口仍保存在 current row；保留七日內已閉合缺口，UI 顯示最多8段歷史（最近一段已在 current 顯示，不重複）；缺口不是獨立時間、SLA、配置 incarnation 或完整來源證明。既有 7 日接受窗外 receipts/closed gaps 每次最多各刪128筆，保存及既有 SQLite 背景歷史維護均可清理，不刪 active current row。未回補先前已被覆寫的缺口；全域硬容量、SNMP/Site 缺口台帳與完整長期身份仍 OPEN。
- 問題2：已核准手動 cloud_read/legacy Azure Health 檢查若配額未核准，與相同配置及 device created/updated 的 scheduled job 共享同一持久 waiter ID、FIFO；重複手動請求 coalesce，不增列，未核准不寫採樣。現行允許的中央週期排程可接續 live waiter，即使週期尚未到期，不改下一次原始 deadline。禁用/hold/遠端/設定變更不新增 dispatch authority；未啟用週期排程的手動意圖僅保留有限期的順位，可由再次明確手動請求接續，無獨立 background executor。長已知 provider hold (大於120秒且不超過24h) 保留 waiter 至 deadline+120秒 grace；短等待維持120秒 lease，最多4096列；消失工作可能阻塞相交 bucket 到 lease 到期，容量滿時 deferral 未保證取得順位。無跨程序 execution claim、exactly-once dispatch 或 HA/independent time 證明。
- 問題5：DNS/NTP/SQL/vCenter/Hyper-V 手動 worker 例外映射既有固定安全 reason code，避免空白 Unknown 或保存例外字串。中央 SNMP 保存錯誤回報 PERSISTENCE_FAILED 與安全摘要，Web fleet summary 不將成功 poll 數誤稱為 reachable 數；保留既有網路失敗與 raw SNMP acquisition 語義，尚未全面拆分 SNMP authentication/target failure 或其他 Adapter 所有例外。
- 驗證：以實際本地 SQLite/受控監控結果、兩個 Manager、HTTP console 及既有相容性測試；不接觸外部設備、真實 provider 或外部 history backend。兩份父版既有 FAIL 不改；測試環境及任何執行中斷/舊契約調整記錄於 detached evidence。精確封存後實測結果以 detached Verification 與 JUnit 為準。初始介面低空間舊測試要求外部歷史 feed；新契約明確停止其歷史 feed、保留 current rate。原 2 項 SNMP failure boundary 測試調整為 local raw/derived storage failure 回報不成功，保留原 rollback/evidence assertions；正常 Ping compact receipt count 由2改3（正常一次+低空間兩次）。未放寬原拒絕或授權。

## 原160項實作盤點與開發順序

I1/V19（暫定）/P121/N19；I+V=20/160=12.5%，P+N=140；此局部增量無任何整項閉合證明，維持分類，不以新增測試數當完成率。全部160項原始驗收/ID不變，最新 detached REQUIREMENTS-160-AUDIT 與 SOURCE-TEST-INDEX 提供實際受影響列、來源及此次 JUnit module association。

第一組 1＋2＋5 仍 PARTIAL；下一步補全中央及 Site 剩餘保存/缺口/身份（不得自行解除 R8）、全域 SNMP aggregate、獨立手動執行與 stale waiter 取消/容量、跨程序唯一執行權、全 Adapter 診斷和 UI。完成後才做3共用 PostgreSQL/HA 真實雙程序驗收，再4＋6政策保留與正式監控設定；既有 160 需求與先前歷史所有殘餘維持。歷史文件如下，不覆蓋最新現況。

---

# NetConfig 可靠性修正 1＋2＋5 — 持久配額等待、中央 Ping 與 Retry-After（2026-12-11 Taipei）

父基準：851 檔案 `dd19ec60dcc252698e3b788b89a59862bd2083ec199a582ddfd9b2cea7471342`。本次是既有需求的局部實作延續，不增加需求、階段、產品版本、驗收門檻。原 PRODUCT_CAPABILITIES.json 保持 byte-identical。R8 FROZEN；Production NO-GO；PARITY-04/05、ADP-21 PARTIAL；IMPLEMENTED_TESTING_DEFERRED；所有 release flags false；native 0/16 NOT_RUN，full regression NOT_RUN，installer NOT_BUILT。

- 1：中央 SQLite Ping 使用目前結果、嚴格投影交易、低空間跳過 Channel/scalar 採樣歷史，保留告警轉移。中央服務/Ping 低空間略過 token 使用 SHA-256 身份/內容與時間的精簡收據，7 日接受窗後每次最多清除128筆；不重建舊缺口收據，不是所有歷史 token 永久去重。缺口仍是最近一段摘要，收據仍需磁碟空間，真實寫入失敗必須回滾。SNMP、Site、PostgreSQL 的完整低空間路徑仍開放。
- 2：SQLite 持久等待序號；已等待的排程工作優先，手動不插隊；不相交 bucket 可獨立執行。等待租期120秒、上限4096；不是跨程序執行鎖，手動未建立持久等待者，長時間停機可能失去等待次序。429 Retry-After 支援數字及帶時區 HTTP 日期，1–86400秒；合法期限以配置對應 bucket 原子延後，實際429是 Unknown，純本地配額等待不是採樣。無效/過長 header 不建立額外 hold；既有基礎 spacing 保留。不保存 header 原文、秘密或回應 body。舊收據重送不重新延長 hold。
- 5：中央 Ping 原因分類、安全 UI；Cloud Vault 拒絕分類、worker 例外與 provider retry deadline。其他 Adapter 所有例外仍未完成統一。
- 驗證：本地 SQLite/受控 provider fixtures；不接觸雲端真實 API。實際 ICMP loopback 受環境 socket 權限限制，原始父版同樣失敗。既有 Site identity 失敗保留。最終精確候選測試以獨立 Verification/Evidence 為準。兩個既有測試檔按新契約更新：舊略過收據重送及 Ping 寫入失敗回滾，原始失敗證據保留。

## 原 160 項實作視圖更新

I=1、V=19（暫定）、P=121、N=19。I+V=20/160=12.5%（非正式接受或工時）；P+N=140。此增量沒有證明任何整項 P→I 或 V，故不增加閉合計數。以下更新既有列的具體殘餘工作；未列者承接前次160項逐項盤點。完整機器可讀清冊與實際測試對照另附。

| ID | 最新增量及剩餘缺口 |
|---|---|
|SEN-01|中央 Ping 保留原 Sensor UUID，低空間略過採樣新增 7 日 hash receipt；既有缺口歷史、正常 Ping 所有歷史 token、改名與全後端仍未完全閉合。|
|SEN-04|新增 Ping 安全診斷分類、雲端 AUTH_FAILED 與 provider Retry-After；其他 Adapter 全例外分類仍待補。|
|SEN-08|中央 SQLite Ping 目前列、告警及歷史降級原子提交；服務/Ping 略過採樣有精簡收據，7 日後小批清理；仍缺 SNMP/Site/PG、全域寫入預算及完整多缺口保留。|
|SEN-09|7 日內已留存的略過 token 重送可去重及拒絕衝突；不重建舊版缺失收據，正常 Ping 舊 token 與全後端遷移仍未閉合。|
|SEN-10|中央 Ping 及服務使用共用目前列/收據保存；Cloud Retry-After 與安全診斷整合；全 Adapter、PG 與設定未統一。|
|SLA-01|中央 Ping 低空間目前 Up/Down/Up 及告警已驗證；缺少歷史不可補算 SLA，獨立時間、完整來源證據仍未完成。|
|SLA-02|低空間 Ping 缺口摘要不產生虛構 Coverage；完整跨站及各類型證據仍缺。|
|SLA-06|中央服務/Ping 7 日略過 hash 收據可小批清理，缺口摘要僅最近一段；全歷史、後端及缺口容量仍未統一。|
|NTF-01|中央 Ping 低空間可正常開啟/恢復告警；遠端、依賴略過歷史的延遲通知、所有路由權威未閉合。|
|NTF-02|中央 Ping/服務缺口不虛構延遲證據；遠端 Recovery、獨立時間及全部來源延遲語義仍缺。|
|ADP-01|中央 SQLite Ping 低空間狀態、告警與寫入回滾已增加驗證；本機原生 ICMP socket 受環境限制，父版同樣失敗；保留 V 暫定待驗證，不宣稱 native PASS。|
|ADP-21|既有雲端功能保留；本輪 SQLite 持久排程等待者、手動不插隊、1–86400 秒合法 Retry-After 共用 bucket 延後已整合；手動持久排隊、跨程序執行 claim、長時間 lease 與異常時鐘、其他雲端/憑證/PG 缺口仍開放。|
|OPS-01|中央 Ping/服務目前列及低空間收據，7 日有效窗後每次最多清理128列；空閒時清理、極端容量、完整多缺口保留與政策版本保留尚未完成。|
|OPS-02|持久等待序列、手動配額延後、Retry-After 與 Ping 原因/UI；全例外與全路徑、獨立診斷及跨程序觀測待補。|
|OPS-03|SQLite 排程等待順序持久化，手動不插隊；120 秒續租、有界4096等待者；非跨程序工作執行鎖，長等待重啟保序、manual FIFO 與 PG/HA 尚缺。|

## 已核准順序不變

1＋2＋5 仍 PARTIAL；先補 SNMP/Site（不得自行解除 R8）、完整缺口/正常與略過採樣身份、持久手動與自動公平、長等待及診斷殘餘。完成後才開始3 SQLite/PostgreSQL共用交易和真正雙程序競爭驗證；再做4＋6（政策保留、正式 monitor_checks）。原19缺失歷史卷、2損壞原檔、約540 MB缺失交接，遠端 Recovery 與獨立時間仍未解決。所有歷史清冊/報告保留，非當前驗證。

---

# 前次完整盤點與歷史（歷史內容不覆蓋上述現況）

# NetConfig 原始 160 項需求現況盤點（2026-12-11 Taipei）

**文件同步，非新版本／新階段／新驗收門檻。** 唯一功能原始碼基準：`NetConfig_PARITY-05_2026-12-11_Current-State-Quota-Fairness-Diagnostics_PARTIAL_NO-GO.zip`；SHA-256 `dd19ec60dcc252698e3b788b89a59862bd2083ec199a582ddfd9b2cea7471342`，851 檔。原封存檔不變。原 `PRODUCT_CAPABILITIES.json` 的 160 需求、15 組、11 階段、標題、驗收及歷史狀態均保持原樣；本盤點是其最新衍生狀態視圖，不修改機器可讀原始需求清冊。R8 FROZEN；Production NO-GO；IMPLEMENTED_TESTING_DEFERRED；PARITY-04/05、ADP-21 PARTIAL；scope_complete=false；full_regression_green=false；installation_approved=false；release_eligible=false。

## 判讀規則與統計

- I（已完成實作）：原列有限功能已有來源與相應精確候選本地測試證據，未識別該列獨立功能缺口；不是全產品、原生或正式驗收 PASS。
- V（僅剩驗證，暫定）：原列核心驗收功能可從來源與測試定義辨認；本次未發現該列必須另寫的功能，但未完成精確版本對應全驗證。若原驗收測試揭露缺口，退回 P；不表示通過，也不消除其他需求的共同平台缺口。
- P（部分實作）：已有相關實際來源或整合，仍有功能、整合或待核對的實作缺口。
- N（未確認專用實作）：未能在此版本確認符合原列的專用實作；不是斷言整個 repository 完全無相關程式碼。相鄰功能與測試只作查核入口，不計完成。

|分類|數量|占原始需求|
|---|---:|---:|
|已完成實作|1|0.625%|
|僅剩驗證（暫定）|19|11.875%|
|部分實作|121|75.625%|
|未確認專用實作|19|11.875%|

**原列實作閉合候選（I+V）= 20/160 = 12.5%**；其中 I 僅 1 項（0.625%），V 19 項是待驗證分類，不是正式完成。
**需繼續實作／核查（P+N）= 140/160 = 87.5%**。已有局部或完整來源進展 I+V+P=141/160 = 88.125%；此為覆蓋率，不是完成率。各原列大小不同、P 完成程度不一，沒有工時分解，不給虛構加權百分比或工期。

## 證據界線

本次是唯讀靜態逐項盤點：讀取原始需求、來源宣告/呼叫與對應測試定義，檢查最新及內含歷史開發文件，對照精確候選的既有 final JUnit。已確認 851/851 檔案內容、ZIP 模式及 CRC；11/11 交付校驗；53/53 證據內部校驗；479 個 Python 檔 AST 語法檢查。兩份既有 JUnit 都是 254 PASS、1 FAIL，255 個測試身份及結果一致。本次**未完成任何新的動態測試**：嘗試啟動追加測試的 streaming execution 未獲環境支援，沒有測試結果。不能把相關測試檔的存在或既有模組 PASS 視為整個需求 PASS。也未逐行證明所有執行路徑或進行外部環境攻防/驗收。

精確候選繼承 FAIL `test_source_label_alone_and_old_replay_not_credited` 保留。Full regression NOT_RUN、native 0/16 NOT_RUN、installer NOT_BUILT；不解除 PostgreSQL/HA、R8、remote Recovery、獨立時間或任何歷史缺口。原 19 缺失歷史卷、2 損壞原檔、~540MB 缺失交接仍未恢復。

## 使用者核准的修正順序（不是新增需求/階段）

1. 先完成 **1+2+5**：低空間目前值/告警、所有保存路徑及缺口與去重；持久公平配額、手動/自動公平及 Retry-After；安全診斷完整契約與 UI。中央 SQLite 已有局部；不擴張新監控功能。對應 SEN-01/04/08/09/10、ADP-21、OPS-01/02/03、相關 SLA/PAU/NTF。
2. 再做 **3**：共用 SQLite/PostgreSQL 交易、真正 PG schema/migration、雙程序 claim/通知/版本/配額、UNKNOWN fail-closed；SITE-11/12/13、SEN-08/09/10、OPS-03/05/09 等；PG 真實雙程序證據不得以 SQLite 取代。原 R8 FROZEN 不自動解封。
3. 再做 **4+6**：政策版本與顯式引用、保留最近128與仍引用版本、稽核及有界批次清理/1000次保存；正式 monitor_checks/共用解析/專屬表單/連線測試/舊設定遷移、單一路徑及身份保留。NTF-04/05/09、OPS-01/05/06、HIE、DSC-09、SEN-10、ADP。兩項未開始，不混入目前功能。
4. 之後按既有 Roadmap 續做下表 P/N，V 逐項驗證；只在原驗收發現缺陷時補 source，不重新造已存在功能。原各階段與正式 gate 保持原定義。

## 15 組統計

|原組|總數|I|V|P|N|尚需實作/核查 P+N|
|---|---:|---:|---:|---:|---:|---:|
|SEN Sensor／Channel 共用模型|10|0|2|8|0|8|
|DEP 依賴暫停及介面告警降噪|11|0|3|8|0|8|
|HIE Site／Group／Device／Sensor 繼承|8|0|0|8|0|8|
|DSC 受控發現與設備範本|10|0|2|7|1|8|
|SLA 可用率、歷史與 SLA|9|0|0|9|0|9|
|SITE 完整分站 Collector 與 HA|14|0|4|8|2|10|
|PAU 暫停、維護與排程|7|0|1|6|0|6|
|NOC 自訂 Dashboard、地圖與 NOC|9|0|0|7|2|9|
|NTF 通知、升級與送達政策|11|0|1|10|0|10|
|ADP 監控類型完整擴充目錄|24|1|2|17|4|21|
|NET 網路拓撲、路徑與品質|11|0|1|7|3|10|
|FLW 流量分析與接收品質|11|0|1|8|2|10|
|CFG 設定、合規與變更管理|8|0|1|4|3|7|
|INV 資產、IPAM 與端點|7|0|1|4|2|6|
|OPS 可靠性、安全、API 與操作完成度|10|0|0|10|0|10|
|合計|160|1|19|121|19|140|

## 原始狀態轉移（原清冊保留，不覆寫）

|原始狀態|I|V|P|N|
|---|---:|---:|---:|---:|
|source_present|1|15|3|0|
|partial|0|2|88|0|
|planned|0|2|29|18|
|review_required|0|0|1|1|

## 原始 11 階段（不重分配需求）

每階段顯示原始 groups/focus；群組有重疊，不將階段行加總。focus 之外的原群組仍保留。階段開發狀態依現況來源，不修改原 acceptance。

|階段|原標題|原 groups / focus|本次判讀|
|---|---|---|---|
|PARITY-01|Sensor／Channel 與 ICMP Ping|SEN, ADP / ADP-01, ADP-02|PARTIAL；共用保存與 Ping 殘缺|
|PARITY-02|依賴、低噪介面告警與現有拓撲缺陷|DEP, NET / NET-04, DEP-07, DEP-09, DEP-11|PARTIAL；依賴/介面與拓撲殘缺|
|PARITY-03|繼承、發現與完整範本|HIE, DSC / —|PARTIAL；多層繼承、發現、完整範本缺|
|PARITY-04|可用率、SLA、暫停與維護|SLA, PAU / —|PARTIAL；時間、遠端 Recovery、SLA 殘缺|
|PARITY-05|通知政策、升級、值班與送達|NTF / —|PARTIAL；通知核心已做，剩餘路由/操作及保留政策|
|PARITY-06|DNS／NTP／SQL／HTTP／Windows／Linux|ADP / ADP-03, ADP-04, ADP-08, ADP-10, ADP-11, ADP-13, ADP-14|PARTIAL；DNS/NTP/SQL 提前做，其他類型未齊|
|PARITY-07|完整分站與 HA 實機驗證|SITE / —|PARTIAL；PG/HA 及分站缺，R8 FROZEN|
|PARITY-08|NOC、地圖與實測路徑|NOC, NET / NET-07, NET-11|未集中實作；NOC/NET 已有基礎，主動路徑缺|
|PARITY-09|流量品質、IPAM 與設定生命週期|FLW, INV, CFG / —|未集中實作；FLW/INV/CFG 已有基礎，剩餘多|
|PARITY-10|虛擬化、雲端、硬體與監控目錄|ADP / ADP-15, ADP-16, ADP-17, ADP-18, ADP-19, ADP-20, ADP-21, ADP-22, ADP-23, ADP-24|PARTIAL；ADP-15/16/21 已做局部，其他類型未齊|
|PARITY-GATE|每批平台可靠性與整體功能覆蓋驗收|SEN, DEP, HIE, DSC, SLA, SITE, PAU, NOC, NTF, ADP, NET, FLW, CFG, INV, OPS / —|NOT COMPLETE；完整回歸、native 0/16、installer 未完成|

## 逐項盤點索引

完整 160 列原驗收、來源／測試與具體剩餘內容，見同包 `REQUIREMENTS-160-AUDIT.md`；機器可讀 `REQUIREMENTS-160-AUDIT.json` 及 `SOURCE-TEST-INDEX.json`。


---

# Owner-prioritized correctness continuation — 2026-12-11 Taipei

Sole parent: 849-file Scoped-HTTPS-Atomic-Companion-AWS-CPU, SHA-256
`544eb1d6852cf789c88b0f8c292bb000a129becbd7a27aaaaf7539229b3bf6d5`.
Original 160 requirements / 15 groups / 11 stages and all acceptance definitions
preserved; no new roadmap stage, release identity or acceptance gate. R8 FROZEN.
PARITY-04 / PARITY-05 / ADP-21 (PARITY-10) PARTIAL. Production NO-GO;
IMPLEMENTED_TESTING_DEFERRED; native 0/16 NOT_RUN; full regression NOT_RUN;
installer NOT_BUILT; scope_complete=false; installation_approved=false;
release_eligible=false. Prior 222 PASS / one inherited FAIL per tree is historical.
See detached exact-source Verification and Evidence for actual new runs.

## Owner-directed sequence (not new roadmap phases)

1. First group: issue 1 low-space current result separation, issue 2 fair cloud
   quota admission, issue 5 safe collection diagnostics. This continuation is a
   bounded implementation; residuals below remain OPEN, not blanket native blockers.
2. Next issue 3 shared SQLite/PostgreSQL transactional authority, actual PostgreSQL
   two-process contention and HA outcome-unknown semantics. NOT_STARTED here.
3. Then issues 4 policy revision retention and 6 structured monitor configuration.
   NOT_STARTED here. 128 policy edit ceiling remains; legacy monitor_ports stays.

## 1: Current state and history (bounded central SQLite service path)

One additive monitor_current_results row per (device,kind,target), with source,
observation time, sample identity/digest, latest valid time, safe diagnostic and
latest gap start/end/skipped count. Retained raw history supplies fallback for
old installations; Site-owned devices do not take the central overlay. Under
history reserve pressure, update current row and existing Channel/Sensor state
and alert/event lifecycle in the same strict transaction, skipping raw,
Channel and scalar observations. Essential transitions and alert/outbox records
remain writable. True write failures roll back; failure is not a saved result.
Normal writes resume when space is available. Last gap summary is not a full gap
ledger. New raw and latest current receipt replay/conflict checks retained;
older timestamps refused. Earlier skipped sample tokens are not all retained,
so no claim of arbitrary old-token replay protection with altered timestamps.
Existing Ping, SNMP, remote Site and PostgreSQL paths are not converted. No new
SLA interval credit, no fabricated remote Recovery or independent clock proof.
Notification evidence that explicitly requires omitted historical samples can
still defer. No physical disk-fill, native full-disk or HA qualification.

## 2: Provider budget and repeated samples

Local scheduler preserves original due timestamp on quota denial, separately
tracks retry-at, sorts by oldest due time, releases claim before returning and
creates no worker, no failed/Unknown sample or refreshed observation time. All
required buckets must become available; no partial reservation. Existing 15 s
provider spacing retained. Bounded local fairness, not durable distributed queue
or guarantee against manual traffic competing for quota. Manual denied quota
returns quality=not_executed with DEFERRED_QUOTA and retry_at; excluded from
persistence. UI displays waiting and last valid collection. Repeated exact
provider metric observation with matching authority/value is no-op, preserves
original time/current observation and history. Conflicting/older measurement
still refused; freshness expires naturally. AWS CPU current freshness bounded by
provider measurement budget (600 s) instead of 120 s. No provider Retry-After
scheduler, distributed budget, automatic credential renewal or native API tests.

## 5: Safe diagnostic verdicts

Shared fixed vocabulary: valid/unknown/not_executed, reason_code, reason_summary,
retry_at; selected Cloud, legacy Azure Health, vCenter, Hyper-V, SQL, NTP, DNS
collection failure paths emit allowlisted codes, not exception text or response
bodies. Known dependency/authentication/TLS/network/format/staleness/identity/
throttle failures distinguished where classified. Unknown remains collection
uncertainty, not a fabricated target Down. Legacy blank Unknown remains valid
and maps to generic COLLECTION_UNKNOWN. Current row and service fragment expose
safe reason/last gap, quota waiting and bounded scheduler error. Not all legacy
collectors/failure paths migrated; no full diagnostics, browser or locale QA.

## Preserved remaining scope

PostgreSQL/HA guards remain. Existing NTF-03/05/08/09/11 and ADP-21 unfinished
functionality, all PARITY-04 gaps, remote Recovery and independent time remain.
No live provider/API/SMTP/HTTPS or production mutations, install or Git. Additive
schema bootstrap only; no new schema revision identifier. Historical 19 missing
volumes, two damaged originals and ~540 MB missing handover still unresolved.

Original document history follows unchanged.

---

# Original PARITY-05 / ADP-21 — scoped HTTPS route plans, atomic companion staging and AWS CPU metrics (2026-12-11 Taipei)

Development-only continuation from sole exact 847-file parent `NetConfig_PARITY-05_2026-12-11_Roster-Bound-Actions-HTTPS-Escalation-Disk-Metrics_PARTIAL_NO-GO.zip`, SHA-256 `eae17f2b973424e8affe89c4adbaf15cb9cdbb845390071556fa526e92def661`. Original PRODUCT_CAPABILITIES.json retained byte-identically: 160 requirements, 15 groups, 11 stages and unchanged acceptance definitions/assignments. R8 FROZEN; PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (original PARITY-10). IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT. No new version, stage, acceptance gate, schema revision, database table, mandatory dependency, Git or deployment. This source header is not a test receipt; see detached verification and evidence. Historical text below is preserved byte-for-byte and is not a current status override.

## NTF-08/03/09 — scoped, multi-endpoint independent HTTPS plans (PARTIAL)

Optional explicit OS mode `NETCONFIG_NOTIFICATION_HTTPS_ONLY=@policy` selects the effective reviewed policy's optional `https_routes` object, e.g. `{"default":["S","W"],"ALERT_ESCALATION":["T"],"ALERT_ESCALATION_2":["W"],"ALERT_ESCALATION_3":["S"]}` (synthetic aliases). Existing global single-alias and absent-mode SMTP/companion behavior retained. Each list contains 1–3 unique valid aliases. Whole-field inheritance along the existing exact central group/device/Sensor policy chain; stale scope bindings stay inert, remote continues global policy. Each alias must have an existing OS-approved HTTPS route and dedicated Vault credential; an unavailable/invalid alias defers the entire new plan without SMTP fallback. No arbitrary URL, new host approval, transport or credential authority. Use existing reviewed JSON editor; no new graphical route-plan editor.

The durable independent marker stores a tagged canonical route plan in its existing TEXT alias column, with one proof of all effective fields, scope origins, configured routes and every referenced endpoint's opaque credential proof (including future escalation endpoints). Existing single-alias markers remain unchanged. Exact plan and credential authority must match the opening for every follow-up/recovery. New child rows and parent conservative FAILED state stage atomically before any external I/O. Child claims/attempts/receipts remain independent; parent SENT only when every exact selected child has a genuine completed ACCEPTED receipt. The parent attempt count is the maximum child attempt count. Missing membership, changed credentials or policy refuse/suppress rather than retarget; known Slack rate-limit retry remains per child, no accepted or uncertain child replay. UNKNOWN in one child does not block already independently approved pending siblings, but prevents parent acceptance and follow-up progression. Operator observations use each planned child's own latest attempt; no external verification or promotion. Parent state is not final downstream channel/mailbox delivery. SQLite and OS/Vault administrators remain trusted; no global HA lease, independent anti-rollback or cancellation-after-admission guarantee. Older binaries do not understand tagged plans; downgrade is not qualified.

Optional `https_escalation_seconds` list (0–3 offsets, 60–604800 seconds, at least 60 seconds apart) is scoped via existing field inheritance and requires an effective route plan. Used only for a planned independent opening; existing SMTP escalation configuration and single-alias timing unchanged. Three levels can use distinct approved endpoints, without SMTP-shaped recipients or tracked SMTP opt-in; absent independent offsets retain existing policy timing. Each planned follow-up requires genuine opening acceptance, higher escalation levels also require genuine completed predecessor receipts for every selected alias. Existing firing, delay, pause, maintenance, exact Sensor identity, holiday hold and cycle checks retained. Remote Recovery and independent time remain OPEN. Reports remain SMTP.

## NTF-08 — crash-atomic tracked SMTP companion staging (PARTIAL)

Record the digest of existing companion configuration and per-alias opaque Vault proofs at each tracked SMTP admission. Companion stage requires unchanged authority at SMTP receipt completion; unavailable/changed configuration is refused with audit, not automatically adopted. Tracked SMTP receipt, parent SENT and eligible companion staging now share the same SQLite root transaction using the existing nested savepoint. No external network I/O inside that transaction. A crash before the joint commit rolls back both the receipt and staged children to the already-durable UNKNOWN SMTP claim, with no automatic replay. A committed eligible receipt has its staged rows; no scan/reconstruction of older SENT rows. Explicitly unavailable endpoints may be audited and omitted; known staging refusal is not a guaranteed companion delivery. This is atomic DB staging, not atomic SMTP+HTTPS remote submission, exactly-once delivery or cross-Controller qualification. Companion selection remains global OS route list; no scoped companion-only selection.

## ADP-21 — AWS EC2 CPU performance and temporary credential expiry (PARTIAL)

New fixed read-only `cloud-read=ALIAS@aws-cpu@REGION/ACCOUNT/INSTANCE@R1` profile on `monitoring.REGION.amazonaws.com`, exact existing OS binding and dedicated encrypted Vault credential. Reuses optional botocore SigV4 signing, STS GetCallerIdentity account verification, then CloudWatch GetMetricStatistics (2010-08-01) for one `AWS/EC2` CPUUtilization metric, explicit InstanceId, Percent, Average, 300-second period, bounded 15-minute window ending on the last completed five-minute boundary. No discovery, enumeration, mutation, pagination, credential search or retries. Validate response namespace/metric label, unit, bounded unique aligned timestamps, finite percentage 0–100, completed sample aged 300–600 seconds; reject malformed/missing/stale/incomplete data. The response does not echo the instance dimension; attribution is to the exact authenticated request, not independent provider identity attestation. Uses separate aws-cpu target and AWS-labeled CPU percent Channel; prior EC2 health and Azure CPU definitions/history unchanged. Same shared AWS budget as EC2 health, at most two provider requests per reservation; no repeated datapoint credited as fresh sample. Optional numeric finite `expires_at` Unix timestamp in existing temporary AWS credential JSON; reject already expired or within 15 seconds at provisioning/reservation/worker validation and when projecting current credential authority. Legacy credentials without expiry retained for compatibility; renewal remains externally managed. Actual provider roles, TLS, CloudWatch responses, pricing, credential renewal, fairness, Retry-After, distributed quotas and more service/metric coverage remain OPEN. This is not physical availability or independent SLA time. References: https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_GetMetricStatistics.html and https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/viewing_metrics_with_cloudwatch.html . No live cloud or external notifications sent.

## Remaining original requirements and preserved evidence

NTF-05 scoped weekly/holiday graphical editor, independent person catalog and consensual shift swap workflows remain OPEN; NTF-11 multi-recipient personalized messages and remaining authorized actions unchanged. NTF-09 independent authenticated external reconciliation, historical legacy gaps and anti-rollback remain OPEN. NTF-08 graphical route configuration and scoped companion selection, broader destinations/transport qualification remain OPEN. ADP-21 AWS additional metrics/services, automatic credential renewal, Azure additional metrics and historical legacy Vault migration, M365 additional service monitoring, provider Retry-After/fairness/distributed quota remain OPEN. All earlier DNS/NTP/SQL/VMware/Hyper-V and other adapter gaps, remote Site Recovery/receipts/delay, independent time/duration, historical SLA/catalog/reporting and all native/installer/full-regression gaps retained. Do not redo prior implementation or treat all native/other adapters as blanket blockers. Inherited Site identity-refusal assertion unchanged; prior 208 PASS / 1 FAIL per tree remains historical evidence only. Six supplied prior delivery volumes preserved separately; other 19 registered volumes, two damaged originals and missing ~540 MB handover unresolved. In-tree older release artifacts and manifests remain historical, not a matching installer or current candidate inventory. Current detached exact inventory/checksums authoritative.

---

# Original PARITY-05 / ADP-21 — roster scheduling, bound email actions, HTTPS receipt authority and Azure disk metrics (2026-12-11 Taipei)

Development-only continuation from sole exact 844-file parent `NetConfig_PARITY-05_2026-12-11_Independent-HTTPS-Shared-Cloud-Authority_PARTIAL_NO-GO.zip`, SHA-256 `a98443eb2837f370d8e3be7cc3983ba00dbce9c215cdf001836ab2f4a62ad15c`. Original PRODUCT_CAPABILITIES.json remains byte-identical: 160 requirements, 15 groups, 11 delivery stages and unchanged acceptance definitions/assignments. R8 FROZEN; PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (original PARITY-10). IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT. No new version, stage, gate, schema revision, database table, mandatory dependency, deployment or Git operation. This source header does not claim exact-source test results; see detached verification/evidence for actual completed runs. The older material following it is historical, not a current status override.

## NTF-05 — named roster catalog, graphical schedules, two-date swaps (PARTIAL)

In Alerts > Notification policy, with existing OS seed and explicit `NETCONFIG_NOTIFICATION_POLICY_WEB=1`, administrators can add/replace/delete up to 32 named roster labels mapping one-to-one to exact existing SMTP allow-listed addresses. Optional global policy field `roster_catalog` is a JSON object, e.g. `{"Primary":"primary@example.test"}` (synthetic only). Names are 1–64 ASCII letters/digits/spaces/dot/underscore/hyphen, start alphanumeric. The catalog is a display/selection aid, not a second recipient authority or independent person/account database; removing or renaming a label never changes existing address-valued routes. Named labels appear in existing global/scoped rotation choices and new weekly/holiday choices. No arbitrary address, user assignment or account mapping is inferred. Existing policy body limit, revision cap, scope and recipient constraints remain.

Global graphical weekly shifts allow add/update/delete, multiple weekdays and approved recipients, exact HH:MM start/end with 24:00 end, existing no-overlap and split-at-midnight validation, max 32. Global graphical holidays allow add/replace/delete and explicit empty recipient hold, max 128 existing dates. Two-date swap requires active global rotation on both dates, distinct rotation members, distinct exact calendar dates and neither date already overridden; saves two explicit holiday entries with swapped members in a single reviewed policy revision. No change to ordered rotation or recurrence; existing scoped overrides may supersede global holidays. Past dates are not prohibited but do not replay historical delivery. These are administrator-reviewed date overrides, not an autonomous shift request/consent workflow, per-person availability calendar, or graphical scoped weekly/holiday editor. Removing a holiday restores ordinary routing. No unreviewed writes, arbitrary person destinations, new schedule authority, or send from editor. Existing admin role, CSRF, one-time review, revision conflict checks, SQLite audit and all policy validation remain in the write path. Multi-select is an ordinary form control; full browser/accessibility qualification remains NOT_RUN.

## NTF-11 — optional strict recipient-to-console-account binding (PARTIAL)

Existing email action base URL, expiry, session-bound review/confirm, revocation, role, exact alert/Sensor and completed tracked SMTP requirements remain. Optional OS setting `NETCONFIG_NOTIFICATION_EMAIL_ACCOUNTS` contains an explicit JSON mapping from approved SMTP addresses to exact console usernames (synthetic example `{"primary@example.test":"oncall-operator"}`). Max 32 unique addresses and usernames, no inferred correspondence, no Web delegation or new directory authority. Strict mode only issues action links when the original fixed delivery route has exactly one recipient and an existing enabled operator/approver/admin mapping. No personalized link is included in a shared SMTP envelope, even a retry of an originally multi-recipient delivery. Message delivery remains independent of optional link issuance. At issuance and review/execute, digest binds entire mapping, exact address, exact username, account creation time, role and existing password salt as an account-incarnation discriminator; raw salt not persisted in the action row. A different account, mapping drift, disabling/removing mode, changed role, changed account incarnation, or missing/invalid mapping refuses strict token use. Existing action proof also binds base/restore/policy authority. Pre-existing unbound tokens are not adopted while strict mode is enabled. Without opt-in, prior unbound compatibility semantics remain; restoring the exact configuration can restore still-valid nonrevoked tokens (including unbound legacy tokens when opt-in is removed), so this is not an independent anti-rollback or permanent revocation mechanism. Strict mode is recommended where account binding is required; OS/SQLite administrators are trusted, no independent mail identity or session-incarnation authority, no SSO-directory mapping, no per-recipient message generation for shared envelopes. Only existing acknowledge/pause actions are available; no privilege elevation. No actual email sends or physical client testing.

## NTF-09 — independent HTTPS UNKNOWN observations (PARTIAL)

Existing admin notification history now shows bounded operator evidence annotations for an exact independent HTTPS alias/delivery/latest attempt in genuine UNKNOWN child/attempt and FAILED parent state. Both incomplete claim and completed UNKNOWN receipt can receive one distinct bounded evidence-ID observation, recorded transactionally through existing audit. Duplicate, wrong identity, unsupported state, unauthorized role and malformed evidence refused. Incomplete observation remains visible when a genuine receipt arrives later. The observation is neither an authenticated endpoint receipt nor independent verification; cannot mark SENT, modify receipt facts, authorize replay or advance escalation. No automatic reconciliation or external delivery confirmation, independent custody or distributed anti-rollback.

## NTF-03 / NTF-08 — higher-level independent HTTPS escalation (PARTIAL)

Existing multi-level policy parser, queue and delivery-time checks reused. In the existing independent HTTPS lane, levels 2/3 require a genuinely accepted opening and prior levels, exact independent alias/config marker matching opening, latest completed ACCEPTED HTTPS attempt, matching opening endpoint credential proof and no mixed SMTP recipient evidence. SMTP lane retains genuine tracked SMTP receipt rules. No false SMTP receipt, external observation promotion, or email action on HTTPS-only path. Existing delay, pause, alert-cycle, current route and credential fences remain, including no fallback or retargeting. Same fixed global alias for each level; no distinct escalation endpoint or per-recipient route, no multi-alias fan-out; existing policy still requires approved SMTP-shaped escalation recipient declarations and tracked-recipient opt-in for multi-level configuration even in HTTPS lane. Separate HTTPS-only escalation configuration without SMTP-shaped recipients remains OPEN. Existing post-SMTP companion staging gap remains OPEN.

## ADP-21 — Azure VM platform disk byte totals (PARTIAL)

Two optional new explicit profiles: `cloud-read=ALIAS@azure-disk-read@VM_ARM_ID@R1` and `cloud-read=ALIAS@azure-disk-write@VM_ARM_ID@R1` on fixed `management.azure.com` System device. Exact OS `NETCONFIG_CLOUD_READ_BINDINGS` alias/profile and existing dedicated encrypted `cloud-monitor-ALIAS` Vault credential (Azure tenant/client_id/client_secret) required. One metric per device/profile; existing central-only scheduler and manual paths, current device/revision and Vault epoch binding, Stop-check, observation freshness/duplicate rejection, response cap and shared Azure + Microsoft identity reservations reused. Azure Monitor API 2023-10-01; exact VM metric `Disk Read Bytes` or `Disk Write Bytes`, `Total`, `Bytes`, `PT1M`, dimensionless, 10-minute bounded query. Validate exact metric ID/name/unit, one undimensioned series, bounded points, finite nonnegative total <=2^53-1, unique timestamps and <=600 s freshness; no CPU or rate substitution, no missing-as-zero. Publish separate typed `disk_read_bytes` or `disk_write_bytes` Channel, unit B, one-minute total, not bytes/sec, separate resource profile/history. Existing CPU definitions and other existing cloud profiles unchanged; no data transfer to old availability/SLA sensor. See Microsoft supported metrics reference: https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-metrics/microsoft-compute-virtualmachines-metrics . Native API identities, TLS, actual responses and cloud account permissions remain NOT_RUN; controlled responses only. AWS additional metrics/services/automatic credential renewal, additional M365 service monitoring, more Azure metrics, historical legacy Vault migration, provider Retry-After/fairness/distributed quota remain OPEN.

## Remaining original requirements and prior evidence

All earlier DNS/NTP/SQL/VMware/Hyper-V and other Adapter gaps, remote Site Recovery/receipts/delay, independent time and duration, historical SLA/catalog/reporting, all prior Native/installer/full-regression gates remain open. NTF-05 scoped weekly/holiday scheduling and independent person catalog/consensual swaps, NTF-11 per-recipient shared-envelope binding and other authorized action functionality, NTF-09 independent external confirmation and historical legacy gaps, NTF-08 per-scope/multi-destination routing and atomic companion staging, NTF-03 distinct independent level routes remain partial/open. Do not treat all remaining native or other adapter requirements as blanket blockers to feasible implementation. Inherited `test_source_label_alone_and_old_replay_not_credited` was not modified; earlier exact-parent evidence shows actual identity refusal with mismatched expected `central` expression. Prior 175 PASS/1 FAIL per tree is historical evidence only; exact new tests in detached report. Five available prior Current-Delivery volumes remain separate, with the other 19 registered volumes, two damaged originals and missing ~540 MB handover unresolved. Historical in-tree release artifacts/manifests remain historical (not a matching installer or new source manifest); current detached exact inventory/checksums authoritative for this development candidate.

---

# Original PARITY-05 / ADP-21 — independent HTTPS delivery, scoped escalation and shared cloud request authority (2026-12-11 Taipei)

Development-only continuation from sole exact 842-file parent `NetConfig_PARITY-05_2026-12-11_HTTPS-Email-Actions-Scheduling_PARTIAL_NO-GO.zip`, SHA-256 `781d81c47171e6191c892324bf2576444595ab4f97195bdd0257bc3604224569`. All original 160 requirements, 15 groups, 11 stages, assignments and acceptance are preserved byte-identically in PRODUCT_CAPABILITIES.json. R8 FROZEN; PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (original PARITY-10). IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT. No new product version, roadmap stage, acceptance gate, schema revision identifier, mandatory dependency, Git operation or deployment. One additive SQLite bootstrap table. Prior governance text below is preserved, not a current status override.

## NTF-08/09 — independent fixed HTTPS-only route (PARTIAL)

Optional OS-admin `NETCONFIG_NOTIFICATION_HTTPS_ONLY` value is one existing approved alias from `NETCONFIG_NOTIFICATION_HTTPS` (e.g. `S`, using synthetic examples in previous documentation). Absence keeps the previous SMTP/companion behavior. Local SQLite, enabled Alerts workspace, operational notification switch and valid existing notification policy required. Invalid/unavailable authority defers without SMTP fallback while opted in. Dedicated existing encrypted Vault URL, exact approved hostname, existing bounded HTTPS child, payload and public-address/TLS/redirect rules are reused unchanged. A single global fixed alias is an explicit separate transport choice, not recipient-derived routing. Empty SMTP allow-list with valid empty fallback/shifts and no escalation is supported. SMTP recipient selection does not choose the HTTPS alias; explicit empty holiday holds, delay/evidence, maintenance, notification-only pause, current Sensor, alert-cycle and follow-up checks remain. The current SMTP-shaped policy parser is reused, including its approved-recipient requirements for configured escalation. Reports remain SMTP and are not part of this switch. No automatic migration of pending historical SMTP retries or sends; an already attempted due SMTP row cannot acquire independent transport authority. A due but not-yet-admitted row uses current authority, not queue-time authority.

Under the existing SQLite write transaction, re-read due row and exact alert; validate current effective scoped policy, current linked delay and hold rules; insert `notification_https_independent(delivery_id,alias,config_proof)`, insert one existing HTTPS queue row with exact Vault proof, policy proof and alert proof, set parent FAILED with explicit staged/not-accepted text, and audit. Rollback if staging or audit fails. This parent representation is intentionally conservative during staged/retry/UNKNOWN work; admin HTTPS history distinguishes its actual queue state. Independent marker, parent and child are staged together before any external call. On every HTTPS admission, revalidate marker, exact alias/config/effective policy including scope origins, Vault proof, current alert snapshot, cycle and evidence. Hold defers; changed authority/snapshot or stale state suppresses. Existing opening-cycle follow-up/recovery cannot silently switch from SMTP to HTTPS or from independent to SMTP; admitted independent opening binds later independent items to the same configuration and Vault proof. If the mode is removed after an independent opening, later ordinary follow-up/recovery for that opening is suppressed. Separate recovery with no opening is still governed by current authority. Pending work with the whole HTTPS configuration removed is not processed until restored, and is age-checked on resumption.

Reuse original bounded per-pass 3 admissions, one-hour age from staging, 10-second isolated worker, 3 attempts and Slack explicit 429-only retry (60..3600-second bounded Retry-After); no new network functionality or destination class. Durable child claim UNKNOWN, attempt record and parent claim update commit before external I/O. A crash leaves UNKNOWN; no replay. Receipt and parent completion commit together; only genuine endpoint acceptance promotes independent parent SENT. Endpoint acceptance is not downstream delivery. SMTP receipt records remain absent; `_tracked_sent` remains SMTP-only, so no email action token and no pretend SMTP receipt. Normal reminder/first escalation can follow a successful opening where existing policy authorizes it; higher escalation levels still require real tracked SMTP predecessors and remain unsupported for independent HTTPS. Existing companion path still works and retains its historical post-SMTP staging gap. Admin policy page shows independent route marker/digest and existing attempts, without secrets. No arbitrary private destinations, multi-alias independent fan-out, per-recipient HTTPS or per-scope HTTPS routing, native external confirmation, reconciliation of UNKNOWN, new provider permissions, independent clock, distributed single-writer/HA, mixed-configuration controller fencing, transport cancellation or downgrade guarantee. Use consistent OS config on a single Controller. No external sends in tests.

## ADP-21 — shared persistent request buckets and additional read-only profiles (PARTIAL, original PARITY-10)

Reuse `cloud_read_budget` table and 15-second reservation spacing. Azure CPU, new Vault-backed Azure Resource Health and legacy OS-token Azure Resource Health now share `azure` reservation bucket. Azure client-credential profiles and Microsoft 365 share an additional `microsoft_identity` bucket across tenant aliases; all needed reservations checked and updated atomically under the existing SQLite transaction, with no partial consumption if a bucket is unavailable. Manual and scheduled legacy Resource Health now reserve before worker launch, rechecking exact inventory, configured job, central ownership, enabled/stop-check status and OS token binding. Budget denial does not launch worker; no refund after admission. Old direct adapter worker fixture functions remain low-level collectors, not a distributed admission protocol. Local wall clock, not independent time; no Retry-After scheduling or distributed/provider actual quota guarantee. Shared Microsoft identity bucket conservatively throttles both token issuers irrespective of tenant. No automatic legacy credential migration or automatic credential refresh for AWS. Existing cloud and legacy adapter profiles remain compatible; native role/permissions/identity/network qualification deferred.

New `cloud-read=H1@azure-health@<exact VM ARM resource>@R1`, host `management.azure.com`, explicit OS binding `NETCONFIG_CLOUD_READ_BINDINGS`, dedicated encrypted `cloud-monitor-H1` credential (Azure `tenant`, `client_id`, `client_secret` JSON), using same existing administrator-only Vault setter. A fixed tenant OAuth token request followed by Azure Resource Health Get By Resource API 2025-05-01. Validate exact ARM identity, known state and provider-reported timestamp (maximum 600s, 5s future tolerance); no response body, token or credential exposed. Resource Health is a provider observation: no CPU value, distinct `cloud.read_observation` resource `azure-health/H1`, no SLA inclusion. Same current credential epoch, incarnation, recovery and repeated/older provider sample rejection as Azure CPU. This is an opt-in Vault-backed alternative, NOT an in-place migration of `azure-health=` legacy sensor, its history or SLA authority. Do not automatically delete or rewrite a legacy binding; operator must decide whether to use both and account for shared quota contention. No new provider API mutation or discovery.

New `cloud-read=EX1@m365@<tenant UUID>/Exchange@R1`, host `graph.microsoft.com`, same dedicated Vault profile, fixed tenant token grant and Graph v1.0 service-health GET for `Exchange Online`; response must identify both `Exchange` and `Exchange Online`. Existing suite profile unchanged. No mailbox reads or tenant mutation. ServiceHealth.Read.All application permission (admin consent), not independent tenant availability. Azure Health read permission scoped to selected VM; no real account, grant, endpoint, external provider response or actual TLS identity was tested. API contracts consulted: https://learn.microsoft.com/en-us/rest/api/resourcehealth/availability-statuses/get-by-resource?view=rest-resourcehealth-2025-05-01 ; https://learn.microsoft.com/en-us/graph/api/servicehealth-get?view=graph-rest-1.0 ; https://learn.microsoft.com/en-us/graph/api/serviceannouncement-list-healthoverviews?view=graph-rest-1.0 . AWS extra metrics/services/automatic renewal, Azure additional metrics, M365 additional services, in-place legacy Vault migration with full historical identity semantics, fairness/backoff/Retry-After/distributed budgets and broader provider tests remain OPEN. No new native/independent availability authority.

## NTF-03 — graphical existing scoped escalation (PARTIAL)

The existing global escalation editor is extended to an existing exact group/device/Sensor scope index. Explicit inherit removes three escalation fields, removing an otherwise empty override; explicit override writes the existing pair and extra levels together (including an explicit empty list when disabled). Existing approved recipients, contiguous increasing offsets, review digest, stale revision, CSRF, admin and save authority retained. Other override fields and exact binding unchanged. No creation of arbitrary scope, new scheduler, or independent HTTPS higher-level authorization. Existing scoped partial entries with only one of the optional extra-level fields are not expanded into inherited displayed values; choosing override replaces all three fields. Use existing review of full policy to confirm changes.

## Remaining original scope and evidence boundary

NTF-05 full roster catalog, shift swaps, graphical weekly and holiday scheduling remain OPEN. NTF-11 recipient-account binding and remaining authorized email actions remain OPEN; existing secure actions unchanged. NTF-09 independent external UNKNOWN reconciliation, SMTP/HTTPS confirmation and remaining historical route authority remain OPEN; no new outcome annotation or replay authority. All previous PARITY-04 Adapter, remote Recovery, independent time, SLA, service catalog and report gaps retained. All prior native and release gates remain unwaived. Selected source tests and controlled responses are not production qualification. The inherited `test_source_label_alone_and_old_replay_not_credited` mismatch remains unchanged, not fixed or waived. Source retains earlier frozen manifests as historical evidence; new detached Candidate Manifest and Source SHA256SUMS describe this exact editable tree. Four supplied prior Current-Delivery volumes preserved separately; 19 earlier registered volumes, two damaged originals and missing ~540 MB archive remain unresolved, not reconstructed. See detached exact-source and clean-extraction Verification, Evidence and Artifact Gate for actual results.

---

# Original PARITY-05 — HTTPS companion delivery, secure email actions, reviewed scheduling (2026-12-11 Taipei)

Development-only continuation from sole exact 838-file parent `NetConfig_ADP-21_2026-12-11_Cloud-Read-Vault-Budget_PARTIAL_NO-GO.zip`, SHA-256 `b716786d3631818c9a9a74f04e81a58ff8050613580a476d7d614e4a91de015c`. All 160 original requirements, 15 groups and 11 stages, assignments and acceptance remain byte-identical in PRODUCT_CAPABILITIES.json. PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (original PARITY-10). R8 FROZEN. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. Native 0/16 NOT_RUN, full regression NOT_RUN, installer NOT_BUILT. No new product version, roadmap stage, acceptance gate, mandatory dependency or schema revision. Three additive SQLite bootstrap tables. Historical documentation below is preserved in full and is not a current status override.

## NTF-08 — actual fixed-route HTTPS companion delivery (PARTIAL)

Default Off. Local SQLite, existing Alerts workspace and operational_notifications_enabled required. OS-admin `NETCONFIG_NOTIFICATION_HTTPS` strict JSON maps up to three distinct aliases (uppercase ASCII, 1–24 chars) to exactly `kind` and `host`. Synthetic example (no live credentials): `{"S":{"kind":"slack","host":"hooks.slack.com"},"T":{"kind":"teams","host":"flow.logic.azure.com"},"W":{"kind":"webhook","host":"receiver.example.test"}}`. Host is exact lowercase DNS hostname, no wildcard, URL, port, IP literal, userinfo, fragment or private destination. Slack fixed hooks.slack.com, service path; Teams explicitly reviewed host ending .logic.azure.com/.api.powerplatform.com/.webhook.office.com. Generic HTTPS only, no HTTP forwarding. Use administrator-only dedicated Vault entry `notification-webhook-ALIAS`, password field `notification_url` holds full URL (path/query may be secret). No generic device getter or single-read credential exposure, no display or audit of URL; encrypted Vault epoch and restore fence bind opaque route proof. Do not put live webhook URLs in shell histories or documentation. Operator must authorize external destination and data disclosure. Slack text, Teams message/Adaptive Card, generic JSON; only alert ID, delivery ID, kind, severity, not raw event body, hostname, email recipients or action links. Official contracts: https://api.slack.com/messaging/webhooks ; https://learn.microsoft.com/en-us/connectors/teams .

New companion rows are staged only after newly completed tracked SMTP SENT with all recipients ACCEPTED. Re-read exact tracked admission authority and effective policy; bind current alert snapshot, policy/allow-list and Vault revision. No scanning/reconstruction of older SENT rows, no legacy/no-policy SMTP adoption. Companion admission rechecks workspace and notification switch, exact route, parent tracked acceptance, alert cycle/snapshot, policy, current Sensor result and applicable maintenance/notification-only hold. Changed route, credential epoch, policy or stale alert suppresses; hold defers 60 s without attempt; pending rows expire on next processing after one hour. If switched Off, no new admission; on may resume previously admitted pending/retry rows if exact authority still valid and within age. Existing admitted external work cannot be recalled. At most three aliases and three due admissions per process pass, at most three attempts per alias/parent. Durable claim UNKNOWN and attempt record committed before network call; no DB transaction during send. Worker child receives approved URL components and fixed payload through stdin, no credentials in command line, DB or result; minimal environment, hard 10 s parent timeout including DNS, 3 s socket timeout, TLS >=1.2 and normal trust/hostname validation, resolve once, reject any non-global/multicast address, connect to the selected public address while retaining exact TLS hostname; no proxies, redirects or automatic reconnect/retry. Slack success requires 200 and literal `ok` (read at most 65 bytes); generic/Teams 2xx is endpoint acceptance only. Recognized rejection codes terminal; 3xx, 5xx, malformed/unknown result or crash remain UNKNOWN, never replayed. Only explicit Slack 429 with bounded integer Retry-After 1..3600 s may retry at max(60, delay), within age and attempt budget; no generic or Teams retry on uncertain outcome. EXHAUSTED visible. Local wall clock and controller budget, not shared provider quota or independent time. New history in admin Notification policy > delivery ID lists alias/state/attempt/HTTP status, no secrets. No external send or live provider response in tests.

This is a deliberate bounded companion design, NOT independent HTTPS-only notification routing, provider OAuth-based Teams tenant workflow ownership, arbitrary internal/private webhook routing, direct destination test sends, full provider-specific delivery confirmation, crash-atomic SMTP-to-companion staging or guaranteed delivery. SMTP success can occur before staging and a process crash may lose the companion; do not infer a missing receipt or reconstruct prior sends. Same-UID child isolation and in-flight cancellation/HA remain unqualified. Independent routes, broader provider auth/retries, native TLS/Teams/Slack/webhook testing, remote Site and distributed authority remain open. Old binaries cannot understand the new queues; no downgrade qualification.

## NTF-11 — actual secure email actions (PARTIAL)

Optional OS-admin `NETCONFIG_NOTIFICATION_EMAIL_ACTION_BASE` exact `https://<approved-console-DNS-host>` (no path except optional slash, query, userinfo, port or fragment), default Off. Only local SQLite and tracked active alert SMTP attempts, after claim and before external SMTP. Current tracked admission policy/effective scope must match. Issue random 256-bit codes, store SHA-256 only, 600 s lifetime from wall clock, one ack and optional exact Sensor pause per delivery/attempt. Prior attempt unused codes revoked on subsequent attempt; an already-accepted recipient may not receive the new code if later attempts only send to previously rejected recipients. Activation requires fully accepted tracked parent SENT, exact latest attempt, current alert snapshot (including latest observation identity/time), current policy, restore epoch and unsuperseded opening. No links in recovery/report/legacy mail/preview or HTTPS payload. No SMTP acceptance means no action even if a code was seen. No recipient-email-to-console-user mapping is claimed; a forwarded link cannot elevate role but another currently authorized operator holding it may act. Local DB/OS trusted; no independent time or cross-HA token authority.

Link `https://<console>/email-action#<code>` uses fragment, not HTTP query. Sign in then reopen link or paste code. GET is inert; nonce-authorized script transfers valid fragment to password field and removes it from history. POST review is read-only, then session-bound monotonic 120 s confirmation; CSRF-protected explicit confirm only. No-store/no-referrer existing headers. Require built-in TLS or explicit Secure-cookie mode with actual loopback listener and peer (trusted local TLS reverse-proxy deployment must be established externally; never trust X-Forwarded-Proto). Real TLS/proxy/browser/email-client scanner qualification NOT_RUN. Existing live user record/role checked: operator/approver/admin ack; admin-only 5 minute notification-only pause using current exact existing Sensor preview and binding. No stop-check, group pause, resolution or account changes. DB transaction atomically consumes token, updates alert/hold and audit; audit failure rolls back all. Duplicate, expiry, role changes, stale alert, superseded claim, changed policy or restore, revoked tokens fail closed. Admin revoke by delivery ID (CSRF). Off prevents use while off; re-enable of exact unchanged authority can resume still-valid unused codes unless revoked, no independent anti-rollback. Codes not stored raw in DB/audit, no raw token in URL request target; a mail system, client or browser extension may see code. Safe deployment remains NO-GO. No arbitrary duration, identity-specific email ACL, independent revocation service, external confirmation or native client validation.

## NTF-03 / NTF-05 — graphical reviewed policy extensions (PARTIAL)

Global escalation form with three ordered levels, offsets and approved recipient multiselect. Disabling requires zero offset and no recipients; no holes; existing canonical parser enforces increasing offsets, original budget and tracked recipient requirement for extra levels. No new delivery engine. Existing scope overrides remain unchanged. Existing graphical rotation editor now supports selection of an exact existing scoped override, with inherit / Off / On and ordered roster positions; no creation/rebinding of scope identities or edits to unrelated fields. Removing sole rotation field by inherit removes empty override. Both editors require explicit OS delegation and existing canonical review/save; stale revision refused, same allow-list, existing CSRF, session-bound token, save and audit. No messages sent by edit. Individual-person roster catalog, swaps as separately governed operations, weekly/holiday graphical editor and graphical scoped escalation remain open; no claim all roster management complete.

## NTF-09 — actual incomplete observations and future legacy route-intent history (PARTIAL)

Admin can annotate currently incomplete terminal-marked UNKNOWN claims separately from completed UNKNOWN receipts. Such claim may still be in flight; observation does not prove crash, completion, acceptance, rejection, safe retry or mailbox delivery. Bounded external reference only; one immutable audit observation per attempt/recipient/completion class; original receipts untouched. Incomplete note remains visible even if a genuine later completion arrives. Legacy alert SMTP attempts on SQLite now record pre-send intent with exact passed settings snapshot (recipient and transport digests, policy/effective digests and revision), clearly distinguished from durable tracked admission. No historic inference, no legacy route freezing or migration to tracked mode; no change to legacy retry semantics. Audit failure before send prevents send on that attempt and follows existing failure/retry path. Independent verified reconciliation, full historical authority, legacy delivery uncertainty, retention and production SMTP/HA remain open.

## Existing scope / evidence

ADP-21 code preserved; AWS broader services/metrics and credential renewal, M365 other services, Azure additional metrics and old Resource Health Vault/budget migration, shared-identity/fairness/distributed quotas remain OPEN. All preceding PARITY-04 DNS/NTP/SQL/VMware/Hyper-V, catalog, SLA, remote Recovery/independent time and reports gaps retained. Native gates do not blanket-block feasible original development. New SQLite tables `notification_https_deliveries`, `notification_https_attempts`, `notification_email_actions` copied by existing offline history rebuild (fixture verified). Parent historical manifests, prior evidence and exact original capability definitions preserved. Exact-source and independent clean-extraction evidence in detached Verification/Evidence/Artifact Gate, not an advance of any release gate. Prior inherited `test_source_label_alone_and_old_replay_not_credited` message mismatch retained; no fix or suppression. No real provider/account/credentials, external send, Git, installation, deployment or native qualification. Three available prior Current-Delivery archives kept separate; 19 older registered volumes unavailable, two damaged historical originals and earlier ~540 MB missing handover not reconstructed.

---

# Original ADP-21 (PARITY-10) — bounded cloud read monitoring, Vault and request admission (2026-12-11 Taipei)

Development-only continuation from sole exact 836-file parent
`NetConfig_PARITY-05_2026-12-11_Rotation-Escalation-Route-Observations_PARTIAL_NO-GO.zip`,
SHA-256 `3431d335aa9706b97968c06e2e86e9b2b1193f8c329a1e77c8eef4bdf302d5dd`.
All 160 original requirements, 15 groups, 11 stages and their original acceptance
and assignments remain byte-identical in PRODUCT_CAPABILITIES.json. R8 FROZEN;
PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (original PARITY-10).
IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false;
full_regression_green=false; installation_approved=false; release_eligible=false.
Native 0/16 NOT_RUN; full regression NOT_RUN; installer NOT_BUILT. No new product
version, roadmap stage, acceptance gate, schema revision or mandatory dependency.
An additive cloud_read_budget table uses the existing SQLite schema bootstrap.

## ADP-21 — actual read-only cloud provider implementations (PARTIAL)

Optional central System Device monitoring profile `cloud-read=ALIAS@PROVIDER@RESOURCE@REVISION`.
Exact OS-admin JSON binding in NETCONFIG_CLOUD_READ_BINDINGS maps ALIAS to the
full profile without cloud-read=. One new profile per device, at most 64 bindings,
fixed provider host, no arbitrary endpoint, remote Site or PostgreSQL runtime.
Examples (synthetic, not live credentials):

- AWS: `A1@aws@us-east-1/123456789012/i-0123456789abcdef0@R1`, host
  `ec2.us-east-1.amazonaws.com`. Externally supplied temporary session credentials;
  optional botocore signing primitives, no implicit SDK credential discovery.
  Regional STS GetCallerIdentity must match the configured account before the
  signed EC2 DescribeInstanceStatus GET for the exact instance. Reject pagination,
  mismatched identity or inconclusive states. Missing optional signer is Unknown.
  Use a dedicated least-privilege principal; DescribeInstanceStatus may require
  Resource `*`; application instance pinning is not IAM resource isolation.
- Microsoft 365: `M1@m365@<tenant UUID>@R1`, host `graph.microsoft.com`.
  Tenant-specific OAuth client credentials token request and fixed v1.0
  serviceAnnouncement/healthOverviews/OSDPPlatform GET; Graph ServiceHealth.Read.All
  application permission with administrator consent. Service health is a provider
  observation, not an independent tenant availability measurement.
- Azure: `AZ1@azure@/subscriptions/<UUID>/resourceGroups/lab/providers/Microsoft.Compute/virtualMachines/vm@R1`,
  host `management.azure.com`. Tenant-specific OAuth client credentials, VM-scoped
  Microsoft.Insights/metrics/read; fixed Metrics List 2023-10-01 request,
  Percentage CPU Average, PT1M, bounded 10-minute window. Exact metric/resource/unit,
  one timeseries, finite 0..100, provider timestamp max age 600s/future 5s.
  Repeated/older observations do not establish new fresh evidence; exact replay
  remains idempotent. CPU is not guessed from latency or Resource Health.

Official API contracts consulted:
https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_DescribeInstanceStatus.html
https://learn.microsoft.com/en-us/graph/api/servicehealth-get?view=graph-rest-1.0
https://learn.microsoft.com/en-us/rest/api/monitor/metrics/list?view=rest-monitor-2023-10-01
https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-client-creds-grant-flow

## Existing Vault and scheduler integration

Admin-only dedicated encrypted Vault entry `cloud-monitor-ALIAS`, `cloud_profile`
and `cloud_credential` JSON. AWS fields access_key, secret_key, session_token;
M365 fields client_id, client_secret; Azure additionally tenant. Do not place real
secrets in documentation, inventory, job payload or command history. Existing
Vault authorization/lock/revision and restore epoch, exact binding and current
incarnation verified; rotation, deletion, lock or inventory change invalidates
stale admission/result. Dedicated entries cannot be read through generic device
credential getters or selected as SSH/SNMP credentials. Approvers cannot provision
or delete them. One admitted child receives the exact credential via isolated
worker environment projection; unrelated workers have it removed. No credential
in result, DB job payload, UI or audit. Same-UID host process isolation and recall
of already admitted requests are not guaranteed. OAuth obtains a new token per
check, no cache; AWS credential renewal and app secret rotation are external.

Persistent SQLite provider-wide reservation shared by manual and scheduled jobs,
across aliases/tenants/accounts in that controller. Transactionally rechecks
current binding, holds and Vault proof before reserving; no refund on failure.
15-second admission spacing, at most four admissions per provider per advancing
60-second half-open window; maximum two HTTP requests per admission (up to eight
reserved requests per provider per window). This is an admission bound, not an
independent clock or actual on-wire interval guarantee. Azure and M365 share an
identity service but have separate provider budgets. Scheduled cadence >=60s;
worker deadline <=15s, 3s socket timeout, 256KiB per response, no redirects,
pagination or retry. Exhaustion makes no provider request and is visible as Unknown.
Existing typed Channel, history/threshold/alert, Stop-check, Notification-only,
identity and pause lifecycle reused. Cloud provider observations excluded from
independent SLA availability and device availability aggregation. AWS/M365 use
local observation acquisition time; only Azure CPU has provider metric timestamp.

## Remaining original scope and evidence boundary

ADP-21 remains PARTIAL: broader AWS services/metrics, other M365 services,
Azure metrics beyond CPU and old Azure Resource Health credential/budget path,
provider refresh, exact IAM/RBAC and tenant/native response qualification,
Retry-After/fairness/shared identity and distributed quotas, remote Site,
independent time and credential custody qualification remain open. Legacy Azure
Resource Health path retained unchanged; new budget does not cover it. No live
cloud requests, real credentials, native qualification, installation, deployment,
Git operations or external notification. Controlled provider responses exercise
real request construction/signing and parsing; not proof of real provider access.
All previous NTF-03/05/08/09/11 and PARITY-04 residuals remain unchanged, including
remote Recovery/independent time. Do not treat unrelated native gates or adapters
as blanket implementation blockers. Prior inherited Site refusal test remains
unchanged; exact final selected results are detached in Verification/Evidence.
Historical 19 unavailable volumes, two damaged originals and missing ~540 MB
handover remain unresolved. Earlier governance history below is retained exactly;
its historical statements do not override this current status. See detached
Verification, Candidate Manifest, Artifact Gate and checksums for current evidence.

---

# Original PARITY-05 — graphical roster, bounded escalation and historical submission observations (2026-12-11 Taipei)

Development-only continuation from sole exact 833-file parent
`NetConfig_PARITY-05_2026-12-11_Reviewed-Policy-Recipient-Authority_PARTIAL_NO-GO.zip`,
SHA-256 `b862b2a631f319a27ff6e7e2d4b8f66c08b669ac0fca9dabead09f3a712ae8ca`.
All 160 original requirements, 15 groups and 11 stages retain their exact
PRODUCT_CAPABILITIES.json definitions and original acceptance/assignments.
R8 FROZEN; PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (PARITY-10).
IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; `scope_complete=false`,
`full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.
Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT.
No product version, new stage, acceptance gate, schema revision, table,
mandatory dependency, Git operation, deployment or external delivery.

## NTF-05 — calendar rotation and graphical ordered roster (PARTIAL)

Optional `rotation` in the existing notification policy: null/absent is Off;
otherwise `{ "anchor":"2026-12-01", "days":7, "roster":["approved1@example.test","approved2@example.test"] }`.
Exactly 2–8 distinct existing SMTP allow-listed recipients, 1–28 local calendar days
per member, repeating in explicit order. Timezone is the effective policy zone.
Explicit escalation and holiday routes retain precedence. From anchor onward,
rotation overrides weekly shifts for opening, recovery and reminder; before anchor,
existing weekly shifts and fallback apply. No change to prior delay, evidence,
recipient claim or identity inheritance mechanisms. Scope overrides may replace
rotation or set null using existing binding/validation. Global graphical editor
under Alerts > Notification policy provides Off/On, anchor, cadence and eight
ordered dropdown slots. Existing OS delegation, admin authorization, CSRF,
review token, atomic save and audit are reused; stale editor revision refused.
No send on review or save. Global roster editor does not create new email identities.
Individual person catalog, swaps/overrides beyond existing holiday routes, graphical
scoped roster management and native UI qualification remain open.

## NTF-03 — bounded multi-level escalation (PARTIAL)

Optional `escalation_levels` is absent/empty by default, with up to two additional
levels beyond existing level one. Each specifies `after_seconds` (offset from
successful opening; 60–604800, each at least 60 s after its predecessor) and
nonempty approved `recipients`. Requires existing first escalation and opt-in
`recipient_receipts:true`. Additional kinds ALERT_ESCALATION_2/3 reuse existing
outbox and receipt engine. One follow-up per alert/tick; at most three reminders
and three escalation rows per opening; pending work blocks duplicates. Additional
levels require successful tracked opening and preceding escalation receipts, not
legacy SENT alone. Acknowledgement, current firing evidence, maintenance and
notification holds are rechecked by the existing path. UNKNOWN/failed predecessor
blocks later levels; no bypass or automatic replay. Removed levels are suppressed
at delivery. Existing tracked-route retry checks remain unchanged. This is bounded
policy, not an arbitrary escalation workflow, independent clock or native HA proof.
Graphical multi-level policy editor and full historical queue-time freezing remain open.

## NTF-09 — historical route context and operator reconciliation observations (PARTIAL)

New tracked admissions atomically append an audit snapshot of authority revision,
raw/effective policy digests, effective field origins, kind, alert, attempt, route,
recipient-list digest and transport digest. No secret, raw provider response or
policy body copied into audit. Existing receipt rows retain actual addresses.
Prior admissions without snapshots are explicitly not reconstructed from current
policy. Admin receipt history shows up to 32 snapshots. Existing audit storage is
trusted SQLite; no independent immutable/anti-rollback proof, no historical raw OS
policy reconstruction and no route history for legacy untracked sends.

For a completed terminal UNKNOWN attempt, an authenticated administrator may append
one external observation (`REPORTED_ACCEPTED`, `REPORTED_REJECTED`, `UNRESOLVED`)
with a bounded non-secret evidence identifier. Exact delivery, recipient, attempt,
terminal parent and completed UNKNOWN are rechecked atomically; existing role/CSRF
protection applies. Duplicate observations refused. UI labels these unverified.
Actual recipient/attempt and parent SMTP states are never changed; no replay,
requeue, retarget or escalation credit. Incomplete claims may still be in flight
and are deliberately ineligible. Automated independent DSN/provider reconciliation,
crash recovery authority, corrections to observations, historical untracked route
reconstruction and production SMTP/HA remain open.

## Remaining original development and evidence boundary

ADP-21 AWS/Microsoft 365 real read-only monitoring, Azure metrics, Vault credentials,
automatic refresh and request budget remain OPEN. No Cloud Adapter changes here.
NTF-08 Webhook/Teams/Slack and NTF-11 short-lived revocable safe email actions
remain OPEN. NTF-05/03/09 residuals above remain open. All prior PARITY-04,
remote Recovery, independent time, DNS/NTP/SQL/VMware/Hyper-V, Site, SLA, catalog,
report/PDF and other original gaps are retained; no blanket implementation blocker
based on native qualification or unrelated adapters. The inherited failure node
`test_source_label_alone_and_old_replay_not_credited` remains unchanged and is not
claimed fixed. Previous 256 PASS / 1 FAIL per tree are historical evidence only.
Final selected exact-source receipts are detached, not full regression.
The supplied prior Current-Delivery volume is preserved separately; 19 earlier
registered actual ZIPs are not present in this session and could not be located
by Library search. Their original register is preserved, not a fresh verification.
Two damaged original ZIPs and missing ~540 MB handover remain unresolved.
All original historical documentation below is preserved byte-for-byte.

---

# Original PARITY-05 — Reviewed notification policy and recipient authority (2026-12-11 Taipei)

Development-only continuation; sole parent 831-file Linked-Down-Scoped-Holiday,
SHA-256 `ebe29d469307833fe72c3b87e244bcbe900c88f7e1d36fd3c8fae13ca6aeb8cf`.
Preserve all 160 original requirements, 15 groups, 11 stages and original
Adapter/roadmap assignments. PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL
(original PARITY-10, unchanged). R8 FROZEN. IMPLEMENTED_TESTING_DEFERRED;
Production NO-GO. `scope_complete=false`, `full_regression_green=false`,
`installation_approved=false`, `release_eligible=false`. Native 0/16 NOT_RUN;
full regression NOT_RUN; matching installer NOT_BUILT. No new product version,
roadmap stage, acceptance gate, mandatory dependency, Git, live operation,
installation or external send. Three additive tables via existing schema bootstrap;
no new schema revision identifier or alternate migration engine.

## NTF-04/05/09: explicitly delegated reviewed policy editing (partial)

OS administrator must provide a valid existing `NETCONFIG_NOTIFICATION_POLICY`
JSON seed and explicitly set `NETCONFIG_NOTIFICATION_POLICY_WEB=1`. With no
opt-in, the old environment-authoritative path is unchanged. Local SQLite only.
In Alerts > Notification policy (`/notification-policy`), the administrator can
edit the existing JSON definition, review the complete canonical definition,
then save. POST uses existing authenticated admin role, CSRF, no-store responses,
a single five-minute monotonic one-time session-bound review token and digest of
prior authority, exact seed, SMTP allow-list and reviewed canonical body. A stale
review, changed allow-list, altered body or seed mismatch is refused. Revision
insert and audit commit together. No send on preview or save. Recent 20 revisions
show actor, time and digest. Current exact group/device/Sensor bindings can be
copied from an existing alert preview, which also displays inherited field origins.
History bounded to 128 revisions; no automatic pruning or forced reset. The seed
hash binds stored authority; changing the seed while opted in defers deliveries;
there is no automatic adoption or rebase. Explicitly disabling the OS delegation
returns to the legacy OS policy, leaving stored revisions dormant. Restoring the
exact seed and opt-in resumes the prior revision. No independent anti-rollback
or DB tamper-proof authority; SQLite and OS admin remain trusted. No structured
roster-person CRUD, independent rotation calendar, historical rollback GUI or
cross-Site configuration authority. Existing identities that no longer match
remain inert; no automatic transfer. Scope JSON validation and effective merged
policy validation are separate. Configuration does not authorize arbitrary
recipient, destination, transport, credential or SMTP settings changes.

All supported policy fields now inherit along the existing selected central
parent-group ancestry > device > Sensor identity: fallback, Down and Recovery
delay, reminder interval/count, paired escalation interval/recipients, timezone,
weekly shifts, holidays, opt-in receipt flag. Shift and holiday arrays/maps are
whole-field overrides, not merges. Scoped escalation interval/recipients must be
provided together; combined effective policies are revalidated before routing.
Follow-up candidate scheduling and delivery-time checks use the effective scope,
including where global reminder/escalation is disabled. Scoped recipient policy
still applies only to admitted central identities; remote inherits global.
Existing reminder count (0..3), single escalation, 32 shifts, 128 holiday dates,
64 scope entries, 16384-character policy limit and SMTP allow-list retained.
Web editing is JSON review, not a finished graphical schedule/rotation editor.

## NTF-02: linked automatic Recovery delay (partial)

New optional `recovery_delay_seconds` 0..86400, default 0. Same retained,
identity-bound availability evidence and pause/continuity checks as existing
Down delay, now require linked UP observations after automatic sensor-recovery
resolution and the recovery queue boundary. A new active outage supersedes the
old delayed recovery. Manual/non-Sensor/unsupported/remote conditions retain
legacy behavior. Unknown, absent evidence or interruption defers, not consumes
SMTP attempts. Requires existing availability capture and exact retained samples.
Not a physical duration proof; no SLA arithmetic, alert creation or resolution
semantics changed. No full remote delay, independent clock or HA authority.

## NTF-09: fixed route and per-recipient SMTP submission (partial)

Optional `recipient_receipts: true` in policy (including scoped overrides),
default false. Applies to supported alert outbox kinds on local SQLite, not
reports/legacy no-policy transport. Before a tracked send, recheck current policy,
route, alert, evidence and pause inside the existing SQLite write transaction;
record fixed approved ordered recipients, digest of SMTP route/config (not
credentials), per-recipient latest state and each admitted attempt. Parent is
conservatively terminal FAILED with outcome-unknown explanation until the
receipt commits; no DB transaction spans external transport. Crash before or
after SMTP but before receipt commit leaves UNKNOWN and does not replay. This is
conservative loss-avoidance, not exactly-once SMTP or guaranteed delivery.
Accepted SMTP recipients never enter retry envelopes. Known 4xx RCPT refusal may
retry only rejected recipient(s) with exact still-approved same route and transport
identity; permanent 5xx refusal is terminal, exhaustion explicit. Unknown mixed
outcome is terminal, suppress remaining retryable recipients. Changed route or
revoked receipt mode never retargets or falls back to legacy for tracked attempts.
Use existing retry/backoff settings, with bounded 32 maximum attempts for this
new path and at most 32 recipients. Cannot adopt a prior legacy attempt.
Per-attempt receipts keep admitted timestamp, completion receipt time, SMTP code
and state; no arbitrary remote response bodies stored. Web admin receipt lookup
by delivery ID shows current recipient states and up to 64 recent attempts; all
stored attempts retained. SMTP ACCEPTED is submission-server acceptance, not
mailbox delivery or read receipt. Legacy batch sender remains compatible when
not opted in; partial batch handling retained. No external SMTP used in tests.
No cancellation guarantee after admission, no cross-process/HA lease proof,
no downgrade safety for a pending tracked retry on an older binary, no automatic
reconciliation of unknown submissions, no independent delivery-status-notification
bounce correlation or webhook/email action links. Parent SENT requires all
recipients accepted, so partial openings do not generate new follow-up cycles.
Three additive tables: notification_policy_revisions, notification_recipient_receipts,
notification_recipient_attempts. Existing offline history rebuild copies these
non-history tables unchanged (actual local fixture test). No new runtime
PostgreSQL support; no production deployment; installer NOT_BUILT.

## Remaining original functionality

This continuation does NOT change any Cloud Adapter. ADP-21 AWS/Microsoft 365,
Azure actual metrics, Vault and request budgets remain OPEN. All earlier DNS,
NTP, SQL, VMware, Hyper-V, Azure and PARITY-04 gaps, full independent duration and
Recovery authority, remote Site delay/receipt integration, independent service
catalog, SLA authority, PDF Unicode/remaining reports remain open as before.
NTF-03 multi-level escalation, NTF-05 full rotation/roster management, NTF-08
Webhook/Teams/Slack, NTF-09 full historical routing/reconciliation/production
SMTP/HA, NTF-11 secure email links and other original notification requirements
remain partial/open. Do not count all Adapter implementation or native testing
as a universal blocker to feasible original PARITY-05 development.
One inherited FAIL, test_source_label_alone_and_old_replay_not_credited, was
reproduced on this exact parent; remote action rejected but expected `central`
message does not match actual identity refusal. Retain source and test unchanged.
Two damaged original historical ZIPs and earlier missing ~540 MB handover remain
unresolved; preserve all 19 actual historical deliveries separately; no recursive
historical qualification or reconstruction claim.

Source implementation and selected preseal tests are not production qualification.
See detached Verification.md, Evidence ZIP, Candidate Manifest and Artifact Gate
for final exact-source and clean-extraction results. Historical documentation
below is preserved byte-for-byte and is not a current status override.

---

# Original PARITY-05 — linked Down delay, scoped fallback and holiday routing (2026-12-11 Taipei)

Development-only continuation. Sole parent: 830-file Azure-Health-Notification-Policy,
SHA-256 `477af883f9a555756746b6cfc2248b696f7fc55fb30b3dc9eecab0fa3358ed55`.
All 160 original requirements / 15 groups / 11 stages and original Adapter
assignments retained byte-identically in PRODUCT_CAPABILITIES.json.
PARITY-04 PARTIAL; PARITY-05 PARTIAL; ADP-21 PARTIAL (original PARITY-10).
R8 FROZEN; IMPLEMENTED_TESTING_DEFERRED; Production NO-GO.
scope_complete=false; full_regression_green=false; installation_approved=false;
release_eligible=false. Native 0/16 NOT_RUN; full regression NOT_RUN; installer
NOT_BUILT. No new product version, phase, acceptance gate, schema migration,
mandatory dependency, Git operation, external send or deployment.

## NTF-02 — independently observed Down delay (partial)

Optional `down_delay_seconds` (integer 0..86400, default 0) in the existing
OS-admin `NETCONFIG_NOTIFICATION_POLICY` JSON. Delay applies only to opening
deliveries of supported central canonical availability Sensors (including
Ping and typed Service/adapter Sensors); non-Sensor, unsupported and remote
Site conditions retain the prior delivery semantics. An Up Sensor firing a
different threshold is not treated as Down. No change to alert creation,
original event or SLA arithmetic.

The due outbox rechecks a current authoritative sample, retained sample anchor
(`evaluation.sla_sample_id`), exact central source and device binding, and a
contiguous sequence of agreeing DOWN availability evidence linked by predecessor,
identity, binding and maximum gap. Require at least two distinct observations
spanning the configured duration, no wall-clock extrapolation. The chain cannot
precede the alert first observation or that opening's queue creation. Ambiguous
timestamps, gaps, missing/invalid sample or anchor, changed configuration,
Unknown and maintenance overlap cannot establish the interval. Existing
maintenance/dependency/operational suppression and recovery gates apply.
Read at most 512 interval rows plus up to two adjacent predecessor rows.
Missing retained evidence (including availability capture disabled) defers for
60 seconds without SMTP attempts; a bounded defer is visible in outbox state.
A closed or superseded delayed opening is suppressed, not sent as a new opening.
Existing recovery notification behavior is unchanged: a recovery notification
can be sent even if an opening was never sent. Acknowledgement does not itself
cancel an otherwise current initial opening; existing follow-up rules remain.

This uses independent retained bounded observation evidence, NOT physical
continuity, independent clocks, or a new authority. Delay does not extend
existing sample freshness or count age since alert creation alone. Optional
availability evidence must be enabled and retained for delayed targets. The
operator must choose a duration and sampling cadence that can actually produce
the required chain within the bound. No guarantee of delivery if the evidence
never becomes sufficient. Disabling/removing the optional policy restores
existing routing semantics, including pending work; no frozen policy revision
or atomic compare-and-send across external SMTP. Remote/legacy and separate
recovery delay are OPEN.

## NTF-04 — bounded scoped policy fallback (partial)

Optional `scope_overrides`: array, max 64 entries, each
`{"scope":"group|device|sensor","target":"exact name or canonical Sensor ID","binding":"64 lowercase hex characters","fallback":["approved@example.test"],"down_delay_seconds":60}`.
At least one of the last two fields required; omission inherits independently.
Recipients remain constrained to existing approved SMTP recipients. Empty
fallback is valid and means no fallback recipients. No arbitrary destination.
Binding is SHA-256 of canonical JSON array using separators comma/colon and
ensure_ascii=True:
- group: ["group", group_name, groups.created]
- device: ["device", device_name, devices.host, devices.created]
- sensor: ["sensor", canonical_sensor_id, device_binding_digest, channel_sensor_revision]

Use the existing explicitly selected device policy parent and its group
ancestors (max 8), not overlapping ordinary group membership; applies group
ancestor → nearest group → device → Sensor per field. Group ancestry is used
only with existing policy_inheritance enabled. Central-only; Site remains on
global notification policy. Stale incarnation bindings do not apply; fallback
to remaining valid ancestors/global values. No creation identity means no
scope binding. Invalid membership/cycle defers that delivery. Scope overrides
only fallback recipient list and opening Down delay, not weekly shifts, holiday
routes, escalation recipient list, timing budgets or arbitrary transports.
Audit route attempt now includes effective fallback origin and recipient digest.
Policy remains OS-admin configured; changes are re-evaluated at delivery/retry,
not persisted with historical per-recipient identity. Full scoped schedules,
escalation policy, individual recipient attempts, immutable historical policy,
and reviewed Web edits remain OPEN.

## NTF-05 — date-specific holiday on-call overrides (partial)

Optional `holidays`: object mapping up to 128 ISO YYYY-MM-DD dates to lists of
approved SMTP recipients (0..32). Uses configured IANA zone and local date;
an explicit date overrides weekly shift and fallback for open/resolved/reminder.
Empty list means visibly deferred for holiday, no SMTP attempts. Explicit
existing escalation route remains independent and takes precedence; holidays
do not cancel escalation. Existing weekly shifts and fallback behavior unchanged
when no override matches. No automatic holiday service, rotations, overnight
shift beyond existing split-at-midnight convention, or recurring holiday rules.

## NTF-09 / Web preview (partial)

Admin/settings-only GET `/notification-policy?id=<existing alert ID>` with
link under Alerts. Displays policy counts, effective delay and source,
current evidence verdict using latest opening boundary, fallback origin and
opening route/approved recipients. Read-only, no-store, no raw environment
dump, no policy edit, no send, no probes. Preview is not delivery approval or
complete queue/maintenance verdict. Other roles denied. OS policy stays the
only configuration authority. Full Web editor, recipient-specific receipts,
notification delivery identity, all remaining NTF requirements are OPEN.

## Remaining scope and evidence boundary

No Cloud Adapter product change in this continuation. ADP-21 AWS, Microsoft 365,
Azure actual performance metrics, Vault/token refresh and provider/tenant
request budgets remain OPEN. All DNS/NTP/SQL/VMware/Hyper-V, remaining Adapter,
historical SLA, independent time/Recovery, SNMP fine-grain, catalog, composite
event and reporting gaps remain as documented in preserved history. No native
qualification used as a prerequisite to this notification implementation.
The original inherited test `test_source_label_alone_and_old_replay_not_credited`
is retained unmodified; prior failure remains disclosed. Actual final selected
test counts and exits are supplied in detached Verification/Evidence; this
source checkpoint is not evidence that a full regression or release gate ran.
Two damaged original historical ZIPs and missing earlier ~540 MB archive remain
unresolved. Existing actual history volumes preserved separately; no recursive
requalification or substituted original bytes.

---

# ADP-21 Azure Resource Health and original PARITY-05 notification policy — 2026-12-11 (Taipei)

Development only. Sole exact parent: 826-file HyperV-ReadOnly-Snapshot,
SHA-256 `60ee13ea2c7f1d318b7fdb797239ea0b098f80a0a0da9fd13cbe473e223fb9c1`.
Original 160 requirements / 15 groups / 11 stages and acceptance preserved
byte-for-byte in PRODUCT_CAPABILITIES.json. ADP-21 retains original PARITY-10
assignment; owner-directed early work does not move it. PARITY-04 PARTIAL.
Original PARITY-05 is now PARTIAL (actual NTF-03/05/09 implementation).
Do not gate independent notification functionality on all adapters or native
qualification. R8 FROZEN. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.
scope_complete=false; full_regression_green=false; installation_approved=false;
release_eligible=false. Native 0/16 NOT_RUN, full regression NOT_RUN,
matching installer NOT_BUILT. No product version, new stage, new acceptance
gate, schema migration, mandatory dependency, Git or deployment.

## ADP-21 — real Azure public-cloud API, bounded partial implementation

New `cloud.azure_resource_health` Sensor consumes the Azure Resource Health
Get By Resource API, pinned version 2025-05-01:
https://learn.microsoft.com/en-us/rest/api/resourcehealth/availability-statuses/get-by-resource?view=rest-resourcehealth-2025-05-01
Only a named VM's fully qualified ARM resource identifier is allowed; fixed
`management.azure.com` HTTPS GET to the current availability status, not
a generic HTTPS reachability test or a file snapshot. No resource discovery,
arbitrary URL, OAuth login, management/mutation API, redirect or pagination.
TLS hostname/trust validation enabled; no unverified fallback. One request
per worker, 256 KiB response cap, 3 s socket timeout and existing isolated
worker deadline; at most one resource per System Device, 64 explicit
operator bindings, scheduled per-device cadence at least 60 s, existing
global scheduler worker bound. Manual calls use the existing bounded job
authority, not a durable per-minute/provider quota; no global tenant rate
limit, Retry-After controller or distributed request budget.

Configuration (synthetic example only; default off):
- Device type System, host exactly `management.azure.com`, monitor_ports
  `azure-health=AZ1@/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/lab-rg/providers/Microsoft.Compute/virtualMachines/lab-vm@R1`.
- OS-admin `NETCONFIG_AZURE_HEALTH_BINDINGS` JSON maps AZ1 to that exact
  profile (without `azure-health=`); distinct alias, exact resource path,
  and reviewed revision. `NETCONFIG_AZURE_HEALTH_TOKEN_AZ1` is an
  externally provisioned short-lived ARM access token, never part of
  inventory/job/results/UI. Do not place secrets in a command history or
  source file. Only the corresponding admitted monitor Worker retains
  that token; unrelated monitor Workers have all new Azure token variables
  removed. This does not constitute full Controller UID/subprocess secret
  isolation. Scope a dedicated read-only principal to the selected VM and
  Resource Health current/read; no real principal or token is provisioned.
  Credential Vault integration, token refresh, actual role/TLS qualification
  and subscription-level quotas remain OPEN. OS-managed token is an explicit
  bounded development path, not a waiver of original vault requirement.

Validate response resource ID (case-insensitive ARM match), finite latency,
exact state and timezone-aware provider reportedTime. Available=>Up,
Unavailable/Degraded=>Down, other states/invalid/unauthorized/429/stale
=>Unknown. 600 s provider report age, at most 5 s future tolerance.
Expose API latency, provider health state and report age; do not call them
CPU, memory, guest OS or application performance metrics. A provider report
is not physical availability; repeated API observations describe provider
view, not independent device proof. Freshness is bounded by remaining
provider-age budget; near-expiry observations cannot gain SLA interval
credit. Current provider state can remain Unknown until a fresh report.
Exact inventory/revision/central ownership, current binding, existing
Stop-check and Notification-only, typed Channel, history, alert, and
paired observation lifecycle reused. Both API observation and provider
report must clear any completed applicable hold boundary before a valid
recovery; stale response refused before raw/derived projection. Stop
actually prevents this Controller GET; it does not stop Azure platform
monitoring. No new independent continuous time or HA guarantee.
One Resource Health API implementation does not satisfy all ADP-21.
AWS, Microsoft 365, Azure performance metrics, other resource types,
resource incarnation pin beyond reviewed ARM path/revision, Vault,
automatic refresh, remote Site, provider-wide budgets, native IPv6/TLS
and true Azure identity/permissions/native responses remain OPEN.

## PARITY-05 — actual bounded NTF-03/05/09 implementation

New `notification_policy.py`, optional OS-admin
`NETCONFIG_NOTIFICATION_POLICY` JSON; absent preserves previous behavior.
Existing SMTP destinations form the only approved recipient set. No new
arbitrary recipient, no second engine, no new transport. Example (all
addresses synthetic; must already be configured in smtp_to):

```json
{
  "repeat_seconds": 300,
  "max_repeats": 2,
  "escalation_seconds": 900,
  "timezone": "Asia/Taipei",
  "shifts": [
    {"days":[1,2,3,4,5],"start":"09:00","end":"18:00","recipients":["oncall@example.test"]}
  ],
  "fallback": ["backup@example.test"],
  "escalation_recipients": ["lead@example.test"]
}
```

Weekdays ISO 1=Monday, 7=Sunday, intervals half-open, `24:00` end allowed;
overnight split explicitly, no overlap; IANA zone, up to 32 shifts.
Fallback may be empty: visibly defer and no SMTP attempt consumed. Invalid
policy or non-SQLite authority defers alert delivery; no silent default
recipient. Repeat 60..86400 s, maximum 0..3, escalation 0 (off) or
60..604800 s, one escalation per successful opening delivery. Escalation
route must be explicitly approved; no new recipients. Routing resolved at
actual attempt time, not a pinned historical roster, so retry may select
different approved shift; audit records route/state and selected recipient
digest, not raw address. Reports remain on prior delivery route. No holiday
calendar, group/device/Sensor inheritance, web policy editor/preview,
recipient directory, multiple escalation levels, per-recipient receipts
or exact retry route binding yet.

Existing operational alert remains the sole event authority. Only after
latest opening delivery SENT and exact known current firing Sensor is
still OPEN/unacknowledged, with maintenance/dependency/recovery and
Notification-only checks, queue bounded reminder or escalation into the
existing outbox. At most 32 candidate alerts per tick with process-local
rotating cursor; one follow-up per candidate/tick, no replay of missed
intervals, terminal attempts count against budget, no duplicate queued
follow-up. Follow-up rechecks latest opening, current alert/sensor and
current policy before SMTP; ack/resolution, invalid/removed policy,
stale evidence and changed interval cannot authorize old follow-up.
Notification-only/maintenance use existing deferral with no consumed
attempt. Same existing leader and SQLite transaction; no cross-process
SMTP exactly-once/atomic ack-with-send guarantee. Existing delivery
authority races remain, including already in-flight SMTP send; no new
claim. Reminder/escalation elapsed is time since SENT/last attempt, not
independently proven continuous Down. NTF-02 delayed Down with independent
duration threshold remains OPEN; do not convert elapsed alert age into
proof. Other NTF-01/04/05 holiday/06/07/08/09/10/11 remaining original
requirements retained.

Existing SMTP transport now distinguishes partial recipient acceptance
from all-recipient success. Operational outbox records FAILED with an
explicit partial-acceptance diagnostic and does not automatically replay
the whole recipient set. This is not confirmation of downstream mailbox
delivery; SMTP ambiguity and all-refused/retry behavior retain existing
limitations, no per-recipient retry authority. No real external SMTP,
Azure, AWS, Microsoft 365, Windows, Git or deployment action.

## Evidence and remaining scope

Development combined new tests 33 PASS (21 Azure and 12 notification).
Exact packaged work and independent clean-extract results, including
the retained inherited failure, are in detached test receipts. Do not
transfer historical PASS to this candidate. Preserve existing
`test_source_label_alone_and_old_replay_not_credited` inherited failure
and original security refusal (expected `central` message differs).
All DNS, NTP, SQL, VMware and Hyper-V residuals remain; Hyper-V native
collector permission/timeout, secure automatic transport, producer stop,
Cluster/Quorum remain OPEN. Full cross-process/remote independent duration
and Recovery, granular SNMP, legacy aliases, complete historical SLA,
independent cross-Site catalog, complete composite events, Unicode PDF
and remaining reports retained. AWS/M365 and other original adapters
remain original scope, not new stages. Two damaged original historical
ZIPs and missing early ~540 MB historical archive remain explicitly
unrecovered; prior actual split artifacts are preserved separately.
Complete prior Roadmap, Status, Development and AI Handoff follow unchanged
as historical records, including old NOT_STARTED statements that are
superseded only by this current PARITY-05 implementation.


---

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

# 2026-12-10 — original PARITY-04: typed Notification-only and paired Site controller-view time (PARTIAL)

Sole parent: 813-file Central-SNMP-Stop-Authority SHA-256 `6abd9bbf11802305f34fcf8fcc874f9a95e8f565f63eaa8b2692c2f2fd5643be`. No new product version, roadmap phase, acceptance requirement, migration, R8 admission change or production authorization.

Actual implementation: extend existing Notification-only exact Sensor snapshots to typed central Interface status and vendor/host SNMP, and current paired Site Ping/Service and typed Interface status/vendor/host SNMP. Site scope joins existing assignments; review/confirm compares exact members and bound identities; new v2 binding includes inventory recovery identity, pairing generation/instance, roster managed ID/member-since, materialized Sensor UUID, source, context and policy revision. Existing central Ping/Service bindings and Stop-check review semantics remain intact. Changes in those v2 bindings invalidate affected holds, not historical rows. Existing local SQLite path only for newly covered scope; no scalar alias expansion, non-Sensor alerts or automatic future members. Existing queue defer/retry authority used; no change to SMTP transport, acquisitions, SLA, alert lifecycle, or Site dispatch. New Site and typed Sensor links use existing admin/CSRF guard. No SMTP in-flight recall or durable delivery/hold transaction guarantee.

Existing independent policy observer adds advisory `SITE_DRAIN_VIEW` and `SITE_RECOVERY_WAIT`, validated from current pairing, membership, source-bound materialized Sensor identity and current gate with bounded lease. Controller observation of the same current drain receipt, not a second remote observation; receipt challenge rotation, missing gate, expired heartbeat, context/identity change, observed interruption, process restart or clock discontinuity must not be stitched into an inferred duration. Existing 10s cadence, 20s paired gap, 1s wall/monotonic tolerance; independent 64-Sensor candidate budget, refuse branch on excess. Site-only monitor poller can observe when Site collectors and availability reports are enabled under existing leadership; no new probe is created. `site_observed` is a validated daily advisory reader; no report or denominator change and no remote physical stop or continuous execution attestation. Older readers that reject added reasons have not been downgrade qualified.

Functional gaps remain: scalar aliases, other original unimplemented adapters (DNS/NTP/SQL/virtualization/cloud etc.), granular SNMP acquisition and full cross-process/HA/remote continuous time authority, complete Recovery and historical SLA authority, standalone cross-Site catalog, composite event authority, PDF Unicode and other original report scopes. PARITY-05 NOT_STARTED: functional dependencies not completed, not blocked solely by native qualification. No expansion of original 160 requirements / 15 groups / 11 stages. No waiver. R8 remains FROZEN. Production NO-GO, IMPLEMENTED_TESTING_DEFERRED, PARITY-04 PARTIAL, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false; native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. Missing early ~540 MB historical archive remains missing. No live device, network probing, SMTP, Git, deployment or native PostgreSQL operation in this change.

Testing: focused local SQLite fixtures and simulated mail transport. Final exact-tree and independent extraction receipts are external to avoid a self-referential package hash; historical PASS not transferred. See current candidate Verification.md and Evidence ZIP. No formal or full regression claims.

## Preserved parent document (verbatim)

# 2026-12-10 — original PARITY-04: central shared SNMP poll Stop-check and advisory recovery time (PARTIAL)

Sole exact parent: 812-file Adapter-Recovery-Authority SHA-256 `3cb6d04e2dc1110598b9f0521c249bca759d8d23bbbfab3fdea4b5e61d715360`. Owner-authorized source development, not a new product version, stage, acceptance gate, schema migration or R8 admission change.

Actual functional delta: central System/Interface/Vendor SNMP monitoring shares the existing `Manager.snmp_poll` acquisition entry, including its derived topology collection. Add this indivisible bundle to the reviewed Device and Group Stop-check job snapshot, including SNMP-only targets without materialized Ping/Service Sensors. The existing local SQLite shared claim lock guards manual and scheduled bundle admission, releases in `finally`, and prevents hold activation before a tracked overlapping check drains. Group snapshots keep their existing binding and membership semantics. No new network probes, credentials, remote authority or hidden bypass. Individual SNMP Sensor controls do not silently expand to a shared acquisition. Admission skip is neither successful reachability nor a poll failure in round metrics. Existing central Vendor/Interface current readers display Paused under a hold and Unknown pending strictly post-boundary samples; the central system-state helper withholds current evidence. Raw history and alert state are not deleted. Existing remote pairing and dispatch implementation unchanged.

Existing independent local policy observer now records `SNMP_STOP_OBSERVED` and `SNMP_RECOVERY_WAIT` for materialized central SNMP/Interface Sensor identities with exact local source binding. Observe the actual gate and same-process claim state under its lock; reuse the existing 10s write period, 20s maximum paired gap, 1s wall/monotonic tolerance, and interruption invalidation. Independent SNMP branch capped at 64 candidate Sensors; excess refuses that branch without displacing existing observations. Resolved old holds are filtered. Both reasons are advisory, not SLA denominator credits; `snmp_observed` returns validated retained daily seconds, no missing-day reconstruction. Existing monitor poller may observe when SNMP polling and availability reports are enabled, even with Ping/Service off; no new network worker is created solely for observation. Recovery wait measures the need for a newer observation, not proof of healthy recovery or start of acquisition. Existing SLA, history retention, reports, Service Catalog, contract/incident code and original acceptance remain unchanged.

Limitations and remaining implementation: process-local SQLite authority, not cross-process/HA/remote physical quiescence or guaranteed continuous proof between ticks; missed ticks/restarts/clock gaps do not establish intervals. Requires enabled central device and exact applicable binding; individual SNMP Sensor stop, non-monitoring diagnostics/collection, disabled device manual diagnostics and other acquisition paths are not covered by this bundle promise. Central topology read views retain their existing semantics except system-state helper; no complete topology continuity fence. Notification-only all-Adapter coverage and missing original Adapter implementations remain open (including DNS/NTP, SQL, virtualization/cloud and others as registered), along with full Recovery/continuous authority, historical SLA beyond contracts, independent cross-Site service Catalog, composite event authority, Unicode PDF and remaining reports. New advisory reasons extend existing evidence values; older-reader downgrade, performance, native SNMP, PostgreSQL, HA and remote physical drain NOT_RUN. No actual device, deployment, Git, SMTP or installer actions. PARITY-04 PARTIAL; PARITY-05 NOT_STARTED because necessary functional dependencies remain incomplete, not solely native qualification. Preserve all original 160 capabilities / 15 groups / 11 stages and acceptance, all prior gaps including missing early ~540 MB archive, R8 freeze. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Actual exact-candidate test counts and archive integrity are detached evidence, not prior PASS transferred.

---

# 2026-12-10 — original PARITY-04: adapter current-state and Stop-check recovery evidence (PARTIAL)

Exact sole parent: 811-file Independent-Service-Management SHA-256 `86114d76aa0df926cfcf6ca78349380919d1e6756ece1a111faaae416b3d875c`. No product version, new roadmap stage, acceptance gate, schema migration or R8 admission change.

Actual functional changes: existing paired Site Stop-check current-state gate is shared by Ping, Service (port/HTTP/TLS), vendor SNMP and Interface readers. An active hold without current authenticated drain confirmation is Unknown, a fresh matching drain receipt is Paused (tracked work only, not physical stop proof), and after resume/expiry a strictly newer observation is needed before the existing adapter source/freshness gate can report health. Pairing replacement does not inherit a hold. System SNMP current-state and topology/current-interface-zero readers conservatively withhold current evidence, without deleting canonical/history data. Existing dispatch, drain, receipt, pairing and R8 guards are reused, not rebuilt. Source timestamps after a hold do not attest acquisition start or prove an old remote lease stopped. Central Stop-check uses the existing device/scoped authority to identify the latest applicable completed hold and reject an equal/pre-boundary observation. Existing local scheduler evidence capture now independently records STOP_RECOVERY_WAIT for materialized supported central Sensors awaiting a newer sample. This is advisory, not SLA exclusion. Intermediate throttled scheduler observations invalidate an observed interruption instead of bridging it with a later matching observation. Existing exclusions, raw SLA, reports, business services, and contracts are unchanged. New advisory reason is additive in existing evidence format; older readers may refuse that evidence, downgrade not tested.

Limits: local SQLite only for new stop authority; current adapters require existing materialized evidence and current pairing. No new central SNMP/Interface/vendor acquisition admission or independent all-adapter pause control, Notification-only expansion, cross-process/HA/remote continuous proof, remote recovery wait history, actual native process drain, or proof of all intervening conditions between ticks. Same existing advisory 10s write cadence, 20s gap/1s clock drift and observation budget; intermediate checks can add local read/transaction overhead, performance qualification NOT_RUN. Current topology filtering is not deletion and not a new topology acquisition or lifecycle authority. No changed historical SLA denominator or invented missing evidence. Actual selected tests and exact artifact hashes are detached; prior PASS is historical only.

Remaining implementation: full independent continuous duration and Recovery authority, all original Adapter pause/resume including central non-Ping/Service admission and notification policy coverage, historical SLA authority beyond contracts, independent cross-Site service Catalog, full composite event authority, Unicode PDF and remaining original reports. PARITY-05 NOT_STARTED because actual functional dependencies remain incomplete, not solely because native qualification is deferred. Preserve all 160 original capabilities / 15 groups / 11 stages, original acceptance, previous missing early ~540 MB history archive, and R8 freeze. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual devices, deployment, Git, native PostgreSQL, SMTP or installer operation.

---

# 2026-12-10 — original PARITY-04: independent single-service management (PARTIAL)

Exact sole parent: 810-file Cross-Revision-Outage-Evidence SHA-256 `e65178cce8e07049973af2cac00c702cbc75362882db2c8e78e8b7d0ca00ae33`. No product version, roadmap stage, acceptance gate or schema migration change.

Implementation: existing admin/CSRF-protected `/site-sla-contracts` now supports a separate reviewed create, update or permanent retire operation for ONE stable business service. The latest unexpired contract is the explicit predecessor. It preserves every unrelated service including legacy revision-local entries, all frozen Site goals, calendar UTC windows, expiry, roster, denominator and existing optional all-required service. It reuses current authority validation; drift in roster/Sensor bindings or frozen Sensor targets requires full contract review. No extension, implicit renewal, retroactive changes or re-resolution of timezone windows. Preview is read-only; save recomputes exact review digest under the existing write transaction and commits the immutable successor with the existing audit event plus operation metadata. Retired IDs remain retired. Existing reporting, stop control, notification authority and prior evidence unchanged.

Bounds: existing SQLite, 128 revisions per Site, eight named services and eight necessary Sensors per service. Requires a current unexpired saved contract with exact current authority; not a standalone cross-Site catalog, separate lifecycle outside contract coverage, or automatic renewal. Native and full qualification remain NOT_RUN. Actual selected source/clean-extract evidence is detached; no historical PASS transferred.

Remaining implementation: independent continuous Stop-check/dependency/Recovery authority, all original Adapter pause/resume, historical SLA authority beyond saved contracts, independent catalog/contract lifecycle beyond the bounded operation above, complete composite service event authority, remaining original reports and Unicode PDF. PARITY-05 NOT_STARTED; functional dependencies remain open. Keep all original 160 capabilities / 15 groups / 11 stages and outstanding acceptance obligations, including missing early ~540 MB history archive. R8 frozen. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No deployment, Git, actual equipment, SMTP or native PostgreSQL migration.

---

# 2026-12-10 — original PARITY-04: cross-revision linked Sensor evidence and composite observed Down (PARTIAL)

Exact sole parent: 808-file Site-Linked-Outage-Recovery SHA-256 `700dc738068358d8dd6442120f1857261e9a2b21f0c1f286c8f7f0e8b6401394`. No version, stage, acceptance gate, schema migration or R8 change.

Implementation: same bound Sensor identity and contiguous effective contract periods share the existing linked endpoint evidence from the same read transaction and existing report budget. Duplicate identical archived day records are reused once; conflicting or missing copies are missing evidence. Gaps, changed bindings, changed membership, absent evidence and existing endpoint discontinuity are not stitched. History reports add Sensor detection chains, censoring and bounded event display, without modifying revision-local target decisions, SLA arithmetic, report export formats or schedule. Persistent named service identities with identical required Sensor binding sets can combine contiguous observed Down intervals across revisions. A changed required set or binding or a contract gap splits the service scope. Unknown breaks observed Down. All composite intervals remain explicitly incomplete: they are not detection/recovery attestation or physical proof. Existing admin HTML history page shows both types of evidence. Legacy service definitions remain revision-local. No new acquisition or notification authority.

Limits: archive compression can censor a clipped endpoint; no fabricated historical samples. Sensor chain display and composite interval display each have a shared maximum of 200 rows; counts/observed seconds remain independent of truncation. The existing raw/archive/outage query budgets still apply; no additional sample queries. A missing duplicate archive partition conservatively invalidates that partition for the linked summary. Composite groups are observed agreeing-pair coverage, not full composite incident reconstruction, completed recovery, MTTR or a new SLA exclusion. No physical continuous stop or dependency authority. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT. Exact selected test results are detached; no new credit for historical receipts.

Remaining implementation: complete independent continuous Stop-check/dependency/Recovery authority, all original Adapter pause/resume coverage, historical SLA authority beyond saved contracts, independent business service management, full composite incident detection/recovery, and remaining original reports/Unicode PDF requirements. PARITY-05 NOT_STARTED; functional prerequisites still incomplete, not merely native qualification. Retain all 160 original items / 15 groups / 11 stages, every prior outstanding acceptance and missing early ~540 MB archive. R8 frozen. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live equipment, Git, production deployment, native PostgreSQL migration, SMTP or installer build.

---

# 2026-12-10 — original PARITY-04: linked Site outage and recovery evidence (PARTIAL)

Exact sole parent: 806-file Site-SLA-PDF SHA-256 `13745a5c0c15f08d6da46152a163715d32be4e222e939e9cb50a2e234a44aa13`. No product version, roadmap stage, acceptance gate or R8 change.

SLA-03/SLA-04 partial: independent scope-bound Site outage detection/recovery chains from existing accepted canonical Ping/Service observations. Reuse exact predecessor, identity, device binding, <=120-second cadence and same Site scope. Ambiguous timestamps, Unknown, missing predecessor, pause continuity marker changes, pairing/scope changes, and missing days break chains. Existing central reliability endpoint hashes are reused; new event IDs derive from the observed failure endpoint. Only exact connected UP->DOWN and DOWN->UP observations in the selected period contribute detection-to-detection duration. Left-censored chains have unknown event origin, and incomplete chains never contribute completed duration. No physical availability, inferred start/end, or notification authority. Existing agreeing-pair SLA/Unknown/Paused seconds and export formats unchanged. Current Site and saved revision Sensor drilldown display independent evidence.

Existing Site archive transaction now saves a backward-readable v2 evidence payload (not a product version or database schema migration) including bounded linked endpoint runs; original v1 state spans remain readable, with missing transition evidence reported. Raw retirement and offline rebuild use the existing preservation path; new archived state spans unchanged. Each right endpoint belongs to its half-open day; exact endpoints can join across midnight. Maximum 512 runs per partition, separate shared 24,000-run report budget, first 200 events per Sensor and 200 displayed rows across a page; overflow/legacy evidence remains missing, not fabricated. Censored events at clipped query boundaries may have less endpoint detail from compressed archives; only observed endpoint timestamps reported. No event ID guessed where onset is absent. No cross-contract stitching or composite business-service incident authority.

Remaining implementation (not merely native tests): complete independent continuous Stop-check/dependency/Recovery authority, all original adapter pause/resume coverage, historical SLA authority beyond saved scope, complete independent business service management, cross-revision and composite service incident reconstruction and remaining SLA-09 scope/Unicode PDF/schedule/delivery requirements. PARITY-05 remains NOT_STARTED; necessary functionality remains open. Preserve all original 160 items/15 groups/11 stages, existing residuals and acceptance, missing early ~540 MB history. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. No live equipment, production deployment, SMTP, Git, native PostgreSQL migration or RPM action. Exact selected test receipts detached; historical PASS not transferred.

---

# 2026-12-10 — original PARITY-04: Site SLA PDF export and scheduled PDF (PARTIAL)

Exact sole parent: 804-file Site-SLA-Export-Daily-Schedule SHA-256 `8170703a4b92cd5701e702c5bacb3fd9c794706cf4732c14ec9e6d6cd6d92177`. No product version, roadmap stage, or acceptance change.

SLA-09 substantive delta: the existing authorized saved-revision/cross-revision report export and existing daily local SQLite schedule now accept PDF. The PDF uses exactly the existing bounded export rows, includes all populated fields including zero/False values and Unknown, Paused, targets, gaps, incomplete/truncated intervals. Fixed attachment MIME and names; same admin/CSRF, R8, daily attempt, shutdown, digest and retention paths. Dependency-free fixed PDF 1.4 writer, Base-14 Courier; non-ASCII and controls are shown as explicit reversible Unicode escapes, not native multilingual typography. PDF limited to 200 pages, original 12,000 rows and 4 MiB; refusal on any overflow, no silent row truncation. ASCII PDF content stored in the existing TEXT column with the identical byte SHA-256; download returns exact binary bytes. CSV/HTML semantics preserved. No new dependencies, schema changes, runtime monitoring/dispatch or new authority. Existing unsupported-format regression now uses xlsx instead of newly supported pdf.

This is a bounded PDF implementation, not full SLA-09 acceptance. Native Unicode PDF presentation, flexible scheduling/other report scopes, report periods beyond retention (still refused except existing revision clipping), delivery, and native qualification remain open. Full independent continuous pause/dependency/Recovery evidence, all original adapters' pause/recovery, complete historical SLA authority, independent business service management, complete incident reconstruction remain implementation gaps, not merely test gaps. No new incident inference from agreeing-pair intervals. No PARITY-05 activation; functional prerequisites remain open. Original 160 items/15 groups/11 stages, all historical residuals and acceptance, and missing early ~540 MB history retained. R8 frozen; no product version, new phase, or new acceptance gate. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. No real equipment, SMTP, deployment, Git, native PostgreSQL migration or RPM action. Exact selected source/clean-extract receipts are detached; prior PASS not transferred.

---

# 2026-12-10 — original PARITY-04 Site SLA export and daily schedule (PARTIAL)

Sole direct parent: 799-file Paired-Site-Stop-Service-Identity source SHA-256 `fe2ec9d491980d463ce2a56be118967581f0d54697f9cb5f51b2433d4f7730b1`. No product version, roadmap stage, or original acceptance change.

## Actual implemented source (SLA-09 partial)

- Existing admin-only Site SLA page supports CSV and standalone script-free HTML attachment exports of a single saved revision or cross-revision history. Reuses existing bounded report calculation, actual saved targets, units, Unknown/Paused, contract gaps, stable service IDs and revision-local metrics, observed Down intervals and truncation/incomplete flags. No extrapolation, new SLA authority, or old-history rewrite. CSV formula neutralization and escaped HTML; fixed filenames; no-store; explicit query scope; 12,000 rows and 4 MiB per export, refuse instead of silently truncating export rows. Existing report-level 200 observed interval cap remains labeled.
- Local SQLite opt-in daily report schedule through the existing administrator/CSRF page and history-maintenance background loop, existing HA scheduler leadership and R8 guard unchanged. One schedule per Site, at most 16 schedules, 2 due jobs per tick. Daily UTC+8 boundary, previous 1–29 completed days, first eligible next day, latest artifact only, one atomic committed attempt per day. No missed-day backfill, no duplicate committed generation, no SMTP. Shutdown admission checks prevent starting new report work or publishing a computed result after observed shutdown; no native service shutdown guarantee claimed. Failure caused by report/format budget or unavailable report marks FAILED with no success artifact; unexpected DB/guard failures roll back and defer. Schedule mutations and publication atomically audited; fixed scope and digest-checked download.
- Retention: stored report expires when oldest report day falls outside the original 30 UTC+8 calendar days; read access rejects expired results even before cleanup; normal loop removes expired content even if reports disabled. Offline rebuild transforms only expired scheduled artifact content/digest/status, preserves configuration and attempt watermark; no source mutation. This is logical retention, not secure erasure from SQLite pages, backups or already downloaded files. New portable DDL has local SQLite runtime only.
- No modification of existing Site stop/receipt authority, central Stop-check, 30-day evidence computation, calendar, contract, cross-revision SLA, stable service identity, original feature register or R8 code. No new dependencies.

## Residual original requirements (not completed)

SLA-09 remains PARTIAL: PDF generation and scheduled PDF, flexible schedules, other report scopes, delivery and full native qualification remain open. Observed Down intervals are not full incident reconstruction; this work does not change interval linkage. Full independent continuous pause/dependency/Recovery evidence, all-adapter pause/recovery, complete historical authority coverage, independent business service management and complete incident/report scope remain open. No transfer of prior test PASS. PARITY-05 NOT_STARTED, required functional prerequisites not established; no new acceptance gates. Original 160 items/15 groups/11 stages, every historical acceptance obligation and missing early ~540 MB history retained. Prior native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. No native PostgreSQL, remote hardware, SMTP, actual deployment, Git, RPM or installer execution. Current selected evidence detached.

---

# 2026-12-10 — original PARITY-04 paired Site Stop-check, stable service identity and administrative history (PARTIAL)

Sole direct parent: 793-file Cross-Revision-Named-Services SHA-256 `84a51c26041b30b4bc9683418363b8da8c66a40f409e5c5427747b929f16fb14`. No product version, roadmap stage, or original acceptance change.

## Implemented source

- Paired remote Site Stop-check: local SQLite controller; existing Site administrator/CSRF review, existing R8 guards and Collector pairing authority. Exact current generation, instance and roster revision reviewed, 5/60/1440-minute policy with reason and audit. Existing Site disable and release stay separate. The authenticated assignment path withholds all read-only jobs for the held pairing without publishing an empty route admission. Existing pairing and history retained; expiry or explicit resume requires fresh assignment. Replacement pairing does not inherit. Older agents may not acknowledge.
- Agent: clear due/assigned jobs, stop tracked workers and require done; keep failed handles, refuse new work while drain/refresh uncertain. Dedicated empty authenticated result receipt with a fresh challenge. Controller validates exact current pairing, active hold and issued challenge, bounded 120-second receipt window; replay does not advance observation. Receipt ledger retains up to 4096 observations per hold, history up to 4096 holds per Site, no deletion to make room. These are collector-reported point observations, not attestation of process trees, devices or uninterrupted silence. No retroactive credit or remote SLA exclusions. Existing raw samples retained, Site availability evidence is withheld inside recorded hold and continuity identity changes across hold boundary; previously recorded evidence is not modified. Wall-clock expiry is not a physical deadline guarantee. No new R8 authority, policy or qualification.
- Stable business service identities: explicit fifth field `new` or latest-revision stable ID in existing reviewed contract definitions. Rename and target/required-Sensor changes can preserve identity; omission permanently retires, same-name recreation obtains new ID. Legacy four-field services remain revision-local; expiry gap has no credit. Cross-revision history aggregates seconds only for the same explicit ID, with revision-local target assessments, no synthetic unified target. Existing limits and contract review retained; no history inferred.
- Administrative history: reuse existing automatic Site roster checkpoints, add exact effective time and then-current administrative Site/roster/managed-device identity to existing atomic availability-target update audit. Read-only history in existing admin Site SLA page shows checkpoints, missing initial history, target edits and clear, unbound older audit rows separately; no current-inventory historical backfill and no automatic alteration of reviewed SLA contracts. Bounded history query, local SQLite only; targets changed outside this path or legacy unbound events do not acquire scope. Existing roster retention applies.

## Remaining original work and limitations

Remote Stop-check source and tracked-worker receipt implemented with local SQLite and controlled Agent tests, not full native remote qualification. No device contact, actual remote stop, native OS process tree or distributed/HA qualification, or verified PostgreSQL execution. Existing Site disable, pairing rotation and release remain separate and must not be equated to stop. The receipt cannot prove physical silence; continuous independent policy-time authority, all-adapter per-Sensor presentation/recovery and distributed evidence remain incomplete. Historical roster/target administrative capture is prospective and bounded, not automatic retrospective contractual SLA reconstruction or complete authority coverage. Stable identity lifecycle is through existing reviewed contract revisions, not an independent general service catalog API. Complete incident reconstruction, reporting export/scheduling, remaining original requirements and all acceptance gates remain open. PARITY-05 NOT_STARTED; prerequisite completion not established. No new version or roadmap stage. R8 frozen. Original 160 requirements/15 groups/11 stages and historical gaps retained. Missing early ~540 MB historical package remains missing. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false; IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. No Git, deployment, actual equipment, SMTP, RPM or installer execution. Fresh selected test evidence is detached; no earlier PASS transferred.

---

## Previous contents preserved verbatim

# 2026-12-10 — original PARITY-04 cross-revision SLA and named services (PARTIAL)

Sole exact direct parent: 791-file Saved-Site-SLA-Contracts SHA-256 `920c868009fc99c1f4a310fdc9cb32567b7b398c2729eccca19f1e408a00dd58`. No new product version or roadmap stage. Actual cross-revision Site sensor-time and business-time history over existing prospective contract records, retained source bindings and frozen calendars, with explicit uncontracted wall-time intervals and contract-time coverage, per-revision targets and service results, weighted seconds and revision-tagged observed Down spans. No inferred denominator or combined target across heterogeneous revisions. Validate complete revision chain and record digests; one SQLite read snapshot and shared raw/archive budgets. Existing single revision behavior retained. Up to eight individually named all-required service definitions in one reviewed prospective contract revision, 1–8 existing Site Sensors per service, independent availability and coverage goals, explicit add/change/remove via reviewed successor, historical definitions unchanged. No independent persistent service identity across revisions; same name not merged. No auto roster or target capture. See `PARITY04_CROSS_REVISION_NAMED_SERVICES.md` for limits and remaining work.

Remote Site Stop-check, authenticated stop/drain acknowledgement, complete continuous independent policy-time proof, automatic historical membership and target tracking, complete historical service identity/management and cross-revision service policy, incident reconstruction, export/scheduling and full original acceptance remain OPEN. PARITY-05 NOT_STARTED (necessary dependencies remain open). Existing central Stop-check, 30-day retention, observed policy time, Recovery Wait and prior contract features retained. Local SQLite only; no native PostgreSQL, actual device/SMTP, deployment, Git, RPM or installer execution. Original 160/15/11 requirements and historical residuals retained; PRODUCT_CAPABILITIES.json unchanged; R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED; missing early ~540 MB history remains missing. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual final tests and source identity recorded in detached evidence; no inherited or intermediate results counted as new acceptance.

---

## Previous contents preserved verbatim

# 2026-12-10 — original PARITY-04 saved Site SLA contracts (PARTIAL)

Sole exact direct parent: 787-file Site-Calendar-Service-Recovery-Wait SHA-256 `cad58fcba6cffbe4b784113058f87fdf3759aa0aaf0449b5b0c41907e5cf86e8`. No new product version or roadmap stage. Actual saved prospective Site SLA contracts with existing admin/CSRF review, exact current roster and expected supported job scope, persisted Sensor and Site targets, multiple daily shifts, frozen UTC business windows and optional all-required service selection. Append-only application revisions effective at save, supersession without old-row mutation, digest and audit in existing SQLite transaction. Historical report uses saved bindings and targets over each revision's retained effective interval, not present-day policy. Unmaterialized at review stays Unknown; no historic backfill, new remote control or independent continuous time authority. See `PARITY04_SAVED_SITE_SLA_CONTRACTS.md` for exact bounds and limitations. Local SQLite only; portable DDL and scratch tests do not qualify PostgreSQL. Maximum 30 calendar days per revision and 128 revisions per Site, one shared weekday pattern with up to four shifts, existing exception and report limits. Full automatic historical membership/target tracking, named multiple services, cross-revision reports, complete independent policy time and remote Site authenticated Stop-check/drain/confirmation remain OPEN. Existing 30-day Site intervals and local policy-time/Recovery Wait unchanged. PARITY-05 NOT_STARTED (prerequisites remain open). No actual device, deployment, Git, SMTP, native PG migration, RPM or installer execution. Original 160/15/11 requirements and all previous residuals preserved, PRODUCT_CAPABILITIES.json byte-identical; R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; matching installer NOT_BUILT; missing early ~540 MB history unchanged. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Actual final selected tests and source identity recorded in detached evidence; previous and intermediate test counts not new credit.

---

## Previous contents preserved verbatim

# 2026-12-10 — original PARITY-04 continuation (PARTIAL)

Sole direct parent: 783-file Site-Archive-Observed-Policy-Time SHA-256 `5e1f829def73a033dbbe324d7477d202f38179ca916479ec5d91111b784c1a8d`. No product version, new roadmap phase or acceptance change.

New executable product functionality: explicit current report calendar for Site availability with selected weekdays, one daily shift, optional overnight carry, IANA time zone, explicit holiday and make-up dates. Holidays close their whole local date including carry-in; ambiguous/nonexistent DST boundaries refuse. Maximum 64 dates per exception list. Uses existing interval retention and authority; no retroactive policy or historical timezone authority. Business calendar downtime intervals are clipped from observed Down spans, with incomplete boundaries, not reconstructed incidents. Existing fixed UTC+8 weekday report remains available.

Site sensor-time report can evaluate explicit per-report availability and coverage thresholds. Optional selected all-required service for 1–8 existing materialized Sensor IDs in current configured Site scope, including Unknown for absent evidence: any observed Down is Down, all Up is Up, otherwise Unknown (including Paused). Full-period and optional business-time availability/coverage/target and observed downtime. These are per-report selections, not saved business-service definitions, historical contracts, historical roster or targets. Existing 30-day retention, current pairing/roster identity and raw/archive budgets remain unchanged. No changes to source projection, capture, archives or remote stop authority.

Local observed policy time records paired observations for existing dependency recovery Wait and maintenance recovery Wait separately, following existing gate and rule state, without changing alert state or authority. These are observational estimates only and are not excluded from SLA; existing Stop-check and Dependency exclusions and baseline remain unchanged. Existing 20-second bounded consecutive observations, 1-second wall/monotonic tolerance and 30-day retention preserved. Wait observation has separate 64-entry budget and 64-device candidate cap; no credit beyond evidence. Grace is not physical quiescence, and no retroactive reconstruction. 

Open: remote Site timed Stop-check and authenticated drain/acknowledgement; distributed/native and all-adapter coverage; independent continuous stop/dependency/wait proof; historical Site members, targets, saved business service definitions and historical calendar contracts; full multi-shift/calendar policies and full historical Site/business-service SLA; complete incident reconstruction and original report export/scheduling requirements. PARITY-05 NOT_STARTED because prerequisites remain open. No actual remote action, device contact, deployment, SMTP, Git, installer or migration execution. Missing early ~540 MB history remains missing. All original 160 requirements/15 groups/11 stages and acceptance retained; PRODUCT_CAPABILITIES.json byte-identical. R8 frozen; R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Work-source selected regression 87 PASS; detached receipts authoritative, clean-extract result recorded separately.

---

## Previous contents preserved verbatim

# 2026-12-10 — existing PARITY-04 continuation (PARTIAL)

Exact sole parent: 778-file Scoped-Stop-Site-Availability SHA-256 `104bc2a93137a4f38e33f93247c0eaaa217a84e38057cd8e6414141b33438aa5`. No product version, roadmap phase, or acceptance change.

Implemented in this source: Site-scoped agreeing-pair interval retention in the existing history_daily transaction before raw retirement, offline rebuild preservation, 1–30 UTC+8 calendar-day reporting, current configured supported Ping/Service expected denominator including unmaterialized work as Unknown, current source binding, bounded observed long Down intervals. No historic roster reconstruction or prior pairing credit. Archive spans are capped at 1024 per sensor/day, raw build at 12,000 rows/day and four new days per batch; report capped at 32 supported sensors, 128 expected members, 24,000 raw rows/archived spans, and 200 displayed outages. Incomplete data stays Unknown; archive scope is not full historical Site or business-service SLA.

Independent observed central policy time: existing SQLite scheduler records matching endpoint observations of exact Stop-check admission and existing confirmed blocked dependency state, with current job/rule/hold identities, claim drain checks, <=20 s pair gap, wall/monotonic agreement <=1 s, 64 active entries, 1024 spans/day, 30-day retention. Separate adjusted SLA, no rewrite of baseline, maintenance first then Stop-check then dependency without duplicate deduction. No sample-gap backfill or policy-duration assumption. Missing detailed mixed baseline/corrupt evidence refuses adjusted output. This is a bounded local observation estimate, not physical continuous proof, native PostgreSQL or remote execution authority. Notification-only remains non-excluding. Existing alert, scheduler and Site ownership authorities preserved.

Open: remote Site timed Stop-check and authenticated drain/acknowledgement, distributed/native and all-adapter coverage, independent continuous proof and recovery-wait coverage, historical Site membership/targets/calendar (holidays, overnight, historical timezone), full Site aggregate/business-service SLA, complete incident and export/scheduled report requirements. Long outages are observed intervals, not full incident reconstruction. PARITY-05 remains NOT_STARTED (prerequisites remain open); notification policy, escalation, on-call and delivery remain original requirements. Existing Site disable/lease behavior is not new timed stop authority. No remote action or live device contact, deployment, SMTP, Git, installer or migration execution. Missing early ~540 MB history remains missing. All original 160 requirements/15 groups/11 stages and original acceptance retained, PRODUCT_CAPABILITIES.json byte-identical. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, matching installer NOT_BUILT, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Exact final source and clean-extract test receipts are detached; do not treat prior or interrupted tests as new acceptance.

---

## Previous contents preserved verbatim

# 2026-12-10 development checkpoint — original PARITY-04 scoped Stop-check and Site availability

Sole exact direct parent: 774-file Central-Stop-Check SHA-256 `5b9c79bcd6565666ecc5ce3f374745c7bb2a09af14b676b4f563944e7ce5db32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed exact acquisition Sensor/Group local SQLite Stop-check, existing Device hold preserved, paired HTTP/TLS, independent scheduled jobs, shared claim/drain, explicit batch cancellation/expiry, current Paused/fresh-after-hold and continuity break. Fresh canonical Site projection captures separate authenticated-path Site SLA evidence pinned to existing pending sample/roster/pairing, bounded agreeing-pair seven-day current-scope HTML availability/coverage and per-Sensor targets, optional UTC+8 weekday business hours. No prior-source credit, no silent history reconstruction, no new remote authority. See `PARITY04_SCOPED_STOP_SITE_AVAILABILITY.md` for exact limits and actual changes. New scope is exact acquisition snapshot (128 jobs); all-Service manual path conservatively refuses held acquisition. Site report is current materialized Sensor scope, 32 Sensors/24,000 rows, not full Site denominator/historical roster/business-service SLA. No independent pause/dependency exclusion, no remote/distributed Stop-check closure, no new Site archive/calendar/target or PARITY-05 expansion. All original 160/15/11 requirements, formal register, historical sections, prior residuals and acceptance retained. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual device, SMTP, native PostgreSQL, live deployment, Git, product version, new stage or RPM. Matching installer NOT_BUILT. Exact current source/clean-extract receipts detached; historical counts not new credit. Preserve prior missing early ~540 MB archive flag.

---

# NetConfig current status — PARITY-04 (2026-12-10)

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.**

Exact sole direct parent: 771-file Pause-Interval-Reporting SHA-256 `154029d1f270be10ced0610eec504028f8b580a683789b482b174fce6d0f5c02`. Original feature register (160 items, 15 groups, 11 stages, 19 source_present / 90 partial / 49 planned / 2 review_required) remains byte-identical; these are register statuses, not completion percentages. R8 frozen at 735-file `1bac04e60fe02d04df68e6e1d2a05bb6ed503071860d2b35513874eab2492f76`. No new version/stage.

Actual source continuation: local SQLite Device-wide central Ping/Service Stop-check with explicit review, process-local drain refusal, quick durable hold/resume/expiry, audit, current Paused and new sample requirement on recovery, no false SLA credit across hold. Exact implementation boundaries: `PARITY04_CENTRAL_STOP_CHECK.md`. Worktree and exact clean-extract actual test evidence and candidate identity detached; no full or native qualification. Parent 8/8 detached source checks and complete-delivery hash 1/1 verified; parent 771/771 hash/size/mode and CRC verified. Historical evidence retained, including missing early ~540 MB archive, not reconstructed.

PARITY-04 remains PARTIAL. Outstanding: Stop-check Sensor/Group/remote/distributed and full adapter coverage; actual independent pause/dependency exclusion, full recovery wait; Site/business-service SLA, historical membership/targets, full calendars and report exports/schedules; all original outstanding items and acceptance. PARITY-05 independent notification policy, escalation, on-call, delivery remain NOT_STARTED except existing delivery prerequisites. R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live operations, actual device contact, SMTP, Git, native PostgreSQL migration, deployment, or new RPM/installer; matching installer NOT_BUILT.

---

## Prior checkpoint retained verbatim

# NetConfig current status — PARITY-04 (2026-12-10)

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.**

Exact sole direct parent: 766-file Reliability-Continuity-Group-Delivery SHA-256 `0f84c536d999113ef228907a3bad0ba7a174aa5c605ef61e01385bae1a67feca`. No product version or roadmap stage change. R8 remains frozen at 735-file `1bac04e60fe02d04df68e6e1d2a05bb6ed503071860d2b35513874eab2492f76`.

Actual source additions: reviewed central Sensor/Device/Group notification-only holds, 5/60/1440-minute expiry and exact resume, durable pause audit/history, observed dependency phase audit/history, optional 30-day state intervals preserved before retirement, daily Sensor business-hour evaluation and incomplete observed Down listing. See `PARITY04_PAUSE_INTERVAL_REPORTING.md` for exact contracts and limitations. Worktree targeted tests: 101 PASS / 0 FAIL / 0 ERROR / 0 SKIP (10 new, 39 daily/reliability, 26 dependency, 17 alerts, 9 PG DDL/local DB). Exact final clean-extract results and archive identity are detached; no native PostgreSQL, full regression or real delivery/installation qualification. Initial 7 PASS/1 FAIL fixture timestamp failure retained, corrected test only; earlier and interrupted evidence excluded from final count.

PARITY-04 remains PARTIAL: full Stop-check and scope coverage, independent pause/dependency exclusion time evidence, Site and business-service SLA, persistent calendars, group history/targets, complete outage incident and report exports/schedules, all adapters/Site qualification remain. PARITY-05 independent notification policies, repeat/escalation, on-call and actual delivery remain not started except existing delivery prerequisites. Preserve all prior residuals and original acceptance. 160 capabilities/15 groups/11 stages unchanged; formal register byte-identical (19 source_present / 90 partial / 49 planned / 2 review_required), not a completion percentage. R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live equipment, SMTP, Git, migration, deployment or new RPM/Installer.

The original NEXT-CHAT Handover is retained unmodified. 238/238 outer checks, 766/766 baseline hash/size/mode and 20 historical evidence archive CRC verified; historical XML inventory not rerun/requalified. Earlier ~540 MB historical Full-Continuity-Handover not present; preserve missing-history flag. Full Roadmap and actual evidence detached.


## 2026-12-11 — 原問題 3：Notification Receipt Integrity（bounded continuation）

Direct parent: `2c47e5da00fa9dc4cd88192ae7a9caca6f45bd723f54405115741c8f7d1ad791` (867 files). Root 866-file baseline unchanged.

Actual product changes: `notification_receipts.py` strengthens only existing notification receipt publication and suppression consistency. Exact complete delivery snapshot must match; recipient completion explicitly refuses non-SQLite and nested transactions, malformed admission, empty/duplicate membership and invalid/rewound logical time. All current-attempt journal rows must exactly match the unknown projection membership, admission timestamp, UNKNOWN state, incomplete receipt and absent SMTP code. Projection update must affect exactly one row. Stale suppression returns the live decision without changing it. No SMTP transport, retry policy, new destination, monitoring execution, credential authority or PostgreSQL admission is added. The existing wall-clock completed_ts recording is unchanged; no native clock claim.

Actual selected local tests: 9 new negative cases PASS, 3 existing reviewed recipient compatibility cases PASS, 3 existing legacy receipt cases PASS (15 distinct PASS, 0 FAIL/ERROR/SKIP, three exit 0). A broader run timed out with partial progress only; no complete JUnit and no credited cases. Native PostgreSQL NOT_RUN this turn, inherited BLOCKED_ENVIRONMENT and four historical fixture SKIP retained. No environment re-probe. Prior 225 PASS/1 FAIL, parent-reproduced loopback failure, 11 unresolved historical failures, SKIP/NOT_RUN retained in exact prior complete delivery; not freshly rerun or reclassified.

Remaining unchanged: durable task integration into network worker execution, Ping/SNMP and advanced Adapter completion, cross-node Credential/Vault/Seed, shared time and Cloud recovery, advanced SMTP/HTTPS and native HA. This bounded data-integrity change does not complete those requirements. No new execution/credential capability, no product version/phase/requirement/gate, no deployment. Original 160/15/11, first group 1+2+5 PARTIAL stop-refactor, 4+6 NOT_STARTED, R8 FROZEN, 0/16 native, Production NO-GO.


## 2026-12-11 — 原問題 3：Durable Receipt Consistency（bounded continuation）

Direct parent: `ad7aa643e01730030fe287403be01be1589152cf7dea130005886275f2f36be5` (867 files). Root 866-file SHA-256 `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` retained. No product version/stage change.

Actual changes: existing SQLite Durable Task enqueue, claim, renew, finish, recover and requeue in `db.py` use the existing root transaction manager, refuse nested/unrelated transactions, obtain mutation receipts before commit and return only after commit, validate finite positive logical timestamps, reject per-row time rewind, prevent lease shortening and retain explicit replay-safe recovery policy. Recovery batch is atomic. PostgreSQL `postgres_core.py` validates the existing renew/finish/requeue RETURNING receipt fields before commit, rejecting unexpected task identity, state, owner, token, generation, timestamp, lease or completion/requeue evidence. No new task execution, monitoring, credential, transport or admission capability; existing PostgreSQL activation restrictions unchanged. No database schema, migration, first-group refactor, R8, or 4+6 changes. SQLite is local evidence, not a PostgreSQL substitute; PG doubles model the receipt and transaction control only, not SQL or server behavior.

Actual final selected source test run: 78 PASS, 0 FAIL/ERROR/SKIP, exit 0 across `test_r63_ha_failure_domain.py`, `test_platform_hardening_ph2.py`, `test_problem3_shared_authority.py`. 20 additional cases (11 local and 9 PG protocol-double), including rollback on second-row recovery error; two existing PG protocol-double fixtures now supply complete receipt fields, prior assertions retained. Earlier overlapping local 10, focused 19 and regression 75 runs retained, not added to final count. Exact clean-extract evidence is detached. Native PG NOT_RUN, inherited BLOCKED_ENVIRONMENT and all historical FAIL/SKIP/NOT_RUN preserved. Full product regression NOT_RUN. Previous 15 PASS and prior 225 PASS/1 FAIL are historical only.

Residuals: no completion of Durable Task integration with actual Manual/Scheduled monitoring workers, Ping/SNMP or advanced adapter storage, cross-node Credential/Vault/Seed, common clock/failover, notification/Cloud recovery or genuine HA. Local task timestamp validation is per-row, not a cluster time authority. This bounded defense change does not close Problem 3 or any original acceptance item. Preserve 160 requirements, 15 groups, 11 stages; first 1+2+5 PARTIAL stop refactor; 4+6 NOT_STARTED; R8 FROZEN; formal native 0/16; scope_complete=false, full_regression_green=false, release_eligible=false, installation_approved=false, Production NO-GO. No deployment/installation or new acceptance gate.


## 2026-12-11 — 原問題 3：Recovery Evidence Integrity（bounded continuation）

Sole direct parent: `4a44590caa7a42959831d4fec4e6c22e12c6fe615cb6cd3aa23458996ee0ba9d` (867 files). Root 866-file baseline `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` retained.

Actual changes: `db.py` and `postgres_core.py` require exact recovery evidence before commit: compare the locked pre-mutation snapshot with the post-mutation row, allowing only state, lease_until, recovery_reason and updated_ts changes. Re-read all recovered rows before commit to reject later batch mutations of earlier receipts. PostgreSQL additionally requires exactly one updated row and validates the existing enqueue and claim receipts (identity, original payload and metadata, ownership, lease, timestamps, defaults and attempt/generation; claim update must affect one row). No change to execution, queue routing, recovery eligibility, replay permission, credentials, network operations, schema or activation. No new distributed authority. This is a pre-commit consistency check, not external tamper-proof evidence or native server qualification.

Actual selected source tests: 94 PASS / 0 FAIL / 0 ERROR / 0 SKIP, exit 0 (16 R63, 10 PH2, 68 Problem3); 16 new cases (14 PG doubles, 2 real local SQLite trigger/rollback), 2 existing fixtures updated to supply realistic receipt fields without removing assertions. Earlier overlapping 17 PASS retained, not added. Exact clean-extract results detached. PostgreSQL native NOT_RUN; inherited BLOCKED_ENVIRONMENT; no repeated environment probe. Full regression NOT_RUN. Preserve all historical FAIL/SKIP/NOT_RUN, including 11 unresolved historical failures and loopback Ping failure.

Original 160 requirements / 15 groups / 11 stages, classification counts I=1 V=19 P=121 N=19 unchanged; first 1+2+5 PARTIAL stop-refactor; 4+6 NOT_STARTED; R8 FROZEN; formal native 0/16. Problem 3 PARTIAL, IMPLEMENTED_TESTING_DEFERRED, Production NO-GO. Remaining worker durable integration, Ping/SNMP/advanced adapter storage, shared Credential/Vault/Seed and clock authority, Notification/Cloud recovery and real HA not closed. No new product version/stage/requirement/gate, deployment or installation. All release flags remain false.


## 2026-12-11 — 原問題 3：Adapter / Notification / Cloud Recovery Consistency（bounded continuation）

Sole direct parent: `01db0fdfca373c4d19a29e30a131fd27f8029b88882340a6b508f41b290ab160` (867 files). Root 866-file baseline `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` retained. No new product version, phase, requirement, or acceptance gate.

Actual product changes: `monitor_persistence.py` checks exact current and raw observation fields against the prepared batch and snapshots full rows across the existing advanced-adapter projection, including the intentional raw-history pause case. Rejects unexpected changes with rollback; mixed repeated/new results are not annotated unchanged before the new save completes. Public PostgreSQL advanced adapter restrictions remain. `notification_receipts.py` checks exact legacy completion row against the intended mutation and checks recipient delivery, current-attempt journal and projection after existing audit/staging before commit; terminal state is derived from intended outcomes, not a modified projection. Unknown remains terminal; existing suppression/retry semantics unchanged. `cloud_read_adapter.py` refuses recovery cleanup if any bounded queue row has nonnumeric/nonfinite or invalid/reversed time interval; exact deletion rowcount and remaining queue snapshot are checked before commit. Normal expired cleanup remains supported. No new worker, transport, credential use, retry, or execution admission. `db.py` and `postgres_core.py` unchanged.

Actual source selected regression: 94 PASS / 0 FAIL / 0 ERROR / 0 SKIP in two exit-0 runs (79 Problem3, 10 Shared Storage, 5 reviewed notification policy). 11 new local SQLite cases: two adapter observation mutation rollbacks, three invalid expiry retention, one cross-row deletion rollback, one legacy completion mutation, three recipient post-write mutation rollbacks, one normal expired cleanup. Earlier overlapping 10/88/5 passes retained and not added. One shared-storage multiprocess case and unselected reviewed policy tests were not run this turn. Exact clean-extract results detached. Tests are local/doubles; native PostgreSQL NOT_RUN, inherited BLOCKED_ENVIRONMENT; no repeat environment probe or SQLite substitution for native tests. Full regression NOT_RUN.

Residuals: adapter check covers prepared current/raw rows, not all related projection/gap/overflow rows or immutable external evidence. Notification checks current attempt, not full historical journal or external delivery; Cloud check covers bounded recovery cleanup, not full cross-node credential/time/failover authority. Manual/Scheduled Durable Lease integration, full Ping/SNMP/Adapter cross-backend storage, Credential/Vault/Seed, common time and actual HA remain incomplete. No new execution paths or unverified runtime enablement. Preserve original 160/15/11 and I=1,V=19,P=121,N=19; first 1+2+5 PARTIAL stop-refactor; 4+6 NOT_STARTED; R8 FROZEN; formal native 0/16; Problem 3 PARTIAL, IMPLEMENTED_TESTING_DEFERRED, Production NO-GO. All release flags false. All historical FAIL/SKIP/NOT_RUN (including 11 unresolved historical failures and loopback Ping FAIL) retained via prior delivery and separate original history volumes. No deployment or installation.


## 2026-12-11 — 原問題 3：Projection / History Integrity (bounded continuation)

Sole direct parent `d7abb15aa348675ac8f0de52b4d9808c71b6b659039cd9b379b6e2c067dacbf5` (867 files); root 866-file baseline `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` retained.

Actual changes: monitor_persistence.py preserves touched advanced Adapter closed-gap, compact-receipt and singleton receipt-overflow evidence across projection; checks newly closed gap endpoint/count against Current; validates existing projection gap insert/update/close and overflow arithmetic and rechecks touched rows before commit. SNMP pending marker upsert must affect one row with exact content; completion checks full marker and current device incarnation/enabled state after projection and verifies deletion left no marker. notification_receipts.py preserves earlier attempt rows of the same delivery through existing recipient completion, bounded by existing 32 recipients x 32 attempts. No new execution, credential, transport, recovery replay, schema or admission capability. Durable Task modules, Cloud runtime, R8 and first-group code unchanged except the stated Problem 3 shared persistence changes. These checks protect touched transaction evidence, not all historical projections or external tamper resistance.

Actual source regression: 89 PASS in Problem 3 shared authority (10 added local tests), 12 PASS in selected existing SNMP cycle, projection gap/overflow, notification and low-space compatibility tests; 101 unique PASS, 0 FAIL/ERROR/SKIP, two exit 0. Earlier overlapping seven PASS retained, not added. Exact clean-extract evidence detached. Native PostgreSQL NOT_RUN, inherited BLOCKED_ENVIRONMENT; no repeated environment probe; full regression NOT_RUN. All historical FAIL/SKIP/NOT_RUN retained including 11 unresolved historical failures and loopback Ping failure.

Original 160/15/11, I=1 V=19 P=121 N=19 unchanged; first 1+2+5 PARTIAL stop-refactor, 4+6 NOT_STARTED, R8 FROZEN, native 0/16, Problem 3 PARTIAL, IMPLEMENTED_TESTING_DEFERRED, Production NO-GO. Remaining full projection and historical journal integrity beyond touched scope, worker durable integration, cross-backend Ping/SNMP, shared Credential/Vault/Seed and clock/HA, Notification/Cloud recovery and native qualification not closed. No new product version/requirement/stage/acceptance gate or deployment. All release flags false.


## 2026-12-11 — 原問題 3：Raw / Projection / Recovery Integrity

Direct parent `d7566762a200d4812e9378c10a6a33daa5d4e3941bfe40e8ffc5a4dcd38165d1` (867 files); root `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` unchanged.

Actual product changes: `monitor_persistence.py` verifies saved SNMP system facts and all seven category current watermarks against intended observation metadata, and preserves scoped local facts, SNMP current watermarks, interface_stats, interface_counter_state, topology_device_identity and mib_poll_status through existing projection and completion transaction. Existing per-acquisition interface bounds are used for snapshots; oversized retained current rows refuse this completion, not silently truncated. This does not compare every raw table to its payload or protect all history, vendor values, network/adjacency rows or all derived projection data. `notification_receipts.py` verifies the existing suppression transaction's delivery row, allowed RETRY-to-SUPPRESSED projection changes and unchanged prior attempt journal. `cloud_read_adapter.py` preserves the four existing provider cooldown rows through bounded recovery cleanup; no change to reservation or replay policy. No new execution, credential, destination, admission, schema, migration or transport capability. Durable Task, Gap/Overflow and Pending Marker logic not reworked.

Actual source tests: 95 Problem 3 shared authority + 10 selected compatibility cases = 105 unique PASS, 0 FAIL/ERROR/SKIP, exit 0 in each batch. Six added local tests (two facts rollback, two projection raw/current rollback, one suppression rollback and success, one cooldown rollback). Earlier overlapping 6 PASS retained not added. Clean-extract results detached. Native PostgreSQL NOT_RUN, inherited BLOCKED_ENVIRONMENT; full regression NOT_RUN; no environment reprobe. No native qualification or full functionality claim.

Original 160/15/11 and classifications I=1,V=19,P=121,N=19 remain unchanged. First 1+2+5 PARTIAL stop-refactor; 4+6 NOT_STARTED; R8 FROZEN; native 0/16; Problem 3 PARTIAL, IMPLEMENTED_TESTING_DEFERRED, Production NO-GO. All release flags false. All historical FAIL/SKIP/NOT_RUN retained, including 11 unresolved historical failures and loopback Ping FAIL. Remaining complete SNMP/Ping/Adapter cross-backend storage, Manual/Scheduled durable integration, shared Credential/Vault/Seed, clock/HA and notification/cloud recovery not closed. No new version, phase, requirement or formal gate; no installation or deployment.


## 2026-12-11 — 原問題 3：Vendor / Network Storage Integrity

Sole direct parent `80a98e6d9a9ce6872dbc3fc339e72ac08f2995ef07593bea2572c7f192961956` (867 files); original root `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` retained.

Actual product changes: `monitor_persistence.py` compares saved local Vendor MIB values and poll status, IP neighbor/ARP and VLAN FDB/MAC views, and protocol-scoped adjacency rows with the intended already-acquired payload's existing SQLite text and last-write-wins representation. Empty network families and the independent adjacency protocol retain prior scoped rows. Fixed bounded snapshots of these tables are rechecked across existing SNMP cycle projection and completion. The existing limits (8192 entries per relevant table, 512 per adjacency protocol) are used; an oversized retained scope fails closed. This is touched local raw row integrity, not external immutable evidence, global history protection, or a complete cross-category bundle integrity proof. `notification_receipts.py` refuses suppression when the supplied clock predates creation or the last attempt (or is invalid), and rereads the live delivery before commit instead of trusting only the returned receipt. No change to notification destination, transport, admission or replay policy. No collection, credential, scheduling or execution capability added; PostgreSQL SNMP and advanced notification entry restrictions remain closed. Durable Task, Gap/Overflow, Pending Marker, System Facts, Current and Cloud cooldown logic not reworked.

Actual source selected tests: 104 Problem 3 shared authority + 11 compatibility = 115 unique PASS, no FAIL/ERROR/SKIP, both pytest exits 0. Nine added local cases: four raw write rollback/success, three projection rollback/success, two suppression clock/receipt consistency. Earlier overlapping initial 102 PASS (8 deselected), and 9 PASS (95 deselected) retained, not added to final result. Unselected cases are NOT_RUN. Exact clean-extract evidence detached. Native PostgreSQL NOT_RUN, inherited BLOCKED_ENVIRONMENT, full product regression NOT_RUN; no native environment reprobe. Source tests use local SQLite/controlled fixtures and existing protocol doubles, not native qualification.

Original 160/15/11 and classifications I=1 V=19 P=121 N=19 remain unchanged. First 1+2+5 PARTIAL stop-refactor; 4+6 NOT_STARTED; R8 FROZEN; native 0/16; Problem 3 PARTIAL, IMPLEMENTED_TESTING_DEFERRED, Production NO-GO. All release flags false. Preserve every historical FAIL/SKIP/NOT_RUN including 11 unresolved historical failures and loopback Ping FAIL. Remaining complete cross-backend Ping/SNMP/Adapter storage, Manual/Scheduled durable integration, shared Credential/Vault/Seed, common clock/HA, notification/cloud recovery remain incomplete. No new product version, phase, requirement, schema, migration or formal gate, installation or deployment.


## 2026-12-11 — 原問題 3：Cross-Category / Recovery transaction integrity

Sole direct parent `d8b0513d26f0c2aad97114ec26126d309209d76ffdcb0196317d319dd6e25213` (867 files); root `64519c2f47110a0ad29de3b23523eb7d4bcdfdb9f23dc6561d2308e85954ec80` unchanged.

Actual product changes:
- `monitor_persistence.py`: reuse bounded current/raw snapshots as keyed scopes. Validate the entire already-acquired local bundle between category writes and after pending marker creation: changes to non-owned scopes or changes during exact replay roll back the root transaction. Include topology interface identity and explicitly preserve existing legitimate topology/interfaces shared view replacement. Projection/completion keeps the same bounded scope, now also including topology interface identity. No new collection, target, credential, execution, replay or Site authority. This is protection of listed local raw scopes, not proof of all same-category payloads, global journal/receipt history or immutable evidence. Repeated bounded snapshot reads add CPU/memory/DB overhead, not load-qualified.
- `notification_receipts.py`: existing legacy terminal reconciliation of a previously attempted envelope refuses a time preceding the last attempt and validates the terminal saved row against the exact expected state. No change to new submission admission, recipient routing or automatic replay. Advanced paths remain closed.
- `cloud_read_adapter.py`: evaluate existing recovery candidates before deletion; snapshot queue and four provider cooldown rows before candidate evaluation, validate both before any retirement, recheck each intended retired row, then retain the prior final queue/cooldown check. Prevents changed rows being hidden by later deletion and cooldown drift before the old snapshot. Existing FIFO, credential binding, time/cooldown admission and replay policy unchanged.

Actual source selected tests: 113 Problem 3 shared authority + 13 compatibility = 126 unique PASS, 0 FAIL/ERROR/SKIP; two pytest exits 0. Nine new local cases: four bundle tests (later category drift, marker insert drift, untouched category drift, legitimate shared topology replacement), two legacy terminal recovery tests, three Cloud batch recovery tests. Initial nine PASS overlap retained, not added. Independent exact clean-extract result in detached Verification. Unselected cases NOT_RUN. Native PostgreSQL NOT_RUN, inherited BLOCKED_ENVIRONMENT; full product regression NOT_RUN. No native environment reprobe or native SQL. Local SQLite, controlled fixtures and prior protocol doubles are not native qualification.

Original 160/15/11 and I=1 V=19 P=121 N=19 unchanged. First 1+2+5 PARTIAL stop-refactor; 4+6 NOT_STARTED; R8 FROZEN; native 0/16; Problem 3 PARTIAL / IMPLEMENTED_TESTING_DEFERRED; Production NO-GO; all release flags false. Preserve historical FAIL/SKIP/NOT_RUN including 11 unresolved failures and loopback Ping FAIL. Existing unresolved complete cross-backend Ping/SNMP/Adapter storage, Manual/Scheduled durable integration, shared Credential/Vault/Seed, common clock/HA, notification/cloud recovery and native qualification remain. No new requirement, version, phase, schema, migration, gate, deployment or installation. Do not continue subdividing same row checks without concrete residual defects.


## 2026-12-11 — Problem 3: PostgreSQL cursor result loss

Exact sole parent: `2dc92ab87bf9b9646ad17a73f69b99b65d8797344b73ad3ac9486d0788094145` (867 files); original root unchanged.

Concrete transaction defect: `PostgresConn.execute()` handled connection errors during raw execution but not during cursor `fetchall()`. A caller catching the raw result-read exception inside an owned transaction could issue another statement without the existing lost-transaction fence. This is not an additional row/Bundle/receipt check. Repair only `postgres_core.py`: use the existing connection-failure classifier at result retrieval; mark an owned transaction lost, refuse later statements and let its owner unwind. Outside a transaction, attempt existing session recovery but never replay a statement whose execution already returned, including SELECT. Preserve ordinary nonconnection exceptions and pre-existing execute-time behavior. No new network, credential, task execution, replay, or feature admission capability.

Four new controlled protocol-double cases: caught fetch loss inside a transaction, fetch loss after SELECT, fetch loss after UPDATE RETURNING, ordinary nonconnection error. Unmodified parent product with final test harness: 3 FAIL / 1 PASS; earlier draft harness 2 FAIL / 2 PASS retained. Candidate four PASS. Worktree 20 R63 + 119 Problem 3 = 139 distinct PASS (both pytest exit 0); not native PostgreSQL or HA evidence. Exact ZIP clean-extract results are reported separately. Native PostgreSQL NOT_RUN / inherited BLOCKED_ENVIRONMENT; full regression NOT_RUN. Preserve every historical FAIL/SKIP/NOT_RUN and unresolved functional boundary. No new requirements, version, phase, schema, migration, acceptance, deployment, or installation. 160 requirements / 15 groups / 11 phases; I1/V19/P121/N19; 1+2+5 PARTIAL stop refactor; 4+6 NOT_STARTED; R8 FROZEN; formal 0/16; Problem 3 PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO; all release flags false.


## 2026-12-12 — Original Problems 4+6: typed existing expectations

Sole exact parent: 871-file Offline-Check-Editor SHA-256 `9b5f39f5e7630b741ea01acc4ed95c097ed15c1a86b5c80c229b63a3b7d792d2`. No new product version, roadmap stage, requirement, acceptance gate or schema.

Actual implementation in `monitor_checks.py` and `web_ux.py`: two parameter-level expectation forms within the existing authorized SQLite offline editor. For existing explicit and unambiguous HTTP rows only, choose an ordinal in saved configuration order, see current numeric expectation (no URL), set HTTP status 100–599 or explicitly clear it. Reject duplicates, implicit defaults, ambiguous legacy rows and parser-truncated configurations. Preserve ordered parsed target identities; do not rewrite other rows. For a single valid existing NTP setting, display numeric limit and update 1–60000 ms with existing parser; blank keeps the current value. Neither typed form adds or retargets a check. Typed edits refuse changed host/type, copy and group replacement; use existing session-bound snapshot, shared preview/save materialization, draft redaction, local inventory transaction and catalog sync. Typed HTTP and NTP request fields are refused on live test path even without editor marker. Existing grouped/legacy behavior, Scheduler, Worker, permissions, Vault and network collection unchanged. No raw URL display, new credentials or execution authority. Historical result rows remain byte/value unchanged in local tests; no retroactive UUID linkage or history rewriting. Ordinal-only selection requires operator knowledge of saved configuration order. Other parameter-level Adapter forms, full history association, cross-process CAS, single execution authority, PostgreSQL catalog, native/live qualification, upgrade/restore and load remain incomplete. Do not interpret these narrow expectation controls as full Problem 6 closure.

Final worktree 32 new + all 56 previous selected tests = 88 distinct PASS (local fixtures and HTTP routes; no native qualification). Exact source clean-extract evidence detached; early overlapping 21 new and 56 prior results retained, not double counted. Native PostgreSQL, browser, full regression NOT_RUN; native formal 0/16; inherited BLOCKED_ENVIRONMENT. Prior migration evidence not rerun. Original requirements 160 / groups 15 / phases 11, I1/V19/P121/N19; Problems 1+2+5 and 3 PARTIAL stop-refactor, 4+6 PARTIAL, R8 FROZEN, Production NO-GO, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Preserve all prior historical FAIL/SKIP/NOT_RUN and original separate handover volumes. No deployment, installation or network execution expansion.

## 2026-12-12 — Original Problems 4+6: offline configuration identity evidence

Exact sole parent: 871-file Typed-Existing-Expectations SHA-256 `c99ee4e25f1605bd2b71908ca6217bd3eb5b2d7f929b39146ff7db6e97d8ea1e`. No new product version, roadmap stage, requirement, acceptance gate, schema or migration.

Actual implementation: existing SQLite inventory transactions now record configuration identity transition receipts in the existing audit table (`monitor_config_identity`). A receipt contains only the validated opaque configuration UUID, check kind, transition, before/after revision and, for rename, destination device name. Actor `system:inventory` describes the subsystem, not an inferred human actor. Create, revise, retire, rename and recreate are distinguishable; unchanged identity/revision produces no receipt. Rename must retain identity metadata and deletion must not retain catalog rows. Audit insertion failure aborts the owned database transaction. Migration does not invent old receipts; no historical observation is updated or attributed by name, target or timestamp. Existing editor displays at most 64 current validated IDs/revisions in opaque-ID order (not endpoint order), with explicit non-attribution of existing sample rows and reference to the existing Audit Trail. Malformed identity metadata is not presented as evidence. Structured save retains operator audit but no longer duplicates raw host into its audit detail. New receipts do not contain raw URL, binding, target or expectation data. No secret access or network execution expansion, no Scheduler or Worker change, and no PostgreSQL model/admission change. Existing credential fields, other audit paths, raw core DB/backups and existing historical content are not globally redacted. Audit entries are subject to existing retention and DB trust, not cryptographic tamper-proof evidence. The manager's archive/Vault operations are not a cross-file atomic transaction. Existing local editor snapshot is not cross-process CAS. Seven other typed adapter forms, actual per-observation UUID linkage, full single setting authority and PostgreSQL catalog remain incomplete. Existing schema and migration semantics unchanged, no retrofit of historical data.

Final worktree: 7 new + all 88 parent selected = 95 distinct pytest PASS; first overlapping 7 PASS retained. Includes actual local SQLite and loopback HTTP fixtures only; no remote acquisition or Vault access in new HTTP test. Real historical UUID attribution is NOT_IMPLEMENTED; native PostgreSQL, real browser, full regression, production upgrade/restore/load NOT_RUN; inherited native formal 0/16, BLOCKED_ENVIRONMENT. Prior migrations not rerun as separate native diagnostics. Original 160/15/11 I1/V19/P121/N19, Problems 1+2+5 and 3 PARTIAL stop-refactoring, 4+6 PARTIAL, R8 FROZEN, Production NO-GO; all release flags false. No deployment, installation or expansion of credentials, network execution, or unqualified entrypoints. Preserve original separate historical handover volumes and all historical FAIL/SKIP/NOT_RUN. This implements configuration lineage, not observation-level provenance.

# 2026-12-12 Taipei — original Problems 4+6: offline configuration write-boundary consistency

**Current continuation; previous sections are historical.** Exact sole parent: 871-file Config-Identity-Evidence SHA-256 `5e18ec0145ee67d9ed1b04fe011820e145ece019174fe461868bfcd90a5102fe`. Original root unchanged. Original 160 requirements / 15 groups / 11 stages, I1/V19/P121/N19, Problems 1+2+5 and 3 PARTIAL stop-refactoring; 4+6 PARTIAL / IMPLEMENTED_TESTING_DEFERRED; R8 FROZEN; native formal 0/16; Production NO-GO; scope_complete=false, full_regression_green=false, release_eligible=false, installation_approved=false. No new product version, requirement, stage, gate, schema, migration, deployment or installation.

Concrete defect: the offline editor checked the session-bound snapshot under a process-local lock before final inventory upsert. An independent SQLite connection could commit a newer same-name edit, a changed copy source, or a colliding copy destination between that check and the inventory write. The exact parent product with only the three new parameterized loopback HTTP test cases failed 3/3 (returned 303 instead of expected 400); this parent diagnostic stopped at the HTTP status assertion and did not independently prove the subsequent history assertions on the parent. In the corrected code, all three return 400 and the independent writer's source/destination, catalog, audit and pre-existing sample rows remain identical. Actual separate Database connections to one scratch SQLite database are used; no external network operation or target acquisition is added.

Implementation: factor the existing snapshot computation into a database-only private helper and reuse it inside existing Inventory.upsert's owned SQLite BEGIN IMMEDIATE transaction, via an internal guard passed by the existing structured editor for same-name and new/copy saves. The snapshot validates the catalog and uses the existing private session HMAC and source identity. New/copy destination must remain absent at the write boundary (create_only); no overwrite on name collision. Existing early read-only preview and local checks remain; no new public entry, execution authority, credential access, query grammar, collection route or scheduling. Stale conflict returns a generic reload error without raw snapshot values. No modification of the identity audit semantics, HTTP/NTP forms, migration, policy retention or frozen prior problems. No historical UUID attribution is fabricated.

Limitations: this protects SQLite core DB writes through the structured same-name/new/copy editor, not all writers or rename (legacy rename includes separate storage effects and remains unqualified), not a distributed/PostgreSQL CAS or cross-file Vault/archive transaction. Existing credential staging/compensation and operator audit remain unchanged, not made atomic with the core transaction. Snapshot checks do not establish historical observation UUID provenance; existing samples untouched. Seven remaining typed forms, single execution authority, historical UUID linkage, PostgreSQL catalog, full browser, production upgrade/restore and full regression remain incomplete/unqualified. Raw stored config and backups remain sensitive. No new execution or credential permissions. Prior migration/native evidence inherited, not rerun.

Final focused source tests: 3 new + all 95 parent selected cases = 98 distinct PASS, 0 FAIL/ERROR/SKIP; first runner invocation was interrupted by tool timeout after four compatibility batches, interrupted partial log retained, remaining batches rerun with complete XML and exit codes. Initial overlapping 3 PASS and parent 3 FAIL preserved; not double counted. Native PostgreSQL/browser/full regression NOT_RUN. Exact independent clean extract and artifact verification recorded separately.


## 2026-12-12 — P0 NET-04 saved-evidence freshness presentation (PARTIAL / NO-GO)

Owner approved P0 implementation from exact Offline-Write-Boundary 871-file SHA-256 3bb074b872d2122fb5029974f2da5aa2f23be7003e29a8391d2c9317ed525b4e. Original Problems 1+2+5, 3, 4+6 remain PARTIAL / owner-approved stop-refactoring. Original 160 requirements / 15 groups / 11 stages, I1/V19/P121/N19, R8 FROZEN, formal native 0/16 and all release flags false remain unchanged. Original NET-04 acceptance: 最後已知路徑標過期並可更新，一小時後不能無聲消失。

Implementation is additive freshness metadata and presentation only for existing scoped saved L3 observations. No new queries, targets, edges, graph resolution, topology data disclosure scope, collection, credentials, dispatch, persistence, refresh/admission, API routes or policy authority. Existing include_stale defaults, RBAC and source selection are unchanged. New freshness_state FRESH/STALE/MIXED reflects aggregated observations; existing representative fresh/confidence fields retain compatibility and do not establish aggregate freshness. Legacy missing aggregate metadata is UNKNOWN in the UI. Reciprocal canvas aggregation propagates mixed/unknown state; connected details, table and canvas carry warning labels; hidden interface and route observation counts and historical-mode warning use existing filter toggle preserving view options. Counts cover rows examined under existing scope, not a guarantee that every row forms a visible edge. No new forwarding or adjacency proof is asserted. Manual no-expiry semantics and original age policy remain unchanged. No retroactive history or refresh changes.

Actual tests: parent final diagnostics 4 FAIL (initial 2 FAIL/2 ERROR due to wrong fixture argument retained); final worktree 4 new + 12 existing focused cases = 16 PASS; exact clean ZIP verification is reported in detached Verification after packaging. Existing 98 PASS per tree from predecessor remain historical, not rerun. No production, native PostgreSQL, native browser, HA, full regression or device tests. NET-04 remains PARTIAL: other sources, all history retention and native collection/refresh qualification are not closed. No additional requirements, phases, version or gates.

Preserve exact predecessor full delivery as a separate volume (<200 MB), plus original handover volumes separately. Do not duplicate nested predecessor into current volume. No deployment/installation.


## 2026-12-12 — original P0 DEP-07/09/11 saved interface policy evidence

Sole direct parent: 872-file NET04-Freshness-Presentation, SHA-256 `6547703c1ecb792ae7fc556831ac6b1b85aefc9f66a386e701146b4df0919f4b`. Owner approved independent defensive management work only. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. New read-only view in existing interface fragment and Sensor Channel detail: current configured Link-state, Throughput/utilization, Error rate and Discard rate selection, current measured directional errors/discards per second (Unknown when unavailable, stale or revision-mismatched). Numeric timing alone is not a threshold. No new rules or runtime authority; saved values/last confirmed status still shown separately. Existing SNMP health summary separates legacy non-typed cumulative counters from measurement-alert count, retains underlying health verdict. Existing Event detail explains marked suppression, confirmed Poll vs documented wire-trap observation, cumulative counts vs evaluated rate, and limits of matching a current Sensor to historical policy/identity. No new evidence queries, historical attribution, event rewrite, or notification delivery proof. Existing event-list expiry housekeeping remains unchanged. UI only, no policy, collector, topology, credential, dispatch, database or Schema change. Original DEP-07/09/11 remain P: full source/vendor/remote policy and lifecycle integration, historical policy binding, legacy execution semantics and real device qualification remain open. Original 160/15/11 I1/V19/P121/N19 retained; prior Problems 1+2+5, 3, 4+6 PARTIAL stop-refactoring; NET-04 unchanged; R8 FROZEN. Seven new local tests and 28 existing selected compatibility cases pass in worktree; final clean-extract receipts are detached. Exact parent seven presentation-contract FAIL (initial five FAIL also retained; later assertions not reached); no claim of actual network failure. Native 0/16, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new product version/stage/requirement/gate, installation, deployment or new network execution. Historical delivery volumes preserved separately, each <200 MB.


## 2026-12-12 — original P0 SEN-03 selected primary presentation

Sole direct parent: 873-file DEP-Interface-Policy-Evidence, SHA-256 `42766ba56d5855e368e88f3a4691b61e68c87cbe592659d3b2fa648fa15e6a4d`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Independent UI-only subgap selected within owner-approved P0 read-only management scope. Existing SensorEngine/API primary_result is authoritative for the selected value; no API, collector, storage, alert, notification, query, topology derivation, credential, policy or historical schema changes. Existing vendor measurement single non-chart cards and detail table show selected primary first, explicit Unknown on unavailable/stale/revision mismatch, preserve numeric zero and Boolean false, and explicitly label original saved scalar separately. Existing chart legends label last plotted scalar (daily: last plotted daily average), display selected primary separately in detailed trends only, no current primary in daily summary; unchanged scalar series, keyboard points, grouping, health verdicts and scope. Actual local HTTP API/SNMP/trends comparison after policy edit and full row equality for four related tables; synthetic data only. Multi-item aggregate cards and historic scalar plots are not reinterpreted as primary channels. Existing legacy scalar fields, all other adapter presentations and notification authority unchanged. SEN-03 remains P; SEN-07 remains P (no new series or comprehensive per-channel grouping). Earlier pending topology/DEP subgaps not evaluated comprehensively in this narrow continuation. No additional topology work selected because current task restricts derivation and collection, not a conclusion of absence of gaps. Original 160/15/11 I1/V19/P121/N19, original priority order unchanged; Problems 1+2+5, 3, 4+6 PARTIAL owner-approved stop-refactoring; NET04 and DEP previous implementations preserved. Work selected tests 24 distinct PASS (6 new, 7 existing Sensor/chart compatibility, 11 previous DEP/NET04 new cases); final clean-extract evidence detached. Parent final 6 FAIL on new presentation assertions; initial six FAIL and unpatched repeat preserved; initial edit script syntax error did not change source. No native/full regression or real browser test. Native 0/16, R8 FROZEN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No product version/stage/requirement/gate, installation, deployment or network execution expansion. History volumes unchanged and separate <200 MB each.


## 2026-12-12 — original P0 OPS-07 / SEN-07 accessible presentation

Sole direct parent: 874-file SEN03-Primary-Presentation, SHA-256 `f853ba767db09e497254c8c1e6130719b561df396ad3fdbe6d93413296f6cc57`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Confirmed independent UI gaps: authenticated console shell lacked a keyboard skip-to-main destination, and plotted telemetry SVG point text truncates long labels with no group-level table of exactly the plotted values. Native skip link and focusable main landmark added; focused link visible using existing theme tokens; scoped focus outlines and long-label wrapping for navigation, heading, account name, chart legend and point table. Native collapsed details above each existing plotted SVG exposes escaped full series labels, same displayed time/day and same displayed values/units (including VPN Up/Down, daily fraction up, zero). Rows come from exactly the existing visible-series point loop; 14-series cap, gaps, sorting, historical scalar/current primary distinction, original chart/legend/keyboard points, query scope, source selection, daily averaging, and fallback current point behavior unchanged. A plotted current fallback is not claimed to be saved historical evidence. No new queries, storage, chart data, series, collector, topology derivation, policy, credential, notification, permissions, execution or schema changes. Details table is server-rendered (payload/DOM grows proportionally to already plotted points); native keyboard expand and focusable bounded scrolling; no new JS handlers, dependencies or API. Actual local HTTP GET with synthetic saved CPU evidence, no poll, four related DB tables row-identical. Final selected parent diagnostic 5 FAIL on new markup assertions; earlier 4 FAIL and 4 PASS retained. Worktree selected 30 distinct PASS (5 new + 8 navigation/chart compatibility + 17 previous P0 added tests); initial prior batch interrupted by tool timeout and rerun without counting partial progress. Actual Chromium offline set_content checks on local rendered shell plus synthetic chart at 1280/390 and light/dark (4 combinations); first Tab and Enter focus main, full point rows and label, scroll container bounds, keyboard expansion and pointer close. Browser navigation was blocked by administrator; detached offline run sets theme attribute manually, not theme-switch persistence, live authentication, real mobile device, or browser qualification. Exact extract evidence detached. OPS-07 and SEN-07 remain PARTIAL; no all-page accessibility, no comprehensive adapter group coverage or full history identity qualification. Earlier pending P0 topology/DEP gaps not exhaustively reviewed or closed. Original 160/15/11 I1/V19/P121/N19, original priority ordering unchanged; Problems 1+2+5, 3 and 4+6 PARTIAL owner-approved stop-refactoring. Prior NET04/DEP/SEN03 functionality retained. No native/full regression, deployment, install, new product version, requirement, stage or gate. R8 FROZEN, native 0/16, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Preserve seven exact older volumes separately, each <200 MB.


## 2026-12-12 — original P0 NET-11 visible diagram print and bounded convergence

Sole direct parent: 875-file OPS07-SEN07-Accessible-Presentation, SHA-256 `9a36b8581228c65b8df4517950dc9098229f13f8a32d940cc21577bec7db5759`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Independent functional gap confirmed: existing physical, L3 and combined diagrams support browser-local layout, pan/zoom and evidence legends, but no dedicated diagram print action. Added one user-triggered native browser print button on those existing authorized pages, scoped print-only styling of existing diagram panel and existing legend, paper-light palette (including dark theme root background), restricted saved-evidence caption, reentry guard, afterprint/error cleanup. No server request, new route, query, data source, export format parser, graph derivation, device or credential access, saved layout or topology state mutation. Current viewport/pan/zoom retained; elements may be clipped, not a full graph or sanitized evidence export; existing diagram labels may contain restricted data. No hidden detail tables or other operation panels in paper view. No change to ordinary page printing when dedicated print mode is inactive. Actual scratch HTTP tests for three views and unrelated page, no device connect and inventory rows unchanged. Final exact parent diagnostic uses isolated tree with only identical new test and absolute import paths: 3 FAIL at missing print control and 1 existing compatibility PASS; an intermediate external-path pytest selected wrong product imports (4 PASS), explicitly excluded, retained. Final work selected 29 distinct PASS (4 new, 7 topology compatibility incl. 4 prior NET04, 18 prior P0 presentation); no full regression. Offline Chromium set_content of actual local GET using saved synthetic data, aborts all requests; three views x two themes, actual headless print-to-PDF one page each, dialog stubbed, verified print media visibility, caption/legend, no unrelated panels, preserved zoom/geometry, afterprint and thrown-print cleanup. Initial fixture assignment invoked replacement function prematurely; traced and corrected. Intermediate PDF output showed dark page margin; scoped root print palette fixed and final visual check passed. Existing localStorage denied in opaque offline browser document (logged); no storage persistence qualification. Native interactive print dialog, actual printer, real browser login, arbitrary large layouts, PDF metadata redaction and complete editable diagram exports not qualified. No full/native regression. NET-11 remains PARTIAL.

### Original seven P0 candidate residual review (not a full semantic audit)
- NET-01: `web_ui.render_topology_page` already presents observed LLDP/CDP separately from inferred reachability, raw resolution states. Full vendor/cross-site physical identity requires other source contracts; no new mapping or derivation.
- NET-02: `_render_l3_topology_page` and physical view already expose separate tabs/legends and optional FDB reachability; no independently confirmed further display defect selected. Full layer/source/site consistency remains unclosed.
- NET-03: existing L3 evidence and unresolved/ambiguous tables already expose saved VRF, next hop, origin and proof; remaining vendor and historical authority not modified.
- NET-05: `web_endpoint_ports.port_filter_panel` states transit observations remain saved and other ports are possible locations, not direct proof, with existing bounded manual controls; full cross-site identity/coverage not closed.
- NET-11: local layout remains separate from evidence; new paper view covers visible diagram only. Full export, scalable multi-page layout and native qualification remain PARTIAL.
- DEP-08: manual selection exists, full WAN/LAG/LLDP/CDP recommendation and review workflow not implemented here; no new topology-derived recommendations or policy admission.
- DEP-10: `operational_events._summarize_link_flap` already records bounded non-notifying reported-transition summary, not physical proof; full convergence would change event/notification authority, no such change authorized.

P0 14 independent candidate rows remain PARTIAL: eight have scoped implemented subgaps across this and previous deliveries (NET04, DEP07/09/11, SEN03/07, OPS07, NET11); other six reviewed here remain incomplete. This review selects no further bounded independent modification in this scope, not proof of absence. Original P0 42 rows: 14 candidate, 10 held, 11 stop-refactoring overlap, 7 validation/implemented or platform qualification; unchanged priority. Original 160/15/11 I1/V19/P121/N19, Problems 1+2+5, 3 and 4+6 PARTIAL owner-approved stop-refactoring. Previous NET04/DEP/SEN03/SEN07/OPS07 functionality preserved. R8 FROZEN, formal native 0/16, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No deployment/install, new product version, phase, requirement or acceptance gate. Eight exact historical volumes retained separately, all <200 MB. Stop P0 convergence at this candidate pending owner direction.


## 2026-12-12 — P1 CFG-03 / CFG-04 saved evidence management (PARTIAL / NO-GO)

Owner approved bounded implementation from exact 876-file NET11-Visible-Diagram-Print SHA-256 e986d84d7a005110b144f7cb949da5c047673345dedc46bb44fc8e0baad1a11c, following P1 Independent Management Scope Review. Original P0 and Problems 1+2+5, 3, 4+6 remain PARTIAL / owner-approved stop-refactoring. Original 160 requirements / 15 groups / 11 stages and I1/V19/P121/N19 classifications unchanged; R8 FROZEN, native 0/16, full regression NOT_RUN, release and installation approval false. CFG-03 acceptance: 三種設備用適當證據，沒資料不能 Pass。 CFG-04 acceptance: 例外、基準來源、差異和影響可查。

Saved compliance management only: derive per-device display counts from existing saved rows (legacy absent scored field retains the original scored default), distinguish scored pass/fail/unknown/not_applicable and unscored rows, reject inconsistent/malformed counts for positive interpretation, require at least one scored pass and no known fail/unknown/inconsistency for Passed. Known fail takes precedence. Zero scored results are Not evaluated; skipped records retain a neutral no-config/no-results meaning. Summary denominator explicitly includes every saved device record and is not the original recorded compliant_devices denominator. Historical SQL counts separately labelled; saved report, original counts, standard/run timestamp and original rule evidence unchanged. Dashboard uses the same saved interpretation, no new audit, no new rule, no changes to evaluate_fleet, POST, CLI or raw compliance API. Passing saved checks is not complete standard or live-device compliance. No historical rewrite, no added data scope.

Saved baseline management only: separate NOT_BASELINED, UNAVAILABLE, IN_SYNC and DRIFTED states. Use existing selected baseline stamp/time and the current saved config; both nonempty texts must match their recorded hashes and metadata selection must remain unchanged across the read. Missing snapshot/current, blank evidence or hash mismatch is unavailable, never in sync. Device detail, Devices list and existing bounded dashboard scan use this management interpretation; original comparison APIs, baseline writes, archive retention, desired-state evaluation/apply and operational authority unchanged. Existing diff remains only for verified differing saved texts; existing permission for existing remediation UI remains unchanged and no execution is added. This is local saved-evidence consistency, not a cryptographic attestation or cross-process atomic snapshot. Original archive read methods may create the existing device directory and retain their pre-existing path semantics; this is not a full archive corruption or integrity redesign. No new queries, external sources, credential, collection, dispatch, network operation or API. No production changes.

Actual focused tests: exact parent final 14 FAIL, initial 10 FAIL retained; initial worktree 10 PASS retained, final worktree 14 new + 33 existing = 47 PASS. Parent failures include missing new display contracts, not proof all old valid comparisons are incorrect. Scratch SQLite, synthetic archived text, actual local viewer GET; no audit execution, device I/O or settings operation. Saved report rows and fixture archive file bytes unchanged. Exact clean extraction verification will be recorded in detached Verification. Native PostgreSQL/HA/real-device/browser/full regression NOT_RUN. CFG-03/04 remain PARTIAL; full three-type evidence coverage, historical evaluator/CLI/API semantics, desired-state exception and impact authority, native and production qualification remain open. Preserve all nine exact prior volumes, each <200 MB, plus P1 review files. No new requirement, phase, product version, schema, migration or gate.

## 2026-12-12 — original P1 SLA-09 Unicode and saved-report completeness

Sole direct parent: 877-file CFG03-CFG04-Saved-Evidence SHA-256 `36753e5043544af003c0584d8ea3c7202f62fc40eb17c4e0e0a82992b7d4541f`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Original 160/15/11, I1/V19/P121/N19, R8 FROZEN, P0 and Problems 1+2+5, 3, 4+6 owner-approved PARTIAL stop-refactoring remain unchanged; CFG-03/04 retained. Original SLA-09 acceptance (mark retention clipping, never extend retention) preserved.

Confirmed exact parent escaped printable Unicode rather than rendering it. Existing ASCII PDF 1.4 writer and scheduled TEXT/digest/download contract retained. ASCII and original middle-dot separator continue using Courier/WinAnsi without optional dependencies. Reports containing other supported Unicode render their body using Noto Sans CJK TC CFF outlines from fixed OS-provisioned font paths via optional fontTools, Type3 glyph procedures with per-glyph bounds and ToUnicode maps, measured wrapping and existing page/byte limits. No font file, executable helper, download, or user-controlled font path. Local font face metadata: Noto Sans CJK TC, copyright 2014–2021 Adobe, SIL OFL 1.1, fsType=0; installed OS license explicitly allows document embedding. fontTools 4.63.0 tested. No standalone font files distributed. Complex-script shaping, bidirectional text, combining marks, unsupported glyphs, other font formats and missing prerequisite fail closed to a controlled ValueError; CSV/HTML alternatives remain. No all-Unicode claim, no native packaging or all-viewer qualification. This is a source-only candidate; provision trusted host prerequisites independently before Unicode PDF use.

Common existing rows and original 26 CSV columns remain unchanged, including original formula-prefix protection and empty values. HTML and PDF add same row-derived retention flag (True/False/Not reported), counts of metric rows with positive unknown seconds, truncated Down lists, incomplete observed Down rows and uncontracted intervals. No new calculation of SLA or time denominators; no complete-history verdict; CSV retains raw flags and rows, not extra summary records. No schedule, contract, retention, database, API, credentials, network, monitoring, or other authority changes. Existing scheduled PDF ASCII bytes still stored in TEXT and verified by SHA-256; tests exercise existing local schedule with synthetic Unicode data. Existing reports are not rewritten.

Exact parent new cases 7 FAIL; initial direct PDF escape diagnostic failed as expected. Intermediate work failures (old escape expectation; mixed-font extraction order; HTML style nonce changed scheduled download bytes) retained; changed the obsolete Unicode assertion without relaxing literal safety or existing bounds, used consistent Unicode body and removed unnecessary style rather than change CSP. Final worktree 24 SLA cases (7 new, 17 existing) and 14 prior CFG cases = 38 distinct PASS, no new real network operations; exact clean extraction results in detached verification. Actual synthetic three-page PDF, HTML and CSV with 9 rows and 133 populated fields matched the same saved report (Poppler raw extraction in source order, whitespace/page-header normalization only), PDFium extraction, Poppler and PDFium renders inspected. No full regression, native PostgreSQL, OS package/install, real device, real browser or production qualification. Formal native 0/16, scope_complete/full_regression_green/installation_approved/release_eligible false. Preserve all ten exact prior delivery volumes separately, each <200 MB. No product version, schema, migration, requirement, phase or gate added. SLA-09 remains PARTIAL.


## 2026-12-13 — DEP-01/06 direct Sensor rule review (local management)

Owner-authorized continuation from sole 932-file FLW11-Saved-Traffic-Health, SHA-256 `7951fd79938ebc8438023d8e04831243c1fbe6fbfa4eae2ea29450f312efa024`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Original 160 requirements, 15 groups, 11 phases, I1/V19/P121/N19 and original A41/B76/F22/V19/Q1/I1 classifications are unchanged. This is a bounded DEP-01/06 management increment, not a new requirement or phase.

Source review: the existing SensorDependencies implements UUID direct rules, same authoritative scope, typed master availability, AND/OR, graph bounds, optimistic revision, saved BLOCKED/WAIT/CLEAR, and recovery requiring a fresh dependent sample. Existing explicit rules table showed all rules and current expression but no exact direct reverse lookup or displayed revision/phase transition/deadline. DEP-01/06 subgap selected; DEP-02 alert execution and broad adapter/remote recovery remain open. DEP-03/04/05 original V remains provisional (selected local verification only). DEP-07/08/09/10/11 existing interface policy, selected link, Poll/Trap, bounded flap and rates/presentation retained; full vendor/remote policy, recommendations, historical attribution and convergence remain open. No new acquisition, alert, suppression, publication, scheduling, graph inference, or execution authority; no capacity research.

Implementation: `web_dependencies.py` only, existing authenticated `/dependencies` and same bounded `SensorDependencies.list()` (existing MAX_RULES+1 retrieval). `sensor_rule_uuid` exact saved UUID match in child or master membership, separate counts of direct rules within loaded list, no name/prefix/recursive lookup, malformed nonempty duplicate/overlong/NUL filter refuses to show matches; empty filter retains existing all-rule view. Existing Sensor UUID lookup links to direct review. Missing old master UUID remains queryable without rebinding; existing viewer/edit permission and CSRF unchanged. Rule revision, saved phase transition time and WAIT deadline displayed from same saved row, UTC, invalid timestamp Unknown, initial CLEAR/zero transition explicitly not observed, no deadline outside WAIT. Current expression uses existing master_states; never call decision from GET, no new query/data acquisition or write, no claim of atomic read snapshot, continuous suppression, actual recovery, SLA exclusion or readiness. Existing latest-100 global history and first-500 Sensor lookup unchanged; filter applies only to explicit-rule table. No new API, schema, collector, dispatch, retention, notification, policy, topology or version change.

Verification: parent 932/932 manifest, 6/6 detached and 56/56 current Evidence SHA, CRC. Preliminary work tests 14 new + 29 direct/recovery + 30 graph/presentation = 73 PASS, no fail/error/skip. Two attempted parent diagnostics are retained but invalid/ambiguous (nested historical checksum resolution error, failed cwd admission, later separate-process origin check inadequate); excluded. Corrected exact parent same-process origin and Console implementation check with detached new tests: 3 expected feature-contract FAIL, 11 deselected, no claim of a prior runtime defect. Final exact source and clean-extract test receipts and identity are detached; prior FLW11 evidence and all historical failures/unknowns remain unchanged. No product test pass transferred across source identities. Native 0/16, full regression NOT_RUN; no actual devices, native PG/HA, browser or deployment qualification. Scope_complete, full_regression_green, installation_approved, release_eligible all false.

INV-03/05 real-observation residual and NOC-09 DEFERRED_OWNER, R03 DEFERRED, R06 OPEN, R8 FROZEN, CFG-02 DEFERRED, prior Problems 1+2+5/3/4+6 restrictions and P0 stop-refactoring retained; Gemini SLA01-08/NOC03/08 BLOCKED_ENVIRONMENT. No deployment, installation, RPM, Git or release action. Next: owner-authorized independent existing-authority core gaps only; do not repeat this review increment or reopen freezes. Additional authority requires explicit owner approval. If no admissible substantive gap, no new candidate.


## 2026-12-13 — DEP-08 saved interface link policy review (local management)

Owner-authorized continuation from sole 933-file DEP01-06 Direct Rule Review, SHA-256 `4d85813ab110704a2a3602241d042e5cf8a3bb1f1e68f5bc2ba2fcd3c3e69b99`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Original 160/15/11 and I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 are unchanged. No new requirement or phase. Parent exact 933/933 file hash/size/mode, detached 6/6, parent Evidence 45/45 and archived work/clean 73 distinct matching PASS each with six exit-0 batches reverified; prior test outcomes are historical, not transferred.

DEP-08 manual link selection already exists in existing channel settings, `manage_devices`, CSRF, optimistic revision, and the presence of `oper` in saved limits; numerical limits remain independent. Confirmed absence of device-level saved link-policy roster in the parent SNMP/interface view. This bounded increment adds a read-only review panel in the existing managed device and SNMP views through `web.py` and `web_channels.py`: one existing `channels.list(device=device, limit=500)` call, all Sensor types in the bounded subset, exact `interface.status` only, saved resource/ifIndex, Selected versus Collect only from the same existing `oper` membership, revision and link to existing UUID policy detail. Counts describe only the displayed subset; at the cap additional Sensors may exist; no Sensor is not collect-only. Retained Sensor rows may be viewed even when no interface inventory remains. No current physical identity, recommended port, active alarm, historical receipt, complete coverage or atomic snapshot claim. No name/WAN/LAG/LLDP/CDP inference, no automatic adoption, no additional policy action, no changes to the existing edit form, RBAC/CSRF, persistence, alert evaluation, polling, suppression or recovery authority. Empty inventory explanatory text kept distinct from count-proven zero. No new routes, data source, collection, schema, scheduling, execution, or capacity research.

Verification: preliminary eight new cases passed; additional two cases authored for raw inventory without a Sensor and existing viewer detail authority. Exact parent detached diagnostic 3 expected failures (missing new panel, IndexError in test extraction), 7 deselected, exit 1; no prior production defect inferred. Final exact source/clean-extract results and full original test receipts are detached; all preliminary and parent failure receipts retained. Local fixture SQLite and loopback HTTP only; no actual equipment, browser, PostgreSQL/HA, native or full regression qualification. Original DEP-08 remains P/A, PARTIAL; topology-derived recommendations, complete review, historical identity and vendor/remote convergence remain open and are not authorized by this work. Previous DEP-01/06 increment retained, DEP-03/04/05 V remains provisional. All historic failures, missing/damaged evidence and original requirement records preserved; no prior test transferred.

INV-03/05 residual and NOC-09 DEFERRED_OWNER, R03 DEFERRED, R06 OPEN, R8 FROZEN, CFG-02 DEFERRED; Problems 1+2+5/3/4+6 and P0 stop-refactoring remain, Gemini SLA01-08/NOC03/08 BLOCKED_ENVIRONMENT. Native 0/16; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No deployment, installation, RPM, Git or version change. Next owner-authorized independent existing-authority gap only, do not repeat the present increment. Additional authority requires separate approval; no substantive admissible gap means no new candidate.


## 2026-12-13 — DEP-09 detached exact-source core review (NO NEW CANDIDATE)

# DEP-09 core integration review — NO NEW CANDIDATE / PARTIAL / NO-GO

## Exact baseline and decision
Sole development baseline remains 934-file DEP08-Saved-Link-Policy-Review, SHA-256 `603e28e3ce54c3b3556063cf6cf1184cee33827482cb2e72a1c7086d0d25aa04`. Exact ZIP CRC, detached 6/6, source manifest 934/934 (hash/size/mode), prior Evidence 46/46, archived JUnit 76 distinct PASS each and matching outcomes/exit 0 were rechecked. No new candidate, no code/test edits in either exact tree, no replacement source, no new stage. Original archive remains unchanged. This is an owner-authorized scoped continuation/review, not proof that all remaining requirements lack a qualifying implementation.

## Source review and scope decision
Original DEP-09 P/A remains PARTIAL: same-interface suppression, severity and recovery are not universally unified. `interface_channels.py` has explicit selection and revision/current observation gating; typed Poll drives canonical alert lifecycle. `snmp_trap.py` retains observations, existing debounced repoll and existing selected confirmed observation requirements. `operational_events.py` has separate confirmed Poll/hold pathways and bounded flap summary; `operational_alerts.py` preserves legacy generic event lifecycle and current notification gating; `db.py` keeps sensor-backed and generic event identity separate. Central Poll and post-Trap suppression checks are not identical; complete convergence needs a separately reviewed authority/identity contract, not a cosmetic shared helper. No change to existing admission, suppression, alert, recovery, notification, legacy or remote behavior. DEP-07 collect-only, DEP-08 manual selection/review, DEP-10 confirmation/quiet period/bounded flap and DEP-11 rate/unknown protections are already implemented subcontracts. Broader vendor/remote/historical identity and lifecycle convergence, flap aggregation and legacy rate integration remain open. DEP-01/06 prior review retained; DEP-02 broad suppression and DEP-03/04/05 provisional validation unchanged. No further independent core increment confirmed within this scoped review; no management page churn, speculative refactor, capacity research or new authority. Not a comprehensive audit of all 160 requirements.

## Actual exact-source testing
Two independent extractions of the same ZIP, explicit in-process NetConfig module and test origin checks, bytecode/cache disabled. Local pytest with scratch SQLite, loopback HTTP, synthetic observations and mocked acquisition/delivery as applicable. Each tree: policy (test_parity02_poll_flap_policy and test_parity02_link_policy_budget) 45 PASS exit 0; interface/conditions (test_interface_channels and test_channel_conditions) 56 PASS + 1 FAIL exit 1; NI3/NI4 lifecycle 16 PASS exit 0. Totals each: 118 distinct IDs, 117 PASS, 1 FAIL, 0 ERROR/SKIP; exact identical outcomes across trees. Four of six exact batches exit 0. Failure `tests/test_channel_conditions.py::test_confirmed_state_drives_real_alert_open_and_recovery` is observed on both untouched trees, raises ValueError: Ping RTT measurements are incomplete or inconsistent. Existing test modifies only average latency while old fixture minimum/maximum and scalar value remain inconsistent. Detached diagnostic reproduces original assertions with internally consistent synthetic parser input; 1 PASS in each tree, both exit 0; diagnostic test is outside the exact archive, excluded from exact counts, does not waive the original failure or prove native behavior. No product validator weakening. Recommend repairing original fixture at the next authorized substantive candidate while retaining these original FAIL receipts. Original test and all other files remain byte/mode identical, 934/934 each. Original historical failure and missing/damaged evidence remain open; no qualification credit transfer. No formal native/full regression, no real device, no new collection/probe, PostgreSQL/HA, browser qualification, installation, deployment, Git, RPM, or version change.

## Governance
Original 160 requirements, 15 groups, 11 phases, original I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. INV-03/05 residual and NOC-09 DEFERRED_OWNER; R03 DEFERRED; R06 OPEN; R8 FROZEN; CFG-02 DEFERRED; Problems 1+2+5/3/4+6 and P0 stop-refactoring retained; Gemini ten tasks BLOCKED_ENVIRONMENT. Formal native 0/16, full regression NOT_RUN. scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. Production NO-GO / IMPLEMENTED_TESTING_DEFERRED. No automatic advancement. Additional authority requires owner approval. Full five documents supplied as detached append-only review copies, not a new canonical source or replacement for the exact parent; merge their review record only at an authorized future candidate. Keep the original archive and historical receipts.


## 2026-12-13 — FLW-04 current ranking CSV and DEP09 fixture correction (PARTIAL / NO-GO)

Owner-authorized independent original FLW-04 P1 / P/A increment; sole exact direct parent is 934-file DEP08-Saved-Link-Policy-Review SHA-256 `603e28e3ce54c3b3556063cf6cf1184cee33827482cb2e72a1c7086d0d25aa04`. Original acceptance: “已有時段、篩選、圖與匯出。” Original 160 requirements, 15 groups, 11 phases, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. The five full DEP09 detached review documents are incorporated byte-for-byte before this entry; its original work/clean 117 PASS + 1 FAIL each, diagnostic 1 PASS each excluded, and original complete evidence remain historical, not waived or carried forward as new PASS. Exact review evidence ZIP SHA-256 `2a5003b6b20623728d2acf5bd4dabfd6e8f07fe1c3c3235efba9858f46cdad88` retained with new detached delivery.

Source inspection: existing traffic rankings, filters, plots and FLW-05 daily coverage/FLW-11 saved comparisons already exist. The existing four ranking views lacked an explicit same-result CSV download with scope. Implemented only `web_traffic.py`: serialize the already-returned ordered top-50 rows for sources, destinations, services and connections, with requested/filter/exporter scope, actual time window and rate grid, storage source, saved query cap/truncation, ring incompleteness and error flags (no raw diagnostic strings), ranking count/cap and explicit unknown capture completeness and inferred role basis. Empty results use a scope-only row with blank metrics. Exact integer digits serialized before JavaScript; import as text in spreadsheets to avoid spreadsheet rounding. Formula-prefix protection reuses existing `_csv_cell`; JSON/HTML escaped payload; existing delegated UI event creates a local Blob download, with fixed filename and no extra fetch, no new server route or role, no raw records or other hidden identity columns, no external publication. Exporters, raw and daily views are unchanged. Names/labels displayed in the HTML are not all exported: CSV contains the bounded ranking data and scope, not a full evidence or identity export. Existing analysis, DNS behavior, retention and query limits unchanged; no new collection, inference, execution or persistence authority. Browser native download and real PostgreSQL capture completeness remain NOT_RUN. Long-duration full aggregation, all exporter identity, sampling and native qualification remain open; FLW-04 remains PARTIAL.

Test-only fix in `tests/test_channel_conditions.py`: use consistent synthetic Ping parser input, preserving all original timing, alert and recovery assertions. No change to product validation. Preserve exact previous FAIL receipts from DEP09, not retroactively PASS. Nine new scoped tests in `tests/test_flw04_ranking_csv.py`; preseal 31 PASS (new nine plus 22 Channel conditions), exit 0. Final exact source and independently extracted verification, test IDs, exit codes and any failures are detached authoritative evidence. No full regression or native qualification implied. No new version, schema, requirement, phase, Git, RPM, deployment or device operation.

INV-03/05 residual and NOC-09 DEFERRED_OWNER; R03 DEFERRED; R06 OPEN; R8 FROZEN; CFG-02 DEFERRED; original Problems 1+2+5/3/4+6 and P0 stop-refactoring retained; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. Formal native 0/16, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Production NO-GO / IMPLEMENTED_TESTING_DEFERRED. Preserve prior failures, missing/damaged evidence and original catalog. Further implementation requires existing authority or new explicit owner authorization; avoid repeated DEP or presentation micro-deliveries and capacity research.


## 2026-12-13 — NET-11 selected-diagram SVG export and storage warning test contract (PARTIAL / NO-GO)

Sole direct parent: 935-file FLW04-Ranking-CSV SHA-256 `b03e58a05d4e1defd0f1976686b5128e39da47d5bb6944d906b8058f52e47662`. Original NET-11 P0/P/A acceptance: “保存位置與網路證據分開，匯出能實際用作網路圖。” Owner-authorized independent original functional gap, not reopening original P0 or Problems 1+2+5/3/4+6 stop-refactoring. Previous visible paper print is unchanged; actual portable SVG export was absent. Review original 160-item index, 15 groups, 11 stages, historical I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 without changing them.

Implementation: existing authorized physical/L3/combined diagram only. Explicit local download of static self-contained SVG, with the selected rendered diagram's node, line, label and legend geometry; preserve relative browser-local arrangement without viewport pan/zoom clipping. Fixed light export palette and evidence/freshness legend, selected scope and sensitivity warning. New SVG constructed from allow-listed elements, classes, finite numeric geometry and escaped text, never serialize interactive DOM, titles/tooltips, data attributes, hidden evidence tables, links, event handlers, page styles or credentials. 10,000 immediate diagram element, 4 MiB serialized file and 100,000 coordinate-span limits are local refusal safeguards, not throughput/capacity qualification. Empty diagram explicitly does not prove no links. Unsupported/invalid/oversized geometry refuses rather than silently dropping content. Fixed filename; local Blob download and object URL cleanup, no new route, role, data access, collector, query, probe, topology inference, external publication, schema, runtime or execution authority. Existing stored local layout is not changed and remains separate from network evidence. Diagram labels may contain sensitive network information; export is not an anonymized or complete evidence archive. Cross-viewer fonts, very large diagrams, true interactive login/CSP and native qualification remain open. NET-11 remains PARTIAL; prior NET11 paper view retained.

Test-only repair in tests/test_netflow_traffic_analytics.py: previous exact source and clean 224 PASS + 1 FAIL each and exact-parent reproduction remain historical, not retroactively PASS. Updated the obsolete write-error and loss wording contracts to current product statements: buffered records may remain; rejected/expired counts indicate incomplete history; write errors are status rather than a lost-record count; zero counters do not establish completeness. Retain unconfigured/failed/read/write/permission and raw diagnostic redaction assertions; add zero-rejection negative check. Product traffic code unchanged. Prior Evidence ZIP SHA-256 `4a42148a365834fe2c7a9a3f13a9adfd543d1032e8a3ae7c0b07759aade3a97c` retained verbatim in detached evidence with original receipts and embedded DEP09 evidence. Initial local test exposed a second obsolete loss wording assertion, retained before correction. Original Ping fix and FLW04 retained.

Four new HTTP contract tests; local actual Chromium diagnostic on synthetic authenticated Python HTTP response rendered offline, no browser network access. Browser live loopback navigation blocked by environment; opaque-origin localStorage diagnostic errors retained and not counted as native login/layout-persistence/CSP verification. Final sealed-source and independent extraction exact test outcomes are detached evidence. No full regression, no actual device, PostgreSQL/HA, installation, deployment, Git, RPM, native qualification or version/phase/schema/requirement change. Preserve all historical failures/skips/missing/damaged evidence.

INV-03/05 residual and NOC-09 DEFERRED_OWNER; R03 DEFERRED; R06 OPEN; R8 FROZEN; CFG-02 DEFERRED; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. Original P0 and Problems 1+2+5/3/4+6 stop-refactoring retained. Formal native 0/16, full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Production NO-GO / IMPLEMENTED_TESTING_DEFERRED. Additional authority requires explicit approval. No repeat DEP/FLW04/NET11 presentation micro-deliveries; select only genuine independent remaining core gaps or report no qualifying candidate.


## 2026-12-13 — NTF-03 configured notification route review (PARTIAL / NO-GO)

Sole direct parent: 936-file NET11-Selected-Diagram-SVG SHA-256 `0a965404df0e1d46ffaae970e4392be0f901b2316021f946a264949e0cdaed7c`. Original NTF-03 P1/P/A acceptance “重複間隔、升級及停止條件可設定。” Original catalog and 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 remain unchanged. Source inspection found the existing admin notification policy preview already displays current SMTP opening route, first escalation interval and field sources, but not a full configured SMTP/independent HTTPS stage plan with offsets and destinations. This is an independent read-only policy-review increment, not a new notification executor, policy editor, management role, topology/probe/data-acquisition authority or a reopening of frozen Problems 1+2+5/3/4+6. Other A/N items already have partial implementations or require wider authority; this is not a full re-audit of all 160 rows or a declaration that other gaps are absent. No repeated DEP/FLW04/NET11 micro-deliveries.

Implementation: existing settings-role and Alerts-workspace guarded `/notification-policy?id=` page, existing effective-policy snapshot/route/alert/latest-opening result, no new database queries or routes. Reuse existing local HTTPS environment parsers only; current SMTP/companion, independent fixed alias and independent @policy modes differentiated. For current configuration of a new opening, table shows opening, reminders, three escalation levels and recovery; independent HTTPS-specific offsets only in @policy mode with explicit offsets; exact/default configured alias names, ordinary SMTP offsets/recipients, disabled stages, field origins, current alert state and latest retained opening ID/state. SMTP scheduled future recipients not predicted. Existing opening SMTP preview explicitly labeled SMTP only. Invalid/unavailable HTTPS configuration refuses route table, no guessed alternative or raw configuration error disclosure. This review does not validate endpoint readiness, credentials, host reachability or historical marker/receipt authority, does not read Vault secrets/proofs, compute future due times, infer historical route, enqueue, send, mutate settings, or change any runtime notification decision. Historical admitted records remain authoritative. Field origins describe the effective values, not proof of delivery or an atomic snapshot of OS configuration. Acknowledgement/resolution, current firing evidence, maintenance, pauses, dependencies, predecessor receipts and pending-work/authority checks remain in existing engine. Latest opening status is retained state only, not independent delivery verification. Configuration may change after viewing. Existing web editor, schedules and notification history remain unchanged. Full graphical route editor, all source scopes, delivery/native/HA remain open. NTF-03 remains PARTIAL.

Ten new HTTP tests (initial seven PASS and final preseal ten PASS; not additive) verify modes, offsets, default aliases, exact scope binding and stale binding fallback, disabled settings, Viewer refusal, policy off, invalid transport metadata redaction, historical admitted opening separation and companion behavior, with synthetic local SQLite/HTTP, no external sends; new review tested against endpoint access/queue/send tripwires and seven relevant DB tables' equality. Final exact candidate/independent clean extract selected results, identities, exits, any failures and prior original historical receipts are detached authoritative evidence; preseal not counted again. The parent Evidence SHA-256 `5e4578c99b6003edbd565bfc9ffed2c6fae5738d98b5dd21712e3e48698d4948` retained verbatim with its historical nested FLW04/DEP09 evidence. No prior PASS transferred. Native/full regression NOT_RUN; no actual notification/provider/device, PostgreSQL/HA, installation, deployment, Git, RPM, schema or version change. Preserve all historical failures, skipped, missing and damaged evidence.

INV-03/05 residual and NOC-09 DEFERRED_OWNER; R03 DEFERRED; R06 OPEN; R8 FROZEN; CFG-02 DEFERRED; P0 stop-refactoring and Problems 1+2+5/3/4+6 retained; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. Formal native 0/16, full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Production NO-GO / IMPLEMENTED_TESTING_DEFERRED. Additional authority requires owner approval; no capacity study or automatic advancement.


## 2026-12-13 — FLW-02 offline IPFIX fixed-width subset (PARTIAL / NO-GO)

Sole direct parent: 937-file NTF03-Configured-Route-Review SHA-256 `a3024c844c184b3d8d2aaa473d57c342b6894a7a838983feb4d1ffe86d8fcc64`. Original FLW-02 P1/N/A, title “IPFIX／sFlow／其他方言”, acceptance “各協定有封包驗證，不因 UDP listener 存在就算支援。” The retained original 160-row index and historical priority ledger were checked against PRODUCT_CAPABILITIES.json, exact original title, ID, group, order, acceptance and classifications/dispositions. Original Catalog SHA-256 a10056d2457d00eaf8a25fd0731d21ea2c6fceec0bd427fde5a57b70ff4a01d9; 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. Selected the explicitly listed independent offline-format gap in original priority block 4. Existing NetflowParser explicitly ignores v10 and other versions. No repeated DEP/FLW04/NET11/NTF03 UI work. No claim that all other 160 rows have been comprehensively re-audited.

Implementation: `opt/netconfig/netconfig/ipfix_offline.py`, pure standard-library offline decoder for complete caller-supplied IPFIX message bytes. API `OfflineIPFIXDecoder().decode(message_bytes)` returns frozen IPFIXMessage metadata and tuple of IPFIXRecord(template_id, fields). One sequential decoder instance per explicitly known exporter transport session, template isolation by observation domain and template ID. Exact header length/version, bounded regular Template and Data Sets, fixed-width nine standard Information Elements: octetDeltaCount, packetDeltaCount, protocolIdentifier, source/destinationTransportPort, source/destinationIPv4Address, source/destinationIPv6Address. Supports reduced-size unsigned integers, full 64-bit counters, exact address fields, raw export time/sequence/domain, preserves explicit zeros and omits missing fields. Never infers exporter identity, flow direction, application, sampling, timestamps of individual flows, loss or coverage. Strict subset of RFC 7011/7012, reference https://www.rfc-editor.org/rfc/rfc7011.html and https://www.iana.org/assignments/ipfix. Fixed message size 16–65535 bytes, 128 cached templates per decoder, 32 field limit (nine supported unique IEs), 4096 decoded records per message. These are defensive rejection bounds, not capacity evidence. Reject unsupported set types, unknown or enterprise IEs, variable-length fields, duplicates, malformed lengths, unsupported padding, missing templates, withdrawal and changed template definitions. Only identical template refresh supported. Each message commits template state only after full decode; on any IPFIXDecodeError invalidate decoder, retain prior internal state without allowing further decoding. New decoder and known templates required after error, capture gap or session change. No automatic gap detection, ordering enforcement, sequence reconciliation, template expiry, redefinition, options, sampling correction, sFlow or other dialects; not general IPFIX compliance. Strict subset may reject otherwise valid messages; caller is responsible for session separation, known complete in-order inputs and external file ownership. No file reader, CLI, upload, API, UI, socket, acquisition, collector, persistence, identity, notification, analysis/ranking or execution authority added. No import/wiring into existing runtime; existing v5/v9 NetflowParser, receiver, history and all existing runtime files byte-identical. New code is callable offline format compatibility only, not end-to-end operational IPFIX intake. Actual listener integration or format acceptance into canonical history requires separate owner decision on data-source authority and semantics. FLW-02 remains PARTIAL source increment; historical N/A not promoted.

30 preseal selected synthetic tests (earlier 26 and 28 PASS preserved, not cumulative); exact candidate and independent clean-extract results are detached. Tests cover exact counters, IPv4/v6, raw header values, missing versus zero, template isolation, duplicate/unknown/unsupported elements, malformed lengths, padding, whole-message rejection, invalidation, limits, existing v5 decoding and v10 still ignored by live parser. No real packet acquisition, external equipment, PostgreSQL/HA or native tests, full regression NOT_RUN. Original parent Evidence SHA-256 `75ebb1cb27cbed39c308e6a5a01ed6f705851d64bfa7c2981ecb99a6bebfd15b` preserved verbatim with nested historical failures and limitations. No previous PASS transferred. Retained all missing/damaged evidence and prior original tests. Existing program/test files unchanged; five full docs append-only. No new version, schema, phase, gate, requirement, RPM, deployment, install, Git or capacity research. Original P0 stop-refactoring and Problems 1+2+5/3/4+6 preserved. INV-03/05 residual and NOC-09 DEFERRED_OWNER; R03 DEFERRED; R06 OPEN; R8 FROZEN; CFG-02 DEFERRED; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT; formal native 0/16, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Further authority expansion requires explicit owner approval.


## 2026-12-13 — 160/A41 convergence review (DETACHED / NO NEW CANDIDATE / NO-GO)

唯一精確來源 `72813f6ee666423d0554ef31cebec7c1244105118308bf138968314862fbdc9d`，939檔。基準 SHA、外部 6/6、939/939 byte/size/mode、ZIP CRC、567 Python AST。原始 Catalog SHA `a10056d2457d00eaf8a25fd0731d21ea2c6fceec0bd427fde5a57b70ff4a01d9`，160列原 ID、標題、驗收、順序、group、priority、原狀態及歷史分類四方核對；原始 phases 11、groups 15，原 Catalog phases 與交接 index 完全相同。歷史 I1/V19/P121/N19 及 A41/B76/F22/V19/Q1/I1 不變。932 檔 FLW11 只作歷史比較（13 modified, 7 added, 0 removed）。

## 審查範圍與決策
完整 160 列 ledger 及 313 個獨立 mapped source/test path 均重新核對精確檔案身份與內容雜湊，沒有歷史引用路徑未匹配。41 個 A 列作定向原始碼審查，89 個可查證錨點，32 INTEGRATION_BOUNDARY、6 PRESENTATION_OR_NATIVE、2 GEMINI_BLOCKED、1 OWNER_DEFERRED。本輪未識別充分證明具營運價值且符合現有權威的獨立核心新增。**不建立新候選**。其餘 119 列以歷史原始缺口、原交接紀錄、現在來源路徑及新增 evidence 對應為基礎；未逐列作完整語意/依賴閉合或端到端測試。非全面功能安全審計，不證明剩餘所有功能必定需要新增權威，不擅自改列完成。A 類 integration boundary 包括待確認資料語意、既有權威範圍、具體需求、依賴及原生證據，並非32項都必然需要擴權。完整 160 列、41列細節、歷史原始 index/priority/audit、路徑證據及業主決策清冊隨附。

## 新取得的本地有界證據
同一 939 工作與獨立乾淨解壓各14 unique PASS、0 FAIL/ERROR/SKIP，6個 exit 0，ID/result 14/14 一致。INV-04 IPAM 6（保留到期/恢復、行政觀測區分、取消、audit rollback、競爭及權限）、CFG-07 local lifecycle 4（版本復原、人工參照、重確認、Web workflow）、SLA-09 daily schedule 4（每日一次/no backfill、expiry/Off、failure/tamper refusal、audit rollback）。此為合成 local SQLite/HTTP 與既有有界 scheduler，不發現設備、不發送通知、不觸及正式環境。其餘未選測試不是 PASS。這不是容量研究或新原生資格。工作與 clean 測試後各939/939 byte/mode/size parity；正式程式及測試不變。初次嘗試串流執行被環境拒絕，沒有產品測試啟動，之後同步有界批次成功。工具參數嘗試錯誤不列為產品測試結果。

## 歷史證據
直接 FLW02 evidence 45/45，內嵌 NTF03 53/53、NET11 102/102、FLW04 58/58、DEP09 43/43、DEP08 46/46、DEP01-06 45/45；共7份 ZIP 清冊 392 項 hash 檢查，非唯一檔案或測試數。直接父代歷史46 unique PASS each、6 exit 0 重解析，不納入新14。完整父代 Evidence 原封保留，歷史失敗、缺失與損壞證據不覆寫；更早未內嵌歷史不宣稱全數復原。

## 治理
保留 INV-03/05 residual 及 NOC-09 DEFERRED_OWNER；CFG-02 DEFERRED；R03 DEFERRED；R06 OPEN；R8 FROZEN；P0 及 Problems 1+2+5/3/4+6 stop-refactoring；Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT。native 0/16，完整回歸 NOT_RUN；四個 flags false；Production NO-GO / IMPLEMENTED_TESTING_DEFERRED。無新產品程式、正式測試、版本、schema、部署、Git、RPM、容量研究、正式設備/通知/PG/HA 操作。五份完整文件 append-only 獨立交付，下一個獲批准的實質候選才合併；原939來源完整不變。


Owner decision ledger: see Owner-Authority-Decisions.md. Original row ledger: Requirements-160-Current-Review.json/md. Detached evidence applies to exact unchanged 939-file source, not a new source identity.


## 2026-12-13 — D01 restricted IPFIX end-to-end source integration (PARTIAL / NO-GO)

Owner explicitly approved D01 option A authorities A–D for source implementation and synthetic/local isolated testing only. Sole direct parent: 939-file FLW02-Offline-IPFIX SHA-256 `72813f6ee666423d0554ef31cebec7c1244105118308bf138968314862fbdc9d`. Incorporated full append-only 160/A41 detached convergence documents (archive SHA-256 `fa54fd2ae58faabd71847ea604732254946a0029a52f838440b9b0dbcf6fb131`), and preserve original D01 authority report SHA-256 `881cf6a788d84495f51c4c205f90755d8cd1ca7ada85fbe6862f964c29464ccb` in detached Evidence. Approval does not authorize any real device connection, deployment, installation, activation, production schema change or capacity research. No second listener or external service.

Source: ipfix_runtime.py and web_ipfix.py on the existing Collector and admin NetFlow settings; ipfix_offline.py optional monotonic template expiry and standard flowStart/EndSeconds; existing netflow.py dispatch, web.py settings/wiring, netflow_history.py compatible optional provenance column on first admitted IPFIX history write, web_traffic.py, web_ui.py and web_history.py presentation. No change to spool/retention/rollup implementation. Existing v5/v9 parser unchanged. Default no policy = off. Local single-console SQLite Core only (no HA/Site/remote Core), existing enabled NetFlow inventory with exact unique IPv4 Host, explicit UDP source port and one Observation Domain, admin attestation of controlled UDP and independently verified unsampled profile, opaque review identifier. The attestation is not device or sampling proof; UDP is not cryptographically authenticated. Policy is separately protected local mode-0600 file, versioned full replacement, audit intent digest and atomic file publication (not one transaction with Core); latest intent checked, stale revisions/bindings fail closed; saved policy changes revoke current admission on next check, restart to apply; empty list revokes. No direct real-device operations, new acquisition, external destination or raw packet persistence. Local process lock is not distributed or multi-process fencing. Existing global receive configuration remains restart-oriented. Policy scopes have independent revision identities and do not merge legacy sender-IP records. Previously admitted ring/pending/history remains under existing retention after revocation; volatile buffers not guaranteed durable.

Strict fixed-width standards subset, exact required address pair, raw delta bytes/packets, protocol and both ports; optional paired flowStart/EndSeconds. Unknown/unsupported, Options/Enterprise/variable-length IEs, missing fields, changed/withdrawn/expired templates or sequence discontinuity reject/latch; identical refresh only; no automatic resync. Per-source decoder/session, bounded 16 profiles, 64 KiB policy, 128 templates, 32 fields, 4096 records/message, template TTL 300s and export clock skew 300s. These are defensive acceptance/rejection constraints, not capacity studies or universal RFC conformance. Receive time remains analysis time; preserve raw export time and optional flow times, counters exact (no sampling correction); source keys separate protocol/profile/domain. Stored provenance includes binding, policy, session, sequence/template and record index; preserve old rows; detailed provenance expires with original seven-day detail, daily summaries retain scope only, 30-day policy unchanged. Multi-observation totals not unique traffic; capture completeness UNKNOWN; no DPI or direction inference beyond existing heuristics. Existing FLW11 saved local interface health is unchanged, not newly claimed IPFIX physical health integration. Device page links exact current scopes into existing analysis (not silent merge into legacy device charts). Admin/CSRF retained; raw details omit opaque evidence ref. Rejection counters and existing history diagnostics do not establish actual UDP loss. No general IPFIX/Options/sFlow/cryptographic transport, no sampled totals, no full Exporter compatibility claim. Real Exporter profile and true unsampled evidence still require independent approval and validation.

Tests: new tests/test_d01_ipfix_integration.py covers local authority, parser contracts, publication, revocation, history/analysis/CSV/daily, exact counters, existing admin HTTP, synthetic loopback UDP to local SQL bridge. SQL bridge translates additive PostgreSQL DDL to SQLite for local transaction contracts; not native PostgreSQL validation. No actual PostgreSQL, hardware, production browser/CSP or HA qualification. Preseal large batch interrupted without completed result (preserved, excluded); split final results detached, no inherited PASS transfer. Parent and convergence evidence, original historical FAILs and all limitations preserved. Exact results generated after seal and reported separately; do not infer green tests from this source note.

Original PRODUCT_CAPABILITIES.json SHA-256 a10056d2457d00eaf8a25fd0731d21ea2c6fceec0bd427fde5a57b70ff4a01d9 unchanged; 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. FLW-02 PARTIAL, no historic classification promotion. INV-03/05 residual, NOC-09 DEFERRED_OWNER; CFG-02 DEFERRED; R03 DEFERRED; R06 OPEN; R8 FROZEN; P0/Problems 1+2+5/3/4+6 stop-refactoring; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT; native 0/16, full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Further authority requires owner approval.


---

# D02 — Remaining operational integration boundary review
Date: 2026-12-13 Asia/Taipei. Decision: NO_NEW_CANDIDATE. Source status PARTIAL.
Only baseline: 944-file D02-Existing-Evidence-Integration, SHA-256 `8f1e92e5567609e45621cae1e5e0eb5e52c4e6fd6a475ebd46c1cb9f091a86d4` (9,290,403 bytes).
Owner permits concentrated work within existing acquisition/alert authority; no probe, dispatch, new alert authority, freeze lift, or deployment.

## Verification of inputs (read-only)
- ZIP CRC passed; 944/944 manifest SHA/size/mode entries equal exact source.
- Six external SHA-256 entries and 75 evidence payload hashes passed; Evidence CRC passed.
- Reparsed six top-level work and six clean JUnit batches with exit 0: each 66 distinct PASS, 0 FAIL/ERROR/SKIP, exact test IDs/results agree. Initial-seal excluded evidence remains preserved (including the historical flap fixture FAIL).
- These are historical results, not fresh executions.
- Read existing D02 Verification and the original 160/A41 decision and requirements records for the nine in-scope IDs. No new classification or stage.
- PostgreSQL environment check: postgres/pg_ctl/psql not on PATH; psycopg/psycopg2 not import-discoverable. No actual isolated instance established. D01 PG stays BLOCKED_ENVIRONMENT.

## Residual matrix (line numbers in exact source, under opt/netconfig/netconfig/)
| ID | Current source implementation / evidence | Concrete residual and disposition |
|---|---|---|
| SEN-03 | sensor_channels.py:154,642 selected-primary and shared current presentation; web_evidence.py:461; operational_alerts.py:465 uses presentation for delivery | Full legacy/vendor adapter and native UI/delivery evidence not established; do not manufacture a current primary from scalar rows lacking channel provenance. Any shared result restructuring remains frozen. |
| DEP-01 | sensor_dependencies.py:104,191 exact UUID rule save and canonical key; same scope enforced; prior direct-rule review | Other identity types and cross-Site rules need explicit boundary and evidence; no automatic aliasing. |
| DEP-02 | sensor_dependencies.py:151,207 current master health/phase; operational_alerts.py:99,188 existing reconciliation and event lifecycle | Legacy and noncanonical source alert lifecycle has different admission semantics; do not assume equivalent authority or alter existing active alerts. |
| DEP-06 | sensor_dependencies.py:238,246 UNKNOWN is not suppression and WAIT requires current child at/after deadline | Cross-Adapter reacquisition or remote recovery requires existing lawful source proof and dispatch authority; no added dispatch. |
| DEP-07 | interface_channels.py:173,201 new typed ports collect only; site_snmp_controller.py:1272,1307 history-only defaults empty | sensor.py:648–728 retains legacy scalar fallback and fixed utilization thresholds. Previously saved limits and legacy policy not automatically revoked. |
| DEP-08 | interface_channels.py:59 explicit selected oper policy, operational_events.py:295–321 requires unique current port for scoped hold | WAN/LAG/LLDP/CDP recommendations require approved evidence and identity semantics. No inferred selection or new topology inference. |
| DEP-09 | operational_events.py:295–339,341–419 current selected Poll resolver, exact consumed acquisition, bounded hold; operational_alerts.py:188–245 wire Trap is evidence | Legacy/vendor/remote lifecycle not fully reconciled. No global alias or new cross-scope suppression. |
| DEP-10 | channel_conditions.py:7 confirmation; operational_events.py:421–456 bounded non-notifying transition summary | Existing transition history lacks per-transition policy/source epoch (explicit source comment at 448–449). This is a reported transition summary, not physical flap proof. Full provenance may require shared event persistence changes; no retrospective proof or change to notification identity. |
| DEP-11 | interface_counters.py:51–153 precise deltas, identity continuity, invalid baseline rejection; typed channel projection | sensor.py:716–727 legacy fallback still evaluates cumulative error count as WARNING; no reliable delta provenance in that branch. Changing legacy alert behavior, existing active alert disposition, or shared data projection needs a defined owner contract. Do not guess missing baseline, silently clear alerts, or adopt new acquisition. |

## Specific owner decisions before broader D02 work
1. Legacy scalar compatibility: confirm whether historical cumulative interface error warnings and fixed fallback limits may become observation-only/UNKNOWN in the absence of proven current policy and rate evidence. Define handling of already-open alerts and previously saved thresholds; retain history, never create artificial recovery or silently revoke operator policies. A decision to change frozen common projection must explicitly identify the affected boundary.
2. Full flap provenance: define permissible forward-only policy/source epoch evidence in the existing transition record, lifecycle behavior across epochs and old records. Old transitions remain evidence with unknown provenance. No new alert class or inferred historic identity. If shared frozen persistence needs modification, request explicit approval.
3. Cross-Site/vendor integration: require actual compatible lawful result/identity and native site/HA evidence. No cross-scope suppression, automatic identity matching, new probing, or dispatch without explicit authority.
4. Native verification: approved isolated PostgreSQL/site/HA and actual device observations; no simulated replacement of missing native evidence.

These are unresolved scope/implementation and verification dimensions, not a declaration that all D02 code is complete or that every residual requires new acquisition. No broad code/semantic audit or fresh runtime test was performed. No sufficiently grounded non-duplicative independent operational increment was selected in this bounded review. Keep 944 exact files; no new candidate. Existing 66 historical tests stay historical. This does not reopen completed work.

## Unchanged limits
Original 160 requirements / 15 groups / 11 phases; I1/V19/P121/N19 and A41/B76/F22/V19/Q1/I1 unchanged. INV03/05 residual and NOC09 DEFERRED_OWNER; CFG02 and R03 DEFERRED; R06 OPEN; R8 FROZEN; P0 and Problems 1+2+5/3/4+6 stop-refactoring; Gemini SLA01–08/NOC03/08 BLOCKED_ENVIRONMENT. D01 PostgreSQL BLOCKED_ENVIRONMENT. Native 0/16, full regression NOT_RUN. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false, Production NO-GO.
No source or tests modified, no fresh product tests, no acquisition, installation, deployment, capacity study or qualification. Five full canonical docs updated detached, parent bytes preserved as prefix. Original evidence nested unchanged.



## 2026-12-13 — D08 saved configuration audit (PARTIAL / NO-GO)

Owner paused D07 residual work and authorized D08 implementation within existing
configuration and compliance authority. Sole parent 949-file D07-Atomic-Reservation-Renewal
SHA-256 `668aa18596e8bdcc50be8d206e44736ad8db277ff64b7b7e8640d5ad0e7f2900`.
CFG-03: explicit saved-configuration-only audit on the existing compliance page and
existing collect-role/CSRF checks. No live evaluation, device contact, config write,
credential access, external transmission or new acquisition. Existing mixed/live audit
operation is unchanged. Local SQLite Core only for the new mode; other backends refused.
Uses existing report and audit tables, with one owned transaction and rowcount confirmation.
Verifies current and latest retained configuration bytes against recorded SHA-256 and
exact archive metadata name; reobserves metadata and both files; refuses missing, empty,
ambiguous normalized names, symlinks, invalid or oversized evidence. The 4 MiB per-file
limit is a defensive bound, not capacity research. Does not create missing archive folders.
Trusted local filesystem and metadata are assumed; not cryptographic device identity,
atomic archive snapshot, live freshness or evidence-signature proof. Current and retained
archive copies may still change after evaluation. Result binds the evaluated digest and
version, suppresses all raw rule evidence in this new report, preserves rule statuses and
remediation. Non-network or mixed unassessed checks explicitly UNKNOWN; no applicable
rules or verified saved snapshot cannot count as pass. Starter packs not certification.
No migration, config search, drift remediation, device writes, or firmware update.
CFG-01/04/05/06/07/08 residuals not closed. Tests and exact results detached after sealing.
Retain all historical failures, missing evidence, 160/15/11 and I1/V19/P121/N19,
A41/B76/F22/V19/Q1/I1. INV03/05 residual and NOC09 DEFERRED_OWNER; CFG02 and R03 DEFERRED;
R06 OPEN; R8 FROZEN; P0 and Problems 1+2+5/3/4+6 stop-refactoring; Gemini SLA01–08/NOC03/08
BLOCKED_ENVIRONMENT. PostgreSQL BLOCKED_ENVIRONMENT, native 0/16, full regression NOT_RUN;
scope_complete=false, full_regression_green=false, installation_approved=false,
release_eligible=false. IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.
No installation, deployment, Git, production database or device operations.

Initial internal seal: 9 PASS / 2 FAIL; new version filename regex incorrectly refused valid stamps. Corrected escaping, retained initial source and test evidence, added unsupported-platform case. No product safeguards weakened. Final exact test results detached.


## 2026-12-13 D09 — Local administrative publication integrity
Sole parent: 950-file D08 Saved Configuration Audit, SHA-256 `c00a30eca2caf31757ac82db00042e19108c5774588a51583b977b1787830154`. Owner-authorized D09 bounded implementation. INV-04: check mutation row counts, confirm exactly one new matching existing audit receipt per operation, validate registry before commit on all administrative create/archive/restore/cancel/renew paths. Retained IPAM audit prevents false empty-backend eligibility when records are lost; missing schema plus retained receipts refuses bootstrap; read-only portability check uses a consistent SQLite snapshot. HIE-06/08 policy drafts and CFG-07 reference lifecycle: re-read existing journal and audit before commit, verify unchanged predecessor history and exact proposed revision, reject incomplete publication atomically. No new schema, authority, network operation, backend switch or shared transaction/fencing refactor. Existing SQLite-only scope; no external provenance, backup recovery certification, or PostgreSQL parity claim. Synthetic selected tests are detached from the sealed source; preserve original outcomes.
Original 160/15/11, I1/V19/P121/N19, A41/B76/F22/V19/Q1/I1 unchanged. INV03/05 residual and NOC09 DEFERRED_OWNER, CFG02/R03 DEFERRED, R06 OPEN, R8 FROZEN, P0/Problems 1+2+5/3/4+6 stop-refactoring, Gemini ten tasks BLOCKED_ENVIRONMENT. D09 PARTIAL, OPS09 frozen residual unchanged. Native 0/16; full regression NOT_RUN; scope_complete/full_regression_green/installation_approved/release_eligible=false; Production NO-GO. No deployment, installation, capacity research, actual migration or native PG claim. D10 separate authorization.
