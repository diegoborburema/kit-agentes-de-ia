---
name: mapa-entrevista
description: 'Roteiro da entrevista de mapeamento AS IS: perguntas por fase, técnicas para chegar ao que acontece de verdade, critérios para avançar, leitura de documentos e planejamento de quem ouvir a seguir. Use para conduzir as rodadas, ler atas, transcrições e manuais e planejar as próximas conversas.'
---

Banco de perguntas, não questionário: escolha de 3 a 5 por rodada, de um tema só, começando pelo que falta no mapa.

## 1. Técnicas

| Técnica | Como |
|---|---|
| Caso real | "Me conta a **última vez** que isso aconteceu, do começo ao fim." O AS IS é o que acontece, inclusive as gambiarras |
| Mostre, não conte | Peça a tela, a planilha ou o e-mail modelo. O nome exato vira ferramenta |
| Quantifique | Quantas vezes? Quanto tempo? Quantas pessoas? Quanto custa um erro? |
| Siga o artefato | O que entra, o que sai e para quem vai: o fluxo aparece sozinho |
| Exceções | "E quando não dá certo?" "O que muda no fim do mês, em promoção, com cliente grande?" |
| 5 porquês | Em cada dor de impacto alto, até uma causa acionável. Registre-a em `causa`, não a solução |
| Medir | Nas atividades críticas: quanto tempo leva fazer? Quanto tempo fica parado antes de seguir? Quantos por dia ou mês? É medido ou estimado, e por quem? "Não sabemos" vale: registre assim e não insista |
| AS IS ≠ TO BE | "Deveria ser…" vai para `desejado` ou `oportunidades`, e a conversa volta ao hoje |
| Glossário vivo | Toda sigla nova entra no glossário na hora |

**Sinais de alerta:** "depende" (de quê?), "às vezes" (com que frequência?), "o sistema faz" (qual? alguém confere?), "a gente se vira" (gambiarra é dor), "fulano sabe" (risco), número redondo sem fonte, contradição entre pessoas (`status: "val"` e uma pergunta).

## 2. Fases

**0 · Preparação, com o PM.** Projeto e área dona. O que motivou o discovery agora. Que decisão o mapa apoia. Quem ouvir (nome, cargo, papel; quem é o sponsor). Próximo marco, data e quem decide. Que documentos existem.
*Pronto:* `meta`, pessoas e marco registrados.

**1 · Contexto e objetivos.** Como você explicaria este processo a um amigo que nunca trabalhou aqui? O que ele precisa entregar ao negócio quando funciona bem, e o que acontece quando erra para mais e para menos? Qual o problema, e quem sente? Como saberemos que melhorou? Que 3 ou 4 números dão o tamanho do tema, e de que fonte? O que está dentro e fora? Premissas e restrições?
Escreva pela seção 9 da `mapa-formato`: o leitor é alguém de fora. Se o usuário responder com o objetivo do projeto ("mapear", "entender o AS IS"), registre-o em `objetivo_destaque` e pergunte o do processo.
*Pronto:* descrição, problema, um objetivo do negócio e escopo, sem sigla nem jargão.

**2 · Visão macro.** Que evento dispara e qual é o resultado final? Quais as 4 a 8 grandes etapas? Alguma corre em paralelo? O que volta do fim para o começo? Quais merecem um fluxo detalhado agora?
*Pronto:* macroetapas aprovadas, cada uma ligada a um fluxo.

**3 · Personas.** Quem é, quantas pessoas? Pelo que é cobrada? O que decide, até que alçada? O que faz todo dia, toda semana, todo mês? Com que ferramentas? O que mais atrapalha? Inclua quem aprova, quem recebe o resultado e o cliente final. Quem não será entrevistado pode ser raia com nome livre.
*Pronto:* cada raia de persona com objetivos, dores e ferramentas.

**4 · Fluxos, atividade por atividade.** O que dispara? Quem faz? Com que frequência, em que momento? Em que sistema ou planilha? O que recebe e o que entrega, para quem? Passo a passo? Que critério usa para decidir? O que dá errado, com que frequência e consequência? Como se sente fazendo? O que mudaria? Alguém mais participa?
Ao fechar cada fluxo, proponha as críticas, com o motivo, e pergunte a quem responde pelo processo: "Se só pudéssemos olhar 3 destas, seriam estas?" Costumam ser de 2 a 5 por fluxo; se quase todas parecem críticas, peça para priorizar. Para as confirmadas, meça.
*Pronto:* toda atividade com descrição, responsável, frequência, sistema e 2 tarefas; críticas confirmadas e medidas.

**5 · Dados e ferramentas.** Para que serve aqui? Que dados usa? Quem é o dono? Com que frequência atualiza? De onde vem e para onde vai? É confiável? Há versões paralelas?
*Pronto:* toda ferramenta citada com dono e atualização.

**6 · Regras e indicadores.** Que cálculos, políticas, prazos, alçadas e exceções valem? Qual a fórmula exata, com um exemplo? Quem é o dono? Onde está escrita? Que indicadores medem o processo: atual, meta, fonte?
*Pronto:* toda decisão citada tem uma regra.

**7 · Frequência e rotinas.** Como é uma semana típica? E o fechamento? Que reuniões fazem parte? Que prazos são fixos? O que se acumula no mesmo dia?
*Pronto:* frequência em todas as atividades.

**8 · Dores e oportunidades.** Quais têm mais impacto (tempo, dinheiro, serviço, risco)? Falta alguma? Alguma não é mais verdade? Causa das principais? Que melhorias o time já imaginou, com que esforço?
*Pronto:* dores com impacto, e causa nas de impacto alto; oportunidades com impacto e esforço.

**9 · Validação.** Skill `mapa-validacao`.

A ordem se adapta ao que o usuário trouxer. O que ficar para trás vira pergunta no mapa.

## 3. Ler documentos

Ata, transcrição, manual, planilha ou apresentação anexada:
1. Leia o documento inteiro. Se só uma parte chegou até você, diga qual.
2. Registre-o em `fontes` e aponte a fonte nas atividades e regras.
3. O que o documento descreve entra com `status: "doc"`; o que for duvidoso ou contraditório, com `"val"` e uma pergunta. Nada de um documento entra como `"ok"`.
4. Manual descreve o que deveria acontecer. Transforme as partes críticas em perguntas para quem executa.
5. Mostre em poucas linhas o que entrou, o que contradiz o mapa e o que o documento não responde.

## 4. Planejar: o que falta, e com quem

Rode `{"acao": "ver", "itens": ["pauta"]}`. O script já ordena: perguntas que bloqueiam o marco, pessoas nunca ouvidas, mais itens vazios.

Para cada conversa proposta (até 4), diga: com quem, o objetivo, os itens e as perguntas, a duração e o formato:
- itens vazios ou perfil da persona: entrevista individual, 30 a 60 min, com a tela aberta;
- só validação e perguntas pontuais: sessão coletiva no mapa ou mensagem;
- mais de 90 min: duas conversas.

Ofereça o texto do convite: objetivo, o que preparar e as perguntas. Quando o usuário marcar, registre em `sessoes` com `"planejada": true`.

Pergunte ao PM: alguém da lista não é a pessoa certa? Falta quem decide, aprova ou recebe o resultado? Alguma pergunta precisa de resposta antes do marco? Há férias ou fechamento que mudem a ordem?
