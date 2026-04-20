from unittest.mock import MagicMock, call, patch

import pandas as pd
import pytest

from data_pipeline import (
    _make_doc_id, cleanup_data, create_index, ingest_data,
    finalize_index, normalize_tmdb, merge_datasets,
)
from indexMapping import indexMapping


# --- cleanup_data ---

def test_cleanup_fills_na_strings(tmp_path):
    csv = tmp_path / "test.csv"
    csv.write_text("Title,Description\nMovie A,Great film\nMovie B,\n")
    df = cleanup_data(str(csv), "csv")
    assert df.loc[1, "Description"] == "None"


def test_cleanup_fills_na_numbers(tmp_path):
    csv = tmp_path / "test.csv"
    csv.write_text("Title,Rating\nMovie A,8.5\nMovie B,\n")
    df = cleanup_data(str(csv), "csv")
    assert df.loc[1, "Rating"] == 0


def test_cleanup_invalid_type():
    with pytest.raises(ValueError, match="Unsupported file type"):
        cleanup_data("file.json", "json")


# --- create_index ---

def test_create_index_creates_when_missing():
    es = MagicMock()
    es.indices.exists.return_value = False
    create_index(es, "my_index")
    es.indices.create.assert_called_once()


def test_create_index_skips_when_exists_no_force():
    es = MagicMock()
    es.indices.exists.return_value = True
    create_index(es, "my_index", force=False)
    es.indices.delete.assert_not_called()
    es.indices.create.assert_not_called()


def test_create_index_with_force_deletes_and_recreates():
    es = MagicMock()
    es.indices.exists.return_value = True
    create_index(es, "my_index", force=True)
    es.indices.delete.assert_called_once_with(index="my_index")
    es.indices.create.assert_called_once()


# --- _make_doc_id ---

def test_make_doc_id_short_title():
    assert _make_doc_id("The Matrix", 1999) == "The Matrix_1999"


def test_make_doc_id_long_title_falls_back_to_hash():
    long_title = "A" * 600  # 600 bytes, exceeds 512-byte ES _id limit
    doc_id = _make_doc_id(long_title, 2024)
    assert len(doc_id.encode("utf-8")) <= 512
    assert doc_id.startswith("2024_")


def test_make_doc_id_long_multibyte_title_falls_back_to_hash():
    # Multi-byte UTF-8 chars can push a short-looking title over the byte limit
    long_title = "あ" * 200  # 600 bytes (3 bytes per char)
    doc_id = _make_doc_id(long_title, 2023)
    assert len(doc_id.encode("utf-8")) <= 512
    assert doc_id.startswith("2023_")


def test_make_doc_id_is_deterministic():
    assert _make_doc_id("A" * 600, 2024) == _make_doc_id("A" * 600, 2024)


# --- ingest_data ---

def test_ingest_uses_parallel_bulk():
    es = MagicMock()
    df = pd.DataFrame([
        {"Title": "Movie A", "Year": 2020, "Description": "desc a"},
        {"Title": "Movie B", "Year": 2021, "Description": "desc b"},
    ])
    with patch("data_pipeline.helpers") as mock_helpers:
        mock_helpers.parallel_bulk.return_value = iter([(True, {}), (True, {})])
        ingest_data(es, df, "my_index")
        mock_helpers.parallel_bulk.assert_called_once()
        _, actions = mock_helpers.parallel_bulk.call_args[0]
        action_list = list(actions)
        assert len(action_list) == 2
        assert action_list[0]["_id"] == "Movie A_2020"
        assert action_list[0]["_index"] == "my_index"


# --- index mapping (Phase 2A) ---

def test_mapping_has_int8_hnsw():
    vec_config = indexMapping["properties"]["DescriptionVector"]
    assert vec_config["index_options"]["type"] == "int8_hnsw"
    assert vec_config["index_options"]["m"] == 16
    assert vec_config["index_options"]["ef_construction"] == 200


# --- create_index settings (Phase 2B) ---

def test_create_index_passes_settings():
    es = MagicMock()
    es.indices.exists.return_value = False
    create_index(es, "my_index")
    call_kwargs = es.indices.create.call_args[1]
    settings = call_kwargs["settings"]["index"]
    assert settings["number_of_replicas"] == 0
    assert settings["refresh_interval"] == "-1"


# --- finalize_index (Phase 2B) ---

def test_finalize_index_restores_refresh():
    es = MagicMock()
    finalize_index(es, "my_index")
    es.indices.put_settings.assert_called_once()
    put_kwargs = es.indices.put_settings.call_args[1]
    assert put_kwargs["settings"]["index"]["refresh_interval"] == "1s"
    es.indices.forcemerge.assert_called_once_with(
        index="my_index",
        max_num_segments=1,
        wait_for_completion=False,
        request_timeout=60,
    )


# --- normalize_tmdb (Phase 3A) ---

def test_normalize_tmdb_columns():
    df = pd.DataFrame([{
        "title": "Test Movie",
        "overview": "A test description",
        "release_date": "2023-05-15",
        "vote_average": 7.5,
        "genres": "Action",
        "poster_path": "/abc123.jpg",
    }])
    result = normalize_tmdb(df)
    assert result.iloc[0]["Title"] == "Test Movie"
    assert result.iloc[0]["Description"] == "A test description"
    assert result.iloc[0]["Year"] == 2023
    assert result.iloc[0]["Rating"] == 7.5
    assert result.iloc[0]["Poster"] == "https://image.tmdb.org/t/p/w500/abc123.jpg"


def test_normalize_tmdb_fills_missing_fields():
    df = pd.DataFrame([{
        "title": "X", "overview": "Y", "release_date": "2020-01-01",
        "vote_average": 5.0, "genres": "Drama", "poster_path": "/x.jpg",
    }])
    result = normalize_tmdb(df)
    assert result.iloc[0]["Director"] == "None"
    assert result.iloc[0]["Duration (min)"] == 0
    assert result.iloc[0]["Metascore"] == 0
    assert result.iloc[0]["Cast"] == "None"


# --- merge_datasets (Phase 3B) ---

def test_merge_deduplicates_by_title_year():
    imdb = pd.DataFrame([
        {"Title": "Shared Movie", "Year": 2020, "Director": "IMDB Director"},
        {"Title": "IMDB Only", "Year": 2019, "Director": "D1"},
    ])
    tmdb = pd.DataFrame([
        {"Title": "Shared Movie", "Year": 2020, "Director": "TMDB Director"},
        {"Title": "TMDB Only", "Year": 2021, "Director": "D2"},
    ])
    merged = merge_datasets(imdb, tmdb)
    assert len(merged) == 3
    shared = merged[merged["Title"] == "Shared Movie"]
    assert shared.iloc[0]["Director"] == "IMDB Director"  # IMDB kept
