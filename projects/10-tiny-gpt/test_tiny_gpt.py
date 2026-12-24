"""The hand-written gradients are checked against numerical estimates, then the model
has to actually learn."""

from __future__ import annotations

import numpy as np
from tiny_gpt import (
    PROMPT_LEN,
    Config,
    accuracy,
    encode_problem,
    forward,
    init_params,
    loss_and_grads,
    make_dataset,
    train,
)

TINY = Config(d_model=8, n_heads=2, n_layers=2, dtype="float64", seed=3)


def test_every_hand_written_gradient_matches_a_numerical_estimate():
    """Nudge one weight up and down, see how the loss moves, compare with our formula."""
    rng = np.random.default_rng(0)
    p = init_params(TINY)
    for k in p:  # larger weights than the default init so every path carries signal
        p[k] = p[k] + rng.standard_normal(p[k].shape) * 0.3
    batch = make_dataset(0)[0][:4]
    _, grads = loss_and_grads(p, batch, TINY)
    eps, worst = 1e-5, 0.0
    for name, w in p.items():
        for _ in range(4):
            i = tuple(rng.integers(0, s) for s in w.shape)
            old = w[i]
            w[i] = old + eps
            up, _ = loss_and_grads(p, batch, TINY)
            w[i] = old - eps
            down, _ = loss_and_grads(p, batch, TINY)
            w[i] = old
            numeric, analytic = (up - down) / (2 * eps), grads[name][i]
            err = abs(numeric - analytic) / max(1e-8, abs(numeric) + abs(analytic))
            worst = max(worst, err)
            assert err < 1e-4, (name, i, numeric, analytic)
    assert worst < 1e-4


def test_the_model_cannot_see_the_future():
    """Changing a later token must not change the prediction at an earlier position."""
    p = init_params(TINY)
    a = np.array([encode_problem(12, 34)[:-1]])
    b = a.copy()
    b[0, -1] = (b[0, -1] + 1) % 10
    la, _ = forward(p, a, TINY)
    lb, _ = forward(p, b, TINY)
    assert np.allclose(la[0, :-1], lb[0, :-1]) and not np.allclose(la[0, -1], lb[0, -1])


def test_held_out_problems_never_appear_in_training():
    train_set, held_out = make_dataset(0)
    seen = {tuple(r[:PROMPT_LEN]) for r in train_set}
    assert not any(tuple(r[:PROMPT_LEN]) in seen for r in held_out)
    assert len(train_set) + len(held_out) == 10_000


def test_untrained_model_is_at_chance():
    assert accuracy(init_params(Config()), make_dataset(0)[1], Config()) < 0.01


def test_trained_model_adds_numbers_it_never_saw():
    res = train(Config(), verbose=False)
    assert res["held_out_accuracy"] > 0.95
