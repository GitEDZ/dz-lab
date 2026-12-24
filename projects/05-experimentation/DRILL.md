# Drill: 05 Experimentation

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What does a p-value of 0.03 mean, precisely?
   <details><summary>Answer</summary>If the change truly did nothing, a difference at least this large would show up about 3% of the time. It is not the probability the change works.</details>

2. What does a 95% confidence interval promise?
   <details><summary>Answer</summary>If you repeated the experiment many times, about 95% of the intervals would contain the true effect. Any single interval either does or does not.</details>

3. What are power and MDE?
   <details><summary>Answer</summary>Power is the chance of detecting an effect that really exists (commonly 80%). MDE is the smallest effect the test can detect at that power, given its size and noise.</details>

4. You want to detect half the lift. How much more sample do you need?
   <details><summary>Answer</summary>Four times. Sample size scales with one over the effect squared.</details>

5. What is SRM and why check it first?
   <details><summary>Answer</summary>Sample ratio mismatch: group sizes differ from the intended split more than chance allows. It means assignment or logging is broken, so the comparison is not valid.</details>

6. Explain CUPED in two sentences.
   <details><summary>Answer</summary>Use each customer's pre-test value of the metric to subtract the predictable part of their in-test value. The effect is unchanged because pre-test data cannot be affected by treatment, and variance falls by the squared correlation.</details>

7. Why must the CUPED covariate come from before the test?
   <details><summary>Answer</summary>Anything measured during the test can be changed by the treatment, and adjusting for it would remove part of the real effect.</details>

8. Why is stopping at the first p < 0.05 a problem, and what is the fix?
   <details><summary>Answer</summary>Each look is another chance for noise to cross the line; five looks gave 12% false positives here. Use sequential boundaries such as O'Brien-Fleming, which demand more evidence at early looks.</details>

9. The true lift was 8% and the plain estimate was 4.7%. Is the test wrong?
   <details><summary>Answer</summary>No. The interval, 0.4% to 9.0%, contains 8%. A single estimate is a noisy draw around the truth.</details>

10. How did you validate the functions themselves?
    <details><summary>Answer</summary>Simulation with known truth: false-positive rate near 5% under no effect, interval coverage near 95%, boundaries matching published O'Brien-Fleming values, and variance reduction matching one minus correlation squared.</details>
