"""Slow served-stack proof: only a cold host can prove persistent board items and provider grants."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S610_read_order import ROOT, PROVIDERS, approve, command, page, tool
from regress_S285_slow_agent import input_for, script
from regress_S613_judge import confirm
from regress_S345_triage_item_read import page_url


BROWSER = r"""
const { chromium } = require('playwright');
const url = process.argv[1];
(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_EXECUTABLE || undefined,
    args: process.getuid?.() === 0 ? ['--no-sandbox'] : []});
  try {
    for (const width of [1280, 375]) {
      for (const scheme of ['light', 'dark']) {
        const page = await browser.newPage({viewport: {width, height: 900}, colorScheme: scheme});
        await page.goto(url);
        const table = page.locator('section[aria-label="Item overview"] table');
        try { await table.locator('tbody tr').first().waitFor({timeout: 30000}); }
        catch (error) { throw Error(`${error}; page: ${(await page.locator('body').textContent()).slice(0, 1000)}`); }
        const rows = table.locator('tbody tr');
        if (await rows.count() !== 3) throw Error(`expected three overview rows at ${width}/${scheme}`);
        const text = await table.textContent();
        if (!text.includes('Board work') || !text.includes('Pending board work') || !text.includes('New source item'))
          throw Error(`overview missing active item at ${width}/${scheme}: ${text}`);
        const metrics = await page.evaluate(() => {
          const wrap = document.querySelector('.overview-scroll');
          const title = document.querySelector('.overview-title');
          return {doc: document.documentElement.scrollWidth, wrap: wrap.scrollWidth,
            client: wrap.clientWidth, minTitle: getComputedStyle(title).minWidth,
            whiteSpace: getComputedStyle(title).whiteSpace};
        });
        if (width === 375 && (metrics.doc > width || metrics.wrap <= metrics.client))
          throw Error(`overview should scroll inside 375 px page: ${JSON.stringify(metrics)}`);
        if (metrics.whiteSpace !== 'normal' || metrics.minTitle !== '192px')
          throw Error(`title should wrap at 12 rem: ${JSON.stringify(metrics)}`);
        await page.close();
      }
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


def main():
    with tempfile.TemporaryDirectory(prefix="triage-s621-") as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
        mock_source = Path(os.environ.get("AGENT_MOCK_DIR", PROVIDERS / "agentic-harness/mock"))
        mock = tmp / "mock"
        shutil.copytree(mock_source, mock, ignore=shutil.ignore_patterns(".git", "target", "node_modules", ".watane-dev.json", "logic.wasm"))
        folders = {part: Path(os.environ.get(part.upper().replace("-", "_") + "_MOD_DIR", PROVIDERS / part))
                   for part in ["attitudes", "rating", "ranking", "deliberation", "system-one", "gateway", "vault"]}
        old_mod = Path(os.environ.get("TRIAGE_OLD_DIR", ROOT))
        folders["triage"] = old_mod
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
            if old_mod != ROOT:
                kept_args = {"space": "s621-old", "source": "old.md", "markdown": "- Kept item\n",
                             "rater-profile": None, "comparer-profile": None, "deliberation-roles": []}
                for _ in range(7):
                    kept_open = page(preview, "triage", "api.open-board", kept_args)
                    if "ok" in kept_open:
                        break
                    approve(preview, "s621-old")
                assert "ok" in kept_open, kept_open
                kept_board = kept_open["ok"]
                approve(preview, "s621-old")
                for _ in range(10):
                    done = page(preview, "triage", "api.continue-import", {"board": kept_board})
                    assert "ok" in done, done
                    if done["ok"]:
                        break
                kept_view = page(preview, "triage", "api.get", {"board": kept_board,
                    "lens": {"population": "people-first"}})["ok"]
                assert len(kept_view["items"]) == 1, kept_view
                settings = (tmp / "triage/.watane-dev.json").read_text()
                shutil.rmtree(tmp / "triage")
                shutil.copytree(ROOT, tmp / "triage", ignore=shutil.ignore_patterns(
                    ".git", "target", "node_modules", ".watane-dev.json", "logic.wasm"))
                (tmp / "triage/.watane-dev.json").write_text(settings)
                preview = json.loads(command("watane-dev", "serve", "--json", "--dir", str(tmp / "triage"), env=env).splitlines()[-1])["result"]
                for _ in range(7):
                    result = page(preview, "triage", "api.get", {"board": kept_board,
                        "lens": {"population": "people-first"}})
                    if "ok" in result:
                        break
                    assert result.get("err") == "not_granted", result
                    approve(preview, "s621-old")
                assert "ok" in result, result
                reopened = result["ok"]
                assert all(item["status"] is None and item["set-back"] is None for item in reopened["items"]), reopened  # F-ITM-8: old boards begin without statuses.
                assert [{k: v for k, v in item.items() if k not in ("made-on-board", "status", "set-back")} for item in reopened["items"]] == kept_view["items"], (kept_view, reopened)
                assert reopened["dimensions"] == kept_view["dimensions"]
                assert reopened["order"] == kept_view["order"]
                assert all(not item["made-on-board"] for item in reopened["items"])
            source_file = tmp / "source.md"
            source_file.write_bytes(b"## Source item\nSource body")
            original_bytes = source_file.read_bytes()
            markdown = original_bytes.decode()
            args = {"space": "s621", "source": "plan.md", "markdown": markdown,
                    "rater-profile": "s621-rate", "comparer-profile": None, "deliberation-roles": []}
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
            rated_entries = page(preview, "rating", "api.get", {"scale": current["scale"]})["ok"]["entries"]
            ranked_entries = page(preview, "ranking", "api.entries", {"ranking": current["ranking"]})["ok"]
            assert any(row["subject"] == subject for row in rated_entries), rated_entries
            assert any(row["subject"] == subject and row["included"] for row in ranked_entries), ranked_entries
            rows = tool(preview, "read-order", {"board": board})
            assert any(row["title"] == "Board work" and row["link"] == add_args["link"]
                       and row["place"] is None and row["sureness"] == "not placed yet" for row in rows), rows
            withdrawn = page(preview, "attitudes", "owner.withdraw", {"space": "s621", "identity": "local/ranking"})
            assert "ok" in withdrawn, withdrawn
            pending_args = {"board": board, "title": "Pending board work", "body": "", "link": ""}
            assert page(preview, "triage", "api.add-item", pending_args) == {"err": "not_granted"}
            assert page(preview, "triage", "api.add-item", {**pending_args, "title": "Edited while refused"}) == {"err": "not_granted"}
            approve(preview, "s621")
            hidden = page(preview, "triage", "api.get", view_args)["ok"]
            assert all(item["title"] != "Pending board work" for item in hidden["items"]), hidden
            assert "ok" in page(preview, "triage", "api.continue-import", {"board": board})
            recovered = page(preview, "triage", "api.get", view_args)["ok"]
            pending = next(item for item in recovered["items"] if item["title"] == "Pending board work")
            assert pending["made-on-board"] and not pending["gone"], pending
            assert all(item["title"] != "Edited while refused" for item in recovered["items"]), recovered
            same = page(preview, "triage", "api.add-item", pending_args)
            assert same == {"ok": pending["subject"]}, same
            assert sum(item["title"] == "Pending board work" for item in page(preview, "triage", "api.get", view_args)["ok"]["items"]) == 1
            reloaded = page(preview, "triage", "api.reload", {"board": board, "markdown": markdown})
            assert "ok" in reloaded, reloaded
            after = page(preview, "triage", "api.get", view_args)["ok"]
            assert next(item for item in after["items"] if item["subject"] == subject)["gone"] is False
            assert any(row["title"] == "Board work" for row in tool(preview, "read-order", {"board": board}))
            assert source_file.read_bytes() == original_bytes
            source_file.write_bytes(b"## New source item\nNew body")
            edited_bytes = source_file.read_bytes()
            changed = page(preview, "triage", "api.reload", {"board": board, "markdown": edited_bytes.decode()})
            assert "ok" in changed, changed
            after_change = page(preview, "triage", "api.get", view_args)["ok"]
            assert next(item for item in after_change["items"] if item["title"] == "Source item")["gone"]
            assert any(item["title"] == "New source item" and not item["gone"] for item in after_change["items"])
            assert all(not item["gone"] for item in after_change["items"] if item["made-on-board"])
            assert source_file.read_bytes() == edited_bytes
            for role in page(preview, "attitudes", "api.roles", {"space": "s621"})["ok"]:
                enabled = page(preview, "attitudes", "owner.enable-role", {"space": "s621",
                    "identity": role["identity"], "name": role["name"], "enabled": True})
                assert "ok" in enabled, enabled
            dim = next(row["id"] for row in after_change["dimensions"] if row["name"] == "importance")
            rater_args = {"board": board, "subject": subject, "dimension": dim}
            first = page(preview, "triage", "api.run-rater", rater_args)
            assert first == {"err": "refused"}, first
            todos = page(preview, "attitudes", "api.current", {"space": "s621",
                "kinds": ["local/rating#rating.todo"], "subjects": None})["ok"]
            assert len(todos) == 1, todos
            script(preview, "s621-rate", input_for(preview, todos[0]["subject"], True), "8")
            assert "ok" in page(preview, "triage", "api.run-rater", rater_args)
            for dimension in after_change["dimensions"]:
                if dimension["id"] == dim:
                    continue
                rated = page(preview, "triage", "api.rate", {"board": board, "subject": subject,
                    "dimension": dimension["id"], "milli": 5000})
                assert "ok" in rated, rated
            for _ in range(30):
                confirm(preview, "s621")
                placed = page(preview, "triage", "api.get", view_args)["ok"]
                if any(row["subject"] == subject for row in placed["order"]):
                    break
                time.sleep(.2)
            assert any(row["subject"] == subject for row in placed["order"]), placed["order"]
            ordered_rows = tool(preview, "read-order", {"board": board})
            assert next(row for row in ordered_rows if row["title"] == "Board work")["place"] is not None
            if os.environ.get("S621_BROWSER_PROOF"):
                command("node", "-e", BROWSER, page_url(preview, "triage"), env=env)
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True, timeout=30)


if __name__ == "__main__":
    main()
