# Walkthrough: how a GPT works, start to finish

Open `tiny_gpt.py` next to this. Every step below is a few lines there.

## 1. The only job: predict the next token

A GPT reads a sequence of tokens and outputs, for each position, a score for every possible
next token. Trained on enough text, "predict what comes next" forces it to learn whatever
structure produces that text. Here the text is `47+85=231`, so the structure is addition.

## 2. Tokens

Text becomes integers. Our vocabulary has 12 tokens: the ten digits, `+` and `=`.
`encode_problem(47, 85)` gives nine integers. Large models use tens of thousands of tokens
that stand for word pieces; the idea is identical.

## 3. Embeddings: turning tokens into vectors

The model cannot do arithmetic on the token id 7. Each token gets a learned list of 64
numbers (`tok`), and each position gets its own learned list (`pos`). The model adds them.
After this step, position 1 holds "the digit 7, sitting in the ones place of the first number".

## 4. Attention: letting positions talk

This is the part that makes it a transformer. To write the ones digit of the answer, the
position at `=` needs the ones digits of both numbers. Attention is how it fetches them.

Every position produces three vectors:

- a **query**: what am I looking for?
- a **key**: what do I contain?
- a **value**: what will I hand over if chosen?

The match between one position's query and another's key is a dot product. A softmax turns
the matches into weights that sum to 1. The position's new information is the weighted
average of the values. In code: `scores = q @ k.T`, `w = softmax(scores)`, `o = w @ v`.

**Heads.** The 64 numbers are split into 4 groups of 16 and attention runs separately in
each, so the model can look for several things at once.

**The causal mask.** A position may only look at itself and earlier positions. Scores for
later positions are set to a huge negative number so their weight becomes zero. Without this
the model would copy the answer from the future during training and learn nothing. A test
changes a later token and checks earlier predictions do not move.

## 5. The feed-forward layer: thinking about what was gathered

After attention collects information, a small two-layer network at each position processes
it: expand to 256 numbers, apply ReLU (negative values become zero), shrink back to 64. This
is where "7 and 5 make 2, carry 1" can be computed.

## 6. Two tricks that make deep stacks trainable

- **Residual connections:** each layer adds its output to the running vector
  (`x = x + att`) instead of replacing it. Information and gradients flow straight through.
- **Layer normalisation:** before each layer, rescale each position's vector to mean 0 and
  variance 1. This keeps numbers in a stable range.

A **block** is attention plus feed-forward with these two tricks. This model stacks 2 blocks;
large models stack dozens.

## 7. Output and loss

A final linear layer turns each 64-number vector into 12 scores, one per token. Softmax turns
scores into probabilities. The **loss** is cross-entropy: minus the log of the probability
given to the correct token, averaged. Confident and right costs almost nothing. Confident
and wrong costs a lot. Only the three answer positions count, since the operands are random
and cannot be predicted.

## 8. Learning: backpropagation

Training means changing the 101,772 weights so the loss goes down. For that we need, for
every weight, how the loss changes when that weight changes: the gradient.

Backpropagation computes all of them in one backward sweep using the chain rule. Each
operation in the forward pass has a matching rule that turns "how the loss depends on my
output" into "how the loss depends on my input and my weights". `loss_and_grads` walks the
forward steps in reverse. Libraries do this automatically; here it is written out
(`layer_norm_back`, `attention_back`).

**How we know it is right.** For a sample of weights in every parameter group, a test nudges
the weight up and down a tiny amount, measures how the loss actually changes, and compares
that with the hand-derived gradient. They agree to within 0.01%.

## 9. The optimizer

Adam keeps a running average of each weight's gradient and of its squared gradient, and
steps each weight by the first divided by the square root of the second. Weights with noisy
gradients take smaller steps. The learning rate warms up for 200 steps, then decays.

## 10. Generating

To answer `47+85=`, feed those six tokens, take the most likely next token, append it, and
repeat three times. That loop (`generate`) is all "generation" means.

## 11. Did it learn or memorise?

2,000 of the 10,000 possible sums are never shown in training. A lookup table would score 0%
on them. The model scores 100%. And its attention, measured rather than assumed, lands on the
two ones digits when writing the ones digit.

## 12. What you would say in an interview, in 30 seconds

"I wrote a GPT in NumPy with manual backpropagation: embeddings, causal multi-head
self-attention, feed-forward layers, layer norm, residuals, Adam. I verified every gradient
numerically, verified the causal mask, and trained it on addition, where it gets 100% of
2,000 unseen problems right. I can walk through any line of it, including why its attention
heads focus on the ones digits."
