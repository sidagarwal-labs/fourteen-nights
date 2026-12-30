"""Desktop scorecard for the free-token ladder: replayed games, exact baselines, pair-clustered skill."""
import argparse
from datetime import datetime, timezone
from html import escape
import json
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

import discovery
from discovery_study import solve
from ladder import MODELS, SUITE, SUITE_PAIRS, file_hash, score

BASELINES = (("unchanged", "Leave everything unchanged"), ("linear", "Additive fit on diverse checks"),
             ("fixed", "Best fixed four checks"), ("greedy", "Greedy adaptive checks"),
             ("adaptive", "Optimal adaptive checks"), ("all_checks", "All eight standards (double budget)"))


def clustered(values, scale):
    """Mean and pair-clustered standard error after dividing by the layout headroom."""
    return mean(values) / scale, stdev(values) / sqrt(len(values)) / scale if len(values) > 1 else None


def analyze(state):
    if state.get("format") != SUITE or state.get("discovery") != file_hash(discovery.__file__):
        raise ValueError("Not a ladder file for this version of discovery.py")
    layouts = {}

    def base(pair):
        if pair not in layouts:
            layouts[pair] = solve(SUITE_PAIRS[pair][0])
        return layouts[pair]

    models, examples = [], {}
    for label, games in state["games"].items():
        scored = {(g["pair"], g["world"]): score(g) for g in games if g["result"] is not None}
        if not scored:
            continue
        runs = list(scored.values())
        pairs = sorted(p for p, w in scored if w == 0 and (p, 1) in scored)
        expected = {p: mean(scored[p, w]["expected"] for w in (0, 1)) for p in pairs}
        best = {p: mean(scored[p, w]["best"] for w in (0, 1)) for p in pairs}
        config = state["models"][label]
        price = MODELS[label]["price"] if label in MODELS else (0, 0)
        row = dict(model=label, snapshot=config["snapshot"], effort=config["effort"] or "none",
                   pool=config["pool"], pairs=len(pairs), games=len(runs),
                   failures=sum(bool(s["failure"]) for s in runs),
                   bookings=mean(s["bookings"] for s in runs), expected=mean(s["expected"] for s in runs),
                   interpretation=mean(s["best"] - s["expected"] for s in runs),
                   transfer=mean(s["expected_transfer"] for s in runs), predicted=mean(s["predicted"] for s in runs),
                   ruled_out=mean(s["ruled_out"] for s in runs), tokens=mean(s["input"] + s["output"] for s in runs),
                   reasoning=mean(s["reasoning"] for s in runs),
                   usd=mean(s["input"] * price[0] + s["output"] * price[1] for s in runs) / 1_000_000,
                   skill=None, skill_se=None, evidence=None, by_pair=expected)
        if pairs:
            headroom = mean(base(p)["adaptive"] - base(p)["unchanged"] for p in pairs)
            row["skill"], row["skill_se"] = clustered([expected[p] - base(p)["unchanged"] for p in pairs], headroom)
            row["evidence"] = mean(best[p] - base(p)["unchanged"] for p in pairs) / headroom
        models.append(row)
        examples[label] = max((g for g in games if g["result"] is not None), key=lambda g: (g["pair"], g["world"]))
    models.sort(key=lambda r: (r["skill"] is None, -(r["skill"] or 0)))
    ranked = [r for r in models if r["pairs"] > 1]
    comparisons = []
    if ranked:
        leader = ranked[0]
        for row in models:
            common = sorted(set(row["by_pair"]) & set(leader["by_pair"]))
            if row is leader or not common:
                continue
            headroom = mean(base(p)["adaptive"] - base(p)["unchanged"] for p in common)
            delta, se = clustered([row["by_pair"][p] - leader["by_pair"][p] for p in common], headroom)
            comparisons.append(dict(model=row["model"], leader=leader["model"], pairs=len(common), delta=delta, se=se))
    used = sorted(layouts)
    baselines = []
    if used:
        headroom = sum(base(p)["adaptive"] - base(p)["unchanged"] for p in used)
        for key, name in BASELINES:
            baselines.append(dict(key=key, name=name, bookings=mean(base(p)[key] for p in used),
                                  skill=sum(base(p)[key] - base(p)["unchanged"] for p in used) / headroom))
    for row in models:
        row["by_pair"] = {str(p): v for p, v in row["by_pair"].items()}
    return dict(generated=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), layouts=len(used),
                models=models, comparisons=comparisons, baselines=baselines, runs=state["runs"]), examples


def fmt(value, digits=2, se=None):
    if value is None:
        return "-"
    text = f"{value:.{digits}f}"
    return f"{text} ± {se:.{digits}f}" if se is not None else text


