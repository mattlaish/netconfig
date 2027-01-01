# INV-06 — Approval-gated DNS and DHCP record changes (design)

Status: **DESIGN ONLY — not implemented.** Revised 2027-01-01 after the owner
confirmed the servers are **Windows DNS and Windows DHCP**, and that
**administrators may self-approve emergency changes**. Nothing here authorizes
a write to a DNS or DHCP server.

## 1. Why

INV-06 asks for "DHCP/DNS comparison and updates", with the acceptance rule
that **read-only synchronization and write management are separate, and writes
go through permissions and audit**. The read-only half exists: the DNS check
(`dns_reconcile.py`) and DHCP lease comparison (`dhcp_leases.py`, including
Windows `Get-DhcpServerv4Lease` exports). They find missing or wrong PTR
records, managed devices on dynamic leases and addresses used by the wrong
MAC, but fixing them still means logging in to the Windows servers by hand.
This design adds a controlled way to make those fixes from NetConfig, with the
same safety model as device configuration changes.

## 2. How NetConfig talks to Windows

| Option | Verdict |
|---|---|
| RFC 2136 signed dynamic update | Windows accepts secure updates only with GSS-TSIG (Kerberos). Would need a Kerberos client, keytab and domain join on the controller. Not chosen. |
| WinRM / PowerShell Remoting | Needs WS-Management SOAP plus NTLM or Kerberos authentication; NTLM needs MD4, which OpenSSL 3 disables by default. Large new attack surface. Not chosen. |
| **OpenSSH to the Windows server, fixed PowerShell scripts** | **Chosen.** OpenSSH Server is a built-in Windows Server 2019+ feature. NetConfig already has a vetted SSH path (`transport.SSHTransport`): vault credentials or keys, pinned host keys, no secrets on argv. The Windows `DnsServer` and `DhcpServer` PowerShell modules are Microsoft's supported management interface. |

Target: either the DNS/DHCP server itself, or a Windows management host with
the RSAT `DnsServer` / `DhcpServer` modules that manages them (`-ComputerName`).

Account: a dedicated service account that is a member of **DnsAdmins** (DNS)
and **DHCP Administrators** (DHCP) — nothing broader. Recommended hardening: a
PowerShell **Just Enough Administration** (JEA) endpoint limited to the cmdlets
in section 4, so the account cannot run anything else even if misused.

## 3. Scope

In scope (first release):

| Change | PowerShell used |
|---|---|
| Add, replace or delete an A, AAAA, PTR or CNAME record in a configured zone | `Get-DnsServerResourceRecord`, `Add-DnsServerResourceRecord{A,AAAA,Ptr,CName}`, `Remove-DnsServerResourceRecord` |
| Add or delete a DHCPv4 reservation (MAC → IP, optional name/description) in a configured scope | `Get-DhcpServerv4Reservation`, `Add-DhcpServerv4Reservation`, `Remove-DhcpServerv4Reservation`; conflicts from `Get-DhcpServerv4Lease` |
| Optional paired PTR with an A/AAAA change, when the reverse zone is configured | as above |

Out of scope (refused, not silently skipped): zone, scope, pool, option or
failover changes; SOA/NS/MX/TXT/SRV records; wildcard names; lease deletion;
DHCP failover partner replication (Windows replicates reservations in a
failover relationship only when configured to; NetConfig changes the server it
is pointed at and reports the failover state it reads); automatic fixes.

## 4. Fixed scripts, never free-form PowerShell

Each operation is one **fixed script shipped with NetConfig**. The script text
never contains operator input. Inputs go in as a JSON document, base64-encoded
and passed with `-EncodedCommand`, after strict validation in NetConfig:

- zone and record names: DNS label syntax, inside a configured zone, no apex,
  no wildcard; IPv4/IPv6 parsed with `ipaddress`; MAC normalized to
  `aa-bb-cc-dd-ee-ff`; scope ID must be a configured scope; TTL 60–86 400 s;
  names and descriptions limited to printable text of bounded length.
- The script parses the JSON, calls only the cmdlets listed above, and returns
  one JSON object (`ConvertTo-Json`). Output is size-capped and parsed strictly;
  anything unexpected is a failure.

Each write script does **compare-and-set within one run**: it reads the
current record set or reservation, compares it with the frozen pre-image from
the approved plan, exits with "changed since approval" if they differ, applies
the change, reads back and returns the post-image. This narrows the race to a
single script run. (Windows DNS and DHCP offer no server-side conditional
update, so a concurrent change by another administrator inside that window is
a documented residual risk.)

## 5. Safety rules

1. **Separate switch.** New optional feature *DNS/DHCP record changes*
   (`optional_ipam_record_changes`), off by default. While off nothing can be
   proposed or executed; read-only pages are unaffected (OPS-04).
2. **Approval.** Proposing needs `submit` (operator and above). Approving needs
   `approve`; normally the approver must be a different person from the
   requester. Executing needs `execute`. Provider setup needs `settings`.
3. **Emergency self-approval (owner decision).** An **administrator** may
   approve their own request only by marking it *emergency* and giving a
   reason (at least 20 characters). It is recorded and shown everywhere as
   "self-approved (emergency)", audited separately, and listed in an
   *Emergency changes awaiting review* queue until another approver or
   administrator acknowledges it after the fact. Acknowledgement does not undo
   anything; it closes the review. Operators and approvers cannot self-approve.
