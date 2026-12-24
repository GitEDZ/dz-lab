"""A/B testing tools written from first principles, small enough to read in one sitting.

Each function is one idea:
  sample_size_per_arm   how many customers you need before you start
  srm_pvalue            did the coin flip actually split people 50/50
  compare_means         the estimate, its confidence interval and p-value
  cuped_adjust          use pre-test behaviour to remove noise (same answer, tighter interval)
  obf_boundaries        how to look at results early without fooling yourself
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats


def sample_size_per_arm(
    mean: float, sd: float, rel_lift: float, alpha: float = 0.05, power: float = 0.80
) -> int:
    """Customers per arm to detect a relative lift with a two-sided test."""
    delta = mean * rel_lift
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    return int(np.ceil(2 * (z * sd / delta) ** 2))


def minimum_detectable_lift(
    mean: float, sd: float, n_per_arm: int, alpha: float = 0.05, power: float = 0.80
) -> float:
    """The smallest relative lift a test of this size will catch `power` of the time."""
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    return float(z * sd * np.sqrt(2 / n_per_arm) / mean)


def srm_pvalue(n_control: int, n_treatment: int, expected_share: float = 0.5) -> float:
    """Sample ratio mismatch: a tiny p-value means assignment is broken; trust nothing."""
    total = n_control + n_treatment
    expected = [total * (1 - expected_share), total * expected_share]
    return float(stats.chisquare([n_control, n_treatment], expected).pvalue)


@dataclass(frozen=True)
class Comparison:
    control_mean: float
    treatment_mean: float
    diff: float
    se: float
    z: float
    p_value: float
    rel_lift: float
    rel_ci: tuple[float, float]


def compare_means(control: np.ndarray, treatment: np.ndarray, alpha: float = 0.05) -> Comparison:
    """Difference in means with an unequal-variance standard error (Welch), large-sample z."""
    mc, mt = control.mean(), treatment.mean()
    se = np.sqrt(control.var(ddof=1) / control.size + treatment.var(ddof=1) / treatment.size)
    diff = mt - mc
    z = diff / se
    crit = stats.norm.ppf(1 - alpha / 2)
    return Comparison(
        control_mean=float(mc),
        treatment_mean=float(mt),
        diff=float(diff),
        se=float(se),
        z=float(z),
        p_value=float(2 * stats.norm.sf(abs(z))),
        rel_lift=float(diff / mc),
        rel_ci=(float((diff - crit * se) / mc), float((diff + crit * se) / mc)),
    )


def cuped_adjust(
    y: np.ndarray, x: np.ndarray, theta: float | None = None
) -> tuple[np.ndarray, float]:
    """CUPED: subtract the part of y that pre-test behaviour x already predicted.

    y_adj = y - theta * (x - mean(x)),  theta = cov(x, y) / var(x)

    Because x was measured before the test, it cannot be affected by the treatment, so the
    adjustment removes noise without moving the treatment effect. Variance falls by a factor
    of (1 - correlation(x, y)^2). Compute theta on both arms pooled, then pass it in.
    """
    if theta is None:
        theta = float(np.cov(x, y)[0, 1] / x.var(ddof=1))
    return y - theta * (x - x.mean()), theta


def obf_boundaries(
    looks: int, alpha: float = 0.05, sims: int = 400_000, seed: int = 0
) -> np.ndarray:
    """O'Brien-Fleming style z-boundaries for `looks` equally spaced peeks.

    Early looks need overwhelming evidence, the last look needs only slightly more than a
    single fixed test. Found by simulation: generate many no-effect experiments, then find
    the constant c where "ever crossing c * sqrt(looks / k)" happens alpha of the time.
    """
    rng = np.random.default_rng(seed)
    steps = rng.standard_normal((sims, looks))
    k = np.arange(1, looks + 1)
    z_paths = np.abs(np.cumsum(steps, axis=1) / np.sqrt(k))  # z-statistic at each look
    worst = (z_paths / np.sqrt(looks / k)).max(axis=1)  # largest boundary-scaled excursion
    c = float(np.quantile(worst, 1 - alpha))
    return c * np.sqrt(looks / k)
