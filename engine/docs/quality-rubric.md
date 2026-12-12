# Course quality rubric

Score each item from 1 to 5 after reading `course.md` for a repo. A course passes when every item scores 4 or more.

1. The problem statement is correct and plain.
2. The toy holds the core idea and nothing else.
3. No stage needs an idea that comes later.
4. No important part of the repo is missing from the concepts.
5. Each stage adds one complication, not several.
6. Ten citations picked at random point at the code they claim.

If any item scores below 4, change `src/tutor_engine/prompts/plan.md` or `src/tutor_engine/prompts/summarise.md`, run `tutor ingest` again, and rescore. Stop after three rounds and write down what still fails.
