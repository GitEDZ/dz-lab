# 07 Customer ML

Three pieces of customer modelling on Fernwood data, each with a check that keeps it honest.

## A. Who will order in the next 30 days?

Trained on monthly snapshots through June 2025, tested on August to November 2025
(63,451 customer-months the model never saw). 32% of customers order in a given 30 days.

| Model | AUC | Top 10% scored: share who ordered | Lift over average |
|---|---|---|---|
| Rule: most recent buyers first | 0.816 | 67% | 2.1x |
| Logistic regression | 0.837 | 79% | 2.5x |
| Gradient boosting | 0.852 | 81% | 2.5x |

- **Calibrated:** when the model says 83%, 81% ordered; when it says 3%, 3% ordered. The
  largest gap across ten groups is about 3 points.
- **What drives it:** days since last order, by a wide margin. Shuffling that one input drops
  AUC by 0.22; the next largest (orders in the last year) drops it by 0.02.
- **The honest framing:** a one-line rule gets 0.816. The model's real gain is 0.036 of AUC
  and 14 points of precision in the top decile, plus probabilities you can plan with.

## B. Why do Plus members cancel?

| Measure | Value |
|---|---|
| Cancellation within 30 days, no recent support ticket | 5.5% |
| Cancellation within 30 days, ticket in the last 30 days | 9.2% |
| Estimated effect of a recent ticket | +3.7 points (95% interval 2.5 to 4.8) |
| Effect planted in the data | +4.0 points |

The driver is recovered. But can you *predict* who cancels?

| Model | AUC |
|---|---|
| The planted driver alone | 0.53 |
| Gradient boosting, honest features | 0.52 |
| Gradient boosting, plus one leaky column | 0.99 |

On this data cancellation is mostly chance, so about 0.53 is the ceiling and the honest model
sits at it. The 0.99 comes from one innocent-looking column, `tenure_days`, which the
warehouse computes using the cancellation date. It looks like a triumph and it is useless,
because that column does not exist until the customer has already left.

## C. Segments

K-means on recency, frequency and spend (4 groups), as of 1 September 2025, then checked
against what each group did next.

| Segment | Customers | Days since last order | Orders last year | Ordered in next 30 days |
|---|---|---|---|---|
| Frequent and recent | 3,200 | 13 | 16.7 | 66% |
| Recent, light | 2,609 | 14 | 4.5 | 49% |
| Cooling off | 3,800 | 95 | 6.3 | 22% |
| Drifted away | 3,044 | 142 | 1.6 | 15% |

Segment names are mine. The check that matters is the last column: the groups behave
differently afterwards, so the segmentation carries information.

## Run

```bash
uv run python projects/07-customer-ml/customer_ml.py
uv run pytest projects/07-customer-ml
```
