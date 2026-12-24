# Walkthrough: how document search works, start to finish

## 1. What RAG is

Retrieval-augmented generation is two steps. **Retrieve:** find the few passages most likely
to contain the answer. **Generate:** give those passages to a language model and ask it to
answer using only them. The model's answer cannot be better than the passages it was given,
so this project spends most of its effort on step one and measures it.

## 2. The test set

`corpus.yml` holds 12 short help-center articles, split into 36 passages. A passage, not a
whole article, is what gets retrieved; that split is called chunking. `questions.yml` has one
question per passage with the correct passage recorded, so scoring needs no judgment: is the
right passage in the top 3 or not. Six extra questions have no answer in the documents, to
test whether the model admits it.

## 3. Keyword search (BM25)

BM25 scores a passage by the words it shares with the question. Two refinements make it work:
rare words count more than common ones (sharing "rust" means more than sharing "pan"), and
repeating a word helps less each time. It is about 20 lines in `doc_search.py`. It is fast,
needs no model, and gets 100% when the question uses the document's vocabulary.

## 4. The vocabulary gap

Customers do not use the document's words. "Can I stack two coupons?" shares nothing with
"Only one promo code can be used per order." Keyword search finds the right passage for only
42% of such questions. Every technique after this point exists to close that gap.

## 5. Dense methods

Instead of matching words, turn each text into a list of numbers (a vector) so that texts with
similar meaning get similar vectors, then rank by closeness.

- **LSA** learns vectors from which words appear together in these 36 passages. Far too
  little text to learn meaning; it performed exactly like keywords.
- **Pretrained word vectors** come from a large corpus, so "coupon" and "promo" start close.
  A passage's vector is the average of its words' vectors. Averaging blurs the detail, and it
  scored below keywords.
- **Sentence embeddings** from a transformer are the modern answer. Not run here, see README.

## 6. Hybrid search

Different methods fail on different questions, so combine them. Reciprocal rank fusion adds
up 1/(60 + position) for each passage across the rankers. It needs no tuning. Here it did not
help, because the second ranker was weak.

## 7. Query rewriting

The method that worked: before searching, ask a language model to rewrite the customer's
question as a search query in the words a help-center article would use. "Can I stack two
coupons?" becomes something like "multiple promo codes per order discount limit". Then run
plain BM25. The model is doing the translation between customer language and document
language. Top-3 accuracy went from 69% to 100%.

## 8. A cheap trick that mattered

A passage like "It usually appears within 5 to 7 business days" does not say what "it" is.
Prefixing each passage with its article title ("Returns and refunds. ...") restores the
context. That lifted the best method from 89% to 100%.

## 9. The answer step

The model received each question with its top 3 passages and strict instructions: answer only
from these, name the passage used, and say NOT_FOUND if the answer is not there. Grading
checks the key fact and the citation. It got 35 of 36 and declined all 6 unanswerable
questions. Its one miss was too cautious, not invented.

## 10. What you would say in an interview, in 30 seconds

"I built a retrieval eval with 36 questions and known correct passages, half of them
paraphrased. Keyword search got 100% on same-word questions and 42% on paraphrases. Word-vector
and hybrid methods did not fix that. Having a model rewrite the query first took top-3
retrieval to 100%, and answers from those passages were right 35 times out of 36 with zero
fabrications on unanswerable questions. I have not yet run transformer embeddings on it."
