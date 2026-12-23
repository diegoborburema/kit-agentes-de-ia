---
name: mapa-formato
description: 'Formato do bloco de atualização do mapa AS IS: campos de contexto, pessoas, personas, ferramentas, regras, fluxos, atividades, tarefas e perguntas; como acrescentar, alterar e retirar sem perder o que já existe; status e critérios de item completo. Use antes de montar qualquer bloco.'
---

## 1. O bloco

~~~text
{"mapa_asis": "atualizacao", "projeto": "<nome exato>", "resumo": "<o que esta rodada registrou>",
 "set": {…}, "upsert": {…}, "listas": {…}, "remover": {…}}
~~~

Mande só o que mudou na rodada. O mapa inteiro nunca é reenviado.

| Parte | Para quê |
|---|---|
| `set` | Campos de `meta`, `contexto`, `calendario`, `solucao` e o texto `realimentacao`. Só os campos enviados mudam |
| `upsert` | Cria um item (id novo) ou altera campos de um item (id existente) |
| `listas` | Acrescenta, altera ou tira itens **dentro** de uma lista que já existe |
| `remover` | Retira itens inteiros |

`null` apaga um campo.

## 2. Listas: a regra mais importante

Tarefas, dores, objetivos, escopo, sistemas, entradas e saídas são listas. **Para mexer numa lista que já existe, use `listas`.** Uma lista enviada em `set` ou `upsert` troca a lista inteira, e o script recusa o bloco se algum item fosse sumir.

Dentro de `listas`, cada item faz uma coisa:

| Item | Efeito |
|---|---|
| `"Texto novo"` ou `{"acao": "Passo novo"}` | Acrescenta no fim |
| `{"acao": "Passo novo", "apos": "2"}` | Acrescenta depois da tarefa de id 2 (`"antes"`; `"inicio"`) |
| `{"id": "2", "como": "Tela de ordens"}` | Altera campos da tarefa 2 |
| `{"id": "2", "novo": "Texto corrigido"}` | Troca o texto da tarefa 2 |
| `{"texto": "Dor antiga", "novo": "Dor corrigida"}` | Troca o texto de um item sem id |
| `{"texto": "Dor antiga", "impacto": "alto"}` | Dá impacto a uma dor existente |
| `{"id": "2", "remover": true}` ou `{"texto": "Dor antiga", "remover": true}` | Tira o item |

Os ids das tarefas e das perguntas são dados pelo script e nunca mudam: veja-os com `{"acao": "ver", "itens": ["S1"]}`. Não invente ids de tarefa nem de pergunta.

Só quando o usuário pedir para refazer uma lista inteira, mande-a no `upsert` e declare o caminho: `"substituir": ["S1.tarefas"]` (ou `"contexto.objetivos"`).

## 3. Coleções do `upsert`

Tudo tem `id`, salvo indicação. Ids curtos, sem espaço nem acento, estáveis; nunca renomeie nem reutilize. Personas, pessoas e ferramentas não repetem ids entre si.

| Coleção | Campos (obrigatórios em negrito) |
|---|---|
| `pessoas` | **nome**, cargo, persona (id), papel (`entrevistado`, `validador`, `aprovador`, `sponsor`), area |
| `personas` | **nome**, papel, area, quantidade, icone, descricao, objetivos[], responsabilidades[], decisoes[], dores[], ferramentas[] (ids), rotina, citacao |
| `sistemas` | **nome**, tipo, descricao, dados[], dono, atualizacao, integracoes[], dores[], responde (id de quem tira dúvidas) |
| `regras` | **titulo**, tipo (`cálculo`, `política`, `validação`, `alçada`, `exceção`, `prazo`), descricao, formula, etapas[] (ids), dono, status, responde |
| `macro` | **titulo**, descricao, icone, fluxo (id do fluxo detalhado) |
| `fluxos` | **nome**, **raias**[] (ids de personas ou ferramentas, ou um nome livre), intro, destaques[] |
| `etapas` | As atividades: seção 4 |
| `perguntas` | O grupo: **titulo**, quem, itens[]: seção 5 |
| `indicadores` | **nome**, formula, atual, meta, frequencia, dono, fonte |
| `oportunidades` | **titulo**, descricao, etapas[], personas[], impacto, esforco, status |
| `fontes` | **descricao**, tipo, data, link |
| `kpis` | Sem id: **rotulo**, **valor** (números de destaque no topo) |
| `glossario` | Sem id: **termo**, **definicao** |
| `sessoes` | Sem id: **data** + **titulo**, tipo (`entrevista`, `validação`, `workshop`), participantes[], resumo, planejada (`true` = agendada) |

