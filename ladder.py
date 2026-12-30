"""Free-token OpenAI ladder for the blind calibration track. Standard library only.

Plays one fixed public suite of sign-reversed calibration pairs against several models.
The daily caps cover only this checkpoint, not other API usage in your organization.

    py -3 ladder.py                first time: one-game smoke test; afterward: progress only
    py -3 ladder.py --go           daily run, after the smoke test is confirmed in the Usage dashboard
    py -3 ladder.py --forget-key   remove the key saved on this computer
"""
import argparse
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import getpass
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import queue
import ssl
import sys
import threading
import time
import warnings

import discovery
from discovery import STANDARDS, TARGETS, WORLDS, layout, play, protocol, validate

SUITE = "fourteen-nights/blind-calibration/dev-ladder/v1"
PAIRS = 64
BUILD = {"large": 250_000, "small": 2_500_000}
LAUNCH_GROW = {"large": 1_000_000, "small": 10_000_000}
LIMITS = {"build": BUILD, "launch": LAUNCH_GROW, "grow": LAUNCH_GROW}
# Request bytes bound the visible input tokens; this covers message formatting.
OVERHEAD = 512
# Retries wait 10, 20, 40, then 60 seconds, riding out about 17 minutes of outage or rate limiting.
ATTEMPTS = 20
# Games are independent. The shared budget can further narrow the window.
PARALLEL, MAX_PARALLEL = 16, 32
# The smoke test plays one game on the first of these the key can use.
SMOKE = ("gpt-5.4-nano", "gpt-4o-mini", "gpt-4.1-mini", "gpt-5.6-luna", "gpt-5.4-mini", "gpt-5.6-terra")
NOTE = "No valid model answer"
VAULT = "fourteen-nights/openai-api-key"
WINDOWS = os.name == "nt"
CERTIFICATES = ("Python cannot verify HTTPS certificates. On a Mac, run Install Certificates.command "
                "in the Python folder.")


def model(snapshot, pool, effort, price_in, price_out, shutdown=None):
    return dict(snapshot=snapshot, pool=pool, effort=effort, price=(price_in, price_out), shutdown=shutdown,
                max_output_tokens=32_000 if effort else 4_096)


# Keep checkpoint labels stable; the exact snapshot determines access, pricing and pool.
# Sharing eligibility (help.openai.com/en/articles/10306912) can outlive API availability
# (developers.openai.com/api/docs/deprecations). Prices are USD per million tokens.
MODELS = {
    "gpt-6.1-sol": model("gpt-6.1-sol", "large", "high", 2, 10),
    "gpt-6-astra": model("gpt-6-astra", "large", "high", 10, 50),
    "gpt-6-sol": model("gpt-6-sol", "large", "high", 2, 10),
    "gpt-6-luna": model("gpt-6-luna", "large", "high", 0.1, 0.5),
    "gpt-5.6-sol": model("gpt-5.6-sol", "large", "high", 5, 30),
    "gpt-5.5": model("gpt-5.5-2026-04-23", "large", "high", 5, 30),
    "gpt-5.4": model("gpt-5.4-2026-03-05", "large", "high", 2.5, 15),
    "gpt-5.2": model("gpt-5.2-2025-12-11", "large", "high", 1.75, 14),
    "gpt-5.1": model("gpt-5.1-2025-11-13", "large", "high", 1.25, 10, "2027-04-01"),
    "gpt-5.1-codex": model("gpt-5.1-codex", "large", "high", 1.25, 10, "2026-07-23"),
    "gpt-5-codex": model("gpt-5-codex", "large", "high", 1.25, 10, "2026-07-23"),
    "gpt-5": model("gpt-5-2025-08-07", "large", "high", 1.25, 10, "2026-12-11"),
    "gpt-5-chat-latest": model("gpt-5-chat-latest", "large", None, 1.25, 10, "2026-07-23"),
    "gpt-4.5-preview": model("gpt-4.5-preview-2025-02-27", "large", None, 75, 150, "2025-07-14"),
    "gpt-4.1": model("gpt-4.1-2025-04-14", "large", None, 2, 8, "2027-01-14"),
    "gpt-4o-2024-05-13": model("gpt-4o-2024-05-13", "large", None, 5, 15, "2026-10-23"),
    "gpt-4o-2024-08-06": model("gpt-4o-2024-08-06", "large", None, 2.5, 10, "2027-01-14"),
    "gpt-4o": model("gpt-4o-2024-11-20", "large", None, 2.5, 10, "2027-01-14"),
    "o3": model("o3-2025-04-16", "large", "high", 2, 8, "2026-12-11"),
    "o1-preview": model("o1-preview-2024-09-12", "large", "high", 15, 60, "2025-07-28"),
    "o1": model("o1-2024-12-17", "large", "high", 15, 60, "2026-10-23"),
    "gpt-5.6-terra": model("gpt-5.6-terra", "small", "high", 2, 12),
    "gpt-5.6-luna": model("gpt-5.6-luna", "small", "high", 0.2, 1.2),
    "gpt-5.4-mini": model("gpt-5.4-mini-2026-03-17", "small", "high", 0.75, 4.5),
    "gpt-5.4-nano": model("gpt-5.4-nano-2026-03-17", "small", "high", 0.2, 1.25, "2027-04-01"),
    "gpt-5.1-codex-mini": model("gpt-5.1-codex-mini", "small", "high", 0.25, 2, "2026-07-23"),
    "gpt-5-mini": model("gpt-5-mini-2025-08-07", "small", "high", 0.25, 2, "2026-12-11"),
    "gpt-5-nano": model("gpt-5-nano-2025-08-07", "small", "high", 0.05, 0.4, "2026-12-11"),
    "gpt-4.1-mini": model("gpt-4.1-mini-2025-04-14", "small", None, 0.4, 1.6, "2027-01-14"),
    "gpt-4.1-nano": model("gpt-4.1-nano-2025-04-14", "small", None, 0.1, 0.4, "2026-10-23"),
    "gpt-4o-mini": model("gpt-4o-mini-2024-07-18", "small", None, 0.15, 0.6, "2027-01-14"),
    "o4-mini": model("o4-mini-2025-04-16", "small", "high", 1.1, 4.4, "2026-10-23"),
    "o1-mini": model("o1-mini-2024-09-12", "small", "high", 1.1, 4.4, "2025-10-27"),
    "codex-mini-latest": model("codex-mini-latest", "small", "high", 1.5, 6, "2026-02-12"),
}
DEFAULT = tuple(MODELS)
BY_SNAPSHOT = {config["snapshot"]: label for label, config in MODELS.items()}
FROZEN = ("snapshot", "pool", "effort", "max_output_tokens")


