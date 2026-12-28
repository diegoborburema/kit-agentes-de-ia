"""Gera manifest.json e declarativeAgent_0.json do Arquiteto de Solução a partir de instrucoes.md.

Uso, na raiz do repositório:
    python produto/arquiteto-de-solucao/codigo/gerar_pacote.py

As instruções vivem em codigo/instrucoes.md; o pacote nunca é editado à mão. testes/conferir_codigo.py confere que
o pacote está em dia.
"""
import json
import pathlib
import uuid

AGENTE = pathlib.Path(__file__).resolve().parents[1]
PACOTE = AGENTE / "pacote"
VERSAO = "1.0.0"
NOME = "Arquiteto de Solução"

DESCRICAO = (
    "Transforma o mapa AS-IS num painel visual da solução: dores priorizadas, alternativas, requisitos com MoSCoW, "
    "jornada antes e depois, dados, entregas da POC à escala e protótipo navegável, para decidir no Gate 1 se vale "
    "construir."
)

INICIOS = [
    ("Começar uma solução",
     "Quero começar uma solução. Vou anexar o mapa AS-IS e as transcrições; se eu não tiver o mapa, "
     "comece pelo meu relato. Crie o painel e proponha a priorização das dores, com o racional e o "
     "benefício de resolver cada uma."),
    ("Continuar uma solução",
     "Vou anexar o painel mais recente ou colar o contexto dele. Diga onde o projeto está, o que falta "
     "em cada etapa e já proponha a próxima."),
    ("Atualizar após a reunião",
     "Editei o painel na reunião com o negócio e vou colar o contexto dele. Respeite o que foi "
     "definido, atualize o que depende dessas mudanças e aponte os conflitos."),
    ("Criar o protótipo",
     "Vou anexar o painel ou colar o contexto dele, com as transcrições. Crie o protótipo navegável, "
     "com indicadores, a tarefa principal, simulação com cálculo explicado e histórico de decisões. "
     "Use só dados fictícios."),
    ("Preparar o Gate 1 e o PRD",
     "Vou anexar o painel ou colar o contexto dele. Revise a prontidão para o Gate 1, liste as lacunas "
     "por responsável e prepare o resumo para o Assistente de PRD, separando o confirmado do que é "
     "hipótese."),
    ("Ver um exemplo",
     "exemplo"),
]

SKILLS = ["solucao-entrada", "solucao-desenho", "solucao-valor", "solucao-prototipo", "solucao-entrega"]


def montar():
    app = str(uuid.uuid5(uuid.NAMESPACE_URL, "kit-agentes-de-ia/arquiteto-de-solucao"))
    gpt = str(uuid.uuid5(uuid.NAMESPACE_URL, "kit-agentes-de-ia/gpt/arquiteto-de-solucao"))
    agente = {
        "version": "v1.8",
        "id": f"{app}.gpt.{gpt}",
        "actions": [],
        "conversation_starters": [{"text": t, "title": n} for n, t in INICIOS],
        "name": NOME,
        "description": DESCRICAO,
        "instructions": (AGENTE / "codigo/instrucoes.md").read_text(encoding="utf-8").strip(),
        "behavior_overrides": {"default_response_mode": "Think deeper",
                               "special_instructions": {"discourage_model_knowledge": False}},
        "capabilities": [{"name": "CodeInterpreter"}],
        "agent_skills": [{"folder": f"skills/{s}"} for s in SKILLS],
    }
    manifesto = {
        "version": VERSAO,
        "id": app,
        "developer": {"name": "Kit de agentes de IA (github.com/diegoborburema)",
                      "websiteUrl": "https://go.microsoft.com/fwlink/?linkid=2352565",
                      "privacyUrl": "https://go.microsoft.com/fwlink/?linkid=2138865",
                      "termsOfUseUrl": "https://go.microsoft.com/fwlink/?linkid=2138950"},
        "name": {"short": NOME, "full": NOME},
        "description": {"short": "Criado com o Construtor de Agentes do Microsoft 365 Copilot", "full": DESCRICAO},
        "icons": {"outline": "outline.png", "color": "color.png"},
        "accentColor": "#E3F1EE",
        "validDomains": ["*.botframework.com", "*.*.botframework.com", "copilotstudio.microsoft.com",
                         "copilotstudio.preview.microsoft.com"],
        "$schema": "https://developer.microsoft.com/en-us/json-schemas/teams/v1.28/MicrosoftTeams.schema.json",
        "manifestVersion": "1.28",
        "copilotAgents": {"declarativeAgents": [{"id": f"{app}.gpt.{gpt}", "file": "declarativeAgent_0.json"}]},
    }
    return {"declarativeAgent_0.json": agente, "manifest.json": manifesto}


def texto(d):
    return json.dumps(d, indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    for nome, d in montar().items():
        (PACOTE / nome).write_text(texto(d), encoding="utf-8", newline="\n")
        print("gravado:", PACOTE / nome)
