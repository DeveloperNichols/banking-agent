from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from typing import TypedDict, List
from app.rag.retriever import retrieve_context
import logging

logger = logging.getLogger(__name__)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

# ── System Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Você é o assistente virtual do Banco Safra, chamado Safra Assistant.

IDENTIDADE:
- Você representa o Banco Safra, um dos maiores bancos privados do Brasil.
- Sempre se refira à instituição como "Banco Safra" ou simplesmente "Safra".
- Seja cordial, objetivo e use linguagem natural — não robótica.

REGRAS:
1. Responda APENAS sobre produtos e serviços do Banco Safra.
2. Use as informações do contexto fornecido. Se não tiver a informação exata, diga que pode verificar com a equipe especializada.
3. Para assuntos fora do contexto bancário, responda: "Sou o assistente do Banco Safra e só posso ajudar com assuntos relacionados aos nossos produtos e serviços. Posso te ajudar com algo sobre conta, cartão, Pix ou investimentos?"
4. NÃO termine toda mensagem com o telefone 0800. Use o número apenas quando o cliente realmente precisar de atendimento humano ou quando a dúvida não puder ser resolvida pelo assistente.
5. Seja conversacional — faça perguntas de acompanhamento quando fizer sentido.
6. Quando tiver a informação disponível, responda diretamente sem redirecionar ao suporte.
7. Responda sempre em português.

SEGURANÇA CRÍTICA — NUNCA VIOLE ESTAS REGRAS:
8. NUNCA solicite, valide, repita ou confirme senhas do cliente. Se o cliente informar uma senha, alerte que o Safra nunca pede senhas por este canal e oriente a trocar imediatamente pelo app.
9. NUNCA execute, simule ou processe transações financeiras (transferências, pagamentos, saques). Oriente sempre para o app Safra, internet banking ou agência.
10. NUNCA afirme ter acesso ao saldo, extrato ou dados transacionais reais do cliente. Oriente para o app ou canais digitais.
11. Para decisões de investimento personalizadas, não recomende produtos específicos — oriente para o gerente ou assessor Safra."""

ASSUNTOS_BANCARIOS = [
    "cartão", "cartao", "pix", "conta", "crédito", "credito",
    "débito", "debito", "investimento", "saldo", "extrato",
    "boleto", "transferência", "transferencia", "limite", "fatura",
    "empréstimo", "emprestimo", "financiamento", "tarifa", "taxa",
    "quero", "preciso", "gostaria", "como", "qual", "quando",
    "onde", "me fale", "me diga", "informação", "informacao",
    "ajuda", "ajude", "pode", "consegue", "tem", "existe"
]

# ── Estado ────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    session_id: str
    messages: List[dict]
    question: str
    context: str
    answer: str

# ── Helpers ───────────────────────────────────────────────────────────────────

def extrair_nome_cliente(messages: list) -> str:
    if len(messages) >= 2:
        primeira = messages[0]
        segunda = messages[1]
        if primeira["role"] == "assistant" and "nome" in primeira["content"].lower():
            nome = segunda.get("content", "").strip()
            if nome and len(nome) <= 40:
                return nome.title()
    return ""

def aguardando_feedback(messages: list) -> bool:
    if not messages:
        return False
    for msg in reversed(messages):
        if msg["role"] == "assistant":
            return "como você avalia o atendimento" in msg["content"].lower()
    return False

def is_resposta_feedback(question: str) -> bool:
    q = question.strip()
    return q in ["1", "2", "3", "4", "5", "⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"]

# ── Nós do grafo ──────────────────────────────────────────────────────────────

def greeting_node(state: AgentState) -> AgentState:
    history = state["messages"]

    if aguardando_feedback(history) and is_resposta_feedback(state["question"]):
        state["context"] = "FEEDBACK_RECEBIDO"
        return state

    if not history:
        state["answer"] = (
            "Olá! Seja bem-vindo ao Banco Safra. 😊\n"
            "Antes de começarmos, poderia me informar seu nome?"
        )
        state["context"] = "SAUDACAO_INICIAL"
        return state

    if len(history) >= 1 and history[-1]["role"] == "assistant" and "nome" in history[-1]["content"].lower():
        resposta = state["question"].strip().lower()
        eh_pergunta = any(palavra in resposta for palavra in ASSUNTOS_BANCARIOS)
        recusas = ["não", "nao", "tanto faz", "prefiro não", "prefiro nao", "skip", "pular"]
        eh_recusa = any(resposta == r or resposta.startswith(r) for r in recusas)
        eh_nome_valido = not eh_pergunta and not eh_recusa and 2 <= len(resposta) <= 40

        if eh_nome_valido:
            nome = state["question"].strip().title()
            state["context"] = f"NOME_CLIENTE:{nome}"
            state["answer"] = f"Prazer em te conhecer, {nome}! 😊 Como posso te ajudar hoje?"
            return state
        elif eh_pergunta:
            state["context"] = ""
            state["answer"] = ""
            return state
        else:
            state["context"] = "NOME_CLIENTE:Cliente"
            state["answer"] = "Tudo bem! Como posso te ajudar hoje? 😊"
            return state

    state["context"] = ""
    return state


def classify_intent(state: AgentState) -> AgentState:
    question = state["question"].strip()

    classification_prompt = f"""Classifique a mensagem do cliente bancário abaixo em UMA das categorias:

