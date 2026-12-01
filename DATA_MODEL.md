# Data Model

## Daily monitoring summaries — 2026-12-01

history_daily is additive in Core SQLite/PostgreSQL and optional History
PostgreSQL. Primary key: (kind, series_key, day). series_key hashes normalized
kind-specific identity, including units where needed. device/subject indexes
support reads; day supports expiry. Identity/statistics are explicit JSON text.

Statistics contain count, first/last timestamps, state/value counts, bounded
latest value/status and numeric count/sum/min/max; average = sum/count, not an
unweighted average of batches. Integral NetFlow counters remain integers.
Interface bps are sampled rates, not invented integrated byte totals.

Raw telemetry JSON older than seven days becomes per-path sample counts.
Flattened telemetry points retain separate numeric/text daily summaries.
Raw detail is seven rolling days; daily buckets use UTC+8 with oldest allowed
day = midnight(today) minus 29 days. Each retirement transaction updates its
summaries and deletes precisely its source rows atomically. Independent daily
expiry works without incoming samples. Current state/audit/configuration are
outside this table's retention.

## Operator collection tasks — 2026-11-24 source update

The additive Core table `collection_tasks` stores an explicit read-only
collection request: UUID, owner, node, kind, overall state, creation/update
timestamps, owner-scoped request key and JSON per-device results. A unique
(owner, request_key) index prevents duplicate submissions. Other indexes cover
owner/creation time, creation time and node/state lookups. The table is included
in SQLite bootstrap and the PostgreSQL schema projection.

Per-device results retain queued/running/passed/failed state, safe messages and
the appropriate Device destination tab. Finished tasks remain available after
navigation. On the same configured node, unfinished work is marked interrupted
when its task service starts again; retry is explicit. This is an operator
progress ledger, separate from distributed automation execution and approval.
It adds no device configuration-write authority. The schema lineage remains
`mc11-topology-change-planning-1`; live PostgreSQL qualification remains pending.

<!-- documentation-sync: 2026-10-13 -->
> **Canonical project state — 2026-11-12:** **CURRENT IMPLEMENTATION BASELINE** = **Release 67.14 / Devices and Traffic Console Corrective RPM** (`2.0.0-67.14`, `IMPLEMENTED_TESTING_DEFERRED`). Release 67.14 adds Devices monitoring cards, Traffic auto-refresh and destination lookup, and consistent sign-in and footer package versions. Release 67.13 distinguishes configured static route intent from dynamic and route-table-only observations while preserving Release 67.12 shared-subnet next-hop display, Release 67.11 layered topology and operator UI corrections, Release 67.10 evidence-first topology, Release 67.9 grouped SNMP trends, Release 67.8 Enable credential precedence and Release 67.7 isolated legacy `ssh-rsa`/SHA-1 verification. Existing state is preserved across upgrade. **MC-11 Topology-Aware Change Planning** remains the final feature slice; **NI-7 L3/VRF Path & Route Dependency Intelligence** and schema `mc11-topology-change-planning-1` remain. **Do not create MC-12.** Offline verification does not replace live Cisco/AlmaLinux qualification. All twelve LIVE_RC gates and an explicit R68 decision remain required. Git stays user-managed.

> **Document applicability:** this document is maintained against [ROADMAP.md](ROADMAP.md) and [AI_HANDOFF.md](AI_HANDOFF.md). Older release-numbered sections, test counts, fingerprints and Current/Next pointers below are historical unless explicitly restated in this 2026-10-13 update.

## Current corrective architecture — 2026-10-13

JSON Vendor Profiles declare validated numeric collection roots and scalar/table mappings. Matching profiles use bounded SNMP collection, normalize to existing canonical Sensors and retain legacy bounded MIB collection when no profile matches. Profiles cannot execute code, commands or URLs. The October Web UI adds registry management, using the same role/CSRF and JSON validation boundaries.

`Inventory.get_by_host()` backs ingestion-source lookup; `_inventory_with_sysname()` joins one bulk facts snapshot to inventory for topology identity/graph analysis. NetFlow diagnostics expose existing exporter/decoder evidence and add no parser support for IPFIX. Application-only save handling removes management settings and stores a neutral platform; managed System/Network behavior remains.

No database schema or public REST contract is changed by these correctives. Schema remains `mc11-topology-change-planning-1`; network writes remain behind existing approval, execution-time validation, verification and audit. Site Edge/Collector runtime is future scope.

> **2026-09-29 development update — SNMP Vendor Profile framework:** this working tree adds a data-only, hot-reloadable SNMP Vendor Profile engine on top of the refrozen R67.2 source line. This is a runtime/package payload change, so the previously frozen R67.2 exact-candidate fingerprint and candidate-bound `LIVE_RC` evidence do **not** qualify this working tree. The release identity has intentionally **not** been advanced; that remains an explicit user decision. Project state remains `IMPLEMENTED_TESTING_DEFERRED`; MC-11 remains the final Monitoring / Correlation / Change-Planning feature slice; no MC-12 and no new network-write authority are introduced. Profiles are JSON data, validated fail-closed, bounded to declared numeric OID roots, and cannot execute Python, shell, commands, URLs, or arbitrary expressions.

R61 introduces **no persisted production schema changes**. Existing durable entities remain authoritative, including devices, endpoint/L2 evidence, NI-7 route/interface observations, service/dependency context, incidents/evidence links, MC-7 hypotheses, MC-8 external evidence, MC-10 correlation runs, and MC-11 change-planning evidence/plans.

R61 qualification evidence is external artifact data (`campaign.json`, metrics JSON, logs and SHA256SUMS) and is not written into product operational tables. Synthetic benchmark records use an isolated temporary database and are never imported into production state.

## R63 additive HA fields

`cluster_nodes` adds `failure_domain` and `instance_id`. `distributed_tasks` adds `claim_generation`, `claim_token`, `claimed_instance`, `replay_safe`, and `recovery_reason`. These are additive migrations under the existing `mc11-topology-change-planning-1` schema-revision contract; no MC-12 schema identity is introduced. `RECOVERY_REQUIRED` is the fail-closed state for an expired partial claim.

## R65 persisted workflow context

No new table or schema revision is introduced. Existing MC-11 plan input may persist `incident_ref`; existing Automation Request payloads may contain a bounded/hash-protected `context` with `incident_ref`, `plan_id`, and `proposal_index`. Existing Incident evidence links and change-event records close the post-change chain. Schema revision remains `mc11-topology-change-planning-1`.

## R66 data-model note

R66 adds no persisted schema revision. `r66-supportability-1` is a transient read model derived from existing tables/runtime state; the canonical persisted schema remains `mc11-topology-change-planning-1`.

## R67 data-model status

No persisted entity, column, index, migration, or schema revision is added. The persisted schema remains `mc11-topology-change-planning-1`. R67 release manifests, SPDX SBOM and qualification evidence are release artifacts, not product database entities.
