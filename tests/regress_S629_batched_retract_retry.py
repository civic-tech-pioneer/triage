"""S629 R3.1: a refused agent-set replacement at the end of a batched reload stays retryable."""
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
from regress_S629_gone_item_prior import triage_priors  # noqa: E402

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
            kept = next(row["subject"] for row in view["items"] if row["title"] == "Keep")
            plain = next(row["subject"] for row in view["items"] if row["title"] == "Remove plain")
            removed = next(row["subject"] for row in view["items"] if row["title"] == "Remove scored")
            for subject in (kept, removed):
                for dimension in view["dimensions"]:
                    if dimension["name"] in ("importance", "urgency", "effort"):
                        retry(preview, "api.rate", {"board": board, "subject": subject,
                              "dimension": dimension["id"], "milli": 6000})
            # The first removed item has no triage prior and is already absent in Ranking.
            # The kept scored item makes a prior grant necessary for the new set.
            # The final batch commits before its atomic set prune is refused. A read
            # cannot claim the derived set is current until that prune is approved.
            ok(preview, "ranking", "api.remove", {"ranking": view["ranking"], "subjects": [plain]})
            # The first reload call imports 30 rows, and continue-import handles the rest.
            markdown = "- Keep\n" + "".join(f"- New {n}\n" for n in range(31))
            access = next(row for row in ok(preview, "attitudes", "owner.access", {"space": SPACE})
                          if any(kind.endswith("#ranking.prior") for kind in row["approved-writes"]))
            writes = [kind for kind in access["approved-writes"] if not kind.endswith("#ranking.prior")]
            assert len(writes) + 1 == len(access["approved-writes"]), access
            ok(preview, "attitudes", "owner.approve", {"space": SPACE,
               "identity": access["identity"], "reads": access["approved-reads"], "writes": writes})
            reload = call(preview, "triage", "api.reload", {"board": board, "markdown": markdown})
            assert "ok" in reload, reload
            refused = call(preview, "triage", "api.continue-import", {"board": board})
            assert refused.get("err") == "not_granted", refused
            assert triage_priors(preview, view["ranking"], removed), "refused set changed the old prior"
            read = call(preview, "triage", "api.get", {"board": board, "lens": LENS})
            assert read.get("err") == "not_granted", read
            approve(preview, SPACE)
            assert retry(preview, "api.continue-import", {"board": board}) is True
            after = retry(preview, "api.get", {"board": board, "lens": LENS})
            assert not triage_priors(preview, view["ranking"], removed), "retry left the old prior"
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
