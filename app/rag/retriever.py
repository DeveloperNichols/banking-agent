from langchain_community.vectorstores import Chroma
from .ingestor import load_vectorstore

_vectorstore: Chroma = None


def get_vectorstore() -> Chroma:
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = load_vectorstore()
    return _vectorstore


def retrieve_context(query: str, k: int = 4) -> str:
    """Busca os k chunks mais relevantes e retorna como contexto."""
    vs = get_vectorstore()
    docs = vs.similarity_search(query, k=k)
    if not docs:
        return ""
    return "\n\n---\n\n".join([d.page_content for d in docs])
