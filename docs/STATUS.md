# STATUS

**What it is:** dz-lab, ten data and AI projects on one synthetic company (Fernwood Goods) with
planted ground truth, so every result is graded. Repo: GitEDZ/dz-lab, private.

**Current state (2026-12-24):** all ten projects built, tested and pushed. Clean run from
scratch: banned-terms scan 0 hits, ruff clean, dbt PASS=45, pytest 74 passed.

**Locked decisions**
- One repo, one folder per project; projects build on each other in order.
- Synthetic data only; banned-terms scan (hashed list) runs first in CI.
- Each project ships README, WALKTHROUGH, DRILL. A skill goes on the resume only after its drill passes.
- Net revenue = subtotal minus discount, completed orders only, shipping excluded (fct_orders).
- Model work (04, 08) is recorded: prompts and answers saved, grading re-runs from files.
- Stack: Python 3.12+, uv, ruff, pytest, dbt-duckdb, mcp SDK v2. Optional group `vectors` (spaCy).

**Open items (not run, labelled UNRUN in the project READMEs)**
- 02 on Snowflake (needs a trial account).
- 04 live API runner and a second, stronger model.
- 08 transformer sentence embeddings (model host was blocked in the build environment).
- 09 live session with a desktop assistant.
- GitHub Actions has not run yet on GitHub; the same steps pass locally.
- Scoreboard numbers in README are typed from results files, not generated.
- Repo is private. Owner flips it public.

**Next action:** owner works the DRILL.md files in order (01 first); then decide on going public.

**Key paths**
- Answer key: `projects/01-fernwood-world/fernwood_world.py` -> `data/raw/truths.json`
- Warehouse: `projects/02-warehouse` -> `data/warehouse.duckdb`
- Metrics: `projects/03-metrics-layer/metrics.yml`
- Recorded model answers: `projects/04-ai-answer-eval/responses`, `projects/08-document-search/responses`
- Scan: `scripts/banned_terms.py`, hashes in `scripts/banned_terms.sha256`
