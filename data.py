"""Load the BeNeFri course list in the format the app and the fuzzy engine use.

Source: data/BeNeFri_courses_new.csv (name, track, place, type, evaluation, day, times,
exam date, professors, semester). Course codes come from the older courses.csv,
matched by course name and semester.
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
DATA = HERE / "data"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
ASSESSMENT_NAMES = {
    "Written": "Written exam",
    "Oral": "Oral exam",
    "Mixed": "Mixed",
    "Continuous": "Continuous evaluation",
}


def normalize_name(name):
    """Lower case, no accents, letters and digits only, so small spelling differences still match."""
    name = unicodedata.normalize("NFKD", name.lower())
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", name)


def load_courses():
    df = pd.read_csv(DATA / "BeNeFri_courses_new.csv", dtype=str).fillna("")
    old = pd.read_csv(DATA / "courses.csv", dtype=str).fillna("")

    # Course codes: the same course can have a different code in each semester,
    # so match on name AND semester first, then on name only.
    by_name_sem = {(normalize_name(r["name"]), r["semester"]): r["code"] for _, r in old.iterrows()}
    by_name = {normalize_name(r["name"]): r["code"] for _, r in old.iterrows()}
    codes = []
    for name, sem in zip(df["Name"], df["Semester"]):
        key = normalize_name(name)
        code = by_name_sem.get((key, sem)) or by_name.get(key)
        if not code:
            code = "NEW-" + re.sub(r"[^A-Z0-9]+", "-", name.upper()).strip("-")
        codes.append(code)
    df["code"] = codes

    df = df.rename(columns={
        "Name": "name", "Type": "type", "Semester": "semester", "Place": "site",
        "Evaluation": "assessment", "Professor": "lecturers", "Track": "tracks",
        "Day": "day", "Start_Time": "start_time", "End_Time": "end_time",
        "Exam Date": "exam_date", "Exam_Start_Time": "exam_start_time", "Exam_End_Time": "exam_end_time",
    })
    df["site"] = df["site"].replace({"Neuchatel": "Neuchâtel"})

    # "T1 - Distributed Software Systems; T6 - Data Science" -> ["T1", "T6"]
    df["track_list"] = df["tracks"].apply(
        lambda v: [item.strip().split(" - ")[0] for item in v.split(";") if item.strip()])
    df["tracks"] = df["track_list"].apply(";".join)

    df["lecturer_list"] = df["lecturers"].apply(lambda v: [p.strip() for p in v.split(",") if p.strip()])
    df["lecturers"] = df["lecturer_list"].apply(", ".join)

    df["assessment"] = df["assessment"].replace(ASSESSMENT_NAMES)

    # "Tuesday; Thursday" -> ["Tuesday", "Thursday"]; "On appointment" / "Not specified" -> []
    df["day_list"] = df["day"].apply(lambda v: [d.strip() for d in v.split(";") if d.strip() in WEEKDAYS])

    df["label"] = df["code"] + " – " + df["name"]
    return df
