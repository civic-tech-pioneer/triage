"""adv S629: use-triage-values must not retract a person's prior that triage never bridged.

A person-confirmed prior whose source only *mentions* "rating scores@1 <scale>" (any mod's
draft, or a typed ranking-page source) at a value triage never bridged is the person's own.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import regress_S345_triage_item_read as stack  # noqa: E402
from regress_S613_judge import approve, call, confirm  # noqa: E402

SPACE = "adv-s629"
LENS = {"population": "people-first"}
FULL = {"voices": [], "basis": "both", "weights": []}


def retry(preview, name, args):
    for _ in range(12):
        value = call(preview, "triage", name, args)
        if "ok" in value:
            return value["ok"]
        assert value.get("err") == "not_granted", (name, value)
        approve(preview, SPACE)
    raise AssertionError((name, value))


def main():
    old = Path(os.environ["TRIAGE_OLD_DIR"]).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="adv-s629-", dir=os.environ.get("ADV_TMP")))
    env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
    stack.ROOT = old
    preview = stack.serve(tmp, env)
    try:
        board = retry(preview, "api.open-board", {
            "space": SPACE, "source": "old.md", "markdown": "- Repair bridge\n- Restore lights\n",
            "rater-profile": None, "comparer-profile": None, "deliberation-roles": []})
        for _ in range(10):
            approve(preview, SPACE)
            if retry(preview, "api.continue-import", {"board": board}):
                break
        before = retry(preview, "api.get", {"board": board, "lens": LENS})
        subject = before["items"][0]["subject"]
        for dimension in before["dimensions"]:
            if dimension["name"] in ("importance", "urgency", "effort"):
                retry(preview, "api.rate", {"board": board, "subject": subject,
                      "dimension": dimension["id"], "milli": 6000})
        for _ in range(15):
            if not confirm(preview, SPACE):
                break
        before = retry(preview, "api.get", {"board": board, "lens": LENS})
        mine = call(preview, "ranking", "api.prior-as", {
            "ranking": before["ranking"], "subject": subject, "per-mille": 900, "label": "my call",
            "source": f"local/evil: rating scores@1 {before['scale']}", "voice": "self"})
        assert "ok" in mine, mine
        for _ in range(15):
            if not confirm(preview, SPACE):
                break
        saved = (tmp / "triage/.watane-dev.json").read_text()
        shutil.rmtree(tmp / "triage")
        stack.ROOT = ROOT
        stack.copy_mod(ROOT, tmp / "triage")
        (tmp / "triage/.watane-dev.json").write_text(saved)
        output = stack.command("watane-dev", "serve", "--json", "--dir", str(tmp / "triage"), env=env)
        preview = json.loads(output.splitlines()[-1])["result"]
        after = retry(preview, "api.get", {"board": board, "lens": LENS})
        print("legacy-confirmed", after["legacy-confirmed"])
        retry(preview, "api.use-triage-values", {"board": board})
        rows = call(preview, "ranking", "api.inspect", {
            "ranking": after["ranking"], "target": subject, "lens": FULL})["ok"]
        assert any(row["voice"] == "self" and row["state"] == "stated" for row in rows), \
            "the person's own 900 prior was retracted by use-triage-values"
        print("held")
    finally:
        subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                       env=env, capture_output=True)


if __name__ == "__main__":
    main()
