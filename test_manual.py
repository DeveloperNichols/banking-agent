import os
from dotenv import load_dotenv
load_dotenv()

from app.rag.retriever import retrieve_context
from app.agent.graph import run_agent

# Teste 1: recuperação de contexto
print("=== CONTEXTO RECUPERADO ===")
ctx = retrieve_context("Como abro uma conta no banco e qual a taxa anual do cartão de credito?")
print(ctx[:500])

# Teste 2: agente completo
print("\n=== RESPOSTA DO AGENTE ===")
resposta = run_agent("session-teste", "Como abro uma conta no banco e qual a taxa anual do cartão de credito?", [])
print(resposta)