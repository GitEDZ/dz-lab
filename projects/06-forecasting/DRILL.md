# Drill: 06 Forecasting

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. Why start with a naive baseline?
   <details><summary>Answer</summary>It sets the bar. If a model cannot beat "same as last week", the extra complexity buys nothing. Here the bar was about 10% error.</details>

2. What is a rolling-origin backtest?
   <details><summary>Answer</summary>Pick a past date, train only on data before it, forecast the next horizon, score against actuals, then move the date forward and repeat. It imitates how the forecast would have performed live.</details>

3. What is leakage in forecasting and how did you test for it?
   <details><summary>Answer</summary>Using information from after the forecast date. The test multiplies all values after the cutoff by 100 and asserts no model's forecast changes.</details>

4. WAPE vs MAPE: why WAPE here?
   <details><summary>Answer</summary>MAPE averages percentage errors per day and explodes on small days. WAPE divides total absolute error by total actual, so big days count in proportion to their revenue.</details>

5. What does bias tell you that error does not?
   <details><summary>Answer</summary>Direction. A consistent bias means the model is structurally wrong (for example missing a trend) and can often be fixed; unbiased error is noise.</details>

6. Why model the log of revenue?
   <details><summary>Answer</summary>Effects become multiplicative: weekends are 19% higher at any scale. Coefficients exponentiate to multipliers you can read directly.</details>

7. Why did gradient boosting underpredict?
   <details><summary>Answer</summary>Trees cannot extrapolate beyond values seen in training. On a growing series they predict the recent past, which is too low.</details>

8. Your first regression was 36% low. What was wrong?
   <details><summary>Answer</summary>A quadratic trend on log revenue. The series starts near zero, so the curve bent to fit the steep early growth and then turned down. A log-of-time plus linear trend fixed it.</details>

9. How do you know the 80% interval is honest?
   <details><summary>Answer</summary>Backtest coverage: the actual value fell inside the interval on 78% of days, close to the 80% claimed.</details>

10. What is the main weakness of this evaluation?
    <details><summary>Answer</summary>The trend shape was chosen using the same backtest, so the score is optimistic, and with two years of data each month's seasonal effect rests on one or two observations.</details>
