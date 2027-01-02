# Roadmap

# 2027-01-02 — R67.17 Consolidated Corrective Source Release identity

**IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** R67.17 is a corrective RC
identity (`2.0.0-67.17`), not a feature stage: shipped source changed after the
67.16 RPM, so the package release advances. It covers every source change since
67.16 plus the qualification-harness and Q-1 source-gate repairs. The R67.17
runner (`qualification/r67_17_runner.py`) binds evidence to this identity; the
older Q2/R60–R67.2 runners keep checking their own historical releases by design.
The candidate is frozen in `R67_17_SOURCE_MANIFEST.json` (`tools/freeze_candidate.py`);
the runner refuses live gates if the tree drifts from it. An unsigned offline 67.17
RPM is built with the stdlib builder; all 12 LIVE_RC gates remain NOT_RUN. R68 remains the
explicit production release decision. Do not create MC-12.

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

# 逐項原始驗收與剩餘工程（160/160）

來源路徑相對於原 ZIP 的 netconfig/ 根；每列列出已讀來源查核入口。N 列來源為相鄰能力查核入口而非專用功能證據。測試欄指向測試檔，只有標示既有 JUnit 的模組是在本次精確 851 候選 final selected run 中曾執行；相關模組 PASS 不保證本列完整驗收。完整宣告行號及引用位置另附索引。

## SEN — Sensor／Channel 共用模型

### SEN-01 — 穩定 Sensor 身份

**部分實作**；原清冊 `partial`。

- 原始驗收：重啟、重新命名及升級後仍可追溯同一監控，不產生重複採樣。
- 來源查核入口：`opt/netconfig/netconfig/sensor_channels.py`；`opt/netconfig/netconfig/sensor.py`；`opt/netconfig/netconfig/monitor_persistence.py`。
- 測試與證據：`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）；`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：UUID、改名及目前結果交易已有；舊略過 token、全後端與 Adapter 遷移未閉合。。

### SEN-02 — 單一 Sensor 多 Channel

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：Ping 的延遲、最小、最大、丟包及抖動共用同一 Sensor。
- 來源查核入口：`opt/netconfig/netconfig/icmp.py`；`opt/netconfig/netconfig/ping_monitor.py`；`opt/netconfig/netconfig/sensor_channels.py`；`opt/netconfig/netconfig/web_channels.py`。
- 測試與證據：`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：Ping 單一 bundle 多值已存在；精確版本全測及 IPv4/IPv6 原生驗證。。

### SEN-03 — 主 Channel

**部分實作**；原清冊 `partial`。

- 原始驗收：卡片、清單、API 及通知使用同一選定主值。
- 來源查核入口：`opt/netconfig/netconfig/sensor_channels.py`；`opt/netconfig/netconfig/web_channels.py`；`opt/netconfig/netconfig/operational_alerts.py`。
- 測試與證據：`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）；`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：主值及通知讀取已有；全 API、列表與 Adapter 同值一致性待補。。

### SEN-04 — 數值、布林、文字對照與單位

**部分實作**；原清冊 `partial`。

- 原始驗收：缺值與未知不能當成 0 或正常，狀態與單位一致。
- 來源查核入口：`opt/netconfig/netconfig/sensor_channels.py`；`opt/netconfig/netconfig/service_channels.py`；`opt/netconfig/netconfig/snmp_channels.py`；`opt/netconfig/netconfig/monitor_diagnostics.py`。
- 測試與證據：`tests/test_service_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_snmp_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：共用型別/單位/Unknown；全部舊 Adapter 及診斷待統一。。

### SEN-05 — 縮放、計數器差值與速率

**部分實作**；原清冊 `partial`。

- 原始驗收：處理 counter wrap、設備重啟及不規則間隔。
- 來源查核入口：`opt/netconfig/netconfig/interface_counters.py`；`opt/netconfig/netconfig/interface_channels.py`；`opt/netconfig/netconfig/vendor_measurements.py`。
- 測試與證據：`tests/test_interface_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：counter 和數值轉換已有；全設備重啟、wrap、間隔及廠牌單位待補。。

### SEN-06 — 每 Channel 上下限、遲滯與持續時間

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：各通道可分別觸發 Warning/Critical 並定義恢復條件。
- 來源查核入口：`opt/netconfig/netconfig/sensor_channels.py`；`opt/netconfig/netconfig/channel_conditions.py`；`opt/netconfig/netconfig/operational_alerts.py`。
- 測試與證據：`tests/test_channel_conditions.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：逐 Channel 限值、確認、遲滯、恢復已有；完整支援輸入及原生驗證。。

### SEN-07 — 多 CPU／磁碟／VPN 分組心跳圖

**部分實作**；原清冊 `partial`。

- 原始驗收：同類項目合併小圖，滑鼠和鍵盤都能查時間與通道值。
- 來源查核入口：`opt/netconfig/netconfig/web_channels.py`；`opt/netconfig/netconfig/web_history.py`；`opt/netconfig/netconfig/snmp_channels.py`。
- 測試與證據：`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）；`tests/test_snmp_channels.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：分組圖和鍵盤點檢已有；CPU/磁碟/VPN 全類型呈現待補。。

### SEN-08 — 每輪寫入預算與批次保存

**部分實作**；原清冊 `partial`。

- 原始驗收：按本次收集目標更新，不按全庫設備數重複改寫。
- 來源查核入口：`opt/netconfig/netconfig/monitor_persistence.py`；`opt/netconfig/netconfig/monitor_schedule.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：批次、目前列與低空間模式已有；全域預算、缺口 ledger、Ping/SNMP/Site/PG 尚缺（1）。。

### SEN-09 — 舊資料與身份遷移

**部分實作**；原清冊 `partial`。

- 原始驗收：可重入、保留既有歷史和告警身份，無聲資料遺失不算成功。
- 來源查核入口：`opt/netconfig/netconfig/sensor_channels.py`；`opt/netconfig/netconfig/monitor_persistence.py`；`opt/netconfig/netconfig/history_maintenance.py`。
- 測試與證據：`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）；`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：舊 raw 遷移、改名已有；全後端歷史身份及低空間長期去重待補（1/3）。。

### SEN-10 — 共用 Adapter 結果契約

**部分實作**；原清冊 `partial`。

- 原始驗收：新增協定不再另造一套歷史、狀態、通知和圖表。
- 來源查核入口：`opt/netconfig/netconfig/monitor_persistence.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/monitor_diagnostics.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）；`tests/test_service_channels.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：服務共用契約已有；全 Adapter、PG 與設定未統一（1/3/5/6）。。

## DEP — 依賴暫停及介面告警降噪

### DEP-01 — 設定主 Sensor 及下游依賴

**部分實作**；原清冊 `partial`。

- 原始驗收：使用者明確指定主監控，能查誰依賴誰。
- 來源查核入口：`opt/netconfig/netconfig/sensor_dependencies.py`；`opt/netconfig/netconfig/web_dependencies.py`；`opt/netconfig/netconfig/dependencies.py`。
- 測試與證據：`tests/test_parity02_sensor_dependencies.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_mc6_service_dependency_graph.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Sensor UUID 主從與 UI；同範圍有限，全部類型與跨站尚缺。。

### DEP-02 — 上游故障時暫停／抑制子監控

**部分實作**；原清冊 `partial`。

- 原始驗收：保留證據與原因，避免一個上游故障發出整批重複告警。
- 來源查核入口：`opt/netconfig/netconfig/sensor_dependencies.py`；`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/operational_events.py`。
- 測試與證據：`tests/test_parity02_sensor_dependencies.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity02_link_policy_budget.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：選定告警抑制已有；長期 Down 續期及全子監控降噪未閉合。。

### DEP-03 — Unknown、過期與手動暫停分開

**僅剩驗證（暫定）**；原清冊 `planned`。

- 原始驗收：沒有採樣或主監控被手動暫停，不得推定上游 Down。
- 來源查核入口：`opt/netconfig/netconfig/sensor_dependencies.py`；`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/sensor_channels.py`。
- 測試與證據：`tests/test_parity02_sensor_dependencies.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Unknown/Paused/過期不當 Down 已有直接規則；精確版本驗證，廣泛整合另列 DEP-02。。

### DEP-04 — 循環、深度及範圍保護

**僅剩驗證（暫定）**；原清冊 `partial`。

- 原始驗收：拒絕自循環，跨站及遍歷有界。
- 來源查核入口：`opt/netconfig/netconfig/sensor_dependencies.py`；`opt/netconfig/netconfig/web_dependencies.py`。
- 測試與證據：`tests/test_parity02_sensor_dependencies.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：有 cycle/depth/edges budget 與跨站拒絕；精確版本驗證。。

### DEP-05 — 多主監控 AND／OR 規則

**僅剩驗證（暫定）**；原清冊 `planned`。

- 原始驗收：多上游的條件有明確設定，不用同時故障猜因果。
- 來源查核入口：`opt/netconfig/netconfig/sensor_dependencies.py`；`opt/netconfig/netconfig/web_dependencies.py`。
- 測試與證據：`tests/test_parity02_sensor_dependencies.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：明確 AND/OR 條件及規則保存；完整驗證支援範圍真值與重啟。。

### DEP-06 — 上游恢復後延遲重查

**部分實作**；原清冊 `planned`。

- 原始驗收：恢復等待期內不重發全部告警。
- 來源查核入口：`opt/netconfig/netconfig/sensor_dependencies.py`；`opt/netconfig/netconfig/availability_reports.py`；`opt/netconfig/netconfig/stop_checks.py`。
- 測試與證據：`tests/test_parity02_sensor_dependencies.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_recovery_wait_evidence.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：dwell 與新子採樣已有；全 Adapter 重派工、遠端 Recovery 待補。。

### DEP-07 — 介面預設收集而非全面告警

**部分實作**；原清冊 `partial`。

- 原始驗收：一般電腦開關不會預設觸發營運警報。
- 來源查核入口：`opt/netconfig/netconfig/interface_channels.py`；`opt/netconfig/netconfig/monitor_persistence.py`；`opt/netconfig/netconfig/operational_alerts.py`。
- 測試與證據：`tests/test_parity02_link_policy_budget.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_interface_channels.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：collect-only 與選定 policy；全 Poll/Trap/廠牌/遠端政策尚缺。。

### DEP-08 — 人工選定基礎設施告警介面

**部分實作**；原清冊 `planned`。

- 原始驗收：WAN、LAG、LLDP/CDP 等可提建議，但不自行採納。
- 來源查核入口：`opt/netconfig/netconfig/interface_channels.py`；`opt/netconfig/netconfig/web_channels.py`；`opt/netconfig/netconfig/topology.py`。
- 測試與證據：`tests/test_parity02_link_policy_budget.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_interface_channels.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：人工選定 link 已有；WAN/LAG/LLDP/CDP 可解釋建議與覆核未完整。。

### DEP-09 — Poll 與 Trap 共用介面政策

**部分實作**；原清冊 `partial`。

- 原始驗收：同一介面的抑制、嚴重性及恢復條件一致。
- 來源查核入口：`opt/netconfig/netconfig/snmp_trap.py`；`opt/netconfig/netconfig/interface_channels.py`；`opt/netconfig/netconfig/operational_alerts.py`。
- 測試與證據：`tests/test_parity02_poll_flap_policy.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity02_link_policy_budget.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Poll/Trap 選定政策及確認；全類型嚴重性/復原及遠端待補。。

### DEP-10 — Down／Up 確認及 flap 彙總

**部分實作**；原清冊 `partial`。

- 原始驗收：連續失敗和恢復可設定，反覆震盪能彙成一件事件。
- 來源查核入口：`opt/netconfig/netconfig/channel_conditions.py`；`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/interface_channels.py`。
- 測試與證據：`tests/test_channel_conditions.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity02_poll_flap_policy.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：確認、quiet period、有限 flap 摘要；全震盪事件收斂未完成。。

### DEP-11 — errors／discards 使用差值或速率

**部分實作**；原清冊 `partial`。

- 原始驗收：歷史累計值非零不能永久告警，首次採樣缺前值應顯示未知。
- 來源查核入口：`opt/netconfig/netconfig/interface_counters.py`；`opt/netconfig/netconfig/interface_channels.py`。
- 測試與證據：`tests/test_interface_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity02_link_policy_budget.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：介面差值/速率已有；全 errors/discards 與舊告警整合待補。。

## HIE — Site／Group／Device／Sensor 繼承

### HIE-01 — 站點與巢狀群組樹

**部分實作**；原清冊 `partial`。

- 原始驗收：按 Site/Group 管理，不因多重分類重複輪詢同設備。
- 來源查核入口：`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/inventory.py`；`opt/netconfig/netconfig/site_roster.py`。
- 測試與證據：`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：巢狀選定父群組；完整 Site/Sensor 樹待補。。

### HIE-02 — 各層掃描間隔

**部分實作**；原清冊 `planned`。

- 原始驗收：可覆寫且可查有效值來自哪一層。
- 來源查核入口：`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/service_cadence.py`；`opt/netconfig/netconfig/monitor_schedule.py`。
- 測試與證據：`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_availability_cadence.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：中央 Service 間隔與來源；全層全類型未接通。。

### HIE-03 — 憑證參照繼承

**部分實作**；原清冊 `partial`。

- 原始驗收：只繼承 vault 參照，不散播明文。
- 來源查核入口：`opt/netconfig/netconfig/vault.py`；`opt/netconfig/netconfig/credentials.py`；`opt/netconfig/netconfig/device_templates.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_credentials.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：reference-only 預檢；執行時多層 Vault 繼承缺。。

### HIE-04 — 通知與值班繼承

**部分實作**；原清冊 `planned`。

- 原始驗收：收件人、停用及子層覆寫來源可查。
- 來源查核入口：`opt/netconfig/netconfig/notification_policy.py`；`opt/netconfig/netconfig/monitor_inheritance.py`。
- 測試與證據：`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：中央多欄位繼承；跨站與停用語義未閉合。。

### HIE-05 — 維護與依賴繼承

**部分實作**；原清冊 `planned`。

- 原始驗收：合併規則明確，不靜默取消限制。
- 來源查核入口：`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/notification_pauses.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_scoped_stop_checks.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：群組維護與 stop scope；繼承依賴合併待補。。

### HIE-06 — Channel 限值及單位繼承

**部分實作**；原清冊 `planned`。

- 原始驗收：不同類型不得誤用單位及門檻。
- 來源查核入口：`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/sensor_channels.py`。
- 測試與證據：`tests/test_parity03_channel_rollout_scheduled_maintenance.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：typed rollout 單位比對；快照不是連續跨層繼承。。

### HIE-07 — 標籤、模板與監控組合

**部分實作**；原清冊 `partial`。

- 原始驗收：快照新增與持續繼承分開呈現。
- 來源查核入口：`opt/netconfig/netconfig/device_templates.py`；`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/inventory.py`。
- 測試與證據：`tests/test_optional_templates.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：快照與政策分離；持續組合及標籤繼承、完整監控包待做。。

### HIE-08 — 批次預覽、衝突及回復

**部分實作**；原清冊 `partial`。

- 原始驗收：一百台變更先看影響數與差異，不能改未選欄位。
- 來源查核入口：`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/manual_discovery.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_channel_rollout_scheduled_maintenance.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：100設備 review/CAS、最新政策復原；完整 rollout rollback/欄位衝突待補。。

## DSC — 受控發現與設備範本

### DSC-01 — 核准 IP／CIDR 發現範圍

**部分實作**；原清冊 `review_required`。

- 原始驗收：限制主機數、速率、並行數與排除網段，不自行擴大掃描。
- 來源查核入口：`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/web_optional.py`。
- 測試與證據：`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：核准 IPv4 有界 scope；IPv6/完整多協定限制待做。。

### DSC-02 — Ping／ARP／SNMP 辨識

**部分實作**；原清冊 `partial`。

- 原始驗收：ICMP 被擋不等於設備不存在，身份需來源證據。
- 來源查核入口：`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/network_intelligence.py`；`opt/netconfig/netconfig/snmp.py`。
- 測試與證據：`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：受控 Ping/現存 ARP MAC；完整多協定辨識待做。。

### DSC-03 — sysObjectID／Vendor Profile 配對

**部分實作**；原清冊 `partial`。

- 原始驗收：預覽廠牌與建議監控，未知不猜測。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/vendor_models.py`；`opt/netconfig/netconfig/manual_discovery.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：廠牌 profile；發現流程缺完整 sysObjectID 辨識與建議。。

### DSC-04 — 名稱、IP、MAC、序號去重

**部分實作**；原清冊 `partial`。

- 原始驗收：同設備多個位址可人工合併，避免重複負載。
- 來源查核入口：`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/inventory.py`；`opt/netconfig/netconfig/network_intelligence.py`。
- 測試與證據：`tests/test_parity03_channel_rollout_scheduled_maintenance.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：已實作 `device_merge.py`／`web_device_merge.py`（序號／MAC／sysName+sysObjectID 連通元件偵測、人工合併與完整 Undo、更名/刪除連動、交易原子化）；多址 alias 與實機驗證待做。

### DSC-05 — 發現後審查再納管

**僅剩驗證（暫定）**；原清冊 `partial`。

- 原始驗收：未確認設備不能自行長期輪詢。
- 來源查核入口：`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/web_optional.py`；`opt/netconfig/netconfig/device_templates.py`。
- 測試與證據：`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘（2026-12-28）：已補上審查 10 分鐘過期擋下、`candidate_status()` / `eligible_hosts()`、`/discovery` 資格 badge 與預填、`enables_polling` 標註；剩餘：Python 3.12+ 完整 HTTP 測試與實機驗證。

### DSC-06 — 設定快照範本批次新增

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：現有範本預覽後 create-only 加入，不覆蓋舊設備。
- 來源查核入口：`opt/netconfig/netconfig/device_templates.py`；`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/web_optional.py`。
- 測試與證據：`tests/test_optional_templates.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：快照範本預覽及 create-only 原子新增；驗證升級與批次。。

### DSC-07 — Router／Switch／Firewall 範本包

**部分實作**；原清冊 `partial`。

- 原始驗收：CPU、Memory、介面、VPN、硬體與告警介面可選。
- 來源查核入口：`opt/netconfig/netconfig/device_templates.py`；`opt/netconfig/netconfig/vendor_profiles.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘（2026-12-28）：已補上 `device_type_for()`、`check_field_isolation()` 與 `describe_pack()`；剩餘：完整可執行監控包擴充與實機驗證。

### DSC-08 — Linux／Windows／Application 範本包

**部分實作**；原清冊 `partial`。

- 原始驗收：按能力選資源、服務和網址，分類欄位不串用。
- 來源查核入口：`opt/netconfig/netconfig/device_templates.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘（2026-12-28）：已補上 `device_type_for()`、`check_field_isolation()`（禁止跨類型欄位串用）與 `describe_pack()`；剩餘：完整資源服務組合與實機驗證。

### DSC-09 — 憑證與權限預先測試

**部分實作**；原清冊 `partial`。

- 原始驗收：測試未儲存值，區分認證、權限、協定與不支援。
- 來源查核入口：`opt/netconfig/netconfig/device_templates.py`；`opt/netconfig/netconfig/vault.py`；`opt/netconfig/netconfig/web_optional.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_optional_templates.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘（2026-12-28）：已新增 `credential_preflight.py` 與 `/credential-preflight` Web 表單（不存密鑰、四類錯誤分類、HTTP/HTTPS 實測 PASS）；剩餘：互動式 SSH 密碼驗證與 `snmp.py` 未儲存憑證單點 GET helper（目前誠實回報 `unsupported`）。

### DSC-10 — 定期發現與待審清單

**部分實作**；`PRODUCT_CAPABILITIES.json` 現況為 `partial`（原清冊 `planned`）。

- 原始驗收：重掃不重複建立，新出現和消失設備有待辦。
- 來源查核入口：`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/monitor_schedule.py`。
- 測試與證據：`tests/test_parity03_inheritance_discovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘（2026-12-28）：已補上 `diff_runs()`、`pending_queue()`、`/discovery` 待審差異面板、`due_scheduled_ranges()` 與 opt-in `run_due_rescans()`（預設關閉）；剩餘：預設關閉的背景排程自動觸發迴圈與實機驗證。

## SLA — 可用率、歷史與 SLA

### SLA-01 — Up／Down／Unknown／Paused 時間模型

**部分實作**；原清冊 `partial`。

- 原始驗收：按時間計算，沒有資料不能補成 Up。
- 來源查核入口：`opt/netconfig/netconfig/availability_reports.py`；`opt/netconfig/netconfig/availability_policy_time.py`；`opt/netconfig/netconfig/site_availability.py`。
- 測試與證據：`tests/test_parity04_availability_cadence.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_observed_policy_time.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：相鄰證據估算；完整獨立時間及所有來源、低空間缺口未閉合。。

### SLA-02 — 可用率與 Coverage

**部分實作**；原清冊 `planned`。

- 原始驗收：分子、分母、未知及有效覆蓋明確呈現。
- 來源查核入口：`opt/netconfig/netconfig/availability_reports.py`；`opt/netconfig/netconfig/availability_daily.py`；`opt/netconfig/netconfig/site_sla_contracts.py`。
- 測試與證據：`tests/test_parity04_availability_cadence.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_sla_contracts.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：availability/coverage 分母已有；全類型與跨站證據仍缺。。

### SLA-03 — 停機起訖、時間與清單

**部分實作**；原清冊 `partial`。

- 原始驗收：跨重啟和報表邊界仍可追蹤，標示不完整事件。
- 來源查核入口：`opt/netconfig/netconfig/availability_reports.py`；`opt/netconfig/netconfig/availability_continuity.py`；`opt/netconfig/netconfig/site_outage_evidence.py`。
- 測試與證據：`tests/test_parity04_daily_availability_recovery.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_outage_evidence.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Down 區間、跨日 fragments；長期事件與 remote Recovery 待補。。

### SLA-04 — MTTR／MTBF

**部分實作**；原清冊 `planned`。

- 原始驗收：依明確故障定義計算，維護和缺值不能混入。
- 來源查核入口：`opt/netconfig/netconfig/availability_continuity.py`；`opt/netconfig/netconfig/availability_daily.py`。
- 測試與證據：`tests/test_parity04_daily_availability_recovery.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_reliability_continuity.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：MTTR/MTBF 估算；完整排除及獨立時間/跨來源未閉合。。

### SLA-05 — 維護與依賴時間排除

**部分實作**；原清冊 `planned`。

- 原始驗收：報表列出排除時間，政策修改不靜默改寫舊結果。
- 來源查核入口：`opt/netconfig/netconfig/availability_reports.py`；`opt/netconfig/netconfig/availability_policy_time.py`；`opt/netconfig/netconfig/site_policy_history.py`。
- 測試與證據：`tests/test_parity04_pause_business_intervals.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_observed_policy_time.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：證據排除、歷史政策；獨立時間、dependency/remote Recovery 待補。。

### SLA-06 — 七天明細、第三十天內每日彙總

**部分實作**；原清冊 `source_present`。