def suite():
    pairs = []
    for p in range(PAIRS):
        digest = sha256(f"{SUITE}/{p}".encode()).digest()
        index = int.from_bytes(digest[4:12], "big") % len(WORLDS)
        pairs.append((int.from_bytes(digest[:4], "big"), index, WORLDS.index(tuple(-v for v in WORLDS[index]))))
    return tuple(pairs)


SUITE_PAIRS = suite()


def file_hash(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def view_hash(view):
    return sha256(json.dumps(view, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]


def utc_day():
    return datetime.now(timezone.utc).date().isoformat()


def stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def request_body(config, view):
    task, schema = protocol(view)
    body = dict(model=config["snapshot"], instructions=task, input=json.dumps(view, separators=(",", ":")),
                max_output_tokens=config["max_output_tokens"],
                text={"format": dict(type="json_schema", name="calibration", strict=True, schema=schema)})
    if config["effort"]:
        body["reasoning"] = {"effort": config["effort"]}
    return body


def request_bound(label):
    # All suite requests fit in 4 KiB. Actual reservations use the serialized body.
    return 4096 + OVERHEAD + MODELS[label]["max_output_tokens"]


def fallback(view):
    if view["checks_left"]:
        return dict(standard=view["available"][0], predicted=0, purpose=NOTE)
    answer = {k: 0 for k in TARGETS + tuple(view["available"])}
    answer.update(diagnosis=NOTE, limitation=NOTE)
    return answer


def compact(result):
    return {k: result[k] for k in ("bookings", "transfer", "predicted", "compatible", "refit", "unchanged")}


class HTTPFailure(Exception):
    def __init__(self, status, request, fields, retry_after):
        super().__init__(status)
        self.status, self.request, self.fields, self.retry_after = status, request, fields, retry_after


def clean(value):
    return value[:80] if isinstance(value, str) and value.isascii() and value.isprintable() else None


def error_fields(raw):
    """Keep only short machine-readable fields: OpenAI error messages can echo part of a key."""
    try:
        error = json.loads(raw)["error"]
        return {k: clean(error.get(k)) for k in ("type", "code", "param") if clean(error.get(k))}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {}


class NotSent(Exception):
    """The connection failed before the request left this computer, so nothing ran."""


def post(body, key):
    conn = HTTPSConnection("api.openai.com", timeout=600)
    try:
        try:
            conn.connect()
        except ssl.SSLCertVerificationError:
            raise
        except OSError as error:
            raise NotSent(type(error).__name__) from None
        conn.request("POST", "/v1/responses", json.dumps(body),
                     {"Content-Type": "application/json", "Authorization": "Bearer " + key})
        response = conn.getresponse()
        raw = response.read()
        request = clean(response.getheader("x-request-id"))
        if response.status != 200:
            raise HTTPFailure(response.status, request, error_fields(raw), response.getheader("retry-after"))
        return json.loads(raw), request
    finally:
        conn.close()


def parse(view, response):
    """Return an answer, or a no-change fallback with a recorded model failure. Never retried."""
    usage = response.get("usage") or {}
    call = dict(at=stamp(), id=clean(response.get("id")), model=clean(response.get("model")),
                status=clean(response.get("status")),
                usage=dict(input=usage.get("input_tokens"), output=usage.get("output_tokens"),
                           reasoning=(usage.get("output_tokens_details") or {}).get("reasoning_tokens"),
                           cached=(usage.get("input_tokens_details") or {}).get("cached_tokens")))
    failure = None
    if response.get("status") == "incomplete":
        failure = f"incomplete:{(response.get('incomplete_details') or {}).get('reason')}"
    else:
        parts = [p for item in response.get("output") or [] if item.get("type") == "message"
                 for p in item.get("content") or []]
        if len(parts) != 1 or parts[0].get("type") != "output_text":
            failure = "refusal" if any(p.get("type") == "refusal" for p in parts) else "unexpected_output"
        else:
            try:
                answer = json.loads(parts[0].get("text"))
                validate(view, answer)
            except json.JSONDecodeError:
                failure = "invalid_json"
            except (ValueError, TypeError):
                failure = "invalid_answer"
            if failure:
                call["text"] = str(parts[0].get("text"))[:2000]
    if failure:
        call.update(failure=failure, answer=fallback(view), fallback=True)
    else:
        call["answer"] = answer
    return call


def replay(game):
    seed, *indices = SUITE_PAIRS[game["pair"]]
    if (game["seed"], game["index"]) != (seed, indices[game["world"]]):
        raise ValueError("Game is not part of the ladder suite")
    calls = iter(game["calls"])

    def respond(view):
        call = next(calls, None)
        if call is None or call["view"] != view_hash(view):
            raise ValueError("Saved transcript does not match the public observations")
        return call["answer"]

    result = play(game["seed"], game["index"], respond)
    if next(calls, None) is not None or compact(result) != game["result"]:
        raise ValueError("Transcript or grade mismatch")
    return result


def score(game):
    """Grade one finished game, including posterior expectations given only its public evidence."""
    result = replay(game)
    routes = layout(game["seed"])
    compatible = [w for w in WORLDS if all(w[routes[r["standard"]]] == r["observed"] for r in result["log"])]
    answer = result["answer"]
    unseen = [k for k in STANDARDS if k in answer]

    def expected(names):
        return sum(answer[k] == w[routes[k]] for w in compatible for k in names) / len(compatible)

    usage = [c["usage"] for c in game["calls"] if c.get("usage")]
    return dict(result=result, bookings=result["bookings"], unchanged=result["unchanged"],
                expected=expected(TARGETS), transfer=result["transfer"], expected_transfer=expected(unseen),
                best=sum(max(Counter(w[routes[k]] for w in compatible).values()) for k in TARGETS) / len(compatible),
                predicted=result["predicted"], compatible=len(compatible),
                ruled_out=sum(answer[k] not in {w[routes[k]] for w in compatible} for k in TARGETS),
                failure=game["failure"], input=sum(u["input"] or 0 for u in usage),
                output=sum(u["output"] or 0 for u in usage),
                reasoning=sum(u["reasoning"] or 0 for u in usage))


class Stop(Exception):
    pass


class Exhausted(Stop):
    pass


class Unavailable(Stop):
    pass


class Fatal(Stop):
    pass


class Ladder:
    def __init__(self, path, caps=None, *, tier="build", initial=None):
        self.path = Path(path)
        self.tier = tier
        self.limits = LIMITS[tier]
        self.caps = {pool: limit * 9 // 10 for pool, limit in self.limits.items()}
        if caps:
            self.caps.update(caps)
        if any(not 0 < cap <= self.limits[pool] for pool, cap in self.caps.items()):
            raise SystemExit(f"Caps must be positive and no higher than the {tier} daily limits.")
        self.lock = threading.RLock()
        self.changed = threading.Condition(self.lock)
        self.stop = threading.Event()
        self.run_day = self.deadline = None
        self.waiting = {pool: deque() for pool in self.caps}
        self.checks, self.responses = {}, Counter()
        self.exhausted, self.unavailable = set(), set()
        self.fatal, self.key, self.sent, self.log = None, None, 0, None
        fingerprint = file_hash(discovery.__file__)
        source = self.path
        if not source.exists() and initial is not None and initial.is_file():
            source = initial
            print(f"Using the bundled {source.name}. If you ran again since that upload, stop and copy "
                  f"your latest checkpoint to {self.path} first.")
        if source.exists():
            self.state = json.loads(source.read_text(encoding="utf-8"))
            if self.state.get("format") != SUITE:
                raise SystemExit("Not a Fourteen Nights ladder file.")
            if self.state["discovery"] != fingerprint:
                raise SystemExit("discovery.py changed, so this ladder cannot continue.")
            for pools in self.state["usage"].values():
                for usage in pools.values():  # Requests in flight when a run was killed may have run.
                    usage["used"] += usage["pending"]
                    usage["pending"] = 0
        else:
            self.state = dict(format=SUITE, discovery=fingerprint, models={}, games={}, usage={}, runs=[])

    def save(self):
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            # Compact JSON uses the C encoder: several times faster, and saves happen after every request.
            temporary.write_text(json.dumps(self.state, separators=(",", ":"), allow_nan=False), encoding="utf-8")
            for _ in range(20):
                try:
                    return os.replace(temporary, self.path)
                except PermissionError:  # Briefly held by a scanner or sync client on Windows.
                    time.sleep(0.25)
            os.replace(temporary, self.path)

    def say(self, message):
        line = datetime.now(timezone.utc).strftime("%H:%M:%S") + " " + message
        log = self.log
        if log is not None:
            log.put(line)  # A paused console then stalls only the printer, never the games.
        else:
            print(line, flush=True)

    def print_log(self):
        for line in iter(self.log.get, None):
            print(line, flush=True)

    def configure(self, labels):
        for label in labels:
            config = {k: MODELS[label][k] for k in FROZEN}
            if self.state["models"].setdefault(label, config) != config:
                raise SystemExit(f"{label} settings changed since its first game; use a new model label.")

    def completed(self, label):
        return sum(g["result"] is not None for g in self.state["games"].get(label, []))

    def done(self, label, g):
        games = self.state["games"].get(label, [])
        return g < len(games) and games[g]["result"] is not None

    def frontier(self, label):
        """Index of the model's first unfinished game."""
        games = self.state["games"].get(label, [])
        return next((i for i, game in enumerate(games) if game["result"] is None), len(games))

    def budget(self, day, pool):
        return self.state["usage"].setdefault(day, {}).setdefault(pool, dict(used=0, pending=0))

    def reserve(self, pool, tokens):
        """Queue turns in arrival order so a quick model can't jump ahead of waiting peers."""
        with self.changed:
            waiting, ticket = self.waiting[pool], object()
            waiting.append(ticket)
            try:
                while True:
                    if self.stop.is_set():
                        raise Stop("stopped")
                    day = utc_day()
                    if self.run_day and (day != self.run_day or time.monotonic() >= self.deadline
                                         or (self.path.parent / "PAUSE").exists()):
                        raise Fatal("Daily admission closed (pause, time limit or UTC rollover).")
                    usage = self.budget(day, pool)
                    if usage["used"] + tokens > self.caps[pool]:
                        raise Exhausted(pool)
                    # Yesterday's in-flight calls may still settle against today's cap.
                    pending = sum(pools[pool]["pending"] for pools in self.state["usage"].values() if pool in pools)
                    if waiting[0] is ticket and usage["used"] + pending + tokens <= self.caps[pool]:
                        usage["pending"] += tokens
                        self.sent += 1
                        self.save()
                        return day
                    self.changed.wait(1)
            finally:
                waiting.remove(ticket)
                self.changed.notify_all()

    def settle(self, pool, day, reserved, used):
        with self.changed:
            usage = self.budget(day, pool)
            usage["pending"] -= reserved
            usage["used"] += used
            today = utc_day()
            if today != day:  # A request spanning midnight UTC counts against both days.
                self.budget(today, pool)["used"] += used
            self.save()
            self.changed.notify_all()

    def call(self, label, view):
        config = self.state["models"][label]
        pool = config["pool"]
        body = request_body(config, view)
        reserved = len(json.dumps(body).encode()) + OVERHEAD + config["max_output_tokens"]
        wait = 0
        for attempt in range(ATTEMPTS):
            if wait:
                time.sleep(wait)
            backoff = min(60, 10 * 2 ** attempt)
            day = self.reserve(pool, reserved)
            started = time.monotonic()
            try:
                response, request = post(body, self.key)
            except HTTPFailure as error:
                self.settle(pool, day, reserved, 0)
                details = " ".join(f"{k}={v}" for k, v in error.fields.items())
                self.say(f"{label}: OpenAI HTTP {error.status} {details} request={error.request}")
                if error.status == 401:
                    raise Fatal("OpenAI rejected the API key.") from None
                if error.status == 429 and error.fields.get("code") == "insufficient_quota":
                    raise Fatal("The API organization has no credit or quota left.") from None
                if error.status not in (408, 409, 429) and error.status < 500:
                    raise Unavailable(f"Responses HTTP {error.status}") from None
                try:
                    wait = max(backoff, min(60, int(error.retry_after)))
                except (TypeError, ValueError):
                    wait = backoff
                continue
            except ssl.SSLCertVerificationError:
                self.settle(pool, day, reserved, 0)
                raise Fatal(CERTIFICATES) from None
            except NotSent as error:
                self.settle(pool, day, reserved, 0)
                self.say(f"{label}: network error {error} before sending; nothing was used")
                wait = backoff
                continue
            except (OSError, HTTPException) as error:
                self.settle(pool, day, reserved, reserved)  # It may have run, so keep it counted.
                self.say(f"{label}: network error {type(error).__name__}")
                wait = backoff
                continue
            usage = response.get("usage") or {}
            if not all(type(usage.get(k)) is int and usage[k] >= 0 for k in ("input_tokens", "output_tokens")):
                self.settle(pool, day, reserved, reserved)
                raise Fatal("Incomplete API usage; retained the full reservation. Review before resuming.")
            used = usage["input_tokens"] + usage["output_tokens"]
            if used > reserved:
                self.settle(pool, day, reserved, used)
                raise Fatal("Usage exceeded the reservation. Review the budget before resuming.")
            if response.get("status") not in ("completed", "incomplete"):
                self.settle(pool, day, reserved, used)
                self.say(f"{label}: OpenAI response status {clean(response.get('status'))}")
                wait = backoff
                continue
            call = parse(view, response)
            call.update(request=request, seconds=round(time.monotonic() - started, 1))
            return call, (pool, day, reserved, used)
        raise Fatal("OpenAI kept failing. Try again later.")

    def run_game(self, label, g):
        with self.lock:
            games = self.state["games"].setdefault(label, [])
            while len(games) <= g:  # Parallel games can start out of order; keep the list in suite order.
                n = len(games)
                seed, *indices = SUITE_PAIRS[n // 2]
                games.append(dict(pair=n // 2, world=n % 2, seed=seed, index=indices[n % 2],
                                  calls=[], failure=None, result=None))
            game = games[g]
        turn = 0

        def respond(view):
            nonlocal turn
            digest, turn = view_hash(view), turn + 1
            if turn <= len(game["calls"]):
                if game["calls"][turn - 1]["view"] != digest:
                    raise ValueError("Saved transcript does not match the public observations")
                return game["calls"][turn - 1]["answer"]
            if game["failure"]:
                call, settlement = dict(answer=fallback(view), fallback=True), None
            else:
                call, settlement = self.call(label, view)
            call["view"] = digest
            with self.lock:
                game["calls"].append(call)
                if call.get("failure"):
                    game["failure"] = dict(turn=turn, kind=call["failure"])
                    self.say(f"{label}: model failure {call['failure']}; scored as no change")
                # One atomic checkpoint for the answer and its token charge.
                if settlement:
                    self.responses[label] += 1
                    self.settle(*settlement)
                else:
                    self.save()
            if not call.get("fallback"):
                spent = call["usage"]["input"] or 0, call["usage"]["output"] or 0
                self.say(f"{label} pair {g // 2 + 1} world {'AB'[g % 2]} turn {turn}/5: "
                         f"{spent[0]:,} in + {spent[1]:,} out tokens, {call['seconds']}s")
            return call["answer"]

        try:
            result = play(game["seed"], game["index"], respond)
        except Exhausted as error:
            with self.lock:
                if label not in self.exhausted:
                    self.say(f"{label} paused: its next turn won't fit in today's {error} budget")
                    self.exhausted.add(label)
            return
        except Unavailable as error:
            with self.lock:
                self.unavailable.add(label)
                self.checks[MODELS[label]["snapshot"]] = str(error)
            self.say(f"{label} is unavailable this run; other models continue")
            return
        except Fatal as error:
            self.fail(str(error))
            return
        except Stop:
            return
        with self.lock:
            game["result"] = compact(result)
            self.save()
        self.say(f"{label} finished pair {g // 2 + 1} world {'AB'[g % 2]}: {result['bookings']}/8 bookings")

    def fail(self, reason):
        with self.changed:
            if not self.fatal:
                self.fatal = reason
                self.say("Stopping: " + reason)
            self.stop.set()
            self.changed.notify_all()

    def run_pool(self, pool, labels, target, width=PARALLEL):
        """Keep a sliding window over the first unfinished game of any active peer."""
        running = set()

        def worker(label, g):
            try:
                self.run_game(label, g)
            except Exception as error:  # Never print an exception that could contain request details.
                self.fail(f"Unexpected {type(error).__name__} while running {label}.")
            finally:
                with self.changed:
                    running.remove((label, g))
                    self.changed.notify_all()

        with self.changed:
            labels = sorted(labels, key=lambda m: sum(len(g["calls"]) for g in self.state["games"].get(m, [])))
            returning = {m: self.frontier(m) for m in labels if self.state["games"].get(m)}
            tight = sum(request_bound(m) for m in labels) > self.caps[pool]
            while True:
                first = {m: self.frontier(m) for m in labels if m not in self.unavailable and m not in self.exhausted}
                active = [m for m in first if first[m] < target]
                if active and not self.stop.is_set():
                    floor = min(first.values())
                    # A new entrant at zero must not freeze the returning peers' window.
                    ceiling = min((first[m] for m in active if m in returning), default=floor) + width
                    left = self.caps[pool] - self.budget(utc_day(), pool)["used"]
                    # With room for a full round, overlap independent games until only
                    # two turn reservations per lane remain. Tight pools share lanes
                    # across peers first, rather than leaving many first turns unfinished.
                    lanes = max(2, len(active)) if tight else 2
                    windows = {m: min(width, max(1, left // (lanes * request_bound(m)))) for m in active}
                    for offset in range(max(windows.values())):
                        for m in active:
                            g = max(floor + offset, returning.get(m, 0))
                            if offset >= windows[m] or g >= min(ceiling, target):
                                continue
                            # Check Responses access once before launching many games for this ID.
                            if g > first[m] and not self.responses[m]:
                                continue
                            if (m, g) not in running and not self.done(m, g):
                                running.add((m, g))
                                threading.Thread(target=worker, args=(m, g), daemon=True).start()
                if not running:
                    return
                count, responding = len(running), len(self.responses)
                self.changed.wait_for(lambda: len(running) < count or len(self.responses) > responding)

    def run(self, labels, target, key, mode, width=PARALLEL):
        self.configure(labels)
        if self.run_day and self.run_day != utc_day():
            raise SystemExit("UTC day changed during preflight; no benchmark requests sent.")
        self.key = key
        record = dict(started=stamp(), mode=mode, models=list(labels), ladder=file_hash(__file__), parallel=width,
                      tier=self.tier, caps=self.caps, checks=self.checks, responses=self.responses)
        with self.lock:
            self.state["runs"].append(record)
            self.save()
        pools = {}
        for label in labels:
            pools.setdefault(MODELS[label]["pool"], []).append(label)
        threads = [threading.Thread(target=self.run_pool, args=(pool, members, target, width), daemon=True)
                   for pool, members in pools.items()]
        self.log = queue.Queue()
        printer = threading.Thread(target=self.print_log, daemon=True)
        printer.start()
        keep_awake(True)
        for thread in threads:
            thread.start()
        try:
            while any(thread.is_alive() for thread in threads):
                for thread in threads:
                    thread.join(0.5)
            if labels and all(m in self.unavailable for m in labels):
                self.fail("None of the selected models accepted the benchmark request.")
        except KeyboardInterrupt:
            self.stop.set()
            self.say("Stopping. In-flight requests stay counted against today's budget.")
        finally:
            keep_awake(False)
            with self.lock:
                self.key = None
                record.update(finished=stamp(), requests=self.sent, paused=sorted(self.exhausted), stopped=self.fatal or (
                    "interrupted" if self.stop.is_set() else "cap" if self.exhausted else "done"))
                self.save()
            log, self.log = self.log, None
            log.put(None)
            printer.join()
        return self.fatal


def summary(state):
    width = max(map(len, MODELS))
    lines = [f"{'Model':{width}} {'Pairs':>5} {'Games':>5} {'Failed':>6} {'Bookings':>8} {'Expected':>8} "
             f"{'Best fit':>8} {'Tokens/game':>11}"]
    partial = []
    for label, games in state["games"].items():
        turns = [len(g["calls"]) for g in games if g["result"] is None and g["calls"]]
        if turns:
            partial.append(f"  {label}: {sum(turns)}/{5 * len(turns)} turns saved")
        scored = [score(g) for g in games if g["result"] is not None]
        if not scored:
            continue
        done = {(g["pair"], g["world"]) for g in games if g["result"] is not None}
        pairs = sum((p, 1) in done for p, w in done if w == 0)
        n = len(scored)
        lines.append(f"{label:{width}} {pairs:5} {n:5} {sum(bool(s['failure']) for s in scored):6} "
                     f"{sum(s['bookings'] for s in scored) / n:8.2f} {sum(s['expected'] for s in scored) / n:8.2f} "
                     f"{sum(s['best'] for s in scored) / n:8.2f} "
                     f"{sum(s['input'] + s['output'] for s in scored) / n:11,.0f}")
    lines.append("Bookings are out of 8. Expected averages over every fault consistent with the model's own "
                 "evidence; Best fit is the best possible answer from that same evidence. Leaving everything "
                 "unchanged expects 5.00; optimal adaptive checks expect about 6.4.")
    if partial:
        lines.append("Unfinished games (not scored yet):")
        lines.extend(partial)
    return "\n".join(lines)


def retired(label, day):
    shutdown = MODELS[label]["shutdown"]
    return shutdown is not None and day >= shutdown


def show_budget(ladder, labels, target=2 * PAIRS, what="this run"):
    day = utc_day()
    worst = 0
    print(f"Shared {ladder.tier.title()} budgets, {day} UTC (this checkpoint only):")
    for pool in ("large", "small"):
        usage = ladder.budget(day, pool)
        left = max(0, ladder.caps[pool] - usage["used"] - usage["pending"])
        members = [m for m in labels if MODELS[m]["pool"] == pool and not retired(m, day)]
        if members:
            # Completed games can sit beyond the selected target after a parallel run.
            calls = sum(5 * request_bound(m) for m in members for g in range(target) if not ladder.done(m, g))
            worst += min(left, calls) * max(max(MODELS[m]["price"]) for m in members) / 1_000_000
        print(f"  {pool:5} pool today: {usage['used'] + usage['pending']:,} of {ladder.caps[pool]:,} tokens "
              f"(tier limit {ladder.limits[pool]:,})")
    print(f"If not covered, {what} could cost up to about ${worst:.2f} at standard rates for this UTC day.")


def valid_key(key):
    key = (key or "").strip().strip("\"'")
    return key if key and len(key) <= 1000 and key.isascii() and key.isprintable() and " " not in key else None


def credentials():
    import ctypes
    from ctypes import wintypes

    class Credential(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                    ("Comment", wintypes.LPWSTR), ("LastWritten", wintypes.FILETIME),
                    ("CredentialBlobSize", wintypes.DWORD), ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                    ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD),
                    ("Attributes", ctypes.c_void_p), ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]

    api = ctypes.WinDLL("advapi32", use_last_error=True)
    api.CredReadW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                              ctypes.POINTER(ctypes.POINTER(Credential)))
    api.CredWriteW.argtypes = (ctypes.POINTER(Credential), wintypes.DWORD)
    api.CredDeleteW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD)
    api.CredFree.argtypes = (ctypes.c_void_p,)
    for function in (api.CredReadW, api.CredWriteW, api.CredDeleteW):
        function.restype = wintypes.BOOL
    return ctypes, Credential, api


# Windows Credential Manager: a generic credential kept on this computer for this Windows user.
GENERIC, LOCAL_MACHINE = 1, 2


def vault_read(target=VAULT):
    if not WINDOWS:
        return None
    ctypes, Credential, api = credentials()
    found = ctypes.POINTER(Credential)()
    if not api.CredReadW(target, GENERIC, 0, ctypes.byref(found)):
        return None
    try:
        return ctypes.string_at(found.contents.CredentialBlob, found.contents.CredentialBlobSize).decode("ascii")
    except UnicodeDecodeError:
        return None
    finally:
        api.CredFree(found)


def vault_write(key, target=VAULT):
    if not WINDOWS:
        return False
    ctypes, Credential, api = credentials()
    blob = ctypes.create_string_buffer(key.encode("ascii"), len(key))
    credential = Credential(Type=GENERIC, TargetName=target, Persist=LOCAL_MACHINE, UserName="OpenAI API key",
                            CredentialBlobSize=len(key),
                            CredentialBlob=ctypes.cast(blob, ctypes.POINTER(ctypes.c_ubyte)))
    return bool(api.CredWriteW(ctypes.byref(credential), 0))


def vault_delete(target=VAULT):
    return WINDOWS and bool(credentials()[2].CredDeleteW(target, GENERIC, 0))


def keep_awake(on):
    """Keep Windows from sleeping while a run is active. Closing a laptop lid can still put it to sleep."""
    if WINDOWS:
        import ctypes
        continuous, system_required = 0x80000000, 0x00000001
        flags = continuous | (system_required if on else 0)
        if not ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(flags)):
            print("Windows could not update the sleep setting. Check your power settings.")


class NoWindow(Exception):
    pass


def key_window():
    """Ask in a small window, where pasting works even if a terminal's hidden prompt refuses it."""
    try:
        import tkinter as tk
        root = tk.Tk()
    except Exception:  # No Tk installed or no display.
        raise NoWindow from None
    entered = []
    root.title("Fourteen Nights: OpenAI API key")
    root.attributes("-topmost", True)
    root.resizable(False, False)
    tk.Label(root, justify="left", text="Copy your OpenAI API key, then click Paste (or press Ctrl+V) and OK.\n"
             "It stays hidden and is never written to the ladder file.").pack(padx=16, pady=(14, 8), anchor="w")
    entry = tk.Entry(root, show="*", width=60)
    entry.pack(padx=16, fill="x")
    count = tk.Label(root, text="0 characters")
    count.pack(padx=16, anchor="w")

    def refresh(_=None):
        count.config(text=f"{len(entry.get().strip())} characters")

    def paste():
        try:
            text = root.clipboard_get()
        except tk.TclError:
            count.config(text="The clipboard has no text. Copy the key again, then click Paste.")
            return
        entry.delete(0, "end")
        entry.insert(0, text.strip())
        refresh()

    def ok(_=None):
        entered.append(entry.get())
        root.destroy()

    entry.bind("<KeyRelease>", refresh)
    buttons = tk.Frame(root)
    buttons.pack(padx=16, pady=12, anchor="e")
    for text, command in (("Paste", paste), ("OK", ok), ("Cancel", root.destroy)):
        tk.Button(buttons, text=text, width=10, command=command).pack(side="left", padx=4)
    root.bind("<Return>", ok)
    root.bind("<Escape>", lambda _: root.destroy())
    root.after(200, lambda: (root.lift(), root.focus_force(), entry.focus_set()))
    root.mainloop()
    return entered[0] if entered else None


def read_key():
    """Return (key, saved): the key saved on this computer, else one pasted into a window or hidden prompt."""
    key = valid_key(vault_read())
    if key:
        return key, True
    print("Opening a small window for your OpenAI API key. If you do not see it, check the taskbar.")
    try:
        typed = key_window()
    except NoWindow:
        print("No window is available. Paste at the hidden prompt (right-click pastes in most terminals); "
              "nothing appears while you paste.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                typed = getpass.getpass("OpenAI API key (hidden): ")
            except getpass.GetPassWarning:
                raise SystemExit("Cannot hide input. Use a private terminal.") from None
    if typed is None:
        raise SystemExit("Cancelled. No requests sent.")
    key = valid_key(typed)
    if not key:
        raise SystemExit("That does not look like an API key. No requests sent.")
    return key, False


def lookup(snapshot, key):
    """Retrieving a model uses no tokens. Returns the HTTP status, or None after a network error."""
    conn = HTTPSConnection("api.openai.com", timeout=60)
    try:
        conn.request("GET", "/v1/models/" + snapshot, headers={"Authorization": "Bearer " + key})
        response = conn.getresponse()
        response.read()
        return response.status
    except ssl.SSLCertVerificationError:
        raise SystemExit(CERTIFICATES) from None
    except (OSError, HTTPException):
        return None
    finally:
        conn.close()


def check_models(labels, key, checks=None, *, strict=False):
    """Screen the exact requested IDs, without sending benchmark prompts or substituting models."""
    day = utc_day()
    ready = []
    candidates = [m for m in labels if not retired(m, day)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = dict(zip(candidates, pool.map(lambda m: lookup(MODELS[m]["snapshot"], key), candidates)))
    for label in labels:
        config = MODELS[label]
        snapshot = config["snapshot"]
        if retired(label, day):
            note = f"skipped: API shutdown {config['shutdown']}"
        else:
            status = statuses[label]
            if status == 401:
                raise SystemExit("OpenAI rejected the API key. No tokens were used.")
            if status in (403, 404, 410):
                note = f"skipped: unavailable to this key (HTTP {status})"
            else:
                ready.append(label)
                note = "accessible"
                if status != 200:
                    reason = "network error" if status is None else f"HTTP {status}"
                    if strict:
                        raise SystemExit(f"Unconfirmed model access: {snapshot}, {reason}. No prompts sent.")
                    note = f"unconfirmed ({reason}); will try after approval"
        print(f"  {config['pool']}  {snapshot:28} {note}")
        if checks is not None:
            checks[snapshot] = note
    return tuple(ready)


def main(argv=None, root=Path(__file__).resolve().parent):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--go", action="store_true", help="run the full ladder after the smoke test")
    parser.add_argument("--models", help="comma-separated labels or snapshot IDs; default: all listed models")
    parser.add_argument("--pairs", type=int, default=PAIRS, help=f"target pairs per model, 1-{PAIRS}")
    parser.add_argument("--parallel", type=int, default=PARALLEL,
                        help=f"games each model plays at once, 1-{MAX_PARALLEL}; lower it if OpenAI often answers "
                             "HTTP 429")
    parser.add_argument("--tier", choices=LIMITS, default="build", help="verified organization tier (default: build)")
    parser.add_argument("--large-cap", type=int, help="large pool cap (default: 90%% of tier limit)")
    parser.add_argument("--small-cap", type=int, help="small pool cap (default: 90%% of tier limit)")
    parser.add_argument("--forget-key", action="store_true", help="remove the key saved on this computer")
    args = parser.parse_args(argv)
    if args.forget_key:
        print("Removed the saved key." if vault_delete() else "No saved key was found.")
        return
    labels = DEFAULT
    if args.models is not None:
        names = map(str.strip, args.models.split(","))
        labels = tuple(dict.fromkeys(BY_SNAPSHOT.get(name, name) for name in names))
    unknown = [m for m in labels if m not in MODELS]
    if unknown:
        parser.error(f"Unknown model {unknown[0]}. Choose from: {', '.join(MODELS)}")
    if not 1 <= args.pairs <= PAIRS:
        parser.error(f"--pairs must be from 1 to {PAIRS}")
    if not 1 <= args.parallel <= MAX_PARALLEL:
        parser.error(f"--parallel must be from 1 to {MAX_PARALLEL}")
    caps = {pool: cap for pool, cap in (("large", args.large_cap), ("small", args.small_cap)) if cap is not None}
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer is required.")
    ladder = Ladder(root / "runs" / "ladder.json", caps, tier=args.tier, initial=root / "laptop-checkpoint.json")
    smoke = any(ladder.completed(m) for m in MODELS if MODELS[m]["pool"] == "small")
    if not args.go and smoke:
        print(summary(ladder.state))
        show_budget(ladder, labels, what="a --go run today")
        print("Smoke test done. After confirming free coverage, run daily: py -3 ladder.py --go")
        return
    if args.go and not smoke:
        raise SystemExit("Run the one-game smoke test first: py -3 ladder.py")
    if not args.go:
        labels, target, mode = SMOKE, 1, "smoke"
    else:
        target, mode = 2 * args.pairs, "go"
    if not sys.stdin.isatty():
        raise SystemExit("Run this in a private terminal.")
    print(f"Fourteen Nights free-token ladder, {mode} run, UTC date {utc_day()}")
    if smoke:
        games = [g for group in ladder.state["games"].values() for g in group]
        completed = sum(g["result"] is not None for g in games)
        partial = sum(g["result"] is None and bool(g["calls"]) for g in games)
        print(f"Resuming {completed} completed games and {partial} games with saved turns.")
    key, saved = read_key()
    if saved:
        print("Using the key saved on this PC. To change it, cancel and run: py -3 ladder.py --forget-key")
    print(f"Checking up to {len(labels)} model IDs (no generation tokens; access does not verify free coverage):")
    try:
        if mode == "smoke":
            for candidate in SMOKE:
                labels = check_models((candidate,), key, ladder.checks)
                if labels:
                    break
        else:
            labels = check_models(labels, key, ladder.checks)
    except SystemExit:
        if saved:
            print("Remove the saved key with: py -3 ladder.py --forget-key")
        raise
    if not labels:
        raise SystemExit("None of these models are available to this key. No tokens were used.")
    if not saved and WINDOWS and input(
            "Remember this key on this computer so you never paste it again? It is kept in Windows Credential "
            "Manager; remove it with --forget-key. [Y/n]: ").strip().lower() in ("", "y", "yes"):
        print("Saved." if vault_write(key) else "Could not save it; you will be asked again next time.")
    ladder.configure(labels)
    counts = Counter(MODELS[m]["pool"] for m in labels)
    print(f"Selected {len(labels)} of {len(ladder.checks)} checked: {counts['large']} large, {counts['small']} small.")
    print("Models:", ", ".join(f"{m} ({MODELS[m]['pool']})" for m in labels))
    show_budget(ladder, labels, target)
    print("Verify this project's data sharing, complimentary enrollment, tier and remaining quota first. "
          "Other organization traffic shares these limits. Do not run another copy.")
    if input("Type RUN to start, or press Enter to cancel: ").strip() != "RUN":
        print("Cancelled. No requests sent.")
        return
    print("Running. Keep this window open. Ctrl+C stops safely; rerun the same command to resume.")
    if mode == "go":
        print(f"Each model plays up to {args.parallel} games at once, subject to the remaining token budget.")
        if WINDOWS:
            print("Windows will be asked to stay awake. Keep the laptop lid open.")
    try:
        fatal = ladder.run(labels, target, key, mode, args.parallel)
    finally:
        key = None
    print(f"Models that returned responses this run: {len(ladder.responses)} of {len(labels)}.")
    print(summary(ladder.state))
    if fatal:
        raise SystemExit("Stopped: " + fatal)
    if mode == "smoke":
        print("Smoke test complete. In the OpenAI Usage dashboard, group by service tier and confirm "
              "'data sharing incentive tier' tokens. Then run: py -3 ladder.py --go")
    print("Share this file:", ladder.path)


@contextmanager
def exclusive(folder):
    import msvcrt

    folder.mkdir(exist_ok=True)
    with (folder / "ladder.lock").open("a+b") as guard:
        try:
            msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise SystemExit(f"Cannot lock this run. Close any other ladder in this folder. {error}") from None
        yield


if __name__ == "__main__":
    if WINDOWS and "--go" in sys.argv:
        with exclusive(Path(__file__).resolve().parent / "runs"):
            main()
    else:
        main()
