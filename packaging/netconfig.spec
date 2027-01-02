Name:           netconfig
Version:        2.0.0
Release:        67.17%{?dist}
Summary:        Network configuration and security operations console
License:        Proprietary
BuildArch:      noarch
Source0:        %{name}-%{version}.tar.gz

%global _python_bytecompile_extra 0

BuildRequires:  python3.12
BuildRequires:  systemd-rpm-macros
Requires:       /usr/bin/python3.12
Requires:       /usr/bin/ssh
Requires:       /usr/bin/openssl
Requires:       iputils
Requires:       python3-paramiko >= 3.5
Requires:       python3-paramiko < 5
Suggests:       python3.12dist(psycopg) >= 3
Requires(pre):  shadow-utils
%{?systemd_requires}

%description
NetConfig provides device inventory, encrypted credential storage, configuration
backup and diffing, approval workflows, compliance checks, SNMP monitoring,
NetFlow collection, application monitoring, and a web operations console.

%prep
%autosetup -n %{name}-%{version}

%build
PYTHONPYCACHEPREFIX="%{_tmppath}/%{name}-%{version}-pycache" \
    /usr/bin/python3.12 -m compileall -q opt/netconfig/netconfig opt/netconfig/selftest.py

%install
rm -rf "%{buildroot}"
install -d "%{buildroot}/opt/netconfig"
cp -a opt/netconfig/. "%{buildroot}/opt/netconfig/"
find "%{buildroot}/opt/netconfig" -type d -exec chmod 0755 {} +
find "%{buildroot}/opt/netconfig" -type f -exec chmod 0644 {} +
find "%{buildroot}/opt/netconfig" -type d -name __pycache__ -prune -exec rm -rf {} +
find "%{buildroot}/opt/netconfig" -type f -name '*.py[co]' -delete
printf '%s\n' '%{version}-%{release}' > "%{buildroot}/opt/netconfig/netconfig/PACKAGE_VERSION"
chmod 0644 "%{buildroot}/opt/netconfig/netconfig/PACKAGE_VERSION"

# Defense in depth for sources copied from Windows: Linux shebangs require LF.
install -D -m 0755 /dev/null "%{buildroot}%{_bindir}/netconfig"
sed 's/\r$//' usr/bin/netconfig > "%{buildroot}%{_bindir}/netconfig"
chmod 0755 "%{buildroot}%{_bindir}/netconfig"
install -D -m 0755 packaging/bootstrap-postgres-core.sh \
    "%{buildroot}%{_libexecdir}/netconfig/bootstrap-postgres-core"
install -D -m 0644 usr/lib/systemd/system/netconfig-web.service \
    "%{buildroot}%{_unitdir}/netconfig-web.service"
install -D -m 0644 usr/lib/systemd/system/netconfig-site.service \
    "%{buildroot}%{_unitdir}/netconfig-site.service"
install -D -m 0644 usr/lib/systemd/system/netconfig-backup.service \
    "%{buildroot}%{_unitdir}/netconfig-backup.service"
install -D -m 0644 usr/lib/systemd/system/netconfig-backup.timer \
    "%{buildroot}%{_unitdir}/netconfig-backup.timer"
