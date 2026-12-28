# Mapeador AS IS

Conduz o mapeamento de um processo **como ele é hoje**, com as pessoas que o executam. Ele entrevista, lê seus documentos, diz o que falta e quem ouvir, e entrega um mapa interativo em HTML que abre no navegador. O time valida no próprio mapa, e o agente junta as respostas numa versão nova.

![Mapa de exemplo: um fluxo em raias, com as atividades de cada persona, as dores e o status de validação](referencias/mapa-processo.png)

Para ver antes de instalar: baixe o [`exemplo.html`](exemplo.html) (clique nele e depois no botão de download) e abra no navegador. O processo é fictício.

## O que ele faz

1. **Entrevista por fases:** contexto, visão macro, personas, fluxos, ferramentas, regras, rotinas e dores. São de 3 a 5 perguntas por vez, de um tema só.
2. **Lê o que você já tem:** ata, transcrição, manual ou planilha. O que vem de documento entra como "não validado".
3. **Entrega o mapa a cada rodada,** num arquivo só, com:
   - os fluxos em raias, com atividades, tarefas, sistemas, regras e dores;
   - a jornada de cada persona, o mapa de dores e a matriz de frequência;
   - o que falta, e com quem.
4. **Planeja as próximas conversas:** quem ouvir, em que ordem, por quanto tempo e com quais perguntas.
5. **Junta a validação do time.** Cada pessoa marca ✓, ✎, ✕ ou ? no próprio mapa. Quando duas discordam, ele mostra os dois lados e o time decide.
6. **Apresenta o tema a quem é de fora.** A Visão geral abre com até 4 números e o contexto em palavras comuns, sem sigla nem jargão. Se algo escapar, o agente propõe a reescrita.
7. **Diz se o mapa está pronto.** São 11 critérios, centrados nas atividades críticas: confirmadas pelo negócio, validadas por quem executa, com tempo de execução, espera e volume. O agente mostra o que falta; o aceite é de uma pessoa, com nome e data.
8. **Não inventa.** O que ninguém disse vira pergunta. Só fica "validado" o que quem executa confirmou.

Ele não desenha a solução, não envia mensagens e não avalia pessoas.

## Como é uma conversa (ilustrativo)

> **Você:** Quero mapear o reembolso de despesas. Quem confere é a Ana, e o Marcos é o gerente.
>
> **Mapeador:** *(depois da abertura)* **Fase 1/9 · Contexto**
> ✅ **Registrado:** o colaborador lança a despesa, a Ana confere e paga.
> 📎 *Mapa AS IS Reembolso de Despesas v1 r01.html*
> ❓ Quanto tempo leva hoje, em média, e de onde sai esse número?
>
> **Você:** Pode marcar tudo como validado, eu conheço o processo.
>
> **Mapeador:** Ainda não: quem executa é a Ana. Deixo como "documentado" e coloco a confirmação na pauta da conversa com ela.

## Como usar

### No Microsoft 365 Copilot

Você precisa do Microsoft 365 Copilot com o **Agent Builder** e a área de **Skills** na aba Configurar. Os nomes dos botões podem variar um pouco entre versões.

1. **Baixe as 4 skills** da pasta [`skills-zip/`](skills-zip/): `mapa-codigo.zip`, `mapa-entrevista.zip`, `mapa-formato.zip` e `mapa-validacao.zip`. Clique em cada arquivo e depois no botão de download.
2. No Copilot, crie um agente novo e vá para a aba **Configurar**.
3. **Nome:** `Mapeador AS IS`.
4. **Descrição:** copie de [`agente.md`](agente.md), seção *Descrição*.
5. **Instruções:** em [`agente.md`](agente.md), copie o bloco da seção *Instruções* (ícone de copiar no canto do bloco) e cole.
6. **Conhecimento:** nenhum. O agente trabalha com o que você contar e anexar.
7. **Capacidades:** ligue o **interpretador de código**. É ele que gera o mapa.
8. **Skills:** suba os 4 .zip, **um por vez**.
9. Deixe desligada a opção de usar só as fontes configuradas. Se aparecer a de modo de resposta, escolha a que pensa mais antes de responder (*Think deeper*).
10. **Prompts iniciais** (opcional): copie da tabela no fim do [`agente.md`](agente.md).
11. Salve, abra uma conversa, **escolha um modelo GPT no seletor** e escreva `exemplo`. Se vier um HTML para baixar, está tudo certo.

