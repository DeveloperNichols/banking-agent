from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
import redis.asyncio as redis
import json
import os
from app.agent.graph import run_agent

router = APIRouter()

API_KEY = os.getenv("API_KEY", "dev-secret-key")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(key: str = Depends(api_key_header)):
    if key != API_KEY:
        raise HTTPException(status_code=401, detail="API Key inválida")
    return key


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    cached: bool = False


async def get_redis():
    return redis.from_url(REDIS_URL, decode_responses=True)


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, _: str = Depends(verify_api_key)):
    r = await get_redis()

    # Histórico da sessão
    history_key = f"session:{req.session_id}:history"
    raw = await r.get(history_key)
    history = json.loads(raw) if raw else []

    # Cache para perguntas idênticas na mesma sessão (TTL 10 min)
    cache_key = f"cache:{req.session_id}:{req.message.strip().lower()}"
    cached_answer = await r.get(cache_key)
    if cached_answer:
        return ChatResponse(session_id=req.session_id, answer=cached_answer, cached=True)

    # Executa o agente LangGraph
    answer = run_agent(req.session_id, req.message, history)

    # Atualiza histórico (max 20 mensagens, TTL 1h)
    history.append({"role": "user", "content": req.message})
    history.append({"role": "assistant", "content": answer})
    history = history[-20:]
    await r.setex(history_key, 3600, json.dumps(history))

    # Salva resposta em cache
    await r.setex(cache_key, 600, answer)

    return ChatResponse(session_id=req.session_id, answer=answer)


@router.delete("/session/{session_id}")
async def clear_session(session_id: str, _: str = Depends(verify_api_key)):
    r = await get_redis()
    await r.delete(f"session:{session_id}:history")
    return {"message": f"Sessão {session_id} limpa com sucesso."}


@router.get("/health")
async def health():
    return {"status": "ok", "service": "banking-agent"}
