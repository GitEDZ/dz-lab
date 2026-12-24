"""A GPT built from nothing but NumPy: forward pass, backward pass, optimizer, training.

No deep-learning library. Every gradient is written by hand and checked against a
numerical estimate (see test_tiny_gpt.py). The model is the same design as the large
ones, scaled down: token and position embeddings, stacked blocks of causal self-attention
and a small feed-forward network, layer normalisation, residual connections.

It is trained on two-digit addition written as text, for example "47+85=231" (the answer
132 is written ones-digit first, the order you add by hand). It never sees 20% of the
possible sums in training. Getting those right means it learned to add, carries included,
not that it memorised a table.

    uv run python projects/10-tiny-gpt/tiny_gpt.py
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VOCAB = "0123456789+="
STOI = {ch: i for i, ch in enumerate(VOCAB)}
SEQ_LEN = 9  # "aa+bb=ccc"
PROMPT_LEN = 6  # "aa+bb="


@dataclass(frozen=True)
class Config:
    d_model: int = 64
    n_heads: int = 4
    n_layers: int = 2
    steps: int = 1500
    batch: int = 128
    lr: float = 2e-3
    warmup: int = 200
    seed: int = 0
    dtype: str = "float32"


# ---- data ---------------------------------------------------------------------------


def encode_problem(a: int, b: int) -> list[int]:
    text = f"{a:02d}+{b:02d}=" + f"{a + b:03d}"[::-1]
    return [STOI[ch] for ch in text]


def make_dataset(seed: int = 0, held_out: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    """All 10,000 sums of two numbers below 100, shuffled, split into train and held-out."""
    data = np.array([encode_problem(a, b) for a in range(100) for b in range(100)])
    np.random.default_rng(seed).shuffle(data)
    cut = int(len(data) * (1 - held_out))
    return data[:cut], data[cut:]


# ---- model --------------------------------------------------------------------------


def init_params(cfg: Config) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(cfg.seed)
    d, v, t = cfg.d_model, len(VOCAB), SEQ_LEN - 1

    def w(*shape):
        return (rng.standard_normal(shape) * 0.02).astype(cfg.dtype)

    p = {
        "tok": w(v, d),
        "pos": w(t, d),
        "out_w": w(d, v),
        "out_b": np.zeros(v, cfg.dtype),
        "lnf_g": np.ones(d, cfg.dtype),
        "lnf_b": np.zeros(d, cfg.dtype),
    }
    for i in range(cfg.n_layers):
        p |= {
            f"{i}.ln1_g": np.ones(d, cfg.dtype),
            f"{i}.ln1_b": np.zeros(d, cfg.dtype),
            f"{i}.wq": w(d, d),
            f"{i}.wk": w(d, d),
            f"{i}.wv": w(d, d),
            f"{i}.wo": w(d, d),
            f"{i}.bo": np.zeros(d, cfg.dtype),
            f"{i}.ln2_g": np.ones(d, cfg.dtype),
            f"{i}.ln2_b": np.zeros(d, cfg.dtype),
            f"{i}.w1": w(d, 4 * d),
            f"{i}.b1": np.zeros(4 * d, cfg.dtype),
            f"{i}.w2": w(4 * d, d),
            f"{i}.b2": np.zeros(d, cfg.dtype),
        }
    return p


def layer_norm(x, g, b, eps=1e-5):
    """Rescale each position's vector to mean 0, variance 1, then apply a learned scale/shift."""
    mu = x.mean(-1, keepdims=True)
    std = np.sqrt(x.var(-1, keepdims=True) + eps)
    xhat = (x - mu) / std
    return g * xhat + b, (xhat, std, g)


def layer_norm_back(dy, cache):
    xhat, std, g = cache
    dxhat = dy * g
    dx = (
        dxhat - dxhat.mean(-1, keepdims=True) - xhat * (dxhat * xhat).mean(-1, keepdims=True)
    ) / std
    return dx, (dy * xhat).sum((0, 1)), dy.sum((0, 1))


def outer_sum(x, y):
    """Sum over batch and position of x[b, t, :, None] * y[b, t, None, :]."""
    return x.reshape(-1, x.shape[-1]).T @ y.reshape(-1, y.shape[-1])