install -D -m 0640 etc/default/netconfig "%{buildroot}%{_sysconfdir}/default/netconfig"
install -D -m 0644 etc/profile.d/netconfig.sh "%{buildroot}%{_sysconfdir}/profile.d/netconfig.sh"
install -d "%{buildroot}%{_datadir}/netconfig/snmp-profiles"
install -m 0644 usr/share/netconfig/snmp-profiles/*.json "%{buildroot}%{_datadir}/netconfig/snmp-profiles/"
install -d -m 0700 "%{buildroot}%{_localstatedir}/lib/netconfig"
# ADP-24: custom program sensors are registered here by the OS administrator (root-owned, not group/other writable).
install -d -m 0755 "%{buildroot}%{_sysconfdir}/netconfig/sensors.d"
# ADP-22: read-only Kubernetes profiles (root-owned; files root:netconfig 0640).
install -d -m 0755 "%{buildroot}%{_sysconfdir}/netconfig/kubernetes.d"
# ADP-17: RADIUS shared secrets (root-owned; files root:netconfig 0640).
install -d -m 0755 "%{buildroot}%{_sysconfdir}/netconfig/radius.d"
install -d -m 0755 "%{buildroot}%{_sysconfdir}/netconfig/http.d"

%pre
getent group netconfig >/dev/null || groupadd -r netconfig
getent passwd netconfig >/dev/null || \
    useradd -r -g netconfig -d /var/lib/netconfig -s /sbin/nologin \
    -c "NetConfig service account" netconfig
exit 0

%post
%systemd_post netconfig-web.service netconfig-backup.timer

%preun
%systemd_preun netconfig-web.service netconfig-backup.timer netconfig-site.service

%postun
%systemd_postun_with_restart netconfig-web.service netconfig-backup.timer netconfig-site.service

%files
%dir /opt/netconfig
/opt/netconfig/netconfig
/opt/netconfig/selftest.py
/opt/netconfig/rebuild_history.py
/opt/netconfig/README.md
/opt/netconfig/INSTALL.md
/opt/netconfig/WEBGUI.md
/opt/netconfig/CREDENTIALS.md
/opt/netconfig/OPTIONAL_FEATURES.md
%{_bindir}/netconfig
%{_libexecdir}/netconfig/bootstrap-postgres-core
%{_unitdir}/netconfig-web.service
%{_unitdir}/netconfig-site.service
%{_unitdir}/netconfig-backup.service
%{_unitdir}/netconfig-backup.timer
%config(noreplace) %attr(0640,root,netconfig) %{_sysconfdir}/default/netconfig
%{_sysconfdir}/profile.d/netconfig.sh
%dir %{_datadir}/netconfig
%dir %{_datadir}/netconfig/snmp-profiles
%{_datadir}/netconfig/snmp-profiles/*.json
%dir %attr(0700,netconfig,netconfig) %{_localstatedir}/lib/netconfig
%dir %attr(0755,root,root) %{_sysconfdir}/netconfig
%dir %attr(0755,root,root) %{_sysconfdir}/netconfig/sensors.d
%dir %attr(0755,root,root) %{_sysconfdir}/netconfig/kubernetes.d
%dir %attr(0755,root,root) %{_sysconfdir}/netconfig/radius.d
%dir %attr(0755,root,root) %{_sysconfdir}/netconfig/http.d

%changelog
* Sat Jan 02 2027 NetConfig Maintainers <noreply@netconfig.invalid> - 2.0.0-67.17
- Consolidated corrective source release for all source changed after 67.16.
- Repair qualification full-regression budgets, summary parsing and child-process source path.
- Q-1 ruff and mypy gates clean; no intended runtime behaviour change from lint repairs.
- Add the R67.17 qualification runner and frozen candidate manifest; live gates refused on source drift.
- Live AlmaLinux, PostgreSQL and device qualification remain deferred.

* Wed Dec 02 2026 OpenAI <noreply@openai.com> - 2.0.0-67.16
- Compact Devices cards with accessible floating details.
- Move Combined connected subnets to device details and preserve next-hop lines.
- Normalize FortiOS default VRF and confirm enabled fixed static-route evidence.
- Preserve seven-day detail, thirty-day daily summaries and offline rebuild tooling.

* Tue Dec 01 2026 OpenAI <noreply@openai.com> - 2.0.0-67.15
- Keep seven-day monitoring detail and thirty-calendar-day daily summaries with atomic bounded compaction.
- Stop inventory-wide Sensor rewrites after individual SNMP polls and preserve sign-in responsiveness.
- Include verified offline history rebuild tooling, recent security and operator workflow corrections.

* Thu Nov 12 2026 OpenAI <noreply@openai.com> - 2.0.0-67.14
- Show saved monitoring availability on Devices cards and move collection settings into Network devices.
- Refresh Traffic views in place, add destination reverse DNS, and compact the throughput display.
- Display the installed RPM version on the login page and authenticated footer.

* Wed Nov 11 2026 OpenAI <noreply@openai.com> - 2.0.0-67.13
- Confirm configured IPv4 static routes by matching running configuration with the active route table.
- Preserve separate route-proof and next-hop identity evidence through the database, REST API, and Layer 3 Web topology.

* Wed Nov 11 2026 OpenAI <noreply@openai.com> - 2.0.0-67.12
- Add an operator-controlled Layer 3/Combined option to retain next-hop route lines between devices that share a connected subnet.
- Preserve next-hop direction, gateway address and outgoing-interface evidence without changing the default topology layout.

* Tue Nov 10 2026 OpenAI <noreply@openai.com> - 2.0.0-67.11
- Replace the topology circle/full-mesh presentation with evidence-separated layered diagrams and de-duplicated links.
- Streamline Traffic summaries and filtered raw records, add one-response per-device Vault credential reveal, and make Alerts/Incidents/Changes optional in the console.
- Add per-device Compliance summary widgets and auto-refresh Device Overview monitoring trends from saved data without device polling.

* Fri Nov 06 2026 OpenAI <noreply@openai.com> - 2.0.0-67.10
- Default Physical topology to confirmed LLDP/CDP adjacency and keep FDB/MAC reachability as an explicit optional overlay.
- Hide evidence-free inventory from the default Physical, Layer 3 and Combined canvases while retaining operator opt-in and complete API evidence.
- Show the full package version in the Web console footer and preserve existing state across upgrade.

* Fri Nov 06 2026 OpenAI <noreply@openai.com> - 2.0.0-67.9
- Group persisted SNMP vendor measurements into multi-series trend charts instead of per-value history walls.
- Add evidence-driven Network and System monitoring charts to Device Overview while preserving Application-only isolation.
- Bound multi-Sensor history reads to avoid one database query per chart line.

* Thu Nov 05 2026 OpenAI <noreply@openai.com> - 2.0.0-67.8
- Prefer the explicitly stored enable_password when one Web vault secret is both the SSH and enable reference.
- Do not misreport route learning as attempted when configuration collection failed before route commands ran.

* Thu Nov 05 2026 OpenAI <noreply@openai.com> - 2.0.0-67.7
- Verify legacy ssh-rsa/SHA-1 host-key signatures inside the opted-in compatibility transport when the AlmaLinux crypto backend refuses SHA-1 RSA verification.
- Keep strict PKCS#1 v1.5 decoding, managed known_hosts verification, the 512-bit floor and normal-device OpenSSH isolation.

* Wed Nov 04 2026 OpenAI <noreply@openai.com> - 2.0.0-67.6
- Add an opt-in isolated SSHv2 compatibility backend for legacy KEX/cipher/MAC and RSA host keys from 512 bits.
- Verify or pin the device host key before authentication; normal devices continue to use system OpenSSH.

* Wed Nov 04 2026 OpenAI <noreply@openai.com> - 2.0.0-67.5
- Filter unsupported per-device legacy SSH algorithms, including removed ssh-dss; give actionable negotiation errors.
- Validate missing SNMPv3 credentials and honor manual/saved connection-test credentials without stripping password spaces.
- Preserve SSHv2, host-key checking and prior Endpoint CSV/history fixes; live device qualification remains deferred.

* Tue Nov 03 2026 OpenAI <noreply@openai.com> - 2.0.0-67.4
- Add authenticated filtered Endpoints CSV export of IP, MAC and likely switch/port with uncertainty retained.
- Preserve 67.3 history cleanup fixes; no new fix for the still-investigated large-database startup delay.

* Tue Nov 03 2026 OpenAI <noreply@openai.com> - 2.0.0-67.3
- Package indexed, bounded Sensor cleanup with a separate SQLite maintenance connection to keep sign-in responsive.
- Include restored evidence/routing/vendor measurements and October workflow corrections; preserve configuration and state.
- Corrective upgrade from 67.2; live AlmaLinux qualification remains deferred.

* Fri Sep 25 2026 OpenAI <noreply@openai.com> - 2.0.0-67.2
- Corrective RC: repair fresh login, migration ordering, Core PostgreSQL preflight, Core/History DB separation, and fresh PostgreSQL bootstrap.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-67.1
- Corrective RC: remove legacy direct-write bypasses and consolidate operator Console surfaces.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-67
- R67 freezes feature authority and adds full release-candidate/artifact qualification, exact-candidate evidence binding, synchronized release metadata, and SPDX source SBOM.
- R67 cannot promote RELEASED; all required LIVE_RC gates remain mandatory for RC qualification and R68 remains the explicit production release decision.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-66
- R66 adds bounded read-only health/readiness/lag/queue/DB/ingest/correlation/collector/drop/retention/disk/restart/last-success supportability telemetry and sanitized support bundles.
- Add request correlation IDs and fixed LIVE_SUPPORT qualification hooks without adding device-write authority or MC-12.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-65
- R65 completes the persisted-data-first operator journey from incident and hypothesis through evidence, topology/path planning, exact proposal approval, Structured Change verification, and post-change evidence.
- Reuse existing approval, frozen-snapshot revalidation, execution, verification, recovery, rollback, audit, and MC-11 authority; no MC-12 or parallel execution engine is added.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-64
- R64 hardens session/RBAC/request framing, OAuth egress validation, hostile archive handling, and independent abuse qualification boundaries.
- Local abuse evidence is explicitly separated from LIVE_ABUSE production security evidence.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-63
- R63 adds PostgreSQL session-generation-aware advisory fencing, scheduler takeover/revalidation, failure-domain HA readiness, and fenced distributed-task recovery semantics.
- Expired worker leases enter RECOVERY_REQUIRED instead of being silently replayed; completion requires the current claim token/generation.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-62.1
- Refuse RESTCONF redirects to close redirect-target SSRF/TLS-downgrade paths.
- Terminate OpenSSH option parsing before the managed user@host target.
- Refresh executable-mode repair coverage for all required operational entry points.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-62
- R62 hardens PostgreSQL concurrency/recovery with bounded retry-safe DB transactions, fail-closed connection-loss semantics, MC-11 planning/external-ingest concurrency serialization, and live PostgreSQL qualification gates.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-61
- R61 adds repeatable scale/performance qualification tooling, local synthetic comparative benchmarks, production scale hook gates, capacity/latency/resource evidence, and explicit MC-10 overload-bound verification without changing network execution authority.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-60
- R60 adds fail-closed appliance lifecycle preservation, transactional R59-to-R60 upgrade/rollback tooling, local-state recovery, PostgreSQL rollback-database switching, service-state restoration, disk-space preflight, and lifecycle qualification evidence.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-59
- R59/MC-11 adds persisted topology-aware forward/return path planning, policy evidence/gap/change-point reasoning, candidate what-if, and schema-bounded Structured Change proposals while preserving approval-only execution authority.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-58
- R58/MC-10 adds bounded correlation production hardening, durable run/replay telemetry, restart recovery, retention controls, self-monitoring, and qualification truth without claiming deferred live gates.

* Thu Sep 24 2026 OpenAI <noreply@openai.com> - 2.0.0-57
- Add MC-9 read-only Operations Correlation Console dashboard and global bounded traffic analytics
- Surface supporting/contradicting hypothesis evidence without causal/root-cause authority

* Wed Sep 23 2026 OpenAI <noreply@openai.com> - 2.0.0-56
- Add MC-8 source-bound external evidence ingestion, connector health, replay protection, and Settings/Integrations
- Preserve evidence-only authority: no external response/reconfiguration or arbitrary-command plane

* Wed Sep 23 2026 OpenAI <noreply@openai.com> - 2.0.0-55
- Add MC-7 deterministic incident correlation with versioned evidence-backed hypotheses
- Require entity/dependency context, retain supporting and contradicting evidence, and fail closed on inferred/unknown/stale dependency claims
- Add incident correlation API/Web surfaces while explicitly avoiding confirmed-causation or root-cause verdicts

* Wed Sep 23 2026 OpenAI <noreply@openai.com> - 2.0.0-54.1
- Add MC-6 L3 Routing Topology follow-up with route/interface evidence collected during normal config collection
- Add VRF/freshness-aware managed next-hop resolution plus Physical/Layer 3/Combined topology views
- Preserve fail-closed ambiguity semantics and keep topology rendering free of device I/O

* Wed Sep 23 2026 OpenAI <noreply@openai.com> - 2.0.0-54
- Add MC-6 typed Service & Dependency Graph entities and provenance/freshness-aware relationships
- Add bounded cycle-safe dependency traversal, impact reuse, and read-only NI-7 L3/VRF network overlays
- Add dependency API/WebUI surfaces while keeping UNKNOWN fail-closed and configuration authority separate

* Wed Sep 23 2026 OpenAI <noreply@openai.com> - 2.0.0-53
- Add MC-5 typed Incident evidence references and deterministic unified timeline semantics
- Add normalized summary-only change events and bounded external evidence storage without connector/action authority
- Add Incident investigation API/CLI/Web grouping with late-arrival and evidence-retention handling; no automatic root-cause verdict

* Sun Sep 20 2026 OpenAI <noreply@openai.com> - 2.0.0-48
- Add persisted normalized Sensor Engine and read-only /api/v1/sensors endpoint
- Generate device, endpoint, interface, topology, and known Loop Protection sensors from existing DB/cache evidence only
- Enforce OK/WARNING/CRITICAL/UNKNOWN semantics; missing evidence stays UNKNOWN without fabricated values
- Add device/type/status sensor API filtering and regression coverage; no new polling or device I/O

* Sat Sep 19 2026 OpenAI <noreply@openai.com> - 2.0.0-46
- Add cached-data device health sensor cards and operator-oriented MIB summaries
- Rename Desired State UI to Configuration Baselines / Templates & Drift
- Move collection profile access out of everyday navigation and clarify network-device use
- Preserve existing approval behavior; distributed Site Edge architecture remains deferred

* Fri Sep 18 2026 OpenAI <noreply@openai.com> - 2.0.0-45
- Simplify Operations, collection, MIB, and SNMP operator workflows
- Remove duplicate top-level Network Intelligence navigation
- Keep Automation Requests HTTP renderer and regression coverage

* Fri Sep 18 2026 OpenAI <noreply@openai.com> - 2.0.0-44
- Repair the Intent Automation Operations tab renderer and add HTTP regression coverage
- Preserve the Release 43 sidebar/theme refresh and neutral NetConfig branding
- Keep all device mutations behind approval and snapshot-revalidation workflows

* Fri Sep 18 2026 OpenAI <noreply@openai.com> - 2.0.0-43
- Refresh the web console chrome with a left sidebar navigation layout
- Apply the supplied green shared theme palette and accessibility styling
- Remove organization-specific visible branding from the console UI

* Fri Sep 18 2026 OpenAI <noreply@openai.com> - 2.0.0-42
- Add a dependency-free offline RPM builder and verifier under tools/rpm-builder
- Preserve canonical rpmbuild/AlmaLinux qualification as the production packaging authority
- Add deterministic RPM reproducibility, payload/source-identity, scriptlet, dependency, and config-flag tests

* Thu Sep 17 2026 OpenAI <noreply@openai.com> - 2.0.0-41
- Correct campaign retry REST parsing to use the form-encoded request contract
- Add HTTP retry-route and Git-index executable-mode regression coverage
- Reduce Ruff correctness/style debt without broadening lint ignores; keep unavailable tool execution explicit

* Thu Sep 17 2026 OpenAI <noreply@openai.com> - 2.0.0-40
- Add NI-7 L3/VRF path and route-dependency intelligence
- Persist explicit route observations and fail closed on ambiguous/incomplete forwarding evidence
- Preserve analytics-only decision support; live Q-1 qualification remains deferred

* Wed Sep 16 2026 OpenAI <noreply@openai.com> - 2.0.0-39
- Q-1 Production Qualification Hardening: fix guarded installer release validation
- Pin Ruff/mypy qualification tools and GitHub Actions revisions for reproducible CI
- Add AlmaLinux 10 RPM build/static qualification CI job; keep installed-runtime gate explicit

* Wed Sep 16 2026 OpenAI <noreply@openai.com> - 2.0.0-38
- Git Reproducibility Hardening: commit required launchers/package helpers as Git 100755
- Pin Ruff CI gate and modernize Python 3.12 lint debt without broadening lint ignores
- Require fresh-clone source qualification before packaging

* Wed Sep 16 2026 OpenAI <noreply@openai.com> - 2.0.0-37
- Package Release 37 NI-6 Enterprise Operations & Qualification Hardening
- Add canonical AlmaLinux 10 RPM install/upgrade workflow and explicit first-admin bootstrap
- Preserve local-only web bind, noreplace configuration, runtime state, and deferred live qualification boundaries

* Sun Sep 13 2026 OpenAI <noreply@openai.com> - 2.0.0-34
- Add UI-1 Unified Automation & Operations Console for PH-4, NI-5, VM-1, NA-1, NA-2 and HA-1
- Preserve durable approval/snapshot verification for all network mutations; add telemetry edit and recovery evidence workflows
- Add UI-1 focused Web/RBAC/CSRF/CSP regressions and full source/artifact lineage evidence

* Sat Sep 12 2026 OpenAI <noreply@openai.com> - 2.0.0-33
- Add PH-4 structured configuration transactions with durable approval, verification, rollback and recovery evidence
- Add NI-5 telemetry, VM-1 model packs, NA-1 desired state, NA-2 fleet campaigns, and HA-1 control-plane recovery foundation
- Harden automation writes behind frozen change-request snapshots and preserve executable/source quality gates

* Sat Sep 12 2026 OpenAI <noreply@openai.com> - 2.0.0-32
- Qualification Q-1: production runtime/service-backed qualification harnesses
- Add controlled PostgreSQL core pg_dump/pg_restore workflow with checksum and destructive-restore guard
- Add runtime preflight, real PostgreSQL concurrency/leadership qualification tests, and hardened backup unit

* Sat Sep 12 2026 OpenAI <noreply@openai.com> - 2.0.0-31
- Platform Hardening PH-3: read-only NETCONF, RESTCONF and gNMI structured adapters
- Add per-device protocol profiles, explicit fail-closed fallback policy, CLI/API/Web surfaces
- Keep structured credentials vault-backed; gNMI uses a mode-0600 ephemeral config and secret-free argv

* Fri Sep 11 2026 OpenAI <noreply@openai.com> - 2.0.0-30
- Platform Hardening PH-2: optional PostgreSQL core backend with schema bootstrap and readiness
- Add advisory-lock scheduler leadership and SKIP LOCKED distributed task claiming
- Add protected pre-vault PostgreSQL service credential and SQLite-to-PostgreSQL migration tooling

* Fri Sep 11 2026 OpenAI <noreply@openai.com> - 2.0.0-29
- Platform Hardening PH-1: Web-console structural decomposition and strict nonce CSP

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-28
- Add NI-4 operational alert acknowledge/resolve lifecycle and maintenance windows
- Add bounded SMTP notification retry/backoff plus durable scheduled operational reports
- Add NI-4 CLI, scoped REST API and Web Ops Alerts surfaces

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-27
- Add NI-3 bounded SNMP v1/v2c Trap ingestion and normalized operational event stream
- Add targeted re-poll, event deduplication and NI-2 dependency-aware suppression
- Add events:read CLI/API/Web event visibility

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-26
- Add NI-2 normalized LLDP/ENTITY-MIB chassis and IF-MIB interface identity
- Add fail-closed unique managed-neighbor resolution with ambiguity evidence
- Add bounded observed-L2 downstream impact via CLI, REST API and Web topology console

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-25
- Add Network Intelligence NI-1 modern IP-neighbour and VLAN-aware Q-BRIDGE collection
- Add fail-closed IP/MAC/VLAN/switch/port endpoint correlation with staleness and ambiguity
- Add endpoint:read API scope plus CLI and Web endpoint inventory views

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-24
- Close D.5 feature track with opt-in bounded diagnostic retention maintenance
- Preserve durable case metadata and exclude Incident-linked traces from generic pruning

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-23
- Add D.5 Phase 4F Incident Web Console over existing Incident/evidence services

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-22
- Add D.5 Phase 4E bounded secret-safe protocol trace capture for CLI/OpenSSH and SNMP

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-21
- Add D.5 Phase 4D Ed25519 manifest signing and independent fingerprint trust verification
- Keep private signing keys external via systemd credentials or an explicit protected file path
- Add signed diagnostic/support-case verification through CLI and scoped API endpoints

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-20
- Add D.5 Phase 4C bounded support-case export with reference-only incident/timeline indexes
- Add managed case-export storage, incident:export API scope, CLI/API create/list/download and SHA-256 manifests

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-19
- Add D.5 Phase 4B reference-only incident evidence links and unified timeline
- Add immutable drift archive references plus incident timeline CLI/API operations

* Fri Sep 11 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-18
- Add D.5 Phase 4A incident model, lifecycle CLI/API and diagnostic bundle association
- Repair debug download/admin bearer scope registration

* Wed Aug 19 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-16
- Normalize Windows-prepared launcher and service text to LF
- Add packaged and installed launcher shebang regression checks

* Wed Aug 19 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-15
- Reconstruct reproducible AlmaLinux 10 RPM and SRPM packaging
- Add bounded uploaded-MIB-driven vendor SNMP collection and visibility
- Reuse SNMPv3 localized keys and engine discovery to reduce poller CPU use
- Simplify pure-Application device settings

* Wed Aug 26 2026 NetConfig Engineering <noreply@localhost> - 2.0.0-17
- Add dashboard device grouping and search
- Add 24-hour interface history graph
- Add optional PostgreSQL interface-history storage and database settings
- Include the latest GitHub and Claude branch updates
