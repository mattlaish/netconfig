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

No Web GUI change. Existing route hardware_fib remains unverified. No display of offline report as live hardware state.

---

## SITE-04 continuation — Hardware FIB Evidence & Multi-Vendor Adapter Expansion (2026-12-08)

**Current development baseline: Hardware-FIB-MultiVendor; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent Vendor-FIB-Cisco-CEF SHA-256 `4c5305f5ed852c36586089fc62c92597b8730b7f51c70fb6ae61d538e7841608`; all six detached parent checks and 582/582 parent manifest size/hash/mode verified. All prior sections below are historical. No version increment, schema migration, Git, RPM build, deployment or release approval. Historical embedded RPM and release manifests remain unchanged; detached candidate manifests govern this source.

New default-off `NETCONFIG_SITE04_FIB_RESOURCES=1` enables vendor-bound `route_fib_resources` in existing mapped authenticated SNMPv3 route jobs after `snmp_fib_resources=1` capability negotiation. Cached sysObjectID selects Cisco or Arista; live sysObjectID must agree with assigned vendor. Fixed read-only columns, no arbitrary commands, no credential fields. Old agents receive ordinary route assignments. The HMAC assignment identity binds configured adapter; disabling/changing it retires old evidence after the next admitted dispatch. Existing independent Cisco CEF switch remains supported. Cisco TCAM and Arista FIB summary/hardware capacity are aggregate observations, **not per-prefix hardware-install or actual ECMP evidence**. Hardware resource context identifies observed SNMP view only, not VRF attribution. No summation or inferred association to RIB or leaked prefixes. Other vendors, including Aruba/Fortinet, remain deferred. SITE-04 remains PARTIAL. Do not start SITE-05. Preserve all 160 capabilities, 15 groups, 11 phases/gate and original acceptance criteria. Native PG, actual equipment, scale, HA, AlmaLinux, full regression, RPM build/upgrade remain NOT_RUN. Prior NetFlow and central MAC defects not retested.

`/site-snmp-history?view=graph` displays separate aggregate resource evidence table with device, observed context, sysObjectID, adapter, raw index/fields and timestamp, plus per-view table state. Explicit no per-prefix ASIC/actual ECMP or VRF hardware attribution. No silent zero, no duplicated totals, no route-selection changes.

---

## SITE-04 continuation — Vendor FIB Adapter (Cisco CEF), 2026-12-08

**Current development baseline: Vendor-FIB-Cisco-CEF; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent PGVRF-Metrics-RT-Policy SHA-256 `850f351dcd36dbc00d7b51635de03abc8f70db4de7267f4afe067f77eec5033a`. Parent ZIP verified; detached parent per-file manifest not provided. Historical release metadata and bundled historical RPM are unchanged and are not this candidate. The current detached candidate manifest and SHA256SUMS govern this development source. No version increment, Git, RPM build, deployment, new schema or release approval.

Existing `/site-snmp-history` graph shows a distinct Vendor FIB evidence (Cisco CEF) section, per-view coverage/count, module/prefix/path ID, raw path type/ifIndex, raw next-hop and recursive VRF hex, observed context, sysobjectid and timestamp. Explicit warning: native VRF identity, ASIC installation, actual ECMP and traffic forwarding unverified. Existing RIB/metrics/RT sections retained. No user-facing hardware-installed verdict or cross-VRF traversal. Default-off opt-in currently environment only, no new settings UI. HTTP rendering checked locally; native browser visual/device acceptance NOT_RUN.

---

## SITE-04 continuation — PostgreSQL VRF Admission, Route Metrics & RT Policy (2026-12-08)

**Current development baseline: PGVRF-Metrics-RT-Policy; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact parent VRF-Lifecycle-Recursive-Candidates SHA-256 `260313c5c77389fbce18f27792cf54b2ddc532289d1f77cb3986030a118e6181`. Historical records below remain historical; no product version/RPM promotion. Original 160 capability items, acceptance criteria, 15 groups and 11 phases including gate remain unchanged.

Existing `/site-snmp-history` renders metric vectors, reported active MIB row versus unverified hardware FIB, conservative multipath assessment, and directional RT import/export policy matches with native VRF identity and observation time. Missing/Unknown/stale or conflicting evidence cannot become a confirmed leak or revive an earlier match. These are history-only observations, not packet traces. No additional UI authority or release promotion.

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

# NetConfig Web Console — Operations and UI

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

## Monitoring history — 2026-12-01

- Detailed monitoring samples last seven days; default graphs may show a
  shorter recent window.
- Devices → **Daily history · days 8–30** opens measurement, interface, service,
  state-change and streaming daily history.
- SNMP daily curves show daily averages; tables retain minimums, maximums and
  sample/state counts. Historic curves never reuse today's health badge.
- Traffic → **Daily history** shows bytes/packets/record totals per exporter.
  It cannot reconstruct individual connections or exact hourly throughput.
- Days use UTC+8; thirty calendar days includes today. Missing periods remain
  unknown. State counts are observations, not measured downtime.
