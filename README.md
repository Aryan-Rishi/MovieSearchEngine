# Hybrid Semantic Search Engine

Keyword search, meaning-based search, and the best of both. Personal project, January–April 2026.

[Project page](https://www.aryanrishi.com/projects/movie-search)

A search engine over **1M+ movies** from the IMDB and TMDB datasets, combining three complementary retrieval strategies -- lexical BM25, semantic vector search, and a hybrid fusion of both -- behind a Streamlit UI.

Built to explore how modern hybrid retrieval (the same pattern that powers production RAG systems) behaves on a real-world, messy, long-tail corpus.

<p align="center">
  <img src="media/search_ui.webp" alt="The Streamlit search interface with a grid of movie results" width="720">
  <br>
  <em>Search across 1M+ films with three retrieval modes.</em>
</p>

| **1M+** | **3** | **&lt; 100 ms** |
|:---:|:---:|:---:|
| deduplicated films indexed from IMDB and TMDB | retrieval modes: lexical, semantic and hybrid | hybrid query latency over the full index, with an embedding cache |

---

## Why hybrid search?

Pure lexical search (BM25) is fast and exact, but fails when the query and document share no vocabulary -- searching for `"feel-good comedy"` misses movies whose descriptions say `"uplifting"` or `"light-hearted"`.

Pure semantic search (dense vectors) captures meaning, but can drift on proper nouns, rare titles, and short keyword queries -- searching for `"Pulp Fiction"` semantically is noisier than an exact term match.

**Hybrid search fuses both** using Reciprocal Rank Fusion (RRF). Each mode's ranked list contributes, and documents ranked highly in either list -- especially both -- rise to the top. The effect is visible in the gallery below: the same `"comedy"` query returns meaningfully different top-10s across modes.

---

## Search modes

### Lexical (BM25)

`multi_match` over `Title` and `Description`. Classical term-frequency scoring -- great for exact titles, franchise names, and unique keywords. Scores are min-max normalised across the result set so they're comparable to the semantic side during fusion.

### Semantic (kNN over dense vectors)

Descriptions are embedded with [`sentence-transformers/all-mpnet-base-v2`](https://huggingface.co/sentence-transformers/all-mpnet-base-v2) into 768-dim vectors and indexed with Elasticsearch's `dense_vector` field using **int8 HNSW quantisation** (`m=16`, `ef_construction=200`, cosine similarity). At query time the input is encoded by the same model and searched with `knn` (`num_candidates=200` by default, tunable in the UI).

Query embeddings are memoised in an in-process LRU cache (`QUERY_CACHE_SIZE`, default 256) so repeat queries skip the model call entirely.

### Hybrid (Reciprocal Rank Fusion)

Runs lexical and semantic queries **in parallel** via a 2-worker `ThreadPoolExecutor`, then fuses their ranked lists with RRF:

```
rrf_score(doc) = Σ  1 / (k + rank_i(doc))
                 i
```

where `k = 60` (the conventional RRF constant from Cormack et al. 2009) and `i` ranges over the contributing lists. Rank-based fusion side-steps the need to normalise BM25 and cosine scores onto the same scale.

### Same query, three answers

The query `"comedy"` under each mode: literal keyword matches, meaning-based matches, and the fused ranking.

| Lexical | Semantic | Hybrid |
|:---:|:---:|:---:|
| <img src="media/comedy_lexical.webp" alt="Top results for comedy in lexical mode" width="270"> | <img src="media/comedy_semantic.webp" alt="Top results for comedy in semantic mode" width="270"> | <img src="media/comedy_hybrid.webp" alt="Top results for comedy in hybrid mode" width="270"> |

---

## Architecture

```
searchApp.py        Streamlit UI -- sidebar controls + results grid + debug mode
search.py           Search logic: lexical_search, semantic_search, hybrid_search, RRF
data_pipeline.py    Kaggle download, clean, vectorise (with parquet cache), bulk-ingest
indexMapping.py     Elasticsearch index schema (int8_hnsw dense_vector + metadata fields)
config.py           Centralised env-var loader (.env via python-dotenv)
components.py       Streamlit result-card / layout components
styles.py           UI theming
indexData.ipynb     Orchestration notebook for the full ingestion pipeline
benchmark.py        Latency harness -- p50/p95/p99/mean per mode
```

### Data pipeline

1. **Download** IMDB (Kaggle) and TMDB datasets.
2. **Clean + normalise** -- strip nulls, coerce year types, normalise TMDB schema to match IMDB.
3. **Deduplicate** on `(Title, Year)` across the two sources; the document `_id` in ES is also `{Title}_{Year}`.
4. **Vectorise** descriptions with `all-mpnet-base-v2` and cache the result to `vectorCache.parquet` (~4.4 GB) so re-ingestion skips the expensive encoding step.
5. **Create index** with `replicas=0` and `refresh_interval=-1` for throughput, then bulk-ingest, then restore sensible defaults.

### Index mapping (abridged)

<details>
<summary>Elasticsearch field types and the int8 HNSW settings</summary>

```python
{
  "Title":       {"type": "text"},
  "Description": {"type": "text"},
  "Year":        {"type": "long"},
  "Rating":      {"type": "float"},
  "Poster":      {"type": "text"},
  "DescriptionVector": {
    "type": "dense_vector",
    "dims": 768,
    "index": True,
    "similarity": "cosine",
    "index_options": {
      "type": "int8_hnsw",
      "m": 16,
      "ef_construction": 200
    }
  }
}
```

`int8_hnsw` trades a small amount of recall for ~4x smaller vector storage vs. `float` HNSW, which matters at the 1M-document scale. All results additionally filter on `Poster` to only return documents with a usable poster URL so the UI stays visually consistent.

</details>

---

## Tech stack

| Layer         | Choice |
|---------------|--------|
| UI            | Streamlit |
| Search index  | Elasticsearch 8+ (`dense_vector` + `int8_hnsw`) |
| Embeddings    | `sentence-transformers/all-mpnet-base-v2` (768-dim) |
| Fusion        | Reciprocal Rank Fusion (k=60) |
| Parallelism   | `concurrent.futures.ThreadPoolExecutor` |
| Dataset       | IMDB + TMDB (Kaggle) |
| Language      | Python 3.11 |
| CI            | GitHub Actions (`pytest`) |

---

## Quickstart

### 1. Install

```bash
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# edit .env with your Elasticsearch credentials
```

<details>
<summary>All environment variables</summary>

| Variable           | Default                    | Description |
|--------------------|----------------------------|-------------|
| `ES_URL`           | `https://localhost:9200`   | Elasticsearch URL |
| `ES_USER`          | `elastic`                  | Username |
| `ES_PASSWORD`      | `changeme`                 | Password |
| `ES_CA_CERT_PATH`  | _(empty)_                  | Path to `http_ca.crt` for self-signed certs |
| `INDEX_NAME`       | `all_movies`               | Index name |
| `MODEL_NAME`       | `all-mpnet-base-v2`        | Sentence-transformer model |
| `QUERY_CACHE_SIZE` | `256`                      | LRU entries for query embeddings |
| `DATASET_SOURCE`   | `imdb`                     | `imdb`, `tmdb`, or `both` |

</details>

### 3. Ingest

Run `indexData.ipynb` top-to-bottom. It will:

1. Download raw datasets (skipped if `vectorCache.parquet` already exists).
2. Create the `all_movies` index with the mapping above.
3. Bulk-ingest ~1M documents.

First run takes a while (vectorisation is the bottleneck). Subsequent runs read the parquet cache and ingest in minutes.

### 4. Run the app

```bash
streamlit run searchApp.py
```

The sidebar lets you choose the search mode, `top_k`, and `num_candidates` (for the kNN side). Debug mode surfaces raw ES JSON and per-stage timings.

---

## Testing

61 tests live in `tests/test_search.py` and `tests/test_data_pipeline.py`. The Elasticsearch client and sentence-transformer model are both mocked -- tests run in seconds with no external dependencies.

```bash
pytest -v
```

GitHub Actions runs `pytest --tb=short` on Python 3.11 for every push and pull request. See `.github/workflows/ci.yml`.

---

## Benchmarks

```bash
python benchmark.py
```

The harness runs **21 queries x 5 iterations** (the first iteration per mode is a warmup and is discarded) and reports p50, p95, p99, and mean latency per search mode. Query mix spans short keywords (`"tennis"`, `"horror"`), common phrases (`"romantic comedy"`, `"heist"`), and long natural-language queries (`"a detective solves a murder mystery in a small town"`).

---

## Key design decisions

<details>
<summary>Why RRF, parallel queries, int8 quantisation, caching and idempotent IDs</summary>

- **RRF, not weighted score blending** -- avoids the headache of calibrating BM25's unbounded scores against cosine similarity's `[0, 1]` range, and is robust to either side producing an outlier score.
- **Parallel hybrid execution** -- the two ES queries are independent, so running them concurrently cuts hybrid latency to roughly `max(lexical, semantic)` rather than their sum.
- **int8 HNSW quantisation** -- chosen to keep the 1M-vector index memory-resident on a 16 GB machine; the quality hit vs. full-precision is minimal for `all-mpnet-base-v2` embeddings at this scale.
- **LRU query cache** -- inference, not retrieval, dominates semantic latency; caching embeddings for repeat queries is the cheapest latency win available.
- **Poster-URL filter in every query** -- pushes presentation constraints into ES rather than post-filtering in Python, which would force oversampling.
- **Document IDs as `{Title}_{Year}`** -- gives free deduplication when merging IMDB and TMDB, and makes re-ingestion idempotent.
- **`replicas=0` + `refresh_interval=-1` during bulk load** -- standard ES ingestion hot path; restored after the bulk completes.

</details>
