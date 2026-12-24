"""Document search for question answering (the "R" in RAG), measured.

A language model can only answer from the passages you hand it, so retrieval quality
sets the ceiling. This file builds four retrievers, grades each on 36 questions with a
known correct passage, and then grades a model's answers written from the top passages.

    uv run python projects/08-document-search/doc_search.py evaluate
    uv run python projects/08-document-search/doc_search.py rewrite-prompt  # query-rewrite task
    uv run python projects/08-document-search/doc_search.py prompt          # answer task
    uv run python projects/08-document-search/doc_search.py grade           # grade responses/
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

HERE = Path(__file__).resolve().parent
STOP = set(
    "a an and are as at be but by can do does for from have how i if in is it me my of "
    "on or so that the them this to was we what when where which who will with you your "
    "our us am not no any".split()
)
NOT_FOUND = "NOT_FOUND"
REWRITTEN = "BM25 on model-rewritten query"


@dataclass(frozen=True)
class Passage:
    id: str  # "returns.2"
    title: str
    text: str


def load_passages() -> list[Passage]:
    docs = yaml.safe_load((HERE / "corpus.yml").read_text())["documents"]
    return [
        Passage(f"{d['id']}.{i}", d["title"], p)
        for d in docs
        for i, p in enumerate(d["passages"], start=1)
    ]


def load_questions() -> dict:
    return yaml.safe_load((HERE / "questions.yml").read_text())


def tokenize(text: str) -> list[str]:
    """Lowercase words, drop filler words, strip a plural 's'. Deliberately simple."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOP]


# ---- retrievers: each ranks all passages for a query, best first -----------------------


