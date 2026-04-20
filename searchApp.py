import time

import streamlit as st
from elasticsearch import Elasticsearch
from sentence_transformers import SentenceTransformer

from config import ES_URL, ES_USER, ES_PASSWORD, ES_CA_CERT_PATH, INDEX_NAME, MODEL_NAME
from search import semantic_search, lexical_search, hybrid_search
from styles import inject_styles
from components import render_section_header, render_alert, render_divider, render_result_card

# Page configuration
st.set_page_config(
    page_title="Movie Search Engine",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Inject CRT Retro theme
inject_styles()

# ASCII noise character patterns for background layers
_A1 = "W . . N . . . D . A . . P . . " * 200
_A2 = "N W D . A P . W . N D A . P . " * 200
_A3 = "P W N D A . W . N D A P W N . " * 200

# Atmosphere layers
st.markdown(f"""
<div class="stars-slow">{_A1}</div>
<div class="stars-medium">{_A2}</div>
<div class="stars-fast">{_A3}</div>
<div class="crt-overlay"></div>
""", unsafe_allow_html=True)


@st.cache_resource
def init_elasticsearch():
    try:
        es = Elasticsearch(
            ES_URL,
            basic_auth=(ES_USER, ES_PASSWORD),
            ca_certs=ES_CA_CERT_PATH if ES_CA_CERT_PATH else None,
            request_timeout=60,
        )
        return es
    except ConnectionError as e:
        render_alert(f"Connection Error: {e}", "error")
        return None


es = init_elasticsearch()


@st.cache_resource
def load_model():
    return SentenceTransformer(MODEL_NAME)


model = load_model()

# Session state
if "results" not in st.session_state:
    st.session_state.results = None
    st.session_state.search_type = None
    st.session_state.last_query = None
    st.session_state.elapsed_ms = None

# Title
st.markdown('<h1 class="retro-title">MOVIE SEARCH ENGINE</h1>', unsafe_allow_html=True)

# Search input
query = st.text_input(
    "Search for movies",
    placeholder="e.g., 'tennis matches', 'time travel', 'artificial intelligence'",
    label_visibility="collapsed",
)

# Search buttons
btn_lexical = st.button("LEXICAL SEARCH", use_container_width=True)
btn_semantic = st.button("SEMANTIC SEARCH", use_container_width=True)
btn_hybrid = st.button("HYBRID SEARCH", use_container_width=True)

# Determine which search was triggered
search_type = None
if btn_lexical:
    search_type = "lexical"
elif btn_semantic:
    search_type = "semantic"
elif btn_hybrid:
    search_type = "hybrid"

# Execute search
FETCH_SIZE = 100
DISPLAY_COUNT = 10
NUM_CANDIDATES = 200

if search_type and query:
    with st.spinner("Searching..."):
        try:
            t_start = time.perf_counter()
            if search_type == "lexical":
                results, _ = lexical_search(es, query, FETCH_SIZE, INDEX_NAME)
            elif search_type == "semantic":
                results, _ = semantic_search(es, model, query, FETCH_SIZE, INDEX_NAME, num_candidates=NUM_CANDIDATES)
            else:
                results = hybrid_search(es, model, query, FETCH_SIZE, FETCH_SIZE, INDEX_NAME, final_top_k=FETCH_SIZE, num_candidates=NUM_CANDIDATES)
            elapsed_ms = (time.perf_counter() - t_start) * 1000
        except Exception as e:
            render_alert(f"Search error: {e}", "error")
            results = []
            elapsed_ms = None

    st.session_state.results = results
    st.session_state.search_type = search_type
    st.session_state.last_query = query
    st.session_state.elapsed_ms = elapsed_ms
elif search_type and not query:
    render_alert("Please enter a search query.", "warning")

# Display results
if st.session_state.results is not None:
    results = st.session_state.results
    results = [
        r for r in results
        if r.get("Poster") and "None" not in r["Poster"] and r["Poster"].startswith("http")
    ][:DISPLAY_COUNT]

    if st.session_state.elapsed_ms is not None:
        st.caption(f"Search completed in {st.session_state.elapsed_ms:.0f} ms")

    if results:
        render_section_header(f"Results for: '{st.session_state.last_query}'")
        render_divider()

        cols = st.columns(2)
        for idx, result in enumerate(results):
            scores = {}
            if st.session_state.search_type == "hybrid":
                scores = {
                    "RRF": result.get("rrf_score", 0),
                    "Lexical": result.get("lexical_score", 0),
                    "Semantic": result.get("semantic_score", 0),
                }
            else:
                scores = {"Score": result.get("Score", 0)}

            with cols[idx % 2]:
                render_result_card(
                    title=result.get("Title", "Unknown"),
                    year=result.get("Year"),
                    rating=result.get("Rating"),
                    description=result.get("Description", "No description available."),
                    scores=scores,
                    poster_url=result.get("Poster"),
                    index=idx,
                )
    else:
        render_alert("No results found. Try a different search query.", "warning")
