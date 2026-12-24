# Walkthrough: how the forecasting project works, start to finish

## 1. The job

Finance wants next month's daily revenue. The work is not picking a clever model. It is
proving how wrong the forecast is likely to be before anyone relies on it.

## 2. Baselines come first

Two forecasts need no modeling at all. **Naive:** every future day equals the last day seen.
**Seasonal naive:** each future day equals the same weekday last week. If a model cannot beat
these, it is adding complexity and nothing else. Here they miss by about 10%.

## 3. The backtest

You cannot judge a forecast on data the model has already seen. So `backtest()` replays
history. It stands at 1 January 2025, hands the model only the days before that, asks for 28
days, and scores them against what happened. Then it moves forward 28 days and repeats, 13
times across 2025. A test (`test_models_cannot_see_the_future`) multiplies everything after
the cutoff by 100 and checks the forecasts do not move.

## 4. Two numbers per model

- **Error (WAPE):** total absolute miss divided by total actual revenue. "Off by 5.9% of
  revenue" is something a finance lead understands.
- **Bias:** total signed miss divided by total actual. Error says how far off; bias says in
  which direction. A model that is always 4% low is a different problem from one that is
  sometimes high and sometimes low.

## 5. The regression model

`calendar_regression` fits a straight least-squares regression to the logarithm of revenue,
with three kinds of inputs: where we are in time (trend), which weekday it is, and whether it
is November or December. Working in logs makes the effects multiply. A December coefficient of
0.34 means December is e^0.34 = 1.41 times a normal month. That is why you can read the
model's coefficients as business statements.

## 6. The mistake, and how it was caught

The first trend was a curve (time and time squared) on log revenue. The company started with
zero customers, so early revenue was tiny and its log was very negative. The curve bent to fit
that steep start and then pointed downward. Backtest bias was -36%. The fix was a trend that
matches how a customer base actually builds: fast at first, then flattening
(log of days since launch, plus a linear term). Bias went to +1.8% and error to 5.9%. The
lesson: plot or measure bias, and think about what shape the growth should have.

## 7. Why the tree model lost

Gradient-boosted trees predict by averaging similar past situations. They cannot predict a
value higher than anything they have seen. On a growing business they run low (bias -3.2%).
The regression has an explicit trend, so it can extend it.

## 8. Prediction intervals

A single number hides the risk. The model also gives a range it expects to contain the actual
value 80% of the time, built from how far off it has been recently. The backtest checks that
claim: the range held 78% of days. If it had held 99% or 50%, the range would be useless.

## 9. Checking against the planted truth

Project 01 planted weekend, November and December multipliers. The regression's coefficients
recover them within 2%. That is evidence the model is measuring real structure, not noise.

## 10. What you would say in an interview, in 30 seconds

"I forecast daily revenue 28 days out and validated it with a rolling backtest of 13 windows.
A trend-plus-calendar regression had 5.9% error against 10% for seasonal naive and 8.4% for
gradient boosting, with an 80% interval that covered 78% of days. My first trend was biased
36% low; the bias metric caught it and I fixed the trend shape. The model's coefficients also
recover seasonality I had planted in the data."
