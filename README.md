# NetConfig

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

# Notification continuation — 2026-12-11 Taipei

Optional notification HTTPS companion delivery and secure email actions (PARTIAL, default Off; no independent HTTPS-only route). Read current DEVELOPMENT.md for exact activation, Vault, policy, security and scope boundaries. Production NO-GO.

---

# 2026-12-10 development checkpoint — original PARITY-04 scoped Stop-check and Site availability

Sole exact direct parent: 774-file Central-Stop-Check SHA-256 `5b9c79bcd6565666ecc5ce3f374745c7bb2a09af14b676b4f563944e7ce5db32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed exact acquisition Sensor/Group local SQLite Stop-check, existing Device hold preserved, paired HTTP/TLS, independent scheduled jobs, shared claim/drain, explicit batch cancellation/expiry, current Paused/fresh-after-hold and continuity break. Fresh canonical Site projection captures separate authenticated-path Site SLA evidence pinned to existing pending sample/roster/pairing, bounded agreeing-pair seven-day current-scope HTML availability/coverage and per-Sensor targets, optional UTC+8 weekday business hours. No prior-source credit, no silent history reconstruction, no new remote authority. See `PARITY04_SCOPED_STOP_SITE_AVAILABILITY.md` for exact limits and actual changes. New scope is exact acquisition snapshot (128 jobs); all-Service manual path conservatively refuses held acquisition. Site report is current materialized Sensor scope, 32 Sensors/24,000 rows, not full Site denominator/historical roster/business-service SLA. No independent pause/dependency exclusion, no remote/distributed Stop-check closure, no new Site archive/calendar/target or PARITY-05 expansion. All original 160/15/11 requirements, formal register, historical sections, prior residuals and acceptance retained. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual device, SMTP, native PostgreSQL, live deployment, Git, product version, new stage or RPM. Matching installer NOT_BUILT. Exact current source/clean-extract receipts detached; historical counts not new credit. Preserve prior missing early ~540 MB archive flag.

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

> **2026-12-10 SITE-04 R8 — PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** R8 source-only cluster stop and durable DB-retirement interlock are described in SITE04_R8_CLUSTER_STOP.md. External profile startup and release remain blocked. All preceding historical content follows.

> **2026-12-09 SITE-04 R3–R8 continuation — retained evidence access and epoch correction (PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO).** Sole exact direct parent SHA-256 `0a1e6976510a576062145f2ccb8252f251380482aa9bec023526dcb63a579e85`, 674 files. R1/R2 retained; R3/R4/R5/R7 PARTIAL, R6/R8 OPEN, SITE-05 NOT_STARTED. Original acceptance, known defects, 160 capabilities / 15 groups / 11 phases including gate, V10 Guard, schema, product version and all qualification obligations preserved. No new stage. No new RPM or deployment. `scope_complete=false`, `full_regression_green=false`, `installation_approved=false`, `release_eligible=false`. See `SITE04_REMAINING_SOURCE_DEVELOPMENT.md` and detached exact candidate Verification.md. All historical content below retained verbatim.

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


## Site Collector ICMP Ping — 2026-12-07 source candidate

Assigned site devices can execute IPv4/IPv6 ICMP Ping through the existing
Collector worker. Enable both default-off Site collectors and ICMP Ping, then
enable Ping on the assigned device. The Collector uses the saved per-device
packet count, timeout and interval; the central scheduler does not duplicate
the probe. Results use the existing network.ping Sensor and Channel definitions,
original observation time, source generation/instance, confirmation and alert
lifecycle. Offline retries are idempotent; older samples inside seven days are
saved as history-only and never make current health Up. Remote SNMP/SSH remain
unimplemented. Source-only candidate: real branch-network, AlmaLinux ICMP
capability and PostgreSQL qualification remain NOT_RUN; 67.16 RPM is unchanged.

## Interface monitoring channels — 2026-12-07 source update

Open Device → SNMP or the device's SNMP page, choose an interface, and use the
compact Throughput, Utilization and Errors and discards charts. Saved data
refreshes every 15 seconds. Open Channels, limits and history to select a
primary value or configure limits and confirmation/recovery conditions.

High-capacity counters are preferred. Resets and ambiguous intervals leave
gaps instead of traffic spikes. Error/discard alerts use newly observed
increments; old cumulative totals remain available. First collection creates
a baseline; the next valid collection supplies rates.
See [INTERFACE_CHANNELS.md](INTERFACE_CHANNELS.md) for compatibility and storage.
This source update is not included in the existing 67.16 RPM.

## SNMP measurement channels — 2026-12-07 source update

SNMP → Channel settings and history now opens per-measurement primary, limits,
confirmation and recovery settings. CPU cores stay together in a compact chart.
Supported host-resource data includes CPU, physical memory and fixed disks;
storage channels include used percentage, used GiB and capacity GiB.

Existing Vendor profile rules and scalar history remain. Re-reading a cached
MIB result does not append another measurement sample. Failed polls show
Unknown and retain identities. Uploaded MIB names alone do not define units or
health rules. See [SNMP_CHANNELS.md](SNMP_CHANNELS.md).
This source update is not included in the existing 67.16 RPM.

## Service monitoring channels — 2026-12-06 source update

Configured TCP/UDP, HTTP and TLS checks now have grouped saved-result charts
and a selectable primary value. Open Device → Monitoring → Service monitoring
trends → Channels, limits and history to select a value or set thresholds,
confirmation and recovery conditions. Overview shows up to four active groups.
Charts refresh every 15 seconds without extending idle sign-out.

Existing checks, alert rules and scalar history remain available. New bundled
history starts with the next check; older history is not backfilled.
This source update is not included in the existing 67.16 RPM.
See [SERVICE_CHANNELS.md](SERVICE_CHANNELS.md) for behavior and limits.
SNMP/Vendor and interface channel integration, plus the source implementation
of remote-site Ping, are recorded in the 2026-12-07 source updates. Full
PARITY-01 and real platform qualification remain incomplete.

## Channel 告警確認（2026-12-06 來源更新）

可為各 Channel 設定超限確認時間、恢復確認時間，數值通道可加恢復緩衝，
減少臨界值附近反覆告警。入口：設備的 Channels, limits and history →
Confirm alerts and recovery。預設 0 保留立即判斷；設定後在新採樣生效。
Unknown／採樣中斷不會被當作恢復，頁面會顯示正在等待的條件。
詳細操作見 [PING_CHANNELS.md](PING_CHANNELS.md)。尚未包入既有 67.16 RPM。

## ICMP Ping 與 Channel（2026-12-06 來源更新）

新增可選 ICMP Ping：到 Settings → Features 啟用，再到 Device → Monitoring
設定封包數、超時、間隔及立即檢查。Overview 提供小型延遲、丟包圖。
每個 Channel 可設數值上下限並選主值；明細 7 天、每日彙總保留至第 30 天。
共用 Check now 與既有狀態／告警接通。預設關閉，不影響原有監控設定。

尚未包含於既有 67.16 RPM；AlmaLinux 服務權限與 PostgreSQL 實機驗證未跑。
完整功能清單仍在開發中，這不代表所有 Sensor、通知或多站能力完成。
操作與限制：[PING_CHANNELS.md](PING_CHANNELS.md)。

## 完整功能範圍與進度

[完整功能清單](PRODUCT_CAPABILITIES.md) 收錄原始全部 1–10，以及網路、
流量、設定管理、資產及可靠性：共 15 組、160 個可驗收項目。
每項明確區分已有、部分及待開發；新增選配模組預設關閉。
這是開發與驗收範圍，不代表這些功能已全部交付。

## Optional setup, site checks and scheduler HA — 2026-12-04 source

Settings → Features now offers default-off setup templates, site checks and
high-availability participation. Templates preview new devices before adding
them. Site agents check TCP/UDP, HTTP/TLS and optional ICMP Ping with bounded
offline storage.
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
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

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
