# STATUS

**What it is:** dz-lab, ten data and AI projects on one synthetic company (Fernwood Goods) with
planted ground truth, so every result is graded. Owner: GitEDZ. Visibility: private until 04 ships.

**Current state (2026-12-21):** 01 and 02 done and verified. CI workflow written. Not yet pushed.

**Locked decisions**
- One repo, one folder per project; projects build on each other in order.
- Synthetic data only; banned-terms scan (hashed list) runs first in CI.
- Each project ships README, WALKTHROUGH, DRILL. A skill goes on the resume only after its drill passes.
- Net revenue = subtotal minus discount, completed orders only, shipping excluded (fct_orders).
- Stack: Python 3.12+, uv, ruff, pytest, dbt-duckdb (Snowflake target stubbed).

**Open items**
- Create GitHub repo GitEDZ/dz-lab (private) and push.
- Snowflake run of 02 [UNRUN: needs trial account].

**Next action:** 03 metrics layer: metric definitions in YAML compiled to SQL against the marts.

**Key paths**
- Generator and answer key: `projects/01-fernwood-world/fernwood_world.py` -> `data/raw/truths.json`
- Warehouse: `projects/02-warehouse` -> `data/warehouse.duckdb`
- Scan: `scripts/banned_terms.py`, hashes in `scripts/banned_terms.sha256`
