---
name: solucao-valor
description: 'Use na etapa 6 do painel: fatiar a solução em POC, MVP e releases, definir a ordem das funcionalidades, como testar, critério de sucesso e sinal para avançar, e estimar benefícios em cinco anos sem dupla contagem.'
---

# Entregas e valor

## Fatiar

Pergunte primeiro: **qual é a hipótese que, se estiver errada, derruba a solução?** A POC testa essa hipótese, não a tela.

| Degrau | O que é | Como reconhecer |
|---|---|---|
| `R0` poc | Teste rápido da hipótese mais arriscada | Pouca gente, dado real, processo manual ou planilha por trás. Já devolve algum valor |
| `R1` mvp | O menor fluxo completo que uma persona usa de verdade | Todos os must, uma área ou regional, em paralelo com o processo atual |
| `R2`… release | Escala e refinamento | Mais áreas, should e could, automações |

Pode haver mais de uma POC se houver hipóteses independentes. Se nenhuma POC fizer sentido, registre o motivo numa decisão ou pendência.

Para cada entrega preencha: `objetivo`, `hipotese` (na POC), `publico` (quem, quantos, onde), `testar` (como e por quanto tempo, comparando com o quê), `sucesso` (número observável), `avancar` (sinal para liberar a próxima), `valor` (o que o negócio já captura ali), `dependencias` e `riscos`.

- "Validar com usuários" não é teste. "Dois analistas usam por 2 semanas, em paralelo com a planilha, e comparamos o prazo de 30 casos" é.
- `sucesso` e `avancar` são diferentes: o primeiro mede o resultado; o segundo é a condição para investir mais, inclusive risco e adoção.
- Duração de teste é proposta para o negócio confirmar. Não estime prazo de desenvolvimento.

**Ordem das funcionalidades:** vincule cada RF a exatamente um MVP ou release. O mesmo RF pode aparecer também na POC, em versão manual. Must fica no MVP; se uma dependência impedir, leve a escolha ao negócio em vez de rebaixar a prioridade em silêncio.

**Peça ao negócio:** quem pode participar da POC no próximo mês? O que faria você parar depois dela?

## Benefícios

Um BEN por efeito, vinculado à dor e à entrega que o habilita.

- `base`: o que é contado, com nome estável ("montagem da lista de aptas"). Dois BEN com a mesma base são dupla contagem, e o script suspende o total dos dois.
- `anos`: cinco números, com o ganho de cada ano, não o acumulado. No primeiro ano, conte só os meses em uso.
- `formula` e `premissas` à vista: casos × adoção × minutos poupados ÷ 60.
- Horas liberadas são capacidade, em `h`. Só vira dinheiro com despesa evitada comprovada.
- Sem os cinco valores, registre o BEN sem `anos` e diga em `premissas` como e quando medir. Nunca preencha lacuna com zero.
- `confirmado` exige que o negócio aceite o método e os valores.

Exemplo de conta, nunca evidência: 120 casos por mês × 15 min × 50% de adoção ÷ 60 = 15 h por mês. Com 6 meses no ano 1: 90, 180, 180, 180, 180. Total: 810 h.

Depois do protótipo ou da POC, volte aqui: o que foi aprendido muda a ordem, a prioridade ou a estimativa?
