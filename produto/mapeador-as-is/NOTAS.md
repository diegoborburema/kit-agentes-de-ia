# Mapeador AS IS: notas

> Tudo o que o pacote exportado **não** guarda. Este arquivo é editado à mão.

## Objetivo

Conduz uma pessoa de produto e o time de negócio no mapeamento do processo atual, e entrega o mapa num HTML interativo de um arquivo só. Quem usa só conversa e baixa o arquivo pronto. Nomes, empresa, sistemas e números dos exemplos são fictícios.

## Princípios

1. **O arquivo é a memória.** O mapa, os dados e as validações ficam dentro do HTML. Numa conversa nova, anexa-se o mais recente.
2. **Nada some em silêncio.** Um bloco que apagaria itens de uma lista é recusado, salvo troca declarada. Atividade retirada fica registrada, com o motivo.
3. **Quem executa confirma; o time decide.** "Validado" só com a confirmação de quem faz. Votos diferentes ficam "a verificar".
4. **Nada inventado.** O que não foi dito vira pergunta, com quem responde.
5. **O agente mostra, o negócio aceita.** O critério de saída é calculado; o aceite tem nome, data e versão, e pode ter ressalvas.
6. **Processo, não pessoas.** Sem avaliação, saúde, vida pessoal ou contato: o arquivo circula.

## Estrutura

| Peça | Conteúdo |
|---|---|
| Instruções | Conferência do script, plano B, modos, formato da rodada, regras e comandos |
| `mapa-entrevista` | Perguntas por fase, técnicas, leitura de documentos e planejamento |
| `mapa-formato` | O bloco de atualização: listas, campos, status e três exemplos |
| `mapa-codigo` | Como rodar o script, as ações e a entrega; o script e os dois arquivos de `assets/` |
| `mapa-validacao` | Sessão, cópias devolvidas, votos diferentes e uso do HTML |

**Prontidão.** Onze critérios, calculados num lugar só (`calcular_prontidao`) e mostrados pelo script e pela Visão geral do mapa. O centro são as atividades críticas: confirmadas pelo negócio, validadas por quem executa, medidas (execução, espera e volume) e com as dores explicadas.

**Versão e revisão.** Cada gravação sobe a revisão (v1 r02). A versão só sobe quando a validação do time é incorporada.

## Código

| Arquivo | O que faz |
|---|---|
| `codigo/mapa_modelo.py` | O bloco de atualização: listas, ids, posição no fluxo e conferências |
| `codigo/mapa_pendencias.py` | O que falta, e com quem; prontidão e etapa |
| `codigo/mapa_validacao.py` | Votos, conflitos e a versão nova |
| `codigo/mapa_html.py` | Ler e gravar o mapa dentro do HTML |
| `codigo/cli_mapa.py` | As ações da linha de comando |
| `codigo/instrucoes.md` + `gerar_pacote.py` | Instruções do agente; geram `manifest.json` e `declarativeAgent_0.json` |
| `pacote/skills/mapa-codigo/assets/mapa-as-is.html` | O modelo do HTML, em branco |
| `pacote/skills/mapa-codigo/assets/exemplo-mapa.json` | O mapa fictício do comando `exemplo` e do `exemplo.html` |

**As regras existem em dois lugares,** no script e no JavaScript do HTML, porque o HTML também junta notas e aplica blocos sozinho. O `conferir_codigo.py` roda 120 combinações sorteadas nos dois e compara. Mudou um, mude o outro.

Depois de mudar o código, na raiz do repositório:

```
python ferramentas/montar_skills.py
python produto/mapeador-as-is/codigo/gerar_pacote.py
python produto/mapeador-as-is/testes/gerar_fixtures.py
python produto/mapeador-as-is/testes/conferir_codigo.py
python ferramentas/empacotar_skills.py
```

Mudou as instruções: atualize também o `agente.md`, que sai do pacote pelo `importar.py`.

## Decisões

- v1.1.0 (2026-12-23): critério de saída, atividades críticas e medidas.
  - **Uma regra só para "validado".** A skill pedia 80% das atividades; o código, 100%, sem olhar contexto, dores nem conflitos. Um mapa com o contexto vazio, ou com um conflito aberto, aparecia como validado. Agora só o aceite do negócio leva a essa etapa, e escrever a etapa à mão não basta.
  - **100% das críticas, em vez de 80% do total.** O percentual deixava passar justamente a atividade que mais importa.
  - **Só o negócio confirma o que é crítico.** O agente e o script sugerem. Sem o nome de quem confirmou, vale como sugestão.
  - **Três medidas, e só nas críticas.** "Não sabemos" é resposta válida, para não induzir número inventado. Erro, retrabalho e causa ficam na dor.
  - **Aceite com ressalvas.** Com critério em aberto, o aceite passa se o negócio disser o que aceitou deixar para depois. O que estava em aberto fica gravado.
  - **O aceite vale para o que foi aceito.** Mudou o processo, ele cai e continua no histórico.
  - **Mapas da v1.0** abrem sem conversão. Tempo e volume antigos aparecem, e o agente pede só a base (medido ou estimado).
  - Fica para a próxima versão: o mapa de dados, uma visão de origem, tratamento e destino montada a partir das atividades.
- v1.0.0 (2026-12-22):
  - **O script roda dentro do agente,** em vez de um editor à parte: quem usa pode não ter como editar o HTML.
  - **O pedido vai como argumento de um comando,** com um `find` que acha o script em qualquer pasta. O caminho das skills muda entre o Copilot e o Claude.
  - **Duas pastas:** lê os anexos e grava as entregas em `/mnt/data` (Copilot) ou em `/mnt/user-data/uploads` e `/mnt/user-data/outputs` (Claude).
  - **Conferir o script na primeira mensagem.** Numa conversa real, os arquivos das skills não estavam no ambiente, e o aviso só veio depois da entrevista. Os sinais são os do [relato público](https://github.com/OfficeDev/microsoft-365-agents-toolkit/issues/17033) sobre modelos Claude no Copilot.
  - **Plano B nas instruções,** e não na skill, que pode faltar junto com o script. O bloco entra numa conversa nova ou em qualquer mapa aberto no navegador.
  - **Id fixo em tarefas e perguntas.** Antes, o voto ficava preso à posição na lista, e inserir uma tarefa fazia o voto cair na vizinha.
  - **Votos guardados por pessoa.** Antes, ao juntar duas cópias, um voto apagava o outro.
  - **Notas de versão anterior ficam de fora** por padrão, porque podem já ter sido incorporadas.

## A validar em conversa

- Se as três medidas cansam o entrevistado e quantas atividades acabam como críticas.
- A bateria inteira, no Copilot com um modelo GPT e no Claude.
- Se o Copilot aceita .html como anexo. Se não aceitar, renomear para .txt funciona: o script lê os dois.
- Quantas cópias do time cabem como anexo numa mensagem.
- Se transcrições longas chegam inteiras ao agente.

## Fontes de conhecimento

Nenhuma. O agente trabalha com o que o usuário conta e anexa.
