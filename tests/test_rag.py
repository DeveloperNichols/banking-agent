import pytest
from unittest.mock import patch, MagicMock


def test_retrieve_context_returns_string():
    with patch("app.rag.retriever.get_vectorstore") as mock_vs:
        mock_doc = MagicMock()
        mock_doc.page_content = "O Pix é gratuito para pessoas físicas."
        mock_vs.return_value.similarity_search.return_value = [mock_doc]

        from app.rag.retriever import retrieve_context
        result = retrieve_context("quanto custa o pix?")
        assert isinstance(result, str)
        assert "Pix" in result


def test_retrieve_context_empty_results():
    with patch("app.rag.retriever.get_vectorstore") as mock_vs:
        mock_vs.return_value.similarity_search.return_value = []
        from app.rag.retriever import retrieve_context
        result = retrieve_context("pergunta sem resposta")
        assert result == ""


def test_retrieve_context_multiple_docs():
    with patch("app.rag.retriever.get_vectorstore") as mock_vs:
        docs = [MagicMock(page_content=f"Chunk {i}") for i in range(3)]
        mock_vs.return_value.similarity_search.return_value = docs
        from app.rag.retriever import retrieve_context
        result = retrieve_context("limite pix")
        assert "---" in result  # separador entre chunks
