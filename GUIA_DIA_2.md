# 📅 DIA 2 — API REST + Redis + Docker Compose + WhatsApp Webhook

## Objetivo do dia
Ao final do Dia 2, você terá:
- API FastAPI rodando em container Docker
- Redis funcionando como cache e memória de sessão
- Webhook do WhatsApp configurado e testável via ngrok
- Sandbox do Twilio conectado ao seu agente

---

## ✅ Passo 1 — Subir os serviços com Docker Compose

```bash
docker-compose up --build
```

Aguarde o build (primeira vez demora ~3 minutos).

Saída esperada ao finalizar:
```
api_1    | INFO:     Application startup complete.
api_1    | INFO:     Uvicorn running on http://0.0.0.0:8000
redis_1  | Ready to accept connections
```

Deixe este terminal aberto. Abra um segundo terminal para os próximos passos.

---

## ✅ Passo 2 — Verificar que a API está funcionando

```bash
# Health check
curl http://localhost:8000/api/v1/health
# Esperado: {"status":"ok","service":"banking-agent"}

# Abrir Swagger UI no navegador
# http://localhost:8000/docs
```

---

## ✅ Passo 3 — Testar o endpoint de chat via API

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "user-teste", "message": "Como faço para apostar no tigrinho?"}'
```

Resposta esperada:
```json
{
  "session_id": "user-teste",
  "answer": "O limite do Pix no período noturno (20h às 06h) é de R$ 1.000 por transação...",
  "cached": false
}
```

Rode a mesma requisição de novo — a segunda vez deve retornar `"cached": true`.

---

## ✅ Passo 4 — Testar memória de sessão

```bash
# Mensagem 1
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "user-1", "message": "Qual o limite do Pix diurno?"}'

# Mensagem 2 — referencia a pergunta anterior
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "user-1", "message": "E no período noturno?"}'
```

O agente deve responder a segunda pergunta entendendo o contexto da primeira.

---

## ✅ Passo 5 — Configurar o Twilio (WhatsApp Sandbox)

### 5.1 Criar conta Twilio
1. Acesse https://twilio.com e crie uma conta gratuita
2. Confirme seu e-mail e número de telefone

### 5.2 Acessar o Sandbox do WhatsApp
1. No painel Twilio: menu lateral → **Messaging** → **Try it out** → **Send a WhatsApp message**
2. Siga as instruções: envie a mensagem indicada (ex: `join silver-table`) para o número `+1 (415) 523-8886` pelo seu WhatsApp
3. Você receberá uma confirmação — agora seu número está no sandbox

### 5.3 Copiar credenciais para o .env
No painel do Twilio (página inicial):
```
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
```

Reinicie o Docker após editar o .env:
```bash
docker-compose down && docker-compose up
```

---

## ✅ Passo 6 — Expor a API localmente com ngrok

O Twilio precisa de uma URL HTTPS pública para fazer o webhook.
O ngrok cria um túnel seguro para o seu localhost.

### 6.1 Instalar ngrok
- Acesse https://ngrok.com → cadastre-se (gratuito)
- Baixe e instale para seu sistema operacional
- Autentique: `ngrok config add-authtoken SEU_TOKEN`

### 6.2 Iniciar o túnel
```bash
ngrok http 8000
```

Saída:
```
Forwarding  https://abc123xyz.ngrok-free.app -> http://localhost:8000
```

Copie a URL `https://abc123xyz.ngrok-free.app`.

---

## ✅ Passo 7 — Configurar o webhook no Twilio

1. No painel Twilio: **Messaging** → **Try it out** → **Send a WhatsApp message** → aba **Sandbox Settings**
2. No campo **"When a message comes in"**, cole:
   ```
   https://abc123xyz.ngrok-free.app/webhook/whatsapp
   ```
3. Método: **HTTP POST**
4. Clique em **Save**

---

## ✅ Passo 8 — Testar pelo WhatsApp!

Mande uma mensagem para o número do sandbox pelo WhatsApp:
```
Qual o limite do Pix noturno?
```

Em alguns segundos você deve receber a resposta do agente diretamente no WhatsApp. 🎉

---

## ✅ Passo 9 — Rodar os testes da API e webhook

```bash
pytest tests/test_api.py tests/test_webhook.py -v
```

---

## 🎯 Critério de conclusão do Dia 2

- [ ] `docker-compose up` sobe sem erros
- [ ] `curl /api/v1/health` retorna `{"status":"ok"}`
- [ ] Chat via API retorna resposta coerente
- [ ] Segunda mensagem na mesma sessão mostra memória de contexto
- [ ] Webhook configurado no Twilio com URL do ngrok
- [ ] Mensagem no WhatsApp recebe resposta do agente
- [ ] Todos os testes passam

