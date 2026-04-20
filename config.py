import os
from dotenv import load_dotenv

load_dotenv()

ES_URL = os.environ.get("ES_URL", "https://localhost:9200")
ES_USER = os.environ.get("ES_USER", "elastic")
ES_PASSWORD = os.environ.get("ES_PASSWORD", "changeme")
ES_CA_CERT_PATH = os.environ.get("ES_CA_CERT_PATH", "")
INDEX_NAME = os.environ.get("INDEX_NAME", "all_movies")
MODEL_NAME = os.environ.get("MODEL_NAME", "all-mpnet-base-v2")
QUERY_CACHE_SIZE = int(os.environ.get("QUERY_CACHE_SIZE", "1024"))
DATASET_SOURCE = os.environ.get("DATASET_SOURCE", "combined")  # imdb, tmdb, combined
