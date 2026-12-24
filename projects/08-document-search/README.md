# 08 Document Search (RAG), Measured

An AI assistant can only answer from the passages it is handed. This project measures that
hand-off: 36 help-center passages, 36 questions with a known correct passage, and four ways
to search.

Half the questions use the document's own words ("How do I remove rust spots from the pan?").
Half ask the same thing the way a customer would ("Is it okay to leave my skillet in the sink
overnight?").

## Result: finding the right passage

Share of questions where the correct passage is in the top 3 (and at rank 1).

| Search method | Same words | Different words | All |
|---|---|---|---|
| Keyword search (BM25) | 100% (94%) | 42% (21%) | 69% (56%) |
| LSA, trained on these documents | 100% (94%) | 42% (21%) | 69% (56%) |
| Pretrained word vectors, averaged | 94% (71%) | 32% (26%) | 61% (47%) |
| Hybrid: BM25 + word vectors | 100% (94%) | 37% (26%) | 67% (58%) |
| **BM25 on a query rewritten by a language model** | **100% (82%)** | **100% (63%)** | **100% (72%)** |
| Hybrid: BM25 on original + rewritten | 100% (94%) | 58% (47%) | 78% (69%) |

- Keyword search is near perfect when the customer uses the document's words and fails more
  than half the time when they do not. That gap is the whole problem.
- Cheap "meaning" methods did not close it. Averaged word vectors were worse than keywords.
- Asking a model to rewrite the question into help-center vocabulary first, then running the
  same keyword search, put the right passage in the top 3 every time. The model never saw the
  documents.
- Blending the original and rewritten queries was worse than the rewritten query alone. More
  machinery is not automatically better; measure it.
- Adding each article's title to its passages lifted the rewritten method from 89% to 100%
  top-3.

## Result: answering from the passages

Claude Haiku 5.5 answered 42 questions from the top 3 passages for each: the 36 above plus 6
with no answer anywhere in the documents.

| Outcome | Count |
|---|---|
| Correct, citing the right passage | 35 of 36 |
| Declined although the passage was there (asked about a "feather cushion", passage says "down pillows") | 1 of 36 |
| Unanswerable questions correctly declined | 6 of 6 |
| Made something up | 0 |

## Honest notes

- Not run here: transformer sentence embeddings, the standard dense method today. The model
  download host was blocked in the build environment. The backend is written
  (`SentenceEmbeddings`) and marked [UNRUN]; try
  `uv run --with fastembed python projects/08-document-search/doc_search.py evaluate`.
- The corpus is small (36 passages) and I wrote both the documents and the questions.
- Answers are graded by checking for a key phrase and the cited passage. The first pass marked
  one correct answer wrong ("does not match" vs the expected "do not match"); I loosened that
  key phrase. String-match grading needs its failures read by a person.
- One model run for rewrites and one for answers. No repeat trials.

## Run

```bash
uv sync --group vectors      # optional: adds the pretrained word vectors
uv run python projects/08-document-search/doc_search.py evaluate
uv run python projects/08-document-search/doc_search.py grade
uv run pytest projects/08-document-search
```
