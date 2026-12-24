# Walkthrough: how the experimentation kit works, start to finish

## 1. The question an A/B test answers

You changed something for half your customers. Their numbers differ from the other half. Is
that the change, or luck? Everything in `experiment_kit.py` is a way to answer that honestly.

## 2. Before the test: how many customers do you need?

`sample_size_per_arm` answers it. Three inputs matter: how noisy the metric is (standard
deviation), how small an effect you want to catch, and how sure you want to be. Halving the
effect you want to detect needs four times the customers. `minimum_detectable_lift` turns it
around: given the customers you have, what is the smallest lift you would catch 80% of the
time? If the business only cares about a 2% lift and the test can only detect 6%, do not run it.

## 3. First check after the test: was the split fair?

`srm_pvalue` compares the group sizes with the 50/50 you intended. A tiny p-value means the
assignment is broken (a bug, a filter, bots), and no result from that test can be trusted.
Always check this before looking at the outcome.

## 4. The estimate

`compare_means` takes the two groups and returns the difference, its standard error, a 95%
interval and a p-value. The standard error is the usual one for two independent means. The
interval is the honest answer: "the lift is somewhere between 0.4% and 9.0%". The p-value is
how often a gap this large would appear if the change did nothing.

## 5. CUPED: same answer, less noise

Customers differ a lot. Heavy buyers were heavy buyers before the test too. `cuped_adjust`
uses each customer's orders from before the test to subtract the part of their in-test
behaviour that was predictable anyway:

    adjusted = orders_during_test - theta * (orders_before - average_orders_before)

Since the "before" period cannot be affected by the treatment, this removes noise without
moving the effect. The noise falls by the squared correlation between before and during. At
Fernwood that correlation is 0.49, so variance drops about 24% and the interval tightens.

## 6. Peeking, and how to do it safely

If you check results every week and stop the first time p < 0.05, you get several chances to
be fooled by luck. The simulation shows a 12% false-alarm rate instead of 5% with five looks.
`obf_boundaries` fixes it: early looks need overwhelming evidence (z above 4.6 at the first of
five looks), and the final look needs only slightly more than a normal test (2.04 instead of
1.96). The function finds these thresholds by simulating 400,000 no-effect experiments and
picking the level that is crossed 5% of the time in total.

## 7. How we know the tools are right

`simulate.py` creates thousands of fake experiments where the true lift is set by us. If the
tools are right, then with no real effect about 5% of tests are "significant", and 95%
intervals contain the truth about 95% of the time. They do: 4.3% and 94.4%. This is the same
idea as the rest of the repo. Check the method where the answer is known before trusting it
where the answer is not.

## 8. Reading the Fernwood result

The plain estimate was 4.7%, well under the true 8%. That is not a bug, it is what one noisy
sample looks like, and its interval still contains 8%. CUPED moved the estimate to 6.7% and
shrank the interval. Neither method would have told you "exactly 8%". The right summary for a
decision-maker is the interval, not the point.

## 9. What you would say in an interview, in 30 seconds

"I wrote sample-size, significance, CUPED and sequential-testing functions from scratch and
validated them on thousands of simulated experiments with a known effect: false positives at
4 to 5%, interval coverage at 94 to 95%, and peeking shown to inflate false positives to 12%
until O'Brien-Fleming boundaries bring it back. On a test with a known 8% lift, CUPED gave
6.7% with a 12% tighter interval than the plain 4.7%."
