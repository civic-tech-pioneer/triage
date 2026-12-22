"""Slow served-stack proof: only a cold host can prove persistent board items and provider grants."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S610_read_order import ROOT, PROVIDERS, approve, command, page, tool


def main():
    with tempfile.TemporaryDirectory(prefix="triage-s621-") as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
        mock_source = Path(os.environ.get("AGENT_MOCK_DIR", PROVIDERS / "agentic-harness/mock"))
        mock = tmp / "mock"
        shutil.copytree(mock_source, mock, ignore=shutil.ignore_patterns(".git", "target", "node_modules", ".watane-dev.json", "logic.wasm"))
        folders = {part: Path(os.environ.get(part.upper().replace("-", "_") + "_MOD_DIR", PROVIDERS / part))
                   for part in ["attitudes", "rating", "ranking", "deliberation", "system-one", "gateway", "vault"]}
        folders["triage"] = ROOT
        for part, source in folders.items():
            shutil.copytree(source, tmp / part, ignore=shutil.ignore_patterns(".git", "target", "node_modules", ".watane-dev.json", "logic.wasm"))
        (tmp / "attitudes/.watane-dev.json").write_text(json.dumps({"local_providers": {"agent": str(mock)}}))
        for part in ["rating", "ranking"]:
            (tmp / part / ".watane-dev.json").write_text(json.dumps({"local_providers": {"attitudes": str(tmp / "attitudes")}}))
        (tmp / "deliberation/.watane-dev.json").write_text(json.dumps({"local_providers": {
            "attitudes": str(tmp / "attitudes"), "agent": str(mock), "system-one": str(tmp / "system-one")}}))
        (tmp / "system-one/.watane-dev.json").write_text(json.dumps({"local_providers": {"gateway": str(tmp / "gateway")}}))
        (tmp / "gateway/.watane-dev.json").write_text(json.dumps({"local_providers": {"vault": str(tmp / "vault")}}))
        (tmp / "triage/.watane-dev.json").write_text(json.dumps({"local_providers": {
            **{part: str(tmp / part) for part in ["attitudes", "rating", "ranking", "deliberation"]}, "agent": str(mock)}}))
        preview = json.loads(command("watane-dev", "serve", "--json", "--dir", str(tmp / "triage"), env=env).splitlines()[-1])["result"]
        try:
            source_file = tmp / "source.md"
            source_file.write_bytes(b"## Source item\nSource body")
            original_bytes = source_file.read_bytes()
            markdown = original_bytes.decode()
            args = {"space": "s621", "source": "plan.md", "markdown": markdown,
                    "rater-profile": None, "comparer-profile": None, "deliberation-roles": []}
            for _ in range(7):
                opened = page(preview, "triage", "api.open-board", args)
                if "ok" in opened:
                    break
                approve(preview, "s621")
            assert "ok" in opened, opened
            board = opened["ok"]
            approve(preview, "s621")
            view_args = {"board": board, "lens": {"population": "people-first"}}
            old = page(preview, "triage", "api.get", view_args)["ok"]
            assert len(old["items"]) == 1 and not old["items"][0]["made-on-board"]
            add_args = {"board": board, "title": "  Board work  ", "body": "Board body",
                        "link": "https://example.test/work"}
            for title in [" ", "x" * 201]:
                invalid = page(preview, "triage", "api.add-item", {**add_args, "title": title})
                assert "err" in invalid, invalid
            assert "err" in page(preview, "triage", "api.add-item", {**add_args, "link": "javascript:x"})
            assert len(page(preview, "triage", "api.get", view_args)["ok"]["items"]) == 1
            added = page(preview, "triage", "api.add-item", add_args)
            assert "ok" in added, added
            subject = added["ok"]
            current = page(preview, "triage", "api.get", view_args)["ok"]
            made = next(item for item in current["items"] if item["subject"] == subject)
            assert made["made-on-board"] and not made["gone"] and not made["proposed"]
            assert made["title"] == "Board work" and made["body"] == "Board body"
            rows = tool(preview, "read-order", {"board": board})
            assert any(row["title"] == "Board work" and row["link"] == add_args["link"]
                       and "place" in row and "sureness" in row for row in rows), rows
            reloaded = page(preview, "triage", "api.reload", {"board": board, "markdown": markdown})
            assert "ok" in reloaded, reloaded
            after = page(preview, "triage", "api.get", view_args)["ok"]
            assert next(item for item in after["items"] if item["subject"] == subject)["gone"] is False
            assert any(row["title"] == "Board work" for row in tool(preview, "read-order", {"board": board}))
            assert source_file.read_bytes() == original_bytes
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True, timeout=30)


if __name__ == "__main__":
    main()
