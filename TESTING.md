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

# Notification continuation — 2026-12-11 Taipei

Current notification continuation has focused offline tests, exact-source selected compatibility and detached evidence. All previous qualification gates retained; native 0/16 NOT_RUN, full regression NOT_RUN, inherited failure preserved; see detached Verification.md for actual completed counts.

---

# 2026-12-10 development checkpoint — original PARITY-04 scoped Stop-check and Site availability

Sole exact direct parent: 774-file Central-Stop-Check SHA-256 `5b9c79bcd6565666ecc5ce3f374745c7bb2a09af14b676b4f563944e7ce5db32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed exact acquisition Sensor/Group local SQLite Stop-check, existing Device hold preserved, paired HTTP/TLS, independent scheduled jobs, shared claim/drain, explicit batch cancellation/expiry, current Paused/fresh-after-hold and continuity break. Fresh canonical Site projection captures separate authenticated-path Site SLA evidence pinned to existing pending sample/roster/pairing, bounded agreeing-pair seven-day current-scope HTML availability/coverage and per-Sensor targets, optional UTC+8 weekday business hours. No prior-source credit, no silent history reconstruction, no new remote authority. See `PARITY04_SCOPED_STOP_SITE_AVAILABILITY.md` for exact limits and actual changes. New scope is exact acquisition snapshot (128 jobs); all-Service manual path conservatively refuses held acquisition. Site report is current materialized Sensor scope, 32 Sensors/24,000 rows, not full Site denominator/historical roster/business-service SLA. No independent pause/dependency exclusion, no remote/distributed Stop-check closure, no new Site archive/calendar/target or PARITY-05 expansion. All original 160/15/11 requirements, formal register, historical sections, prior residuals and acceptance retained. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual device, SMTP, native PostgreSQL, live deployment, Git, product version, new stage or RPM. Matching installer NOT_BUILT. Exact current source/clean-extract receipts detached; historical counts not new credit. Preserve prior missing early ~540 MB archive flag.

---

# 2026-12-10 development checkpoint — PARITY-04 notification-only pause and interval reporting

Exact sole 766-file Reliability-Continuity-Group-Delivery parent `0f84c536d999113ef228907a3bad0ba7a174aa5c605ef61e01385bae1a67feca`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed central Sensor/Device/Group Notification-only holds (5/60/1440 minutes, explicit resume, expiry, reason, operator and recorded history), existing CAS delivery deferral, observed dependency phase audit, optional daily state interval evidence, current UTC+8 weekday business-hour evaluation and incomplete observed Down list. See `PARITY04_PAUSE_INTERVAL_REPORTING.md` and `CURRENT-STATUS.md`. No full Stop-check, independent pause/dependency SLA exclusion, Site/business-service SLA, historical group/calendar/target contracts or scheduled report closure. PARITY-05 independent policies, escalation, on-call and actual delivery remain not started except existing prerequisites. Original 160/15/11 requirements, register, historical sections, all prior residuals and acceptance retained; R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Selected worktree 101 PASS (10 new); exact clean-extract evidence detached. Native 0/16 NOT_RUN, full regression NOT_RUN; all four release flags false. No real equipment, SMTP, native migration, Git, deployment, product version, new stage or RPM. No matching installer.

---

# 2026-12-10 development checkpoint — PARITY-03 typed rollout and scheduled maintenance

Exact direct parent: 754-file Policy-Presets-Reviewed-Restore SHA-256 `11ceac16cb11aebf8601f76c4f38e175a03654e3507caca679be39f44961808b`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Owner-authorized original PARITY-03 continuation. Actual reviewed central Service Channel policy snapshot rollout (HIE-06/07/08), finite future/weekly group maintenance with explicit IANA zone and DST refusal (HIE-05/08 and original PAU-04 overlap), and passive managed chassis alias conflict refusal (DSC-04). See `PARITY03_TYPED_ROLLOUT_SCHEDULED_MAINTENANCE.md`. Snapshot rollout is NOT continuous inheritance; no automatic policy expansion, credentials or device authority change. No new network discovery or credential use. Original HIE-01–08/DSC residuals, PAU/SLA and all 160 capabilities/15 groups/11 stages retained, formal register byte-identical. PARITY-03 remains active PARTIAL; PAU-04 partial source progress, not formal closure or full PARITY-04 advance. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No product version/stage, Git/RPM/deployment or native migration. Source-only; no matching installer. Exact final verification is detached. Future source/deployment authorization remains explicit.

---

# 2026-12-10 current development checkpoint — PARITY-03 policy inheritance and reviewed recovery

Direct parent: exact 752-file Inheritance-Discovery `9aa906d31e37bc8c3db763f29a00f5e0d17fccba23d0c4bac8c906b29849a10c`. The previous interrupted worktree is preserved and extended; PARITY-03 remains active PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual central Link quiet-period hierarchy, reviewed fixed group maintenance, six disabled credential-free starter snapshots, reference-only credential preflight, reviewed MAC conflict refusal, field-selective policy edits and latest-revision exact-state reviewed restore. Group maintenance cancels on device identity or Site authority change. See `PARITY03_POLICY_PRESETS.md` for exact limits and residuals. Current test results are detached. Original 160/15/11, acceptance, formal register and R8 runtime/SITE04 remain unchanged. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Remaining HIE-01–08 and DSC-02/03/04/07/08/09/10: full layers/credentials, recipients/on-call, maintenance/dependency merging, typed limits, labels/monitor combinations, broader recovery, multi-protocol identities, full presets, real credential tests, periodic discovery. PARITY-01/02 residuals and PARITY-04+ retained. Native 0/16 NOT_RUN; full regression NOT_RUN; all release flags false. No actual device probes, native PostgreSQL migration, Git, RPM, deployment or version/stage change. No matching new installer. Future source/deployment authorization remains explicit.

---

# 2026-12-10 current development checkpoint — PARITY-03 initial inheritance/discovery

Direct parent: exact 747-file Sensor-Dependencies-Ping-Observers `511ca6152b85cfc2d910441cd481d6c5e66c24fa2cc18fd87661166945ce4cbf`. PARITY-02 continuing confirmed Poll suppression, explicit new-port metric policy and configurable flap/quiet period are implemented in source; original remaining requirements stay open. PARITY-03 active PARTIAL: explicit central Service interval inheritance with effective source, bounded reviewed manual IPv4 discovery and transactional snapshot template enrollment. See `PARITY03_INHERITANCE_DISCOVERY.md` for functionality, limits and residuals. Original 160 capabilities, 15 groups, 11 phases and acceptance requirements retained; no new version or stage, R8 frozen; no promotion of formal capability register. Next: complete remaining original HIE/DSC (per-layer policies, non-secret references, inherited notifications/maintenance/dependencies/typed limits, reviewed multi-protocol discovery, identity reconciliation, presets and periodic review); preserve all residual PARITY-01/02 and subsequent phases. Production NO-GO / IMPLEMENTED_TESTING_DEFERRED, all release flags false, native 0/16 and full regression NOT_RUN. Source-only; no matching RPM/installer. Future source/deployment authorization remains explicit.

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

## 2026-12-10 — SITE-04 R8 quarantined stale-host local credential deprovision

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole 732-file Held-Renewal parent `cf93187a5b8eca4788999acd6b9c9e209bee8aa55f2f57a04a8567c91d64d683`. New actual `r8_stale_deprovision` removes only the exact enrolled shipped node-local credential files under `/etc/netconfig-r8-secrets`, after independently approved plan, fresh existing quarantine receipt/current custody/boot/standby/storage and service masks/HOLD, exact protected directory and file identities, durable intent and per-removal fsync. Explicit same-boot/epoch/plan partial resume; never delete replacement credentials or automatically restore, unmask, unhold, enable LOGIN or rejoin. No credential contents opened/read/copied/logged; requires separate actual execution/destruction approval and verified external recoverability. Not secure erase, copied-credential revocation, independent storage/power fencing or complete all-writer exclusion. Existing held-start/renewal and admission block unchanged. `SITE04_R8_STALE_DEPROVISION.md` documents concrete independent power/storage/DB/device controls and inventory still required for functional admission and safe quarantine boot/rejoin; current held-start requires retired host offline. No claim of application writer activation/rejoin or independent-primary recovery. All 160 capabilities/15 groups/11 phases/gate, six approvals, acceptance and historical defects preserved. R1/R2 retained, R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; native 0/16 NOT_RUN; full-product regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live actions, new roadmap stage, version, deployment or Git. Exact selected source test evidence detached. Historical content below preserved verbatim.

---

## 2026-12-10 — SITE-04 R8 sustained held-start renewal

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole 730-file parent `84b540491be0bb78c627bfd3455899d9bad88705bf8223b7dde41cf96ce074ed`. Existing `r8_storage_start` now supports independently digest-approved renewal of a completed still-live storage/isolated PostgreSQL maintenance startup, retaining original plan, execution evidence, startup intent, HOLD and OCF lifecycle. Consecutive write-once renewal intents/receipts bind strictly newer samples of same participant boots, original exact custody and execution, prior unexpired evidence, current CIB/resources and mounted storage. Latest oldest-sample expiry plus local monotonic bound enforced at OCF guard; no restart or renewal after expiry/stop, no automatic renewal or incomplete-journal fallback. Bounded 32 renewals; see `SITE04_R8_HELD_RENEWAL.md`. This is functional held-lifecycle extension, NOT independently sustained physical fencing or application writer authority. Actual application admission/startup, stale-host rejoin, independent-primary recovery, direct DB/storage/unmanaged writer and device credential exclusion remain open. Original 160 capabilities/15 groups/11 phases/gate, six approvals, acceptance and defects preserved. R1/R2 retained, R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; native 0/16 NOT_RUN, full-product regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No live actions, new roadmap stage or deployment. Exact fresh selected test evidence detached. Historical content below preserved verbatim.

---

## 2026-12-10 — SITE-04 R8 controlled held cluster startup and shutdown

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact 727-file Planned-Cluster-Fence parent SHA-256 `fa7b1912588a3a863ddae8f205193d7e577675fb5a6ac537e325bd8f7f75ffac`. Owner approved source/tests/docs/complete-source packaging only. Actual `r8_storage_start` requests exact Pacemaker group Started/Stopped with independent transferred strict-v2 exclusion review, exact pinned CIB/owner placement, durable one-shot journal and read-only reconciliation. Schema 1 starts custody/LVM/XFS; schema 2 optionally starts isolated versioned PGDG PostgreSQL using exact peer-only HBA and root prestart, clean control-file lineage, one-shot permit and read-only NOLOGIN/identity verification. Web/Collector/backup remain held and application login not admitted. OCF required parameter checks current custody, exact configuration, retired member offline and fresh participant/BMC review; expiry returns error with approved monitor on-fail=stop; no guarantee of physical exclusion or native scheduling. Explicit group stop remains possible without live remote authority for exact local journal/config, and actual stopped storage/service verification is required for receipt. Existing writer HOLD and external-profile activation block remain unchanged; no actual device AAA, application writer admission, stale-host rejoin or independent-primary recovery. See `SITE04_R8_HELD_CLUSTER_START.md`. R1/R2 retained, R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED; all 160 capabilities/15 groups/11 phases including gate, six approvals, original acceptance and defects preserved. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED. Native 0/16 NOT_RUN; full-product regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No deployment/live mutation/new roadmap stage. Exact selected verification in detached report; all historical contents below retained verbatim.

---

## 2026-12-10 — SITE-04 R8 planned Pacemaker power-off and postcommit power verification

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent 724-file Precommit-Exclusion `491e52588304d56b3e29b707020989cd6f716df79569dd8ee2a5bf59276a95f0`. Original 160 capabilities, 15 groups, 11 phases/gate, six R6/R8 approvals, acceptance and known defects retained. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Native 0/16 PASS / NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Original SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED.

Actual source `r8_cluster_fence` invokes fixed Pacemaker power-off for exact approved retired owner from replacement boot, only after stopped group, drained standby, quorate exact approved CIB and current protected predecessor; durable intent, two offline observations, explicit read-only reconciliation, no repeat mutation. Existing independent BMC observation embeds exact operator-transferred execution receipt in successor-bound evidence. Optional independently enrolled strict precommit schema 2 requires that evidence and repeats fresh BMC samples during postcommit review. All authority flags remain false; legacy profiles unchanged. See `SITE04_R8_PLANNED_CLUSTER_FENCE.md`. Preliminary 227 PASS, earlier 18/185 PASS retained, not additive; final exact-source and clean-extract selected evidence detached. Command doubles, no native cluster or BMC action. This is bounded planned retirement, not sustained physical fencing or complete all-writer exclusion. No startup, unhold, rejoin, device credential revocation, independent-primary recovery, full regression, deployment, installation, Git or new roadmap stage. Existing external-profile activation block remains unchanged. Remaining actual functional scope and original obligations retained; historical contents below preserved verbatim.

---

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

## 2026-12-09 — SITE-04 PH-2 fixture correction and held PostgreSQL application-login retirement

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole parent SHA-256 `9f106b42afe6ec0bf9332b3430f651b6b4d0a8f81cbd2589a9310f093ef128b0` (707 files). All six R6/R8 architectural approvals remain valid for source development only. Original 160 capabilities / 15 groups / 11 phases including gate, acceptance, defects, and all native qualification obligations retained. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. No deployment, live database change, fencing, service activation, new roadmap stage or version change. Original SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 remains unqualified. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.

### PH-2 actual source-versus-fixture correction

- Exact parent test module reproduced 6 PASS / 3 FAIL, all three `IndexError` at the fake driver's unconditional `params[1]` on the real parameterless `information_schema.columns` query for integer interface counters. Current runtime also uses a separate two-parameter catalog query for additive column migrations. Runtime SQL, schema, migration and security remain unchanged. Corrected fake driver explicitly models both shapes; reports known integer counters, empty and unknown columns; checks the actual BIGINT DDL and verifies no widening of unknown columns. The old fixture's fixed `ph2-1` revision did not represent current schema bootstrap; now the fake stores the actual storage_meta write and returns it, checking readiness. Fake claim state now models the existing actual update, including claim token, owner, generation and attempts. No skip, assertion removal or native PostgreSQL claim. Parent failure logs retained; initial corrected module 9 PASS, final focused run 220 PASS (PH-1–3, new retirement suite, layout/HOLD and quarantine). Actual frozen candidate regression is in detached verification, not inferred from preliminary counts.

### R8 — scoped database-side exclusion while HOLD remains

New `netconfig.r8_db_retire` source entry point implements explicit application-role retirement on an independently isolated, already prepared maintenance PostgreSQL instance. It never starts PostgreSQL or other services, unholds, enables LOGIN, kills sessions, applies CIB, changes LVM, fences, re-enrolls or admits writers. Uses existing protected custody directory/lock, current etcd high-water validation, approved layout and current-owner plans, local LVM/XFS observation, exact held drop-ins and persistent HOLD. Requires all shipped service units (including configured PostgreSQL unit) stopped and no pending jobs or service PIDs; separately managed maintenance instance must already exist under independently enforced isolation. Exact local config files, PG_VERSION, no ALTER SYSTEM overrides, and protected socket directory required. Exact independently approved `database-retirement-plan.json` fields: schema=1, layout_plan_sha256, owner_plan_sha256, checkpoint_sha256, system_identifier (canonical positive uint64 decimal string), timeline_id, database_oid, role_oid. Operator verifies these identities are the enrolled database lineage, not inferred from system identifier alone.

Initial PGDG PostgreSQL 16/17 profile: fixed `/usr/sbin/runuser -u postgres -- /usr/pgsql-{major}/bin/psql`, local `/run/postgresql` socket, exact enrolled port/database, peer postgres administrator, no inherited PG credentials, startup script, password prompt, arbitrary SQL or TCP fallback. `--state <approved custody directory> --confirm-plan-sha256 <exact digest> --retire-app-login` is a source-development interface, not authorized for execution on any real host in this task. An explicit `--reconcile-retirement` action performs only read-only verification following an existing exact durable intent. Never automatically retries or rolls back an uncertain role change.

The fixed SQL checks effective data/config/HBA/ident paths, PostgreSQL major, local socket/port and empty TCP listen address, not in recovery, system identifier and checkpoint timeline, exact database/role OIDs and names, ordinary app role without privileged flags or direct membership in either direction, no other login roles beyond trusted postgres and enrolled role, no other client or nonallowlisted background activity, no prepared xacts, slots or subscriptions, max_prepared_transactions=0, no catalog-reported config or HBA errors. Checkpoint timeline is a reported checkpoint attribute, not independent proof of lineage. Read-only probe then fsynced intent; transaction rechecks SQL conditions immediately before one exact `ALTER ROLE <enrolled role> NOLOGIN` and again before commit. Rechecks NOLOGIN and other conditions twice with fresh local owner/custody observations before durable receipt. No role password or secret read. The receipt explicitly reports no other client/prepared transactions observed and **all_writer_exclusion=false / writer_admission=false / fencing_verified=false / ha_rejoin_authorized=false**. It is a component observation for operator-reviewed comprehensive evidence, not a substitute for that evidence or automatic publication authority.

NOLOGIN persists in the actual PostgreSQL catalog until separately changed by authorized DBA, but does not terminate existing sessions, stop in-flight authentication, prevent trusted admin/OS/raw writes, exclude independent primaries, or revoke remote Collector credentials. Catalog observations are point-in-time; `pg_hba_file_rules` and `pg_file_settings` are configuration-file observations, not proof that disk HBA has been loaded. The strict socket owner/mode, stopped unit and single ordinary login profile are conservative initial development decisions; actual PGDG layout, role privileges, HBA, socket, maintenance startup, concurrent authentication and failure semantics remain native NOT_RUN. The SQL and command path were tested using doubles and scratch durable state only; no psql/PG server available. The transaction and external custody are not atomic together; a change or lost result after SQL commit leaves the app role retired and HOLD intact, with an intent requiring explicit reconciliation. A partial receipt/intent requires governed manual review. No automatic role reenable or rejoin. Native transaction failure, actual process service lifecycle, sustained independent exclusion, all-writer admission, credential revocation and actual controlled stale-host rejoin remain unimplemented or unqualified. Do not remove the existing Manager external-profile refusal.

Reference specifications: https://www.postgresql.org/docs/17/sql-alterrole.html ; https://www.postgresql.org/docs/17/functions-info.html ; https://www.postgresql.org/docs/17/monitoring-stats.html ; https://www.postgresql.org/docs/17/view-pg-hba-file-rules.html ; https://www.postgresql.org/docs/17/runtime-config-connection.html . No speculative R6 ASIC/imported-path decoder: exact FX3 physical fixtures and qualified semantics still unavailable. Existing transport, custody reader/publisher/reconciliation/distribution, OCF, quarantine, BMC, CIB and layout/HOLD retained. Native gates 0/16 NOT_RUN; no production approval. Preserve prior two-part handover, inherited three PH-2 failures, initial disk-reserve and SNMP failure/rerun records. Use detached evidence for exact current test outcomes and packaging status. No unnecessary new roadmap stages.

---

# SITE-04 approved R8 shared layout and persistent writer HOLD (2026-12-09)

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact 704-file parent SHA-256 `feaa4f9fec032a415229f440da0e5b05861518453d27fff3d98ffd26aa477c1f`. Six architecture approvals retained for source development only. New offline held shared layout and local-socket PostgreSQL config, node-local credential binding, exact prepared-file inspection and persistent local cooperative writer HOLD integrated with existing quarantine and writer entry points. No writer admission/rejoin or live activation. Original capability register 160/15/11 unchanged. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Original acceptance and known defects preserved. Native 0/16 NOT_RUN. See SITE04_APPROVED_R6_R8.md and detached verification for implementation, actual test results and limits. Existing storage reserve remains unchanged; historical disk-reserve and SNMP evidence preserved. All earlier text retained below.

---

# SITE-04 approved R8 independent BMC observation and stopped cluster ordering — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact parent: 701-file Local-Quarantine-Storage, SHA-256 `3c607cb7e1e7f08462fd2f826b2ef6e850803b5a1d3c952017491149d083af48`. All six R6/R8 architecture decisions remain approved for source development only. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance and known defects retained. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 unqualified. Native PostgreSQL/site 0/16 PASS (NOT_RUN); scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new stage, deployment, live BMC/fencing, cluster, service or storage action.

## Actual implementation and usage boundary

- `netconfig.r8_fence_observation`: external custodian independently acquires two reported chassis-off samples from the retired committed owner's separately enrolled IPv4 BMC. Root-only independently provisioned mode-0700 state directory with trusted ancestors; no pending publication/distribution, no existing fencing-evidence.bin (never overwrite). Canonical exact independently approved `bmc-observation-plan.json`: schema=1, checkpoint (normalized protected checkpoint), retired_owner, retired_boot_id, authority_id, custodian_node, custodian_boot_id, bmc_ipv4, bmc_user, target (owner, boot_id, database_identity, storage_identity, recovery_plan_sha256, writer_exclusion_sha256, rejoin_approval_sha256). All three hosts and boot identities distinct; observe actual local custodian hostname and boot before/after. Match exact current prior checkpoint/record, retired owner and boot and authority and modification revision; use existing pinned mTLS read-only custody range bracket before/between/after the two independent BMC sessions; refuse changed record/mod revision/decreasing observed revision. First enrolled epoch need not have historical audit entry; no new authority minted. Independently approved plan binds target, verified exact recovery, writer-exclusion and rejoin files. Custodian must verify the BMC-to-host binding and external exclusion, not derived from IP alone. `bmc-custody-config.json` exact host, port, pin, ca, cert, key; use existing TLS validation; `bmc-read-password` root-only regular single-link file, no whitespace except optional final LF, 1–20 printable non-space bytes. Restricted BMC read-only account and management ACL provisioned externally. Fixed `/usr/bin/ipmitool` RMCP+ lanplus cipher 17, USER privilege, UDP 623, explicit timeout/retry parameters, fixed `chassis power status` only. No power-changing operations or arbitrary arguments. Sealed Linux memfd password file passed only to the child (not argv value or environment), fixed clean environment, no shell. Each subprocess timeout 10 s, CLI alarm 60 s; no guarantee against uninterruptible kernel I/O; captured output is not a streaming memory cap. Exact C-locale off line with empty stderr required. No native binary/session tested. No use of production secrets. Two reported observations, UTC nanoseconds and bounded monotonic interval, local durable exclusive create and fsync of typed `fencing-evidence.bin`, all authority flags false. Explicit new observation requires custodian handling of existing evidence outside this tool; no automatic overwrite or reset. Result is sampled device-reported power state, not persistent physical fence proof, not independently authenticated hardware identity beyond enrolled endpoint/account, not proof of every writer or that host cannot repower. IPMI RMCP+ shared-secret authentication is not certificate identity. Keep management network and independently enrolled BMC mapping trusted; reject missing, changed, on or unknown evidence. Same predecessor/next-owner contract only, not same-owner reboot or multi-host retirement.
- Existing `netconfig.r8_publish` now consumes the exact bytes whose fencing evidence hash was checked. Recognized typed receipt automatically validates exact predecessor checkpoint/record/authority/retired boot, consecutive successor, all target identity/evidence fields, two off samples, all authority flags false, and bounded freshness before CAS. `--require-bmc-observation` additionally refuses opaque legacy evidence. Legacy opaque custodian evidence contract preserved (no automatic fence proof); callers requiring the new format should use the explicit option. Maximum 300 s from first sample to validation; bounded 60 s observation interval. Custodian clocks must be trustworthy and repower prohibited independently; not a continuous lease or atomic BMC/etcd operation. No BMC call at publication, no automatic fencing. Lost-response reconciliation remains exact-hash readback only, not stale observation re-authorization or re-dispatch. No new transaction path, no changed epoch custody semantics. No actual external publish executed.
- `netconfig.r8_cluster_plan`: offline deterministic actual Pacemaker CIB group XML fragment from exact canonical root-only `cluster-resource-plan.json` (schema=1, vg_name, lv_name, vg_uuid, lv_uuid, mountpoint, postgres_unit, state_dir, runtime_dir). Existing custody-ready OCF → heartbeat LVM-activate (`vg_access_mode=system_id`) → heartbeat Filesystem (`xfs`) → named PostgreSQL systemd service → existing NetConfig Web systemd service. Pacemaker group uses ordered colocated startup, reverse stop. Group and each primitive explicitly target-role=Stopped, per-resource requires=fencing, no enable/apply/merge/placement command. Initial syntactic path profile: shared `/srv/...`, independent `/var/lib/...` outside product and PG data paths, volatile `/run/...`; exact names and UUIDs must be independently associated, actual mount/namespace/data and credential layout not established by fragment. Remote site agents and backup timer/oneshot excluded from group; must remain excluded/disabled until separately integrated. No actual CIB schema/runtime/RA metadata or scheduler validation available. No complete CIB, STONITH device config, node placement/ingress restrictions, resource activation, PostgreSQL/state path bindings, service drop-ins, writer guard or failback. Existing Manager external profile block unchanged. Do not apply the fragment or remove Stopped on a live cluster. Source-only CLI renders stdout, no CIB or systemd mutations. This delivers a stopped ordering representation, not live cluster lifecycle or admission.

Source-only invocation contract: `python -m netconfig.r8_fence_observation --state <independent-protected-dir> --confirm-plan-sha256 <exact-approved-digest>` obtains the two reported off samples and creates the exact typed evidence file. Custodian separately approves the successor containing the evidence hash, then existing publisher may require `--require-bmc-observation`. Not authorization to invoke against real devices. `python -m netconfig.r8_cluster_plan --state <protected-dir> --confirm-plan-sha256 <exact-approved-digest>` renders STOPPED fragment only. Never invoke on production or use output to activate services.

Specifications (not qualification): IPMI lanplus cipher 17/password file/user level: https://manpages.debian.org/unstable/ipmitool/ipmitool.1.en.html ; Pacemaker group semantics and HA-LVM/XFS configuration: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_and_managing_high_availability_clusters/assembly_configuring-active-passive-http-server-in-a-cluster-configuring-and-managing-high-availability-clusters ; Pacemaker resource and metadata: https://github.com/ClusterLabs/pacemaker/blob/main/doc/sphinx/Pacemaker_Explained/resources.rst .

## Verification and remaining work

Pre-freeze focused initial 70 PASS, revised 116 PASS (74 new tests and 42 existing publisher tests); counts not additive. Actual scratch sealed memfd and scratch subprocess (not ipmitool), actual loopback mutual TLS to simulated etcd, command doubles, local custody file creation, typed-evidence publication/refusal, interrupted publication reconciliation, deterministic XML and CLI execution. No native IPMI, etcd, Pacemaker/CIB, resource execution, physical fence, PostgreSQL or production operations. Broader final selected regression and exact artifact evidence in detached verification report. Historical initial disk-reserve and mixed SNMP failures preserved; no guard weakening. Existing runtime modules except publisher unchanged, no repeated NX-API/custody/OCF/quarantine/storage functions. R6 exact physical FX3 hardware readback and imported-path fixtures still unavailable; no qualified decoding or speculative N7K reuse. Remaining R8: native BMC identity/privilege/readback and sustained fencing qualification, complete cluster-managed service lifecycle and data/credential placement, independent all-writer exclusion/admission including direct DB/old binary/remote collector credentials, actual explicit stale-host rejoin and independent-primary recovery. R3–R5/R7 partial unchanged. Native PostgreSQL, etcd, Pacemaker/Corosync, IPMI/LVM/XFS and RPM deferred; no source scope or full regression closure. All historical contents preserved verbatim below.

---

# SITE-04 approved R8 local quarantine and owner storage observation — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact parent: 699-file Checkpoint-Distribution-OCF, SHA-256 `7957e898a0f38edf15e81adb188c369de6b7f854575743d61609c1305404e9c4`. All six approved R6/R8 decisions retained for source development only. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance and known defects retained. R1/R2 retained, R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 unqualified. Native gates 0/16 PASS / NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new stage, deployment or live platform action.

## Actual source

New `netconfig.r8_quarantine` explicit stale-host local lifecycle operation. Existing Manager external profile block, OCF custody-ready, transfer, publisher, reader, NX-API and all other runtime files unchanged. Trusted operator must maintain the target as a drained Pacemaker standby and exclude concurrent administrators; no competing placement engine. Requires root, absolute protected custody directory mode 0700 outside enrolled shared storage and all product restore scope, trusted ancestors, existing checkpoint and ocf-config.json, no unresolved custody operation, separately approved exact SHA-256 of canonical root-only quarantine-plan.json. Plan exact fields schema=1, node, active_owner, boot_id, checkpoint_sha256, postgres_unit (only postgresql.service or postgresql-NNN.service), vg_uuid, lv_uuid, mountpoint. Both UUIDs use LVM UUID format. Platform custodian maps this exact plan to the committed recovery target, expected storage and database identity; existing opaque identity hashes do not themselves specify LVM IDs. Requires current exact committed record and same-revision audit, matching configured owner/DB/storage/plan, current owner different from local target, real local boot identity and crm_node --name, quorate clean online explicit standby, zero resources reported and no resource placement on local node, stonith-enabled=true, no-quorum-policy=stop and maintenance-mode=false. STONITH configuration/report is NOT physical fencing evidence. Uses current protected checkpoint and read-only mTLS; no epoch changes.

Observe effective `lvm systemid` equal to local uname and Pacemaker node (narrow approved profile constraint), `lvs --foreign --reportformat json` exact VG/LV UUID, foreign VG system ID equal to committed owner, inactive LV, no corresponding device-mapper UUID even with internal-layer suffix, no enrolled mount or descendant mount in PID1 mount namespace. Requires exact PostgreSQL unit already persistently masked/inactive with no main/control PID, cgroup or pending job. Does not modify PostgreSQL, CIB, LVM, storage or fences. Missing or unfamiliar native output HOLD; no fallback. Local kernel evidence does not exclude raw block access, other namespaces/hosts or other DB processes.

Persist exclusive root-only fsynced epoch-specific intent with exact approved plan before masking. Fixed shipped writer units only: netconfig-backup.timer first, netconfig-backup.service, netconfig-web.service, netconfig-site.service. Fixed absolute systemctl command `mask --now`, no shell and no ambient CIB/LVM/systemd environment overrides. Exact reported unit identity/properties and no pending job required; unexpected targets HOLD. Before each mask recheck current custody, standby, storage and PostgreSQL conditions. After each mask verify persistent masked/inactive state, no reported cgroup/pending job and zero service PIDs. Final re-observation and fresh remote custody validation before durable write-once local receipt. Exact retry can finish partial mask operation, skipping already verified masks. No automatic undo, unmask, start, rejoin, credential rotation, service registration, CIB edit or fencing. Prior exact receipt alone does not substitute for fresh observations. Return local_quarantine_observed, all_writer_exclusion=false, writer_admission=false, fencing_verified=false, ha_rejoin_authorized=false. Command failures, partial changes, conflicting/corrupt intent/receipt or timeout HOLD. Intent/receipt per epoch/boot; another plan same epoch is refused, manual independent reconciliation required. No automatic recovery of corrupt evidence. Application profile remains disabled; local NetConfig units masking is not all-writer exclusion. Only the named PostgreSQL unit and four shipped units are measured; direct clients, older/unmanaged binaries, other DB instances and remote device credentials remain separate obligations.

`--observe-owner` read-only companion obtains canonical owner-observation-plan.json using same schema and independent exact digest, requires matching current owner and boot, local non-standby clean quorate member with positive reported resource count; verifies observed VG system ID and exact active LV UUID, LVM kernel major/minor, exact kernel device-mapper UUID, a single full-root writable XFS mount of the enrolled device (no alias/child/stacked mount), and stat device identity. Repeats custody, local role and storage observation; changed readings HOLD. Returns local_owner_storage_observed, all authority flags false. No claim that resource count proves actual Pacemaker group placement, that the named database is running/qualified, that another host cannot write, or that custody record's opaque storage identity is self-derived. Evidence is local and point-in-time, not independent physical attestation. Custodian mapping and independent fencing remain mandatory. Do not use either observation as automatic writer admission or rejoin authorization.

CLI source-only contract: `python -m netconfig.r8_quarantine --state <protected-dir> --confirm-plan-sha256 <exact-approved-digest>` changes only the four local shipped units when all prerequisites hold. `--observe-owner` is read-only. These are not deployment instructions or permission to invoke on any real host. No live invocation performed. Fixed executable paths /usr/sbin/crm_node, crm_mon, lvs, lvm and /usr/bin/systemctl; each command 10s timeout; CLI 180s alarm, not a guarantee against uninterruptible OS I/O or outstanding systemd jobs after client timeout. Captured trusted local command output checked against 1 MiB per stream after execution (not a streaming memory cap). Conservative exact parsers may refuse native variations, nonmatching node/hostname/system IDs, unavailable foreign LV metadata, or inactive/masked unit state formats. Native EL/Pacemaker/systemd/LVM compatibility NOT_RUN; actual fencing, independent physical storage exclusivity, cluster-managed service start/stop ordering, application/database writer admission, remote credential exclusion, controlled stale-host rejoin, and independent-primary recovery remain OPEN. No automatic failback. Existing protected checkpoint infrastructure and external operational custody prerequisites unchanged.

Specifications (not native evidence): Pacemaker XML status examples and schema: https://bugzilla.redhat.com/show_bug.cgi?id=1985981 ; systemd properties and mask semantics: https://www.freedesktop.org/software/systemd/man/256/systemctl.html and https://www.freedesktop.org/software/systemd/man/252/org.freedesktop.systemd1.html ; LVM system IDs: https://man7.org/linux/man-pages/man7/lvmsystemid.7.html ; HA-LVM and XFS: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/configuring_and_managing_high_availability_clusters/managing-cluster-resources ; LVM field semantics: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/7/html/logical_volume_manager_administration/selection_fields ; Linux mountinfo: https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html ; LVM-activate reference systemid query: https://github.com/ClusterLabs/resource-agents/blob/main/heartbeat/LVM-activate .

## Verification and remaining work

Final pre-freeze combined focused 226 PASS, including 78 new cases and 148 inherited approved transport/custody/publication/distribution/OCF tests. Preliminary 56 PASS/3 FAIL due to relative synthetic TLS fixture paths; corrected fixture absolute paths, 59 PASS; extended 224 PASS, then 78 new PASS and combined 226 PASS; runs not additive. All local platform commands in new tests replaced by command doubles; local custody filesystem and prior simulated etcd integration exercised; prior actual loopback TLS tests rerun. No native commands to control services or collect real cluster/storage/fence evidence performed. Original parent initial disk-reserve failed/interrupted results and final corrected reruns retained. Final broader selected regression and packaging results in detached report. R6 exact physical FX3 ASIC readback / imported-path fixtures remain unavailable; no decoding or speculative N7K reuse. No other R3-R7 changes. Native PostgreSQL, etcd, Pacemaker/Corosync, IPMI/LVM, XFS and RPM qualification deferred; no product release or full-regression claim. Historical contents retained verbatim below.

---

# SITE-04 approved R8 checkpoint distribution and OCF custody resource — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact parent: 695-file External-Epoch-Publication, SHA-256 `00f8ebdb328b3fdffa56cd3fa575d9e8b840543b707050a28d61bf98b9ad1225`. All six R6/R8 decisions remain approved for source development only. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance and defects unchanged. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 remains unqualified. Native gates 0/16 PASS (NOT_RUN), scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new roadmap stage or deployment.

## Actual source integration

- `netconfig.r8_transfer` exports the exact completed publisher receipt only from a protected custodian directory with no pending publication/staging, and verifies the exact current committed record, nonleased write-once audit key and same transaction modification revision, followed by a second current read. Revisions cannot decrease across the three linearizable reads. Export emits canonical JSON bytes, no private key or raw evidence file. Transfer is explicitly operator-mediated; the approved SHA-256 is conveyed over a separately trusted channel. Receiver must be quarantined with already enrolled protected predecessor, not bootstrapped from the bundle. `transfer.json` is root-owned mode 0600 in an independently provisioned directory mode 0700 outside restore scope, with trusted ancestors. Import checks exact raw SHA-256, canonical strict JSON, exact schema, exact predecessor, +1 epoch, same authority cluster, successor digest, monotonic revisions, and remote committed/audit readback. Uses the existing publisher lock, durable file creation and directory fsync. Writes a distinct transfer receipt, then stages and atomically replaces only checkpoint.json. Identical retry after interrupted staging/rename revalidates remote custody; conflicting/malformed artifacts HOLD. No automatic distribution, genesis, skipped epochs, rollback, privileged etcd write or self-mint. No signature infrastructure added: independent trusted digest approval and external protected custody are required operational prerequisites. A copy of a checkpoint is not itself proof of an independently protected failure domain. A host that misses an epoch and cannot match the exact predecessor remains HOLD; a documented independent recovery procedure is still required. No independent re-enrollment on the basis of a transfer receipt. Both commands use separate read-only mTLS credentials with read permissions on committed and exact audit keys. Single pinned endpoint; no automatic failover or total deadline for transfer CLI (use external bounded execution). Remote custody may advance after the final read; no transactionally coupled local/remote exclusion. The subsequent OCF read checks fresh custody again. All authority flags remain false.
- `netconfig.r8_ocf` and optional executable source `packaging/ocf/netconfig/custody-ready`: an OCF resource lifecycle specifically for custody readiness, not NetConfig services. Implements meta-data, validate-all, start, monitor, stop; unsupported actions return 3. Resource configuration via OCF_RESKEY_state_dir and OCF_RESKEY_runtime_dir, separate preprovisioned private root-owned 0700 directories; runtime directory must be unique to the resource on the local host and volatile, never restored. The state directory contains checkpoint.json and ocf-config.json with exact keys host, port, pin, ca, cert, key, owner, database_identity, storage_identity, recovery_plan_sha256. Identity hashes are externally verified expected values, not independently observed PostgreSQL/storage identities. TLS paths absolute, root-controlled trusted ancestors, final regular single-link files, private key not group/world accessible; validate-all parses CA and key pair offline. Start/monitor verify current published epoch and audit with pinned mTLS and exact expected owner/current Linux boot/DB/storage/plan, not an asserted fencing result. Hold the checkpoint lock through readiness-marker write/comparison. Only create a volatile marker on successful start, unchanged idempotent start, monitor returns 7 when stopped, 1 on stale/invalid or unavailable authority, no auto-refresh. Stop removes marker without network access; does not stop any other resource. Metadata advertises 25-second start/monitor timeout, 18-second in-process deadline (not a guarantee against uninterruptible OS I/O), 30-second suggested monitor interval, not a qualified failover/fencing deadline. Source wrapper uses fixed installed /opt/netconfig Python path, not installed/registered by packaging. No CIB edits, resource placement, service start/stop, quorum changes, STONITH, storage activation, writer admission or rejoin. External HA profile remains blocked at Manager bootstrap. Do not use this resource as the sole prerequisite for dependent writer start. Native Pacemaker/ocf-tester, quorum, OCF ordering and failure-policy qualification remain NOT_RUN. Existing custody reader/publisher, NX-API, local cutover and standalone runtime unchanged.

### Source-only invocation contract (not deployment instructions)

On the independent custodian, `python -m netconfig.r8_transfer export --state <private-custodian-dir> --host <etcd-endpoint> --port 2379 --pin <leaf-sha256> --ca <ca> --cert <reader-cert> --key <reader-key>` emits exact receipt bytes. Convey the exact bytes and separately approved digest to the quarantined receiver. With the already enrolled predecessor and `transfer.json` in its private independent directory, `python -m netconfig.r8_transfer import --state <private-receiver-dir> --host <etcd-endpoint> --port 2379 --pin <leaf-sha256> --ca <ca> --cert <reader-cert> --key <reader-key> --confirm-transfer-sha256 <approved-digest>` verifies and atomically updates checkpoint. Exit 2 on refusal or uncertainty; do not remove evidence or force retry. Retry only exact transfer under documented conditions. No live invocation authorized. OCF metadata/action interface follows ClusterLabs OCF resource semantics (https://github.com/ClusterLabs/pacemaker/blob/main/doc/sphinx/Pacemaker_Administration/agents.rst and https://github.com/ClusterLabs/resource-agents/blob/main/doc/dev-guides/ra-dev-guide.asc). Source only, not an approved deployment profile or fencing design completion.

## Verification and remaining obligations

Fresh pre-freeze focused run 148 PASS: 98 inherited transport/reader/publisher tests plus 50 new checkpoint distribution/OCF tests. Earlier 41 and 147 PASS runs retained, not additive. Tests include actual loopback TLS/mTLS and fresh subprocess OCF lifecycle; simulated etcd, scratch root-owned files, exact transfer retry after injected receipt/stage/rename/directory-sync errors, stale/conflicting/rollback/leased evidence, TLS file checks, concurrent local checkpoint lock and unchanged Manager external profile refusal. TLS test server connection-close/BrokenPipe diagnostics retained; final tests pass. Actual broader regression evidence belongs to detached report; do not infer full product green. No real cluster, native OCF invocation by Pacemaker, etcd quorum/RBAC, production storage, PostgreSQL, equipment, hardware fence or power-loss test. R8 independent operational custody protection/distribution, all-writer inventory and admission/exclusion (including old binaries/direct DB, remote collector credentials), physical fencing verification, controlled stale-host rejoin, independent-primary restore and native qualification remain open. The new resource manages custody readiness, not cluster-managed application service admission. R6 exact FX3 hardware readback and BGP import fixtures still unavailable; no qualified decoding implemented, no speculative N7K reuse. R3–R5/R7 partial scope unchanged. No new stages, no deployment, no premature SITE-05. Prior text retained verbatim below.

---

# SITE-04 R8 approved external custodian publication — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole exact parent: 693-file Approved-Transport-Custody, SHA-256 `1c60c0079630fa3a85e0b9509fb61bc405e1ab0ccb5dc2b53423eeacc3170e31`. All six owner approvals in SITE04_APPROVED_R6_R8.md remain approved for source development only. Earlier pending decision table is historical. Original 160 capabilities, 15 groups, 11 phases/gate, acceptance and known defects retained. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 unqualified; R1/R2 retained, R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. Native gates 0/16 PASS (NOT_RUN); scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new roadmap stage or deployment.

## Actual implementation

New `netconfig.r8_publish` external custodian CLI, separate from the existing application reader. The independent trusted custodian (not a NetConfig writer or restorable DB/Vault host) must provision an already enrolled etcd authority and a private root-owned mode-0700 state directory on independently protected storage, with trusted ancestors, separate restricted mTLS write credentials, pinned HTTPS endpoint, exact existing `checkpoint.json`, `successor.json` and four nonempty root-only evidence byte files: `recovery-plan.bin`, `fencing-evidence.bin`, `writer-exclusion.bin`, `rejoin-approval.bin`. Each evidence file bounded to 1 MiB; record/checkpoint bounded to 8 KiB, intent/receipt reads 16 KiB. Exact SHA-256 references in the approved successor bind those files; the trusted custodian must independently verify their meaning, origin, timeliness, signatures where required and actual physical exclusion. Hash equality is NOT evidence of real fencing. No genesis, authority replacement or automatic rejoin. Require exact successor digest confirmation, +1 epoch, same authority ID, current linearizable record matching protected checkpoint, nonleased key, unchanged exact prior etcd value and modification revision, and absent new epoch audit key. Exclusive local directory lock, O_EXCL durable pending intent with prior record revision and expected successor before remote transaction. etcd v3 `/v3/kv/txn` compares MOD/VALUE and audit VERSION=0, atomically puts the new committed record and exact new `/netconfig/custody/v1/audit/<epoch>` record, no lease, no failure writes. Same-cluster transaction response and exact committed and audit readbacks at the transaction revision required. Audit key is write-once under this tool's contract, not immutable against a privileged etcd administrator. Local durable receipt describes remote commit observation; stage and fsync next checkpoint, atomic replace and directory fsync, then remove pending and fsync. Returned `custody_published` means observed commit and completed local publication only. No writer admission, fencing verification or HA rejoin; these flags remain false. Shared HTTPS helper requires an explicit custodian-write opt-in for the fixed txn path. Existing reader, NX-API, Manager external-profile refusal and standalone deployment retained.

Explicit `--reconcile-committed` reopens an unresolved durable intent, requires identical successor and evidence, exact digest confirmation, prior or exact new local checkpoint and same-cluster successor/audit at matching revision newer than observed prior revision. It only reads etcd, verifies existing staged artifacts and finishes local publication; no second txn, no automatic retry, rollback, epoch skip, reset or repair. No automatic resolution of an uncommitted CAS conflict, divergent record/audit or malformed pending evidence. Manual independent authority reconciliation remains required; never delete unresolved evidence to retry. Failures after remote commit may leave old local checkpoint and pending journal; failure after replacement may leave new checkpoint and pending; uncertainty during final directory fsync requires operator inspection. Separate etcd and local filesystem are not one atomic transaction. Tool is not a fencing mechanism, and does not verify independently managed infrastructure or enforce administrative immutability. State path protection, all-writer exclusion, protected backups, external epoch high-water distribution, real trusted evidence ingestion, exact least-privilege etcd authorization, finite externally enforced operation deadline and authorized operator execution remain deployment prerequisites. Single pinned endpoint, no automatic failover. Socket timeout is not a total deadline. Existing Manager refusal must not be removed until full actual admission and fencing integration. Never run publisher on app nodes; application credentials must remain read-only. No deployment or invocation against actual authority is authorized.

Reference: etcd v3.6 API https://etcd.io/docs/v3.6/learning/api/ ; gRPC gateway https://etcd.io/docs/v3.6/dev-guide/api_grpc_gateway/ ; security https://etcd.io/docs/v3.6/op-guide/security/ .

## Verification and outstanding work

Actual scratch directory, real loopback mutual TLS, simulated etcd transaction protocol, adversarial conflict/replay, lost reply, local disk error and actual scratch process SIGKILL after simulated remote commit, then explicit read-only reconciliation. Initial combined 67 PASS/15 FAIL caused by setgid inheritance in fixture directories (strict mode 0700 intentionally rejected them). Fixture mode corrected; 82 PASS, extended 97 PASS, final pre-freeze 98 PASS. Raw logs preserved, no additive pass counts. TLS server diagnostic BrokenPipe/connection-close messages observed and retained; no failed test in final focused run. Broader fresh test evidence is in detached verification and logs. R6 exact FX3 physical hardware report fixtures / ASIC readback semantics / imported-path provenance still unavailable; no N7K parser reuse, raw capture policy change or invented evidence. R8 still requires external custodian high-water distribution/protection on independent infrastructure, native etcd quorum/RBAC, actual Pacemaker/Corosync/QDevice/IPMI/HA-LVM/XFS integration, all-writer admission/exclusion, explicit stale-host rejoin, independent-primary restore and native qualification. Source development of those obligations remains authorized; no repeat approval needed. R3–R5/R7 original partial scope unchanged. No SITE-05 advance until original source dependencies satisfied. No native device, PostgreSQL, etcd, cluster, fencing, physical storage, browser, RPM, scale or release qualification. No live actions, deployment or new roadmap stage. Earlier historical evidence retained verbatim below.

---

# SITE-04 approved R6/R8 integration — 2026-12-09

PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole parent: 687 files, SHA-256 `169a7d8f7b41a04850e7e3cb0b71c8831c272fa18d224d768ccbdc5530de5b9b`.

Owner explicitly approved R6-D1, D2, D3 and R8-D1, D2, D3 for source design/development only. No live enrollment, equipment access, installation, fencing, credential rotation or deployment authorization. See SITE04_APPROVED_R6_R8.md for the preserved decision review and exact implementation limits. All 160 capabilities, 15 groups, 11 phases/gate, original acceptance and known defects are retained. R1/R2 corrected; R3/R4/R5/R7 PARTIAL unchanged; R6/R8 OPEN with partial implementation; SITE-05 NOT_STARTED. SITE-04 acceptance remains 「隔離子網可收集，憑證限站點與設備範圍。」 unqualified. Native gates 0/16 PASS, NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false.

## Delivered source

- R6: opt-in `NETCONFIG_SITE04_NXAPI=1` and negotiated collector capability `nxapi_reports=1`. Existing site assignment, Vault, worker, spool and archive. `vault nxapi-set` dedicated per-device enrollment requires operator-confirmed restricted read-only account; exact site, managed ID, host, serial, leaf certificate pin, and explicit IPv4 VRF/prefix pairs. Reference N9K-C93180YC-FX3 / NX-OS 10.4(8)M. Fixed port 443; at most four scopes, 300-second interval and existing worker 30-second hard deadline. No SSH, arbitrary command, redirect or configuration operation. CA/hostname verification and leaf pin before sending credentials. Fixed show version (before/after), inventory, module, forwarding and BGP diagnostic queries. Validate reported identity, uptime bracket, slots, exact command completion. Archive bounded scope and envelope hashes only, no raw report or credential material; same-job nonce dedup within retained archive. Administrator history through existing site SNMP history, scope all. Unsupported/failed responses Unknown. This is authenticated diagnostic acquisition, NOT qualified ASIC-installed forwarding, imported-path provenance, packet behavior or negative authority. Existing N7K offline decoder not applied to FX3; sanitized actual model/release hardware fixtures and qualified decoding remain required. Device AAA/ACL and credential rotation require separate real configuration and qualification; local enrollment confirmation is not proof of device RBAC. No production capacity or full native device support claim.
- R8: `python -m netconfig.r8_custody` read-only inspector, fixed etcd v3 `/v3/kv/range`, non-serializable (linearizable) lookup of exact `/netconfig/custody/v1/committed` key, mTLS, endpoint pin, expected cluster ID, key revision/lineage, nonleased key and strict schema. Compare canonical record digest and epoch to independently provisioned protected high-water checkpoint, plus expected owner, current Linux boot ID, database/storage/recovery plan identities. No cached fallback. Result custody match or HOLD; writer_admission, fencing_verified and ha_rejoin_authorized always false. Single configured endpoint, no automatic failover. Local file protection is necessary but does not prove independent custody; operator must provision checkpoint outside the restorable host/state. Socket timeout is not a total operation deadline. Use bounded external invocation for diagnostics. No etcd writes, epoch publisher, Pacemaker integration, physical fencing, all-writer admission or explicit rejoin executor delivered. Approved external architecture retains Pacemaker/Corosync/QDevice/IPMI/HA-LVM/XFS and independent three-member etcd custody; no duplicate authority engine. `NETCONFIG_R8_EXTERNAL_PROFILE` nonzero/invalid refuses Manager bootstrap until complete admission integration exists; this is NOT a universal fence against direct DB/older binary writers. Existing standalone and same-cluster cutover unchanged. The external profile is not activatable.

## Verification and outstanding work

Initial focused 54 PASS/2 FAIL (strict TLS fixture CA missing key usage), corrected test certificate extensions only; final 56 PASS. Actual local TLS/mTLS, synthetic protocol envelopes, SQLite spool/archive and custody validation. Earlier failures retained. See detached verification and raw logs for fresh selected regression; do not infer native qualification. Remaining R6 actual model-specific report capture/decoding and provenance; R8 external custodian publication/high-water protection, real quorum/fencing/storage integration, all-writer exclusion, controlled rejoin and native evidence; R3–R5/R7 remaining original scope unchanged. No new roadmap stage. No deployment.

All preceding historical text retained verbatim below.

---

## 2026-12-09 — SITE-04 RFC 4293 neighbor index interoperability (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO)

Sole exact parent `6a83860449ab6e8007b140609f9374f983f7c50f9f3bf27ec37acb75cc4bd598`, 686 files, verified before source modification. R1/R2 retained; R3/R4/R7 PARTIAL unchanged, R5 PARTIAL corrected, R6/R8 OPEN; PARITY-07 PARTIAL. Original 160 capabilities / 15 groups / 11 phases including gate, original acceptance and known defects retained. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; SITE-05 「固定允許命令，不變成任意遠端 shell。」 retained, NOT_STARTED because original source dependencies incomplete. No new roadmap stage, schema, version, RPM or deployment.

### R5 — RFC 4293 modern IP-MIB acquisition

RFC 4293 (https://www.rfc-editor.org/rfc/rfc4293.html, ipNetToPhysicalEntry, IfIndex, NetAddressType, NetAddress, PhysAddress, Type and State definitions) declares modern index objects 1/2/3 not-accessible. The previous positive collector required address/family column values; a standards-conforming agent can return only readable columns and exact indexed OIDs. Six new end-to-end tests fail on the exact parent (Unknown instead of observed). In the existing negotiated positive-network and mapped positive-route neighbor modes, decode and validate the exact canonical unscoped IPv4/IPv6 index (ifIndex 1..2^31-1, matching family and length, exact octets, no unspecified/multicast); reject malformed/mismatched indexes. Existing GETNEXT starting bases for .2/.3 are retained as optional compatibility diagnostics, not required coverage; if a nonstandard agent returns those columns, verify their consistency with the index. Contradictions become missing_join diagnostics, cannot be candidates for negative proof. Count only requested readable columns as required for coverage; index-only and incomplete readable rows are not full coverage. No change to the central/unnegotiated neighbor collector or legacy ipNetToMedia fallback. Do not infer support for scoped InetAddress types or arbitrary MIBs.

Reuse the same canonical index decoder for existing opt-in authenticated explicit invalidation. Unscoped reads exact ipNetToPhysicalType (column 6) twice, requires explicit invalid(2), exact response OID and existing authenticated engine/boot/uptime, prior dynamic mapping, exact scope and transaction checks. Mapped route neighbor reads exact readable PhysAddress and Type (4,6) twice and preserves exact MAC and existing historical anchor checks; never writes central canonical topology for a mapped scope. Not-accessible index columns are no longer requested with GET. No new negative scope, no empty or NUD-only invalidation, no guessing absent rows. Existing wire/report fields and budget retained. Index evidence is device/agent reported, not independent physical identity or forwarding proof. Mixed versions not qualified; previously malformed or omitted observations are not repaired retroactively. Existing seven-day archive and storage limits unchanged. Earlier UUID, traversal, Cisco profile and LLDP statistics untouched.

Focused final run 210 PASS = 180 existing affected + 30 new cases, synthetic SNMP wire with actual local SQLite admission, scoped invalidation and mapped historical retention. Exact parent contrast 6 FAIL on the new conforming-agent cases after confirming imported parent module path. Initial wrong-root contrast inadvertently used the working source, excluded as parent evidence. Preliminary affected runs 177 PASS/3 FAIL each (optional nonstandard index compatibility); new-only 26 PASS/4 FAIL (compatibility and observation-time fixture). All raw logs retained, including original mixed SNMP failure and 3/3 isolated passes. Final exact-source and independent clean-extract regression in detached verification, not additive. No live equipment qualification.

### Remaining source dependencies — no speculative continuation

R6 OPEN. Original handover latest Remaining-Source-Gap-Review, SITE04_PER_PREFIX_HARDWARE_OFFLINE.md and SITE04_VRF_LEAK_HISTORY.md explicitly separate RIB/CEF/aggregate/RT/offline decoding from trusted live ASIC or leaked-prefix acquisition, and exclude importing SITE-05 SSH. A supported equipment family/model/software release and its documented per-prefix hardware/VRF read-only acquisition interface, verified device identity and binding, truncation/coverage contract and representative fixtures are required before integration. If only SSH is reliable, a user-approved dependency/scope decision is required; do not silently advance SITE-05. R8 OPEN. Original review, SITE04_OFFLINE_RESTORE_FENCE.md and existing HA/restore sources retain cooperative V10/DB/local marker and same-cluster retired-source cutover boundaries, not independent multi-host custody. A user-approved deployment/trust architecture (external fencing and durable epoch authority, protected identity of every writer, stale-host exclusion and explicit controlled rejoin/restore procedure) is required before implementing independent-primary recovery. Existing local checks and PostgreSQL cutover unchanged. R3 complete cross-window reconstruction/context scale, R4 supported vendor coverage, R5 other defensible visible-table negative contracts, R7 permanent physical identity/full history remain partial; do not create repetitive variants to claim closure. Original acceptance, defects and evidence not waived. No new source integration for R6 or R8 this continuation. No native PostgreSQL/site tests (0/16 PASS), real devices, isolated subnet, TLS, browser, scale, mixed-version, HA/restore, RPM or full-product qualification; defer unavailable gates. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`. No live equipment, deployment, Git or production database mutation.

