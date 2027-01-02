#!/usr/bin/env python3
"""Generate/check deterministic corrective-RPM release metadata and SPDX 2.3 source SBOM."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "67.17"
VERSION = "2.0.0-67.17"
SCHEMA = "mc11-topology-change-planning-1"
EXCLUDE_NAMES = {
    "SBOM.spdx.json", "RELEASE_MANIFEST.json", "RELEASE_MANIFEST_SHA256.txt",
    "R67_SOURCE_MANIFEST.json", "R67_2_SOURCE_MANIFEST.json", "R67_17_SOURCE_MANIFEST.json", "SHA256SUMS", "ARTIFACT_MANIFEST.json",
    "source-manifest.sha256",
}
EXCLUDE_PARTS = {".git", ".pytest_cache", ".mypy_cache", ".ruff_cache", "__pycache__", "dist", "build", "RPMS", "SRPMS", "SOURCES", "SPECS", "BUILD", "BUILDROOT"}


def digest(path: Path, algorithm: str) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def source_files(root: Path = ROOT):
    result = []
    # Sort by the POSIX relative path: Path ordering is case-insensitive on Windows,
    # which made Windows-generated metadata fail the drift check on Linux.
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file() or any(part in EXCLUDE_PARTS for part in path.relative_to(root).parts):
            continue
        if path.name in EXCLUDE_NAMES or path.suffix in {".pyc", ".rpm"}:
            continue
        result.append(path)
    return result


def spdx_id(relative: str) -> str:
    return "SPDXRef-File-" + hashlib.sha256(relative.encode()).hexdigest()[:24]


def build_sbom():
    files = source_files()
    entries = []
    sha1s = []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        sha1 = digest(path, "sha1")
        sha256 = digest(path, "sha256")
        sha1s.append(sha1)
        entries.append({
            "SPDXID": spdx_id(rel),
            "fileName": "./" + rel,
            "checksums": [
                {"algorithm": "SHA1", "checksumValue": sha1},
                {"algorithm": "SHA256", "checksumValue": sha256},
            ],
            "licenseConcluded": "NOASSERTION",
            "copyrightText": "NOASSERTION",
        })
    verification = hashlib.sha1("".join(sorted(sha1s)).encode()).hexdigest()
    namespace = f"https://netconfig.local/spdx/{VERSION}/{verification}"
    package_id = "SPDXRef-Package-NetConfig"
    relationships = [
        {"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES", "relatedSpdxElement": package_id}
    ] + [
        {"spdxElementId": package_id, "relationshipType": "CONTAINS", "relatedSpdxElement": item["SPDXID"]}
        for item in entries
    ]
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": f"NetConfig {VERSION} source SBOM",
        "documentNamespace": namespace,
        "creationInfo": {"creators": ["Tool: NetConfig deterministic release_metadata.py"], "created": "2026-09-25T00:00:00Z"},
        "packages": [{
            "name": "netconfig",
            "SPDXID": package_id,
            "versionInfo": VERSION,
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": True,
            "packageVerificationCode": {"packageVerificationCodeValue": verification},
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "LicenseRef-Proprietary",
            "copyrightText": "NOASSERTION",
        }],
        "files": entries,
        "relationships": relationships,
        "hasExtractedLicensingInfos": [{
            "licenseId": "LicenseRef-Proprietary",
            "name": "Proprietary - all rights reserved",
            "extractedText": "No open-source license is granted by this artifact.",
        }],
    }


def build_release_manifest(sbom):
    return {
        "name": "NetConfig",
        "version": "2.0.0",
        "current_release": RELEASE,
        "current_package": VERSION,
        "current_slice": "R67.17 Consolidated Corrective Source Release",
        "base_track": "Corrective release identity on R67.16 for all later source; frozen MC-11 feature lineage",
        "status": "IMPLEMENTED_TESTING_DEFERRED",
        "schema_revision": SCHEMA,
        "feature_freeze": True,
        "mc12_defined": False,
        "monitoring_correlation_lineage": "CLOSED at R59/MC-11; do not create MC-12",
        "authority_boundary": "Feature lineage remains frozen. R67.17 gives one release identity to all source changed after the 67.16 RPM (PARITY and capability slices recorded in PRODUCT_CAPABILITIES and patch.md, plus qualification-harness and Q-1 source-gate repairs); packaged as an unsigned offline RPM from the stdlib builder, candidate frozen in R67_17_SOURCE_MANIFEST.json, not live-qualified. R67.16 packaged compact device cards and Combined topology/FortiGate route corrections, preserving R67.15 seven-day detail, thirty UTC+8-calendar-day daily summaries, bounded compaction and offline rebuild tooling. It preserves prior topology, security, Devices/Traffic and operator workflow repairs. No live deployment or release promotion is claimed.",
        "r67_17": {
            "date": "2027-01-02",
            "reason": "Shipped source changed after the 67.16 RPM; package release advances",
            "qualification_runner": "qualification/r67_17_runner.py",
            "source_gates": "Q-1 source gates PASS; Q2 bounded regression 6,353 passed / 0 failed; PostgreSQL integration tier 123 passed",
            "rpm_built": True,
            "rpm_builder": "unsigned stdlib offline builder (tools/rpm-builder); repeat builds byte-identical and verifier PASS; artifact SHA-256 recorded outside source in dist/ to avoid a source/artifact hash cycle",
            "candidate_manifest": "R67_17_SOURCE_MANIFEST.json (tools/freeze_candidate.py); live gates refused on drift",
            "live_qualification": "NOT_RUN: all 12 LIVE_RC gates and live AlmaLinux DNF/systemd/SELinux install",
        },
        "source_update": {
            "date": "2026-12-07",
            "monitoring_history": {"detail_days": 7, "daily_calendar_days": 30, "timezone": "UTC+8"},
            "validation": "119 existing workflow regressions and 4 new compact-card HTTP cases passed; 10 headless Edge workflow cases passed with zero page-script errors; legacy selftest ALL PASS; final hygiene and metadata checks PASS",
            "product_capability_catalogue": {
                "source": "PRODUCT_CAPABILITIES.json",
                "review": "PRODUCT_CAPABILITIES.md",
                "approved_scope": "All original 1-10, plus network, flow, configuration, IPAM and reliability coverage",
                "status": "CATALOGUED_NOT_ALL_IMPLEMENTED",
                "runtime_changed_by_catalogue": False,
                "next": "PARITY-01 Sensor/Channel and ICMP Ping",
            },
            "service_channels": {
                "status": "SOURCE_IMPLEMENTED_PARITY01_PARTIAL",
                "scope": "Configured central/site TCP/UDP, HTTP and TLS typed channels, primary/policies, saved-data compact charts, original observation times and source ownership",
                "compatibility": "Existing scalar IDs, units, alert correlation keys and raw/scalar history retained; legacy rules remain active",
                "write_budget": "One additional bundled row per check result, not per channel; existing raw/scalar writes retained, 7/30 retention and 2 GiB guard unchanged",
                "retry_recovery": "Stable sample tokens plus fresh-source validation; initial fault, recovery and severity projection repairs without duplicate observations",
                "validation": "See TESTING.md service-channel checkpoint; source tests and isolated browser evidence only",
                "not_completed": "Remote-site Ping",
                "live_qualification": "NOT_RUN: AlmaLinux service, actual PostgreSQL, actual remote sites and live devices",
                "rpm_rebuilt": False,
            },
            "snmp_channels": {
                "status": "SOURCE_IMPLEMENTED_PARITY01_PARTIAL",
                "scope": "Typed Vendor numeric/state/hardware measurements, HOST-RESOURCES CPU/RAM/fixed disks, shared Channel policies/API and grouped charts",
                "provenance": "Original MIB timestamps, oldest necessary table evidence, cached-batch deduplication and failed/partial-poll identity safety",
                "compatibility": "Existing scalar values/units/IDs/correlation/history retained; schema changes require explicit migration review",
                "write_budget": "One additional bundled row per genuinely new mapped measurement, existing scalar row retained; not per Channel; 7/30 retention and 2 GiB guard",
                "validation": "261 related PASS; failure subset 149 PASS and final custom-profile/API/alert subset 112 PASS (overlap); one Windows/POSIX mode test deselected; Edge and selftest PASS",
                "live_qualification": "NOT_RUN: actual PostgreSQL, AlmaLinux/systemd/SELinux and live devices",
                "not_completed": "Remote-site Ping",
                "rpm_rebuilt": False,
            },
            "interface_channels": {
                "status": "SOURCE_IMPLEMENTED_PARITY01_PARTIAL",
                "scope": "HC/preferential counters, capacity/continuity/gap-safe rates, error/discard increments, one typed interface bundle, scalar alert compatibility and saved-data UI",
                "storage": "Bounded overwritten interface_counter_state; current interface_stats PostgreSQL fields widened to BIGINT; no history backfill or production operation",
                "write_budget": "One bundle plus four existing scalar observations and at most one existing rate history row per actual interface observation; cache reads deduplicated; 7/30 retention and local 2 GiB reserve",
                "validation": "270 integrated related PASS; final affected subset 157 PASS (overlap); selftest and Edge workflow PASS; PostgreSQL DDL/source only",
                "live_qualification": "NOT_RUN: live SNMP devices, actual PostgreSQL upgrade/locking, AlmaLinux/systemd/SELinux",
                "not_completed": "Remote-site Ping and live qualification; PARITY-02 role/dependency noise policy remains separate",
                "rpm_rebuilt": False,
            },
            "channel_confirmation": {
                "status": "SOURCE_IMPLEMENTED_SEN06",
                "scope": "Per-channel trigger/recovery confirmation, numeric hysteresis, bounded durable current state, shared canonical alert lifecycle, Web/API controls",
                "validation": "123 related regressions PASS; headless Edge save/pending/type controls and theme toggle PASS; no page-script errors",
                "retention": "No timer history; one overwritten current state row per Sensor, existing 7/30 sampling budget preserved",
                "live_qualification": "NOT_RUN: AlmaLinux service and real PostgreSQL; not a full suite",
                "rpm_rebuilt": False,
            },
            "ping_channels": {
                "status": "SOURCE_IMPLEMENTED_PARITY01_PARTIAL",
                "validation": "243 related regressions PASS; final affected Sensor/API subset 81 PASS (overlapping), Windows IPv4/IPv6 loopback and actual worker PASS; headless Edge compact charts/passive refresh PASS; legacy selftest ALL PASS; not a full suite or live Linux/PG qualification",
                "scope": "Single-controller IPv4/IPv6 ICMP Ping, typed bundled channels, primary/limits, shared canonical alerts, compact saved-data charts and Web/API/CLI settings",
                "retention": "Seven-day detail, thirty-calendar-day daily summaries, one bundled row plus one scalar compatibility row per check",
                "not_completed": "Remote-site Ping",
                "qualification": "Windows source/HTTP/loopback evidence only; AlmaLinux service and real PostgreSQL NOT_RUN",
                "rpm_rebuilt": False,
            },
            "optional_features": "Source-only after 67.16: default-off device templates, service-check site collectors and PostgreSQL scheduler HA; service-check cadence repair; real multi-node/site qualification NOT_RUN",
            "optional_feature_live_qualification": "NOT_RUN: AlmaLinux site service, actual PostgreSQL/node failover and cross-host shared storage; DB failover/load balancer external",
            "optional_features_validation": "144 final focused feature/SSH/Web/HA/retention/hygiene tests PASS; full Windows attempt 999 PASS, 24 SKIP, 31 FAIL before three repairs; 26 POSIX limitations and two stale baseline expectations remain separately documented",
            "console": "Compact Devices cards; Combined device network details and persistent next-hop lines; packaged in 67.16",
            "endpoint_port_filter": "Source-only after 67.16: explicit saved trunk recognition, per-device exclude/include rules, shared API/CLI candidate classification and reversible Web/CSV visibility",
            "endpoint_port_filter_validation": "154 related regressions; final 22 trunk cases and 6 Edge workflows PASS (overlapping checks); legacy selftest ALL PASS",
            "topology_validation": "107 targeted regressions and 7 headless Edge interaction cases PASS; no live device qualification",
            "fortigate_routes": "Normalize default VRF 0, preserve nonzero VRFs, parse outgoing interface and selected-route markers; only enabled fixed forwarding config can prove active static routes",
            "real_postgresql": "SKIPPED without isolated NETCONFIG_TEST_FLOW_PG_DSN",
            "rpm_rebuilt": False,
            "live_database_modified": False,
        },
        "release_candidate_policy": {
            "candidate_evidence_bound_to_exact_fingerprint": True,
            "changes_invalidate_prior_rc_evidence": True,
            "all_required_live_rc_gates_required": True,
            "r67_2_cannot_promote_released": True,
            "r67_17_cannot_promote_released": True,
        },
        "sbom": {
            "artifact": "SBOM.spdx.json",
            "format": "SPDX-2.3",
            "files_analyzed": len(sbom["files"]),
            "package_verification_code": sbom["packages"][0]["packageVerificationCode"]["packageVerificationCodeValue"],
        },
        "qualification": {
            "source_tree": "2026-12-01 related source regressions and legacy selftest PASS; offline artifact verification remains distinct from live AlmaLinux and PostgreSQL qualification",
            "vendor_profile_focused": "Historical September checkpoint: 8/8 PASS; November evidence repairs covered by focused source regression",
            "legacy_selftest": "ALL PASS",
            "release_candidate_qualified": False,
            "production_release_claim": False,
        },
        "offline_rpm": {
            "boundary": "offline helper RPM only; deterministic artifact evidence is external to source metadata to avoid a source/artifact hash cycle",
            "artifact_evidence": "see external artifact packaging integrity gate",
        },
        "deferred": [
            "all 12 required LIVE_RC gates",
            "external/upstream Git-index 100755 fresh-clone verification",
            "live AlmaLinux 10 RPM/systemd/SELinux install and upgrade",
            "live PostgreSQL/backup/restore/concurrency/recovery",
            "live multi-node HA/failure-domain failover/fencing",
            "real protocol/vendor device qualification",
            "production scale/performance",
            "independent security/operator/supportability/MC-11 end-to-end acceptance",
        ],
        "release_promotion": "NOT_PERFORMED",
        "production_release_claim": False,
        "next_track": "R68 v2 Production Release Decision only after exact current candidate live qualification",
    }


def serialized(obj):
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sbom = build_sbom()
    release = build_release_manifest(sbom)
    outputs = {
        ROOT / "SBOM.spdx.json": serialized(sbom),
        ROOT / "RELEASE_MANIFEST.json": serialized(release),
    }
    if args.check:
        bad = [path.name for path, content in outputs.items() if not path.is_file() or path.read_text() != content]
        if bad:
            print("release metadata drift: " + ", ".join(bad))
            return 1
        print(f"release metadata PASS: {len(sbom['files'])} SPDX source files")
        return 0
    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8", newline="\n")
    manifest_hash = digest(ROOT / "RELEASE_MANIFEST.json", "sha256")
    (ROOT / "RELEASE_MANIFEST_SHA256.txt").write_text(
        f"{manifest_hash}  RELEASE_MANIFEST.json\n", encoding="utf-8", newline="\n"
    )
    print(f"wrote {VERSION} release metadata: {len(sbom['files'])} SPDX source files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
