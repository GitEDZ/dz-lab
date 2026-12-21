# dz-lab

Ten projects that cover the modern data and AI stack end to end, all built on one fictional
company, **Fernwood Goods**, an online home-goods retailer.

The trick that makes this different from a tutorial repo: the company's data is generated here
with **planted truths** (a known experiment lift, known acquisition costs, known churn drivers,
deliberate data-quality traps). Every later project is graded against that answer key, so each
result below is a checked number, not a claim.

Every project has three files besides its code:

- `README.md` what it is and the result
- `WALKTHROUGH.md` the whole thing explained from beginning to end in plain words
- `DRILL.md` ten questions an interviewer would ask about it, with answers

## Scoreboard

| # | Project | Skill it proves | Result | Status |
|---|---|---|---|---|
| 01 | [Fernwood World](projects/01-fernwood-world) | Simulation, data design, ground truth | 7 tests recover the planted truths (weekend lift, acquisition cost per channel, experiment lift, churn driver) | Done |
| 02 | [Warehouse](projects/02-warehouse) | Analytics engineering: dbt, dimensional modeling, data tests | `dbt build` PASS=41, ERROR=0 on DuckDB; Snowflake target ready | Done |
| 03 | Metrics layer | Semantic layer, metrics as code | | Next |
| 04 | AI answer accuracy eval | LLM evaluation | | Planned |
| 05 | Experimentation | A/B testing, power, CUPED, sequential tests | | Planned |
| 06 | Forecasting | Time series, backtesting | | Planned |
| 07 | Customer ML | Segmentation, churn model, calibration, explainability | | Planned |
| 08 | Search over documents (RAG) | Retrieval, embeddings, retrieval evals | | Planned |
| 09 | Agent with tools (MCP) | Agentic AI on a governed metric layer | | Planned |
| 10 | Tiny GPT from scratch | How transformers actually work | | Planned |

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12+.

```bash
uv sync
uv run python projects/01-fernwood-world/fernwood_world.py   # make the data (~15s)
uv run pytest                                                 # prove the planted truths
cd projects/02-warehouse && uv run dbt build --profiles-dir . # build and test the warehouse
```

On Windows PowerShell, set `$env:DZ_LAB_ROOT = (Get-Location)` at the repo root first.
On macOS/Linux: `export DZ_LAB_ROOT=$PWD`.

## Rules this repo follows

- Synthetic data only. Nothing from any employer, ever. A scan in CI fails the build if a
  banned term shows up; the banned list is stored only as hashes (`scripts/banned_terms.py`).
- A number goes in the scoreboard only after a test or a run produced it.
- Every project builds on the ones before it. Read them in order.
