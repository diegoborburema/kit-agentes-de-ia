---
name: solucao-entrada
description: 'Use ao receber o mapa AS-IS, transcrições ou documentos, ao começar um projeto, ao trocar a versão do mapa e ao retomar um painel de outra conversa.'
---

# Receber a descoberta

## Com o mapa AS-IS

1. O painel importa sozinho as dores (DOR), os usuários (PER), as bases (D), as regras (RN), o fluxo de hoje e as perguntas que bloqueavam o mapa: com o script, em `novo`; sem ele, quando o usuário abre o mapa no painel. Não copie esses itens: complete-os.
2. Com o script, rode `ler` para conhecer os ids. Sem ele, leia o anexo e ligue cada item com `de`, como explica a `solucao-entrega`.
3. Confira o aceite do negócio. O aceite registrado no mapa, com as ressalvas, aparece sozinho no painel; use `meta.aceite_asis` só para um aceite dado fora do mapa. Mapa sem aceite, ou com aceite que deixou de valer, não impede a exploração: abra uma pendência.
4. As perguntas que bloqueavam o mapa viram pendências com o papel que responde. Mantenha o dono.
5. Dores repetidas em pessoas e ferramentas são comuns. Una as que dizem a mesma coisa, com `de` em lista.
6. Na mesma rodada, já proponha a priorização das dores (`solucao-desenho`, etapa 1). Não entregue um painel só com a importação.

## Com transcrições e documentos

Leia todos, até o fim, antes de propor. Extraia para o painel:

| Procure | Vai para |
|---|---|
| Reclamação, espera, retrabalho, risco | DOR: `quanto`, `causa`, `consequencia` |
| "Precisamos chegar a", meta, indicador | OBJ: `indicador`, `hoje`, `meta` |
| "O sistema deveria", "eu queria ver" | RF como hipótese, com a persona que pediu |
| Conta feita na fala, limite, exceção | RN: `formula`, `exemplo`. São a matéria-prima do protótipo |
| Planilha, extração, e-mail, "eu copio e colo" | D com `manual: true`, `onde`, `dono` |
| "Fechado", "vamos por aqui" | decisão, com quem e quando |
| Divergência entre pessoas | pendência com as duas versões |

Cite a fonte de forma curta, como "Reunião 09/12". Diga quais fontes não conseguiu ler.

## Sem mapa

Pergunte: que decisão precisa ser tomada, quem vive a dor e que evidência existe. Crie o painel com `projeto` e registre o relato como fonte.

## Retomar

O melhor ponto de partida é o texto do botão **Copiar contexto para o agente**, no painel: traz os registros, os ids, as pendências e o que falta. Com um painel anexado e o script disponível, use `ler`.

## Mapa novo no meio do caminho

O usuário abre o mapa novo no painel, ou use `atualizar` com `"mapa":"arquivo.html"`. O fluxo é trocado e os registros existentes ficam. `AVISO: dor do AS-IS que não está no painel`: se for nova, inclua com um id novo e proponha a prioridade; se for outra redação de uma que já existe, atualize a existente. Compare com a versão anterior e reabra, como `pendente`, o que dependia do que mudou.
