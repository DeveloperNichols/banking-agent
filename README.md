# 🏦 Banking AI Agent

Agente conversacional bancário com **RAG + LangGraph + FastAPI + WhatsApp**.

## Arquitetura

```
Usuário no WhatsApp
       │
       ▼
  Twilio (webhook POST)
       │
       ▼
  FastAPI /webhook/whatsapp
       │
       ├── Redis ─── histórico por número de telefone (TTL 1h)
       │
       ▼
  LangGraph Agent
       ├── [ClassifyIntent] → precisa de RAG?
       ├── [RAGNode]        → similarity search no ChromaDB
       └── [AnswerNode]     → LLM gera resposta com contexto
       │
       ▼
  Twilio envia resposta → WhatsApp
```

Também disponível via **API REST** direta (para apps e integrações internas):
```
POST /api/v1/chat   ← autenticado por X-API-Key
```

## Stack

| Tecnologia | Uso |
|---|---|
| **LangGraph** | Orquestração do agente com grafo de estados |
| **LangChain** | Abstração de LLMs e pipeline RAG |
| **ChromaDB** | Banco vetorial para documentos bancários |
| **FastAPI** | API REST + Webhook WhatsApp |
| **Redis** | Cache de respostas + histórico de sessão por usuário |
| **Twilio** | Integração com WhatsApp Business API |
| **Docker Compose** | Orquestração dos serviços |
| **OpenAI** | Embeddings (text-embedding-3-small) + LLM (gpt-4o-mini) |

## Setup

```bash
# 1. Configure variáveis de ambiente
cp .env.example .env
# Preencha: OPENAI_API_KEY, TWILIO_AUTH_TOKEN, TWILIO_ACCOUNT_SID

# 2. Instale dependências e ingira documentos
pip install -r requirements.txt
python scripts/ingest.py

# 3. Suba os serviços
docker-compose up --build
```

## Configurando o Twilio (WhatsApp Sandbox)

1. Crie uma conta em https://twilio.com (gratuito)
2. Acesse **Messaging → Try it out → Send a WhatsApp message**
3. Siga as instruções para entrar no sandbox (enviar código pelo WhatsApp)
4. Em **Sandbox Settings**, configure o webhook:
   ```
   When a message comes in: https://SEU-DOMINIO.railway.app/webhook/whatsapp
   Method: HTTP POST
   ```
5. Copie o **Account SID** e **Auth Token** para o `.env`

> Para expor localmente durante dev, use o [ngrok](https://ngrok.com):
> ```bash
> ngrok http 8000
> # Cole a URL gerada no painel do Twilio
> ```

## Endpoints

| Método | Rota | Descrição | Auth |
|---|---|---|---|
| `POST` | `/webhook/whatsapp` | Webhook Twilio (WhatsApp) | Twilio signature |
| `GET` | `/webhook/whatsapp/health` | Status do webhook | ❌ |
| `POST` | `/api/v1/chat` | API REST direta | X-API-Key |
| `DELETE` | `/api/v1/session/{id}` | Limpa histórico | X-API-Key |
| `GET` | `/api/v1/health` | Health check | ❌ |
| `GET` | `/docs` | Swagger UI | ❌ |

## Exemplo de uso (API REST)

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-secreta-aqui" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "user-1", "message": "Qual o limite do Pix noturno?"}'
```

## Testes

```bash
pytest tests/ -v
```

## Adicionando documentos à base de conhecimento

Coloque `.txt` ou `.pdf` em `data/docs/` e rode:
```bash
python scripts/ingest.py
```

## Deploy (Railway)

1. Faça push para o GitHub
2. Conecte o repositório em https://railway.app
3. Adicione as variáveis de ambiente no painel
4. Railway faz deploy automático a cada push
5. Use a URL gerada como webhook no Twilio

## Próximos passos
- [ ] Mensageria assíncrona com RabbitMQ
- [ ] Observabilidade com Prometheus + Grafana
- [ ] Autenticação JWT
- [ ] Suporte a áudio (Whisper API para transcrição)
- [ ] CI/CD com GitHub Actions