All preceding historical text retained verbatim below.

---

## 2026-12-09 — SITE-04 reported LLDP cache statistics integration (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO)

Sole exact parent `b8fbc4fa5083bac83d3c08cb39144177e8c95cdf22291894e0cc767d13465272`, 685 files, verified before modification. Original 160 capabilities / 15 groups / 11 phases including gate, acceptance and defects retained. R1/R2 retained; R3/R4/R7 PARTIAL unchanged; R5 PARTIAL improved; R6/R8 OPEN; PARITY-07 PARTIAL. SITE-05 NOT_STARTED because original source dependencies incomplete. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; SITE-05 「固定允許命令，不變成任意遠端 shell。」 retained. No new stage, schema, version, RPM or deployment.

### R5 — negotiated LLDP-MIB statistics acquisition and historical access

Default-off `NETCONFIG_SITE04_LLDP_CACHE_STATS=1` extends existing positive-network and adjacency-lifecycle authenticated SNMPv3 chunked assignments. HMAC-bound job flag `lldp_cache_stats:true` requires collector capability `snmp_lldp_cache_stats=1`; unsupported collectors receive no LLDP job when this mode is enabled (no downgrade). CDP and unflagged LLDP unchanged. Read-only exact scalar GETs for LLDP-MIB `lldpStatsRemTablesLastChangeTime`, `Inserts`, `Deletes`, `Drops`, `Ageouts` (.1.0.8802.1.1.2.1.2.1.0 through .5.0) before base collection and after both existing strict accessible-table sweeps. Require equal validated unsigned-32 values, last-change no later than opening uptime, and existing authenticated engine/boot/uptime, local identity, table/port boundary and base consistency. Optional `lldpStatsRxPortAgeoutsTotal` (.1.0.8802.1.1.2.1.2.7.1.7) exact GETs for every already validated LLDP local admin port after each sweep, bounded to 128 ports in batches of 16 per GET (up to 8 per sample); both samples must have exactly the anchored port set and agree. Unsupported/incomplete per-port stats remain Unknown while valid global bracket may remain; two valid but disagreeing per-port samples withhold enhanced lifecycle evidence. Missing/changed global stats withhold enhanced lifecycle evidence, keeping independently collected base where feasible. Worker timeouts and storage limits unchanged. No counter wrap/reset reconstruction or arbitrary MIB assertion. Existing legacy report shapes validate when not using new negotiated flag. Controller validates exact assigned flag and strict report shape; authenticated agent reports not independent device signatures. No deletion of canonical links, TTL-cause attribution, forwarding or hardware authority, or physical identity claim.

