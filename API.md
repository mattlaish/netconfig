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

New authenticated Web-only /email-action GET (inert review page) and POST review/confirm; existing /notification-policy adds escalation_review, scoped rotation_review, incomplete_observation and revoke_email_actions; no new REST API or anonymous mutation. Existing CSRF/role policy. See DEVELOPMENT.md.

---

# 2026-12-10 development checkpoint — original PARITY-04 scoped Stop-check and Site availability

Sole exact direct parent: 774-file Central-Stop-Check SHA-256 `5b9c79bcd6565666ecc5ce3f374745c7bb2a09af14b676b4f563944e7ce5db32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed exact acquisition Sensor/Group local SQLite Stop-check, existing Device hold preserved, paired HTTP/TLS, independent scheduled jobs, shared claim/drain, explicit batch cancellation/expiry, current Paused/fresh-after-hold and continuity break. Fresh canonical Site projection captures separate authenticated-path Site SLA evidence pinned to existing pending sample/roster/pairing, bounded agreeing-pair seven-day current-scope HTML availability/coverage and per-Sensor targets, optional UTC+8 weekday business hours. No prior-source credit, no silent history reconstruction, no new remote authority. See `PARITY04_SCOPED_STOP_SITE_AVAILABILITY.md` for exact limits and actual changes. New scope is exact acquisition snapshot (128 jobs); all-Service manual path conservatively refuses held acquisition. Site report is current materialized Sensor scope, 32 Sensors/24,000 rows, not full Site denominator/historical roster/business-service SLA. No independent pause/dependency exclusion, no remote/distributed Stop-check closure, no new Site archive/calendar/target or PARITY-05 expansion. All original 160/15/11 requirements, formal register, historical sections, prior residuals and acceptance retained. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual device, SMTP, native PostgreSQL, live deployment, Git, product version, new stage or RPM. Matching installer NOT_BUILT. Exact current source/clean-extract receipts detached; historical counts not new credit. Preserve prior missing early ~540 MB archive flag.

---

# 2026-12-10 development checkpoint — PARITY-04 notification-only pause and interval reporting

Exact sole 766-file Reliability-Continuity-Group-Delivery parent `0f84c536d999113ef228907a3bad0ba7a174aa5c605ef61e01385bae1a67feca`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed central Sensor/Device/Group Notification-only holds (5/60/1440 minutes, explicit resume, expiry, reason, operator and recorded history), existing CAS delivery deferral, observed dependency phase audit, optional daily state interval evidence, current UTC+8 weekday business-hour evaluation and incomplete observed Down list. See `PARITY04_PAUSE_INTERVAL_REPORTING.md` and `CURRENT-STATUS.md`. No full Stop-check, independent pause/dependency SLA exclusion, Site/business-service SLA, historical group/calendar/target contracts or scheduled report closure. PARITY-05 independent policies, escalation, on-call and actual delivery remain not started except existing prerequisites. Original 160/15/11 requirements, register, historical sections, all prior residuals and acceptance retained; R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Selected worktree 101 PASS (10 new); exact clean-extract evidence detached. Native 0/16 NOT_RUN, full regression NOT_RUN; all four release flags false. No real equipment, SMTP, native migration, Git, deployment, product version, new stage or RPM. No matching installer.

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

**Inherited fixture correction:** broader R8 regression reproduced `test_site_tick_cancels_active_workers` failure on the exact 719-file parent. Test-only configuration/request fixture now supplies the existing Collector site identity before exercising unchanged writer HOLD cancellation and transport denial. Original failed logs retained; no runtime weakening or scope expansion.

## 2026-12-10 — SITE-04 R8 independent pre-commit exclusion and admission prerequisites

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Sole exact parent 719-file Cross-Host-Retirement SHA-256 `747a6187c774b76516c94b25c1fd1645fe3a11886dac31e7bd6a703baf3031df`. Explicit source/tests/docs/complete-source approval only. All six R6/R8 approvals, original 160 capabilities, 15 groups, 11 phases including gate, acceptance and known defects preserved. R1/R2 retained; R3/R4/R5/R7 PARTIAL; R6/R8 OPEN; SITE-05 NOT_STARTED. Native 0/16 PASS / NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. Original SITE-04 「隔離子網可收集，憑證限站點與設備範圍。」 NOT_QUALIFIED.

- `r8_precommit` applies existing endpoint HOLD/markers and independent create-only gateway deny against exact approved successor and live protected **predecessor**, before commit. Exact per-inventory fresh receipts are required for typed publication; strict independently enrolled profile also requires existing typed BMC off observation and refuses opaque downgrade. Existing publisher CAS, pending reconciliation and transfer bind approved precommit digest, no new remote key or writer authority. Existing opaque historical publication remains supported outside strict profile. New-boot deny-only replay using durable original intent and optional source-only systemd early boot + NetworkManager startup dependency; same boot uncertainty remains read-only HOLD. Existing postcommit gateway adopts exact pre-applied deny; read-only postcommit participant checks and custodian prerequisite review bind fresh observations to exact current committed record. All authority flags false.
- See `SITE04_R8_PRECOMMIT_EXCLUSION.md` for detailed interface, limitations, trust boundary and remaining functional scope. Final new-only pre-freeze 40 PASS including actual loopback mTLS, protected filesystem and command doubles; earlier incomplete/failing logs preserved. Exact frozen source and clean-extract actual selected tests in detached verification. Native nft/packet/boot/cluster/DB/device qualification and full-product regression NOT_RUN. No claim of continuous fencing or real machine attestation, device credential revocation, full physical inventory, direct DB/storage/unmanaged writer exclusion, startup/rejoin or independent-primary recovery. Manager external-profile block unchanged. No new stage, schema, product version, dependency, live operation or deployment. Historical contents retained verbatim below.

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

No new REST endpoint, request field, assignment capability or result admission. Offline Python CLI emits a bounded JSON report only; it is not a trusted Collector envelope.

---

## SITE-04 continuation — Hardware FIB Evidence & Multi-Vendor Adapter Expansion (2026-12-08)

**Current development baseline: Hardware-FIB-MultiVendor; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Vendor-FIB-Cisco-CEF SHA-256 `4c5305f5ed852c36586089fc62c92597b8730b7f51c70fb6ae61d538e7841608`; all six detached parent checks and 582/582 parent manifest size/hash/mode verified. All prior sections below are historical. No version increment, schema migration, Git, RPM build, deployment or release approval. Historical embedded RPM and release manifests remain unchanged; detached candidate manifests govern this source.

New default-off `NETCONFIG_SITE04_FIB_RESOURCES=1` enables vendor-bound `route_fib_resources` in existing mapped authenticated SNMPv3 route jobs after `snmp_fib_resources=1` capability negotiation. Cached sysObjectID selects Cisco or Arista; live sysObjectID must agree with assigned vendor. Fixed read-only columns, no arbitrary commands, no credential fields. Old agents receive ordinary route assignments. The HMAC assignment identity binds configured adapter; disabling/changing it retires old evidence after the next admitted dispatch. Existing independent Cisco CEF switch remains supported. Cisco TCAM and Arista FIB summary/hardware capacity are aggregate observations, **not per-prefix hardware-install or actual ECMP evidence**. Hardware resource context identifies observed SNMP view only, not VRF attribution. No summation or inferred association to RIB or leaked prefixes. Other vendors, including Aruba/Fortinet, remain deferred. SITE-04 remains PARTIAL. Do not start SITE-05. Preserve all 160 capabilities, 15 groups, 11 phases/gate and original acceptance criteria. Native PG, actual equipment, scale, HA, AlmaLinux, full regression, RPM build/upgrade remain NOT_RUN. Prior NetFlow and central MAC defects not retested.

Existing assignment GET capability `snmp_fib_resources=1`; optional `route_fib_resources` value `cisco` or `arista` only for mapped route jobs. `fib_resources` proof contains exact vendor, sysobjectid and fixed-order tables of adapter/state/rows. Ingestion checks vendor against assignment and revalidates indices/types/row budgets; existing chunked envelope and history API. `/site-snmp-history` graph includes `fib_resource_rows`, `fib_resource_coverage`, and per-view `fib_resource_states`.

---

## SITE-04 continuation — Vendor FIB Adapter (Cisco CEF), 2026-12-08

**Current development baseline: Vendor-FIB-Cisco-CEF; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent PGVRF-Metrics-RT-Policy SHA-256 `850f351dcd36dbc00d7b51635de03abc8f70db4de7267f4afe067f77eec5033a`. Parent ZIP verified; detached parent per-file manifest not provided. Historical release metadata and bundled historical RPM are unchanged and are not this candidate. The current detached candidate manifest and SHA256SUMS govern this development source. No version increment, Git, RPM build, deployment, new schema or release approval.

Existing assignment endpoint adds optional `snmp_route_fib=1` query negotiation, with `route_fib:true` on eligible existing `routes` jobs only. No new endpoint or write privilege. Controller authorization is default OFF and bound into assignment identity. Result extension `evidence.vendor_fib` is accepted only on a currently authorized mapped SNMPv3 routes job; exact fields `adapter`, `state`, `rows`, `sysobjectid`. Adapter `cisco_cef_path_v1`; state `observed` or `unavailable`; unavailable has empty rows and empty sysobjectid, never authoritative absence. Legacy collectors receive no new assignment field. Historical graph adds `vendor_fib_rows`, `vendor_fib_coverage` and per-view `vendor_fib_state`/`vendor_fib_count`; evidence contains observed context, not native VRF identity. Max 32 rows/view, 2048 graph rows, existing envelope and graph byte limits. No secret exposure, route-write API, ASIC or forwarding verdict.

---

## SITE-04 continuation — PostgreSQL VRF Admission, Route Metrics & RT Policy (2026-12-08)

**Current development baseline: PGVRF-Metrics-RT-Policy; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Lifecycle-Recursive-Candidates SHA-256 `260313c5c77389fbce18f27792cf54b2ddc532289d1f77cb3986030a118e6181`. Historical records below remain historical; no product version/RPM promotion. Original 160 capability items, acceptance criteria, 15 groups and 11 phases including gate remain unchanged.

Assignment capability `snmp_route_metrics=1` negotiates optional `route_metrics: true` on existing `routes` jobs only. No new route or key/target authority. Legacy route evidence remains accepted. Optional complete Metric1–5 vectors use signed Integer32 with null for unobserved entire columns, -1 for unused. Named authenticated SNMPv3 views may attach a validated `route_targets` envelope; positive observed rows or explicitly unavailable. Existing bounded chunking, authentication and sequence ACK preserved. No new REST endpoint.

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

## Interface channels — 2026-12-07 source update

The existing sensor-channels endpoints expose one interface.status bundle per
device/ifindex. Channels: oper/admin lookups, in_bps/out_bps, in_utilization/
out_utilization, in_errors_ps/out_errors_ps, in_discards_ps/out_discards_ps.
Definitions and units are stable. Shared admin + analytics:write policy controls,
revision CAS, read scopes, CSRF for Web forms and passive-session expiry remain.

Existing scalar types interface.status/utilization/errors/discards keep their
IDs and correlation keys. Scalar utilization.value remains peak percentage;
errors/discards.value remain cumulative totals with health based on new
increments. Explicit bps bounds share the utilization lifecycle, not a new
duplicate alert. The selected primary and confirmed context are in messages.
Unknown per-metric evidence is not eligible to drive an old notification, even
when the saved physical link state is up.

Inventory interface reads add counter_state (bounded current metadata).
counter_state.counters stores exact decimal strings for selected counters;
old top-level octet fields remain compatibility IF-MIB 32-bit values. Do not
coerce raw Counter64 strings into a JavaScript Number when exact totals matter.
Original observation timestamps and generation/continuity evidence are retained.

GET /interface-channel-fragment?device=NAME&interface=INDEX is authenticated,
saved-data-only and passive (does not extend idle expiry). Returns no-store
HTML. Reads never initiate SNMP work.
See [INTERFACE_CHANNELS.md](INTERFACE_CHANNELS.md) for calculation limits.

## SNMP measurement channels — 2026-12-07 source update

Existing sensor-channels endpoints now expose typed Vendor profile measurements
and snmp.host.cpu / snmp.host.memory / snmp.host.disk. Channel value retains
the measurement, with a separate health lookup for hardware alarm evidence.
Host storage adds used_gib and capacity_gib. Existing scalar Sensor types,
values, units and correlation keys remain; no extra aggregate Sensor is created.

The shared list/detail/history/policy permission and revision CAS contracts
apply. Reads do not collect. Effective availability masks stale, removed,
failed-poll or policy/target/profile-invalidated evidence. freshness_reason
explains saved-state validity when supplied. Raw values and last_status are
retained as evidence. Unknown never means numeric zero.

Each normalized measurement carries its original observed_at; joined table
values use the oldest required evidence. Same-sample retries do not append
new history or reinterpret a policy edit. A genuinely new source reading is
needed. Schema changes retain old data/policy and require review instead of
silently relabelling history. See [SNMP_CHANNELS.md](SNMP_CHANNELS.md).

## Service channels — 2026-12-06 source update

The existing sensor-channels list/detail/history/policy endpoints now include
configured TCP/UDP, HTTP and TLS results. No new network-probe API is added.
Definitions are immutable; policy changes retain admin + analytics:write and
revision CAS requirements. Shared presentation exposes effective availability
and health; raw saved values and last status remain available as evidence.

Bundle parent types are service.port_state, application.http_status and
application.tls_valid. Channel IDs: port state/latency_ms; HTTP
availability/status_code/latency_ms; TLS valid/expiry_days. Existing scalar
Sensor endpoints retain their IDs, original values and units. Changing the
bundle primary changes its selected value and notification context, not the
legacy scalar API contract. Existing alert_rules remain active alongside new
Channel policies. See [SERVICE_CHANNELS.md](SERVICE_CHANNELS.md).

Site observations preserve their source time, site generation and instance.
Removed/disabled/stale/previous-owner results are not current health. A policy
edit requires a new check; replaying the same sample does not reinterpret it.
Legacy low-level unconfigured evidence still normalizes with its old contract
but does not invent a new configured Channel target.

## Channel confirmation policy — 2026-12-06 source

The existing POST /api/v1/sensor-channels/ID/policy accepts additional per-channel
limits keys: trigger_seconds and recovery_seconds (finite 0..86400), hysteresis
(numeric channels only, finite nonnegative value in that channel's unit).
Boolean and lookup channels accept the two times; numeric bounds/margin are refused.
Defaults are zero; existing immediate rules retain their behavior. The same
admin + analytics:write and revision CAS requirements remain.

A positive confirmation time requires two or more matching saved observations
spanning the requested duration. No read or clock-only background tick advances it.
Unknown or an excessive gap restarts confirmation; an expired healthy baseline
cannot be presented as current OK while a new fault is pending. An old fault
still requires its recovery conditions after missing evidence. Policy, target,
source changes and pauses restart the wait. First healthy confirmation also uses
recovery_seconds when configured. Upper/lower latches clear at threshold minus/
plus hysteresis respectively; each Warning/Critical bound has its own latch.
Margins apply to confirmed conditions, not unconfirmed spikes. Pending recovery
must remain inside its safe band; leaving that band restarts confirmation.

GET channel responses add evaluation: raw_states (instantaneous), candidates
(after hysteresis), states (confirmed), pending (target, since, observed_seconds,
required_seconds, samples), last_ts and bounded internal channel confirmation state.
After a policy edit, evaluation is empty until the next check. Snapshot status,
canonical Sensor events and alert lifecycle consume confirmed states.
History payloads also carry raw_states, pending and policy_revision; daily
status counts use confirmed health. Retention remains 7-day detail / 30-day daily.
One current condition row per Sensor is overwritten; timers do not append history.

## Typed Sensor channels and Ping — 2026-12-06 source

Saved-result reads require a bearer token with analytics:read or inventory:read:
- GET /api/v1/sensor-channels?device=NAME lists at most 200 bundles.
- GET /api/v1/sensor-channels/ID returns definitions, values, primary_channel,
  limits, revision, observer, observed_at and effective Ping availability/status.
- GET /api/v1/sensor-channels/ID/history?limit=240 returns up to 2000 latest
  seven-day samples and separate daily summaries (30 UTC+8 calendar days).
  Every sample carries its observer. Reads never probe a device.

POST /api/v1/sensor-channels/ID/policy requires analytics:write and admin role.
Form fields: revision, primary and limits (JSON object keyed by channel ID).
Allowed numeric rules: warning_below/above and critical_below/above; finite numbers
only. Revision conflicts return 409. Settings apply at the next check; policy
changes do not invent a new observation. Ping policy changes require Ping enabled.

POST /api/v1/ping-settings requires analytics:write and admin role.
Form fields: device, enabled=true|false, packets=1..10, interval_seconds=10..86400,
timeout_ms=100..5000. Defaults: 4 packets, 60 seconds, 1000ms.
The default-off optional_icmp_checks flag gates changes, jobs and notifications.
For assigned devices, Ping runs only at the site collector when
optional_site_collectors is also enabled; central and manual controller probes
are suppressed. GET history remains readable while collection is Off.

The existing /api/v1/sensors contract remains scalar-compatible; Ping contributes
one canonical sensor containing its selected primary value and shared health.
Legacy Sensor list/status filters also treat stale or paused Ping as UNKNOWN,
without rewriting the saved observation or inventing a recovery.
The new API exposes all channels without creating ten independent sensors.
Errors, missing measurements and stale/paused Ping are never coerced to Up/zero.
Older protocol collectors have not all migrated to this channel model.

## Endpoint port-filter provenance — 2026-12-03 source update

## Site collector transport — 2026-12-04 / SITE-03 2026-12-07 source update

Default-off optional_site_collectors. Dedicated site token, not a general API
token. Admin-only setup issues/rotates tokens; only hashes are retained.
HTTPS required except loopback; Authorization: Bearer <site-token>.

- GET /api/v1/site-collector/assignment?site=...&instance=... returns scoped
  TCP/UDP/HTTP/TLS jobs and, when both optional_icmp_checks and
  optional_site_collectors are enabled, configured Ping jobs. A Ping job carries
  its assigned host, target=icmp, packet count, timeout and per-device interval.
  The response also carries generation, acknowledged sequence and a 120-second
  access lease. Ping-only devices are valid assignments when their Ping profile
  is enabled.
- POST /api/v1/site-collector/results with the same query/header accepts JSON:
  generation, samples (maximum 200), dropped. A sample contains increasing seq,
  assigned key, observed_at and one/two validated result rows.
- A Ping row uses kind=ping, target=icmp, status=up|down|unknown, value=average
  latency (or null), and values containing the complete existing ICMP Channel
  set: sent, received, jitter_samples, latency, minimum, maximum, jitter, loss,
  reachable and downtime. The controller validates packet-count consistency,
  finite measurements and RTT relationships before accepting the row.
- The supplied agent sends maximum 50 samples / about 90 KB per request.
  Sequence acknowledgements prevent duplicate saved history. Old generations,
  foreign installation identities and unassigned jobs cannot alter other devices.
  Stale replay is history only; expired detailed history is not reintroduced.
- Fresh Ping observations use the same network.ping Sensor UUID, Channel schema,
  confirmation policy, history and canonical alert lifecycle as central Ping.
  observer is site:<site>; source identity is site:<site>:<generation>:<instance>.
  Original observed_at and a stable sample token are retained. Offline Ping
  observations older than the current-health window but within seven days are
  appended as history-only Channel samples; they do not overwrite current health
  or advance alert confirmation. Replaying a sequence does not duplicate history.
- Off refuses setup/intake. Ownership remains paused until explicitly released.
  This grants no arbitrary commands, SSH/SNMP credentials or general API scopes.

GET /api/v1/endpoints retains all saved observations. Trunk/uplink observations
are excluded from candidate locations and retained in transit_observations.
evidence_chain.fdb_candidates adds trunk_filtered (boolean) and filter_reason
(string). A MAC can therefore be transit on Core and candidate on Edge.
direct_connection_proven remains false. Web Show trunk MACs is a visibility
option, not an API data-deletion mode. Admin port rules are edited in
Endpoints > select evidence device > Port filtering with normal session/CSRF
protection. This source change is newer than the delivered 67.16 RPM.

## R60 lifecycle management surface

## Operator-facing wording refresh — 2026-10-17

No API route, machine-readable field, enum, permission or payload schema
changes. Console labels and human-readable generated workflow summaries
use operator language; clients must continue using the existing identifiers,
not translated labels. Raw technical diagnostic data is unchanged.


> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.

R60 adds no public REST mutation API. Appliance lifecycle authority remains local/operator controlled through the CLI and packaging runbook: `netconfig lifecycle snapshot`, `verify`, `verify-live`, `restore-local`, `retention-candidates`, and `switch-postgres-rollback`. These commands do not add network-device configuration authority and do not bypass Automation Request / Structured Change approval.

## Q2 qualification API impact

None. Q2 adds offline/qualification-host tooling and evidence files only. There is no new REST endpoint, no new device/configuration authority, and no public API contract change. MC-11 proposed changes continue to enter the existing Automation Request / Structured Change workflow.

# NetConfig API Contract

## Web UI control coverage corrective — 2026-10-16

The R67.2-based working tree now closes five console coverage gaps. Status remains `IMPLEMENTED_TESTING_DEFERRED`; package identity remains `2.0.0-67.2` pending the user's release decision.

- **Users:** admins can enable, disable and delete accounts from `/users`. Console changes protect the current account and the last enabled admin; SQLite transactions and a PostgreSQL transaction advisory lock serialize access changes. Existing managed sessions reject deleted/disabled accounts on their next request. Password-reset inputs are masked.
- **Device Collection:** approvers/admins can remove a saved protocol profile; inventory and vault secrets are retained and default collection is restored. Operators and above can explicitly run Capabilities, Read state and bounded gNMI Subscribe once. Collection now checks the existing `collect` capability. Page loads do not initiate protocol I/O.
- **Diagnostics:** admins can create full or per-device captures, request a signature, verify archive signature/trust, view effective signing status and clean up older managed bundles with a minimum keep count of one. Signature validity and trusted-signer status are displayed separately. Device captures create their missing security subdirectory; cleanup uses file modification time across full/device archive prefixes.
- **Settings → Evidence signing:** admin-only policy controls for `evidence_signing_required` and `evidence_trusted_fingerprints`; validated/normalized SHA-256 pins are saved only after all inputs pass. Environment policy overrides remain visible and environment-added pins are not copied into settings. Private keys remain outside the Web UI.
- **Protocol Traces:** standalone `/traces` navigation, device/status filters, session detail and bounded event view. Operators and above can start/stop captures with TTL/event/byte budgets and optional Incident linkage. Viewers can read but cannot capture.

All new console POST routes use session authentication, existing role checks and CSRF protection. Network configuration writes remain behind the existing approval chain; no schema or public bearer-REST contract changes are introduced. `web_feature_controls.py` holds the additional controls and preserves the PH-1 `web.py` structural limits.

Console routes added: `POST /user-access`, `/protocol-delete`, `/protocol-inspect`, `/debug-verify`, `/debug-cleanup`, `/trace-start`, `/trace-stop`; `GET /traces` lists/details existing trace sessions. Existing `POST /debug-create` now accepts `mode=full|device`, `device` and optional `require_signature=1`. Existing `POST /settings-save` accepts `section=evidence`. These remain browser-session routes, not new bearer-token API endpoints.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## October corrective API boundary — 2026-10-13

Vendor telemetry remains available through existing authenticated/filterable `GET /api/v1/sensors`. The October profile-management additions are CSRF-protected console form routes (`/vendor-profile-upload`, `/vendor-profile-reload`, `/vendor-profile-delete`) requiring `manage_devices`; they are not new public bearer REST endpoints. Built-in profiles cannot be removed through the runtime-profile delete path.

NetFlow diagnostics and Application-only presentation reuse existing state and contracts. There is no new public REST contract, schema migration or network-write authority in these corrective updates. Current release readiness follows the new candidate's twelve LIVE_RC gates.

## MC-11 Topology-Aware Change Planning API

- `POST /api/v1/change-planning/evidence` — operator + `analytics:write`; persists normalized ACL/firewall/NAT/PBR/routing-policy evidence and optional validated Structured Change proposal metadata.
- `GET /api/v1/change-planning/evidence` — `analytics:read`; bounded persisted evidence query.
- `POST /api/v1/change-planning/plans` — operator + `analytics:write`; persists deterministic Source→Destination planning result from already-collected evidence.
- `GET /api/v1/change-planning/plans` and `GET /api/v1/change-planning/plans/{id}` — `analytics:read`.
- `POST /api/v1/change-planning/plans/{id}/what-if` — operator + `analytics:write`; evaluates candidate proposal state without network mutation.

The API accepts no arbitrary command payload. Proposed changes use the existing Structured Change schema and remain non-executing until the separate approval/execution workflow is used.

## Release 58 / MC-10 correlation hardening API

MC-10 adds read/qualification and bounded maintenance surfaces without adding device or external-product action authority:

- `GET /api/v1/operations/correlation/health` — `analytics:read`; optional bounded `window_seconds` (60..86400). Returns run counts/states, latency percentiles, queue/inflight state, truncation/skew counters, evidence/event rates, duplicate/reject counters, connector lag and hard limits.
- `GET /api/v1/operations/qualification/correlation` — `analytics:read`. Returns local checks plus explicit deferred live gates and always preserves `IMPLEMENTED_TESTING_DEFERRED` / `release_eligible=false` until a separate release process has real evidence.
- `GET /api/v1/incidents/{incident_ref}/correlation-runs` — `incident:read`. Returns bounded durable run/replay evidence; Incident investigation also includes the latest run history.
- `POST /api/v1/incidents/{incident_ref}/correlation-replay` — `incident:write` plus operator/approver/admin. Requires a bounded start/end range no larger than seven days. It evaluates the same deterministic engine in preview mode and does **not** persist/deactivate hypotheses.
- `POST /api/v1/operations/correlation/retention` — `analytics:write` plus operator/approver/admin. Prunes only old finished `correlation_runs`; it does not delete Incident evidence or hypotheses.

Same-incident contention returns a bounded/fail-closed busy result; detected non-deterministic replay integrity failure is surfaced as conflict rather than silently accepted.

## Release 55 / MC-7 Incident correlation API

MC-7 adds deterministic Incident correlation without adding any device-write or connector-action authority.

- `POST /api/v1/incidents/{incident_ref}/correlate` — requires `incident:write` and operator/approver/admin role. Runs the bounded deterministic rule set against already-persisted Incident evidence and trusted MC-6 dependency context. The response contains generated/active hypotheses and execution bounds. It does not poll devices, execute remediation, or confirm root cause.
- `GET /api/v1/incidents/{incident_ref}/hypotheses` — requires `incident:read`. Returns persisted hypotheses including rule/version, confidence, supporting evidence, contradicting evidence, affected entities, evidence time range, and score breakdown.
- `GET /api/v1/incidents/{incident_ref}/investigation` — existing endpoint now includes `hypotheses` and `current_hypothesis`. `root_cause` remains unset; `root_cause_state` may be `NOT_CONFIRMED` when hypotheses exist and otherwise remains `NOT_EVALUATED`.

Correlation is replay-idempotent for the same incident/evidence/rule version and does not use time proximity alone to connect unrelated entities.


## Release 54 / MC-6 Service & Dependency Graph API

MC-6 reuses the existing analytics authorization boundary. Read endpoints require `analytics:read`. Mutation of NetConfig's dependency inventory requires `analytics:write` plus an `operator`, `approver`, or `admin` token role. These writes only update dependency metadata; they cannot execute device/application configuration. The API currently accepts only the deployment's `default` tenant scope.

- `POST /api/v1/dependencies/entities` — create/update a typed service entity. Fields: `entity_key`, `entity_type`, `name`, optional `description`, optional JSON `metadata`.
- `GET /api/v1/dependencies/entities` — query entities by optional `type`, `q`, and bounded `limit`.
- `POST /api/v1/dependencies/edges` — create/refresh typed dependency evidence. Fields: `source_key`, `target_key`, `relationship`, `evidence_state`, `provenance`, optional `evidence_ref`, `observed_ts`, `max_age_seconds`, `vrf`, `destination_prefix`, and JSON `metadata`. `DISCOVERED` / `INFERRED` require an evidence reference. VRF/destination scope is accepted only for `ROUTES_THROUGH`.
- `GET /api/v1/dependencies/edges` — query dependency evidence with source/target/relationship/state filters.
- `POST /api/v1/dependencies/edges/{id}/state` — activate/deactivate one dependency evidence row.
- `GET /api/v1/dependencies/graph/{root}` — bounded directed traversal. Query options: `max_depth` (0–8), `max_nodes` (1–250), `include_inferred`, and `include_stale`. Default traversal does not follow INFERRED, stale, inactive, or UNKNOWN evidence.
- `GET /api/v1/dependencies/impact/{root}` — dependency impact projection through the existing `ImpactSimulator`; stale evidence is excluded and inferred evidence requires explicit opt-in.
- `GET /api/v1/dependencies/network-overlay/{root}` — read-only NI-7 L3/VRF overlay using `source_device`, `vrf`, `destination_prefix`, optional `max_hops`. It reads persisted route observations only, performs no device I/O, and fails closed on unresolved/ambiguous paths.

Graph responses expose nodes, evidence edges, traversal/exclusion decisions, evidence-state/freshness counts, cycle count, configured hard bounds, and explicit truncation state. `UNKNOWN` is not returned as a failure condition.

## Release 53 / MC-5 Incident API additions

Incident evidence linking accepts the existing types plus `sensor_transition`, `operational_event`, `operational_alert`, `change_event`, `analytics_insight`, and `external_event`. References are type-validated and must resolve at link time. The link records source/receive timestamps and bounded source-clock metadata while the source object remains authoritative.

`GET /api/v1/incidents/{ref}/investigation` requires the existing `incident:read` scope and returns Incident summary/impact, deterministic Unified Timeline, Related Alerts, Related Changes, Network Evidence, Security Evidence, Infrastructure Evidence, and Raw/Advanced Evidence. It returns no automatic root-cause verdict. The normalized `external_events` table is internal MC-5 evidence storage; R53 does **not** publish the MC-8 external connector/ingestion contract. Existing Incident write/RBAC semantics are unchanged.


## Release 52 alert and endpoint API additions

`GET /api/v1/alerts` is the canonical MC-4 read alias for the `operational_alerts` lifecycle and accepts `state`, `device`, and bounded `limit`; it requires `alerts:read`. Existing `GET /api/v1/operational-alerts` remains compatible and returns the same authoritative lifecycle. Existing alert write operations are also accepted under `/api/v1/alerts/{id}/...` with the same `alerts:write` and role requirements; old operational-alert write URLs remain valid.

`GET /api/v1/endpoints` now accepts optional `q` and `device`. `q` searches IP, MAC, resolved switch/port and candidate evidence. Correlation is global before the optional device filter so ARP/IP-neighbor evidence on an L3 gateway can join FDB/MAC evidence on a different managed switch. Responses include `evidence_chain.ip_neighbors` and `evidence_chain.fdb_candidates`; ambiguous/transit/stale states remain explicit. When IP evidence exists, `ip_mapping_fresh` reports whether at least one current IP-neighbor mapping supports the combined conclusion; stale-only IP evidence downgrades combined confidence instead of being reported as `HIGH`.

## Release 48 — Sensor Model & Evidence Normalization

Release 48 promotes the sensor work from UI-only health cards into a reusable persisted normalization layer. `SensorEngine` stores `sensor_type`, `device`, `resource`, `value`, `unit`, `status`, `message`, `threshold`, `source`, and `updated_at`, with the status contract limited to `OK`, `WARNING`, `CRITICAL`, and `UNKNOWN`. It reads existing NetConfig persistence only and does **not** initiate SNMP/NETCONF/RESTCONF/gNMI/SSH device I/O or change polling frequency.

The generator now derives: device reachability/polling; endpoint FDB/MAC and ARP/IP-neighbor evidence; per-interface status, utilization, error and discard-evidence state; LLDP/CDP topology neighbor/managed/unmanaged counts; and a known semantic Loop Protection summary from mapped MIB values. Unknown raw MIB/OID values remain Advanced/troubleshooting data and do not become invented sensors. Missing ARP, topology, utilization, or discard evidence is represented as `UNKNOWN` with an empty value rather than as zero, `CRITICAL`, or fabricated data.

`GET /api/v1/sensors` is read-only and accepts `device`, `type`, `status`, and bounded `limit` filters. Access requires `analytics:read` or `inventory:read`. Release 48 does not add an Alert Engine, remediation, configuration mutation path, new approval orchestration, or distributed collector runtime.

**Release 48 source qualification (2026-09-20):** focused Sensor Model/API coverage is **14 passed / 0 failed**. The full repository regression was executed in four bounded mutually exclusive groups and totals **236 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent from this archive-derived workspace. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because their executables are unavailable. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux, PostgreSQL live/backup-restore, protocol-service and vendor/device live gates remain **NOT_RUN / DEFERRED**. Final source-artifact integrity qualification and offline RPM build occur after this source/documentation sync and do not promote the project beyond `IMPLEMENTED_TESTING_DEFERRED`.

> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.

## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.


## Historical Release 34 / UI-1 API alignment

UI-1 consumes the existing PH-4/NI-5/VM-1/NA-1/NA-2/HA-1 service contracts and does not create a privileged browser-only execution API. The existing `/api/v1/automation-requests` request/approve/execute path remains the canonical network-mutation contract.

Release 34 adds parity for telemetry edit: `POST /api/v1/telemetry/subscriptions/{id}/update` accepts the same bounded fields as creation except `device`; device rebinding is deliberately unsupported. Existing telemetry create/capture/window/enable/disable/delete/run-due and read/points/summary contracts remain unchanged.

The Web `/operations` routes are HTML operator workflows, not a replacement REST contract. All mutations still enforce the underlying role/service rules and CSRF.


## Release 33 automation API contract

New bearer scopes are `automation:read|write`, `telemetry:read|write`, `desired:read|write`, `campaign:read|write`, `model:read|write`, and `ha:read|write`. Existing role checks continue to apply in addition to scopes.

Primary read/write surfaces include:

- `/api/v1/automation-requests` for durable submit/approve/execute workflow; structured change, desired-state apply, campaign wave and rollback intents execute only through this approval path;
- `/api/v1/structured-changes` plus transaction detail/interrupted/recovery operations; direct generic mutation is not exposed;
- `/api/v1/telemetry/subscriptions`, `/samples`, `/points`, `/summary`, bounded capture/stream-window, enable/disable/delete and `/api/v1/telemetry/run-due`;
- `/api/v1/desired-states`, per-state plan/evaluate/runs, clone/update/publish, plus `/api/v1/desired-state-runs` evidence;
- `/api/v1/campaigns` with create/start/pause/resume/retry/abort and read surfaces; direct wave mutation returns approval-required and must use an automation request;
- `/api/v1/vendor-model-packs` plus device binding/effective resource inspection; model writes require `model:write` and validated specs;
- `/api/v1/ha/nodes`, `/api/v1/ha/readiness`, node-state drain/activate and recovery-drill evidence.

All structured resource selection is server-side/model-pack resolved. API clients cannot supply arbitrary southbound XML, arbitrary RESTCONF URLs/bodies, arbitrary gNMI proto requests, or secrets in protocol traces/audit responses.

> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

## Q-1 API impact

Q-1 adds **no new REST API endpoints or bearer scopes**. Production qualification controls are local operator/packaging surfaces: `netconfig qualify`, `netconfig storage backup-postgres`, `netconfig storage restore-postgres`, and the `packaging/q1-*` qualification harnesses. Existing API authentication, RBAC, CSRF, TLS and secret-redaction semantics are unchanged.

Historical source baseline at the Q-1 checkpoint: Qualification Q-1 on top of Platform Hardening PH-3 (2026-09-12). Q-1 changes local runtime/qualification surfaces only; PH-3 remains the latest feature baseline.

## Authentication

API clients use `Authorization: Bearer <token>`. Token plaintext is returned once at creation; only its SHA-256 hash is persisted. The server rejects bearer authentication over cleartext non-loopback HTTP. Use built-in TLS or a TLS reverse proxy whose backend connection is loopback.

Scopes are explicit. Phase 4A adds `incident:read` and `incident:write`; Phase 4C adds `incident:export`. Both `incident:write` and `incident:export` require an `operator`, `approver`, or `admin` token role. Phase 4D reuses those existing scopes for verification. Phase 4E adds `trace:read` and `trace:capture`; `trace:capture` requires an `operator`, `approver`, or `admin` token role. Phase 3D scopes `debug:download` and `debug:admin` remain present in the token registry.

## Existing read surfaces

- `GET /api/v1/inventory` — `inventory:read`
- `GET /api/v1/topology` — `topology:read`
- `GET /api/v1/drift` — `drift:read`
- `GET /api/v1/compliance/latest` — `compliance:read`
- `GET /api/v1/digest/latest` — `compliance:read`
- `GET /api/v1/audit` — `audit:read`
- `GET /api/v1/debug/bundles` — `debug:read`
- `GET /api/v1/debug/bundles/{bundle}` — `debug:download`
- `POST /api/v1/debug/bundles` — `debug:create`

## D.5 Phase 4A incident endpoints

### Create incident

`POST /api/v1/incidents` — `incident:write`, operator-or-higher role.

JSON or URL-encoded fields:

- `title` — required, 1–200 characters.
- `description` — optional, at most 10,000 characters.
- `severity` — LOW, MEDIUM, HIGH, CRITICAL; default MEDIUM.
- `tags` — optional JSON array; URL-encoded clients may repeat `tag`.

New incidents start in `OPEN` and receive an ID such as `INC-2026-000001`.

### List/read

- `GET /api/v1/incidents` — `incident:read`.
- `GET /api/v1/incidents/{incident_key_or_numeric_id}` — `incident:read`.

The detail object includes linked diagnostic bundle metadata.

### Change status

`POST /api/v1/incidents/{id}/status` — `incident:write`, operator-or-higher role.

Fields: `status`, optional `note`.

Allowed transitions:

- OPEN → INVESTIGATING, RESOLVED, CLOSED
- INVESTIGATING → RESOLVED, CLOSED
- RESOLVED → INVESTIGATING, CLOSED
- CLOSED → INVESTIGATING

Closing records `closed_by` and `closed_ts`; reopening clears closure metadata.

### Link diagnostic bundle

`POST /api/v1/incidents/{id}/bundles` — `incident:write`, operator-or-higher role.

Field: `bundle` containing a managed `.tar.gz` basename. Traversal/nested paths are rejected and the bundle must exist in NetConfig's managed debug-bundle directory.

## Error semantics

Authentication failures return 401; insufficient scope/role returns 403; missing incident/bundle/export returns 404; invalid model input or transition returns 400. A support-case archive whose durable size/SHA-256 no longer matches returns 409 and is not downloaded. Internal failures remain 500 and are handled by the console's existing error logging path.

## D.5 Phase 4B incident timeline endpoints

### List evidence links

`GET /api/v1/incidents/{id}/evidence` — `incident:read`.

Returns reference/link metadata and an `available` flag. The response does not copy the authoritative evidence body into the link record. Drift source references are returned as `{device, baseline_stamp, current_stamp}`.

### Read unified timeline

`GET /api/v1/incidents/{id}/timeline` — `incident:read`.

Returns an ordered view of incident creation, incident-targeted audit events, currently linked diagnostic bundles, and linked `audit`, `syslog`, `collection`, `compliance`, or `drift` evidence. Resolver output is derived from authoritative stores at read time. A source removed by retention is returned with `available=false`.

### Link evidence

`POST /api/v1/incidents/{id}/evidence` — `incident:write`, operator-or-higher role.

For audit/syslog/collection/compliance, fields are `source_type`, `source_id`, and optional `note`. For drift, use `source_type=drift`, `device=<inventory/config-store device>`, optional `note`; NetConfig captures the current baseline/current archive stamps server-side. Unsupported types and nonexistent sources are rejected.

### Unlink evidence

`POST /api/v1/incidents/{id}/evidence/{link_id}/unlink` — `incident:write`, operator-or-higher role.

Removes only the incident association. It never deletes the authoritative audit/syslog/run/compliance/config evidence.

## D.5 Phase 4C support-case export endpoints

### Create support-case export

`POST /api/v1/incidents/{id}/exports` — `incident:export`, operator-or-higher role.

JSON or URL-encoded fields:

- `bundles` / repeated `bundle` — optional linked diagnostic bundle basenames. When omitted, all currently available linked bundles are included.
- `reason` — optional bounded export reason. Common credential-assignment patterns are redacted before persistence/export.

Explicitly requested bundles must already be linked to the Incident and still exist in the managed diagnostic-bundle directory. The exporter is bounded to 32 bundles and 512 MiB aggregate diagnostic-bundle input.

### List support-case exports

`GET /api/v1/incidents/{id}/exports` — `incident:read`.

Returns durable export metadata and current `available` state without exposing server filesystem paths.

### Download support-case export

`GET /api/v1/incidents/{id}/exports/{export_key}` — `incident:export`, operator-or-higher role.

Only a durable export record under the managed case-export directory can be downloaded. Before streaming, NetConfig recomputes archive size/SHA-256 and fails closed on mismatch. The download is audited against the Incident and returns `application/gzip` with an attachment filename without loading the complete archive into memory.

## Deferred

Phase 4D implements evidence/manifest signing and verification. Protocol trace APIs, automatic event-correlation rules, and Incident Web UI endpoints remain deferred.


## D.5 Phase 4D signing / verification endpoints

### Create diagnostic bundle with required signature

`POST /api/v1/debug/bundles` — `debug:create`. Optional field `require_signature=true` makes the request fail closed unless the external Ed25519 signer is ready. A configured signer is used automatically even when the field is omitted.

### Signing status

`GET /api/v1/debug/signing` — `debug:read`. Returns signer readiness, algorithm, current key fingerprint when available, signing-required policy, and configured trust fingerprints. It never returns private-key paths or material.

### Verify diagnostic bundle

`GET /api/v1/debug/bundles/{name}/verify` — `debug:read`. Performs extraction-free archive/manifest/payload/signature verification and reports `signature_valid`, `key_fingerprint`, and `trusted`. Verification is audited.

### Create support-case export with required signature

`POST /api/v1/incidents/{id}/exports` — `incident:export`, operator-or-higher role. Optional field `require_signature=true` requires signing. Existing `bundles` and `reason` semantics are unchanged.

### Verify support-case export

`GET /api/v1/incidents/{id}/exports/{export_key}/verify` — `incident:export`, operator-or-higher role. Verifies outer durable archive identity plus the signed inner manifest/payload. The result distinguishes cryptographic validity from trust-pin match and the operation is audited.

Signed support-case downloads continue through `GET /api/v1/incidents/{id}/exports/{export_key}`. When the durable record says the export is signed, download verifies the signature and recorded signer fingerprint before streaming. If independent trust pins are configured, a valid but untrusted signer is rejected.


## D.5 Phase 4E protocol trace endpoints

Trace capture is metadata-only, explicit and bounded. It does not expose raw SSH terminal output, SNMP packets or protocol credentials.

- `POST /api/v1/traces` — `trace:capture`, operator-or-higher. Fields: `device`, `protocol` (`cli_ssh` or `snmp`), optional `incident`, `ttl` (30..3600 seconds), `max_events` (1..5000), `max_bytes` (4096..8388608), and bounded `reason`.
- `GET /api/v1/traces` — `trace:read`. Lists durable trace-session metadata.
- `GET /api/v1/traces/{trace_key}` — `trace:read`. Reads one session.
- `GET /api/v1/traces/{trace_key}/events` — `trace:read`. Reads sanitized trace events.
- `POST /api/v1/traces/{trace_key}/stop` — `trace:capture`, operator-or-higher. Explicitly ends an active session.

Starting with an Incident automatically creates a reference-only `protocol_trace` Incident evidence link. TTL/budget exhaustion preserves the durable trace and changes its state to `EXPIRED` or `LIMIT_REACHED`. PH-3 enables NETCONF/RESTCONF/gNMI metadata trace providers. Trace capture remains bounded and never stores raw structured-protocol payloads or credentials.


## D.5 Phase 4F Web Console note

Phase 4F adds no new `/api/v1` contract. It introduces authenticated human-operator routes (`/incidents`, `/incident`, and CSRF-protected Incident action routes) that orchestrate the existing Incident, evidence, trace and support-case service methods. Existing Phase 4A-4E REST scopes and semantics remain unchanged.


## D.5 closeout maintenance

D.5 closeout does not add a new REST mutation surface. Retention maintenance is configured through the authenticated admin Monitoring settings and can be executed explicitly with `netconfig debug maintenance`. Existing Incident, trace, diagnostic-bundle and support-case APIs remain unchanged.


## Network Intelligence NI-1 endpoint correlation

Bearer scope: `endpoint:read` (viewer role is sufficient).

### `GET /api/v1/endpoints`

Returns `{summary, endpoints}`. Each endpoint record includes normalized MAC, IPv4/IPv6 observations, correlation status/confidence, an optional direct attachment `{device,vlan_id,fdb_id,ifindex,ifdescr,bridge_port,source,ts}`, direct candidates, transit observations and source neighbour observations.

Correlation is deliberately fail-closed: VLAN is blank when Q-BRIDGE FDB-ID mapping is not unique; multiple fresh non-neighbour-facing attachment candidates return `AMBIGUOUS`; observations found only on LLDP/CDP-facing ports return `TRANSIT_ONLY`; old evidence returns `STALE`. The API never converts those states into a guessed direct attachment.


---

Historical PH-3 closeout artifact: `netconfig_platform_hardening_ph3_FULL_source_baseline_2026-09-12_completed.zip`. The current deliverable is the Q-1 FULL source baseline.

## Network Intelligence NI-2 topology identity / impact

All endpoints below require bearer scope `topology:read` and are read-only.

- `GET /api/v1/topology/identities` — normalized managed-device identity and interface-identity evidence.
- `GET /api/v1/topology/impact/{device}` — bounded downstream traversal over resolved managed L2 observations for the named root device.

The impact response includes `scope=observed_managed_l2_adjacency`, `devices`, `edges`, `device_count`, and `edge_count`. Ambiguous/unmanaged edges are not traversed. The REST endpoint intentionally uses the whole-device root; optional first-hop port scoping is available in CLI/Web workflow.

## Network Intelligence NI-3 operational events

`GET /api/v1/events` requires `events:read` and returns the latest normalized operational events plus active dependency suppressions. Event rows expose source type, device/source, normalized event type, severity, interface/ifIndex, trap OID, dedup count, suppression state and bounded normalized metadata. Raw SNMP packets and v2c community strings are never returned or persisted.


## Network Intelligence NI-4 operational alerts and reports

Bearer scopes: `alerts:read`, `alerts:write`, `reports:read`, `reports:write`. Write scopes require operator-or-higher role.

Read endpoints:
- `GET /api/v1/operational-alerts` -> operational alerts, active maintenance and recent delivery state.
- `GET /api/v1/maintenance-windows` -> durable maintenance windows.
- `GET /api/v1/operational-reports` -> report schedules and recent runs.

Write endpoints:
- `POST /api/v1/operational-alerts/{id}/ack` (`alerts:write`)
- `POST /api/v1/operational-alerts/{id}/resolve` (`alerts:write`)
- `POST /api/v1/maintenance-windows` and `/api/v1/maintenance-windows/{id}/cancel` (`alerts:write`)
- `POST /api/v1/report-schedules`, `/api/v1/report-schedules/{id}/run|enable|disable` (`reports:write`)

NI-4 APIs never expose SMTP credentials or raw trap packets/community strings. Operational reports contain bounded aggregate summaries, not raw authoritative evidence payloads.

## Platform Hardening PH-1 API compatibility

PH-1 is a structural Web-console hardening slice. No `/api/v1` route, method, request/response schema or bearer-scope contract is intentionally changed. API routing is physically separated into `web_api.py`, while the same bearer-token transport restriction and scope checks remain enforced.

## Platform Hardening PH-2 storage/readiness additions

PH-2 does not add a new bearer-token REST mutation surface for storage administration. Core database migration and task-queue administration are local CLI/operator operations.

Existing `GET /readyz` is extended additively with a `storage` object containing non-secret backend readiness data: backend (`sqlite` or `postgres`), whether the backend is distributed-capable, configured/observed schema revision, reachability/overall readiness, cluster node ID, and the *type* of password source (for example `systemd-credential`), never the password itself.

The CLI adds `netconfig storage status|tasks|enqueue|claim|finish|migrate-sqlite`. PostgreSQL task claims are transactional and use `FOR UPDATE SKIP LOCKED`; SQLite claims are single-node/process-local compatibility only.


## PH-3 structured protocol profiles

Scopes: `protocol:read` may be granted to viewer tokens. `protocol:write` requires token role `operator`, `approver`, or `admin`.

- `GET /api/v1/protocol-profiles` — `protocol:read`; returns non-secret per-device profile/status information.
- `POST /api/v1/protocol-profiles` — `protocol:write`; create/update one bounded protocol profile. Fields include `device`, `protocol`, optional `port`, validated RESTCONF/gNMI read `path`, vault `secret_ref`, `tls_verify`, `ca_file`, and `allow_cli_fallback`. TLS verification cannot be disabled unless the explicit lab-only environment gate is active.
- `POST /api/v1/protocol-collect/{device}` — `protocol:write`; trigger one configuration collection using the selected profile and return collection/version metadata. Structured failure is fail-closed unless that profile explicitly enables CLI fallback.
- `GET /api/v1/protocol-capabilities/{device}` — `protocol:read`; perform protocol-specific capability/discovery negotiation and return normalized non-secret capability evidence.
- `GET /api/v1/protocol-state/{device}` — `protocol:read`; perform a bounded operational-state read using the device profile's validated path/default.

CLI-only bounded read helpers additionally expose `netconfig protocol capabilities`, `netconfig protocol state`, and `netconfig protocol subscribe-once` (gNMI ONCE only).

No public PH-3 API/CLI surface accepts arbitrary NETCONF RPC XML, arbitrary RESTCONF URL/method/body, arbitrary protobuf, NETCONF `edit-config`, RESTCONF generic mutation, or gNMI Set. The internal RESTCONF JSON subtree replacement primitive is approval-gated and intentionally not exposed as a generic remote-execution endpoint.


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

## NI-6.4 Failure Risk API boundary

NI-6.4 in this delivery is an internal analytics foundation and does **not** add a new public HTTP route. `FailureRiskAnalyzer` emits a NetworkInsight-compatible `FAILURE_RISK` mapping containing tenant/object identity, severity, confidence, summary, and bounded evidence. Public API/UI surfacing is deferred to a later slice. No API accepts device commands, remediation actions, arbitrary analytics payloads, or caller-supplied approval state through this feature.



NI-6.6 Health Dashboard: IMPLEMENTED_TESTING_DEFERRED

## NI-6 Enterprise Analytics API

Bearer scopes: `analytics:read` for reads; `analytics:write` plus role `operator|approver|admin` for analytics execution/lifecycle mutation. Bearer transport protections remain unchanged.

Read-only endpoints:

- `GET /api/v1/analytics/dashboard`
- `GET /api/v1/analytics/jobs?limit=N`
- `GET /api/v1/analytics/insights?state=&type=&severity=&object_id=&search=&limit=`
- `GET /api/v1/analytics/insights/{id}`

Explicit mutation endpoints:

- `POST /api/v1/analytics/refresh` with `object_id` — runs Capacity, Failure Risk and Health and persists evidence.
- `POST /api/v1/analytics/impact/simulate` with `object_id`, optional `max_depth` — managed directional what-if simulation only.
- `POST /api/v1/analytics/insights/{id}/state` with `state=ACKNOWLEDGED|RESOLVED|EXPIRED`, optional `note`.
- `POST /api/v1/analytics/expire` with optional `max_age_seconds`.

Analytics responses include workflow navigation references but never contain an executable remediation primitive.

## NI-7 L3/VRF Path & Route Dependency API

Uses the existing `analytics:read` / `analytics:write` scopes. Write endpoints additionally require operator-or-higher role. NI-7 is evidence capture and simulation only; these endpoints do not expose arbitrary route commands, device configuration, or approval bypass.

Read:

- `GET /api/v1/analytics/l3/routes?device=&vrf=&destination_prefix=&limit=` — list durable explicit route observations.

Operator writes:

- `POST /api/v1/analytics/l3/routes` — persist one explicit route observation (`device`, `vrf`, `destination_prefix`, optional `protocol`, `next_hop`, `outgoing_interface`, explicit managed `next_device`, `metric`, `terminal`).
- `POST /api/v1/analytics/l3/path/simulate` — simulate a bounded same-VRF path using only explicit managed route evidence (`source_device`, `vrf`, `destination_prefix`, optional `max_hops`).
- `POST /api/v1/analytics/l3/dependencies/analyze` — persist route-dependency candidate insights for observations explicitly referencing `failed_device`.

Simulation is fail-closed: no next-device inference from next-hop IP, no VRF crossing, no arbitrary ECMP selection, and bounded loop detection. Dependency results are candidates rather than outage assertions.

## Release 48 sensor API contract

`GET /api/v1/sensors` returns normalized persisted sensor rows. Query parameters are `device=<name>`, `type=<sensor_type>`, `status=OK|WARNING|CRITICAL|UNKNOWN`, and `limit=<1..2000>`. Invalid status values fail closed with HTTP 400. The endpoint refreshes sensors from already-persisted inventory/evidence before reading them; this refresh performs no network/device I/O. Required bearer scope: `analytics:read` **or** `inventory:read`.

Representative response fields: `sensor_type`, `device`, `resource`, `value`, `unit`, `status`, `message`, `threshold`, `source`, `updated_at`. Missing evidence uses `status=UNKNOWN` and an empty `value`; clients must not reinterpret that as a numeric zero or outage.

## Release 50 MC-2 Sensor history API

### `GET /api/v1/sensor-history`
Requires `analytics:read` or `inventory:read`. Query parameters: `sensor_key` (required), `limit` (1–2000), optional UNIX timestamps `since` and `before`. Returns `{sensor_key, observations, transitions}`. This endpoint is read-only and does not refresh Sensors or contact devices.

### `GET /api/v1/sensor-transitions`
Requires `analytics:read` or `inventory:read`. Optional filters: `device`, `type`, `from_status`/`from`, `to_status`/`to`, `since`, `before`, and bounded `limit` (1–2000). Status values are `OK`, `WARNING`, `CRITICAL`, `UNKNOWN`; invalid status filters fail with HTTP 400.

## Release 51 MC-3 Operational Evidence API

`GET /api/v1/events` remains protected by `events:read` and now returns normalized operational-evidence fields. Optional query parameters are `device`, `domain`, `source_type` (legacy alias `source` selects the source type), `entity_type`, `status`, `limit`, and `include_suppressed`. Reads are bounded and do not refresh Sensors or contact devices.

`GET /api/v1/events/{id}` returns:

```json
{
  "event": {"id": 1, "domain": "NETWORK", "event_type": "interface.down", "evidence_ref": "sensor-transition:42"},
  "related_sensor": {"sensor_type": "interface.status", "status": "WARNING"}
}
```

The related Sensor is a read-only lookup of the current canonical Sensor snapshot and may be `null` for events that do not map to a Sensor. Sensor-derived operational evidence uses `sensor-transition:<transition-id>` as its durable evidence reference.

## R51-HF1 topology graph API

### `GET /api/v1/topology/graph`

Read-only; requires `topology:read`. Returns the current graph derived from persisted inventory, topology identity/interface rows, resolved LLDP/CDP observations, and FDB/MAC evidence. It does **not** trigger discovery or device polling.

The response contains `nodes`, `edges`, and `summary`. Every managed inventory device is represented as a node. LLDP/CDP resolved direct adjacency is returned with `evidence_kind="OBSERVED"` and `direct_adjacency=true`; FDB/MAC correlation is returned only as `evidence_kind="INFERRED"`, `direct_adjacency=false`, and must not be interpreted as proof of a direct physical link. Nodes without adjacency evidence remain `UNKNOWN` rather than disappearing from the graph.


## R54.1 L3 topology read APIs

All endpoints below require `topology:read` and are read-only:

- `GET /api/v1/topology/l3` — current fresh L3 graph; optional `include_stale=true` exposes stale evidence without treating it as fresh truth.
- `GET /api/v1/topology/combined` — L2 physical/FDB evidence overlaid with the L3 graph.
- `GET /api/v1/topology/l3/status?device=<name>` — L3 collection generation/status.
- `GET /api/v1/topology/l3/interfaces?device=<name>` — normalized interface-address observations.

Existing `GET /api/v1/analytics/l3/routes` remains the route-evidence query surface. No L3 topology endpoint performs device I/O or configuration execution.

## Release 56 / MC-8 external evidence API

MC-8 exposes an inbound, evidence-only normalized ingestion plane. API-token scopes are `external:manage` (admin source lifecycle), `external:ingest` (operator-or-higher source-bound connector ingestion), and `external:read` (viewer-or-higher health/evidence reads). One enabled ingest token may bind to only one external source. Token hashes remain in the existing API-token store; connector plaintext secrets are not stored in the source registry.

Management/read routes:

- `POST /api/v1/external-sources` — create/update a normalized source (`external:manage`, admin).
- `POST /api/v1/external-sources/{source_key}/state` — enable/disable source (`external:manage`, admin).
- `GET /api/v1/external-sources` and `/api/v1/external-sources/{source_key}` — health/state (`external:read`).
- `GET /api/v1/external-sources/{source_key}/events` — bounded normalized events (`external:read`).
- `GET /api/v1/external-evidence/{event_id}` — sanitized Advanced evidence (`external:read`).
- `POST /api/v1/external-evidence/{source_key}/events` — source-bound normalized ingest (`external:ingest`).

Normalized schema v1 example:

```json
{
  "schema_version": "1",
  "source_event_id": "ndr-evt-123",
  "idempotency_key": "delivery-123",
  "event_type": "traffic.spike",
  "source_ts": 1770000000.0,
  "severity": "MAJOR",
  "domain": "SECURITY",
  "entity_type": "ip",
  "entity_id": "10.0.0.10",
  "summary": "Traffic volume spike",
  "metadata": {},
  "payload": {},
  "source_clock": {}
}
```

A new event returns `201`; an identical idempotent/source-event replay returns `200` without creating another event. Reusing an idempotency key or source-event ID with different normalized evidence returns `409`. Disabled source is `409`; authentication/source-binding failure is `403`; source-specific/global oversized payload is `413`; source rate limit is `429`; malformed or unsupported schema is a bounded 4xx rejection and increments visible schema/rejection health. Secret-like fields are recursively redacted before persistence. MC-8 routes never reconfigure the external source or invoke response actions.

## R61 API qualification note

R61 adds no public REST contract. The qualification benchmark measures existing read-only API and WebUI paths. Reported local percentiles are `LOCAL_SYNTHETIC`; production API/WebUI latency claims require the corresponding `LIVE_PRODUCTION` gates.

## R62 API impact

R62 adds no public REST mutation authority. Existing APIs retain their contracts; the change is PostgreSQL concurrency/recovery hardening underneath persisted-data operations. Qualification hooks are operational tooling, not public API endpoints.

## R63 API/contract impact

R63 does not add a parallel device-execution REST authority. Existing readiness/storage representations may expose additive non-secret HA readiness information derived from cluster membership and failure domains. The operational task contract now relies on fenced claim token/generation/lease semantics internally; stale or expired ownership is rejected. PostgreSQL primary promotion remains outside the NetConfig API.

## R65 operator-workflow API

- `POST /api/v1/change-planning/plans` accepts optional `incident_ref`; when supplied, the incident must exist and the reference is persisted with the MC-11 input.
- `POST /api/v1/automation-requests` accepts optional bounded `context` containing only `incident_ref`, `plan_id`, and `proposal_index`. The submitted Structured Change intent must exactly match the persisted proposal selected by the context.
- `GET /api/v1/operator-workflows/{incident}` is read-only and requires `incident:read`, `analytics:read`, and `automation:read`; optional `plan_id`, `request_id`, and `transaction_id` selectors constrain the persisted read model.

These endpoints do not grant direct device-write authority; approval/execution still use existing Workflow and Structured Change controls.

## R66 supportability API

`GET /api/v1/supportability` requires bearer scope `debug:read`. It returns schema `r66-supportability-1` with aggregate storage, HA, restart, queue, telemetry, external-ingest, collector, correlation, retention, disk and last-success state plus explicit read-only truth. The route performs no device polling or network mutation. HTTP responses include a server-generated `X-Request-ID` for log/error correlation.

## R67 API status

R67 adds no REST endpoint, request/response schema, permission, or mutation authority. Existing API behavior remains frozen from R66; API/operator acceptance is exercised only through qualification gates.
