# 04 AI Answer Accuracy Eval

**Question:** when an AI answers business questions from company data, what actually makes the
answers right?

The same 15 questions went to the same model under four setups. Every answer was executed and
checked against an answer key.

## Result

Model: Claude Haiku 5.5. 15 questions x 5 trials per setup = 75 graded answers each.

| Setup | What the model was given | Correct | Wrong number, no warning | Failed loudly |
|---|---|---|---|---|
| raw_sql | Raw exports and their schema; writes SQL | 20/75 (27%) | 55 | 0 |
| raw_sql_glossary | Same, plus business definitions in plain words | 35/75 (47%) | 40 | 0 |
| marts_sql | The cleaned, documented warehouse from project 02; writes SQL | 75/75 (100%) | 0 | 0 |
| metrics | The metrics layer from project 03; picks metrics, writes no SQL | 75/75 (100%) | 0 | 0 |

Three findings:

1. **Every wrong answer looked fine.** All 95 failures ran without error and returned a
   plausible number. For "What was revenue in 2025?" the raw setup answered $24.35M. The right
   answer is $24.18M. Nothing on screen tells you which one you got.
2. **Writing the definitions down fixed the definition mistakes and none of the data ones.**
   With a glossary the model stopped counting shipping as revenue, but all 40 remaining
   failures had one cause: duplicate rows in the export, which no glossary mentions.
3. **The clean warehouse did the heavy lifting.** SQL on the modeled tables scored 100%, the
   same as the metrics layer. On these questions the layer did not add accuracy on top of a
   clean, documented warehouse. What it adds is structural: the model cannot write SQL at all,
   and a bad request is rejected with a reason (tested in project 03) instead of returning a
   number. This eval did not measure that as accuracy, and harder questions would be needed to
   separate the two.

Full tables: [results/RESULTS.md](results/RESULTS.md).

## Why answers were wrong

Each wrong answer from the raw setups was re-run on copies of the data with one planted trap
removed. If the answer becomes right when the duplicates are removed, the duplicates were the
cause. This is automatic (`Scorer.explain`).

| Setup | Cause | Count |
|---|---|---|
| raw_sql | Duplicate rows counted and shipping counted as revenue | 20 |
| raw_sql | Duplicate rows counted | 20 |
| raw_sql | Shipping counted as revenue | 8 |
| raw_sql | Wrong logic or definition (no single trap explains it) | 7 |
| raw_sql_glossary | Duplicate rows counted | 40 |

## Run it

```bash
uv run python projects/04-ai-answer-eval/ai_eval.py prompts   # regenerate the four prompts
uv run python projects/04-ai-answer-eval/ai_eval.py score     # grade responses/, write results/
uv run pytest projects/04-ai-answer-eval                      # prove the grader is right
```

To test another model with an API key [UNRUN: no API key was available when this was built]:
`uv run --with anthropic python projects/04-ai-answer-eval/ai_eval.py run --model <model-id>`

## How the answers were collected, and the limits

- The prompts in `prompts/` are exactly what the model saw. The answers in `responses/` are
  exactly what it wrote. Scoring is deterministic and re-runs from those files.
- Each trial was a fresh Claude Haiku 5.5 session started through Claude's agent tool, which
  read one prompt file and wrote one answer file, all 15 questions in one pass. It was told not
  to run queries, and the tool logs show only the file read and the file write. The exact model
  ID was not recorded.
- Trials are not independent samples. The model tends to repeat the same mistake, so 0 of 5 on a
  question is one mistake seen five times. Read the per-question table, not just the totals.
- One model, 15 questions, written by the same person who built the warehouse. A second author
  and a stronger model are the obvious next tests. A stronger model would likely avoid some
  traps in the raw setups; that is untested here.
- An answer counts as correct within 0.1% of the answer key.
