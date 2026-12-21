# Walkthrough: how Fernwood World works, start to finish

## 1. The idea

Real company data has one big problem for learning: you never know the right answer. If your
model says the free-shipping test lifted orders 6.7%, is that true? Nobody can say.

So we build a fake company where **we decide the truth first**, then generate data from it.
Later, when an analysis says "6.7%", we can check it against the 8% we planted.

## 2. The answer key comes first

Open `fernwood_world.py` and look at the `Truths` class at the top. Every behavior of the company
is a number there: how often customers buy, how much more on weekends, what each ad channel costs
per new customer, how much free shipping helps. `write()` saves this as `truths.json` next to
the data. That file is the answer key for the whole repo.

## 3. The simulation, one day at a time

`simulate()` loops over 731 days. Each day does five things, in this order:

1. **New customers arrive.** For each paid channel we draw a day's spend (growing 15% a year,
   higher in November and December, with some noise), then new signups come from a Poisson draw
   with mean `spend / CAC`. That is exactly what "cost per acquisition" means, so if you later
   divide total spend by total signups you get the CAC back. Organic channels (direct,
   referral) produce signups with no spend.
2. **Each new customer gets a personal buying rate.** It is drawn from a lognormal around
   "once every 45 days". Some people buy a lot, most buy a little. This spread matters later:
   it is why A/B tests are noisy and why CUPED helps.
3. **On 2025-06-01 the experiment starts.** Every customer active that day is assigned by coin
   flip to control or treatment. Treatment gets free shipping and an 8% higher buying rate until
   2025-07-31.
4. **Every active customer may buy.** Their chance today is their rate times the season, times
   1.2 on weekends, times 1.3 if they are a Plus member, times 1.08 if they are in treatment
   during the test. A random number below that chance means an order. Orders get 1 to 3 products
   (picked by popularity), discount codes, shipping, and a status (3% cancelled, 2% refunded).
   Some orders spawn a support ticket. Completed orders can convert a customer to Plus.
5. **People leave.** Plus members are checked on each 30-day anniversary: 3% cancel, plus 4
   more points if they opened a ticket in the last 30 days. Separately, anyone can go quiet
   forever with a small daily chance (lower for Plus members).

## 4. The traps, on purpose

Real data is messy, and the mess is where analyses go wrong. Two traps are planted:

- The orders export repeats 0.4% of rows. Count rows instead of order IDs and every total is
  slightly too high.
- The products table only has today's price, which is 5% higher than 2024 prices. Compute
  revenue as quantity times the product's price and all of 2024 is overstated. The correct
  price is on each order line.

Project 02 handles both. Project 04 checks whether an AI falls into them.

## 5. Proving it worked

The tests in `test_fernwood_world.py` read the generated files and recover each truth the way an
analyst would: weekend vs weekday averages, spend divided by signups, an experiment estimate with
a confidence interval, and churners vs a placebo group for the ticket effect. If a test fails,
the data does not mean what we say it means, and everything downstream is suspect.

## 6. Why the experiment came out at 6.7%, not 8%

Each arm has about 4,800 customers, and their buying rates vary a lot. That variation makes the
average noisy, so a single run can land a few points away from the truth. The 95% interval
(2.9% to 10.5%) still contains 8%. That is what a confidence interval promises: across many
repeats, 95% of intervals contain the truth. Any single estimate can miss. Project 05 shows how
to shrink that interval.

## 7. What you would say in an interview, in 30 seconds

"I built a seeded simulation of a retailer where I control the ground truth: acquisition costs,
seasonality, an experiment effect, churn drivers, and data-quality traps. Every analysis in the
repo is graded against that answer key, so I can show not just a result but whether it was
right, and why it missed when it did."
