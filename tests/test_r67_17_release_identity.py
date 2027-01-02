"""R67.17 release identity, qualification runner and harness-repair contracts."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from release_identity import rpm_fields

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "qualification/r67_17_runner.py"


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_r67_17_release_identity_is_synchronized():
    spec = (ROOT / "packaging/netconfig.spec").read_text()
    assert rpm_fields(spec) == ("2.0.0", "67.17")
    assert "- 2.0.0-67.17\n" in spec.split("%changelog", 1)[1].split("\n\n", 1)[0] + "\n"
    manifest = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text())
    assert manifest["current_package"] == "2.0.0-67.17"
    assert manifest["r67_17"]["rpm_built"] is True
    assert manifest["r67_17"]["live_qualification"].startswith("NOT_RUN")
    assert manifest["release_promotion"] == "NOT_PERFORMED"
    assert "netconfig-2.0.0-67.17.el10.noarch.rpm" in (ROOT / "packaging/install-rpm.sh").read_text()
    assert "r67.17" in (ROOT / "ROADMAP.md").read_text().lower()


def test_r67_17_runner_has_fixed_live_matrix_and_no_shell_true():
    mod = _load(RUNNER, "r67_17_runner_test")
    live = [gate for gate in mod.GATES if gate.evidence_class == "LIVE_RC"]
    assert len(live) == 12
    assert len({gate.gate_id for gate in live}) == 12
    assert len({gate.hook_name for gate in live}) == 12
    assert all(gate.gate_id.startswith("R67.17-") for gate in mod.GATES)
    source = RUNNER.read_text()
    assert "shell=True" not in source
    assert "NETCONFIG_R67_17_LIVE_RC" in source
    assert "selected_live_ids == required_live_ids" in source
    assert '"product_baseline": "2.0.0-67.17"' in source
    assert '"production_release_claim": False' in source


def test_r67_17_local_baseline_passes_but_never_claims_release(tmp_path):
    out = tmp_path / "r6717"
    cp = subprocess.run([
        sys.executable, str(RUNNER), "--output-dir", str(out),
        "--include-local", "--gate", "R67.17-BASE-001",
    ], cwd=ROOT, text=True, capture_output=True)
    campaign = json.loads((out / "campaign.json").read_text())
    assert campaign["gates"][0]["status"] == "PASS", cp.stdout + cp.stderr
    assert campaign["product_baseline"] == "2.0.0-67.17"
    assert campaign["release_candidate_qualified"] is False
    assert campaign["production_release_claim"] is False
    assert campaign["release_promotion_performed"] is False


def test_r67_17_live_gate_without_environment_is_not_a_pass(tmp_path):
    out = tmp_path / "live"
    subprocess.run([
        sys.executable, str(RUNNER), "--output-dir", str(out), "--live", "--gate", "R67.17-RC-012",
    ], cwd=ROOT, text=True, capture_output=True)
    campaign = json.loads((out / "campaign.json").read_text())
    assert campaign["gates"][0]["status"] in {"BLOCKED_ENVIRONMENT", "NOT_RUN"}
    assert campaign["release_candidate_qualified"] is False


def test_bounded_regression_reads_pytest_summary_in_any_order():
    mod = _load(ROOT / "qualification/run_bounded_regression.py", "bounded_regression_test")
    assert mod._parse_counts("3 failed, 1159 passed, 25 skipped in 236.05s") == (1159, 3, 25)
    assert mod._parse_counts("1437 passed, 8 skipped in 1.0s") == (1437, 0, 8)
    assert mod._parse_counts("1 error, 10 passed in 1.0s") == (10, 1, 0)


def test_qualification_budgets_fit_the_full_suite():
    source = (ROOT / "qualification/run_bounded_regression.py").read_text()
    assert 'default=900' in source
    for runner in sorted((ROOT / "qualification").glob("*_runner.py")):
        text = runner.read_text()
        assert "'--group-timeout'" not in text and '"--group-timeout"' not in text, runner.name


def test_child_processes_inherit_the_source_path():
    import os
    source = str(ROOT / "opt" / "netconfig")
    assert source in os.environ.get("PYTHONPATH", "").split(os.pathsep)
    cp = subprocess.run([sys.executable, "-c", "import netconfig, sys; print(netconfig.__file__)"],
                        cwd="/", text=True, capture_output=True)
    assert cp.returncode == 0, cp.stderr
    assert cp.stdout.strip().startswith(source)


def test_r67_17_executable_hygiene_and_ci_contract():
    for rel in ("qualification/r67_17_runner.py", "packaging/r67_17-qualify.sh"):
        assert (ROOT / rel).stat().st_mode & 0o111, rel
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "test -x qualification/r67_17_runner.py" in workflow
    assert "qualification/r67_17_runner.py" in workflow.split("python -m py_compile", 1)[1]


def test_candidate_freeze_manifest_detects_every_kind_of_drift(tmp_path):
    freeze = _load(ROOT / "tools/freeze_candidate.py", "freeze_candidate_test")
    (tmp_path / "a.txt").write_text("one")
    (tmp_path / "b.txt").write_text("two")
    (tmp_path / freeze.MANIFEST_NAME).write_text(json.dumps(freeze.build(tmp_path)))
    assert freeze.drift(tmp_path) == []
    (tmp_path / "a.txt").write_text("changed")
    (tmp_path / "b.txt").unlink()
    (tmp_path / "c.txt").write_text("new")
    assert freeze.drift(tmp_path) == ["removed b.txt", "added c.txt", "changed a.txt"]
    assert freeze.drift(tmp_path / "missing") == ["manifest absent"]


def test_r67_17_live_gate_refuses_unfrozen_or_drifted_candidate(tmp_path):
    mod = _load(RUNNER, "r67_17_runner_live_test")
    gate = next(g for g in mod.GATES if g.gate_id == "R67.17-RC-012")
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    hook = hooks / f"{gate.hook_name}.sh"
    hook.write_text("#!/bin/sh\nexit 0\n")
    hook.chmod(0o755)
    env = {"tools": {}, "live_rc_opt_in": True}
    for kind, reason in (("PRE_FREEZE_CRITICAL_METADATA_SHA256", "candidate not frozen"),
                         ("R67_17_SOURCE_MANIFEST_DRIFT", "source drifted from the frozen candidate manifest")):
        mod.candidate_fingerprint = lambda kind=kind: {"kind": kind, "sha256": "0" * 64}
        result = mod.gate_result(gate, env, tmp_path, hooks, False, True)
        assert result["status"] == "BLOCKED_ENVIRONMENT"
        assert result["reason"] == reason
