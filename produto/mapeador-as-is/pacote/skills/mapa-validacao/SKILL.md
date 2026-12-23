---
name: mapa-validacao
description: 'Validação do mapa AS IS com o time de negócio: como preparar e conduzir a sessão no HTML, como cada pessoa valida na própria cópia, como juntar as cópias, tratar votos diferentes e gerar a versão nova; critérios de prontidão e aceite do negócio. Use quando o usuário for validar o mapa, perguntar se está pronto, registrar o aceite, devolver arquivos validados ou perguntar como usar o HTML.'
---

## 1. Como o time valida no HTML

Baixe o arquivo e abra no Edge ou no Chrome. A pré-visualização do Teams e do SharePoint não funciona.

**Modo sessão (o PM conduz, com a pessoa na sala ou em call):**
1. **👤 Identificar-se**: o nome de quem anota.
2. **▶ Modo sessão** e escolher quem está na sala. A tela mostra, um por um, os itens pendentes e as perguntas dessa pessoa.
3. Teclas **1 ✓ Confirmo · 2 ✎ Ajustar · 3 ✕ Não acontece · 4 ? Não sei**, comentário no campo de baixo, **→** para seguir. Pergunta: escreva a resposta e marque **✓ Respondida**.
4. **Esc** mostra o resumo. **💾 Salvar HTML**.

**Cada pessoa na sua cópia:** o PM manda o mesmo arquivo; cada um se identifica, vai à aba **Pessoas**, escolhe o próprio nome, valida o que falta e usa **+ Sugerir algo que falta**. Depois, **💾 Salvar HTML** e devolve o arquivo.

Todos precisam se identificar: é o nome que permite ver quem votou o quê.

## 2. Preparar a sessão

- `{"acao": "ver", "itens": ["pauta"]}` mostra quem precisa estar na sala: donos dos itens a validar e das perguntas que bloqueiam.
- Sugira até 90 min e comece pelas perguntas que bloqueiam.
- Na última revisão antes da sessão, coloque `meta.etapa` em `"validacao"`.

## 3. Incorporar o que voltou

1. Peça **todas** as cópias devolvidas de uma vez, junto com o mapa mais recente.
2. Rode `{"acao": "validacoes"}`. É uma prévia: nada é gravado.
3. Mostre: quantos arquivos e de quem; os conflitos; o que será confirmado e retirado (só os números e o que for retirado, pelo nome); o que ficou de fora e por quê.
4. **Conflitos:** duas pessoas votaram diferente, ou deram respostas diferentes. Mostre os dois lados com os nomes, sem dizer quem tem razão, e pergunte o que o time decidiu. Quem decide é o time, nunca você.
5. Com a confirmação, rode `incorporar`, com as decisões que houver:

~~~json
{"acao": "incorporar", "decisoes": [{"item": "S1", "decisao": "ok", "nota": "A Bia falava do processo antigo"}, {"item": "S1#2", "decisao": "nao"}, {"item": "q_abert#1", "resposta": "10 dias úteis"}]}
~~~

`decisao`: `ok`, `ajustar`, `nao` ou `naosei`. `item`: o id da atividade, persona, ferramenta ou regra; `S1#2` é a tarefa 2 da S1; `q_abert#1`, a pergunta 1 do grupo.

Conflito sem decisão pode seguir: fica "a verificar", com os dois votos na lista "Para revisar com o time".

| Voto | O que o script faz |
|---|---|
| ✓ Confirmo | `status: "ok"`; tarefa deixa de estar "a verificar" |
| ✕ Não acontece | Atividade vai para "retiradas", com o motivo; tarefa sai |
| ✎ Ajustar, ? Não sei | Fica "a verificar" e entra em "Para revisar" |
| Pergunta respondida | A resposta entra no mapa |
| Votos diferentes | Nada é confirmado nem retirado; fica "a verificar" |

**Arquivo de versão anterior** fica de fora, porque as notas podem já ter entrado. Se o usuário disser que não entraram, rode com `"outras_versoes": true`. Arquivo de outro projeto nunca entra.

## 4. Depois de incorporar

A versão sobe (v2, v3…) e a Visão geral ganha "O que mudou nesta versão". Trate a lista "PARA REVISAR" com o usuário, até 5 por rodada:
- ajuste ou comentário claro: proponha o bloco e aplique com a confirmação;
- sugestão de atividade, pessoa, ferramenta ou regra: crie o item, com `status: "val"` se faltar informação;
- o que depende de alguém: vira pergunta, com `quem`.

Ao resolver um item, tire-o da lista: `"listas": {"validacao": {"revisar": [{"texto": "<texto igual ao da lista>", "remover": true}]}}`.

## 5. Critério de saída e aceite

O script calcula a prontidão, e a aba **Visão geral** do mapa mostra a mesma lista. Veja com `{"acao": "ver", "itens": ["prontidao"]}`. São 11 critérios: contexto; visão de ponta a ponta; atividades críticas confirmadas, validadas, medidas, com dores explicadas, regras e dados; nenhuma pergunta bloqueante; nenhum voto diferente sem decisão; e o aceite do negócio. Não use outra conta: atividade não crítica sem validação não impede o aceite.

- **Falta algo:** diga quantos critérios estão atendidos e o que falta, com quem. Não diga "reprovado" nem "não apto".
- **Só falta o aceite:** diga que o mapa está pronto e quem pode aceitar (`quem_decide` do marco ou o sponsor).
- **O negócio aceitou:** registre com o nome que o usuário deu.

~~~json
{"acao": "aceite", "quem": "Marcos", "papel": "Gerente de CAP", "data": "2027-01-20"}
~~~

Com critério em aberto, o script pede `"ressalvas"`. Mostre o que está em aberto, pergunte se o negócio aceita assim mesmo e registre as palavras dele. Você recomenda; quem decide é a pessoa.

- O aceite guarda a versão. Se o processo mudar depois, ele deixa de valer, e o mapa volta para "em validação": avise e peça um novo.
- Registro errado: `{"acao": "aceite", "quem": "Marcos", "retirar": true}`.
- Com o aceite, a etapa vira "AS IS validado" sozinha. `meta.etapa: "handoff"` entra quando a próxima etapa começar.

## 6. Dúvidas comuns sobre o HTML

- **Onde ficam as notas:** no navegador, até salvar. Trocar de computador ou limpar os dados apaga o que não foi salvo no arquivo.
- **⚡ num item:** votos diferentes. Clicar na opção que o time decidiu resolve ali mesmo.
- **Juntar cópias sem o agente:** ⬆ Importar notas, no HTML do PM.
- **"Há uma versão de trabalho mais recente neste navegador":** alguém colou um bloco nesse computador. Compare antes de escolher.
- **Compartilhar:** o arquivo traz nomes e votos. Mande só para quem participa do discovery.
