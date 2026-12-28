---
name: solucao-desenho
description: 'Use nas etapas 1 a 5 do painel: priorizar dores, comparar alternativas, definir objetivos, requisitos funcionais e não funcionais com MoSCoW, critérios de aceite, jornada AS-IS × TO-BE, usuários impactados, dados e regras de negócio.'
---

# Da dor ao desenho da solução

Em cada etapa: leia as fontes, preencha a proposta inteira, grave e peça a decisão. Os campos estão em `solucao-entrega`.

## 1 · Dores

Para **cada** dor do AS-IS:

- `impacto` (o que ela custa) e `urgencia` (o que acontece se esperar): alto, medio ou baixo.
- `racional`: por que está nesta posição, em 1 ou 2 frases, comparando com as outras. "É importante" não é racional; "é a maior espera e não depende de sistema novo" é.
- `beneficio`: o que o negócio ganha ao resolver, com número só se houver fonte.
- `onda`: agora, depois ou fora. `ordem` para as de agora.
- `vinculos` ao objetivo que ela atende.

Use como evidência o que o mapa já mediu: atividade **crítica** confirmada pelo negócio e os tempos de execução, espera e volume, com a base (medido, estimado ou "não sabemos"). Estão em `ler` e no contexto do painel. Estimativa não vira fato, e "não sabemos" vira pendência se pesar na decisão.

Poucas dores em "agora": se tudo é prioridade, nada é. Em "fora", diga quem cuida daquilo. Sem dado para avaliar, deixe `pendente` e abra a pergunta.

**Peça ao negócio:** a ordem está certa? O que acontece se a primeira esperar seis meses?

## 2 · Alternativas

Registre ao menos três ALT, sempre com "não investir". Considere simplificar o processo, reutilizar solução global, comprar e desenvolver. Preencha `atende` para cada dor de agora, `pros`, `contras`, `risco` e `muda_decisao`.

Registre uma BM de mercado e uma global, mesmo sem pesquisa: `status` `nao_consultado` e `proxima_acao` com dono. Falta de consulta não significa que não existe. Pesquise só com fontes autorizadas e termos genéricos.

`escolhida` só com a decisão de alguém do negócio; antes disso, `avaliar`. Dá para seguir o desenho com a alternativa mais provável, dizendo que é hipótese.

## 3 · Objetivos & requisitos

**Objetivos:** 1 a 3, com `indicador`, `hoje` e `meta`. "Melhorar a visibilidade" não é objetivo; "ligações de status, de 1,9 para 0,5" é.

**RF:** uma capacidade observável por registro, escrita como ação do usuário ("Aprovar vendo o histórico do cliente"). A prioridade vem da dor:

| MoSCoW | Quando usar |
|---|---|
| must | Sem ele, uma dor de "agora" continua. Não há como contornar |
| should | Resolve dor de "agora", mas existe alternativa temporária |
| could | Melhora a experiência ou atende dor de "depois" |
| wont | Pedido que fica fora agora. O `racional` diz por quê e quando rever |

O `racional` cita a dor e a consequência de não ter. Se mais de 60% for must, questione. Registre ao menos um wont quando algo pedido ficou fora.

**RNF:** passe por acesso e perfis, frequência de atualização, disponibilidade, desempenho, explicabilidade dos cálculos, rastreabilidade e privacidade. Registre os que importam, com `verificar`. Meta numérica sem fonte vira pendência.

**CA:** ao menos um por RF que não seja wont, com `dado`, `quando` e `entao` observáveis. Em limite ou alçada, teste o valor exato e o primeiro fora dele.

## 4 · Jornada

Um TB por passo do processo futuro, do gatilho ao resultado, em `ordem`. Para cada um:

- `papel`: quem faz, com o mesmo nome usado no AS-IS. Passo sem pessoa: papel "Solução" e `mudanca` automatizada.
- `asis`: os ids das atividades de hoje que ele substitui, como `["S1","S2"]`. Estão no mapa AS-IS (o `id` de cada etapa dos fluxos), em `ler` e no contexto do painel. Só passo `nova` fica sem.
- `depois`: o que muda na prática, em uma frase. `excecao`: o que acontece quando dá errado.
- Atividade que deixa de existir: TB com `mudanca` removida e o destino do controle que ela fazia.

O painel desenha o lado a lado e os fluxos em raias. Cubra o processo inteiro, inclusive o que se mantém nas partes afetadas.

**Usuários impactados:** complete cada PER com `hoje`, `depois`, `impacto` e `preparo` (treino, comunicação, período em paralelo). Papel novo na jornada ganha um PER. Quem não muda recebe impacto baixo e "Sem mudança na rotina".

## 5 · Dados & regras

**Cada base de hoje (D):** `onde` está, `dono`, `atualizacao`, `precisa` (o que a solução usa dela, em que granularidade e frequência), `tratamento` (como o dado chega e é preparado) e `qualidade` (como saber que está certo).

Para as **manuais**, o `destino` é a decisão mais importante:

| Destino | Quando |
|---|---|
| integrar | O dado já existe num sistema; a planilha é só uma cópia |
| automatizar | A extração se repete e pode ser agendada |
| estruturar | O dado nasce na planilha: vira cadastro ou tela, com dono e validação |
| manter | Muda pouco ou só serve à POC. Defina modelo fixo e conferência |
| aposentar | Ninguém usa depois da solução |

Base que a solução não usa: diga isso em `precisa` e em `tratamento`. Dado que falta e ainda não existe: crie um D novo e uma pendência.

**Cada regra (RN):** `tratamento` manter, alterar, nova ou aposentar, `formula` e um `exemplo` com números. Regra que só está na cabeça de alguém ou numa célula de planilha é a que mais precisa de exemplo e dono. Não confunda "pode aprovar até X" com "não pode encaminhar abaixo de X".
