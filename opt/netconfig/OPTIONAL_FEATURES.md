## 2026-12-08 — SITE-04 Identity Lifecycle & Vault Authority (development candidate, NO-GO)

Current continuation: this independent source candidate supersedes Historical-Site-Graph for development only. SITE-04 stays PARTIAL. Retained graph now compares two identity observations within the existing freshness window; matching MAC observations are not proof of continuous physical identity, changes are observed evidence not exact installation/replacement times. No historical inventory lifecycle ledger, full roster, or L3 history is claimed.

Current-view gates now cover Endpoint Correlation, ARP/MAC evidence views, search, traffic host ARP indexing (filter before newest-per-IP), CLI neighbor reads, discover-neighbor return path, trap interface labels, topology and endpoint sensors, and current system-name enrichment. Site-involved neighbors require unique typed chassis MAC, compatible names and earlier contemporaneous current identity. Stored resolution is not authoritative for those reads. Raw tables remain unchanged for forensic/transactional use. Existing central-only behavior is retained. Reads are not a single atomic snapshot across all consumers; site FDB/identity and mixed-version/all-writer fencing remain open. Unresolved site identity is Unknown in topology health, not a positive unmanaged verdict.

Automatic SITE-04 authority transfer is implemented as an opt-in controller source path (`NETCONFIG_SITE_SNMP_AUTO_FAILOVER=1`, default OFF). Requires PostgreSQL, HA/site/SNMP enabled, explicit stable `NETCONFIG_NODE_ID` (owner equals node ID), matching fresh shared-storage/Vault witness, distinct failure domains, fresh ACTIVE candidate instance, old heartbeat >=90 seconds by DB clock, old node identity transaction advisory lock acquired under the shared write fence, and proof recheck. Owner, witness and audit commit together; no automatic failback. This requires homogeneous trusted controllers, separately unlocked matching Vault and verified shared storage; no automatic Vault replication/unlock, database failover, credential recovery, load-balancer or mixed-version protection is claimed. Do not enable in production before native qualification. Existing manual transfer retained.

Selected local final source groups: 97 + 144 PASS; 14 new cases included (identity change/gap, current endpoint and stored-target isolation, simulated PG clock/lock and atomic SQLite transfer/refusal/fault). Combined 17-module run timed out without terminal receipt; not counted. Native PG/HA/AlmaLinux/physical-device/full regression/RPM qualification remains deferred by user. Prior NetFlow test and non-strict central MAC issue not addressed. Original 160 capability IDs and acceptance criteria unchanged. Remaining source work includes authoritative non-IF-MIB empty tables, historical roster/lifecycle and L3 data, unknown schema evidence, complete read/write fencing and mixed-version admission. No Git, version, RPM, production DB or deployment changes.

# Optional features

New additions start Off in Settings → Features. Existing workspace choices
are preserved. These are source changes after the delivered 67.16 RPM.

## Device setup templates

Turn on Device setup templates, open its management page, and save a template
from an existing device. Choose that template, paste CSV with a name,host header,
review every new device's exact setup/warnings, then confirm.

Limit: 100 templates and 100 new devices per apply. Existing devices are never
overwritten or changed when a template is edited. Vault references are copied;
password material is not. Embedded URL credentials are refused. URLs matching
the source device follow the new device; fixed external URLs stay fixed.

## Site service checks

This agent supports remote TCP/UDP port and HTTP/TLS checks. It does not provide
remote SNMP, SSH or configuration backup.

Enable Site collectors, assign devices, and enter the central HTTPS base address.
Create a setup and save the one-time JSON. Install the same NetConfig version
on the site host. Save JSON at /etc/netconfig/site-agent.json, owned by
netconfig:netconfig with permission 600; its parent directory must permit access.

For an administrator who has already saved that file:

~~~sh
sudo chown netconfig:netconfig /etc/netconfig/site-agent.json
sudo chmod 600 /etc/netconfig/site-agent.json
sudo systemctl enable --now netconfig-site
~~~

The supplied optional service creates /var/lib/netconfig-site privately.
Installation never enables it automatically and never silently disables the
Web service on a collector host.

A site owns up to 100 devices / 500 service checks. It connects outbound over
HTTPS, verifies certificates and refuses redirects. For private CA deployments,
the setup accepts ca_file pointing to a local trusted CA bundle. Do not disable
verification. Restrict the setup file: it contains a reusable site-only token.

The spool is capped at 10,000 pending checks and 100 MiB database space.
SQLite additionally needs rollback-journal headroom. Full storage pauses new
checks and counts missed intervals; it cannot grow without limit. Results
drain promptly in bounded requests. Checks pause after 120 seconds without a
renewed authorization lease. Offline history keeps original timestamps and
the central seven-day detailed-history limit.

Central and manual checks do not duplicate assigned work. Off/paused sites
retain paused ownership. Use Return checks to this server before checking
centrally again. Replacing a site rotates credentials/generation: preserve the
old spool and use a new spool with the new setup. Never run two installations
against the same pairing or spool.

## High availability

This is scheduler failover, not automatic database replication or failover.
Before enabling, prepare:

- One shared PostgreSQL Core database; SQLite cannot coordinate multiple nodes.
- A shared NetConfig data directory including vault, archives and known hosts.
- Separate failure domains, unique node-local NETCONFIG_NODE_ID and
  NETCONFIG_FAILURE_DOMAIN environment values.
- NETCONFIG_HA_STANDBY=1 on standby nodes.
- Independent protected vault-unlock service credentials on both nodes.
- An external HTTPS load balancer pointing to healthy Web nodes.

Enable High availability and restart participating Web services. Scheduled work
waits until peers verify shared storage. One PostgreSQL session owns each
scheduler lock; a survivor may take work once that ownership is released.
The management page shows state/blockers and links to draining/recovery review.

The first shared Features save records its server as the designated primary.
The HA management page can select the current server instead. Off prevents other
nodes from taking over; the designated primary continues its normal schedules. Shared feature switches propagate across PostgreSQL
controllers within about one second and fail closed if the policy cannot be read.

Database replication/failover and load balancing remain external. Sessions are
local to Web nodes, so users may need to sign in again after a failure.
Uncertain device-changing work requires recovery review. Actual multi-node
PostgreSQL, shared-storage and AlmaLinux service qualification is NOT_RUN here.

## Existing monitoring cadence

TCP/UDP/HTTP/TLS targets now schedule from their own due times, without adding
a full interval after an entire fleet pass. Settings → Monitoring exposes
simultaneous checks (1–32, default 8), execution duration (5–120 s, default 20),
waiting/timeout counts and schedule lag. Unknown represents a check that could
not finish, rather than inventing a device Down. Missed periods are skipped
instead of replayed in a burst. Capacity can still prevent a requested interval;
the separate SNMP scheduling loop is unchanged.
