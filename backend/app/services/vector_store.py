import os
import chromadb
import requests
from typing import List
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_data")

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)


def get_collection():
    return chroma_client.get_or_create_collection(
        name="business_docs",
        metadata={"hnsw:space": "cosine"}
    )


def get_embeddings(texts: List[str]) -> List[List[float]]:
    embeddings = []
    for text in texts:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/embeddings",
            json={"model": EMBED_MODEL, "prompt": text}
        )
        response.raise_for_status()
        embeddings.append(response.json()["embedding"])
    return embeddings


def index_chunks(business_id: str, chunks: List[str]):
    """
    (Re-)indexes the main document chunks for a business.
    Deletes ONLY existing non-admin chunks, preserving admin answers.
    """
    collection = get_collection()
    embeddings = get_embeddings(chunks)
    ids = [f"{business_id}_{i}_{abs(hash(chunk)) % 10**8}" for i, chunk in enumerate(chunks)]

    # Delete only the doc chunks (not admin_answer chunks)
    try:
        existing = collection.get(where={
            "$and": [
                {"business_id": {"$eq": business_id}},
                {"chunk_type": {"$eq": "document"}},
            ]
        })
        if existing["ids"]:
            collection.delete(ids=existing["ids"])
    except Exception:
        # Fallback: delete by business_id if metadata filter fails (older chroma)
        try:
            existing = collection.get(where={"business_id": business_id})
            # Only delete ids that are NOT admin-answer style
            doc_ids = [id_ for id_ in existing["ids"] if not id_.startswith(f"{business_id}_admin_")]
            if doc_ids:
                collection.delete(ids=doc_ids)
        except Exception:
            pass

    collection.add(
        documents=chunks,
        embeddings=embeddings,
        ids=ids,
        metadatas=[{"business_id": business_id, "chunk_type": "document"} for _ in chunks],
    )


def index_admin_answer(business_id: str, question: str, qa_text: str):
    """
    Adds (or updates) a single admin Q&A chunk into ChromaDB.
    NEVER deletes any existing document chunks.
    Uses a deterministic ID so re-answering the same question updates in place.
    """
    collection = get_collection()
    embedding = get_embeddings([qa_text])[0]

    # Deterministic ID: updating the same question just upserts
    chunk_id = f"{business_id}_admin_{abs(hash(question)) % 10**10}"

    # ChromaDB upsert: add if not exists, update if exists
    try:
        collection.upsert(
            documents=[qa_text],
            embeddings=[embedding],
            ids=[chunk_id],
            metadatas=[{"business_id": business_id, "chunk_type": "admin_answer"}],
        )
    except Exception as e:
        raise RuntimeError(f"ChromaDB upsert failed: {e}")


def query_chunks(business_id: str, query: str, n_results: int = 5) -> List[str]:
    collection = get_collection()
    query_embedding = get_embeddings([query])[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where={"business_id": business_id},
    )

    if results["documents"] and results["documents"][0]:
        return results["documents"][0]
    return []