Existing admitted archive history and admin no-store detail show global counters and optional port values, with numeric observed differences only across exact adjacent live receipts under same site/generation/instance/device/category/job key, stable engine/boot/local identity, monotone uptime and nondecreasing global samples. Per-port comparison also requires identical receive-enabled reported local port identity and mode, and nondecreasing counter; missing or regressing values remain Unknown. Raw numerical differences are not exact event counts: wraps, resets, transient changes, missing/hidden entries and shared counters may defeat inference even when samples are nondecreasing. No individual neighbor age-out attribution, no claim that unchanged statistics prove absence or coherent snapshots. Existing historical non-reobservation semantics and authority remain report-only. Seven-day raw archive retention applies; no new storage engine or retention policy. Additional reads can exhaust worker deadline; mixed-version not qualified. Specifications, not native evidence: https://mibs.observium.org/mib/LLDP-MIB/ ; https://www.h3c.com/en/d_202410/2282233_294551_0.htm ; https://mibs.observium.org/object/LLDP-MIB/lldpStatsRxPortAgeoutsTotal ; https://www.netconfcentral.org/modules/LLDP-MIB/2005-05-06/source/raw/ .

Final focused pre-freeze run 39 PASS, including full synthetic SNMP response collection, malformed reports, counter discontinuities, optional port absence, controller/SQLite admission, admin HTTP and canonical topology preservation. Preliminary 24 and 38 PASS runs retained separately, not additive. Detached exact candidate evidence reports actual regression outcomes. Preserve earlier mixed SNMP timing failure and 3/3 isolated passes; do not claim full-product regression. R3 complete cross-window reconstruction/context scale, R4 supported vendor coverage, R5 additional authoritative visible-table negative contracts, R7 permanent physical identity/full historical reconstruction remain partial. R6 authenticated live ASIC/per-prefix and leaked-prefix acquisition remains OPEN: offline decoder and RIB/CEF/counters are not substitutes; no trusted supported acquisition transport in SITE-04, do not pull in SITE-05 SSH. R8 independent cross-host custody, all-writer fencing and controlled rejoin remain OPEN: prior same-cluster cutover is not independent fencing; no new speculative authority. Native PostgreSQL/site 0/16 PASS, NOT_RUN; real devices, isolated subnet, TLS, browser, scale, mixed-version, HA/restore, RPM and full-product qualification deferred. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`. No live equipment, deployment, Git or production database mutation.

All preceding historical text retained verbatim below.

---

## 2026-12-09 — SITE-04 linked route traversal and Cisco vendor integration (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO)

Sole direct parent `6a8179a2c108fa3ea0745588bab3321436d5bae9349e63c35e1d424bee3c4ec1`, 683 files, verified before modification. Original 160 capabilities / 15 groups / 11 phases including gate, all acceptance and defects retained. R1/R2 retained; R3/R4 PARTIAL improved; R5/R7 PARTIAL unchanged; R6/R8 OPEN; PARITY-07 PARTIAL. SITE-05 NOT_STARTED due to unresolved original source dependencies. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; SITE-05 「固定允許命令，不變成任意遠端 shell。」 retained. No new stage, schema, version or deployment.

### R3 linked reported traversal

Under existing opt-in `NETCONFIG_SITE04_ROUTE_RESUME_PAGES=1`, reuse durable route scope and existing historical versions, without new collector or storage engine. Up to 32 linked windows: exact receipt sequence/digest/time, start/last index, count scanned/positive, digest of ordered positive indexes, tail, engine/boot, uptime and claimed count. Root starts a new chain; subsequent windows require matching count/epoch, exact cursor and increasing receipt/observation order. Unknown, gaps, conflict, assignment retirement, expiry or cap stop evidence continuity. A root at an epoch boundary may require a subsequent fresh root. Exact retained index-set provenance is verified before reporting a chain: root_prefix_reported, root_to_tail_count_matches/differs, positive_provenance_gap/invalid. Existing admin route inventory `inventory_traversal=1` filters to verified retained chain rows, rejects invalid modes, preserves cutoff and binds pagination pin to mode; counts before paging. Existing historical versions retain admitted traversal evidence. Older unrelated retained rows cannot inflate the linked count. Reported traversal never sets complete=true or grants withdrawal, negative, forwarding or ASIC authority. Separate polls can observe same-count churn, so matching counts do not establish a coherent table snapshot. Chain records admitted reports, not proof the agent received controller acknowledgement; existing per-window confirmed progress retained. Digest binds index set, not an independent attestation of all values. No new retention or storage budget; bounded chain may be discarded on expiry/capacity. Native scale, mixed-version and equipment qualification remain outstanding.

### R4 Cisco vendor acquisition

Existing vendor profile registry gains `cisco.process-monitor`: CISCO-PROCESS-MIB cpmCPUTotal table columns 6/7/8/31 (reported CPU busy 5sec/1min/5min/15min, 5sec deprecated) and 17/19 (high-capacity used/free memory, kilo-bytes). Positive uint32 index 1..4294967295, nonpersistent across reboot; strict integer percent 0..100, memory capped by existing numeric range 0..10^12 kB (not entire uint64). No low32 fallback, aggregation, rate, health inference or physical identity authority. Unknown/unsupported observations stay Unknown. Six roots at 32 rows each, existing bounded profile machinery and positive vendor opt-in `NETCONFIG_SITE04_POSITIVE_VENDOR_IDENTITY=1`; legacy strict all-root mode can yield Unknown for partially supported tables. Automatic profile match under Cisco product subtree .1.3.6.1.4.1.9.1 replaces generic uploaded-MIB fallback for those products under existing registry rules; more-specific profiles may override. Actual support varies by product/firmware; no equipment qualification. Public specification references: https://www.cisco.com/c/en/us/td/docs/routers/access/1100/technical_reference/1100_mib_guide/isr1100_MIB/1100mib_03.html ; https://github.com/cisco/cisco-mibs/blob/main/oid/CISCO-PROCESS-MIB.oid ; https://mibs.observium.org/mib/CISCO-PROCESS-MIB/ . These are specifications, not native evidence.

Focused completed run 61 PASS (existing spool/restart 600-row integration and traversal/profile suite); initial focused 59 PASS before final filter tests. Broader combined preliminary command interrupted after 110 passing progress marks without a completed report; not counted. Final selected exact-source and clean-extraction regression reported in detached verification, not claimed here. Historical SNMP timing failure and three isolated reruns retained. No full-product regression claim.

R6 trusted authenticated live per-prefix ASIC-installed forwarding and leaked-prefix acquisition remains OPEN: offline decoder/RIB/CEF/counters do not establish this, and no supported trusted live acquisition transport within SITE-04 established. Do not import SITE-05 SSH. R8 previous same-cluster retired-source cutover retained; independent cross-host custody, all-writer fencing and controlled rejoin unresolved. No speculative authority. R5 remaining explicit negative contracts and MIB completeness, R7 permanent physical identity and full historical reconstruction remain incomplete; UUID functionality retained unchanged. Native PostgreSQL/site 0/16 PASS, NOT_RUN; actual isolated subnet, equipment, TLS, scale, native browser, mixed-version, cross-host, RPM and full-product qualification deferred. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`. No live DB or production mutation.

All preceding historical text retained verbatim below.

---

## 2026-12-09 — SITE-04 R7 reported ENTITY UUID acquisition and historical lookup (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO)

Sole direct parent SHA-256 `d3ca1239b78190f75b2ecd4bd550b59cde85ecb0479bb4aa027082835c204667`, 682 files, verified before modification. Original 160 capabilities / 15 groups / 11 phases including gate, acceptance and defects retained. R1/R2 retained, R3/R4/R5 PARTIAL unchanged, R7 PARTIAL improved, R6/R8 OPEN unchanged; PARITY-07 PARTIAL. SITE-05 NOT_STARTED because source dependencies remain incomplete. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; SITE-05 「固定允許命令，不變成任意遠端 shell。」 retained. No new stage, schema, product version, deployment or production mutation.

### Implemented R7 contract

