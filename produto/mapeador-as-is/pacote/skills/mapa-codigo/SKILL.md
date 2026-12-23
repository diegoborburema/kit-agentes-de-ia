---
name: mapa-codigo
description: 'Script que cria, lê, atualiza e grava o mapa AS IS em HTML interativo, incorpora as validações do time e mostra o que falta, e com quem. Use para começar um mapa, ler o mapa anexado, registrar cada rodada da entrevista, juntar as cópias validadas, desfazer uma gravação ou entregar o arquivo.'
---

## Regra

O mapa é um arquivo HTML só: a tela interativa, os dados e as validações do time ficam dentro dele. Quem monta é o script `scripts/mapa_as_is.py` desta skill. Você manda o que mudou, em JSON ("bloco", skill `mapa-formato`), e o script devolve o HTML novo.

**Não faça:**
- escrever ou editar HTML, nem código para montar o mapa;
- abrir, desenhar ou validar o HTML com outras ferramentas: o script já relê o arquivo e confere;
- dizer que gravou sem ver "GRAVADO" na saída;
- entregar um arquivo depois de "NÃO GRAVADO" ou "ERRO".

## Como rodar

Rode no terminal (`bash`) do interpretador de código. Rode **um** comando por pedido, sempre neste formato, com o pedido em JSON entre aspas simples no fim:

~~~bash
python "$(find / -path /proc -prune -o -name mapa_as_is.py -print 2>/dev/null | head -1)" '{"acao": "ler"}'
~~~

- **O pedido é JSON:** chaves e textos entre aspas duplas; aspas duplas dentro de um texto viram `\"`.
- **Nenhum apóstrofo (`'`) dentro das aspas simples:** nos textos, use ’ (ou `\u0027`). Cifrão, crase, % e acentos passam sem problema.
- **Não escreva código.** Nada de `python -c`, `import`, `json.dump`, heredoc (`<<`), `cat` ou `echo`.
- **"PEDIDO INVÁLIDO":** o script diz onde o JSON quebrou. Corrija e rode de novo, uma vez.
- **"NÃO GRAVADO":** o bloco tem erros, e nada mudou. Corrija o que cada linha ERRO diz e rode de novo.
- **`python: command not found`:** o mesmo comando com `python3`.
- **Sem resposta em 2 minutos:** a execução travou. Não rode mais nada; avise em uma linha e siga o Plano B.
- **Script não encontrado** (`can't find '__main__' module` ou `can't open file`): os arquivos das skills não foram carregados nesta conversa. Não procure de outro jeito: siga o Plano B.

## Ações

| Pedido | O que faz |
|---|---|
| `{"acao": "novo", "projeto": "...", "bloco": {...}}` | Começa um mapa e grava a v1 |
| `{"acao": "ler"}` | Situação, itens para revisar, próximas conversas, perguntas abertas e todos os ids. Saída longa vem em partes: `"parte": 2` |
| `{"acao": "ver", "itens": ["S1", "cap", "pauta"]}` | Conteúdo inteiro dos itens, com os ids das tarefas e das perguntas. Aceita ids, `"pauta"` (o que falta, por pessoa), `"prontidao"` (os critérios do aceite) e seções (`"contexto"`, `"validacao"`, `"glossario"`) |
| `{"acao": "atualizar", "bloco": {...}}` | Aplica o bloco e grava uma revisão nova (r02, r03…). `bloco` pode ser uma lista. Com `"so_conferir": true`, só mostra o que mudaria |
| `{"acao": "validacoes"}` | Prévia: junta as validações de todas as cópias anexadas, lista os conflitos e o que mudaria. Não grava |
| `{"acao": "incorporar", "decisoes": [...]}` | Aplica as validações e grava a versão seguinte (v+1). Ver `mapa-validacao` |
| `{"acao": "aceite", "quem": "..."}` | Registra quem do negócio aceitou o mapa, nesta versão. Ver `mapa-validacao` |
| `{"acao": "desfazer"}` | Volta ao arquivo anterior desta conversa |
| `{"acao": "json"}` | Entrega o `mapeamento.json`, só se o usuário pedir |
| `{"acao": "exemplo"}` | Entrega um mapa fictício completo, para conhecer o formato |

**Qual mapa o script usa:** o mais recente da conversa, entre os anexados e os gravados. Com mapas de mais de um projeto, diga `"projeto"`. Para usar um arquivo específico, `"arquivo": "<nome>"`.

## Entrega

1. A cada gravação, o script termina com **ENTREGAR 1 ARQUIVO**. Entregue esse arquivo para download, com o nome impresso, sem renomear.
2. Na primeira entrega da conversa, diga em uma linha: "Baixe e abra no Edge ou no Chrome; a pré-visualização do Teams e do SharePoint não funciona."
3. O arquivo baixado é a memória do mapa: numa conversa nova, o usuário anexa o mais recente. Lembre disso no fechamento, não em toda rodada.
4. Não repita o relatório do script. Use-o para dizer o que entrou e o que falta.

Avisos do script: repasse em uma linha o que o usuário precisa saber e corrija você mesmo o resto na rodada seguinte.

## Sem o script

Se o script não rodar nesta conversa, siga o **Plano B** das instruções do agente: entrevista normal e o bloco no fim. Não monte o HTML à mão. Para continuar um mapa assim, peça ao usuário o texto de 🤖 Agente › Copiar contexto para o agente.
