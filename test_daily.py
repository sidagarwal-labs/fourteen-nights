import contextlib
from datetime import date, timedelta
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import daily
import ladder
import results
from test_ladder import reply


class DailyTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        folder = Path(stack.enter_context(TemporaryDirectory()))
        self.path = folder / "private" / "ladder.json"
        self.today = date.fromisoformat(ladder.utc_day())
        yesterday = (self.today - timedelta(days=1)).isoformat()
        stack.enter_context(patch.object(results, "OUT", folder / "public"))
        self.readme = folder / "README.md"
        self.readme.write_text(f"# Project\n\n{results.BEGIN}\n{results.END}\n\n## Protocol\n", encoding="utf-8")
        stack.enter_context(patch("ladder.keep_awake"))
        stack.enter_context(patch("ladder.HTTPSConnection", side_effect=AssertionError("No network in tests")))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.key = stack.enter_context(patch("ladder.vault_read", return_value="offline-test"))
        self.post = stack.enter_context(patch("ladder.post", side_effect=lambda body, _: reply(body)))
        cohort = [m for m in results.RELEASES if ladder.MODELS[m]["pool"] == "small"]
        with patch("ladder.utc_day", return_value=yesterday), patch("ladder.stamp", return_value=yesterday+"T03:00:00Z"):
            self.assertIsNone(ladder.Ladder(self.path).run(cohort, 2, "offline-test", "go", 1))
        self.post.reset_mock()

    def test_once_then_duplicate_does_not_call_vault_or_api(self):
        with patch("ladder.check_models", return_value=("gpt-6-sol",)), patch("ladder.PAIRS", 1):
            daily.once(self.path, self.today)
            baseline = self.path.read_bytes()
            daily.once(self.path, self.today)
        self.key.assert_called_once()
        self.assertEqual(self.post.call_count, 10)
        self.assertEqual(self.path.read_bytes(), baseline)
        self.assertEqual(json.loads(baseline)["runs"][-1]["tier"], "build")
        note = json.loads((results.OUT / "factory-update.json").read_bytes())
        self.assertEqual(set(note), {"date","experiment","learning","next"})
        self.assertIn("14 games completed", note["experiment"])
        self.assertIn("2 shared games", note["learning"])
        self.assertIn("2 new games", note["experiment"])
        self.assertIn("No new shared pairs", note["learning"])
        self.assertIn("No complete sign-reversed layout", (results.OUT / "README.md").read_text(encoding="utf-8"))

    def test_resumed_sign_completes_one_shared_pair_and_reports_both_ledgers(self):
        state = results.load(self.path)
        day = state["runs"][-1]["finished"][:10]
        state["secondary_usage"] = {day: {"small": {"used": 2345, "pending": 0}}}
        for games in state["games"].values():
            for game in games:
                for call in game["calls"]:
                    call["at"] = (self.today-timedelta(days=2)).isoformat()+"T02:00:00Z"
        state["games"]["gpt-5.4-nano"][1]["calls"][-1]["at"] = day+"T02:00:00Z"
        out = results.generate(state)
        note = json.loads(out["factory-update.json"])
        self.assertIn("1 new game ", note["experiment"])
        self.assertIn("6 models tied", note["learning"])
        self.assertIn("Newly matched: 2 games", note["learning"])
        self.assertEqual(out["README.md"].count("| 1 | gpt-"), 6)
        self.assertIn(f"| {day} | 0 | 302,345 |", out["README.md"])
        state["secondary_usage"][day]["small"]["pending"] = 20
        self.path.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsettled"):
            results.load(self.path)

    def test_large_pool_uses_its_own_pairs_when_small_board_stands_still(self):
        large = [m for m in results.RELEASES if ladder.MODELS[m]["pool"] == "large"]
        with patch("ladder.check_models", return_value=large), patch("ladder.PAIRS", 1), \
                patch("test_ladder.USAGE", {"input_tokens": 100, "output_tokens": 100}):
            daily.once(self.path, self.today)
        out = results.generate(results.load(self.path))
        note = json.loads(out["factory-update.json"])
        self.assertIn("Large pool: On 2 shared games", note["learning"])
        self.assertIn("12 models tied", note["learning"])
        self.assertIn("No new shared pairs today", out["README.md"])
        self.assertIn(note["learning"].split(": ", 1)[1], out["README.md"])

    def test_publication_commits_once_even_when_room_caches_old_report_for_five_minutes(self):
        out = results.generate(results.load(self.path))
        note = json.loads(out["factory-update.json"])
        now = 58
        expires = now + 300
        reads = []

        def advance(seconds):
            nonlocal now
            now += seconds

        def feed(url, timeout):
            if url == f"{daily.SNAPSHOT}?minute={int(now // 60)}":
                return io.StringIO(json.dumps({"calibrationReport": daily.REPOSITORY}))
            self.assertEqual(url, f"{daily.REPORT}?minute={int(now // 60)}")
            reads.append(url)
            if now < expires:
                return io.StringIO(json.dumps(dict(note, learning="Prior findings.")))
            return io.StringIO(out["factory-update.json"])

        with patch("daily.clean_head", return_value="test"), patch("daily.git", return_value="results/README.md") as git, \
                patch("daily.urlopen", side_effect=feed), patch("daily.time.time", side_effect=lambda: now), \
                patch("daily.time.sleep", side_effect=advance):
            daily.publish(out, "test")
        commits = [c.args for c in git.call_args_list if c.args[0] == "commit"]
        self.assertEqual(len(commits), 1)
        self.assertIn(note["learning"], commits[0])
        self.assertIn(note["experiment"], commits[0])
        self.assertEqual(sum(c.args[0] == "push" for c in git.call_args_list), 1)
        self.assertGreaterEqual(now, expires)
        self.assertEqual(len(reads), len(set(reads)))
        self.post.assert_not_called()

    def test_missing_factory_registration_surfaces_post_push_failure(self):
        out = results.generate(results.load(self.path))
        with patch("daily.clean_head", return_value="test"), patch("daily.git", return_value="results/README.md") as git, \
                patch("daily.urlopen", side_effect=lambda *a, **kw: io.StringIO("{}")), patch("daily.time.sleep"):
            with self.assertRaisesRegex(SystemExit, "Published, but Factory verification failed"):
                daily.publish(out, "test")
        self.assertEqual(sum(c.args[0] == "push" for c in git.call_args_list), 1)
        self.post.assert_not_called()

    def test_publication_refreshes_only_the_readme_findings_block(self):
        out = results.generate(results.load(self.path))
        note = json.loads(out["factory-update.json"])
        self.readme.write_text(self.readme.read_text(encoding="utf-8").replace(results.END, "Old findings.\n"+results.END),
                               encoding="utf-8")
        with patch("daily.clean_head", return_value="test"), patch("daily.git", return_value="README.md") as git, \
                patch("daily.verify_factory"):
            daily.publish(out, "test")
        text = self.readme.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(f"# Project\n\n{results.BEGIN}\n"))
        self.assertTrue(text.endswith(f"{results.END}\n\n## Protocol\n"))
        self.assertNotIn("Old findings.", text)
        self.assertIn(f"## Latest findings | {note['date']} UTC", text)
        self.assertIn(note["experiment"], text)
        self.assertIn(note["learning"].split(": ", 1)[1], text)
        self.assertTrue(results.published(out))
        commit = next(c.args for c in git.call_args_list if c.args[0] == "commit")
        self.assertEqual(commit[-len(daily.PUBLIC):], daily.PUBLIC)
        self.assertIn("README.md", daily.PUBLIC)

    def test_readme_without_findings_block_stops_before_spending(self):
        results.write(results.generate(results.load(self.path)))
        self.readme.write_text("# Project\n", encoding="utf-8")
        with patch("daily.clean_head", return_value="same"), self.assertRaisesRegex(ValueError, "latest-findings"):
            daily.once(self.path, self.today, True)
        self.key.assert_not_called()
        self.post.assert_not_called()

    def test_admission_stops_before_spending(self):
        for shift in (-1, 31):
            with self.assertRaisesRegex(SystemExit, "authorization"):
                daily.once(self.path, self.today + timedelta(days=shift))
        pause = self.path.parent / "PAUSE"
        pause.touch()
        with self.assertRaisesRegex(SystemExit, "PAUSE"):
            daily.once(self.path, self.today)
        pause.unlink()
        state = results.load(self.path)
        next(iter(state["usage"].values()))["small"]["pending"] = 30000
        self.path.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsettled"):
            daily.once(self.path, self.today)
        self.key.assert_not_called()
        self.post.assert_not_called()

    def test_absent_or_rejected_key_cannot_prompt_or_generate(self):
        self.key.return_value = None
        with self.assertRaisesRegex(SystemExit, "No saved Windows key"):
            daily.once(self.path, self.today)
        self.key.return_value = "rejected"
        for status in (401, 500, None):
            with patch("ladder.lookup", return_value=status), self.assertRaises(SystemExit):
                daily.once(self.path, self.today)
        self.post.assert_not_called()
        self.assertFalse(results.OUT.exists())

    def test_aggregates_do_not_contain_free_text_or_request_ids(self):
        state = results.load(self.path)
        g = state["games"]["gpt-5.4-nano"][0]
        g["calls"][0]["answer"]["purpose"] = "private marker"
        g["calls"][0]["request"] = "sensitive-request"
        for data in results.generate(state).values():
            self.assertNotRegex(data, r"private marker|sensitive-request|offline-test|<script>|resp_1|req_1")
        g["calls"][0]["view"] = "modified"
        with self.assertRaisesRegex(ValueError, "does not match"):
            results.generate(state)

    def test_stale_public_baseline_cannot_start_or_overwrite(self):
        results.write(results.generate(results.load(self.path)))
        file = results.OUT / "scores.csv"
        file.write_text("newer version", encoding="utf-8")
        with patch("daily.clean_head", return_value="same"), self.assertRaisesRegex(SystemExit, "reproduce"):
            daily.once(self.path, self.today, True)
        self.key.assert_not_called()
        self.post.assert_not_called()
        self.assertEqual(file.read_text(), "newer version")

    def test_day_boundary_and_incomplete_usage_stop_with_no_unaccounted_calls(self):
        runner = ladder.Ladder(self.path)
        runner.run_day = (self.today-timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(ladder.Fatal, "rollover"):
            runner.reserve("large", 36000)
        self.post.assert_not_called()
        self.post.side_effect = lambda body, _: ({"usage": {"input_tokens": 200}}, "request")
        live = ladder.Ladder(self.path)
        self.assertIn("Incomplete API usage", live.run(("gpt-6-astra",), 1, "offline-test", "daily"))
        budget = live.budget(self.today.isoformat(), "large")
        self.assertEqual(budget["pending"], 0)
        self.assertGreater(budget["used"], 32000)
        with self.assertRaisesRegex(ValueError, "failed run"):
            results.load(self.path)


if __name__ == "__main__":
    unittest.main()
