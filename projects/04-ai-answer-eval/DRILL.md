# Drill: 04 AI Answer Accuracy Eval

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What three things make something an eval?
   <details><summary>Answer</summary>A fixed set of inputs, a known correct output for each, and a scoring rule that turns results into a number you can compare over time.</details>

2. Why four setups instead of two?
   <details><summary>Answer</summary>To isolate causes. Raw vs raw-plus-glossary isolates written definitions. Raw vs marts isolates data modeling. Marts vs metrics isolates the layer itself.</details>

3. Headline numbers?
   <details><summary>Answer</summary>27% on raw exports, 47% with a glossary, 100% on the modeled warehouse, 100% through the metrics layer. All 95 wrong answers returned a number with no error.</details>

4. Why is "wrong number, no warning" tracked separately from errors?
   <details><summary>Answer</summary>An error gets noticed and fixed. A plausible wrong number gets used. The business risk is in the silent failures.</details>

5. How do you know why an answer was wrong?
   <details><summary>Answer</summary>Counterfactual re-runs. The model's SQL is run on copies of the data with one planted trap removed at a time. The smallest set of removed traps that makes it right is the cause.</details>

6. The metrics layer did not beat SQL on clean tables. What do you conclude?
   <details><summary>Answer</summary>On these questions the tested warehouse was what mattered. The layer's benefit here is structural (no SQL surface, loud rejection), not measured accuracy. Harder or more ambiguous questions would be needed to separate them.</details>

7. Why are five trials not five independent samples?
   <details><summary>Answer</summary>The same model with the same prompt tends to repeat the same reasoning. Zero of five on one question is one mistake observed five times, so confidence intervals on the 75 would be too narrow.</details>

8. How is model-written SQL run safely?
   <details><summary>Answer</summary>Single SELECT only, keyword blocklist, in-memory database copy, external file access disabled, and a timeout that interrupts the query.</details>

9. Biggest weaknesses of this eval?
   <details><summary>Answer</summary>One model, 15 questions, questions written by the layer's author, and all 15 questions answered in one pass per trial. A stronger model may avoid more traps on raw data.</details>

10. Why did the glossary help some questions and not others?
    <details><summary>Answer</summary>It told the model what revenue means, which fixed shipping and status mistakes. It said nothing about duplicate rows, which is a data-quality fact, so all 40 remaining failures were duplicates.</details>
