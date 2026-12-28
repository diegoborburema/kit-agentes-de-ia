---
name: solucao-entrega
description: 'Formato dos dados do painel da solução e o script que o monta em HTML com abas. Consulte antes de toda entrega: criar ou atualizar o painel, escrever o bloco para colar, retomar um painel, gerar o resumo do PRD ou conferir o Gate 1.'
---

# Painel da solução

O painel é um HTML único, com visual, dados e protótipo dentro. O visual está pronto: você só fornece os dados, no formato abaixo. O mesmo JSON serve aos dois caminhos:

| Caminho | Quando | O que você entrega |
|---|---|---|
| Arquivo pronto | O [painel.py](./scripts/painel.py) roda nesta conversa | O arquivo de `ENTREGAR` |
| Bloco para colar | O script não foi encontrado | O pedido inteiro num bloco `json`, no fim da resposta. O usuário cola numa conversa nova em que o script funcione, e recebe o HTML, ou num painel que já tenha aberto |

**Não faça:** escrever ou editar HTML; reescrever ou simplificar o script; dizer que gravou sem ver `GRAVADO`; dividir o bloco em partes; cortar o bloco com "..." ou comentários; pedir ao usuário um arquivo em branco do painel: o script cria do zero.

## Escrever o bloco sem o script

- Sempre um pedido completo e válido: `{"acao":"novo", ...}` na primeira entrega do projeto e `{"acao":"atualizar", ...}` nas seguintes, só com o que mudou desde o último bloco. Aspas dentro de textos viram ’ ou \".
- **Itens que vêm do AS-IS:** você não sabe o id que eles têm no painel. Use `de` com o texto da dor, ou o nome da base, da regra ou do papel, **copiado do mapa**: `{"id":"DOR-01","de":"Lote semanal adiciona até 7 dias ao lead time", ...}`. O painel completa o item importado em vez de criar outro. Na primeira entrega, toda dor leva `de` e um `titulo` de até 8 palavras; nunca mande só o número.
- **Dores repetidas:** `"de":["texto da primeira","texto da segunda"]` une as duas.
- Priorize **todas** as dores do mapa, inclusive as que ficam para depois ou fora.
- No primeiro bloco, numere livremente. Depois, continue a sua numeração e use sempre os mesmos ids: o painel guarda os seus e renumera os itens do mapa que coincidirem. Se o usuário colar o contexto do painel, valem os ids de lá.

## Rodar o script

Rode no terminal (`bash`) do interpretador de código. Rode **um** comando por pedido, sempre neste formato, com o pedido em JSON entre aspas simples no fim:

```bash
python "$(find / -path /proc -prune -o -name painel.py -print 2>/dev/null | head -1)" '{"acao": "ler"}'
```

- **O pedido é JSON:** chaves e textos entre aspas duplas; aspas duplas dentro de um texto viram `\"`.
- **Nenhum apóstrofo (`'`) dentro das aspas simples:** nos textos, use ’ (ou `\u0027`). Cifrão, crase, % e acentos passam sem problema.
- **Não escreva código para gravar.** Nada de `python -c`, `import`, `json.dump` ou heredoc (`<<`). A exceção é o `app.js` do protótipo, que você grava como arquivo (`solucao-prototipo`).
- `PEDIDO INVÁLIDO`: o script diz onde o JSON quebrou. Corrija e rode de novo, uma vez.
- `python: command not found`: o mesmo comando com `python3`.
- Sem resposta em 2 minutos: a execução travou. Não rode mais nada; avise em uma linha e passe para o bloco.
- `NÃO GRAVADO`: nada mudou. Corrija cada linha `ERRO` e rode de novo com o bloco inteiro.
- `AVISO`: gravou, mas algo não coube no formato. Corrija na próxima rodada.
- Script ausente (`can't find '__main__' module` ou `can't open file`): os arquivos das skills não foram carregados nesta conversa. Não procure de outro jeito; siga a Regra do HTML, nas instruções. Segunda falha: passe para o bloco, sem alarde.
- Mapa "incompleto ao interpretador": o anexo não chegou ao código. Passe para o bloco; o usuário abre o mapa no painel.
- Os anexos da conversa são encontrados sozinhos; entre dois mapas do mesmo projeto, vale a versão mais nova. Havendo mais de um projeto, informe `"painel"` ou `"mapa"` com o nome do arquivo.

