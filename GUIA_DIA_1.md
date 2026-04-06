# 📅 DIA 1 — RAG funcionando localmente

## Objetivo do dia
Ao final do Dia 1, você consegue rodar um script Python que:
- Lê os documentos bancários (.txt)
- Gera embeddings e indexa no ChromaDB
- Responde perguntas sobre Pix e tarifas usando RAG + LLM

---

## ✅ Passo 1 — Pré-requisitos instalados

Verifique se tem instalado:
- Python 3.11+: `python --version`
- Docker Desktop rodando: `docker --version`
- Git: `git --version`

---

## ✅ Passo 2 — Clonar / abrir o projeto

Descompacte o ZIP do projeto ou, se preferir, inicie um repositório Git:

```bash
cd banking-agent
git init
git add .
git commit -m "feat: estrutura inicial do projeto"
```

---

## ✅ Passo 3 — Criar ambiente virtual Python

```bash
# Criar o venv
python -m venv .venv

# Ativar (Mac/Linux)
source .venv/bin/activate

# Ativar (Windows)
.venv\Scripts\activate
```

Você deve ver `(.venv)` no início do terminal.

---

## ✅ Passo 4 — Instalar dependências

```bash
pip install -r requirements.txt
```

Aguarde o download (pode demorar 2-3 minutos na primeira vez).

---

## ✅ Passo 5 — Configurar variáveis de ambiente

```bash
cp .env.example .env
```

Abra o arquivo `.env` e preencha:

```
OPENAI_API_KEY=sk-proj-...    ← sua chave em platform.openai.com
API_KEY=minha-chave-aqui      ← qualquer string, você define
REDIS_URL=redis://localhost:6379
TWILIO_AUTH_TOKEN=            ← deixe vazio por enquanto
TWILIO_ACCOUNT_SID=           ← deixe vazio por enquanto
TWILIO_WHATSAPP_NUMBER=       ← deixe vazio por enquanto
```

> Como obter a chave OpenAI:
> 1. Acesse https://platform.openai.com
> 2. Menu → API Keys → Create new secret key
> 3. Copie e cole no .env (guarde bem, não aparece novamente)

---

## ✅ Passo 6 — Ingerir os documentos no ChromaDB

```bash
python scripts/ingest.py
```

Saída esperada:
```
🔄 Iniciando ingestão de documentos...
✅ 24 chunks indexados no ChromaDB.
✅ Ingestão concluída! ChromaDB pronto em ./chroma_db
```

Uma pasta `chroma_db/` será criada com o banco vetorial.

---

## ✅ Passo 7 — Testar o RAG manualmente (opcional mas recomendado)

Crie um arquivo `test_manual.py` na raiz:

```python
import os
from dotenv import load_dotenv
load_dotenv()

from app.rag.retriever import retrieve_context
from app.agent.graph import run_agent

# Teste 1: recuperação de contexto
print("=== CONTEXTO RECUPERADO ===")
ctx = retrieve_context("qual o limite do pix noturno?")
print(ctx[:500])

# Teste 2: agente completo
print("\n=== RESPOSTA DO AGENTE ===")
resposta = run_agent("session-teste", "Qual o limite do Pix noturno?", [])
print(resposta)
```

Execute:
```bash
python test_manual.py
```

Você deve ver o contexto recuperado dos documentos e a resposta gerada pelo LLM.

---

## ✅ Passo 8 — Rodar os testes unitários

```bash
pytest tests/test_rag.py -v
```

Saída esperada:
```
tests/test_rag.py::test_retrieve_context_returns_string PASSED
tests/test_rag.py::test_retrieve_context_empty_results PASSED
tests/test_rag.py::test_retrieve_context_multiple_docs PASSED
```

---

## 🎯 Critério de conclusão do Dia 1

- [ ] `python scripts/ingest.py` roda sem erro
- [ ] Pasta `chroma_db/` foi criada
- [ ] `python test_manual.py` retorna uma resposta coerente sobre Pix
- [ ] `pytest tests/test_rag.py -v` passa todos os testes

---

## 💡 Dica extra: adicionar mais documentos

Coloque qualquer arquivo `.txt` ou `.pdf` em `data/docs/` e rode o ingest novamente.
Exemplos úteis para o contexto bancário:
- Regulamento de conta corrente
- Política de privacidade
- FAQ de cartão de crédito
- Informações sobre empréstimos

