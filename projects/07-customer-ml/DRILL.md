# Drill: 07 Customer ML

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What is a snapshot dataset?
   <details><summary>Answer</summary>One row per entity per reference date, with features computed only from before the date and a label from after it.</details>

2. Why split by time and leave a gap?
   <details><summary>Answer</summary>Random splits let the model train on later periods than it is tested on. The gap stops training labels (which look 30 days ahead) from overlapping the test period.</details>

3. What does AUC 0.85 mean in plain words?
   <details><summary>Answer</summary>Pick one customer who ordered and one who did not; the model scores the buyer higher 85% of the time.</details>

4. Why report a recency rule next to the model?
   <details><summary>Answer</summary>It shows how much of the score is the problem being easy. Here the rule gets 0.816, so the model adds 0.036.</details>

5. What is calibration, and why does it matter beyond AUC?
   <details><summary>Answer</summary>Predicted probabilities match observed frequencies. AUC only measures ranking; calibration lets you use the numbers for forecasting volume or expected value.</details>

6. How does permutation importance work?
   <details><summary>Answer</summary>Shuffle one feature in the test set, re-score, and measure the drop in the metric. A big drop means the model relied on that feature.</details>

7. The ticket effect is real, yet the churn model has AUC 0.52. Explain.
   <details><summary>Answer</summary>A recent ticket raises cancellation from 5.5% to 9.2%, but most cancellations happen at random and most ticket-holders stay. A real average effect does not make individuals predictable.</details>

8. How did you know 0.53 was the ceiling?
   <details><summary>Answer</summary>The data generator's rule is known: only the recent-ticket flag changes the cancellation chance. Scoring that flag alone gives 0.53, so no model can do meaningfully better.</details>

9. What was the leak and how would you spot one in real work?
   <details><summary>Answer</summary>A tenure column computed from the end date. Signs: a score far above what the problem should allow, one feature dominating importance, and a column whose value is only known after the outcome.</details>

10. Clustering always returns clusters. How did you check these were useful?
    <details><summary>Answer</summary>By looking at what each segment did in the following 30 days, data the clustering never saw. Order rates ranged from 66% to 15%.</details>
