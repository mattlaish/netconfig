# INV-06 — Approval-gated DNS and DHCP record changes (design)

Status: **DESIGN ONLY — not implemented.** Written 2027-01-01 for review
before any code. Nothing here authorizes a write to a DNS or DHCP server.

## 1. Why

INV-06 asks for "DHCP/DNS comparison and updates", with the acceptance rule
that **read-only synchronization and write management are separate, and writes
go through permissions and audit**. The read-only half exists: the DNS check
(`dns_reconcile.py`) and DHCP lease comparison (`dhcp_leases.py`). They find
missing or wrong PTR records, managed devices on dynamic leases and addresses
used by the wrong MAC, but fixing them still means logging in to the DNS or
DHCP server by hand. This design adds a controlled way to make those fixes
from NetConfig, with the same safety model as device configuration changes.

## 2. Scope

In scope (first release):

| Change | Server side | Protocol |
|---|---|---|
| Add, replace or delete an A, AAAA, PTR or CNAME record in a configured zone | BIND, PowerDNS, Knot and other servers that accept TSIG-signed dynamic updates | RFC 2136 dynamic update with RFC 8945 TSIG (HMAC-SHA256) |
| Add or delete a DHCPv4 host reservation (MAC → IP, optional hostname) in a configured subnet | ISC Kea with a host database backend and the `host_cmds` hook loaded | Kea Control Agent JSON API over HTTPS (`reservation-get`, `reservation-add`, `reservation-del`) |
| Optional paired PTR with an A/AAAA change, when the reverse zone is configured | as above | as above |

Out of scope (refused, not silently skipped):

- Windows DNS (it accepts secure updates only through GSS-TSIG/Kerberos) and
  Windows DHCP (PowerShell/WinRM). A later provider could add them.
- Zone, subnet, pool or option changes; SOA/NS/MX/TXT/SRV records; wildcard
  names; lease deletion; ISC dhcpd (OMAPI) and dnsmasq (no API).
- Kea reservations held in the configuration file: Kea can change those only
  by rewriting its configuration, which this design does not do.
- Automatic fixes. Every change is proposed by a person and approved by a
  different person.

## 3. Safety rules

1. **Separate switch.** A new optional feature, *DNS/DHCP record changes*
   (`optional_ipam_record_changes`), off by default. While off nothing can be
   proposed or executed, and the read-only pages are unaffected (OPS-04).