- Settings shows fixed retention; live-chart duration is separate. History
  connection testing also verifies daily-summary permissions.

## Everyday operation — 2026-11-24 source update

Devices refreshes saved results every 30 seconds. Filter by status, select
devices, review their names and run checks or update tags/enabled state with
your existing permissions. Selecting a status opens the corresponding saved
monitoring result. Returning to Devices restores the search and position.

The Device toolbar keeps tabs and actions together. Find another device or use
Previous/Next without losing the current tab. Copy an address or table IP/MAC
with its Copy button. Copy device settings starts a new device with a new name,
address and credential selection. For Applications, Test HTTP and TLS uses the
new address before saving. Choose Save and return, Save and continue editing
or Save and check now. Leaving an unsaved form warns before discarding edits.

Collection → Collection tasks shows per-device progress and results. It remains
available after leaving a running task and supports retrying failed or
interrupted devices. Settings → NetFlow combines receiving and saving status
with the saved History connection test. Pending restart settings and service
start overrides are distinguished. Traffic exposes its last successful refresh,
pause/resume, unapplied filters and retry feedback.

Automatic refreshes read saved information and do not extend the idle sign-out
deadline. Explicit collection and check actions contact devices. This source
update awaits packaging and live deployment qualification.

## Confirmed configured static routes — 2026-11-11 corrective RPM

Layer 3 evidence now separates **Route source**, **Route proof** and next-hop
resolution. `CONFIGURED_STATIC / CONFIRMED` means the saved running
configuration and current route table agree on VRF, destination and next hop.
Dynamically learned routes and route-table-only static entries remain current
observations rather than configured intent. A confirmed static route may use a
unique on-link device Host/IP for peer identity; the route itself stays
confirmed while peer-identity confidence remains visible separately. This is
included in `2.0.0-67.13.el10`.

## Same-subnet gateway resolution — 2026-11-11 source update

Layer 3 and Combined can now resolve a previously unknown gateway through a
unique managed Network-device Host/IP when fresh same-VRF connected evidence
proves that the gateway is on-link. The L3 evidence table identifies
`INVENTORY_HOST_ON_LINK`, medium confidence and the connected prefix used as
proof. Duplicate Host/IP, off-link and cross-VRF cases remain unresolved or
ambiguous. With **Show next-hop lines on shared subnets** enabled, the resolved
route becomes a purple directional line. This is not included in the existing
67.12 RPM.

## Shared-subnet next-hop display — 2026-11-11 corrective RPM

Layer 3 and Combined topology now provide **Show next-hop lines on shared
subnets**. Enable it when the deployment deliberately uses directional routes
between routers that also share a connected production subnet. The canvas keeps
the subnet connections and additionally draws the purple next-hop line with its
direction, next-hop IP and outgoing interface. The choice is preserved while
switching topology views and other evidence controls. It is off by default so
existing layouts do not change unexpectedly. This update is included in
`2.0.0-67.12.el10`.

## Operator workspace update — 2026-11-10 corrective RPM

Traffic has five summary tabs—Sources, Destinations, Services, Connections and
Exporters—with Now, 5-minute, 1-hour and 24-hour ranges. Raw records are not
shown until an IP address or service filter is applied; they then appear in a
separate Raw records tab.

Settings → Optional workspaces can hide Alerts, Incidents and the entire Changes
group. Compliance remains visible in its own navigation group. Its landing page
shows one compact widget per device; select a widget for the complete control,
evidence, remediation and pass/fail table.

Administrators can use Devices → Credentials for a device, re-enter the Vault
master password and reveal only that device's referenced saved values once.
Reloading hides them. The response is not cacheable and failed attempts are
rate-limited and audited without credential content.

Monitoring trends on Device Overview refresh automatically from saved monitoring
data. It pauses when the browser or Overview tab is hidden and does not poll the
device. This batch is included in `2.0.0-67.11.el10`.

## Topology layered diagram — 2026-11-09 corrective RPM

The post-67.10 source gives each view a distinct diagram purpose. **Physical**
draws one green line per confirmed managed LLDP/CDP device pair and labels the
two ports. **Layer 3** draws connected-subnet edges in blue and resolved
next-hop paths as purple dashed lines; reciprocal next-hop rows remain in the
evidence table but share one canvas line. If both routers already connect to the
same subnet node, that path replaces the redundant next-hop chord. **Combined** overlays those trusted
layers. Optional FDB/MAC reachability is yellow/dotted and never presented as a
cable or route. Reciprocal FDB evidence also shares one canvas line.

Initial placement is component-aware and layered rather than circular. Physical,
Layer 3 and Combined store drag positions independently under v2 browser keys;
the old v1 layout cannot override the new default. **Reset layout** returns to
the new deterministic placement. This rework is included in
`2.0.0-67.11.el10`.

## Topology diagram display — 2026-11-06 corrective RPM

