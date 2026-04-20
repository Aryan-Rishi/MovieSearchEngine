import sys
from unittest.mock import MagicMock
import pytest

# Stub heavy packages that are not installed in the test environment
for _mod in ("elasticsearch", "elasticsearch.helpers", "sentence_transformers", "kagglehub"):
    sys.modules.setdefault(_mod, MagicMock())


def make_hit(doc_id, title, description, score, normalized_score=None, poster=None, year=None, rating=None):
    hit = {
        "_id": doc_id,
        "_score": score,
        "_source": {
            "Title": title,
            "Description": description,
            "Poster": poster,
            "Year": year,
            "Rating": rating,
        },
    }
    if normalized_score is not None:
        hit["_normalized_score"] = normalized_score
    return hit


@pytest.fixture
def mock_es():
    return MagicMock()


@pytest.fixture
def mock_model():
    model = MagicMock()
    model.encode.return_value = [0.1] * 768
    return model
