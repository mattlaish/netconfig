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

New optional notification integrations and email actions: exact OS-approved public HTTPS, dedicated encrypted Vault, durable unknown/no replay, read-only GET and authenticated explicit POST, 10-minute tokens, exact scope/role and transaction/audit. Deployment and native TLS/reverse-proxy qualification NOT_RUN; see current DEVELOPMENT.md for detailed trust/restore/revocation limits.

---

# 2026-12-10 development checkpoint — original PARITY-04 scoped Stop-check and Site availability

Sole exact direct parent: 774-file Central-Stop-Check SHA-256 `5b9c79bcd6565666ecc5ce3f374745c7bb2a09af14b676b4f563944e7ce5db32`. PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Actual reviewed exact acquisition Sensor/Group local SQLite Stop-check, existing Device hold preserved, paired HTTP/TLS, independent scheduled jobs, shared claim/drain, explicit batch cancellation/expiry, current Paused/fresh-after-hold and continuity break. Fresh canonical Site projection captures separate authenticated-path Site SLA evidence pinned to existing pending sample/roster/pairing, bounded agreeing-pair seven-day current-scope HTML availability/coverage and per-Sensor targets, optional UTC+8 weekday business hours. No prior-source credit, no silent history reconstruction, no new remote authority. See `PARITY04_SCOPED_STOP_SITE_AVAILABILITY.md` for exact limits and actual changes. New scope is exact acquisition snapshot (128 jobs); all-Service manual path conservatively refuses held acquisition. Site report is current materialized Sensor scope, 32 Sensors/24,000 rows, not full Site denominator/historical roster/business-service SLA. No independent pause/dependency exclusion, no remote/distributed Stop-check closure, no new Site archive/calendar/target or PARITY-05 expansion. All original 160/15/11 requirements, formal register, historical sections, prior residuals and acceptance retained. R8 frozen, R6/R8 OPEN, R3/R4/R5/R7 PARTIAL, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN, full regression NOT_RUN, scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No actual device, SMTP, native PostgreSQL, live deployment, Git, product version, new stage or RPM. Matching installer NOT_BUILT. Exact current source/clean-extract receipts detached; historical counts not new credit. Preserve prior missing early ~540 MB archive flag.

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

> **2026-12-10 SITE-04 R8 — PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** R8 stop-only mutation is restricted to the exactly approved group and full CIB digest, with durable intent and prepared HOLD. It is not sustained physical fencing or all-writer exclusion. Trusted exclusive administration remains a prerequisite. All preceding historical content follows.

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

# Security

## NetFlow history boundary — 2026-10-22

Raw flow endpoints, ports and counters are now retained for 24 hours in the
History PostgreSQL database when enabled. Restrict DB access/backups accordingly.
Existing History connection/SSL policy and vault password are reused, not copied
into settings. New errors expose operation/exception type, never DSN/password.
SQL values are bound; table/index identifiers are fixed. UUID retries avoid
duplicate inserts, not duplicate observations from different exporters.

Only existing admin/CSRF-protected settings enable history. UDP receive remains
unauthenticated and is not an inventory allowlist; this change does not claim
anti-spoofing, sequence-loss accounting or reliable UDP delivery. Writer queue,
batch/query sizes and DB statement/lock waits are bounded. Invalid counter/port
records cannot poison a batch. Queue drops and DB fallback remain explicit.
Logical expiry is 24 h; physical cleanup needs a running collector and reachable
DB and may lag. External backups may outlive live-table expiry. No new device
configuration authority or production/security qualification is claimed.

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

Risk and authority statements remain visible in operator language: read-only
views do not poll/change devices, proposals require separate approval,
signatures and signer trust remain distinct, and incoming secrets are masked
only where recognized by existing redaction. No security policy is relaxed.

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

Console routes added: `POST /user-access`, `/protocol-delete`, `/protocol-inspect`, `/debug-verify`, `/debug-cleanup`, `/trace-start`, `/trace-stop`; `GET /traces` lists/details existing trace sessions. Existing `POST /debug-create` now accepts `mode=full|device`, `device` and optional `require_signature=1`. Existing `POST /settings-save` accepts `section=evidence`. These remain browser-session routes, not new bearer-token API endpoints.