Open **Topology → Physical** for confirmed managed LLDP/CDP links.  The default
canvas no longer draws every learned FDB/MAC path as a physical connection and
no longer fills the canvas with devices that have no visible adjacency evidence.
Use **Show inferred FDB paths** only when investigating where a managed MAC was
learned; those optional links mean reachability through a forwarding path, not a
direct cable.  Use **Show unconnected inventory** when an inventory-wide review
is needed.

**Layer 3** similarly hides evidence-free inventory by default.  **Combined**
shows confirmed physical and routing evidence first, with FDB paths available as
an explicit overlay. Opening or switching these views uses saved evidence and
does not poll a device. The full read-only topology API remains unchanged. The
footer shows `NetConfig v2.0.0-67.10`; this RPM upgrades 67.9.

## SNMP monitoring trends — 2026-11-06 source update

Open a Network or System device and use **Overview** for its most useful saved
SNMP trends.  Network devices show available VPN tunnel, CPU and memory charts.
System devices show available CPU, memory, disk and temperature charts.  Empty
categories are not displayed.  These charts use previously saved polls; opening
the page does not contact the device.

On the device **SNMP** tab, **Vendor monitoring** appears near the top and groups
related values into heartbeat-style charts.  Multiple processor cores appear as
separate lines in one CPU chart, rather than nine independent table rows.  VPN
tunnels appear as individual Up/Down lines when the profile collected their
names.  Missing polls stay visibly discontinuous.  Expand **Advanced measurement
details** only when individual OIDs, health rules or raw saved values are needed.

This UI update is packaged in 2.0.0-67.9.el10.

## RSA 512+ SSH compatibility RPM — 2026-11-04

Version 2.0.0-67.6.el10 changes **Older-device SSH compatibility** into an
isolated Paramiko 3.5 SSHv2 backend for legacy KEX/cipher/MAC and RSA host keys
from 512 bits. It verifies or pins the live host key before authentication.
Normal devices continue to use OpenSSH. The RPM requires `python3-paramiko >=
3.5` and `< 5` from EPEL 10.

Windows delivery: C:\Users\mattlai\Downloads\netconfig-20261104-67.6

## Older Cisco SSH connections — 2026-11-04 historical 67.5 note

SSH v2 itself is supported. In Edit device, enable **Older-device SSH compatibility**
for a switch that offers only older SSH algorithms, then save and retry Test
connection or configuration collection. The option affects that device only.
Release 67.6 supersedes local OpenSSH algorithm filtering with the isolated
compatibility backend described above.

## SNMPv3 connection tests — 2026-11-04 source update

In device Edit, choose **Enter credentials for this device** to test new values;
blank password fields retain that device's saved SNMP passwords. An authentication
protocol requires its password. With encryption selected and no separate stored
privacy password, the authentication password is reused. Password spaces matter.
**Use a saved vault secret** tests the selected entry; an SSH-only secret may lack
the required SNMP authentication fields. Missing fields now produce readable errors.
Testing keeps inventory/credentials unchanged; explicit SSH tests retain existing
host-key/audit behavior. This correction is source-only after delivered 67.4.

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

Open **Inventory → Endpoints**, apply an optional IP/MAC/switch/port search and
Evidence device filter, then select **Export CSV**. The download contains only
matching results, with one row per IP address (including IPv6); a MAC without IP
still gets a row. Columns include likely switch/port, VLAN, result/confidence,
direct-connection proof, IP freshness and separate candidate/transit/outdated
observations. Ambiguous locations do not get a guessed primary switch/port.
The UTF-8 file supports Chinese names and normal CSV quoting. Any signed-in
viewer can export; opening/exporting does not poll devices or change records.
This historical source update was packaged in 67.4 and remains in 67.6.

## MAC locations, route learning and vendor measurement health — 2026-11-01

- **Endpoints / device ARP-MAC:** Candidate means a possible observation port,
  not physical directness. A known neighbor-facing port is transit evidence.
  Multiple candidates and outdated records are shown separately. Missing neighbor
  discovery is never proof that no downstream switch exists.
- **Inventory → Routing topology:** shows Layer 3 and Combined views, platforms,
  last successful collection, route/interface counts and next action/error for
  every Network device. Collect config + routes uses existing SSH settings,
  performs normal configuration collection and saves a snapshot. It requires
  collection permission and an unlocked vault. Structured methods are not forced
  into CLI fallback. One-hour-old routes are excluded from current graphs; use
  Show outdated route evidence to inspect them. Graph GETs never poll devices.
- **SNMP → device → Vendor profile telemetry:** readable values, units and active
  health rules.  This 2026-11-01 implementation originally exposed one History
  link and 50-row table per measurement; the 2026-11-06 source update above now
  makes grouped trend charts primary and keeps explicit raw history in advanced
  disclosure.  No profile means raw MIB values are not health-scored.