- 原始驗收：保留現有 7/30 天政策，彙總有筆數及缺口。
- 來源查核入口：`opt/netconfig/netconfig/history_policy.py`；`opt/netconfig/netconfig/history_rollup.py`；`opt/netconfig/netconfig/availability_daily.py`。
- 測試與證據：`tests/test_seven_day_retention.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_layered_retention.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：7/30、計數摘要已有；低空間缺口、所有後端類型未統一。。

### SLA-07 — 時間加權每日 SLA

**部分實作**；原清冊 `planned`。

- 原始驗收：壓縮前保存各狀態秒數，不能用日均值冒充精確可用率。
- 來源查核入口：`opt/netconfig/netconfig/availability_daily.py`；`opt/netconfig/netconfig/availability_continuity.py`；`opt/netconfig/netconfig/site_availability_archive.py`。
- 測試與證據：`tests/test_parity04_daily_availability_recovery.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_archive.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：每日狀態秒數與 continuity；舊資料不回填、全類型時間證據未覆蓋。。

### SLA-08 — 站點、群組、業務服務 SLA

**部分實作**；原清冊 `planned`。

- 原始驗收：可定目標及工作時段，下鑽造成違約的監控。
- 來源查核入口：`opt/netconfig/netconfig/site_sla_contracts.py`；`opt/netconfig/netconfig/site_business_calendar.py`；`opt/netconfig/netconfig/availability_daily.py`。
- 測試與證據：`tests/test_parity04_site_sla_contracts.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_cross_revision_sla.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Site contract、named services/group sensor-time；獨立服務 catalog、歷史群組和全域 business SLA 缺。。

### SLA-09 — 排程 HTML／CSV／PDF 報表

**部分實作**；原清冊 `partial`。

- 原始驗收：期間超過保留範圍時標不完整，不私自延長保存。
- 來源查核入口：`opt/netconfig/netconfig/site_sla_export.py`；`opt/netconfig/netconfig/site_sla_schedule.py`；`opt/netconfig/netconfig/site_sla_pdf.py`；`opt/netconfig/netconfig/operational_alerts.py`。
- 測試與證據：`tests/test_parity04_site_sla_export.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_sla_schedule.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_sla_pdf.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：有限 HTML/CSV/PDF 與排程；Unicode、其他報表、完整歷史權威待補。。

## SITE — 完整分站 Collector 與 HA

### SITE-01 — 分站向外配對、認證與撤銷

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：HTTPS、站點 token 範圍、單一安裝身份與世代切換已接通。
- 來源查核入口：`opt/netconfig/netconfig/site_collectors.py`；`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_contract.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：token 配對、撤銷及世代；真實 HTTPS 與安裝身份驗證，R8 不改。。

### SITE-02 — 遠端 TCP／UDP／HTTP／TLS

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：中央不重複檢查，保留原時間並回到同一歷史。
- 來源查核入口：`opt/netconfig/netconfig/site_collectors.py`；`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/monitor_worker.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：遠端服務收集及中央去重；真實多站與原時間重播驗證。。

### SITE-03 — 遠端 ICMP 與 Channel

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：分站 Collector 執行 IPv4/IPv6 ICMP；驗證完整多值結果，沿用 network.ping Sensor/Channel、原始觀測時間、來源世代／安裝身份、既有告警與歷史；離線重播去重且不得把過期結果當成目前 Up。
- 來源查核入口：`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_collectors.py`；`opt/netconfig/netconfig/icmp.py`；`opt/netconfig/netconfig/ping_monitor.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：遠端 ICMP 多值、身份與歷史投影；原生 IPv4/IPv6 與重播驗證。。

### SITE-04 — 遠端 SNMP／Vendor／介面／鄰居

**部分實作**；原清冊 `partial`。

- 原始驗收：隔離子網可收集，憑證限站點與設備範圍。
- 來源查核入口：`opt/netconfig/netconfig/site_snmp.py`；`opt/netconfig/netconfig/site_snmp_controller.py`；`opt/netconfig/netconfig/site04_entity.py`；`opt/netconfig/netconfig/postgres_core.py`。
- 測試與證據：`tests/test_site_snmp_controller.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_remaining_functional_gaps.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_postgres_components.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：多種資料/部分 PG；R3/R4/R5/R7 PARTIAL、R6/R8 OPEN，R8 FROZEN。。

### SITE-05 — 遠端唯讀 SSH 設定及路由

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：固定允許命令，不變成任意遠端 shell。
- 來源查核入口：`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/drivers.py`；`opt/netconfig/netconfig/site_contract.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：中央 SSH driver 非遠端固定唯讀收集；SITE-05 NOT_STARTED。。

### SITE-06 — 有界暫存、重送及去重

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：已有 100 MiB/10,000 結果上限和有序確認。
- 來源查核入口：`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_collectors.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：有界 spool、有序 ACK/去重；驗證離線與儲存故障，長授權另 SITE-07。。

### SITE-07 — 長時間離線收集授權

**部分實作**；原清冊 `partial`。

- 原始驗收：目前 120 秒到期會停，完整探針需可設定、可撤銷離線政策。
- 來源查核入口：`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_collectors.py`；`opt/netconfig/netconfig/site_contract.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：租約到期停止；長時間離線、撤銷及完整模式缺。。

### SITE-08 — 分站本地健康、告警及狀態頁

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：中央失聯仍可看狀態，恢復後不重複通知。
- 來源查核入口：`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_collectors.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：健康通訊不等於分站本地告警/操作頁；未確認專用流程。。

### SITE-09 — 時鐘、容量、延遲與遺失判定

**部分實作**；原清冊 `partial`。

- 原始驗收：區分設備故障、站點失聯、緩存滿、時鐘與拒收。
- 來源查核入口：`opt/netconfig/netconfig/site_collectors.py`；`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_availability.py`；`opt/netconfig/netconfig/site_snmp_quality.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_unknown_quality.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_availability.py`（1 FAIL；既有精確 JUnit）。
- 整合現況及剩餘：時間/來源/容量/拒收部分；完整失聯、時鐘與獨立時間缺。。

### SITE-10 — Collector 轉移與故障接管

**部分實作**；原清冊 `partial`。

- 原始驗收：撤銷舊擁有權後轉派，不重複收集或告警。
- 來源查核入口：`opt/netconfig/netconfig/site_collectors.py`；`opt/netconfig/netconfig/site_roster.py`；`opt/netconfig/netconfig/ha_runtime.py`；`opt/netconfig/netconfig/r8_hold.py`。
- 測試與證據：`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_recovery_identity_integration.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：世代與受控轉移已有；完整接管、故障域和持續權威未閉合。。

### SITE-11 — PostgreSQL 排程接管

**部分實作**；原清冊 `partial`。

- 原始驗收：已有程式與本機測試，多主機、分割及共享儲存故障尚須實測。
- 來源查核入口：`opt/netconfig/netconfig/ha.py`；`opt/netconfig/netconfig/ha_runtime.py`；`opt/netconfig/netconfig/postgres_core.py`；`opt/netconfig/netconfig/monitor_persistence.py`。
- 測試與證據：`tests/test_optional_ha.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_r62_postgres_hardening.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_r63_ha_failure_domain.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：排程接管基礎；新監控/通知 PG guard、跨程序 quota/claim 未完成（3）。。

### SITE-12 — Web、Session 與憑證容錯

**部分實作**；原清冊 `partial`。

- 原始驗收：入口、同步及重登入行為完整列出，不能只靠排程鎖宣稱完整 HA。
- 來源查核入口：`opt/netconfig/netconfig/ha_runtime.py`；`opt/netconfig/netconfig/session.py`；`opt/netconfig/netconfig/vault.py`；`opt/netconfig/netconfig/web_security_runtime.py`。
- 測試與證據：`tests/test_r63_ha_failure_domain.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_optional_ha.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Web/session/Vault 部分容錯；多節點一致性、登入與新路徑缺口。。

### SITE-13 — 資料庫容錯與災難恢復

**部分實作**；原清冊 `partial`。

- 原始驗收：外部 PostgreSQL 容錯需受支援部署、健康檢查、還原及實機演練。
- 來源查核入口：`opt/netconfig/netconfig/postgres_backup.py`；`opt/netconfig/netconfig/lifecycle.py`；`opt/netconfig/netconfig/restore_fence.py`。
- 測試與證據：`tests/test_r62_postgres_hardening.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_r60_lifecycle.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：備份/restore fence；外部 PG HA、新表遷移/復原尚缺。。

### SITE-14 — Agent 相容、升級及退役

**部分實作**；原清冊 `planned`。

- 原始驗收：識別版本、拒絕不相容資料，明確處理未送結果。
- 來源查核入口：`opt/netconfig/netconfig/site_agent.py`；`opt/netconfig/netconfig/site_contract.py`；`opt/netconfig/netconfig/r8_collector_retirement.py`。
- 測試與證據：`tests/test_site04_r8_collector_retirement.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site_collectors.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：身份及受控退役已有；完整 Agent upgrade/未送結果生命周期缺。。

## PAU — 暫停、維護與排程

### PAU-01 — Sensor／Device／Group 暫停恢復

**部分實作**；原清冊 `partial`。

- 原始驗收：可從物件頁操作，狀態與恢復時間一致。
- 來源查核入口：`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/site_stop_checks.py`；`opt/netconfig/netconfig/notification_pauses.py`。
- 測試與證據：`tests/test_parity04_scoped_stop_checks.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_remote_site_stop.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：中央/配對 Site stop、通知 pause；全部範圍 UI/遠端復原未閉合。。

### PAU-02 — 5／60 分鐘及 24 小時快速暫停

**部分實作**；原清冊 `partial`。

- 原始驗收：到期自動恢復，重啟不遺失。
- 來源查核入口：`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/notification_pauses.py`；`opt/netconfig/netconfig/operational_alerts.py`。
- 測試與證據：`tests/test_parity04_stop_checks.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_scoped_stop_checks.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：持久期限/快速暫停基礎；全物件/跨後端重啟語義待補。。

### PAU-03 — 一次性維護視窗

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：已有原因、維護紀錄與取消，抑制告警仍保留事件。
- 來源查核入口：`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/monitor_inheritance.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity03_channel_rollout_scheduled_maintenance.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：一次性 maintenance、取消和稽核；精確版本端到端驗證。。

### PAU-04 — 週期、跨日與時區排程

**部分實作**；原清冊 `planned`。

- 原始驗收：可預覽下次時間，夏令時間不重複套用。
- 來源查核入口：`opt/netconfig/netconfig/monitor_inheritance.py`；`opt/netconfig/netconfig/availability_windows.py`。
- 測試與證據：`tests/test_parity03_channel_rollout_scheduled_maintenance.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_calendar.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：有限週次 IANA/UTC；非長期自動續期、全跨日排程。。

### PAU-05 — 停止檢查與只停通知

**部分實作**；原清冊 `partial`。

- 原始驗收：資料、歷史及通知語義明確，Paused 不能寫成 Up。
- 來源查核入口：`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/site_stop_checks.py`；`opt/netconfig/netconfig/notification_pauses.py`；`opt/netconfig/netconfig/monitor_schedule.py`。
- 測試與證據：`tests/test_parity04_stop_checks.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_notification_adapter_scope.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Stop-check/Notification-only 部分；SNMP 粒度、遠端與 PG 待補。。

### PAU-06 — 維護結束後恢復等待

**部分實作**；原清冊 `planned`。

- 原始驗收：服務啟動期間不立刻洗出整批故障。
- 來源查核入口：`opt/netconfig/netconfig/availability_reports.py`；`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/site_stop_checks.py`。
- 測試與證據：`tests/test_parity04_recovery_wait_evidence.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_adapter_recovery_gates.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：中央 recovery wait；遠端、獨立時間、全 Adapter hold 缺。。

### PAU-07 — 原因、操作者、期限及稽核

**部分實作**；原清冊 `partial`。

- 原始驗收：能查目前政策及設定者，不只顯示 Paused。
- 來源查核入口：`opt/netconfig/netconfig/stop_checks.py`；`opt/netconfig/netconfig/notification_pauses.py`；`opt/netconfig/netconfig/site_policy_history.py`。
- 測試與證據：`tests/test_parity04_scoped_stop_checks.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_site_policy_history.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：原因、操作者、期限；跨站歷史/全部政策來源及 UI 待統一。。

## NOC — 自訂 Dashboard、地圖與 NOC

### NOC-01 — 站點與群組健康總覽

**部分實作**；原清冊 `partial`。

- 原始驗收：下鑽故障設備及監控，過期結果不能顯示目前 Up。
- 來源查核入口：`opt/netconfig/netconfig/web_ui.py`；`opt/netconfig/netconfig/analytics/health.py`；`opt/netconfig/netconfig/availability_daily.py`。
- 測試與證據：`tests/test_health_dashboard.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_daily_availability_recovery.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：健康總覽、group drilldown；完整 Site、stale freshness 待補。。

### NOC-02 — Widget 選擇、排序與保存

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：使用者能存不同站點和值班看板。
- 來源查核入口：`opt/netconfig/netconfig/web_mc9.py`；`opt/netconfig/netconfig/web_ui.py`；`opt/netconfig/netconfig/workspaces.py`。
- 測試與證據：`tests/test_health_dashboard.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_mc9_operations_correlation_console.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：固定頁面非可保存自訂 Widget；未確認專用布局模型。。

### NOC-03 — 小型心跳圖與多 Channel

**部分實作**；原清冊 `partial`。

- 原始驗收：同頁看 CPU、Memory、VPN、磁碟，滑鼠和鍵盤可查值。
- 來源查核入口：`opt/netconfig/netconfig/web_channels.py`；`opt/netconfig/netconfig/web_history.py`；`opt/netconfig/netconfig/web_ui.py`。
- 測試與證據：`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）；`tests/test_snmp_channels.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：多 Channel 圖與鍵盤已有；完整 NOC 同頁資源聚合待做。。

### NOC-04 — 延遲、丟包與流量 Top

**部分實作**；原清冊 `partial`。

- 原始驗收：範圍、單位與新鮮度一致。
- 來源查核入口：`opt/netconfig/netconfig/web_traffic.py`；`opt/netconfig/netconfig/analytics/health.py`；`opt/netconfig/netconfig/web_ui.py`。
- 測試與證據：`tests/test_health_dashboard.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：流量/健康排名；共通範圍、單位及時間未閉合。。

### NOC-05 — 告警、待辦、SLA、維護 Widget

**部分實作**；原清冊 `partial`。

- 原始驗收：必要審批待辦不因隱藏區域消失，遵守權限。
- 來源查核入口：`opt/netconfig/netconfig/web_mc9.py`；`opt/netconfig/netconfig/web_operator_workflow.py`；`opt/netconfig/netconfig/availability_daily.py`。
- 測試與證據：`tests/test_mc9_operations_correlation_console.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_operator_usability.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：告警待辦與 SLA 頁；Widget 整合權限與必要待辦待做。。

### NOC-06 — 全螢幕自動刷新

**部分實作**；原清冊 `partial`。

- 原始驗收：不重置篩選與滾動，也不延長閒置登入。
- 來源查核入口：`opt/netconfig/netconfig/web_ui.py`；`opt/netconfig/netconfig/web_ux.py`；`opt/netconfig/netconfig/session.py`。
- 測試與證據：`tests/test_web_ux.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_operator_usability.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：刷新/閒置保護部分；全螢幕篩選與滾動保存待確認。。

### NOC-07 — 拓撲、站點及服務地圖

**部分實作**；原清冊 `partial`。

- 原始驗收：讀保存證據，GET 不偷偷啟動掃描。
- 來源查核入口：`opt/netconfig/netconfig/topology.py`；`opt/netconfig/netconfig/web_ui.py`；`opt/netconfig/netconfig/historical_topology.py`。
- 測試與證據：`tests/test_topology.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_historical_topology.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：保存拓撲與歷史；完整 Site/服務地圖及 passive GET 一致性待補。。

### NOC-08 — 多時間序列對照

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：可比較不同設備同時間資料，缺口不畫成 0。
- 來源查核入口：`opt/netconfig/netconfig/web_channels.py`；`opt/netconfig/netconfig/web_history.py`。
- 測試與證據：`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：分組圖非跨設備任意多序列對齊；專用選擇/缺口模型未確認。。

### NOC-09 — 分享範圍與撤銷

**部分實作**；原清冊 `partial`。

- 原始驗收：不能用可重用管理員 token 建公開看板。
- 來源查核入口：`opt/netconfig/netconfig/apitokens.py`；`opt/netconfig/netconfig/web_api.py`；`opt/netconfig/netconfig/session.py`。
- 測試與證據：`tests/test_api_tokens.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_security.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：scoped API token 基礎；看板專用分享/撤銷未完成。。

## NTF — 通知、升級與送達政策

### NTF-01 — Down、Recovery 與確認

**部分實作**；原清冊 `partial`。

- 原始驗收：同故障持續存在不能每輪建立新告警。
- 來源查核入口：`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/notification_receipts.py`；`opt/netconfig/netconfig/notification_email_actions.py`。
- 測試與證據：`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_https_email.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：開啟/恢復/確認與去重；遠端、低空間歷史依賴、全部路由權威未閉合。。

### NTF-02 — 延遲 Down 與持續門檻

**部分實作**；原清冊 `planned`。

- 原始驗收：持續達時限才通知，恢復條件另設。
- 來源查核入口：`opt/netconfig/netconfig/notification_policy.py`；`opt/netconfig/netconfig/availability_reports.py`。
- 測試與證據：`tests/test_parity05_down_delay_scope_holiday.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：linked Down/Recovery 延遲；遠端、獨立時間、略過歷史及全來源尚缺。。

### NTF-03 — 重複提醒與未確認升級

**部分實作**；原清冊 `planned`。

- 原始驗收：重複間隔、升級及停止條件可設定。
- 來源查核入口：`opt/netconfig/netconfig/notification_policy.py`；`opt/netconfig/netconfig/notification_https.py`；`opt/netconfig/netconfig/notification_escalation_web.py`。
- 測試與證據：`tests/test_parity05_rotation.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_route_plan.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：三層 SMTP/HTTPS、distinct route；圖形 route plan 與全 scope 待補。。

### NTF-04 — 分層通知繼承

**部分實作**；原清冊 `planned`。

- 原始驗收：能查每群組、設備、Sensor 的有效收件政策。
- 來源查核入口：`opt/netconfig/netconfig/notification_policy.py`；`opt/netconfig/netconfig/monitor_inheritance.py`。
- 測試與證據：`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_route_plan.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：中央祖先/設備/Sensor 逐欄繼承；Site、完整有效設定 UI 待補。。

### NTF-05 — 值班、時段及假日路由

**部分實作**；原清冊 `planned`。

- 原始驗收：按時區選人，沒有匹配值班時有可見處置。
- 來源查核入口：`opt/netconfig/netconfig/notification_policy.py`；`opt/netconfig/netconfig/notification_rotation_web.py`；`opt/netconfig/netconfig/notification_schedule_web.py`。
- 測試與證據：`tests/test_parity05_schedule_bound_actions.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_rotation.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：名冊標籤、週/假日及日期交換；獨立人員、同意 swap、scoped UI 未完成。。

### NTF-06 — 去重、摘要、維護抑制

**部分實作**；原清冊 `partial`。

- 原始驗收：不洗信，原始事件仍可追查。
- 來源查核入口：`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/notification_receipts.py`；`opt/netconfig/netconfig/notification_pauses.py`。
- 測試與證據：`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity02_poll_flap_policy.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：去重/hold/有限摘要；全路由噪音收斂與 HA 缺。。

### NTF-07 — SMTP／Microsoft 365 Email

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：已有 SMTP/OAuth 與憑證參照、有限重試及紀錄。
- 來源查核入口：`opt/netconfig/netconfig/mailer.py`；`opt/netconfig/netconfig/oauth.py`；`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/notification_receipts.py`。
- 測試與證據：`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_https_email.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：SMTP/OAuth、Vault、有限 retry 與紀錄；實際服務驗證，HA 另列 NTF-09/SITE。。

### NTF-08 — Webhook／Teams／Slack

**部分實作**；原清冊 `planned`。

- 原始驗收：vault 憑證、連線與重試有界，Off 停止送出。
- 來源查核入口：`opt/netconfig/netconfig/notification_https.py`；`opt/netconfig/netconfig/notification_policy.py`；`opt/netconfig/netconfig/notification_receipts.py`。
- 測試與證據：`tests/test_parity05_route_plan.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_independent_https.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_https_email.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：多目的地、scope、atomic companion；scoped companion、圖形 editor、HA 待補。。

### NTF-09 — 預覽、測試與送達歷程

**部分實作**；原清冊 `partial`。

- 原始驗收：區分排隊、送出、拒收及重試耗盡。
- 來源查核入口：`opt/netconfig/netconfig/notification_reconciliation.py`；`opt/netconfig/netconfig/notification_receipts.py`；`opt/netconfig/netconfig/notification_https.py`。
- 測試與證據：`tests/test_parity05_route_plan.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_schedule_bound_actions.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：UNKNOWN observation、route intent/receipt；獨立外部 reconciliation、legacy gap 缺。。

### NTF-10 — 精簡通知與 Web 處理連結

**部分實作**；原清冊 `partial`。

- 原始驗收：原因、值、時間及連結優先，不強制寄 2/30 天大圖。
- 來源查核入口：`opt/netconfig/netconfig/operational_alerts.py`；`opt/netconfig/netconfig/mailer.py`；`opt/netconfig/netconfig/notification_email_actions.py`。
- 測試與證據：`tests/test_parity05_https_email.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：精簡值與 action link；各告警類型內容、圖表選項、原因一致性待補。。

### NTF-11 — 短效可撤銷 Email 操作

**部分實作**；原清冊 `planned`。

- 原始驗收：確認或暫停連結要有角色、期限、重放保護和稽核。
- 來源查核入口：`opt/netconfig/netconfig/notification_email_actions.py`；`opt/netconfig/netconfig/notification_receipts.py`。
- 測試與證據：`tests/test_parity05_schedule_bound_actions.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_https_email.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：短效/撤銷/登入/CSRF/單收件 strict mapping；多收件個人化、其他動作缺。。

## ADP — 監控類型完整擴充目錄

### ADP-01 — ICMP Ping 多值檢查

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：IPv4/IPv6，封包數、超時、平均/最小/最大/丟包；權限錯誤不能當 Down。
- 來源查核入口：`opt/netconfig/netconfig/icmp.py`；`opt/netconfig/netconfig/ping_monitor.py`；`opt/netconfig/netconfig/sensor_channels.py`。
- 測試與證據：`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：多值 Ping/執行錯誤 Unknown；native 權限、IPv6 及完整配置驗證。。

### ADP-02 — Ping jitter 與多站觀測

**部分實作**；原清冊 `partial`。

