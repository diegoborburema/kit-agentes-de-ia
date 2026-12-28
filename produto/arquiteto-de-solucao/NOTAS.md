# Arquiteto de Solução: notas

> Tudo o que o pacote exportado **não** guarda. Este arquivo é editado à mão.

## Objetivo

Conduz uma pessoa de produto e o time de negócio da dor mapeada até uma solução pronta para o Gate 1 (vale construir?). A conversa serve para decidir; o painel, um HTML de um arquivo só, mostra o que foi decidido. Continua de onde o [Mapeador AS IS](../mapeador-as-is/NOTAS.md) para e prepara a entrada do [Assistente de PRD](../assistente-de-prd/NOTAS.md). Nomes, empresa, sistemas e números dos exemplos são fictícios.

## Princípios

1. **O agente propõe, o negócio decide.** Proposta entra como hipótese; só fica confirmado com quem confirmou.
2. **O que o negócio define no painel fica.** O campo editado na reunião é protegido: o bloco do agente não o troca.
3. **Tudo ligado à dor.** Must é o que, se faltar, deixa uma dor de "agora" sem solução.
4. **Nada some em silêncio.** O que não cabe no formato vai para "outras informações", com aviso; retirar exige o motivo.
5. **Nada do mapa é copiado à mão.** O script importa o que o Mapeador já registrou.
6. **Horas liberadas não são economia,** e a mesma base não soma duas vezes.
7. **O arquivo é a memória.** Numa conversa nova, anexa-se o painel ou cola-se o contexto dele.

## Estrutura

| Peça | Conteúdo |
|---|---|
| Instruções | Regra do HTML, conferência do script, plano B, etapas, formato da rodada, regras e comandos |
| `solucao-entrada` | Receber o mapa, transcrições e painel; mapa novo no meio do caminho |
| `solucao-desenho` | Etapas 1 a 5: dores, alternativas, requisitos, jornada, dados e regras |
| `solucao-valor` | Etapa 6: entregas, testes e benefícios |
| `solucao-prototipo` | Etapa 7: protótipo com o kit visual, ou o prompt |
| `solucao-entrega` | Formato dos dados, ações, entrega, Gate 1 e resumo do PRD; o script e os arquivos de `assets/` |

## O que passa do Mapeador para cá

| No mapa | No painel |
|---|---|
| Dores das atividades, personas e ferramentas | Dores, com impacto, causa, quanto e a atividade |
| Personas, ferramentas e regras | Usuários, bases e regras |
| Fluxos e atividades | A coluna AS-IS da jornada |
| Atividade crítica e as três medidas | Evidência da priorização, em `ler` e no contexto |
| Pergunta que bloqueia, sem resposta | Pendência, com o papel de quem responde |
| Aceite, com ressalvas | "Aceite do AS-IS"; o que deixou de valer gera aviso |

O teste lê o mapa e o script do próprio Mapeador deste repositório. Se o formato de lá mudar, a quebra aparece aqui.

## Código

| Arquivo | O que faz |
|---|---|
| `codigo/painel_modelo.py` | Formato, campos e valores aceitos |
| `codigo/painel_mapa.py` | Lê o mapa do Mapeador |
| `codigo/painel_dados.py` | Aplica o bloco do agente: ids, união de dores, campos protegidos. Também converte um formato antigo, anterior à versão pública |
| `codigo/painel_conferencia.py` | O que falta em cada aba e a soma dos benefícios |
| `codigo/painel_prompt.py` | O prompt do protótipo para outra ferramenta |
| `codigo/painel_arquivos.py` | Achar, ler e gravar os arquivos da conversa |
| `codigo/cli_painel.py` | As ações da linha de comando |
| `codigo/instrucoes.md` + `gerar_pacote.py` | Instruções do agente; geram `manifest.json` e `declarativeAgent_0.json` |
| `pacote/skills/solucao-entrega/assets/painel.html` | O modelo do painel, em branco, com o motor em JavaScript |
| `pacote/skills/solucao-entrega/assets/kit-prototipo.html` | O visual do protótipo; o agente escreve só a lógica |
| `pacote/skills/solucao-entrega/assets/exemplo-painel.json` | O painel fictício do comando `exemplo` e do `exemplo.html` |

**As regras existem em dois lugares,** no script e no JavaScript do painel, porque o painel também importa o mapa, aplica blocos e confere sozinho. O `conferir_codigo.py` roda 200 combinações sorteadas nos dois e compara. Mudou um, mude o outro.

Depois de mudar o código, na raiz do repositório:

```
python ferramentas/montar_skills.py
python produto/arquiteto-de-solucao/codigo/gerar_pacote.py
python produto/arquiteto-de-solucao/testes/gerar_fixtures.py
python ferramentas/empacotar_skills.py
python produto/arquiteto-de-solucao/testes/conferir_codigo.py
```

Mudou as instruções: atualize também o `agente.md`, que sai do pacote pelo `importar.py`. Mudou o Mapeador: rode também esta conferência.

## Decisões

- v1.0.0 (2026-12-28):
  - **O agente não escreve HTML.** Ele manda os dados, e o script monta o painel. O visual fica igual em todas as conversas, e a resposta fica curta.
  - **O visual do protótipo vem pronto.** O agente escreve só a lógica com o kit; o esforço vai para os cálculos e para a história.
  - **Um comando por pedido,** com os dados em JSON como argumento, igual ao Mapeador.
  - **Conferir o script na primeira mensagem.** Sem ele, o agente avisa e entrega um bloco para colar, em vez de falhar no fim.
  - **Entre dois mapas, vale a versão mais nova.** A revisão recomeça a cada versão; comparar só a revisão escolhia o mapa antigo.
  - **Aceite que deixou de valer não aparece como válido.** O Mapeador o derruba quando o processo muda.
  - **Dor nova num mapa atualizado gera aviso,** mas não entra sozinha: pode ser só outra redação de uma que já existe.
  - **Sem fontes de conhecimento.** O agente trabalha com o que você anexa, para nada de e-mail ou conversa ir parar num painel que circula.

## A validar em conversa

- A bateria inteira, no Copilot com um modelo GPT e no Claude.
- Se o pedido grande da primeira rodada passa como argumento no Copilot. Na conferência local, um bloco de 100 mil caracteres passou.
- Se a criticidade e as medidas do mapa melhoram a priorização.

## Fontes de conhecimento

Nenhuma. O agente trabalha com o que o usuário conta e anexa.