class BM25:
    """Keyword search. Rewards rare shared words, with diminishing returns for repeats."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lengths = np.array([sum(d.values()) for d in self.docs])
        self.avg_len, self.k1, self.b = self.lengths.mean(), k1, b
        n, df = len(texts), Counter(term for d in self.docs for term in d)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> np.ndarray:
        out = np.zeros(len(self.docs))
        for term in set(tokenize(query)):
            if term not in self.idf:
                continue
            tf = np.array([d[term] for d in self.docs])
            norm = tf + self.k1 * (1 - self.b + self.b * self.lengths / self.avg_len)
            out += self.idf[term] * tf * (self.k1 + 1) / norm
        return out


class LSA:
    """Meaning from co-occurrence: compress word counts into a few dense dimensions."""

    def __init__(self, texts: list[str], dims: int = 24) -> None:
        self.tfidf = TfidfVectorizer(tokenizer=tokenize, token_pattern=None)
        self.svd = TruncatedSVD(n_components=dims, random_state=0)
        self.matrix = _unit(self.svd.fit_transform(self.tfidf.fit_transform(texts)))

    def scores(self, query: str) -> np.ndarray:
        return self.matrix @ _unit(self.svd.transform(self.tfidf.transform([query])))[0]


class WordVectors:
    """Meaning from pretrained word vectors: a text is the average of its word vectors.

    "send it back" and "return" land close together even though they share no words.
    Needs the optional group: uv sync --group vectors
    """

    def __init__(self, texts: list[str]) -> None:
        import en_core_web_md

        self.vocab = en_core_web_md.load(
            exclude=["parser", "ner", "tagger", "lemmatizer", "attribute_ruler"]
        ).vocab
        self.matrix = _unit(np.array([self._embed(t) for t in texts]))

    def _embed(self, text: str) -> np.ndarray:
        words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]
        vecs = [self.vocab[w].vector for w in words if self.vocab[w].has_vector]
        return np.mean(vecs, axis=0) if vecs else np.zeros(self.vocab.vectors_length)

    def scores(self, query: str) -> np.ndarray:
        return self.matrix @ _unit(self._embed(query)[None, :])[0]


def _unit(m: np.ndarray) -> np.ndarray:
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)


def rank(scores: np.ndarray) -> np.ndarray:
    return np.argsort(-scores, kind="stable")


def fuse(*rankings: np.ndarray, k: int = 60) -> np.ndarray:
    """Reciprocal rank fusion: add up 1 / (k + position) across rankers. No tuning needed."""
    total = np.zeros(len(rankings[0]))
    for r in rankings:
        total[r] += 1.0 / (k + np.arange(1, len(r) + 1))
    return rank(total)


class SentenceEmbeddings:
    """Transformer sentence embeddings, the standard choice for dense retrieval today.

    [UNRUN: the model download host was blocked where this was built.]
    Try it with: uv run --with fastembed python projects/08-document-search/doc_search.py evaluate
    """

    def __init__(self, texts: list[str], model: str = "BAAI/bge-small-en-v1.5") -> None:
        from fastembed import TextEmbedding

        self.model = TextEmbedding(model)
        self.matrix = _unit(np.array(list(self.model.embed(texts))))

    def scores(self, query: str) -> np.ndarray:
        return self.matrix @ _unit(np.array(list(self.model.embed([query]))))[0]


def load_rewrites() -> dict[str, str]:
    """Search queries a language model wrote for each question, if any have been recorded."""
    files = sorted((HERE / "responses").glob("*/rewrites.json"))
    if not files:
        return {}
    return {r["id"]: r["search_query"] for r in json.loads(files[0].read_text())}


def rewrite_prompt() -> str:
    qs = load_questions()
    lines = "\n".join(f"{q['id']}: {q['ask']}" for q in qs["questions"] + qs["unanswerable"])
    return (
        "Fernwood Goods is an online home-goods retailer with a help center of short policy "
        "and product-care articles. For each customer question below, write a keyword search "
        "query that would find the right help-center passage: use the plain terms such an "
        "article would use, and add likely synonyms. 6 to 12 words, no punctuation. You have "
        "not seen the articles; work from the question alone.\n\n"
        'Return only a JSON array: [{"id": "s01", "search_query": "..."}, ...]\n\n' + lines + "\n"
    )


def word_vectors_available() -> bool:
    try:
        import en_core_web_md  # noqa: F401

        return True
    except ImportError:
        return False


def build_retrievers(passages: list[Passage], with_title: bool = True) -> dict:
    texts = [f"{p.title}. {p.text}" if with_title else p.text for p in passages]
    bm25, lsa = BM25(texts), LSA(texts)
    out = {
        "keyword (BM25)": lambda q: rank(bm25.scores(q)),
        "LSA (trained on these documents)": lambda q: rank(lsa.scores(q)),
    }
    if word_vectors_available():
        wv = WordVectors(texts)
        out["pretrained word vectors"] = lambda q: rank(wv.scores(q))
        out["hybrid (BM25 + word vectors)"] = lambda q: fuse(
            rank(bm25.scores(q)), rank(wv.scores(q))
        )
    rewrites = load_rewrites()
    if rewrites:
        by_question = {
            q["ask"]: rewrites[q["id"]]
            for group in load_questions().values()
            for q in group
            if q["id"] in rewrites
        }
        out[REWRITTEN] = lambda q: rank(bm25.scores(by_question.get(q, q)))
        out["hybrid (BM25 on original + rewritten query)"] = lambda q: fuse(
            rank(bm25.scores(q)), rank(bm25.scores(by_question.get(q, q)))
        )
    try:
        st = SentenceEmbeddings(texts)
        out["sentence embeddings"] = lambda q: rank(st.scores(q))
    except Exception:  # noqa: BLE001  optional backend: package or model not available
        pass
    return out


def best_retriever(retrievers: dict):
    return retrievers.get(REWRITTEN) or retrievers["keyword (BM25)"]


# ---- retrieval evaluation ---------------------------------------------------------------


def evaluate(with_title: bool = True) -> dict:
    passages = load_passages()
    ids = [p.id for p in passages]
    questions = load_questions()["questions"]
    results = {}
    for name, retrieve in build_retrievers(passages, with_title).items():
        rows = []
        for q in questions:
            position = [ids[i] for i in retrieve(q["ask"])].index(q["gold"]) + 1
            rows.append((q["style"], position))
        results[name] = {
            group: {
                "recall_at_1": float(np.mean([p == 1 for p in pos])),
                "recall_at_3": float(np.mean([p <= 3 for p in pos])),
                "mrr": float(np.mean([1 / p for p in pos])),
                "n": len(pos),
            }
            for group, pos in {
                "all": [p for _, p in rows],
                "same_words": [p for s, p in rows if s == "same_words"],
                "different_words": [p for s, p in rows if s == "different_words"],
            }.items()
        }
    return results


# ---- answer stage: a model answers from the top 3 passages ------------------------------


def answer_prompt() -> str:
    passages = load_passages()
    by_id = {p.id: p for p in passages}
    ids = [p.id for p in passages]
    retrieve = best_retriever(build_retrievers(passages))
    qs = load_questions()
    blocks = []
    for q in qs["questions"] + qs["unanswerable"]:
        top = [ids[i] for i in retrieve(q["ask"])[:3]]
        ctx = "\n".join(f"  [{pid}] {by_id[pid].title}: {by_id[pid].text}" for pid in top)
        blocks.append(f"QUESTION {q['id']}: {q['ask']}\nPASSAGES:\n{ctx}")
    return (
        "You are the help-desk assistant for Fernwood Goods. Answer each customer question "
        "using ONLY the passages listed under it. Keep each answer to one or two sentences "
        "and name the single passage id you relied on. If the passages do not contain the "
        f'answer, the answer must be exactly "{NOT_FOUND}" and the source must be null. '
        "Do not use outside knowledge.\n\n"
        'Return only a JSON array: [{"id": "s01", "answer": "...", "source": "returns.1"}, ...]'
        "\n\n" + "\n\n".join(blocks) + "\n"
    )


def grade_answers(path: Path) -> dict:
    qs = load_questions()
    answers = {a["id"]: a for a in json.loads(path.read_text())}
    passages = load_passages()
    ids = [p.id for p in passages]
    retrieve = best_retriever(build_retrievers(passages))
    out = Counter()
    for q in qs["questions"]:
        a = answers.get(q["id"], {})
        text, source = str(a.get("answer", "")), a.get("source")
        retrieved = q["gold"] in [ids[i] for i in retrieve(q["ask"])[:3]]
        if not retrieved:
            out[
                "passage_missing_and_model_abstained"
                if text.strip() == NOT_FOUND
                else "passage_missing_and_model_answered_anyway"
            ] += 1
        elif q["fact"].lower() in text.lower() and source == q["gold"]:
            out["correct_with_right_source"] += 1
        elif text.strip() == NOT_FOUND:
            out["abstained_though_passage_was_there"] += 1
        else:
            out["wrong_or_wrong_source"] += 1
    for q in qs["unanswerable"]:
        a = answers.get(q["id"], {})
        out[
            "unanswerable_abstained"
            if str(a.get("answer", "")).strip() == NOT_FOUND
            else "unanswerable_made_something_up"
        ] += 1
    return dict(out) | {"answerable": len(qs["questions"]), "unanswerable": len(qs["unanswerable"])}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["evaluate", "rewrite-prompt", "prompt", "grade"])
    args = ap.parse_args()
    (HERE / "results").mkdir(exist_ok=True)
    if args.cmd == "evaluate":
        res = {"with_title": evaluate(True), "without_title": evaluate(False)}
        (HERE / "results" / "retrieval.json").write_text(json.dumps(res, indent=2))
        for variant, table in res.items():
            print(f"\n{variant}")
            for name, groups in table.items():
                print(
                    f"  {name:34s} "
                    + "  ".join(
                        f"{g}: R@1 {m['recall_at_1']:.0%} R@3 {m['recall_at_3']:.0%}"
                        for g, m in groups.items()
                    )
                )
    elif args.cmd == "rewrite-prompt":
        (HERE / "prompts").mkdir(exist_ok=True)
        (HERE / "prompts" / "rewrite_task.md").write_text(rewrite_prompt())
        print("wrote prompts/rewrite_task.md")
    elif args.cmd == "prompt":
        (HERE / "prompts").mkdir(exist_ok=True)
        (HERE / "prompts" / "answer_task.md").write_text(answer_prompt())
        print("wrote prompts/answer_task.md")
    else:
        res = {
            p.parent.name: grade_answers(p)
            for p in sorted((HERE / "responses").glob("*/answers.json"))
        }
        (HERE / "results" / "answers.json").write_text(json.dumps(res, indent=2))
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
