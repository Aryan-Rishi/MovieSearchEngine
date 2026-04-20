import hashlib
import logging
import os

import pandas as pd
from elasticsearch import helpers

from indexMapping import indexMapping

# Elasticsearch hard-limits the _id field to 512 bytes.
_ES_ID_MAX_BYTES = 512


def _make_doc_id(title, year):
    """Build a deterministic doc id, falling back to a hash if too long for ES."""
    candidate = f"{title}_{year}"
    if len(candidate.encode("utf-8")) <= _ES_ID_MAX_BYTES:
        return candidate
    digest = hashlib.sha1(candidate.encode("utf-8")).hexdigest()
    return f"{year}_{digest}"

logger = logging.getLogger(__name__)


def import_data():
    """Download dataset from Kaggle and return path to CSV file."""
    import kagglehub
    logger.info("Downloading dataset from Kaggle")
    path = kagglehub.dataset_download("amanbarthwal/imdb-movies-data")
    csv_file = os.path.join(path, "imdb-movies-dataset.csv")
    logger.info("Dataset downloaded to %s", csv_file)
    return csv_file


def cleanup_data(file_name, file_type):
    """Load and clean dataset, filling NaN values."""
    logger.info("Loading %s file: %s", file_type, file_name)
    if file_type == "csv":
        df = pd.read_csv(file_name)
    elif file_type == "parquet":
        df = pd.read_parquet(file_name)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    string_cols = df.select_dtypes(include=["object"]).columns
    df[string_cols] = df[string_cols].fillna("None")

    # Strip commas from numeric-looking string columns (e.g. "28,744") before coercion
    for col in string_cols:
        if col in ("Votes", "Review Count", "Duration (min)"):
            df[col] = pd.to_numeric(df[col].str.replace(",", ""), errors="coerce")

    numeric_cols = df.select_dtypes(include=["number"]).columns
    df[numeric_cols] = df[numeric_cols].fillna(0)

    logger.info("Cleaned dataframe: %d rows", len(df))
    return df


def vectorize(df, cache_file, model):
    """Vectorize descriptions using sentence transformer model."""
    logger.info("Vectorizing %d descriptions", len(df))
    descriptions = df["Description"].tolist()
    vectors = model.encode(descriptions, batch_size=64, show_progress_bar=True)
    df["DescriptionVector"] = list(vectors)
    df.to_parquet(cache_file)
    logger.info("Vectors cached to %s", cache_file)
    return df


def create_index(es, index_name, force=False):
    """Create Elasticsearch index. If force=True, delete existing index first."""
    if es.indices.exists(index=index_name):
        if force:
            logger.info("Deleting existing index %s (force=True)", index_name)
            es.indices.delete(index=index_name)
        else:
            logger.info("Index %s already exists, skipping creation", index_name)
            return
    logger.info("Creating index %s", index_name)
    es.indices.create(
        index=index_name,
        mappings=indexMapping,
        settings={
            "index": {
                "number_of_replicas": 0,
                "refresh_interval": "-1",
            }
        },
        request_timeout=60,
    )


def _generate_actions(df, index_name):
    """Yield bulk-index actions from a dataframe (bounded memory)."""
    for record in df.to_dict("records"):
        yield {
            "_index": index_name,
            "_id": _make_doc_id(record["Title"], record["Year"]),
            "_source": record,
        }


def ingest_data(es, df, index_name, chunk_size=5000, thread_count=6):
    """Bulk ingest dataframe records into Elasticsearch."""
    logger.info("Ingesting %d documents into %s", len(df), index_name)
    success = 0
    errors = []
    for ok, item in helpers.parallel_bulk(
        es, _generate_actions(df, index_name),
        chunk_size=chunk_size, thread_count=thread_count,
        raise_on_error=False, request_timeout=120,
    ):
        if ok:
            success += 1
        else:
            errors.append(item)
    if errors:
        logger.warning("%d documents failed to index (out of %d)", len(errors), len(df))
        for err in errors[:3]:
            logger.warning("Sample error: %s", err)
    logger.info("Bulk ingestion complete: %d indexed", success)


def finalize_index(es, index_name):
    """Restore refresh interval and kick off force-merge (non-blocking)."""
    logger.info("Finalizing index %s", index_name)
    es.indices.put_settings(
        index=index_name,
        settings={"index": {"refresh_interval": "1s"}},
        request_timeout=60,
    )
    # wait_for_completion=False: ES runs force-merge as a background task so
    # we don't hold the HTTP connection open for the ~10-20 min merge of HNSW
    # graphs. Poll _tasks?actions=*forcemerge* if you need to check progress.
    es.indices.forcemerge(
        index=index_name,
        max_num_segments=1,
        wait_for_completion=False,
        request_timeout=60,
    )
    logger.info("Index %s finalize initiated (force-merge running in background)", index_name)


def import_tmdb_data():
    """Download TMDB dataset from Kaggle and return path to CSV file."""
    import kagglehub
    logger.info("Downloading TMDB dataset from Kaggle")
    path = kagglehub.dataset_download("asaniczka/tmdb-movies-dataset-2023-930k-movies")
    csv_file = os.path.join(path, "TMDB_movie_dataset_v11.csv")
    logger.info("TMDB dataset downloaded to %s", csv_file)
    return csv_file


def normalize_tmdb(df):
    """Map TMDB columns to the existing IMDB schema."""
    normalized = pd.DataFrame()
    normalized["Title"] = df["title"]
    normalized["Description"] = df["overview"]
    normalized["Year"] = pd.to_datetime(df["release_date"], errors="coerce").dt.year.fillna(0).astype(int)
    normalized["Rating"] = df["vote_average"]
    normalized["Genre"] = df["genres"]
    normalized["Poster"] = "https://image.tmdb.org/t/p/w500" + df["poster_path"].fillna("")

    for col, default in [
        ("Certificate", "None"), ("Duration (min)", 0), ("Metascore", 0),
        ("Director", "None"), ("Cast", "None"), ("Votes", 0),
        ("Review Count", 0), ("Review Title", "None"), ("Review", "None"),
    ]:
        normalized[col] = default

    return normalized


def merge_datasets(imdb_df, tmdb_df):
    """Concatenate IMDB and TMDB data, deduplicate on (Title, Year) keeping IMDB."""
    combined = pd.concat([imdb_df, tmdb_df], ignore_index=True)
    combined = combined.drop_duplicates(subset=["Title", "Year"], keep="first")
    logger.info("Merged dataset: %d unique movies", len(combined))
    return combined
