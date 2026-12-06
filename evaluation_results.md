# Evaluation results

## 1. Sensitivity to one slider (city fixed at 8)

| Track degree | Fuzzy score | Crisp score |
|---|---|---|
| 4.0 | 56.9 | 0 |
| 5.0 | 64.5 | 0 |
| 6.0 | 65.1 | 0 |
| 6.5 | 65.7 | 0 |
| 6.9 | 66.3 | 0 |
| 7.0 | 66.5 | 100 |
| 7.5 | 66.9 | 100 |
| 8.0 | 67.3 | 100 |
| 9.0 | 71.7 | 100 |
| 10.0 | 79.4 | 100 |

Largest jump for a 0.1 slider step: fuzzy 2.2 points, crisp 100 points.

## 2. Monotonicity

Checked 3280 slider steps of 0.25 (track and city). The score went down by more than 0.05 points in 55 steps (1.7%); the largest drop was 0.71 points. Raising a slider never lowered a score by 1 point or more.

## 3. Test students (Autumn 2026)

### Assil: data scientist, prefers Fribourg, can't go to Neuchâtel

Pool: 33 courses. Crisp method marks 12 as good, all tied; fuzzy gives 5 different scores.

| # | Fuzzy top 5 | Score | Crisp top 5 (alphabetical among ties) |
|---|---|---|---|
| 1 | Geometry and Topology in Machine Learning (T6, Fribourg) | 74 | Advanced Software Engineering (T1,T6, Fribourg) |
| 2 | Big Data Infrastructures (T6, Fribourg) | 74 | Seminar Generative AI (T3,T6, Fribourg) |
| 3 | Topological Data Analysis (T6, Fribourg) | 74 | Seminar Human-Computer Interaction I (T3,T6, Fribourg) |
| 4 | Seminar Data Science (T6, Fribourg) | 74 | Mathematical Modeling and Linear Optimization (T5, Fribourg) |
| 5 | Computing with Words (T5,T6, Fribourg) | 74 | Fuzzy Sets and Systems I (T5,T6, Fribourg) |

### Saadet: security first, likes Bern, a bit of theory

Pool: 39 courses. Crisp method marks 2 as good, all tied; fuzzy gives 10 different scores.

| # | Fuzzy top 5 | Score | Crisp top 5 (alphabetical among ties) |
|---|---|---|---|
| 1 | Seminar Cryptography and Data Security (T2,T4, Bern) | 78 | Network Security (T1,T2, Bern) |
| 2 | Network Security (T1,T2, Bern) | 78 | Seminar Cryptography and Data Security (T2,T4, Bern) |
| 3 | Seminar Logic and Theoretical Computer Science (T4, Bern) | 70 | Modeling and Scaling of Generative AI Systems (T0,T6, Neuchâtel) |
| 4 | Distributed Algorithms (T1,T4, Bern) | 70 | User Centered Design (T0, Fribourg) |
| 5 | Seminar Software Engineering (T1, Bern) | 69 | Fabrication and Prototyping in the LearningLab (T0, Fribourg) |

### Shamu: undecided, everything medium, one favourite professor

Pool: 39 courses. Crisp method marks 0 as good, all tied; fuzzy gives 3 different scores.

| # | Fuzzy top 5 | Score | Crisp top 5 (alphabetical among ties) |
|---|---|---|---|
| 1 | Computing with Words (T5,T6, Fribourg) | 64 | Modeling and Scaling of Generative AI Systems (T0,T6, Neuchâtel) |
| 2 | Fuzzy Sets and Systems I (T5,T6, Fribourg) | 64 | User Centered Design (T0, Fribourg) |
| 3 | Seminar Life Engineering (T5,T6, Fribourg) | 64 | Fabrication and Prototyping in the LearningLab (T0, Fribourg) |
| 4 | Seminar Urban Computing (T5,T6, Fribourg) | 64 | Interdisciplinary Introduction to Legal Tech - a Practical Seminar (T0, Fribourg) |
| 5 | Seminar Computer Graphics and Geometry Processing (T3, Bern) | 60 | Entrepreneurship for Computer Scientists: From Startup Idea to Working Prototype (T0, Fribourg) |

## 4. Discrimination (200 random students)

Average number of different scores in a pool of ~39 courses: fuzzy 12.9, crisp 1.5.
Students for whom the crisp method finds no good course at all: 97 of 200 (the fuzzy method always gives a ranking).
