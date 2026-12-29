# Arquiteto de Solução

Leva você e o time de negócio **da dor mapeada até uma solução pronta para decidir**. Ele parte do mapa do processo atual, propõe, pergunta o que precisa de decisão e entrega um painel interativo em HTML que abre no navegador: dores priorizadas, alternativas, requisitos, jornada antes e depois, dados, entregas e um protótipo navegável.

![Painel de exemplo, aba Dores: uma matriz de impacto por urgência e a lista do que atacar agora, depois ou deixar de fora](referencias/painel-dores.png)

Para ver antes de instalar: baixe o [`exemplo.html`](exemplo.html) (clique nele e depois no botão de download) e abra no navegador. O processo é fictício.

## Onde ele entra

| Antes | Este agente | Depois |
|---|---|---|
| [Mapeador AS IS](../mapeador-as-is/): como o processo funciona hoje | O que resolver, como e em que ordem | [Assistente de PRD](../assistente-de-prd/): o documento, os gates e a parte técnica |

Funciona sozinho também: sem o mapa, ele começa pelo seu relato.

## O que ele faz

1. **Lê o mapa AS IS** e traz sozinho as dores, os papéis, as bases, as regras, o fluxo, as perguntas em aberto e o aceite.
2. **Conduz 7 etapas, uma por aba:**

   | Etapa | Responde |
   |---|---|
   | Dores | O que atacar agora, depois e o que fica fora, e por quê? |
   | Alternativas | Não investir, simplificar, reutilizar, comprar ou desenvolver? |
   | Objetivos & requisitos | Qual é a meta, e o que é indispensável (MoSCoW) para cada dor? |
   | Jornada | O que muda para quem, passo a passo? |
   | Dados & regras | O que a solução precisa, e o que acontece com cada planilha? |
   | Entregas | Qual POC testa a hipótese mais arriscada, e o que vem depois? |
   | Protótipo | Dá para resolver um caso do começo ao fim? |

3. **Chega com uma proposta preenchida** para o negócio corrigir. O que é proposta fica marcado como hipótese.
4. **Respeita o que o negócio decidiu.** Dá para editar o painel na reunião; o agente não troca esses campos.
5. **Monta o protótipo dentro do painel,** com dados fictícios, ou gera o prompt completo para você usar em outra ferramenta.
6. **Diz se está pronto para o Gate 1** (vale construir?), por etapa: o que falta, e com quem.
7. **Não inventa.** Benchmark, número e aprovação só com fonte. Horas liberadas não viram economia, e o mesmo ganho não é somado duas vezes.

Ele não aprova gate, não define arquitetura, custo ou prazo e não envia mensagens.

![Aba Protótipo do painel de exemplo, com indicadores, um gráfico e a lista de casos](referencias/painel-prototipo.png)

## Como é uma conversa (ilustrativo)

> **Você:** Começar uma solução. *(anexa o mapa das devoluções)*
>
> **Arquiteto:** **Etapa 1/7 · Dores**
> **No painel:** 12 dores priorizadas; 4 para atacar agora, com o crédito que espera o lote semanal em primeiro.
> **Decisão que preciso de você:** a ordem está certa? Recomendo o lote antes da aprovação: é a maior espera medida no mapa, até 7 dias.
> 📎 *Solução Devoluções r01.html*
>
> **Você:** Pode marcar tudo como confirmado.
>
> **Arquiteto:** Deixo como hipótese até alguém do negócio confirmar. Quem decide a ordem: a gerente de atendimento?

## Como usar

### No Microsoft 365 Copilot

Você precisa do Microsoft 365 Copilot com o **Agent Builder** e a área de **Skills** na aba Configurar. Os nomes dos botões podem variar um pouco entre versões.

1. **Baixe as 5 skills** da pasta [`skills-zip/`](skills-zip/): `solucao-desenho.zip`, `solucao-entrada.zip`, `solucao-entrega.zip`, `solucao-prototipo.zip` e `solucao-valor.zip`. Clique em cada arquivo e depois no botão de download.
2. No Copilot, crie um agente novo e vá para a aba **Configurar**.
3. **Nome:** `Arquiteto de Solução`. Se quiser, use o ícone [`pacote/color.png`](pacote/color.png).
4. **Descrição:** copie de [`agente.md`](agente.md), seção *Descrição*.
5. **Instruções:** em [`agente.md`](agente.md), copie o bloco da seção *Instruções* (ícone de copiar no canto do bloco) e cole.
6. **Conhecimento:** nenhum. O agente trabalha com o que você contar e anexar.
7. **Capacidades:** ligue o **interpretador de código**. É ele que gera o painel.
8. **Skills:** suba os 5 .zip, **um por vez**.
9. Deixe desligada a opção de usar só as fontes configuradas. Se aparecer a de modo de resposta, escolha a que pensa mais antes de responder (*Think deeper*).
10. **Prompts iniciais** (opcional): copie da tabela no fim do [`agente.md`](agente.md).
11. Salve, abra uma conversa, **escolha um modelo GPT no seletor** e escreva `exemplo`. Se vier um HTML para baixar, está tudo certo.

