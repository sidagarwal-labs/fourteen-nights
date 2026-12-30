"""Replay a private ladder. Only derived counts and known model IDs may reach results/."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from html import escape
import io
import json
from pathlib import Path
from statistics import mean

import ladder

OUT = Path(__file__).resolve().parent / "results"
FILES = ("README.md", "scores.csv", "release-scores.svg", "matched.svg", "factory-update.json")

# API launch dates from https://developers.openai.com/api/docs/changelog/
RELEASES = {
    "gpt-4o-mini": "2024-07-18", "gpt-4o-2024-08-06": "2024-08-06", "gpt-4o": "2024-11-20",
    "gpt-4.1": "2025-04-14", "gpt-4.1-mini": "2025-04-14", "gpt-5.1": "2025-11-13",
    "gpt-5.2": "2025-12-11", "gpt-5.4": "2026-03-05", "gpt-5.4-mini": "2026-03-17",
    "gpt-5.4-nano": "2026-03-17", "gpt-5.5": "2026-04-24", "gpt-5.6-sol": "2026-07-09",
    "gpt-5.6-terra": "2026-07-09", "gpt-5.6-luna": "2026-07-09", "gpt-6-astra": "2026-09-03",
    "gpt-6-sol": "2026-09-22", "gpt-6-luna": "2026-09-22", "gpt-6.1-sol": "2026-09-29",
}


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def load(path):
    if not path.is_file():
        raise SystemExit("Missing private checkpoint. No new ladder will be started.")
    state = json.loads(path.read_bytes())
    if state.get("format") != ladder.SUITE or state.get("discovery") != ladder.file_hash(ladder.discovery.__file__):
        raise ValueError("Wrong suite or simulator fingerprint.")
    last = state["runs"][-1]
    if last.get("stopped") not in ("done", "cap") or not last.get("finished"):
        raise ValueError("Unfinished or failed run. Review the private ledger before continuing.")
    if not timestamp(last["started"]) <= timestamp(last["finished"]) <= datetime.now(timezone.utc):
        raise ValueError("Invalid run time.")
    for day, pools in state["usage"].items():
        datetime.strptime(day, "%Y-%m-%d")
        for pool, usage in pools.items():
            if pool not in ladder.BUILD or type(usage["used"]) is not int or usage["used"] < 0 or usage["pending"] != 0:
                raise ValueError("Invalid or unsettled reservations. Review the private ledger.")
    return state


def check_game(label, index, game):
    seed, a, b = ladder.SUITE_PAIRS[index // 2]
    if (game["pair"], game["world"], game["seed"], game["index"]) != (index // 2, index % 2, seed, (a, b)[index % 2]):
        raise ValueError("Out-of-order or substituted game.")
    for call in game["calls"]:
        if call.get("fallback") and not call.get("usage"):
            if not game["failure"]:
                raise ValueError("Unmarked fallback.")
            continue
        if call["model"] != ladder.MODELS[label]["snapshot"]:
            raise ValueError("Model response does not match the registered snapshot.")
        if any(type(call["usage"][k]) is not int or call["usage"][k] < 0 for k in ("input", "output")):
            raise ValueError("Invalid token count.")
    if game["result"] is not None:
        return ladder.score(game)

    # Complete the simulator locally to validate the prefix; never grade these synthetic turns.
    calls = iter(game["calls"])

    def prefix(view):
        call = next(calls, None)
        if call is None:
            return ladder.fallback(view)
        if call["view"] != ladder.view_hash(view):
            raise ValueError("Invalid partial transcript.")
        return call["answer"]

    ladder.play(seed, game["index"], prefix)
    if next(calls, None) is not None:
        raise ValueError("Extra saved turn.")
    return None


def replay(state):
    rows, by_model = [], {}
    for label, games in state["games"].items():
        if label not in RELEASES and any(g["calls"] or g["result"] for g in games):
            raise ValueError("Unregistered model with recorded results.")
    for label, released in RELEASES.items():
        if label not in state["models"]:
            continue
        config = ladder.MODELS[label]
        if any(state["models"][label][k] != config[k] for k in ladder.FROZEN):
            raise ValueError(f"Unexpected {label} configuration.")
        games = state["games"].get(label, [])
        scores, partial = {}, []
        for i, game in enumerate(games):
            result = check_game(label, i, game)
            if result:
                scores[i] = result
            elif game["calls"]:
                partial.append(len(game["calls"]))
        by_model[label] = scores
        n = len(scores)
        hits = sum(r["bookings"] for r in scores.values())
        rows.append(dict(release=released, snapshot=config["snapshot"], games=n,
                         pairs=sum(2*p in scores and 2*p+1 in scores for p in range(ladder.PAIRS)),
                         partial=len(partial), saved_turns=sum(partial),
                         failures=sum(bool(r["failure"]) for r in scores.values()),
                         hits=hits if n else None, actual=round(hits/n, 6) if n else None,
                         expected=round(mean(r["expected"] for r in scores.values()), 6) if n else None,
                         unchanged=round(mean(r["unchanged"] for r in scores.values()), 6) if n else None,
                         tokens_per_game=round(mean(r["input"]+r["output"] for r in scores.values())) if n else None))
    return rows, by_model


def matched(scores):
    cohort = [m for m in RELEASES if ladder.MODELS[m]["pool"] == "small"]
    common = [i for i in range(2*ladder.PAIRS) if all(i in scores.get(m, {}) and (i ^ 1) in scores[m] for m in cohort)]
    if not common:
        raise ValueError("No complete shared pair for the six-model comparison.")
    rows = []
    for label in cohort:
        games = [scores[label][i] for i in common]
        rows.append(dict(model=label, hits=sum(g["bookings"] for g in games),
                         expected=mean(g["expected"] for g in games),
                         refit=sum(g["result"]["refit"] for g in games)))
    # The no-change fixture always measures the first available standard (S1 through S4).
    fixed = [ladder.play(ladder.SUITE_PAIRS[i//2][0], ladder.SUITE_PAIRS[i//2][1+i%2], ladder.fallback)
             for i in common]
    return (common, sorted(rows, key=lambda r: -r["hits"]), sum(g["unchanged"] for g in fixed),
            sum(g["refit"] for g in fixed))


def chart(title, subtitle, entries, maximum, reference, legend):
    height = 177 + len(entries)*43
    x = lambda value: 346 + value * 568 / maximum
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="{height}" viewBox="0 0 1060 {height}" role="img">',
           f'<title>{escape(title)}</title><desc>{escape(subtitle+" "+legend)}</desc>',
           f'<rect width="1060" height="{height}" rx="14" fill="#0b192b"/>',
           '<g fill="#eaf4fb" font-family="Arial, sans-serif" font-size="17">',
           f'<text x="28" y="40" font-size="25" font-weight="bold">{escape(title)}</text>',
           f'<text x="28" y="72" fill="#bfd1df">{escape(subtitle)}</text>']
    for i, (name, note, value, limited) in enumerate(entries):
        y = 115 + i*43
        sx = x(value)
        color = "#ffd092" if limited else "#68d9c2"
        svg += [f'<text x="28" y="{y}">{escape(name)}</text>',
                f'<text x="252" y="{y}" fill="#bfd1df" font-size="15">{escape(note)}</text>',
                f'<path stroke="#253c51" stroke-width="12" d="M346 {y-6}H914"/>',
                f'<path stroke="{color}" stroke-width="12" d="M346 {y-6}H{sx:.2f}"/>',
                f'<text x="940" y="{y}" font-weight="bold" fill="{color}">{value:.2f}</text>' if maximum == 8
                else f'<text x="940" y="{y}" font-weight="bold">{value}</text>']
    svg += [f'<path stroke="#eaf4fb" stroke-dasharray="4 4" stroke-width="2" d="M{x(reference):.2f} 91V{height-70}"/>',
            f'<text x="28" y="{height-27}" fill="#bfd1df" font-size="16">{escape(legend)}</text></g></svg>']
    return "\n".join(svg)+"\n"


def generate(state):
    rows, scores = replay(state)
    common, cohort, unchanged, fixed = matched(scores)
    last = state["runs"][-1]
    day = timestamp(last["finished"]).date().isoformat()
    total = sum(r["games"] for r in rows)
    played = sum(bool(r["games"]) for r in rows)
    partial = sum(r["partial"] for r in rows)
    size = len(common)*8
    leaders = ", ".join(r["model"] for r in cohort if r["hits"] == cohort[0]["hits"])
    update = dict(date=day,
                  experiment=f"{total} games completed across {played} scored snapshots; {partial} partial games saved. Four measurements must protect eight unseen bookings.",
                  learning=f"On {len(common)} shared games, the highest of six small-model scores was {cohort[0]['hits']}/{size} ({leaders}). No change: {unchanged}. Four fixed checks plus a rule-aware solver: {fixed}.",
                  next="Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?")
    overview = [f"# Fourteen Nights | {day} UTC", "", update["experiment"], "", update["learning"], "",
                "**Next question.** "+update["next"], "", "## Matched comparison", "",
                "Only complete sign-reversed pairs shared by all six small models. "
                "Refit uses the same four readings but gives the solver the exact rules that models did not receive.", "",
                "![Actual hits on identical games versus no change](matched.svg)", "",
                "| Model | Hits | Expected /8 | Refit hits |", "|---|---:|---:|---:|"]
    overview += [f"| {r['model']} | {r['hits']}/{size} | {r['expected']:.2f} | {r['refit']}/{size} |" for r in cohort]
    overview += ["", "## All snapshots", "", "![Bookings protected by release date](release-scores.svg)", "",
                 "Each row uses that model's completed games. Compare game counts before scores. "
                 "Pending games do not score zero. Tokens/game includes reasoning and excludes incomplete games.",
                 "", "| API snapshot | Games | Pairs | Pending | Failed | Actual /8 | Expected /8 | Unchanged /8 | Tokens/game |",
                 "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        cells = [r[k] for k in ("snapshot", "games", "pairs", "partial", "failures")]
        cells += [f"{r[k]:.2f}" if r["games"] else "-" for k in ("actual","expected","unchanged")]
        cells.append(f"{r['tokens_per_game']:,}" if r["games"] else "-")
        overview.append("| " + " | ".join(map(str,cells)) + " |")
    overview += ["", "## Completed sessions", "", "Local reservations include ambiguous calls; this is not an invoice.", "",
                 "| UTC start | Duration | Responding models | Attempts | Stop |", "|---|---:|---:|---:|---|"]
    for r in state["runs"]:
        started, ended = timestamp(r["started"]), timestamp(r["finished"])
        why = r["stopped"] if r["stopped"] in ("cap","done","interrupted") else "review"
        attempts = int(r["requests"])
        count = str(len(r["responses"])) if "responses" in r else "not recorded"
        overview.append(f"| {started:%Y-%m-%d %H:%M} | {ended-started} | {count} | {attempts} | {why} |")
    overview += ["", "| UTC date | Large pool tokens | Small pool tokens |", "|---|---:|---:|"]
    for d,pools in sorted(state["usage"].items()):
        numbers = [f"{pools[p]['used']:,}" if p in pools else "-" for p in ("large","small")]
        overview.append(f"| {datetime.strptime(d,'%Y-%m-%d'):%Y-%m-%d} | {numbers[0]} | {numbers[1]} |")
    overview += ["", "[CSV](scores.csv) · [Protocol and limits](../README.md) · [OpenAI API release dates](https://developers.openai.com/api/docs/changelog/)", ""]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    release = chart("Bookings protected / 8  |  API release order", f"{day} UTC   /   {total} completed games   /   Higher is better",
                    [(r["release"]+"   "+ladder.BY_SNAPSHOT[r["snapshot"]].removesuffix("-"+r["release"]), f"{r['games']} game"+("s" if r["games"]!=1 else ""),
                      r["actual"],r["games"]<5) for r in rows if r["games"]], 8, 5,
                    "Dashed: no change in expectation (5/8). Gold: fewer than five games. Individual samples are not matched.")
    paired = chart("Same games  |  Correct bookings", f"{len(common)//2} shared layouts   /   Both signs   /   {size} target bookings",
                   [(r["model"],f"{len(common)} games",r["hits"],False) for r in cohort]+[("Fixed + solver","Known rules",fixed,True)],
                   size, unchanged, f"Dashed: no change ({unchanged}/{size}). The fixed solver always checks S1 to S4. Scores use identical cases.")
    return dict(zip(FILES, ("\n".join(overview),buf.getvalue(),release,paired,json.dumps(update,indent=2)+"\n"), strict=True))


def write(outputs):
    OUT.mkdir(exist_ok=True)
    for name in FILES:
        path = OUT / name
        if path.is_symlink() or OUT.is_symlink():
            raise ValueError("Refusing to publish through a symbolic link.")
        path.write_text(outputs[name], encoding="utf-8", newline="\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    write(generate(load(cli.parse_args().checkpoint)))
    print("Validated and generated aggregate results. Nothing pushed.")
