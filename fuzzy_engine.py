"""Mamdani fuzzy engine that scores how well a course suits a student.

Inputs per course (all 0-10, from the student's sliders):
    track       interest in the course's track (best one if it has several)
    place       liking for the city where the course is taught
    day         liking for the course's weekday      (None if the day is unknown)
    assessment  liking for the course's assessment   (None if unknown)
    prof        1 if a preferred professor teaches it, else 0 (crisp)

Output: suitability 0-100.

Steps: fuzzification -> rule evaluation (AND = min, OR = max)
-> implication (min) -> aggregation (max) -> centroid defuzzification.
"""
import numpy as np

# ---------- Membership functions ----------
def trimf(x, a, b, c):
    """Triangle with feet a, c and peak b (a == b or b == c gives a shoulder)."""
    x = np.asarray(x, dtype=float)
    left = np.ones_like(x) if b == a else (x - a) / (b - a)
    right = np.ones_like(x) if c == b else (c - x) / (c - b)
    return np.clip(np.minimum(left, right), 0, 1)

# Input terms on 0-10 (same for every input). They form a Ruspini partition:
# for any value, low + medium + high = 1, so every value is fully covered.
IN_TERMS = {"low": (0, 0, 5), "medium": (0, 5, 10), "high": (5, 10, 10)}
# Output terms on 0-100
OUT_TERMS = {"very low": (0, 0, 25), "low": (0, 25, 50), "medium": (25, 50, 75),
             "high": (50, 75, 100), "very high": (75, 100, 100)}
UNIVERSE = np.linspace(0, 100, 1001)


def fuzzify(value):
    """Degree of membership of a 0-10 value in low/medium/high."""
    return {t: float(trimf(value, *abc)) for t, abc in IN_TERMS.items()}


# ---------- Rule base ----------
# Each rule: (description, function(memberships) -> firing strength, output term)
RULES = [
    # Track interest x city liking: a complete 3 x 3 table (rows = track, columns = place)
    #              place low   place medium  place high
    #   track low  very low    very low      low
    #   track med  low         medium        high
    #   track high medium      high          very high
    ("track low AND place low -> very low", lambda m: min(m["track"]["low"], m["place"]["low"]), "very low"),
    ("track low AND place medium -> very low", lambda m: min(m["track"]["low"], m["place"]["medium"]), "very low"),
    ("track low AND place high -> low", lambda m: min(m["track"]["low"], m["place"]["high"]), "low"),
    ("track medium AND place low -> low", lambda m: min(m["track"]["medium"], m["place"]["low"]), "low"),
    ("track medium AND place medium -> medium", lambda m: min(m["track"]["medium"], m["place"]["medium"]), "medium"),
    ("track medium AND place high -> high", lambda m: min(m["track"]["medium"], m["place"]["high"]), "high"),
    ("track high AND place low -> medium", lambda m: min(m["track"]["high"], m["place"]["low"]), "medium"),
    ("track high AND place medium -> high", lambda m: min(m["track"]["high"], m["place"]["medium"]), "high"),
    ("track high AND place high -> very high", lambda m: min(m["track"]["high"], m["place"]["high"]), "very high"),
    # Day and assessment (only fire when the course data has them)
    ("day low -> low",                          lambda m: m["day"]["low"], "low"),
    ("day high AND track high -> very high",    lambda m: min(m["day"]["high"], m["track"]["high"]), "very high"),
    ("assessment low -> low",                   lambda m: m["assessment"]["low"], "low"),
    ("assessment high AND track high -> very high", lambda m: min(m["assessment"]["high"], m["track"]["high"]), "very high"),
    # Preferred professor lifts a course the student is at least somewhat interested in
    ("preferred prof AND track NOT low -> very high", lambda m: min(m["prof"], 1 - m["track"]["low"]), "very high"),
]
NONE = {"low": 0.0, "medium": 0.0, "high": 0.0}


def infer(track, place, day=None, assessment=None, prof=0):
    """Run Mamdani inference. Returns (score 0-100, list of (rule, strength) that fired)."""
    m = {
        "track": fuzzify(track),
        "place": fuzzify(place),
        "day": fuzzify(day) if day is not None else NONE,          # unknown -> rule does not fire
        "assessment": fuzzify(assessment) if assessment is not None else NONE,
        "prof": float(prof),
    }
    aggregated = np.zeros_like(UNIVERSE)
    fired = []
    for text, strength_fn, out in RULES:
        w = strength_fn(m)
        if w > 0:
            fired.append((text, round(w, 2)))
            clipped = np.minimum(w, trimf(UNIVERSE, *OUT_TERMS[out]))   # implication: min
            aggregated = np.maximum(aggregated, clipped)                 # aggregation: max
    if aggregated.sum() == 0:
        return 0.0, fired
    score = float((UNIVERSE * aggregated).sum() / aggregated.sum())      # centroid
    return score, fired


# ---------- Applying it to the course pool ----------
def course_inputs(row, user):
    """Read the fuzzy inputs for one course."""

    # Track interest: use the highest preference among its tracks
    track = max(
        (
            user["tracks"][t]["value"]
            for t in row["track_list"]
            if t in user["tracks"]
        ),
        default=0.0
    )

    # City preference
    place = user["cities"].get(row["site"], {}).get("value")
    place = 5.0 if place is None else place

    # Day preference: if a course meets on several days, use the average of the
    # student's degrees for those days (a day marked "Can't attend" already removed it).
    available_days = [
        user["days"][d]["value"]
        for d in row["day_list"]
        if d in user["days"]
        and user["days"][d]["value"] is not None
    ]

    day = sum(available_days) / len(available_days) if available_days else None

    # Assessment preference
    assessment = user["assessment"].get(
        row["assessment"], {}
    ).get("value")

    # Favourite professor
    prof = int(
        any(p in user["profs"] for p in row["lecturer_list"])
    )

    return dict(
        track=track,
        place=place,
        day=day,
        assessment=assessment,
        prof=prof
    )

def rank(pool, user):
    """Return the pool with score, inputs and fired rules, best first."""
    out = pool.copy()
    scores, why, inputs = [], [], []
    for _, row in out.iterrows():
        x = course_inputs(row, user)
        s, fired = infer(**x)
        scores.append(round(s, 1))
        inputs.append(x)
        why.append("; ".join(f"{r} ({w})" for r, w in sorted(fired, key=lambda f: -f[1])[:3]))
    out["score"] = scores
    out["inputs"] = inputs
    out["why"] = why
    # Tie-break: when scores are equal, prefer the course whose tracks the student likes more on average
    out["track_mean"] = [
        sum(user["tracks"][t]["value"] for t in tl if t in user["tracks"]) / max(len(tl), 1)
        for tl in out["track_list"]
    ]
    return out.sort_values(["score", "track_mean"], ascending=False)


def recommend(ranked, n_lectures, n_seminars):
    """Pick the best n lectures and n seminars from a ranked pool."""
    lectures = ranked[ranked["type"] != "Seminar"].head(n_lectures)
    seminars = ranked[ranked["type"] == "Seminar"].head(n_seminars)
    return lectures, seminars
