# Gerado por ferramentas/montar_skills.py a partir de: produto/assistente-de-prd/codigo/estrutura.py produto/assistente-de-prd/codigo/prd_docx.py produto/assistente-de-prd/codigo/heranca.py produto/assistente-de-prd/codigo/cli_prd.py. Não edite aqui.

# ==== produto/assistente-de-prd/codigo/estrutura.py
# ---------------------------------------------------------------- PRD: estrutura do documento
# Fonte única das seções do PRD. Gera o template (gerar_template.py) e guia a leitura e a gravação (prd_docx.py).
# Cada seção tem um ID ("01.1"), um título e blocos:
#   ("campos", [rótulo ou (rótulo, [opções])])          -> tabela de 2 colunas: rótulo | valor
#   ("tabela", nome, [colunas], linhas_fixas, n_vazias) -> tabela com cabeçalho; a 1ª coluna das linhas fixas é a chave
#   ("grade", canvas)                                    -> quadro de um canvas (etapa 04)
# A orientação ("guia") sai em cinza itálico no template e nunca conta como conteúdo.

HORIZONTE_PADRAO = 5
ANOS = [f"Ano {i}" for i in range(1, HORIZONTE_PADRAO + 1)]

ETAPAS = [
    ("01", "Dor", "Qual problema, de quem e de que tamanho, sem falar da solução."),
    ("02", "Requisitos e critérios de aceite por release",
     "O que a solução precisa fazer em cada release, e como saber que está pronta."),
    ("03", "Solução e benefícios", "Que produto, para quem, e quanto ele vale em cada release."),
    ("04", "Refinamento técnico e custos", "Como construir, com que riscos e quanto custa."),
    ("05", "Go-live e transição", "Como a solução entra em produção e como voltar se der errado."),
]

OPCOES_LANCAMENTO = ["Big bang", "Por ondas", "Piloto e expansão"]
SIM_NAO_NAOSEI = ["Sim", "Não", "Não sei"]

SECOES = [
    # ---------------------------------------------------------------- 01 Dor
    {"id": "01.1", "titulo": "Problema e contexto", "etapa": "01", "dono": "PM, com o sponsor",
     "guia": "Bom quando descreve a dor e quem a sente sem citar a solução, o \"por que agora\" tem um gatilho com "
             "data ou evento e quem sente a dor tem área e volume.",
     "blocos": [("campos", ["Problema ou oportunidade", "Por que agora", "Prioridade estratégica",
                            "Quem sente a dor"])]},
    {"id": "01.2", "titulo": "Como é hoje", "etapa": "01", "dono": "PM",
     "guia": "Uma linha por persona: volume, o passo a passo atual em uma frase e uma evidência com data.",
     "blocos": [("tabela", "personas", ["Persona", "Volume", "Como faz hoje", "Principal dor", "Evidência"], [], 3)]},
    {"id": "01.3", "titulo": "Tamanho da dor", "etapa": "01", "dono": "PM, com o sponsor",
     "guia": "Pelo menos uma dimensão com baseline numérico, unidade e fonte. É o tamanho do problema hoje, "
             "não o benefício.",
     "blocos": [("tabela", "dimensoes", ["Dimensão", "Indicador atual", "Ordem de grandeza", "Fonte"],
                 ["Financeira", "Operacional", "Risco ou compliance"], 0)]},
    {"id": "01.4", "titulo": "Hipótese e alternativas", "etapa": "01", "dono": "PM",
     "guia": "Hipótese: \"Se [capacidade], [usuário] conseguirá [resultado], reduzindo [dor]\". No porte G, as "
             "alternativas (processo, ferramenta de mercado, não fazer) têm o motivo do descarte.",
     "blocos": [("campos", ["Hipótese", "Alternativas consideradas"])]},
    # ---------------------------------------------------------------- 02 Requisitos por release
    {"id": "02.1", "titulo": "Requisitos funcionais e critérios de aceite", "etapa": "02", "dono": "PM, com o negócio",
     "guia": "Todo Must na R1; Could na R1 só com motivo; Won't vai para o fora do escopo. Todo RF da release que "
             "vai ser construída tem critério verificável (\"pronto quando…\", com dado, caso e tolerância).",
     "blocos": [("tabela", "rfs", ["ID", "A solução deverá", "Prioridade", "Release", "Critério de aceite"], [], 5)]},
    {"id": "02.2", "titulo": "Mapa de releases", "etapa": "02", "dono": "PM, com o sponsor",
     "guia": "Os RFs da 02.1 agrupados em quantas releases o produto precisar (R1 = MVP). Cada release entrega "
             "valor sozinha e tem um critério de saída.",
     "blocos": [("tabela", "releases", ["Release", "Objetivo", "RFs incluídos", "Critério de saída", "Data-alvo"],
                 [], 3)]},
    {"id": "02.3", "titulo": "Indicadores e regras de negócio", "etapa": "02", "dono": "PM, com o sponsor",
     "guia": "Só se o produto calcula ou mostra indicadores: numerador, denominador e janela; um relatório "
             "contra o qual conferir; o dono é uma pessoa.",
     "blocos": [("tabela", "indicadores", ["Indicador", "Fórmula e janela", "Referência para conferir", "Dono"],
                 [], 2)]},
    {"id": "02.4", "titulo": "Requisitos não funcionais", "etapa": "02", "dono": "PM",
     "guia": "Frequência e perfis de acesso em todo porte; no G, toda categoria com forma de verificação.",
     "blocos": [("tabela", "nfr", ["Requisito", "Esperado", "Release", "Como verificar"],
                 ["Frequência de atualização", "Disponibilidade", "Perfis de acesso", "Desempenho",
                  "Explicabilidade"], 0)]},
    {"id": "02.5", "titulo": "Dados necessários", "etapa": "02", "dono": "PM, com o negócio",
     "guia": "Todo RF da R1 que depende de dado tem pelo menos um D-nn. Origem, acesso e cuidados ficam no "
             "Anexo C.",
     "blocos": [("tabela", "dados", ["ID", "Informação", "Para qual RF", "Principais campos", "Frequência",
                                     "Histórico", "Release"], [], 4)]},
    {"id": "02.6", "titulo": "Fora do escopo", "etapa": "02", "dono": "PM, com o sponsor",
     "guia": "Os pedidos que apareceram e não entraram, cada um com o motivo. Vazio é ◐: o que não está escrito "
             "vira discussão depois.",
     "blocos": [("tabela", "fora", ["Item", "Motivo", "Reavaliar quando"], [], 3)]},
    # ---------------------------------------------------------------- 03 Solução e benefícios
    {"id": "03.1", "titulo": "Visão da solução", "etapa": "03", "dono": "PM",
     "guia": "A saída em linguagem de negócio; a decisão apoiada é específica; o consumo tem ferramenta, "
             "frequência e momento do processo.",
     "blocos": [("campos", ["O que a solução faz",
                            ("Tipo de produto", ["Dashboard", "Modelo", "Data product", "API", "Aplicação",
                                                 "Automação", "Agente"]),
                            "Decisão ou processo apoiado", "Onde e como é consumida"])]},
    {"id": "03.2", "titulo": "Jornada e protótipo", "etapa": "03", "dono": "PM",
     "guia": "No porte G, protótipo testado com usuários e aprendizados registrados.",
     "blocos": [("campos", ["Jornada TO-BE", "Protótipo", ("Teste com usuários", ["Sim", "Não", "N/A"]),
                            "Aprendizados"])]},
    {"id": "03.3", "titulo": "Benefícios por release", "etapa": "03", "dono": "Sponsor, com o PM",
     "guia": "Todo KPI tem baseline (da 01.3), meta com prazo, método e quem mede. Os valores por ano vêm do "
             "sponsor ou de uma fonte, nunca de estimativa.",
     "blocos": [("tabela", "kpis", ["KPI", "Tipo", "Baseline", "Meta e prazo", "Método e responsável", "Release"],
                 [], 2),
                ("tabela", "valores", ["KPI"] + ANOS + ["Total"], ["TOTAL"], 2),
                ("campos", ["Premissas do benefício", "Benefícios não financeiros", "Validação do sponsor"])]},
    {"id": "03.4", "titulo": "Estratégia de lançamento (preliminar)", "etapa": "03", "dono": "Sponsor, com o PM",
     "guia": "As premissas de adoção do benefício batem com ela. O detalhe vem na 05.1.",
     "blocos": [("campos", [("Forma de lançamento", OPCOES_LANCAMENTO), "Convivência com a solução atual",
                            "Dono da mudança"])]},
    {"id": "03.5", "titulo": "Triagem de governança", "etapa": "03", "dono": "PM",
     "guia": "Todo \"sim\" ou \"não sei\" tem ação e responsável. Vira insumo do canvas de Segurança e do Anexo E.",
     "blocos": [("tabela", "triagem", ["Pergunta", "Resposta", "Ação", "Responsável"],
                 ["Envolve dados pessoais?", "Todo dado tem um dono?", "Cria ou muda um indicador?",
                  "Usa IA (modelo, IA generativa ou agente)?"], 0)]},
    # ---------------------------------------------------------------- 04 Refinamento técnico e custos
    {"id": "04.1", "titulo": "Arquitetura e componentes", "etapa": "04", "dono": "Especialistas técnicos",
     "guia": "Desenho de fontes, ingestão, transformação, modelo e consumo. Todo desvio do padrão da empresa "
             "tem uma decisão registrada (04.3).",
     "blocos": [("campos", ["Desenho", "Aderência ao padrão"]),
                ("tabela", "componentes", ["Componente", "Tecnologia", "Novo ou reuso", "Responsável"], [], 4)]},
    {"id": "04.2", "titulo": "Canvas por especialidade", "etapa": "04", "dono": "Cada especialista, no seu canvas",
     "guia": "Um quadro por especialidade. Cada bloco fica preenchido ou \"N/A\" com motivo. O bloco de esforço "
             "e custo alimenta a 04.5.",
     "blocos": [("grade", "eng"), ("grade", "cie"), ("grade", "sw"), ("grade", "seg"), ("grade", "op")]},
    {"id": "04.3", "titulo": "Decisões de arquitetura", "etapa": "04", "dono": "Especialistas técnicos",
     "guia": "Obrigatório no porte G; recomendado no M.",
     "blocos": [("tabela", "decisoes", ["ID", "Decisão", "Alternativas", "Racional"], [], 2)]},
    {"id": "04.4", "titulo": "Requisitos de IA", "etapa": "04", "dono": "Ciência de dados ou PM",
     "guia": "Quando a solução tem modelo preditivo, IA generativa ou agente, os requisitos ficam no Anexo E.",
     "blocos": [("campos", [("Há IA na solução?", ["Sim", "Não"]), "Onde está"])]},
    {"id": "04.5", "titulo": "Custos", "etapa": "04", "dono": "Especialistas técnicos, com o PM",
     "guia": "Toda linha com premissa e fonte, ou \"0\" com motivo. O custo por FTE só entra com fonte. Total no "
             "horizonte = build + run no ano 1 + run por ano × (horizonte − 1).",
     "blocos": [("tabela", "custos", ["Categoria", "Build", "Run no ano 1", "Run por ano depois",
                                      "Total no horizonte", "Premissa e fonte"],
                 ["Desenvolvimento – time interno", "Desenvolvimento – fornecedor", "Nuvem – processamento",
                  "Nuvem – armazenamento", "Licenças", "Aquisição de dados", "Uso de IA (inferência ou tokens)",
                  "Sustentação", "Evolução e retreino", "Go-live e convivência", "Adoção e mudança", "TOTAL"], 0)]},
    {"id": "04.6", "titulo": "Business case", "etapa": "04", "dono": "PM, com o revisor",
     "guia": "Só quando 03.3 e 04.5 estão com ✓. Resultado líquido = benefício − build − run, por ano; ROI = "
             "(benefício − custo total) ÷ custo total; payback = mês em que o acumulado fica positivo.",
     "blocos": [("tabela", "bc", ["Linha"] + ANOS + ["Total"],
                 ["Benefício (03.3)", "Build (04.5)", "Run (04.5)", "Resultado líquido"], 0),
                ("campos", ["Payback", "ROI no horizonte", "Sensibilidade (benefício 30% menor)"])]},
    # ---------------------------------------------------------------- 05 Go-live e transição
    {"id": "05.1", "titulo": "Estratégia de go-live", "etapa": "05", "dono": "Sponsor, com o PM",
     "guia": "A convivência tem duração e critério de desligamento mensurável; o time do negócio tem papéis, "
             "horas por semana e período.",
     "blocos": [("campos", [("Forma de lançamento", OPCOES_LANCAMENTO), "O que a solução substitui",
                            "Convivência com a solução atual", "Critério para desligar a solução atual",
                            "Time do negócio na transição", "Operação assistida", "Janelas a evitar",
                            "Dono da mudança"])]},
    {"id": "05.2", "titulo": "Homologação por release", "etapa": "05", "dono": "PM, com o sponsor",
     "guia": "O aceite é de uma pessoa nomeada. O roteiro tem um caso por RF da release, a partir dos critérios "
             "da 02.1.",
     "blocos": [("campos", ["Quem dá o aceite", "Homologadores", "Período e ambiente",
                            "Critério de aceite da release"]),
                ("tabela", "roteiro", ["Caso", "RF", "Como testar", "Resultado esperado", "Release"], [], 4)]},
    {"id": "05.3", "titulo": "Fases da transição", "etapa": "05", "dono": "PM, com os especialistas",
     "guia": "Toda fase que se aplica tem datas, participantes e critério de saída; a que não se aplica fica "
             "\"N/A\".",
     "blocos": [("tabela", "fases", ["Fase", "O que acontece", "Início e fim", "Participantes", "Critério de saída",
                                     "Responsável"],
                 ["Homologação", "Operação assistida", "Go-live: onda 1", "Go-live: onda n", "Convivência",
                  "Hypercare", "Handover", "Desligamento da solução atual"], 0)]},
    {"id": "05.4", "titulo": "Go/no-go", "etapa": "05", "dono": "PM",
     "guia": "Todo critério tem responsável, e a decisão tem quem e quando.",
     "blocos": [("tabela", "gonogo", ["Critério", "Como verificar", "Responsável"],
                 ["Homologação da release aceita", "Dados reconciliados com a fonte", "Acessos concedidos",
                  "Suporte e runbook prontos", "Comunicação feita", "Rollback ensaiado",
                  "Qualidade da IA atendida (quando houver)"], 0),
                ("campos", ["Quem decide e quando"])]},
    {"id": "05.5", "titulo": "Cutover, contingência e rollback", "etapa": "05", "dono": "Especialistas, com o PM",
     "guia": "Contingência é seguir sem voltar atrás; rollback é voltar. Os gatilhos são mensuráveis e a "
             "solução atual fica disponível até uma data definida.",
     "blocos": [("campos", ["Cutover (sequência, janela e dono)", "Contingência", "Gatilhos de rollback",
                            "Como voltar", "Tempo máximo para voltar", "Quem decide e como comunica",
                            "Solução atual disponível até"])]},
    {"id": "05.6", "titulo": "Comunicação, treinamento e adoção", "etapa": "05", "dono": "Dono da mudança",
     "guia": "Todo público tem ação, data relativa ao go-live e responsável. A métrica de adoção é a mesma "
             "premissa do benefício (03.3).",
     "blocos": [("tabela", "publicos", ["Público", "O que muda", "Ação", "Canal", "Quando", "Responsável"],
                 ["Usuários finais", "Gestores dos usuários", "Áreas impactadas", "Suporte"], 0),
                ("campos", ["Treinamento", "Material de apoio", "Canal de suporte", "Métrica de adoção"])]},
    {"id": "05.7", "titulo": "Acordo de entrega", "etapa": "05", "dono": "PM, com o revisor",
     "guia": "Cita os IDs e as seções, sem reescrever o conteúdo.",
     "blocos": [("campos", ["Escopo da R1", "Fora do escopo", "Indicadores acordados", "Aceite", "Go-live",
                            "Critérios de handover", "Quem conduz a execução", "Datas"])]},
]

