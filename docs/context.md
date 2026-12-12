# Context from the design conversation

A new session does not see the chat where this product was designed. This file carries what that chat settled and why, so nothing has to be asked twice. Lines under "Stellar said" are his own positions. Lines under "Claude's calls" were proposed by Claude and accepted without objection, so they are open to change.

## How the idea developed, in order

1. Started as: a mobile app to browse a GitHub repo the way VS Code or Cursor does.
2. Stellar narrowed it: the point is learning. "Gaining in depth understanding interactively and easily."
3. Stellar set the bar: open any repo and understand the entire codebase from first principles, in depth, with the mastery of the person who wrote it. Personal project, paid for with his own Claude API budget of 200 USD a month.
4. Stellar asked for an interactive, predictive learning method for codebases.
5. Stellar added the limit: the learner must not be overwhelmed, and must go step by step from first principles for that specific codebase.
6. Stellar approved the design, then chose: web app first, mobile app next.
7. Stellar required Sonnet at extra effort through the API: "otherwise it's dumb".
8. Stellar asked for a striking visual design with an "MIT theme".
9. Stellar chose ultralytics as the first repo to test on.

## Stellar said

- Learning and deep understanding are the purpose. It is a tutor, not a viewer.
- Prediction is the method.
- Small steps, first principles, specific to each codebase. No overwhelm.
- Languages: Python, C++, TypeScript and JavaScript, Rust, Go, and "all of robotics".
- Backend in the cloud.
- Public repos and his own private repos.
- First version: the map, the path and predict cards. Rebuild exercises later.
- Web first, then mobile.
- Sonnet at xhigh effort.
- He wants the product to succeed, and asked for an honest answer on whether the plan reaches the goal.

## Claude's calls

- A course is built once per repo and stored; an exploring agent is only a fallback in Ask.
- "All of robotics" was read as ROS 2 support plus C. MATLAB, Simulink and firmware build systems are out of the first version.
- One Expo codebase for web and mobile, so no screen is built twice. FastAPI, Postgres, one always-on container.
- GitHub App with read-only access for sign-in and cloning.
- Haiku for summaries and grading; Sonnet for planning, writing, verifying and Ask.
- First two stages built live, the rest through the Batch API.
- Stages locked by default with "Test out". Rebuild is the finish line.
- 300,000-line cap; mastery means correct on two separate days; review gap doubles and resets on a miss.
- "MIT theme" was read as cardinal red, silver grey and black on a lab-notebook grid, with no MIT name or logo.
- The course engine is built and judged from the command line before any app screen exists, because course quality is the biggest risk.

## The honest assessment given to Stellar

The approach is sound, but one thing is unproven: whether Claude's ordering of concepts is good enough to carry a learner to author-level mastery on a real repo. Plan 1 exists to test exactly that for a few dollars. Nothing after plan 1 should be built until Stellar has read a generated course and scored it.

Two things the code alone cannot give, which is why later plans mine history and force active recall:

- The author's reasoning lives in commits, pull requests, issues and docs.
- Reading explanations does not produce mastery; predicting, being wrong, and meeting the idea again does.

## Ideas raised and not yet in a plan

- Symbol-first navigation: tap an identifier for its definition and references in a bottom sheet.
- A pinned header showing the current class or function while scrolling, with an edge scrubber as a minimap.
- A history scrubber to slide through a file's commits; long-press for blame.
- Voice comments and questions.
- A domain-detour lesson when a repo assumes outside knowledge.
- Confidence tagging on every answer, so confident misses return first.
- Running code in a sandbox for real traces in place of simulated ones (third version).

## How Stellar likes to work

- Direct, honest assessments. No hedging and no repeated caveats.
- Taught from first principles with diagrams and visuals: geometric intuition, derivation, worked example.
- TypeScript with functional components; no emojis; no unnecessary comments.
- Background: AI and ML engineer with agentic-systems experience, now a robotics master's student. Comfortable with Python, FastAPI, React Native through Expo, and the Anthropic API.
- He develops from an iPad as a thin client to a Linux machine, and tests React Native through Expo QR with no simulator. Web first suits that setup.

## Product facts checked on 2026-12-12

- Existing apps: GitHub's mobile app browses files and reviews pull requests; Working Copy and Codiscover clone and browse repos. None teach a codebase.
- Claude API prices per million tokens: Sonnet 5.5 at 2 USD in and 10 USD out; Haiku 5.5 at 0.10 and 0.50 for prompts up to 100,000 tokens, 0.50 and 2.50 above; Batch API half price; Sonnet cache reads 0.10.
- Effort is set with `output_config.effort`; levels are low, medium, high, xhigh, max; Sonnet 5.5 defaults to high.

Check these again before relying on them.
