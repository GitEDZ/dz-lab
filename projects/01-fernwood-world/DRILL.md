# Drill: 01 Fernwood World

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. Why generate data instead of using a public dataset?
   <details><summary>Answer</summary>Public data has no known right answer. With planted truths every analysis can be graded, and you can explain exactly why it missed.</details>

2. Why does dividing total spend by total signups recover the CAC?
   <details><summary>Answer</summary>Signups are drawn from Poisson(spend / CAC). Over many days the expected signups equal total spend / CAC, so spend / signups converges to CAC.</details>

3. What is a seed, and what does the determinism test protect?
   <details><summary>Answer</summary>The seed fixes the random number stream, so the same seed gives identical data. The test guarantees anyone who clones the repo gets the same numbers as the README.</details>

4. Why lognormal for each customer's buying rate?
   <details><summary>Answer</summary>Rates must be positive and real customer value is right-skewed: a few heavy buyers, many light ones. Lognormal gives both.</details>

5. The planted lift is 8% but the estimate is 6.7%. Is the simulation broken?
   <details><summary>Answer</summary>No. The 95% CI (2.9% to 10.5%) contains 8%. High variance in buying rates makes single estimates noisy. A broken sim would put the truth outside the CI repeatedly across seeds.</details>

6. Name the two data traps and the query mistake each one punishes.
   <details><summary>Answer</summary>Duplicate rows in the orders export punish counting rows instead of distinct order IDs. Current-price-only products punish computing revenue from the product table instead of the price on the order line.</details>

7. How did you test the ticket-churn effect without knowing each customer's hazard?
   <details><summary>Answer</summary>Compared the share of cancelled subscriptions with a ticket in the prior 30 days against a placebo: the same subscriptions at day 45. Churners had a ticket far more often.</details>

8. Why are experiment assignments made only on day one of the test?
   <details><summary>Answer</summary>Assigning once, by coin flip, to everyone active at the start keeps the groups comparable. Customers who sign up mid-test are not in it, which avoids mixing tenure into the comparison.</details>

9. What would make this simulation unrealistic in a way that matters?
   <details><summary>Answer</summary>Effects are constant and independent (no interaction between season and Plus, no carryover after the test, no price sensitivity). Real effects vary by customer and time. That is fine for grading, but results here are a floor on real-world difficulty.</details>

10. Where does the answer key live, and what reads it?
    <details><summary>Answer</summary>`data/raw/truths.json`, written from the `Truths` dataclass. The tests read it, and later projects grade their results against it.</details>