**`set.meta`:** titulo, area, responsavel (o PM), manchete (um `**trecho**` fica em destaque), resumo, status (selo do topo), etapa (`entrevistas`, `validacao`, `handoff`; `validado` vem do aceite, veja `mapa-validacao`), proximo_marco `{titulo, data, quem_decide}`. A versão e a revisão são do script.

**`set.contexto`:** descricao, problema, por_que_agora, objetivos[], objetivo_destaque `{titulo, texto}`, escopo_dentro[], escopo_fora[], premissas[], restricoes[], metricas[] `{indicador, atual, meta, fonte}`, sabemos[], lacunas[].

**`set.calendario`:** titulo, nota, dias[] `{dia, eventos: [{quando, quem, oque, destaque}]}`. **`set.solucao`** (só se pedirem): titulo, descricao, pilares[] `{titulo, itens[]}`.

Datas em `AAAA-MM-DD`. `**negrito**` funciona nos textos longos. Impacto e esforço: `alto`, `medio`, `baixo`.

## 4. Atividades (`upsert.etapas`)

- **Nova:** `id`, `fluxo`, `titulo`, `raia` (quem executa; uma só) e, se for o caso, `apos` ou `antes` de outra atividade.
- **Existente:** `id` e só os campos que mudam. Outro `fluxo` move a atividade.
- **Campos:** descricao, frequencia, sistemas[] (ids), entradas[], saidas[], participantes[] (outras personas), regras[] (ids), dores[] (texto ou `{texto, impacto, quanto, causa}`), desejado[], formula, critica, medidas, humor (`pos`, `neu`, `neg`), status, mudanca, fontes[], tarefas[] `{acao, como, saida, verificar}`.
- Ao mesmo tempo que outra: a mesma `col` (número da coluna) nas duas.

**Atividade crítica.** `critica`: `"sugerida"`, `"sim"` ou `"nao"`, com `critica_motivo`. Sugira quando a atividade tem dor de impacto alto (o script já sugere sozinho), decide algo com alçada ou para o processo se falhar. `"sim"` e `"nao"` só valem com `critica_quem`, o nome de quem do negócio confirmou.

**Medidas**, obrigatórias só nas críticas: `"medidas": {"execucao": {…}, "espera": {…}, "volume": {…}}`. Cada uma tem `valor` (texto, com a unidade), `base` e `fonte`:

| `base` | Quando |
|---|---|
| `medido` | Saiu de um sistema, relatório ou amostra; `fonte` é obrigatória |
| `estimado` | Alguém estimou; diga quem em `fonte` |
| `nao_sabemos` | Perguntou, e ninguém sabe. Sem `valor` |

Execução é o tempo de quem faz; espera, o tempo parado até a próxima atividade. Só preencha o que foi perguntado: medida não perguntada fica de fora, nunca como `nao_sabemos`.

**Dor:** `quanto` traz frequência, erro ou retrabalho ("2 em 10 voltam, 1 h cada"); `causa`, o que os porquês mostraram. Para completar uma dor que já existe, use `listas`: `{"texto": "<a dor>", "causa": "..."}`.

| Status | Quando |
|---|---|
| `ok` | Quem executa confirmou |
| `doc` | Veio de um documento ou de terceiros, sem confirmação (padrão) |
| `val` | Há dúvida ou contradição |
| `gap` | Não existe hoje, mas pediram |
| `fut` | Ideia de solução |

Um título é um verbo e um objeto ("Confere comprovantes"). As tarefas são os passos dentro dela.

## 5. Perguntas

Cada grupo tem `id`, `titulo`, `quem` (id de quem responde) e `itens`. Item: texto, ou `{texto, quem, bloqueia}`; `bloqueia: true` se impede o próximo marco. Pergunta nova entra pelo `upsert`, sem apagar as outras. Resposta: `{"id": "1", "resposta": "..."}` no grupo. Tirar uma: `remover.perguntas: [{"grupo": "q_abert", "id": "1"}]`.

## 6. Remover

`remover.etapas: [{"id": "S3", "motivo": "A aprovação é automática"}]`: a atividade sai do fluxo e fica como retirada, com o motivo. Nas outras coleções, a lista de ids (`"personas": ["colab"]`); no glossário, o termo; nos kpis, o rótulo. Remover um fluxo leva as atividades dele: confirme antes.

## 7. Quando um item está completo

