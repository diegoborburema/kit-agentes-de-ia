# ---------------------------------------------------------------- prompt do protótipo

def gerar_prompt(dados):
    """Prompt completo para outra ferramenta: sai dos registros, para nenhum requisito ficar de fora."""
    lig, meta = ligacoes(dados), dados['meta']
    grupo = lambda classe: [r for r in dados['registros'] if tipo(r['id']) == classe]
    linha = lambda *partes: ' | '.join(str(p) for p in partes if p not in (None, '', []))
    requisitos = [r for r in grupo('RF') if r.get('moscow') != 'wont']
    if not requisitos:
        return ''
    texto = [
        'Atue como especialista em prototipação de produtos digitais. Crie um protótipo funcional e navegável, em português '
        f'do Brasil, da solução "{meta["projeto"]}". Quero a solução completa, não telas ilustrativas nem um exemplo isolado.',
        '', '# Contexto', meta.get('resumo') or '', '', '# Objetivos']
    texto += ['- ' + linha(o['id'], nome_de(o), o.get('indicador'), o.get('hoje') and f"hoje: {o['hoje']}",
                           o.get('meta') and f"meta: {o['meta']}") for o in grupo('OBJ')]
    texto += ['', '# Dores que a solução precisa resolver']
    texto += ['- ' + linha(d['id'], nome_de(d), d.get('papel'), d.get('quanto')) for d in
              sorted(grupo('DOR'), key=lambda d: numero(d.get('ordem')) or 99) if d.get('onda') != 'fora']
    texto += ['', '# Quem usa']
    texto += ['- ' + linha(nome_de(p), p.get('hoje') and f"hoje: {p['hoje']}", p.get('depois') and f"depois: {p['depois']}")
              for p in grupo('PER')]
    texto += ['', '# Jornada futura, em ordem']
    texto += [f'{i}. ' + linha(t.get('papel'), nome_de(t), t.get('entrada') and f"entrada: {t['entrada']}",
                               t.get('saida') and f"saída: {t['saida']}", t.get('excecao') and f"exceção: {t['excecao']}")
              for i, t in enumerate(sorted((t for t in grupo('TB') if t.get('mudanca') != 'removida'),
                                           key=lambda t: numero(t.get('ordem')) or 99), 1)]
    texto += ['', '# Funcionalidades e critérios de aceite']
    for item in requisitos:
        texto.append(f"## {item['id']} · {nome_de(item)} [{(item.get('moscow') or 'a priorizar').upper()}]")
        texto.append(linha(item.get('titulo') and item.get('texto'), item.get('persona') and f"usa: {item['persona']}",
                           item.get('entrada') and f"entrada: {item['entrada']}", item.get('saida') and f"saída: {item['saida']}",
                           item.get('excecao') and f"exceção: {item['excecao']}", f"resolve: {', '.join(lig(item['id'], 'DOR'))}"))
        for chave in lig(item['id'], 'CA'):
            criterio = next(c for c in grupo('CA') if c['id'] == chave)
            quando, entao = criterio.get('quando') or 'a definir', criterio.get('entao') or 'a definir'
            texto.append(f'- {chave}: ' + (f"dado {criterio['dado']}, quando {quando}, então {entao}"
                                           if criterio.get('dado') else criterio.get('texto', '')))
    texto += ['', '# Regras de negócio e cálculos']
    texto += ['- ' + linha(r['id'], nome_de(r), r.get('titulo') and r.get('texto'), r.get('formula') and f"fórmula: {r['formula']}",
                           r.get('exemplo') and f"exemplo: {r['exemplo']}") for r in grupo('RN') if r.get('tratamento') != 'aposentar']
    texto += ['', '# Dados que alimentam as telas']
    texto += ['- ' + linha(b.get('titulo') or b['id'], b.get('precisa'), b.get('campos') and 'campos: ' + ', '.join(b['campos']))
              for b in grupo('D')]
    abertas = [p['texto'] for p in dados['pendencias'] if not p.get('resposta')]
    if abertas:
        texto += ['', '# Ainda em aberto (mostre como hipótese, não invente a regra)'] + ['- ' + p for p in abertas]
    texto += ['', '# Como deve ser a experiência',
              '- Uma aba por tarefa do usuário (não por requisito): panorama com indicadores e filtros; lista e detalhe; '
              'simulação ou execução da tarefa; explicação dos cálculos; decisão e histórico. Adapte ao que esta solução pede.',
              '- Estado único: o que eu seleciono, simulo ou decido em uma aba muda os números das outras.',
              '- Em toda simulação, mostre referência, cenário e diferença, na mesma unidade.',
              '- Em todo cálculo, mostre a fórmula, os valores substituídos, as unidades e o resultado, passo a passo.',
              '- Gráficos que respondam a uma pergunta de negócio, com rótulos; clique em um item para ver o detalhe.',
              '- Pelo menos 12 registros fictícios variados, com casos normais, no limite e com erro.',
              '- Erros explicam o que corrigir e preservam o último estado válido. Inclua um botão para reiniciar.',
              '', '# Identidade visual (a mesma do mapa AS-IS)',
              '- Fonte Segoe UI; fundo #F5F5F5; cartões brancos com cantos de 8px e sombra leve; texto #242424.',
              '- Cabeçalho branco fixo com abas sublinhadas em #007C7C; faixa de abertura em gradiente #0A3B3B a #007C7C, '
              'com o título e os indicadores principais.',
              '- Destaques: turquesa #00A6A6, laranja #F4A641, verde #2FA36B, vermelho #D85C5C, azul #3B7DD8, roxo #7A5AF8.',
              '- Selos coloridos sempre com texto, tabelas com cabeçalho escuro e detalhe em gaveta lateral.',
              '', '# Entrega',
              '- Um único arquivo HTML, com CSS e JavaScript dentro, sem bibliotecas, internet, login ou integração real.',
              '- Só dados fictícios. Nenhum botão sem efeito e nenhuma aba vazia. Funciona com teclado e em 1366 px de largura.',
              '- Antes de entregar, percorra cada critério de aceite e corrija o que faltar. No fim, liste: critério, como '
              'reproduzir, resultado esperado e o que ficou sem demonstrar.']
    return '\n'.join(texto)
