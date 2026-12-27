"""S629 R3.1: a refused prior retract at the end of a batched reload stays retryable."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import regress_S345_triage_item_read as stack  # noqa: E402
from regress_S613_judge import approve, call, ok  # noqa: E402

SPACE = "s629-batched-retract"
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
    with tempfile.TemporaryDirectory(prefix="triage-s629-batched-", dir=ROOT.parent) as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / "home"))
        preview = stack.serve(tmp, env)
        try:
            board = retry(preview, "api.open-board", {
                "space": SPACE, "source": "plan.md", "markdown": "- Keep\n- Remove plain\n- Remove scored\n",
                "rater-profile": None, "comparer-profile": None, "deliberation-roles": []})
            for _ in range(12):
                approve(preview, SPACE)
                if retry(preview, "api.continue-import", {"board": board}):
                    break
            view = retry(preview, "api.get", {"board": board, "lens": LENS})
            plain = next(row["subject"] for row in view["items"] if row["title"] == "Remove plain")
            removed = next(row["subject"] for row in view["items"] if row["title"] == "Remove scored")
            for dimension in view["dimensions"]:
                if dimension["name"] in ("importance", "urgency", "effort"):
                    retry(preview, "api.rate", {"board": board, "subject": removed,
                          "dimension": dimension["id"], "milli": 6000})
            # The first removed item has no triage prior and is already absent in Ranking.
            # The old retract path accepts entry_missing, saves drained pending, then the
            # scored item's retract is refused with no continuation left to finish it.
            ok(preview, "ranking", "api.remove", {"ranking": view["ranking"], "subjects": [plain]})
            # The first reload call imports 30 rows, and continue-import handles the rest.
            markdown = "- Keep\n" + "".join(f"- New {n}\n" for n in range(31))
            retry(preview, "api.reload", {"board": board, "markdown": markdown})
            access = next(row for row in ok(preview, "attitudes", "owner.access", {"space": SPACE})
                          if row["identity"] == "local/ranking")
            writes = [kind for kind in access["declared-writes"] if not kind.endswith("#ranking.prior")]
            assert len(writes) + 1 == len(access["declared-writes"]), access
            ok(preview, "attitudes", "owner.approve", {"space": SPACE,
               "identity": "local/ranking", "reads": access["declared-reads"], "writes": writes})
            refused = call(preview, "triage", "api.continue-import", {"board": board})
            assert refused.get("err") == "not_granted", refused
            unfinished = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert any(row["subject"] == removed and not row["gone"] for row in unfinished["items"]), unfinished
            approve(preview, SPACE)
            assert retry(preview, "api.continue-import", {"board": board}) is True
            after = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert all(any(row["subject"] == subject and row["gone"] for row in after["items"])
                       for subject in (plain, removed)), (after["import-pending"],
                                                      [(row["title"], row["gone"]) for row in after["items"][:3]])
            assert len([row for row in after["items"] if not row["gone"]]) == 32, after
            print("S629 batched retract retry: ok")
        finally:
            subprocess.run(["watane-dev", "serve", "--stop", "--json", "--dir", str(tmp / "triage")],
                           env=env, capture_output=True)


if __name__ == "__main__":
    main()
