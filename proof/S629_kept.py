"""S629: upgrade a board written by origin/main and retain its confirmed values."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import regress_S345_triage_item_read as stack  # noqa: E402
from regress_S613_judge import approve, call, confirm, ok, roots, test_top, wait_for_jev  # noqa: E402

SPACE = "s629-kept"
LENS = {"population": "people-first"}


def retry(preview, name, args):
    for _ in range(12):
        value = call(preview, "triage", name, args)
        if "ok" in value:
            return value["ok"]
        assert value.get("err") == "not_granted", (name, value)
        approve(preview, SPACE)
    raise AssertionError((name, value))


def main():
    stack.check_pins()
    old = Path(os.environ["TRIAGE_OLD_DIR"]).resolve()
    os.environ["SYSTEM_ONE_MOD_DIR"] = str(Path(os.environ.get("PROVIDERS_DIR", ROOT.parent)) / "system-one" / "fake")
    with tempfile.TemporaryDirectory(prefix="triage-s629-kept-", dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
        stack.ROOT = old
        preview = stack.serve(tmp, env)
        try:
            board = retry(preview, "api.open-board", {
                "space": SPACE, "source": "old.md", "markdown": "- Repair bridge\n- Restore lights\n",
                "rater-profile": None, "comparer-profile": None, "deliberation-roles": ["judge"],
            })
            for _ in range(10):
                approve(preview, SPACE)
                if retry(preview, "api.continue-import", {"board": board}):
                    break
            before = retry(preview, "api.get", {"board": board, "lens": LENS})
            subject = before["items"][0]["subject"]
            for item in before["items"]:
                for dimension in before["dimensions"]:
                    if dimension["name"] in ("importance", "urgency", "effort"):
                        retry(preview, "api.rate", {"board": board, "subject": item["subject"],
                            "dimension": dimension["id"], "milli": 6000})
            for _ in range(15):
                if not confirm(preview, SPACE):
                    break
            test_top(preview, board, SPACE)
            for name in ("judge-claim", "judge-edge"):
                ok(preview, "attitudes", "owner.enable-role", {
                    "space": SPACE, "identity": "local/deliberation", "name": name, "enabled": True})
            question = retry(preview, "api.get", {"board": board, "lens": LENS})["tested"][0]["question"]
            wait_for_jev(preview, SPACE, question)
            draft = ok(preview, "deliberation", "api.stance", {"space": SPACE,
                "node": roots(preview, SPACE, question)[0], "per-mille": 100,
                "basis": "opinion", "mode": "draft"})
            ok(preview, "attitudes", "owner.confirm", {"space": SPACE, "decisions": [
                {"id": draft, "action": "confirm", "value": None}]})
            test_top(preview, board, SPACE)
            time.sleep(5)
            for _ in range(15):
                if not confirm(preview, SPACE):
                    break
            before = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert before["items"] and before["ratings"], before
            assert any(row["holds-up"] is not None for row in before["tested"]), before["tested"]
            saved = (tmp / "triage/.watane-dev.json").read_text()
            shutil.rmtree(tmp / "triage")
            stack.ROOT = ROOT
            stack.copy_mod(ROOT, tmp / "triage")
            (tmp / "triage/.watane-dev.json").write_text(saved)
            output = stack.command("watane-dev", "serve", "--json", "--dir", str(tmp / "triage"), env=env)
            preview = json.loads(output.splitlines()[-1])["result"]
            # A refused prior write leaves the old board readable and records the
            # blocker. Restore the grant; the next open retries the missing value.
            ranking_access = next(row for row in call(preview, "attitudes", "owner.access", {"space": SPACE})["ok"]
                                  if row["identity"] == "local/ranking")
            limited = call(preview, "attitudes", "owner.approve", {"space": SPACE,
                "identity": "local/ranking", "reads": ranking_access["declared-reads"], "writes": []})
            assert "ok" in limited, limited
            refused = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert refused["legacy-updating"] and refused["legacy-issue"].startswith("Ranking: not_granted"), refused
            approve(preview, SPACE)
            rating_access = next(row for row in ok(preview, "attitudes", "owner.access", {"space": SPACE})
                                 if row["identity"] == "local/rating")
            ok(preview, "attitudes", "owner.approve", {"space": SPACE,
                "identity": "local/rating", "reads": rating_access["declared-reads"], "writes": []})
            refused_rating = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert refused_rating["legacy-issue"].startswith("Rating:") and refused_rating["legacy-holds"] >= 1, refused_rating
            time.sleep(5)
            approve(preview, SPACE)
            after = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert not after["legacy-updating"] and after["legacy-issue"] is None, after
            assert all(item["status"] is None and item["set-back"] is None for item in after["items"]), after  # F-ITM-8: kept boards begin without statuses.
            assert [{k: v for k, v in item.items() if k not in ("status", "set-back")} for item in after["items"]] == before["items"], (before, after)  # F-AGT-2: stored items survive
            assert after["ratings"][0]["score"] == before["ratings"][0]["score"], (before, after)
            assert after["legacy-confirmed"] >= 1, after  # F-TOP-4: person-confirmed prior stays theirs
            assert after["legacy-holds"] >= 1, after  # F-TOP-4: confirmed old holds-up stays theirs
            assert any(row["kind"] == "rating score" for row in after["carried"]), after
            lens = {"voices": [], "basis": "both", "weights": []}
            prior_before = retry(preview, "api.get", {"board": board, "lens": LENS})
            ranking_before = call(preview, "ranking", "api.inspect", {
                "ranking": after["ranking"], "target": subject, "lens": lens})["ok"]
            dimension = next(row["id"] for row in after["dimensions"] if row["name"] == "importance")
            rating_before = call(preview, "rating", "api.inspect", {
                "scale": after["scale"], "subject": subject, "dimension": dimension})["ok"]
            again = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert again["carried"] == prior_before["carried"] and again["legacy-confirmed"] == prior_before["legacy-confirmed"], again
            assert call(preview, "ranking", "api.inspect", {
                "ranking": after["ranking"], "target": subject, "lens": lens})["ok"] == ranking_before
            assert call(preview, "rating", "api.inspect", {
                "scale": after["scale"], "subject": subject, "dimension": dimension})["ok"] == rating_before
            retry(preview, "api.use-triage-values", {"board": board})
            reclaimed = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert reclaimed["legacy-confirmed"] == 0, reclaimed
            remaining = call(preview, "ranking", "api.inspect", {
                "ranking": after["ranking"], "target": subject, "lens": lens})["ok"]
            assert not any(row["voice"] == "self" and row["state"] == "stated" for row in remaining), remaining
            print("S629 kept board: ok")
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True)


if __name__ == "__main__":
    main()