def split_heads(x, h):  # (B, T, d) -> (B, h, T, d/h)
    b, t, d = x.shape
    return x.reshape(b, t, h, d // h).transpose(0, 2, 1, 3)


def merge_heads(x):  # (B, h, T, d/h) -> (B, T, d)
    b, h, t, dh = x.shape
    return x.transpose(0, 2, 1, 3).reshape(b, t, h * dh)


def attention(a, p, i, n_heads):
    """Causal self-attention: each position gathers information from itself and earlier ones.

    query = "what am I looking for", key = "what do I contain", value = "what I pass on".
    The weight from position t to position s is softmax over s of query_t . key_s.
    """
    q, k, v = (split_heads(a @ p[f"{i}.{n}"], n_heads) for n in ("wq", "wk", "wv"))
    dh, t = q.shape[-1], a.shape[1]
    scores = q @ k.transpose(0, 1, 3, 2) / np.sqrt(dh)
    scores = np.where(np.tril(np.ones((t, t), bool)), scores, -1e9)  # hide the future
    scores = scores - scores.max(-1, keepdims=True)
    w = np.exp(scores)
    w = w / w.sum(-1, keepdims=True)
    o = merge_heads(w @ v)
    return o @ p[f"{i}.wo"] + p[f"{i}.bo"], (a, q, k, v, w, o)


def attention_back(dout, cache, p, i, grads):
    a, q, k, v, w, o = cache
    dh = q.shape[-1]
    grads[f"{i}.wo"] = outer_sum(o, dout)
    grads[f"{i}.bo"] = dout.sum((0, 1))
    do = split_heads(dout @ p[f"{i}.wo"].T, q.shape[1])
    dw = do @ v.transpose(0, 1, 3, 2)
    dv = w.transpose(0, 1, 3, 2) @ do
    dscores = w * (dw - (dw * w).sum(-1, keepdims=True)) / np.sqrt(dh)  # softmax gradient
    dq = dscores @ k
    dk = dscores.transpose(0, 1, 3, 2) @ q
    da = np.zeros_like(a)
    for name, d_part in (("wq", dq), ("wk", dk), ("wv", dv)):
        d_part = merge_heads(d_part)
        grads[f"{i}.{name}"] = outer_sum(a, d_part)
        da += d_part @ p[f"{i}.{name}"].T
    return da


def forward(p, idx, cfg: Config):
    """Token ids (B, T) -> logits (B, T, vocab), plus everything backward() needs."""
    t = idx.shape[1]
    x = p["tok"][idx] + p["pos"][:t]
    caches = []
    for i in range(cfg.n_layers):
        a, c_ln1 = layer_norm(x, p[f"{i}.ln1_g"], p[f"{i}.ln1_b"])
        att, c_att = attention(a, p, i, cfg.n_heads)
        x = x + att  # residual: attention adds to the running vector, it does not replace it
        m, c_ln2 = layer_norm(x, p[f"{i}.ln2_g"], p[f"{i}.ln2_b"])
        hidden = np.maximum(m @ p[f"{i}.w1"] + p[f"{i}.b1"], 0)  # ReLU
        x = x + hidden @ p[f"{i}.w2"] + p[f"{i}.b2"]
        caches.append((c_ln1, c_att, c_ln2, m, hidden))
    xf, c_lnf = layer_norm(x, p["lnf_g"], p["lnf_b"])
    return xf @ p["out_w"] + p["out_b"], (idx, caches, xf, c_lnf)


def loss_and_grads(p, batch, cfg: Config):
    """Cross-entropy on the three answer digits, and its gradient for every parameter."""
    idx, targets = batch[:, :-1], batch[:, 1:]
    logits, (_, caches, xf, c_lnf) = forward(p, idx, cfg)
    z = logits - logits.max(-1, keepdims=True)
    probs = np.exp(z) / np.exp(z).sum(-1, keepdims=True)
    mask = np.zeros(targets.shape, bool)
    mask[:, PROMPT_LEN - 1 :] = True  # only positions that predict an answer digit count
    n = mask.sum()
    rows, cols = np.nonzero(mask)
    loss = -np.log(probs[rows, cols, targets[rows, cols]] + 1e-12).sum() / n

    dlogits = probs.copy()
    dlogits[rows, cols, targets[rows, cols]] -= 1
    dlogits = dlogits * mask[..., None] / n

    g = {"out_w": outer_sum(xf, dlogits), "out_b": dlogits.sum((0, 1))}
    dx, g["lnf_g"], g["lnf_b"] = layer_norm_back(dlogits @ p["out_w"].T, c_lnf)
    for i in reversed(range(cfg.n_layers)):
        c_ln1, c_att, c_ln2, m, hidden = caches[i]
        g[f"{i}.w2"] = outer_sum(hidden, dx)
        g[f"{i}.b2"] = dx.sum((0, 1))
        dhidden = (dx @ p[f"{i}.w2"].T) * (hidden > 0)
        g[f"{i}.w1"] = outer_sum(m, dhidden)
        g[f"{i}.b1"] = dhidden.sum((0, 1))
        dm, g[f"{i}.ln2_g"], g[f"{i}.ln2_b"] = layer_norm_back(dhidden @ p[f"{i}.w1"].T, c_ln2)
        dx = dx + dm  # the residual path carries the gradient straight through
        da = attention_back(dx, c_att, p, i, g)
        d_in, g[f"{i}.ln1_g"], g[f"{i}.ln1_b"] = layer_norm_back(da, c_ln1)
        dx = dx + d_in
    g["tok"] = np.zeros_like(p["tok"])
    np.add.at(g["tok"], idx, dx)
    g["pos"] = np.zeros_like(p["pos"])
    g["pos"][: idx.shape[1]] = dx.sum(0)
    return float(loss), g


# ---- training and evaluation ----------------------------------------------------------


def generate(p, prompts: np.ndarray, cfg: Config) -> np.ndarray:
    """Greedy decoding: feed the prompt, append the most likely next token, repeat."""
    seq = prompts.copy()
    for _ in range(SEQ_LEN - PROMPT_LEN):
        logits, _ = forward(p, seq, cfg)
        seq = np.concatenate([seq, logits[:, -1].argmax(-1)[:, None]], axis=1)
    return seq


def accuracy(p, data: np.ndarray, cfg: Config) -> float:
    """Share of problems where all three answer digits are right."""
    out = generate(p, data[:, :PROMPT_LEN], cfg)
    return float((out[:, PROMPT_LEN:] == data[:, PROMPT_LEN:]).all(axis=1).mean())


def train(cfg: Config = Config(), log_every: int = 250, verbose: bool = True) -> dict:
    train_set, held_out = make_dataset(cfg.seed)
    p = init_params(cfg)
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v2 = {k: np.zeros_like(v) for k, v in p.items()}
    rng = np.random.default_rng(cfg.seed + 1)
    history, start = [], time.time()
    for step in range(1, cfg.steps + 1):
        batch = train_set[rng.integers(0, len(train_set), cfg.batch)]
        loss, grads = loss_and_grads(p, batch, cfg)
        lr = cfg.lr * min(1.0, step / cfg.warmup) * (0.1 + 0.9 * (1 - step / cfg.steps))
        for k in p:  # Adam: a running average of the gradient, scaled by its recent size
            m[k] = 0.9 * m[k] + 0.1 * grads[k]
            v2[k] = 0.999 * v2[k] + 0.001 * grads[k] ** 2
            m_hat, v_hat = m[k] / (1 - 0.9**step), v2[k] / (1 - 0.999**step)
            p[k] -= (lr * m_hat / (np.sqrt(v_hat) + 1e-8)).astype(p[k].dtype)
        if step % log_every == 0 or step == cfg.steps:
            row = {
                "step": step,
                "loss": round(loss, 4),
                "held_out_accuracy": accuracy(p, held_out, cfg),
            }
            history.append(row)
            if verbose:
                print(row)
    return {
        "params": p,
        "history": history,
        "seconds": round(time.time() - start, 1),
        "train_accuracy": accuracy(p, train_set[:2000], cfg),
        "held_out_accuracy": accuracy(p, held_out, cfg),
        "held_out_problems": len(held_out),
        "parameters": int(sum(v.size for v in p.values())),
    }


def attention_from_equals(p, data: np.ndarray, cfg: Config) -> list[list[float]]:
    """When about to write the ones digit, where does layer 1 look? One row per head."""
    idx = data[:, :PROMPT_LEN]
    x = p["tok"][idx] + p["pos"][:PROMPT_LEN]
    a, _ = layer_norm(x, p["0.ln1_g"], p["0.ln1_b"])
    _, (_, _, _, _, w, _) = attention(a, p, 0, cfg.n_heads)
    return [[round(float(x), 3) for x in head] for head in w[:, :, -1, :].mean(0)]


def main() -> None:
    cfg = Config()
    res = train(cfg)
    _, held_out = make_dataset(cfg.seed)
    summary = {k: v for k, v in res.items() if k != "params"}
    summary["attention_from_equals_sign_layer1"] = {
        "positions": list("aa+bb="),
        "heads": attention_from_equals(res["params"], held_out, cfg),
    }
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "results.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "history"}, indent=2))
    for a, b in [(47, 85), (99, 99), (5, 7)]:
        out = generate(res["params"], np.array([encode_problem(a, b)[:PROMPT_LEN]]), cfg)[0]
        text = "".join(VOCAB[i] for i in out)
        print(f"{a} + {b} -> model wrote {text!r} = {int(text[PROMPT_LEN:][::-1])}")


if __name__ == "__main__":
    main()
