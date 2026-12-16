## 2026-12-10 — PARITY-02 selected link alarm policy and bounded central persistence

**PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.** Exact sole 740-file Atomic-Monitor-Persistence parent `d39dc85e90a978a6ecd5c19791a0c082dec1491d511266bd42a4224ec44bba69`. Owner-authorized PARITY-01 remaining integration and entry into original PARITY-02. `PARITY02_LINK_POLICY_BOUNDED_PERSISTENCE.md` records eight terminal save attempts per scheduler tick; central raw interface/topology transaction, derived strict projection rollback, once-per-round endpoint Sensor aggregate; default collect-only link status, operator-selected existing Channel policy, wire trap evidence plus fresh confirmed poll before downstream suppression, fresh bounded topology and expiry re-evaluation; missing/malformed central MAC and collected route freshness correction. PARITY-01 and ADP-02 remain PARTIAL, simultaneous multi-site observations NOT_IMPLEMENTED; explicit master Sensor AND/OR and recovery wait, full Adapter/budget integration remain open. PARITY-02 source work started, formal register byte-identical; original 160/15/11 and acceptance unchanged. R8 frozen, R6/R8 OPEN, SITE-05 NOT_STARTED. Native 0/16 NOT_RUN; full regression NOT_RUN; scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. No new product version or stage, live actions, RPM, deployment or Git. Actual exact-tree tests in detached verification. Historical contents below retained verbatim.

---

# Interface monitoring channels

Source update: 2026-12-07. Not included in the existing 2.0.0-67.16 RPM.

## View and configure

Open Device → SNMP, or the device's SNMP page. Under Interface monitoring,
choose an interface and select Show interface. Three compact charts group
incoming/outgoing throughput, utilization, and error/discard rates. Hover or
focus a point for its value. The selector retains the SNMP tab.

Channels, limits and history opens the common settings page. Select the primary
value, add warning/critical bounds, and configure issue/recovery confirmation
and numeric recovery margins. Changes need a genuinely new observation.
Back to device returns to the same interface and SNMP tab.

Visible graphs refresh saved data every 15 seconds. Refreshes preserve the
selected interface, do not probe devices, and do not extend idle sign-out.
The old counter table remains available; its total-errors column is historical
information. Only newly observed errors receive a current-increment marker.

## Measurements and alert compatibility

| Channels | Meaning |
| --- | --- |
| Operational / administrative state | Saved IF-MIB states; administrative down does not become a port fault |
| Incoming / outgoing | Bits per second between valid observations |
| Incoming / outgoing utilization | That direction's rate against current capacity |
| Incoming / outgoing errors | New error count divided by elapsed seconds |
| Incoming / outgoing discards | New discard count divided by elapsed seconds |

The four original scalar Sensor types and alert identities remain. Scalar
utilization.value is still the peak percentage, and errors/discards.value are
still cumulative counts. Their health now consumes confirmed Channel states.
Throughput bounds feed the existing utilization alert lifecycle; they do not
create a second aggregate alert. Primary selection does not relabel the old
scalar API values or units.

Defaults are utilization upper bounds of 80/95 percent and an error/discard
warning above zero newly observed events per second. Channel numeric bounds
trigger above/below the entered value. Confirmation and recovery default to
immediate. Per-interface role/criticality and dependency-based access-port noise
reduction are separate PARITY-02 work; this update retains the existing
operational-down warning policy.

## Counter accuracy and gaps

The collector requests HC octet counters, high-speed capacity and counter
discontinuity alongside existing IF-MIB fields. It also retains system uptime
ticks from the same system poll. SNMP views must allow those standard objects
to supply their evidence.

Counter64 totals are saved as exact decimal strings. Subtraction uses integers;
only the resulting rate uses floating point. HC is preferred independently per
direction. Without HC, a 32-bit interval is rejected if capacity and elapsed
time allow one or more unobservable wraps. A decreasing 32-bit octet counter is
treated as one wrap only with unchanged discontinuity evidence, nondecreasing
uptime, and a single plausible capacity-bounded result.

A restart, discontinuity, interface identity/source/capacity change, excessive
gap, missing/invalid counter, width change or impossible jump produces no rate
for the affected interval. Positive bounded differences resume after a new
baseline. Decreasing error/discard counters are not assumed to be wraps.
An uptime-tick wrap is conservatively treated as a baseline break.

Missing metadata cannot prove every reset on nonconforming agents. This is not
a claim of universal vendor correctness. Longer intervals can make 32-bit
results unknowable; polling faster or allowing HC counters resolves that
specific ambiguity. Current live walk results hitting the 4096-row safety
limit are refused as potentially incomplete.

Rate intervals use completed collection timestamps. Scheduled collection uses
a gap budget of at least 60 seconds, normally three poll intervals, capped at
one hour. Current status uses at least 60 seconds / three configured intervals
(manual mode defaults to 15 minutes). Missing periods are not backfilled.

Reference: [RFC 2863 — Interfaces Group MIB](https://www.rfc-editor.org/rfc/rfc2863.html).

## Failure, freshness and persistence

Failed or empty walks retain saved evidence and invalidate current health.
Source changes, disabled/re-enabled devices, expired data and policy edits need
new observations. Cache replay cannot renew freshness or confirmation timers.
A proven continuity break restarts confirmation for the interface.

Each metric is checked for usable confirmed evidence before sending its old
alert. Link Up with an Unknown error-rate interval is not permission to send
a stale error notification. Interrupted projection can restore one canonical
alert without duplicating samples. Rename preserves Channel UUID/history,
scalar IDs and active alert identity.

A new interface_counter_state table holds one overwritten row per current
interface. Savepoint rollback protects both current tables on write failure;
reads use one lock to avoid mixed snapshots. The new table does not backfill
old data. Existing databases warm up on the first actual collection.

PostgreSQL startup widens speed and compatibility counters in the current
interface_stats table to BIGINT. Raw unsigned Counter64 values still use JSON
strings because they can exceed signed BIGINT. This touches current-state
columns, not historical tables. Actual PostgreSQL upgrade/locking remains
NOT_RUN in this Windows source qualification.

## Write budget and retention

Per actual interface observation: one bundled Channel sample, four existing
scalar observations, and at most one existing local rate sample. Status
transitions/events are separate. Current counter/Channel/condition rows are
overwritten. Re-reading the same cached batch adds no interface samples.

Seven-day detail and 30 UTC+8-calendar-day daily summaries remain. The local
2 GiB reserve prevents new local history writes while retaining current state
and the optional external-history feed. This is not remote PostgreSQL
free-space enforcement, nor automatic shrinking of an allocated SQLite file.

No production DB scan, delete, rebuild or shrink was performed. No Git operation,
RPM build or release bump occurred. Real devices, actual PostgreSQL and
AlmaLinux services/SELinux still need their own qualification. The 2026-12-07
SITE-03 independent source candidate now implements remote-site Ping; platform
and real-site qualification remain outstanding.
