# 10 Tiny GPT From Scratch

A working GPT in about 300 lines of NumPy. No PyTorch, no autograd: the forward pass, every
gradient, the optimizer and the training loop are written by hand.

It learns two-digit addition from text like `47+85=231` (the answer 132, written ones digit
first, the order you add by hand).

## Result

| Check | Result |
|---|---|
| Sums it never saw in training (2,000 held out of all 10,000) | **100% correct**, all three digits |
| Same test before training | under 1% |
| Hand-written gradients vs numerical estimates | match to within 0.01% on every parameter group |
| Changing a later token changes an earlier prediction | never (causal mask verified) |
| Size and training time | 101,772 parameters, 1,500 steps, about 1 minute on a laptop CPU |

It got held-out problems right, so it learned the procedure, carries included, and did not
memorise a table.

**What it learned to look at.** When the model is about to write the ones digit of the
answer, its first layer should care about exactly two things: the ones digits of the two
numbers. Measured over the held-out problems, that is what the attention does:

| Head | on `a` tens | on `a` ones | on `+` | on `b` tens | on `b` ones | on `=` |
|---|---|---|---|---|---|---|
| 1 | 0% | 51% | 0% | 0% | 49% | 0% |
| 2 | 0% | 48% | 1% | 0% | 50% | 1% |
| 3 | 1% | 42% | 6% | 1% | 42% | 9% |
| 4 | 1% | 18% | 26% | 1% | 20% | 34% |

Three of the four heads put 84% to 100% of their attention on the two ones digits. Nobody
told it to. It found that by gradient descent.

## Run

```bash
uv run python projects/10-tiny-gpt/tiny_gpt.py    # trains, prints accuracy and three examples
uv run pytest projects/10-tiny-gpt                # gradient check, causal check, full training
```

## Limits

A toy task and a tiny model on purpose, so every number can be checked. It uses ReLU where
large models use GELU, has no dropout, and is tested on one random seed. Real models differ
in scale and data, not in the mechanism shown here.
