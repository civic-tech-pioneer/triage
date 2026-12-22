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
from regress_S613_judge import confirm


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
            args = {"space": space, "source": "plan.md", "markdown": "".join(f"## Item {n}\n\n" for n in range(31)),
                    "rater-profile": None, "comparer-profile": None, "deliberation-roles": []}
            for _ in range(7):
                opened = page(preview, "triage", "api.open-board", args)
                if "ok" in opened:
                    break
                approve(preview, space)
            assert "ok" in opened, opened
            board = opened["ok"]
            approve(preview, space)
            lens = {"population": "people-first"}
            first = page(preview, "triage", "api.get", {"board": board, "lens": lens})["ok"]
            assert first["import-pending"] == 1, first["import-pending"]
            subjects = [item["subject"] for item in first["items"]]
            assert len(subjects) == 30, len(subjects)
            assert page(preview, "triage", "api.prefer", {"board": board, "a": subjects[0],
                "b": subjects[1], "choice": "a"}) == {"ok": None}
            confirm(preview, space)
            for _ in range(7):
                tested_top = page(preview, "triage", "api.test-top", {"board": board})
                if "ok" in tested_top:
                    break
                assert tested_top == {"err": "not_granted"}, tested_top
                approve(preview, space)
            assert "ok" in tested_top, tested_top
            tested = page(preview, "triage", "api.get", {"board": board, "lens": lens})["ok"]["tested"]
            assert tested, "test-top should save a question before the import resumes"
            assert "ok" in page(preview, "attitudes", "owner.withdraw", {"space": space, "identity": "local/ranking"})
            assert page(preview, "triage", "api.add-item", {"board": board, "title": "Fix teh login bug", "body": "", "link": ""}) == {"err": "not_granted"}
            # The next refusal is before the subject can be made at all.
            assert "ok" in page(preview, "attitudes", "owner.withdraw", {"space": space, "identity": "local/triage"})
            assert page(preview, "triage", "api.add-item", {"board": board, "title": "Keep the audit log", "body": "", "link": ""}) == {"err": "not_granted"}
            approve(preview, space)
            assert page(preview, "triage", "api.continue-import", {"board": board}) == {"ok": True}
            resumed = page(preview, "triage", "api.get", {"board": board, "lens": lens})["ok"]
            assert resumed["tested"] == tested, (resumed["tested"], tested)
            assert resumed["import-pending"] == 0
            assert len(resumed["items"]) == 32, len(resumed["items"])
            assert any(item["title"] == "Fix teh login bug" for item in resumed["items"])
            assert not any(item["title"] == "Keep the audit log" for item in resumed["items"])
            assert "ok" in page(preview, "triage", "api.add-item", {"board": board, "title": "Keep the audit log", "body": "", "link": ""})
            shown = [i["subject"] for i in page(preview, "triage", "api.get", {"board": board, "lens": lens})["ok"]["items"]]
            assert len(shown) == 33, len(shown)
            assert page(preview, "triage", "api.move-item", {"board": board, "subject": shown[-2], "before": shown[-1], "after": ""}) == {"ok": None}
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True, timeout=30)


if __name__ == "__main__":
    main()
