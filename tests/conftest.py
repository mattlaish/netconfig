"""Session setup shared by all tests.

pyproject's ``pythonpath`` puts ``opt/netconfig`` on ``sys.path`` for the
pytest process only. Many tests start real child processes
(``python -m netconfig...``, ``python -c "from netconfig import ..."``) that
must import the same source tree, so the path is also exported to the
environment those children inherit. Without this, plain ``pytest`` (CI, the
qualification harness) fails those tests while a shell with PYTHONPATH set
passes them.
"""
import os
from pathlib import Path

_SOURCE = str(Path(__file__).resolve().parents[1] / "opt" / "netconfig")
_current = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
if _SOURCE not in _current:
    os.environ["PYTHONPATH"] = os.pathsep.join([_SOURCE, *_current])
