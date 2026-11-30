import json
import re
import numpy as np
from openai import OpenAI

from config import (
    BASE_URL,
    EMBED_MODEL,
    DOCS_DIR,
    INDEX_PATH,
    TOP_K,
    SIMILARITY_THRESHOLD,
    REQUEST_TIMEOUT
)

client = OpenAI(
    base_url=BASE_URL,
    api_key="ollama",
    timeout=REQUEST_TIMEOUT,
    max_retries=0
)

DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "


# 1. Divide documents into searchable sections

def chunk_text(text):
    sections = re.split(r"(?m)(?=^## )", text)

    return [
        section.strip()
        for section in sections
        if len(section.strip()) > 30
    ]


# 2. Generate embeddings using Ollama

def embed_text(text, is_query=False):
    prefix = QUERY_PREFIX if is_query else DOC_PREFIX

    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=prefix + text
    )

    vector = np.array(
        response.data[0].embedding,
        dtype=float
    )

    norm = np.linalg.norm(vector)

    if norm == 0 or not np.isfinite(norm):
        raise ValueError("Invalid embedding vector.")

    return vector / norm


# 3. Build AIVA's knowledge index

def build_index():
    records = []

    documents = sorted(DOCS_DIR.glob("*.md"))

    if not documents:
        raise FileNotFoundError(
            "No knowledge documents found."
        )

    print("\nAIVA Knowledge Index")
    print("-" * 45)

    for document in documents:
        text = document.read_text(encoding="utf-8-sig")
        chunks = chunk_text(text)

        print(
            f"Processing {document.name}: "
            f"{len(chunks)} chunks"
        )

        for number, chunk in enumerate(chunks, start=1):
            vector = embed_text(chunk)

            records.append({
                "id": f"{document.name}#{number}",
                "source": f"docs/{document.name}",
                "text": chunk,
                "embedding": vector.tolist()
            })

    index = {
        "model": EMBED_MODEL,
        "total_documents": len(documents),
        "total_chunks": len(records),
        "records": records
    }

    with open(INDEX_PATH, "w", encoding="utf-8") as file:
        json.dump(index, file, indent=2)

    print("-" * 45)
    print(f"Documents indexed: {len(documents)}")
    print(f"Total chunks: {len(records)}")
    print(f"Index saved: {INDEX_PATH.name}")
    print("Knowledge index created successfully!")

    return index


# 4. Load the existing knowledge index

def load_index():
    if not INDEX_PATH.exists():
        raise FileNotFoundError(
            "Knowledge index missing. Run python rag.py first."
        )

    with open(INDEX_PATH, "r", encoding="utf-8") as file:
        index = json.load(file)

    if index["model"] != EMBED_MODEL:
        raise ValueError(
            "Embedding model changed. Rebuild the index."
        )

    return index


# 5. Semantic similarity search

def search_knowledge(query, top_k=TOP_K):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(top_k, int) or not 1 <= top_k <= 5:
        raise ValueError("top_k must be between 1 and 5.")

    index = load_index()
    query_vector = embed_text(query, is_query=True)

    results = []

    for record in index["records"]:
        vector = np.array(
            record["embedding"],
            dtype=float
        )

        similarity = float(
            np.dot(query_vector, vector)
        )

        if similarity >= SIMILARITY_THRESHOLD:
            results.append({
                "id": record["id"],
                "source": record["source"],
                "text": record["text"],
                "similarity": round(similarity, 4)
            })

    results.sort(
        key=lambda result: result["similarity"],
        reverse=True
    )

    matches = results[:top_k]

    return {
        "query": query,
        "matches": matches,
        "total_matches": len(matches),
        "status": (
            "FOUND" if matches else "NOT FOUND"
        )
    }


# 6. Generate index when executed directly

if __name__ == "__main__":
    build_index()