CANVAS = {
    "eng": ("Engenharia de dados", "Quase sempre", [
        ("Fontes e acesso", "De onde vem cada D-nn, e o acesso já existe?"),
        ("Ingestão e frequência", "Como e de quanto em quanto tempo os dados chegam?"),
        ("Transformação e modelagem", "Que tabelas e regras saem da ingestão?"),
        ("Qualidade e reconciliação", "Contra o que os números são conferidos, e com que tolerância?"),
        ("Lineage e catálogo", "Onde o dado fica documentado e rastreável?"),
        ("Ambientes", "Desenvolvimento, teste e produção existem, com quais acessos?"),
        ("Volume e desempenho", "Quanto dado, e quanto tempo cada carga pode levar?"),
        ("Operação e alertas", "O que é monitorado e quem recebe o alerta?"),
        ("Esforço e custo", "FTE por período, build e run, com fonte.")]),
    "cie": ("Ciência de dados", "Só com modelo", [
        ("Decisão e variável-alvo", "O que o modelo prevê, para qual decisão, com que horizonte?"),
        ("Dados e features", "Que dados entram, com qual histórico?"),
        ("Base de comparação e métricas", "Contra o que o modelo é comparado; métrica técnica e de negócio."),
        ("Validação antes da produção", "Como e com qual limiar o modelo é aprovado?"),
        ("Explicabilidade e vieses", "O que o usuário vê sobre o porquê; que grupos conferir."),
        ("Monitoramento e retreino", "O que dispara a revisão ou o retreino?"),
        ("Operação do modelo", "Quem opera, onde roda, como é versionado?"),
        ("Esforço e custo", "FTE por período, build e run, com fonte.")]),
    "sw": ("Software", "Com aplicação, API ou automação", [
        ("Arquitetura da aplicação", "Front-end, back-end e serviços."),
        ("Integrações e APIs", "Com quais sistemas conversa, e como?"),
        ("Autenticação e autorização", "Como implementa os perfis da 02.4?"),
        ("Não funcionais atendidos", "Como atende a 02.4 (desempenho, disponibilidade)?"),
        ("Testes", "Unitários, de integração e de carga."),
        ("Esteira e ambientes", "Como o código chega à produção?"),
        ("Observabilidade", "Logs, métricas e alertas."),
        ("Esforço e custo", "FTE por período, build e run, com fonte.")]),
    "seg": ("Segurança", "Sempre (simplificado no porte P)", [
        ("Classificação dos dados", "A classificação mais alta entre os D-nn."),
        ("Dados pessoais", "Base legal, minimização e retenção."),
        ("Modelo de acesso", "Perfis da 02.4 e menor privilégio."),
        ("Ameaças e controles", "O que pode dar errado e o que impede."),
        ("Segredos e chaves", "Onde ficam e quem acessa."),
        ("Logs e auditoria", "O que é registrado e por quanto tempo."),
        ("Terceiros", "Fornecedores e serviços externos que tocam o dado."),
        ("Aprovações necessárias", "Quem precisa aprovar antes do go-live."),
        ("Esforço e custo", "FTE por período, build e run, com fonte.")]),
    "op": ("Operação e sustentação", "Sempre (simplificado no porte P)", [
        ("Pipelines e agendamentos", "O que roda, quando e em que ordem."),
        ("Monitoramento e alertas", "O que é acompanhado e quem é avisado."),
        ("Dono operacional", "Uma pessoa ou um time nomeado."),
        ("SLA", "Parte da disponibilidade da 02.4."),
        ("Runbook", "O que fazer em cada falha conhecida."),
        ("Suporte e escalonamento", "Quem atende e para quem escala."),
        ("Transferência de conhecimento", "Como e quando o time de operação aprende."),
        ("Esforço e custo de run", "FTE e custos por ano, com fonte.")]),
}

PAINEL_CAMPOS = ["Produto", ("Tipo", ["Produto novo", "Evolução"]), ("Porte", ["P", "M", "G"]),
                 "Horizonte do business case", "Etapa atual", "Versão vigente", "Versão assinada"]
PAINEL_BC = ["Benefício no horizonte", "Custo total no horizonte", "Resultado líquido", "ROI", "Payback"]
PESSOAS = ["Sponsor", "PM", "Engenharia de dados", "Ciência de dados", "Software", "Segurança", "Operação",
           "Revisor do gate", "Dono da mudança"]

GATES = {
    "1": ("Gate 1 · Vale construir?", [
        "O problema descreve a dor sem citar a solução, com quem sente e volume (01.1)",
        "O tamanho da dor tem baseline com fonte (01.3)",
        "Todo RF da R1 com prioridade e critério de aceite verificável (02.1)",
        "Mapa de releases com objetivo e critério de saída (02.2)",
        "Dados da R1 mapeados (02.5)",
        "Fora do escopo preenchido (02.6)",
        "Visão da solução com decisão apoiada e consumo (03.1)",
        "Benefício com baseline, meta, prazo, método e responsável (03.3)",
        "Estratégia de lançamento preliminar e dono da mudança (03.4)",
        "Triagem de governança com ações (03.5)",
        "Riscos e dependências conhecidos no Anexo A"]),
    "2": ("Gate 2 · PRD assinado", [
        "Condições do Gate 1 resolvidas",
        "Arquitetura e componentes, com os desvios decididos (04.1 e 04.3)",
        "Canvas aplicáveis completos (04.2)",
        "Requisitos de IA com limiar e conjunto de avaliação, quando há IA (Anexo E)",
        "Custos com premissa e fonte (04.5)",
        "Business case fechado (04.6)",
        "Estratégia de go-live e fases com critério de saída (05.1 e 05.3)",
        "Homologação da R1 com roteiro e aceite nomeado (05.2)",
        "Go/no-go com responsáveis e quem decide (05.4)",
        "Cutover, contingência e rollback com gatilhos mensuráveis (05.5)",
        "Comunicação e métrica de adoção (05.6)",
        "Acordo de entrega (05.7)",
        "Pessoas completas"]),
}
DECISOES_GATE = ["Pronto", "Pronto com condições", "Não pronto"]