## Ações

| Pedido | O que faz |
|---|---|
| `{"acao":"novo","projeto":"...","bloco":{...}}` | Cria o painel. Com um mapa AS-IS anexado, importa dores, usuários, bases, regras e fluxo |
| `{"acao":"ler"}` | Situação, lacunas por aba, registros, aceite do AS-IS e atividades de hoje, com os ids, a criticidade e as medidas do mapa. Saída longa: `"parte":2` |
| `{"acao":"ver","itens":["DOR-01","RF"]}` | Conteúdo completo de ids ou de um tipo inteiro |
| `{"acao":"atualizar","resumo":"...","bloco":{...}}` | Aplica as mudanças e grava a revisão seguinte. Com `"mapa":"arquivo.html"`, troca o AS-IS |
| `{"acao":"prototipo","arquivo":"app.js"}` | Monta o protótipo e o coloca no painel. Ver `solucao-prototipo` |
| `{"acao":"prompt"}` | Gera o prompt completo do protótipo, a partir dos registros |
| `{"acao":"exemplo"}` | Entrega um painel fictício completo, para conhecer o resultado. Não se mistura com o projeto da conversa |

Depois de `novo` com um mapa, rode `ler` para conhecer os ids antes de priorizar.

## O bloco

```json
{"meta": {"manchete": "Do pedido ao crédito em **10 dias**", "resumo": "...", "decisao": "Investir na fila única?"},
 "registros": [
  {"id": "DOR-01", "de": "Lote semanal adiciona até 7 dias ao lead time", "titulo": "Crédito espera o lote semanal", "impacto": "alto", "urgencia": "alto", "onda": "agora", "ordem": 1, "racional": "...", "beneficio": "...", "vinculos": ["OBJ-01"]},
  {"id": "OBJ-01", "titulo": "Creditar mais rápido", "indicador": "Dias até o crédito", "hoje": "24 dias", "meta": "10 dias", "fonte": "AS-IS v2", "estado": "confirmado"}],
 "pendencias": [{"texto": "O ERP permite leitura diária?", "dono": "TI ERP", "bloqueia": true}],
 "decisoes": [{"texto": "Começar pelo crédito", "quem": "Gerente de CS", "data": "15/12/2026"}],
 "remover": [{"id": "RF-09", "motivo": "Coberto pelo RF-02"}]}
```

- Envie só o que mudou: um id existente é atualizado campo a campo. Listas, como `vinculos`, são trocadas inteiras.
- **O PM edita o painel nas reuniões.** No contexto copiado, isso aparece como "negócio disse (quem, data)". Trate como decisão: não reclassifique nem contradiga. Atualize o que depende dela, como racional, requisitos, critérios e entregas, e aponte conflitos. Esses campos ficam protegidos: se você enviar outro valor, o painel mantém o do negócio. Os ids criados na reunião começam em 51.
- **Pendência que já existe leva o id dela.** Para resolver: `{"id":"Q-01","resposta":"Sim, às 6h"}`. Para reescrever: `{"id":"Q-01","texto":"..."}`. A que não mudou não vai no bloco. Só pergunta nova vai sem id. Se o `AVISO` disser que uma parece repetir outra e for a mesma, responda a nova com `"resposta":"Repetida da Q-01"`.
- `meta` aceita: projeto, area, pm, sponsor, manchete, resumo, decisao, porte, gate, marco, aceite_asis. Use `**` na manchete para destacar o ganho.
- Todo registro aceita `titulo` (até 8 palavras), `texto`, `fonte`, `estado` (confirmado, hipotese, pendente) e `vinculos`.

