# 01 Fernwood World

A seeded simulation of two years (2024 to 2025) of an online home-goods retailer: about 21,000
customers, 35 products, about 164,000 orders, a paid subscription called Fernwood Plus, support
tickets, marketing spend, and one A/B test.

**Why it exists:** you cannot grade an analysis on real data, because nobody knows the right
answer. Here we do. Every behavior is planted and written to `data/raw/truths.json`.

## What is planted

| Truth | Value | Recovered by |
|---|---|---|
| Weekend orders vs weekday | 1.20x | `test_weekend_multiplier_recovered` |
| Cost to acquire a customer | search $40, social $65, email $15 | `test_cac_recovered_per_paid_channel` (within 5%) |
| Free-shipping test lift | +8% purchase rate | `test_experiment_ci_covers_planted_lift` (95% CI covers it) |
| Support ticket raises Plus cancellation | +4 pts monthly churn | `test_recent_ticket_raises_plus_churn` |
| Duplicate rows in the orders export | 0.4% | `test_raw_orders_contain_planted_duplicates` |
| List prices rose 5% on 2025-01-01 | products table shows only today's price | caught in project 02 |
| December, November demand | 1.40x, 1.15x | used in project 06 |

## Run

```bash
uv run python projects/01-fernwood-world/fernwood_world.py
uv run pytest projects/01-fernwood-world
```

Same seed, same data, every time (`test_deterministic_for_same_seed`).

## Result

All 7 tests pass. One honest wrinkle worth knowing: with seed 42 the experiment's measured lift
is 6.7%, not 8%. The 95% interval is 2.9% to 10.5%, so the planted 8% is inside it, but a
single estimate still missed by more than a point. That is sampling noise, and it is the
opening problem for project 05.
