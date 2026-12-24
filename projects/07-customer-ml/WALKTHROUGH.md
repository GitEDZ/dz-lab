# Walkthrough: how the customer ML project works, start to finish

## 1. The shape of every prediction problem

Pick a date. Everything before it is what you know (features). Something after it is what you
want to predict (the label). Most mistakes in applied machine learning come from letting
information from after the date leak into the features. The whole project is organised around
not doing that.

## 2. Part A: building snapshots

`order_snapshots` creates one row per customer per month-start. For 1 September 2025, a
customer's features are counted only from orders before that day: orders in the last 30, 90
and 365 days, days since the last order, spend, how long they have been a customer, whether
they hold Plus, recent tickets. The label is whether they ordered between 1 and 30 September.
A test checks the smallest "days since last order" is at least 1, so nothing from the snapshot
day or later slipped in.

## 3. Splitting by time, not at random

The model trains on snapshots up to June 2025 and is tested on August to November. A random
split would let it train on September and be tested on August, which is predicting the past.
There is also a gap: June's labels run into July, so testing starts in August.

## 4. Three models, simplest first

- **A rule:** rank customers by how recently they ordered. No training. AUC 0.816.
- **Logistic regression:** a weighted sum of the features pushed through an S-curve to give a
  probability. AUC 0.837.
- **Gradient boosting:** many small decision trees, each correcting the previous ones. It can
  capture interactions the regression cannot. AUC 0.852.

Always report the rule. It tells you how much of the result is the model and how much is the
problem being easy.

## 5. Reading the scores

- **AUC** is the chance the model ranks a random buyer above a random non-buyer. 0.5 is a coin
  flip, 1.0 is perfect.
- **Top-decile lift** is what a marketer needs: of the 10% the model likes most, 81% ordered,
  against 32% overall.
- **Calibration** asks whether the probabilities are true. Sort customers into ten groups by
  predicted probability and compare with what happened. If the model says 36% and 35% ordered,
  you can use the numbers for planning, not only for ranking.
- **Brier score** is the average squared gap between predicted probability and outcome. Lower
  is better; 0.145 here against 0.221 for always guessing the average.

## 6. What the model learned

Permutation importance: shuffle one input column in the test set and see how much AUC falls.
Days since last order accounts for almost all of it. That is worth saying plainly to a
stakeholder: the model is mostly a refined recency rule.

## 7. Part B: an effect is not the same as a prediction

Project 01 planted a rule: a support ticket in the last 30 days adds 4 points to the monthly
chance of cancelling Plus. Comparing cancellation rates with and without a recent ticket
recovers it: +3.7 points, interval 2.5 to 4.8. Yet a model predicting who cancels reaches an
AUC of only 0.52, because most cancellations here are chance. Both statements are true. A
driver can be real and important for policy (fix the ticket experience) while individual
outcomes remain close to unpredictable.

Because we know the planted rule, we know the ceiling: the driver alone scores 0.53. The
honest model at 0.52 has nothing more to find.

## 8. The leak

Add one column, `tenure_days`, and AUC jumps to 0.99. That column in the warehouse is the
subscription's total length, computed from the cancellation date. The model simply learned
that short totals mean cancelled. It would score zero in production, where the column is
unknown for anyone still subscribed. The habit to take away: when a score is far above what
the problem should allow, look for a feature that knows the future.

## 9. Part C: segments

K-means groups customers so that those in a group are similar on recency, frequency and
spend (logged and standardised so no single measure dominates). Clustering always returns
groups, useful or not. The check here is behaviour afterwards: next-month order rates run
from 66% in the best segment to 15% in the worst.

## 10. What you would say in an interview, in 30 seconds

"I built a next-order model on monthly snapshots with a time-based split: AUC 0.85 against
0.82 for a recency rule, well calibrated, 81% precision in the top decile. On churn I
recovered a planted driver at +3.7 points against a true +4, and showed that prediction tops
out near 0.53 AUC because the outcome is mostly chance. I also added a leaky column on
purpose to show how it produces a 0.99 that would fail in production."