2. **Four eyes.** Proposing needs `submit` (operator and above). Approving
   needs `approve`, and the approver must not be the requester (this is stricter
   than today's device change workflow, which allows self-approval). Executing
   needs `execute` and may be the approver. Provider setup needs `settings`
   (admin).
3. **Exact frozen plan.** At proposal time NetConfig reads the current record
   set or reservation (the pre-image) and freezes provider identity, the
   pre-image, the desired result and the operation into a plan with a SHA-256.
   The approver sees exactly that plan as a before → after difference.
4. **Revalidate before writing.** At execution NetConfig reads again. If the
   live pre-image differs from the frozen one, execution is refused ("changed
   since approval") and the request must be proposed again.
5. **Server-side atomicity.** DNS updates carry RFC 2136 prerequisites that
   restate the frozen pre-image (record set exists with exactly these values,
   or does not exist), so the server itself refuses the update if something
   changed between our read and the write. Kea reservation changes re-check
   with `reservation-get` immediately before the write; Kea has no
   compare-and-set, which is documented as a residual race.
6. **Verify after writing.** A post-read must show exactly the desired result.
   A mismatch marks the change `RECOVERY_REQUIRED`; nothing is retried
   automatically.
7. **Rollback is a change too.** A successful change records its pre-image.
   Rolling back creates a new request with before and after swapped, which
   needs its own approval and is refused if the live state no longer equals
   the verified post-image.
8. **Bounded and validated input.** Names must fall inside a configured zone
   (no apex, no wildcard, no CNAME at a name that has other records); TTL
   60–86 400 s; addresses must be unicast and, for reservations, inside the
   configured subnet. Before proposal the operator sees conflicts from
   NetConfig's own evidence: the address seen in ARP with another MAC in the
   last 24 h (INV-05), an active lease for another MAC, or a managed device
   already using the address. Proposing despite a conflict needs a written
   reason, which the approver sees.
9. **Secrets stay in the vault.** TSIG keys and Kea credentials are vault
   secrets referenced by name; they are never shown, logged or put in a plan.
   TLS to Kea verifies the certificate (system store or a configured CA file).
10. **Audit and expiry.** Every transition is audited and written as a change
    event. An approval expires after 24 hours if not executed.

## 4. Lifecycle

```
PROPOSED ──approve──▶ APPROVED ──execute──▶ EXECUTING ──verified──▶ SUCCEEDED
   │  └──reject──▶ REJECTED      │   └─(24 h)─▶ EXPIRED      ├──refused (changed)──▶ FAILED
   └──cancel──▶ CANCELLED        └──cancel──▶ CANCELLED     └──post-read mismatch──▶ RECOVERY_REQUIRED
```

- `FAILED` means the server refused or was unreachable and nothing changed
  (prerequisite failure, auth failure, network error before sending).
- `RECOVERY_REQUIRED` means the outcome is uncertain or different from the
  plan; an operator records what they found ("recovered: matches pre-image" or
  "recovered: matches plan") after checking the server.
- An already-compliant live state at execution (desired result already there)
  finishes as `SUCCEEDED` with "already compliant", without writing.

## 5. Components

| Module | Job |
|---|---|
| `ipam_providers.py` | Provider configuration (admin): DNS servers with zones, reverse zones, TSIG key name and vault reference; Kea endpoints with subnet IDs, vault reference and CA file. Connection test (read-only query / `reservation-get` of a test address). |
| `dns_update.py` | Pure-stdlib DNS message encoding, query over UDP/TCP, RFC 2136 update with prerequisites, RFC 8945 TSIG signing and response verification. No external dependency. |
| `kea_client.py` | Kea Control Agent client: HTTPS, basic auth from the vault, bounded responses, the three reservation commands only. |
| `ipam_changes.py` | The request model: validation, conflict evidence, pre-read, frozen plan and hash, approval rules, execution with revalidation, verification, rollback request, expiry. |
| `web_ipam_changes.py` | Pages: propose (from a blank form or prefilled from a DNS-check or DHCP finding), pending approvals with the difference and conflicts, history, provider setup. |

New table `ipam_record_changes` (SQLite and PostgreSQL serial table): id,
kind (`dns`/`dhcp`), provider, operation, request JSON, plan JSON, plan SHA-256,
state, conflict reason, requested/approved/executed by and when, pre-image,
post-image, verification result, error, rollback-of id. Providers are stored in
settings (no secrets); secrets in the vault.

Links from the existing read-only pages: a DNS-check finding such as "no PTR
record" and a DHCP finding such as "managed device on a dynamic lease" get a
"Propose fix" link that prefills the form. Nothing is proposed automatically.

## 6. Tests

- Unit: DNS message and TSIG encoding against known vectors; validation rules;
  the state machine and four-eyes rule; revalidation refusal; rollback.
- Fakes in the test suite: an RFC 2136 server that checks TSIG and
  prerequisites, and a Kea Control Agent HTTP server.
- Integration tier (like the existing SSH/SNMP protocol tests): a real BIND
  `named` with a TSIG key and a dynamic test zone, installed in CI with apt.
  Kea with a host database is heavier; first release tests Kea against the
  fake, and a real Kea job is a follow-up.
- Native PostgreSQL test for the new table and state transitions.

## 7. Delivery in slices

1. Request model, four-eyes approval, frozen plan, expiry, pages — with a DNS
   provider only (RFC 2136/TSIG), tested against the fake and real BIND.
2. Kea reservations.
3. "Propose fix" links from the DNS check and DHCP findings; paired PTR.

Each slice stays `partial` in the capability register until it is qualified
against the customer's real DNS/DHCP servers.

## 8. Open questions for the owner

1. Which servers are in use? If the DNS is Windows or the DHCP is Windows or
   ISC dhcpd, the first providers above would not apply to you, and the design
   should change before any code is written.
2. Is four-eyes (approver ≠ requester) right for every change, or should an
   administrator be allowed to approve their own emergency change with a
   recorded reason?
3. Should deletions be allowed in the first release, or only add/replace?
