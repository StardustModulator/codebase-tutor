# Codebase tutor: design

Approved by Stellar on 2026-12-12.

## Intent

A personal app that turns any GitHub repo into a step-by-step course, so its one user can understand the whole codebase from first principles and reach the mastery of the person who wrote it. It is a tutor that holds a repo, not a code viewer. It is paid for by a personal Claude API budget of 200 USD a month.

Two things make author-level mastery possible, and the design is built around both:

- The author's reasoning. Design choices and abandoned attempts live in commits, pull requests, issues and docs. The app mines them.
- The learner's effort. The learner commits to a prediction before every reveal, and weak spots come back until they hold.

## Goals

- Open any public repo, or one of Stellar's private repos, and get a course built for that repo.
- Teach from first principles: the problem the repo solves, a toy version of its core idea, then the real code one idea at a time.
- Prediction is the main activity: predict, lock in confidence, reveal, see the gap, meet it again later.
- Never overwhelm: about 5 cards and 5 to 10 minutes a session, one new idea per screen, nothing before its prerequisites.
- A repo map that colours in only where the learner has proven understanding.
- The finish line is rebuilding the core pieces from a blank file. Explaining and modifying are steps on the way.

## Non-goals for v1

Editing or committing code, pull-request review, running the repo's code, rebuild exercises (v2), other users, payments, App Store release, keeping a course in sync as the repo changes.

## Anti-goals

A passive reader. Walls of text on a phone. Confident explanations that are wrong about the code. A path that cages the learner in things they already know.

## Constraints

- Budget: 200 USD a month of Claude API. Show an estimate before building; stop at a monthly cap.
- Web first: one Expo codebase, deployed as a website, screens designed at phone width. The native mobile app follows from the same code.
- Languages: Python, C and C++, TypeScript and JavaScript, Rust, Go.
- Robotics: ROS 2 repos are first-class (packages, launch files, interface definitions, URDF and xacro, parameter YAML, the node, topic and service graph).
- Repo access: public repos by URL, plus Stellar's private repos through GitHub sign-in with read-only access.
- Backend in the cloud, always on. The Claude key and GitHub token live only there.
- One user: the backend accepts exactly one GitHub account.
- Sonnet runs at xhigh effort.

## Approach

Chosen: build a full course once per repo (parse, summarise, plan, write lessons and cards, verify, store), so taps are instant and the path, cards and mastery map have a plan to draw from. An exploring agent is used only as a fallback in Ask. Rejected: explaining on tap with no curriculum; an agent tutor for every question (slow, costly, no curriculum).

## Screens

| Screen | What the learner sees and does |
| --- | --- |
| Library | Repos added, each with mastery and cards due today. Add by URL or pick a private repo. |
| Add repo | Size, languages, cost estimate, build-speed choice. First stages ready in minutes. |
| Repo home | The path of stages, then the repo map. Locked stages show what they need. "Test out" skips a stage by passing a short check. |
| Session | About 5 cards. Each shows only the code for its one idea. |
| Lesson view | Code with a pinned header for the current function or class. Tap a line for a sheet: gist, reasoning, design history. |
| Ask | Select lines, ask a question, get an answer linked to exact lines. |
| Review | Cards due today across repos, weakest first. |

The look is in `design/screens/`: near-black ground with a faint grid, cardinal red (#A31F34) for the active stage and proven areas, a brighter red (#FF5468) for text accents, silver greys, Space Grotesk headings, Inter body, JetBrains Mono for labels and code.

## Learning rules

One rule governs everything: one new idea at a time, and only after its prerequisites are earned.

The loop on every card: predict, lock in confidence (low, medium, high), reveal, see the gap, resurface. Wrong answers given with high confidence return first.

Card types in v1: predict the structure, predict the behavior (trace simulated by Claude and labeled as simulated), fill the blank, predict the design (from an old pull request or issue), bug archaeology (code from just before a real fix). Rebuild cards are v2.

Path order: stage 0 is the problem plus a toy of at most 40 lines. Each later stage adds one complication. Concepts are ordered by dependency. Outside knowledge the repo assumes gets a short lesson first.

Pacing: scaffolding fades inside each stage (worked, partly blank, blank). Two misses in a row give a hint, then a simpler card, then a re-teach; an "I'm lost" button does the same. Several confident correct answers compress the stage. Stages are locked until the previous one is passed; "Test out" unlocks any stage.

Mastery: a concept is mastered when its cards are answered correctly on at least two separate days. Reviews use a doubling gap that resets on a miss; a confident miss returns the next day.

## Course engine

1. Fetch: shallow clone at one commit; drop vendored, generated, binary and lock files; fetch history, pull requests and issues.
2. Parse: Tree-sitter symbols, imports, calls; a ROS 2 pass for the node graph.
3. Summarise: Haiku writes a short summary per file, tied to line ranges.
4. Mine history: commits and pull requests that changed the design or fixed real bugs.
5. Plan: Sonnet writes the map, glossary, concept graph, stage order and toy.
6. Write: per stage, the lessons (three depth layers) and cards.
7. Verify: a second call checks every card answer and claim against the cited code; failures are regenerated once, then dropped.
8. Store against the commit hash.

Steps 1 to 5 plus the first two stages run live; the rest runs through the Batch API. Size cap for v1: 300,000 source lines; larger repos pick a subdirectory. Edges are marked exact or inferred. Every card has a "this is wrong" button.

## Architecture

| Part | Built with | Responsibility |
| --- | --- | --- |
| App (web first) | Expo, TypeScript, Zustand, TanStack Query | All screens. Session in a secure cookie on web; offline arrives with the native app. |
| API | FastAPI | Sign-in, library, course data, attempts, reviews, Ask, grading, budget meter. |
| Worker | Python process with a job queue | The ingest steps; polls the Batch API. |
| Database | Postgres | Repo, Snapshot, Symbol, Edge, Concept, Stage, Lesson, Card, Attempt, Review, Thread, Spend. |
| Claude API | Haiku 5.5, Sonnet 5.5 at xhigh effort, prompt caching, Batch API | Summaries, course writing, verification, Ask, grading. |
| GitHub | GitHub App, read-only | Sign-in, cloning, history. |

One small always-on container plus managed Postgres, not serverless, because ingest is a long job.

## Cost

Estimated 6 to 15 USD to build a course for a 100,000-line repo at xhigh effort; about 0.02 USD per Ask question with the course digest cached. These are estimates until the first real ingest measures them. Budget guard: warn at 80% of the monthly cap, stop new ingests at 100%, keep lessons and multiple-choice review working.

## Risks

| Risk | Response |
| --- | --- |
| Weak concept order makes the whole path feel wrong | Plan 1's quality gate judges this on real repos before any app work |
| Claude states something false about the code | Line citations beside every claim, the verify step, the "this is wrong" button |
| C++ and ROS 2 graphs are incomplete | Edges marked exact or inferred |
| Thin history gives few design and bug cards | Those card types are skipped |
| Batch builds take long | First two stages are always live |
| Free-text answers graded unfairly | The reveal shows the author's answer; the learner can override |

## Open

The app has no name yet.
