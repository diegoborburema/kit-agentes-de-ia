---
name: solucao-prototipo
description: 'Use na etapa 7 do painel: criar ou revisar o protótipo navegável da solução com o kit visual pronto, incluí-lo no painel, gerar o prompt completo para outra ferramenta e registrar os testes e o aceite do negócio.'
---

# Protótipo

O usuário precisa **tomar a decisão dele** no protótipo, do começo ao fim. O visual já está pronto no kit: gaste o esforço na lógica, nos dados e na história.

## Antes de escrever

1. Reúna RF, CA, RN, TB, D e PER (com `ver`, com o contexto do painel ou pelo que foi construído na conversa) e releia transcrições e exemplos de cálculo.
2. Planeje de 4 a 6 abas **por tarefa do usuário**, nunca por requisito ou por etapa do discovery. Um bom ponto de partida:

| Aba | O que tem |
|---|---|
| Painel | KPIs com meta, gráfico que mostra onde agir, filtros, lista com detalhe na gaveta |
| Tarefa principal | O que a pessoa faz de verdade: registrar, analisar, ajustar, aprovar |
| Simulação | Controles, referência × cenário × diferença, gráfico |
| Explicação | Fórmula, números substituídos, passo a passo, o que mais pesa no resultado |
| Decisões | Histórico com quem, quando e por quê |

3. Defina a massa: 12 ou mais registros fictícios e variados, com caso normal, no limite exato, fora do limite e com problema. Nada de dados, nomes ou valores reais.
4. Se faltar uma regra, proponha uma fórmula simples, marque com `UI.nota("Regra hipotética: ...","laranja")` e abra a pendência. Não deixe a tela sem cálculo por causa disso.

## Escrever com o kit

Escreva só um arquivo `app.js`, que chama `App({...})`. Não escreva HTML, CSS nem página. Leia [exemplo-app.js](./assets/exemplo-app.js) antes: é um protótipo completo no nível esperado. Não copie o domínio dele.

```js
function total(E){return E.itens.reduce(function(s,i){return s+i.valor},0)}
App({
  titulo:"Nome curto", chamada:"Promessa em uma frase", subtitulo:"O que dá para fazer aqui",
  perfis:["Analista","Gestor"],
  estado:{filtro:"todos", ajuste:10, itens:[{id:"A1",nome:"...",valor:100}]},
  abas:[{id:"painel",nome:"Painel",render:function(E,UI){return UI.kpis([{rotulo:"Total",valor:UI.num(total(E))}])}}],
  acoes:{aprovar:function(E,d,UI){if(!E.motivo)throw new Error("Escreva o motivo.");UI.registrar("Aprovado "+d.id);UI.avisar("Aprovado")}}
});
```

- `render` devolve texto HTML montado só com funções `UI`. Tudo sai de `E`, o estado único: calcule na hora, não guarde totais. Assim uma ação numa aba muda as outras.
- Uma ação altera `E`; a tela se redesenha sozinha. `throw new Error("mensagem")` desfaz a ação e mostra o aviso.
- `E.perfil` é o perfil escolhido no topo. `E.historico` guarda o que `UI.registrar` grava. O botão Reiniciar já existe.

| Função | Uso |
|---|---|
| `UI.kpis([{rotulo,valor,delta,bom}])` | `bom` true, false ou null define a cor |
| `UI.painel(titulo,html,{ajuda,direita})` | Cartão com título |
| `UI.grade("2"\|"3"\|"12"\|"21",[html,html])` | Colunas; "12" é um terço e dois terços |
| `UI.tabela({colunas:[{campo,nome,fmt,num,html}],linhas,acao,selecionado,vazio})` | Com `acao`, a linha é clicável e envia `d.id` |
| `UI.barras([{nome,valor,referencia,cor}],{fmt})` | `referencia` desenha o traço de comparação |
| `UI.linhas({rotulos,series:[{nome,valores}],limite,nomeLimite,fmt})` | Evolução ou curva |
| `UI.calculo({formula,substituicao,resultado,passos})` | Conta explicada |
| `UI.campo({campo,rotulo,tipo,opcoes,min,max,passo,unidade,exemplo})` | `tipo`: lista, faixa, numero, texto ou marca; sem tipo, texto curto. `campo` é o caminho em E: `"f.motivo"` |
| `UI.campos([...])` | Alinha vários campos |
| `UI.botao(texto,acao,{dados},{primario,desabilitado})` | Chama `acoes[acao](E,d,UI)` |
| `UI.selo(texto,tom)`, `UI.nota(texto,tom)` | Tons: verde, laranja, vermelho, roxo, turquesa |
| `UI.historico(E.historico)` | Lista de decisões |
| `UI.abrir(titulo,function(E,UI){...})`, `UI.fechar()`, `UI.ir("aba")` | Gaveta de detalhe e navegação, dentro de ações |
| `UI.num(v,casas)`, `UI.moeda(v)`, `UI.pct(v)`, `UI.esc(t)` | Formatos. Use `esc` em texto digitado |

Cite os ids em `ajuda`, como "RF-02": o script avisa quais Must e Should ficaram de fora. Não use internet, bibliotecas nem `localStorage`.

## Conferir e entregar

1. Se houver `node`, rode `node --check app.js`. Confira à mão um cálculo do caso normal e um do limite.
2. No `bloco`, envie um PT por Must: `roteiro` com a aba, o que clicar e o que digitar, e `esperado` com o número ou estado final. `teste` começa como `nao_testado`.
3. **Com o script:** rode `{"acao":"prototipo","arquivo":"app.js","bloco":{"registros":[...]}}`. O protótipo entra na aba 7 e também sai separado.
   **Sem o script:** entregue o `app.js` inteiro num bloco de código `js`, nada omitido, e diga: "Clique em Copiar código, no topo do bloco acima (não selecione o texto), e cole no painel, em Colar resposta do agente: o protótipo abre na aba Protótipo." Na resposta seguinte, envie os PT num bloco `json`. Não misture os dois na mesma resposta.
4. Requisito não citado: complete o `app.js` antes de entregar.

**Está bom quando:** o usuário resolve um caso do início ao fim; mudar um controle muda números em mais de uma aba; todo número importante tem explicação; o limite e o erro foram previstos; nenhuma aba é só texto. Se parecer uma página de requisitos com botões, refaça.

Gerar não é testar, e testar não é aceitar. Só marque `teste` passou se alguém executou, e `negocio` aprovado se alguém do negócio disse.

## Prompt para gerar fora

A aba Protótipo já traz o prompt completo, com botão de copiar, montado com todos os registros: indique esse botão em vez de reescrever o prompt. Com o script, `{"acao":"prompt"}` o entrega em arquivo. Ofereça esse caminho quando:

- o usuário pedir, ou quiser comparar os dois resultados;
- o protótipo do kit ainda não chegar ao nível esperado depois de uma revisão;
- a experiência exigir algo que o kit não tem: mapa, arrastar e soltar, desenho livre.

A qualidade do prompt depende dos registros. Antes de entregar, preencha `formula` e `exemplo` das regras, `precisa` das bases e os critérios. Lembre o usuário de conferir se a ferramenta é autorizada e se não há informação sensível. O HTML que voltar entra no painel por **Abrir AS-IS ou painel**, ou com `{"acao":"prototipo","arquivo":"arquivo.html","origem":"externo"}`.

## Revisar

Peça o que mudar em termos de tarefa: "o que você tentou fazer e não conseguiu?". Altere o `app.js`, mantenha o que funcionava e grave de novo: a versão sobe sozinha. Mudou uma regra? Atualize RN, RF e CA no mesmo bloco.
