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

# Current SITE-04 recovery and identity integration — 2026-12-09

Development only; PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO. Sole parent 680 files, SHA-256 b737033ed43a319cee753ffd45c5fdea108f527d9dfab6a7a693ebc6e93a8b5f. All preceding content below is retained as historical context, not a new release claim.

R7: the existing administrator permanent-resource ledger supports exact captured managed-ID filtering across names, without current-name backfill or new storage. Bounded scan (20 batches and existing display budget); cursor tracks scanned records, not matches. Empty pages with continuation are not proof of absence. Legacy unidentified records remain unknown. No physical identity or arbitrary-time reconstruction.

R8: local restore rejects duplicate manifest entries, extra files, nested symlinks, retained HA-storage witnesses and unsafe configuration overlap before recovery mutation. Restored files and directories are flushed before publishing ready. Local recovered epochs cannot rejoin HA, grant cached HA scheduler eligibility or authorize HA Site SNMP transfer. This is a conservative fail-closed source decision, not a distributed custody mechanism. Legacy absent-marker semantics remain; other hosts and old binaries are not fenced by this marker. Later restore I/O failures may leave partial configuration with a pending epoch; offline operator recovery remains required. No new schema, distributed lease service or deployment.

R1/R2 retained; R3/R4/R5 unchanged PARTIAL; R6 OPEN (trusted authenticated ASIC/per-prefix and leaked-prefix acquisition absent); R7 PARTIAL; R8 OPEN (cross-host custody and fencing absent). Existing R6 offline parser is not trusted acquisition; remote SSH collection remains outside SITE-04, and SITE-05 is NOT_STARTED until original source dependencies are satisfied. Original 160 capabilities / 15 groups / 11 phases, known defects, acceptance and evidence remain unchanged. SITE-04 acceptance: 隔離子網可收集，憑證限站點與設備範圍。 SITE-05 acceptance: 固定允許命令，不變成任意遠端 shell。 Native PostgreSQL/site 0/16 PASS, NOT_RUN. scope_complete=false, full_regression_green=false, installation_approved=false, release_eligible=false. See detached current verification for actual source tests and blockers. No production actions.

---

# SITE-04 Per-Prefix Hardware FIB — offline evidence decoder

Status: PARTIAL / IMPLEMENTED_TESTING_DEFERRED / Production NO-GO.

## Evidence and design boundary

Cisco document 213908, Configure VRF Route Leak on Nexus Switches (verification section): https://www.cisco.com/c/en/us/support/docs/ios-nx-os-software/nx-os-software/213908-configure-vrf-route-leak-on-nexus.html . Cisco describes a forwarding route report at line-card level with slot, IPv4 VRF table, prefix, next-hop, interface and labels. The NX-OS 10.1(x) command reference also documents the forwarding command: https://www.cisco.com/c/en/us/td/docs/dcn/nx-os/nexus9000/101x/command-reference/show/b_n9k_show_commands_101x/m_f_showcmds.html . The decoder supports only the documented table layout, not every NX-OS version or platform. No supported per-prefix hardware proof OID was established in this research. Existing CEF and TCAM/resource adapters cannot establish individual hardware installation.

This is an offline parser, not a remote adapter. Do not feed its output into the live store, invent a Collector proof or reinterpret a reported slot as a verified ASIC. No new SSH implementation, credential use, command generation, network access, persistent state or automatic startup. No V6 guard; existing V5 contract unchanged.

## Local usage (source tree, no device connection)

Provide a locally obtained report body (without prompt/command echo) from a separately authorized capture. For example, in the extracted netconfig directory:

```sh
PYTHONPATH=opt/netconfig python -m netconfig.site_prefix_hardware --prefix 192.0.2.0/24 --vrf BLUE < report.txt
```

This command reads at most 65,537 bytes from stdin and rejects more than 65,536 bytes. On success it returns JSON with a SHA-256 of the exact input, observed rows and explicit unauthenticated / unverified states. On invalid/unsupported input it exits 2, produces no JSON and only a fixed diagnostic. No input is evaluated as code or sent to a device. Slot coverage is reported slots only, no claim of complete inventory. Exact canonical IPv4 network and expected case-sensitive VRF `/base` header required. IPv4 or Attached next hop and bounded Ethernet interface required. Recursive routes, labels, non-Ethernet interfaces, IPv6, other table formats, prompts, empty slots, duplicate slots/rows, control sequences, different prefix (including LPM matches), truncated headers and overflow refused; 32 slots, 128 rows. Report checksum is integrity identification only, not a signature or provenance proof. A syntactically valid but fabricated or stale report can parse; it remains unverified. Partial row truncation or omitted slots cannot be detected without trusted acquisition metadata.

## Remaining work and qualification

Acquire actual platform/model/version fixtures, trusted device identity and time, explicit VRF binding, authorized fixed read-only acquisition, coverage and truncation checks, authenticated Collector admission, historical persistence and UI; retain no-proof semantics on errors. Hardware/ASIC qualification requires platform-specific evidence rather than arbitrary CLI text. Live ECMP forwarding, actual leaked-prefix provenance, cross-VRF history, Aruba/Fortinet, IPv6, authoritative non-IF-MIB empty tables, typed Unknown, all-writer Vault isolation, native PostgreSQL/HA/AlmaLinux/RPM and full regression remain open. No SITE-05 start. Earlier NetFlow and central MAC parsing issues remain open. No release approval.
