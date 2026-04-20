from unittest.mock import MagicMock, patch

import pytest

from search import (
    _cached_encode, _query_cache,
    hybrid_search, lexical_search, reciprocal_rank_fusion, semantic_search,
)
from tests.conftest import make_hit


# --- reciprocal_rank_fusion ---

def test_rrf_merges_results():
    lex_hits = [make_hit("1", "A", "desc a", 1.0, normalized_score=1.0)]
    sem_hits = [make_hit("2", "B", "desc b", 0.9)]
    results = reciprocal_rank_fusion(lex_hits, sem_hits)
    ids = [r["Title"] for r in results]
    assert "A" in ids
    assert "B" in ids


def test_rrf_handles_overlap():
    hit = make_hit("1", "A", "desc a", 0.8, normalized_score=1.0)
    results = reciprocal_rank_fusion([hit], [hit])
    assert len(results) == 1
    # Score should be sum of two RRF contributions: 1/(60+1) + 1/(60+1)
    expected = 2 / 61
    assert abs(results[0]["rrf_score"] - expected) < 1e-9


def test_rrf_empty_inputs():
    assert reciprocal_rank_fusion([], []) == []


def test_rrf_empty_lexical():
    sem_hits = [make_hit("1", "A", "desc", 0.9)]
    results = reciprocal_rank_fusion([], sem_hits)
    assert len(results) == 1
    assert results[0]["lexical_score"] == 0


def test_rrf_empty_semantic():
    lex_hits = [make_hit("1", "A", "desc", 1.0, normalized_score=1.0)]
    results = reciprocal_rank_fusion(lex_hits, [])
    assert len(results) == 1
    assert results[0]["semantic_score"] == 0


def test_rrf_propagates_year_and_rating():
    lex_hits = [make_hit("1", "A", "desc", 1.0, normalized_score=1.0, year=2000, rating=8.0)]
    sem_hits = [make_hit("2", "B", "desc", 0.9, year=2010, rating=7.5)]
    results = reciprocal_rank_fusion(lex_hits, sem_hits)
    by_title = {r["Title"]: r for r in results}
    assert by_title["A"]["Year"] == 2000
    assert by_title["A"]["Rating"] == 8.0
    assert by_title["B"]["Year"] == 2010
    assert by_title["B"]["Rating"] == 7.5


def test_rrf_sorted_by_score():
    lex_hits = [
        make_hit("1", "A", "desc", 1.0, normalized_score=1.0),
        make_hit("2", "B", "desc", 0.5, normalized_score=0.5),
    ]
    sem_hits = [make_hit("1", "A", "desc", 0.9)]  # doc 1 appears in both
    results = reciprocal_rank_fusion(lex_hits, sem_hits)
    assert results[0]["Title"] == "A"  # highest combined RRF score


# --- semantic_search ---

def test_semantic_search_calls_es_correctly(mock_es, mock_model):
    mock_es.search.return_value = {
        "hits": {
            "hits": [
                make_hit("1", "Movie A", "A great film", 0.95, year=2020, rating=8.5)
            ]
        }
    }
    results, hits = semantic_search(mock_es, mock_model, "action film", 5, "test_index")

    mock_model.encode.assert_called_once_with("action film")
    mock_es.search.assert_called_once()
    call_kwargs = mock_es.search.call_args[1]
    assert call_kwargs["index"] == "test_index"
    assert call_kwargs["knn"]["field"] == "DescriptionVector"
    assert call_kwargs["knn"]["k"] == 5
    assert "Year" in call_kwargs["source"]
    assert "Rating" in call_kwargs["source"]

    assert len(results) == 1
    assert results[0]["Title"] == "Movie A"
    assert results[0]["Score"] == 0.95
    assert results[0]["Year"] == 2020
    assert results[0]["Rating"] == 8.5


def test_semantic_search_returns_empty_on_no_hits(mock_es, mock_model):
    mock_es.search.return_value = {"hits": {"hits": []}}
    results, hits = semantic_search(mock_es, mock_model, "query", 5, "idx")
    assert results == []
    assert hits == []


# --- lexical_search ---

def test_lexical_search_normalizes_scores(mock_es):
    mock_es.search.return_value = {
        "hits": {
            "hits": [
                make_hit("1", "A", "desc", 10.0, year=1999, rating=7.2),
                make_hit("2", "B", "desc", 5.0, year=2005, rating=6.0),
            ]
        }
    }
    results, hits = lexical_search(mock_es, "tennis", 5, "test_index")

    assert results[0]["Score"] == pytest.approx(1.0)
    assert results[1]["Score"] == pytest.approx(0.5)
    assert results[0]["Year"] == 1999
    assert results[0]["Rating"] == 7.2


def test_lexical_search_empty_results(mock_es):
    mock_es.search.return_value = {"hits": {"hits": []}}
    results, hits = lexical_search(mock_es, "nothing", 5, "idx")
    assert results == []
    assert hits == []


# --- hybrid_search ---

def test_hybrid_search_delegates(mock_es, mock_model):
    hit_a = make_hit("1", "A", "desc", 0.9, normalized_score=1.0)
    hit_b = make_hit("2", "B", "desc", 0.8, normalized_score=0.8)

    def fake_search(index, **kwargs):
        if "knn" in kwargs:
            return {"hits": {"hits": [hit_a]}}
        return {"hits": {"hits": [hit_b]}}

    mock_es.search.side_effect = fake_search
    results = hybrid_search(mock_es, mock_model, "query", 5, 5, "idx")
    titles = {r["Title"] for r in results}
    assert "A" in titles
    assert "B" in titles


def test_hybrid_search_final_top_k(mock_es, mock_model):
    hits = [make_hit(str(i), f"Movie {i}", "desc", 0.9 - i * 0.1, normalized_score=1.0 - i * 0.1) for i in range(5)]

    mock_es.search.return_value = {"hits": {"hits": hits}}
    results = hybrid_search(mock_es, mock_model, "query", 5, 5, "idx", final_top_k=2)
    assert len(results) == 2


# --- query cache (Phase 1A) ---

def test_query_cache_hit(mock_model):
    _query_cache.clear()
    _cached_encode(mock_model, "hello")
    _cached_encode(mock_model, "hello")
    mock_model.encode.assert_called_once_with("hello")


def test_query_cache_miss(mock_model):
    _query_cache.clear()
    _cached_encode(mock_model, "aaa")
    _cached_encode(mock_model, "bbb")
    assert mock_model.encode.call_count == 2


# --- default num_candidates (Phase 1B) ---

def test_default_num_candidates(mock_es, mock_model):
    mock_es.search.return_value = {"hits": {"hits": []}}
    semantic_search(mock_es, mock_model, "q", 5, "idx")
    call_kwargs = mock_es.search.call_args[1]
    assert call_kwargs["knn"]["num_candidates"] == 200


# --- hybrid parallel (Phase 1C) ---

def test_hybrid_parallel_both_called(mock_es, mock_model):
    hit_a = make_hit("1", "A", "desc", 0.9, normalized_score=1.0)
    hit_b = make_hit("2", "B", "desc", 0.8, normalized_score=0.8)

    def fake_search(index, **kwargs):
        if "knn" in kwargs:
            return {"hits": {"hits": [hit_a]}}
        return {"hits": {"hits": [hit_b]}}

    mock_es.search.side_effect = fake_search
    results = hybrid_search(mock_es, mock_model, "query", 5, 5, "idx")
    # Both lexical and semantic should have been called (at least 2 ES search calls)
    assert mock_es.search.call_count >= 2
    titles = {r["Title"] for r in results}
    assert "A" in titles
    assert "B" in titles
