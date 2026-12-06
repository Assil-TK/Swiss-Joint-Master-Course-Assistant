# Fuzzy Course Selection Assistant

> **Final report:** [docs/Final_Report.pdf](docs/Final_Report.pdf) ([Word version](docs/Final_Report.docx))
>
> **Live app:** https://swiss-joint-master-course-assistant.streamlit.app

A Streamlit app that helps students of the Swiss Joint Master in Computer Science (BeNeFri: Bern, Neuchâtel, Fribourg) choose their courses.

- **Hard constraints** (semester, cities or days the student can't attend, courses already completed) remove courses.
- **Fuzzy preferences** (0–10 sliders) rank the remaining courses with a Mamdani fuzzy system (`fuzzy_engine.py`).
- A **degree checklist** tracks progress towards 12 teaching units, at least 3 tracks, specialisation and the thesis.

Course group project for *Fuzzy Sets and Systems I* (University of Fribourg, Autumn 2026).

## Run locally

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Files

- `app.py`: the Streamlit interface
- `fuzzy_engine.py`: the Mamdani engine (membership functions, 14 rules, min/max inference, centroid) and the ranking
- `data.py`: loads and cleans the course list for the app and the evaluation
- `data/BeNeFri_courses_new.csv`: BeNeFri course list (78 courses: name, tracks, city, type, assessment, day, times, exam date, professors, semester)
- `data/courses.csv`: older course list, only used to look up course codes
- `evaluate.py`: evaluation against a crisp baseline; writes `evaluation_results.md`
- `assets/`: app icon
- `.streamlit/config.toml`: colour theme

Run the evaluation with `python evaluate.py`.

## Documents (`docs/`)

- `Final_Report.pdf` / `Final_Report.docx`: final project report

- `Midterm_Presentation.pdf`: midterm presentation
- `Design_Dash.pdf`: Design Dash slides
- `Evaluation_Report.docx`: Deliverable 5, evaluation of the fuzzy model