- 原始驗收：抖動定義、樣本數及觀測來源可查。
- 來源查核入口：`opt/netconfig/netconfig/icmp.py`；`opt/netconfig/netconfig/ping_observers.py`；`opt/netconfig/netconfig/site_agent.py`。
- 測試與證據：`tests/test_parity02_ping_observers.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）。
- 整合現況及剩餘：jitter、獨立 observer 非 canonical history；多站同時權威與完整整合缺。。

### ADP-03 — DNS 與期望答案

**部分實作**；原清冊 `planned`。

- 原始驗收：選 DNS server、類型、期望答案及延遲。
- 來源查核入口：`opt/netconfig/netconfig/dns_adapter.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_parity04_dns_system_resolver.py`（10 PASS；既有精確 JUnit）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：中央 OS resolver A/AAAA expected；指定 DNS server、記錄類型、遠端/PG 缺。。

### ADP-04 — NTP／SNTP offset

**部分實作**；原清冊 `planned`。

- 原始驗收：顯示偏差、延遲和同步品質，不只測 UDP/123。
- 來源查核入口：`opt/netconfig/netconfig/ntp_adapter.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_parity04_ntp_adapter.py`（17 PASS；既有精確 JUnit）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：固定中央 SNTP offset/delay/stratum；可信獨立時鐘、遠端/PG 缺。。

### ADP-05 — TCP 連線與延遲

**已完成實作**；原清冊 `source_present`。

- 原始驗收：既有 open/closed、保存、告警及顯示。
- 來源查核入口：`opt/netconfig/netconfig/portmon.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/monitor_persistence.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）；`tests/test_parity01_monitor_persistence.py`（43 PASS；既有精確 JUnit）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：TCP open/closed、latency、保存與告警；精確版本隔離 subprocess open-port、低空間生命周期相關 PASS；native 另計。。

### ADP-06 — UDP 協定層測試

**部分實作**；原清冊 `partial`。

- 原始驗收：無回覆只能未知，要有 DNS/NTP 等協定回應才能確認。
- 來源查核入口：`opt/netconfig/netconfig/portmon.py`；`opt/netconfig/netconfig/dns_adapter.py`；`opt/netconfig/netconfig/ntp_adapter.py`。
- 測試與證據：`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）；`tests/test_parity04_dns_system_resolver.py`（10 PASS；既有精確 JUnit）；`tests/test_parity04_ntp_adapter.py`（17 PASS；既有精確 JUnit）。
- 整合現況及剩餘：UDP Unknown 與特定協定；完整 UDP profiles 未完成。。

### ADP-07 — HTTP／HTTPS 狀態及延遲

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：URL、期望狀態、診斷及 TLS 資料可保存。
- 來源查核入口：`opt/netconfig/netconfig/appmon.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_service_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）。
- 整合現況及剩餘：HTTP/TLS 狀態、延遲、期望值與保存已有；真實端點及精確版本驗證。。

### ADP-08 — HTTP 內容、JSON 與登入流程

**部分實作**；原清冊 `partial`。

- 原始驗收：有界擷取指定數值，認證不進日誌。
- 來源查核入口：`opt/netconfig/netconfig/appmon.py`；`opt/netconfig/netconfig/structured_protocols.py`。
- 測試與證據：`tests/test_service_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_protocols_storage.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：HTTP/structured protocol 基礎；有界內容/JSON、登入流程未閉合。。

### ADP-09 — TLS chain／主機名／期限／OCSP

**部分實作**；原清冊 `partial`。

- 原始驗收：已有部分驗證，鏈缺漏、信任與撤銷狀態需分開。
- 來源查核入口：`opt/netconfig/netconfig/appmon.py`；`opt/netconfig/netconfig/trusted_https.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_service_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_protocols_storage.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：TLS 驗證與期限；chain/trust/revocation/OCSP 分類缺。。

### ADP-10 — SQL Server 只讀查詢與同步判定

**部分實作**；原清冊 `planned`。

- 原始驗收：低權限、限時限列，is_abnormal 等欄位轉 Channel，不自動猜同步語義。
- 來源查核入口：`opt/netconfig/netconfig/sql_health_adapter.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_parity04_sql_health_adapter.py`（23 PASS；既有精確 JUnit）；`tests/test_parity04_sql_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：固定 MSSQL health/sync；全面配置、原生、遠端/PG 保存缺。。

### ADP-11 — PostgreSQL／MySQL／Oracle 查詢

**部分實作**；原清冊 `planned`。

- 原始驗收：各驅動有只讀限制和驗證，不開放任意管理 SQL。
- 來源查核入口：`opt/netconfig/netconfig/sql_health_adapter.py`；`opt/netconfig/netconfig/monitor_worker.py`。
- 測試與證據：`tests/test_parity04_sql_health_adapter.py`（23 PASS；既有精確 JUnit）；`tests/test_parity04_sql_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：固定 PostgreSQL/MySQL/Oracle profiles；driver 原生、正式表單、遠端/PG 保存缺。。

### ADP-12 — Linux CPU／Memory／Filesystem／I/O

**部分實作**；原清冊 `partial`。

- 原始驗收：SNMP/Vendor 基礎已有，核心、掛載點及缺值須正確分組。
- 來源查核入口：`opt/netconfig/netconfig/vendor_measurements.py`；`opt/netconfig/netconfig/snmp_channels.py`；`opt/netconfig/netconfig/vendor_profiles.py`。
- 測試與證據：`tests/test_snmp_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：SNMP 資源基礎；核心、掛載點、IO、缺值和完整 Linux profile 缺。。

### ADP-13 — Linux systemd／process／load

**部分實作**；原清冊 `partial`。

- 原始驗收：要有獨立服務與程序 Sensor，不用備份設定代替監控。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/vendor_measurements.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_service_channels.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Linux SNMP/服務基礎；未確認獨立 systemd/process/load 收集。。

### ADP-14 — Windows service／process／disk／performance

**部分實作**；原清冊 `partial`。

- 原始驗收：現有系統基礎不等於完整 WMI/WinRM/PerfCounter Adapter。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/snmp_channels.py`；`opt/netconfig/netconfig/hyperv_adapter.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity04_hyperv_snapshot.py`（29 PASS；既有精確 JUnit）。
- 整合現況及剩餘：Windows 資源基礎；完整 service/process/disk WMI/WinRM/PerfCounter 缺。。

### ADP-15 — VMware vCenter／ESXi／VM／Datastore

**部分實作**；原清冊 `planned`。

- 原始驗收：低權限 API，資源、主機/VM 關係可分組。
- 來源查核入口：`opt/netconfig/netconfig/vcenter_adapter.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_parity04_vcenter_adapter.py`（23 PASS；既有精確 JUnit）。
- 整合現況及剩餘：固定 read-only resource；完整 ESXi/VM/datastore inventory/分組、PG 缺。。

### ADP-16 — Hyper-V／Cluster／VM

**部分實作**；原清冊 `planned`。

- 原始驗收：固定只讀查詢與權限、超時，不假裝 VMware Adapter 兼容。
- 來源查核入口：`opt/netconfig/netconfig/hyperv_adapter.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/service_channels.py`。
- 測試與證據：`tests/test_parity04_hyperv_snapshot.py`（29 PASS；既有精確 JUnit）。
- 整合現況及剩餘：本地唯讀 snapshot handoff；非完整 Hyper-V/Cluster 直接 API、遠端/PG 缺。。

### ADP-17 — DHCP／LDAP／RADIUS

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：測協定與驗證語義，不只看 port open。
- 來源查核入口：`opt/netconfig/netconfig/portmon.py`；`opt/netconfig/netconfig/structured_protocols.py`。
- 測試與證據：`tests/test_protocols_storage.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：port 服務名不等於 DHCP/LDAP/RADIUS 協定監控；未確認專用 Sensor。。

### ADP-18 — SMTP／IMAP／POP／郵件往返

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：服務檢查和可選測試寄信分開，只有明確啟用才送測試信。
- 來源查核入口：`opt/netconfig/netconfig/mailer.py`；`opt/netconfig/netconfig/portmon.py`；`opt/netconfig/netconfig/oauth.py`。
- 測試與證據：`tests/test_parity05_https_email.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：SMTP 寄送非 SMTP/IMAP/POP/往返監控；未確認專用 monitor workflow。。

### ADP-19 — UPS／Storage／RAID／PSU／Fan／Temp

**部分實作**；原清冊 `partial`。

- 原始驗收：Vendor MIB 基礎已有，硬體狀態、單位與限值仍須對應。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/vendor_measurements.py`；`opt/netconfig/netconfig/site_prefix_hardware.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_prefix_hardware.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：硬體/MIB 與有限 Site 歷史；UPS/Storage/RAID/PSU/Fan/Temp 完整映射缺。。

### ADP-20 — FortiGate VPN／HA／Session／資源

**部分實作**；原清冊 `partial`。

- 原始驗收：轉為分組 Sensor 和心跳圖，不只堆原始 OID 列。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/snmp_channels.py`；`opt/netconfig/netconfig/vendor_measurements.py`。
- 測試與證據：`tests/test_snmp_channels.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：FortiGate 資源/VPN 基礎；HA/session/分組圖表全覆蓋缺。。

### ADP-21 — AWS／Azure／Microsoft 365

**部分實作**；原清冊 `planned`。

- 原始驗收：最小權限 API、請求預算、受控範本及 vault 憑證。
- 來源查核入口：`opt/netconfig/netconfig/cloud_read_adapter.py`；`opt/netconfig/netconfig/azure_health_adapter.py`；`opt/netconfig/netconfig/monitor_schedule.py`；`opt/netconfig/netconfig/vault.py`；`opt/netconfig/netconfig/monitor_diagnostics.py`。
- 測試與證據：`tests/test_adp21_cloud_read.py`（37 PASS；既有精確 JUnit）；`tests/test_adp21_shared_budget.py`（10 PASS；既有精確 JUnit）；`tests/test_adp21_aws_cpu.py`（9 PASS；既有精確 JUnit）；`tests/test_adp21_disk_metrics.py`（10 PASS；既有精確 JUnit）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：AWS健康/CPU、Azure健康/CPU/磁碟、M365/Exchange、Vault/配額已有；自動續期、legacy 遷移、更多服務、持久公平/Retry-After、PG/HA 缺（2/3/5/6）。。

### ADP-22 — Container／Kubernetes

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：節點、容器、工作負載及資源，限制高基數標籤。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/monitor_worker.py`。
- 測試與證據：`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）。
- 整合現況及剩餘：未確認 Container/Kubernetes 專用採集、資源與高基數治理；一般 Sensor 不計。。

### ADP-23 — 自訂 SNMP／REST／JSON Sensor

**部分實作**；原清冊 `partial`。

- 原始驗收：統一 Channel 對應、縮放、門檻和預覽。
- 來源查核入口：`opt/netconfig/netconfig/snmp.py`；`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/structured_protocols.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_protocols_storage.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：部分自訂 MIB/profile；完整 REST/JSON 型別/縮放/預覽與設定模型缺。。

### ADP-24 — 受控自訂程式 Sensor

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：只允許管理員登記程式，限輸出、時間、資源與權限。
- 來源查核入口：`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/automation.py`。
- 測試與證據：`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）；`tests/test_automation_expansion.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：固定 worker/自動化非管理員登記受控程式 Sensor；未確認專用限額契約。。

## NET — 網路拓撲、路徑與品質

### NET-01 — LLDP／CDP 實體鄰居

**部分實作**；原清冊 `partial`。

- 原始驗收：學到 MAC 不足以證明實體直連。
- 來源查核入口：`opt/netconfig/netconfig/topology.py`；`opt/netconfig/netconfig/site04_adjacency.py`；`opt/netconfig/netconfig/site04_neighbor_negative.py`。
- 測試與證據：`tests/test_topology.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_adjacency.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：LLDP/CDP 證據關聯；廠牌與跨站證據未閉合。。

### NET-02 — L2／L3／Combined 分層

**部分實作**；原清冊 `partial`。

- 原始驗收：實體、路由和推論分開模型與圖例。
- 來源查核入口：`opt/netconfig/netconfig/topology.py`；`opt/netconfig/netconfig/l3topology.py`；`opt/netconfig/netconfig/web_ui.py`。
- 測試與證據：`tests/test_fortigate_combined_topology.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_mc6_l3_topology_followup.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：L2/L3/combined 與推論；完整分層 UI/跨站一致性缺。。

### NET-03 — Static／VRF／next-hop

**部分實作**；原清冊 `partial`。

- 原始驗收：同網段 next-hop 不消失，不同 VRF 不混用。
- 來源查核入口：`opt/netconfig/netconfig/l3topology.py`；`opt/netconfig/netconfig/site04_route_projection.py`；`opt/netconfig/netconfig/site_vrf_leak.py`。
- 測試與證據：`tests/test_network_intelligence_ni7.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_multivrf_path.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_vrf_leak.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：static/VRF/next-hop 部分；全廠牌、多 VRF、歷史路由權威缺。。

### NET-04 — 過期路由可見及更新

**部分實作**；原清冊 `partial`。

- 原始驗收：最後已知路徑標過期並可更新，一小時後不能無聲消失。
- 來源查核入口：`opt/netconfig/netconfig/l3topology.py`；`opt/netconfig/netconfig/monitor_persistence.py`；`opt/netconfig/netconfig/site04_route_withdrawal.py`。
- 測試與證據：`tests/test_parity02_link_policy_budget.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_route_history.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：freshness、withdrawal/history；全部來源過期可見與更新未閉合。。

### NET-05 — ARP／FDB／Trunk 端點關聯

**部分實作**；原清冊 `partial`。

- 原始驗收：保留原始證據，可過濾與例外，不把未知 Access 當必然端點。
- 來源查核入口：`opt/netconfig/netconfig/network_intelligence.py`；`opt/netconfig/netconfig/endpoint_ports.py`；`opt/netconfig/netconfig/topology.py`。
- 測試與證據：`tests/test_endpoint_trunk_filters.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_network_intelligence.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：ARP/FDB/trunk/likely evidence；完整端點身份與跨站待補。。

### NET-06 — IP→MAC→switch/port 查找匯出

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：已有線索與匯出；不充分證據標 likely/歧義。
- 來源查核入口：`opt/netconfig/netconfig/network_intelligence.py`；`opt/netconfig/netconfig/endpoint_ports.py`；`opt/netconfig/netconfig/web_endpoint_ports.py`。
- 測試與證據：`tests/test_endpoint_export.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_endpoint_trunk_filters.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：IP/MAC/port 查找帶歧義匯出已有；完整精確版本驗證。。

### NET-07 — 主動逐跳探測與歷史

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：區分保存路由模擬與實測路徑，探測有範圍和負載限制。
- 來源查核入口：`opt/netconfig/netconfig/l3topology.py`；`opt/netconfig/netconfig/protocoltrace.py`；`opt/netconfig/netconfig/analytics/l3.py`。
- 測試與證據：`tests/test_network_intelligence_ni7.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_protocol_trace.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：保存路由推導非主動逐跳實測；未確認受控測量及歷史。。

### NET-08 — WAN loss／latency／jitter／QoS

**部分實作**；原清冊 `planned`。

- 原始驗收：量測或 IPSLA 指標有來源，未知不能猜。
- 來源查核入口：`opt/netconfig/netconfig/icmp.py`；`opt/netconfig/netconfig/ping_observers.py`；`opt/netconfig/netconfig/vendor_measurements.py`。
- 測試與證據：`tests/test_sensor_channels_ping.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity02_ping_observers.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：Ping loss/latency/jitter 可重用；WAN IPSLA/QoS 專屬來源/整合缺。。

### NET-09 — Wireless AP／client／radio

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：控制器、AP 及漫遊訊號有正確來源。
- 來源查核入口：`opt/netconfig/netconfig/vendor_profiles.py`；`opt/netconfig/netconfig/network_intelligence.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：未確認 AP/client/radio、漫遊訊號專用收集；一般 SNMP 不計。。

### NET-10 — BGP／OSPF／路由鄰居

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：監控 session 和路由變化，不用靜態表代替協定健康。
- 來源查核入口：`opt/netconfig/netconfig/l3topology.py`；`opt/netconfig/netconfig/site04_route_projection.py`；`opt/netconfig/netconfig/site_vendor_fib.py`。
- 測試與證據：`tests/test_site04_route_history.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_network_intelligence_ni7.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：路由資料非 BGP/OSPF session 健康；未確認專用 session/變化監控。。

### NET-11 — 版面、圖例、標籤及 diagram 匯出

**部分實作**；原清冊 `partial`。

- 原始驗收：保存位置與網路證據分開，匯出能實際用作網路圖。
- 來源查核入口：`opt/netconfig/netconfig/web_ui.py`；`opt/netconfig/netconfig/topology_snapshot.py`；`opt/netconfig/netconfig/historical_topology.py`。
- 測試與證據：`tests/test_topology.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_historical_topology.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：圖例、版面、快照；完整可保存位置與 diagram 匯出待核實/補齊。。

## FLW — 流量分析與接收品質

### FLW-01 — NetFlow v5／v9

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：既有 parser/collector，v9 options/缺模板限制需宣告。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/netflow_history.py`；`opt/netconfig/netconfig/web_traffic.py`。
- 測試與證據：`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_device_diagnostics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：v5/v9 parser、template 限制；原生 exporter 與格式驗證。。

### FLW-02 — IPFIX／sFlow／其他方言

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：各協定有封包驗證，不因 UDP listener 存在就算支援。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`。
- 測試與證據：`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：NetflowParser 明確忽略 IPFIX(v10)/其他版本；sFlow 專用解析未確認。。

### FLW-03 — exporter 身份與別名

**部分實作**；原清冊 `partial`。

- 原始驗收：來源 IP、Host/IP 和 observation domain 可查與設定。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/netflow_history.py`；`opt/netconfig/netconfig/inventory.py`。
- 測試與證據：`tests/test_netflow_device_diagnostics.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：exporter IP/domain template key；完整 alias/domain 管理缺。。

### FLW-04 — 來源／目的／服務／Connection 排名

**部分實作**；原清冊 `source_present`。

- 原始驗收：已有時段、篩選、圖與匯出。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/web_traffic.py`；`opt/netconfig/netconfig/netflow_history.py`。
- 測試與證據：`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_history.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：排名/篩選/匯出；長期間完整聚合與截斷語義待補。。

### FLW-05 — DB 聚合、索引與查詢上限

**部分實作**；原清冊 `partial`。

- 原始驗收：只讀最新 200,000 筆不能冒充完整長時間結果。
- 來源查核入口：`opt/netconfig/netconfig/netflow_history.py`；`opt/netconfig/netconfig/web_traffic.py`。
- 測試與證據：`tests/test_netflow_history.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：PG history/有限查詢；長時 DB 聚合、索引和完整性提示缺。。

### FLW-06 — 採樣比例與 exporter 時間

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：吞吐率與總量要有正確採樣和時間語義。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/netflow_history.py`。
- 測試與證據：`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：基本 bytes/packets/接收時間；未確認 sampling ratio/exporter time 正確語義。。

### FLW-07 — sequence gap／UDP drop／模板期限

**部分實作**；原清冊 `partial`。

- 原始驗收：區分沒收到、解不了、排隊滿及 DB 寫失敗。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/netflow_history.py`。
- 測試與證據：`tests/test_netflow_device_diagnostics.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_history.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：receiver/queue/template 診斷；sequence gap/UDP drop/template expiry 全分類缺。。

### FLW-08 — 背壓與有界磁碟暫存

**部分實作**；原清冊 `partial`。

- 原始驗收：不靠無上限 RAM 或資料庫掩飾寫入速度不足。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/netflow_history.py`。
- 測試與證據：`tests/test_netflow_history.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_device_diagnostics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：有界 queue/背景保存；有界 disk spool/recovery、backpressure 待補。。

### FLW-09 — 方向、AS、QoS 與應用識別

**部分實作**；原清冊 `partial`。

- 原始驗收：port 猜服務不能冒充 DPI/NBAR，資料來源要宣告。
- 來源查核入口：`opt/netconfig/netconfig/netflow.py`；`opt/netconfig/netconfig/web_traffic.py`。
- 測試與證據：`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：方向與 port/service 推估；AS/QoS/DPI/NBAR/來源語義不足。。

### FLW-10 — 7 天明細／30 天每日總量

**部分實作**；原清冊 `source_present`。

- 原始驗收：保留目前政策，缺口和彙總範圍可查。
- 來源查核入口：`opt/netconfig/netconfig/netflow_history.py`；`opt/netconfig/netconfig/history_policy.py`；`opt/netconfig/netconfig/web_traffic.py`。
- 測試與證據：`tests/test_netflow_history.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_layered_retention.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：7/30 基礎；完整缺口、長期間、容量證據待補。。

### FLW-11 — 流量、健康、SLA 與拓撲聯動

**部分實作**；原清冊 `partial`。

- 原始驗收：由繁忙介面下鑽來源目的，對照同時間健康。
- 來源查核入口：`opt/netconfig/netconfig/web_traffic.py`；`opt/netconfig/netconfig/network_intelligence.py`；`opt/netconfig/netconfig/analytics/capacity.py`。
- 測試與證據：`tests/test_capacity_analyzer.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_netflow_traffic_analytics.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：流量/容量/拓撲局部下鑽；介面至來源目的與同步 SLA 證據缺。。

## CFG — 設定、合規與變更管理

### CFG-01 — 備份、版本、Diff 及保留

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：已有收集和 baseline，命令失敗不能存成正常設定。
- 來源查核入口：`opt/netconfig/netconfig/store.py`；`opt/netconfig/netconfig/manager.py`；`opt/netconfig/netconfig/drivers.py`。
- 測試與證據：`tests/test_configmodel.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_retention_rpm_packaging.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：設定版本、Diff、收集、保留；設備失敗及 native backup/restore 驗證。。

### CFG-02 — Config Archive 全文搜尋

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：按內容、設備和日期找，結果受權限及脫敏限制。
- 來源查核入口：`opt/netconfig/netconfig/store.py`；`opt/netconfig/netconfig/web_evidence.py`。
- 測試與證據：`tests/test_configmodel.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：版本/Diff 非跨 archive 全文搜尋；未確認權限過濾全文檢索。。

### CFG-03 — 合規卡片、規則及修復說明

**部分實作**；原清冊 `partial`。

- 原始驗收：三種設備用適當證據，沒資料不能 Pass。
- 來源查核入口：`opt/netconfig/netconfig/compliance.py`；`opt/netconfig/netconfig/configmodel.py`；`opt/netconfig/netconfig/web_ui.py`。
- 測試與證據：`tests/test_configmodel.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_operator_usability.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：規則/評估/卡片；三類設備完整證據與修復說明缺。。

### CFG-04 — 標準設定、範本與 Drift

**部分實作**；原清冊 `partial`。

- 原始驗收：例外、基準來源、差異和影響可查。
- 來源查核入口：`opt/netconfig/netconfig/desired_state.py`；`opt/netconfig/netconfig/device_templates.py`；`opt/netconfig/netconfig/configmodel.py`。
- 測試與證據：`tests/test_ph5_intent_foundation.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_configmodel.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：desired state/範本/drift；完整例外、跨類型與影響權威缺。。