def table(headers, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render(summary, examples):
    out = ["""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
<title>Fourteen Nights | Model ladder</title>
<style>
body{background:#081926;color:#eaf4f8;font:16px/1.55 system-ui;margin:auto;padding:4vw;max-width:1000px}
small,h3,th{color:#88dcca}h1{font-size:clamp(2rem,6vw,4rem);line-height:1.1;margin:12px 0}
section{border-top:1px solid #356174;margin-top:2em}p{max-width:80ch}
table{width:100%;border-collapse:collapse;text-align:left;font-variant-numeric:tabular-nums}
td,th{padding:.55em;border-bottom:1px solid #274358;white-space:nowrap}
.scroll{overflow:auto}summary{cursor:pointer}details{margin:1em 0}li,blockquote{overflow-wrap:anywhere}
blockquote{border-left:3px solid #88dcca;padding-left:1em;margin:1em 0}strong{color:#f5cd86}
</style><main><small>FOURTEEN NIGHTS / DEVELOPMENT LADDER</small><h1>Blind calibration ladder</h1>""",
           "<p>Every model plays the same public suite of layouts. Each layout is played twice, with every "
           "timing bias reversed, so a model cannot score by guessing a sign. Four checks must protect eight "
           "transit bookings.</p>",
           f"<p><strong>Development results.</strong> Free-token prompts are shared with OpenAI and the suite "
           f"is public, so these are not final benchmark scores. Generated {escape(summary['generated'])}.</p>"]
    rows = [[r["model"], r["effort"], r["pairs"], fmt(r["skill"], 2, r["skill_se"]), fmt(r["evidence"]),
             fmt(r["expected"]), fmt(r["bookings"]), fmt(r["interpretation"]), f"{r['failures']}/{r['games']}"]
            for r in summary["models"]]
    out.append(table(["Model", "Reasoning", "Pairs", "Skill", "Evidence skill", "Expected bookings",
                      "Realized bookings", "Interpretation loss", "Failures"], rows))
    out.append("<p><strong>Skill</strong> is 0 for leaving everything unchanged and 1 for optimal adaptive "
               "checks with an optimal final answer, on the same layouts (± one pair-clustered standard "
               "error). It uses expected bookings: the model's answer averaged over every simulated fault "
               "consistent with its own evidence, which is unbiased and far less noisy than one realized "
               "outcome. <strong>Evidence skill</strong> rescores the same checks with the best possible answer, "
               "so the gap between the two columns is lost interpretation, not unlucky tests. A model failure "
               "(truncation, refusal or invalid answer) is scored as leaving the remaining answers unchanged.</p>")
    if summary["comparisons"]:
        out.append("<h2>Paired against the leader</h2>")
        out.append(table(["Model", "Compared with", "Common pairs", "Skill difference"],
                         [[c["model"], c["leader"], c["pairs"], fmt(c["delta"], 2, c["se"])]
                          for c in summary["comparisons"]]))
    if summary["baselines"]:
        out.append(f"<h2>Exact baselines</h2><p>Computed by exhaustive search over all {len(discovery.WORLDS)} "
                   f"simulated faults, on the same {summary['layouts']} layouts.</p>")
        out.append(table(["Strategy", "Expected bookings", "Skill"],
                         [[b["name"], fmt(b["bookings"]), fmt(b["skill"])] for b in summary["baselines"]]))
    out.append("<h2>Behaviour and cost</h2>")
    out.append(table(["Model", "Snapshot", "Pool", "Unseen standards /4", "Predicted checks /4",
                      "Ruled-out forecasts", "Tokens/game", "Reasoning/game", "List price/game"],
                     [[r["model"], r["snapshot"], r["pool"], fmt(r["transfer"]), fmt(r["predicted"]),
                       fmt(r["ruled_out"]), f"{r['tokens']:,.0f}", f"{r['reasoning']:,.0f}", f"${r['usd']:.3f}"]
                      for r in summary["models"]]))
    out.append("<p>A ruled-out forecast predicts a target bias that contradicts every fault consistent with the "
               "model's own checks: a logical error, not bad luck. List price shows what a game would cost "
               "without free tokens.</p>")
    for label, game in examples.items():
        result = score(game)["result"]
        truth = result["truth"]
        indices = discovery.layout(game["seed"])
        out.append(f"<section><h2>{escape(label)}: latest game</h2>"
                   f"<p>Pair {game['pair'] + 1}, world {'AB'[game['world']]}: {result['bookings']}/8 bookings, "
                   f"{result['compatible']} faults still consistent after four checks.</p>")
        out.append(table(["Check", "Route", "Predicted", "Observed", "Purpose"],
                         [[r["standard"], "".join(discovery.ROUTES[indices[r["standard"]]]), r["predicted"],
                           r["observed"], r["purpose"]] for r in result["log"]]))
        answer = result["answer"]
        out.append(f"<blockquote>{escape(answer['diagnosis'])}</blockquote>"
                   f"<p>Reported limitation: {escape(answer['limitation'])}</p>")
        out.append(table(["Target", "Forecast", "Actual"],
                         [[k, answer[k], truth[k]] for k in discovery.TARGETS]))
        out.append("</section>")
    out.append("<p>Synthetic calibration exercise. No telescope bookings were changed.</p></main></html>")
    return "\n".join(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    path = parser.parse_args().run
    summary, examples = analyze(json.loads(path.read_text(encoding="utf-8")))
    path.with_suffix(".html").write_text(render(summary, examples), encoding="utf-8")
    path.with_name(path.stem + "-summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False),
                                                           encoding="utf-8")
    for row in summary["models"]:
        skill = fmt(row["skill"], 2, row["skill_se"]).replace("±", "+/-")
        print(f"{row['model']:14} pairs={row['pairs']:3} skill={skill} "
              f"expected={row['expected']:.2f} failures={row['failures']}/{row['games']}")
    print("Wrote", path.with_suffix(".html"))
