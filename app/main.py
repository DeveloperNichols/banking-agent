from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.api.webhook import router as webhook_router

app = FastAPI(
    title="Banking AI Agent",
    description="Agente conversacional bancário com RAG + LangGraph + WhatsApp",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")
app.include_router(webhook_router, prefix="/webhook", tags=["WhatsApp"])