### CFG-05 — 審批、RBAC、分批套用及驗證

**部分實作**；原清冊 `partial`。

- 原始驗收：沿用既有核准，不因分站繞過權限。
- 來源查核入口：`opt/netconfig/netconfig/workflow.py`；`opt/netconfig/netconfig/structured_changes.py`；`opt/netconfig/netconfig/campaigns.py`；`opt/netconfig/netconfig/ph6_execution.py`。
- 測試與證據：`tests/test_ph6_execution_foundation.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_campaign_retry_api.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：審批/批次/驗證；全裝置/分站權限、工作流缺。。

### CFG-06 — Rollback 與不確定結果恢復

**部分實作**；原清冊 `partial`。

- 原始驗收：安全重試與待人工恢復分開。
- 來源查核入口：`opt/netconfig/netconfig/ph4_recovery.py`；`opt/netconfig/netconfig/ph6_execution.py`；`opt/netconfig/netconfig/structured_changes.py`。
- 測試與證據：`tests/test_ph4_completion_final.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_ph6_execution_foundation.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：受控復原/待人工狀態；外部不確定與全廠牌 rollback 待補。。

### CFG-07 — 韌體／EOS／CVE 對照

**未確認專用實作**；原清冊 `review_required`。

- 原始驗收：先核對來源與型號對應，資料過期及適用性可查。
- 來源查核入口：`opt/netconfig/netconfig/vendor_models.py`；`opt/netconfig/netconfig/inventory.py`；`opt/netconfig/netconfig/configmodel.py`。
- 測試與證據：`tests/test_snmp_vendor_profiles.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_configmodel.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：型號/版本非韌體/EOS/CVE 對照；未確認可信 feed、適用性/時效流程。。

### CFG-08 — 受控韌體更新工作流程

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：映像校驗、備份、審批、維護、重啟及復原整體驗收。
- 來源查核入口：`opt/netconfig/netconfig/workflow.py`；`opt/netconfig/netconfig/campaigns.py`；`opt/netconfig/netconfig/lifecycle.py`。
- 測試與證據：`tests/test_campaign_retry_api.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_r60_lifecycle.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：config/appliance 更新非設備韌體完整流程；未確認專用工作流。。

## INV — 資產、IPAM 與端點

### INV-01 — 設備分類、群組、標籤及匯入

**僅剩驗證（暫定）**；原清冊 `source_present`。

- 原始驗收：既有清單及驗證，三類設備行為一致。
- 來源查核入口：`opt/netconfig/netconfig/inventory.py`；`opt/netconfig/netconfig/web_ux.py`；`opt/netconfig/netconfig/device_templates.py`。
- 測試與證據：`tests/test_optional_templates.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_web_ux.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：清單/分類/匯入已有；三類設備一致性與真實資料驗證。。

### INV-02 — 序號、型號、OS、模組

**部分實作**；原清冊 `partial`。

- 原始驗收：欄位有來源和時間，缺資料不猜型號。
- 來源查核入口：`opt/netconfig/netconfig/inventory.py`；`opt/netconfig/netconfig/vendor_models.py`；`opt/netconfig/netconfig/site04_entity.py`。
- 測試與證據：`tests/test_site04_entity.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_site04_vendor_identity_projection.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：型號/序號/OS/entity；全設備來源、時間及模組覆蓋缺。。

### INV-03 — 端點首次／末次及移動

**部分實作**；原清冊 `partial`。

- 原始驗收：有界保留，學習路徑和真正移動分開。
- 來源查核入口：`opt/netconfig/netconfig/network_intelligence.py`；`opt/netconfig/netconfig/endpoint_ports.py`；`opt/netconfig/netconfig/historical_topology.py`。
- 測試與證據：`tests/test_network_intelligence.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_endpoint_trunk_filters.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：端點及歷史基礎；首次/末次、移動權威與有界保留缺。。

### INV-04 — Subnet／IP 使用與保留

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：使用、保留、未知、到期分開，一次 Ping 沒回不等於空閒。
- 來源查核入口：`opt/netconfig/netconfig/l3topology.py`；`opt/netconfig/netconfig/inventory.py`。
- 測試與證據：`tests/test_network_intelligence_ni7.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：subnet 路由展示非 IPAM 使用/保留/到期；未確認專用模型。。

### INV-05 — IP 衝突及重複位址

**部分實作**；原清冊 `planned`。

- 原始驗收：多個一致觀測支持，可追到 MAC、介面和時間。
- 來源查核入口：`opt/netconfig/netconfig/manual_discovery.py`；`opt/netconfig/netconfig/network_intelligence.py`。
- 測試與證據：`tests/test_parity03_channel_rollout_scheduled_maintenance.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_network_intelligence.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：MAC 衝突與多證據關聯；IP 重複位址事件、時序/介面證據缺。。

### INV-06 — DHCP／DNS 對照與更新

**未確認專用實作**；原清冊 `planned`。

- 原始驗收：唯讀同步和寫入管理分開；寫入另走權限及稽核。
- 來源查核入口：`opt/netconfig/netconfig/dns_adapter.py`；`opt/netconfig/netconfig/inventory.py`。
- 測試與證據：`tests/test_parity04_dns_system_resolver.py`（10 PASS；既有精確 JUnit）。
- 整合現況及剩餘：DNS health 非 DHCP/DNS inventory 同步與受控更新；未確認專用流程。。

### INV-07 — CMDB 介接與欄位匯出

**部分實作**；原清冊 `partial`。

- 原始驗收：可選欄位和範圍，不匯出明文憑證。
- 來源查核入口：`opt/netconfig/netconfig/inventory.py`；`opt/netconfig/netconfig/web_evidence.py`；`opt/netconfig/netconfig/web_endpoint_ports.py`。
- 測試與證據：`tests/test_endpoint_export.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_web_ux.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：匯出/欄位/權限基礎；CMDB 對接及可選欄位契約缺。。

## OPS — 可靠性、安全、API 與操作完成度

### OPS-01 — 保留期限、容量與清理進度

**部分實作**；原清冊 `partial`。

- 原始驗收：7/30 天政策有界，清楚區分 SQLite 可重用頁面與 OS 空間。
- 來源查核入口：`opt/netconfig/netconfig/history_policy.py`；`opt/netconfig/netconfig/history_maintenance.py`；`opt/netconfig/netconfig/monitor_persistence.py`。
- 測試與證據：`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）；`tests/test_seven_day_retention.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_layered_retention.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：7/30、清理與目前結果降級；完整缺口/各路徑與政策保留未完成（1/4）。。

### OPS-02 — 自己的延遲、佇列與失敗原因

**部分實作**；原清冊 `partial`。

- 原始驗收：區分收集、排程、寫入及過期問題，提供可操作判定。
- 來源查核入口：`opt/netconfig/netconfig/monitor_diagnostics.py`；`opt/netconfig/netconfig/monitor_schedule.py`；`opt/netconfig/netconfig/observability.py`。
- 測試與證據：`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）；`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）；`tests/test_r66_supportability.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：安全 reason、quota wait/UI；持久公平、全例外診斷缺（2/5）。。

### OPS-03 — 所有 Adapter 排程與期限

**部分實作**；原清冊 `partial`。

- 原始驗收：Port/HTTP 已改，SNMP 及新增 Adapter 仍須逐項接通。
- 來源查核入口：`opt/netconfig/netconfig/monitor_schedule.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/monitor_persistence.py`。
- 測試與證據：`tests/test_monitor_schedule.py`（8 PASS；既有精確 JUnit）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：中央 worker bound/公平預算；全 Adapter、跨程序與設定缺（2/3/6）。。

### OPS-04 — Off 真正停止工作及通知

**部分實作**；原清冊 `partial`。

- 原始驗收：新模組要測 Web/API/CLI/排程，不僅藏選單。
- 來源查核入口：`opt/netconfig/netconfig/optional_features.py`；`opt/netconfig/netconfig/web_feature_controls.py`；`opt/netconfig/netconfig/monitor_schedule.py`；`opt/netconfig/netconfig/notification_https.py`。
- 測試與證據：`tests/test_feature_switches.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_web_feature_controls.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_route_plan.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：多處後端 Off；全新增入口及 HA 統一待補。。

### OPS-05 — RBAC、登入期限、Vault 及稽核

**部分實作**；原清冊 `partial`。

- 原始驗收：保留既有安全修正，新入口不能延長閒置登入或全域解鎖。
- 來源查核入口：`opt/netconfig/netconfig/vault.py`；`opt/netconfig/netconfig/session.py`；`opt/netconfig/netconfig/web_security_runtime.py`；`opt/netconfig/netconfig/notification_policy.py`。
- 測試與證據：`tests/test_security.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_api_tokens.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_parity05_reviewed_notification_policy.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：角色/CSRF/Vault/稽核；新路徑 PG/跨程序、歷史保留與安全驗證缺。。

### OPS-06 — 設定、測試連線及操作回饋

**部分實作**；原清冊 `partial`。

- 原始驗收：不用使用者手寫 SQL 才能操作功能，錯誤能指向處理方法。
- 來源查核入口：`opt/netconfig/netconfig/web_forms.py`；`opt/netconfig/netconfig/web_optional.py`；`opt/netconfig/netconfig/monitor_worker.py`；`opt/netconfig/netconfig/device_templates.py`。
- 測試與證據：`tests/test_parity03_policy_presets.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_monitor_resilience.py`（14 PASS；既有精確 JUnit）。
- 整合現況及剩餘：部分 UI/安全診斷；monitor_checks、專屬表單、test/preview/migrate 缺（6）。。

### OPS-07 — 選單分類、命名、手機及鍵盤

**部分實作**；原清冊 `partial`。

- 原始驗收：分類辨識、深淺色與長名稱可用，文案不塞內部工程代號。
- 來源查核入口：`opt/netconfig/netconfig/web_ui.py`；`opt/netconfig/netconfig/web_ux.py`；`opt/netconfig/netconfig/web_channels.py`。
- 測試與證據：`tests/test_web_ux.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_css_regression_review.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_operator_ui_wording.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：console/navigation/鍵盤局部；全部新增 UI/mobile/長名稱原生驗證缺。。

### OPS-08 — REST API／SIEM／ITSM 整合

**部分實作**；原清冊 `partial`。

- 原始驗收：新入口有穩定契約與權限，沿用現有 SIEM 介接而非重造 SIEM。
- 來源查核入口：`opt/netconfig/netconfig/web_api.py`；`opt/netconfig/netconfig/web_integrations.py`；`opt/netconfig/netconfig/apitokens.py`。
- 測試與證據：`tests/test_ph5_api_surface.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_api_tokens.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_mc8_external_evidence.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：REST/API token/外部證據基礎；新 Adapter/通知及 SIEM/ITSM 契約缺。。

### OPS-09 — 升級、回復、備份與版本顯示

**部分實作**；原清冊 `partial`。

- 原始驗收：核對完整性、保留既有資料與設定，不覆寫已交付 RPM。
- 來源查核入口：`opt/netconfig/netconfig/lifecycle.py`；`opt/netconfig/netconfig/postgres_backup.py`；`opt/netconfig/netconfig/history_maintenance.py`。
- 測試與證據：`tests/test_r60_lifecycle.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_r62_postgres_hardening.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_retention_rpm_packaging.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：備份/還原/版本已有；新表升級復原、matching installer 缺（3）。。

### OPS-10 — 真實環境及規模驗證

**部分實作**；原清冊 `partial`。

- 原始驗收：Linux、PostgreSQL、廠牌和規模證據分開，不用模擬冒充實機 PASS。
- 來源查核入口：`opt/netconfig/netconfig/qualification.py`；`opt/netconfig/netconfig/ha_runtime.py`；`opt/netconfig/netconfig/supportability.py`。
- 測試與證據：`tests/test_qualification_q1.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_q2_production_qualification.py`（測試定義存在，本候選 final selected 未執行此模組）；`tests/test_r61_scale_performance.py`（測試定義存在，本候選 final selected 未執行此模組）。
- 整合現況及剩餘：資格框架不等於 native PASS；實作缺口、完整回歸、0/16 native 與 installer 均未封閉。。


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

# 2026-12-10 development checkpoint — PARITY-04 central Stop-check

Sole exact direct parent: 771-file Pause-Interval-Reporting source SHA-256 `154029d1f270be10ced0610eec504028f8b580a683789b482b174fce6d0f5c02`. Owner-authorized original PARITY-04 continuation. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. No version or roadmap stage change. Actual local SQLite central Device-wide Stop-check admission, explicit reviewed saved Ping/Service jobs and member snapshot, existing process-local claim drain requirement, restart-persistent quick holds and exact batch resume, separate audited timeline, active Paused and post-hold fresh observation requirement, and evidence identity break across recorded holds without fabricated SLA credit. Existing Notification-only, maintenance, dependency and 7/30-day evidence contracts retained. See `PARITY04_CENTRAL_STOP_CHECK.md` and `CURRENT-STATUS.md`. Full Stop-check Sensor/Group/remote/distributed scope, independent pause/dependency time exclusions, Site/business-service SLA, original PARITY-05 policies/escalation/on-call/delivery remain open. Do not promote acceptance or advance PARITY-05 before required dependencies. Original 160/15/11, formal register, all previous residuals, acceptance and R8 freeze retained. Native 0/16 NOT_RUN; full regression NOT_RUN; all release flags false. No real equipment, SMTP, native PostgreSQL migration, Git, deployment, or new RPM. No matching installer. Actual test receipts and exact archive identity detached.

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

# 2026-12-10 development checkpoint — PARITY-03 typed rollout and scheduled maintenance

Exact direct parent: 754-file Policy-Presets-Reviewed-Restore SHA-256 `11ceac16cb11aebf8601f76c4f38e175a03654e3507caca679be39f44961808b`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Owner-authorized original PARITY-03 continuation. Actual reviewed central Service Channel policy snapshot rollout (HIE-06/07/08), finite future/weekly group maintenance with explicit IANA zone and DST refusal (HIE-05/08 and original PAU-04 overlap), and passive managed chassis alias conflict refusal (DSC-04). See `PARITY03_TYPED_ROLLOUT_SCHEDULED_MAINTENANCE.md`. Snapshot rollout is NOT continuous inheritance; no automatic policy expansion, credentials or device authority change. No new network discovery or credential use. Original HIE-01–08/DSC residuals, PAU/SLA and all 160 capabilities/15 groups/11 stages retained, formal register byte-identical. PARITY-03 remains active PARTIAL; PAU-04 partial source progress, not formal closure or full PARITY-04 advance. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No product version/stage, Git/RPM/deployment or native migration. Source-only; no matching installer. Exact final verification is detached. Future source/deployment authorization remains explicit.

---

# 2026-12-10 current development checkpoint — PARITY-03 policy inheritance and reviewed recovery

Direct parent: exact 752-file Inheritance-Discovery `9aa906d31e37bc8c3db763f29a00f5e0d17fccba23d0c4bac8c906b29849a10c`. The previous interrupted worktree is preserved and extended; PARITY-03 remains active PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual central Link quiet-period hierarchy, reviewed fixed group maintenance, six disabled credential-free starter snapshots, reference-only credential preflight, reviewed MAC conflict refusal, field-selective policy edits and latest-revision exact-state reviewed restore. Group maintenance cancels on device identity or Site authority change. See `PARITY03_POLICY_PRESETS.md` for exact limits and residuals. Current test results are detached. Original 160/15/11, acceptance, formal register and R8 runtime/SITE04 remain unchanged. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Remaining HIE-01–08 and DSC-02/03/04/07/08/09/10: full layers/credentials, recipients/on-call, maintenance/dependency merging, typed limits, labels/monitor combinations, broader recovery, multi-protocol identities, full presets, real credential tests, periodic discovery. PARITY-01/02 residuals and PARITY-04+ retained. Native 0/16 NOT_RUN; full regression NOT_RUN; all release flags false. No actual device probes, native PostgreSQL migration, Git, RPM, deployment or version/stage change. No matching new installer. Future source/deployment authorization remains explicit.

---

# 2026-12-10 current development checkpoint — PARITY-03 initial inheritance/discovery

Direct parent: exact 747-file Sensor-Dependencies-Ping-Observers `511ca6152b85cfc2d910441cd481d6c5e66c24fa2cc18fd87661166945ce4cbf`. PARITY-02 continuing confirmed Poll suppression, explicit new-port metric policy and configurable flap/quiet period are implemented in source; original remaining requirements stay open. PARITY-03 active PARTIAL: explicit central Service interval inheritance with effective source, bounded reviewed manual IPv4 discovery and transactional snapshot template enrollment. See `PARITY03_INHERITANCE_DISCOVERY.md` for functionality, limits and residuals. Original 160 capabilities, 15 groups, 11 phases and acceptance requirements retained; no new version or stage, R8 frozen; no promotion of formal capability register. Next: complete remaining original HIE/DSC (per-layer policies, non-secret references, inherited notifications/maintenance/dependencies/typed limits, reviewed multi-protocol discovery, identity reconciliation, presets and periodic review); preserve all residual PARITY-01/02 and subsequent phases. Production NO-GO / IMPLEMENTED_TESTING_DEFERRED, all release flags false, native 0/16 and full regression NOT_RUN. Source-only; no matching RPM/installer. Future source/deployment authorization remains explicit.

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

SITE-04 remains PARTIAL. Authenticated platform-specific collection, history/UI integration and native device qualification remain open. Do not start SITE-05 or promote any capability status.

---

## SITE-04 continuation — Hardware FIB Evidence & Multi-Vendor Adapter Expansion (2026-12-08)

**Current development baseline: Hardware-FIB-MultiVendor; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Vendor-FIB-Cisco-CEF SHA-256 `4c5305f5ed852c36586089fc62c92597b8730b7f51c70fb6ae61d538e7841608`; all six detached parent checks and 582/582 parent manifest size/hash/mode verified. All prior sections below are historical. No version increment, schema migration, Git, RPM build, deployment or release approval. Historical embedded RPM and release manifests remain unchanged; detached candidate manifests govern this source.

New default-off `NETCONFIG_SITE04_FIB_RESOURCES=1` enables vendor-bound `route_fib_resources` in existing mapped authenticated SNMPv3 route jobs after `snmp_fib_resources=1` capability negotiation. Cached sysObjectID selects Cisco or Arista; live sysObjectID must agree with assigned vendor. Fixed read-only columns, no arbitrary commands, no credential fields. Old agents receive ordinary route assignments. The HMAC assignment identity binds configured adapter; disabling/changing it retires old evidence after the next admitted dispatch. Existing independent Cisco CEF switch remains supported. Cisco TCAM and Arista FIB summary/hardware capacity are aggregate observations, **not per-prefix hardware-install or actual ECMP evidence**. Hardware resource context identifies observed SNMP view only, not VRF attribution. No summation or inferred association to RIB or leaked prefixes. Other vendors, including Aruba/Fortinet, remain deferred. SITE-04 remains PARTIAL. Do not start SITE-05. Preserve all 160 capabilities, 15 groups, 11 phases/gate and original acceptance criteria. Native PG, actual equipment, scale, HA, AlmaLinux, full regression, RPM build/upgrade remain NOT_RUN. Prior NetFlow and central MAC defects not retested.

Remaining SITE-04: per-prefix vendor/ASIC install evidence, further vendor adapters, actual leaked-prefix provenance and cross-VRF historical paths, non-IF-MIB authoritative empty tables, typed Unknown coverage and all-writer Vault lifecycle isolation. Aggregate hardware/FIB evidence only is implemented in this increment.

---

## SITE-04 continuation — Vendor FIB Adapter (Cisco CEF), 2026-12-08

**Current development baseline: Vendor-FIB-Cisco-CEF; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent PGVRF-Metrics-RT-Policy SHA-256 `850f351dcd36dbc00d7b51635de03abc8f70db4de7267f4afe067f77eec5033a`. Parent ZIP verified; detached parent per-file manifest not provided. Historical release metadata and bundled historical RPM are unchanged and are not this candidate. The current detached candidate manifest and SHA256SUMS govern this development source. No version increment, Git, RPM build, deployment, new schema or release approval.

Vendor FIB adapter work is **partially implemented**: positive Cisco CEF path observations integrated with existing history and Web UI, not per-ASIC installation, actual ECMP traffic distribution or cross-VRF path proof. Other vendors (including Fortinet and Aruba) remain unimplemented for this adapter. No new phase or capability ID. Keep all 160 capability items, 15 groups, 11 phases/gate and their acceptance criteria. SITE-04 remains PARTIAL; next actual hardware FIB evidence and leaked-prefix provenance, then cross-VRF historical paths. Remaining non-IF-MIB authoritative empty evidence, typed Unknown and all-writer Vault lifecycle isolation unchanged. Native PG/HA/device/AlmaLinux/RPM qualification and full regression remain deferred/NOT_RUN.

---

## SITE-04 continuation — PostgreSQL VRF Admission, Route Metrics & RT Policy (2026-12-08)

**Current development baseline: PGVRF-Metrics-RT-Policy; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Lifecycle-Recursive-Candidates SHA-256 `260313c5c77389fbce18f27792cf54b2ddc532289d1f77cb3986030a118e6181`. Historical records below remain historical; no product version/RPM promotion. Original 160 capability items, acceptance criteria, 15 groups and 11 phases including gate remain unchanged.

- PostgreSQL V3 guard `site04-route-metrics-admission-v3` supports issued VRF route/scoped-neighbor admission checkpoints, under the existing authority/fence transaction with database clock. Explicit exact V2-to-V3 coordinated transition only; no direct V1 upgrade, no automatic guard removal. Native qualification deferred.
- Negotiated Metric1–5 observations and positive RFC 4382 RT policy evidence are archived with existing route snapshots. Same protocol/policy and equal complete usable metric vectors support an ECMP candidate only; hardware FIB, packet forwarding and actual cross-VRF prefix installation remain unverified. No route leaking path traversal or canonical route writes. No guessed absence from unsupported tables.
- Remaining SITE-04: evidence-backed hardware FIB/ECMP and actual VRF import/forwarding, all-writer/lease history isolation, authoritative non-IF-MIB empty tables and typed Unknown coverage. Native PostgreSQL, HA, devices, AlmaLinux, full regression and RPM qualification NOT_RUN. Do not advance SITE-05 or mark SITE-04 complete.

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

## PARITY-01 SITE-03 — 分站 Collector 遠端 ICMP Ping 與共用 Channel — 2026-12-07

本獨立來源候選版已把分站 Ping 接入既有 Collector assignment、worker、spool、
序號 ACK 與投影流程。IPv4／IPv6 使用既有 ICMP Adapter；Ping-only 設備可指派，
並依設備 Ping profile 的封包數、timeout 與 interval 執行。中央不會重複探測
已指派設備，手動中央 Ping 也會明確拒絕。

