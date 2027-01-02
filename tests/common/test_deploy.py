import json
import runpy
import subprocess
import sys
from pathlib import Path

from bridgit.api import full_auction

DEPLOY = Path(__file__).parents[2] / "tools" / "deploy.py"
DEAL = "N:AQ32.K432.A2.K32 K4.Q875.K985.876 J865.AJ6.QJ7.A54 T97.T9.T643.QJT9"


def test_the_copy_works_without_this_package(tmp_path):
    target = tmp_path / "bidding"
    target.mkdir()
    (target / "old.py").write_text("")
    runpy.run_path(str(DEPLOY))["build"](target, "abc 2026-01-01")

    assert not (target / "old.py").exists()
    assert (target / "VERSION").read_text() == "abc 2026-01-01\n"
    assert "from bidding.api import" in (target / "api.md").read_text("utf-8")
    assert "bridgit" not in (target / "api.md").read_text("utf-8")
    code = f"""
import json, sys
from bidding.api import full_auction
result = [full_auction({DEAL!r}, system=s) for s in ("2-over-1", "Rannaruutu")]
assert not any(name.split(".")[0] == "bridgit" for name in sys.modules)
print(json.dumps(result))
"""
    done = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == [full_auction(DEAL, system=s)
                                       for s in ("2-over-1", "Rannaruutu")]
