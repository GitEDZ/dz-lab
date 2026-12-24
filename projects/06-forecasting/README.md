# 06 Forecasting

Forecast Fernwood's daily revenue 28 days ahead, and prove how good the forecast is by
replaying 2025: stand at a past date, forecast with only what was known then, compare with
what happened. 13 forecasts, each 28 days.

## Result

| Model | Error (share of actual revenue) | Bias |
|---|---|---|
| Naive: tomorrow equals today | 10.8% | -4.1% |
| Seasonal naive: same as last week | 10.0% | -3.8% |
| Gradient-boosted trees | 8.4% | -3.2% |
| **Trend + calendar regression** | **5.9%** | **+1.8%** |

- The simple, explainable regression won, and it won 12 of the 13 forecast windows against
  the tree model. Every other model runs low because the business is growing and they cannot
  project a trend forward.
- Its 80% prediction interval contained the actual value on 78% of days.
- Its coefficients read the planted seasonality back out of the data:

| Effect | Planted | Recovered |
|---|---|---|
| Weekend vs weekday | 1.20x | 1.19x |
| November | 1.15x | 1.14x |
| December | 1.40x | 1.41x |

## Honest notes

- The first version of the regression used the wrong trend shape and came out 36% too low. The
  bias column caught it. The story is in the walkthrough.
- The trend shape and the interval window were chosen while looking at this same backtest, so
  5.9% is somewhat optimistic. A clean test would hold out later data that played no part in
  those choices.
- Two years of data means December has been seen once. The December number is one observation.

## Run

```bash
uv run python projects/06-forecasting/forecasting.py
uv run pytest projects/06-forecasting
```
