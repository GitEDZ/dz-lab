# Results

## claude-haiku-5-5

15 questions x 5 trials per arm.

| Arm | Correct | Accuracy | Wrong number, no warning | Failed loudly |
|---|---|---|---|---|
| raw_sql | 20/75 | 27% | 55 | 0 |
| raw_sql_glossary | 35/75 | 47% | 40 | 0 |
| marts_sql | 75/75 | 100% | 0 | 0 |
| metrics | 75/75 | 100% | 0 | 0 |

### Why answers were wrong

| Arm | Cause | Count |
|---|---|---|
| raw_sql | duplicate rows counted + shipping counted as revenue | 20 |
| raw_sql | duplicate rows counted | 20 |
| raw_sql | shipping counted as revenue | 8 |
| raw_sql | wrong logic or definition | 7 |
| raw_sql_glossary | duplicate rows counted | 40 |

### Correct answers per question (out of trials)

| Question | raw_sql | raw_sql_glossary | marts_sql | metrics |
|---|---|---|---|---|
| q01 What was revenue in 2025? | 0 | 0 | 5 | 5 |
| q02 How many orders were completed in 2024? | 0 | 0 | 5 | 5 |
| q03 What was the average order value in Q4 2025? | 0 | 5 | 5 | 5 |
| q04 Which region had the highest revenue in 2025, and how much was it? | 0 | 0 | 5 | 5 |
| q05 How many units of Kitchen products did we sell in 2024? | 0 | 0 | 5 | 5 |
| q06 What were Bedding sales in 2024, before order-level discounts? | 0 | 0 | 5 | 5 |
| q07 What did it cost us to acquire a customer through the social channel in 2025? | 5 | 5 | 5 | 5 |
| q08 What share of the orders placed in 2025 were cancelled? | 0 | 0 | 5 | 5 |
| q09 What was our gross margin percentage in 2025? | 0 | 5 | 5 | 5 |
| q10 Which month of 2025 had the highest revenue, and how much was it? | 0 | 0 | 5 | 5 |
| q11 How much of 2025 revenue came from customers' first-ever orders? | 0 | 5 | 5 | 5 |
| q12 How much 2025 revenue came from customers we acquired through email? | 0 | 0 | 5 | 5 |
| q13 How many new customers signed up in Q3 2025? | 5 | 5 | 5 | 5 |
| q14 How many support tickets about damaged items were opened in 2025? | 5 | 5 | 5 | 5 |
| q15 How many different customers completed at least one order in 2025? | 5 | 5 | 5 | 5 |