結果沿用 network.ping Sensor UUID、同一組多 Channel 定義、既有確認／恢復、
歷史及告警生命週期。每筆結果驗證 sent／received／loss／RTT／jitter 一致性；
保存原始 observed_at、site observer、generation／instance source key、job context
及穩定 sample token。離線重送去重；七天內過期重播以 history-only 樣本保存，
不覆蓋目前健康、不推進告警確認，也不把過期結果當成 Up。保留 10,000 筆／
100 MiB 暫存上限、120 秒授權租約及既有配對／撤銷行為。

ICMP Ping 與 Site collectors 兩個選配開關仍預設 Off；必須同時啟用，並為
設備啟用 Ping。既有 TCP／UDP／HTTP／TLS 派工與結果契約不變。針對性測試：
Ping／Site Collector 67 PASS（實際 raw-socket loopback 測試排除，環境缺少
CAP_NET_RAW）；中央排程／服務 Channel／告警確認 51 PASS；既有 optional
template／HA 13 PASS、Web UX 48 PASS，共 179 PASS。

**狀態：來源實作完成、針對性測試通過；實際分站網路、AlmaLinux ICMP 權限、
PostgreSQL 與多站長時間資格驗證 NOT_RUN。** SITE-03 可標記已有來源功能，
但 PARITY-01 仍 partial；不建立 RPM、不改版號、不操作 Git 或生產環境。
候選來源來自本次上傳 ZIP 的獨立工作樹，不取代正式 Windows 來源樹。

## PARITY-01 介面 Channel 來源完成 — 2026-12-07

已接通 64-bit／受限 32-bit 流量計算、重啟／中斷基準、error／discard 增量、
介面 Channel 與原告警身份、門檻／確認條件、保存及 Web/API 小圖。
快取不重複追加介面樣本；7/30 保存及本機空間預留維持。
說明：[INTERFACE_CHANNELS.md](INTERFACE_CHANNELS.md)。

下一段仍是 PARITY-01 多站 Ping；不將來源測試當成實機 qualification，
不建立 MC-12。PARITY-02 的依賴／角色降噪與既有拓撲缺陷尚未由這批修復。
沒有 Git、RPM／版號或生產資料操作，67.16 既有成品未包含後續來源。

## PARITY-01 SNMP／Vendor 接入 — 2026-12-07

已接入 Vendor profile 測量與標準 host CPU／Memory／Disk Channel，保留原始
觀測時間、scalar 身份、告警與 7/30 歷史，修正 MIB 快取重複採樣及失敗時身份丟失。
分組小圖可進入主值／門檻／確認條件設定。細節與限制：
[SNMP_CHANNELS.md](SNMP_CHANNELS.md)、[AI_HANDOFF.md](AI_HANDOFF.md)。

本階段仍 partial：下一步為介面 Channel／counter-rate 遷移及多站 Ping，
不建立 MC-12。Windows／隔離 SQLite／HTTP／Edge 是來源證據；
實際 PostgreSQL、AlmaLinux／SELinux、交換機／防火牆仍 NOT_RUN。
沒有 Git、RPM、版號或生產資料操作，既有 67.16 成品未包含本次來源。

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

## Approved optional extensions — 2026-12-04 source

The current user request approves these extensions beyond the earlier freeze,
without creating MC-12 or advancing release/production qualification.

| Area | Local implementation | Remaining boundary |
| --- | --- | --- |
| Setup templates | Snapshot, preview, create-only batch apply, vault references | Real operator rollout |
| Site service checks | HTTPS pairing, scoped ownership, bounded spool, idempotent replay | Remote SNMP/SSH/config absent; actual site qualification NOT_RUN |
| Scheduler HA | PostgreSQL fences, opt-in supervisor, shared storage proof, standby control | Actual multi-node failure tests NOT_RUN; DB failover/load balancer external |
| Service-check cadence | Per-target deadlines, bounded processes, duplicate claims, lag verdict | Separate SNMP loop unchanged; real capacity qualification NOT_RUN |

Switches default Off and are enforced below the Web UI. Existing workspaces
retain their choices. The entire earlier PRTG/SolarWinds comparison is not
declared complete. Route ageing and sidebar contrast remain open.
See [OPTIONAL_FEATURES.md](OPTIONAL_FEATURES.md).

## Current source correction — layered topology diagrams — 2026-11-09

The post-67.10 source completes the presentation work that the 67.10 evidence
filter alone did not make visible. Physical adjacency, routed relationships and
FDB reachability now remain separate layers; reciprocal observations are
de-duplicated for drawing; interface/next-hop labels appear on the canvas; and a
deterministic component/layer layout replaces the circular graph. This is a
corrective source change, not a new MC slice or release. Packaging and live
AlmaLinux/topology qualification remain pending explicit authorization.

## Current source correction — usable evidence-first topology — 2026-11-06

Release 67.10 corrects topology presentation without changing collection
or deleting evidence.  Physical now defaults to confirmed LLDP/CDP adjacency;
FDB/MAC reachability and evidence-free inventory are optional overlays.  Layer 3
hides inventory islands without route/interface evidence, and Combined defaults
to the trusted physical/routing layers instead of mixing FDB paths into the
primary diagram. The stored graph and read-only API remain complete, and the Web
footer exposes the full package identity. This is a corrective RPM, not a new MC
slice or R68 promotion.

## Current source correction — SNMP operational charts — 2026-11-06

The post-67.8 source now groups saved vendor-profile numeric measurements into
multi-series operational charts and adds evidence-driven Device Overview charts.
Network selects VPN tunnel, CPU and memory; System selects CPU, memory, disk and
temperature; unavailable evidence is omitted.  This improves the current
monitoring surface but does not complete the generic Sensor/Channel, SLA,
dependency, notification or long-term-retention backlog below. It is packaged in
the unsigned offline-helper 2.0.0-67.9 RPM; live AlmaLinux qualification and R68
promotion remain unclaimed.

## Practical PRTG-replacement capability backlog — 2026-11-05

This is the original ten-part product-direction record. On 2026-12-04 the user
explicitly assigned the complete list, with optional additions off by default.
PRODUCT_CAPABILITIES.json / PRODUCT_CAPABILITIES.md are the current detailed
scope and acceptance catalogue. This is not a new MC slice or a claim that
all product capabilities are already implemented.  The user has run
NetConfig in a real environment for a long time; absence of a formal `TESTED`
label must not be rewritten as absence of operational use.  Qualification state,
recorded test evidence and actual product capability remain separate facts.

1. **Generic Sensor / Channel model (P0).** Evolve the current single-value
   Sensor record into a stable Sensor with one or more typed channels, primary
   channel, units/lookups, per-channel limits and aggregate state.  Ping must be
   able to carry status, average/minimum/maximum delay, packet loss and downtime;
   SQL sensors must be able to map bounded query result columns without bespoke
   alert/history/UI code for every new collector.
2. **Sensor dependency and root-cause suppression (P0).** A failed master Ping,
   device or upstream path must suppress dependent checks and alarm floods while
   preserving evidence.  Interface state remains collected for every port, but
   ordinary access-port endpoint shutdown must not create an operational alert.
   Only explicitly selected infrastructure interfaces should alert, with
   LLDP/CDP, routed/WAN, port-channel and description evidence offered as reviewable
   recommendations rather than silent policy.  Poll and SNMP Trap paths must use
   the same policy; persistent-down confirmation, recovery confirmation and flap
   aggregation are required.  Interface error alerts must use counter deltas/rates,
   not a historical cumulative counter merely being non-zero.
3. **Group / Device / Sensor inheritance (P0/P1).** Add an operator-visible
   Site/Group → Device → Sensor hierarchy for inherited scan intervals,
   credentials, notification policy, maintenance, templates, tags and channel
   limits, with explicit child overrides and safe bulk edit.
4. **Controlled discovery and device templates (P1).** Provide authorized subnet
   discovery, Ping/ARP/SNMP identification, sysObjectID/vendor-profile matching,
   duplicate protection, review-before-enrolment and reusable Router, Switch,
   Firewall, Linux, Windows and Application sensor templates.  Discovery must
   never expand to an unapproved network range or silently create monitoring load.
5. **Unified availability, history and SLA (P1).** Derive uptime, downtime,
   coverage, unknown time, maintenance/dependency exclusions, MTTR/MTBF and SLA
   summaries from one explicit model across Sensor observations/transitions.
   Email needs at most a compact recent (for example two-hour) graph; omitting
   2-day/30-day email graphs does not remove the need for retained/rolled-up data
   used by SLA and investigation.
6. **Remote Site Collector (P1 when multi-site).** Implement a least-authority
   collector that connects outward to the central service, receives bounded
   monitoring assignments, buffers during WAN interruption, resumes idempotently
   and reports its own health.  It must support isolated subnets and distribute
   polling load without duplicating alerts or network-write authority.
7. **Schedules, pause and maintenance policy (P1).** Support Sensor, Device and
   Group pause/resume; quick 5/60-minute and 24-hour pauses; recurring windows;
   timezone-aware calendars; operator reason/audit; post-maintenance recovery
   delay; and explicit rules for data/notification handling while paused.
8. **Configurable dashboards, maps and NOC views (P2).** Add saved role-aware
   views for Site/Group health, top traffic/latency/loss, unacknowledged alerts,
   SLA and full-screen auto-refresh.  Reuse persisted evidence and the existing
   topology canvas; page rendering must not initiate device I/O.
9. **Notification policy and delivery channels (P1/P2).** Add per-object and
   inherited triggers, delayed Down, repeat/escalation-until-acknowledged,
   recovery, schedules/on-call routing, summarization/deduplication, templates,
   preview/test and delivery history.  HTML email should contain the failure,
   current channels, recent transitions and secure expiring Check/Acknowledge/
   Pause actions.  Email is first; bounded webhook/Teams/Slack-style delivery can
   follow without weakening RBAC or audit.
10. **High-value Sensor breadth (P1/P2).** Prioritize ICMP Ping/Ping jitter, DNS,
    NTP offset, read-only SQL query, Windows/Linux service and resource health,
    VMware/Hyper-V, DHCP, mail protocols, HTTP content, certificate-chain/OCSP,
    UPS/storage and a constrained custom-script Sensor. The user's 2026-12-04
    instruction expands this to the full adapter-family catalogue, including
    virtualisation/cloud/container coverage. Every collector must reuse the
    generic Channel, history, dependency and notification contracts above.

Suggested delivery order is 1 → Ping → 5 → 2 → 9 → 3 → SQL/DNS/NTP → 4 → 6/8.
This documentation entry changes no runtime, database schema, RPM identity or
release status.

## User-requested NetFlow persistence — 2026-10-22

Current source implements rolling 24-hour raw NetFlow PostgreSQL persistence,
database-first global/device views and explicit loss/fallback/query-limit status.
This is the user's requested scope, not MC-12 or a release promotion. Local
validation: 136 PASS / 1 SKIP plus selftest ALL PASS; PostgreSQL/AlmaLinux/load
qualification remains open.
IPFIX, disk spooling, exact exporter-time/sampling-aware rates, complete UDP
receive quality control and long-term rollup warehousing remain unimplemented.
Package remains `2.0.0-67.2`; the earlier RPM lacks this source update.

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

## Current roadmap disposition — 2026-10-13

| Work | Current state | Remaining action |
|---|---|---|
| MC-1 through MC-11; NI-1 through NI-7; D.5, PH, VM, NA and HA foundations | Implemented in source | Qualify relevant behavior on real services and devices |
| Q2 and R60 through R67 qualification/release engineering | Implemented tooling and hardening; `IMPLEMENTED_TESTING_DEFERRED` | Execute and retain candidate-bound live evidence |
| R67.2 fresh database/bootstrap corrections | Implemented | Fresh SQLite/PostgreSQL install and upgrade/recovery acceptance |
| 2026-09-29 SNMP Vendor Profile framework | Implemented | Live matching/collection/normalization and packaged-profile acceptance |
| 2026-10-09 Web UI / NetFlow corrective | Implemented | Browser/operator and live exporter acceptance |
| Application-only device isolation | Present in current source | Include Application, System, Network and mixed-type behavior in candidate acceptance |
| Candidate identity and freeze | Pending explicit release-number decision and new artifact | Freeze current source/package bytes and record fingerprint |
| Twelve mandatory `LIVE_RC` gates | Required; no current-candidate completion established by this documentation review | Execute the entire required matrix against the new candidate |
| R68 production release decision | Pending qualification | Review exact candidate evidence before any `RELEASED` claim |

No assigned feature-development slice remains unimplemented. There is no MC-12. Source implementation completion does not imply live qualification completion. Q2 is already implemented; older statements saying no Q-2 is assigned are historical.

The October corrective adds SNMP profile upload/validate/reload/remove on `/snmp`, keeps packaged profiles read-only, restores indexed exporter/source lookup and bulk topology facts joins, and explains NetFlow exporter-IP mismatch, missing decoded records/templates, and no received traffic. Application-only entries save a neutral `generic` platform and omit Current raw, Current configuration, SNMP facts and Config backups; System/Network management panels remain available. These are current-source observations, not a new live-test result.

Session idle/absolute expiry is **implemented by R64** (30 minutes idle, 12 hours absolute, with user/auth/role revalidation). It must be removed from the current unimplemented-security-debt list.

### Unassigned future scope and current protocol limits

- Site Edge/Collector runtime, local site alerts/cache/spool and store-and-forward during WAN isolation; optional out-of-band notification and separately authorized Execution Nodes.
- Authenticated SNMPv3 Trap USM receiver and INFORM acknowledgements.
- IPFIX/v10 decoding; the current decoder supports NetFlow v5/v9 and ignores IPFIX.
- NETCONF base:1.1-only chunk framing.
- Additional vendor-specific external-evidence adapters, richer FIB ingestion and production threshold calibration where justified by live evidence.

These items need explicit scope selection before development. FortiGate firewall-policy and HA profile branches remain deliberately excluded from the current profile scope. Previously listed MIB summary and Configuration Baselines terminology candidates have already been delivered and are not pending feature work.

The required LIVE_RC matrix is: independent clean checkout/CI; AlmaLinux fresh installation; supported installed-state upgrade/preservation; backup/restore/rollback; PostgreSQL migration/concurrency/outage/recovery including fresh bootstrap; multi-node HA/fencing; real protocols/vendors; production scale/performance; independent security/abuse; browser/operator acceptance; supportability drill; and MC-11 approved change/verification/rollback end-to-end. Each gate records `PASS`, `FAIL`, `BLOCKED_ENVIRONMENT` or `NOT_RUN`. Previous-candidate results do not qualify changed bytes.

## R67.2 corrective implementation lineage

> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.

Status: `IMPLEMENTED_TESTING_DEFERRED`. R67.2 is the active corrective RC after live-rescue and fresh-install database/bootstrap findings. It repairs fresh login, additive migration ordering, Core PostgreSQL preflight, Core/History database separation, and fresh PostgreSQL bootstrap without adding new feature or network-write authority. Prior R67/R67.1 candidate-bound evidence is invalidated by these source changes; R67.2 requires a fresh exact-candidate RC campaign. R68 remains the explicit production release decision and must be rerun only against the frozen R67.2 candidate.

## R59 / MC-11 — Topology-Aware Change Planning

Status: `IMPLEMENTED_TESTING_DEFERRED`. Functional scope is closed: Source→Destination forward and return paths; VRF/route/interface evidence; endpoint attachment; service/dependency context; ACL/firewall/NAT/PBR/routing-policy evidence; configuration gaps; exact change points; `Why here?`; candidate-state what-if; and proposed Structured Change. Analysis can propose but never directly configure. **MC-11 is the final Monitoring & Correlation functional slice; do not create MC-12.**

## Qualification / Release track after R59

- **Q2 — Production Qualification Campaign:** qualification harness/evidence-bundle implementation is complete; operator confirmed live execution was usable for progression. Detailed live gate results are not synthesized into this tree. Covers AlmaLinux/RPM/systemd/SELinux, PostgreSQL, real protocols/connectors, recovery/timing/retention and API/Web latency. Gate states: `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`; `LOCAL_REGRESSION` never counts as `LIVE_PRODUCTION` PASS.
- **R60 — Appliance Reliability & Lifecycle Hardening — `IMPLEMENTED_TESTING_DEFERRED`:** install/upgrade/rollback, migrations, backup/restore, secrets/cert preservation, dependency ordering, disk-full/log retention, crash/shutdown/reboot recovery.
- **R61 — Scale & Performance Qualification:** formal capacity matrix for devices/endpoints/topology/routes/flows/logs/traps/external evidence/incidents/correlation/operators with CPU/RAM/DB/lag/p50/p95/p99/render evidence.
- **R62 — PostgreSQL / Concurrency / Recovery Hardening:** production PostgreSQL parallelism, advisory locks, planning persistence, rollback/deadlock/retry/pool exhaustion/restart/network interruption.
- **R63 — HA / Failure-Domain Engineering — `IMPLEMENTED_TESTING_DEFERRED`:** session-generation advisory fencing, failure-domain readiness, standby scheduler takeover, node identity fencing, lease/token/generation task fencing, explicit partial-job recovery and replay-safe-only requeue. Live multi-node HA qualification remains required before any production HA claim.
- **R64 — Security Hardening & Independent Abuse Testing — `IMPLEMENTED_TESTING_DEFERRED`:** RBAC/token/object boundaries, CSRF/OIDC/secrets/XSS/hostile evidence/parser/oversize/archive safety plus explicit MC-11 arbitrary-command/proposal/what-if non-execution abuse gates.
- **R65 — Operator Workflow Completion — IMPLEMENTED_TESTING_DEFERRED:** persisted-data-first Dashboard→Incident→Hypothesis→Evidence→Topology→Path Analysis→Proposed Change→Approval→Structured Change→Validation→post-change evidence journey. The implementation reuses existing MC-11 planning and Automation/Structured Change authorities; production operator acceptance remains deferred until required `LIVE_OPERATOR` gates pass.
- **R66 — Observability / Supportability — `IMPLEMENTED_TESTING_DEFERRED`:** bounded read-only health/readiness/lag/queue/DB/ingest/correlation/collector/drop/retention/disk/restart/last-success telemetry, request correlation IDs, Prometheus export and sanitized support bundles. Live supportability qualification remains required.
- **R67 — Release Candidate / Full Artifact Qualification — ACTIVE / `IMPLEMENTED_TESTING_DEFERRED`:** feature freeze; clean checkout builds; full regression, clean-extract, RPM install/upgrade, backup/restore, OS/database/protocol/security/scale and MC-11 end-to-end gates; RC1 evidence cannot reuse invalidated results after fixes.
- **R68 — v2 Production Release Decision:** explicit release matrix and independent decision. Code-complete is not release; mandatory FAIL or unacceptable NOT_RUN/BLOCKED_ENVIRONMENT keeps the product deferred/RC.

After GA, v2.x enhancements are evidence-driven and separately chartered. MC-4→MC-11 / R52→R59 remains a closed, traceable Monitoring/Correlation/Change-Planning lineage.

## Release 58 — MC-10 Correlation Production Hardening & Qualification

Status: `IMPLEMENTED_TESTING_DEFERRED`. Implements durable correlation-run telemetry/replay lineage, bounded replay preview, late/out-of-order/clock-skew diagnostics, restart recovery, run-metadata retention, same-incident serialization with PostgreSQL advisory-lock support, explicit execution limits, self-monitoring, and local qualification truth. This slice does not claim deferred live qualification and does not add MC-11 path planning or configuration execution authority. R59/MC-11 is the next and final defined slice.

## Release 57 — MC-9 Operations Correlation Console

Status: `IMPLEMENTED_TESTING_DEFERRED`. Implements the operator console defined by MC-9: Dashboard summaries, converged Alerts/Events/Incidents/Maintenance navigation, explicit current-hypothesis support/contradiction presentation, service/dependency and connector-health context, and global FortiView-style traffic analytics over already-collected flow evidence. UI rendering remains side-effect free and does not trigger network polling or configuration actions. MC-10 production hardening/qualification remains next; MC-11 change planning remains final.

## Implemented monitoring/correlation lineage

- **R52 / MC-4 — Unified Alert Plane:** `IMPLEMENTED_TESTING_DEFERRED` (including the field-feedback correctness repair).
- **R53 / MC-5 — Incident Evidence & Unified Timeline:** `IMPLEMENTED_TESTING_DEFERRED`. Typed durable references, source/receive-time ordering, late-arrival/retention handling, normalized change/external evidence stores, investigation API/CLI/Web presentation, and no automatic root-cause verdict are implemented.
- **R54 / MC-6 — Service & Dependency Graph:** `IMPLEMENTED_TESTING_DEFERRED`. Typed service entities/dependencies, provenance/freshness states, bounded cycle-safe traversal, ImpactSimulator reuse, NI-7 read-only network overlays, REST/WebUI surfaces, and fail-closed UNKNOWN/stale/inferred semantics are implemented.
- **R54.1 / MC-6 — L3 Routing Topology follow-up:** `IMPLEMENTED_TESTING_DEFERRED`. Normal CLI config collection reuses the authenticated session for fixed read-only route/interface commands; fresh unique same-VRF managed next-hop resolution powers Physical / Layer 3 / Combined topology views without page-triggered polling.
- **R55 / MC-7 — Deterministic Correlation & Hypothesis Engine:** `IMPLEMENTED_TESTING_DEFERRED`. Deterministic versioned rules, durable supporting/contradicting evidence, dependency-aware entity correlation, replay idempotency, REST/Web investigation surfaces, and non-causal hypothesis wording are implemented.
- **R56 / MC-8 — External Evidence Ingestion & Connectors:** `IMPLEMENTED_TESTING_DEFERRED`. Source-bound bearer-token ingestion, normalized schema v1, deterministic idempotency/replay conflict handling, bounded payload/rate controls, secret redaction, connector health, API scopes, Incident Advanced evidence, and Settings/Integrations are implemented. Vendor-specific live connectors/products remain deferred.
- **R57 / MC-9 — Operations Correlation Console:** `IMPLEMENTED_TESTING_DEFERRED`.
- **R58 / MC-10 — Correlation Production Hardening & Qualification:** `IMPLEMENTED_TESTING_DEFERRED`.
- **R59 / MC-11 — Topology-Aware Change Planning:** `IMPLEMENTED_TESTING_DEFERRED`. Source→destination forward/return planning, evidence-backed gaps/change points, `Why here?`, candidate what-if and schema-bounded Structured Change proposals are implemented; execution remains behind existing approval/audit authority. This is the final Monitoring & Correlation functional slice.

MC-5 deliberately stores only normalized external evidence primitives; external connector authentication/ingestion health belongs to MC-8. MC-6 owns explicit service/dependency claims with provenance/freshness and fail-closed evidence semantics. MC-7 now consumes those durable layers to produce deterministic non-causal hypotheses. Connector authentication/ingestion health and external-source operations remain MC-8.

## Release 56 — MC-8 External Evidence Ingestion & Connectors

Status: `IMPLEMENTED_TESTING_DEFERRED`. Release 56 turns the MC-5 external-event evidence primitive into an authenticated source registry and normalized inbound evidence plane. Each source is bound to one hashed bearer API token with `external:ingest`; admin management uses `external:manage`, and viewers use `external:read`. Normalized schema v1 records source identity/event ID, idempotency key, source and receive timestamps/clock skew, severity/domain/entity context, sanitized metadata/payload, connector type and evidence hash. Duplicate replay is idempotent; same-key or same-source-event content conflicts fail closed. Payload/rate/schema/auth failures update visible connector health.

