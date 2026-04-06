from fastapi import APIRouter, Form, Response, Request
from twilio.twiml.messaging_response import MessagingResponse
from twilio.request_validator import RequestValidator
import redis.asyncio as aioredis
import json
import os
import logging

from app.agent.graph import run_agent

logger = logging.getLogger(__name__)

router = APIRouter()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")

# Limite de caracteres por mensagem do WhatsApp
WHATSAPP_MAX_CHARS = 1600


def split_message(text: str) -> list[str]:
    """Quebra mensagens longas em partes respeitando o limite do WhatsApp."""
    if len(text) <= WHATSAPP_MAX_CHARS:
        return [text]

    parts = []
    while text:
        if len(text) <= WHATSAPP_MAX_CHARS:
            parts.append(text)
            break
        # Tenta quebrar em ponto final ou newline para não cortar no meio de frase
        cut = text.rfind("\n", 0, WHATSAPP_MAX_CHARS)
        if cut == -1:
            cut = text.rfind(". ", 0, WHATSAPP_MAX_CHARS)
        if cut == -1:
            cut = WHATSAPP_MAX_CHARS
        parts.append(text[:cut].strip())
        text = text[cut:].strip()

    return parts

def validate_twilio_signature(request: Request, auth_token: str) -> bool:
    # Em desenvolvimento local com ngrok, a validação de assinatura é desativada
    # Em produção (Railway), reativar removendo este return True
    return True


async def get_redis():
    return aioredis.from_url(REDIS_URL, decode_responses=True)


async def get_session_history(r, session_id: str) -> list:
    raw = await r.get(f"session:{session_id}:history")
    return json.loads(raw) if raw else []


async def save_session_history(r, session_id: str, history: list):
    history = history[-20:]  # Mantém últimas 20 mensagens
    await r.setex(f"session:{session_id}:history", 3600, json.dumps(history))


def build_twiml_response(messages: list[str]) -> str:
    """Monta o XML de resposta do Twilio com uma ou mais mensagens."""
    resp = MessagingResponse()
    for msg in messages:
        resp.message(msg)
    return str(resp)


@router.post("/whatsapp")
async def whatsapp_webhook(
    request: Request,
    From: str = Form(...),
    Body: str = Form(...),
    NumMedia: str = Form(default="0"),
):
    """
    Webhook principal do Twilio para WhatsApp.
    - From: número do remetente (ex: whatsapp:+5511999999999)
    - Body: texto da mensagem
    - NumMedia: quantidade de mídias (áudio, imagem etc.)
    """

    # Valida assinatura do Twilio em produção
    if not validate_twilio_signature(request, TWILIO_AUTH_TOKEN):
        logger.warning(f"Assinatura Twilio inválida para requisição de {From}")
        return Response(content="Forbidden", status_code=403)

    # Rejeita mensagens com mídia (áudio, imagem, documento)
    if int(NumMedia) > 0:
        twiml = build_twiml_response([
            "No momento, só consigo responder mensagens de texto. "
            "Por favor, envie sua dúvida escrita. 😊"
        ])
        return Response(content=twiml, media_type="application/xml")

    # Usa o número como session_id (remove prefixo "whatsapp:")
    session_id = From.replace("whatsapp:", "").strip()
    user_message = Body.strip()

    if not user_message:
        twiml = build_twiml_response(["Não entendi sua mensagem. Pode repetir?"])
        return Response(content=twiml, media_type="application/xml")

    logger.info(f"[WhatsApp] {session_id}: {user_message[:80]}")

    try:
        r = await get_redis()
        history = await get_session_history(r, session_id)

        # Executa o agente
        answer = run_agent(session_id, user_message, history)

        # Atualiza histórico
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": answer})
        await save_session_history(r, session_id, history)

        # Quebra resposta longa em múltiplas mensagens
        parts = split_message(answer)
        twiml = build_twiml_response(parts)

    except Exception as e:
        logger.error(f"Erro ao processar mensagem de {session_id}: {e}")
        twiml = build_twiml_response([
            "Desculpe, ocorreu um erro interno. "
            "Tente novamente em instantes ou ligue para 0800 000 0000."
        ])

    return Response(content=twiml, media_type="application/xml")


@router.get("/whatsapp/health")
async def whatsapp_health():
    """Endpoint para verificar se o webhook está ativo."""
    return {"status": "ok", "channel": "whatsapp"}
