import logging
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

from config import QUERY_CACHE_SIZE

logger = logging.getLogger(__name__)

_query_cache: OrderedDict[str, list] = OrderedDict()


def _cached_encode(model, query):
    """Return cached embedding for query, computing and caching on miss."""
    if query in _query_cache:
        _query_cache.move_to_end(query)
        return _query_cache[query]
    embedding = model.encode(query)
    _query_cache[query] = embedding
    if len(_query_cache) > QUERY_CACHE_SIZE:
        _query_cache.popitem(last=False)
    return embedding


def semantic_search(es, model, query, top_k, index_name, num_candidates=200):
    """Perform semantic search using vector embeddings."""
    t0 = time.perf_counter()
    query_embedding = _cached_encode(model, query)
    t_encode = time.perf_counter()
    res = es.search(
        index=index_name,
        knn={
            "field": "DescriptionVector",
            "query_vector": query_embedding,
            "k": top_k,
            "num_candidates": num_candidates,
            "filter": {
                "bool": {
                    "must": {"wildcard": {"Poster": "http*"}},
                    "must_not": {"wildcard": {"Poster": "*None*"}},
                }
            },
        },
        source=["Title", "Description", "Poster", "Year", "Rating"],
        request_timeout=30,
    )
    t_es = time.perf_counter()

    hits = res["hits"]["hits"]
    results = [
        {
            "Title": hit["_source"]["Title"],
            "Description": hit["_source"]["Description"],
            "Poster": hit["_source"].get("Poster"),
            "Year": hit["_source"].get("Year"),
            "Rating": hit["_source"].get("Rating"),
            "Score": hit["_score"],
        }
        for hit in hits
    ]
    logger.debug(
        "semantic_search: encode=%.1fms es=%.1fms total=%.1fms hits=%d",
        (t_encode - t0) * 1000, (t_es - t_encode) * 1000, (t_es - t0) * 1000, len(results),
    )
    return results, hits


def lexical_search(es, query, top_k, index_name):
    """Perform lexical search using BM25."""
    t0 = time.perf_counter()
    res = es.search(
        index=index_name,
        query={
            "bool": {
                "must": {
                    "multi_match": {
                        "query": query,
                        "fields": ["Title", "Description"],
                    }
                },
                "filter": {
                    "bool": {
                        "must": {"wildcard": {"Poster": "http*"}},
                        "must_not": {"wildcard": {"Poster": "*None*"}},
                    }
                },
            }
        },
        size=top_k,
        _source=["Title", "Description", "Poster", "Year", "Rating"],
    )
    t_es = time.perf_counter()
    hits = res["hits"]["hits"]
    if not hits:
        logger.debug("lexical_search: es=%.1fms hits=0", (t_es - t0) * 1000)
        return [], []

    max_bm25_score = max(hit["_score"] for hit in hits)
    for hit in hits:
        hit["_normalized_score"] = hit["_score"] / max_bm25_score

    results = [
        {
            "Title": hit["_source"]["Title"],
            "Description": hit["_source"]["Description"],
            "Poster": hit["_source"].get("Poster"),
            "Year": hit["_source"].get("Year"),
            "Rating": hit["_source"].get("Rating"),
            "Score": hit["_normalized_score"],
        }
        for hit in hits
    ]
    logger.debug("lexical_search: es=%.1fms hits=%d", (t_es - t0) * 1000, len(results))
    return results, hits


def reciprocal_rank_fusion(lexical_hits, semantic_hits, k=60):
    """Combine lexical and semantic search results using RRF."""
    rrf_scores = {}

    for rank, hit in enumerate(lexical_hits, start=1):
        doc_id = hit["_id"]
        score = 1 / (k + rank)
        if doc_id in rrf_scores:
            rrf_scores[doc_id]["rrf_score"] += score
        else:
            rrf_scores[doc_id] = {
                "Title": hit["_source"]["Title"],
                "Description": hit["_source"]["Description"],
                "Poster": hit["_source"].get("Poster"),
                "Year": hit["_source"].get("Year"),
                "Rating": hit["_source"].get("Rating"),
                "lexical_score": hit["_normalized_score"],
                "semantic_score": 0,
                "rrf_score": score,
            }

    for rank, hit in enumerate(semantic_hits, start=1):
        doc_id = hit["_id"]
        score = 1 / (k + rank)
        if doc_id in rrf_scores:
            rrf_scores[doc_id]["rrf_score"] += score
            rrf_scores[doc_id]["semantic_score"] = hit["_score"]
        else:
            rrf_scores[doc_id] = {
                "Title": hit["_source"]["Title"],
                "Description": hit["_source"]["Description"],
                "Poster": hit["_source"].get("Poster"),
                "Year": hit["_source"].get("Year"),
                "Rating": hit["_source"].get("Rating"),
                "lexical_score": 0,
                "semantic_score": hit["_score"],
                "rrf_score": score,
            }

    sorted_results = sorted(
        rrf_scores.values(), key=lambda x: x["rrf_score"], reverse=True
    )
    return sorted_results


def hybrid_search(es, model, query, lexical_top_k, semantic_top_k, index_name, final_top_k=None, num_candidates=200):
    """Perform hybrid search combining lexical and semantic methods."""
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=2) as executor:
        lex_future = executor.submit(lexical_search, es, query, lexical_top_k, index_name)
        sem_future = executor.submit(semantic_search, es, model, query, semantic_top_k, index_name, num_candidates)
        _, lexical_hits = lex_future.result()
        _, semantic_hits = sem_future.result()
    combined_results = reciprocal_rank_fusion(lexical_hits, semantic_hits, k=60)
    t_total = time.perf_counter()
    logger.debug("hybrid_search: total=%.1fms hits=%d", (t_total - t0) * 1000, len(combined_results))

    if final_top_k:
        return combined_results[:final_top_k]
    return combined_results