| Item | Precisa de |
|---|---|
| Contexto | descrição, problema, objetivos, escopo, métricas |
| Visão E2E | 3 macroetapas e fluxos detalhados |
| Atividade | descrição, frequência, sistema, 2 tarefas, entradas ou saídas, status `ok` |
| Atividade crítica | o de cima, a confirmação do negócio, as 3 medidas, impacto em toda dor e causa nas de impacto alto |
| Persona | descrição, objetivos, dores, ferramentas, rotina |
| Ferramenta | descrição, dono, atualização |
| Regra | descrição ou fórmula, dono, status `ok` |

## 8. Exemplos, em sequência

Abertura:

~~~json
{"acao": "novo", "projeto": "Reembolso de Despesas", "bloco": {"mapa_asis": "atualizacao", "projeto": "Reembolso de Despesas", "resumo": "Rodada 1: abertura",
 "set": {"meta": {"area": "Finanças", "responsavel": "PM do discovery", "proximo_marco": {"titulo": "Validação com Contas a Pagar", "data": "2027-01-20", "quem_decide": "Gerente de CAP"}},
  "contexto": {"descricao": "Colaboradores pedem reembolso pelo Sistema de Despesas; CAP confere e paga.", "problema": "O reembolso leva em média 25 dias (relatório do sistema, nov/26).", "objetivos": ["Reduzir o prazo para 10 dias"]}},
 "upsert": {"personas": [{"id": "cap", "nome": "Analista de Contas a Pagar", "papel": "Confere e paga"}, {"id": "colab", "nome": "Colaborador", "papel": "Pede o reembolso"}],
  "pessoas": [{"id": "p_ana", "nome": "Ana", "cargo": "Analista de CAP", "persona": "cap", "papel": "entrevistado"}, {"id": "p_marcos", "nome": "Marcos", "cargo": "Gerente de CAP", "papel": "sponsor"}],
  "sistemas": [{"id": "desp", "nome": "Sistema de Despesas", "tipo": "Gestão de despesas"}],
  "perguntas": [{"id": "q_abert", "titulo": "Abertura", "quem": "p_marcos", "itens": [{"texto": "Qual o volume mensal de reembolsos?", "bloqueia": true}, "Existe prazo formal de pagamento?"]}]}}}
~~~

Fluxo:

~~~json
{"acao": "atualizar", "bloco": {"mapa_asis": "atualizacao", "projeto": "Reembolso de Despesas", "resumo": "Rodada 2: solicitação, com a Ana",
 "upsert": {"fluxos": [{"id": "sol", "nome": "1 · Solicitação e conferência", "raias": ["colab", "Gestor", "cap"]}],
  "etapas": [{"id": "S1", "fluxo": "sol", "titulo": "Registra a despesa", "raia": "colab", "sistemas": ["desp"], "frequencia": "Sob demanda", "descricao": "Lança a despesa com a foto do recibo.", "entradas": ["Recibo"], "saidas": ["Despesa lançada"], "tarefas": [{"acao": "Fotografar o recibo"}, {"acao": "Lançar no sistema", "como": "App"}], "dores": [{"texto": "Recibo ilegível volta (~15% dos casos)", "impacto": "medio"}]},
   {"id": "S2", "fluxo": "sol", "titulo": "Aprova a despesa", "raia": "Gestor", "status": "val"},
   {"id": "S3", "fluxo": "sol", "titulo": "Confere comprovantes", "raia": "cap", "frequencia": "Diário"}]}}}
~~~

Ajustes:

~~~json
{"acao": "atualizar", "bloco": {"mapa_asis": "atualizacao", "projeto": "Reembolso de Despesas", "resumo": "Rodada 3: ajustes",
 "upsert": {"etapas": [{"id": "S3", "descricao": "Compara o recibo com o lançamento e devolve se faltar algo.", "status": "ok", "critica": "sim", "critica_quem": "Marcos", "critica_motivo": "O pagamento só sai depois dela", "medidas": {"execucao": {"valor": "5 min por recibo", "base": "estimado", "fonte": "Ana"}, "espera": {"base": "nao_sabemos"}, "volume": {"valor": "1.200 por mês", "base": "medido", "fonte": "Relatório do sistema, nov/26"}}}], "perguntas": [{"id": "q_abert", "itens": [{"id": "0", "resposta": "Cerca de 1.200 por mês (relatório do sistema)"}]}]},
 "listas": {"etapas": [{"id": "S1", "tarefas": [{"id": "1", "como": "App ou site"}, {"acao": "Enviar para aprovação"}], "dores": ["O app cai no fim do mês"]}]},
 "remover": {"etapas": [{"id": "S2", "motivo": "A aprovação é automática no sistema"}]}}}
~~~
