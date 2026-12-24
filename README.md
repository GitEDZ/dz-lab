# dz-lab

Ten projects that cover the modern data and AI stack end to end, all built on one fictional
company, **Fernwood Goods**, an online home-goods retailer.

What makes this different from a tutorial repo: the company's data is generated here with
**planted truths** (a known experiment lift, known acquisition costs, known churn drivers,
deliberate data-quality traps). Every later project is graded against that answer key, so
each result below is a checked number, not a claim.

Every project has three files besides its code:

- `README.md` what it is and the result
- `WALKTHROUGH.md` the whole thing explained from beginning to end in plain words
- `DRILL.md` interview questions about it, with answers

## Scoreboard

| # | Project | Skill it proves | Result |
|---|---|---|---|
| 01 | [Fernwood World](projects/01-fernwood-world) | Simulation, data design, ground truth | 7 tests recover the planted truths (weekend lift, acquisition cost per channel, experiment lift, churn driver) |
| 02 | [Warehouse](projects/02-warehouse) | Analytics engineering: dbt, dimensional modeling, data tests | `dbt build` PASS=45, ERROR=0 on DuckDB; prevents a 5.5% revenue overstatement |
| 03 | [Metrics layer](projects/03-metrics-layer) | Semantic layer, metrics as code | 18 metrics compiled to SQL; 16 tests; matches hand-written SQL and rejects bad requests |
| 04 | [AI answer accuracy eval](projects/04-ai-answer-eval) | LLM evaluation | Same 15 questions, same model: 27% right on raw data, 47% with a glossary, 100% on the modeled warehouse and through the metrics layer. All 95 wrong answers looked fine |
| 05 | [Experimentation](projects/05-experimentation) | A/B testing: power, CUPED, sequential testing | Validated on 6,000 simulated tests; peeking raises false alarms from 4% to 12%; CUPED estimate 6.7% vs true 8% |
| 06 | [Forecasting](projects/06-forecasting) | Time series, backtesting | 5.9% error over 13 backtest windows vs 10.0% for the baseline; planted seasonality recovered within 2% |
| 07 | [Customer ML](projects/07-customer-ml) | Classification, calibration, leakage, segmentation | Next-order model AUC 0.85, calibrated; planted churn driver recovered (+3.7 vs +4.0 points); a leaky feature caught |
| 08 | [Document search (RAG)](projects/08-document-search) | Retrieval, retrieval evals, grounded answers | Top-3 retrieval 69% with keywords, 100% with model-rewritten queries; 35/36 answers correct, 0 made up |
| 09 | [MCP server](projects/09-mcp-server) | Agent tools on a governed metric layer | 75 of 75 model-written requests answered correctly through the MCP tool; no SQL exposed |
| 10 | [Tiny GPT from scratch](projects/10-tiny-gpt) | How transformers work | NumPy only, hand-written gradients verified; 100% on 2,000 unseen addition problems |

Each project's README states its limits and anything not run. Read those before quoting a number.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12+.

```bash
uv sync --group vectors
export DZ_LAB_ROOT=$PWD        # PowerShell: $env:DZ_LAB_ROOT = (Get-Location).Path
uv run python projects/01-fernwood-world/fernwood_world.py      # make the data (~15s)
(cd projects/02-warehouse && uv run dbt build --profiles-dir .) # build and test the warehouse
uv run pytest                                                   # 74 tests, about 80 seconds
```

Then each project's own script, for example
`uv run python projects/06-forecasting/forecasting.py`.

## Rules this repo follows

- Synthetic data only. Nothing from any employer, ever. A scan in CI fails the build if a
  banned term shows up; the banned list is stored only as hashes (`scripts/banned_terms.py`).
- A number goes in the scoreboard only after a test or a run produced it.
- Where a language model was involved (04, 08), the exact prompts and the model's exact
  answers are saved in the repo, and grading re-runs from those files.
- Projects build on each other. Read them in order.