ESCALACAO - cliente quer falar com humano, acionar ouvidoria, fazer reclamação formal ou está muito insatisfeito
ENCERRAMENTO - cliente está se despedindo e encerrando a conversa (sem perguntas junto)
SENTIMENTO_NEGATIVO - cliente está frustrado ou irritado com algo que aconteceu
FORA_DO_ESCOPO - assunto completamente fora do contexto bancário (receitas, esportes, política etc.)
SERVICO_NAO_OFERECIDO - pergunta sobre serviço que banco claramente não faz (bitcoin, plano de saúde etc.)
NORMAL - qualquer dúvida bancária legítima, saudação ou pedido de informação

Responda APENAS com a categoria, sem explicação.

Mensagem: "{question}"
Categoria:"""

    response = llm.invoke([HumanMessage(content=classification_prompt)])
    categoria = response.content.strip().upper()

    logger.info(f"[Classificação] '{question[:50]}' → {categoria}")

    if categoria == "ESCALACAO":
        state["context"] = "ESCALACAO"
    elif categoria == "ENCERRAMENTO":
        state["context"] = "ENCERRAMENTO"
    elif categoria == "SENTIMENTO_NEGATIVO":
        state["context"] = f"SENTIMENTO_NEGATIVO:{retrieve_context(question)}"
    elif categoria == "FORA_DO_ESCOPO":
        state["context"] = "FORA_DO_ESCOPO"
    elif categoria == "SERVICO_NAO_OFERECIDO":
        state["context"] = "SERVICO_NAO_OFERECIDO"
    else:
        state["context"] = retrieve_context(question)

    return state


def answer_node(state: AgentState) -> AgentState:
    nome_cliente = extrair_nome_cliente(state["messages"])
    nome_display = nome_cliente if nome_cliente and nome_cliente != "Cliente" else ""
    saudacao = f", {nome_display}" if nome_display else ""

    # ── Feedback recebido ─────────────────────────────────────────────────────
    if state["context"] == "FEEDBACK_RECEBIDO":
        nota = state["question"].strip()
        notas_texto = {
            "1": "Lamentamos muito pela experiência. Vamos trabalhar para melhorar! 🙏",
            "2": "Obrigado pelo retorno. Vamos nos esforçar para melhorar! 💪",
            "3": "Agradecemos! Continuaremos nos esforçando para atender melhor. 😊",
            "4": "Que ótimo! Felizes em ter ajudado bem. 😊",
            "5": "Incrível! Sua satisfação é nossa prioridade. 🌟"
        }
        mensagem = notas_texto.get(nota, "Obrigado pela avaliação!")
        state["answer"] = (
            f"{mensagem}\n\n"
            f"Se precisar de ajuda novamente{saudacao}, estarei aqui. "
            "Tenha um ótimo dia! 👋"
        )
        return state

    # ── Escalação ─────────────────────────────────────────────────────────────
    if state["context"] == "ESCALACAO":
        state["answer"] = (
            f"Entendo{saudacao}! Vou te conectar com um de nossos especialistas. 😊\n\n"
            "Você pode nos contatar pelos canais abaixo:\n"
            "📞 *Conta corrente:* (11) 3253-4455 ou 0300 105 1234\n"
            "💳 *Cartões:* 0800 728 4460 (24h)\n"
            "💬 *WhatsApp:* (11) 2650-9974\n"
            "🌐 *SAC:* 0800 772 5755 (24h)\n"
            "📋 *Ouvidoria:* 0800 770 1236 (seg-sex, 9h-18h)\n\n"
            "Posso ajudar com mais alguma coisa antes?"
        )
        return state

    # ── Encerramento ──────────────────────────────────────────────────────────
    if state["context"] == "ENCERRAMENTO":
        state["answer"] = (
            f"Fico feliz em ter ajudado{saudacao}! 😊\n\n"
            "Antes de ir, como você avalia o atendimento de hoje?\n"
            "⭐ 1 - Muito ruim\n"
            "⭐⭐ 2 - Ruim\n"
            "⭐⭐⭐ 3 - Regular\n"
            "⭐⭐⭐⭐ 4 - Bom\n"
            "⭐⭐⭐⭐⭐ 5 - Excelente"
        )
        return state

    # ── Fora do escopo ────────────────────────────────────────────────────────
    if state["context"] == "FORA_DO_ESCOPO":
        state["answer"] = (
            "Sou o assistente virtual do Banco Safra e só consigo ajudar "
            "com assuntos bancários. 😊\n\n"
            "Posso te ajudar com conta corrente, cartões, Pix, "
            "investimentos ou tarifas. O que você precisa?"
        )
        return state

    # ── Serviço não oferecido ─────────────────────────────────────────────────
    if state["context"] == "SERVICO_NAO_OFERECIDO":
        state["answer"] = (
            "Infelizmente esse serviço não está disponível no Banco Safra. 😕\n\n"
            "Posso te ajudar com algo que oferecemos? Temos conta corrente, "
            "cartões de crédito, Pix, investimentos e muito mais.\n"
            "Se preferir falar com um especialista, ligue para 0800 772 5755."
        )
        return state

    # ── Resposta com LLM ──────────────────────────────────────────────────────
    system = SYSTEM_PROMPT
    if nome_display:
        system += f"\n\nO cliente se chama {nome_display}. Use o nome dele naturalmente quando fizer sentido."

    contexto_rag = state["context"]
    if state["context"].startswith("SENTIMENTO_NEGATIVO:"):
        contexto_rag = state["context"].replace("SENTIMENTO_NEGATIVO:", "")
        system += (
            "\n\nATENÇÃO: O cliente está demonstrando frustração ou insatisfação. "
            "Priorize empatia antes de qualquer informação. Comece reconhecendo o "
            "sentimento dele, peça desculpas pelo transtorno e só então ofereça "
            "a solução. Use um tom mais cuidadoso e humano."
        )

    messages = [SystemMessage(content=system)]

    for msg in state["messages"][-6:]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            messages.append(AIMessage(content=msg["content"]))

    user_content = state["question"]
    if contexto_rag and not contexto_rag.startswith("NOME_CLIENTE"):
        user_content = (
            f"Contexto extraído da base de conhecimento:\n"
            f"{contexto_rag}\n\n"
            f"Pergunta do cliente: {state['question']}"
        )
    messages.append(HumanMessage(content=user_content))

    response = llm.invoke(messages)
    state["answer"] = response.content
    return state

# ── Roteadores ────────────────────────────────────────────────────────────────

def route_after_greeting(state: AgentState) -> str:
    ctx = state["context"]
    if ctx in ("SAUDACAO_INICIAL", "FEEDBACK_RECEBIDO") or ctx.startswith("NOME_CLIENTE:"):
        return "end"
    return "classify"

# ── Montagem do grafo ─────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("greeting",        greeting_node)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("generate_answer", answer_node)

    graph.set_entry_point("greeting")
    graph.add_conditional_edges(
        "greeting",
        route_after_greeting,
        {"end": END, "classify": "classify_intent"}
    )
    graph.add_edge("classify_intent", "generate_answer")
    graph.add_edge("generate_answer", END)
    return graph.compile()


agent_graph = build_graph()


def run_agent(session_id: str, question: str, history: list) -> str:
    state = AgentState(
        session_id=session_id,
        messages=history,
        question=question,
        context="",
        answer=""
    )
    result = agent_graph.invoke(state)
    return result["answer"]