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


# Service monitoring channels

Source update: 2026-12-06. Not included in the existing 2.0.0-67.16 RPM.

## Use the charts

Configure ports or URLs using the existing device Monitoring settings, then run
Check now or wait for scheduled checks. Overview shows up to four active service
groups; Monitoring shows up to 30 saved groups, with active targets first.
Removed targets remain readable as paused history within that bounded view.

Open a group to see its compact chart. Hover or focus a saved point for values.
Use Channels, limits and history to select the primary value and configure each
channel. The shared policy page accepts warning/critical numeric bounds,
trigger/recovery seconds and numeric hysteresis. Boolean and text lookup
channels accept confirmation times. Defaults keep immediate evaluation.

The selected primary appears in the bundle's current value and notification
context. Existing scalar values retain their meaning, so old integrations are
not silently changed when a primary is edited. Existing alert rules also remain
active: Channel settings do not disable them. New conditions and old rule
severity feed the same existing scalar Sensor and canonical alert lifecycle.

Charts refresh saved results every 15 seconds and preserve opened groups.
Refreshes do not probe targets or keep an idle session signed in. Old check
tables and scalar history remain available.

## Collected values

| Check | Channels | Default primary |
| --- | --- | --- |
| TCP / UDP | Port state; response time (ms) | Port state |
| HTTP | Availability; HTTP status code; response time (ms) | HTTP status code |
| TLS | Certificate validity; days to expiry | Certificate validity |

A silent UDP port reported as open|filtered remains Unknown; it is not proven
open. Missing latency or expiry is not zero. HTTP expected-code settings are
honored, while an explicitly breached existing alert rule still applies.
Negative expiry days are allowed and graphed. Numeric confirmation and lookup
confirmation use the same common policy engine as Ping.

## Current status and ownership

Only configured targets become service Channel bundles. Editing/removing a
target, disabling its device or turning off its assigned site stops the saved
result from being treated as current. Stale results become Unknown rather than
remaining Up indefinitely. With scheduled checks off, the existing maximum age
is 24 hours; with checks on it follows the existing age budget of the larger
of one hour or three check intervals. Site results are additionally capped at
120 seconds.

Site results retain the original observation time, site, generation and
installation instance. Pairing rotation or release back to the central
controller requires a new observation from the new owner. Replayed or older
evidence cannot extend freshness. Channel policy edits require a new result.

## Storage and compatibility

This is an additive migration. Existing monitor_results and scalar
sensor_observations continue to be written and retain their IDs, units and
alert correlation keys. A new sensor_channel_samples row stores the whole
check result together, not one row per Channel. For an HTTP response alone
the budget is one existing raw row, two existing scalar observations and one
new bundled row; TLS, if checked, is a separate result. Current Channel
confirmation state is overwritten, not appended every second.

Only the checked target is updated. New bundled detail is kept seven days,
with daily summaries covering 30 UTC+8 calendar days, and the existing 2 GiB
free-space guard remains. Old scalar history is not backfilled into bundles.
No production database is scanned, rebuilt or shrunk by this source update.

Stable sample tokens, original timestamps and current-source validation make
site projection retries safe. An interrupted first-fault, recovery or severity
projection is repaired without appending duplicate samples or creating a
second active alert. Device rename retains bundle UUID/history, scalar IDs,
site assignment and active alert identity.

## Delivery boundary

TCP/UDP, HTTP and TLS are integrated in source. Later 2026-12-07 source updates
add SNMP/Vendor, interface/counter-rate and SITE-03 remote Ping integration;
full PARITY-01 qualification remains open. No MC-12 is created. Windows isolated
SQLite/HTTP/worker and browser tests are source evidence; AlmaLinux services,
actual PostgreSQL, real remote sites and live devices still require their own
qualification. The SITE-03 candidate does not build an RPM, change its release
number, operate Git or edit live data.