| Id | Campos próprios | Vincule a |
|---|---|---|
| `OBJ-01` objetivo | indicador, hoje, meta | |
| `DOR-01` dor | impacto e urgencia (alto, medio, baixo), onda (agora, depois, fora), ordem, racional, beneficio, papel, frequencia, quanto, causa, consequencia, asis | OBJ |
| `BM-01` referência | tipo (mercado, global, interno), status (consultado, nao_consultado, pendente, dispensado), cobre, lacuna, proxima_acao, dono | OBJ |
| `ALT-01` alternativa | decisao (escolhida, avaliar, descartada), atende `{"DOR-01":"sim"}` (sim, parcial, nao, a_confirmar), pros, contras, risco, motivo, muda_decisao | |
| `RF-01` funcional | moscow (must, should, could, wont), racional, persona, entrada, saida, excecao, validador | DOR, OBJ, entrega |
| `RNF-01` não funcional | categoria, moscow, racional, verificar, validador | RF |
| `CA-01` critério | dado, quando, entao, validador, evidencia | RF ou RNF |
| `TB-01` passo futuro | ordem, papel, mudanca (nova, alterada, automatizada, mantida, removida), asis `["S1"]`, antes, depois, entrada, saida, excecao, sistemas | DOR, RF |
| `PER-01` usuário | papel (o mesmo nome usado em `papel` da jornada), hoje, depois, impacto, quantos, preparo | |
| `D-01` base | tipo, manual (true ou false), onde, dono, uso, atualizacao, campos, precisa, tratamento, destino (integrar, automatizar, estruturar, manter, aposentar), qualidade | RF |
| `RN-01` regra | hoje, texto, tratamento (manter, alterar, nova, aposentar), formula, exemplo, dono | RF |
| `R0` a `R9` entrega | tipo (poc, mvp, release), objetivo, publico, hipotese, testar, sucesso, avancar, valor, dependencias, riscos | |
| `BEN-01` benefício | base, unidade, anos (cinco números), formula, premissas, dono | DOR, entrega |
| `PT-01` cenário | roteiro, esperado, resultado, teste (passou, falhou, nao_testado), negocio (aprovado, ajustar, pendente), versao | CA |

O vínculo vale nos dois sentidos: registre de um lado só. Um campo ou valor fora desta lista vai para "outras informações", com aviso, e não aparece na aba.

## Entregar

1. Com arquivo: copie o link de `ENTREGAR` como está, sem trocar a pasta nem o nome. Na primeira vez: "Baixe e abra no Edge ou no Chrome; a pré-visualização não mostra as abas."
2. Com bloco: antes de enviar, confira que as chaves fecham e que todo vínculo aponta para um id do bloco ou já existente.
3. Se um download for bloqueado pela política do dispositivo, diga isso e siga a conversa. Não tente outra forma de entregar o mesmo conteúdo.

## Gate 1

Para "está pronto?", use `ler`, ou o contexto copiado do painel, e responda por etapa: pronto, falta o quê, com quem. Recomende submeter apenas sem pendência que bloqueie, com alternativa escolhida pelo negócio, Must com critério de aceite, entregas com teste e sucesso definidos e protótipo avaliado. Registre a aprovação em `meta.gate` só quando o usuário disser quem aprovou.

## Resumo para o PRD

Use `ver`, ou o contexto copiado do painel, e entregue um texto único para o Assistente de PRD: problema e dores priorizadas, objetivos e metas, alternativa escolhida e motivo, escopo e exclusões, jornada futura, RF, RNF e critérios com ids, dados e regras, entregas e testes, benefícios, protótipo, riscos e pendências por dono. Separe confirmado de hipótese. Arquitetura, esforço e custo ficam para a etapa técnica.
