"""Search quality is a number. These tests pin the numbers that the README quotes."""

from __future__ import annotations

import numpy as np
import pytest
from doc_search import (
    BM25,
    HERE,
    REWRITTEN,
    evaluate,
    fuse,
    grade_answers,
    load_passages,
    load_questions,
    load_rewrites,
    rank,
)


def test_bm25_puts_the_passage_with_the_rare_shared_word_first():
    bm25 = BM25(["the cat sat on the mat", "dogs chase cats", "a treatise on rust removal"])
    assert rank(bm25.scores("how to remove rust"))[0] == 2


def test_fusion_rewards_agreement_between_rankers():
    a, b = np.array([0, 1, 2, 3]), np.array([1, 0, 3, 2])
    assert set(fuse(a, b)[:2]) == {0, 1}
    assert fuse(np.array([2, 0, 1]), np.array([2, 1, 0]))[0] == 2


def test_every_question_points_at_a_real_passage_and_each_passage_has_one():
    ids = {p.id for p in load_passages()}
    golds = [q["gold"] for q in load_questions()["questions"]]
    assert set(golds) == ids and len(golds) == len(ids)


@pytest.fixture(scope="module")
def results():
    return evaluate(with_title=True)


def test_keyword_search_is_strong_on_shared_words_and_weak_on_different_words(results):
    bm25 = results["keyword (BM25)"]
    assert bm25["same_words"]["recall_at_3"] == 1.0
    assert bm25["different_words"]["recall_at_1"] < 0.5  # the vocabulary gap


def test_model_rewritten_queries_close_the_vocabulary_gap(results):
    if not load_rewrites():
        pytest.skip("no recorded rewrites")
    assert results[REWRITTEN]["different_words"]["recall_at_3"] >= 0.95
    assert (
        results[REWRITTEN]["all"]["recall_at_3"] > results["keyword (BM25)"]["all"]["recall_at_3"]
    )


def test_recorded_answers_never_invent_an_answer():
    files = sorted((HERE / "responses").glob("*/answers.json"))
    if not files:
        pytest.skip("no recorded answers")
    g = grade_answers(files[0])
    assert g.get("unanswerable_made_something_up", 0) == 0
    assert g["correct_with_right_source"] / g["answerable"] >= 0.9
