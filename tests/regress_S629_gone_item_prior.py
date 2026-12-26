"""S629 F1.2 (r2): when a scored item leaves the source, triage takes back its prior (TECHNICAL 2, 6)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import regress_S345_triage_item_read as stack  # noqa: E402
from regress_S613_judge import approve, call  # noqa: E402

SPACE = "s629-gone"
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


def triage_priors(preview, ranking, subject):
    rows = call(preview, "ranking", "api.inspect", {"ranking": ranking, "target": subject, "lens": FULL})["ok"]
    return [row for row in rows if row["voice"].endswith("for:local/triage") and row["state"] == "stated"]


def main():
    stack.check_pins()
    with tempfile.TemporaryDirectory(prefix="triage-s629-gone-", dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
        preview = stack.serve(tmp, env)
        try:
            board = retry(preview, "api.open-board", {
                "space": SPACE, "source": "plan.md", "markdown": "- Keep\n- Remove\n",
                "rater-profile": None, "comparer-profile": None, "deliberation-roles": []})
            for _ in range(12):
                approve(preview, SPACE)
                if retry(preview, "api.continue-import", {"board": board}):
                    break
            view = retry(preview, "api.get", {"board": board, "lens": LENS})
            keep, remove = (row["subject"] for row in view["items"])
            for subject in (keep, remove):
                for dimension in view["dimensions"]:
                    if dimension["name"] in ("importance", "urgency", "effort"):
                        retry(preview, "api.rate", {"board": board, "subject": subject,
                              "dimension": dimension["id"], "milli": 6000})
            assert triage_priors(preview, view["ranking"], remove), "triage stated no prior to start with"
            retry(preview, "api.reload", {"board": board, "markdown": "- Keep\n"})
            for _ in range(12):
                if retry(preview, "api.continue-import", {"board": board}):
                    break
            after = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert any(row["subject"] == remove and row["gone"] for row in after["items"]), after["items"]
            assert not any(row["subject"] == remove for row in after["carried"]), after["carried"]
            left = triage_priors(preview, view["ranking"], remove)
            assert not left, ("regress_S629_gone_item_prior_retracted", left)
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True)


if __name__ == "__main__":
    main()
