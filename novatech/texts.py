"""Textos em português para tickets e avaliações, montados por partes.

São modelos combinados ao acaso, com ruído. Servem para praticar NLP, mas são
mais fáceis que texto real: diga isso ao apresentar qualquer métrica.
"""

TICKET_TOPICS = {
    "desempenho": ("Lentidão no sistema", ["as telas demoram para carregar", "o relatório trava antes de abrir", "o painel fica lento no fim do dia"]),
    "integracao": ("Falha na integração", ["a sincronização com o ERP parou", "a API retorna erro de autenticação", "os contatos não chegam na outra ferramenta"]),
    "cobranca": ("Dúvida sobre cobrança", ["a fatura veio com valor diferente", "fui cobrado por um usuário que já saiu", "preciso da nota fiscal deste mês"]),
    "usabilidade": ("Dificuldade de uso", ["não encontro onde criar o relatório", "a equipe não entendeu o novo fluxo", "preciso de ajuda para configurar o funil"]),
    "erro": ("Erro na aplicação", ["aparece erro ao salvar a oportunidade", "a exportação gera um arquivo vazio", "o login falha para alguns usuários"]),
}
ANGRY = ["Já é a terceira vez que isso acontece.", "Estamos parados e precisamos de solução hoje.",
         "Se continuar assim vamos rever o contrato.", "Ninguém retornou o contato anterior."]
CALM = ["Podem me orientar?", "Quando for possível, verifiquem.", "Obrigado desde já.",
        "Não é urgente, mas gostaria de entender."]

POSITIVE = ["a equipe adotou muito rápido", "o suporte resolve tudo com agilidade", "os relatórios mudaram nossa rotina",
            "o funil ficou muito mais claro", "a integração funcionou de primeira"]
NEGATIVE = ["o sistema vive lento", "o suporte demora demais para responder", "a integração quebra toda semana",
            "o preço não compensa o que entrega", "a ferramenta é confusa para o time"]
NEUTRAL = ["atende o básico", "funciona, mas falta personalização", "ainda estamos avaliando",
           "é parecido com o que já usávamos"]
OPENERS = {"pos": ["Gostamos muito:", "Recomendo,", "Ótima experiência:", ""],
           "neg": ["Frustrante:", "Infelizmente", "Não recomendo,", ""],
           "neu": ["No geral,", "Até agora", "É mediano:", ""]}


def _sentence(parts) -> str:
    text = " ".join(p for p in parts if p).strip()
    return text[0].upper() + text[1:] + ("" if text.endswith((".", "?", "!")) else ".")


def ticket_text(rng, bad: bool):
    category = str(rng.choice(list(TICKET_TOPICS)))
    subject, details = TICKET_TOPICS[category]
    # 10% com o tom trocado, para o texto não entregar a resposta
    angry = bad if rng.random() > 0.10 else not bad
    description = _sentence([str(rng.choice(details))])
    return category, subject, f"{description} {rng.choice(ANGRY if angry else CALM)}"


def review_text(rng, rating: int) -> str:
    tone = "pos" if rating >= 4 else "neg" if rating <= 2 else "neu"
    pool = {"pos": POSITIVE, "neg": NEGATIVE, "neu": NEUTRAL}[tone]
    parts = [str(rng.choice(OPENERS[tone])), str(rng.choice(pool))]
    if rng.random() < 0.35:
        other = {"pos": NEGATIVE, "neg": POSITIVE, "neu": POSITIVE + NEGATIVE}[tone]
        parts.append("apesar de que " + str(rng.choice(other)) if tone == "neg"
                     else "porém " + str(rng.choice(other)))
    return _sentence(parts)
