"""Package manifest parity for the monitoring-history upgrade."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

def builder():
    spec=importlib.util.spec_from_file_location("netconfig_packaging_builder",ROOT/"tools/rpm-builder/rpm_builder.py")
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module

def test_history_rebuild_tool_is_in_both_payload_manifests():
    mod=builder()
    name,version,release=mod.parse_spec_identity(ROOT/"packaging/netconfig.spec")
    files={item.path:item for item in mod.collect_netconfig_payload(ROOT,version+"-"+release+".el10")}
    path="/opt/netconfig/rebuild_history.py"
    assert files[path].body==(ROOT/"opt/netconfig/rebuild_history.py").read_bytes()
    assert files[path].mode==0o644
    spec=(ROOT/"packaging/netconfig.spec").read_text(encoding="utf-8")
    assert path in spec.split("%files",1)[1].split("%changelog",1)[0]
    assert files["/opt/netconfig/netconfig/PACKAGE_VERSION"].body==(version+"-"+release+".el10\n").encode()

def test_canonical_source_tar_includes_spec_bootstrap_input():
    script=(ROOT/"packaging/build-rpm.sh").read_text(encoding="utf-8")
    install=script.index('install -m 0755 "$PROJECT_ROOT/packaging/bootstrap-postgres-core.sh"')
    archive=script.index('tar -C "$STAGE"')
    assert install < archive
    assert '"$SOURCE_ROOT/packaging/bootstrap-postgres-core.sh"' in script
