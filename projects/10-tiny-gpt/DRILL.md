# Drill: 10 Tiny GPT

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What is a GPT trained to do?
   <details><summary>Answer</summary>Predict the next token given the tokens so far. Everything else it can do is a consequence of doing that well.</details>

2. Why does the model need position embeddings?
   <details><summary>Answer</summary>Attention treats its inputs as a set. Without positions, "47+85" and "74+58" would look the same. The position vector tells the model where each token sits.</details>

3. Explain query, key and value.
   <details><summary>Answer</summary>Each position emits a query (what it wants), a key (what it has) and a value (what it passes on). Query-key dot products, after softmax, weight how much of each position's value is mixed in.</details>

4. What does the causal mask do, and what breaks without it?
   <details><summary>Answer</summary>It zeroes attention to later positions. Without it the model reads the answer from the future during training and fails at generation, when the future does not exist.</details>

5. Why residual connections?
   <details><summary>Answer</summary>Each layer adds to the running representation, so information and gradients have a direct path through the stack. Deep networks train poorly without them.</details>

6. What does layer normalisation do?
   <details><summary>Answer</summary>Rescales each position's vector to zero mean and unit variance, then applies a learned scale and shift. It keeps activations in a stable range.</details>

7. What is cross-entropy loss?
   <details><summary>Answer</summary>Minus the log of the probability the model gave the correct token. Near zero when confident and right, large when confident and wrong.</details>

8. What is backpropagation?
   <details><summary>Answer</summary>The chain rule applied backwards through the network to get the gradient of the loss with respect to every weight in one pass.</details>

9. How do you know hand-written gradients are correct?
   <details><summary>Answer</summary>Gradient checking: perturb a weight by plus and minus epsilon, compute the change in loss divided by two epsilon, and compare with the analytic gradient.</details>

10. How do you know the model learned addition and did not memorise?
    <details><summary>Answer</summary>It scores 100% on 2,000 sums excluded from training, and its attention is measurably on the relevant digits.</details>
