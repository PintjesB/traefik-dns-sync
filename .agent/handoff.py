"""Portable issue/PR checkpoints. Only publish reviewed, non-sensitive summaries."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "PintjesB/traefik-dns-sync"
MARK = "<!-- agent-handoff:v1 -->"
SHA = r"[a-f0-9]{40}"
FIELDS = {"goal", "owner", "criteria", "remaining", "dependencies", "next", "failure",
          "lesson", "checks", "review", "minutes", "phase", "environment"}
PHASES = {"active", "blocked", "ci", "merged", "done"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(data):
    require(isinstance(data, dict) and set(data) == FIELDS, "Use exactly the documented fields")
    for key, value in data.items():
        if key == "minutes":
            require(type(value) is int and 0 <= value <= 10080, "Invalid elapsed minutes")
            continue
        require(isinstance(value, str) and len(value) <= 800, "Invalid " + key)
        require(not re.search(r"[@\x00-\x1f]|\x60\x60\x60|<!--|gh[pousr]_|github_pat_|Bearer |-----BEGIN|(?:password|token|secret)\s*[:=]", value, re.I),
                "Remove sensitive data, mentions and markup")
    for key in ("goal", "owner", "criteria", "environment", "phase"):
        require(data[key].strip(), "Missing " + key)
    require(data["phase"] in PHASES, "Invalid phase")
    if data["phase"] == "done":
        require(not any(data[k] for k in ("remaining", "failure", "dependencies", "next")),
                "Unresolved work")
        for key in ("checks", "review"):
            require(re.fullmatch(r"PASS: \S.+", data[key]) and
                    not re.search(r"\b(skip(ped)?|pending|failed|missing)\b", data[key], re.I),
                    "Missing successful " + key)
    else:
        require(data["next"].strip(), "Supply next action")


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def snapshot(base, environment):
    require(not git("status", "--porcelain"), "Commit or isolate changes before sharing evidence")
    head = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    base = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
    return dict(head=head, tree=tree, base=base, environment=environment)


def history(comments, number):
    rows = []
    parent = 0
    for comment in sorted(comments, key=lambda x: x["id"]):
        body = comment.get("body") or ""
        if comment["user"]["login"] != "PintjesB" or not body.startswith(MARK):
            continue
        require(comment["created_at"] == comment["updated_at"], "Edited checkpoint, reconcile manually")
        row = json.loads(body.removeprefix(MARK + "\n```json\n").removesuffix("\n```"))
        require(row["repo"] == REPO and row["number"] == number and row["parent"] == parent,
                "Conflicting checkpoint chain, reconcile before writing")
        validate(row["task"])
        require(all(re.fullmatch(SHA, row["snapshot"][k]) for k in ("head", "tree", "base"))
                and row["snapshot"]["environment"] == row["task"]["environment"], "Invalid snapshot")
        rows.append(row)
        parent = comment["id"]
    return parent, rows


def summary(rows, current):
    tasks = [r["task"] for r in rows]
    failures = [t["failure"] for t in tasks if t["failure"]]
    streak = []
    for task in reversed(tasks):
        if not task["failure"]:
            break
        streak.append(task["failure"].strip().casefold())
    stale = bool(rows and rows[-1]["snapshot"] != current)
    return dict(stale=stale, pause=len(streak) >= 3 or len(set(streak)) < len(streak),
                minutes=sum(t["minutes"] for t in tasks), failures=len(failures),
                checkpoints=len(rows), lessons=list(dict.fromkeys(t["lesson"] for t in tasks if t["lesson"])),
                dead_ends=failures, latest=rows[-1] if rows else None)


def api(path, *args):
    return json.loads(subprocess.check_output(
        ["gh", "api", "--hostname", "github.com", path, *args], text=True, timeout=60))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int)
    parser.add_argument("--base", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--comments", type=Path, help="Offline GitHub comments JSON array")
    parser.add_argument("--record", type=Path, help="Reviewed task JSON, preview by default")
    parser.add_argument("--parent", type=int)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    require(args.number > 0 and args.environment.strip(), "Invalid context")
    require(not args.publish or (args.record and not args.comments), "Publication needs live state and record")
    path = f"repos/{REPO}/issues/{args.number}/comments"

    def read():
        if args.comments:
            return json.loads(args.comments.read_text())
        return [c for page in api(path, "--paginate", "--slurp") for c in page]

    current = snapshot(args.base, args.environment)
    parent, rows = history(read(), args.number)
    state = summary(rows, current)
    if not args.record:
        print(json.dumps(dict(parent=parent, **state), indent=2))
        return
    data = json.loads(args.record.read_text())
    validate(data)
    require(data["environment"] == args.environment, "Environment mismatch")
    row = dict(repo=REPO, number=args.number, parent=parent, snapshot=current, task=data)
    if rows and all(rows[-1][k] == row[k] for k in ("snapshot", "task")):
        print("Already recorded", parent)
        return
    require(args.parent == parent, "Read latest checkpoint first")
    if state["pause"]:
        require(data["phase"] == "active" and not data["failure"] and data["lesson"].strip()
                and data["lesson"] not in state["lessons"], "Resume with new evidence")
    body = MARK + "\n```json\n" + json.dumps(row, indent=2) + "\n```"
    if not args.publish:
        print(body)
        return
    require(api("user")["login"] == "PintjesB", "Unexpected GitHub account")
    posted = api(path, "-f", "body=" + body)
    latest, _ = history(read(), args.number)
    require(latest == posted["id"], "Concurrent write, reconcile")
    print(posted["html_url"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit("Checkpoint unavailable. Reconcile before retrying. " + type(error).__name__
                 + (": " + str(error) if type(error) is ValueError else ""))