MC-8 remains evidence-only: no WAF/SIEM/EDR/APM/database/storage/cloud/device reconfiguration, response execution, arbitrary commands, or Structured Change bypass is introduced. Initial vendor-specific live connector qualification remains `NOT_RUN / DEFERRED`; the implemented transport is the normalized inbound push plane on which adapters can be added incrementally.

## Release 55 — MC-7 Deterministic Correlation & Hypothesis Engine

Status: `IMPLEMENTED_TESTING_DEFERRED`. Release 55 consumes durable MC-5 Incident evidence plus trusted MC-6 dependency/L3 context and emits deterministic, versioned, evidence-backed hypotheses. Time proximity alone is insufficient; cross-entity reasoning requires exact identity or a bounded active CONFIGURED/fresh DISCOVERED dependency path. Supporting and contradicting evidence are both retained, healthy/recovery evidence lowers confidence, and identical evidence replay is idempotent.

Implemented rule families are `RECENT_CONFIGURATION_CHANGE`, `NETWORK_PATH_DEGRADATION`, and `RELATED_ENTITY_DEGRADATION` under rule set `mc7-r55-v1`. Hard bounds are 500 facts, 25 hypotheses/run, dependency depth 4, 250 dependency nodes, and 1,000 dependency edges. Incident REST/Web surfaces expose hypotheses and allow authorized correlation runs. Root cause remains unconfirmed and no device polling, remediation, connector action, or configuration execution authority is added.

Schema revision: `mc7-deterministic-correlation-1`. Package identity: `2.0.0-55`. Source-tree qualification is **329 passed / 8 skipped / 0 failed** across **337 collected tests**, focused MC-7 **8/8 PASS**. Live PostgreSQL/services, AlmaLinux/systemd/SELinux, representative vendor/device, and production-scale correlation qualification remain deferred. Next formal slice: R56/MC-8.

## Release 54.1 — MC-6 L3 Routing Topology follow-up

Status: `IMPLEMENTED_TESTING_DEFERRED`. This additive follow-up does not advance to MC-7. Supported CLI network drivers declare fixed read-only interface and route commands. Normal configuration collection reuses the same authenticated session, parses normalized interface/route evidence, and publishes evidence by generation so a failed refresh preserves the last successful graph truth.

Layer-3 topology resolution is VRF-aware and freshness-aware. A next-hop IP is not a device identity; it becomes a managed edge only after a unique fresh same-VRF managed-interface address match. Stale, cross-VRF, unresolved, or ambiguous evidence remains explicit and fails closed. `/topology` provides Physical, Layer 3, and Combined views, all rendered from persistence with no device I/O on GET.

Schema revision: `mc6-service-dependency-graph-2`. Package identity: `2.0.0-54.1`. Live vendor CLI/output, PostgreSQL production, AlmaLinux/systemd/SELinux, and production-scale topology qualification remain deferred.


## Release 52 — MC-4 Unified Alert Plane + field-feedback correctness repair

Status: `IMPLEMENTED_TESTING_DEFERRED`. MC-4 converges new service/application alert writes on `Sensor -> Operational Event -> operational_alerts`; legacy `alert_rules` remain threshold inputs and legacy `alerts` rows remain readable history. Stable Sensor correlation prevents duplicate active alerts across escalation and auto-resolves the same alert on recovery. `/alerts` is the consolidated operator navigation surface, with `/events`, `/op-alerts`, and `/api/v1/operational-alerts` retained for compatibility and `/api/v1/alerts` added as the canonical alias. No destructive migration is performed.

Release 52 also closes three field-observation gaps before MC-5: Add/Edit Device shows the effective configuration collection command and permits one bounded read-only alternative command; endpoint lookup correlates gateway/firewall ARP/IP-neighbor evidence with switch FDB/MAC evidence across devices before filtering and shows the evidence chain; NetFlow is summarized into operator-oriented top talkers/destinations/protocols/ports/conversations with deterministic analysis while raw flows move under Advanced. These UI/correlation changes reuse already-collected evidence and add no polling/device I/O. Formal RPM qualification remains deferred by roadmap decision.

MC-4 correctness repair is part of the same Release 52 baseline, not a new roadmap slice: legacy alert correlation keys are backfilled during SQLite/PostgreSQL migration; persistent firing Sensors cannot remain silently resolved after manual resolve or maintenance; CLI command-error output cannot be archived as config truth; FortiGate/FortiOS has a native read-only config collector profile; RouterOS argument-bearing `/export` overrides are rejected; and stale IP-neighbor evidence downgrades endpoint combined confidence. Schema revision is `mc4-unified-alert-plane-2`. NetFlow scope is unchanged by this repair.

## Release 48 — Sensor Model & Evidence Normalization

Release 48 promotes the sensor work from UI-only health cards into a reusable persisted normalization layer. `SensorEngine` stores `sensor_type`, `device`, `resource`, `value`, `unit`, `status`, `message`, `threshold`, `source`, and `updated_at`, with the status contract limited to `OK`, `WARNING`, `CRITICAL`, and `UNKNOWN`. It reads existing NetConfig persistence only and does **not** initiate SNMP/NETCONF/RESTCONF/gNMI/SSH device I/O or change polling frequency.

The generator now derives: device reachability/polling; endpoint FDB/MAC and ARP/IP-neighbor evidence; per-interface status, utilization, error and discard-evidence state; LLDP/CDP topology neighbor/managed/unmanaged counts; and a known semantic Loop Protection summary from mapped MIB values. Unknown raw MIB/OID values remain Advanced/troubleshooting data and do not become invented sensors. Missing ARP, topology, utilization, or discard evidence is represented as `UNKNOWN` with an empty value rather than as zero, `CRITICAL`, or fabricated data.

`GET /api/v1/sensors` is read-only and accepts `device`, `type`, `status`, and bounded `limit` filters. Access requires `analytics:read` or `inventory:read`. Release 48 does not add an Alert Engine, remediation, configuration mutation path, new approval orchestration, or distributed collector runtime.

**Release 48 source qualification (2026-09-20):** focused Sensor Model/API coverage is **14 passed / 0 failed**. The full repository regression was executed in four bounded mutually exclusive groups and totals **236 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent from this archive-derived workspace. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because their executables are unavailable. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux, PostgreSQL live/backup-restore, protocol-service and vendor/device live gates remain **NOT_RUN / DEFERRED**. Final source-artifact integrity qualification and offline RPM build occur after this source/documentation sync and do not promote the project beyond `IMPLEMENTED_TESTING_DEFERRED`.

### Release 48 status

- **Status:** `IMPLEMENTED_TESTING_DEFERRED`
- **Implemented:** normalized Sensor Engine, persisted sensor rows, existing-evidence generators, read-only sensor API and filters, UNKNOWN semantics regression.
- **Not implemented:** Alert Engine, sensor-driven remediation, distributed Site Edge/Collector runtime, additional polling solely for visualization.
- **Qualification boundary:** local/source regression and offline RPM structural verification may pass without promoting the project to `TESTED` or `RELEASED`; live Q-1 gates remain authoritative.

## Release 46 — Operator Health Cards & UX Follow-through

Release 46 implements the operator feedback gathered after Release 45 without changing the NI-7 feature baseline. The user-facing **Desired State** label is now **Configuration Baselines / Templates & Drift**; the underlying desired-state API/data model is unchanged. Operations keeps Structured Changes, Campaigns, Automation Requests, Network Intelligence, telemetry, model packs, and HA/DR, but the default workspace is outcome-oriented and the more technical surfaces are grouped under Advanced operations.

Structured collection profiles are no longer an everyday top-level navigation item. They remain available as **Collection settings** from a device and are explicitly described as network-device read/collection settings for switches, routers, and firewalls. Existing approval behavior is retained as-is; Release 46 does not expand approval orchestration.

The SNMP device page now derives operator-facing health cards from **already-collected DB/cache evidence only**: reachability, polling, interface health, FDB/MAC evidence, ARP/IP-neighbor evidence, topology-neighbor evidence, Loop Protection when mapped MIB values exist, and vendor telemetry status. Opening the page does not trigger an extra poll or vendor walk. Raw SNMP/OID and vendor MIB rows remain available under Advanced/troubleshooting views. The MIB library itself is presented as supporting metadata, not as an operator feature.

The previously documented Central Controller + read-only Site Edge/Collector concept remains a **future architecture item only**. No distributed collector, local site-alert engine, store-and-forward transport, secondary WAN/LTE/SMS path, or distributed execution node is implemented in Release 46.


> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.
## Historical architecture / UX candidate list — current disposition above

The following decisions are recorded for a future roadmap selection but are **not** an assigned implementation phase:

- distributed **Site Edge / Collector** architecture for site survivability and alert-path resilience, with local read-only polling, cache/spool, local health/alerts/UI, store-and-forward telemetry, and heartbeat to the Central Controller;
- collectors remain read-only by default (SNMP GET/WALK, NETCONF/RESTCONF read, gNMI subscribe); configuration push and arbitrary SSH are not collector capabilities by default; future distributed writes require a separate **Execution Node** or explicitly authorized execution role;
- local alert persistence/replay during central/WAN isolation, with possible future out-of-band fallback notification channels;
- **Delivered since this checkpoint:** user-facing terminology **Configuration Baselines / Templates & Drift**;
- keep the current approval capability but do not expand approval orchestration now;
- **Delivered since this checkpoint:** operator-oriented MIB sensor summaries from already-collected evidence, while keeping raw OIDs in Advanced and avoiding extra device I/O solely for visualization.

These candidates do not create NI-8/Q-2 or any other phase until explicitly selected.


## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.

Release 44 source-tree qualification on the archive-derived workspace is **219 passed / 8 skipped / 0 failed** with `PYTHONPATH=.`. The eight skips are the seven live/service prerequisites plus the expected Git-index executable-mode skip because `.git` is absent. Focused HTTP regression for `/operations?tab=intents` passes. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution remains **NOT_RUN** because no Ruff executable is available. The Release 44 offline helper RPM was built twice byte-identically and independently verified; SHA-256 is `446b0cb5ce6d8912bc7813af46b6a05761704a7a84970ca135ff4007237ced91`. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux qualification remains `NOT_RUN`.


## Historical Release 43 — Offline RPM Builder Integration

Release 43 adds `tools/rpm-builder/`, a deterministic dependency-free RPM emitter plus an independent offline verifier. The helper reads `packaging/netconfig.spec`, packages only the canonical NetConfig runtime payload, preserves executable/config ownership semantics, encodes lifecycle scriptlets and dependencies, and verifies RPM header digests, gzip/newc payload integrity, source-byte identity, modes, `CONFIG|NOREPLACE`, requirements, and scriptlets. `SOURCE_DATE_EPOCH=1789689600` is the deterministic default for this release. The same source and epoch must produce byte-identical RPMs. This helper is **not** the production qualification authority: canonical AlmaLinux 10 `rpmbuild`, `rpm -qp`, DNF install/upgrade, systemd restart/reboot, SELinux behavior, and remaining Q-1 live gates stay deferred until actually executed.
Release 43 candidate qualification from a real Git fresh clone is **218 passed / 7 skipped / 0 failed**; the seven skips are the existing PostgreSQL/backup and OpenSSH/Net-SNMP live-service gates. The same clone verifies **12/12 required executable paths at Git mode `100755`**, source-manifest integrity, legacy selftest **ALL PASS**, compile/launcher/package-shell checks, and a clean post-test worktree. An archive-derived source tree without `.git` is **217 passed / 8 skipped / 0 failed** because the Git-index mode test correctly skips. The offline builder produced `netconfig-2.0.0-43.el10.noarch.rpm` twice with identical SHA-256 `095b32b594b771e37e83c2cc89a27e9f87d8c5ae925d81ad94510083f0e612a1`; the independent verifier passed RPM header digest, compressed payload digest, gzip/newc parsing, payload/source byte identity, modes, `CONFIG|NOREPLACE`, dependencies, and lifecycle scriptlets. This remains offline evidence only; canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux is `NOT_RUN`.



## Release 41 documentation truth

Release 45 is `IMPLEMENTED_TESTING_DEFERRED`. It simplifies operator UX while preserving NI-7 as the feature baseline; the Release 42 offline RPM builder remains available. Production AlmaLinux `rpmbuild`/DNF/systemd/SELinux, Ruff/mypy, and other Q-1 live gates remain incomplete. No NI-8 or Q-2 phase is automatically assigned.

## Post-NI-7 roadmap review — COMPLETE (2026-09-18)

The roadmap review concluded with **no new implementation phase assigned**. NI-7 remains the feature baseline and Release 45 remains operator-UX hardening on top of that feature baseline. Q-1 remains open for real production/service qualification and may proceed without creating a new feature phase. Historical `NEXT`, `PLANNED`, Slice, PH, and NI ordering later in this file is preserved as chronology only. Any future NI-8, Q-2, security-debt implementation, or other new phase must be explicitly selected and entered into the roadmap before implementation starts.

## Release 41 — Corrective REST + Git/Ruff Hardening

**Status:** `IMPLEMENTED_TESTING_DEFERRED`.

Release 41 closes a dead campaign-retry REST route and hardens Git/CI reproducibility. It does not introduce NI-8 or a new mutation plane. Release 40 NI-7 remains the implemented feature baseline underneath this corrective release. Offline repository regression is **213 passed / 7 skipped / 0 failed**; Ruff/mypy actual execution and Q-1 live infrastructure gates remain deferred/`NOT_RUN` where prerequisites are unavailable.



## Historical Release 40 — NI-7 L3/VRF Path & Route Dependency Intelligence

State: **IMPLEMENTED_TESTING_DEFERRED**. NI-7 resumes feature development after Release 39 while leaving Q-1 live gates explicitly deferred. Implemented scope: durable explicit L3 route observations; VRF-scoped bounded/cycle-safe path simulation; no next-hop-IP-to-device inference; fail-closed handling for missing/unmanaged/multipath/loop evidence; route dependency candidates with alternate-observation evidence; `L3_PATH` and `ROUTE_DEPENDENCY` insights; analytics REST/API and Network Intelligence UI integration. NI-7 remains read-only decision support and cannot bypass existing change approval.

Offline source evidence before final packaging: **211 passed / 7 skipped / 0 failed**. Live PostgreSQL/protocol/vendor/scale/AlmaLinux Q-1 gates remain deferred and must not be counted as NI-7 qualification PASS.

## Release 39 — Q-1 Production Qualification Hardening

State: **IMPLEMENTED_TESTING_DEFERRED**. Q-1 execution found and repaired the Release 38 RPM installer release-number mismatch and hardened CI/tool reproducibility. This release does not promote Q-1 to `TESTED`: Ruff/mypy and service-backed PostgreSQL/protocol/AlmaLinux installed-runtime/vendor/device/scale gates require actual execution. Release 38 Git mode/fresh-clone work remains inherited and must continue to pass.


## Release 38 — Git Reproducibility Hardening

State: **IMPLEMENTED_TESTING_DEFERRED**. Git index/worktree executable-mode reproducibility and fresh-clone pytest/selftest/compile/shell gates are implemented and locally verified. Ruff/mypy and live infrastructure/vendor/AlmaLinux qualification remain NOT_RUN/deferred, so Release 38 is not `TESTED` or `RELEASED`.

## UI-1 — Unified Automation & Operations Console — `IMPLEMENTED_TESTING_DEFERRED`

Implemented in source:

- unified `/operations` navigation with Structured Changes, Telemetry, Model Packs, Desired State, Campaigns, and HA / DR panels;
- PH-4 transaction ledger/detail, pre/post evidence, rollback approval submission, admin-only interrupted-transaction intake and reconciliation;
- NI-5 subscription create/edit/enable/disable/delete/capture/window, due-run maintenance, retention prune, bounded sample view and scalar time-series summary/trend;
- VM-1 built-in/custom pack inspection, admin lifecycle, explicit device binding/unbinding, effective resource browser and protocol filtering;
- NA-1 DRAFT edit/clone, approver publish, plan/drift evaluation, approval-gated apply request, run/evidence inspection;
- NA-2 campaign create/start/pause/resume/retry/abort, frozen-plan/target progress, and approval-gated next-wave request;
- HA-1 readiness, node heartbeat history, admin ACTIVE/DRAINING/DRAINED lifecycle, recovery-drill record/detail/complete evidence;
- automation Change Request review renders frozen/current snapshots and SHA-256 drift status instead of presenting automation JSON as CLI commands;
- all existing CSRF, RBAC, CSP nonce, vault, frozen-snapshot, audit and recovery invariants are retained.

**Historical Release 46 checkpoint:** Release 46 / Operator Health Cards & UX Follow-through — `IMPLEMENTED_TESTING_DEFERRED`.

### Future — Distributed Site Edge / Collector Survivability — `PLANNED`

Documented design only; **not implemented in Release 46**. Future Site Edge/Collectors remain read-only by default and are intended for local polling/cache/health/alert survivability and store-and-forward operation during WAN isolation. Configuration push and arbitrary SSH are prohibited by default; future distributed writes require a separate Execution Node or an explicitly authorized execution role.


**Historical session-policy note (superseded by R64):** **Historical next-phase checkpoint:** **none assigned.** The post-NI-7 roadmap review is complete. Q-1 live qualification remains open and can be resumed independently; it is qualification work, not a new development phase. NI-8/Q-2 require an explicit future roadmap decision. Session idle/absolute expiry remains explicitly deferred security debt.


## Release 33 implementation expansion — source complete, qualification pending

The following development phases are now implemented in source. All remain `IMPLEMENTED_TESTING_DEFERRED`; implementation evidence must not be confused with real-device/service qualification.

- **PH-4 — Structured Configuration Transactions:** durable typed structured-change transactions; mandatory existing change-request approval references; frozen automation snapshots/hashes; per-device serialization; pre-read/change/post-read verification; idempotency; rollback and `RECOVERY_REQUIRED` reconciliation; NETCONF candidate/lock/validate/confirmed-commit-aware writes, bounded RESTCONF replace with pre-image rollback, and typed gNMI Set. No caller-supplied arbitrary XML/URL/protobuf passthrough is exposed.
- **NI-5 — Streaming Telemetry & Time-Series Intelligence Foundation:** durable gNMI telemetry subscriptions, bounded ON_CHANGE/SAMPLE stream windows, scheduled collection, raw bounded samples, normalized scalar time-series points, retention, summary/point APIs and CLI, and explicit error/due state. Long-running unbounded stream workers are not claimed.
- **VM-1 — Vendor Model Packs:** built-in Generic/OpenConfig plus Cisco IOS-XE, Juniper Junos, Arista EOS and Huawei VRP model packs; validated custom pack lifecycle; strict selector/path/resource allow-lists; device bindings; effective pack/hash/resource inspection. Model-pack hash is part of frozen automation/campaign evidence.
- **NA-1 — Intent / Desired-State Management:** durable DRAFT/PUBLISHED desired states, device/tag targeting, deterministic compilation through VM-1, plan/evaluate/run evidence, immutable published revisions via clone, approval-gated apply through PH-4, and reverse-order compensating rollback for earlier successful operations when a later operation fails.
- **NA-2 — Fleet Change Campaigns:** frozen fleet plan, canary/wave rollout, deterministic ordering, failure thresholds, explicit pause/resume/retry/abort, stable retry attempt identity, optional rollback-on-failure, campaign/device/model-pack drift fail-closed behavior, and approval-gated wave execution through the existing change-request workflow.
- **HA-1 — Control-plane HA & Recovery Foundation:** durable ACTIVE/DRAINING/DRAINED node lifecycle on top of PH-2 cluster heartbeats, drain-aware scheduler leadership, explicit automation admission blocking while draining, active-node readiness, recovery/DR drill evidence, and safe leadership handoff primitives. Automatic database failover is not claimed.

**Historical session-policy note (superseded by R64):** **Qualification Q-1 remains open** as `IMPLEMENTED_TESTING_DEFERRED`. Its real PostgreSQL, AlmaLinux RPM/systemd, OpenSSH/Net-SNMP, Ruff/mypy, and other service-backed gates still require actual execution. Session idle/absolute expiry remains explicitly deferred security debt.

**Release 33 consolidated source verification:** automation/repository hygiene focused **23 passed**; PH-2 **9 passed**; PH-3 **22 passed**; Q-1 **11 passed**; full repository **168 passed / 7 skipped**; legacy selftest **ALL PASS**; compileall/launcher/shell syntax **PASS**; source CR/cache/symlink offenders **0**; required executable modes **7/7 = 0755**. Ruff and mypy remain `NOT_RUN` because neither binary is available in this isolated environment and package/binary retrieval is unavailable; no lint/type-check PASS is claimed.

**Release 33 candidate artifact:** Clean Release 33 candidate `netconfig_release33_candidate_2026-09-12.zip` (SHA-256 `d03720a411b796458747f7d8976a8fa01f4f40859b5e51341ef031aaa343f538`) passed the artifact gate: ZIP CRC **PASS**; path traversal **0**; symlinks **0**; caches **0**; text CR offenders **0**; source/extracted byte identity **132/132 PASS**; payload plus each SHA/release manifest **128/128 PASS**; required executable modes **7/7 = 0755**. From the clean extraction: Release 33 focused **23 passed**, PH-2 **9 passed**, PH-3 **22 passed**, Q-1 **11 passed**, full repository **168 passed / 7 skipped** in the isolated full-suite rerun, legacy selftest **ALL PASS**, and compileall/launcher py_compile/packaging shell syntax **PASS**. A first command that chained all suites hit the execution-tool timeout after full pytest reached ~82%; that interrupted run is not counted as PASS. The same candidate full suite was then rerun alone and completed cleanly (**168 passed / 7 skipped in 22.90s**).

**Historical NEXT (Release 33):** rebuild and independently verify the formal Release 33 FULL ZIP, then execute the available Q-1 live gates and perform another roadmap/qualification review.

> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

Status vocabulary for new work: `PLANNED`, `IMPLEMENTED_TESTING_DEFERRED`, `TESTED`, `RELEASED`. Older `IMPLEMENTED` labels predate this vocabulary and should not be interpreted as live-environment qualification.

## Historical execution roadmap summary

Only the status vocabulary `PLANNED`, `IMPLEMENTED_TESTING_DEFERRED`, `TESTED`, and `RELEASED` is authoritative for current work. Historical prose later in this file is retained only for provenance.

