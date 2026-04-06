# 🗺️ Visão Geral do Projeto — Banking AI Agent

## O que é este projeto

Um agente de atendimento bancário inteligente que:
- Responde perguntas sobre produtos bancários (Pix, tarifas, cartões etc.)
- Conversa via **WhatsApp** (integração Twilio)
- Usa **RAG** para buscar informações precisas nos documentos do banco
- Mantém **memória de conversa** por sessão de usuário
- Expõe uma **API REST** para integração com outros sistemas

---

## Estrutura do projeto

```
banking-agent/
│
├── 📋 VISAO_GERAL.md          ← você está aqui
├── 📋 GUIA_DIA_1.md           ← RAG local funcionando
├── 📋 GUIA_DIA_2.md           ← API + Docker + WhatsApp
├── 📋 GUIA_DIA_3.md           ← LangGraph + Testes
├── 📋 GUIA_DIA_4.md           ← Deploy + Portfólio
│
├── app/
│   ├── main.py                ← Entry point FastAPI
│   ├── agent/
│   │   └── graph.py           ← Agente LangGraph (cérebro do sistema)
│   ├── rag/
│   │   ├── ingestor.py        ← Lê documentos e indexa no ChromaDB
│   │   └── retriever.py       ← Busca contexto por similaridade
│   └── api/
│       ├── routes.py          ← Endpoints REST (/chat, /health, /session)
│       └── webhook.py         ← Webhook WhatsApp (Twilio)
│
├── data/docs/
│   ├── faq_pix.txt            ← Base de conhecimento: FAQ Pix
│   └── tarifas.txt            ← Base de conhecimento: Tarifas
│
├── scripts/
│   └── ingest.py              ← Roda a ingestão dos documentos
│
├── tests/
│   ├── test_rag.py            ← Testes do pipeline RAG
│   ├── test_api.py            ← Testes dos endpoints REST
│   └── test_webhook.py        ← Testes do webhook WhatsApp
│
├── .env.example               ← Variáveis de ambiente necessárias
├── requirements.txt           ← Dependências Python
├── Dockerfile                 ← Build da imagem Docker
└── docker-compose.yml         ← Orquestra API + Redis
```

---

## Fluxo de uma mensagem no WhatsApp

```
1. Usuário manda msg no WhatsApp
          ↓
2. Twilio recebe e faz POST para /webhook/whatsapp
          ↓
3. FastAPI extrai: número (session_id) + texto (Body)
          ↓
4. Redis verifica: existe histórico desta sessão?
          ↓
5. LangGraph executa o grafo:
   [ClassifyIntent] → precisa de RAG?
         ↓ sim
   [RAGNode] → busca chunks similares no ChromaDB
         ↓
   [AnswerNode] → LLM gera resposta com contexto + histórico
         ↓
   [FormatNode] → ajusta tamanho e tom da resposta
          ↓
6. Redis salva histórico atualizado (TTL 1h)
          ↓
7. FastAPI retorna TwiML (XML) para o Twilio
          ↓
8. Twilio envia resposta para o WhatsApp do usuário
```

---

## Como começar

Siga os guias na ordem:
1. `GUIA_DIA_1.md` — setup e RAG funcionando
2. `GUIA_DIA_2.md` — API + Docker + WhatsApp
3. `GUIA_DIA_3.md` — LangGraph + testes
4. `GUIA_DIA_4.md` — deploy + portfólio

---

## Tecnologias e por que cada uma

| Tecnologia | Por que foi escolhida |
|---|---|
| **LangGraph** | Vaga pede explicitamente. Permite modelar o agente como grafo de estados — mais controlável que chains simples |
| **ChromaDB** | Banco vetorial local, zero configuração, perfeito para portfólio |
| **FastAPI** | Alta performance, Swagger automático, async nativo |
| **Redis** | Cache de respostas (economiza tokens) + histórico de sessão por usuário |
| **Twilio** | SDK oficial WhatsApp com sandbox gratuito para testes |
| **Docker Compose** | Vaga pede containers. Sobe toda a stack com 1 comando |
| **gpt-4o-mini** | Custo-benefício: inteligente e barato (~$0.001 por mensagem) |

