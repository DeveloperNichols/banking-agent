# 📅 DIA 4 — Deploy em produção + Portfólio

## Objetivo do dia
Ao final do Dia 4, você terá:
- Aplicação rodando em cloud (Railway) com URL pública permanente
- Webhook do Twilio apontando para produção (demo real no WhatsApp)
- README completo para portfólio no GitHub
- Capturas de tela e evidências para a entrevista

---

## ✅ Passo 1 — Subir o código no GitHub

```bash
# Dentro da pasta banking-agent
git init  # se ainda não fez
git add .
git commit -m "feat: banking AI agent com RAG + LangGraph + WhatsApp"

# Crie um repositório no github.com (pode ser público)
# Depois:
git remote add origin https://github.com/SEU-USUARIO/banking-agent.git
git branch -M main
git push -u origin main
```

> Atenção: o `.gitignore` já exclui `.env` e `chroma_db/`.
> Nunca faça commit da sua `OPENAI_API_KEY`.

---

## ✅ Passo 2 — Criar conta no Railway

1. Acesse https://railway.app
2. Clique em **Login with GitHub**
3. Autorize o Railway a acessar seus repositórios

---

## ✅ Passo 3 — Criar o projeto no Railway

### 3.1 Adicionar o serviço da API
1. No painel Railway → **New Project** → **Deploy from GitHub repo**
2. Selecione `banking-agent`
3. Railway vai detectar o `Dockerfile` automaticamente

### 3.2 Adicionar Redis
1. No projeto → **Add Service** → **Database** → **Redis**
2. Railway provisiona o Redis e gera a URL automaticamente

### 3.3 Configurar variáveis de ambiente
No serviço da API → aba **Variables**, adicione:

```
OPENAI_API_KEY         = sk-proj-...
API_KEY                = sua-chave-secreta
REDIS_URL              = (copie do serviço Redis: vai ter um botão "Copy URL")
TWILIO_AUTH_TOKEN      = seu-token-twilio
TWILIO_ACCOUNT_SID     = seu-sid-twilio
TWILIO_WHATSAPP_NUMBER = whatsapp:+14155238886
```

---

## ✅ Passo 4 — Ingerir os documentos em produção

O ChromaDB precisa ser alimentado. Faça isso rodando o ingest localmente
e fazendo upload da pasta `chroma_db/` via volume, **ou** (mais simples):
rode o ingest dentro do container do Railway.

**Opção mais simples — ingest via Railway Shell:**
1. No Railway, clique no serviço da API → aba **Shell**
2. Execute:
   ```bash
   python scripts/ingest.py
   ```

> Nota: o volume é efêmero no plano gratuito do Railway. Para persistência,
> considere usar o **ChromaDB Cloud** ou migrar para **Pinecone** (ambos têm plano free).
> Para o portfólio, o Railway Shell funciona perfeitamente.

---

## ✅ Passo 5 — Verificar o deploy

Railway gera uma URL pública automaticamente, ex:
`https://banking-agent-production.up.railway.app`

Teste:
```bash
# Substitua pela sua URL do Railway
URL="https://banking-agent-production.up.railway.app"

curl $URL/api/v1/health

curl -X POST $URL/api/v1/chat \
  -H "X-API-Key: sua-chave-secreta" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "deploy-test", "message": "Qual o limite do Pix?"}'
```

---

## ✅ Passo 6 — Atualizar webhook do Twilio para produção

1. No painel Twilio → **Messaging** → **Try it out** → **Send a WhatsApp message** → **Sandbox Settings**
2. Atualize o campo **"When a message comes in"** para:
   ```
   https://banking-agent-production.up.railway.app/webhook/whatsapp
   ```
3. Salve

Agora o WhatsApp funciona direto em produção, sem precisar do ngrok! 🎉

---

## ✅ Passo 7 — Capturar evidências para portfólio

Tire prints de tudo que está funcionando:

**Prints essenciais:**
- [ ] Swagger UI em produção (`/docs`) mostrando todos os endpoints
- [ ] Conversa no WhatsApp (3-4 mensagens com respostas do agente)
- [ ] Resposta do `/api/v1/health` em produção
- [ ] Painel do Railway mostrando o deploy ativo
- [ ] Terminal com `pytest tests/ -v` — todos passando

---

## ✅ Passo 8 — Finalizar o README para portfólio

Abra o `README.md` e adicione na seção de arquitetura uma imagem dos prints.
No GitHub, você pode arrastar imagens diretamente no editor do README.

Estrutura ideal do README para impressionar:
```
1. Badge de testes (opcional: GitHub Actions)
2. GIF ou print da conversa no WhatsApp
3. Diagrama de arquitetura (o que está no README)
4. Stack com tabela
5. Como rodar localmente (setup)
6. Como configurar o Twilio
7. Endpoints documentados
8. Próximos passos
```

---

## ✅ Passo 9 — O que falar na entrevista

Pontos-chave para destacar:

**Sobre RAG:**
> "Implementei um pipeline de RAG com ChromaDB e embeddings da OpenAI.
> O sistema divide os documentos em chunks com overlap, gera embeddings
> e faz busca por similaridade vetorial antes de chamar o LLM."

**Sobre LangGraph:**
> "Usei LangGraph para orquestrar o agente como um grafo de estados.
> Tenho um nó de classificação de intenção que decide dinamicamente
> se precisa buscar contexto ou responder direto, evitando chamadas desnecessárias."

**Sobre WhatsApp (ligando com sua experiência no Safra):**
> "Integrei com a API do Twilio para WhatsApp, algo muito próximo do
> que já faço no Safra com jornadas conversacionais. O número do usuário
> vira automaticamente o session_id, e o Redis mantém o histórico por sessão."

**Sobre arquitetura:**
> "Tudo containerizado com Docker Compose — API FastAPI, Redis para cache
> e histórico de sessão, e deploy no Railway com CI automático pelo GitHub."

---

## 🎯 Critério de conclusão do Dia 4

- [ ] Código no GitHub (repositório público)
- [ ] App rodando no Railway com URL pública
- [ ] WhatsApp respondendo em produção (sem ngrok)
- [ ] README com prints e documentação completa
- [ ] Swagger UI acessível em produção
- [ ] Pronto para demo ao vivo na entrevista

---

## 🚀 Bônus — Se sobrar tempo

**GitHub Actions para rodar testes automaticamente:**

Crie `.github/workflows/tests.yml`:
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pytest tests/ -v
        env:
          OPENAI_API_KEY: dummy-key-for-tests
          API_KEY: dev-secret-key
```

Isso adiciona um badge de "tests passing" no README — detalhe que impressiona.