- Optional JSON profile `numeric` fields: positive `scale`, `offset`, `minimum`,
  `maximum`, `warning_above`, `critical_above`, `warning_below`, `critical_below`.
  Threshold comparisons include equality and apply after conversion. Numbers and
  policy ordering are validated. Invalid/out-of-range readings become Unknown.
  Old CPU/memory profiles without health policy are also Unknown. Existing
  enumeration status maps remain; no scripts/expressions are accepted.
- Bundled FortiGate CPU policy: warning >=80%, critical >=95%; memory: warning
  >=80%, critical >=90%, range 0..100. These are adjustable NetConfig defaults.
  Updated rules apply on the next SNMP poll and use existing history/event/alert
  recovery handling. A measurement rule does not grant configuration-write rights.

API consumers: single FDB candidates now return `status=CANDIDATE`, `confidence=LOW`,
`attachment=null`, `observed_location={...}`, `direct_connection_proven=false`.
The summary retains `attached` and adds `candidate`. Candidates cannot automatically
select the source/destination device for a change plan; choose managed devices.

## Save and view NetFlow history — 2026-10-22

Use **Settings → Database → Interface History Store** to configure the History
PostgreSQL connection and password. **Settings → NetFlow → Save flow history
for 24 hours** uses that same connection, but has its own table and fixed
24-hour retention; the interface-history enable checkbox and hours do not
control flow storage. Restart the console after changing NetFlow settings.

**Traffic** offers 5 min through 24 hours; device Traffic uses the past 24 hours.
Saved records survive restarts. Selected period is a filter, not proof that
data exists for the full period. Pending writes, rejected/expired queue rows,
DB read/write/cleanup failures and query truncation are visible. DB failures
use recent memory only, without pretending the result is complete. Above
200,000 saved records per query, choose a shorter period or one exporter;
IP/service filters are applied to those bounded results. Raw detail is latest
100. No new device polling or configuration writes occur when viewing traffic.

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

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Current device and SNMP operator behavior — 2026-10-13

- `/snmp` shows loaded Vendor Profiles and validation errors. Operators with `manage_devices` can upload/validate JSON profiles, reload the registry and remove runtime-installed profiles. Built-in profiles are read-only; mutations require CSRF protection.
- Device SNMP telemetry uses persisted canonical Sensors; raw vendor OIDs remain under Advanced. Opening the view does not itself launch an extra vendor walk.
- Application-only entries hide Platform/SSH/SNMP management fields and management panels, including Current raw, Current configuration, SNMP facts and Config backups. Saving discards stale management values and stores `generic`; System and Network types retain management controls, and mixed types retain the applicable panels.
- Device NetFlow diagnostics explain exporter-IP mismatch (and link to `/traffic`), datagrams without decoded records (v9 template/IPFIX limitation), or nothing received. Global `/traffic` aggregates across exporters. IPFIX/v10 is not decoded.
- Managed console sessions expire after 30 minutes idle or 12 hours absolute; account/auth/role state is revalidated.

Browser/operator acceptance for the newly frozen candidate remains a required LIVE_RC gate. Source inspection in this documentation pass is not browser acceptance evidence.

> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.


## Release 58 / MC-10 Web Console hardening

The MC-9 Dashboard now includes a read-only **Correlation production health** panel showing bounded run/latency/skew/queue information and hard-limit context from persisted/runtime metadata only. Incident investigation includes recent correlation-run evidence (state, mode, facts, hypotheses, latency, skew/out-of-order and replay lineage). Viewer sessions receive no replay/retention mutation controls. The UI states that local qualification does not replace deferred PostgreSQL/AlmaLinux/systemd/SELinux/external-product/scale/clock-skew/HA gates.

## Release 55 / MC-7 Incident hypothesis presentation

Incident detail now includes a **Current hypotheses** section backed only by persisted MC-7 hypothesis records. Each hypothesis shows confidence, supporting/contradicting evidence counts, and rule version while retaining the existing Incident evidence/timeline presentation. Authorized operator-or-higher sessions may invoke **Run correlation**; viewer/read-only sessions can inspect results but cannot run the mutation.

The page explicitly states that correlation does not confirm causation or root cause. Rendering the page or reading hypotheses does not trigger device polling, topology discovery, route collection, connector work, or remediation.


## Release 54 / MC-6 Dependencies UI

The main sidebar adds **Dependencies**. `/dependencies` is a persisted-evidence view: opening or filtering it does not poll any device. Operators can choose a root service entity, bound traversal depth, and explicitly opt into INFERRED candidates. Evidence rows visibly distinguish CONFIGURED, DISCOVERED, INFERRED, and UNKNOWN plus CONFIGURED/FRESH/STALE/UNKNOWN freshness. Excluded evidence states remain visible with the reason they were not traversed.

The page can overlay an NI-7 network path when the operator supplies a managed source device, VRF, and destination prefix. That overlay is computed from existing route evidence only and displays managed-device hops separately from next-hop IP evidence. Ambiguous/incomplete paths stay explicit rather than being guessed. Operator-or-higher sessions can maintain NetConfig service/dependency metadata; viewers receive no mutation forms. These forms do not configure infrastructure.

