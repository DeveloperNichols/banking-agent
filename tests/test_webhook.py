import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock, MagicMock

from app.main import app

client = TestClient(app)


def make_form(body="Qual o limite do Pix?", from_="whatsapp:+5511999990000", num_media="0"):
    return {"Body": body, "From": from_, "NumMedia": num_media}


def test_webhook_health():
    response = client.get("/webhook/whatsapp/health")
    assert response.status_code == 200
    assert response.json()["channel"] == "whatsapp"


def test_webhook_returns_xml():
    with patch("app.api.webhook.validate_twilio_signature", return_value=True), \
         patch("app.api.webhook.get_redis") as mock_redis, \
         patch("app.api.webhook.run_agent", return_value="O limite noturno é R$ 1.000."):

        mock_r = AsyncMock()
        mock_r.get.return_value = None
        mock_r.setex = AsyncMock()
        mock_redis.return_value = mock_r

        response = client.post("/webhook/whatsapp", data=make_form())

        assert response.status_code == 200
        assert "application/xml" in response.headers["content-type"]
        assert "O limite noturno" in response.text


def test_webhook_rejects_media():
    with patch("app.api.webhook.validate_twilio_signature", return_value=True):
        response = client.post(
            "/webhook/whatsapp",
            data=make_form(body="[imagem]", num_media="1")
        )
        assert response.status_code == 200
        assert "texto" in response.text.lower()


def test_webhook_splits_long_message():
    from app.api.webhook import split_message
    long_text = "A" * 3500
    parts = split_message(long_text)
    assert len(parts) > 1
    for part in parts:
        assert len(part) <= 1600


def test_webhook_short_message_not_split():
    from app.api.webhook import split_message
    short = "O Pix é gratuito para PF."
    parts = split_message(short)
    assert len(parts) == 1


def test_webhook_invalid_signature():
    with patch("app.api.webhook.validate_twilio_signature", return_value=False):
        response = client.post("/webhook/whatsapp", data=make_form())
        assert response.status_code == 403


def test_webhook_agent_error_returns_fallback():
    with patch("app.api.webhook.validate_twilio_signature", return_value=True), \
         patch("app.api.webhook.get_redis") as mock_redis, \
         patch("app.api.webhook.run_agent", side_effect=Exception("LLM timeout")):

        mock_r = AsyncMock()
        mock_r.get.return_value = None
        mock_redis.return_value = mock_r

        response = client.post("/webhook/whatsapp", data=make_form())
        assert response.status_code == 200
        assert "0800" in response.text  # fallback com número de suporte
