# Roadmap

Six plans, each ending in something usable. Each plan is written only after the previous one lands, because what it teaches changes the next.

| Plan | Delivers | Done when | Status |
| --- | --- | --- | --- |
| 1. Course engine | Command line that turns a Python repo into a course plan | Stellar reads the courses for real repos and judges the concept order sound | Tasks 1 to 7 done; task 8 (quality gate) open |
| 2. API and web reader | FastAPI, Postgres, GitHub sign-in, Expo web app with Library, Add repo, Repo home, Lesson view | A repo added in the browser can be read stage by stage on a phone-width screen | Not written |
| 3. Predict loop | Card writing and verification, Session, confidence, pacing rules, Review, mastery map | A full session of 5 cards runs, and missed cards return on schedule | Not written |
| 4. Ask and history | Ask with agent fallback, history mining, predict-the-design and bug-archaeology cards | A question on selected lines returns an answer with line links | Not written |
| 5. Languages and scale | C, C++, TypeScript, Rust, Go, the ROS 2 pass, private repos, batch builds, budget guard | A ROS 2 repo builds a course with a node and topic map | Not written |
| 6. Mobile app | Native build from the same Expo code, secure storage, offline lessons and review | The app runs installed on the phone and works without a connection | Not written |

## Plan 1, task 8: the quality gate

1. Run `tutor estimate` then `tutor ingest` on the chosen repos with the real key.
2. Record in `engine/docs/quality-notes.md` for each run: repo, lines, estimate, actual spend, wall time, skipped files.
3. Stellar reads each `course.md` and scores it against `engine/docs/quality-rubric.md`.
4. If any item scores below 4, change `engine/src/tutor_engine/prompts/plan.md` or `summarise.md`, rerun, rescore. Stop after three rounds and record what still fails.
5. Write plan 2 using the measured cost per line and what the rubric showed about concept ordering.