4. **Exact frozen plan.** At proposal NetConfig runs the read script and
   freezes provider identity, pre-image, desired result and operation into a
   plan with a SHA-256. The approver sees exactly that plan as before → after.
5. **Revalidate at execution.** The write script's compare-and-set refuses if
   the live state no longer equals the frozen pre-image.
6. **Verify after writing.** The post-image returned by the script, and a
   separate read, must match the plan. A mismatch marks `RECOVERY_REQUIRED`;
   nothing is retried automatically.
7. **Rollback is a change too.** A successful change keeps its pre-image.
   Rolling back creates a new request with before and after swapped, needing
   its own approval (or emergency self-approval by an administrator), and is
   refused if the live state no longer equals the verified post-image.
8. **Conflict evidence before proposal.** From NetConfig's own data: the
   address seen in ARP with another MAC in the last 24 h (INV-05), an active
   lease for another MAC (read live with `Get-DhcpServerv4Lease` and from
   imported lease files), or a managed device already using the address.
   Proposing despite a conflict needs a written reason the approver sees.
9. **Secrets stay in the vault.** The service account password or SSH key is a
   vault secret; it is never shown, logged or put in a plan. Host keys of the
   Windows servers are pinned like device host keys.
10. **Audit and expiry.** Every transition is audited and written as a change
    event. An approval expires after 24 hours if not executed.

## 6. Lifecycle

```
PROPOSED ──approve──────────────▶ APPROVED ──execute──▶ EXECUTING ──verified──▶ SUCCEEDED
   │  ├──self-approve (admin,        │  └─(24 h)─▶ EXPIRED        ├──refused (changed / denied)──▶ FAILED
   │  │   emergency + reason)──▶ APPROVED [review pending]        └──post-read mismatch──▶ RECOVERY_REQUIRED
   │  └──reject──▶ REJECTED          └──cancel──▶ CANCELLED
   └──cancel──▶ CANCELLED
```

- `FAILED`: nothing changed (compare-and-set refusal, access denied, server
  unreachable before the write).
- `RECOVERY_REQUIRED`: outcome uncertain or different from the plan; an
  operator records what they found after checking the server.
- Desired result already present at execution: `SUCCEEDED`, "already
  compliant", no write.
- Emergency self-approved changes carry a separate review state (`pending` →
  `acknowledged by <name>`), independent of the execution state.

## 7. Components

| Module | Job |
|---|---|
| `ipam_providers.py` | Provider configuration (admin): Windows target host and SSH port, vault reference, whether it manages itself or other servers (`-ComputerName`), DNS zones and reverse zones, DHCP scopes. Connection test runs only the read script. |
| `windows_ipam_scripts.py` | The fixed PowerShell scripts as constants, input validation and JSON encoding, strict output parsing. |
| `ipam_changes.py` | Request model: validation, conflict evidence, pre-read, frozen plan and hash, approval and emergency self-approval rules, execution through `SSHTransport`, verification, rollback request, expiry, emergency review queue. |
| `web_ipam_changes.py` | Pages: propose (blank or prefilled from a DNS-check or DHCP finding), pending approvals with difference and conflicts, emergency review queue, history, provider setup. |

New table `ipam_record_changes` (SQLite and PostgreSQL serial table): id,
kind (`dns`/`dhcp`), provider, operation, request JSON, plan JSON, plan
SHA-256, state, emergency flag and reason, review state and reviewer,
conflict reason, requested/approved/executed by and when, pre-image,
post-image, verification result, error, rollback-of id. Providers are stored
in settings (no secrets); secrets in the vault.

"Propose fix" links on the DNS check ("no PTR record", "PTR points
elsewhere") and DHCP findings ("managed device on a dynamic lease") prefill
the form. Nothing is proposed automatically.

## 8. Tests

- Unit: input validation and encoding (including attempts to inject PowerShell
  through names and descriptions); strict output parsing; state machine,
  four-eyes rule and emergency self-approval rules; revalidation refusal;
  rollback; expiry.
- A fake Windows host in the test suite: an SSH target (the CI already runs an
  OpenSSH server with a scripted shell) whose fake `powershell` decodes
  `-EncodedCommand`, checks it is byte-identical to a shipped script, and
  answers from an in-memory zone/scope model.
- Native PostgreSQL test for the new table and transitions.
- **Not possible here:** running against a real Windows Server. Qualification
  on the owner's Windows DNS/DHCP (or a lab Windows Server) is required before
  anything leaves `partial`.

## 9. Delivery in slices

1. Request model, approval, emergency self-approval and review queue, frozen
   plan, expiry, pages — with Windows DNS A/AAAA/PTR/CNAME.
2. Windows DHCP reservations, with live lease conflict checks.
3. "Propose fix" links from the DNS check and DHCP findings; paired PTR.

## 10. Prerequisites on the owner's side

- OpenSSH Server enabled on the Windows DNS/DHCP server, or on a management
  host with RSAT DnsServer/DhcpServer tools.
- A dedicated service account in DnsAdmins and DHCP Administrators (ideally
  behind a JEA endpoint limited to the cmdlets in section 3).
- The server's SSH host key checked once when the provider is added.

## 11. Open questions for the owner

1. Is OpenSSH on the Windows server (or a management host) acceptable, or does
   your policy require WinRM?
2. Should deletions be allowed in the first release, or only add/replace?
3. Are your DHCP scopes in a failover relationship? If so, should NetConfig
   refuse reservation changes unless the relationship replicates them?
