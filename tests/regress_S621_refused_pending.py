"""Served regression for moving to last while a refused board item is pending (F-ITM-7)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S610_read_order import ROOT, PROVIDERS, approve, command, page


def main():
    with tempfile.TemporaryDirectory(prefix="triage-s621-pending-") as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
        mock_source = Path(os.environ.get("AGENT_MOCK_DIR", PROVIDERS / "agentic-harness/mock"))
        shutil.copytree(mock_source, tmp / "mock", ignore=shutil.ignore_patterns(".git", "target", "node_modules", ".watane-dev.json", "logic.wasm"))
        folders = {part: Path(os.environ.get(part.upper().replace("-", "_") + "_MOD_DIR", PROVIDERS / part))
                   for part in ["attitudes", "rating", "ranking", "deliberation", "system-one", "gateway", "vault"]}
        folders["triage"] = ROOT
        for part, source in folders.items():
            shutil.copytree(source, tmp / part, ignore=shutil.ignore_patterns(".git", "target", "node_modules", ".watane-dev.json", "logic.wasm"))
        (tmp / "attitudes/.watane-dev.json").write_text(json.dumps({"local_providers": {"agent": str(tmp / "mock")}}))
        for part in ["rating", "ranking"]:
            (tmp / part / ".watane-dev.json").write_text(json.dumps({"local_providers": {"attitudes": str(tmp / "attitudes")}}))
        (tmp / "deliberation/.watane-dev.json").write_text(json.dumps({"local_providers": {
            "attitudes": str(tmp / "attitudes"), "agent": str(tmp / "mock"), "system-one": str(tmp / "system-one")}}))
        (tmp / "system-one/.watane-dev.json").write_text(json.dumps({"local_providers": {"gateway": str(tmp / "gateway")}}))
        (tmp / "gateway/.watane-dev.json").write_text(json.dumps({"local_providers": {"vault": str(tmp / "vault")}}))
        (tmp / "triage/.watane-dev.json").write_text(json.dumps({"local_providers": {
            **{part: str(tmp / part) for part in ["attitudes", "rating", "ranking", "deliberation"]}, "agent": str(tmp / "mock")}}))
        preview = json.loads(command("watane-dev", "serve", "--json", "--dir", str(tmp / "triage"), env=env).splitlines()[-1])["result"]
        try:
            space = "s621-pending"
            args = {"space": space, "source": "plan.md", "markdown": "## First\n\n## Second\n\n## Third\n",
                    "rater-profile": None, "comparer-profile": None, "deliberation-roles": []}
            for _ in range(7):
                opened = page(preview, "triage", "api.open-board", args)
                if "ok" in opened:
                    break
                approve(preview, space)
            assert "ok" in opened, opened
            board = opened["ok"]
            approve(preview, space)
            assert "ok" in page(preview, "attitudes", "owner.withdraw", {"space": space, "identity": "local/ranking"})
            assert page(preview, "triage", "api.add-item", {"board": board, "title": "Fix teh login bug", "body": "", "link": ""}) == {"err": "not_granted"}
            approve(preview, space)
            shown = [i["subject"] for i in page(preview, "triage", "api.get", {"board": board, "lens": {"population": "people-first"}})["ok"]["items"]]
            assert len(shown) == 3, shown
            assert page(preview, "triage", "api.move-item", {"board": board, "subject": shown[1], "before": shown[2], "after": ""}) == {"ok": None}
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True, timeout=30)


if __name__ == "__main__":
    main()