## Release 53 / MC-5 Incident investigation UI

The Incident detail experience now provides Impact, a Unified Timeline, Related Alerts, Related Changes, Network Evidence, Security Evidence, Infrastructure Evidence, and Raw/Advanced Evidence. Late-arriving evidence is positioned by source time and remains distinguishable from receive time; missing retained evidence is shown as unavailable rather than silently removed or reconstructed. The UI reads durable evidence only and does not increase polling. It intentionally does not label a probable/confirmed root cause in MC-5; dependency context and deterministic hypotheses arrive in MC-6/MC-7.


## Release 52 — Alerts, endpoint lookup, config collection and NetFlow UX

The sidebar now exposes one top-level **Alerts** destination rather than separate Events/Ops Alerts entries. `/alerts` provides Overview, Active Alerts, Events, Maintenance and legacy-history access; `/events` and `/op-alerts` remain compatibility URLs. Active alert actions continue to use the existing role/CSRF controls.

Add/Edit Device now shows the platform's default configuration collection command and an optional read-only alternative command; device detail shows the effective command/source. `/endpoints` adds direct IP/MAC/switch/port search and an evidence-chain column explaining `IP -> ARP/IP-neighbor device -> MAC -> FDB candidate -> likely switch/port`, preserving ambiguous/transit/stale outcomes. NetFlow device presentation now starts with flow/byte/source/destination cards, deterministic traffic observations, top sources/destinations/protocols/destination ports and conversations; raw flow rows are retained under **Advanced**. No UI-only refresh adds device I/O.

## Release 48 — Sensor Model & Evidence Normalization

Release 48 promotes the sensor work from UI-only health cards into a reusable persisted normalization layer. `SensorEngine` stores `sensor_type`, `device`, `resource`, `value`, `unit`, `status`, `message`, `threshold`, `source`, and `updated_at`, with the status contract limited to `OK`, `WARNING`, `CRITICAL`, and `UNKNOWN`. It reads existing NetConfig persistence only and does **not** initiate SNMP/NETCONF/RESTCONF/gNMI/SSH device I/O or change polling frequency.

The generator now derives: device reachability/polling; endpoint FDB/MAC and ARP/IP-neighbor evidence; per-interface status, utilization, error and discard-evidence state; LLDP/CDP topology neighbor/managed/unmanaged counts; and a known semantic Loop Protection summary from mapped MIB values. Unknown raw MIB/OID values remain Advanced/troubleshooting data and do not become invented sensors. Missing ARP, topology, utilization, or discard evidence is represented as `UNKNOWN` with an empty value rather than as zero, `CRITICAL`, or fabricated data.

`GET /api/v1/sensors` is read-only and accepts `device`, `type`, `status`, and bounded `limit` filters. Access requires `analytics:read` or `inventory:read`. Release 48 does not add an Alert Engine, remediation, configuration mutation path, new approval orchestration, or distributed collector runtime.

**Release 48 source qualification (2026-09-20):** focused Sensor Model/API coverage is **14 passed / 0 failed**. The full repository regression was executed in four bounded mutually exclusive groups and totals **236 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent from this archive-derived workspace. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because their executables are unavailable. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux, PostgreSQL live/backup-restore, protocol-service and vendor/device live gates remain **NOT_RUN / DEFERRED**. Final source-artifact integrity qualification and offline RPM build occur after this source/documentation sync and do not promote the project beyond `IMPLEMENTED_TESTING_DEFERRED`.

## Release 48 normalized health semantics

Operator health cards may consume normalized sensors instead of reinterpreting raw rows independently. Green/yellow/red/gray presentation maps to `OK` / `WARNING` / `CRITICAL` / `UNKNOWN`. In particular, missing ARP/IP-neighbor evidence on an L2 switch, missing LLDP/CDP evidence, or missing interface rate counters must render as unknown/no data rather than as an outage. Raw MIB/OID rows remain under Advanced/troubleshooting; only known semantic mappers such as Loop Protection become first-class sensors.

## Release 46 — Operator Health Cards & UX Follow-through

Release 46 implements the operator feedback gathered after Release 45 without changing the NI-7 feature baseline. The user-facing **Desired State** label is now **Configuration Baselines / Templates & Drift**; the underlying desired-state API/data model is unchanged. Operations keeps Structured Changes, Campaigns, Automation Requests, Network Intelligence, telemetry, model packs, and HA/DR, but the default workspace is outcome-oriented and the more technical surfaces are grouped under Advanced operations.

Structured collection profiles are no longer an everyday top-level navigation item. They remain available as **Collection settings** from a device and are explicitly described as network-device read/collection settings for switches, routers, and firewalls. Existing approval behavior is retained as-is; Release 46 does not expand approval orchestration.

The SNMP device page now derives operator-facing health cards from **already-collected DB/cache evidence only**: reachability, polling, interface health, FDB/MAC evidence, ARP/IP-neighbor evidence, topology-neighbor evidence, Loop Protection when mapped MIB values exist, and vendor telemetry status. Opening the page does not trigger an extra poll or vendor walk. Raw SNMP/OID and vendor MIB rows remain available under Advanced/troubleshooting views. The MIB library itself is presented as supporting metadata, not as an operator feature.