ANEXOS = [
    {"id": "A", "titulo": "Riscos, dependências e pendências",
     "guia": "Só o que o PM aceitar, com dono e prazo quando informados. Tipo: risco, dependência, pendência ou "
             "condição de gate.",
     "blocos": [("tabela", "pendencias", ["ID", "Tipo", "Descrição", "Origem", "Gate", "Bloqueante", "Dono",
                                          "Prazo"], [], 3)]},
    {"id": "B", "titulo": "Versões e pedidos de mudança",
     "guia": "A versão é registrada a cada gravação. Depois do PRD assinado, toda mudança vira um pedido.",
     "blocos": [("tabela", "versoes", ["Versão", "Data", "O que mudou", "Autor"], [], 1),
                ("tabela", "mudancas", ["ID", "Data", "Pedido", "Impacto", "Decisão"], [], 1)]},
    {"id": "C", "titulo": "Dados: origem, acesso e cuidados",
     "guia": "Uma linha por D-nn da 02.5. O negócio informa o que souber; a engenharia confirma.",
     "blocos": [("tabela", "origem", ["ID", "Onde existe hoje", "Disponível hoje", "Forma de acesso",
                                      "Classificação", "Dados pessoais", "Dono do dado", "Confirmado"], [], 4)]},
    {"id": "D", "titulo": "Capacity e custos por especialidade",
     "guia": "FTE por período e especialidade. O custo por FTE só entra com fonte.",
     "blocos": [("tabela", "capacity", ["Período", "Engenharia", "Ciência", "Software", "Segurança", "Operação",
                                        "Total"], ["TOTAL"], 3),
                ("tabela", "consolidacao", ["Especialidade", "Interno ou externo", "Total FTE-mês",
                                            "Custo por FTE-mês", "Custo", "Fonte"],
                 ["Engenharia de dados", "Ciência de dados", "Software", "Segurança", "Operação"], 0)]},
    {"id": "E", "titulo": "Requisitos de IA",
     "guia": "Para modelo preditivo, IA generativa ou agente. Bom quando o limiar e o conjunto de avaliação "
             "existem antes do build, com dono, e toda decisão de risco tem revisão humana.",
     "blocos": [("campos", [("Tipo de IA", ["Modelo preditivo", "IA generativa", "Agente", "Regras"]),
                            "Tarefa ou decisão apoiada", "Entradas e saídas, com exemplos", "Métrica técnica",
                            "Métrica de negócio", "Limiar para ir à produção", "Comparação com o jeito atual",
                            "Conjunto de avaliação e quem valida", "Revisão humana",
                            "Limites e o que fazer quando falha", "Transparência para o usuário",
                            "Vieses e equidade", "Monitoramento e gatilho de revisão", "Custo por uso"])]},
]


def rotulo(campo):
    return campo[0] if isinstance(campo, tuple) else campo


def opcoes(campo):
    return campo[1] if isinstance(campo, tuple) else None


def secao(sid):
    """A seção ou o anexo pelo ID ("01.1", "A")."""
    for s in SECOES + ANEXOS:
        if s["id"] == sid:
            return s
    raise KeyError(sid)

# ==== produto/assistente-de-prd/codigo/prd_docx.py
# ---------------------------------------------------------------- PRD: leitura e gravação do .docx
# Montado depois de estrutura.py (usa SECOES, CANVAS, ANEXOS, GATES, rotulo, opcoes, secao sem importar).
# Este módulo só lê e grava dados. Quem julga a qualidade de cada seção é o agente.
import copy
import re
import unicodedata
from datetime import date

from docx import Document
from docx.oxml.ns import qn
from docx.shared import RGBColor

GUIA_COR = "808080"
MARCADO, VAZIO_OP = "☒", "☐"


class PedidoInvalido(Exception):
    """Erro no pedido de gravação: nada é gravado."""


def _n(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.%/ ]", " ", t)).strip()


def _eh_guia(run):
    try:
        cor = run.font.color.rgb if run.font.color is not None and run.font.color.type is not None else None
    except Exception:
        cor = None
    return bool(run.italic) and cor is not None and str(cor).upper() == GUIA_COR


def _texto_celula(cel, pular=0):
    """Texto de uma célula sem a orientação em cinza; `pular` ignora os primeiros parágrafos (título do bloco)."""
    linhas = []
    for p in cel.paragraphs[pular:]:
        t = "".join(r.text for r in p.runs if not _eh_guia(r)).strip()
        if t:
            linhas.append(t)
    return "\n".join(linhas)


def _opcao_valor(texto):
    """'☒ Sim   ☐ Não' -> 'Sim'; só caixas vazias -> ''; texto livre -> o próprio texto."""
    if VAZIO_OP not in texto and MARCADO not in texto:
        return texto
    marcadas = re.findall(r"☒\s*([^☐☒]+)", texto)
    return "; ".join(m.strip() for m in marcadas)


def _nivel(par):
    try:
        nome = (par.style.name or "").lower()
    except Exception:
        nome = ""
    m = re.search(r"(heading|t[ií]tulo)\s*(\d)", nome)
    if m:
        return int(m.group(2))
    ppr = par._p.pPr
    ol = ppr.find(qn("w:outlineLvl")) if ppr is not None else None
    return int(ol.get(qn("w:val"))) + 1 if ol is not None else None


_CANVAS_POR_NOME = {_n(v[0]): k for k, v in CANVAS.items()}


