"""
Memoria semántica con ChromaDB: guarda texto con embeddings y permite
buscar por SIGNIFICADO, no solo por palabra clave.

Usa el embedding por defecto de Chroma (all-MiniLM-L6-v2, offline).
"""
import threading
import time
import uuid

from core.config import settings

_LOCK = threading.RLock()
_client = None
_collection = None


def _get_collection():
    global _client, _collection
    if _collection is not None:
        return _collection
    with _LOCK:
        if _collection is not None:
            return _collection
        import chromadb
        persist_dir = str(settings.DATA_DIR / "chroma")
        _client = chromadb.PersistentClient(path=persist_dir)
        _collection = _client.get_or_create_collection(
            name="atlas_memory",
            metadata={"hnsw:space": "cosine"},
        )
        print("[semantic] ChromaDB listo")
        return _collection


def add(text: str, kind: str = "note", source: str = "") -> None:
    """Guarda un fragmento de texto en la memoria semántica."""
    text = (text or "").strip()
    if len(text) < 4:
        return
    try:
        col = _get_collection()
        col.add(
            documents=[text],
            metadatas=[{"kind": kind, "source": source, "ts": time.time()}],
            ids=[str(uuid.uuid4())],
        )
    except Exception as e:
        print(f"[semantic] add error: {e}")


def search(query: str, n: int = 5) -> list[dict]:
    """Devuelve los fragmentos más parecidos semánticamente a la consulta."""
    query = (query or "").strip()
    if not query:
        return []
    try:
        col = _get_collection()
        count = col.count()
        if count == 0:
            return []
        res = col.query(query_texts=[query], n_results=min(n, count))
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        out = []
        for d, m, dist in zip(docs, metas, dists):
            out.append({
                "text": d,
                "kind": (m or {}).get("kind", ""),
                "score": round(1.0 - dist, 3),  # cosine distance -> similitud
            })
        return out
    except Exception as e:
        print(f"[semantic] search error: {e}")
        return []


def count() -> int:
    try:
        return _get_collection().count()
    except Exception:
        return 0
