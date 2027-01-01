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
# The project README is reviewed source except for this one generated block.
BEGIN, END = "<!-- latest-findings:start -->", "<!-- latest-findings:end -->"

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
    usage_totals(state)
    return state


def usage_totals(state):
    totals = {}
    for ledger in (state["usage"], state.get("secondary_usage", {})):
        for day, pools in ledger.items():
            date = datetime.strptime(day, "%Y-%m-%d").date().isoformat()
            total = totals.setdefault(date, Counter())
            for pool, usage in pools.items():
                if (pool not in ladder.BUILD or type(usage["used"]) is not int
                        or usage["used"] < 0 or usage["pending"] != 0):
                    raise ValueError("Invalid or unsettled reservations. Review the private ledger.")
                total[pool] += usage["used"]
    return totals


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
        score = ladder.score(game)
        # A failed response can be followed by synthetic no-change turns with no timestamp.
        final = next(c for c in reversed(game["calls"]) if c.get("usage"))
        score["finished"] = timestamp(final["at"]).date().isoformat()
        return score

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


def matched(scores, pool="small"):
    cohort = [m for m in RELEASES if ladder.MODELS[m]["pool"] == pool]
    common = [i for i in range(2*ladder.PAIRS) if all(i in scores.get(m, {}) and (i ^ 1) in scores[m] for m in cohort)]
    if not common:
        if pool == "small":
            raise ValueError("No complete shared pair for the six-model comparison.")
        return [], [], 0, 0
    rows = []
    for label in cohort:
        games = [scores[label][i] for i in common]
        fixed_faults = sum(g["result"]["answer"][k] == g["result"]["truth"][k] != 0
                           for g in games for k in ladder.TARGETS)
        rows.append(dict(model=label, hits=sum(g["bookings"] for g in games),
                         fixed_faults=fixed_faults, tokens=round(mean(g["input"]+g["output"] for g in games)),
                         expected=mean(g["expected"] for g in games),
                         refit=sum(g["result"]["refit"] for g in games)))
    # The no-change fixture always measures the first available standard (S1 through S4).
    fixed = [ladder.play(ladder.SUITE_PAIRS[i//2][0], ladder.SUITE_PAIRS[i//2][1+i%2], ladder.fallback)
             for i in common]
    return (common, sorted(rows, key=lambda r: -r["hits"]), sum(g["unchanged"] for g in fixed),
            sum(g["refit"] for g in fixed))


def leaderboard(scores, day, comparison):
    common, cohort, unchanged, fixed = comparison
    if not common:
        return ["No complete sign-reversed layout is shared by all models in this pool yet. "
                "Individual scores below are not a ranking."], "", False
    # Credit both signs on the day the last missing game makes the layout comparable.
    new = [i for i in common if max(scores[r["model"]][j]["finished"]
                                   for r in cohort for j in (i, i ^ 1)) == day]
    size = len(common) * 8
    best = cohort[0]
    ties = sum(r["hits"] == best["hits"] for r in cohort)
    leader = f"{best['model']} led with" if ties == 1 else f"{ties} models tied at"
    headline = f"On {len(common)} shared games, {leader} {best['hits']}/{size} (no change: {unchanged})."
    added = {r["model"]: sum(scores[r["model"]][i]["bookings"] for i in new) for r in cohort}
    if ties == 1:
        lost = unchanged + best["fixed_faults"] - best["hits"]
        headline += f" It fixed {best['fixed_faults']} faults and changed {lost} healthy bookings."
    if new:
        baseline = sum(scores[best["model"]][i]["unchanged"] for i in new)
        if ties == 1:
            headline += (f" On {len(new)} newly matched games it saved {added[best['model']]}/{len(new)*8} "
                         f"versus {baseline} without changes.")
        else:
            headline += f" Newly matched: {len(new)} games (no change: {baseline}/{len(new)*8})."
    else:
        headline += " No new shared pairs today."
    lines = [f"Shared layouts: {len(common)//2}. No change: {unchanged}/{size}. "
             f"Fixed checks plus solver: {fixed}/{size}.", ""]
    if ties == 1:
        lines += [f"The solver protected {best['refit']}/{size} using measurements from **{best['model']}**. "
                  f"The model itself protected {best['hits']}/{size}.", ""]
    lines += ["| Rank | Model | Hits | Newly matched hits | Expected /8 | Refit hits | Tokens/game |",
              "|---:|---|---:|---:|---:|---:|---:|"]
    for index, row in enumerate(cohort):
        if not index or row["hits"] != cohort[index-1]["hits"]:
            rank = index + 1
        delta = f"{added[row['model']]}/{len(new)*8}" if new else "-"
        lines.append(f"| {rank} | {row['model']} | {row['hits']}/{size} | {delta} | "
                     f"{row['expected']:.2f} | {row['refit']}/{size} | {row['tokens']:,} |")
    return lines, headline, bool(new)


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
    small = matched(scores)
    common, cohort, unchanged, fixed = small
    last = state["runs"][-1]
    day = timestamp(last["finished"]).date().isoformat()
    total = sum(r["games"] for r in rows)
    played = sum(bool(r["games"]) for r in rows)
    partial = sum(r["partial"] for r in rows)
    today = Counter(m for m, games in scores.items() for g in games.values() if g["finished"] == day)
    small_board, small_summary, new_small = leaderboard(scores, day, small)
    large_board, large_summary, new_large = leaderboard(scores, day, matched(scores, "large"))
    large_today = sum(n for m, n in today.items() if ladder.MODELS[m]["pool"] == "large")
    size = len(common)*8
    added = sum(today.values())
    small_today = added - large_today
    focus_large = large_summary and not new_small and (new_large or small_today == 0)
    update = dict(date=day,
                  experiment=f"{total} games completed across {played} scored snapshots; {partial} partial games saved. "
                             f"On {day} UTC: {added} new {'game' if added == 1 else 'games'} "
                             f"({large_today} large pool, {small_today} small pool).",
                  learning=("Large pool: " + large_summary if focus_large else "Small pool: " + small_summary),
                  next="Can a model beat fixed checks on new paired cases when the same solver interprets both sets of readings?")
    if any(not line or len(line) > 260 or any(ord(c) < 32 or ord(c) == 127 for c in line) for line in update.values()):
        raise ValueError("Generated findings exceed the Factory report format.")
    overview = [f"# Fourteen Nights | {day} UTC", "", "## Daily findings", "", update["experiment"], "",
                "**Small pool.** "+small_summary, ""]
    if large_summary:
        overview += ["**Large pool.** "+large_summary, ""]
    overview += ["**Next question.** "+update["next"], "",
                "## Matched leaderboards", "",
                "Ranks use exact hits on complete sign-reversed pairs shared by every model in that pool. "
                "Newly matched hits count both games when the last model completes the pair, not just today's calls. "
                "Refit gives a solver the same readings and the exact rules that models did not receive. "
                "Small samples are descriptive, not evidence of general superiority.", "",
                "### Small pool", "",
                "![Actual hits on identical games versus no change](matched.svg)", "",
                *small_board, "", "### Large pool", "", *large_board]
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
    overview += ["", "Combined across all recorded assignments.", "",
                 "| UTC date | Large pool tokens | Small pool tokens |", "|---|---:|---:|"]
    for d, pools in sorted(usage_totals(state).items()):
        overview.append(f"| {d} | {pools['large']:,} | {pools['small']:,} |")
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


def front_page(readme, outputs):
    """Replace only the project README's generated block with the daily findings."""
    if readme.count(BEGIN) != 1 or readme.count(END) != 1 or readme.index(BEGIN) > readme.index(END):
        raise ValueError("The project README needs exactly one generated latest-findings block.")
    findings = outputs["README.md"].partition("\n## Daily findings\n\n")[2].partition("\n\n## Matched leaderboards")[0]
    if not findings:
        raise ValueError("The generated report has no daily findings.")
    day = json.loads(outputs["factory-update.json"])["date"]
    block = [BEGIN, "", f"## Latest findings | {day} UTC", "", findings, "",
             "![Models compared on identical pairs against a fixed-check solver and leaving bookings alone]"
             "(results/matched.svg)", "",
             "Refreshed with each daily publication. "
             "[Matched leaderboards, every snapshot and token use](results/README.md)", "", END]
    before, _, rest = readme.partition(BEGIN)
    return before + "\n".join(block) + rest.partition(END)[2]


def write(outputs):
    front = OUT.parent / "README.md"
    if OUT.is_symlink() or front.is_symlink() or any((OUT / name).is_symlink() for name in FILES):
        raise ValueError("Refusing to publish through a symbolic link.")
    readme = front_page(front.read_text(encoding="utf-8"), outputs)
    OUT.mkdir(exist_ok=True)
    for name in FILES:
        (OUT / name).write_text(outputs[name], encoding="utf-8", newline="\n")
    front.write_text(readme, encoding="utf-8", newline="\n")


def published(outputs):
    """Whether the checkout holds exactly these outputs, including the README's generated block."""
    if any((OUT / name).read_text(encoding="utf-8") != text for name, text in outputs.items()):
        return False
    readme = (OUT.parent / "README.md").read_text(encoding="utf-8")
    return front_page(readme, outputs) == readme


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    write(generate(load(cli.parse_args().checkpoint)))
    print("Validated and generated aggregate results and the README findings. Nothing pushed.")
