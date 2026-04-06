# 📅 DIA 3 — Aprofundar o LangGraph + Testes + Ajustes

## Objetivo do dia
Ao final do Dia 3, você terá:
- Entendimento sólido do grafo de estados do LangGraph
- Um nó extra adicionado por você (validação ou formatação)
- Todos os testes passando
- Conversas multi-turno funcionando bem via WhatsApp

---

## ✅ Passo 1 — Entender o grafo atual

Abra `app/agent/graph.py` e leia com atenção.

O fluxo atual é:
```
[ENTRADA] pergunta do usuário
     ↓
[classify_intent] → verifica se precisa de RAG
     ↓
[answer_node] → monta prompt com histórico + contexto RAG → chama LLM
     ↓
[FIM] retorna a resposta
```

Visualize o grafo rodando no Python interativo:
```python
from app.agent.graph import agent_graph
print(agent_graph.get_graph().draw_ascii())
```

---

## ✅ Passo 2 — Adicionar um nó de formatação de resposta

Este é o exercício central do Dia 3. Você vai adicionar um nó que garante
que respostas longas sejam formatadas com tópicos quando necessário.

Edite `app/agent/graph.py` e adicione após o `answer_node`:

```python
def format_node(state: AgentState) -> AgentState:
    """Pós-processa a resposta: garante tom profissional e tamanho adequado."""
    answer = state["answer"]

    # Se a resposta for muito curta, pede ao LLM para expandir
    if len(answer) < 30:
        state["answer"] = f"{answer} Para mais informações, entre em contato pelo 0800 000 0000."
        return state

    # Se for muito longa (>800 chars), resume em pontos principais
    if len(answer) > 800:
        format_prompt = f"""Resuma a resposta abaixo em no máximo 3 tópicos curtos, mantendo as informações essenciais.
Use o formato:
• Tópico 1
• Tópico 2
• Tópico 3

Resposta original:
{answer}"""
        response = llm.invoke([HumanMessage(content=format_prompt)])
        state["answer"] = response.content

    return state
```

Atualize o grafo para incluir o nó:
```python
def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("classify", classify_intent)
    graph.add_node("answer", answer_node)
    graph.add_node("format", format_node)      # ← novo nó
    graph.set_entry_point("classify")
    graph.add_edge("classify", "answer")
    graph.add_edge("answer", "format")         # ← nova aresta
    graph.add_edge("format", END)
    return graph.compile()
```

---

## ✅ Passo 3 — Testar o novo nó manualmente

```bash
# Reinicie os containers para pegar as mudanças
docker-compose down && docker-compose up --build

# Teste com pergunta simples
curl -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test-3", "message": "Me explique tudo sobre as tarifas do banco"}'
```

---

## ✅ Passo 4 — Testar conversa multi-turno realista

Simule uma conversa completa como um cliente bancário faria:

```bash
SESSION="cliente-$(date +%s)"

# Mensagem 1 — saudação
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION\", \"message\": \"Olá, preciso de ajuda\"}" | jq .answer

# Mensagem 2 — dúvida sobre Pix
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION\", \"message\": \"Quanto posso transferir pelo Pix de noite?\"}" | jq .answer

# Mensagem 3 — pergunta de follow-up
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION\", \"message\": \"E durante o dia, muda muito?\"}" | jq .answer

# Mensagem 4 — sobre tarifas
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "X-API-Key: minha-chave-aqui" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION\", \"message\": \"O TED tem custo?\"}" | jq .answer
```

> Instale o `jq` se não tiver: `brew install jq` (Mac) ou `apt install jq` (Linux)

---

## ✅ Passo 5 — Rodar toda a suíte de testes

```bash
pytest tests/ -v --tb=short
```

Todos devem passar:
```
tests/test_rag.py::test_retrieve_context_returns_string        PASSED
tests/test_rag.py::test_retrieve_context_empty_results         PASSED
tests/test_rag.py::test_retrieve_context_multiple_docs         PASSED
tests/test_api.py::test_health                                 PASSED
tests/test_api.py::test_chat_without_api_key_returns_401       PASSED
tests/test_api.py::test_chat_with_wrong_key_returns_401        PASSED
tests/test_api.py::test_chat_returns_answer                    PASSED
tests/test_api.py::test_chat_returns_cached_answer             PASSED
tests/test_api.py::test_clear_session                          PASSED
tests/test_webhook.py::test_webhook_health                     PASSED
tests/test_webhook.py::test_webhook_returns_xml                PASSED
tests/test_webhook.py::test_webhook_rejects_media              PASSED
tests/test_webhook.py::test_webhook_splits_long_message        PASSED
tests/test_webhook.py::test_webhook_short_message_not_split    PASSED
tests/test_webhook.py::test_webhook_invalid_signature          PASSED
tests/test_webhook.py::test_webhook_agent_error_returns_fallback PASSED
```

---

## ✅ Passo 6 — Enriquecer a base de conhecimento (opcional mas recomendado)

Adicione mais documentos relevantes para o contexto bancário em `data/docs/`:

Sugestões de conteúdo para criar como `.txt`:
- `conta_digital.txt` — abertura de conta, requisitos, documentos
- `cartao_credito.txt` — benefícios, como solicitar limite, fatura
- `investimentos.txt` — CDB, Tesouro Direto, LCI/LCA com detalhes

Após adicionar:
```bash
python scripts/ingest.py
docker-compose restart api
```

---

## 🎯 Critério de conclusão do Dia 3

- [ ] Nó `format_node` adicionado e funcionando no grafo
- [ ] Conversa multi-turno de 4+ mensagens com contexto coerente
- [ ] `pytest tests/ -v` — todos os 16 testes passando
- [ ] Base de conhecimento enriquecida com pelo menos 1 documento novo

