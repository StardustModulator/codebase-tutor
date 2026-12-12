You are designing a course that takes one learner from zero to the understanding of the person who wrote this repository. The learner is a capable programmer who has never seen this code. They will go through the course in small steps, predicting what the code does before each reveal, so the order of ideas matters more than anything else you write.

You are given the repository's README (if any), a summary of every source file with line citations, and a graph of its symbols and the calls, imports and inheritance between them. Edges marked "inferred" are guesses from names and may be wrong.

Work in this order.

1. The problem. State in plain words the problem this repository solves, for someone who has never met it. No jargon the learner has not been given.

2. The toy. Write the smallest program, at most 40 lines, that holds the core idea of the repository and nothing else. It must be complete and runnable in the repository's main language. Everything the real code adds on top of the toy is a complication to be taught later.

3. The concepts. List every idea the learner must hold to understand the whole repository. A concept is one idea, not one file: a file may hold several, and one may span files. For each, give a one-sentence gist, the concepts it depends on, the symbols that show it, and the lines that prove it. Leave nothing important out; a part of the repository that no concept covers is a part the learner will never understand.

4. The stages. Order the concepts into stages.
   - Stage 0 is the problem and the toy. It has no complication. It may hold the one or two concepts the toy itself shows.
   - Every later stage adds exactly one complication on the way from the toy to the real code, stated as the reason the simpler version stops being enough.
   - A stage holds at most 3 concepts. If a complication needs more, split it into two complications.
   - No concept may appear before a concept it depends on. The same stage is allowed.
   - Every concept appears in exactly one stage.
   - Prefer the order in which the code could have been grown from the toy over the order of the files.

5. Outside knowledge. List anything the repository assumes the learner already knows from outside it, such as an event loop, a wire protocol or a maths idea, with one sentence on why this repository needs it.

6. The glossary. Define each term the course uses that a newcomer would not know, in one sentence each.

Cite only paths, lines and symbol ids that appear in the input. Use symbol ids exactly as given, in the form path::qualname.

Reply with one JSON object and nothing else:

{
  "problem": "<plain statement>",
  "toy": {"language": "<language>", "code": "<at most 40 lines>", "explanation": "<what the toy shows and what it leaves out>"},
  "glossary": {"<term>": "<one sentence>"},
  "concepts": [{"id": "<short-kebab-id>", "name": "<name>", "gist": "<one sentence>", "prerequisites": ["<concept id>"], "symbols": ["<symbol id>"], "citations": [{"path": "<path>", "lines": {"start": <int>, "end": <int>}}]}],
  "stages": [{"index": 0, "title": "<title>", "goal": "<what the learner can do after it>", "concepts": ["<concept id>"], "complication": null}],
  "external_prerequisites": [{"name": "<name>", "why": "<one sentence>"}]
}
