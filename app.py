from pathlib import Path

import re
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

import data
from fuzzy_engine import RULES, rank

HERE = Path(__file__).parent
ICON = HERE / "assets" / "graduation-hat.png"

st.set_page_config(page_title="Fuzzy Course Assistant", page_icon=str(ICON), layout="wide")

# ---------- Style: bigger text, wider sidebar, status pills ----------
st.markdown(
    """
    <style>
      /* Large / wide screens (desktop monitors, ~1700px and up) */
      html { font-size: 21px; }
      .block-container {padding-top: 2.2rem; padding-left: 3rem; padding-right: 3rem; max-width: 1700px;}
      section[data-testid="stSidebar"] {width: 440px !important;}

      /* MacBook Air / Pro and 14-15" laptops (~1300-1699px) */
      @media (max-width: 1699px) {
        html { font-size: 18px; }
        section[data-testid="stSidebar"] {width: 360px !important;}
        .block-container {padding-left: 2.2rem; padding-right: 2.2rem;}
      }
      /* Small laptops (~1000-1299px, e.g. 13" at 1280x800) */
      @media (max-width: 1299px) {
        html { font-size: 16px; }
        section[data-testid="stSidebar"] {width: 300px !important;}
        .block-container {padding-left: 1.5rem; padding-right: 1.5rem; padding-top: 1.5rem;}
      }
      /* Tablets and phones: let Streamlit handle the sidebar as a pull-out menu */
      @media (max-width: 999px) {
        html { font-size: 16px; }
        section[data-testid="stSidebar"] {width: auto !important;}
        .block-container {padding-left: 1rem; padding-right: 1rem; padding-top: 3.5rem;}
        h1 {font-size: 1.9rem !important;}
        .block-container img {max-width: 56px;}
      }
      .subtitle {color: #6b6b6b; margin-top: -0.6rem; font-size: 1.05rem;}
      div[data-testid="stMetric"] {background: #F5F5F4; border-radius: 12px; padding: 12px 16px;}
      .tag {display:inline-block; background:#FFF4D6; color:#7A5800; border-radius:999px;
            padding:2px 10px; margin:2px 4px 2px 0; font-size:0.85rem;}
      .row {display:flex; justify-content:space-between; align-items:center; margin: 0.6rem 0 0.15rem 0;}
      .row b {font-weight:600;}
      .pill {border-radius:999px; padding:1px 10px; font-size:0.75rem; font-weight:600;}
      .done {background:#E3F4E6; color:#1F6B33;}
      .todo {background:#FFF1CC; color:#7A5800;}
      .open {background:#EDEDED; color:#555;}
      .small {color:#6b6b6b; font-size:0.82rem; margin-bottom:0.2rem;}
      .missing {color:#9A3412; font-size:0.9rem;}    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Data ----------
TRACKS = {
    "T0": "General",
    "T1": "Distributed Software Systems",
    "T2": "Security",
    "T3": "Visual Computing",
    "T4": "Theory and Logic",
    "T5": "Information Systems and Decision Support",
    "T6": "Data Science",
}
CITIES = ["Bern", "Fribourg", "Neuchâtel"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
ASSESSMENTS = ["Written exam", "Oral exam", "Mixed", "Continuous evaluation"]
UNITS_NEEDED, ECTS_PER_UNIT, MIN_TRACKS, SPEC_UNITS = 12, 5, 3, 5

# Preferences are degrees on a continuous 0-10 scale. The words are only guide marks;
# the fuzzy engine turns the number into membership degrees of Low / Medium / High.
MARKS = ["Not at all", "Low", "Medium", "High", "Very much"]
def is_high(v):
    """A track counts as a favourite as soon as its slider shows "High" or "Very much" (above 6.0)."""
    return v is not None and word_for(v) in ("High", "Very much")


def word_for(v):
    return MARKS[min(int(v / 2.0001), 4)]


DEGREES = [round(i / 10, 1) for i in range(101)]  # 0.0, 0.1, ... 10.0


def degree_slider(label, key, first=None):
    """Smooth slider from 0 to 10. The handle shows a guide word plus the exact degree.
    `first` adds a hard-constraint stop at the far left (e.g. "Can't go")."""
    options = ([first] if first else []) + DEGREES
    return st.select_slider(
        label, options=options, value=5.0, key=key,
        format_func=lambda v: v if isinstance(v, str) else f"{word_for(v)} · {v:.1f}",
    )


@st.cache_data
def load_courses():
    return data.load_courses()


courses = load_courses()
all_profs = sorted({p for ps in courses["lecturer_list"] for p in ps if p})
catalog = courses.drop_duplicates("label").set_index("label")

# ---------- Header ----------
logo, title = st.columns([1, 12], vertical_alignment="center")
logo.image(str(ICON), width=80)
with title:
    st.title("Fuzzy Course Selection Assistant")
    st.markdown(
        '<p class="subtitle">Swiss Joint Master in Computer Science · Bern · Fribourg · Neuchâtel</p>',
        unsafe_allow_html=True,
    )

# ---------- Form ----------
left, right = st.columns([3, 2], gap="large")

with left:
    tab_prog, tab_sem, tab_tracks, tab_place, tab_eval = st.tabs(
        ["1 · Your progress", "2 · This semester", "3 · Tracks", "4 · Place & days", "5 · Assessment"]
    )

    with tab_prog:
        st.caption("Tell us where you are in the master. Your checklist on the left updates automatically.")
        name = st.text_input("Your name (optional)", placeholder="e.g. Alex")
        study_sem = st.selectbox(
            "Which master semester are you in? *",
            ["1st semester", "2nd semester", "3rd semester", "4th semester or later"],
            index=None,
            placeholder="Choose your semester",
        )
        completed = st.multiselect(
            "Teaching units you have already completed",
            list(catalog.index),
            placeholder="Search by course name or code",
            help="These courses will not be recommended again.",
        )
        other_units = st.number_input(
            "Other completed units not in the list", 0, 12, 0,
            help="For example units from earlier years that are no longer offered.",
        )
        thesis = st.selectbox("Master's thesis", ["Not started", "In progress", "Done"])

    with tab_sem:
        semester = st.radio(
            "Which semester are you planning? *",
            ["A2026", "S2027"],
            format_func=lambda s: "Autumn 2026" if s == "A2026" else "Spring 2027",
            horizontal=True,
            index=None,
        )
        c1, c2 = st.columns(2)
        n_lectures = c1.number_input("How many lectures? *", 0, 8, 3)
        n_seminars = c2.number_input("How many seminars? *", 0, 4, 1)

    with tab_tracks:
        st.caption("How interested are you in each track? Move the slider anywhere: it's a degree, "
                   "not a fixed answer. Put at least one track at High or above. *")
        tracks = {}
        for code, label in TRACKS.items():
            v = degree_slider(f"**{code}** – {label}", key=f"tr_{code}")
            tracks[code] = {"value": v, "term": word_for(v)}

    def place_row(label, key, cant_text):
        v = degree_slider(label, key=key, first=cant_text)
        excluded = isinstance(v, str)
        return {"value": None if excluded else v, "term": cant_text if excluded else word_for(v),
                "excluded": excluded}

    with tab_place:
        st.caption("How much do you like each city and day? Slide fully left to **Can't go** / "
                   "**Can't attend** to remove those courses completely. Everything else only changes the ranking.")
        st.markdown("##### Cities")
        cities = {c: place_row(c, f"city_{c}", "Can't go") for c in CITIES}
        st.markdown("##### Days")
        days = {d: place_row(d, f"day_{d}", "Can't attend") for d in DAYS}

    with tab_eval:
        st.caption("How much do you like each assessment method?")
        assessment = {}
        for a in ASSESSMENTS:
            v = degree_slider(a, key=f"as_{a}")
            assessment[a] = {"value": v, "term": word_for(v)}
        profs = st.multiselect("Preferred professors (optional)", all_profs, placeholder="Choose professors")

# ---------- Degree progress (computed from tab 1) ----------
done_rows = catalog.loc[completed] if completed else catalog.iloc[0:0]
units_done = len(done_rows) + other_units
units_planned = n_lectures + n_seminars
track_counts = {t: 0 for t in TRACKS}
for tl in done_rows["track_list"]:
    for t in tl:
        track_counts[t] += 1
tracks_covered = [t for t, n in track_counts.items() if n > 0]
# Specialisation is not asked: we show the track the student is closest to.
spec_code = max(track_counts, key=track_counts.get) if tracks_covered else None


def pill(ok, text_ok="Done", text_no="To do"):
    cls, txt = ("done", text_ok) if ok else ("todo", text_no)
    return f'<span class="pill {cls}">{txt}</span>'


def row(label, value, ok):
    st.markdown(f'<div class="row"><b>{label}</b>{pill(ok)}</div><div class="small">{value}</div>',
                unsafe_allow_html=True)


with st.sidebar:
    st.subheader("Your degree checklist")
    st.markdown(f'<div class="small">{study_sem or "Fill in tab 1 to see your progress"}</div>',
                unsafe_allow_html=True)

    row("Teaching units", f"{units_done} of {UNITS_NEEDED} completed", units_done >= UNITS_NEEDED)
    st.progress(min(units_done / UNITS_NEEDED, 1.0))

    row("ECTS from units", f"{units_done * ECTS_PER_UNIT} of {UNITS_NEEDED * ECTS_PER_UNIT} ECTS",
        units_done >= UNITS_NEEDED)
    st.progress(min(units_done / UNITS_NEEDED, 1.0))

    covered_txt = ", ".join(tracks_covered) if tracks_covered else "none yet"
    row("At least 3 tracks", f"{len(tracks_covered)} of {MIN_TRACKS}: {covered_txt}",
        len(tracks_covered) >= MIN_TRACKS)

    if spec_code:
        n_spec = track_counts[spec_code]
        row("Specialisation (optional)",
            f"Closest track: {spec_code} {TRACKS[spec_code]}, {n_spec} of {SPEC_UNITS} units",
            n_spec >= SPEC_UNITS)
        st.progress(min(n_spec / SPEC_UNITS, 1.0))

    thesis_ok = thesis == "Done"
    st.markdown(
        f'<div class="row"><b>Master\'s thesis (30 ECTS)</b>'
        f'{pill(thesis_ok, "Done", "In progress" if thesis == "In progress" else "To do")}</div>',
        unsafe_allow_html=True,
    )

    # What is still left to do
    todo = []
    left_units = max(UNITS_NEEDED - units_done, 0)
    if left_units:
        todo.append(f"Complete {left_units} more teaching units ({left_units * ECTS_PER_UNIT} ECTS).")
    if len(tracks_covered) < MIN_TRACKS:
        todo.append(f"Take units from {MIN_TRACKS - len(tracks_covered)} more track(s).")
    if spec_code and track_counts[spec_code] < SPEC_UNITS:
        todo.append(f"Optional: to specialise in {spec_code}, take {SPEC_UNITS - track_counts[spec_code]} "
                    f"more units there and write your thesis in this track.")
    if not thesis_ok:
        todo.append("Write your master's thesis.")
    if units_planned and left_units:
        after = min(units_done + units_planned, UNITS_NEEDED)
        todo.append(f"With this semester's plan you would reach {after} of {UNITS_NEEDED} units.")

    st.divider()
    st.subheader("Still to do")
    if todo:
        st.markdown("\n".join(f"- {t}" for t in todo))
    else:
        st.success("All requirements are covered.")

    st.divider()
    with st.expander("Key rules to keep in mind"):
        st.markdown(
            "- 12 teaching units of 5 ECTS = 60 ECTS, plus a 30 ECTS thesis.\n"
            "- Units must come from **at least 3 different tracks**.\n"
            "- To specialise: **at least 5 units** in one track **and** a thesis in that track.\n"
            "- Normal duration: **3 semesters** full-time.\n"
            "- If you fail the **continuous evaluation** of a unit, you must repeat the whole unit "
            "and cannot take its exam.\n"
            "- Courses are taught in English, sometimes in French or German."
        )
    st.caption("A course listed in several tracks is counted for each of them here. "
               "Check the final allocation with your study advisor.")

# ---------- Hard constraints (crisp filter) ----------
excluded_cities = [c for c, v in cities.items() if v["excluded"]]
done_codes = set(done_rows["code"])
pool = courses[courses["semester"] == semester] if semester else courses.iloc[0:0]
excluded_days_hard = [d for d, v in days.items() if v["excluded"]]
# Remove courses in cities the student cannot attend
removed_cities = pool[
    pool["site"].isin(excluded_cities)
].assign(reason="City you can't go to")


# Remove courses if ANY of their required meeting days
# is a day the student cannot attend.
removed_days = pool[
    pool["day_list"].apply(
        lambda course_days: any(
            d in excluded_days_hard for d in course_days
        )
    )
].assign(reason="Day you can't attend")


# Remove completed courses
removed_completed = pool[
    pool["code"].isin(done_codes)
].assign(reason="Already completed")


removed = pd.concat([
    removed_cities,
    removed_days,
    removed_completed
]).drop_duplicates("code")

# Keep only courses that passed all hard constraints
pool = pool[~pool["code"].isin(removed["code"])]

# ---------- Required fields ----------
missing = []
if not study_sem:
    missing.append("your current master semester (tab 1)")
if not semester:
    missing.append("the semester you are planning (tab 2)")
if units_planned == 0:
    missing.append("at least one lecture or seminar (tab 2)")
if not any(is_high(v["value"]) for v in tracks.values()):
    missing.append("at least one track at High or above (tab 3)")
if len(excluded_cities) == len(CITIES):
    missing.append("at least one city you can go to (tab 4)")

user_input = {
    "name": name, "study_semester": study_sem, "completed": completed, "other_units": other_units,
    "specialisation": spec_code, "thesis": thesis, "semester": semester,
    "n_lectures": n_lectures, "n_seminars": n_seminars, "tracks": tracks,
    "cities": cities, "days": days, "assessment": assessment, "profs": profs,
}

# ---------- Live summary ----------
with right:
    st.subheader("Your course pool")
    if semester:
        offered = len(courses[courses["semester"] == semester])
        st.metric("Courses you can take", len(pool),
                  delta=f"-{len(removed)} removed" if len(removed) else None, delta_color="inverse")
        st.caption(f"{offered} courses offered in this semester")
    else:
        st.metric("Courses you can take", "–")
        st.caption("Choose the semester you are planning in tab 2.")

    top_tracks = [f"{k} {TRACKS[k]} ({v['value']:.1f})" for k, v in tracks.items() if is_high(v["value"])]
    if top_tracks:
        st.markdown("**Your favourite tracks**")
        st.markdown("".join(f'<span class="tag">{t}</span>' for t in top_tracks), unsafe_allow_html=True)
    if excluded_cities:
        st.markdown("**Excluded cities:** " + ", ".join(excluded_cities))
    excluded_days = [d for d, v in days.items() if v["excluded"]]
    if excluded_days:
        st.markdown("**Days you can't attend:** " + ", ".join(excluded_days))

    st.write("")
    if missing:
        st.markdown('<div class="missing"><b>Before we can recommend, please fill in:</b></div>',
                    unsafe_allow_html=True)
        st.markdown("\n".join(f"- {m}" for m in missing))
    clicked = st.button("Recommend courses", type="primary", width="stretch",
                        disabled=bool(missing))
    if clicked:
        st.session_state["show_results"] = True
    if st.session_state.get("show_results") and not missing:
        st.info("Here are your courses! Once you have had a look, we would love to hear what you think. "
                "You can leave your feedback at the bottom of the page.")

# ---------- Timetable and exam clashes (crisp check on the ranked list) ----------
def parse_time(value):
    """'09:15' -> minutes after midnight, or None if missing or unreadable."""
    try:
        t = datetime.strptime(str(value).strip(), "%H:%M")
        return t.hour * 60 + t.minute
    except ValueError:
        return None


def course_sessions(course):
    """Known teaching sessions of a course as (day, start, end). Unknown days or times are skipped."""
    days = [d.strip() for d in str(course["day"]).split(";") if d.strip() in DAYS]
    starts = str(course["start_time"]).split(";")
    ends = str(course["end_time"]).split(";")
    sessions = []
    for i, day in enumerate(days):
        if i < len(starts) and i < len(ends):
            start, end = parse_time(starts[i]), parse_time(ends[i])
            if start is not None and end is not None and start < end:
                sessions.append((day, start, end))
    return sessions


def teaching_clash(a, b):
    """Two courses clash if they meet on the same day at overlapping times."""
    return any(da == db and sa < eb and sb < ea
               for da, sa, ea in course_sessions(a) for db, sb, eb in course_sessions(b))


def exam_dates(value):
    """Exam dates as a set. Handles '18.02.2027' and ranges such as '27-29.01.2027'."""
    dates = set()
    for d1, d2, month, year in re.findall(r"(\d{1,2})-(\d{1,2})\.(\d{1,2})\.(\d{4})", str(value)):
        try:
            day = datetime(int(year), int(month), int(d1)).date()
            last = datetime(int(year), int(month), int(d2)).date()
        except ValueError:
            continue
        while day <= last:
            dates.add(day)
            day += timedelta(days=1)
    for d, month, year in re.findall(r"(?<![\d-])(\d{1,2})\.(\d{1,2})\.(\d{4})", str(value)):
        try:
            dates.add(datetime(int(year), int(month), int(d)).date())
        except ValueError:
            continue
    return dates


def clashes(a, b):
    found = []
    if teaching_clash(a, b):
        found.append("Teaching-time clash")
    if exam_dates(a["exam_date"]) & exam_dates(b["exam_date"]):
        found.append("Exam-date clash")
    return found


def select_without_clashes(ranked, n_lectures, n_seminars):
    """Go down the fuzzy ranking and take the best courses that don't clash with those already taken.
    The fuzzy scores are not changed. Returns (selected, skipped with the reason)."""
    chosen, skipped = [], []
    n_lec = n_sem = 0
    for idx, course in ranked.iterrows():
        is_seminar = course["type"] == "Seminar"
        if (is_seminar and n_sem >= n_seminars) or (not is_seminar and n_lec >= n_lectures):
            continue
        reasons = [f"{', '.join(c)} with {ranked.loc[j, 'name']}"
                   for j in chosen if (c := clashes(course, ranked.loc[j]))]
        if reasons:
            skipped.append({"code": course["code"], "name": course["name"],
                            "score": course["score"], "reason": "; ".join(reasons)})
            continue
        chosen.append(idx)
        n_sem += is_seminar
        n_lec += not is_seminar
    return ranked.loc[chosen], pd.DataFrame(skipped)


# ---------- Results ----------
if st.session_state.get("show_results") and not missing:
    st.divider()
    who = f", {name}" if name else ""
    st.subheader(f"Courses you can take{who}")
    ranked = rank(pool, user_input)
    recommended, skipped = select_without_clashes(ranked, n_lectures, n_seminars)

    def show(df):
        t = df[["score", "code", "name", "type", "site", "day", "start_time", "end_time",
                "exam_date", "exam_start_time", "exam_end_time", "tracks", "lecturers", "why"]].copy()
        t["tracks"] = t["tracks"].str.replace(";", ", ")
        st.dataframe(
            t.rename(columns={
                "score": "Score", "code": "Code", "name": "Course", "type": "Type", "site": "City",
                "day": "Day", "start_time": "Start", "end_time": "End", "exam_date": "Exam date",
                "exam_start_time": "Exam start", "exam_end_time": "Exam end", "tracks": "Tracks",
                "lecturers": "Professors", "why": "Strongest rules"}),
            hide_index=True, width="stretch",
            column_config={"Score": st.column_config.ProgressColumn(
                "Score", min_value=0, max_value=100, format="%.0f")},
        )

    n_sel_sem = int((recommended["type"] == "Seminar").sum())
    n_sel_lec = len(recommended) - n_sel_sem
    st.markdown(f"**Recommended for you:** {n_sel_lec} lecture(s) and {n_sel_sem} seminar(s), "
                "with no teaching-time or exam-date clash between them")
    show(recommended)
    st.session_state["last_recommended"] = "; ".join(recommended["name"])
    if n_sel_lec < n_lectures or n_sel_sem < n_seminars:
        st.warning("Not all the courses you asked for could be chosen without a timetable or exam clash.")
    if len(skipped):
        with st.expander(f"Skipped because of a clash ({len(skipped)})"):
            st.dataframe(skipped.rename(columns={"code": "Code", "name": "Course", "score": "Score",
                                                 "reason": "Clash"}),
                         hide_index=True, width="stretch")
    st.caption("Clashes are only checked when the course data has the day, times or exam date.")

    st.markdown("**All courses you can take, ranked**")
    show(ranked)
    st.caption(
    "Score 0–100 from a Mamdani fuzzy system "
    "(min for AND, max aggregation, centroid). "
    "Day and assessment preferences are considered when the data is available. "
    "Unspecified values are ignored."
    )

    with st.expander("How the score is computed"):
        st.markdown(
            "1. For each course we read your degree (0–10) for its **track** (the best one if it has several), "
            "its **city**, its **day** and its **assessment**, and whether a **preferred professor** teaches it.\n"
            "2. Each degree is turned into *low / medium / high* memberships (triangles on 0–10).\n"
            "3. The rules below fire with the strength of their weakest condition (AND = min).\n"
            "4. The output sets (*very low* … *very high* on 0–100) are cut at that strength, combined (max), "
            "and the centre of gravity gives the score."
        )
        st.markdown("\n".join(f"- IF {r[0].replace(' -> ', ' THEN score is ')}" for r in RULES))

    if len(removed):
        with st.expander(f"Removed by your constraints ({len(removed)})"):
            st.dataframe(removed[["code", "name", "site", "reason"]].rename(columns=str.capitalize),
                         hide_index=True, width="stretch")

    with st.expander("Data sent to the fuzzy engine"):
        st.json(user_input)

# ---------- Feedback ----------
FEEDBACK_FILE = HERE / "data" / "feedback.csv"
FEEDBACK_COLUMNS = ["time", "name", "gender", "age", "rating", "comment", "semester", "recommended"]

# Row of 6 clickable stars (Streamlit's own star widget only has 5)
STAR_JS = """
export default function(component) {
    const { parentElement, setStateValue, data } = component;
    const row = parentElement.querySelector(".stars");
    const stars = Array.from(row.querySelectorAll("span"));
    let chosen = (data && data.value) || 0;
    const paint = (n) => stars.forEach((s, i) => s.classList.toggle("on", i < n));
    paint(chosen);
    if (data && data.locked) { row.classList.add("locked"); return; }
    stars.forEach((s, i) => {
        s.onmouseenter = () => paint(i + 1);
        s.onclick = () => { chosen = i + 1; paint(chosen); setStateValue("rating", chosen); };
    });
    row.onmouseleave = () => paint(chosen);
}
"""
STAR_CSS = """
.stars { display: flex; gap: 0.35rem; font-size: 1.9rem; line-height: 1; user-select: none; }
.stars span { cursor: pointer; color: #c9c9c9; transition: color 0.1s; }
.stars span.on { color: var(--st-primary-color, #e0a000); }
.stars.locked span { cursor: default; }
.stars.locked span.on { color: #9e9e9e; }
"""
star_rating = st.components.v2.component(
    "six_star_rating",
    html='<div class="stars">' + "<span>&#9733;</span>" * 6 + "</div>",
    css=STAR_CSS, js=STAR_JS,
)

# Shown only once the student has seen their recommended courses
if st.session_state.get("show_results") and not missing:
    st.divider()
    st.subheader("Tell us what you think")
    st.caption("Your answers help us evaluate the assistant. Name, gender and age are optional.")
    done = st.session_state.get("fb_done")   # the saved answer, once the form was sent
    with st.form("feedback"):
        c1, c2, c3 = st.columns([2, 2, 1])
        if done:   # show the sent answer, greyed out and locked
            c1.text_input("Name", value=done["name"], disabled=True, key="fb_name_done")
            c2.selectbox("Gender", [done["gender"] or "-"], disabled=True, key="fb_gender_done")
            c3.text_input("Age", value=str(done["age"]), disabled=True, key="fb_age_done")
            st.markdown("How useful were the recommendations? *")
            star_rating(key="fb_rating_done", data={"value": done["rating"], "locked": True})
            st.text_area("Comment", value=done["comment"], disabled=True, key="fb_comment_done")
            st.form_submit_button("Feedback sent", disabled=True)
        else:
            fb_name = c1.text_input("Name", value=name or "", placeholder="optional")
            fb_gender = c2.selectbox("Gender", ["Male", "Female"], index=None, placeholder="optional")
            fb_age = c3.number_input("Age", min_value=16, max_value=99, value=None, placeholder="optional")
            st.markdown("How useful were the recommendations? *")
            fb_rating = star_rating(key="fb_rating", on_rating_change=lambda: None).rating
            fb_comment = st.text_area("Comment", placeholder="What worked well? What should we improve?")
            sent = st.form_submit_button("Send feedback", type="primary")

    if done:
        st.success("Thank you! Your feedback was saved.")
    elif sent:
        if fb_rating is None:
            st.warning("Please give a star rating before sending.")
        else:
            answer = {
                "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "name": fb_name.strip(), "gender": fb_gender or "", "age": fb_age if fb_age else "",
                "rating": fb_rating,
                "comment": fb_comment.strip(), "semester": semester or "",
                "recommended": st.session_state.get("last_recommended", ""),
            }
            pd.DataFrame([answer], columns=FEEDBACK_COLUMNS).to_csv(
                FEEDBACK_FILE, mode="a", header=not FEEDBACK_FILE.exists(), index=False)
            st.session_state["fb_done"] = answer
            st.rerun()

# ---------- Feedback download (for us, at the bottom of the sidebar) ----------
def feedback_password():
    try:
        return st.secrets.get("feedback_password")
    except Exception:   # no secrets file (e.g. running locally)
        return None


with st.sidebar:
    st.divider()
    with st.expander("Collected feedback"):
        password = feedback_password()
        if password and st.text_input("Password", type="password", key="fb_admin_pw") != password:
            st.caption("Enter the password to see and download the feedback.")
        elif FEEDBACK_FILE.exists():
            collected = pd.read_csv(FEEDBACK_FILE)
            st.metric("Feedback received", len(collected))
            if len(collected):
                st.caption(f"Average rating: {collected['rating'].mean():.1f} / 6")
            st.download_button("Download feedback (CSV)", FEEDBACK_FILE.read_bytes(),
                               file_name="feedback.csv", mime="text/csv", width="stretch")
        else:
            st.metric("Feedback received", 0)
