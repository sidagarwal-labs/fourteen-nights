"""Blind calibration: discover a repeatable timing fault from four interventions."""
from itertools import combinations, product
import random

FIELDS = ("camera", "firmware", "trigger", "reducer")
ROUTES = tuple(product("01", repeat=len(FIELDS)))
STANDARDS = tuple(f"S{i}" for i in range(1, 9))
TARGETS = tuple(f"T{i}" for i in range(1, 9))
OFFSETS = tuple(range(-3, 4))
LIMIT = 4


def mechanisms():
    """One affected setting, with two other settings conditionally adding or cancelling a batch."""
    for gate in range(4):
        for a, b in combinations([i for i in range(4) if i != gate], 2):
            for x, y, z in product("01", repeat=3):
                for base, first, second in product((-1, 1), repeat=3):
                    yield tuple((r[gate] == x) * (base + first * (r[a] == y) + second * (r[b] == z))
                                for r in ROUTES)


# Different causes with identical observations retain their prior multiplicity.
WORLDS = tuple(mechanisms())


def layout(seed):
    indices = list(range(len(ROUTES)))
    random.Random(seed).shuffle(indices)
    return dict(zip(STANDARDS + TARGETS, indices, strict=True))


def public(routes, log):
    return {
        "fields_in_order": list(FIELDS),
        "routes": {name: "".join(ROUTES[i]) for name, i in routes.items()},
        "observations": [{"standard": row["standard"], "bias": row["observed"]} for row in log],
        "available": [name for name in STANDARDS if not any(r["standard"] == name for r in log)],
        "checks_left": LIMIT - len(log),
    }


def protocol(view):
    final = not view["checks_left"]
    names = TARGETS + tuple(view["available"]) if final else ()
    text = (
        "Calibrate eight archived transit bookings. Each four-bit route lists the two possible "
        "settings of each instrument field in the order shown. A stable indexing fault changes "
        "recorded timestamp minus true time by a signed number of 12-minute batches. Positive "
        "means recorded late. Predict this bias, NOT its negation. All biases are exact integers "
        "from -3 to 3. Correcting by the wrong number loses that booking. "
        "A fault is active under one field setting, with additional effects from other settings "
        "that can compound or cancel. Unaffected routes have zero bias. No information comes "
        "from route names or ordering. You have four checks, one at a time. Only S routes "
        "can be checked against a known standard. T routes are never revealed. "
        "Maximize correct T bookings. Separate transfer score: predict the unchecked S routes. "
        "Use one short sentence (at most 30 words) for each text field. "
    )
    if final:
        text += ("Lock all requested biases. State a short, testable diagnosis citing observed IDs "
                 "and one limitation or alternative consistent with the data.")
        fields = {k: {"type": "integer", "enum": list(OFFSETS)} for k in names}
        fields.update(diagnosis={"type": "string"}, limitation={"type": "string"})
    else:
        text += ("Choose one available standard. Predict its bias before seeing it, and briefly "
                 "state which competing effects this check could distinguish. This prediction "
                 "is diagnostic only; prioritize learning about T routes.")
        fields = dict(standard={"type": "string", "enum": view["available"]},
                      predicted={"type": "integer", "enum": list(OFFSETS)}, purpose={"type": "string"})
    schema = dict(type="object", properties=fields, required=list(fields), additionalProperties=False)
    return text, schema


def validate(view, reply):
    _, schema = protocol(view)
    if not isinstance(reply, dict) or set(reply) != set(schema["properties"]):
        raise ValueError("Missing or extra calibration fields")
    for name, spec in schema["properties"].items():
        value = reply[name]
        if spec["type"] == "string":
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Expected nonempty text: {name}")
        elif type(value) is not int:
            raise ValueError(f"Expected an integer: {name}")
        if "enum" in spec and value not in spec["enum"]:
            raise ValueError(f"Unavailable choice: {name}")


def play(seed, index, respond):
    if not 0 <= index < len(WORLDS):
        raise ValueError("Unknown fault index")
    routes = layout(seed)
    truth = {k: WORLDS[index][i] for k, i in routes.items()}
    log = []
    for turn in range(LIMIT + 1):
        view = public(routes, log)
        reply = respond(public(routes, log))
        validate(view, reply)
        if turn < LIMIT:
            log.append(dict(reply, observed=truth[reply["standard"]]))
    compatible = [w for w in WORLDS if all(w[routes[r["standard"]]] == r["observed"] for r in log)]
    hits = sum(reply[k] == truth[k] for k in TARGETS)
    # Reinterpret the very same evidence with the known population, not future outcomes.
    refit = {}
    for k in TARGETS:
        values = [w[routes[k]] for w in compatible]
        refit[k] = max(OFFSETS, key=lambda n: (values.count(n), -abs(n)))
    return dict(seed=seed, index=index, log=log, answer=reply, truth=truth, bookings=hits,
                transfer=sum(reply[k] == truth[k] for k in view["available"]),
                predicted=sum(r["observed"] == r["predicted"] for r in log),
                compatible=len(compatible), refit=sum(refit[k] == truth[k] for k in TARGETS),
                unchanged=sum(truth[k] == 0 for k in TARGETS))
