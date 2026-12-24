# 05 Experimentation

A/B testing tools written from first principles, then checked against 6,000 simulated
experiments where the true answer is known, then used on Fernwood's free-shipping test.

## Result: do the tools behave?

2,000 simulated experiments per row, 4,800 customers per arm.

| Check | Target | Plain test | With CUPED |
|---|---|---|---|
| No real effect: how often we wrongly call a winner | 5% | 4.3% | 4.6% |
| 95% interval contains the truth (8% lift) | 95% | 94.4% | 94.1% |
| Real 8% lift: how often we detect it (power) | higher is better | 96.0% | 98.4% |
| Width of the 95% interval | narrower is better | 8.4 points | 7.7 points |

| Peeking at results 5 times, no real effect | Wrongly call a winner |
|---|---|
| Stop the first time p < 0.05 | 12.2% |
| O'Brien-Fleming boundaries | 4.3% |

Peeking without correction more than doubles the false-alarm rate. The boundaries, computed
here by simulation, match the published values (final-look z of 2.04).

## Result: Fernwood's free-shipping test

Planted truth: +8% orders per customer.

| Method | Estimated lift | 95% interval | p-value |
|---|---|---|---|
| Plain difference in means | +4.7% | +0.4% to +9.0% | 0.032 |
| CUPED (adjusts for orders in the 2 months before) | +6.7% | +2.9% to +10.5% | 0.0005 |

Both intervals contain the true 8%. CUPED lands closer and is 12% narrower. Other checks: the
split was 4,866 vs 4,761 (sample-ratio p = 0.28, fine). A test this size can reliably detect a
5.9% lift, or 5.2% with CUPED. Detecting 8% needed about 2,630 customers per arm, or about
2,000 with CUPED.

## Run

```bash
uv run python projects/05-experimentation/simulate.py     # about 15 seconds
uv run pytest projects/05-experimentation
```