- **Monitoring Correlation MC-1 / Release 49 — Sensor Integration Unification:** `IMPLEMENTED_TESTING_DEFERRED` — canonical Sensor snapshot drives API/WebUI health without request-time device I/O.
- **Monitoring Correlation MC-2 / Release 50 — Sensor History & State Transitions:** `IMPLEMENTED_TESTING_DEFERRED` — durable observations/transitions, threshold-aware state changes, UNKNOWN evidence semantics, restart-safe transition suppression, 30-day observation/180-day transition retention, read-only history APIs, and device transition timeline implemented in source.
- **Monitoring Correlation MC-3 / Release 51 — Normalized Operational Evidence:** `IMPLEMENTED_TESTING_DEFERRED` — normalized cross-domain event envelope, additive event-schema migration/backfill, durable Sensor-transition → Event bridge, recovery/UNKNOWN semantics, filtered/detail Event APIs, and Event detail UI with related Sensor state implemented in source.
- **Monitoring Correlation MC-4 / Release 52 — Unified Alert Plane:** `IMPLEMENTED_TESTING_DEFERRED`.
- **Monitoring Correlation MC-5 / Release 53 — Incident Evidence & Unified Timeline:** `IMPLEMENTED_TESTING_DEFERRED` — typed validated Incident references, deterministic source/receive-time timeline, normalized change/external evidence stores, retention-safe missing markers, and investigation API/CLI/Web views implemented without root-cause inference.
- **Monitoring Correlation MC-6 / Release 54 — Service & Dependency Graph:** `IMPLEMENTED_TESTING_DEFERRED` — explicit service entities and typed dependency evidence with provenance/freshness, bounded traversal, impact reuse, and VRF-scoped network overlay are implemented without causal inference or configuration authority.
- **Diagnostics D.5:** `IMPLEMENTED_TESTING_DEFERRED` — feature-complete in source.
- **Network Intelligence NI-1 through NI-4:** `IMPLEMENTED_TESTING_DEFERRED` — complete in source; representative live-device/service qualification remains outstanding.
- **Platform Hardening PH-1:** `IMPLEMENTED_TESTING_DEFERRED` — Web-console structural hardening complete in source.
- **Platform Hardening PH-2:** `IMPLEMENTED_TESTING_DEFERRED` — PostgreSQL core/distributed operation complete in source, with real service-backed qualification debt.
- **Platform Hardening PH-3:** `IMPLEMENTED_TESTING_DEFERRED` — bounded NETCONF/RESTCONF/gNMI structured adapters complete in source, with real vendor/TLS interoperability debt.
- **Platform Hardening PH-4:** `IMPLEMENTED_TESTING_DEFERRED` — structured configuration transactions complete in source.
- **Network Intelligence NI-5:** `IMPLEMENTED_TESTING_DEFERRED` — bounded streaming telemetry/time-series foundation complete in source.
- **Network Intelligence NI-6:** `IMPLEMENTED_TESTING_DEFERRED` — analytics, durable insights/jobs, Capacity/Failure Risk/Impact/Health and Network Intelligence operator workflow complete in source; live calibration/device/scale qualification remains deferred.
- **Vendor Models VM-1:** `IMPLEMENTED_TESTING_DEFERRED` — validated vendor/model packs and device bindings complete in source.
- **Network Automation NA-1:** `IMPLEMENTED_TESTING_DEFERRED` — desired-state lifecycle and compensating rollback complete in source.
- **Network Automation NA-2:** `IMPLEMENTED_TESTING_DEFERRED` — fleet campaign/canary/wave orchestration complete in source.
- **HA-1:** `IMPLEMENTED_TESTING_DEFERRED` — control-plane drain/readiness/recovery foundation complete in source.
- **Qualification Q-1:** `IMPLEMENTED_TESTING_DEFERRED` — production/runtime qualification track remains open; real PostgreSQL, AlmaLinux RPM/systemd, Ruff/mypy and other service-backed gates are not yet all executed in this environment.

**Historical session-policy note (superseded by R64):** Session idle/absolute expiry remains explicitly deferred security debt and is not part of Q-1. At this historical checkpoint, Q-2 had not yet been assigned; the current Q2 harness is implemented.

### Q-1 — Production Runtime & Service-backed Qualification — `IMPLEMENTED_TESTING_DEFERRED`

Implemented in source:

- release/version truth reconciled: Python package/project Version `2.0.0`, active RPM source Release `39`;
- configuration-aware `netconfig qualify` runtime preflight for active storage and required external executables;
- controlled PostgreSQL core backup using atomic custom-format `pg_dump`, SHA-256 sidecar, mode-0600 output and non-interactive authentication;
- controlled PostgreSQL restore drill requiring SHA-256 verification, explicit `RESTORE_DATABASE` confirmation, and a target database different from the active core database;
- PostgreSQL client passwords are delivered only through a short-lived mode-0600 `PGPASSFILE`, never argv; configured libpq SSL mode is preserved;
- recovery-safe restore CLI path does not require opening the active core database before restoring a separate drill/standby target;
- real PostgreSQL service-backed tests for two-node `FOR UPDATE SKIP LOCKED` claim exclusivity, advisory-lock leadership/release on session loss, node heartbeat visibility, SQLite-to-PostgreSQL migration/sequence repair, and pg_dump/pg_restore recovery drill;
- GitHub Actions integration tier now provisions PostgreSQL client tools and executes the Q-1 PostgreSQL live gates when CI runs;
- AlmaLinux 10 qualification harness separates non-mutating RPM build/inspection from explicit disposable-host `--install`; install requires `NETCONFIG_Q1_ALLOW_INSTALL=1`;
- RPM build no longer incorrectly invokes installed-RPM smoke before installation; installed smoke now runs the Q-1 runtime preflight and checks systemd hardening;
- backup systemd unit hardened to the same filesystem/process baseline as the Web service and documents the pre-vault PostgreSQL systemd credential;
- source qualification harness fails closed when Ruff/mypy are absent instead of reporting skipped tooling as success.

Historical Release 39 environment evidence:

- Q-1 focused offline tests: **12 passed**;
- full offline repository: **206 passed / 7 skipped / 0 failed** before final Release 39 packaging;
- the seven skips are four PostgreSQL live/backup-restore gates plus three OpenSSH/Net-SNMP protocol-service gates;
- Git index executable modes: **8/8 = 100755 PASS**;
- staged installed-filesystem systemd unit verification: **PASS**;
- runtime preflight on this Debian artifact runner: **NOT READY** because required `ssh` is absent; SQLite storage/openssl/Python checks pass and gNMI is not required when disabled;
- Ruff/mypy source gate: `NOT_RUN` / exit `2` because the pinned tools are absent and this isolated environment cannot resolve/download packages;
- PostgreSQL service-backed Q-1 gate: `NOT_RUN` / exit `2` because `pg_dump`/PostgreSQL service tooling is absent;
- AlmaLinux RPM qualification harness: `NOT_RUN` / exit `20` because the current host is Debian 13, not AlmaLinux 10. CI now contains an AlmaLinux 10 build/static qualification job, but it is not PASS until that workflow actually runs.

Q-1 remains `IMPLEMENTED_TESTING_DEFERRED`. It must not be promoted until the applicable live gates are actually executed and recorded. After Q-1 qualification, perform a new roadmap review; do not invent Q-2 automatically.

## Historical execution roadmap

The lettered Slice A-G sequence below was created for the 2026-09-07 handover as a prioritization aid. It is no longer the primary execution numbering. Current development follows named tracks and numbered track phases; the historical mapping is retained later for provenance.

**Numbering clarification:** D.5 is the standalone Diagnostics Track, not Slice E. Network Intelligence is the active product-development track. The historical Slice B work is being implemented as explicit Network Intelligence phases so completed scope is not overstated.

### Historical current — Network Intelligence Phase NI-1: VLAN-aware Endpoint Attachment Correlation — IMPLEMENTED_TESTING_DEFERRED

- Added IP-MIB `ipNetToPhysicalTable` IPv4/IPv6 neighbour collection with explicit legacy `ipNetToMediaTable` fallback provenance.
- Added Q-BRIDGE-MIB FDB collection with `dot1qVlanFdbId` mapping and bridge-port -> ifIndex resolution. VLAN is reported only when FDB-ID -> VLAN mapping is unique; shared-learning ambiguity is never guessed.
- Added additive `ip_neighbors` and `vlan_fdb` evidence tables while preserving legacy ARP/MAC views for compatibility.
- Added fleet correlation for `IP -> MAC -> VLAN -> switch/port` with evidence freshness, explicit `ATTACHED`/`AMBIGUOUS`/`TRANSIT_ONLY`/`STALE`/`UNRESOLVED` states, and confidence labels.
- LLDP/CDP-facing ports are classified as transit observations, so MACs learned on uplinks are not silently promoted to direct endpoint attachments.
- Added `endpoint:read`, `GET /api/v1/endpoints`, `netconfig endpoints`, and an authenticated Endpoints Web page.
- Offline regression: **75 passed / 3 skipped**; NI-1 focused tests: **8 passed** before final packaging; final artifact-level evidence is recorded in `TESTING.md`.
- RPM source metadata is `2.0.0-25`; no RPM build/install or representative vendor qualification is claimed.

### Historical next at that point — Network Intelligence Phase NI-2: Topology Identity & Downstream Impact — PLANNED

- Enrich topology identity with chassis-ID subtype normalization, chassis MAC, serial/system identity and LLDP system capabilities where evidence exists.
- Resolve interface identity more robustly across LLDP local-port descriptions, ifIndex/ifName/ifDescr and vendor naming variants.
- Build deterministic downstream attachment/impact traversal over managed topology edges without treating inferred identity as authoritative fact.
- Preserve explicit ambiguity and source provenance; do not collapse conflicting observations.


### Markdown-state synchronization note — 2026-09-11

Historical synchronization note: at that checkpoint the project had moved to NI-3/NI-4 planning. The current canonical header and NI-4 section below supersede it; D.5 entries remain implementation history. Current source RPM Release is `2.0.0-28`.

## Diagnostics Track

This feature track is complete in source; external qualification remains outstanding.

- **IMPLEMENTED_TESTING_DEFERRED:** D.5 Phase 4B — Incident Timeline.
- **IMPLEMENTED_TESTING_DEFERRED:** D.5 Phase 4C — Support Case Export.
- **IMPLEMENTED_TESTING_DEFERRED:** D.5 Phase 4D — Evidence / manifest signing and verification trust model.
- **IMPLEMENTED_TESTING_DEFERRED:** D.5 Phase 4E — bounded, secret-safe protocol trace capture for CLI/OpenSSH and SNMP, with future structured-provider schema.
- **IMPLEMENTED_TESTING_DEFERRED:** D.5 Phase 4F — Incident Web Console unifying lifecycle, timeline, evidence, traces, bundles and signed support-case workflow.
- **COMPLETED-IN-SOURCE — IMPLEMENTED_TESTING_DEFERRED:** D.5 closeout — opt-in bounded retention/scheduler controls implemented; offline qualification is green, while external CI/service/RPM/live-device gates remain deferred. D.5 is not the active feature track.
- **FEATURE TRACK COMPLETE:** No additional D.5 feature phase is planned before external qualification evidence. The next product-development track is VLAN-aware endpoint/topology correlation.

## Network Intelligence Track

The Network Intelligence track is complete in source through NI-4. All phases remain `IMPLEMENTED_TESTING_DEFERRED` until representative live-device/service qualification is executed.

### NI-1 — VLAN-aware Endpoint Attachment Correlation — `IMPLEMENTED_TESTING_DEFERRED`

Implemented: IP-MIB IPv4/IPv6 neighbour collection, Q-BRIDGE VLAN-aware FDB/FDB-ID resolution, bridge-port→ifIndex mapping, conservative IP→MAC→VLAN→switch→port correlation, transit suppression, staleness/ambiguity handling, and CLI/API/Web visibility.

### NI-2 — Topology Identity & Downstream Impact — `IMPLEMENTED_TESTING_DEFERRED`

Implemented: normalized LLDP/ENTITY-MIB/IF-MIB/chassis identity, managed-neighbour resolution with ambiguity fail-closed behavior, and bounded cycle-safe managed L2 downstream traversal.

### NI-3 — SNMP Traps & Dependency-aware Events — `IMPLEMENTED_TESTING_DEFERRED`

Implemented: bounded SNMP v1/v2c Trap ingestion, normalized operational events, deduplication, targeted re-poll debounce, unified syslog/SNMP event stream, and NI-2 topology-aware temporary suppression. SNMPv3 Trap authentication/privacy and INFORM acknowledgement remain fail-closed/deferred.

### NI-4 — Operational Alert & Reporting Lifecycle — `IMPLEMENTED_TESTING_DEFERRED`

Implemented: OPEN/ACKNOWLEDGED/RESOLVED operational alerts, maintenance windows, suppression provenance, durable notification queue with bounded retry/backoff, scheduled operational reports, and role-gated CLI/API/Web workflows. Notifications/lifecycle schedulers remain disabled by default unless explicitly configured.

## Platform Hardening Track

Historical A-G labels are provenance only. The canonical execution line is PH-1 → PH-2 → PH-3.

### PH-1 — Web-console Structural Hardening — `IMPLEMENTED_TESTING_DEFERRED`

**Historical session-policy note (superseded by R64):** Implemented in source: API/UI helper extraction, reduced `web.py`, per-response CSP nonces, `script-src-attr 'none'`, `style-src-attr 'none'`, inline-handler removal, style normalization, and script-context escaping regression coverage. Session idle/absolute expiry remains explicitly deferred.

### PH-2 — PostgreSQL Core & Distributed Operation — `IMPLEMENTED_TESTING_DEFERRED`

Implemented in source: explicit fail-closed PostgreSQL core backend, schema bootstrap/translation, sequence repair, cluster heartbeat, durable distributed tasks, PostgreSQL `FOR UPDATE SKIP LOCKED`, scheduler advisory locks, readiness/status, protected pre-vault database credentials, and SQLite→PostgreSQL migration tooling. SQLite remains single-node.

### PH-3 — NETCONF / RESTCONF / gNMI Structured Adapters — `IMPLEMENTED_TESTING_DEFERRED`

Implemented in source:

- NETCONF server hello/capability negotiation, fixed bounded `<get>` and `<get-config>` reads, advertised datastore awareness, confirmed-commit/rollback capability reporting, timeout/size limits, and DTD/entity-rejecting XML parsing. Base-1.1-only chunked framing remains deferred.
- RESTCONF HTTPS discovery, strict host/path/query validation, mandatory TLS verification unless an explicit lab-only environment override is set, CA-bundle support, vault-resolved mTLS material, bounded JSON/XML reads, and an internal approval-gated JSON subtree replace primitive with pre-read, post-read verification, and best-effort pre-image rollback. No generic URL/method/body passthrough is exposed through Web/API/CLI.
- gNMI Capabilities, Get, bounded ONCE Subscribe, typed paths, TLS/mTLS-capable runtime configuration, deadline/size enforcement, mode-0600 ephemeral credential config, and secret-free argv. gNMI Set remains deliberately unexposed.
- common fail-closed structured collection, explicit CLI fallback only, runtime vault credential resolution, durable audit/provenance, and metadata-only protocol trace evidence.

Offline evidence before final artifact packaging: **136 passed / 3 skipped**, focused PH-3 **22 passed**. The three skips are the existing service-backed OpenSSH, Net-SNMP, and PostgreSQL tests.

### After PH-3 — Qualification Track Q-1

The required roadmap review selected **Q-1 — Production Runtime & Service-backed Qualification**. Q-1 is implemented in source and currently `IMPLEMENTED_TESTING_DEFERRED`; its remaining live gates are listed in the canonical Q-1 section above. At this historical checkpoint, Q-2 had not yet been assigned; the current Q2 harness is implemented.

## Historical 2026-09-07 lettered handover mapping

The old A-G labels are retained only to interpret historical handover notes and patch entries; they are not the current execution sequence.
D.5 and Slice E are distinct historical entries: D.5 maps to Diagnostics; Slice E maps only to Platform Hardening / Web-console structural hardening.

| Historical label | Current track/location |
| --- | --- |
| Slice A — Qualification/release gates | Platform Hardening Track -> Qualification and release gate closure |
| Slice B — VLAN-aware endpoint/topology | Network Intelligence Track -> VLAN-aware endpoint and topology correlation |
| Slice C — SNMP traps/events | Network Intelligence Track -> SNMP traps and dependency-aware events |
| Slice D — Alert/reporting lifecycle | Network Intelligence Track -> Alert and reporting lifecycle |
| Slice D.5 — Diagnostics | Diagnostics Track |
| Slice E — Web-console hardening | Platform Hardening Track -> Web-console structural hardening |
| Slice F — PostgreSQL/distributed operation | Platform Hardening Track -> PostgreSQL core and distributed operation |
| Slice G — NETCONF/RESTCONF/gNMI | Platform Hardening Track -> Structured network protocols |

## Slice D.5 — Diagnostic & Support Bundle Framework
Status: IMPLEMENTED_TESTING_DEFERRED

Implemented initial diagnostic bundle foundation: redacted support bundle generation, manifest/checksum metadata, security redaction report, and CLI entry point (`netconfig debug collect`). Deferred: production archive retention policy, Web UI workflow, device-specific captures, and full incident bundle integration.


## 2026-09-10 — Slice D.5 Phase 2 Diagnostic Support Bundle completion update
- Added device diagnostic capture foundation (`netconfig debug device <name>`).
- Diagnostic exports remain secret-redacted and manifest/checksum validated.
- Current slice remains IMPLEMENTED_TESTING_DEFERRED until REST API, Web UI diagnostics, retention policy, and full device protocol traces are completed.


## Slice D.5 Phase 3 update (2026-09-10)
Implemented diagnostic bundle retention foundation: bundles are stored under the NetConfig state directory, can be listed and cleaned up from CLI, and continue using redaction and manifest integrity. REST API, Web UI diagnostics, trace capture, and signed bundle workflow remain deferred.


## Slice D.5 Phase 3B — Diagnostic API Foundation (2026-09-10)
- Added read-only debug bundle API foundation.
- Added debug:create and debug:read API token scopes.
- Bundle creation remains secret-redacted and audited.
- Status: IMPLEMENTED_TESTING_DEFERRED.
- Deferred: Diagnostics UI, download workflow, incident correlation, protocol trace capture.


## Slice D.5 Phase 3C — Diagnostics Web Console + Secure Download (2026-09-10)

Status: IMPLEMENTED_TESTING_DEFERRED

- Added the authenticated Diagnostics console for support-bundle list/create/download workflow.
- Added CSRF-protected browser bundle creation and traversal-safe managed-bundle download with audit evidence.
- API download authorization, incident correlation, signing and protocol traces remained later work at this point.


## D.5 Phase 3D — Enterprise Diagnostic Operations

Status: IMPLEMENTED_TESTING_DEFERRED

Added secure debug bundle download API foundation, debug:download scope, RBAC/audit integration. Deferred: incident workflow, signed manifests, retention scheduler UI.


## Slice D.5 Phase 4A — Incident Model Foundation (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added durable `incidents` and `incident_bundles` state with additive SQLite schema creation.
- Added human-readable `INC-YYYY-NNNNNN` IDs, LOW/MEDIUM/HIGH/CRITICAL severity, OPEN/INVESTIGATING/RESOLVED/CLOSED lifecycle, bounded title/description/tags, update metadata, closure metadata, and explicit reopen semantics.
- Added audited CLI create/list/show/update/status/link-bundle/unlink-bundle operations.
- Added scoped JSON API foundation: `incident:read` and operator-or-higher `incident:write`, including create, read, status transition, and diagnostic-bundle link operations.
- Repaired the Phase 3D scope registry so `debug:download` and `debug:admin` are actually creatable by the API-token CLI.
- Kept incident timeline/event correlation, case export, signed manifests, protocol traces, and Incident Web UI out of 4A; those remain Phase 4B+ work.
**Historical session-policy note (superseded by R64):** - Console session idle/absolute expiry remains deliberately deferred and unchanged.

At Phase 4A completion, the next phase was **D.5 Phase 4B — Incident Timeline**; it is now implemented below.


## Slice D.5 Phase 4B — Incident Timeline (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added additive `incident_evidence_links` reference table; it stores only incident/source pointers and bounded link metadata, never copied syslog/audit/compliance/config payloads.
- Added evidence sources: `audit`, `syslog`, `collection`, `compliance`, and immutable `drift` references. Existing incident-bundle links and incident-native audit events are rendered into the same timeline.
- Drift evidence pins the baseline/current archived configuration stamps at link time so later collection cannot rewrite the historical comparison.
- Timeline dereferences authoritative records at read time. Retained links whose source has later been pruned/deleted remain visible as unavailable references instead of silently disappearing.
- Added CLI evidence/timeline operations and scoped REST timeline/evidence endpoints under the existing `incident:read` / operator-or-higher `incident:write` boundary.
**Historical session-policy note (superseded by R64):** - Case export, evidence signing, protocol trace capture, and Incident Web UI remain separate Phase 4C+ work. Console session idle/absolute expiry remains deliberately deferred.

At Phase 4B completion, the next phase was **D.5 Phase 4C — Support Case Export**; it is now implemented below.


## Slice D.5 Phase 4C — Support Case Export (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added managed `case-exports/` storage and additive `incident_case_exports` metadata with export key, filename, creator/time, reason, included/missing bundle indexes, archive size and SHA-256.
- Added bounded case-package generation containing `case.json`, `evidence-links.json`, `timeline-references.json`, selected linked diagnostic bundles, `README.txt`, `manifest.json`, and `manifest.sha256`.
- External audit/syslog/compliance/config bodies are not exported into case indexes. Timeline output is reduced to provenance/reference fields; diagnostic bundles are embedded as opaque byte-for-byte files rather than extracted or rewritten.
- Added dedicated `incident:export` bearer scope requiring operator-or-higher role, plus CLI `incident export-case|exports` and REST create/list/download workflow.
- Export creation/download is audited against the Incident. Explicitly requested unlinked/missing bundles fail closed; default exports preserve missing linked bundles as metadata instead of fabricating replacement evidence.
- Case export limits are 32 bundles / 512 MiB aggregate diagnostic-bundle input. Free-text case metadata applies credential-assignment redaction before export.
- At Phase 4C completion, SHA-256 integrity was implemented while cryptographic authenticity remained for Phase 4D; Phase 4D is now implemented below. Protocol trace capture remains Phase 4E and Incident Web Console remains Phase 4F.
**Historical session-policy note (superseded by R64):** - Console session idle/absolute expiry remains deliberately deferred and unchanged.

Historical Phase 4C next step was **D.5 Phase 4D — Evidence / Manifest Signing**; that phase is now implemented below.