RFC 6933 (https://www.rfc-editor.org/rfc/rfc6933.html), entPhysicalUUID `.1.3.6.1.2.1.47.1.1.1.1.19`, read-only UUIDorZero. Opt-in controller environment `NETCONFIG_SITE04_ENTITY_UUID=1`, with the existing authenticated ENTITY lifecycle flag and compatible SNMPv3 chunked collector (`snmp_entity_uuid=1`, negotiated signed `entity_uuid=true` assignment). Default OFF. Legacy collectors receive no UUID-enabled job; no silent downgrade. Existing lifecycle engine/boot/uptime/entLastChangeTime bracket covers repeated bounded UUID scans with exact base index set, ascending OIDs and two out-of-column boundaries. Read failure, missing/inconsistent column or invalid encoding leaves UUID unproven; independent valid base evidence retained where feasible. Zero-length and nil values are Unknown; duplicate values within the visible table are ambiguous. Only nonnil 16-octet values represented as canonical lowercase UUIDs. A separate UUID watermark detects inconsistent changed columns with stale change time across missing observations. Existing resource keys, lifecycle removal authority, route/forwarding authority and current administrative identity rules are unchanged.

Existing durable component inventory retains reported UUID/state. With existing permanent ledger enabled, first/changed qualified observations are captured transactionally in the same receipt projection, bound to site/device/assignment, managed ID, component index/class, engine epoch and exact receipt. No duplicate engine or new table. Unchanged repeated polls within same established evidence context do not create new batches. New binding/epoch, gaps or re-enabled capture may create new positive observations, not continuity assertions. Ledger capacity refusal rolls back projection and leaves pending receipt for retry. Historical admin page supports exact `reported_uuid` filter, optionally combined with `managed_id`, and existing cutoff/cursor; device-name filter cannot be combined with UUID. Matching receipt batches can contain other events. Scope remains site-local and admin-authorized. Empty page with continuation is not proof of absence; legacy observations cannot be backfilled from current names or values. Positive evidence is searchable across reindex and rename without merging recreated devices. Raw archive detail displays the report; current inventory does not claim physical identity.

UUID is agent-reported data: neither a global physical identity guarantee nor evidence of physical removal, identity continuity, forwarding or topology. Visible MIB completeness is not a full physical view. Unknown or duplicate values cannot identify a component. Optional reads increase GETNEXT workload and may exhaust existing worker deadline; no production scale limit changed. Existing bounded ledger/storage limits remain; no separate UUID index, arbitrary-time reconstruction or mixed-version guarantee. No actual device, TLS or physical identity qualification. Preliminary affected regression 142 PASS and corrected focused 33 PASS; the initial focused failure compared time-dependent display age instead of persisted state, corrected to exact persisted row comparison. Original failed log retained. Final selected source regression and actual artifact verification in detached report. Prior SNMP timing failure and 3/3 isolated reruns preserved as mixed historical evidence, not rewritten.

R6 trusted authenticated live per-prefix ASIC-installed forwarding/leaked-prefix acquisition remains OPEN: existing offline decoder and RIB/CEF/counter evidence are not substitutes, and no supported trusted live transport established within SITE-04. Do not pull SITE-05 SSH into this scope. R8 same-cluster retired-source cutover retained; independent cross-host custody, all-writer fencing and controlled rejoin remain OPEN. Remaining R3–R5 obligations and R7 full historical reconstruction/physical identity remain incomplete. Native PostgreSQL/site 0/16 PASS, NOT_RUN; real isolated subnet, equipment, TLS, multi-host, mixed-version, scale, browser, RPM and full-product qualification outstanding. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.

All preceding historical text retained verbatim below.

---

## 2026-12-09 — SITE-04 R8 retired-source PostgreSQL cutover (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO)

Sole direct parent SHA-256 `a236f57ee49e099dc6601142032af40914d39f0302d9a90f501d09c91c8da4ee`, 681 files, verified before modification. Original capability register (160 capabilities / 15 groups / 11 phases including gate), acceptance and known defects retained. No new roadmap stage, schema, version, RPM, deployment or production mutation. R1/R2 retained; R3/R4/R5/R7 remain PARTIAL and unchanged in this continuation; R6/R8 remain OPEN; PARITY-07 PARTIAL. SITE-05 NOT_STARTED due to unresolved original source dependencies. SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED; SITE-05 「固定允許命令，不變成任意遠端 shell。」 retained.

### Implemented bounded R8 contract

Existing offline `lifecycle switch-postgres-rollback` gains explicit opt-in `--verify-source-fence` (existing confirmations and exclusive recovery lock still required). Preconditions: trusted DBA has retired the old database on the same verified PostgreSQL endpoint/cluster and pre-restored/validated the distinct target; source disallows connections and has zero sessions and prepared transactions, target allows connections and is writable, not a template or recovery server, with zero other sessions and prepared transactions at admission. Probe uses TLS verify-full, explicit single host/user/password, GSS disabled, bounded catalog queries; requires suitable catalog privileges and a valid CA configuration. No automatic database disabling, session termination, or changes to a live server. Under local recovery lock, unchanged settings and the catalog witness must pass before pending epoch publication. Persist source/target names and OIDs, system identifier, endpoint and exact local epoch in existing settings; fsync and ready publication follow existing recovery contract. Recheck record and ready epoch at application construction and explicit database preflight, and recheck source closure, zero source sessions/prepared transactions, target and cluster identity on every new core database connection before application SQL. Close refused connections; no SQLite fallback with custody record. Existing online core settings mutation and chained/legacy switch or local snapshot restore cannot discard custody. Existing HA refusal and rejoin restrictions remain. `pg_restore` now requests `--single-transaction` with existing `--exit-on-error`; target names that could be interpreted as libpq connection strings are rejected.

This is a same-cluster retired-source admission contract, not independent-primary or cross-host fencing. Requires continuing trusted DBA custody; system identifier is shared by physical replicas, not unique primary authority. Does not prove all writers use the new software, exclude already-open target sessions after admission, recheck each statement, or authorize independent-primary failover/HA rejoin. Old mixed-version behavior is unqualified. Failed catalog preflight does not modify settings or recovery epoch (lock creation possible); failures after settings publication may leave pending recovery, requiring external recovery. No automatic chained cutover or custody reset. Atomic restore may have higher lock/transaction cost; no nontransactional fallback. Native PostgreSQL, driver and TLS unavailable; simulated catalogs, local settings/epoch, local HTTP and mocked pg_restore only. Focused affected tests 131 PASS including 57 new tests; final exact candidate regression reported separately. No live equipment/DB touched.

R6 trusted authenticated per-prefix ASIC-installed forwarding and leaked-prefix acquisition remains OPEN. Existing offline decoders or RIB/CEF/aggregate evidence cannot establish it; no device-specific trusted live transport is established within SITE-04. Do not pull SITE-05 SSH transport into this scope. Remaining R3–R5/R7 obligations and all previously recorded defects remain unchanged. R8 independent cross-host custody, all-writer fencing and controlled rejoin remain OPEN. Native PostgreSQL/site 0/16 PASS, NOT_RUN; real isolated subnet, devices, TLS, multi-host, mixed-version, scale, browser, RPM and full-product qualification outstanding. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`.

Specification references (not operational evidence): https://www.postgresql.org/docs/17/sql-alterdatabase.html ; https://www.postgresql.org/docs/17/view-pg-prepared-xacts.html ; https://www.postgresql.org/docs/17/monitoring-stats.html ; https://www.postgresql.org/docs/17/functions-info.html ; https://www.postgresql.org/docs/17/catalog-pg-database.html ; https://www.postgresql.org/docs/17/app-pgrestore.html .

All preceding historical text retained verbatim below.

---

# Current SITE-04 recovery and identity integration — 2026-12-09

Development only; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole parent 680 files, SHA-256 b737033ed43a319cee753ffd45c5fdea108f527d9dfab6a7a693ebc6e93a8b5f. All preceding content below is retained as historical context, not a new release claim.

R7: the existing administrator permanent-resource ledger supports exact captured managed-ID filtering across names, without current-name backfill or new storage. Bounded scan (20 batches and existing display budget); cursor tracks scanned records, not matches. Empty pages with continuation are not proof of absence. Legacy unidentified records remain unknown. No physical identity or arbitrary-time reconstruction.

R8: local restore rejects duplicate manifest entries, extra files, nested symlinks, retained HA-storage witnesses and unsafe configuration overlap before recovery mutation. Restored files and directories are flushed before publishing ready. Local recovered epochs cannot rejoin HA, grant cached HA scheduler eligibility or authorize HA Site SNMP transfer. This is a conservative fail-closed source decision, not a distributed custody mechanism. Legacy absent-marker semantics remain; other hosts and old binaries are not fenced by this marker. Later restore I/O failures may leave partial configuration with a pending epoch; offline operator recovery remains required. No new schema, distributed lease service or deployment.

R1/R2 retained; R3/R4/R5 unchanged PARTIAL; R6 OPEN (trusted authenticated ASIC/per-prefix and leaked-prefix acquisition absent); R7 PARTIAL; R8 OPEN (cross-host custody and fencing absent). Existing R6 offline parser is not trusted acquisition; remote SSH collection remains outside SITE-04, and SITE-05 is NOT_STARTED until original source dependencies are satisfied. Original 160 capabilities / 15 groups / 11 phases, known defects, acceptance and evidence remain unchanged. SITE-04 acceptance: 隔離子網可收集，憑證限站點與設備範圍。 SITE-05 acceptance: 固定允許命令，不變成任意遠端 shell。 Native PostgreSQL/site 0/16 PASS, NOT_RUN. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. See detached current verification for actual source tests and blockers. No production actions.

---

> **2026-12-09 SITE-04 functional continuation — controller-confirmed route progress and captured administrative identity (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole exact direct parent SHA-256 `737ea07e37c289e6e7b34e302c3b704400d97d55cfaa845d67431a1b77e259f8`, 679 files. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; PARITY-07 PARTIAL; SITE-05 NOT_STARTED. All 160 capabilities / 15 groups / 11 phases including gate, original acceptance and known defects retained. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 remains NOT_QUALIFIED. No new roadmap stage, product version, schema, V10 guard, capacity policy or deployment. scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. The confirmed-progress behavior supersedes the preceding local-spool-only resume semantics. See SITE04_REMAINING_SOURCE_DEVELOPMENT.md and detached exact-source verification. All previous text retained verbatim below.

> **2026-12-09 SITE-04 functional continuation — persistent route windows and retained historical checkpoints (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole exact direct parent SHA-256 `4a89115ff9b2ba216e8fb9256e822443594099dd21f2ad84a8427156a29e01bc`, 677 files. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; PARITY-07 PARTIAL; SITE-05 NOT_STARTED. All 160 capabilities / 15 groups / 11 phases including gate, original acceptance and known defects retained. SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 remains NOT_QUALIFIED. No new roadmap stage, version, schema, V10 guard, production capacity policy or deployment. scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. See SITE04_REMAINING_SOURCE_DEVELOPMENT.md and detached exact-source verification. All previous text retained verbatim below.

> **2026-12-09 SITE-04 continuation — bounded large exposed-MIB repeat scan, Junos profile, negative-evidence and authenticated epoch consistency (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole exact direct parent `3b0f37db83eaa0e77108439785083d992c0c7f7105dec65400c3032545dfa932`, 675 files. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; PARITY-07 PARTIAL; SITE-05 NOT_STARTED. All 160 capabilities / 15 groups / 11 phases including gate, acceptance and defect obligations preserved. Original SITE-04 acceptance 「隔離子網可收集，憑證限站點與設備範圍。」 not qualified. No change to V10 Guard, schema, version, production capacity policy, RPM or deployment. scope_complete=false; full_regression_green=false; installation_approved=false; release_eligible=false. See SITE04_REMAINING_SOURCE_DEVELOPMENT.md and detached actual verification. Historical text retained verbatim below.

> **2026-12-09 SITE-04 R3–R8 continuation — retained evidence access and epoch correction (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole exact direct parent SHA-256 `0a1e6976510a576062145f2ccb8252f251380482aa9bec023526dcb63a579e85`, 674 files. R1/R2 retained; R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. Original acceptance, known defects, 160 capabilities / 15 groups / 11 phases including gate, V10 Guard, schema, product version and all qualification obligations preserved. No new stage. No new RPM or deployment. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`. See `SITE04_REMAINING_SOURCE_DEVELOPMENT.md` and detached exact candidate Verification.md. All historical content below retained verbatim.

## 2026-12-09 — SITE-04 continued R3–R8 functional development (current source candidate)

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole direct parent `c5521f3a52ac4eac2a9c63c03604619b9369cf48c57052f2463ada9d5f49bef3` (672 files), verified against the full handover before changes. Original 160 capabilities / 15 groups / 11 phases including gate and every original acceptance/defect retained; `PRODUCT_CAPABILITIES.json` byte-identical. No new roadmap stage, version, migration, RPM, Git operation, native installation or deployment. V10 cooperative writer guard unchanged. R1/R2 corrected bounded; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN. PARITY-07 PARTIAL; SITE-05 NOT_STARTED because actual SITE-04 source integration is incomplete (not simply because native tests are unavailable). Original acceptance: 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED. Original SITE-05 acceptance: 「固定允許命令，不變成任意遠端 shell。」 No waiver.

### Implemented and bounded

- **R3:** `NETCONFIG_SITE04_LARGE_ROUTE_PAGES=1` additionally requires the existing `NETCONFIG_SITE04_LARGE_ROUTE_SAMPLE=1`, positive-route mode, explicit authenticated mapped v3 context and chunked assignment. Collector advertises `snmp_route_large_pages=1`; controller filters unsupported collectors and binds the new flag into existing assignment HMAC. One receipt scans up to eight successive windows of 32 status successors (256 scanned, not necessarily 256 active). Reuses the original single-window scan helper, strict GETNEXT, exact core-column GET, and authenticated engine/boot identity sampler; each page checks count and uptime before/after and the same engine epoch. Explicit increasing OID boundary, exact active row correspondence and count bounds are validated on admission and archived replay; a failed later page produces Unknown, not a partially accepted preceding page. Optional metrics/RT/FIB are not polled; no negative, complete-view, ECMP or path authority even when observed count matches. Existing 128 complete-row limit and 32 single-window default, 8/16 context configuration, deadline, result and storage budgets remain. All 130 positive rows retained in actual SQLite fixture; retained view displays at most existing 128 resources with truncation and true resource count. No persistent cursor, cross-receipt reconstruction, streaming unlimited tables, atomic device snapshot or higher capacity qualification. Same-count changes can evade bracket. New mixed-version dispatch/real-device behavior NOT_RUN.
- **R4:** add shipped `aruba.instant-ap.json` profile using existing matched vendor profile and normalization paths. AP product prefix `1.3.6.1.4.1.14823.1.2`, AI-AP-MIB `aiAPTable` entry `.1.3.6.1.4.1.14823.2.3.3.1.2.1.1`, columns CPU .7, free memory .8, total memory .10, status .11. Fixed six octet MAC index, canonical decimal, nonzero individual; 32 per root / 128 aggregate, nonnegative signed32 numeric and enum 1..2. Units and health not guessed: raw values, UNKNOWN health, not a physical identity assertion. Empty/non-VC table is Unknown, not removal. References: https://mibs.observium.org/mib/AI-AP-MIB/ and https://github.com/librenms/librenms/issues/18112 (community corroboration of AP family and limitations); https://gist.github.com/kkrumm1/df47e0869969194843c0de2df70dab86 (public MIB listing). No native AP/VC, version, unit calibration, all-device coverage or hardware FIB claim.
- **R5:** align existing unscoped modern IP neighbor negative candidate selection and archived validation with scoped conservative hint semantics. Require exact expected table receipt, no resource-hint truncation, canonical index, only compatible missing_identity/invalid_snapshot hint reasons; retain existing two authenticated address/type reads and prior exact projection, engine/boot/uptime and transactional fences. Contradictory/truncated/missing-table hints cannot trigger scoped removal. No broadened deletion, new MIB completeness, legacy BRIDGE negative contract or arbitrary MIB authority. Prior scoped legacy IPv4 invalidation unchanged.
- **R6/R7/R8:** no new code for these residuals. R6 reliable authenticated per-prefix ASIC-installed and leaked-prefix acquisition remains OPEN; R7 versioned history/permanent identity/missing intervening evidence remain PARTIAL; R8 cross-host epoch custody, writer fencing and restore/rejoin contract remain OPEN. Do not substitute RIB, CEF, aggregate counters, offline text, or RT policy for installed ASIC or actual forwarding. No approval for production capacity/retention/HA policy or live commands. Preserve all previous defect reports including NetFlow, central MAC parsing, topology expiry, access-port noise, menu categorization, one-minute scheduling, inheritance/discovery/SLA/HA, arbitrary MIB semantics, 375 GB SQLite shrink, installer permissions and missing PGVRF independent evidence.

### Evidence and next continuation

Final new focused/affected source group: 151 PASS, including 46 new cases. Preliminary new-only run 42 PASS/1 FAIL (incorrect test assumption about display cap; corrected to assert actual full durable resource count and 128 display cap), then 43 PASS. A broad preliminary run was interrupted before final refactor/R5 edits and is excluded; retain raw logs. Exact frozen source and independent clean-extract results are in detached Verification.md, including actual selected regression, failures, exclusions and native qualifications. Prior 1660 PASS per tree are inherited, not counted as new. Original full handover retains all supplied historical artifacts; new delivery binds exact parent and preserves original evidence. No release, installation, production or full-regression claim: `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`; native PostgreSQL/site 0/16 NOT_RUN; device, real TLS, HA/shared custody, restore, browser, scale, mixed-version, hardware/forwarding and RPM remain NOT_RUN.

Next within existing R3–R8: complete larger-table read/reconstruction and sustained context sizing without authority inflation, document/validate further vendor and negative MIB contracts, then reliable R6 per-prefix and R7 versioned evidence plus R8 cross-host writer/restore authority. Check original dependency/acceptance before SITE-05. No SITE-05 implementation in this candidate. No historic source re-upload required.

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

Final source focused 30 PASS and selected route/FIB regression 165 PASS. Exact clean archive evidence supplied separately. Live acquisition and device identity/time binding, hardware installation, HA, native PostgreSQL, AlmaLinux, RPM install/upgrade, full regression and earlier NetFlow/MAC defects NOT_RUN in this increment.

---

## SITE-04 continuation — Hardware FIB Evidence & Multi-Vendor Adapter Expansion (2026-12-08)

**Current development baseline: Hardware-FIB-MultiVendor; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Vendor-FIB-Cisco-CEF SHA-256 `4c5305f5ed852c36586089fc62c92597b8730b7f51c70fb6ae61d538e7841608`; all six detached parent checks and 582/582 parent manifest size/hash/mode verified. All prior sections below are historical. No version increment, schema migration, Git, RPM build, deployment or release approval. Historical embedded RPM and release manifests remain unchanged; detached candidate manifests govern this source.

New default-off `NETCONFIG_SITE04_FIB_RESOURCES=1` enables vendor-bound `route_fib_resources` in existing mapped authenticated SNMPv3 route jobs after `snmp_fib_resources=1` capability negotiation. Cached sysObjectID selects Cisco or Arista; live sysObjectID must agree with assigned vendor. Fixed read-only columns, no arbitrary commands, no credential fields. Old agents receive ordinary route assignments. The HMAC assignment identity binds configured adapter; disabling/changing it retires old evidence after the next admitted dispatch. Existing independent Cisco CEF switch remains supported. Cisco TCAM and Arista FIB summary/hardware capacity are aggregate observations, **not per-prefix hardware-install or actual ECMP evidence**. Hardware resource context identifies observed SNMP view only, not VRF attribution. No summation or inferred association to RIB or leaked prefixes. Other vendors, including Aruba/Fortinet, remain deferred. SITE-04 remains PARTIAL. Do not start SITE-05. Preserve all 160 capabilities, 15 groups, 11 phases/gate and original acceptance criteria. Native PG, actual equipment, scale, HA, AlmaLinux, full regression, RPM build/upgrade remain NOT_RUN. Prior NetFlow and central MAC defects not retested.

Selected source regression: 384 PASS, 0 FAIL, 2 native PG SKIP across 165 route/VRF/FIB + 83 authority/Collector/history + 131 SNMP/profile/Channel + 5 NI-7. New 35 tests included: negotiation, strict column/index/value validation, independent table failure, old CEF co-existence, disable/retire, SQLite ingestion/replay/history, HTTP graph, long index, uint32 wire decode and V5 refusal of V3. SNMP vendor responses simulated; no real device or live SNMP qualification. See detached verification and JUnit evidence for exact clean-extract results. No full regression claim.

---

## SITE-04 continuation — Vendor FIB Adapter (Cisco CEF), 2026-12-08

**Current development baseline: Vendor-FIB-Cisco-CEF; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent PGVRF-Metrics-RT-Policy SHA-256 `850f351dcd36dbc00d7b51635de03abc8f70db4de7267f4afe067f77eec5033a`. Parent ZIP verified; detached parent per-file manifest not provided. Historical release metadata and bundled historical RPM are unchanged and are not this candidate. The current detached candidate manifest and SHA256SUMS govern this development source. No version increment, Git, RPM build, deployment, new schema or release approval.

Final selected source groups: 130 route/VRF/vendor FIB + 83 controller/collector/history + 131 SNMP/Channel/profile/concurrency + 5 NI-7 = 349 PASS, 0 FAIL; 2 opt-in PostgreSQL cases SKIP. 27 new tests include default-off, legacy negotiation, real SQLite archive/replay, context isolation, malformed/overflow/timeout substitutes, actual local HTTP graph, and V4 refusal of V2. Cisco SNMP payload tests use substitutes, not real Cisco hardware or authenticated physical-wire qualification for this adapter. Existing dynamic guard checks now exercise exact V3-to-V4 policy on test doubles. Selected test groups are not full regression. Detached report and test evidence record actual clean-extract results; no inherited result transfer, native PG/HA/AlmaLinux/device/browser visual or RPM acceptance. Prior NetFlow and central MAC issues not rerun.

---

## SITE-04 continuation — PostgreSQL VRF Admission, Route Metrics & RT Policy (2026-12-08)

**Current development baseline: PGVRF-Metrics-RT-Policy; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Lifecycle-Recursive-Candidates SHA-256 `260313c5c77389fbce18f27792cf54b2ddc532289d1f77cb3986030a118e6181`. Historical records below remain historical; no product version/RPM promotion. Original 160 capability items, acceptance criteria, 15 groups and 11 phases including gate remain unchanged.

Final source selected groups: 112 focus + 74 controller + 122 worker + 21 PG/NI7 + 20 credential = 349 PASS, 0 FAIL. Credential selection excludes 33 tests. Two opt-in native PostgreSQL cases skip without the explicit qualification switch. New 29 local tests include real loopback UDP worker, v3-context substitutes, SQLite archive/replay and actual HTTP page tests; one new opt-in real PostgreSQL case is unexecuted. Initial new test run exposed missing to_regclass mock, corrected before final run. Final detached report records exact clean-extract results. No full regression or native acceptance claim.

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

### 本候選本地測試結果
兩組互不重疊測試：159 PASS（Collector、SNMP worker/controller、SNMP/Interface Channel），
137 PASS / 1 FAIL（Vendor/v3/concurrency/schedule/topology/feature/web/service/HA），合計 296 PASS / 1 FAIL。
失敗 `test_web_feature_controls.py::test_netflow_history_settings_roundtrip_and_access_guards`：
HTTP 200 但缺少舊文字 `Save flow history for 24 hours`；精確父版獨立重現同樣 assertion failure。
保留失敗證據，不以繼承缺陷當作 PASS，不順手修正無關 NetFlow。
新增 controller 測試含配對／Vault／TLS admission gate／v3 credential whitelist、FortiGate
Vendor/alert/Channel、64-bit counter、>16 KiB 分段、重送、拒絕壞 digest、鄰居與來源撤銷；
測試為本地 SQLite / synthetic observations，不等同真實 HTTPS collector-to-device 資格。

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

# R67.2 corrective RC — current testing truth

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

## Interface Channel / counter validation — 2026-12-07

Final non-Git hygiene: 5 PASS. Changed Python source compilation: 16 files PASS.
Credential-pattern scan of the two new modules, test and guide found no embedded
private keys or token patterns. Capability catalogue: 15 groups / 160 items PASS.
Source SBOM/manifest: 543 files PASS, regenerated after this final note.
All these checks are separate from the related runtime regression counts.


Initial integrated related regression: 270 PASS. Final affected subset after
notification/throughput/storage-reserve follow-ups: 157 PASS. Counts overlap
and are not summed. Intermediate checks (95/147/160 PASS) also overlap.
The final subset covers interfaces, Sensor API, MC-4 alerts, shared conditions,
operator workflow, seven-day and daily retention. Earlier integrated coverage
also includes vendor/service/Ping adapters, MC-1/2/3 and topology identity.

Counter cases cover exact unsigned values above signed BIGINT, missing/invalid
values, HC selection, proven single wrap, ambiguous intervals, reset/uptime/
discontinuity/source/identity/capacity changes and epoch restart. Integration
covers error/discard increments and recovery, throughput limits reaching the
existing lifecycle, preservation of confirmation timing, snapshot rollback,
rename, cache deduplication, disable/re-enable and unknown-metric notification
eligibility. Low-space tests retain current rates and external feed while
stopping local rate and bundled history.

Manager.snmp_poll is tested through persistence/normalization with simulated
protocol responses, including actual uptime propagation and failed/empty walk
retention. This is not a real SNMP-device test. PostgreSQL DDL/widening and
existing hardening source tests passed in related subsets; actual PostgreSQL
upgrade/locking remains NOT_RUN.

Legacy selftest ALL PASS after fixing its synthetic orphan-device and zero
ifindex fixtures; production constraints were not relaxed. The real concurrent
reader/writer selftest also passes. Initial test failure counted all Sensor
history instead of interface history; the corrected assertion now specifically
proves no duplicate interface samples while preserving other summary behavior.

Headless Edge: two interfaces, three compact charts, keyboard-readable point,
real form selection/save, return to the same interface and SNMP tab, 15-second
saved-data refresh, mobile 390px dark mode, no whole-page horizontal overflow
and zero page-script errors. Network polling was made fail-closed for reads.
Saved policy was checked in the isolated database. Desktop and full-page mobile
screenshots were inspected:
C:/Users/mattlai/AppData/Local/Temp/netconfig-interface-browser-o4c4x2fo.
The first element-only mobile screenshot included the sticky header; full-page
capture verified the actual layout without changing unrelated header behavior.

Ruff passes changed modules/new tests except explicitly retained legacy style:
snmp.py E402/UP041/UP031 (three findings), postgres_core.py F841 (one finding).
Selftest's old E402/W291 style baseline is not refactored. These are not described
as clean. No full product suite, live device, AlmaLinux/systemd/SELinux or actual
PostgreSQL PASS is claimed. No Git, RPM, release bump or live database operation.
Existing 67.16 RPM hash remains
5cc2d4dfa67dadbd73f2bd756b209ce77233fb5cab3d24ef2253f4ef637a3871.

## SNMP measurement Channel validation — 2026-12-07

Final custom-profile compatibility follow-up: **112 PASS, one deselected**,
covering SNMP/profile/evidence, services, Sensor API and MC-4 alerts. This follows
the 261-case and 149-case runs below; all three overlap and are not summed.
Custom non-vendor-prefixed identities now use the same freshness, failed-poll
invalidation and rename path. Old identities not representable by the typed
Channel contract retain the scalar path rather than aborting other collection.

Final non-Git hygiene: 5 PASS. Capability catalogue: 15 groups / 160 items PASS.
Source metadata: 539 files PASS. New adapter/test/guide credential-pattern scan
found no embedded private keys or token patterns. Existing 67.16 RPM SHA-256:
5cc2d4dfa67dadbd73f2bd756b209ce77233fb5cab3d24ef2253f4ef637a3871.


Integrated related run: 261 PASS, one POSIX-permission test deselected.
After failure/partial-walk identity repairs, the final affected subset:
149 PASS, one deselected. Counts overlap and are not added. The 149 cases
cover SNMP adapter/profile/evidence, service channels, confirmation and Ping.
The broader run also covered Sensor API, MC-1/2/4, retention and operator workflow.

New regressions include source timestamps, table oldest-field provenance,
cache deduplication/write budget, nine CPUs in one chart, unrelated-device
isolation, actual canonical alert confirmation/recovery, replay after policy
edits and interrupted first-alert persistence, rename, stale/failed/removed
evidence and notification suppression, host CPU/RAM/disk units, invalid values,
hardware alarms, VPN lookup/recovery, declared temperature units and the 2 GiB
history guard. Failed polls preserve identity and restart confirmation only
on genuinely new data; partial walks preserve omitted identities as Unknown.

Headless Edge passed real form saves (warning/confirmation and disk used_gib
primary), grouped CPU display, 390px viewport and dark theme with zero page
script errors. Desktop/mobile screenshots were inspected:
C:/Users/mattlai/AppData/Local/Temp/netconfig-snmp-browser-gv3j4bvn.
The first attempt used an expired temporary Playwright path; retry used the
bundled runtime successfully. No live device was contacted.

Legacy selftest ALL PASS. Ruff passed changed runtime/new tests; the unchanged
vendor_profiles.py style baseline has 16 E401/UP034 findings, explicitly ignored
for that legacy file only. No broad formatting/refactor was performed.
The deselected tests/test_snmp_vendor_profiles.py::test_install_remove checks
POSIX 0640 mode, which Windows cannot establish. It remains NOT_RUN for Linux,
not a product PASS. No full product suite or real PostgreSQL/AlmaLinux/device
qualification is claimed. No Git, RPM, version bump or live database operation.

## Service Channel integration — 2026-12-06

- Final broad related regression: **280 PASS**, covering service adapters,
  MC-4 alerts, schedule, site collectors, Ping/channels, confirmation rules,
  Sensor API/MC-1/MC-2, 7/30 retention, Web/operator workflow, HA and responsive
  cleanup. This is not the full product test suite.
- After propagating the original observation time into first-fault events,
  the affected service/MC-4/site subset passed **54 tests**. These overlap the
  280 cases and are not added together.
- Fault-injection tests prove initial-fault, recovery and severity projections
  recover after partial persistence, without duplicate samples or a new
  active alert ID. Replay, policy edit between retries, out-of-order data,
  ownership rotation/release, stale results and device rename are covered.
- An actual isolated loopback HTTP worker produced raw data, two legacy scalar
  observations and one bundled sample. No device network is contacted by GET.
- Headless Edge: TCP/HTTP/TLS groups, HTTP details remain open after 16 seconds,
  primary/limits/trigger/recovery form save, theme toggle and 390px viewport;
  zero page-script errors. Desktop/mobile screenshots were inspected.
  Temp evidence: netconfig-service-ui-20261206.png and
  netconfig-service-mobile-20261206.png under the user's local Temp directory.
- Legacy selftest ALL PASS after its Application/System display fixtures gained
  an empty Channel reader. Existing device-type isolation checks remain.
- Changed production Python/new tests compile. Credential-pattern checks on the
  new adapter/test/guide found no embedded private keys or token patterns.
  Existing selftest lint has seven pre-existing E402/W291 findings; they were
  not silently described as clean or refactored as part of this feature.
- Final non-Git source hygiene: 5 PASS. Capability catalogue: 15 groups / 160
  items PASS. Generated release metadata: 536 source files PASS. Ruff passed
  changed production modules/new tests; selftest lint passed only with its
  pre-existing E402/W291 findings explicitly ignored. No Git-index test or any
  other Git command was run.
- Real PostgreSQL, remote sites/devices and AlmaLinux/systemd/SELinux:
  **NOT_RUN**. Browser/SQLite/Windows evidence is not live qualification.
- No RPM build, release bump or production data operation. Existing 67.16 RPM
  SHA-256 remains 5cc2d4dfa67dadbd73f2bd756b209ce77233fb5cab3d24ef2253f4ef637a3871.
  It does not contain this source update. Remaining PARITY-01 work:
  SNMP/Vendor Channel migration and remote-site Ping.

## Channel 告警確認驗證 — 2026-12-06

本批最後相關回歸 123 PASS，涵蓋 tests/test_channel_conditions.py、
test_sensor_channels_ping.py、test_sensor_api.py、test_mc4_unified_alert_plane.py、
test_monitor_schedule.py、test_layered_retention.py、test_seven_day_retention.py、
test_optional_ha.py。這些數字和前批有重疊，不合併成全套測試數。

包含數值與布林確認、超限／恢復時程、上／下限緩衝、Unknown 與採樣間斷、
目標／來源／政策切換、正常重啟續接、真實 canonical alert 開啟與恢復、
Web/API/revision 權限、停用清除、每輪寫入預算和原有 7/30 清理回歸。
另明確驗證：未確認尖峰不能提早鎖住緩衝；恢復中離開安全範圍重新計時；
過期或缺失的正常值不能讓等待中的新故障假裝健康。

headless Edge：實際填寫 45 秒觸發、60 秒恢復、10 單位緩衝，保存並重新讀取
數值正確；等待原因可見，Reachable 緩衝欄禁止編輯，深色切換無腳本錯誤。
桌面 1280px 與手機 390px 截圖已檢視；寬表在內層水平捲動，不擴張頁面。
起初瀏覽器自動驗證把保存後 45.0 與輸入 45 當成不同字串；修正測試為數值
比較後通過，沒有為了該測試更改實際保存值。

legacy selftest RESULT: ALL PASS。本批未跑全套測試，亦未進行 AlmaLinux
systemd/SELinux、實際 PostgreSQL、多站或正式環境驗證。
先前自動核准審查用量限制曾阻止 UI 檢查；本次透過正常審查已完成，
未繞過權限。未操作 Git、RPM 或生產資料。

## PARITY-01 來源驗證 — 2026-12-06

- 243 項相關回歸 PASS：Ping/Channel、排程、Web、共用 Check now、API、既有 Sensor、
  告警、站點、HA、7/30 保存、清理與離線 rebuild。
- 最後補入新舊 Sensor 過期狀態一致性及獨立 Inventory 改名相容性後，針對受影響
  的 Ping/Sensor/API/MC-1/MC-2/MC-4 另跑 81 PASS；與 243 項有重疊，不加總。
- 測試包含真正 Windows loopback worker 的收集→正規化→目前狀態→歷史；
  另實際執行 127.0.0.1 與 ::1 各 2 包，兩者 Up。未用 mock 冒充 Linux Ping。
- headless Edge 檢查小圖與刷新：兩張圖，高約 113px；15 秒刷新保留控制項，
  零 page-script errors；另檢視 390px 行動版截圖。測試使用隔離資料庫。
- 來源衛生／版本／metadata 排除 cache 檢查 5 PASS；沒有執行 Git-index 測試。
- legacy selftest RESULT: ALL PASS；Ruff PASS；清單維持 15 組／160 項完整覆蓋。
- 沒有執行全套 Linux 或全套 Windows 測試，也沒有實際 PostgreSQL DSN、
  AlmaLinux systemd/SELinux 或遠端 Ping 驗證，這些均不宣稱 PASS。
- 既有 67.16 RPM SHA-256 保持
  5cc2d4dfa67dadbd73f2bd756b209ce77233fb5cab3d24ef2253f4ef637a3871；
  未建立、覆蓋 RPM 或進行 Git／生產資料操作。
- 清理流程不會自動縮小既有 SQLite 檔案；本批不對生產資料進行壓縮或刪除。

完整實作說明：[PING_CHANNELS.md](PING_CHANNELS.md)。
下一工作仍在 PARITY-01：舊收集器的 Channel 遷移、遲滯／持續時間及多站 Ping。
不要因單控制器 Ping 已可用便把整段或完整產品清單標記完成。

## 完整功能清單驗證 — 2026-12-04

本次清單驗證：15 組／160 項／原始 1–10 完整覆蓋；有效清單通過，
另以五種缺項、重複 ID、不安全來源路徑、錯誤分段及空群組確認會拒絕。
Ruff 檢查通過。文件與主檔漂移、來源換行／格式／版本一致性及 metadata
使用既有驗證檢查，結果 5 PASS；清單工具與 metadata 工具 Ruff PASS，
metadata 完整性 PASS（525 個來源檔）。已核對既有 67.16 RPM SHA-256 不變。
未重新跑監控執行測試，也未宣稱 160 項功能通過測試。

執行方式：

~~~text
python -X utf8 -B tools/product_capabilities.py --check
python -X utf8 -B tools/release_metadata.py --check
~~~

本次變更為規劃清單、產生工具、文件與來源移轉包清單；不是監控功能上線。
之前的執行測試結果仍保留在下一節，不能套用到本次新增的待實作項目。

## Optional features checkpoint — 2026-12-04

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

## Layered monitoring retention — 2026-12-01

267 related source regressions passed; one isolated PostgreSQL integration test
skipped without NETCONFIG_TEST_FLOW_PG_DSN; four qualification/POSIX-mode cases
deselected on Windows. Final compatibility checks passed 55 overlapping tests.
Do not sum these runs as independent coverage. Legacy selftest ALL PASS.

Tests cover actual Manager SNMP success/failure scope; all Core history tables;
calendar and raw cutoffs; weighted extrema/average; invalid/missing samples;
large integer flow totals; restart idempotence and rollback; idle/busy cleanup
and sign-in; bounded newest-point reads; low-space state/transition continuity;
authenticated daily Web views, escaping and VPN charts; and offline copy/apply,
low-space and concurrent-source-change refusal.

PostgreSQL SQL bridge results are offline evidence. The real PostgreSQL gate
was updated for seven-day detail/daily totals but skipped here. No full-suite,
375 GiB migration, real PG, AlmaLinux/systemd/SELinux/RPM upgrade or production
scale result is claimed. Metadata is regenerated after final docs and checked
separately.

## Approved 7+6 operator workflow — 2026-11-24

Final Windows source validation: 274 related regressions passed, one isolated
PostgreSQL test skipped because NETCONFIG_TEST_FLOW_PG_DSN was not configured,
and seven qualification/runner/POSIX-mode tests were deselected. This is not a
full-suite or live qualification claim. All 17 headless Edge workflow checks
passed with no page-script errors; browser probes used isolated fixture data.
Legacy selftest is ALL PASS. Node syntax checks passed for all three console
scripts; the changed runtime/test files passed Ruff. The two line-ending hygiene
checks passed. Release metadata is regenerated and checked after these notes.
No Git commands, RPM build, version bump or live deployment was performed.

The 21 new HTTP/persistence regressions in test_operator_usability.py cover
saved and redacted HTTP/TLS errors, unsaved Application tests, nonblocking and
idempotent tasks, per-device failed-only retry, role/CSRF/owner boundaries,
interruption recovery, passive refresh idle expiry, selected-device changes,
concurrent tag updates, copy identity/HTTP retargeting, save destinations,
canonical Settings return, disabled-device manual checks, service-start override
feedback, inconclusive UDP normalization and History-test permission denial.

Edge checks exercise filters, refreshed selection, selected-name review,
batch tags/checks, direct status navigation, searchable device switching,
tab-preserving return, progress/retry, copy/save paths, unsaved warnings,
Application tests, restored search/scroll, Settings and Traffic
pause/filter/failure-recovery feedback. They use fixture devices and a temporary
data home, rather than real vendor probes or PostgreSQL. Temporary dependencies
and browser artifacts stay outside the source tree.

## Release 67.13 configured-static route proof — 2026-11-11

Focused direct checks PASS for Cisco static-config normalization, normal manager
collection, additive SQLite migration and PostgreSQL schema projection,
confirmed static route persistence and graph resolution, REST/Web output,
dynamic-route and unproved-static negative cases, exact-interface resolution,
shared transit subnet handling, cross-VRF/duplicate ambiguity and off-link
rejection. Legacy selftest is ALL PASS.

The maintained Windows pytest runner was invoked but reports pytest unavailable,
so the full pytest suite is `NOT_RUN`; direct assertion execution is not
reported as a pytest result. Live Cisco/AlmaLinux and RPM qualification remain
`NOT_RUN`. Package identity advances to `2.0.0-67.13.el10`; offline RPM
verification remains distinct from live qualification. No Git operation was
performed.

The final unsigned helper artifact is
`dist/netconfig-2.0.0-67.13.el10.noarch.rpm`. Two builds with source epoch
`1794384000` are byte-identical; both independently pass RPM structure,
NEVRA, source-byte, file-mode, dependency and scriptlet verification. RPM
SHA-256:
`2badc97c4d44743fd3894effb30d6f1f1f75ec230c4ca352dff9d922dbe92f7c`;
payload SHA-256:
`5aea107168437fe9258a6353058d5c87adcd987f517f93e72f0c1b5fab78f907`;
118 payload entries, 573836 bytes. A first build with malformed release
`67.13el10` was rejected by the independent verifier and overwritten; it is
not the delivered artifact.

## NetFlow PostgreSQL history — 2026-10-22

Completed: **136 passed / 1 skipped / 0 failed** across NetFlow/history,
Operations, Web controls, DB settings, CSP/structure, operator wording, CSS,
metadata-cache and selected no-Git source checks. Legacy selftest ALL PASS;
93 Python files compile in memory. Ruff comparison against backed-up originals:
0 new findings, 8 pre-existing findings in the checked set. This is not a full
repository or live qualification PASS. An initial test bridge/case-placement
failure was repaired; an interrupted expanded run is not counted as PASS.

Focused offline tests exercise actual
history DDL/DML through a test-only SQLite bridge, queue/retry/idempotency,
24-hour boundary/idle cleanup, restart reads, exporter filtering, IPv6,
pending/committed deduplication, failure/fallback, UDP reception and Web controls.
These do not qualify psycopg/PostgreSQL syntax, locks, permissions or production
load. The separate opt-in real PostgreSQL gate is
`tests/integration/test_netflow_history_postgres.py`: set
`NETCONFIG_TEST_FLOW_PG_DSN` only to a disposable qualification database whose
account can create/drop an isolated schema. It verifies actual unsigned 64-bit
counters, idempotent writes, restart reads, exporter filtering and expiry.
No production connection is assumed. The skipped case requires that explicit
test DSN; PostgreSQL/AlmaLinux/service/load qualification remains NOT_RUN.
Existing RPM predates the new source; no package install qualification claimed.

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

## Operator-facing wording refresh — 2026-10-17

Validation: **119 PASS** (including **18 new console-copy page checks**); legacy
selftest **ALL PASS**; **14 changed/new Python files compile**; **10 runtime
modules retain identical non-text AST and machine-facing fields**. Ruff adds
**0 new findings**; 10 existing findings remain. Three qualification/platform
cases were deliberately deselected, not counted as PASS. No Git operations,
RPM build/install, browser visual acceptance or LIVE_RC execution were performed.

The 18 new checks request real localhost HTTP pages, parse rendered copy
separately from raw code/diagnostic records, reject internal slice codes and
implementation jargon, and verify stable monitoring/database form fields.
Existing regression retains viewer/admin, CSRF, XSS, exact-proposal approval,
profile management, System/Application isolation and PH-1 structure coverage.
Initial new tests used two incorrect page selectors and a quote-sensitive
HTML assertion; these were corrected to real routes/HTML attribute parsing.
The pre-existing docs-order assertion was corrected to canonical content.
Windows PTY remains fail-closed; no live SSH/PostgreSQL/AlmaLinux claim.

## Root-anchored Windows runner — 2026-10-16

The maintained runner is `tools/run_windows_source_tests.py` in the active source
tree `C:\Users\mattlai\Projects\netconfig`. It sets cwd, source imports and pytest
configuration from its own location, not the terminal's starting folder. From any
folder, first confirm the root with:

```powershell
python C:\Users\mattlai\Projects\netconfig\tools\run_windows_source_tests.py --print-root
```

Run local regressions with the same absolute script path followed by pytest
arguments, or use `--selftest` for the legacy selftest. Install pytest in your test
environment, or explicitly set `NETCONFIG_TEST_DEPENDENCIES` to an external pytest
dependency directory. No old workspace dependency path is embedded in this runner.
The Windows PTY import shim raises on real SSH/PTY calls; it never establishes
AlmaLinux/device qualification. The old `run_netconfig_local_tests.py` outside the
project is only a compatibility forwarder. See the
[workspace audit](WORKSPACE_AUDIT_2026-10-16.md) for this maintenance validation.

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
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Documentation reconciliation evidence — 2026-10-13

This maintenance pass synchronizes Markdown state and inventories every discovered Markdown file. Checks cover canonical release/schema/next-action consistency, classification and local documentation links, historical-pointer labeling, corrected R64 session-expiry truth, and Markdown-only file changes. It does not execute the full product suite, browser acceptance, a new RPM build or LIVE_RC campaign.

The September Vendor Profile checkpoint records 556 collected / 542 PASS / 14 SKIP / 0 FAIL and focused 8 PASS. These totals are historical checkpoint evidence, not current-tree qualification. The October corrective ledger records five profile-Web tests plus four NetFlow-diagnostic tests and reports a green full suite/no new Ruff findings without recording an exact aggregate; this pass does not synthesize one.

Application-only isolation is present in source. Dedicated System-only and mixed-type candidate regression/acceptance evidence must be confirmed during qualification; this pass does not claim those checks have run. All twelve mandatory LIVE_RC gates remain required against the newly frozen bytes. Earlier candidate evidence cannot be transferred after code or packaged-document changes. Release/artifact manifests and SBOM/checksums must be regenerated and verified when freezing that candidate.

> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.

**Recorded 2026-09-29 vendor-profile source evidence:** **556 collected / 542 PASS / 14 SKIP / 0 FAIL** across 12 bounded groups; focused Vendor Profile framework coverage is **8 PASS / 0 FAIL**; `compileall`, actual launcher `py_compile`, packaging/tool/qualification shell syntax, release-metadata check, and legacy selftest are PASS. The 14 skips remain explicit live PostgreSQL/protocol-service prerequisites plus the expected source-archive Git-metadata prerequisite. These are local/source gates only and do not promote the working tree beyond `IMPLEMENTED_TESTING_DEFERRED`.

R67.2 requires focused fresh-database/bootstrap tests, retained MC-11 authority regression, full bounded repository regression, clean-extract reproduction, deterministic RPM, artifact integrity and a fresh exact-candidate LIVE_RC matrix. No R67/R67.1 candidate-bound live evidence may be reused after these byte changes.

## R67.2 exact-candidate refreeze gate — 2026-09-26

The refreeze is documentation/manifest-only and does not alter runtime/API/schema/package identity. Qualification must nevertheless bind to the new exact candidate bytes. Required local refreeze evidence includes compatibility `source-manifest.sha256`, `R67_2_SOURCE_MANIFEST.json`, `SHA256SUMS`, deterministic release metadata/SBOM, POSIX-unzip byte/mode parity, archive CRC/path/symlink safety, deterministic offline helper-RPM rebuild/verification, focused R67.2 and MC-11 authority regression, and the bounded repository regression. These remain local/artifact evidence only; `LIVE_RC` stays 0/12 until executed in the required environments.

## Historical ledger

## R60 qualification closeout — 2026-09-24

**R60 local/offline and clean-extract qualification (2026-09-24):** repository regression is **418 collected / 410 passed / 8 skipped / 0 failed**; R60 focused lifecycle/qualification coverage is **24/24 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/Q2/R60 `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The dependency-free helper RPM contains **99 payload files**; two source-tree builds and two clean-extract builds are byte-identical and independently verified, SHA-256 `901142aab3041272d0929360bee1d555f5e5600fa428fd771bcbdceff75469ad`. The initial R60 campaign on the current non-AlmaLinux runner records **3 LOCAL_REGRESSION PASS / 0 FAIL / 0 BLOCKED_ENVIRONMENT / 10 NOT_RUN / 0 LIVE_PRODUCTION PASS** because destructive appliance hooks were not authorized/executed in this runner. These results do not promote R60 beyond `IMPLEMENTED_TESTING_DEFERRED`; live AlmaLinux R59→R60 upgrade/rollback, systemd/SELinux/reboot/crash/disk-pressure and PostgreSQL rollback-database gates remain separate live evidence.

## Recorded R60 qualification plan and evidence

R60 adds focused lifecycle and qualification regression plus a separate live qualification matrix. Local/offline evidence can prove snapshot integrity, restore semantics, package identity, deterministic helper-RPM construction, MC-11 authority preservation and qualification-runner behavior; it cannot prove AlmaLinux upgrade/rollback, systemd/reboot, SELinux, PostgreSQL recovery, or disk-pressure behavior. Those live gates use only `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.

The core live release criterion is: an injected/real failed R59→R60 upgrade must return to the prior R59 package and prior local working state, or stop as `RECOVERY_REQUIRED`; PostgreSQL deployments additionally require a checksummed pre-upgrade dump restored and validated in a separate rollback database before destructive upgrade testing.

## Q2 qualification-harness artifact closeout

The complete Q2 qualification-tooling source tree and clean system-unzip extract both pass **394 collected / 386 passed / 8 skipped / 0 failed**. Q2 focused harness coverage is **14/14 PASS**; MC-11 focused authority coverage is **12/12 PASS**. `compileall`, launcher/Q2 `py_compile`, shell syntax and legacy selftest are PASS. Clean-extract helper RPM rebuilds are byte-identical to each other and to the frozen R59 helper RPM, and the independent RPM verifier passes. Product runtime payload remains byte-identical to the frozen R59 runtime.

The Q2 harness source artifact remains qualification tooling over R59, not a new product release. Live production gates remain deferred according to the initial campaign matrix; project state remains `IMPLEMENTED_TESTING_DEFERRED`.

## Q2 local qualification closeout for this environment

The implemented Q2 harness was exercised on the current non-AlmaLinux runner. Repository regression after the Q2 tooling changes is **394 collected / 386 passed / 8 skipped / 0 failed**. Q2 focused harness tests are **14/14 PASS** and MC-11 focused authority tests are **12/12 PASS**. `compileall`, launcher/Q2 `py_compile`, packaging/tool shell syntax and legacy selftest are PASS. Product runtime payload is byte-identical to frozen R59, and two helper-RPM rebuilds remain byte-identical to the frozen R59 RPM (`af001a110e0d1eb6f3013f1608e1cf9159fecc2b590fccc2516738dc32a2d2a9`).

The first formal Q2 matrix selected 25 gates (the full-repository gate was recorded separately to avoid duplicating the bounded regression run): **3 LOCAL_REGRESSION PASS / 0 FAIL / 16 BLOCKED_ENVIRONMENT / 6 NOT_RUN / 0 LIVE_PRODUCTION PASS**. This is correct deferred truth for the current environment and does not promote the product. The evidence bundle is `netconfig-2.0.0-59-Q2-initial-qualification-evidence.zip`, SHA-256 `8feb30d7c57112321b21c0f6ad7ce712454a6a079712c11ebbedbd5cfc30181e`.

## Q2 Production Qualification Campaign

The Q2 harness is implemented and has focused regression under `tests/test_q2_production_qualification.py`. Machine-readable gate definitions are in `Q2_GATE_CATALOG.json`; execution is via `packaging/q2-qualify.sh`. Evidence bundles contain per-gate JSON/logs plus campaign summary and SHA-256 coverage.

Mandatory truth rule: a live gate may only be `PASS`, `FAIL`, `BLOCKED_ENVIRONMENT`, or `NOT_RUN`. `LOCAL_REGRESSION` PASS is never transformed into `LIVE_PRODUCTION` PASS. Missing OS/tool/module/credential/target/hook prerequisites are `BLOCKED_ENVIRONMENT`. Destructive gates that are not explicitly authorized are `NOT_RUN`.

Q2 live scope: AlmaLinux clean install/upgrade/rollback, systemd restart/reboot, SELinux enforcing, PostgreSQL migration/backup/restore/concurrency, real SNMP/SSH/syslog/trap/NetFlow-IPFIX, real external evidence, restart/recovery/timing/replay/retention and representative API/WebUI latency. Current runner infrastructure does not satisfy these live prerequisites; do not promote them based on source tests.

# NetConfig Testing


## Release 59 / MC-11 qualification plan and truth

MC-11 source coverage must prove forward/return path planning, unique endpoint attachment and ambiguous fail-closed behavior, all five policy evidence classes (ACL/FIREWALL/NAT/PBR/ROUTING_POLICY), service/dependency context, configuration gaps, exact change points/`Why here?`, candidate what-if non-mutation, deterministic plan identity, REST authorization/readback, and the absence of calls into collection or Structured Change execution. Source tests and helper-RPM tests never promote live environment gates.

Final R59 freeze requires: full repository regression; MC-11 focused regression; selected compatibility regression; compileall/launcher/shell/selftest; clean-extract byte+mode parity; CRC/duplicate/unsafe-path/symlink checks; source payload manifest verification; deterministic two-build helper RPM plus independent verification. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/rollback, SELinux/systemd/reboot, live PostgreSQL, real SNMP/SSH/syslog/trap/NetFlow/IPFIX/external connectors, restart/clock-skew/out-of-order/replay/retention, scale/latency, security abuse and HA remain `BLOCKED_ENVIRONMENT` or `NOT_RUN` until Q2/R60–R68 executes them.

**Release 59 source-tree qualification:** **372 passed / 8 skipped / 0 failed** across **380 collected tests**. MC-11 focused is **12/12 PASS**. Selected compatibility coverage across MC-3→MC-11 plus NI-7 and ImpactSimulator is **112/112 PASS**. The eight skips are three live PostgreSQL tests, one PostgreSQL backup/restore test, three protocol-service integration tests, and the expected archive Git-index executable-mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The dependency-free helper RPM rebuild is deterministic and independently verified; canonical AlmaLinux 10 `rpmbuild`/DNF/systemd/SELinux qualification is `BLOCKED_ENVIRONMENT` on the current Debian 13 runner (qualification script exit 20), not PASS. Final clean-extract and frozen-artifact evidence is recorded in `ARTIFACT_MANIFEST.json` and the external artifact-gate evidence.


## Release 58 / MC-10 verification

Focused MC-10 automated coverage is **11/11 PASS**. It covers SQLite/PostgreSQL schema surface and hard bounds, deterministic repeated correlation/replay lineage without hypothesis timestamp churn, late/out-of-order/future-clock-skew diagnostics, bounded read-only replay preview, restart interruption recovery, run-metadata-only retention, 510→500 fact fan-in truncation, health/qualification truth, same-incident serialization, API scope enforcement, and viewer read-only console behavior. Selected MC-3 through MC-10 compatibility is **83/83 PASS**.

**Release 58 source-tree qualification:** **360 passed / 8 skipped / 0 failed** across **368 collected tests**, executed as five mutually exclusive non-live groups plus the explicit live-integration inventory. MC-10 focused is **11/11 PASS**; the earlier selected MC-3→MC-10 compatibility run is **83/83 PASS**. The eight skips are three live PostgreSQL tests, one PostgreSQL backup/restore test, three protocol-service integration tests, and the expected archive Git-index executable-mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. A real R57→R58 SQLite additive upgrade preserved the seeded Incident, External Event, and two MC-7 hypotheses while advancing the schema to `mc10-correlation-hardening-1` and creating `correlation_runs`. This is SQLite migration evidence only, not live PostgreSQL qualification. The unsigned offline helper RPM is `netconfig-2.0.0-58.el10.noarch.rpm`, SHA-256 `29ba4491d19cfe48aaf9601d6eb196f29e29b3daed3aa47f3421116f0e81a9ae`, with **97 payload files**; two independent source-tree builds are byte-identical and the independent verifier passes. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux and the MC-10 live PostgreSQL/external-product/production-scale/clock-skew/HA gates remain `NOT_RUN / DEFERRED`.

**Release 58 clean-extract artifact qualification:** provisional clean-extract verification completed with **360 passed / 8 skipped / 0 failed** across **368 collected tests**, MC-10 focused included in the full run, **226 ZIP entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **226/226 source↔ZIP↔system-unzip extract byte+mode parity**, **211/211 source payload manifest**, **225/225 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Two helper-RPM rebuilds from that clean extract are byte-identical to each other and to the source-tree helper RPM and pass the independent verifier. These results are re-run once more against the frozen final ZIP before delivery; the ZIP is not promoted to `TESTED` or `RELEASED`.

Release-blocking live qualification remains `NOT_RUN / DEFERRED` until actually executed: live PostgreSQL concurrency; PostgreSQL backup/restore; canonical AlmaLinux rpmbuild/DNF install+upgrade; systemd/SELinux; representative live device/protocol polling; live external-product ingestion; production-scale correlation/large-topology/timeline/evidence fan-in and API/Web latency; production clock-skew/out-of-order behavior; restart/recovery under service supervision; retention at production volume; and HA/failover when supported. Local qualification output is evidence, not release approval.

## Release 57 / MC-9 required coverage

MC-9 regression covers empty/no-correlation rendering, correlated incident/service/change summaries, UNKNOWN/STALE dependency truth, global traffic windows/trend/exporters, viewer read-only behavior, untrusted content escaping, Alerts→Incidents and legacy-route compatibility, current-hypothesis supporting/contradicting evidence, and large Incident timelines. Live scale/browser/PostgreSQL/AlmaLinux qualification remains MC-10/deferred.

**Release 57 source-tree qualification:** **349 passed / 8 skipped / 0 failed** across **357 collected tests**, including **8/8 MC-9 focused PASS** and **83/83 MC-4 through MC-9 / Incident / Web / CSS compatibility PASS**. The eight skips are seven explicit PostgreSQL/backup/protocol-service live prerequisites plus the expected archive Git-index executable-mode gate. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The unsigned offline helper RPM is `netconfig-2.0.0-57.el10.noarch.rpm`, SHA-256 `92eb370f9d0a5b47043c526df9960e2520dee16a454ececdff0fbd0cdf53e98e`, with **96 payload files**; two independent source-tree builds are byte-identical and the independent offline verifier passes. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux, live PostgreSQL/protocol services, representative browser/load qualification, and production-scale correlation/traffic qualification remain `NOT_RUN / DEFERRED`.

**Release 57 clean-extract artifact qualification:** **349 passed / 8 skipped / 0 failed** across **357 collected tests**, with MC-9 focused **8/8 PASS**. ZIP structural verification is **223 entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **223/223 source↔ZIP↔system-unzip extract byte+mode parity**, **209/209 source payload manifest**, **222/222 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Two helper-RPM rebuilds from the clean extract are byte-identical to each other and to the source-tree RPM and pass the independent RPM verifier.


## Release 46 regression

Runtime/UI source changed in Release 46 and was requalified on the Release 46 source workspace. Four bounded non-live groups total **222 passed / 1 skipped / 0 failed**, and the service-backed integration inventory contributes **7 skipped** explicit live prerequisites, for an effective **222 passed / 8 skipped / 0 failed**. The archive-only skip is the Git-index executable-mode check because `.git` is absent. Focused Web Console/structural coverage is **13 passed**. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. The offline RPM was built twice byte-identically and independently verified. Ruff `0.16.7`, mypy, canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux, PostgreSQL live, and vendor-device live qualification remain `NOT_RUN` unless separately executed.

## Historical Release 55 / MC-7 validation — 2026-09-23

Historical source-tree evidence after MC-7 implementation and release-identity synchronization:

- repository collection: **337 tests**;
- result: **329 passed / 8 skipped / 0 failed**;
- MC-7 focused: **8/8 PASS**;
- skips: seven explicit PostgreSQL/backup/protocol-service live prerequisites plus one expected Git-index executable-mode skip because the archive-derived workspace has no `.git`;
- `python -m compileall` over runtime/selftest: **PASS**;
- launcher `py_compile`: **PASS**;
- packaging/tool `bash -n`: **PASS**;
- legacy selftest: **ALL PASS**;
- unsigned offline helper RPM `netconfig-2.0.0-55.el10.noarch.rpm`: **PASS**, two builds byte-identical, independent verifier PASS, 92 payload files, SHA-256 `f52b87b73c41051a5db60cf9f0efa3b524de27490afae048efc6b0ed55fdff0e`.

MC-7 regression explicitly covers deterministic replay/idempotency, same-evidence/same-rule confidence stability, no time-only correlation, trusted dependency-aware cross-entity correlation, contradicting healthy evidence lowering confidence, INFERRED dependency exclusion, non-causal wording, schema portability, and REST read/write authorization. Live PostgreSQL, backup/restore, protocol-service, AlmaLinux/DNF/systemd/SELinux, representative vendor/device, and production-scale/late-event correlation behavior remain `NOT_RUN / DEFERRED` until actually executed.

Final clean-extract artifact truth matches the source tree: **329 passed / 8 skipped / 0 failed** across **337 collected tests**, focused MC-7 **8/8 PASS**. Structure/integrity: **215 entries**, zero duplicate/unsafe/symlink paths, **215/215** source↔ZIP↔extract byte+mode parity, **203/203** source payload manifest, **214/214** SHA256SUMS, and **12/12** required executable modes at 0755. Extracted compileall, launcher compile, shell syntax, legacy selftest, and independent RPM verification pass; the extracted RPM rebuild is byte-identical to the source-tree RPM.


## Release 54.1 / MC-6 L3 Routing Topology follow-up qualification record

Full source-tree collection is **329 tests**. Five mutually exclusive non-live groups completed as **54 + 62 + 87 + 66 + 52 = 321 passed**, with **1 expected Git-index executable-mode skip** in the final group. The explicit integration inventory contributes **7 skipped** for PostgreSQL, backup/restore, and protocol-service prerequisites. Aggregate source truth is therefore **321 passed / 8 skipped / 0 failed**. L3 follow-up focused coverage is **9 passed / 0 failed**. `python -m compileall -q opt/netconfig/netconfig opt/netconfig/selftest.py`, launcher `py_compile`, packaging/tool `bash -n`, and legacy selftest are PASS. The helper RPM was built twice byte-identically and independently verified; canonical AlmaLinux/DNF/systemd/SELinux and live vendor route-output qualification remain deferred.

**Release 54.1 clean-extract artifact qualification:** **321 passed / 8 skipped / 0 failed** across **329 collected tests**, with L3 follow-up focused **9/9 PASS**. ZIP structural verification is **212 entries**, **0 duplicates**, **0 unsafe paths**, **0 symlinks**, **212/212 source↔ZIP↔extract byte+mode parity**, **201/201 source payload manifest**, **211/211 SHA256SUMS**, and **12/12 required executable modes = 0755**. `compileall`, launcher `py_compile`, packaging/tool shell syntax, and legacy selftest pass from the extracted artifact. Rebuilding the helper RPM from the clean extract is byte-identical to the source-tree build and passes the independent RPM verifier.

## Release 54 / MC-6 qualification record

MC-6 focused regression covers: additive SQLite/PostgreSQL schema generation; all required entity and relationship types; configured/discovered/inferred/unknown evidence semantics; provenance/evidence-reference validation; stale dependency exclusion; unknown-as-insufficient-evidence behavior; inferred opt-in; bounded depth/node traversal; cycle safety; ImpactSimulator reuse with service entity types; NI-7 VRF scope; ambiguous-path fail-closed behavior; next-hop-IP non-invention; default-tenant isolation; REST read/write authorization; and Web viewer read-only behavior. Existing NI-7, impact, topology, and Network Intelligence regressions are run alongside MC-6 to prove integration rather than replacement.

Final R54 source-tree bounded regression is **312 passed / 8 skipped / 0 failed** from **320 collected tests**. The five non-live groups are **65 + 62 + 91 + 56 + 38 = 312 passed**, with one expected Git-index executable-mode skip in the fourth group; the integration inventory contributes **7 skipped** for explicit PostgreSQL/backup/protocol-service prerequisites. MC-6 focused: **9 passed / 0 failed**. `python -m compileall -q opt/netconfig/netconfig`, launcher `py_compile`, packaging/tool `bash -n`, and legacy selftest are PASS. Live PostgreSQL service-backed migration/concurrency, AlmaLinux 10 canonical `rpmbuild`/DNF install-upgrade/systemd/SELinux, representative vendor/device topology/route collection, and production-scale dependency graphs remain `NOT_RUN / DEFERRED`; source tests do not promote those gates to PASS.

## Release 53 / MC-5 qualification record

MC-5 focused regressions cover schema/timing migration, all six new typed evidence classes, invalid-reference fail-closed behavior, source-clock metadata, late-arriving evidence, deterministic equal-timestamp ordering, evidence-retention/missing markers, summary-only change events, investigation API scope/no-RCA semantics, legacy evidence timing backfill, and Web investigation sections. Source-tree regression after the MC-5 implementation is tracked below; live PostgreSQL/backup/protocol/vendor/AlmaLinux package gates remain `NOT_RUN / DEFERRED` unless explicitly executed.

Final R53 source-tree bounded regression: **303 passed / 8 skipped / 0 failed** from **311 collected tests**. Non-live groups: **58 + 83 + 56 + 89 + 17 = 303 passed**, with one expected Git-index mode skip in the fourth group; integration inventory is **7 skipped** for explicit PostgreSQL/backup/protocol-service prerequisites. MC-5 focused: **8 passed / 0 failed**. `python -m compileall -q opt/netconfig/netconfig`, launcher `py_compile`, packaging/tool `bash -n`, and legacy selftest are PASS. The skipped/live prerequisites remain `NOT_RUN`, not PASS.


## Release 52 / MC-4 correctness-repair verification — 2026-09-23

Focused MC-4: **17 passed / 0 failed**. Repository regression was executed in four bounded non-live groups: **59 passed**, **90 passed**, **71 passed**, **75 passed / 1 skipped** = **295 passed / 1 skipped / 0 failed**. The source skip is the expected Git-index executable-mode test because `.git` is absent. Integration tier: **7 skipped** for explicit PostgreSQL/backup/protocol-service prerequisites. Overall recorded source truth: **295 passed / 8 skipped / 0 failed**.

New correctness coverage explicitly proves: R51/early-R52 active-alert `correlation_key` backfill before escalation; persistent firing Sensor lifecycle reopening after manual resolve; maintenance-expiry re-evaluation without a new Sensor transition; FortiGate CLI error output fails collection and is not archived; native FortiGate driver/alias behavior; exact-only RouterOS `/export` override safety; and stale ARP/IP-neighbor evidence downgrading combined endpoint confidence. Existing MC-4, R51-HF1, Sensor/Event, Network Intelligence, Web structural, security, and repository-hygiene regressions remain included.

Live/deferred gates remain authoritative: real FortiGate SNMPv3 AES256 and config collection, real ARP/FDB endpoint resolution, real NetFlow exporter/browser UX, PostgreSQL and backup/restore, protocol services, AlmaLinux/systemd/SELinux, and representative vendor/device qualification. No live gate is promoted by source tests.

## Release 48 — Sensor Model & Evidence Normalization

Release 48 promotes the sensor work from UI-only health cards into a reusable persisted normalization layer. `SensorEngine` stores `sensor_type`, `device`, `resource`, `value`, `unit`, `status`, `message`, `threshold`, `source`, and `updated_at`, with the status contract limited to `OK`, `WARNING`, `CRITICAL`, and `UNKNOWN`. It reads existing NetConfig persistence only and does **not** initiate SNMP/NETCONF/RESTCONF/gNMI/SSH device I/O or change polling frequency.

The generator now derives: device reachability/polling; endpoint FDB/MAC and ARP/IP-neighbor evidence; per-interface status, utilization, error and discard-evidence state; LLDP/CDP topology neighbor/managed/unmanaged counts; and a known semantic Loop Protection summary from mapped MIB values. Unknown raw MIB/OID values remain Advanced/troubleshooting data and do not become invented sensors. Missing ARP, topology, utilization, or discard evidence is represented as `UNKNOWN` with an empty value rather than as zero, `CRITICAL`, or fabricated data.

`GET /api/v1/sensors` is read-only and accepts `device`, `type`, `status`, and bounded `limit` filters. Access requires `analytics:read` or `inventory:read`. Release 48 does not add an Alert Engine, remediation, configuration mutation path, new approval orchestration, or distributed collector runtime.

**Release 48 source qualification (2026-09-20):** focused Sensor Model/API coverage is **14 passed / 0 failed**. The full repository regression was executed in four bounded mutually exclusive groups and totals **236 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent from this archive-derived workspace. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because their executables are unavailable. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux, PostgreSQL live/backup-restore, protocol-service and vendor/device live gates remain **NOT_RUN / DEFERRED**. Final source-artifact integrity qualification and offline RPM build occur after this source/documentation sync and do not promote the project beyond `IMPLEMENTED_TESTING_DEFERRED`.

**Release 46 source qualification:** repository regression executed in bounded groups totals **222 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent. Focused Web Console/structural coverage is **13 passed**. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because the executables are unavailable. The dependency-free offline builder emitted `netconfig-2.0.0-46.el10.noarch.rpm` twice byte-identically; independent verification passed and SHA-256 is `5b26c9ae73ac4248171196ee3637f51bd238fed090c4ce3fa820419842f510cd`. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux and other Q-1 live/device gates remain **NOT_RUN / DEFERRED**.


> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.
## Historical 2026-09-18 Release 45 documentation-only design sync

This documentation sync records future site-resilience/distributed-collector and operator-UX decisions only. No runtime, schema, API, packaging script, or RPM identity is changed. Therefore the last executed Release 45 runtime evidence remains **221 passed / 8 skipped / 0 failed** with legacy selftest/compileall/package-shell evidence as previously recorded; Ruff `0.16.7`, mypy, and Q-1 live gates remain `NOT_RUN`/deferred where applicable. This docs-only sync must not be interpreted as new runtime qualification.



## Release 45 operator-UX regression

Required current regression includes: `/operations` task-oriented overview, no duplicate top-level Network Intelligence navigation, `/operations?tab=intents` HTTP 200, Device Collection guidance/advanced profile disclosure, MIB purpose/advanced-library presentation, SNMP raw walk/vendor values behind advanced disclosures, plus the complete repository suite. Live/deferred gates remain unchanged.

### Release 45 bounded regression result

Four bounded repository-test groups total **221 passed / 8 skipped / 0 failed**. The eight skips remain seven live/service prerequisites plus the archive-only Git-index executable-mode test. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution and mypy remain **NOT_RUN**.

## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.

Release 44 source-tree qualification on the archive-derived workspace is **219 passed / 8 skipped / 0 failed** with `PYTHONPATH=.`. The eight skips are the seven live/service prerequisites plus the expected Git-index executable-mode skip because `.git` is absent. Focused HTTP regression for `/operations?tab=intents` passes. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution remains **NOT_RUN** because no Ruff executable is available. The Release 44 offline helper RPM was built twice byte-identically and independently verified; SHA-256 is `446b0cb5ce6d8912bc7813af46b6a05761704a7a84970ca135ff4007237ced91`. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux qualification remains `NOT_RUN`.


## Historical Release 43 — Offline RPM Builder Integration

Release 43 adds `tools/rpm-builder/`, a deterministic dependency-free RPM emitter plus an independent offline verifier. The helper reads `packaging/netconfig.spec`, packages only the canonical NetConfig runtime payload, preserves executable/config ownership semantics, encodes lifecycle scriptlets and dependencies, and verifies RPM header digests, gzip/newc payload integrity, source-byte identity, modes, `CONFIG|NOREPLACE`, requirements, and scriptlets. `SOURCE_DATE_EPOCH=1789689600` is the deterministic default for this release. The same source and epoch must produce byte-identical RPMs. This helper is **not** the production qualification authority: canonical AlmaLinux 10 `rpmbuild`, `rpm -qp`, DNF install/upgrade, systemd restart/reboot, SELinux behavior, and remaining Q-1 live gates stay deferred until actually executed.
Release 43 candidate qualification from a real Git fresh clone is **218 passed / 7 skipped / 0 failed**; the seven skips are the existing PostgreSQL/backup and OpenSSH/Net-SNMP live-service gates. The same clone verifies **12/12 required executable paths at Git mode `100755`**, source-manifest integrity, legacy selftest **ALL PASS**, compile/launcher/package-shell checks, and a clean post-test worktree. An archive-derived source tree without `.git` is **217 passed / 8 skipped / 0 failed** because the Git-index mode test correctly skips. The offline builder produced `netconfig-2.0.0-43.el10.noarch.rpm` twice with identical SHA-256 `095b32b594b771e37e83c2cc89a27e9f87d8c5ae925d81ad94510083f0e612a1`; the independent verifier passed RPM header digest, compressed payload digest, gzip/newc parsing, payload/source byte identity, modes, `CONFIG|NOREPLACE`, dependencies, and lifecycle scriptlets. This remains offline evidence only; canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux is `NOT_RUN`.



## Release 41 corrective-hardening verification ledger

HTTP campaign-retry regression and repository/Git-mode hygiene focused coverage are included in the current suite. Final fresh-clone execution from the frozen Release 41 Git baseline is **213 passed / 7 skipped / 0 failed**. The seven skips remain the existing live PostgreSQL/backup and OpenSSH/Net-SNMP service-backed gates. The same fresh clone verifies **8/8 Git index modes = 100755**, `source-manifest.sha256`, legacy selftest **ALL PASS**, compileall, launcher `py_compile`, and packaging shell syntax, and returns to a clean worktree after cache removal. Actual Ruff `0.16.7` execution remains `NOT_RUN` on this isolated runner because the binary cannot be downloaded/installed; no source-side approximation is promoted to Ruff PASS.


## Historical Release 40 NI-7 verification ledger

NI-7 focused tests: **5 passed**. Full source regression before final packaging: **211 passed / 7 skipped / 0 failed**. Coverage includes same-VRF path traversal, explicit terminal route evidence, unresolved next-device fail-closed behavior, multipath ambiguity, distinct dependency-candidate preservation, alternate-route evidence, scoped API, Operations UI/RBAC, and no direct execution surface. The seven existing live/service skips remain deferred Q-1 evidence and are not Release 40 failures.

### Release 40 fresh-clone gate

A clean clone of the frozen Release 40 candidate commit executed the full repository test inventory in bounded groups: **211 passed / 7 skipped / 0 failed**. NI-7 focused **5 passed**. `source-manifest.sha256` / metadata checksums, 8/8 Git `100755` modes, legacy selftest, compileall, launcher compile and packaging shell syntax all passed. Cache cleanup restored a clean worktree. The seven skips remain the pre-existing PostgreSQL/backup and OpenSSH/Net-SNMP service-backed tests.

### Release 40 final delivery qualification

The frozen delivery surface is independently qualified. The full-source Git-archive ZIP contains **199 archive entries**, matches **181/181 Git-tracked files byte-for-byte**, and has **0** path-traversal entries, **0** symlinks, **0** cache/bytecode entries, **0** operational-text CR offenders, and **8/8** required executable files at mode `0755`; source and metadata manifests verify. From its clean extraction, the complete repository test inventory executes as **211 passed / 7 skipped / 0 failed**, with legacy selftest **ALL PASS** and compile/launcher/package-shell checks **PASS**. The clonable Git bundle reproduces the same commit, manifest and 8/8 Git `100755` modes and executes the same **211/7/0** regression plus selftest/compile with a clean post-test worktree. The `2.0.0-40` RPM build-source bundle has no traversal/symlink/cache entries, preserves all eight executable modes, verifies manifests/package identity, and passes **25/25** focused NI-7/repository-hygiene/Q-1 tests. Actual AlmaLinux RPM build/install and Q-1 live service/vendor gates remain `NOT_RUN`/deferred. The final archive SHA-256 is intentionally carried in external `.sha256` sidecars so the payload does not self-reference its own digest.

## Historical Release 39 Q-1 qualification ledger

Release 39 must be evaluated from a clean Git checkout. The local artifact runner can execute pytest/selftest/compile/shell, Git index modes, staged systemd unit syntax/hardening, and fail-closed qualification harness behavior. It cannot claim Ruff/mypy, real PostgreSQL, OpenSSH/Net-SNMP, or AlmaLinux installed-runtime PASS without those tools/services. `Q1_PRODUCTION_QUALIFICATION.md` records the exact gate matrix and exit semantics.

Current pre-final-package evidence: full repository **206 passed / 7 skipped / 0 failed**; Q-1 focused **12 passed**; legacy selftest **ALL PASS**; compileall/launcher `py_compile`/all packaging `bash -n`/workflow YAML parse/CR scan **PASS**; Git index executable modes **8/8 = 100755**; staged installed-filesystem `systemd-analyze verify` **PASS**. `q1-source-gates.sh` = exit `2` (`ruff` unavailable), `q1-qualify-postgres.sh` = exit `2` (`pg_dump` unavailable), `q1-qualify-almalinux.sh` = exit `20` (Debian 13 is not target), and `netconfig qualify` reports this runner not ready because required `ssh` is absent. None of those unavailable target/service gates is counted as PASS.


## Release 38 Git reproducibility qualification

The Git gate is now independent of archive metadata. CI inspects the tracked index mode (`git ls-files --stage`) for `usr/bin/netconfig` and all seven packaging scripts and requires `100755`. Candidate fresh-clone evidence: 8/8 Git modes `100755`; full pytest **204 passed / 7 skipped / 0 failed**; selftest **ALL PASS**; compileall, launcher `py_compile`, and packaging shell syntax **PASS**; worktree remained clean after tests. The local runner cannot install or execute Ruff/mypy, so those gates remain **NOT_RUN**, not PASS.


Ruff is pinned to `0.16.7` in `requirements-quality.txt` and CI; this runner still records Ruff as **NOT_RUN** because the executable cannot be installed/downloaded here.
## Release 34 / UI-1 verification matrix

Offline executed evidence:

- `tests/test_ui1_web_console.py`: **7 passed**;
- combined UI-1 + automation expansion + PH-1 + PH-2 + PH-3 + Q-1 focused suite: **73 passed**;
- full repository: **175 passed / 7 skipped**;
- legacy selftest: **ALL PASS**;
- compileall / launcher `py_compile` / packaging shell syntax: **PASS**;
- source CR offenders **0**, cache entries **0** after cleanup, symlinks **0**, required executable modes **7/7 = 0755**.

The seven skipped tests remain the explicit live/service-backed PostgreSQL and protocol integration gates. Ruff/mypy are `NOT_RUN` because those binaries are unavailable in this environment; absence is not PASS. UI-1 does not change the requirement for real PostgreSQL, AlmaLinux RPM/systemd, OpenSSH/Net-SNMP, NETCONF/RESTCONF/gNMI vendor/TLS, SMTP/O365, scale/load/failure, backup/restore/PITR and other Q-1 qualification.

### UI-1 candidate artifact evidence

Candidate `netconfig_ui1_release34_candidate_2026-09-13.zip` (SHA-256 `760cb9d411e54b991cc1c285e09fdd276c2364d8e4a497da6bd2d6d756e70d2a`) passed clean-extraction verification: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0** before testing; text CR offenders **0**; source/extracted byte identity **138/138 PASS**; payload and each of the three SHA manifests **133/133 PASS**; required executable modes **7/7 = 0755**. From the clean extraction, UI-1 focused **7 passed**, combined UI-1/automation/PH-1/PH-2/PH-3/Q-1 focused **73 passed**, full repository **175 passed / 7 skipped**, legacy selftest **ALL PASS**, and compileall/launcher `py_compile`/packaging shell syntax **PASS**. Ruff, mypy, `rpmbuild`, and PostgreSQL `pg_dump`/`pg_restore` remain **NOT_RUN** because the binaries are unavailable; none are counted as passing.


## Release 33 consolidated verification plan

Release 33 adds focused coverage in `tests/test_automation_expansion.py` for PH-4, NI-5, VM-1, NA-1, NA-2 and HA-1. Final evidence must run only after source/docs freeze and must include: focused expansion tests; PH-2/PH-3/Q-1 focused regressions; full pytest; legacy selftest; compileall and launcher py_compile; shell syntax; CR/cache/symlink/path hygiene; executable-mode checks; Ruff with the configured `E/F/W/B/UP` rule set when a real Ruff binary is available; mypy over the configured security/core plus Release 33 automation boundaries when mypy is available; then clean-extraction repetition against the delivery ZIP itself.

Ruff/mypy may be marked only `PASS` when the actual tools execute successfully. Tool absence is `NOT_RUN`, never PASS. Q-1 real PostgreSQL/AlmaLinux/systemd/OpenSSH/Net-SNMP/vendor/live SMTP gates remain separate and must not be inferred from offline tests.

> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

## Historical Q-1 baseline qualification summary

- Historical Q-1 state: **Q-1 — Production Runtime & Service-backed Qualification** (`IMPLEMENTED_TESTING_DEFERRED`).
- Historical feature baseline at Q-1 creation: PH-3 (`IMPLEMENTED_TESTING_DEFERRED`).
- Q-1 focused offline suite: **11 passed** before final artifact packaging.
- Full offline repository: **147 passed / 7 skipped** before final artifact packaging.
- Existing service skips: OpenSSH, Net-SNMP, PostgreSQL interface-history.
- New Q-1 service skips: real PostgreSQL multi-node claim/leadership, advisory-lock session-loss release, SQLite→PostgreSQL migration/sequence repair, and pg_dump/pg_restore recovery drill.
- Ruff/mypy: `NOT_RUN` here; tools absent and package installation failed because the environment has no external name resolution.
- PostgreSQL live gate: `NOT_RUN` here; `pg_dump`/`pg_restore` and PostgreSQL server/client tooling absent.
- AlmaLinux 10 RPM/systemd gate: `NOT_RUN` here; current host is Debian 13.

Clean Q-1 candidate `netconfig_qualification_q1_candidate_2026-09-12.zip` (SHA-256 `185039eadf8e8e63a8dad358df35f759a7a1f099d5fa6a3456a50e023920a2b1`) passed the artifact gate: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0**; CR offenders **0**; source/extracted byte identity **125/125 PASS**; payload plus each SHA manifest **121/121 PASS**; required executable modes **7/7 = 0755**; extracted Q-1 focused **11 passed**; extracted full regression **147 passed / 7 skipped**; legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**.

Required live Q-1 evidence before promotion: run `packaging/q1-source-gates.sh` in a Python 3.12 environment with Ruff/mypy, run `packaging/q1-qualify-postgres.sh` against disposable real PostgreSQL, and run `packaging/q1-qualify-almalinux.sh --install` on a disposable AlmaLinux 10 host with `NETCONFIG_Q1_ALLOW_INSTALL=1`. Preserve test logs and artifact hashes. Full PostgreSQL HA/PITR, vendor structured-protocol validation, live SMTP/O365, and representative vendor-device qualification remain separate deferred gates unless explicitly executed.

This file is the current canonical test ledger. Historical handover evidence remains in `TESTING_RESULT_2026-09-07.md`.

## Historical PH-3 final qualification summary

- Historical implementation at PH-3 close: **Platform Hardening PH-3 — NETCONF / RESTCONF / gNMI Structured Adapters** (`IMPLEMENTED_TESTING_DEFERRED`).
- Historical next action at that point was the roadmap / qualification review that selected Q-1.
- Current source regression before final artifact packaging: **136 passed / 3 skipped**; focused `tests/test_platform_hardening_ph3.py`: **22 passed**. Final selftest/compile/package/artifact evidence is recorded in `TESTING_RESULT_2026-09-12.md`.
- D.5 sections below are retained as chronological qualification evidence only; D.5 is not the active feature track.
- Ruff/mypy, service-backed integration, RPM install/runtime and representative live-vendor NI-1 qualification remain deferred.


## D.5 Phase 4B required gates

Repository/offline gates:

- Full pytest suite.
- Legacy `opt/netconfig/selftest.py` compatibility run.
- `python -m compileall` for application and tests.
- Incident focused tests: all Phase 4A lifecycle/security coverage plus reference-only evidence linking, allow-listed source validation, idempotent links, unavailable-source markers, immutable drift stamp pinning, timeline aggregation, additive schema, CLI parser, and JSON HTTP API evidence/timeline link/read/unlink.
- Source/package artifact extraction, required-path, archive CRC/path traversal/symlink, source-to-extracted checksum, and manifest verification.
- LF/CRLF repository hygiene regression.

Environment-dependent gates:

- Ruff and mypy when installed / GitHub Actions.
- OpenSSH scripted-device integration tier.
- Net-SNMP service integration tier.
- PostgreSQL integration tier.
- AlmaLinux 10 RPM build, inspect, install/upgrade and smoke test.
- Live built-in TLS / reverse-proxy API qualification.
- Real device qualification where later incident timeline sources depend on device behavior.

## Truth boundary

A repository test pass is not a live network or RPM qualification. Skipped service-backed tests and unavailable lint/type binaries must remain explicitly reported. Phase 4B status stays `IMPLEMENTED_TESTING_DEFERRED` until the relevant deferred gates are actually executed.


## 2026-09-11 Phase 4B executed results

- `PYTHONPATH=opt/netconfig pytest -q`: **33 passed, 3 skipped**.
- `PYTHONPATH=opt/netconfig pytest -q tests/test_incidents.py`: **14 passed**.
- `PYTHONPATH=opt/netconfig python opt/netconfig/selftest.py`: **RESULT: ALL PASS**.
- `python -m compileall -q opt/netconfig/netconfig tests`: **PASS**.
- `bash -n` on RPM packaging scripts and launcher: **PASS**.
- Repository operational-text CR scan: **0 offenders**.
- End-to-end CLI incident smoke: create/list **PASS** (`INC-2026-000001`, HIGH, OPEN).
- Ruff: **NOT RUN** (binary/module unavailable in this environment).
- mypy: **NOT RUN** (binary/module unavailable in this environment).
- OpenSSH/Net-SNMP/PostgreSQL integration: **SKIPPED / NOT RUN**, gated by `NETCONFIG_INTEGRATION=1` plus services.
- AlmaLinux RPM build/install and real-device/network qualification: **NOT RUN**.


## 2026-09-11 Phase 4B artifact packaging integrity gate

The candidate FULL source ZIP was cleanly extracted and independently validated: archive CRC PASS; path traversal 0; symlink entries 0; required paths present; source-to-extracted file set and SHA-256 identity PASS; release/per-file manifests PASS; critical-file size and launcher/script header checks PASS; extracted compileall/launcher pycompile/packaging shell syntax PASS; extracted pytest **33 passed / 3 skipped**; extracted legacy selftest **ALL PASS**; operational-text CR offenders 0.


## 2026-09-11 roadmap-structure refresh verification

- Documentation-only roadmap/handover reconciliation; runtime source, database schema and API behavior are unchanged from D.5 Phase 4B.
- Re-ran full repository pytest after the Markdown changes: **33 passed, 3 skipped**.
- Re-ran legacy selftest: **RESULT: ALL PASS**.
- Re-ran application/tests compileall, launcher py_compile and RPM packaging shell syntax: **PASS**.
- Operational-text CR scan: **0 offenders**.
- Ruff/mypy and service-backed/live qualification remain **NOT RUN / deferred** exactly as before.


## D.5 Phase 4C required gates

Repository/offline gates:

- Full pytest suite and focused incident/case-export suite.
- Legacy `opt/netconfig/selftest.py` compatibility run and `python -m compileall`.
- Additive `incident_case_exports` schema coverage and `incident:export` minimum-role enforcement.
- Case export structure, selected-bundle enforcement, missing-linked-bundle behavior, path/traversal checks and 32-bundle/512-MiB bounds.
- Reference-only export regression proving raw external audit/syslog/compliance/config payloads are not copied into case indexes.
- Embedded diagnostic bundle byte identity plus manifest and `manifest.sha256` verification.
- Durable export archive tamper detection: size/SHA mismatch fails closed before download and appends an integrity-failure audit event.
- API create/list/download authorization and audit coverage.
- Final source/package extraction, required-path, archive CRC/path traversal/symlink, source-to-extracted SHA and manifest verification.

Environment-dependent gates remain Ruff/mypy, OpenSSH/Net-SNMP/PostgreSQL integration, AlmaLinux RPM build/install, live TLS/reverse-proxy and representative real-device qualification.

## 2026-09-11 Phase 4C executed results

- `PYTHONPATH=opt/netconfig pytest -q`: **39 passed, 3 skipped**.
- `PYTHONPATH=opt/netconfig pytest -q tests/test_incidents.py`: **20 passed**.
- `PYTHONPATH=opt/netconfig python opt/netconfig/selftest.py`: **RESULT: ALL PASS**.
- `python -m compileall -q opt/netconfig/netconfig tests`: **PASS**.
- Ruff/mypy and service-backed/live qualification remain **NOT RUN / deferred** until separately executed.

Phase 4C remains `IMPLEMENTED_TESTING_DEFERRED`; repository/offline success is not a live network/RPM qualification.


## 2026-09-11 Phase 4C artifact packaging integrity gate

The Phase 4C FULL source candidate was cleanly extracted and independently validated: ZIP CRC **PASS**; path traversal **0**; symlink entries **0**; required source/test/packaging/documentation paths **PASS**; source-to-extracted file set and SHA-256 identity **94/94 PASS**; `RELEASE_MANIFEST.json` payload **90/90 PASS**; all three per-file SHA manifests **90/90 PASS**; critical-file size and launcher/script header checks **PASS**; extracted compileall/launcher pycompile/packaging shell syntax **PASS**; extracted pytest **39 passed / 3 skipped**; extracted incident/case suite **20 passed**; extracted legacy selftest **ALL PASS**; operational-text CR offenders **0**.


## D.5 Phase 4D required gates

- external Ed25519 signer key discovery and systemd-credential precedence;
- reject group/world-readable, symlink/non-regular, oversized and non-Ed25519 private keys;
- signed diagnostic and support-case manifest creation;
- extraction-free archive/path/link/unmanifested-file validation;
- manifest and payload SHA-256/size verification;
- signature verification and independent trust-pin semantics;
- trust-pin mismatch fail-closed for signed case verification/download;
- unsigned legacy evidence compatibility plus explicit/global signing-required fail-closed behavior;
- additive migration of Phase 4C export metadata;
- scoped REST signing status/verify paths and verification audit evidence;
- full repository regression and final extracted-artifact packaging gate.

## 2026-09-11 Phase 4D executed results

- `PYTHONPATH=opt/netconfig pytest -q`: **49 passed, 3 skipped**.
- `PYTHONPATH=opt/netconfig pytest -q tests/test_evidence_signing.py`: **10 passed**.
- legacy `selftest.py`: **RESULT: ALL PASS**.
- compileall: **PASS**.
- launcher py_compile: **PASS**.
- packaging shell syntax: **PASS**.
- UTF-8 operational-text CR offenders: **0**.
- Ruff/mypy: **NOT RUN** in the current environment.

Final extracted-artifact evidence is recorded after the final Phase 4D ZIP gate.


### Phase 4D artifact delivery gate

A clean candidate FULL source ZIP was independently extracted and validated before final repackaging: ZIP CRC **PASS**; path traversal **0**; symlink entries **0**; source/extracted file set and SHA-256 identity **96/96 PASS**; `RELEASE_MANIFEST.json` payload **92/92 PASS**; all three per-file SHA manifests **92/92 PASS**; required source/test/packaging/documentation files **PASS**; extracted compileall/launcher pycompile/packaging shell syntax **PASS**; extracted pytest **49 passed / 3 skipped**; extracted Phase 4D signing suite **10 passed**; extracted legacy selftest **ALL PASS**; UTF-8 CR offenders **0**.


## D.5 Phase 4E required gates

- trace session lifecycle, TTL expiry and event/metadata-byte budget enforcement;
- sensitive CLI command redaction without secret-derived hashes;
- SSH trace callback must not persist device output;
- SNMP UDP trace must not persist request/response BER bodies or community/auth material;
- Incident `protocol_trace` linkage/timeline resolution;
- support-case and diagnostic-bundle sanitized trace inclusion;
- `trace:read` / role-gated `trace:capture` REST lifecycle;
- historical Phase 4E provider-not-implemented behavior is superseded by PH-3; structured trace start now covers NETCONF/RESTCONF/gNMI while retaining capture budgets;
- full regression plus final extracted-artifact source/manifest verification.

## 2026-09-11 Phase 4E executed results

- `PYTHONPATH=opt/netconfig pytest -q`: **59 passed, 3 skipped**.
- `PYTHONPATH=opt/netconfig pytest -q tests/test_protocol_trace.py`: **10 passed**.
- legacy `selftest.py`: **RESULT: ALL PASS**.
- compileall: **PASS**.
- launcher py_compile and packaging shell syntax: **PASS**.
- Ruff/mypy: **NOT RUN** in the current environment.
- OpenSSH/Net-SNMP/PostgreSQL service-backed integration and live-device/RPM qualification remain deferred.


### Phase 4E artifact delivery gate

The clean FULL source candidate was independently extracted and validated: ZIP CRC **PASS**; path traversal **0**; symlink entries **0**; source/extracted file set and SHA-256 identity **98/98 PASS**; `RELEASE_MANIFEST.json` payload **94/94 PASS**; all three per-file SHA manifests **94/94 PASS**; extracted compileall/launcher pycompile/packaging shell syntax **PASS**; extracted pytest **59 passed / 3 skipped**; extracted Phase 4E protocol-trace suite **10 passed**; extracted legacy selftest **ALL PASS**.


## D.5 Phase 4F required gates

- Incident register/detail render for authenticated users;
- viewer remains read-only and cannot create Incidents or download support-case exports;
- operator lifecycle/evidence operations preserve existing validation/audit behavior;
- trace start/event display/stop workflow and cross-Incident stop rejection;
- diagnostic bundle link plus support-case create/download workflow;
- CSRF rejection for browser mutations;
- HTML escaping for Incident-controlled title/description/tags;
- full regression plus extracted-artifact source/manifest verification.

## 2026-09-11 Phase 4F executed results

- `PYTHONPATH=opt/netconfig pytest -q`: **64 passed, 3 skipped**.
- `PYTHONPATH=opt/netconfig pytest -q tests/test_incident_web.py`: **5 passed**.
- legacy `selftest.py`: **RESULT: ALL PASS**.
- compileall, launcher py_compile and packaging shell syntax: **PASS**.
- Ruff/mypy: **NOT RUN** in the current environment.
- OpenSSH/Net-SNMP/PostgreSQL service-backed integration, live-device and RPM qualification remain deferred.

Final extracted-artifact evidence is recorded after the Phase 4F ZIP gate.

### Phase 4F artifact delivery gate

The clean candidate FULL source ZIP was independently extracted and validated: ZIP CRC **PASS**; path traversal **0**; symlink entries **0**; source/extracted file set and SHA-256 identity **99/99 PASS**; `RELEASE_MANIFEST.json` payload **95/95 PASS**; all three per-file SHA manifests **95/95 PASS**; required source/test/packaging/documentation files **PASS**; critical-file size and launcher/script header checks **PASS**; extracted compileall/launcher py_compile/packaging shell syntax **PASS**; extracted pytest **64 passed / 3 skipped**; extracted Phase 4F Web Console tests **5 passed**; extracted legacy selftest **ALL PASS**; UTF-8 CR offenders **0**.


## D.5 Closeout qualification review — 2026-09-11

Executed locally on Python 3.13.5: repository pytest **67 passed / 3 skipped**, `tests/test_d5_closeout.py` **3 passed**, legacy `selftest.py` **ALL PASS**, compileall **PASS**, launcher py_compile **PASS**, packaging shell syntax **PASS**, and UTF-8 CR scan **0 offenders**. The three integration tests remain skipped because the required OpenSSH, Net-SNMP and PostgreSQL services/binaries are not present. Ruff, mypy and rpmbuild are not installed in this environment, so those gates are **NOT RUN**. No representative live network devices were available. D.5 remains `IMPLEMENTED_TESTING_DEFERRED`.


### D.5 closeout candidate artifact gate

Clean candidate extraction verified: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; source/extracted file identity **101/101 PASS**; `RELEASE_MANIFEST.json` payload **97/97 PASS**; each of the three SHA manifests **97/97 PASS**; UTF-8 CR offenders **0**; extracted pytest **67 passed / 3 skipped**; extracted closeout-focused tests **3 passed**; extracted legacy selftest **ALL PASS**; extracted compileall/launcher/package-shell syntax **PASS**.

## Post-closeout roadmap documentation refresh — 2026-09-11

Documentation-only change: clarified D.5 vs historical Slice E, updated canonical Current/Next metadata, and repaired stale handoff/source-release labels. No runtime/API/schema behavior changed. Re-run repository regression and artifact gate before publishing the refreshed FULL source baseline.

### Post-closeout roadmap refresh executed regression

After the documentation-only roadmap/handoff reconciliation: full pytest **67 passed / 3 skipped**; closeout-focused `tests/test_d5_closeout.py` **3 passed**; legacy selftest **ALL PASS**; compileall, launcher py_compile and packaging shell syntax **PASS**; UTF-8 CR offenders **0**. Ruff/mypy remain **NOT RUN** because binaries are unavailable. Runtime/API/schema behavior was not modified.

### Roadmap-refresh candidate artifact gate

Clean candidate extraction verified: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; stage/extracted file identity **101/101 PASS**; `RELEASE_MANIFEST.json` payload **97/97 PASS**; each of the three SHA manifests **97/97 PASS**; required files **PASS**; UTF-8 CR offenders **0**; extracted pytest **67 passed / 3 skipped**; extracted closeout-focused tests **3 passed**; extracted legacy selftest **ALL PASS**; extracted compileall/launcher/package-shell syntax **PASS**.

## Source baseline packaging repair gate — 2026-09-11

The repaired delivery must preserve executable mode `0755` for `usr/bin/netconfig`, `packaging/build-rpm.sh`, `packaging/inspect-rpm.sh`, and `packaging/smoke-installed.sh`. After clean extraction, direct execution of `./packaging/build-rpm.sh` must reach the script body rather than fail with shell status 126/`Permission denied`; the build itself may still stop later because `rpmbuild` is unavailable in this environment. Active `packaging/README.md` and `opt/netconfig/INSTALL.md` examples must reference current RPM source Release `2.0.0-24`. Historical release references in changelog/engineering ledger entries are not rewritten.

### Repaired source-baseline candidate artifact result

Clean extraction: ZIP CRC **PASS**; traversal **0**; symlinks **0**; stage/extracted SHA identity **101/101 PASS**; release-manifest payload **97/97 PASS**; three SHA manifests **97/97 PASS**; required files **PASS**; CR offenders **0**. Required executable paths retain **0755** both in ZIP metadata and after extraction. Direct `./packaging/build-rpm.sh` no longer fails permission checks: it reaches the script and exits **2** because `rpmbuild` is not installed. Active RPM build/install examples reference `2.0.0-24`. Extracted pytest **67 passed / 3 skipped**; closeout-focused **3 passed**; selftest **ALL PASS**; compileall/launcher/package-shell syntax **PASS**.


## Network Intelligence NI-1 qualification — 2026-09-11

Required NI-1 coverage: modern IPv4/IPv6 `ipNetToPhysicalTable` normalization; Q-BRIDGE FDB-ID/VLAN/bridge-port mapping; shared-FDB ambiguity; additive schema; LLDP/CDP transit suppression; multiple-direct candidate ambiguity; stale evidence; `endpoint:read` CLI/API contract; full repository regression; legacy selftest; compileall; launcher/shell syntax; source-baseline/archive integrity.

Pre-packaging execution: focused `tests/test_network_intelligence.py` **8 passed**; full pytest **75 passed / 3 skipped**. The three skips remain the existing OpenSSH, Net-SNMP and PostgreSQL service-backed integration tests. Final extracted-artifact evidence is appended after the candidate ZIP gate.

### NI-1 candidate artifact delivery gate

Clean candidate extraction independently passed: ZIP CRC **PASS**; path traversal **0**; symlink entries **0**; stage/extracted file-set and SHA-256 identity **103/103 PASS**; `RELEASE_MANIFEST.json` payload **99/99 PASS**; all three per-file SHA manifests **99/99 PASS**; required executable paths retain **0755** in ZIP metadata and extracted filesystem; direct `./packaging/build-rpm.sh` reaches the script body and exits **2** only because `rpmbuild` is unavailable; active RPM build/install docs use `2.0.0-25`; UTF-8 CR offenders **0**. Extracted pytest **75 passed / 3 skipped**; extracted NI-1 focused tests **8 passed**; extracted legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**.


## NI-1 all-Markdown synchronization gate — 2026-09-11

Historical NI-1 gate requirement (superseded): every Markdown file carried the then-canonical NI-1 state; this is chronology only and does not override the PH-2 current-state marker above.

Workspace result: Full repository pytest **75 passed / 3 skipped**; focused `tests/test_network_intelligence.py` **8 passed**; legacy selftest **ALL PASS**; compileall/launcher/package-shell syntax **PASS**; UTF-8 CR offenders **0**.

Final extracted-artifact evidence is recorded after the refreshed FULL source ZIP gate.

## Network Intelligence NI-2 executed tests — 2026-09-11

Source workspace: `pytest -q` => **83 passed / 3 skipped**. Focused `tests/test_network_intelligence_ni2.py` => **8 passed**.

Focused coverage includes LLDP/ENTITY-MIB chassis identity normalization, hex-MAC normalization, unique and conflicting managed-neighbour resolution, bounded cycle-safe and first-hop-port-scoped downstream traversal, additive NI-2 schema, bounded Manager identity collection, CLI parsing, and REST identity/impact endpoints. The same three service-backed OpenSSH/Net-SNMP/PostgreSQL integration tests remain skipped unless the external services are provided.

Deferred qualification remains: representative vendor LLDP/ENTITY-MIB/IF-MIB behavior, large-topology scale/retention calibration, real Net-SNMP service integration, Ruff/mypy, and AlmaLinux RPM build/install/runtime validation.

### NI-2 candidate artifact gate

Candidate FULL source artifact passed clean extraction with **104/104** stage-to-extracted file identity, **100/100** `RELEASE_MANIFEST.json` payload verification, all three SHA manifests **100/100**, exact hidden paths (`.gitattributes`, `.gitignore`, `.github/workflows/ci.yml`), four executable launcher/helper modes `0755` in ZIP metadata and extracted filesystem, zero traversal/symlink/cache/CR findings, extracted pytest **83 passed / 3 skipped**, NI-2 focused **8 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Direct `./packaging/build-rpm.sh` executes and exits 2 only because `rpmbuild` is unavailable.

NI-2 prefinal artifact reproduced the clean-extraction gate after candidate evidence was embedded: **100/100** release payload PASS, executable modes `0755`, extracted **83 passed / 3 skipped**, focused NI-2 **8 passed**, selftest **ALL PASS**. Final artifact validation is performed on the final ZIP without further modification.

## Network Intelligence NI-3 executed tests — 2026-09-11

- focused `tests/test_network_intelligence_ni3.py`: **8 passed**
- full repository: **91 passed / 3 skipped**
- legacy selftest: **ALL PASS**
- compileall / launcher py_compile / packaging shell syntax: **PASS**
- skipped gates remain the service-backed OpenSSH, Net-SNMP and PostgreSQL integration tests
- real SNMP trap sender/vendor qualification, authenticated SNMPv3 trap receive, AlmaLinux RPM build/install and live dependency suppression validation remain deferred

### NI-3 candidate artifact evidence

Clean system-unzip candidate validation passed: 107/107 full-file identity; 103/103 Release payload and three SHA manifests; hidden paths exact; four executable files `0755`; CRC/traversal/symlink/cache/CR gates PASS; extracted **91 passed / 3 skipped**, NI-3 **8 passed**, selftest/compile/launcher/shell PASS. RPM build remains NOT_RUN because `rpmbuild` is unavailable.


## Network Intelligence NI-4 executed tests — 2026-09-11

- Full repository: **99 passed / 3 skipped**.
- Focused `tests/test_network_intelligence_ni4.py`: **8 passed**.
- Legacy `opt/netconfig/selftest.py`: **ALL PASS**.
- `compileall`, launcher `py_compile`, packaging shell syntax: **PASS**.
- Focused coverage includes severity promotion, maintenance suppression with event preservation, dedup-to-same-alert, acknowledge/resolve auditing, bounded retry/backoff, durable scheduled reports, scoped API/CLI and Web viewer/operator RBAC.
- Live SMTP delivery, OpenSSH/Net-SNMP/PostgreSQL service integration, vendor trap qualification, AlmaLinux RPM/systemd validation, Ruff and mypy remain **NOT RUN / DEFERRED** where unavailable.


### NI-4 candidate artifact evidence

Candidate `netconfig_network_intelligence_ni4_candidate_2026-09-11.zip` SHA-256 `17ed1297a863eaca2eeb4a92f5bddcf3ab120804d2526c63339bda79ae1569e3` passed clean system-unzip validation: **109/109** artifact files present, **105/105** Release payload entries and each of the three SHA manifests verified, exact hidden paths retained, four executable files preserved as `0755`, ZIP CRC/path-traversal/symlink/cache/CR gates passed, and all **19/19** Markdown files carried the NI-4/PH-1/Release-28 current-state pointer. Extracted regression: **99 passed / 3 skipped**, focused NI-4 **8 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Direct `build-rpm.sh` executes and exits `2` only because `rpmbuild` is unavailable.

## PH-1 Web-console Structural Hardening verification

- Repository pytest: **105 passed / 3 skipped**.
- PH-1 focused tests: **6 passed**.
- Legacy selftest: **ALL PASS**.
- compileall / launcher py_compile / packaging shell syntax: **PASS**.
- Structural gate: `web.py` **3,767 lines / 235,124 bytes**, below the PH-1 gate of 4,000 lines / 240 KB.
- CSP gate: nonce-based script/style element policy; `script-src-attr 'none'`; `style-src-attr 'none'`; rendered login response contains no inline event or style attributes.
- Deferred: Ruff/mypy unavailable, real OpenSSH/Net-SNMP/PostgreSQL services, live browser matrix, AlmaLinux RPM/systemd and representative live-device qualification.

### PH-1 candidate artifact evidence

Candidate `netconfig_platform_hardening_ph1_candidate_2026-09-11.zip` SHA-256 `d8590fe771cbea6ff1a521880b07d8562bde06b2de560b77cafa5e202dac2f34` passed clean system-unzip validation: **112/112** artifact files identity, **108/108** Release payload and all three SHA manifests, exact hidden paths, four executables preserved as `0755`, ZIP CRC/path-traversal/symlink/cache/CR gates passed, and **57/57** Markdown current-state checks passed. Extracted regression: **105 passed / 3 skipped**, focused PH-1 **6 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Direct `build-rpm.sh` executes and exits `2` only because `rpmbuild` is unavailable.

## Platform Hardening PH-2 test evidence — 2026-09-11

Workspace evidence before packaging:

- `PYTHONPATH=opt/netconfig pytest -q tests/test_platform_hardening_ph2.py` → **9 passed**.
- `PYTHONPATH=opt/netconfig pytest -q` → **114 passed / 3 skipped**.
- Skips remain the existing service-backed OpenSSH, Net-SNMP, and PostgreSQL integration gates.

PH-2 focused coverage includes quoted-qmark-safe SQL translation, SQLite upsert compatibility translation, PostgreSQL schema type conversion, fake-driver schema bootstrap/readiness, `FOR UPDATE SKIP LOCKED` worker claiming, advisory-lock scheduler leadership, SQLite single-claim behavior, protected pre-vault PostgreSQL password-file handling, PostgreSQL parameter construction without persisted passwords, and the storage CLI surface.

Important truth boundary: fake-driver contract tests demonstrate generated SQL and control-plane behavior but are **not** live PostgreSQL qualification. A real PostgreSQL service, concurrency/HA/failover, migration drill, backup/restore, and packaged psycopg environment remain required external gates.

### PH-2 candidate artifact integrity gate

Candidate SHA-256 `6dfd6e554b08883c51a6f268bbe604bf95cc7819dad8f4bda6f023d688807d21`: ZIP CRC PASS; path traversal 0; symlinks 0; 114/114 stage/extracted byte identity; 110/110 Release payload and each SHA manifest; hidden paths exact; four executable files 0755 after system unzip; 19/19 Markdown state PASS; cache/CR 0. Extracted pytest 114 passed / 3 skipped; PH-2 focused 9 passed; selftest ALL PASS; compileall/launcher/package shell syntax PASS; direct `build-rpm.sh` rc=2 solely because `rpmbuild` is unavailable.


## Platform Hardening PH-3 gates — 2026-09-12

Executed before final packaging:

- repository pytest: **136 passed / 3 skipped**;
- focused `tests/test_platform_hardening_ph3.py`: **22 passed**;
- PH-1 structural split/CSP regression remains covered by the full suite;
- protocol registry/capability model marks NETCONF/RESTCONF/gNMI implemented;
- host, profile, RESTCONF path/query, typed gNMI path, and production TLS validation;
- NETCONF server hello/capability negotiation, fixed `<get>` / `<get-config>`, advertised-datastore fail-closed handling, response hard limits, DTD/entity/depth-safe XML parsing, and base-1.1-only fail-closed behavior;
- RESTCONF host-meta/root discovery, content-type validation, bounded malformed/oversized JSON/XML rejection, vault-only credential use, CA/mTLS configuration, and lab-gated insecure TLS;
- internal approval-gated RESTCONF subtree replace with pre-read, post-read verification and rollback-to-pre-image behavior on failed verification;
- gNMI Capabilities, Get, typed paths, ONCE Subscribe, deadline timeout, malformed output rejection, 16 MiB response rejection, mode-0600 ephemeral config, vault-resolved mTLS, secret-free argv and error redaction;
- explicit structured-failure CLI fallback only when configured;
- metadata-only protocol traces and secret redaction;
- profile rename/delete behavior;
- CLI/scopes and Web/API RBAC surfaces, including capabilities/state read endpoints and operator-or-higher protocol writes.

The three skipped integration tests remain intentional deferred service-backed gates for OpenSSH, Net-SNMP, and PostgreSQL. They must not be described as passing.

Still required/not run: real NETCONF/RESTCONF/gNMI devices, vendor-specific Cisco/Juniper/Arista/Huawei behavior, NETCONF 1.1-only/chunked peers, real TLS/mTLS interoperability, packaged `gnmic`, production credential rotation, real PostgreSQL multi-node/concurrency/HA/failover/PITR/backup-restore, service-backed OpenSSH/Net-SNMP, AlmaLinux RPM/systemd, Ruff, mypy, scale/load/failure qualification, and live SMTP/O365.

## PH-3 artifact evidence — 2026-09-12

Clean candidate `netconfig_platform_hardening_ph3_candidate_completed_2026-09-12.zip` (SHA-256 `ea4c2f56f277e76ab85f49b0647269799002d00d5ee79fedd5f6f0fa84450136`) passed system-unzip validation: **118/118** source byte identity; **114/114** entries in `RELEASE_MANIFEST.json` and each of the three SHA manifests; ZIP CRC **PASS**; traversal **0**; symlinks **0**; caches **0**; CR offenders **0**; hidden control paths **3/3 exact**; required executable modes **4/4 = 0755**; extracted focused PH-3 **22 passed**; extracted full regression **136 passed / 3 skipped**; legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**. The direct RPM helper exits `2` only because `rpmbuild` is unavailable.

The delivered FULL ZIP is rebuilt after this evidence is recorded and is independently re-extracted/retested before handoff. PH-3 remains `IMPLEMENTED_TESTING_DEFERRED` regardless of offline pass counts until applicable live/service-backed qualification is executed.

## Release 33 consolidated verification result

Status remains `IMPLEMENTED_TESTING_DEFERRED`. Final source-tree evidence before artifact creation:

```text
automation + repo hygiene focused   23 passed
PH-2 focused                         9 passed
PH-3 focused                        22 passed
Q-1 focused                         11 passed
full pytest                        168 passed / 7 skipped
legacy selftest                    RESULT: ALL PASS
compileall                         PASS
launcher py_compile                PASS
packaging shell syntax             PASS
source text CR offenders            0
cache entries after cleanup         0
symlinks                            0
historical E701-style suites        0
required executable modes           7/7 = 0755
Ruff                               NOT_RUN (binary unavailable)
mypy                               NOT_RUN (binary unavailable)
```

The seven skips remain explicit live/service-backed gates: four real PostgreSQL/Q-1 gates and three protocol/service-backed integrations.


During the consolidated focused run, tests exposed and implementation fixed: (1) NA-2 allowed resume with unresolved failed targets and lacked its advertised explicit retry service method; (2) PH-4 gNMI typed Set accidentally changed the PH-3 generic capability contract; and (3) a hygiene refactor moved Web query parsing below the API dispatch. All affected focused suites are green after correction.

Candidate artifact evidence: Clean Release 33 candidate `netconfig_release33_candidate_2026-09-12.zip` (SHA-256 `d03720a411b796458747f7d8976a8fa01f4f40859b5e51341ef031aaa343f538`) passed the artifact gate: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0**; text CR offenders **0**; source/extracted byte identity **132/132 PASS**; payload plus each SHA/release manifest **128/128 PASS**; required executable modes **7/7 = 0755**. From the clean extraction: Release 33 focused **23 passed**, PH-2 **9 passed**, PH-3 **22 passed**, Q-1 **11 passed**, full repository **168 passed / 7 skipped** in the isolated full-suite rerun, legacy selftest **ALL PASS**, and compileall/launcher py_compile/packaging shell syntax **PASS**. A first command that chained all suites hit the execution-tool timeout after full pytest reached ~82%; that interrupted run is not counted as PASS. The same candidate full suite was then rerun alone and completed cleanly (**168 passed / 7 skipped in 22.90s**).


# Historical Architecture Planning Snapshot — PH vs NI

> The status values in this retained planning snapshot describe an earlier roadmap point. They are **not current work assignments**. PH-5/PH-6 and NI phases were subsequently implemented as recorded in later release sections; current status and sequencing are controlled by `ROADMAP.md`, where no new development phase is presently assigned.

## PH — Platform Hardening / Safe Device Change

PH answers:

> How do we safely change network devices?

### PH-4 — Structured Configuration Transaction Engine

Status: `IMPLEMENTED_IN_SOURCE / COMPLETION_HARDENING`

Scope:

- Structured change lifecycle
- Approval binding
- Pre-read snapshot
- Typed NETCONF / RESTCONF / gNMI operations
- Post-change verification
- Rollback and recovery workflow
- Audit evidence and provenance
- Confirmed-commit transaction handling

### PH-5 — Intent / Desired State Automation

Status: `PLANNED`

Scope:

- Desired state model
- Current vs desired comparison
- Drift detection
- Change plan generation
- Intent validation
- Approval workflow integration
- Remediation through PH-4 transaction engine

### PH-6 — Distributed Execution / HA

Status: `PLANNED`

Scope:

- Worker execution model
- Distributed queue
- Execution ownership
- Leader/fencing model
- Failover recovery
- Large-scale change orchestration
- Multi-node reliability


# NI — Network Intelligence

NI answers:

> What exists in the network and what is happening?

## NI-1 — Endpoint Location Correlation

Status: `IMPLEMENTED_TESTING_DEFERRED`

Scope:

- IP → MAC correlation
- MAC → VLAN mapping
- VLAN → Switch port mapping
- Endpoint location discovery
- Q-BRIDGE FDB correlation
- Neighbor table correlation

Example:

```
IP
 |
MAC
 |
VLAN
 |
Switch Port
```

## NI-2 — Topology Identity

Status: `IMPLEMENTED_TESTING_DEFERRED`

Scope:

- LLDP discovery
- CDP handling
- Device identity
- Chassis identity
- Interface identity
- Neighbor relationship
- Downstream impact traversal

## NI-3 — Network Events

Status: `IMPLEMENTED_TESTING_DEFERRED`

Scope:

- SNMP Trap
- Syslog
- Link events
- Authentication events
- Reachability events
- Event normalization

## NI-4 — Alert Lifecycle

Status: `IMPLEMENTED_TESTING_DEFERRED`

Scope:

- Alert promotion
- Severity handling
- Acknowledge workflow
- Resolve workflow
- Maintenance suppression
- Notification workflow

## NI-5 — Telemetry

Status: `IMPLEMENTED_TESTING_DEFERRED`

Scope:

- SNMP polling
- gNMI telemetry
- Streaming metrics
- Interface statistics
- CPU/memory/environment telemetry
- Time-series storage
- Trend analysis
- Performance baseline

## NI-6 — Network Analytics / Operational Intelligence

Status: `IMPLEMENTED_TESTING_DEFERRED`

Scope:

### Auto Seed Discovery

- Seed device input
- Credential selection
- Discovery start workflow

### Full Network Crawl

- LLDP/CDP neighbor crawling
- Discovery queue
- Visited device tracking
- Crawl depth control
- Rate limiting
- Failure handling

### Topology Database

Nodes:

- Device
- Interface
- Link
- VLAN
- VRF
- Subnet
- Endpoint

Edges:

- CONNECTED_TO
- ATTACHED_TO
- CARRIES
- ROUTES_TO

### Unified L2/L3 Topology

- MAC path
- VLAN path
- IP path
- VRF path
- Routing relationship

### Topology Visualization

- Interactive topology graph
- Device map
- Link status
- VLAN view
- VRF view
- Path tracing
- Impact highlighting


## Release 35 PH-4 Completion Hardening

- NETCONF confirmed-commit lifecycle state model added.
- Recovery evidence schema integrated as transaction evidence boundary.
- PH-4 regression coverage added.
- Final qualification remains IMPLEMENTED_TESTING_DEFERRED until executed.


# PH-5 Intent / Desired State Automation

Status: IMPLEMENTED_TESTING_DEFERRED

Scope: DesiredState, Intent lifecycle, revisions, drift detection, Change Plan generation, PH-4 transaction integration boundary, approval and audit linkage.


# PH-5 API and Operations Surface

Status: IMPLEMENTED_TESTING_DEFERRED

Added PH-5 API helpers, intent workflow surface, and Web Console Intent Automation entry point. Device changes remain delegated to PH-4 transaction workflow.


## PH-6 Distributed Execution / HA
Status: IMPLEMENTED_TESTING_DEFERRED

## NI-6.4 Failure Risk validation — 2026-09-16

Status remains `IMPLEMENTED_TESTING_DEFERRED`.

Executed offline:

- NI-6.3 capacity + NI-6.4 focused analytics: **9 passed**.
- Full repository with `PYTHONPATH=.:opt/netconfig pytest -q`: **192 passed / 7 skipped / 0 failed**.
- Legacy `opt/netconfig/selftest.py`: **ALL PASS**.
- Python `compileall`: **PASS**.

The seven skips remain the existing live/service-backed PostgreSQL backup/restore and protocol integration gates. Q-1 source gate/Ruff remains explicitly deferred and is `NOT_RUN`, not PASS. Real vendor telemetry, real failure scenarios, production-scale calibration, and live infrastructure qualification remain deferred.



NI-6.6 Health Dashboard: IMPLEMENTED_TESTING_DEFERRED

## 2026-09-16 — NI-6 Enterprise Operations hardening

Added `tests/test_analytics_enterprise_workflow.py` covering durable insight lifecycle, managed directional impact, operator UI, viewer read-only behavior, API scopes and persisted API mutations. Source tree after hygiene repair: **202 passed / 7 skipped / 0 failed**. Legacy selftest: **ALL PASS**. Compileall, launcher py_compile and packaging shell syntax: **PASS**. Required executable modes: **7/7 = 0755**. Q-1/Ruff remains **NOT_RUN** by explicit deferral. Final artifact evidence is recorded in `VALIDATION_SUMMARY.md` after clean-extraction repetition.

## NI-6 Enterprise Operations qualification — 2026-09-16

Source: 202 passed / 7 skipped / 0 failed. Clean extraction: 202 passed / 7 skipped / 0 failed. Selftest ALL PASS. CRC, traversal, symlink, cache, CR, executable modes, `source-manifest.sha256` and internal metadata checksum gates PASS. Q-1 Ruff/mypy and live/service-backed gates remain NOT_RUN/deferred.

## Release 37 RPM installation hardening — 2026-09-16

Required source-side checks: repository regression, compileall, `bash -n` on every packaging shell script, Release 37 package identity consistency, install helper fail-closed behavior on non-AlmaLinux systems, cache/CRLF/mode hygiene, and source-manifest verification. The binary RPM build, RPM payload inspection, systemd installed-runtime smoke, and restart test require AlmaLinux 10 and remain `NOT_RUN` when executed only on the Debian artifact runner.

### RPM install v3 clean-artifact evidence

The candidate full-source archive was clean-extracted and requalified: `175/175` full-file byte identity, source/metadata manifests PASS, 8/8 required executable modes at 0755, zero cache/symlink/path-traversal/CR findings, `202 passed / 7 skipped / 0 failed`, legacy selftest `ALL PASS`, packaging shell syntax PASS, and the installer correctly refused a Debian host with exit 20. AlmaLinux binary RPM build/install/restart remains `NOT_RUN` and is not promoted by these offline results.

## Release 40 NI-7 verification

Focused NI-7 tests: **5 passed**. Full source regression before packaging: **211 passed / 7 skipped / 0 failed**. NI-7 coverage includes VRF isolation, explicit terminal routes, unresolved next-device fail-closed behavior, multipath ambiguity, preservation of distinct route dependency candidates, alternate-route evidence, analytics API scope/operator boundary, Operations UI/RBAC, and no direct execution surface. The seven existing service-backed skips remain four PostgreSQL/backup gates and three OpenSSH/Net-SNMP protocol-service gates. Q-1 live qualification is deliberately deferred.

### Release 40 fresh-clone qualification

A clean clone from the Release 40 candidate commit reproduced **8/8 Git index/worktree executable modes**, verified `source-manifest.sha256` and `SHA256SUMS`, completed **211 passed / 7 skipped / 0 failed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell/workflow-YAML checks **PASS**, and returned to a clean Git worktree after test-cache removal. The seven service-backed skips remain deferred Q-1 gates.

## Release 41 documentation truth sync verification

The documentation-only sync was revalidated against the unchanged Release 41 runtime source. Repository non-live tests remain **213 passed / 0 failed**; the seven service-backed PostgreSQL/backup/OpenSSH/Net-SNMP tests remain **skipped**, for an effective Git-checkout total of **213 passed / 7 skipped / 0 failed**. The full-source documentation-sync ZIP is expected to report **212 passed / 8 skipped / 0 failed** because `.git` is intentionally absent and `test_required_git_index_executables_are_100755` therefore skips.

Artifact executable-mode qualification uses a POSIX mode-preserving extractor (`unzip`) plus direct ZIP external-mode inspection. On this runner, Python `zipfile.extractall()` did not restore UNIX executable bits even though the ZIP central-directory metadata correctly recorded `0755`; that extraction method is therefore not used as executable-mode evidence.
## Documentation truth-sync gate — 2026-09-18

This documentation-only maintenance pass covers all 40 Markdown files. Required checks are: every Markdown file carries an explicit current-roadmap or historical pointer; `DOCUMENTATION_STATUS.md` inventories all 40 files; Q-1 is classified current/maintained; current docs identify Release 43 / `2.0.0-43`, NI-7 as the feature baseline, and no assigned next development phase; historical evidence remains labeled as chronology. This gate does not convert Ruff/mypy, AlmaLinux RPM/systemd/SELinux, PostgreSQL, protocol-service, vendor/device, routing/VRF, or scale gates into PASS.

Executed after the Markdown sync: documentation truth scan **PASS (40/40 files)**; archive-style repository regression **217 passed / 8 skipped / 0 failed**; legacy selftest **ALL PASS**; compileall, launcher `py_compile`, shell syntax and operational CR scan **PASS**. `ruff --version` could not be executed because `ruff` is not installed, so `ruff_0_16_7_actual_execution = NOT_RUN`.
### Documentation-sync final artifact gate

Final artifact gate using mode-preserving `unzip`: ZIP CRC **PASS**; source-to-extracted byte identity **190/190 PASS**; Markdown truth markers/inventory **40/40 PASS**; required executable modes **12/12 = 0755**; path traversal **0**; symlinks **0**; cache/pyc/pytest-cache entries **0**; operational CR offenders **0**; `source-manifest.sha256` **PASS**; `SHA256SUMS` **PASS**; extracted pytest **217 passed / 8 skipped / 0 failed**; extracted legacy selftest **ALL PASS**; extracted compileall / launcher `py_compile` / shell syntax **PASS**. Ruff `0.16.7` remains **NOT_RUN** because the executable is unavailable.

Delivery artifact: `netconfig-netconfig-2.0.0-43-sidebar-theme-refresh-v14.zip`. This remains Release 43 / `2.0.0-43`; the gate does not promote project status beyond `IMPLEMENTED_TESTING_DEFERRED`.


## 2026-09-22 — Release 50 working baseline: NetFlow device-form visibility fix

- Fixed the Device edit form so the NetFlow section is visible server-side for `network` devices.
- Root cause: `netflow_section`, `portmon_section`, and `appmon_section` were rendered with inline `style="display:none"`; the JavaScript toggler only changed the `hidden` property, so the inline CSS kept the sections invisible.
- Replaced unconditional inline hiding with server-side `hidden` attributes based on the selected device type; the existing JavaScript toggler continues to update visibility when device-type checkboxes change.
- Added WebUI regressions proving a network-device edit page contains a visible NetFlow section and a non-network application device keeps it hidden.
- No NetFlow collector/parser behavior or device I/O was changed.
- RPM remains deferred until the roadmap implementation is complete.


## 2026-09-22 — UI/CSS regression review

A fresh console review found and corrected cross-cutting presentation regressions introduced by the CSS/theme consolidation: a second `hidden`/`display:none` conflict on the dashboard no-results message; stale custom properties (`--txt`, `--bad`, `--brass`, `--brass2`, `--muted`); checkbox/radio controls inheriting the global 100% input width; dynamic graph markup bypassing theme classes; narrow-screen header wrapping; narrow-screen table overflow; and long Help inline-code overflow. The strict-CSP renderer still converts server-side `style=` attributes into nonce-authorized generated classes, and representative rendered pages were checked to contain zero residual inline-style attributes after transformation. Browser rendering smoke checks at 1440px and 390px showed no document-level horizontal overflow on Dashboard, Protocols, Settings, Help, or network/application Device Edit pages after the fixes; Network-device NetFlow remains visible while non-network NetFlow remains hidden.

Focused regression: `tests/test_css_regression_review.py`, `tests/test_ui1_web_console.py`, and `tests/test_platform_hardening_ph1.py` pass together. Full repository evidence must still preserve explicit live/integration skips and must not be promoted to `TESTED` or `RELEASED`.

Final review evidence: focused CSS/WebUI/CSP regression is **27 passed / 0 failed**. Bounded full repository regression totals **248 passed / 8 skipped / 0 failed**. The eight skips are the expected source-archive Git metadata check plus seven explicit live PostgreSQL/backup/protocol-service prerequisites. Representative rendered-page Chromium smoke at 1440px and 390px found no document-level horizontal overflow on Dashboard, Protocols, Settings, Help, or network/application Device Edit pages after the fixes. See `CSS_UI_REVIEW_2026-09-22.md`.

## 2026-09-23 — MC-2 focused coverage

MC-2 coverage includes observation creation, unchanged-state suppression, UNKNOWN→OK/WARNING semantics, threshold crossing (OK→WARNING→CRITICAL), noisy numeric suppression, restart-safe duplicate suppression, generator-level interface transition preservation, retention pruning, required history indexes, bounded/filterable history queries, read-only API behavior, invalid status rejection, and WebUI transition rendering. Full repository evidence for the final source artifact is recorded with the Release 50 handoff.
## 2026-09-23 — Release 50 MC-2 regression evidence

Final source-tree regression was executed in bounded groups after the MC-2 runtime/API/WebUI/retention changes: **260 passed / 8 skipped / 0 failed**. The eight skips are the expected source-archive/live-service gates: one Git-index executable-mode check (no `.git` in source ZIP), three live PostgreSQL tests, one PostgreSQL backup/restore drill, and three protocol-service integration tests. `python3 opt/netconfig/selftest.py` reports **RESULT: ALL PASS**; `compileall` passes; packaging/rpm-builder shell syntax passes. Ruff and mypy remain `NOT_RUN`.

## 2026-09-23 — Release 51 MC-3 regression evidence

MC-3 focused coverage (`tests/test_mc3_operational_evidence.py`) is **10 passed / 0 failed**. Coverage includes additive legacy event-schema migration/backfill, required normalized fields/indexes, Manager high-water transition bridging, unchanged Sensor suppression, recovery mapping, informational `UNKNOWN` handling, durable evidence-reference idempotency, legacy syslog/trap normalization, dependency-suppression regression, filtered/detail Event API reads, and Event WebUI detail with related Sensor state.

Final source-tree regression was executed in bounded groups after the MC-3 runtime/schema/API/WebUI changes:

```text
Group 1       58 passed
Group 2       74 passed
Group 3       71 passed
Group 4       67 passed / 1 skipped
Integration   7 skipped
TOTAL         270 passed / 8 skipped / 0 failed
```

The eight skips remain explicit non-passed gates: one Git-index executable-mode check because the source archive has no `.git`, three live PostgreSQL tests, one PostgreSQL backup/restore integration drill, and three protocol-service integration tests. Release 50 → Release 51 SQLite additive migration was also exercised against a real Release 50-created database containing a legacy operational event; normalized columns/indexes were added, `observed_at` was backfilled, and legacy SNMP trap entity/domain semantics were preserved. `opt/netconfig/selftest.py` reports **RESULT: ALL PASS**; `compileall`, launcher/rpm-builder `py_compile`, and packaging/rpm-builder shell syntax pass. Ruff and mypy are `NOT_RUN` because neither executable is available in this runner.

## 2026-09-23 — R51-HF1 pre-MC4 hotfix verification

Status: `IMPLEMENTED_TESTING_DEFERRED`.

Focused compatibility coverage in `tests/test_r51_pre_mc4_hotfix.py` is **8 passed / 0 failed**. It covers Net-SNMP-compatible AES256 Blumenthal extension, explicit Cisco/Reeder AES256 compatibility, FDB inference semantics, observed-edge precedence, persisted manager graph construction, same-process Vault unlock for CLI discovery, interactive Topology Web rendering, and the read-only topology graph API.

Additional topology/Web/PH-1/legacy focused execution is **40 passed / 0 failed**. The complete ordinary repository inventory was executed in four bounded groups: **58 + 74 + 71 + 75 = 278 passed**, with **1 expected source-archive Git-metadata skip**. `tests/integration` contributes **7 explicitly deferred skips**: three live PostgreSQL tests, one PostgreSQL backup/restore drill, and three live protocol-service tests. Aggregate current source evidence: **278 passed / 8 skipped / 0 failed**.

`python3 opt/netconfig/selftest.py` reports **RESULT: ALL PASS**. `python3 -m compileall`, launcher `py_compile`, and `bash -n` over packaging/rpm-builder shell scripts pass. Ruff and mypy remain `NOT_RUN` because neither executable is installed on this runner.

Required live/deferred evidence remains: FortiGate SNMPv3 SHA1+AES256 validation using the repaired client, real vendor LLDP/FDB identity behavior, PostgreSQL/backup/protocol-service integration, and formal roadmap-completion RPM qualification. None is counted as PASS.


## R54.1 / MC-6 L3 Routing Topology follow-up test scope

Focused regression covers parser normalization, same-session configuration+L3 collection, generation publication/failure preservation, unique same-VRF managed next-hop resolution, cross-VRF/ambiguous/stale fail-closed behavior, topology API scope enforcement, config-success/L3-failure isolation, and DB-only Web rendering. Source-tree qualification is **321 passed / 8 skipped / 0 failed across 329 collected tests**; L3 follow-up focused is **9/9 PASS**. Clean-extract artifact qualification is **321 passed / 8 skipped / 0 failed across 329 collected tests**, with **9/9** focused L3 tests and full structural/hash/mode parity PASS. Live vendor CLI output, AlmaLinux/systemd/SELinux, PostgreSQL production concurrency, and production-scale topology remain deferred until actually run.

## Release 56 / MC-8 source-tree qualification

Final source-tree regression before artifact freeze is **341 passed / 8 skipped / 0 failed** across **349 collected tests**. MC-8 focused is **12/12 PASS**. The eight skips are seven explicit live PostgreSQL/backup/protocol-service prerequisites and one archive-without-`.git` executable-mode check. R55→R56 additive SQLite migration preserved legacy external events and created the MC-8 source/receipt tables. `compileall`, launcher `py_compile`, packaging/tool shell syntax and legacy selftest pass. The unsigned offline helper RPM has **94 payload files**, SHA-256 `0fa3f4e877d5a6c69d56d1138341c32834f977e741ab492b63b76750611d3242`, two-build byte identity and independent verifier PASS. Live PostgreSQL, canonical AlmaLinux RPM/DNF/systemd/SELinux, real external products and production-scale ingestion remain `NOT_RUN / DEFERRED`.

## Release 56 / MC-8 clean-extract artifact qualification

Clean extraction reproduces the source-tree truth: **341 passed / 8 skipped / 0 failed** across **349 collected tests**, MC-8 focused **12/12 PASS**, compileall/launcher/shell/selftest PASS. ZIP integrity: **219 entries**, 0 duplicates/unsafe paths/symlinks, **219/219** source↔ZIP↔extract byte+mode parity, **206/206** source payload manifest, **218/218** SHA256SUMS and **12/12** required executables mode 0755. A helper RPM rebuilt from the clean extract is byte-identical to the source-tree RPM and independently verifies.

## R61 Scale & Performance Qualification

Required local gates: R61 focused regression, full bounded repository regression, MC-11 authority regression, compile/syntax/selftest, isolated synthetic capacity benchmark, MC-10 overload truncation proof, deterministic helper-RPM rebuild, and clean-extract artifact gate.

Required production gates remain separate: device/endpoint capacity, topology/routes, syslog/trap/external evidence sustained and burst ingest, NetFlow and IPFIX, incident/timeline fan-in, correlation runs/minute, concurrent operators, API/WebUI p50/p95/p99, CPU/RAM/database growth, ingest lag and bounded overload on AlmaLinux/PostgreSQL. Status values are only PASS, FAIL, BLOCKED_ENVIRONMENT and NOT_RUN. Local SQLite/synthetic evidence never counts as live production PASS.

**R61 clean-extract qualification (2026-09-24):** the provisional source artifact was extracted with system `unzip` and reproduced **435 collected / 427 passed / 8 skipped / 0 failed** across the deterministic five-way bounded partition; R61 focused coverage is **17/17 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/R61 `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The clean extract rebuilt the offline helper RPM twice byte-identically; both builds are byte-identical to the source-tree RPM and pass the independent verifier. RPM SHA-256 remains `c1458d97a19ce0390f0c6f42384c652eed1704c47f57f41e11f0c95a11d2ed5b`. This is local/offline artifact evidence only and does not establish production capacity.

## R62 qualification matrix

R62 requires real PostgreSQL evidence for migration/MC-11 persistence, concurrent collectors, external evidence idempotency, MC-10 advisory locking, Structured Change/operator concurrency, rollback atomicity, deadlock/serialization retry, connection-budget exhaustion, database restart, network interruption, backup/restore, and concurrent persisted-data API operators. Gate states are only `PASS`, `FAIL`, `BLOCKED_ENVIRONMENT`, or `NOT_RUN`. Local/fake-driver tests prove logic only and are not live PostgreSQL evidence.

### R62 source/offline qualification truth — 2026-09-24

- Repository: **453 collected / 442 PASS / 11 SKIP / 0 FAIL**.
- R62 focused: **15/15 PASS**. MC-11 authority regression: **12/12 PASS**.
- Compileall, launcher/R62 py_compile, packaging/hook shell syntax, and legacy selftest: **PASS**.
- Initial R62 campaign on this runner: **3 LOCAL_REGRESSION PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_POSTGRESQL PASS**. Production PostgreSQL claim remains false.
- Offline helper RPM: **99 payload files**, two source-tree rebuilds byte-identical, independent verifier PASS, SHA-256 `c47c4a7a1a8e2c26e86d7f5135965df3beced8fa38e593c7de8df457721edc1b`. This is not canonical live PostgreSQL/AlmaLinux evidence.
- Initial evidence bundle SHA-256: `b723e441bc309bdee8a142071f5e13271ce39c50cfd739728b7e2dccd2e60f4a`.

### R62 verified clean-extract truth

Provisional system-unzip clean extraction reproduced **453 collected / 442 PASS / 11 SKIP / 0 FAIL**; R62 focused **15/15 PASS**, MC-11 focused **12/12 PASS**, compileall/py_compile/shell/selftest PASS. Two clean-extract helper RPM rebuilds were byte-identical to the source-tree helper RPM and independently verified. Final frozen-artifact revalidation is performed after this documentation sync.


## Release 62.1 security/package regression

Required regression includes a live local redirect server proving the redirect target receives zero requests, hostile-looking SSH target argv checks, full executable-mode patch coverage, reviewed dead-code checks, PH-3 compatibility, full repository regression, clean-extract repetition, deterministic RPM rebuild, and artifact mode/checksum gates. Git-index `100755` remains a separate fresh-clone gate when `.git` metadata is available.

### R62.1 validation closeout

- Security/compatibility focused: **82 passed / 1 skipped / 0 failed**; the skip is the expected Git-index check because the source archive contains no `.git`.
- Full bounded repository regression: **458 collected / 447 passed / 11 skipped / 0 failed**. The 11 skips remain 4 existing PostgreSQL/backup live prerequisites, 3 protocol-service prerequisites, 3 R62 live-PostgreSQL prerequisites, and 1 source-archive Git-index check.
- Redirect regression uses a real local HTTP redirect server and proves the redirect target receives **0 requests**.
- compileall / launcher+qualification py_compile / packaging shell syntax / legacy selftest: **PASS**.
- Offline helper RPM `2.0.0-62.1`: two source-tree builds byte-identical; independent verifier **PASS**; SHA-256 `84caef15419b339e10f3b22a8c22c9ae80b25da910bbeceea4389b566043d042`; payload files **99**. This is offline artifact evidence, not canonical AlmaLinux/rpmbuild qualification.
- External/upstream Git-index mode repair is **not claimed complete** by the source archive. `UPSTREAM_GIT_MODE_FIX.patch` covers all **24** required operational entry points; a real upstream commit plus fresh clone is still required for Git-index `100755` PASS.

### R62.1 clean-extract qualification

The provisional clean extraction reproduced **458 collected / 447 passed / 11 skipped / 0 failed**. compileall, py_compile, packaging/tool shell syntax, and legacy selftest passed. The provisional archive structural gate recorded **329 entries / 0 duplicates / 0 unsafe paths / 0 symlinks / CRC PASS / 329/329 source-to-extract byte+mode parity / 327/327 R62.1 source manifest / 328/328 whole-tree SHA256SUMS / 24/24 required executable modes at 0755**. Two clean-extract helper RPM rebuilds were byte-identical to each other and to the source-tree `2.0.0-62.1` RPM; independent verification passed with SHA-256 `84caef15419b339e10f3b22a8c22c9ae80b25da910bbeceea4389b566043d042`. This still does not establish external Git-index `100755`.

## R63 qualification status — 2026-09-24

Source regression: **477 collected / 463 passed / 14 skipped / 0 failed**. R63 focused and compatibility coverage validates DB-session generation, stale advisory ownership rejection/reacquisition, node identity fencing, distinct failure-domain readiness, per-pass scheduler leadership, standby takeover eligibility, token/generation/lease task fencing, renewal, explicit replay-safe requeue, and `RECOVERY_REQUIRED` transition. Initial campaign: **3 LOCAL_REGRESSION PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_HA PASS**. The live blocked gates cover multi-domain membership, scheduler/node failover, worker fencing, partial-job/replay recovery, database failover/network partition, stale-lock/split-brain, restart/rejoin, and drain/failover.

## R63 verified clean-extract truth — 2026-09-24

The provisional source archive was extracted with system `unzip` and reproduced **477 collected / 463 passed / 14 skipped / 0 failed**. R63 focused coverage is **16/16 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/qualification `py_compile`, packaging/qualification/tool shell syntax, and legacy selftest are PASS. The provisional structural gate is **348 entries / 0 duplicates / 0 unsafe paths / 0 symlinks / CRC PASS / 348/348 byte+mode parity / 346/346 R63 source manifest / 347/347 whole-tree SHA256SUMS / 26/26 executable modes**. Two clean-extract helper RPM rebuilds are byte-identical to each other and to the source-tree RPM; independent verification passes. RPM SHA-256 is `1e2a40476c212d2ffe410d51ef1cd9b2fac3051fc96bf30789539be5bca4b60d`. This is local/offline artifact evidence only; live HA remains deferred.

## R64 qualification matrix

R64 adds `qualification/r64_runner.py`, `R64_GATE_CATALOG.json`, and fixed-name assessor hook templates. Gate states remain `PASS`, `FAIL`, `BLOCKED_ENVIRONMENT`, and `NOT_RUN`. Evidence classes are `LOCAL_REGRESSION`, `LOCAL_ABUSE`, and `LIVE_ABUSE`; local results never satisfy production-security gates. The live matrix covers authz/object boundaries, CSRF/session revocation, API-token scope/revoke/replay, hostile external evidence, RESTCONF/SSH/OAuth egress abuse, XSS/CSP/request framing/body exhaustion, archive/parser bombs and special files, secret leakage/redaction, MC-11 non-execution, OS/RPM/SELinux/service-account confinement, resource exhaustion/slow clients, and independent assessor sign-off.

## Historical R64 verification evidence

Source-tree regression: **498 collected / 484 PASS / 14 SKIP / 0 FAIL**. R64 focused: **21/21 PASS**. MC-11 focused: **12/12 PASS**. Security/compatibility focused set: **102 PASS / 1 expected no-.git SKIP / 0 FAIL**. Initial selected R64 campaign: **6 local PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_ABUSE PASS**; `production_security_claim=false`. The runner all-local nested full-regression invocation exceeded the surrounding execution envelope, so the full regression was executed separately with the same deterministic five-group partition and recorded in the evidence bundle; this does not change its `LOCAL_REGRESSION` class.

## R65 operator-workflow qualification

R65 adds focused persisted-journey tests and `qualification/r65_runner.py`. Evidence classes are `LOCAL_REGRESSION`, `LOCAL_WORKFLOW`, and `LIVE_OPERATOR`; fixed live hooks cover browser continuity, path/proposal continuity, role separation, snapshot revalidation, exact verification, recovery, rollback, restart continuity, concurrent-operator isolation, and independent acceptance. Local evidence never establishes production operator acceptance.

### Recorded R65 evidence

- Full deterministic repository regression: **508 collected / 494 PASS / 14 SKIP / 0 FAIL**.
- R65 focused: **10/10 PASS**; retained MC-11: **12/12 PASS**.
- Initial qualification campaign: **4 local PASS / 0 FAIL / 10 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_OPERATOR PASS**; `production_operator_workflow_claim=false`.
- compileall / R65 py_compile / shell syntax / legacy selftest: **PASS**.
- Final source structural gate: **385 entries / 0 duplicate / 0 unsafe / 0 symlink / CRC PASS / 385/385 byte+mode parity / 383/383 source manifest / 384/384 SHA256SUMS / 30/30 executable modes**.
- Local workflow evidence does not satisfy any required `LIVE_OPERATOR` gate.

## R66 qualification

R66 adds focused tests for read-only supportability, queue/lag/recovery visibility, collector drop/error redaction, sanitized support-bundle contents, API scope enforcement, request IDs, aggregate metrics, release identity and qualification-runner fail-closed behavior. `qualification/r66_runner.py` defines local evidence separately from ten fixed `LIVE_SUPPORT` hooks. Unrun live service/PostgreSQL/collector/failure-injection drills remain `BLOCKED_ENVIRONMENT` or `NOT_RUN` and cannot establish `production_supportability_claim=true`.

## R67 release-candidate qualification

R67 evidence classes are `LOCAL_REGRESSION`, `LOCAL_ARTIFACT`, and `LIVE_RC`. Local gates cover release/schema/freeze identity, focused R67 tests, full bounded regression, MC-11 authority, synchronized release manifest/SPDX SBOM, offline RPM reproducibility/verification, and repository/package hygiene. Twelve fixed `LIVE_RC` hooks cover independent clean checkout/CI, AlmaLinux RPM/systemd/SELinux, R66→R67 upgrade, backup/restore/rollback, PostgreSQL, multi-node HA, real protocol/vendor devices, production scale, independent security, browser/operator acceptance, supportability, and MC-11 end-to-end approved change/verification/rollback.

`release_candidate_qualified=true` requires all twelve required live gates selected and PASS against the exact same candidate fingerprint. Any source/package change invalidates prior RC evidence. R67 never sets a production-release claim and never promotes `RELEASED`.

### R67 source-tree qualification truth — 2026-09-24

- Complete deterministic five-group repository regression: **530 collected / 516 PASS / 14 SKIP / 0 FAIL**. The 14 skips are unchanged environment prerequisites: 4 PostgreSQL/backup, 3 protocol services, 3 R62 live PostgreSQL, 3 R63 HA PostgreSQL, and 1 archive-without-`.git` Git-index mode check.
- R67 focused: **11/11 PASS**; retained MC-11: **12/12 PASS**; R60–R67 transition + MC-11 focused set: **142/142 PASS**.
- compileall / qualification and release-metadata py_compile / shell syntax / legacy selftest: **PASS**.
- Initial selected R67 campaign before final freeze: **6 local PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_RC PASS**; `release_candidate_qualified=false`, `production_release_claim=false`. Final evidence is rerun against the frozen source-manifest fingerprint.
- Offline helper RPM `2.0.0-67`: **103 payload files / 1,932,895 bytes**, payload SHA-256 `b5a26189c64c06c9fe60735fa3d50c546a47c3056221adc36d27f44faac1c761`; source-tree rebuilds byte-identical; independent verifier PASS; RPM SHA-256 `1baf1412875aa66ad01c6e0fddc7d17bf11e57306e1d0f9bc93e7c65438fdc91`. This is local artifact evidence only.

## R67.2 local corrective validation — 2026-09-25

- R67.2 focused fresh login/migration/Core-PostgreSQL/History split/bootstrap tests: **9 PASS / 0 FAIL**.
- Selected R67.2 + inherited platform/PostgreSQL/security/credential regression: **71 PASS / 0 FAIL**.
- Full repository inventory executed as 12 bounded mutually exclusive file groups: **548 collected / 534 PASS / 14 SKIP / 0 FAIL**. The 14 skips are explicit live PostgreSQL/protocol-service prerequisites plus the expected no-`.git` executable-mode check.
- Single-process `pytest -q`: outer execution timed out at about 37% with no failure output; **not counted as PASS**.
- `compileall`, selected `py_compile`, all packaging/qualification/tool `bash -n`, Node JavaScript syntax and legacy selftest: **PASS**.
- Offline helper RPM deterministic A/B rebuild and independent verifier: **PASS**. This is not canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux evidence.
- Real fresh PostgreSQL Core bootstrap, PostgreSQL upgrade/concurrency/outage/recovery, AlmaLinux 10 install, browser/operator, HA, scale, independent security, vendor/protocol, supportability and MC-11 live E2E remain **NOT_RUN / BLOCKED_ENVIRONMENT**. No release promotion claim is made.

## 2026-10-13 documentation validation result

Markdown inventory/applicability: **67/67 PASS** (54 maintained, 13 historical). Canonical-state consistency: **PASS**, executing the existing `test_release_67_rc_canonical_truth_is_consistent` assertion function directly. The pytest runner was **NOT_RUN** because the installed Python has no pytest module; direct assertion execution is not reported as a pytest-suite result. Local Markdown links and fenced-code balance pass the documentation audit. All **399 non-Markdown files** checked before/after synchronization are byte-unchanged. No Git operations, full product regression, RPM build or LIVE_RC gates were executed. Original Markdown is recoverable from the external temporary backup created for this sync.

## SITE-03 remote ICMP / shared Channel — 2026-12-07 independent candidate

Source baseline: uploaded `netconfig.zip`, SHA-256
`c632094d33a23cb662cd53a05fdbf6fa52035f49a762af67a0815f0c92c44208`.
The original archive was not modified. Work was performed in an independent
candidate tree; the active Windows source root and 2.0.0-67.16 RPM were not changed.

- `tests/test_sensor_channels_ping.py` + `tests/test_site_collectors.py`:
  **67 PASS** (one real raw-socket loopback test excluded from the passing run).
- `tests/test_monitor_schedule.py` + `tests/test_service_channels.py` +
  `tests/test_channel_conditions.py`: **51 PASS**.
- `tests/test_optional_templates.py` + `tests/test_optional_ha.py`: **13 PASS**.
- `tests/test_web_ux.py`: **48 PASS**.
- Total focused/adjacent regression evidence: **179 PASS** across the four
  independent test groups above; no full repository regression is claimed.
- A single-process invocation combining all eight modules timed out before
  completing/cleanly exiting and is not counted as a pass. The module groups
  above were therefore run independently; the full repository regression is
  still NOT_RUN.
- Version-specific `source-manifest.sha256`, SBOM and `RELEASE_MANIFEST.json`
  were intentionally not regenerated; they still describe the input 67.16
  package. Candidate integrity is provided by the external SITE-03 candidate
  manifest and SHA256SUMS. This ZIP is not release/package-ready.
- Coverage includes IPv4/IPv6 job generation and worker dispatch, Ping-only
  assignment, feature gates, central-probe exclusion, per-device cadence,
  bounded long-timeout deadline, full Channel payload validation, original
  timestamps, observer/source generation/instance/context, warning projection,
  sequence and sample-token replay idempotency, crash-after-commit projection
  retry, history-only offline replay, disabled-feature drain, pairing rotation,
  release back to central ownership, and existing central/service regressions.
- The real loopback ICMP test was attempted once. `/usr/bin/ping` exists, but
  execution returned `ping: socket: Operation not permitted`; this container
  lacks `CAP_NET_RAW`. This is an environment block, not a successful live Ping.
- Real branch network, AlmaLinux/systemd/SELinux, PostgreSQL, multi-site soak,
  and full repository regression: **NOT_RUN**. No live host/database, Git write/commit, RPM, package version or production deployment was changed.
  A read-only Git status inspection was performed; the original `.git/index` bytes were restored.

The 19/89/50/2 capability distribution reflects the source-only SITE-03 status
change (SITE-03 moved from planned to source-present); it is not a completion
percentage. PARITY-01 remains partial pending real platform/device qualification.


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