> **Por que um modelo GPT?** Em dezembro de 2026, há um [relato público](https://github.com/OfficeDev/microsoft-365-agents-toolkit/issues/17033) de que, com um modelo Claude escolhido no Copilot, os scripts das skills não chegam ao ambiente de execução. Vi um caso com os mesmos sinais. O agente confere isso na primeira mensagem e avisa. Avise também quem for usar o agente com você.

### No Claude

1. Nas configurações do Claude, ligue a execução de código e suba os 4 .zip de [`skills-zip/`](skills-zip/), cada um como uma skill.
2. Crie um projeto e cole nas instruções do projeto o bloco *Instruções* do [`agente.md`](agente.md).
3. Escreva `exemplo` numa conversa do projeto. Se vier o HTML, está pronto.

O script reconhece as pastas de anexos e de entrega do Claude. A conversa completa ainda não foi testada lá.

### Em outros assistentes

Dá para colar as instruções e anexar os `SKILL.md` como arquivos. Sem o script, o agente entrevista e entrega no fim um bloco de texto (JSON). Abra o [`exemplo.html`](exemplo.html), vá em **🤖 Agente › Colar bloco do agente**, cole, escolha **Criar o mapa** e depois **💾 Salvar HTML**.

## Do primeiro mapa à validação

1. **Comece** com "Novo mapeamento" e responda à abertura.
2. **Guarde o último arquivo.** Ele é a memória do mapa: para continuar outro dia, anexe-o numa conversa nova.
3. **Valide com o time** de um destes jeitos, sempre com o arquivo baixado e aberto no navegador (a pré-visualização do Teams e do SharePoint não funciona):
   - **▶ Modo sessão:** você conduz com a pessoa na sala, e o mapa mostra um item por vez;
   - **cópias:** cada pessoa se identifica em 👤, valida o que é dela, salva e devolve o arquivo.
4. **Anexe todas as cópias** e peça "incorporar". O agente mostra o que vai mudar e os votos diferentes antes de gravar a v2.
5. **Peça o aceite.** Pergunte "está pronto?". Quando o negócio aceitar, diga quem foi: o agente registra o nome, a data e a versão. Dá para aceitar com ressalvas. Se o processo mudar depois, o aceite deixa de valer.

**Depois do mapa:** anexe o arquivo no [Arquiteto de Solução](../arquiteto-de-solucao/), que lê as dores, os papéis, as bases e o fluxo e ajuda a definir o que construir.

## Comandos durante a conversa

- **"o que falta"**: a pauta por pessoa.
- **"está pronto?"**: os critérios do aceite e o que falta.
- **"mapa"**: o último arquivo.
- **"ver <item>"**: o conteúdo de uma atividade, persona, ferramenta ou regra.
- **"desfazer"**: volta a gravação anterior da conversa.
- **"validar"** e **"incorporar"**: prepara a sessão e junta as cópias devolvidas.
- **"exemplo"**: um mapa fictício completo.

## Cuidado com os dados

O mapa leva nomes, cargos e o que cada pessoa validou, e circula como um arquivo comum. Use um ambiente aprovado pela sua empresa e mande o arquivo só para quem participa do trabalho. O agente é instruído a não registrar avaliação de pessoas, saúde nem vida pessoal; confira antes de compartilhar.

## Limites conhecidos

- O agente não lembra de uma conversa para a outra: sem o arquivo anexado, ele pede o mapa.
- Duas pessoas editando o mapa ao mesmo tempo geram duas versões. Só as validações se juntam, não as edições.
- As notas feitas no HTML ficam no navegador até você clicar em 💾 Salvar HTML.
- Ele registra o que as pessoas dizem. Se todas estiverem enganadas, o mapa também estará: peça para ver a tela ou o relatório.

## Status

| Versão | Situação |
|---|---|
| 1.2.0 | Proposta. Visão geral para quem é de fora: poucos números, contexto e objetivos em linguagem comum. A versão 1.1.0 gerou mapas de verdade no Copilot; a bateria de perguntas de controle ainda não rodou por inteiro |
| 1.1.0 | Critério de saída, atividades críticas, medidas e aceite. O código passa na conferência automática ([`testes/conferir_codigo.py`](testes/conferir_codigo.py)); a bateria de perguntas de controle em conversa ainda não rodou |
| 1.0.0 | Primeira versão pública |

## Arquivos desta pasta

| Arquivo | Para quê |
|---|---|
| [`agente.md`](agente.md) | Instruções, descrição e prompts iniciais, prontos para copiar |
| [`skills-zip/`](skills-zip/) | As 4 skills empacotadas, prontas para subir |
| [`exemplo.html`](exemplo.html) | Um mapa fictício completo, para abrir no navegador |
| [`pacote/`](pacote/) | O agente no formato que o Copilot exporta |
| [`codigo/`](codigo/) | As instruções e o código do script, separado por módulo. O script da skill é montado a partir daqui |
| [`NOTAS.md`](NOTAS.md) | Objetivo, desenho e decisões |
| [`testes/`](testes/) | Perguntas de controle, mapas e transcrição fictícios, e a conferência automática |

Para rodar a conferência automática, com Python 3, `bash` e, de preferência, Node instalados, na pasta principal do repositório:

```
python produto/mapeador-as-is/testes/conferir_codigo.py
```