The previously documented Central Controller + read-only Site Edge/Collector concept remains a **future architecture item only**. No distributed collector, local site-alert engine, store-and-forward transport, secondary WAN/LTE/SMS path, or distributed execution node is implemented in Release 46.

**Release 46 source qualification:** repository regression executed in bounded groups totals **222 passed / 8 skipped / 0 failed**; the eight skips are seven explicit live/service prerequisites plus the expected Git-index mode skip because `.git` is absent. Focused Web Console/structural coverage is **13 passed**. Legacy selftest is **ALL PASS**; compileall, launcher `py_compile`, and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` and mypy `2.3.1` remain **NOT_RUN** because the executables are unavailable. The dependency-free offline builder emitted `netconfig-2.0.0-46.el10.noarch.rpm` twice byte-identically; independent verification passed and SHA-256 is `5b26c9ae73ac4248171196ee3637f51bd238fed090c4ce3fa820419842f510cd`. Canonical AlmaLinux 10 `rpmbuild`/DNF install-upgrade/systemd/SELinux and other Q-1 live/device gates remain **NOT_RUN / DEFERRED**.

> UI-1 is an operator presentation layer over existing services. It does not create a direct device-write path.

> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.
## Recorded UX direction — baselines, MIB sensor summaries, and collection

Future user-facing wording should describe `Configuration Baselines` as **Configuration Baselines / Templates & Drift**. The intent is to make clear that a baseline can act as a reusable configuration template and that the system can compare observed/current state against that baseline for drift before any remediation is considered.

Keep Structured Changes, Campaigns, Automation Requests, Device Collection/Protocols, and the MIB Library available for now. The existing approval capability also remains, but this documentation decision does **not** expand approval orchestration.

For MIB/SNMP data, normal operator views should emphasize feature-oriented sensor cards and health indicators derived from existing collected evidence—for example `Loop Protection: enabled ports / loop detected / last event`—rather than presenting raw OID rows as the primary experience. Raw MIB/OID detail remains in Advanced/troubleshooting views. UI visualization should reuse DB/cache evidence by default and must not create higher-frequency polling or broader device walks merely to draw cards or status lights.


## Release 45 — Operator UX Simplification

Release 45 addresses operator usability rather than adding a new Network Intelligence phase. The main navigation no longer exposes a duplicate **Network Intelligence** entry because that function already exists inside **Operations**. `/operations` now opens a task-oriented **Overview** explaining which workflow to use for one-off structured changes, desired state, campaigns, telemetry, intelligence, automation requests, model packs, and HA/DR. The repaired automation ledger is renamed **Automation Requests** to make its purpose explicit.

`/protocols` remains route-compatible but is presented as **Device Collection**: current read protocols are shown first, **Collect now** is the normal action, and NETCONF/RESTCONF/gNMI profile editing is placed under an Advanced disclosure. The MIB library now explains that MIBs are dictionaries rather than product features, surfaces only useful counts and lookup by default, and hides the raw file inventory under Advanced. Per-device SNMP pages likewise hide raw OID walks and vendor MIB values under Advanced sections; normal operational interface, ARP, and MAC/FDB views remain first-class.

There is no schema or public REST contract change. Package release advances to `2.0.0-45` because shipped web/runtime source changed. Status remains `IMPLEMENTED_TESTING_DEFERRED`; NI-7 remains the feature baseline and Q-1 remains open.

**Release 45 qualification on the archive-derived workspace:** repository tests executed in four bounded groups total **221 passed / 8 skipped / 0 failed**; the eight skips are seven live/service prerequisites plus the expected Git-index mode skip because `.git` is absent. Focused Web Console regressions cover the Operations overview, single-surface Network Intelligence navigation, Automation Requests HTTP rendering, Device Collection guidance, and MIB purpose/advanced-library presentation. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution remains **NOT_RUN** because the executable is unavailable. The offline RPM builder emitted `netconfig-2.0.0-45.el10.noarch.rpm` twice byte-identically; independent verification passed and SHA-256 is `91cfea8b74a4c9b65472bafd59852513bf30a1adb9d87f5c6be3023e4a246efd`. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux remains `NOT_RUN`.

## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.

Release 44 source-tree qualification on the archive-derived workspace is **219 passed / 8 skipped / 0 failed** with `PYTHONPATH=.`. The eight skips are the seven live/service prerequisites plus the expected Git-index executable-mode skip because `.git` is absent. Focused HTTP regression for `/operations?tab=intents` passes. Legacy selftest is **ALL PASS**; compileall and packaging/tool shell syntax are **PASS**. Ruff `0.16.7` actual execution remains **NOT_RUN** because no Ruff executable is available. The Release 44 offline helper RPM was built twice byte-identically and independently verified; SHA-256 is `446b0cb5ce6d8912bc7813af46b6a05761704a7a84970ca135ff4007237ced91`. Canonical AlmaLinux `rpmbuild`/DNF/systemd/SELinux qualification remains `NOT_RUN`.



## Historical Release 43 console refresh

Release 43 restructures the shared console shell so the primary navigation is rendered as a left sidebar instead of a multi-row top bar. The shared `_CSS` theme is refreshed around the supplied green palette and related focus/selection affordances, and the user-visible organization-specific branding in the header/footer is removed in favor of neutral NetConfig branding. No device-write, approval, schema, or REST semantics change.

## Operations navigation

Open **Operations** from the main console navigation. Six panels are available:

- **Structured Changes** — submit typed resource changes for approval, inspect durable TX pre/post evidence, request rollback, and (admin only) reconcile interrupted transactions.
- **Telemetry** — create/edit/enable/disable/delete gNMI subscriptions, capture bounded samples/windows, run due work, prune retention, and inspect scalar time-series summaries/trends.
- **Model Packs** — inspect built-in/custom packs, effective device bindings and allow-listed resources; admins may create/enable/disable/delete custom packs and bind/unbind devices.
- **Desired State** — create/edit DRAFT revisions, clone, publish (approver/admin), inspect plan/drift, submit PUBLISHED apply requests for approval, and inspect run evidence.
- **Campaigns** — create canary/wave rollouts, start/pause/resume/retry/abort, inspect frozen plan/targets, and submit the next wave through change approval.
- **HA / DR** — inspect readiness and heartbeat history; admins manage ACTIVE/DRAINING/DRAINED node lifecycle; operators record/complete recovery-drill evidence.

## Approval invariant

Structured device changes, desired-state apply, structured rollback, and campaign waves always follow:

`submit intent -> frozen snapshot/hash -> separate approval -> snapshot revalidation -> execute -> verify/audit`

The Web UI cannot mark its own request approved and cannot send arbitrary RPC XML, REST bodies, protobuf requests, or shell commands through these structured operations.

## Roles

- `viewer`: read-only Operations views.
- `operator`: create operational objects and submit change approvals.
- `approver`: operator privileges plus desired-state publish and change request approve/execute.
- `admin`: approver privileges plus structured recovery intake/reconciliation, model-pack lifecycle/bindings, and cluster-node state changes.

Every POST requires the existing session CSRF token. Existing CSP nonce processing remains enforced.

## Telemetry edit boundary

A subscription can be edited only when it is not RUNNING. Its bound device cannot be changed in-place; delete/recreate is required so retained samples and audit history cannot be silently reassigned.


NI-6.6 Health Dashboard: IMPLEMENTED_TESTING_DEFERRED

## Network Intelligence / Health dashboard

The main navigation now links directly to Operations → **Network Intelligence**. The dashboard shows active/new/acknowledged/health counts, explicit Capacity/Failure Risk/Health refresh, managed impact simulation, insight filters/search, durable lifecycle controls, analytics job history, evidence JSON and affected-object drill-down. Insight details link to Topology, Endpoints, Events and Telemetry evidence. Viewer sessions remain read-only. The UI never executes a recommendation; action buttons route operators to Structured Changes, Desired State or Campaigns where normal approval applies.

## NI-7 Network Intelligence operations

`/operations?tab=intelligence` now includes explicit L3 route-evidence entry, VRF/path simulation, route-dependency candidate analysis, recent L3 route evidence, and the existing persisted-insight lifecycle. Viewer sessions remain read-only. Operator forms do not perform configuration changes; the page keeps the approved change-workflow boundary visible.

### NetFlow device-form visibility (Release 50 working baseline)

For devices whose type includes `Network`, the edit form shows the **NetFlow** section immediately and offers **collect NetFlow from this device**. The section is hidden for non-network-only devices and updates dynamically when the device-type checkboxes change. This is a UI visibility fix only; it does not add extra device polling or change NetFlow collector behavior.


## 2026-09-22 — UI/CSS regression review

A fresh console review found and corrected cross-cutting presentation regressions introduced by the CSS/theme consolidation: a second `hidden`/`display:none` conflict on the dashboard no-results message; stale custom properties (`--txt`, `--bad`, `--brass`, `--brass2`, `--muted`); checkbox/radio controls inheriting the global 100% input width; dynamic graph markup bypassing theme classes; narrow-screen header wrapping; narrow-screen table overflow; and long Help inline-code overflow. The strict-CSP renderer still converts server-side `style=` attributes into nonce-authorized generated classes, and representative rendered pages were checked to contain zero residual inline-style attributes after transformation. Browser rendering smoke checks at 1440px and 390px showed no document-level horizontal overflow on Dashboard, Protocols, Settings, Help, or network/application Device Edit pages after the fixes; Network-device NetFlow remains visible while non-network NetFlow remains hidden.

Focused regression: `tests/test_css_regression_review.py`, `tests/test_ui1_web_console.py`, and `tests/test_platform_hardening_ph1.py` pass together. Full repository evidence must still preserve explicit live/integration skips and must not be promoted to `TESTED` or `RELEASED`.

Final review evidence: focused CSS/WebUI/CSP regression is **27 passed / 0 failed**. Bounded full repository regression totals **248 passed / 8 skipped / 0 failed**. The eight skips are the expected source-archive Git metadata check plus seven explicit live PostgreSQL/backup/protocol-service prerequisites. Representative rendered-page Chromium smoke at 1440px and 390px found no document-level horizontal overflow on Dashboard, Protocols, Settings, Help, or network/application Device Edit pages after the fixes. See `CSS_UI_REVIEW_2026-09-22.md`.

## Release 50 MC-2 Sensor transition timeline

The device SNMP health surface now includes **Recent sensor changes** below canonical health cards. It reads durable `sensor_transitions` only and displays time, Sensor type/resource, previous status, and new status. `UNKNOWN` is explicitly described as unavailable evidence, not a failure verdict. Rendering the timeline does not trigger SNMP collection, Sensor refresh, or any other device I/O.

## Release 51 MC-3 Event evidence detail

The Events page now presents normalized domain, severity, event type, affected entity, resource, status, occurrence count, and suppression state. Operators can filter by device and domain. Selecting an event opens a read-only evidence detail panel showing domain, collector/source provenance, entity/resource, status/severity, event time, durable evidence reference, message, and the current related Sensor when available. Rendering this page performs no device collection and does not mutate Sensor state.

## R51-HF1 interactive Topology console

`/topology` now uses an inline dependency-free SVG graph rather than requiring managed devices to appear only through LLDP/CDP rows. Every managed inventory device receives a node. Node state distinguishes `OBSERVED`, `INFERRED`, and `UNKNOWN`; observed LLDP/CDP edges and inferred FDB/MAC paths use separate line styles and evidence labels.

Operators can drag nodes, pan the background, zoom with the mouse wheel, reset the viewport, and clear the saved layout. Current source stores coordinates separately under `netconfig-topology-layout-v2-physical`, `netconfig-topology-layout-v2-l3`, and `netconfig-topology-layout-v2-combined`; moving a node never asserts or modifies a network relationship. The page also retains evidence and identity tables and keeps downstream impact limited to observed direct topology evidence.


## R54.1 Topology views

`/topology` now has three operator views: **Physical**, **Layer 3**, and **Combined**. Layer 3 shows directly connected subnets, resolved managed next-hop edges, VRF, interface, evidence state, collection health, and unresolved/ambiguous next-hop evidence. Combined overlays physical LLDP/CDP/FDB evidence with the L3 graph. Page rendering is read-only and does not poll devices; L3 evidence is refreshed by normal configuration collection.

## R56 / MC-8 Settings / Integrations

Settings now includes **Integrations**, showing configured external evidence sources with Status, Last event, Received, Rejected and Authentication state. Admins may register/update a source, bind an existing enabled `external:ingest` token and enable/disable the source. The page never displays bearer-token plaintext and does not provide external-system action controls. Sanitized raw external evidence remains under Incident Advanced evidence rather than the primary operator summary.

## R63 database/HA settings

The database settings surface includes `cluster_failure_domain`, `cluster_stale_seconds`, and `distributed_task_lease_seconds`. Failure domain is an operator declaration such as rack/AZ/site and is required, with at least two distinct fresh values, before multi-node HA readiness can be true. These settings do not configure PostgreSQL replication or promotion.

## R65 Operator Journey

The Operations Console now includes **Operator Journey**, linking Dashboard/Incident investigation to persisted topology/path analysis, exact MC-11 proposal, existing approval, Structured Change execution, verification/recovery, and post-change evidence. Viewer access is read-only. Operators may create an incident-linked plan and submit only the persisted proposal; approver/admin roles retain approval/execution authority and admin retains recovery reconciliation. Rendering the page never polls devices.

## R66 Diagnostics

Diagnostics now renders a read-only Runtime Supportability snapshot before support-bundle controls. Loading the page does not poll devices. Request responses include `X-Request-ID` so operator-visible failures can be correlated with JSON access/server-error logs.

## R67 Web UI status

R67 adds no Web UI feature or authority. The R65 operator journey and R66 diagnostics/supportability surfaces are frozen; independent browser/operator acceptance is a required `LIVE_RC` gate.

## R67.2 Database settings split

Settings → Database now has two independent panels. **Core Database** controls SQLite/PostgreSQL control-plane storage and refuses to persist a PostgreSQL backend selection unless the protected Core credential, psycopg 3 driver, connectivity, schema bootstrap/migrations and schema revision all pass. **Interface History Store** uses dedicated `if_history_pg_*` fields plus the vault-backed History password. Existing upgrades fall back to legacy shared `pg_*` values only until dedicated History fields are saved. `Test & bootstrap Core PostgreSQL` and `Test History PostgreSQL` are separate actions; the legacy `/db-test` route remains a History-test compatibility alias.
