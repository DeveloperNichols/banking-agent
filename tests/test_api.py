import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock

from app.main import app

client = TestClient(app)
HEADERS = {"X-API-Key": "dev-secret-key"}


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_chat_without_api_key_returns_401():
    response = client.post(
        "/api/v1/chat",
        json={"session_id": "123", "message": "oi"}
    )
    assert response.status_code == 401


def test_chat_with_wrong_key_returns_401():
    response = client.post(
        "/api/v1/chat",
        json={"session_id": "123", "message": "oi"},
        headers={"X-API-Key": "chave-errada"}
    )
    assert response.status_code == 401


def test_chat_returns_answer():
    with patch("app.api.routes.get_redis") as mock_redis, \
         patch("app.api.routes.run_agent", return_value="O Pix é gratuito para PF."):

        mock_r = AsyncMock()
        mock_r.get.return_value = None
        mock_r.setex = AsyncMock()
        mock_redis.return_value = mock_r

        response = client.post(
            "/api/v1/chat",
            json={"session_id": "test-session", "message": "O Pix tem custo?"},
            headers=HEADERS
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert data["cached"] is False
        assert data["session_id"] == "test-session"


def test_chat_returns_cached_answer():
    with patch("app.api.routes.get_redis") as mock_redis:
        mock_r = AsyncMock()
        # Primeira chamada: histórico da sessão (retorna None)
        # Segunda chamada: cache da pergunta (retorna a resposta cacheada)
        mock_r.get.side_effect = [None, "Resposta cacheada do Pix"]
        mock_redis.return_value = mock_r

        response = client.post(
            "/api/v1/chat",
            json={"session_id": "test-session", "message": "O Pix tem custo?"},
            headers=HEADERS
        )

        assert response.status_code == 200
        assert response.json()["cached"] is True


def test_clear_session():
    with patch("app.api.routes.get_redis") as mock_redis:
        mock_r = AsyncMock()
        mock_r.delete = AsyncMock()
        mock_redis.return_value = mock_r

        response = client.delete(
            "/api/v1/session/test-session",
            headers=HEADERS
        )
        assert response.status_code == 200
