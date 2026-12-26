"""Export target work from factory plans, ledgers and GitHub issues (TECHNICAL section 4)."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib


MAX_BODY = 4096
MAX_LEDGER_TITLE = 160
LEDGER_REPO = "civic-tech-pioneer/watane-mods"
PLAN_SECTIONS = {"## Slices", "## In flight", "## Sketched"}
STORIES = ["rank", "story", "demo", "demand it builds", "status"]
PARTS = ["story", "project", "part", "charter line cited", "builds on", "fake", "status", "slices"]
SLICE = re.compile(r"\bS\d+\b")
PART_ID = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
CLOSED = re.compile(r"(?:^|[;:,.])\s*(?:done|dropped|parked|no longer needed|built \d{4})\b", re.IGNORECASE)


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
            in_slices = line.strip() in PLAN_SECTIONS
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


def list_issues(repo: str) -> list[dict]:
    result = subprocess.run(
        ["gh", "issue", "list", "--repo", repo, "--state", "open", "--limit", "1000", "--json", "number,title,body,labels,url"],
        capture_output=True, text=True,
    )
    if result.returncode:
        print(result.stderr.strip() or f"gh issue list failed (exit {result.returncode})", file=sys.stderr)
        raise SystemExit(result.returncode)
    return json.loads(result.stdout)


def table_rows(text: str, section: str, header: list[str]) -> list[tuple[int, list[str]]]:
    """The rows under one ledger section, with their line numbers.

    Ledgers also hold rows above the header or after a paragraph, so a row counts by its width.
    """
    rows = []
    inside = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            inside = line.strip() == f"## {section}"
        if not inside or not line.startswith("|"):
            continue
        cells = [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if cells == header or set("".join(cells)) <= set("-: "):
            continue
        if len(cells) == len(header):
            rows.append((number, cells))
        else:
            print(f"skipped a row of {len(cells)} cells in {section}, line {number}: expected {len(header)}", file=sys.stderr)
    return rows


def is_open(status: str) -> bool:
    """False once a status says done, built, dropped, parked or no longer needed."""
    while (shorter := re.sub(r"\([^()]*\)", "", status)) != status:
        status = shorter
    return CLOSED.search(status) is None


def named_stories(cell: str) -> set[str]:
    """The story ids a part names, with ranges such as `CE1 to CE6` written out."""
    names = set(re.findall(r"[A-Z]+\d+[a-z]?", cell))
    for prefix, first, last in re.findall(r"([A-Z]+)(\d+) to \1(\d+)", cell):
        names.update(f"{prefix}{number}" for number in range(int(first), int(last) + 1))
    return names


def ledger_entry(name: str, repo: str, number: int, text: str, project: str, details: str) -> dict[str, str] | None:
    part = PART_ID.match(text)
    if part is None:
        print(f"skipped {name} line {number}: it names no part", file=sys.stderr)
        return None
    title = f"{project}: {text}" if project else text
    if len(title) > MAX_LEDGER_TITLE:
        title = title[:MAX_LEDGER_TITLE - 1].rsplit(" ", 1)[0] + "…"
    return {
        "id": f"ledger:{name}:{part.group()}",
        "title": title,
        "body": f"{text}\n\n{details}"[:MAX_BODY],
        "link": f"https://github.com/{repo}/blob/main/initiatives/{name}.md#L{number}",
    }


def ledger_entries(name: str, text: str, repo: str) -> tuple[list[dict[str, str]], set[str]]:
    """The open parts and unsplit stories of a ledger, and the slices it accounts for."""
    entries = []
    slices = set()
    split_stories = set()
    for number, (story, project, part, charter, builds_on, _fake, status, slice_cell) in table_rows(text, "Parts", PARTS):
        split_stories |= named_stories(story)
        slices.update(SLICE.findall(slice_cell))
        if not is_open(status):
            slices.update(SLICE.findall(status))
            continue
        entry = ledger_entry(name, repo, number, part, project,
            f"Initiative: {name}, story {story}\nStatus: {status}\nBuilds on: {builds_on}\nServes: {charter}")
        if entry:
            entries.append(entry)
    for number, (_rank, story, demo, demand, status) in table_rows(text, "Stories", STORIES):
        story_id = PART_ID.match(story)
        if story_id is None or story_id.group() in split_stories or not is_open(status):
            continue
        entry = ledger_entry(name, repo, number, story, "",
            f"Initiative: {name}, not split into parts yet\nStatus: {status}\nDemo: {demo}\nBuilds: {demand}")
        if entry:
            entries.append(entry)
    return entries, slices


def collection_entries(collection: Path, projects: dict[str, dict], ledger_repo: str) -> list[dict[str, str]]:
    entries = []
    in_ledgers = set()
    for ledger in sorted((collection / "initiatives").glob("*.md")):
        text = ledger.read_text(encoding="utf-8")
        found, slices = ledger_entries(ledger.stem, text, ledger_repo)
        entries += found
        in_ledgers |= slices
    for name, project in projects.items():
        repo = project["remote"].removeprefix("https://github.com/").removesuffix(".git")
        folder = collection / project["path"] / "factory"
        done = folder / "DONE.md"
        closed = set(in_ledgers)
        if done.exists():
            closed.update(re.findall(r"^#+ (S\d+)\b", done.read_text(encoding="utf-8"), re.MULTILINE))
        plan = folder / "PLAN.md"
        if plan.exists():
            for entry in plan_entries(plan.read_text(encoding="utf-8"), repo):
                slice_id = SLICE.search(entry["title"])
                # A ledger part and its slice are one piece of work: the ledger's entry stands for both.
                if slice_id.group() in closed or "Initiative part:" in entry["title"]:
                    continue
                # The slice number stays when the plan's lines move, so a reload keeps the item.
                entries.append({**entry, "id": f"{name}:plan:{slice_id.group()}", "title": f"{name}: {entry['title']}"})
        else:
            print(f"no plan at {plan}: only the issues of {name} are exported", file=sys.stderr)
        for entry in issue_entries(list_issues(repo)):
            entries.append({**entry, "id": f"{name}:{entry['id']}", "title": f"{name}: {entry['title']}"})
    return entries


def source_root(plan: Path) -> Path:
    folder = plan.resolve().parent
    git_root = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if git_root.returncode == 0:
        return Path(git_root.stdout.strip()).resolve()
    return folder.parent if folder.name == "factory" else folder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", type=Path, help="checkout with projects.toml and initiatives/: exports every project")
    parser.add_argument("--repo", help="one project, with --plan")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if args.collection:
        if args.repo or args.plan:
            parser.error("--collection replaces --repo and --plan")
        collection = args.collection.resolve()
        projects = {
            name: project
            for name, project in tomllib.loads((collection / "projects.toml").read_text(encoding="utf-8")).items()
            if project["status"] != "archived"
        }
        roots = [collection, *((collection / project["path"]).resolve() for project in projects.values())]
    elif args.repo and args.plan:
        if args.plan.resolve() == output:
            parser.error("--output must differ from --plan")
        roots = [source_root(args.plan)]
    else:
        parser.error("give --collection, or --repo with --plan")
    if any(output.is_relative_to(root) for root in roots):
        parser.error("--output must be outside the source repository")

    if args.collection:
        entries = collection_entries(collection, projects, LEDGER_REPO)
    else:
        entries = plan_entries(args.plan.read_text(encoding="utf-8"), args.repo) + issue_entries(list_issues(args.repo))
    export = {"format": "triage-target-work-v1", "entries": entries}
    args.output.write_text(json.dumps(export, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
