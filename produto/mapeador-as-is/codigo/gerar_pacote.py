"""Gera manifest.json e declarativeAgent_0.json do Mapeador AS IS a partir de instrucoes.md.

Uso, na raiz do repositório:
    python produto/mapeador-as-is/codigo/gerar_pacote.py

As instruções vivem em codigo/instrucoes.md; o pacote nunca é editado à mão. testes/conferir_codigo.py confere que
o pacote está em dia.
"""
import json
import pathlib
import uuid

AGENTE = pathlib.Path(__file__).resolve().parents[1]
PACOTE = AGENTE / "pacote"
VERSAO = "1.0.0"
NOME = "Mapeador AS IS"

DESCRICAO = (
    "Conduz o mapeamento do processo atual (AS IS) com o time de negócio, em discoveries de projetos e produtos. "
    "Entrevista por fases (contexto, visão macro, personas, fluxos e atividades, ferramentas e dados, regras, rotinas, "
    "dores), lê atas, transcrições e manuais, e planeja o que falta e com quem. Entrega o mapa AS IS num HTML "
    "interativo de um arquivo só, com fluxos em raias, jornadas, dores, perguntas e modo de validação. Para continuar, "
    "anexe o mapa mais recente. Depois da validação, junta as cópias devolvidas pelo time, aponta os votos diferentes "
    "para o time decidir e gera a versão nova. Não propõe solução e não decide pelo time."
)

INICIOS = [
    ("Novo mapeamento", "Quero começar o mapeamento AS IS de um processo. Me conduza pela abertura."),
    ("Continuar um mapa", "Vou anexar o HTML mais recente do mapa para continuarmos de onde paramos."),
    ("O que falta e com quem", "Vou anexar o mapa. Quem devo entrevistar a seguir, em que ordem e com qual pauta?"),
    ("Ler um documento", "Vou anexar uma ata, transcrição, manual ou planilha. Registre o AS IS e me diga o que ainda "
                         "falta."),
    ("Incorporar a validação", "O time devolveu as cópias validadas. Vou anexar todas para você juntar e gerar a "
                               "versão nova."),
    ("Preparar a validação", "Como conduzo a sessão de validação do mapa com o time de negócio?"),
]

SKILLS = ["mapa-entrevista", "mapa-formato", "mapa-codigo", "mapa-validacao"]


def montar():
    app = str(uuid.uuid5(uuid.NAMESPACE_URL, "kit-agentes-de-ia/mapeador-as-is"))
    gpt = str(uuid.uuid5(uuid.NAMESPACE_URL, "kit-agentes-de-ia/gpt/mapeador-as-is"))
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
