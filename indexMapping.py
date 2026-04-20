indexMapping = {
    "properties": {
        "Poster": {
            "type": "text"
        },
        "Title": {
            "type": "text"
        },
        "Year": {
            "type": "long"
        },
        "Certificate": {
            "type": "text"
        },
        "Duration (min)": {
            "type": "long"
        },
        "Genre": {
            "type": "text"
        },
        "Rating": {
            "type": "float"
        },
        "Metascore": {
            "type": "float"
        },
        "Director": {
            "type": "text"
        },
        "Cast": {
            "type": "text"
        },
        "Votes": {
            "type": "long"
        },
        "Description": {
            "type": "text"
        },
        "Review Count": {
            "type": "long"
        },
        "Review Title": {
            "type": "text"
        },
        "Review": {
            "type": "text"
        },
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
}
