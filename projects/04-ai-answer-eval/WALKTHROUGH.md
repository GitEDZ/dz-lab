# Walkthrough: how the eval works, start to finish

## 1. What an eval is

An eval is a test for an AI system: a fixed set of questions, a known right answer for each,
and a scoring rule. You run the system, score it, and get a number you can compare across
versions. Without one, "the AI seems to work" is an opinion.

## 2. The questions and the answer key

`questions.yml` holds 15 questions in the words a VP would use ("What was revenue in 2025?").
Each has `gold_sql`, a query on the tested warehouse that produces the right answer. The
answer key is trusted for two reasons: the warehouse is tested against truths planted in the
data (projects 01 and 02), and a test here proves every question can also be answered through
the metrics layer with the same result.

## 3. The four setups

The model and the questions stay the same. Only what the model is given changes:

1. **raw_sql:** the raw export tables and their columns. This is "point the AI at the data".
2. **raw_sql_glossary:** the same, plus business definitions written in words.
3. **marts_sql:** the cleaned warehouse tables with column notes and the same definitions.
4. **metrics:** no tables at all. A list of metrics and dimensions, and a request format.

Changing one thing at a time is what lets you say which thing mattered.

## 4. Collecting answers

`ai_eval.py prompts` writes the four prompts. Each trial, a fresh model session reads one
prompt and writes a JSON file of 15 answers: SQL for the first three setups, a metrics request
for the fourth. Prompts and answers are both saved in the repo, so anyone can re-score them.

## 5. Scoring

For each answer the scorer runs it and compares the first row with the answer key:

- SQL from the model is untrusted, so it runs in a sandbox: one SELECT statement only, an
  in-memory copy of the data, file access switched off, and a time limit.
- A metrics request goes through the layer from project 03, which may reject it.
- Each answer lands in one of three buckets: **correct**, **wrong** (ran fine, wrong number),
  or **failed loudly** (error or rejected).

The split between the last two is the point. A loud failure costs a minute. A wrong number
that looks fine gets pasted into a board deck.

## 6. Explaining the failures

Project 01 planted four traps in the raw data. For each wrong answer, the scorer re-runs the
model's own SQL on copies of the data with traps removed, one at a time and then in
combinations: duplicates removed, only completed orders, shipping zeroed, old prices restored.
The smallest set of fixes that makes the answer right is the cause. If nothing does, it is
logged as wrong logic. Tests confirm this labels known-bad queries correctly.

## 7. What the numbers say

Raw data: 27%. Adding definitions in words: 47%. Clean warehouse: 100%. Metrics layer: 100%.
The glossary fixed what a glossary can fix (what revenue means) and nothing else (the export
repeats rows). The honest reading is that data modeling, not prompt wording, decided accuracy
here, and that the metrics layer tied with SQL on clean tables.

## 8. What you would say in an interview, in 30 seconds

"I built an eval that asks the same 15 business questions under four setups and grades every
answer against a verified key. On raw exports the model was right 27% of the time and every
wrong answer was a plausible number with no error. A glossary got it to 47%. A tested
warehouse got it to 100%, with or without a metrics layer on top. I can also show why each
answer failed, because the grader re-runs the model's SQL with each data trap removed."
