from collections import Counter
import io
import json
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch

from discovery import ROUTES, WORLDS
import ladder
from ladder import MODELS, Ladder, main, replay, score
from ladder_report import analyze, render

USAGE = {"input_tokens": 3000, "output_tokens": 2000, "output_tokens_details": {"reasoning_tokens": 1500},
         "input_tokens_details": {"cached_tokens": 0}}


def reply(body, text=None, status="completed"):
    view = json.loads(body["input"])
    if text is None:
        if view["checks_left"]:
            answer = dict(standard=view["available"][0], predicted=0, purpose="<b>split</b> & check")
        else:
            index = {k: ROUTES.index(tuple(v)) for k, v in view["routes"].items()}
            seen = [w for w in WORLDS if all(w[index[o["standard"]]] == o["bias"] for o in view["observations"])]
            answer = {k: Counter(w[index[k]] for w in seen).most_common(1)[0][0]
                      for k in body["text"]["format"]["schema"]["properties"] if k[0] in "ST"}
            answer.update(diagnosis="<script>x</script>", limitation="Few checks")
        text = json.dumps(answer)
    output = [{"type": "message", "content": [{"type": "output_text", "text": text}]}]
    return {"id": "resp_1", "model": body["model"], "status": status, "output": output, "usage": USAGE}, "req_1"


class LadderTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.path = Path(self.folder.name) / "runs" / "ladder.json"
        clock = patch("ladder.utc_day", lambda: "2026-12-30")
        clock.start()
        self.addCleanup(clock.stop)
        patcher = patch("builtins.print")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.folder.cleanup)

    def run_ladder(self, labels, target, post, caps=None, width=ladder.PARALLEL):
        bodies = []

        def record(body, key):
            self.assertEqual(key, "offline-test")
            bodies.append(body)
            return post(body)

        runner = Ladder(self.path, caps)
        with patch("ladder.post", side_effect=record):
            fatal = runner.run(labels, target, "offline-test", "go", width)
        self.assertIsNone(runner.key)
        return runner, bodies, fatal

    def test_requests_are_pinned_and_cap_pauses_then_resumes(self):
        runner, bodies, _ = self.run_ladder(("gpt-4.1",), 1, reply, dict(large=15_000, small=1))
        self.assertEqual(len(bodies), 2)
        self.assertIsNone(runner.state["games"]["gpt-4.1"][0]["result"])
        self.assertEqual(runner.state["runs"][-1]["stopped"], "cap")
        runner, more, _ = self.run_ladder(("gpt-4.1", "gpt-5.4"), 2, reply)
        self.assertEqual(sum(b["model"] == "gpt-4.1-2025-04-14" for b in more), 8)
        for body in bodies + more:
            self.assertFalse({"store", "service_tier", "tools", "temperature"} & set(body))
            self.assertEqual("reasoning" in body, body["model"] == "gpt-5.4-2026-03-05")
        for game in runner.state["games"]["gpt-4.1"] + runner.state["games"]["gpt-5.4"]:
            replay(game)
            self.assertEqual(score(game)["best"], score(game)["expected"])
        usage = runner.state["usage"][ladder.utc_day()]["large"]
        self.assertEqual(usage, dict(used=20 * 5000, pending=0))

    def test_timeout_keeps_reservation_and_incomplete_answer_is_not_retried(self):
        responses = iter([TimeoutError(), reply, lambda b: reply(b, status="incomplete")])

        def post(body):
            step = next(responses, reply)
            if isinstance(step, Exception):
                raise step
            return step(body)

        with patch("time.sleep") as sleep:
            runner, bodies, fatal = self.run_ladder(("gpt-4o-mini",), 1, post)
        self.assertIsNone(fatal)
        sleep.assert_called_once_with(10)
        self.assertEqual(len(bodies), 3)
        game = runner.state["games"]["gpt-4o-mini"][0]
        self.assertEqual(game["failure"], dict(turn=2, kind="incomplete:None"))
        self.assertEqual([bool(c.get("fallback")) for c in game["calls"]], [False, True, True, True, True])
        reserved = len(json.dumps(bodies[0]).encode()) + ladder.OVERHEAD + 4096
        self.assertEqual(runner.state["usage"][ladder.utc_day()]["small"]["used"], reserved + 2 * 5000)
        self.assertEqual(score(game)["failure"]["kind"], "incomplete:None")

    def test_failed_connection_costs_nothing_and_is_retried(self):
        class Unreachable:
            def __init__(self, host, timeout):
                pass

            def connect(self):
                raise socket.gaierror(11001, "getaddrinfo failed")

            def request(self, *args, **kwargs):
                raise AssertionError("nothing may be sent without a connection")

            def close(self):
                pass

        with patch("ladder.HTTPSConnection", Unreachable), self.assertRaises(ladder.NotSent):
            ladder.post({}, "k")
        failures = iter([ladder.NotSent("gaierror")])

        def post(body):
            failure = next(failures, None)
            if failure:
                raise failure
            return reply(body)

        with patch("time.sleep") as sleep:
            runner, bodies, fatal = self.run_ladder(("gpt-4o-mini",), 1, post)
        self.assertIsNone(fatal)
        sleep.assert_called_once_with(10)
        self.assertEqual(len(bodies), 6)
        self.assertEqual(runner.state["usage"][ladder.utc_day()]["small"], dict(used=5 * 5000, pending=0))

    def test_parallel_games_stay_within_the_window_and_resume_after_the_cap(self):
        labels, target, width = ("gpt-4.1-mini", "gpt-4o-mini"), 8, 3
        guard, flight, violations = threading.Lock(), [0, 0], []

        def post(runner, body):
            with runner.lock:
                floor = min((runner.frontier(m) for m in labels if runner.frontier(m) < target), default=target)
                violations.extend(m for m in labels if len(runner.state["games"].get(m, [])) > floor + width)
            with guard:
                flight[0] += 1
                flight[1] = max(flight)
            time.sleep(0.02 if body["model"].startswith("gpt-4.1") else 0.002)
            with guard:
                flight[0] -= 1
            return reply(body)

        def run(caps=None):
            runner = Ladder(self.path, caps)
            with patch("ladder.post", side_effect=lambda body, key: post(runner, body)):
                return runner, runner.run(labels, target, "k", "go", width)

        runner, fatal = run(dict(large=1, small=150_000))
        self.assertIsNone(fatal)
        self.assertEqual(runner.state["runs"][-1]["stopped"], "cap")
        counts = [runner.completed(m) for m in labels]
        self.assertTrue(0 < min(counts) and max(counts) < target, counts)
        self.assertLessEqual(max(counts) - min(counts), width)
        runner, fatal = run()
        self.assertIsNone(fatal)
        self.assertEqual(runner.state["runs"][-1]["stopped"], "done")
        self.assertEqual([runner.completed(m) for m in labels], [target, target])
        for m in labels:
            self.assertEqual([(g["pair"], g["world"]) for g in runner.state["games"][m]],
                             [(g // 2, g % 2) for g in range(target)])
            for game in runner.state["games"][m]:
                replay(game)
        self.assertEqual(violations, [])
        self.assertGreater(flight[1], 1)

    def test_tight_budget_concentrates_turns_on_one_game(self):
        runner, bodies, fatal = self.run_ladder(("gpt-5.4",), 8, reply, dict(large=40_000, small=1))
        self.assertIsNone(fatal)
        self.assertEqual(runner.state["runs"][-1]["stopped"], "cap")
        self.assertEqual([json.loads(body["input"])["checks_left"] for body in bodies], [4, 3])
        self.assertEqual(len(runner.state["games"]["gpt-5.4"]), 1)
        scores, partial = ladder.summary(Ladder(self.path).state).split("Unfinished games")
        self.assertNotIn("gpt-5.4", scores)
        self.assertIn("gpt-5.4: 2/5 turns saved", partial)

    def test_new_and_returning_models_share_the_tail_when_a_large_turn_wont_fit(self):
        self.run_ladder(("gpt-4o",), 3, reply)
        first_turns = threading.Barrier(2)

        def respond(body):
            if json.loads(body["input"])["checks_left"] == 4:
                first_turns.wait(timeout=5)
            return reply(body)

        # 20K left: both 4o snapshots can play, but Astra's reservation cannot fit.
        runner, bodies, fatal = self.run_ladder(("gpt-6-astra", "gpt-4o-2024-08-06", "gpt-4o"), 4, respond,
                                               dict(large=95_000, small=1), width=1)
        self.assertIsNone(fatal)
        self.assertEqual({b["model"] for b in bodies}, {"gpt-4o-2024-08-06", "gpt-4o-2024-11-20"})
        self.assertIn("gpt-6-astra", runner.state["runs"][-1]["paused"])
        self.assertNotIn("gpt-6-astra", ladder.summary(runner.state))
        self.assertEqual(runner.budget(ladder.utc_day(), "large"), dict(used=90_000, pending=0))

    def test_resume_fills_earlier_hole_without_replaying_completed_games(self):
        label = "gpt-4o-mini"
        runner, _, _ = self.run_ladder((label,), 4, reply)
        games = runner.state["games"][label]
        games[0]["calls"] = games[0]["calls"][:2]
        games[0]["result"] = None
        runner.budget(ladder.utc_day(), "small")["used"] -= 15_000
        runner.save()
        with patch("builtins.print") as output:
            ladder.show_budget(runner, [label], target=2)
        self.assertNotIn("$0.00", output.call_args.args[0])
        resumed, bodies, fatal = self.run_ladder((label,), 2, reply)
        self.assertIsNone(fatal)
        self.assertEqual([json.loads(body["input"])["checks_left"] for body in bodies], [2, 1, 0])
        self.assertEqual(resumed.state["games"][label][1:], games[1:])
        self.assertEqual(resumed.completed(label), 4)
        replay(resumed.state["games"][label][0])

    def test_report_escapes_text_and_rejects_tampering(self):
        runner, _, _ = self.run_ladder(("gpt-4.1-mini", "gpt-4o-mini"), 4, reply)
        state = json.loads(self.path.read_text(encoding="utf-8"))
        summary, examples = analyze(state)
        self.assertEqual([r["pairs"] for r in summary["models"]], [2, 2])
        self.assertAlmostEqual(summary["models"][0]["evidence"], summary["models"][0]["skill"])
        self.assertEqual(len(summary["comparisons"]), 1)
        html = render(summary, examples)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", html)
        self.assertNotIn("<script>", html)
        state["games"]["gpt-4o-mini"][0]["calls"][0]["answer"]["standard"] = "S8"
        with self.assertRaisesRegex(ValueError, "does not match"):
            analyze(state)

    @patch("sys.stdin.isatty", return_value=True)
    def test_cli_gates_and_never_records_key_or_error_message(self, _terminal):
        secret = "offline-test-SECRET"
        for name, value in (("vault_read", None), ("key_window", secret), ("WINDOWS", True)):
            patcher = patch(f"ladder.{name}", value) if name == "WINDOWS" else \
                patch(f"ladder.{name}", return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)
        vault = patch("ladder.vault_write", return_value=True)
        saved_key = vault.start()
        self.addCleanup(vault.stop)
        with patch("builtins.input") as ask, self.assertRaisesRegex(SystemExit, "smoke test first"):
            main(["--go"], Path(self.folder.name))
        ask.assert_not_called()

        statuses, requests = {"GET": 401}, []

        class Response:
            def __init__(self, status):
                self.status = status

            def read(self):
                return json.dumps({"error": {"message": f"Incorrect API key {secret}", "type": "invalid_request_error",
                                             "code": "invalid_api_key"}}).encode()

            def getheader(self, name):
                return {"x-request-id": "req_401"}.get(name)

        class Connection:
            def __init__(self, host, timeout):
                self.host = host

            def connect(self):
                pass

            def request(self, method, url, body=None, headers=None):
                assert headers["Authorization"] == "Bearer " + secret
                self.method = method
                requests.append((method, url))

            def getresponse(self):
                return Response(statuses.get(self.method, 401))

            def close(self):
                pass

        out = io.StringIO()
        with patch("ladder.HTTPSConnection", Connection), \
                patch("builtins.print", lambda *a, **k: out.write(" ".join(map(str, a)) + "\n")):
            with patch("builtins.input") as ask, self.assertRaisesRegex(SystemExit, "rejected .* No tokens"):
                main([], Path(self.folder.name))
            ask.assert_not_called()
            self.assertEqual(requests, [("GET", "/v1/models/gpt-5.4-nano-2026-03-17")])
            statuses["GET"] = 200
            with patch("builtins.input", return_value=""):
                main([], Path(self.folder.name))
            saved_key.assert_called_once_with(secret)
            self.assertFalse(self.path.exists())
            self.assertNotIn("POST", {method for method, _ in requests})
            with patch("builtins.input", return_value="RUN"), \
                    self.assertRaisesRegex(SystemExit, "rejected the API key") as stop:
                main([], Path(self.folder.name))
        saved_key.assert_called_once()
        saved = self.path.read_text(encoding="utf-8")
        for text in (out.getvalue(), saved, str(stop.exception)):
            self.assertNotIn("SECRET", text)
            self.assertNotIn("Incorrect", text)
        self.assertIn("code=invalid_api_key request=req_401", out.getvalue())
        self.assertEqual(json.loads(saved)["runs"][-1]["stopped"], "OpenAI rejected the API key.")

    def test_model_check_skips_models_the_key_cannot_use(self):
        status = {"gpt-6-sol": 404, "gpt-6-luna": 403, "gpt-4.1-2025-04-14": 200, "gpt-6-astra": None}
        with patch("ladder.lookup", side_effect=lambda snapshot, key: status[snapshot]) as lookup:
            selected = ladder.check_models(("o1", "gpt-6-sol", "gpt-6-luna", "gpt-4.1", "gpt-6-astra"), "k")
            self.assertEqual(selected, ("gpt-4.1", "gpt-6-astra"))
            with patch("ladder.utc_day", return_value="2027-01-14"):
                self.assertEqual(ladder.check_models(("gpt-4.1",), "k"), ())
        self.assertEqual(lookup.call_count, 4)

    @patch("sys.stdin.isatty", return_value=True)
    def test_pc_default_checks_the_roster_and_keeps_the_live_checkpoint_over_the_seed(self, _terminal):
        root = Path(self.folder.name)
        self.run_ladder(("gpt-4o", "gpt-5.4-nano"), 1, reply)
        seed = self.path.rename(root / "laptop-checkpoint.json")
        original = seed.read_bytes()

        def respond(body, key):
            if body["model"] == "gpt-5.6-terra":
                raise ladder.HTTPFailure(400, "req_test", {}, None)
            result, request = reply(body)
            result["usage"] = dict(input_tokens=300, output_tokens=200)
            return result, request

        with patch("ladder.read_key", return_value=("offline-test", True)), \
                patch("ladder.lookup", return_value=200) as lookup, patch("ladder.post", side_effect=respond) as post, \
                patch("builtins.input", side_effect=["", "RUN", "RUN"]):
            main(["--go"], root)
            self.assertFalse(self.path.exists())
            post.assert_not_called()
            lookup.reset_mock()
            main(["--go", "--pairs", "1"], root)
            state = json.loads(self.path.read_bytes())
            run = state["runs"][-1]
            self.assertEqual(len(run["checks"]), 34)
            self.assertEqual(Counter(state["models"][m]["pool"] for m in run["models"]), {"large": 12, "small": 6})
            self.assertIn("shutdown", run["checks"]["gpt-4.5-preview-2025-02-27"])
            self.assertEqual(run["checks"]["gpt-5.6-terra"], "Responses HTTP 400")
            sends = Counter(call.args[0]["model"] for call in post.call_args_list)
            self.assertEqual(set(sends), {call.args[0] for call in lookup.call_args_list})
            self.assertEqual(sends["gpt-5.6-terra"], 1)
            self.assertEqual(sends["gpt-6-astra"], 10)
            self.assertEqual(sends["gpt-4o-2024-08-06"], 10)
            self.assertEqual(sends["gpt-4o-2024-11-20"], 5)
            self.assertEqual(sends["gpt-5.4-nano-2026-03-17"], 5)
            self.assertEqual(len(run["responses"]), 17)
            self.assertEqual(run["caps"], {"large": 225_000, "small": 2_250_000})
            post.reset_mock()
            main(["--go", "--models", "gpt-4o, gpt-4o-2024-11-20", "--pairs", "1", "--tier", "launch"], root)
            post.assert_not_called()
        self.assertEqual(seed.read_bytes(), original)
        resumed = json.loads(self.path.read_bytes())
        self.assertEqual(resumed["games"], state["games"])
        self.assertEqual(resumed["runs"][-1]["models"], ["gpt-4o"])
        self.assertEqual(resumed["runs"][-1]["caps"], {"large": 900_000, "small": 9_000_000})
        with self.assertRaisesRegex(SystemExit, "build daily limits"):
            main(["--go", "--large-cap", "250001"], root)

    @patch("sys.stdin.isatty", return_value=True)
    def test_smoke_test_falls_back_when_its_first_model_is_unavailable(self, _terminal):
        status = {"gpt-5.4-nano-2026-03-17": 404, "gpt-4o-mini-2024-07-18": 200}
        out = io.StringIO()
        with patch("ladder.read_key", return_value=("k", True)), \
                patch("ladder.lookup", side_effect=lambda snapshot, key: status[snapshot]), \
                patch("builtins.input", return_value=""), \
                patch("builtins.print", lambda *a, **k: out.write(" ".join(map(str, a)) + "\n")):
            main([], Path(self.folder.name))
        self.assertIn("Models: gpt-4o-mini (small)", out.getvalue())
        self.assertIn("Cancelled. No requests sent.", out.getvalue())

    def test_reservations_wait_for_in_flight_requests_and_survive_a_killed_run(self):
        runner = Ladder(self.path, dict(large=10_000, small=1))
        day = runner.reserve("large", 6_000)
        waiting = threading.Thread(target=runner.reserve, args=("large", 6_000))
        waiting.start()
        waiting.join(0.3)
        self.assertTrue(waiting.is_alive())
        runner.settle("large", day, 6_000, 1_000)
        waiting.join(5)
        self.assertFalse(waiting.is_alive())
        self.assertEqual(runner.budget(day, "large"), dict(used=1_000, pending=6_000))
        with self.assertRaises(ladder.Exhausted):
            runner.reserve("large", 9_001)
        self.assertEqual(Ladder(self.path).budget(day, "large"), dict(used=7_000, pending=0))

    def test_pending_reservations_share_headroom_across_utc_midnight(self):
        runner = Ladder(self.path, dict(large=10_000, small=1))
        with patch("ladder.utc_day", return_value="2026-12-28"):
            day = runner.reserve("large", 6_000)
        with patch("ladder.utc_day", return_value="2026-12-29"):
            waiting = threading.Thread(target=runner.reserve, args=("large", 6_000))
            waiting.start()
            waiting.join(0.3)
            self.assertTrue(waiting.is_alive())
            runner.settle("large", day, 6_000, 2_000)
            waiting.join(5)
            self.assertFalse(waiting.is_alive())
            self.assertEqual(runner.budget(day, "large"), dict(used=2_000, pending=0))
            self.assertEqual(runner.budget(ladder.utc_day(), "large"), dict(used=2_000, pending=6_000))


if __name__ == "__main__":
    unittest.main()