## Slice D.5 Phase 4D — Evidence / Manifest Signing (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added fixed-function Ed25519 signing through the system OpenSSL binary without adding a Python crypto dependency or exposing a generic shell/signer command surface.
- Private signing keys remain external to NetConfig state. Resolution prefers systemd `$CREDENTIALS_DIRECTORY/evidence-signing-key.pem`, then `NETCONFIG_EVIDENCE_SIGNING_KEY_FILE`; key files must be regular non-symlink files with no group/world permission bits.
- Diagnostic bundles and support-case exports auto-sign when a valid signer is configured. `--require-signature`, `NETCONFIG_EVIDENCE_SIGNING_REQUIRED=1`, or the corresponding setting makes creation fail closed if signing is unavailable.
- Signed archives include the public key and signature metadata, while the private key is never embedded. Verification recomputes the manifest SHA-256 and every payload size/hash before validating the Ed25519 signature.
- Authentication trust is independent of the embedded key: SHA-256 SPKI fingerprint pins may be supplied by CLI, settings, or `NETCONFIG_EVIDENCE_TRUSTED_FINGERPRINTS`; multiple pins support planned key rotation.
- Support-case export records persist signature state/algorithm/fingerprint via additive SQLite columns. Existing Phase 4C unsigned records remain compatible.
- Added CLI `incident verify-export`, `debug verify`, `debug signing-status`, API case-export verify and debug signing/verify surfaces, plus audit evidence for verification and signature failures.
- Signed case download still enforces the durable outer archive size/SHA-256 and additionally verifies the inner signature; configured trust pins fail closed on signer mismatch.
**Historical session-policy note (superseded by R64):** - Phase 4E protocol trace capture and Phase 4F Incident Web Console remain separate. Session idle/absolute expiry remains deliberately deferred.

Next: **D.5 Phase 4E — Protocol Trace Capture**.


## Slice D.5 Phase 4E — Protocol Trace Capture (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added additive `protocol_trace_sessions` and `protocol_trace_events` tables with explicit TTL, status, event budget and metadata-byte budget.
- Implemented `ProtocolTraceStore` with explicit start/stop/list/events lifecycle, audit evidence and optional automatic Incident evidence linkage.
- CLI/OpenSSH capture records connect/command metadata, result, duration and byte counts only. Sensitive commands are replaced by a constant marker before persistence; raw command secrets and terminal output are not trace evidence.
- SNMP capture is context-local and records target/port/attempt, duration and request/response byte counts at the UDP exchange boundary without recording BER packet bodies, community strings or v3 secrets.
- Incident timeline can resolve `protocol_trace` evidence; case exports include sanitized `protocol-traces.json`; diagnostic support bundles include bounded recent trace metadata.
- Added CLI `trace start|list|show|events|stop` and REST `/api/v1/traces` read/capture lifecycle using `trace:read` and role-gated `trace:capture`.
- Historical Phase 4E trace schema anticipated NETCONF/RESTCONF. PH-3 now implements NETCONF/RESTCONF/gNMI metadata trace providers while retaining the same evidence budgets.
- Offline regression: **59 passed / 3 skipped**; Phase 4E focused tests: **10 passed**; legacy selftest **ALL PASS**; compileall/launcher/package-shell syntax **PASS**. Ruff/mypy remain NOT RUN in this environment.

Next: **D.5 Phase 4F — Incident Web Console**.


## Slice D.5 Phase 4F — Incident Web Console (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added `/incidents` register/filter UI and `/incident?ref=...` detail UI to the authenticated console.
- Viewer is read-only. Operator/approver/admin can create/edit Incidents, execute server-validated lifecycle transitions, link/unlink diagnostic bundles and reference-only evidence, and start/stop bounded CLI/SNMP traces.
- The detail view unifies Incident metadata, Phase 4B timeline/evidence, Phase 4E trace session/events, diagnostic bundles, and Phase 4C/4D support-case create/verify/download operations.
- All browser mutations retain CSRF checks. Case downloads call the existing integrity/signature verification path before chunked streaming.
- Rendering escapes Incident-controlled title/description/tags/evidence text. Cross-Incident trace stop is rejected.
- No new database schema or parallel Incident data model was introduced. Existing Incident/trace/export services remain authoritative.
- Offline regression after implementation: **64 passed / 3 skipped**; Phase 4F focused Web Console tests: **5 passed**; legacy selftest **ALL PASS**; compileall/launcher/package-shell checks **PASS**.

Next: **D.5 Closeout / Diagnostic Qualification Review**.


## D.5 Closeout / Diagnostic Qualification Review (2026-09-11)

Status: **IMPLEMENTED_TESTING_DEFERRED**

- Added `diagnostic_maintenance.py` and opt-in background scheduling (`diagnostic_maintenance_interval`, default `0`).
- Added `debug_bundle_keep` (default `10`), `case_export_retention_days` (default `0`), and `protocol_trace_retention_days` (default `0`).
- Case-export cleanup preserves durable export metadata so Incident history shows an unavailable historical export instead of erasing the record.
- Protocol-trace cleanup is intentionally limited to inactive traces with no Incident linkage; Incident evidence is not automatically destroyed by generic retention.
- Added `netconfig debug maintenance` for explicit one-shot maintenance and Monitoring settings for the scheduler/policies.
- Offline closeout result: **67 passed / 3 skipped**, focused closeout **3 passed**, legacy selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**, CR offenders **0**.
- Ruff/mypy, service-backed OpenSSH/Net-SNMP/PostgreSQL integration, AlmaLinux RPM build/install/systemd runtime, and representative live-device qualification remain **NOT RUN / DEFERRED** in this environment. Therefore D.5 remains `IMPLEMENTED_TESTING_DEFERRED`; feature completion is not equivalent to release qualification.
- Next product-development track: **VLAN-aware endpoint and topology correlation**.

## Network Intelligence progression update — 2026-09-11

### Historical current — NI-2: Topology Identity & Downstream Impact — IMPLEMENTED_TESTING_DEFERRED
- Normalize local LLDP chassis identity, ENTITY-MIB chassis serial/model/name and IF-MIB ifName/ifDescr/ifAlias/physical-address evidence.
- Resolve managed neighbours only when normalized identity evidence uniquely identifies one inventory device; contradictory/non-unique evidence remains `AMBIGUOUS`.
- Provide bounded, cycle-safe downstream traversal over resolved managed L2 adjacency, with optional first-hop root-port scoping in CLI/Web.
- Expose normalized identity and impact through CLI, `topology:read` REST endpoints, and the Topology Web console.
- Offline regression: **83 passed / 3 skipped**; focused NI-2 **8 passed** before final packaging. RPM source metadata: `2.0.0-26`.

### Historical next at that point — NI-3: SNMP Traps & Dependency-aware Events — PLANNED
- Bounded trap receiver for linkDown/linkUp, coldStart/warmStart and authenticationFailure.
- Strict source/device correlation, deduplication and debounce.
- Trigger targeted re-polls rather than fleet-wide polling.
- Merge trap, syslog and poll evidence into one operational event timeline.
- Use resolved topology identity/adjacency for dependency-aware downstream suppression while preserving ambiguity/fail-closed behavior.

## Network Intelligence NI-3 — SNMP Traps & Dependency-aware Events

### Historical current — NI-3 — IMPLEMENTED_TESTING_DEFERRED
- bounded UDP SNMP v1/v2c Trap receiver; default non-privileged port 5162 with external udp/162 forwarding when required
- SNMPv3 traps fail closed until an authenticated USM receiver is implemented; INFORM fails closed because acknowledgements are not implemented
- normalized coldStart/warmStart/linkDown/linkUp/authFailure plus enterprise trap OID preservation
- durable unified operational event stream for traps, syslog and SNMP reachability transitions
- bounded deduplication, targeted SNMP re-poll debounce, dependency suppression TTL
- suppression follows only NI-2 resolved managed-L2 adjacency and never ambiguous/unmanaged edges
- CLI `netconfig events`, Web Events page, and `GET /api/v1/events` with `events:read`
- offline evidence: **91 passed / 3 skipped**; focused NI-3 **8 passed** before packaging
- RPM source metadata: `2.0.0-27`; live Net-SNMP/vendor/RPM qualification remains deferred

### Historical next at that point — NI-4: Operational Alert & Reporting Lifecycle — PLANNED
- acknowledgement/resolution lifecycle, maintenance windows, notification retry/backoff, scheduled reporting, and bounded archive/search workflows


## Network Intelligence NI-4 — Operational Alert & Reporting Lifecycle

### Historical current — NI-4 — IMPLEMENTED_TESTING_DEFERRED
- Promote unsuppressed NI-3 events at/above a configurable severity threshold into a durable operational alert lifecycle.
- Lifecycle states: `OPEN`, `ACKNOWLEDGED`, `RESOLVED`; acknowledge/resolve are role-gated and audited.
- Device-scoped or fleet-wide maintenance windows suppress alert promotion while retaining the authoritative operational event and a durable maintenance-window reference.
- Optional SMTP alert/report delivery uses a durable queue with bounded attempts and exponential backoff; notification worker is opt-in (`operational_lifecycle_interval=0` by default).
- Scheduled operational reports persist run metadata and bounded aggregate summaries over events/alerts/suppressions; no raw trap/community/secret material is copied.
- CLI `netconfig alerts`, scoped REST (`alerts:read/write`, `reports:read/write`) and authenticated `/op-alerts` Web UI are implemented.
- Existing monitor-rule alerts remain a separate compatibility subsystem; NI-4 does not silently migrate or reinterpret them.
- Offline evidence: **99 passed / 3 skipped**; focused NI-4 **8 passed**; legacy selftest **ALL PASS**.
- RPM source metadata: `2.0.0-28`; live SMTP, service-backed integration, representative vendor trap and RPM/systemd qualification remain deferred.

### Historical next at that point — Platform Hardening PH-1: Web-console Structural Hardening — PLANNED
This is the modern continuation of historical Slice E. Decompose the monolithic Web console/server routing, reduce inline UI coupling, tighten CSP-compatible rendering and preserve all existing RBAC/CSRF/API/session truth boundaries. Session idle/absolute expiry remains separately deferred unless explicitly selected.

**Network Intelligence feature track status:** NI-1 through NI-4 are complete in source. External/live qualification remains outstanding and prevents promotion to `TESTED`/`RELEASED`.

## Platform Hardening PH-1 — Web-console Structural Hardening (2026-09-11)

### Historical PH-1 completion — IMPLEMENTED_TESTING_DEFERRED

- Extracted Bearer API routing from `web.py` into `web_api.py` and UI assets/render helpers into `web_ui.py`; `web.py` is now below the PH-1 structural gate of 4,000 lines / 240 KB.
- Enforced per-response CSP nonces for first-party script/style blocks. `script-src-attr 'none'` and `style-src-attr 'none'` are enforced; rendered `style=` attributes are normalized to deterministic nonce-authorized utility classes.
- Removed HTML inline event handlers and replaced destructive-action confirmations with delegated `data-confirm` handling.
- Hardened script-context rendering for dynamic device names and removed secret-name `innerHTML` rendering.
- Existing URL paths, API contract, RBAC, CSRF, session semantics and session-expiry deferral are preserved.
- Verification: source regression **105 passed / 3 skipped**; PH-1 focused **6 passed**; legacy selftest **ALL PASS**; compileall/launcher/package shell syntax **PASS**. Live browser matrix/RPM/service-backed qualification remains deferred.

### Historical next at PH-1 completion — PH-2 PostgreSQL Core & Distributed Operation

Move additional core state behind the storage boundary only with explicit multi-process semantics; add distributed job ownership/leases, duplicate-work prevention and failover tests before any HA claim.

## Platform Hardening PH-2 — PostgreSQL Core & Distributed Operation — HISTORICAL COMPLETION

State: `IMPLEMENTED_TESTING_DEFERRED`.

Implemented in source: optional fail-closed PostgreSQL core database, cross-dialect schema bootstrap/compatibility, schema-revision readiness, protected pre-vault DB credentials, cluster node heartbeat, PostgreSQL advisory-lock singleton schedulers, durable distributed task queue with `FOR UPDATE SKIP LOCKED`, and fail-closed SQLite→PostgreSQL migration tooling. SQLite remains the default single-node development backend.

External qualification still required before `TESTED`/`RELEASED`: real PostgreSQL service and migration drill, concurrent multi-node claims, advisory-lock leader failover, HA/connection-loss behavior, backup/restore/PITR, packaged psycopg and AlmaLinux RPM/systemd deployment, and measured scale.

## Platform Hardening PH-3 — NETCONF / RESTCONF / gNMI Structured Adapters — HISTORICAL COMPLETION

State: `IMPLEMENTED_TESTING_DEFERRED`. Historical mapping: Slice G.

PH-3 now implements the full offline structured-adapter contract described above rather than the earlier read-only MVP. Network configuration mutation remains constrained: generic NETCONF RPC, generic RESTCONF URL/method/body forwarding, and gNMI Set are not exposed. The only structured write primitive currently present is an internal approval-gated RESTCONF JSON subtree replacement with mandatory pre-read, caller-supplied post-read verification, and best-effort pre-image rollback.

Current offline evidence before final packaging: **136 passed / 3 skipped**; focused PH-3 **22 passed**. Live structured-protocol vendor validation, TLS/mTLS interoperability, service-backed PostgreSQL/OpenSSH/Net-SNMP, packaged `gnmic`, AlmaLinux RPM/systemd, Ruff/mypy, scale/failure, and backup/restore/PITR remain deferred.

Clean candidate `netconfig_platform_hardening_ph3_candidate_completed_2026-09-12.zip` (SHA-256 `ea4c2f56f277e76ab85f49b0647269799002d00d5ee79fedd5f6f0fa84450136`) passed system-unzip validation: **118/118** source byte identity; **114/114** entries in `RELEASE_MANIFEST.json` and each of the three SHA manifests; ZIP CRC **PASS**; traversal **0**; symlinks **0**; caches **0**; CR offenders **0**; hidden control paths **3/3 exact**; required executable modes **4/4 = 0755**; extracted focused PH-3 **22 passed**; extracted full regression **136 passed / 3 skipped**; legacy selftest **ALL PASS**; compileall/launcher py_compile/packaging shell syntax **PASS**. The direct RPM helper exits `2` only because `rpmbuild` is unavailable.

### Historical next action after PH-3 — Roadmap / Qualification Review

That review was completed on 2026-09-12 and selected **Qualification Track Q-1 — Production Runtime & Service-backed Qualification**. Q-1 is now the current track; this PH-3 next-action text is chronology only.


# Canonical Architecture Split — PH vs NI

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

Status: `IMPLEMENTED_TESTING_DEFERRED` — delivered through NA-1 / NA-2 and retained here as historical architecture naming

Scope:

- Desired state model
- Current vs desired comparison
- Drift detection
- Change plan generation
- Intent validation
- Approval workflow integration
- Remediation through PH-4 transaction engine

### PH-6 — Distributed Execution / HA

Status: `IMPLEMENTED_TESTING_DEFERRED` — delivered through HA-1 / distributed task foundations and retained here as historical architecture naming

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

Implemented milestones:

- NI-6.1 Analytics Engine Foundation — `IMPLEMENTED_TESTING_DEFERRED`
- NI-6.2 Insight Model — `IMPLEMENTED_TESTING_DEFERRED`
- NI-6.3 Capacity Analytics — `IMPLEMENTED_TESTING_DEFERRED`
- NI-6.4 Failure Risk Foundation — `IMPLEMENTED_TESTING_DEFERRED`
- NI-6.5 Impact Simulation — `IMPLEMENTED_TESTING_DEFERRED`
- NI-6.6 Health Dashboard — `IMPLEMENTED_TESTING_DEFERRED`
- NI-6 Enterprise Operations & Qualification Hardening — `IMPLEMENTED_TESTING_DEFERRED`

Enterprise operations hardening adds durable `network_insights` / `analytics_jobs`, Manager → API → UI integration, `analytics:read` / `analytics:write` RBAC scopes, insight acknowledgement/resolution/expiry, filter/search, affected-object/evidence drill-down, managed directional impact simulation, and the Operations → Network Intelligence dashboard. Analytics remains evidence-only and does not execute remediation; configuration action must use the existing approved Structured Changes / Desired State / Campaign plane.

Offline source evidence after hardening: **204 passed / 7 skipped / 0 failed**, selftest **ALL PASS**, compileall/launcher/package-shell syntax **PASS**. Q-1/Ruff and live PostgreSQL/protocol/vendor/scale gates remain `NOT_RUN`/deferred.

Scope retained for future expansion after Release 40: production threshold calibration, richer routing-table/FIB ingestion, and live scale/vendor qualification. L3/VRF path analytics and route-dependency simulation are implemented by NI-7.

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


## Release 37 — RPM Installation Hardening — `IMPLEMENTED_TESTING_DEFERRED`

At the historical Release 37 checkpoint, the package identity was `2.0.0-37`, aligned with that NI-6 source baseline. Canonical production installation targets AlmaLinux 10 and uses the RPM lifecycle (`build-rpm.sh` -> `inspect-rpm.sh` -> `install-rpm.sh` -> explicit first-admin bootstrap -> systemd enable/start -> installed smoke). Source-side regression and packaging-script checks pass; the real AlmaLinux 10 RPM build/install/restart gate remains `NOT_RUN` until executed on suitable infrastructure.

## 2026-09-23 — R51-HF1 pre-MC4 compatibility overlay

Historical R51-HF1 status was `IMPLEMENTED_TESTING_DEFERRED` and did not itself advance the roadmap. That statement is superseded by Release 52, where MC-4 is now implemented as `IMPLEMENTED_TESTING_DEFERRED`.

Implemented before MC-4: Net-SNMP-compatible standard SNMPv3 AES-192/AES-256 key extension with explicit Cisco/Reeder compatibility modes; same-process Vault unlock for topology discovery; topology graph nodes for every managed inventory device even without LLDP/CDP; persisted FDB/MAC evidence as non-authoritative `INFERRED` paths; and an interactive drag/pan/zoom Topology Web canvas whose layout is browser-local presentation state only. Graph/API/UI reuse persisted evidence and add no device I/O. Live FortiGate/vendor qualification remains deferred.

## Release 61 — Scale & Performance Qualification

Status: `IMPLEMENTED_TESTING_DEFERRED`

R61 implements the approved production-readiness scale/performance framework. It measures the existing product rather than adding features. Production capacity requires live evidence; local synthetic benchmarks are comparative only. MC-10 hard bounds must remain enforced under overload. MC-11 remains the final MC slice. After R61 closeout, the next approved roadmap item is R62 PostgreSQL / Concurrency / Recovery Hardening; R62 is not part of R61.

**R61 clean-extract qualification (2026-09-24):** the provisional source artifact was extracted with system `unzip` and reproduced **435 collected / 427 passed / 8 skipped / 0 failed** across the deterministic five-way bounded partition; R61 focused coverage is **17/17 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/R61 `py_compile`, packaging/tool shell syntax, and legacy selftest are PASS. The clean extract rebuilt the offline helper RPM twice byte-identically; both builds are byte-identical to the source-tree RPM and pass the independent verifier. RPM SHA-256 remains `c1458d97a19ce0390f0c6f42384c652eed1704c47f57f41e11f0c95a11d2ed5b`. This is local/offline artifact evidence only and does not establish production capacity.

## R62 — PostgreSQL / Concurrency / Recovery Hardening

Status: `IMPLEMENTED_TESTING_DEFERRED`

R62 hardens PostgreSQL transaction concurrency, retry/rollback boundaries, connection-loss recovery, MC-10 advisory locking qualification, MC-11 planning persistence concurrency, external-evidence idempotency concurrency, Structured Change/operator concurrency, and database restart/network interruption qualification. SQLite remains development/small-lab support. Live PostgreSQL qualification remains distinct from local regression. Next approved track: R63 HA / Failure-Domain Engineering.

### R62 source/offline qualification truth — 2026-09-24

- Repository: **453 collected / 442 PASS / 11 SKIP / 0 FAIL**.
- R62 focused: **15/15 PASS**. MC-11 authority regression: **12/12 PASS**.
- Compileall, launcher/R62 py_compile, packaging/hook shell syntax, and legacy selftest: **PASS**.
- Initial R62 campaign on this runner: **3 LOCAL_REGRESSION PASS / 0 FAIL / 12 BLOCKED_ENVIRONMENT / 0 NOT_RUN / 0 LIVE_POSTGRESQL PASS**. Production PostgreSQL claim remains false.
- Offline helper RPM: **99 payload files**, two source-tree rebuilds byte-identical, independent verifier PASS, SHA-256 `c47c4a7a1a8e2c26e86d7f5135965df3beced8fa38e593c7de8df457721edc1b`. This is not canonical live PostgreSQL/AlmaLinux evidence.
- Initial evidence bundle SHA-256: `b723e441bc309bdee8a142071f5e13271ce39c50cfd739728b7e2dccd2e60f4a`.

### R62 verified clean-extract truth

Provisional system-unzip clean extraction reproduced **453 collected / 442 PASS / 11 SKIP / 0 FAIL**; R62 focused **15/15 PASS**, MC-11 focused **12/12 PASS**, compileall/py_compile/shell/selftest PASS. Two clean-extract helper RPM rebuilds were byte-identical to the source-tree helper RPM and independently verified. Final frozen-artifact revalidation is performed after this documentation sync.


## R62.1 corrective hotfix

R62.1 is an in-track corrective hotfix, not a new roadmap slice. Its security fixes remain retained under the now-active R63 baseline. The hotfix did not change MC-11 or PostgreSQL authority boundaries.


## R63 — HA / Failure-Domain Engineering

Status: `IMPLEMENTED_TESTING_DEFERRED`. R63 implements HA-capable coordination and failure-domain safety while keeping production HA claims gated on real multi-node evidence. PostgreSQL advisory ownership is session-generation-aware, every singleton scheduler revalidates leadership per pass, node identity is fenced, and distributed work uses claim token/generation/lease fencing with `RECOVERY_REQUIRED` on expiry. Only replay-safe tasks can be explicitly requeued; unknown device/network side effects are never automatically replayed. PostgreSQL primary failover remains external/operator-managed. R64 Security Hardening & Independent Abuse Testing followed R63 and is now implemented with live qualification deferred.

## R63 verified clean-extract truth — 2026-09-24

The provisional source archive was extracted with system `unzip` and reproduced **477 collected / 463 passed / 14 skipped / 0 failed**. R63 focused coverage is **16/16 PASS** and retained MC-11 authority coverage is **12/12 PASS**. `compileall`, launcher/qualification `py_compile`, packaging/qualification/tool shell syntax, and legacy selftest are PASS. The provisional structural gate is **348 entries / 0 duplicates / 0 unsafe paths / 0 symlinks / CRC PASS / 348/348 byte+mode parity / 346/346 R63 source manifest / 347/347 whole-tree SHA256SUMS / 26/26 executable modes**. Two clean-extract helper RPM rebuilds are byte-identical to each other and to the source-tree RPM; independent verification passes. RPM SHA-256 is `1e2a40476c212d2ffe410d51ef1cd9b2fac3051fc96bf30789539be5bca4b60d`. This is local/offline artifact evidence only; live HA remains deferred.

## R67 implementation boundary — 2026-09-24

Status: `IMPLEMENTED_TESTING_DEFERRED`. R67 is feature-frozen release engineering. It adds exact-candidate qualification, synchronized release metadata, SPDX 2.3 source SBOM, local full-artifact gates and twelve mandatory `LIVE_RC` gates. R67 cannot promote `RELEASED`; R68 remains the explicit v2 production release decision. Any candidate change invalidates prior R67 live evidence.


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
