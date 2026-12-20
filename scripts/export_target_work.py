"""Export target work from a factory plan and GitHub issues (TECHNICAL section 4)."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


MAX_BODY = 4096


def plan_entries(plan: str, repo: str) -> list[dict[str, str]]:
    entries = []
    in_slices = False
    current = None
    body_lines = []
    seen_slices = set()

    def finish() -> None:
        if current is not None:
            entries.append({**current, "body": "\n".join(body_lines).strip()[:MAX_BODY]})

    for line_number, line in enumerate(plan.splitlines(), start=1):
        if line.startswith("## "):
            finish()
            current = None
            body_lines = []
            in_slices = line.strip() == "## Slices"
        elif in_slices and line.startswith("The main line:"):
            # Watane's current plan keeps the active slices in prose on one
            # line. The line and slice number together give each a stable id.
            matches = list(re.finditer(r"\b(S\d+)(?:\s+\([^)]*\))?\s+(?:designs|builds)\b", line))
            for index, match in enumerate(matches):
                slice_id = match.group(1)
                if slice_id in seen_slices or re.search(r"\bupkeep\b", match.group(), re.IGNORECASE):
                    continue
                seen_slices.add(slice_id)
                end = matches[index + 1].start() if index + 1 < len(matches) else len(line)
                title = line[match.start():end].strip(" ,;.")
                entries.append({
                    "id": f"plan:{line_number}:{slice_id}",
                    "title": title,
                    "body": line[:MAX_BODY],
                    "link": f"https://github.com/{repo}/blob/main/factory/PLAN.md#L{line_number}",
                })
        elif in_slices and line.startswith("### "):
            finish()
            body_lines = []
            title = line[4:].strip()
            current = None
            if re.match(r"S\d+\b", title) and not re.search(r"\bupkeep\b", title, re.IGNORECASE):
                current = {
                    "id": f"plan:{line_number}",
                    "title": title,
                    "link": f"https://github.com/{repo}/blob/main/factory/PLAN.md#L{line_number}",
                }
        elif current is not None:
            body_lines.append(line)
    finish()
    return entries


def issue_entries(issues: list[dict]) -> list[dict[str, str]]:
    entries = []
    for issue in issues:
        labels = [label["name"] for label in issue["labels"]]
        if any(label.casefold() == "upkeep" for label in labels):
            continue
        body = f"Labels: {', '.join(labels)}\n\n{issue['body'] or ''}"
        entries.append({
            "id": f"issue:{issue['number']}",
            "title": issue["title"],
            "body": body[:MAX_BODY],
            "link": issue["url"],
        })
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.plan.resolve() == args.output.resolve():
        parser.error("--output must differ from --plan")
    source_root = args.plan.resolve().parent
    git_root = subprocess.run(["git", "-C", str(source_root), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if git_root.returncode == 0:
        source_root = Path(git_root.stdout.strip()).resolve()
    elif source_root.name == "factory":
        source_root = source_root.parent
    if args.output.resolve().is_relative_to(source_root):
        parser.error("--output must be outside the source repository")

    plan = args.plan.read_text(encoding="utf-8")
    result = subprocess.run(
        ["gh", "issue", "list", "--repo", args.repo, "--state", "open", "--limit", "1000", "--json", "number,title,body,labels,url"],
        capture_output=True, text=True,
    )
    if result.returncode:
        print(result.stderr.strip() or f"gh issue list failed (exit {result.returncode})", file=sys.stderr)
        raise SystemExit(result.returncode)
    issues = json.loads(result.stdout)
    export = {"format": "triage-target-work-v1", "entries": plan_entries(plan, args.repo) + issue_entries(issues)}
    args.output.write_text(json.dumps(export, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