<!-- documentation-sync: 2026-11-05 -->
> **Canonical project state — 2027-01-02:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.17 / Consolidated Corrective Source Release** (`2.0.0-67.17`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.17 gives one release identity to all source changed after the 67.16 RPM (recorded capability and PARITY slices plus qualification-harness and Q-1 source-gate repairs) adds the R67.17 qualification runner and frozen candidate manifest `R67_17_SOURCE_MANIFEST.json`, and is packaged as an unsigned offline RPM from the stdlib builder (reproducible, verifier PASS); live AlmaLinux/DNF install and all 12 LIVE_RC gates remain NOT_RUN. Release 67.16 was the previous packaged RPM (compact device cards, Combined topology and FortiGate route repairs). **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline artifact checks do not replace live AlmaLinux/device qualification or promote production status. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Current security and credential truth — 2026-10-13

R64 managed sessions implement a 30-minute idle lifetime and 12-hour absolute lifetime, with account disable/delete, password fingerprint and role revalidation. Earlier deferred-expiry notes below describe their historical release only.

Vendor Profiles are validated JSON data with bounded numeric OID roots; executable code, shell/commands, URLs and arbitrary expressions are rejected. Console upload/reload/remove requires `manage_devices` and CSRF; packaged defaults remain read-only. Application-only saves discard SSH/SNMP/enable references and management flags instead of trusting hidden controls. System/Network credential workflows remain applicable.

Public certificate verification uses CA certificates/trust chains; a monitored server's private key is never required on the monitor. Network mutation continues through the existing approval and audit chain. Independent live abuse assessment remains required for the new frozen candidate; this documentation review supplies no new security-test PASS.

> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.

## Current security truth — R67.2

Console session idle/absolute expiry is implemented and enforced by the R64 managed-session runtime: 30-minute idle expiry and 12-hour absolute expiry, with authoritative disable/delete/password-hash/role revalidation on every request. Legacy immediate command surfaces are now server-enforced read-only (`show`/`display`/`get` or exact `/export`); configuration mutation must use the durable approval workflow. Supportability snapshot access is read-only; support-bundle creation/download remains admin-only.

Older phase notes below are retained as historical evidence. Any statement below saying session idle/absolute expiry "remains deferred" describes the historical phase at that time and is superseded by the current truth above.

## Historical security notes

## R60 lifecycle security boundary

Lifecycle snapshots are operational recovery material and may contain the encrypted credential vault, local database and configuration evidence; snapshot directories are therefore mode 0700 and manifests 0600. External master-password files, PostgreSQL password files, evidence-signing keys and configured TLS key/certificate files are fingerprinted for preservation verification and are not copied into exported qualification evidence. Symlinks in preserved local state fail closed. Restore and PostgreSQL rollback switching require explicit confirmation tokens. The R60 wrapper accepts fixed package/file inputs and uses no arbitrary shell-command parameter, `eval`, or generic execution hook. Failure to prove package downgrade, state restore, preservation, or post-rollback CLI state is `RECOVERY_REQUIRED`, not success.

## Q2 qualification-harness security boundary

Q2 qualification tooling is outside the product runtime authority plane. It does not expose arbitrary shell command strings, does not submit device configuration, does not change MC-11 what-if semantics, and does not promote release state. Environment-specific live actions use predefined executable hook filenames from an operator-selected hook directory. Destructive actions require explicit `--allow-destructive` authorization.

Evidence capture is allow-listed and secret-minimized: automatic inventory excludes hostname, interface addresses and environment-variable dumps; logs and optional JSON metrics are size-bounded and redacted for common credential/token/community patterns. Qualification hooks remain responsible for never deliberately writing secrets into result files.


## MC-11 authority and hostile-input controls

Topology planning does not grant configuration authority. Policy evidence and proposal metadata are normalized and proposal objects must match the existing Structured Change schema; unsupported kinds/fields, non-scalar selectors, oversized selector sets, ambiguous endpoint attachment and insufficient path evidence fail closed. Planner/API/UI paths do not call device collection or execution methods, and candidate what-if cannot mutate network state. R64 later adds independent abuse testing for command injection, schema bypass, hostile evidence/parser input and what-if/execute separation.

## Release 58 / MC-10 hardening security boundary

MC-10 adds bounded execution controls, not new southbound authority. Correlation and replay consume persisted evidence only; UI/health/qualification rendering causes no SNMP/SSH/device collection. Replay preview cannot mutate active hypotheses. PostgreSQL advisory locks serialize correlation work only and confer no device, external-product, Structured Change, approval, or arbitrary-command privilege. Runtime retention is deliberately limited to finished correlation-run metadata. Non-deterministic replay detection fails closed and records integrity state. Qualification is evidence-only and cannot approve or release the product.

## Release 55 / MC-7 correlation security boundary

MC-7 is read-mostly decision support over persisted evidence. It does **not** gain SNMP/SSH/NETCONF/RESTCONF/gNMI execution, connector action, remediation, change-approval bypass, Structured Change execution, or arbitrary device configuration authority. The correlation API mutation only updates NetConfig hypothesis metadata.

Cross-entity correlation fails closed unless an exact entity match or trusted bounded MC-6 dependency path exists. Normal dependency traversal accepts active `CONFIGURED` and fresh `DISCOVERED` evidence only; `INFERRED`, `UNKNOWN`, stale, ambiguous, and unresolved relationships do not silently become causal context. Temporal proximity by itself is never sufficient. Supporting and contradicting evidence are both persisted so healthy/recovery evidence cannot be discarded merely because it weakens a hypothesis.

Correlation resource use is bounded: at most 500 facts, 25 hypotheses per run, dependency depth 4, 250 dependency nodes, and 1,000 dependency edges. Rule/version and evidence fingerprints make replay deterministic and auditable. User-facing language explicitly avoids confirmed-causation/root-cause claims.


## Release 54 / MC-6 dependency security boundaries

Service/dependency evidence is metadata, not configuration authority. Web/API dependency mutations can create or refresh NetConfig graph records only; they cannot open device sessions, run commands, change application/database settings, or bypass Structured Changes / Desired State / Campaign controls. Web viewer sessions remain read-only; Web dependency editing requires the dedicated operator-or-higher `manage_dependencies` capability. REST writes require `analytics:write` plus operator-or-higher role.

Dependency traversal is fail-closed. `UNKNOWN`, inactive, and stale discovered evidence is excluded by default; `INFERRED` candidates require explicit opt-in. Cross-tenant input is rejected in the current single-tenant deployment. Entity/metadata sizes and graph depth/node/edge counts are bounded. `DISCOVERED` and `INFERRED` dependencies require durable evidence references, reducing the chance that temporal proximity is silently promoted to production truth.

NI-7 network overlays are read-only and DB-backed. They preserve VRF/destination-prefix scope, stop on ambiguous/incomplete/loop/unmanaged states, and only accept explicit managed `next_device` identities. Next-hop IP values are never converted to managed-device identity. Opening the WebUI or invoking graph/overlay reads does not trigger SNMP/SSH/device polling.

## Release 53 / MC-5 evidence security boundaries

Incident links are references, not a second raw-event store. MC-5 snapshots only bounded timing/source-clock metadata and bounded normalized summaries needed for investigation. Change-event generation intentionally excludes configuration command bodies/secrets. External-event storage enforces bounded normalized metadata and source-event idempotency; it does not grant external systems a connector credential, device session, arbitrary command path, or configuration authority.

The new investigation endpoint remains read-only under `incident:read`; evidence linking remains under existing Incident write authorization. Timeline rendering uses stored evidence only and cannot cause SNMP/device polling. Missing/deleted evidence renders as unavailable instead of being reconstructed or guessed. MC-5 does not promote temporal correlation into a root-cause assertion.


## Release 52 security boundaries

The per-device config collection override does not reuse the unrestricted Run Command surface. It is stored only by existing device-management roles and is revalidated at execution: one bounded line, no chaining separators, `show`/`display`/`get`, or exact `/export` only. Argument-bearing RouterOS forms such as `/export file=...` are rejected because they can write device filesystem state. FortiGate collection uses a native read-only `show full-configuration` profile and intentionally does not mutate `config system console` merely to alter paging. Collected CLI output is validated before scrub/store; empty or recognized command-error output fails closed and cannot become configuration truth. Structured changes, desired state, campaigns, and existing execution authorization remain unchanged.

MC-4 alert convergence does not grant alert evidence any remediation authority. Sensor/Event/Alert state is observational; `UNKNOWN` remains missing evidence and does not qualify as critical by itself. Endpoint FDB inference remains non-authoritative path evidence and never fabricates direct adjacency or a unique access port. NetFlow analysis is deterministic aggregation only and does not label traffic malicious or causal without evidence.


## Release 46 — Operator Health Cards & UX Follow-through

Release 46 implements the operator feedback gathered after Release 45 without changing the NI-7 feature baseline. The user-facing **Desired State** label is now **Configuration Baselines / Templates & Drift**; the underlying desired-state API/data model is unchanged. Operations keeps Structured Changes, Campaigns, Automation Requests, Network Intelligence, telemetry, model packs, and HA/DR, but the default workspace is outcome-oriented and the more technical surfaces are grouped under Advanced operations.

Structured collection profiles are no longer an everyday top-level navigation item. They remain available as **Collection settings** from a device and are explicitly described as network-device read/collection settings for switches, routers, and firewalls. Existing approval behavior is retained as-is; Release 46 does not expand approval orchestration.

The SNMP device page now derives operator-facing health cards from **already-collected DB/cache evidence only**: reachability, polling, interface health, FDB/MAC evidence, ARP/IP-neighbor evidence, topology-neighbor evidence, Loop Protection when mapped MIB values exist, and vendor telemetry status. Opening the page does not trigger an extra poll or vendor walk. Raw SNMP/OID and vendor MIB rows remain available under Advanced/troubleshooting views. The MIB library itself is presented as supporting metadata, not as an operator feature.

The previously documented Central Controller + read-only Site Edge/Collector concept remains a **future architecture item only**. No distributed collector, local site-alert engine, store-and-forward transport, secondary WAN/LTE/SMS path, or distributed execution node is implemented in Release 46.


> **Roadmap disposition — 2026-09-24:** **R59 / MC-11 is the final Monitoring & Correlation functional slice.** Do not create MC-12. After R59, stop feature expansion and use the Release / Qualification track: **Q2 Production Qualification Campaign → R60 Appliance Reliability & Lifecycle Hardening → R61 Scale & Performance Qualification → R62 PostgreSQL / Concurrency / Recovery Hardening → R63 HA / Failure-Domain Engineering → R64 Security Hardening & Independent Abuse Testing → R65 Operator Workflow Completion → R66 Observability / Supportability → R67 Release Candidate / Full Artifact Qualification → R68 v2 Production Release Decision**. Simulation never counts as live PASS; mandatory gates use `PASS / FAIL / BLOCKED_ENVIRONMENT / NOT_RUN`.
## Future Site Edge / Collector security boundary

The recorded distributed design keeps collection and execution separated. Site Edge/Collector nodes are **read-only by default** and may use only bounded collection operations such as SNMP GET/WALK, NETCONF GET/read, RESTCONF GET/read, and gNMI subscribe/read. Possession of collection credentials must never imply permission to mutate device state.

Collectors must not expose arbitrary SSH, shell, generic RPC, arbitrary REST body forwarding, or configuration push by default. Future distributed writes require a separate **Execution Node** or an explicitly enabled execution role, with independent authorization and the existing frozen-plan, approval/authority, execute-time revalidation, verification, recovery, and audit controls.

Site isolation is expected: local evidence and alerts must remain available locally and be synchronized after reconnect. Fallback notification paths, if implemented later, must use separately protected credentials and bounded destinations.


## Release 44 — Intent Automation Operations Repair

Release 44 fixes a real Web Console defect in `Operations -> Intent Automation`: `_TABS` accepted `tab=intents`, but `_operations_page()` had no `intents` renderer entry, so `GET /operations?tab=intents` raised `KeyError: 'intents'` and returned a server-error page. The renderer map now routes to `_ops_intents()`, which provides a read-only durable automation-request ledger plus links into the typed Structured Change / Desired State / Campaign creation paths. It does not create a direct network-write path; execution remains behind frozen snapshots, separate approval, current-snapshot revalidation, verification, and audit.

HTTP-level regression coverage now requests `/operations?tab=intents` and requires a `200` response with the Intent Automation content instead of a server error. Release 43's left sidebar, supplied green theme, and neutral NetConfig branding are preserved. There is no schema or public REST contract change. Package release advances to `2.0.0-44` because shipped runtime source changed.


## Historical security/roadmap disposition

**Historical session-policy note (superseded by R64):** No new feature phase is assigned. Existing security debt such as console session idle/absolute expiry remains deferred until explicitly selected; it must not be silently treated as the next phase. Q-1 security-relevant live qualification remains open and evidence-driven.

## Release 34 / UI-1 security boundaries

UI-1 adds no direct network-write primitive. Structured changes, desired-state application, rollback, and fleet waves are submitted as durable automation change requests. Approval reviews a frozen resolved snapshot and SHA-256; approval/execution revalidates the current resolved snapshot and fails closed on drift.

Web role boundaries mirror the service/API plane: viewers are read-only; operators may create operational objects and submit approvals; approvers may publish desired-state revisions and approve/execute CRs; only admins may mark/reconcile interrupted structured transactions, manage model packs/bindings, or change cluster-node lifecycle state. CSRF is required for every UI mutation. Strict CSP nonce processing and `script-src-attr/style-src-attr 'none'` remain unchanged.

**Historical session-policy note (superseded by R64):** Telemetry edits cannot change the bound device and cannot modify a RUNNING subscription. This prevents retained sample/audit history from being silently reassigned. Session idle/absolute expiry remains explicitly deferred security debt and was not implemented by UI-1.


## Release 33 security invariants

Release 33 preserves the existing fail-closed boundaries and adds the following mandatory controls:

- a network mutation must reference an approved durable `change_requests` record; a CLI/API boolean cannot self-authorize a write;
- the exact automation snapshot is hashed at submission and checked again at approval/execution; device target, desired-state revision, campaign target set or model-pack changes after submission fail closed;
- PH-4 accepts only model-resolved typed resources/selectors/values and protocol-specific generated payloads; arbitrary NETCONF RPC XML, RESTCONF URL/body forwarding and arbitrary gNMI protobuf/Set passthrough are not exposed;
- structured transactions persist pre/post hashes/values, verification state, rollback state, idempotency identity and recovery state without storing credentials;
- `RECOVERY_REQUIRED` prevents blind replay when remote state is uncertain; explicit reconciliation/recovery is required;
- desired-state compensating rollback occurs in reverse order and campaign retry identities are stable across crash/re-entry;
- HA DRAINING/DRAINED nodes reject new automation work and relinquish singleton scheduler leadership; this is control-plane coordination, not database HA/failover;
- telemetry persists bounded sanitized JSON/scalar observations and does not persist credential material or unbounded stream buffers;
- custom model packs are validated against path/selector/resource allow-lists and cannot introduce arbitrary URLs, traversal, shell content or generic protocol payloads.

**Historical session-policy note (superseded by R64):** Session idle/absolute expiry remains deliberately deferred security debt and is unchanged.

> **Historical continuation pointer (superseded):** use **Release 59 / MC-11 Topology-Aware Change Planning** (`2.0.0-59`) as the active full-source baseline once the final artifact gate below is frozen. Preserve `IMPLEMENTED_TESTING_DEFERRED`; do not promote to `TESTED` or `RELEASED` based on source simulation. MC-11 is the final functional slice and does not add direct execution authority. The immediate next track after artifact freeze is **Q2 Production Qualification Campaign**, not MC-12.

## Q-1 production qualification security boundaries

- PostgreSQL core backups use only fixed `pg_dump` arguments derived from validated settings; restore uses fixed `pg_restore` arguments. No generic command/option passthrough exists.
- PostgreSQL passwords never appear in argv, returned JSON, logs, or audit detail. When a password is required, Q-1 creates a private temporary directory and mode-0600 `PGPASSFILE`, then removes it after the subprocess exits.
- `PGSSLMODE` follows the configured core `pg_sslmode`; backup/restore is non-interactive (`--no-password`) and fails closed when credentials/tools/TLS policy are insufficient.
- Backup output is atomic, mode 0600, and accompanied by a mode-0600 SHA-256 sidecar. Restore requires an explicit SHA-256 or valid sidecar and fails on mismatch.
- Destructive restore requires the literal confirmation `RESTORE_DATABASE` and refuses the configured active core database as a target. Q-1 intentionally restores only to a separate drill/standby database; promotion is an external controlled database operation.
- The recovery-safe restore branch does not initialize the active core database first, so a failed production core cannot block restoration into a separate recovery target. Because that path cannot rely on the failed DB audit trail, operators must preserve shell/change-ticket evidence for the recovery action.
- AlmaLinux install qualification is deliberately double-gated (`--install` and `NETCONFIG_Q1_ALLOW_INSTALL=1`) to prevent accidental mutation of a non-disposable host.
- Q-1 does not change the explicitly deferred console session idle/absolute expiry policy.

## Historical hardening checkpoint

The built-in console remains stdlib-only. It now supports optional built-in TLS, failed-login throttling keyed by peer IP + normalized username, failed/successful authentication auditing, JSON security/access logs, secure-response headers, health/readiness endpoints, and Prometheus-text metrics. HSTS is emitted only when the built-in server is actually serving TLS.

The enforced CSP is intentionally transitional because the legacy UI still contains inline style attributes and inline event handlers. It enforces restrictive default/base/object/frame/form/connect boundaries while temporarily allowing inline script/style. A stricter nonce-based CSP is emitted in report-only mode so route/template extraction can remove those inline constructs without breaking the console.

## Service credential bootstrap

Preferred unattended vault unlock is systemd `LoadCredential=`. NetConfig reads `$CREDENTIALS_DIRECTORY/vault-master` automatically. A root-controlled `NETCONFIG_MASTER_FILE` is the migration/non-systemd alternative. `NETCONFIG_MASTER` remains supported only as a legacy compatibility path and should not be the production recommendation.

Never put device passwords, SNMP secrets, SMTP credentials, vault plaintext, or private keys in logs, metrics, settings JSON, command-line arguments, or repository files.

## Remediation safety

Remediation now fetches the live configuration immediately before execution, computes a semantic plan against the baseline, emits vendor negations where supported, arms an automatic rollback guard, applies the plan, re-fetches configuration, verifies semantic convergence, and only then cancels/confirms the rollback guard. Platforms without an implemented automatic rollback primitive fail closed for remediation.

Remediation is also fail-closed when the stored baseline was scrubbed. A sanitized baseline is evidence, not an executable desired-state source, and must never be pushed back to a device.

Current automatic rollback support:

- Cisco IOS / ASA / Arista EOS: timed `reload in 5`, cancelled only after verification.
- JunOS: `commit confirmed 5`, confirmed only after verification.
- Cisco NX-OS, Comware, MikroTik, Generic: remediation is blocked until a tested automatic rollback strategy exists.

Real-vendor lab validation remains required before calling these guards production-validated.

## Known security debt — session lifetime (DEFERRED)

**Explicitly deferred:** console sessions currently have no idle timeout or absolute expiry. Session tokens persist in process memory until logout or process restart. This is a known security weakness for an administrative console.

Do not silently change this behavior in the current hardening slice. A future dedicated session-lifecycle change must add, at minimum:

- idle expiration;
- absolute lifetime;
- expired-session cleanup;
- session rotation on authentication / privilege transition where applicable;
- logout/expiry audit evidence;
- tests for expiry, concurrent requests, CSRF behavior, and clock-boundary cases.

Until that work lands, deployments should treat console token theft as valid for the lifetime of the server process and rely on TLS, host access control, short administrative exposure windows, and explicit logout as compensating controls.

## Scoped API tokens

API bearer tokens are separate from console session cookies. Tokens are generated randomly, stored only as SHA-256 hashes, mapped to an existing NetConfig role, constrained by explicit read scopes, and auditable by token name. The plaintext token is returned only once at creation. The fleet inventory/topology/drift/compliance/audit surfaces remain read-only. Diagnostic bundle creation/download and D.5 incident lifecycle operations are narrow operational endpoints, not arbitrary device-configuration APIs. Revoke unused tokens promptly. The server refuses bearer-token authentication over cleartext non-loopback HTTP; use built-in TLS or a loopback reverse-proxy backend.

## Syslog-triggered collection boundary

The UDP syslog receiver is disabled by default, bounded by queue size/message size, and defaults to non-privileged udp/5514. A configuration-change event triggers collection only when the UDP peer source IP exactly matches an inventory device. Deployments using relays/NAT must not assume embedded syslog host fields are trusted; trusted-relay identity validation is future work.


## Diagnostic Bundle Security Boundary

Support bundles must be treated as sensitive operational artifacts. The D.5 foundation applies redaction before export and records a redaction report. Future bundle extensions must preserve exclusion of passwords, tokens, SNMP communities, vault secrets, OAuth secrets, and private keys.


## Slice D.5 Phase 3B — Diagnostic API Foundation (2026-09-10)
- Added read-only debug bundle API foundation.
- Added debug:create and debug:read API token scopes.
- Bundle creation remains secret-redacted and audited.
- Status: IMPLEMENTED_TESTING_DEFERRED.
- Deferred: Diagnostics UI, download workflow, incident correlation, protocol trace capture.


## D.5 Phase 3D — Enterprise Diagnostic Operations

Status: IMPLEMENTED_TESTING_DEFERRED

Added secure debug bundle download API foundation, debug:download scope, RBAC/audit integration. Deferred: incident workflow, signed manifests, retention scheduler UI.


## D.5 Phase 4A incident security boundary

Incident records are operational metadata and may themselves be sensitive. The Phase 4A API therefore separates `incident:read` from `incident:write`; write scope requires an operator-or-higher token role both when a token is created and again at HTTP request time. Incident writes are constrained to validated model operations rather than arbitrary SQL or filesystem access.

Diagnostic bundle association is name-based only. A linked bundle must be a single basename ending in `.tar.gz` and must exist beneath the managed NetConfig `debug-bundles` directory when used through the production Manager. Paths such as `../bundle.tar.gz` are rejected. Linking does not copy, decrypt, or inspect bundle payloads.

**Historical session-policy note (superseded by R64):** All incident create/update/status/link/unlink actions append audit evidence containing actor, incident ID and bounded metadata; they must not contain credentials or bearer tokens. Timeline aggregation, support-case export and evidence signing are deliberately deferred so Phase 4A does not create an unreviewed evidence trust model. Console session expiry remains unchanged/deferred.


## D.5 Phase 4B incident timeline security boundary

Incident evidence correlation is reference-only. `incident_evidence_links` stores source type/reference plus bounded link metadata; it does not persist copied syslog messages, audit detail, compliance reports, device configuration text, credentials, or bearer tokens. Supported source types are a fixed allow-list (`audit`, `syslog`, `collection`, `compliance`, `drift`) and are resolved with fixed queries rather than caller-provided table/SQL names.

Evidence is existence-validated at link time. Drift references additionally require bare archived configuration filenames and are resolved through `ConfigStore.read_version()` traversal controls. A drift link pins immutable baseline/current archive stamps so later collections cannot silently rewrite the historical comparison. If retention or an administrator later removes an authoritative source, the incident timeline retains the reference and marks it unavailable rather than manufacturing replacement evidence.

**Historical session-policy note (superseded by R64):** Timeline/evidence reads require `incident:read`. Evidence link/unlink requires `incident:write` plus operator/approver/admin role through the same double-check used for other incident mutation. Every link/unlink operation emits incident-targeted audit evidence. Phase 4B does not add automatic correlation, case export, signatures, protocol payload capture, or broader filesystem access. Console session expiry remains unchanged/deferred.


## D.5 Phase 4C support-case export security boundary

Support-case export is a distinct sensitive operation. API creation/download requires the dedicated `incident:export` scope and an operator/approver/admin token role; `incident:read` alone may list export metadata but cannot create or download an archive. The CLI remains host-operator authority and all create/download operations append Incident-targeted audit evidence.

The exporter accepts only diagnostic bundle basenames already linked to the target Incident. Explicitly selected unlinked, traversal-style, or missing bundle names fail closed. Default all-linked export may record a linked-but-retained-away bundle under `missing_linked_bundles`, but it never invents replacement evidence. Case exports are bounded to 32 embedded diagnostic bundles and 512 MiB aggregate diagnostic-bundle input. Download revalidates the managed archive against the durable recorded size and SHA-256; an integrity mismatch fails closed and emits `incident_case_export_integrity_failure` audit evidence.

Case indexes preserve the Phase 4B provenance model: `timeline-references.json` contains only source type/id/link/timestamp/availability fields and `evidence-links.json` contains Incident-owned link metadata/reference pointers. Raw authoritative syslog messages, external audit details, compliance report bodies and device configuration contents are not copied into these indexes. Linked diagnostic bundles are copied byte-for-byte as opaque `.tar.gz` files and are not extracted or rewritten.

**Historical session-policy note (superseded by R64):** Phase 4C originally provided SHA-256 integrity only. Phase 4D now adds optional Ed25519 manifest signatures and independent signer-fingerprint trust pins; private signing material remains outside exported evidence and NetConfig state. Free-text Incident/case metadata applies bounded credential-assignment redaction before export, but operators must still treat case exports as sensitive restricted data. Console session idle/absolute expiry remains deliberately deferred and unchanged.


## D.5 Phase 4D evidence-signing security boundary

Phase 4D uses the system OpenSSL binary through fixed argument vectors and never executes a configured shell command. Only Ed25519 private keys are accepted. The private key is resolved from `$CREDENTIALS_DIRECTORY/evidence-signing-key.pem` first or `NETCONFIG_EVIDENCE_SIGNING_KEY_FILE` second, must be a regular non-symlink file, is size-bounded, and must have no group/world permission bits. NetConfig never copies the private key into SQLite, `settings.json`, audit details, support bundles, case exports, or release artifacts.

A signed evidence archive contains `manifest.json`, `manifest.sha256`, `manifest.signature.json`, and `manifest.public.pem`. Verification is extraction-free: archive paths are validated, links/devices are rejected, the archive must have one top-level root, unexpected regular files are rejected, every manifest payload is streamed through SHA-256 and size validation, the manifest digest is checked, and then the Ed25519 signature is verified.

The embedded public key is convenience material, not a trust anchor. A cryptographically valid signature returns `trusted=false` unless its SHA-256 SubjectPublicKeyInfo fingerprint matches an independently supplied/configured trust pin. Support-case records also retain the signer fingerprint captured at creation and signed downloads require the archive signer to match that durable record. When configured trust pins exist, signed case download fails closed if none match. Multiple trust pins may overlap during planned key rotation.

Signing is backward-compatible by default: legacy unsigned archives remain usable. Operators may require signed creation per command (`--require-signature`), globally with `NETCONFIG_EVIDENCE_SIGNING_REQUIRED=1`, or via `evidence_signing_required` in settings. A configured but malformed/insecure/wrong-type signing key always fails closed rather than silently producing unsigned output.

**Historical session-policy note (superseded by R64):** Phase 4D does not create certificates, manage a CA, store CA keys, expose arbitrary OpenSSL operations, or claim HSM/KMS attestation. External HSM/KMS signer adapters remain future work if required. Protocol traces are still Phase 4E. Console session idle/absolute expiry remains deliberately deferred.


## D.5 Phase 4E protocol-trace security boundary

Protocol trace capture is opt-in and bounded, not a packet-capture or terminal-recording feature. Sessions require an inventory device and currently support only implemented `cli_ssh` or `snmp` capture providers. TTL is capped at 3600 seconds, event count at 5000 and serialized trace metadata at 8 MiB per session; reaching a budget stops further capture while preserving evidence.

CLI/OpenSSH traces persist command metadata, status, duration and byte counts but never terminal output. Commands matching password/secret/community/key/token patterns are replaced with a fixed `<redacted-sensitive-command>` marker before persistence. No hash derived from the original secret-bearing command is retained. SNMP traces persist target/port/attempt, status, latency and byte counts only; request/response packet bodies, v2c communities and v3 auth/priv material are excluded. General metadata also passes an allow-by-structure redactor for credential-like keys and assignments.

`trace:capture` requires operator-or-higher role; `trace:read` may be delegated independently. Start/stop/expiry/budget events are audited. Trace sessions linked to Incidents are reference-only evidence; case/debug exports include only the sanitized trace records. Historical Phase 4E behavior was provider-not-implemented. PH-3 enables NETCONF/RESTCONF/gNMI metadata trace providers while retaining bounded, secret-safe capture. Console session idle/absolute expiry remains deliberately deferred.


## D.5 Phase 4F Incident Web Console security boundary

The Incident Web Console is a presentation/orchestration layer over the existing Incident, evidence, protocol-trace, diagnostic-bundle and support-case services. It does not add a parallel state store or bypass their validation. All authenticated roles may read the Incident register/detail views; mutation controls are shown and accepted only for operator/approver/admin sessions.

Every browser mutation uses the existing per-session CSRF token. Lifecycle updates are still validated by the Incident state machine. Evidence and bundle links still pass their authoritative existence/path checks. Trace stop additionally verifies the target trace belongs to the Incident named by the form, preventing cross-Incident stop requests. Support-case download calls the existing `record_download()` integrity/signature/trust path before chunked streaming.

Incident-controlled title, description, tags, evidence notes and trace summaries are HTML-escaped before rendering. Regression coverage includes stored markup/XSS payloads and viewer download denial. Phase 4F does not change the explicitly deferred console idle/absolute session-expiry policy.


## D.5 closeout retention safety

**Historical session-policy note (superseded by R64):** Diagnostic maintenance is opt-in and disabled by default. Count-based support-bundle cleanup only operates inside the managed `debug-bundles/` directory. Case-export age cleanup removes only the managed archive file and preserves the durable database record/provenance. Protocol-trace age cleanup excludes ACTIVE traces and every trace linked to an Incident, preventing the generic retention worker from silently destroying Incident evidence. Every maintenance pass writes an audit summary. Session idle/absolute expiry remains separately deferred by project direction.


## Network Intelligence NI-1 correlation security boundary

Endpoint correlation uses read-only SNMP-derived evidence. `ip_neighbors` and `vlan_fdb` contain addresses, interface identifiers, VLAN/FDB identifiers, state/status and timestamps; they do not contain SNMP communities, SNMPv3 authentication/privacy material or raw BER packets. Existing protocol-trace protections remain unchanged.

Correlation is intentionally conservative. Q-BRIDGE FDB IDs are not assumed to equal VLAN IDs; VLAN is emitted only when `dot1qVlanFdbId` supplies a unique mapping. LLDP/CDP-facing ports are marked transit, multiple direct candidates remain `AMBIGUOUS`, and evidence outside the configured freshness budget becomes `STALE`. This avoids turning uncertain forwarding observations into authoritative access-port identity.

The read API uses the separate `endpoint:read` scope. NI-1 adds no remote write/enforcement endpoint. Representative vendor behaviour remains qualification debt.


---

Historical NI-1 documentation snapshot: `netconfig_network_intelligence_ni1_markdown_refresh_FULL_source_baseline_2026-09-11.zip`. That Q-1 FULL source artifact is historical; the current working-tree applicability is declared in the canonical header.

## Network Intelligence NI-2 identity / impact security boundary

NI-2 treats topology identity as evidence, not authority. Managed-neighbour resolution requires unique normalized identity tokens; token collisions and contradictory observations fail closed to `AMBIGUOUS`. Fuzzy name matching is intentionally not used. LLDP localPortNum is retained as LLDP provenance and is never reinterpreted as IF-MIB ifIndex.

Downstream impact follows only stored `RESOLVED` managed adjacency and uses bounded, cycle-safe traversal. `AMBIGUOUS` and unmanaged observations are excluded. The result is labeled `observed_managed_l2_adjacency`; it must not be represented as routing reachability, STP forwarding state, service dependency, or physical/power dependency. NI-2 is read-only from the API perspective and reuses `topology:read`.

## Network Intelligence NI-3 trap/event security boundary

The NI-3 receiver accepts bounded SNMP v1/v2c Trap datagrams only. Community strings are parsed only to identify the message envelope and are never persisted, logged or exposed through APIs. SNMPv3 traps fail closed until USM authentication/privacy verification exists, and INFORM requests fail closed because no acknowledgement path is implemented. Unknown enterprise traps preserve only the trap OID and allow-listed metadata. Dependency suppression is advisory and follows only NI-2 `RESOLVED` managed-L2 adjacency with bounded depth and TTL; ambiguous or unmanaged edges are excluded. Targeted re-poll is read-only, rate-limited per managed device, and cannot execute configuration changes.


## Network Intelligence NI-4 alert/report security boundary

**Historical session-policy note (superseded by R64):** NI-4 consumes only normalized NI-3 events. Dependency-suppressed events and events below the configured severity floor are not promoted to operational alerts. Maintenance windows suppress promotion only; they do not erase or rewrite the underlying event evidence. `alerts:write` and `reports:write` require operator/approver/admin, while browser writes also require CSRF. SMTP credentials continue to come from the existing vault/OAuth paths and are never persisted in delivery rows. Notification delivery is durable but bounded by a configured maximum-attempt count and exponential-backoff cap. Scheduled reports persist aggregate counts/state summaries only; they do not copy raw SNMP packets, communities, configuration bodies or credential material. The old monitor-rule alert engine remains separate to avoid silent semantic migration. Session idle/absolute expiry remains intentionally deferred.

## PH-1 Web-console CSP and rendering hardening

**Historical session-policy note (superseded by R64):** Every HTML response generates a fresh CSP nonce. Enforced CSP authorizes first-party script/style elements only with that nonce, rejects `script-src-attr` and `style-src-attr`, and retains `default-src 'self'`, `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`, `form-action 'self'`, no-referrer and no-store boundaries. Server-rendered inline styles are normalized into deterministic generated classes inside one nonce-authorized style element. HTML inline event attributes were removed. PH-1 does not implement idle/absolute session expiry; that debt remains explicitly deferred.

## Platform Hardening PH-2 — PostgreSQL core security boundary

- SQLite remains the default and is explicitly single-node; it must not be represented as HA/distributed storage.
- PostgreSQL core mode is explicit and fail-closed. Driver import, connection, schema bootstrap, or schema-revision failures prevent normal Manager startup rather than silently falling back to SQLite.
- The core PostgreSQL password is needed before the encrypted NetConfig vault can be opened. It therefore comes from a protected file/systemd credential (`postgres-core-password`), with `NETCONFIG_DB_PASSWORD` retained only as a legacy environment fallback. It is never persisted in `settings.json`, audit records, diagnostic bundles, or API responses.
- Operators should use `sslmode=require`, `verify-ca`, or preferably `verify-full` according to their PKI. PH-2 does not disable TLS verification automatically.
- PostgreSQL advisory locks coordinate singleton schedulers only; they are not an authorization boundary.
- Distributed task payloads are application data, not a secret transport. Credentials/tokens/private keys must not be placed in task payload JSON.
- SQLite→PostgreSQL migration refuses a non-empty target by default to prevent accidental live-database merges.
- `/readyz` reports backend/revision/node metadata but never database passwords or connection secrets.


## PH-3 structured southbound security boundary

- Protocol profiles persist only non-secret configuration and vault secret labels. Usernames, passwords, SSH keys/passphrases, client-certificate paths/passwords, and other device credentials are resolved from the encrypted vault at execution time.
- Device hosts are validated as host/IP values; URL-like, userinfo-bearing, path-bearing, multicast, unspecified, and otherwise invalid targets fail closed before structured transport setup.
- NETCONF uses the SSH `netconf` subsystem, bounded server-hello and RPC reads, and safe XML parsing that rejects DTD/entity declarations and excessive depth/node counts. Only fixed internal `<get>` and `<get-config>` requests are emitted; caller-supplied RPC XML, shell/CLI tunnelling, `edit-config`, and generic RPC passthrough are not exposed. Requested datastores must be advertised. Candidate, startup, writable-running, confirmed-commit, rollback-on-error, validate, and xpath are capability evidence, not permission to issue arbitrary writes. Base-1.1-only chunk framing remains explicitly deferred and fails closed.
- RESTCONF is HTTPS-only. TLS verification is mandatory by default; disabling verification requires the explicit lab-only `NETCONFIG_ALLOW_INSECURE_STRUCTURED_TLS=1` environment gate. Optional CA bundles and vault-resolved client certificate/key material are supported. Discovery and data paths are validated against an allow-list; arbitrary URL, host, method, path, query, and body forwarding is not exposed. Content types and JSON/XML body sizes are bounded and validated.
- The only PH-3 structured write primitive is an internal RESTCONF JSON subtree replacement. It is not exposed as generic Web/API/CLI mutation, requires a named actor plus `approved=True` and a post-read verifier, performs pre-read, conditional PUT when an ETag is available, post-read verification, and best-effort pre-image rollback on failure. Unsupported rollback or verification semantics are explicit rather than silently treated as safe.
- gNMI uses an allow-resolved absolute `gnmic` binary for Capabilities, Get, and bounded ONCE Subscribe. Paths use a typed parser; deadlines and response-size limits are enforced. TLS verification is fail-closed by default, CA/mTLS material is resolved at runtime, secret fields exist only in a mode-0600 ephemeral config, and credentials never appear in argv. gNMI Set and arbitrary protobuf/request passthrough are not exposed.
- Structured collection failure is fail-closed by default. CLI fallback requires explicit per-device `allow_cli_fallback`; no automatic downgrade is performed.
- Protocol trace integration remains metadata-only. Request/response bodies, RPC XML, protobuf material, authorization headers, usernames, passwords, tokens, and private-key material are excluded from trace payloads and error strings are secret-redacted.
- `protocol:write` remains operator-or-higher; browser profile changes/collection retain authenticated session RBAC and CSRF. New read endpoints require `protocol:read`.
**Historical session-policy note (superseded by R64):** - Session idle timeout / absolute session expiry remains deliberately deferred and was not changed by PH-3.

PH-3 remains `IMPLEMENTED_TESTING_DEFERRED`: offline/fake-driver evidence does not qualify real NETCONF/RESTCONF/gNMI devices, TLS/mTLS interoperability, packaged `gnmic`, vendor-specific behavior, live PostgreSQL/OpenSSH/Net-SNMP services, or AlmaLinux RPM/systemd deployment.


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

Status: `PLANNED`

Scope:

- SNMP polling
- gNMI telemetry
- Streaming metrics
- Interface statistics
- CPU/memory/environment telemetry
- Time-series storage
- Trend analysis
- Performance baseline

## NI-6 — Discovery Analytics

Status: `PLANNED`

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

## NI-6.4 Failure Risk security boundary

Failure-risk analysis is observation-only. Inputs are normalized against an explicit allow-list and unknown signal types/severities fail closed. Tenant identity is supplied by trusted caller context; a tenant value embedded in a signal payload is ignored. Evidence stores only bounded source identifiers/metric/value fields used by the analyzer. The returned insight has no command, configuration, shutdown, remediation, or automatic action surface. Any future action must traverse the existing operator/change/SOAR approval boundary.



NI-6.6 Health Dashboard: IMPLEMENTED_TESTING_DEFERRED

## NI-6 analytics security boundary

`AnalyticsService` is evidence-only. It can persist, acknowledge, resolve and expire insights and can run bounded analysis/simulation. It cannot call transport/device-write functions. Capacity and Failure Risk derive from normalized evidence. Impact uses the existing resolved managed NI-2 directional topology and does not traverse unmanaged/unresolved adjacency. Web analytics mutations require CSRF plus operator-or-higher role; API mutations require `analytics:write` plus operator-or-higher role. Viewer/API read paths cannot trigger analysis as a side effect. Any remediation is performed only by navigating to the existing Structured Changes / Desired State / Campaign request/approve/execute safety plane.

## NI-7 L3/VRF intelligence boundary

- Route observations may identify a `next_device` only when it is already a managed inventory object; next-hop IP addresses are never promoted to device identity by inference.
- Path simulation is strictly scoped to one explicit VRF and destination prefix, with bounded hop count and loop detection. Missing, unmanaged, mixed terminal/non-terminal, or distinct multipath next-device evidence stops traversal.
- Route-dependency analysis reports **dependency candidates** and observed alternates; it does not claim outage or select an ECMP/FIB winner without authoritative forwarding evidence.
- NI-7 analytics cannot execute network changes. Any operator remediation must enter the existing approval-gated Structured Changes, Desired State, or Campaign plane.

## MC-3 operational-evidence boundary

MC-3 keeps operational-event metadata fail-closed through an explicit bounded allow-list. Sensor-transition provenance permits only transition identifiers/keys/types, bounded previous/new status/value fields, and transition reason in addition to the pre-existing safe trap/syslog metadata. Raw SNMP packets, community strings, arbitrary collector dictionaries, credentials, and secret material are not accepted into the normalized event store. Event API/UI additions are read-only and retain the existing `events:read` scope/session authorization boundary.

## R51-HF1 security notes

- Standard SNMPv3 AES-192/AES-256 and explicit Cisco/Reeder compatibility modes are separated so protocol selection cannot silently use the wrong privacy-key derivation variant.
- Topology CLI discovery unlocks the Vault only in the current process; secrets remain subject to existing Vault handling and are not printed by the topology command.
- FDB-derived topology is non-authoritative and labelled `INFERRED`; it cannot become direct adjacency or downstream-impact truth merely through MAC correlation.
- Drag/drop topology layout is local browser presentation state only. It creates no server-side topology assertion, configuration change, device action, or approval bypass.
- `GET /api/v1/topology/graph` is read-only and retains `topology:read` authorization/audit boundaries.


## R54.1 L3 topology security boundary

L3 collection reuses an SSH session already authorized for configuration read. Commands are fixed per driver and are not supplied by the topology UI/API. Generic/unknown platforms have no L3 evidence commands rather than guessed commands. L3 collection failure is isolated from a valid configuration snapshot and cannot cause stale/partial evidence to be promoted as the current generation.

Managed next-hop resolution is fail-closed: a next-hop IP must uniquely match fresh same-VRF managed-interface evidence. Cross-VRF, stale, ambiguous, or unresolved values never create managed devices. Topology GET/API rendering is persisted-data-only and cannot trigger SSH/SNMP polling. No new configuration-write authority is added.

## R56 / MC-8 external integration security boundary

Each normalized external source is bound to one enabled API token with `external:ingest`; a token cannot be shared by two source registrations. Tokens remain hash-only in the existing token subsystem. Incoming metadata/payload/source-clock objects are recursively redacted for password/secret/token/authorization/API-key/cookie/credential-like keys before persistence. Global and per-source body limits, per-source bounded rate control, strict schema v1, source/idempotency replay checks, single-tenant enforcement and source enable/disable state fail closed.

External evidence authority is deliberately non-actuating: no WAF configuration, SIEM mutation, EDR response, database/storage/cloud mutation, device command, Structured Change approval bypass or arbitrary command surface is introduced.

## R61 scale-test security boundaries

R61 live tests use fixed hook names rather than arbitrary commands. Evidence logging is bounded and redacts common credential/token/community/authorization forms. Local benchmarks use isolated temporary state and do not poll or configure devices. Scale testing must not relax MC-10 bounds, RBAC, secret handling, approval, rollback, tenant/object boundaries or MC-11 proposal-only authority.

## R62 PostgreSQL fail-closed transaction boundary

R62 never automatically replays a write or transaction after a PostgreSQL connection-class failure because the server-side commit outcome may be unknown. Automatic retry is restricted to explicitly DB-only dedicated transactions and only SQLSTATE `40001`/`40P01`. Concurrency is bounded; exhaustion fails closed rather than creating unbounded connections. MC-11 planning remains proposal-only and what-if remains read-only.


## R62.1 RESTCONF redirect and SSH argv hardening

RESTCONF redirects are forbidden rather than revalidated/followed. This prevents a managed device from redirecting the controller to metadata/internal services or downgrading HTTPS to HTTP. SSH places `--` before `user@host`, so host/username text cannot be interpreted as later OpenSSH options. No arbitrary RESTCONF URL or generic command path is introduced.

## R63 HA fencing security boundary

R63 treats stale ownership as a security/integrity failure. A PostgreSQL reconnect invalidates cached session-lock ownership; work must reacquire its advisory lock. Duplicate configured node identity is fenced by a dedicated database advisory lock. Distributed task completion/renewal requires the exact worker, claim token, claim generation, and unexpired lease. Expired work is quarantined in `RECOVERY_REQUIRED`; unsafe side effects are never automatically replayed. Network/database partition causes automation eligibility to fail closed.

## R64 security hardening and abuse-evidence boundary

R64 bounds login-throttle identity cardinality, managed session lifetime/cardinality, and HTTP request framing/body sizes. Managed production sessions revalidate the authoritative user record on every request: deletion/disable or password change revokes the session and role changes take effect immediately. Ambiguous `Content-Length`, any request `Transfer-Encoding`, oversized form/MIB bodies, excessive multipart parts/files, and oversized multipart boundaries fail closed before unbounded reads. External 500 responses contain only a reference ID; traceback details remain server-side.

The public-cloud O365 client pins `https://login.microsoftonline.com`, validates tenant path syntax, refuses HTTP redirects, uses normal certificate verification, and caps token responses at 1 MiB. Sovereign-cloud authority customization is intentionally unsupported by this release rather than permitting arbitrary OAuth egress. Signed evidence archives are streamed member-by-member, bounded before full member-list materialization, and accept only regular files/directories in addition to existing traversal/hash/size/signature controls.

`LOCAL_ABUSE` proves code behavior only. Independent production security evidence is `LIVE_ABUSE`; all required live gates must pass before `production_security_claim=true`. R64 does not add device-write authority and MC-11 arbitrary-command fields remain rejected; candidate what-if remains non-executing.

## R65 workflow-bound proposal integrity

R65 context is a locator, not authority. `incident_ref + plan_id + proposal_index` is validated against persisted state and hashed inside the automation payload; the Structured Change intent must normalize exactly to the selected MC-11 proposal. This prevents a workflow deep link from becoming an approval bypass or arbitrary-change channel. Read models do not poll devices, candidate what-if remains non-executing, and final evidence linkage cannot rewrite an already committed network transaction outcome.

## R66 observability security boundary

Supportability surfaces are aggregate and secret-free: no credential values, bearer tokens, communities, private keys, raw database path, node identity, or per-device Prometheus labels are emitted. Collector errors are bounded and secret-pattern redacted. Support-bundle database metadata omits filesystem paths. Read-only supportability has no device polling or network-write authority. Production supportability claims require all fixed `LIVE_SUPPORT` gates; local diagnostics cannot promote release state.

## R67 security qualification boundary

R67 introduces no security bypass or new runtime trust boundary. Independent security/abuse qualification is one mandatory `LIVE_RC` gate and cannot be satisfied by the R64 local abuse suite. Release logs remain bounded/redacted, hook names are fixed, no `shell=True` execution is used, and live hooks require explicit opt-in. A changed candidate invalidates prior security sign-off for RC purposes.
