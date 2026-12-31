"""Run at most one Build-budget window on Windows. Never a scheduler or remote command listener."""
import argparse
from datetime import date, timedelta
from http.client import HTTPException
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen

import ladder
import results

ROOT = Path(__file__).resolve().parent
REPOSITORY = "sidagarwal-labs/fourteen-nights"
ORIGIN = f"https://github.com/{REPOSITORY}.git"
SNAPSHOT = "https://raw.githubusercontent.com/sidagarwal-labs/portfolio/factory-status/status.json"
REPORT = f"https://raw.githubusercontent.com/{REPOSITORY}/main/results/factory-update.json"
OUTPUTS = tuple(f"results/{name}" for name in results.FILES)
TRAILER = "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"


def git(*args):
    return subprocess.run(["git", "--no-pager", *args], cwd=ROOT, check=True, timeout=90, text=True,
                          stdout=subprocess.PIPE, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout.strip()


def clean_head():
    if git("branch", "--show-current") != "main" or git("remote", "get-url", "--push", "--all", "origin") != ORIGIN:
        raise SystemExit("Expected the owner's benchmark main branch and exact origin.")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise SystemExit("Review the working tree before publishing.")
    head = git("rev-parse", "HEAD")
    if git("ls-remote", "--exit-code", "--heads", "origin", "main") != f"{head}\trefs/heads/main":
        raise SystemExit("Local and published main differ. Review manually; never auto-pull code.")
    return head


def verify_factory(note):
    # The first minute may be partial. Allow five full minutes for GitHub's cached report to expire.
    retries = 6
    for attempt in range(retries + 1):
        minute = int(time.time() // 60)
        try:
            with urlopen(f"{SNAPSHOT}?minute={minute}", timeout=15) as response:
                snapshot = json.load(response)
            if not isinstance(snapshot, dict) or snapshot.get("calibrationReport") != REPOSITORY:
                raise ValueError("Room 08 is not enrolled in the Factory snapshot.")
            with urlopen(f"{REPORT}?minute={minute}", timeout=15) as response:
                if json.load(response) != note:
                    raise ValueError("Room 08's report does not match this publication.")
        except (OSError, HTTPException, ValueError) as error:
            if attempt == retries:
                raise SystemExit(f"Published, but Factory verification failed: {error} Do not rerun collection.") from error
            time.sleep(max(1, (minute + 1) * 60 + 1 - time.time()))
        else:
            print(f"Verified Room 08 enrollment and public findings for {note['date']} UTC.")
            return


def publish(outputs, expected_head):
    if clean_head() != expected_head:
        raise SystemExit("Benchmark code changed during the run. Review locally.")
    if set(outputs) != set(results.FILES):
        raise SystemExit("Expected exactly the five public aggregates.")
    note = json.loads(outputs["factory-update.json"])
    results.write(outputs)
    if not git("status", "--porcelain", "--", *OUTPUTS):
        print("No new public measurements.")
        return
    git("add", "--", *OUTPUTS)
    if not set(git("diff", "--cached", "--name-only").splitlines()) <= set(OUTPUTS):
        raise SystemExit("Unexpected staged paths. Nothing published.")
    git("commit", "--only", "-m", f"Update Fourteen Nights leaderboard for {note['date']} UTC",
        "-m", note["experiment"], "-m", note["learning"], "-m", TRAILER, "--", *OUTPUTS)
    git("push", "origin", "HEAD:refs/heads/main")
    print("Published verified aggregates at", clean_head())
    verify_factory(note)


def once(path, through, publish_results=False):
    today = date.fromisoformat(ladder.utc_day())
    if not today <= through < today + timedelta(days=31):
        raise SystemExit("Expired or excessive authorization window. Confirm sharing, access and quota again.")
    if (path.parent / "PAUSE").exists():
        raise SystemExit("PAUSE present. No new run admitted.")
    state = results.load(path)
    current = today.isoformat()
    if any(r["started"][:10] == current for r in state["runs"]) or any(
            u["used"] for u in state["usage"].get(current, {}).values()):
        print("Today's UTC window already has activity. No requests or publication.")
        return
    _, scores = results.replay(state)
    if not any(scores.get(m) for m in ladder.SMOKE):
        raise SystemExit("An existing smoke game is required. Verify complimentary coverage manually.")
    active = [m for m in ladder.DEFAULT if not ladder.retired(m, current)]
    target = ladder.PAIRS * 2
    if all(len(scores.get(m, {})) >= target for m in active):
        print("Every available snapshot reached the frozen target. No work left.")
        return
    head = clean_head() if publish_results else None
    if publish_results:
        previous = results.generate(state)
        if any((results.OUT / name).read_text(encoding="utf-8") != text for name, text in previous.items()):
            raise SystemExit("Checkpoint does not reproduce the published results. Reconcile manually before spending.")
    runner = ladder.Ladder(path)
    runner.configure(active)
    runner.run_day = current
    runner.deadline = time.monotonic() + 2 * 60 * 60
    key = ladder.valid_key(ladder.vault_read())
    if not key:
        raise SystemExit("No saved Windows key. Restore it manually; no prompt or fallback is allowed.")
    try:
        labels = ladder.check_models(ladder.DEFAULT, key, runner.checks, strict=True)
        if not labels:
            raise SystemExit("No accessible snapshots. Review project access.")
        ladder.show_budget(runner, labels)
        fatal = runner.run(labels, target, key, "daily")
    finally:
        key = None
    if fatal or runner.state["runs"][-1].get("stopped") not in ("cap", "done"):
        raise SystemExit(fatal or "Run did not finish normally; review the private checkpoint.")
    if not runner.responses or (path.parent / "PAUSE").exists():
        raise SystemExit("Paused or no new responses. No public update.")
    outputs = results.generate(results.load(path))
    print(outputs["factory-update.json"])
    if publish_results:
        publish(outputs, head)
    else:
        results.write(outputs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--confirmed-build-through", required=True, type=date.fromisoformat, metavar="YYYY-MM-DD",
                        help="Inclusive UTC date through which the owner authorizes sharing and reserves both pools")
    parser.add_argument("--publish", action="store_true", help="Publish only the verified files to the owner's repository")
    args = parser.parse_args()
    checkpoint = args.checkpoint.resolve(strict=True)
    if not ladder.WINDOWS or checkpoint.name != "ladder.json" or checkpoint.is_relative_to(ROOT):
        raise SystemExit("Use the existing private ladder.json outside this checkout on Windows.")
    with ladder.exclusive(checkpoint.parent):
        once(checkpoint, args.confirmed_build_through, args.publish)