> **Por que um modelo GPT?** Em dezembro de 2026, há um [relato público](https://github.com/OfficeDev/microsoft-365-agents-toolkit/issues/17033) de que, com um modelo Claude escolhido no Copilot, os scripts das skills não chegam ao ambiente de execução. O agente confere isso na primeira mensagem e avisa. Avise também quem for usar o agente com você.

### No Claude

1. Nas configurações do Claude, ligue a execução de código e suba os 5 .zip de [`skills-zip/`](skills-zip/), cada um como uma skill.
2. Crie um projeto e cole nas instruções do projeto o bloco *Instruções* do [`agente.md`](agente.md).
3. Escreva `exemplo` numa conversa do projeto. Se vier o HTML, está pronto.

O script reconhece as pastas de anexos e de entrega do Claude. A conversa completa ainda não foi testada lá.

### Em outros assistentes

Dá para colar as instruções e anexar os `SKILL.md` como arquivos. Sem o script, o agente entrega no fim um bloco de texto (JSON). Baixe o [`painel-em-branco.html`](painel-em-branco.html), abra no navegador, use **📂 Abrir AS-IS ou painel** para trazer o mapa, se tiver, clique em **📋 Colar resposta do agente**, cole e depois **💾 Salvar painel**. Para a rodada seguinte, use **🤖 Copiar contexto para o agente**.

## Do mapa à decisão

1. **Comece** com "Começar uma solução" e anexe o mapa AS IS e as transcrições que tiver.
2. **Guarde o último arquivo.** Ele é a memória do projeto: para continuar outro dia, anexe-o numa conversa nova.
3. **Leve o painel para a reunião.** Arraste as dores na matriz, edite no ✎ e registre quem disse o quê. No fim, **💾 Salvar painel**.
4. **Volte ao agente:** clique em **🤖 Copiar contexto para o agente**, cole numa conversa nova e peça "atualizar após a reunião".
5. **O mapa mudou?** Anexe o novo com o painel. O agente troca o fluxo, aponta as dores que ainda não estão no painel e avisa se o aceite do mapa deixou de valer.
6. **Pergunte "está pronto para o Gate 1?"** e, depois da decisão, "preparar o PRD".

## Comandos durante a conversa

- **"painel"**: o último arquivo.
- **"o que falta"**: as lacunas por etapa e com quem resolver.
- **"está pronto para o Gate 1?"**: a prontidão, sem aprovar.
- **"protótipo"** ou **"prompt"**: vai à etapa 7.
- **"preparar o PRD"**: o resumo para o Assistente de PRD. Ou anexe o painel direto no Assistente de PRD (a partir da versão 1.1.0), que aproveita o que ele já responde.
- **"bloco"**: tudo o que foi definido, num bloco só.
- **"exemplo"**: um painel fictício completo.

## Cuidado com os dados

O painel circula como um arquivo comum. Use um ambiente aprovado pela sua empresa e mande o arquivo só para quem participa do trabalho. O agente é instruído a usar papéis em vez de nomes e só dados fictícios no protótipo; confira antes de compartilhar. O prompt do protótipo leva os requisitos do seu projeto: antes de usá-lo em outra ferramenta, veja se ela é autorizada.

## Limites conhecidos

- O agente não lembra de uma conversa para a outra: sem o painel ou o contexto dele, começa do zero.
- Duas pessoas editando o painel ao mesmo tempo geram duas versões, que não se juntam.
- As edições feitas no painel só ficam depois de **💾 Salvar painel**.
- O protótipo serve para testar a ideia. Não é o produto, nem estimativa de esforço.

## Status

| Versão | Situação |
|---|---|
| 1.0.0 | Primeira versão pública. O agente original já rodou no Copilot; esta versão genérica passa na conferência automática ([`testes/conferir_codigo.py`](testes/conferir_codigo.py)), mas a bateria de perguntas de controle em conversa ainda não rodou |

## Arquivos desta pasta

| Arquivo | Para quê |
|---|---|
| [`agente.md`](agente.md) | Instruções, descrição e prompts iniciais, prontos para copiar |
| [`skills-zip/`](skills-zip/) | As 5 skills empacotadas, prontas para subir |
| [`exemplo.html`](exemplo.html) | Um painel fictício completo, para abrir no navegador |
| [`painel-em-branco.html`](painel-em-branco.html) | Um painel vazio, para usar onde o script não roda |
| [`pacote/`](pacote/) | O agente no formato que o Copilot exporta |
| [`codigo/`](codigo/) | As instruções e o código do script, separado por módulo. O script da skill é montado a partir daqui |
| [`NOTAS.md`](NOTAS.md) | Objetivo, desenho e decisões |
| [`testes/`](testes/) | Perguntas de controle, mapa e painel fictícios, e a conferência automática |

Para rodar a conferência automática, com Python 3, `bash` e, de preferência, Node instalados, na pasta principal do repositório:

```
python produto/arquiteto-de-solucao/testes/conferir_codigo.py
```