def _mapa(doc):
    """{chave: [tabelas na ordem]}. Chaves: painel, checkpoints, gates, painel_bc, pessoas, '01.1'…,
    'canvas:eng'…, 'gate1', 'gate2', 'A'…'E'. A chave vem do título (Heading) que precede a tabela."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    mapa, atual = {}, None
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:p"):
            par = Paragraph(el, doc)
            nivel = _nivel(par)
            if not nivel:
                continue
            t = par.text.strip()
            n = _n(t)
            if nivel == 1:
                m = re.match(r"^anexo ([a-e])\b", n)
                g = re.match(r"^gate ([12])\b", n)
                atual = (m.group(1).upper() if m else f"gate{g.group(1)}" if g else
                         "painel" if n.startswith("painel") else None)
            elif nivel == 2:
                m = re.match(r"^(\d\d\.\d)\b", t)
                sub = {"checkpoints": "checkpoints", "gates": "gates", "business case": "painel_bc",
                       "pessoas": "pessoas"}
                atual = m.group(1) if m else sub.get(n, atual)
            elif nivel == 3 and n.startswith("canvas"):
                nome = _n(t.split("·", 1)[-1])
                atual = f"canvas:{_CANVAS_POR_NOME.get(nome, nome)}"
        elif el.tag == qn("w:tbl") and atual:
            mapa.setdefault(atual, []).append(Table(el, doc))
    return mapa


def _blocos_de(sid):
    """Blocos de tabela (campos e tabela) de uma seção ou anexo, na ordem do documento."""
    return [b for b in secao(sid)["blocos"] if b[0] in ("campos", "tabela")]


# ---------------------------------------------------------------- leitura

def _ler_campos(t):
    out = {}
    for row in t.rows:
        rot = _texto_celula(row.cells[0])
        if rot:
            out[rot] = _opcao_valor(_texto_celula(row.cells[-1]))
    return out


def _ler_tabela(t, fixas):
    cab = [_texto_celula(c) for c in t.rows[0].cells]
    linhas = []
    for row in t.rows[1:]:
        vals = [_opcao_valor(_texto_celula(c)) for c in row.cells]
        d = dict(zip(cab, vals))
        chave_fixa = vals and _n(vals[0]) in {_n(f) for f in fixas}
        conteudo = any(v for v in (vals[1:] if chave_fixa else vals))
        if conteudo:
            linhas.append(d)
    return linhas


def _ler_grade(t, chave):
    blocos = {}
    for row in t.rows:
        for cel in row.cells:
            if not cel.paragraphs or not cel.paragraphs[0].text.strip():
                continue
            titulo = cel.paragraphs[0].text.strip()
            blocos[titulo] = _texto_celula(cel, pular=1)
    return blocos


def ler_prd(caminho):
    """Lê o PRD e devolve um dicionário com o painel, as seções, os canvas, os gates e os anexos."""
    doc = Document(caminho)
    mapa = _mapa(doc)
    if not any(k in mapa for k in ("01.1", "painel")):
        raise ValueError("o arquivo não segue o template do PRD (não achei o painel nem a seção 01.1)")
    d = {"painel": {}, "checkpoints": {}, "gates": {}, "painel_bc": {}, "pessoas": {}, "secoes": {}, "canvas": {},
         "gate": {}, "anexos": {}}
    if mapa.get("painel"):
        d["painel"] = _ler_campos(mapa["painel"][0])
    if mapa.get("checkpoints"):
        d["checkpoints"] = {l["Etapa"][:2]: {"situacao": l.get("Situação", ""), "data": l.get("Data", "")}
                            for l in _ler_tabela(mapa["checkpoints"][0], [])}
    if mapa.get("gates"):
        d["gates"] = {l["Gate"][5:6]: {k: v for k, v in l.items() if k != "Gate"}
                      for l in _ler_tabela(mapa["gates"][0], [])}
    if mapa.get("painel_bc"):
        d["painel_bc"] = {k: v for k, v in _ler_campos(mapa["painel_bc"][0]).items() if v}
    if mapa.get("pessoas"):
        d["pessoas"] = {l["Papel"]: {k: v for k, v in l.items() if k != "Papel" and v}
                        for l in _ler_tabela(mapa["pessoas"][0], [])}
    for s in SECOES + ANEXOS:
        tabelas, blocos = mapa.get(s["id"], []), _blocos_de(s["id"])
        sec = {"campos": {}, "tabelas": {}}
        for b, t in zip(blocos, tabelas):
            if b[0] == "campos":
                sec["campos"].update(_ler_campos(t))
            else:
                sec["tabelas"][b[1]] = _ler_tabela(t, b[3])
        sec["vazia"] = not any(sec["campos"].values()) and not any(sec["tabelas"].values())
        (d["anexos"] if len(s["id"]) == 1 else d["secoes"])[s["id"]] = sec
    for chave in CANVAS:
        ts = mapa.get(f"canvas:{chave}", [])
        if len(ts) >= 2:
            ap = _ler_campos(ts[0])
            blocos = _ler_grade(ts[1], chave)
            d["canvas"][chave] = {"aplicavel": ap.get("Aplicável?", ""),
                                  "motivo": ap.get("Motivo, se não se aplica", ""), "blocos": blocos,
                                  "vazio": not any(blocos.values()) and not ap.get("Aplicável?")}
    if "04.2" in d["secoes"]:   # a 04.2 só tem os canvas: está vazia se todos estiverem
        d["secoes"]["04.2"]["vazia"] = all(c["vazio"] for c in d["canvas"].values())
    for n in ("1", "2"):
        ts = mapa.get(f"gate{n}", [])
        if ts:
            d["gate"][n] = {"checklist": _ler_tabela(ts[0], GATES[n][1]),
                            "decisao": _ler_campos(ts[1]) if len(ts) > 1 else {}}
    d["assinado"] = bool(d["painel"].get("Versão assinada"))
    return d


# ---------------------------------------------------------------- gravação

def _limpar(cel, manter=0):
    """Apaga o conteúdo da célula, mantendo os `manter` primeiros parágrafos."""
    for p in cel.paragraphs[max(manter, 1):]:
        p._p.getparent().remove(p._p)
    if manter == 0:
        p = cel.paragraphs[0]
        for r in list(p.runs):
            r._r.getparent().remove(r._r)


def _escrever(cel, texto, manter=0):
    _limpar(cel, manter)
    linhas = str(texto).split("\n") if texto is not None else [""]
    if manter == 0:
        cel.paragraphs[0].add_run(linhas[0])
        linhas = linhas[1:]
    for l in linhas:
        cel.add_paragraph(l)


def _escrever_opcao(cel, ops, valor):
    escolhidas = {_n(v) for v in (valor if isinstance(valor, list) else re.split(r";|,", str(valor)))
                  if str(v).strip()}
    desconhecidas = escolhidas - {_n(o) for o in ops}
    if desconhecidas:
        raise PedidoInvalido(f"opção desconhecida {sorted(desconhecidas)}; válidas: {', '.join(ops)}")
    _escrever(cel, "   ".join(f"{MARCADO if _n(o) in escolhidas else VAZIO_OP} {o}" for o in ops))


def _campos_por_rotulo(t):
    return {_n(_texto_celula(row.cells[0])): row for row in t.rows}


def _gravar_campos(t, lista, valores, onde):
    linhas = _campos_por_rotulo(t)
    por_rotulo = {_n(rotulo(c)): c for c in lista}
    for rot, val in valores.items():
        c = por_rotulo.get(_n(rot))
        row = linhas.get(_n(rot))
        if c is None or row is None:
            raise PedidoInvalido(f"{onde}: campo {rot!r} não existe; campos: {', '.join(rotulo(x) for x in lista)}")
        if opcoes(c):
            _escrever_opcao(row.cells[-1], opcoes(c), val)
        else:
            _escrever(row.cells[-1], val)


def _nova_linha(t, antes=None):
    modelo = t.rows[-1]._tr if antes is None else t.rows[1]._tr
    nova = copy.deepcopy(modelo)
    if antes is None:
        t._tbl.append(nova)
    else:
        antes._tr.addprevious(nova)
    from docx.table import _Row
    row = _Row(nova, t)
    for cel in row.cells:
        _escrever(cel, "")
    return row


def _gravar_linhas(t, colunas, fixas, linhas, onde):
    cab = [_n(_texto_celula(c)) for c in t.rows[0].cells]
    for l in linhas:
        extra = [k for k in l if _n(k) not in cab]
        if extra:
            raise PedidoInvalido(f"{onde}: coluna(s) {extra} não existe(m); colunas: {', '.join(colunas)}")
        chave = _n(l.get(colunas[0], ""))
        alvo = None
        for row in t.rows[1:]:
            if chave and _n(_texto_celula(row.cells[0])) == chave:
                alvo = row
                break
        if alvo is None:
            vazias = [row for row in t.rows[1:] if not any(_texto_celula(c) for c in row.cells)]
            total = next((row for row in t.rows[1:] if _n(_texto_celula(row.cells[0])) == "total"), None)
            alvo = vazias[0] if vazias else _nova_linha(t, antes=total) if total else _nova_linha(t)
        for k, v in l.items():
            _escrever(alvo.cells[cab.index(_n(k))], v)


def _gravar_grade(t, chave, blocos, onde):
    por_titulo = {}
    for row in t.rows:
        for cel in row.cells:
            if cel.paragraphs and cel.paragraphs[0].text.strip():
                por_titulo[_n(cel.paragraphs[0].text)] = cel
    for titulo, texto in blocos.items():
        cel = por_titulo.get(_n(titulo))
        if cel is None:
            validos = ", ".join(b for b, _ in CANVAS[chave][2])
            raise PedidoInvalido(f"{onde}: bloco {titulo!r} não existe; blocos: {validos}")
        _escrever(cel, texto, manter=2)


PROIBIDOS_PAINEL = {_n("Versão assinada")}


def gravar_prd(pedido, base, saida, hoje=None):
    """Grava o pedido em `base` (PRD em andamento ou template) e salva em `saida`. Devolve a lista do que foi
    gravado. Valida tudo antes: um erro no pedido levanta PedidoInvalido e nada é salvo."""
    doc = Document(base)
    mapa = _mapa(doc)
    lido = ler_prd(base)
    hoje = hoje or date.today().strftime("%d/%m/%Y")
    feito = []
    conteudo = any(pedido.get(k) for k in ("campos", "linhas", "canvas", "painel", "checkpoints", "pessoas",
                                           "pendencias", "painel_bc"))
    if lido["assinado"] and conteudo:
        raise PedidoInvalido("PRD ASSINADO: o conteúdo acordado não é reescrito. Registre a mudança em "
                             "\"mudancas\" (Anexo B) e grave só ela")

    painel = pedido.get("painel") or {}
    if any(_n(k) in PROIBIDOS_PAINEL for k in painel):
        raise PedidoInvalido("painel: \"Versão assinada\" é preenchida por quem assina, nunca pelo agente")
    if painel:
        _gravar_campos(mapa["painel"][0], PAINEL_CAMPOS, painel, "painel")
        feito.append(f"painel: {', '.join(painel)}")
    if pedido.get("painel_bc"):
        _gravar_campos(mapa["painel_bc"][0], PAINEL_BC, pedido["painel_bc"], "painel_bc")
        feito.append("painel: business case")
    for etapa, v in (pedido.get("checkpoints") or {}).items():
        num = str(etapa)[:2].zfill(2)
        nome = next((f"{n} · {t}" for n, t, _ in ETAPAS if n == num), None)
        if not nome:
            raise PedidoInvalido(f"checkpoints: etapa {etapa!r} não existe (01 a 05)")
        _gravar_linhas(mapa["checkpoints"][0], ["Etapa", "Situação", "Data"], [],
                       [{"Etapa": nome, "Situação": v.get("situacao", ""), "Data": v.get("data", hoje)}],
                       "checkpoints")
        feito.append(f"checkpoint {num}")
    for papel, v in (pedido.get("pessoas") or {}).items():
        _gravar_linhas(mapa["pessoas"][0], ["Papel", "Nome", "Área"], PESSOAS, [dict(v, Papel=papel)], "pessoas")
        feito.append(f"pessoas: {papel}")

    for sid, valores in (pedido.get("campos") or {}).items():
        try:
            blocos = _blocos_de(sid)
        except KeyError:
            raise PedidoInvalido(f"campos: seção {sid!r} não existe")
        indices = [i for i, b in enumerate(blocos) if b[0] == "campos"]
        if not indices:
            raise PedidoInvalido(f"campos: a seção {sid} não tem campos, só tabela (use \"linhas\")")
        restantes = dict(valores)
        for i in indices:
            lista = blocos[i][1]
            parte = {k: v for k, v in restantes.items() if _n(k) in {_n(rotulo(c)) for c in lista}}
            if parte:
                _gravar_campos(mapa[sid][i], lista, parte, sid)
                for k in parte:
                    restantes.pop(k)
        if restantes:
            todos = [rotulo(c) for i in indices for c in blocos[i][1]]
            raise PedidoInvalido(f"{sid}: campo(s) {list(restantes)} não existe(m); campos: {', '.join(todos)}")
        feito.append(f"{sid}: {len(valores)} campo(s)")

    for alvo, linhas in (pedido.get("linhas") or {}).items():
        sid, _, nome = alvo.partition("/")
        try:
            blocos = _blocos_de(sid)
        except KeyError:
            raise PedidoInvalido(f"linhas: seção {sid!r} não existe")
        idx = next((i for i, b in enumerate(blocos) if b[0] == "tabela" and b[1] == nome), None)
        if idx is None:
            nomes = [b[1] for b in blocos if b[0] == "tabela"]
            raise PedidoInvalido(f"linhas: tabela {alvo!r} não existe; tabelas de {sid}: {', '.join(nomes) or '—'}")
        b = blocos[idx]
        _gravar_linhas(mapa[sid][idx], b[2], b[3], linhas, alvo)
        feito.append(f"{alvo}: {len(linhas)} linha(s)")

    for chave, v in (pedido.get("canvas") or {}).items():
        if chave not in CANVAS:
            raise PedidoInvalido(f"canvas {chave!r} não existe; canvas: {', '.join(CANVAS)}")
        ts = mapa[f"canvas:{chave}"]
        cab = {}
        if "aplicavel" in v:
            cab["Aplicável?"] = v["aplicavel"]
        if v.get("motivo"):
            cab["Motivo, se não se aplica"] = v["motivo"]
        if cab:
            _gravar_campos(ts[0], [("Aplicável?", ["Sim", "Não"]), "Motivo, se não se aplica"], cab, chave)
        if v.get("blocos"):
            _gravar_grade(ts[1], chave, v["blocos"], f"canvas {chave}")
        feito.append(f"canvas {chave}: {len(v.get('blocos') or {})} bloco(s)")

    if pedido.get("pendencias"):
        b = _blocos_de("A")[0]
        _gravar_linhas(mapa["A"][0], b[2], b[3], pedido["pendencias"], "pendencias")
        feito.append(f"Anexo A: {len(pedido['pendencias'])} pendência(s)")
    if pedido.get("mudancas"):
        if any(str(v).strip() for m in pedido["mudancas"] for k, v in m.items() if _n(k) == _n("Decisão")):
            raise PedidoInvalido("mudancas: a \"Decisão\" de um pedido de mudança é preenchida por quem decide, "
                                 "nunca pelo agente")
        b = _blocos_de("B")[1]
        _gravar_linhas(mapa["B"][1], b[2], b[3], pedido["mudancas"], "mudancas")
        feito.append(f"Anexo B: {len(pedido['mudancas'])} pedido(s) de mudança")

    versao = pedido.get("versao") or {}
    if versao.get("numero"):
        b = _blocos_de("B")[0]
        _gravar_linhas(mapa["B"][0], b[2], b[3], [{"Versão": versao["numero"], "Data": hoje,
                                                    "O que mudou": versao.get("o_que_mudou", ""),
                                                    "Autor": versao.get("autor", "")}], "versão")
        if not lido["assinado"]:
            _gravar_campos(mapa["painel"][0], PAINEL_CAMPOS, {"Versão vigente": versao["numero"]}, "painel")
        feito.append(f"versão {versao['numero']}")

    produto = painel.get("Produto") or lido["painel"].get("Produto")
    if produto:
        doc.core_properties.title = f"PRD · {produto}"
    doc.save(saida)
    return feito

# ==== produto/assistente-de-prd/codigo/heranca.py
# ---------------------------------------------------------------- PRD: herança do painel da solução
# O painel do Arquiteto de Solução (HTML, formato solucao-2) já responde quase tudo o que o Gate 1 pede (etapas 01 a
# 03). Esta parte leva cada resposta ao campo do PRD, sem inventar: o que o painel não tem vira lacuna, o que é
# proposta entra com [validar: sponsor], e o que diverge do PRD não é trocado sem o usuário pedir.
# Montado depois de prd_docx.py e antes de cli_prd.py (usa ler_prd, MARCADO, _n e prd_gravar).
import json
import os
import re

HER_VALIDAR = " [validar: sponsor]"
HER_MOSCOW = {"must": "Must", "should": "Should", "could": "Could"}
HER_NFR = (("Frequência de atualização", ("frequenc", "atualiza", "latenc")),
           ("Disponibilidade", ("disponib", "horario")),
           ("Perfis de acesso", ("acesso", "perfi", "alcada")),
           ("Desempenho", ("desempenh", "tempo de resposta", "performance")),
           ("Explicabilidade", ("explicab", "transparenc")))
HER_PENDENCIA = "Validar com o sponsor o que veio do painel como proposta, marcado no texto das seções"


def her_limpo(v):
    """Texto do painel sem negrito de markdown nem caracteres que o Word não aceita."""
    if isinstance(v, (list, tuple)):
        v = ", ".join(str(x) for x in v)
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str("" if v is None else v)).replace("**", "").strip()


def her_frase(*partes, sep=". "):
    partes = [x for x in map(her_limpo, partes) if x]
    return sep.join([p.rstrip(".") if sep == ". " else p for p in partes[:-1]] + partes[-1:])


def her_curto(texto, n=110):
    texto = re.sub(r"\s+", " ", str(texto))
    return texto if len(texto) <= n else texto[:n - 1] + "…"


def her_sem_marca(texto):
    return re.sub(r"\s*\[validar:[^\]]*\]", "", texto or "").strip()


def her_achar(base, nome=None):
    """(arquivo, dados) do painel pedido ou do mais recente da pasta. O HTML é só lido, nunca executado."""
    achados = []
    for f in os.listdir(base):
        if not f.lower().endswith((".html", ".htm")) or (nome and _n(f) != _n(os.path.basename(nome))):
            continue
        caminho = os.path.join(base, f)
        try:
            with open(caminho, encoding="utf-8-sig") as arq:
                m = re.search(r'<script[^>]*id="solucao-data"[^>]*>([\s\S]*?)</script>', arq.read())
            dados = json.loads(m.group(1)) if m else None
        except (OSError, ValueError):
            dados = None
        if isinstance(dados, dict) and dados.get("formato") == "solucao-2" and isinstance(dados.get("meta"), dict):
            achados.append((os.path.getmtime(caminho), f, dados))
    if not achados:
        raise FileNotFoundError((f'"{nome}" não é um painel da solução ou não está' if nome else
                                 "nenhum painel da solução está") + " nesta conversa: peça o HTML do painel")
    return max(achados, key=lambda a: a[0])[1:]


class HerancaPainel:
    """O que sai do painel, item a item, já no formato do pedido de gravação, e as lacunas por quem responde."""

    def __init__(self, arquivo, dados):
        self.arquivo, self.dados, self.meta = arquivo, dados, dados["meta"]
        self.itens, self.lacunas, self.pendencias, self.fica = [], [], [], []
        self.registros = [r for r in dados.get("registros") or [] if isinstance(r, dict) and r.get("id")]
        self.vizinhos = {r["id"]: set() for r in self.registros}
        for r in self.registros:
            for v in r.get("vinculos") or []:
                if v in self.vizinhos:
                    self.vizinhos[r["id"]].add(v)
                    self.vizinhos[v].add(r["id"])
        porte = re.search(r"\b(p|m|g|pequeno|medio|grande)\b", _n(her_limpo(self.meta.get("porte"))))
        self.porte = porte.group(1)[0].upper() if porte else ""
        self.revisao = f"r{int(re.sub(r'[^0-9]', '', str(self.meta.get('revisao') or 0)) or 0):02d}"
        self.montar()

    # ---- consulta aos registros
    def de(self, classe):
        return [r for r in self.registros if (r["id"].split("-")[0] if "-" in r["id"] else "R") == classe]

    def lig(self, item, classe):
        return [r for r in self.de(classe) if r["id"] in self.vizinhos[item["id"]]]

    def estado(self, registros):
        """confirmado, validar (proposta que o sponsor decide) ou conferir (o PM confere na conversa)."""
        if any(r.get("estado") == "hipotese" or (r["id"].startswith("BEN") and r.get("estado") != "confirmado")
               for r in registros):
            return "validar"
        return "confirmado" if registros and all(r.get("estado") == "confirmado" for r in registros) else "conferir"

    @staticmethod
    def nome(r):
        return her_limpo(r.get("titulo") or r.get("papel") or r.get("texto") or r["id"])

    # ---- o que entra
    def campo(self, sid, rotulo, texto, de=(), falta=None, quem="PM", opcao=False):
        texto = her_limpo(texto)
        if texto:
            self.itens.append({"tipo": "campos", "secao": sid, "rotulo": rotulo, "texto": texto, "opcao": opcao,
                               "estado": self.estado(de), "origem": [r["id"] for r in de]})
        elif falta:
            self.falta(sid, falta, quem, ("campos", rotulo))

    def linha(self, alvo, valores, de=(), faltas=None, quem="PM"):
        """Uma linha de tabela. A 1ª coluna é a chave."""
        valores = {c: her_limpo(v) for c, v in valores.items()}
        chave_col, chave = next(iter(valores.items()))
        cheios = {c: v for c, v in valores.items() if v}
        if len(cheios) > 1 or (cheios and alvo.endswith("/fora")):
            self.itens.append({"tipo": "linhas", "secao": alvo.split("/")[0], "alvo": alvo, "chave": chave,
                               "valores": cheios, "estado": self.estado(de), "origem": [r["id"] for r in de]})
        for coluna, texto in (faltas or {}).items():
            if not valores.get(coluna):
                self.falta(alvo.split("/")[0], f"{chave}: {texto}", quem, ("linhas", alvo, chave, coluna))

    def falta(self, sid, texto, quem="PM", alvo=None):
        self.lacunas.append({"secao": sid, "texto": texto, "quem": quem, "alvo": alvo})

    def montar(self):
        m, sp = self.meta, "Sponsor"
        nome = self.nome
        projeto = her_limpo(m.get("projeto"))
        asis = self.dados.get("asis") or {}
        mapa = f"Mapa AS IS {her_limpo(asis.get('projeto'))} v{asis.get('versao') or 1}" if asis else ""

        # painel e pessoas
        if projeto:
            self.itens.append({"tipo": "painel", "secao": "painel", "rotulo": "Produto", "texto": projeto,
                               "estado": "conferir", "origem": ["meta"]})
        self.falta("painel", "tipo: produto novo ou evolução", alvo=("painel", "Tipo"))
        if self.porte:
            self.itens.append({"tipo": "painel", "secao": "painel", "rotulo": "Porte", "texto": self.porte,
                               "estado": "conferir", "origem": ["meta"]})
        else:
            self.falta("painel", "porte (P, M ou G), com o motivo", "Revisor do gate", ("painel", "Porte"))
        for papel, chave in (("Sponsor", "sponsor"), ("PM", "pm")):
            if her_limpo(m.get(chave)):
                self.itens.append({"tipo": "pessoas", "secao": "pessoas", "rotulo": papel,
                                   "texto": her_limpo(m.get(chave)), "estado": "conferir", "origem": ["meta"]})
            else:
                self.falta("pessoas", f"{papel}: nome", alvo=("pessoas", papel))
        self.falta("pessoas", "Revisor do gate: nome", alvo=("pessoas", "Revisor do gate"))

        # 01 Dor
        pessoas = [p for p in self.de("PER") if her_limpo(p.get("papel") or p.get("titulo"))]
        papel_de = lambda p: her_limpo(p.get("papel") or p.get("titulo"))
        self.falta("01.1", "problema ou oportunidade, sem citar a solução", sp, ("campos", "Problema ou oportunidade"))
        self.falta("01.1", "por que agora: o gatilho, com data ou evento", sp, ("campos", "Por que agora"))
        self.falta("01.1", "prioridade estratégica", sp, ("campos", "Prioridade estratégica"))
        self.campo("01.1", "Quem sente a dor", "; ".join(
            papel_de(p) + (f" ({her_limpo(p['quantos'])})" if p.get("quantos") else "") for p in pessoas if p.get("hoje")),
            [p for p in pessoas if p.get("hoje")], falta="quem sente a dor e quantos são")
        ordem = lambda d: ({"agora": 0, "depois": 1}.get(d.get("onda"), 2),
                           int(d["ordem"]) if str(d.get("ordem") or "").isdigit() else 99)
        dores = sorted(self.de("DOR"), key=ordem)
        for p in pessoas:
            if p.get("hoje"):
                dor = next((d for d in dores if _n(her_limpo(d.get("papel"))) == _n(papel_de(p))), None)
                self.linha("01.2/personas", {"Persona": papel_de(p), "Volume": p.get("quantos"),
                                             "Como faz hoje": p.get("hoje"), "Principal dor": nome(dor) if dor else "",
                                             "Evidência": her_frase(p.get("fonte"), mapa if p.get("fonte") else "",
                                                                    sep=" · ")},
                           [p], faltas={"Volume": "volume", "Principal dor": "principal dor"})
        if not pessoas:
            self.falta("01.2", "personas, volume e como fazem hoje")
        numeros, vistos = {"Financeira": [], "Operacional": []}, set()
        for o in self.de("OBJ"):
            valor, indicador = her_limpo(o.get("hoje")), her_limpo(o.get("indicador") or nome(o))
            if re.search(r"\d", valor) and _n(valor) not in vistos:
                vistos.add(_n(valor))
                numeros["Financeira" if "R$" in valor + indicador else "Operacional"].append(
                    (f"{indicador}: {valor}", her_limpo(o.get("fonte")), o))
        for dimensao, linhas in numeros.items():
            if linhas:
                self.linha("01.3/dimensoes", {"Dimensão": dimensao, "Indicador atual": "\n".join(x[0] for x in linhas),
                                              "Fonte": "\n".join(dict.fromkeys(x[1] for x in linhas if x[1]))},
                           [x[2] for x in linhas], faltas={"Fonte": "fonte do número"}, quem=sp)
        if not numeros["Financeira"] and not numeros["Operacional"]:
            self.falta("01.3", "pelo menos um número de hoje, com unidade e fonte", sp)
        alternativas = self.de("ALT")
        if self.porte != "P":
            self.falta("01.4", "hipótese: se [capacidade], [usuário] conseguirá [resultado], reduzindo [dor]",
                       alvo=("campos", "Hipótese"))
        rotulos = {"escolhida": "escolhida", "descartada": "descartada", "avaliar": "em avaliação"}
        self.campo("01.4", "Alternativas consideradas", "\n".join(
            f"{nome(a)}: {her_frase(rotulos.get(a.get('decisao'), 'em avaliação'), a.get('motivo'))}"
            for a in alternativas), alternativas,
            falta="alternativas, com o motivo do descarte" if self.porte == "G" else None)

        # 02 Requisitos e releases
        entregas = sorted(self.de("R"), key=lambda r: int(re.sub(r"\D", "", r["id"]) or 0))
        principais = [r for r in entregas if r.get("tipo") != "poc"]
        release = {}
        for rf in self.de("RF"):
            if rf.get("moscow") == "wont":
                continue
            postos = [principais.index(r) for r in self.lig(rf, "R") if r in principais]
            release[rf["id"]] = f"R{min(postos) + 1}" if postos else ""
            criterios = []
            for ca in self.lig(rf, "CA"):
                if all(her_limpo(ca.get(c)) for c in ("dado", "quando", "entao")):
                    criterios.append(f"dado {her_limpo(ca['dado'])}, quando {her_limpo(ca['quando'])}, "
                                     f"então {her_limpo(ca['entao'])}")
                elif her_limpo(ca.get("texto")):
                    criterios.append(her_limpo(ca["texto"]))
            aceite = ("Pronto quando: " + ("\n" + "\n".join(f"{i}) {c}" for i, c in enumerate(criterios, 1))
                                           if len(criterios) > 1 else criterios[0])) if criterios else ""
            faltas = {"Prioridade": "prioridade (Must, Should ou Could)", "Release": "release"}
            if release[rf["id"]] == "R1" or (not release[rf["id"]] and rf.get("moscow") == "must"):
                faltas["Critério de aceite"] = "critério de aceite verificável"
            texto = her_frase(rf.get("titulo"), rf.get("texto"), rf.get("excecao") and f"Exceção: {her_limpo(rf['excecao'])}")
            self.linha("02.1/rfs", {"ID": rf["id"], "A solução deverá": texto,
                                    "Prioridade": HER_MOSCOW.get(rf.get("moscow"), ""), "Release": release[rf["id"]],
                                    "Critério de aceite": aceite}, [rf], faltas=faltas)
            if rf.get("moscow") == "must" and release[rf["id"]] not in ("", "R1"):
                self.falta("02.1", f"{rf['id']}: Must fora da R1; mudar a prioridade ou a release")
            elif rf.get("moscow") == "could" and release[rf["id"]] == "R1":
                self.falta("02.1", f"{rf['id']}: Could na R1 precisa de um motivo")
        if not release:
            self.falta("02.1", "requisitos com prioridade e critério de aceite")
        for i, r in enumerate(principais, 1):
            nomes = [k for k, v in release.items() if v == f"R{i}"]
            self.linha("02.2/releases", {"Release": f"R{i}", "Objetivo": her_frase(r.get("titulo"), r.get("objetivo")),
                                         "RFs incluídos": ", ".join(nomes), "Critério de saída": r.get("sucesso"),
                                         "Data-alvo": ""}, [r],
                       faltas={"RFs incluídos": "requisitos incluídos", "Critério de saída": "critério de saída",
                               "Data-alvo": "data-alvo"}, quem=sp)
        if not principais:
            self.falta("02.2", "releases: o que entra na R1 e o que fica para depois", sp)
        for rn in self.de("RN"):
            if her_limpo(rn.get("formula")):
                self.linha("02.3/indicadores", {"Indicador": nome(rn), "Fórmula e janela": rn.get("formula"),
                                                "Referência para conferir": "", "Dono": rn.get("dono")}, [rn],
                           faltas={"Referência para conferir": "relatório para conferir", "Dono": "dono"}, quem=sp)
        sem_formula = [r["id"] for r in self.de("RN") if not her_limpo(r.get("formula"))]
        if sem_formula:
            self.fica.append(f"regras de negócio sem fórmula ({', '.join(sem_formula)}): citar nos RFs, se valerem")
        grupos = {}
        for r in self.de("RNF"):
            texto = _n(f"{her_limpo(r.get('categoria'))} {her_limpo(r.get('titulo'))}")
            chave = next((c for c, marcas in HER_NFR if any(x in texto for x in marcas)), None)
            if chave:
                grupos.setdefault(chave, []).append(r)
            else:
                self.fica.append(f"{r['id']} {nome(r)}: sem categoria da 02.4")
        for chave, rs in grupos.items():
            self.linha("02.4/nfr", {"Requisito": chave, "Esperado": "\n".join(her_frase(r.get("titulo"), r.get("texto"))
                                                                              for r in rs),
                                    "Como verificar": "\n".join(her_limpo(r.get("verificar")) for r in rs if r.get("verificar"))},
                       rs, faltas={"Como verificar": "como verificar"})
        for chave in ("Frequência de atualização", "Perfis de acesso"):
            if chave not in grupos:
                self.falta("02.4", chave.lower(), alvo=("linhas", "02.4/nfr", chave, "Esperado"))
        com_dado = set()
        for d in self.de("D"):
            usos = [rf for rf in self.lig(d, "RF") if rf["id"] in release]
            if d.get("destino") == "aposentar" or not usos:
                continue
            com_dado.update(rf["id"] for rf in usos)
            rels = sorted({release[rf["id"]] for rf in usos if release[rf["id"]]})
            self.linha("02.5/dados", {"ID": d["id"], "Informação": her_frase(nome(d), d.get("precisa") or d.get("texto"), sep=": "),
                                      "Para qual RF": ", ".join(rf["id"] for rf in usos), "Principais campos": d.get("campos"),
                                      "Frequência": d.get("atualizacao"), "Histórico": "", "Release": rels[0] if rels else ""},
                       [d], faltas={"Principais campos": "principais campos", "Frequência": "frequência",
                                    "Histórico": "desde quando precisa do histórico"})
            self.linha("C/origem", {"ID": d["id"], "Onde existe hoje": d.get("onde") or d.get("tipo"),
                                    "Dono do dado": d.get("dono")}, [d])
        sem = [k for k, v in release.items() if v == "R1" and k not in com_dado]
        if not com_dado:
            self.falta("02.5", "dados necessários para os requisitos da R1")
        elif sem:
            self.falta("02.5", f"{', '.join(sem)}: depende de algum dado?")
        fora = [(r, r.get("racional")) for r in self.de("RF") if r.get("moscow") == "wont"]
        fora += [(d, d.get("racional")) for d in self.de("DOR") if d.get("onda") == "fora"]
        for r, motivo in fora:
            self.linha("02.6/fora", {"Item": nome(r), "Motivo": motivo, "Reavaliar quando": ""}, [r],
                       faltas={"Motivo": "motivo de ficar fora"}, quem=sp)
        self.falta("02.6", "quando reavaliar cada item fora do escopo" if fora else "o que fica fora do escopo, com o motivo", sp)

        # 03 Solução e benefícios
        self.campo("03.1", "O que a solução faz", m.get("resumo"), falta="o que a solução faz")
        self.falta("03.1", "tipo de produto", alvo=("campos", "Tipo de produto"))
        self.falta("03.1", "decisão ou processo apoiado", alvo=("campos", "Decisão ou processo apoiado"))
        self.falta("03.1", "onde, quando e com que frequência será usada", alvo=("campos", "Onde e como é consumida"))
        passos = sorted((t for t in self.de("TB") if t.get("mudanca") != "removida"),
                        key=lambda t: int(t["ordem"]) if str(t.get("ordem")).isdigit() else 99)
        self.campo("03.2", "Jornada TO-BE", "\n".join(
            f"{i}. {her_frase(t.get('papel'), nome(t), sep=': ')}{'. ' + her_limpo(t['depois']) if t.get('depois') else ''}"
            for i, t in enumerate(passos, 1)), passos, falta="jornada futura" if self.porte == "G" else None)
        if (self.dados.get("prototipo") or {}).get("arquivo"):
            self.campo("03.2", "Protótipo", "Protótipo navegável, na aba Protótipo do painel da solução")
        testados = [p for p in self.de("PT") if p.get("teste") in ("passou", "falhou")]
        if testados:
            self.campo("03.2", "Teste com usuários", "Sim", testados, opcao=True)
            self.campo("03.2", "Aprendizados", "\n".join(her_frase(f"{nome(p)} ({p['teste']})", p.get("resultado"), sep=": ")
                                                         for p in testados), testados)
        elif self.porte == "G":
            self.falta("03.2", "teste do protótipo com usuários", alvo=("campos", "Teste com usuários"))
        total, nao_fin, em_reais = [0] * 5, [], []
        dinheiro = lambda n: "R$ " + (f"{n:,.2f}" if n % 1 else f"{n:,.0f}").replace(",", "_").replace(".", ",").replace("_", ".")
        for b in self.de("BEN"):
            objetivos = self.lig(b, "OBJ")
            herda = lambda c: next((her_limpo(o.get(c)) for o in [b] + objetivos if her_limpo(o.get(c))), "")
            unidade, anos = her_limpo(b.get("unidade")), b.get("anos")
            numericos = isinstance(anos, list) and len(anos) == 5 and all(type(n) in (int, float) for n in anos)
            reais = bool(re.match(r"(R\$|reais)", unidade, re.I))
            rels = sorted({f"R{principais.index(r) + 1}" for r in self.lig(b, "R") if r in principais})
            self.linha("03.3/kpis", {"KPI": nome(b),
                                     "Tipo": "Produtividade" if re.match(r"(h|hora|horas)\b", unidade, re.I) else "",
                                     "Baseline": herda("hoje"), "Meta e prazo": herda("meta"),
                                     "Método e responsável": her_frase(b.get("formula"), b.get("dono") and f"Responsável: {her_limpo(b['dono'])}"),
                                     "Release": ", ".join(rels)}, [b],
                       faltas={"Tipo": "receita, custo, produtividade ou risco?", "Baseline": "valor de hoje",
                               "Meta e prazo": "meta e prazo", "Método e responsável": "quem mede"}, quem=sp)
            if reais and numericos and b.get("estado") == "confirmado":
                em_reais.append(b)
                total = [t + n for t, n in zip(total, anos)]
                self.linha("03.3/valores", {"KPI": nome(b), **{f"Ano {i}": dinheiro(n) for i, n in enumerate(anos, 1)},
                                            "Total": dinheiro(sum(anos))}, [b])
            elif not reais:
                nao_fin.append((b, nome(b) + (f": {'; '.join(f'ano {i}: {n:g}' for i, n in enumerate(anos, 1))} ({unidade})"
                                              if numericos else "")))
        if em_reais:
            self.linha("03.3/valores", {"KPI": "TOTAL", **{f"Ano {i}": dinheiro(n) for i, n in enumerate(total, 1)},
                                        "Total": dinheiro(sum(total))}, em_reais)
        else:
            self.falta("03.3", "benefício em R$ por ano, confirmado pelo sponsor ou com fonte", sp)
        com_premissa = [b for b in self.de("BEN") if her_limpo(b.get("premissas"))]
        self.campo("03.3", "Premissas do benefício", "\n".join(f"{nome(b)}: {her_limpo(b['premissas'])}" for b in com_premissa),
                   com_premissa, falta="premissas de adoção e abrangência", quem=sp)
        self.campo("03.3", "Benefícios não financeiros", "\n".join(t for _, t in nao_fin), [b for b, _ in nao_fin])
        self.falta("03.3", "validação do sponsor, com nome e data", sp, ("campos", "Validação do sponsor"))
        self.falta("03.4", "forma de lançamento, convivência com a solução atual e dono da mudança", sp,
                   ("campos", "Forma de lançamento"))
        self.falta("03.5", "triagem de governança: dados pessoais, dono de cada dado, indicador novo e uso de IA",
                   alvo=("linhas", "03.5/triagem", "Envolve dados pessoais?", "Resposta"))

        # Anexo A
        for q in self.dados.get("pendencias") or []:
            if q.get("texto") and not q.get("resposta"):
                dono = "" if q.get("dono") == "A definir" else her_limpo(q.get("dono"))
                self.pendencias.append({"Tipo": "Pendência", "Descrição": her_limpo(q["texto"]),
                                        "Origem": f"Painel, {q.get('id', '')}".rstrip(", "), "Gate": "1",
                                        "Bloqueante": "Sim" if q.get("bloqueia") else "Não", "Dono": dono,
                                        "Prazo": her_limpo(q.get("prazo"))})
                if q.get("bloqueia") and not (dono and q.get("prazo")):
                    self.falta("A", f"{q.get('id', 'pendência')}: " + ("prazo" if dono else "dono e prazo"))
        for r in entregas + [a for a in alternativas if a.get("decisao") == "escolhida"]:
            for chave, tipo in (("riscos", "Risco"), ("risco", "Risco"), ("dependencias", "Dependência")):
                valor = r.get(chave)
                for texto in valor if isinstance(valor, list) else [valor] if valor else []:
                    self.pendencias.append({"Tipo": tipo, "Descrição": her_limpo(texto), "Origem": f"Painel, {r['id']}",
                                            "Gate": "1", "Bloqueante": "Não", "Dono": "", "Prazo": ""})
        self.fica += [f"{r['id']} (POC) {nome(r)}: critério de sucesso {her_limpo(r.get('sucesso')) or 'a definir'}"
                      for r in entregas if r.get("tipo") == "poc"]
        if release and dores:
            self.fica.append("a ligação entre cada requisito e a dor que ele resolve")


def her_situacao(atual, novo, trocar):
    """novo, igual, trocar ou diverge. Uma proposta que o painel já confirmou perde a marca [validar]."""
    if not atual:
        return "novo"
    if _n(her_sem_marca(atual)) == _n(her_sem_marca(novo)):
        return "trocar" if "[validar:" in atual and "[validar:" not in novo else "igual"
    return "trocar" if trocar else "diverge"


def her_casar(heranca, prd, pedido):
    """Compara a herança com o PRD. Devolve (pedido de gravação, relatório por item, lacunas que sobram, marcou)."""
    validas = set(prd["secoes"]) | {"painel", "pessoas", "A", "C"}
    fora, limpas, trocar = (set(pedido.get(c) or []) for c in ("fora", "confirmados", "atualizar"))
    desconhecidas = (fora | limpas | trocar) - validas
    if desconhecidas:
        raise ValueError(f"seção que não existe: {', '.join(sorted(desconhecidas))}")
    tabela = lambda sid, nome: ((prd["anexos"] if len(sid) == 1 else prd["secoes"]).get(sid, {}).get("tabelas", {})
                                .get(nome) or [])

    def linha_atual(alvo, chave):
        sid, _, nome = alvo.partition("/")
        for l in tabela(sid, nome):
            primeira = next(iter(l.values()), "")
            if _n(primeira) == _n(chave):
                return l
        return {}

    def valor_atual(item):
        if item["tipo"] == "painel":
            return prd["painel"].get(item["rotulo"], "")
        if item["tipo"] == "pessoas":
            return (prd["pessoas"].get(item["rotulo"]) or {}).get("Nome", "")
        return prd["secoes"].get(item["secao"], {}).get("campos", {}).get(item["rotulo"], "")

    grava = {"painel": {}, "pessoas": {}, "campos": {}, "linhas": {}}
    relato, marcou = [], False
    for item in heranca.itens:
        sid = item["secao"]
        if sid in fora:
            continue
        marca = HER_VALIDAR if item["estado"] == "validar" and sid not in limpas and not item.get("opcao") else ""
        if item["tipo"] != "linhas":
            atual, texto = valor_atual(item), item["texto"] + marca
            situacao = her_situacao(atual, texto, sid in trocar)
            if situacao in ("novo", "trocar"):
                if item["tipo"] == "painel":
                    grava["painel"][item["rotulo"]] = texto
                elif item["tipo"] == "pessoas":
                    grava["pessoas"][item["rotulo"]] = {"Nome": texto}
                else:
                    grava["campos"].setdefault(sid, {})[item["rotulo"]] = texto
                marcou = marcou or bool(marca)
            relato.append((item, item["rotulo"], item["texto"], {situacao}, atual if situacao == "diverge" else ""))
            continue
        existente, valores, situacoes, divergentes = linha_atual(item["alvo"], item["chave"]), {}, set(), []
        colunas = list(item["valores"].items())
        for i, (coluna, valor) in enumerate(colunas):
            if i == 0:
                continue
            valor += marca if i == 1 else ""
            atual = existente.get(coluna, "")
            situacao = her_situacao(atual, valor, sid in trocar)
            situacoes.add(situacao)
            if situacao in ("novo", "trocar"):
                valores[coluna] = valor
            elif situacao == "diverge":
                divergentes.append(f"{coluna}: {atual}")
        if not situacoes:   # só a chave, como um item fora do escopo sem motivo
            situacoes = {"igual" if existente else "novo"}
            if not existente:
                valores = {}
        if valores or (not existente and situacoes == {"novo"}):
            grava["linhas"].setdefault(item["alvo"], []).append({colunas[0][0]: colunas[0][1], **valores})
            marcou = marcou or bool(marca)
        relato.append((item, item["chave"], " | ".join(v for _, v in colunas[1:]), situacoes, "; ".join(divergentes)))

    ja = [_n(l.get("Descrição", "")) for l in tabela("A", "pendencias")]
    usados = [l.get("ID", "") for l in tabela("A", "pendencias")]
    pendencias = []
    extra = [{"Tipo": "Pendência", "Descrição": HER_PENDENCIA, "Origem": "Painel", "Gate": "1", "Bloqueante": "Sim",
              "Dono": her_limpo(heranca.meta.get("sponsor")) or "Sponsor", "Prazo": ""}] if marcou else []
    for p in [] if "A" in fora else heranca.pendencias + extra:
        if _n(p["Descrição"]) in ja:
            continue
        ja.append(_n(p["Descrição"]))
        prefixo = "R" if p["Tipo"] == "Risco" else "P"
        n = 1 + max([int(x[2:]) for x in usados if re.fullmatch(rf"{prefixo}-\d+", x or "")] or [0])
        usados.append(f"{prefixo}-{n:02d}")
        pendencias.append({"ID": f"{prefixo}-{n:02d}", **p})
    if pendencias:
        grava["pendencias"] = pendencias

    def respondida(lacuna):
        alvo = lacuna["alvo"]
        if not alvo:
            return False
        if alvo[0] == "painel":
            return bool(prd["painel"].get(alvo[1]))
        if alvo[0] == "pessoas":
            return bool((prd["pessoas"].get(alvo[1]) or {}).get("Nome"))
        if alvo[0] == "campos":
            return bool(prd["secoes"].get(lacuna["secao"], {}).get("campos", {}).get(alvo[1]))
        return bool(linha_atual(alvo[1], alvo[2]).get(alvo[3]))
    lacunas = [l for l in heranca.lacunas if l["secao"] not in fora and not respondida(l)]
    return {k: v for k, v in grava.items() if v}, relato, lacunas, marcou


def prd_herdar(base, pedido):
    """Prévia (padrão) ou gravação ("gravar": true) do que o painel responde."""
    try:
        arquivo, dados = her_achar(base, pedido.get("arquivo"))
        origem = _prd_arquivo(base, pedido["base"]) if pedido.get("base") else _prd_template()
        prd = ler_prd(origem)
        heranca = HerancaPainel(arquivo, dados)
        grava, relato, lacunas, _ = her_casar(heranca, prd, pedido)
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"NADA FOI GRAVADO: {e.args[0] if e.args else e}")
        return 1
    decidido = bool((prd["gates"].get("1") or {}).get("Decisão"))
    projeto = her_limpo(heranca.meta.get("projeto"))
    produto = prd["painel"].get("Produto", "")
    print(f"HERANÇA: painel {projeto} {heranca.revisao} ({arquivo}) → "
          + (os.path.basename(origem) if pedido.get("base") else "PRD novo, a partir do template"))
    if produto and _n(produto) != _n(projeto):
        print(f'ATENÇÃO: o PRD é de "{produto}". Confirme com o usuário que o painel é do mesmo produto antes de gravar.')
    if decidido:
        print("ATENÇÃO: o Gate 1 já foi decidido. O PRD é a referência; isto é só comparação e não será gravado.")
        if pedido.get("gravar"):
            print("NADA FOI GRAVADO: o Gate 1 já foi decidido, e o PRD passou a ser a referência. Leve a diferença ao "
                  "revisor; depois da assinatura, use um pedido de mudança")
            return 1
    if not pedido.get("gravar") or decidido:
        print("✓ confirmado no painel · ? a conferir com o PM · ! proposta, entra com [validar: sponsor] · "
              "= já igual no PRD · ≠ diverge, o PRD fica como está até o usuário escolher")
        secao, ordem = None, list(dict.fromkeys(x[0]["secao"] for x in relato))
        for item, rotulo, texto, situacoes, atual in sorted(relato, key=lambda x: ordem.index(x[0]["secao"])):
            if item["secao"] != secao:
                secao = item["secao"]
                print(f"[{secao}]")
            sinal = "≠" if "diverge" in situacoes else "=" if situacoes == {"igual"} else \
                {"confirmado": "✓", "validar": "!", "conferir": "?"}[item["estado"]]
            origens = f" ({', '.join(item['origem'][:4])})" if item["origem"] and item["origem"][0] not in (rotulo, "meta") else ""
            print(f"  {sinal} {her_curto(rotulo, 45)}{origens}: {her_curto(texto)}"
                  + (f"  || NO PRD: {her_curto(atual)}" if atual else ""))
        if grava.get("pendencias"):
            print("[A]")
            for p in grava["pendencias"]:
                print(f"  + {p['ID']} {p['Tipo']}{' bloqueante' if p['Bloqueante'] == 'Sim' else ''}: "
                      f"{her_curto(p['Descrição'])} · {p['Dono'] or 'sem dono'} · {p['Prazo'] or 'sem prazo'}")
    print("O PAINEL NÃO RESPONDE (pergunte só isto para o Gate 1):" if lacunas else "O painel responde tudo o que o Gate 1 pede.")
    for quem in dict.fromkeys(l["quem"] for l in lacunas):
        print(f"  {quem}: " + "; ".join(f"{l['secao']} {l['texto']}" for l in lacunas if l["quem"] == quem))
    if heranca.fica:
        print("FICA NO PAINEL, SEM CAMPO NO PRD: " + "; ".join(heranca.fica))
    if not pedido.get("gravar") or decidido:
        n = sum(len(grava.get(k, {})) for k in ("painel", "pessoas", "pendencias")) + \
            sum(len(v) for v in grava.get("campos", {}).values()) + sum(len(v) for v in grava.get("linhas", {}).values())
        print(f"Nada foi gravado: {n} itens prontos. Depois da confirmação do usuário, rode de novo com \"gravar\": true.")
        return 0
    for chave in ("painel", "pessoas"):
        grava[chave] = {**grava.get(chave, {}), **(pedido.get(chave) or {})}
    for sid, valores in (pedido.get("campos") or {}).items():
        grava.setdefault("campos", {}).setdefault(sid, {}).update(valores)
    for alvo, linhas in (pedido.get("linhas") or {}).items():
        grava.setdefault("linhas", {}).setdefault(alvo, []).extend(linhas)
    grava["pendencias"] = grava.get("pendencias", []) + (pedido.get("pendencias") or [])
    grava = {k: v for k, v in grava.items() if v}
    if not grava:
        print("Nada a gravar: o PRD já tem o que o painel traz.")
        return 0
    vigente = prd["painel"].get("Versão vigente", "") if pedido.get("base") else ""
    m = re.fullmatch(r"(\d+)\.(\d+)", vigente.strip())
    numero = (pedido.get("versao") or {}).get("numero") or (f"{m.group(1)}.{int(m.group(2)) + 1}" if m else "0.1")
    tocadas = list(dict.fromkeys(list(grava.get("campos", {})) + [a.split("/")[0] for a in grava.get("linhas", {})]
                                 + (["A"] if grava.get("pendencias") else [])))
    if not pedido.get("base") and "Produto" not in grava.get("painel", {}) and projeto:
        grava.setdefault("painel", {})["Produto"] = projeto
    grava.update({"acao": "gravar", "base": pedido.get("base"),
                  "versao": {"numero": numero, "autor": (pedido.get("versao") or {}).get("autor") or pedido.get("autor") or "",
                             "o_que_mudou": (pedido.get("versao") or {}).get("o_que_mudou")
                             or f"Herdado do painel da solução {heranca.revisao}: {', '.join(tocadas)}"}})
    return prd_gravar(base, grava)

# ==== produto/assistente-de-prd/codigo/cli_prd.py
# ---------------------------------------------------------------- PRD: linha de comando
# O agente grava o pedido em /mnt/data/prd_pedido.json (em Python, com json.dump) e roda este script.
# Ações: "ler" (um PRD anexado), "herdar" (o painel da solução, em prévia ou gravando; heranca.py) e "gravar" (no PRD
# em andamento ou no template que vem com a skill).
import glob
import json
import os
import sys


def _prd_base(argv):
    """(pasta de trabalho, caminho do pedido)."""
    if len(argv) > 1 and argv[1].endswith(".json") and os.path.exists(argv[1]):
        return os.path.dirname(os.path.abspath(argv[1])), os.path.abspath(argv[1])
    for pasta in ("/mnt/data", os.getcwd()):
        if os.path.exists(os.path.join(pasta, "prd_pedido.json")):
            return pasta, os.path.join(pasta, "prd_pedido.json")
    return ("/mnt/data" if os.path.isdir("/mnt/data") else os.getcwd()), None


def _prd_arquivo(base, nome):
    if os.path.isabs(nome) and os.path.exists(nome):
        return nome
    if os.path.exists(os.path.join(base, nome)):
        return os.path.join(base, nome)
    for f in os.listdir(base):
        if f.lower() == os.path.basename(nome).lower():
            return os.path.join(base, f)
    raise FileNotFoundError(f'"{nome}" não está em {base}: peça para o usuário anexar o arquivo na conversa')


def _prd_template():
    aqui = os.path.dirname(os.path.abspath(globals().get("__file__", "") or "."))
    candidatos = [os.path.join(aqui, "..", "assets", "template-prd.docx")]
    candidatos += glob.glob("/home/oai/skills/**/prd-docx/assets/template-prd.docx", recursive=True)
    for c in candidatos:
        if os.path.exists(c):
            return os.path.abspath(c)
    raise FileNotFoundError("template-prd.docx não encontrado na pasta assets da skill prd-docx")


def _prd_curto(v, n=220):
    v = str(v).replace("\n", " / ")
    return v if len(v) <= n else v[:n - 1] + "…"


def prd_resumo_texto(d):
    """A leitura em texto, etapa por etapa, só com o que tem conteúdo."""
    out = []
    p = d["painel"]
    out.append("PAINEL: " + " · ".join(f"{k}: {v}" for k, v in p.items() if v) if any(p.values())
               else "PAINEL: vazio")
    if d.get("assinado"):
        out.append("PRD ASSINADO: só pedidos de mudança (Anexo B)")
    ck = [f"{e} {v['situacao']}" for e, v in d["checkpoints"].items() if v.get("situacao")]
    out.append("Checkpoints: " + (", ".join(ck) if ck else "nenhum registrado"))
    gt = [f"Gate {g}: {v.get('Decisão')}" for g, v in d["gates"].items() if v.get("Decisão")]
    out.append("Gates: " + (", ".join(gt) if gt else "nenhuma decisão registrada"))
    pessoas = [f"{k}: {v['Nome']}" for k, v in d["pessoas"].items() if v.get("Nome")]
    if pessoas:
        out.append("Pessoas: " + "; ".join(pessoas))
    for num, titulo, _ in ETAPAS:
        out.append(f"\n== {num} · {titulo}")
        for s in (x for x in SECOES if x["etapa"] == num):
            sec = d["secoes"].get(s["id"], {})
            if sec.get("vazia", True):
                out.append(f"{s['id']} {s['titulo']}: VAZIA")
                continue
            out.append(f"{s['id']} {s['titulo']}:")
            for k, v in sec["campos"].items():
                if v:
                    out.append(f"  {k}: {_prd_curto(v)}")
            for nome, linhas in sec["tabelas"].items():
                for l in linhas:
                    out.append(f"  [{nome}] " + " | ".join(f"{k}: {_prd_curto(v, 90)}" for k, v in l.items() if v))
        if num == "04":
            for chave, c in d["canvas"].items():
                nome = CANVAS[chave][0]
                if c["vazio"]:
                    out.append(f"Canvas {nome}: VAZIO")
                    continue
                out.append(f"Canvas {nome} (aplicável: {c['aplicavel'] or '?'}{'; ' + c['motivo'] if c['motivo'] else ''}):")
                for b, v in c["blocos"].items():
                    out.append(f"  {b}: {_prd_curto(v) if v else '(vazio)'}")
    out.append("\n== Anexos")
    for a in ANEXOS:
        sec = d["anexos"].get(a["id"], {})
        n_linhas = sum(len(l) for l in sec.get("tabelas", {}).values())
        n_campos = sum(1 for v in sec.get("campos", {}).values() if v)
        out.append(f"Anexo {a['id']} {a['titulo']}: " + ("VAZIO" if sec.get("vazia", True) else
                                                         f"{n_linhas} linha(s), {n_campos} campo(s)"))
        for nome, linhas in sec.get("tabelas", {}).items():
            for l in linhas:
                out.append(f"  [{nome}] " + " | ".join(f"{k}: {_prd_curto(v, 90)}" for k, v in l.items() if v))
        for k, v in sec.get("campos", {}).items():
            if v:
                out.append(f"  {k}: {_prd_curto(v)}")
    return "\n".join(out)


def prd_ler(base, pedido):
    nome = pedido.get("arquivo") or (pedido.get("arquivos") or [None])[0]
    if not nome:
        print('Pedido sem "arquivo": diga qual PRD ler')
        return 2
    try:
        d = ler_prd(_prd_arquivo(base, nome))
    except FileNotFoundError as e:
        print(f"ERRO: {e}")
        return 1
    except Exception as e:
        print(f"ERRO ao ler {nome}: {type(e).__name__}: {e}. Se não for um PRD deste template, leia o arquivo "
              "como material de apoio")
        return 1
    json.dump(d, open(os.path.join(base, "prd_leitura.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"=== {nome}\n" + prd_resumo_texto(d))
    return 0


def prd_gravar(base, pedido):
    try:
        origem = _prd_arquivo(base, pedido["base"]) if pedido.get("base") else _prd_template()
    except FileNotFoundError as e:
        print(f"NADA FOI GRAVADO: {e}")
        return 1
    produto = (pedido.get("painel") or {}).get("Produto")
    if not produto and pedido.get("base"):
        try:
            produto = ler_prd(origem)["painel"].get("Produto")
        except Exception:
            produto = None
    produto = produto or "sem nome"
    numero = (pedido.get("versao") or {}).get("numero", "")
    saida = os.path.join(base, pedido.get("saida") or f"PRD {produto}{' v' + numero if numero else ''}.docx")
    try:
        feito = gravar_prd(pedido, origem, saida)
    except PedidoInvalido as e:
        print(f"NADA FOI GRAVADO. Corrija o pedido e rode de novo: {e}")
        return 1
    except Exception as e:
        print(f"NADA FOI GRAVADO. Erro na gravação: {type(e).__name__}: {e}. Entregue o conteúdo por seção, "
              "pronto para colar")
        return 1
    d = ler_prd(saida)
    cheias = [s for s, v in d["secoes"].items() if not v["vazia"]]
    vazias = [s for s, v in d["secoes"].items() if v["vazia"]]
    canvas = [CANVAS[k][0] for k, v in d["canvas"].items() if not v["vazio"]]
    conf = ["CONFERÊNCIA DO ARQUIVO (descreva a entrega só com o que está aqui)",
            f"Arquivo: {os.path.basename(saida)} · versão vigente: {d['painel'].get('Versão vigente') or '—'}",
            "Gravado: " + "; ".join(feito) if feito else "Gravado: nada (template vazio)",
            f"Seções com conteúdo ({len(cheias)}): {', '.join(cheias) or '—'}",
            f"Seções vazias ({len(vazias)}): {', '.join(vazias) or '—'}",
            f"Canvas com conteúdo: {', '.join(canvas) or '—'}",
            "Decisões de gate: " + (", ".join(f"Gate {g}: {v.get('Decisão')}" for g, v in d["gates"].items()
                                              if v.get("Decisão")) or "em branco")]
    json.dump({"arquivo": saida, "conferencia": conf}, open(os.path.join(base, "prd_resultado.json"), "w",
                                                              encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(conf))
    return 0


def prd_main(argv):
    base, caminho = _prd_base(argv)
    if not caminho:
        print("Pedido não encontrado: grave o pedido em /mnt/data/prd_pedido.json (em Python, com json.dump) e "
              "rode o script de novo")
        return 2
    pedido = json.load(open(caminho, encoding="utf-8"))
    acao = pedido.get("acao")
    if acao == "ler":
        return prd_ler(base, pedido)
    if acao == "gravar":
        return prd_gravar(base, pedido)
    if acao == "herdar":
        return prd_herdar(base, pedido)
    print(f'Ação desconhecida {acao!r}: use "ler", "herdar" ou "gravar"')
    return 2


if __name__ == "__main__":
    _codigo_prd = prd_main(sys.argv)
    if _codigo_prd:
        sys.exit(_codigo_prd)
