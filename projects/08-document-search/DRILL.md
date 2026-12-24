# Drill: 08 Document Search

Answer out loud before opening each answer. Pass = 8 of 10 without looking.

1. What are the two steps of RAG, and which one caps quality?
   <details><summary>Answer</summary>Retrieve relevant passages, then generate an answer from them. Retrieval caps it: the model cannot use a passage it was never given.</details>

2. What is chunking and why does it matter?
   <details><summary>Answer</summary>Splitting documents into the units that get retrieved. Too large and the answer is buried in noise; too small and the chunk loses the context needed to understand it.</details>

3. How does BM25 score a passage?
   <details><summary>Answer</summary>Sum over shared words of the word's rarity (IDF) times a saturating function of how often it appears, adjusted for passage length.</details>

4. What do recall@3 and MRR measure?
   <details><summary>Answer</summary>Recall@3: share of questions whose correct passage is in the top 3. MRR: average of 1/rank of the correct passage, so rank 1 counts fully and rank 5 counts a fifth.</details>

5. What is the vocabulary gap, in numbers from this project?
   <details><summary>Answer</summary>Keyword search found the right passage in the top 3 for 100% of same-word questions and 42% of paraphrased ones.</details>

6. Why did averaged word vectors do worse than keywords?
   <details><summary>Answer</summary>Averaging every word into one vector blurs the specific terms that distinguish passages on similar topics, and it ignores word order.</details>

7. What is reciprocal rank fusion?
   <details><summary>Answer</summary>A way to merge rankings: each passage scores the sum of 1/(k + its position) across rankers. It uses ranks, not raw scores, so no calibration is needed.</details>

8. What worked, and why?
   <details><summary>Answer</summary>Having a language model rewrite the question into the documents' likely vocabulary, then keyword search. The model bridges customer wording and document wording. Top-3 went to 100%.</details>

9. How did you test whether the model makes things up?
   <details><summary>Answer</summary>Six questions with no answer in the corpus, and an instruction to reply NOT_FOUND when the passages do not contain the answer. It declined all six.</details>

10. What is missing from this project?
    <details><summary>Answer</summary>Transformer sentence embeddings were not run, the corpus is tiny and self-written, grading is string matching, and each model step was run once.</details>
