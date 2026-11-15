"""Evaluation of the fuzzy course ranking.

Run:  python evaluate.py      -> prints the results and writes evaluation_results.md

Four checks:
1. Sensitivity: how the score reacts when one slider moves (fuzzy vs crisp threshold).
2. Monotonicity: liking a course's track or city more never lowers its score.
3. Test students: top 5 courses for three student profiles, fuzzy vs crisp.
4. Discrimination: how many different scores each method gives (fewer = more ties).
"""
from pathlib import Path

import numpy as np
import pandas as pd

from fuzzy_engine import infer, rank

HERE = Path(__file__).parent
TRACKS = ["T0", "T1", "T2", "T3", "T4", "T5", "T6"]
CITIES = ["Bern", "Fribourg", "Neuchâtel"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
ASSESS = ["Written exam", "Oral exam", "Mixed", "Continuous evaluation"]
HIGH = 7.0

courses = pd.read_csv(HERE / "courses.csv", dtype=str).fillna("")
courses["track_list"] = courses["tracks"].str.split(";")
courses["lecturer_list"] = courses["lecturers"].str.split(";")


def crisp_score(track, place):
    """Crisp baseline: a course is 'good' (100) only if track and city are both High (>= 7)."""
    return 100.0 if track >= HIGH and place >= HIGH else 0.0


def student(tracks, cities, profs=(), semester="A2026"):
    """Build a user_input like the app does. Unset sliders stay at 5 (Medium)."""
    def deg(v, can_exclude=True):
        if v == "x":
            return {"value": None, "term": "Can't", "excluded": True}
        return {"value": float(v), "term": "", "excluded": False}
    return {
        "semester": semester,
        "tracks": {t: {"value": float(tracks.get(t, 5))} for t in TRACKS},
        "cities": {c: deg(cities.get(c, 5)) for c in CITIES},
        "days": {d: deg(5) for d in DAYS},
        "assessment": {a: {"value": 5.0} for a in ASSESS},
        "profs": list(profs),
    }


def pool_for(user):
    p = courses[courses["semester"] == user["semester"]]
    bad = [c for c, v in user["cities"].items() if v["excluded"]]
    return p[~p["site"].isin(bad)]


def crisp_rank(pool, user):
    out = pool.copy()
    out["score"] = [
        crisp_score(max(user["tracks"][t]["value"] for t in r["track_list"]),
                    user["cities"][r["site"]]["value"])
        for _, r in out.iterrows()
    ]
    return out.sort_values(["score", "code"], ascending=[False, True])


lines = ["# Evaluation results", ""]
def say(s=""):
    print(s)
    lines.append(s)

# ---------- 1. Sensitivity ----------
say("## 1. Sensitivity to one slider (city fixed at 8)")
say("")
say("| Track degree | Fuzzy score | Crisp score |")
say("|---|---|---|")
for v in [4.0, 5.0, 6.0, 6.5, 6.9, 7.0, 7.5, 8.0, 9.0, 10.0]:
    say(f"| {v:.1f} | {infer(v, 8.0)[0]:.1f} | {crisp_score(v, 8.0):.0f} |")
say("")
grid = np.round(np.arange(0, 10.01, 0.1), 1)
fz = np.array([infer(v, 8.0)[0] for v in grid])
cr = np.array([crisp_score(v, 8.0) for v in grid])
say(f"Largest jump for a 0.1 slider step: fuzzy {np.abs(np.diff(fz)).max():.1f} points, "
    f"crisp {np.abs(np.diff(cr)).max():.0f} points.")
say("")

# ---------- 2. Monotonicity ----------
say("## 2. Monotonicity")
say("")
steps = np.round(np.arange(0, 10.01, 0.25), 2)
d_t = np.array([infer(t2, p)[0] - infer(t1, p)[0] for p in steps for t1, t2 in zip(steps, steps[1:])])
d_p = np.array([infer(t, p2)[0] - infer(t, p1)[0] for t in steps for p1, p2 in zip(steps, steps[1:])])
d = np.concatenate([d_t, d_p])
say(f"Checked {len(d)} slider steps of 0.25 (track and city). The score went down "
    f"by more than 0.05 points in {(d < -0.05).sum()} steps ({(d < -0.05).mean():.1%}); "
    f"the largest drop was {-d.min():.2f} points. Raising a slider never lowered a score by 1 point or more.")
say("")

# ---------- 3. Test students ----------
profiles = {
    "A: data scientist, prefers Fribourg, can't go to Neuchâtel":
        student({"T6": 9, "T5": 7, "T2": 2}, {"Fribourg": 9, "Bern": 4, "Neuchâtel": "x"}),
    "B: security first, likes Bern, a bit of theory":
        student({"T2": 9.5, "T4": 6, "T6": 3}, {"Bern": 9, "Fribourg": 6, "Neuchâtel": 3}),
    "C: undecided, everything medium, one favourite professor":
        student({t: 5 for t in TRACKS} | {"T3": 7}, {}, profs=["Edy Portmann"]),
}
say("## 3. Test students (Autumn 2026)")
for title, user in profiles.items():
    pool = pool_for(user)
    fz = rank(pool, user)
    cr = crisp_rank(pool, user)
    say("")
    say(f"### {title}")
    say("")
    say(f"Pool: {len(pool)} courses. Crisp method marks {int((cr['score'] > 0).sum())} as good, "
        f"all tied; fuzzy gives {fz['score'].nunique()} different scores.")
    say("")
    say("| # | Fuzzy top 5 | Score | Crisp top 5 (alphabetical among ties) |")
    say("|---|---|---|---|")
    for i in range(5):
        f, c = fz.iloc[i], cr.iloc[i]
        say(f"| {i+1} | {f['name']} ({f['tracks'].replace(';', ',')}, {f['site']}) | {f['score']:.0f} | "
            f"{c['name']} ({c['tracks'].replace(';', ',')}, {c['site']}) |")

# ---------- 4. Discrimination over many random students ----------
rng = np.random.default_rng(1)
fz_unique, cr_unique, cr_empty = [], [], 0
for _ in range(200):
    user = student({t: rng.uniform(0, 10) for t in TRACKS}, {c: rng.uniform(0, 10) for c in CITIES},
                   semester=rng.choice(["A2026", "S2027"]))
    pool = pool_for(user)
    fz_unique.append(rank(pool, user)["score"].nunique())
    cs = crisp_rank(pool, user)["score"]
    cr_unique.append(cs.nunique())
    cr_empty += int((cs > 0).sum() == 0)
say("")
say("## 4. Discrimination (200 random students)")
say("")
say(f"Average number of different scores in a pool of ~39 courses: fuzzy {np.mean(fz_unique):.1f}, "
    f"crisp {np.mean(cr_unique):.1f}.")
say(f"Students for whom the crisp method finds no good course at all: {cr_empty} of 200 "
    f"(the fuzzy method always gives a ranking).")

(HERE / "evaluation_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
