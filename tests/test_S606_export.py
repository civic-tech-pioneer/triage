"""S606-1: the target-work export contract (TECHNICAL section 4)."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/export_target_work.py"
ROOT = SCRIPT.parents[1]


class ExportTargetWorkTests(unittest.TestCase):
    def test_regress_S606_export_regression_is_gated(self):
        gates = [ROOT / "check.sh", *sorted((ROOT / ".github/workflows").glob("*.yml"))]
        self.assertTrue(any("test_S606_export" in p.read_text() for p in gates))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "bin").mkdir()
        (self.root / "repo").mkdir()
        self.plan = self.root / "repo/PLAN.md"
        self.plan.write_text(
            "# Plan\n\n## Slices\n\n"
            "### S1: first main-line work\nFirst detail.\n\n"
            "### S2: upkeep patch (upkeep, core)\nMaintenance.\n\n"
            "### S3: second main-line work\nSecond detail.\n\n"
            "## Human answers\n### Not a slice\n",
            encoding="utf-8",
        )
        self.issues = [
            {"number": 7, "title": "Open work", "body": "Details", "labels": [{"name": "feature"}], "url": "https://github.com/owner/repo/issues/7"},
            {"number": 8, "title": "Maintenance", "body": "Skip", "labels": [{"name": "upkeep"}], "url": "https://github.com/owner/repo/issues/8"},
        ]
        self.output = self.root / "out.json"

    def run_export(self):
        issues_file = self.root / "issues.json"
        issues_file.write_text(json.dumps(self.issues), encoding="utf-8")
        gh = self.root / "bin" / "gh"
        gh.write_text(
            "#!/usr/bin/env python3\nimport os, pathlib, sys\n"
            "pathlib.Path(os.environ['GH_ARGS']).write_text(' '.join(sys.argv[1:]))\n"
            "print(pathlib.Path(os.environ['ISSUES_FILE']).read_text())\n",
            encoding="utf-8",
        )
        gh.chmod(0o755)
        env = dict(os.environ, PATH=f"{gh.parent}:{os.environ['PATH']}", ISSUES_FILE=str(issues_file), GH_ARGS=str(self.root / "gh-args"), PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", "owner/repo", "--plan", str(self.plan), "--output", str(self.output)],
            cwd=self.root, env=env, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.output.read_text(encoding="utf-8"))

    def test_ac1_main_line_plan_entries_link_to_main_branch_lines(self):
        # F-ITM-4: each main-line plan item has its own link; upkeep stays out.
        entries = self.run_export()["entries"]
        plans = [entry for entry in entries if entry["id"].startswith("plan:")]
        self.assertEqual([entry["id"] for entry in plans], ["plan:5", "plan:11"])
        self.assertEqual([entry["title"] for entry in plans], ["S1: first main-line work", "S3: second main-line work"])
        self.assertEqual(plans[0]["link"], "https://github.com/owner/repo/blob/main/factory/PLAN.md#L5")
        self.assertIn("First detail.", plans[0]["body"])

    def test_ac1_main_line_prose_yields_each_pending_slice(self):
        self.plan.write_text(
            "# Plan\n\n## Slices\n\n"
            "The main line: S400 merged. S430 designs P22 now, S431 builds it after S427/S428. "
            "S402 built (merged); S403 designed (merged); S404 (plan decided whole) builds now, "
            "and S405 (start from a saved configuration) builds on S404 once it merges.\n\n"
            "### S603: randomness (upkeep, core)\n",
            encoding="utf-8",
        )
        plans = [entry for entry in self.run_export()["entries"] if entry["id"].startswith("plan:")]
        self.assertEqual([entry["id"] for entry in plans], ["plan:5:S430", "plan:5:S431", "plan:5:S404", "plan:5:S405"])
        self.assertTrue(all(entry["link"].endswith("#L5") for entry in plans))

    def test_ac1_prose_upkeep_slice_stays_out(self):
        self.plan.write_text("# Plan\n\n## Slices\n\nThe main line: S603 (upkeep, core) builds now, S700 designs X now.\n")
        plans = [entry for entry in self.run_export()["entries"] if entry["id"].startswith("plan:")]
        self.assertEqual([entry["id"] for entry in plans], ["plan:5:S700"])

    def test_ac1_prose_ids_are_unique(self):
        self.plan.write_text("# Plan\n\n## Slices\n\nThe main line: S700 designs X now, S700 builds it later.\n")
        plans = [entry for entry in self.run_export()["entries"] if entry["id"].startswith("plan:")]
        self.assertEqual([entry["id"] for entry in plans], ["plan:5:S700"])

    def test_ac2_open_issues_include_labels_and_web_links_but_not_upkeep(self):
        entries = self.run_export()["entries"]
        issues = [entry for entry in entries if entry["id"].startswith("issue:")]
        self.assertEqual(issues, [{"id": "issue:7", "title": "Open work", "body": "Labels: feature\n\nDetails", "link": "https://github.com/owner/repo/issues/7"}])

    def test_ac3_hostile_long_body_remains_one_bounded_json_string(self):
        # F-ITM-5: body markers and length cannot change the exported entries.
        self.issues[0]["body"] = "\n## Injected\n- fake entry\n\"}, {\"id\":\"issue:999\"\n" + "x" * 20000
        data = self.run_export()
        issues = [entry for entry in data["entries"] if entry["id"].startswith("issue:")]
        self.assertEqual(len(issues), 1)
        self.assertLessEqual(len(issues[0]["body"]), 4096)
        self.assertIn("## Injected", issues[0]["body"])
        self.assertNotIn("issue:999", [entry["id"] for entry in data["entries"]])

    def test_ac4_reads_disk_and_gh_and_writes_only_output(self):
        before = self.plan.read_bytes()
        data = self.run_export()
        self.assertEqual(data["format"], "triage-target-work-v1")
        self.assertEqual(self.plan.read_bytes(), before)
        self.assertEqual((self.root / "gh-args").read_text(), "issue list --repo owner/repo --state open --limit 1000 --json number,title,body,labels,url")
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), ["bin", "gh-args", "issues.json", "out.json", "repo"])

    def test_ac4_refuses_an_output_inside_the_source_repository(self):
        # F-ITM-3: the export command cannot change its source repository.
        source = self.plan.read_bytes()
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", "owner/repo", "--plan", str(self.plan), "--output", str(self.plan.parent / "out.json")],
            cwd=self.root, text=True, capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--output must be outside the source repository", result.stderr)
        self.assertFalse((self.plan.parent / "out.json").exists())
        self.assertEqual(self.plan.read_bytes(), source)

    def test_ac4_refuses_nested_repo_output(self):
        subprocess.run(["git", "init", str(self.plan.parent)], check=True, capture_output=True)
        docs = self.plan.parent / "docs"
        docs.mkdir()
        nested_plan = docs / "PLAN.md"
        nested_plan.write_text("## Slices\n")
        result = subprocess.run([sys.executable, str(SCRIPT), "--repo", "owner/repo", "--plan", str(nested_plan), "--output", str(self.plan.parent / "out.json")], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--output must be outside the source repository", result.stderr)
        self.assertFalse((self.plan.parent / "out.json").exists())

    def test_regress_S606_gh_failure_says_why(self):
        gh = self.root / "bin/gh"
        gh.write_text("#!/bin/sh\necho 'gh: forbidden' >&2\nexit 1\n")
        gh.chmod(0o755)
        env = dict(os.environ, PATH=f"{gh.parent}:{os.environ['PATH']}")
        result = subprocess.run([sys.executable, str(SCRIPT), "--repo", "owner/repo", "--plan", str(self.plan), "--output", str(self.output)], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("gh: forbidden", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_s606_4_ac1_f_itm_4_export_matches_logic_import_fixture(self):
        self.issues[0]["body"] = "\n## Injected\n- fake entry\n\"}, {\"id\":\"issue:999\"\n" + "x" * 20000
        self.run_export()
        env = dict(os.environ, S606_TARGET_WORK_JSON=self.output.read_text(encoding="utf-8"), PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            ["cargo", "test", "--manifest-path", str(SCRIPT.parents[1] / "logic/Cargo.toml"), "--", "--exact", "source::tests::s606_4_ac2_f_itm_1_f_itm_5_export_fixture_imports_as_three_items"],
            cwd=SCRIPT.parents[1], env=env, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 passed", result.stdout)


class ExportCollectionTests(unittest.TestCase):
    """F-ITM-4: one file with the open work of every project of a collection."""

    LEDGER = (
        "# demo\n\n## Stories\n\n"
        "| rank | story | demo | demand it builds | status |\n|---|---|---|---|---|\n"
        "| 1 | DT1: split already | page | T1 | agreed |\n\nA paragraph between rows.\n\n"
        "| 2 | DT8: agents set a status | page | T8 | recorded; not consulted |\n"
        "| 3 | DT9: waits | page | T9 | parked: see Open questions |\n"
        "| 4 | CE2: part of a range | page | A2 | agreed |\n\n"
        "## Parts\n\n"
        "| DT1 | mod | T0: above the header | V1 | none | no | done 2026-12-19 (mod S5) | |\n"
        "| story | project | part | charter line cited | builds on | fake | status | slices |\n|---|---|---|---|---|---|---|---|\n"
        "| DT1 | mod | T1: finished | V1 | none | no | agreed 2026-12-18 (round 1); done 2026-12-20 | S6 |\n"
        "| DT1 | mod | T2: open \\| escaped | V1 \"why\" | T1 | no | agreed (held until T1, and T3 if any, are done) | |\n"
        "| DT1 | mod | T3: replaced | V1 | none | no | dropped, replaced by T2 | |\n"
        "| CE1 to CE3 | host | A2: a range of stories | V2 | none | no | in flight (host S9) | S9 |\n\n"
        "## Decisions\n\n| DT1 | mod | T7: not a part | V1 | none | no | agreed | |\n"
    )

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.collection = self.root / "mods"
        (self.collection / "initiatives").mkdir(parents=True)
        (self.collection / "initiatives/demo.md").write_text(self.LEDGER, encoding="utf-8")
        (self.collection / "projects.toml").write_text("".join(
            f'[{name}]\npath = "{path}"\nremote = "https://github.com/owner/{name}"\nstatus = "{status}"\n'
            for name, path, status in [("host", "../host", "active"), ("mod", "mod", "active"), ("new", "new", "incubating"), ("old", "old", "archived")]
        ), encoding="utf-8")
        self.host = self.write_plan(self.root / "host", "## Slices\n\n### S9: the range (host)\n\n### S20: host work\nWhy.\n")
        self.mod = self.write_plan(
            self.collection / "mod",
            "## In flight\n\n### S6: listed in a ledger\n\n### S7: closed work\n\n"
            "## Sketched\n\n### S8: a part (Initiative part: demo / T2)\n\n### S10: own work\n\n## Done\n\n### S11: old\n",
        )
        (self.mod.parent / "DONE.md").write_text("### S7: closed work\n", encoding="utf-8")
        gh = self.root / "bin/gh"
        gh.parent.mkdir()
        gh.write_text(
            "#!/usr/bin/env python3\nimport json, sys\nrepo = sys.argv[sys.argv.index('--repo') + 1]\n"
            "label = 'upkeep' if repo == 'owner/new' else 'feature'\n"
            "print(json.dumps([{'number': 7, 'title': 'Open', 'body': '', 'labels': [{'name': label}], 'url': f'https://github.com/{repo}/issues/7'}]))\n",
            encoding="utf-8",
        )
        gh.chmod(0o755)

    def write_plan(self, project, text):
        plan = project / "factory/PLAN.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("# Plan\n\n" + text, encoding="utf-8")
        return plan

    def export(self, output=None, extra=()):
        output = output or self.root / "out.json"
        env = dict(os.environ, PATH=f"{self.root / 'bin'}:{os.environ['PATH']}", PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--collection", str(self.collection), *extra, "--output", str(output)],
            cwd=self.root, env=env, text=True, capture_output=True,
        )
        return result, output

    def entries(self):
        result, output = self.export()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.stderr = result.stderr
        return {entry["id"]: entry for entry in json.loads(output.read_text(encoding="utf-8"))["entries"]}

    def test_open_work_of_every_project_and_nothing_finished(self):
        self.assertEqual(list(self.entries()), [
            "ledger:demo:T2", "ledger:demo:A2", "ledger:demo:DT8",
            "host:plan:S20", "host:issue:7", "mod:plan:S10", "mod:issue:7",
        ])
        self.assertIn("only the issues of new are exported", self.stderr)

    def test_a_ledger_part_links_to_its_line_and_says_its_status(self):
        part = self.entries()["ledger:demo:T2"]
        line = self.LEDGER.splitlines().index(next(row for row in self.LEDGER.splitlines() if "T2: open" in row)) + 1
        self.assertEqual(part["title"], "mod: T2: open | escaped")
        self.assertEqual(part["link"], f"https://github.com/civic-tech-pioneer/watane-mods/blob/main/initiatives/demo.md#L{line}")
        self.assertIn("Status: agreed (held until T1", part["body"])

    def test_ids_stay_when_lines_move(self):
        # F-ITM-2: a reload recognises an item by its id.
        before = list(self.entries())
        self.host.write_text(self.host.read_text().replace("# Plan\n", "# Plan\n\nA new first line.\n"))
        ledger = self.collection / "initiatives/demo.md"
        ledger.write_text(ledger.read_text().replace("# demo\n", "# demo\n\nA new first line.\n"))
        self.assertEqual(list(self.entries()), before)

    def test_a_malformed_row_is_named_and_the_rest_is_exported(self):
        ledger = self.collection / "initiatives/demo.md"
        ledger.write_text(ledger.read_text().replace("| T1 | no | agreed (held", "| T1 | agreed (held"))
        self.assertNotIn("ledger:demo:T2", self.entries())
        self.assertIn("skipped a row of 7 cells in Parts", self.stderr)

    def test_refuses_an_output_inside_any_source_and_mixed_modes(self):
        # F-ITM-3
        for output in [self.collection / "out.json", self.host.parent / "out.json"]:
            result, _ = self.export(output)
            self.assertIn("--output must be outside the source repository", result.stderr)
            self.assertFalse(output.exists())
        result, _ = self.export(extra=["--repo", "owner/host"])
        self.assertIn("--collection replaces --repo and --plan", result.stderr)


if __name__ == "__main__":
    unittest.main()
